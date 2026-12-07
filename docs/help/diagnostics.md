---
icon: material/stethoscope
description: Home Assistant entities and actions provided to monitor the health and performance of Remote Logger.
---



## Diagnostic Entities

Home Assistant sensors are created and updated to monitor log activity, plus any errors either generating log messages or posting them to remote servers. The **Log Events** and **Postings** counters change on most updates, so they are disabled by default; enable them on the Remote Logger device if you want them.

If logs don't arrive, see [Troubleshooting](troubleshooting.md), which also lists the known limitations.

## Diagnostic Actions

Home Assistant actions are supported to send a test event, force flush the log
buffers and show the last payload posted.

![Diagnostic Entities](../assets/images/diagnostic_entities.png){width=480}

![Event Counter Sensor](../assets/images/events_counter_sensor.png){width=480}
