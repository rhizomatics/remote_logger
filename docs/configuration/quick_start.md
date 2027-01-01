---
title: Quick Start
icon: material/rocket-launch
description: Quickly install and get operational
---

## Installation

Install **Remote Logger** from the [Home Assistant Marketplace][marketplace]:
- Go to **Settings → Marketplace** and search for **Remote Logger**.
- Before Home Assistant 2026.11, install it from [HACS](https://www.hacs.xyz/docs/use/) instead.

Remote Logger needs Home Assistant 2026.7.0 or later.

The integration installs using the Home Assistant integrations page, and has **no YAML configuration**. Every setting is described in these [Configuration](./index.md) pages.

![Choose Integration](../assets/images/config_choose.png){width=400}

!!! tip "Choosing a Log Format"

    If you're not sure about which log format to choose, *Open Telemetry* (*aka* **OTEL Logging**, *aka* **OTLP**) is the best if you have a modern logging service that can handle it. It has the richest format, for example knows how to hold a multi-line stacktrace attached to a log message, and generally requires minimal configuration.
    *Syslog* is the best choice if the back end logging is more primitive, since it has been around since the dawn of time, although is much more semantically limited.


## Configuration

Remote Logger is set up from **Settings** > **Devices & services** > **Add integration**. There is no YAML configuration. The settings come in two groups:

* **Connection settings** say where logs go. They are asked for when the entry is added, and changed later with **Reconfigure** on the entry's menu. A test log record is sent to check them before they are saved.
* **Event settings** say what is sent. They are asked for after the connection settings, and changed later with **Configure**.

## End Points

Add an endpoint for your logging service, such as Graylog, OpenObserve, Vector etc. These require a IP address or host name and port. There's more info on each of them at [Open Telemetry Configuration](./otel.md) and [Syslog Configuration](./syslog.md).

## Changing Settings Later

To change where logs are sent (host, port, TLS, token, headers and the other connection settings), open the entry on the integration's page and choose **Reconfigure**. The **Configure** button covers the log level and which Home Assistant events are forwarded.

## Other Connections Settings

### Web Query URL

The optional web query URL is where you go to search the logs, rather than where they're sent. It must be a full `http://` or `https://` address. Home Assistant shows it as the **Visit** link on the entry's device page, and adds it as the `query_url` attribute of each of the entry's sensors, for dashboards and templates. A Markdown card, for example:

```yaml
type: markdown
content: >-
  [Search the logs]({{ state_attr('sensor.otlp_localhost_4318_remote_logger_posting_errors', 'query_url') }})
```

![Visit Link](../assets/images/visit_link.png)

### Event Based Logging

If choosing event based logging over the Python root logger, then the Home Assistant [System Log](https://www.home-assistant.io/integrations/system_log/) integration needs a YAML change to enable event forwarding for `system_log_event`. This is not required if using the default Python root logger approach.

```yaml title="Home Assistant Configuration"
system_log:
    fire_event: true
```

!!! question
    Why would you want to use System Log events?
    The main reason might be because its the 'official' API and doesn't involve direct access to Python loggers. It is however limited in the log levels it will produce, whereas using the Python loggers you can send DEBUG level if needed to your log aggregator while Home Assistant itself is logging at INFO.

## Choosing Transport Types

Syslog offers a choice of `udp` for best performance vs `tcp` for more reliable delivery. If in doubt choose `udp`, unless your back-end service insists on `tcp` or is on a different LAN.

OTel has a choice of `protobuf` for best performance vs `json` for most flexibility, choose `protobuf` by default if you have the choice. Some OTel services support `gRPC` as an alternative to `http`, however Remote Logger is limited to `http`.

Both logging types offer `tls` encrypted transport, which will require certificates to be set up and maintained.

[marketplace]: https://www.home-assistant.io/integrations/marketplace
