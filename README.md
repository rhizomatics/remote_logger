![Remote Logger](https://remote-logger.rhizomatics.org.uk/assets/images/remote-logger-dark-128x128.png){ align=left }


# Remote Logger for Home Assistant

[![Rhizomatics Open Source](https://img.shields.io/badge/rhizomatics%20open%20source-lightseagreen)](https://github.com/rhizomatics) [![managed by hq](https://raw.githubusercontent.com/rhizomatics/hq/main/assets/badge-managed-by-hq.svg)](https://hq.rhizomatics.org.uk/) [![Home Assistant Marketplace][marketplacebadge]][marketplace] [![Quality scale: Platinum (self-assessed)](https://img.shields.io/badge/quality%20scale-platinum%20(self--assessed)-8a9ba8)](https://github.com/rhizomatics/remote_logger/blob/main/custom_components/remote_logger/quality_scale.yaml)

<!-- ha-marketplace:exclude-start -->
![py3.14](https://img.shields.io/badge/Python-3.14-blue)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/rhizomatics/ha_remote_logger)
![Coverage](https://raw.githubusercontent.com/rhizomatics/ha_remote_logger/refs/heads/badges/badges/coverage.svg)
![Tests](https://raw.githubusercontent.com/rhizomatics/ha_remote_logger/refs/heads/badges/badges/tests.svg)
[![Github Deploy](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/deploy.yml)
[![CodeQL](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/github-code-scanning/codeql)
[![Dependabot Updates](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/dependabot/dependabot-updates/badge.svg)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/dependabot/dependabot-updates)
<!-- ha-marketplace:exclude-end -->

<br/>

Use log aggregation and analysis tools to get a complete picture of your home automation. Remote Logger for Home Assistant listens to Home Assistant logging at source and sends structured log events to a remote Syslog or OpenTelemetry (OTLP) collector. It can also forward any other Home Assistant event, such as lifecycle events, service calls, configuration updates, state changes. Logs from Core and Marketplace Integrations are captured.

![Example OTEL Stack Trace](https://remote-logger.rhizomatics.org.uk/assets/images/otel_stack_trace.png){width=600}

Unlike many logging solutions that scrape consoles logs, Remote Logger captures events rather than raw lines, tapping into either the root Python logger or the `system_log_event` Event fired by Home Assistant. This preserves the **full structure so multi-line logs and stacktraces are preserved as single log entries**, utilizes the Home Assistant logic to **tie exceptions back to source code lines**, and will capture script names, line numbers and versions properly. So what might be 20 lines of stacktrace in a scraped log is a single event with Remote Logger.

!!! note inline end "Home Assistant Apps"
    Logs from Home Assistant OS *Apps* (previously known as 'add-ins'), HAOS itself or the HA Supervisor aren't available to be captured, so require an alternative solution. Bert Baron's [LogSpout Home Assistant App](https://github.com/bertbaron/hassio-addons/tree/main/logspout) works well for this, and can be used in combination with *Remote Logger* so that Home Assistant has good structured logs, and everything else is at least logged.

Since it uses Syslog and OTLP it can easily fit into a complete self-hosted logging approach, where  practically everything in your environment, including SIEM cybersecurity logs from firewalls, Unifi networking, Docker logs, MQTT messages etc is collected in one place, cleaned up and enriched where needed, then available for queries and analytics. This is not only convenient for finding things, it allows easy correlation of related events, such as a network changes impacting an API, and is a superpower for agents doing sysadmin or application debug. See the section on [logging services](https://remote-logger.rhizomatics.org.uk/usage/logging_services/) for suggestions if you're not familiar with these.

*Remote Logger* can log **any Home Assistant event**, and to make it easier, offers built-in categorization of common events, so you can quickly select the ones of value and minimize noisy ones. It will also enrich the core events, in order to create a more readable message. Find out more in the [Events](https://remote-logger.rhizomatics.org.uk/usage/events/) guidance.

To install and set it up, see the [Quick Start](https://remote-logger.rhizomatics.org.uk/configuration/quick_start/).

Translations are available for Dutch, English, French, German, Hindi, Italian, Japanese, Polish, Portuguese, Simplified Mandarin and Spanish.

![Home Assistant Events in OpenObserve](https://remote-logger.rhizomatics.org.uk/assets/images/ha_events_in_openobserve.png){width=720}



##  Rhizomatics Open Source for Home Assistant

### Home Assistant Marketplace
- [Appliance AutoNotify](https://appliance-autonotify.rhizomatics.org.uk) - Live activities on your phone for dishwashers, robot vacuums, power monitors etc with no config, no YAML, no blueprints, no automations.
- [Auto Arm](https://autoarm.rhizomatics.org.uk) - Automatically arm and disarm Home Assistant alarm control panels using physical buttons, presence, calendars, sun and more. Integrates with Frigate profiles.
- [Camera AutoNotify](https://camera-autonotify.rhizomatics.org.uk) - Instant notifications for Frigate (and other camera systems coming) with no config, no blueprints, no YAML, no automations.
- [Supernotify](https://supernotify.rhizomatics.org.uk) - Unified notification for easy multi-channel messaging, including powerful chime and security camera integration.


### Python / Docker

- [Anpr2MQTT](https://anpr2mqtt.rhizomatics.org.uk) - Integrate with ANPR/ALPR licence plate cameras via file system (NAS/FTP) to MQTT with optional image analysis and UK DVLA integration.
- [Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk) - Python REPL for direct internal API and SQL access for Home Assistant development and data exploration.
- [Updates2MQTT](https://updates2mqtt.rhizomatics.org.uk) - Automatically notify via MQTT on Docker image updates, with advanced handling to extract versions and release notes from images, and option to remotely pull and restart containers from Home Assistant. Also available on [PyPI](https://pypi.org/project/updates2mqtt/)

[marketplace]: https://www.home-assistant.io/integrations/marketplace
[marketplacebadge]: https://img.shields.io/badge/Home%20Assistant-Marketplace-blue.svg
