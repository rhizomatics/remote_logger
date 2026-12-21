---
icon: material/road-variant
description: Future plans and ideas for Remote Logger
---

# Roadmap

## Otel

May add metrics and traces

## Other Log Formats

- `gelf` (Graylog) - simple JSON, with option to reuse otel taxonomy as `_` prefixed fields. Most of the work in the chunking support
- EWMM for syslog

## Log Aggregator Gateway

Read back from the log aggregator as well as send to it: scheduled PromQL metric queries as sensors and events, with
an example of counting logs into metrics with the OpenTelemetry Collector, then log queries starting with OpenObserve,
and health binary sensors for the log pipeline ([RFC0001](../developer/rfcs/0001-log_aggregator_gateway.md))

## Home Assistant

[Recent architecture discussion](https://github.com/home-assistant/architecture/discussions/1438) about bringing in OTel to HASS core

## Documentation

Blog post on home log aggregation, published on Home Tech Projects substack
