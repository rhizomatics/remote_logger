---
icon: material/flask-outline
title: Preview Environment
description: Home Assistant running this checkout's Remote Logger, sending to an OpenObserve of its own, for UI testing and previews
---
# Preview Environment

A Home Assistant running this checkout's Remote Logger, with an [OpenObserve](https://openobserve.ai) to send its
logs to, for trying out the UI, previewing changes, and checking behaviour on a real instance, by hand or by an AI
agent using [ha-repl](https://homeassistant-repl.rhizomatics.org.uk).

It's a compose file, `preview/compose.yaml`, run by `preview/compose.sh` with `$COMPOSE`: `docker compose` unless
set, or `podman compose`. The `mise` tasks run it in an [Incus](https://linuxcontainers.org/incus/) system
container instead, for dev machines with no container runtime of their own. See [On an Incus Server](#on-an-incus-server).

## Starting

```bash
mise run preview-start          # in the Incus container
mise run preview-start --open   # the same, then open Home Assistant in the browser once it's seeded
preview/compose.sh up -d        # or here, with Docker or podman
```

`mise run preview-open` opens it at any time, and `preview-branch` and `preview-rebuild` take `--open` too.

The first start seeds it, once Home Assistant is up, which takes a minute or so: `preview/compose.sh logs seed` says
when it's done. Then log in to Home Assistant on port 9124 as `alice`, the admin, or `bob`, both with the password
`preview`. Later starts leave it as it is.

Seeding adds Remote Logger with an OTLP destination, the preview's OpenObserve, sending Home Assistant's logs,
lifecycle events, core activity and state changes. Its **Web query URL** is OpenObserve's logs page, on port 5080,
where the user is `preview@example.com` with the password `Preview-logs-1`. The `demo` integration gives it entities
that change, for events to log.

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

## On an Incus Server

`preview/remote.sh` runs a command in the preview's checkout, `/opt/remote_logger`, in an Incus system container,
`remote-logger-preview` unless `PREVIEW_INSTANCE` names another, on the `incus` client's default remote. The
`preview-*` tasks use it, and `mise run preview-branch` checks out the branch you're on, as last pushed, and
restarts the preview with it.

The container is Debian 13 with nesting, so podman can run inside it, and proxy devices putting its ports on the
server's address:

```bash
incus launch images:debian/13 remote-logger-preview -c security.nesting=true
incus config device add remote-logger-preview ha9124 proxy listen=tcp:0.0.0.0:9124 connect=tcp:127.0.0.1:9124
incus config device add remote-logger-preview oo5080 proxy listen=tcp:0.0.0.0:5080 connect=tcp:127.0.0.1:5080
incus exec remote-logger-preview -- bash -c 'apt-get update && apt-get install -y --no-install-recommends \
  podman docker-compose aardvark-dns nftables netavark git ca-certificates python3 \
  && systemctl enable --now podman.socket \
  && git clone https://github.com/rhizomatics/remote_logger.git /opt/remote_logger'
```

Then add to its `/etc/environment`:

```bash
COMPOSE="podman compose"
DOCKER_HOST=unix:///run/podman/podman.sock
PREVIEW_HOST=<the server's name or address, as a browser reaches it>
```

A `--no-install-recommends` podman leaves out `aardvark-dns` and `nftables`, without which the containers can't
reach each other by name.

## ha-repl

The preview runs the `ha_repl_server` component, installed from its GitHub release when the container starts, so
the live and exec modes of ha-repl, and an agent using them, reach the running preview. Seeding leaves a long-lived
token for `alice` in `preview/homeassistant/.preview_token`. Name the preview as a server in
`~/.config/ha-repl/config.toml` with it, here for the Incus container:

```toml
[servers.remote-logger-preview]
url = "http://<the server's address>:9124"
token_command = "incus file pull remote-logger-preview/opt/remote_logger/preview/homeassistant/.preview_token -"
```
