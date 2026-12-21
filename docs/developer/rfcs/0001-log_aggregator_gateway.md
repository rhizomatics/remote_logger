---
description: Remote Logger as a two-way gateway to a log aggregator - PromQL metric queries as Home Assistant sensors and events first, then aggregator-specific log queries starting with OpenObserve, and health binary sensors for the log pipeline.
---
# RFC0001 - Log Aggregator Gateway

| Raised | Status | Closed | Implementation |
|---|---|---|---|
| 2026-12-21 | Draft | | |

By Jey Burrows.

## Motivation

Remote Logger only sends. Logs, events and metrics leave Home Assistant and land in an aggregator, and nothing comes
back. But the aggregator is where the interesting answers are:

- Is Home Assistant, or one integration, logging more errors than usual?
- Has anything on the network raised a security alert?
- Is the MQTT broker passing messages on the topics that matter?
- Are the services the house depends on up?

And nothing in Home Assistant says whether the log pipeline itself is working, beyond the posting error counter on
the sending side.

This RFC makes Remote Logger a two-way gateway: it keeps sending, and it also reads from the aggregator, turning query
results into sensors and events, and the health of the pipeline into binary sensors.

## Approach: metrics first, logs later

Reading back can be done in two ways:

- **Metrics, by PromQL.** OpenObserve, GreptimeDB, Prometheus, VictoriaMetrics, Mimir and Thanos all answer the
  [Prometheus HTTP query API](https://prometheus.io/docs/prometheus/latest/querying/api/), at different base paths.
  One implementation covers all of them. OpenObserve's is at `/api/{org}/prometheus/api/v1/query`, for metrics streams
  only.
- **Logs, by each aggregator's own API.** Every log aggregator has its own query API, language and response shape:
  OpenObserve SQL, Seq's query language, Loki's LogQL, Graylog's search. Each needs its own provider.

Logs can be turned into metrics *before* they reach the aggregator, by the OpenTelemetry Collector's
[Count connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/connector/countconnector/README.md):
it counts log records matching OTTL conditions, grouped by attributes such as level and logger, and emits the counts
as metrics. So the motivating use case, error counts for Home Assistant and its integrations, needs no log query at
all.

So the **MVP is a PromQL metrics integration**, documented with a worked example of making log metrics with the Count
connector. Aggregator-specific log queries, starting with OpenObserve, are a later phase on the same architecture.

## Use Cases

### A. Scheduled queries as sensors and events

Run a query on a configurable interval, and make a sensor, an event, or both, from the result.

| # | Use case | Sensor state | Attributes | Event | Phase |
|---|---|---|---|---|---|
| A1 | Log levels, for Home Assistant core and selected integrations | Count of records at `ERROR` or above in the interval | Count per level, per integration if grouped | When the count passes a threshold | MVP, from Count connector metrics |
| A2 | SIEM events in the interval | Highest alert level seen (`none`, `low` ... `critical`) | Count per level | On each new alert at or above a level | MVP if the SIEM's events are counted into metrics; else the log phase |
| A3 | EMQX broker metrics for selected topics | Messages in the interval, one sensor per topic | Messages in, out, dropped | When a topic goes quiet | MVP, from EMQX's OTLP metrics |
| A4 | OpenObserve Synthetics endpoint checks, like Uptime Kuma | `up` / `down` per monitor (binary sensor), with response time as a sensor | Last check time, status code, error | On a change of state | OpenObserve log phase |

A4 waits for the log phase because Synthetics writes its results to a log stream, `synthetics_results`
([Synthetics docs](https://openobserve.ai/docs/user-guide/data-exploration/synthetics/)), not to metrics, and the
results are produced inside OpenObserve, where a collector can't count them.

### B. Pipeline health as binary sensors

| # | Binary sensor | Device class | What it checks |
|---|---|---|---|
| B1 | Log endpoint healthy | `connectivity` | The receiver Remote Logger sends to, which may be Vector, an OpenTelemetry Collector or the aggregator itself. Uses the receiver's health endpoint where it has one, and the result of the last posting otherwise |
| B2 | Query interface available | `connectivity` | Whether a trivial query (`vector(1)` for PromQL) and the last real query succeeded, plus the aggregator's own health endpoint if one is configured |

B1 belongs to the existing **sending** config entry: it describes the destination Remote Logger already knows about,
and can be added without the rest of this RFC. B2 belongs to the new **aggregator** entry below.

## Scope: why here?

The [design principles](../design_principles.md) ask an RFC to say why a feature belongs in Remote Logger rather
than elsewhere. A generic PromQL sensor makes that harder to argue than an OpenObserve one, so the alternatives come
first:

- The [RESTful sensor](https://www.home-assistant.io/integrations/rest/) can call `/api/v1/query` and template the
  result into a sensor, in YAML, per sensor, with no reauth, no repair issue and no handling of one sensor per label
  set.
- Home Assistant's own [Prometheus integration](https://www.home-assistant.io/integrations/prometheus/) goes the
  other way: it exposes Home Assistant's states for Prometheus to scrape.
- The Marketplace has at least one Prometheus query sensor. Before Phase 1 starts, check whether one already does
  this well enough, with UI configuration, to point users at instead.

Why Remote Logger rather than a separate integration:

- A1 queries metrics counted from the very records Remote Logger sent, using the attribute names Remote Logger
  chose. The presets and the Count connector example depend on those names, so they're best maintained alongside
  the code that writes them.
- B1 needs the sending side's knowledge of the destination.
- The user already has a config entry, credentials and a query URL for the aggregator.
- One integration, with one device per aggregator, is simpler for the user than two that have to be kept in step.

The cost is that Remote Logger stops being "one job": its scope becomes *Home Assistant's link to log aggregation*,
both ways. If this RFC is accepted, the design principles' Scope section is updated to say so, and the manifest name
("Remote Logger for OpenTelemetry and Syslog") will need a look. A separate integration sharing a library stays open,
and is the fallback if the gateway grows bigger than the logger.

## Proposal

### Config entries and subentries

A new config entry kind, **Log Aggregator**, sits alongside the existing OTLP and Syslog entries, picked from the same
first step of the config flow.

```text
Remote Logger
├── OTLP entry            (existing: sends)          + B1 binary sensor
├── Syslog entry          (existing: sends)          + B1 binary sensor
└── Log Aggregator entry  (new: reads)
    ├── connection: provider, base URL, organisation, credentials, query URL
    ├── B2 binary sensor
    └── subentries, one per query
        ├── "HA errors"        → sensor (+ event entity)
        ├── "SIEM alerts"      → sensor (+ event entity)
        └── "EMQX topics"      → sensor per topic
```

- The aggregator entry holds the connection, validated with a test query in the config flow, with reauth and
  reconfigure flows as the sending entries have.
- The MVP's provider is **Prometheus API**, with a choice of flavour that only sets the base path and auth defaults:
  OpenObserve (`/api/{org}/prometheus`, Basic auth with the *Raw Basic* option, as for sending), GreptimeDB
  (`/v1/prometheus`), or generic (Prometheus, VictoriaMetrics, Mimir, Thanos: base path as given).
- Each query is a [config subentry](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/#subentry-flows),
  added, edited and removed in the UI without reloading the others. A subentry picks a **preset** or **custom**, its
  interval, and the entities it makes.
- An aggregator entry may name the sending entry that feeds it. Nothing depends on this link except a preset's
  defaults, such as the `service_name` the OTLP entry sends.
- Sending and reading stay separate entries, because they often use different hosts (a collector in front,
  OpenObserve behind) and should use different credentials (see [Security](#security)).

### Providers

```text
custom_components/remote_logger/
├── aggregator/
│   ├── provider.py      AggregatorProvider base, QuerySpec, QueryResult, HealthResult
│   ├── coordinator.py   one DataUpdateCoordinator per subentry, one for health
│   ├── reducers.py      QueryResult → state + attributes, provider-independent
│   ├── binary_sensor.py / sensor.py / event.py
│   └── presets.py       presets, as data
├── promql/
│   └── provider.py      PromQLProvider: MVP, for every Prometheus-API backend
└── openobserve/         log phase
    └── provider.py      OpenObserveLogProvider: SQL over /api/{org}/_search
```

A provider does four things, and nothing about Home Assistant entities:

```python
class AggregatorProvider(ABC):
    provider_type: str  # "promql", "openobserve_logs", "seq", "loki", ...
    query_language: str  # "promql", "sql", "logql", ...

    async def async_validate(self) -> dict[str, str]: ...  # config flow errors, by field
    async def async_health(self) -> HealthResult: ...  # B2
    async def async_query(self, spec: QuerySpec, at: datetime) -> QueryResult: ...
    def query_url(self, spec: QuerySpec, at: datetime) -> str | None: ...  # deep link
```

- `QuerySpec` is the query text after the preset has filled it in, and for log providers the stream or index.
- `QueryResult` is a list of flat rows (`dict[str, str | int | float | None]`). For PromQL, each sample of an instant
  vector is a row of its labels plus `value`, and a scalar is one row. Log providers flatten their own responses to the
  same shape.
- Providers raise `ConfigEntryAuthFailed` on a 401 or 403, so reauth works the same for all of them, and
  `UpdateFailed` otherwise, so entities become unavailable rather than showing stale values.
- `query_url` lets a sensor carry a link that opens the same query in the aggregator's UI, as the sending entries'
  `query_url` attribute does today.

**Reducers** turn rows into a state, and are shared by every provider:

| Reducer | State | Used by |
|---|---|---|
| `single_value` | The value of the only row | custom |
| `sum_at_or_above` | Sum of `value` for rows whose level label is at or above a threshold; every level's value as attributes | A1 |
| `max_ordinal` | Highest level label with a non-zero value (`none` < `low` < ... < `critical`) | A2 |
| `value_per_label` | One entity per value of a label (topic, monitor), its state from `value` | A3, later A4 |

A preset is then data: a query template per provider, a reducer and its settings, and the entities to make. A preset
with no template for a provider isn't offered for it.

### PromQL provider

- Instant queries, `GET {base}/api/v1/query?query=...&time=...`, with `time` set to `now - delay` (see
  [Time windows](#time-windows)). Only the standard response format (`resultType` `vector` or `scalar`) is relied on,
  so flavour differences stay in the base path and auth.
- A `{window}` placeholder in a query is replaced by the subentry's interval, so `increase(x[{window}])` counts what
  happened since the last update.
- B2 queries `vector(1)`, which every implementation answers without touching stored data.

Preset sketches. Metric and label names depend on how each backend maps OTLP names (OpenObserve, for one, turns dots
into underscores), and must be checked in the [preview environment](../preview.md) before they're relied on.

```promql
# A1: records per level in the window, Home Assistant core and selected integrations,
# from the Count connector example below
sum by (level) (increase(ha_log_records{service_name="{service_name}"}[{window}]))
```

```promql
# A3: messages received per topic in the window, from EMQX's OTLP metrics
sum by (topic) (increase(emqx_messages_received{topic=~"{topics}"}[{window}]))
```

A2 has no defined source: "SIEM events" are whatever the user runs (Wazuh, Suricata, CrowdSec ...). If its events
pass through a collector, the Count connector can count them by severity, and the `max_ordinal` reducer gives the
highest level seen. If not, A2 waits for the log phase.

### Making metrics from logs: the Count connector

The MVP ships a usage example, alongside the existing Vector examples under
[Examples](../../usage/examples/index.md), with a working OpenTelemetry Collector configuration that:

1. Receives Remote Logger's OTLP logs
2. Forwards them unchanged to OpenObserve
3. Counts them with the Count connector, by level and logger
4. Converts the counts from delta to cumulative and sends them to OpenObserve as metrics

```yaml
receivers:
  otlp:
    protocols:
      http:

connectors:
  count:
    logs:
      ha.log.records:
        description: Home Assistant log records, by level and logger
        conditions:
          - resource.attributes["service.name"] != nil
        attributes:
          - key: service.name
          - key: code.function.name   # Remote Logger puts the logger name here
            default_value: unknown
    # level comes from the record's severity, not an attribute: see the open questions

processors:
  deltatocumulative:
  batch:

exporters:
  otlphttp/openobserve:
    endpoint: ${env:OPENOBSERVE_OTLP_URL}
    headers:
      Authorization: ${env:OPENOBSERVE_AUTH}

service:
  pipelines:
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/openobserve, count]
    metrics/logcounts:
      receivers: [count]
      processors: [deltatocumulative, batch]
      exporters: [otlphttp/openobserve]
```

Points the example must cover:

- The Count connector emits only `Sum` metrics with **delta** temporality. Prometheus-style stores need cumulative
  counters, hence `deltatocumulative`. Whether OpenObserve handles delta sums itself is to be checked; if it does,
  the processor can go for OpenObserve.
- The connector counts by attributes, but severity is a field of the log record, not an attribute. Either a
  `transform` processor copies `severity_text` into a `level` attribute before counting, or there's one counter per
  level with an OTTL condition such as `severity_number >= SEVERITY_NUMBER_ERROR`. The example picks whichever
  works, and is tested in the preview environment.
- High-cardinality attributes (message text, entity IDs) must not be counted by, or the metrics store fills up with
  series. The logger name is fine.
- The Count connector is in Collector Contrib, not the core distribution, and is at alpha stability.
- The same result can come from Vector's `log_to_metric` transform, for users of the existing Vector examples. The
  example mentions it, and may show it if it's short.

### Time windows

- A query is evaluated at `now - delay`, and covers the `{window}` before it, which is the subentry's update
  interval. Windows neither overlap nor leave gaps, so a count is of *new* records, and the sensor's `state_class` is
  `measurement`, not `total`.
- `delay` (default 60 seconds) allows for records still in flight: Remote Logger's own batching, the collector's
  batching and conversion to cumulative, and the aggregator's ingestion. Too short undercounts; too long makes the
  sensor late.
- Updates are aligned to the clock, so a 5 minute query covers 10:00 to 10:05, not whenever Home Assistant started.
- A missed update (Home Assistant restarting) is not caught up: the sensor reports the latest window only.
- A query may use a longer range of its own (such as "SIEM alerts in the last hour") by not using `{window}`.

### Entities and events

- Each subentry is a device (`DeviceEntryType.SERVICE`) under the aggregator, with `configuration_url` set to the
  query's deep link.
- Sensors follow the Integration Quality Scale: translated names, `has_entity_name`, unavailable on failure,
  unique IDs from the entry and subentry IDs, not titles.
- With `value_per_label`, a label value seen for the first time becomes an entity on that update. One that stops
  appearing is left unavailable rather than deleted, so its history and automations survive a renamed topic.
- Attributes are capped (rows and size) so a runaway `sum by` can't blow Home Assistant's 16 KiB attribute limit or
  bloat the recorder. The full result is in diagnostics and the `query` action below.
- Events are [event entities](https://developers.home-assistant.io/docs/core/entity/event/), the current Home
  Assistant way of reporting something that happened, with `event_types` per preset (`threshold_exceeded`,
  `alert_raised`, `topic_quiet`). Whether to also fire a bus event is an open question.
- A `remote_logger.query` action (admin only, `SupportsResponse.ONLY`) runs a subentry's query, or a one-off query,
  and returns the rows, for scripts and for checking a query before making a sensor of it.

### Feedback loops

A1 counts the records that Remote Logger sends, and Remote Logger sends its own log records. A failing query logs an
error, which is sent and counted, which a short-interval A1 sensor reports. So:

- Query failures log once at `WARNING` and then at `DEBUG` until the query works again, as the quality scale's
  `log-when-unavailable` rule expects anyway.
- The A1 preset excludes `custom_components.remote_logger` by default.

### Security

- The aggregator entry should use a read-only account, separate from the ingestion credentials, where the aggregator
  supports it. The config flow says so; it can't check it.
- Queries are written by an administrator in the config flow, and run with the entry's credentials. Custom queries are
  passed to the aggregator as written: Remote Logger doesn't parse or restrict them, and doesn't need to, as the
  aggregator enforces what the account may read. Values filled in by presets (service name, topics, integrations)
  are validated against a strict pattern, so a preset can't be turned into a different query.
- Credentials and the query URL's host are redacted in diagnostics, as today. Query results may contain log content
  (log phase) or topic names, so the `query` action is admin only, like `last_log`.

## Later: log providers

The same entry, subentries, reducers and entities, with a provider per log aggregator.

### OpenObserve logs

- Queries use `POST /api/{org}/_search`, with SQL and `start_time` / `end_time` in microseconds
  ([search API](https://openobserve.ai/docs/reference/api/search/search/)), covering
  `[now - delay - interval, now - delay)`.
- Health uses OpenObserve's health endpoint.
- Adds **A4**: Synthetics needs enabling on self-hosted OpenObserve with `O2_SYNTHETICS_ENABLED`, and its result
  field names are to be confirmed.

```sql
-- A4: latest result per monitor
SELECT monitor_name, status, response_time_ms, error, max(_timestamp) AS checked
FROM "synthetics_results"
GROUP BY monitor_name, status, response_time_ms, error
```

- Adds A1 and A2 for users without a collector, querying the log streams directly:

```sql
-- A1: records per level, Home Assistant core and selected integrations
SELECT severity_text AS level, code_function_name AS logger, count(*) AS value
FROM "{stream}"
WHERE service_name = '{service_name}'
  AND (code_function_name LIKE 'homeassistant.%' OR code_function_name IN ({integrations}))
GROUP BY level, logger
```

### Other providers

| Provider | Query API | Language | Health | Notes |
|---|---|---|---|---|
| Seq | `/api/data` and `/api/events` | Seq query language | `/health` | API key auth |
| Loki | `/loki/api/v1/query` | LogQL (`count_over_time`, `sum by`) | `/ready` | Metric queries answer in the Prometheus format, so may reuse much of the PromQL provider |
| Graylog | Search / Views API | Graylog query language | `/api/system/lbstatus` | Results by aggregation |
| GreptimeDB | `/v1/sql` | SQL | `/health` | Already covered for metrics by the PromQL provider; in the [Vector + GreptimeDB example](../../usage/examples/vector_greptimedb/index.md) |

These are from the products' documentation and are to be confirmed when each provider is built.

## Phases

| Phase | What | Notes |
|---|---|---|
| 0 | B1 on the sending entries | Small, independent, useful on its own |
| 1 (MVP) | Aggregator entry, provider interface, PromQL provider (OpenObserve, GreptimeDB, generic), B2, custom queries with `single_value` and `value_per_label`, `query` action, Count connector example | Testable end to end in the preview environment, with a collector added |
| 2 | Presets A1 and A3, `sum_at_or_above` and `max_ordinal`, event entities | |
| 3 | OpenObserve log provider, A4 Synthetics, A1/A2 from logs | |
| 4+ | Other log providers | As someone needs them |

Each phase keeps test coverage above 95%, with providers tested against recorded responses and, in the preview
environment, against a real OpenObserve.

## Open Questions

1. **Scope**: one integration, or a separate aggregator integration sharing code? And does a Marketplace PromQL
   sensor already cover the MVP? (See [Scope](#scope-why-here).)
2. **`iot_class`**: the manifest allows one value, and is `local_push`. A gateway that polls is partly
   `local_polling`. Does Home Assistant's convention for mixed hubs settle this?
3. **Bus events** as well as event entities, for people whose automations use event triggers?
4. **B1 health checks**: which receivers have a usable health endpoint (Vector's API `/health` needs its API
   enabled; the OpenTelemetry Collector's needs the `health_check` extension), and is "last posting succeeded" enough
   for the rest?
5. **OpenObserve and delta sums**: does it store the Count connector's delta sums so that `increase()` works, or is
   `deltatocumulative` always needed? And how does it name OTLP metrics and labels in PromQL?
6. **Level as a label**: `transform` into an attribute, or a counter per level?
7. **A3**: are EMQX's per-topic metrics, which must be enabled per topic, among those it exports by OTLP?
8. **Query load**: should there be a minimum interval (say 1 minute) to keep a user from hammering a small
   self-hosted aggregator?
