---
icon: material/view-dashboard-outline
description: Examples of using OpenObserve Dashboards from OTEL logs and metrics, with a working Frigate example.
---

# Dashboards

These examples are from OpenObserve, using the Frigate configuration described at [Debugging Frigate](./frigate.md).

!!! tip
    These examples all have a classic RRD type multi-horizon set of charts - a one hour, one day, one week view. This makes it much easier to spot patterns, and avoid being misled by what looks like a large spike in past hour which is comparatively small when looking in a larger context.

The source for this dashboard is [openobserve_frigate.json](examples/dashboards/openobserve_frigate.md) JSON that can be imported directly into OpenObserve. See [Manage Dashboards](https://openobserve.ai/docs/user-guide/analytics/dashboards/manage-dashboards/) in the OpenObserve documentation for more information.

## Errors and Events

This tab shows recent reviews and events, plus tracks error lines from logs.

![Frigate Errors and Events Dashboard](../assets/images/openobserve_dashboard_frigate_default.png)

## MQTT

This tab focuses on MQTT - total traffic and event type.

![Frigate MQTT Dashboard](../assets/images/openobserve_dashboard_frigate_mqtt.png)
