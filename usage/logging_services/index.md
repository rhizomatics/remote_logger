# Logging Services

There are a zillion possible solutions for capturing, analyzing, aggregating and storing logs. Generally a log setup requires:

- **Collector** - The thing that sits on the monitored service and sends out the logs.
- **Aggregator** - Receives logs from collectors, enriches, filters, converts formats and forwards on.
- **Store** - Typically a database that holds the logs, and any column indexes or free text search indexes
- **Analytics** - Query by SQL or similar, keyword search, graphing, counting etc

Tip

Lots of self-hostable logging services can be found at [selfh.st](https://selfh.st/apps/?tag=Logs).

## Collectors

This *Remote Logger* aims to be the best available collector for Home Assistant core.

[LogSpout Home Assistant App](https://github.com/bertbaron/hassio-addons/tree/main/logspout) is a recommended collector for HAOS, including core Home Assistant and all its Apps. It emits a slightly richer Graylog `gelf` log in JSON than than the more basic `syslog` with docker container and image info.

Tip

There is a native Python asyncio library that will collect syslog ( and netflow ) and is also tested with Remote Logger called [aio-syslog-netflow](https://github.com/johnnyh1975/aio-syslog-netflow), and the site has guidance on integrating syslog directly.

## Aggregators

There are many aggregators that will accept Syslog and OTLP (Otel Logging), some of which are open source, free for self-hosting and work well.

Some aggregators can directly consume remote logs, while others need an ingestion/transformation engine like Datadog's [Vector](https://vector.dev), [FluentD](https://www.fluentd.org) etc. These also allow logs to be pulled in, so events in HomeAssistant can be seen in the context of what's happening in HAOS Apps, docker containers, network switches, firewalls etc.

## Combinations

These suggestions are for options that are open source and free, at least for home use, and will work in Docker.

- [Vector](https://vector.dev) as the aggregator and [GreptimeDb](https://greptime.com) as the store and analytics - they are fast, lightweight, open source, customizable and run under Docker. Vector has support for OTEL logging, as well as Syslog, and has good remapping ability to fine tune each source. Its then easy to pull in logs from Docker servers, firewalls, Unifi switches, SIEM and Netflow for network analysis, or wherever else into one time-line, as well as server and network metrics. See the [examples](https://remote-logger.rhizomatics.org.uk/usage/examples/vector_greptimedb/) for a sample configuration.
- [OpenObserve](https://openobserve.ai) can do all three jobs ( aggregator, store, analytics ) for many sources, although it now recommends using Vector for Syslog. It also has a more functional log query interface, especially for people used to Splunk, and reuses the *VRL* (Vector Remap Language) for its own pipelines.

## Stores and Analytics

These two roles are often combined, and sometimes also aggegration.

## OpenObserve

Tip

One quick way to get this is to use [OpenObserve app for Home Assistant](https://github.com/Sm0by/ha-addon-openobserve), installed as a custom repo through *Settings* | *Apps*, accessed and backed up via Home Assistant.

This is one of the easiest to use, since it can accept OTel natively so doesn't need any other components, though it can work with Vector and others, and now needs Vector for Syslog. It also has a Splunk type UI to show the schema and automatically populate known values for each field to make quick filtering easier, and a dashboard feature (see [example Frigate dashboard](https://remote-logger.rhizomatics.org.uk/usage/dashboards/index.md)).

To configure the preferred OTLP logging, a few overrides are needed.

Use the built-in configuration generator in OpenObserve, as below:

OpenObserve has a non-default port, a non-default API end-point and needs additional headers.

*Remote Logger* has options to support all of these, as in this example:

For OpenObserve's default organisation and stream, that's:

| Setting            | Value                                                                |
| ------------------ | -------------------------------------------------------------------- |
| Collector port     | `5080`                                                               |
| Token type         | `raw_basic`                                                          |
| Access token       | the text after `Basic` in the `Authorization` line OpenObserve shows |
| Additional headers | `stream-name: default`                                               |
| Logs endpoint path | `/api/default/v1/logs`                                               |

Note that *Raw Basic* has been selected rather than *Basic* since the token provided by OpenObserve has already been encoded.

## GreptimeDB

Uses Vector for ingestion, and no transforms are needed when using OTLP.

```yaml
sources:
  otlp:
    type: opentelemetry
    http:
      address: 0.0.0.0:4318
    use_otlp_decoding: false
sinks:
  greptime:
    inputs:
      - "otlp.logs"
    type: "greptimedb_logs"
    endpoint: http://greptime:4000
    dbname: public
    compression: gzip
    table: logs
```
