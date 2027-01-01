---
icon: material/stethoscope
description: Home Assistant entities and actions provided to monitor the health and performance of Remote Logger.
---

# Diagnostics

## Diagnostic Entities

Home Assistant sensors are created and updated to monitor log activity, plus any errors either generating log messages or posting them to remote servers. The **Log Events** and **Postings** counters change on most updates, so they are disabled by default; enable them on the Remote Logger device if you want them.

| Sensor | Enabled by default | Counts | Attributes |
|--------|--------------------|--------|------------|
| Formatting Errors | Yes | Records that couldn't be turned into a log message | `last_error_time`, `last_error_message` |
| Posting Errors | Yes | Failed or rejected sends to the collector or Syslog server | `last_error_time`, `last_error_message` |
| Log Events | No | Records and events taken in | `last_event_time` |
| Postings | No | Batches sent | `last_posting_time` |

Each sensor also has a `query_url` attribute when the entry has a [Web query URL](../configuration/quick_start.md#web-query-url).

If logs don't arrive, see [Troubleshooting](troubleshooting.md), which also lists the known limitations.

## System Information

Remote Logger has a section in Home Assistant's **System information**, under **Settings** > **System** > **Repairs**, then **System information** from the top right menu:

| Item                                   | Shows                                                                                                                       |
|----------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| Log destinations                       | How many Remote Logger entries are enabled                                                                                  |
| Endpoints reachable                    | `ok` if every entry is loaded and its last send reached the collector or Syslog server, otherwise `unreachable`             |
| Posted without errors in the last hour | `ok` unless sending to any destination failed in the last hour, including being rejected by the collector                   |

These come from what happened on the last send, every 120 seconds at most while there are records, and no new connection is made to check. Syslog over UDP can't tell whether the server received anything, so it shows `ok` unless the send itself fails.

## Diagnostic Actions

Home Assistant actions are supported to send a test event, force flush the log
buffers and show the last payload posted. Who can call each one is in [Cyber Security](security.md#actions).

| Action | Fields | What it does |
|--------|--------|--------------|
| `remote_logger.send_log` | `event` (required), `message` (required), `level` (`DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`, default `INFO`), `attributes` (optional key-value pairs) | Adds a log record to every loaded entry, sent with the next batch |
| `remote_logger.flush` | none | Sends every entry's buffered records now |
| `remote_logger.last_log` | `config_entry_id` (required) | Returns the last payload the entry sent, as a response |

For example, to send a test record and then send it straight away:

```yaml
action: remote_logger.send_log
data:
  event: remote_logger_test
  message: Test record from Home Assistant
  level: WARNING
  attributes:
    source: developer_tools
```

```yaml
action: remote_logger.flush
```

![Diagnostic Entities](../assets/images/diagnostic_entities.png){width=480}

![Event Counter Sensor](../assets/images/events_counter_sensor.png){width=480}
