---
icon: material/calendar-clock-outline
description: Initial configuration and tuning of Home Assistant event logging, and reference for configuration options.
---
# Event Logging

Home Assistant has a [system_log_event](https://www.home-assistant.io/integrations/system_log/#events), which Remote Logger can capture. However, it can also capture all sorts of other events on your system.

!!! tip
    There's no internal registry of Home Assistant events, each integration dreams up its own. There is an [Event Catalogue](https://homeassistant-repl.rhizomatics.org.uk/events/) maintained weekly as part of the [Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk) developer tool. It also offers an RSS feed, and a view of upcoming new events and ones being removed. It doesn't however cover the 1000s of Marketplace integrations.

### System Log Event

With *Use System Log events in place of Python root logger* on, this event has to be switched on first, as [Event Based Logging](quick_start.md#event-based-logging) shows, since it isn't fired by default. It carries only *Warning* and *Error* records. Find out more at the [System Log](https://www.home-assistant.io/integrations/system_log/) integration documentation.

*Remote Logger* will omit its own log events from the stream, to prevent the possibility of event loops. As an alternative, error stats and messages are available as [diagnostic entities and actions](../help/diagnostics.md).

## Event Settings

These are the same for both backends, OTel or Syslog.

| Setting | Default | Description |
|---------|---------|-------------|
| Use System Log events in place of Python root logger | off | Off: records are taken from Python's root logger, at or above the minimum log level. On: records come from the `system_log_event` event, which only carries warnings and errors, and needs `fire_event: true` under `system_log:` (see [Event Based Logging](quick_start.md#event-based-logging)). |
| Minimum log level | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. Only used with the root logger. |
| Home Assistant lifecycle events | off | Start, started, stop, close and final write events. |
| Home Assistant core change events | off | Components loaded, configuration and service changes, automations and scenes reloaded, area, category, device, entity, floor, label and repair registry changes, logging changes, dashboards, panels, themes and users. |
| Home Assistant core activity | off | Service calls, automations triggered, scripts started, persistent notification changes and mobile app notification actions. |
| State changes, without attributes or context | off | Each state change with its old and new state only, and logbook entries. |
| State changes | off | Each state change in full, and logbook entries. Choose only one of the two state change options. |
| Serialize event data into log body | on | Puts the event data in the log body as JSON, keeping only `entity_id`, `domain` and `service` as attributes. Off, each data field is its own attribute, so a log database may make a column for every field. Entries set up before this setting existed have it off until it's changed. |
| Custom events | (none) | Other Home Assistant event names to send, one per entry, for example `zha_event`. |
| Suppress system_log_event as event name | on | Records from the system log are sent without an event name. Turn off when using Remote Logger as a general event recorder, so all event types can be told apart. |

See [Events](../usage/events.md) for what each event group contains.
