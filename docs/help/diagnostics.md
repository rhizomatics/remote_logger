---
icon: material/stethoscope
description: Home Assistant entities and actions provided to monitor the health and performance of Remote Logger.
---



## Diagnostic Entities

Home Assistant sensors are created and updated to monitor log activity, plus any errors either generating log messages or posting them to remote servers. The **Log Events** and **Postings** counters change on most updates, so they are disabled by default; enable them on the Remote Logger device if you want them.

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
buffers and show the last payload posted.

![Diagnostic Entities](../assets/images/diagnostic_entities.png){width=480}

![Event Counter Sensor](../assets/images/events_counter_sensor.png){width=480}
