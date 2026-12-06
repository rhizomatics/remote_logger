---
icon: material/flask-outline
title: Preview Environment
description: Home Assistant running this checkout's Remote Logger, sending to an OpenObserve of its own, for UI testing and previews
---
# Preview Environment

A Home Assistant running this checkout's Remote Logger, with an [OpenObserve](https://openobserve.ai) to send its
logs to, for trying out the UI, previewing changes, and checking behaviour on a real instance, by hand or by an AI
agent using [ha-repl](https://homeassistant-repl.rhizomatics.org.uk). It's a compose file, run with Docker, or
podman with `COMPOSE="podman compose"`.

## Starting

```bash
mise run preview-start
```

The first start seeds it, once Home Assistant is up, which takes a minute or so: `preview/compose.sh logs seed` says
when it's done. Then log in at http://localhost:9124 as `alice`, the admin, or `bob`, both with the password
`preview`. Later starts leave it as it is.

Seeding adds Remote Logger with an OTLP destination, the preview's OpenObserve, sending Home Assistant's logs,
lifecycle events, core activity and state changes. Its **Web query URL** is OpenObserve's logs page, at
http://localhost:5080, where the user is `preview@example.com` with the password `Preview-logs-1`. The `demo`
integration gives it entities that change, for events to log.

Remote Logger is mounted read-only from the checkout, so restart the container to pick up code changes.
`mise run preview-stop` stops it, keeping its state for next time.

| Environment variable | Default     | Picks                                                                            |
|----------------------|-------------|----------------------------------------------------------------------------------|
| `HA_VERSION`         | `stable`    | The Home Assistant image tag, e.g. `2026.6` for the oldest supported             |
| `HA_PORT`            | `9124`      | The port Home Assistant is on                                                    |
| `OPENOBSERVE_PORT`   | `5080`      | The port OpenObserve is on                                                       |
| `OPENOBSERVE_VERSION`| `latest`    | The OpenObserve image tag                                                        |
| `PREVIEW_HOST`       | `localhost` | The name or address a browser reaches the preview by, for the web query URL      |
| `HA_REPL_VERSION`    | `1.0.3`     | The `ha_repl_server` release                                                     |
| `COMPOSE`            | `docker compose` | The compose command, e.g. `podman compose`                                  |

## Starting Again

```bash
mise run preview-clean      # stop it, and delete its Home Assistant and OpenObserve state
mise run preview-rebuild    # the same, then pull the latest images and seed a fresh preview
```

## ha-repl

The preview runs the `ha_repl_server` component, installed from its GitHub release when the container starts, so
the live and exec modes of ha-repl, and an agent using them, reach the running preview. Seeding leaves a long-lived
token for `alice` in `preview/homeassistant/.preview_token`. Name the preview as a server in
`~/.config/ha-repl/config.toml` with it:

```toml
[servers.remote-logger-preview]
url = "http://localhost:9124"
token_command = "cat /path/to/remote_logger/preview/homeassistant/.preview_token"
```
