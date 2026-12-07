---
icon: material/wrench-cog
description: How the remote logger works, and additional attributes it provides on the events.
---

# How It Works

## Sending Logs

Records are buffered in memory and sent in batches for efficiency.

* every 120 seconds
* sooner, when the buffer reaches the **Batch max size** (default 20)
* when Home Assistant stops, or the entry is unloaded or reconfigured
* when the `remote_logger.flush` action is called.

!!! note
    Syslog with `udp` is a 'fire-and-forget' connection-less protocol, so Remote Logger has no knowledge of whether the other end successfully received it. OTel is always `tcp`.

If an OTLP collector can't be reached, or rejects a batch, that batch is dropped and counted by the **Posting Errors** diagnostics sensor. Syslog messages that couldn't be sent are kept and retried on the next send. At most 10000 records are buffered; beyond that the oldest are dropped. A warning is logged once when the collector becomes unavailable, and an info message once when it can be reached again.

The diagnostic sensors are read from in-memory counters every 30 seconds.

## Additional Attributes

The following additional attributes, derived directly from the
Home Assistant log event, are provided as Syslog `STRUCTURED-DATA` attributes, or OTEL attributes.

* `code.file.path`
* `code.line.number`
* `code.function.name` (this is the `logger` value from Home Assistant)
* `exception.count`
* `exception.first_occurred`
* `exception.stacktrace`

OTEL taxonomy is used for both OTEL and Syslog since there's no standard taxonomy at this level of Syslog.

Being structured data, this additional data doesn't clutter up the log message, and is easier for log analytics database to query or chart.
