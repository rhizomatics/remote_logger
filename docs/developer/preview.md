---
icon: material/flask-outline
title: Preview Environment
description: Home Assistant running this checkout's Remote Logger, sending to a shared OpenObserve, for UI testing and previews
---
# Preview Environment

A Home Assistant running this checkout's Remote Logger, sending to a shared
[OpenObserve](https://openobserve.ai) on devenv1, for trying out the UI, previewing changes, and checking
behaviour on a real instance, by hand or by an AI agent using [ha-repl](https://homeassistant-repl.rhizomatics.org.uk).

It's a single [Incus](https://linuxcontainers.org/incus/) **OCI** instance, `remote-logger-preview`,
running the official `ghcr.io/home-assistant/home-assistant` image directly - no `docker compose`, no
nested container. This checkout's `custom_components/remote_logger` is git-cloned into the instance and
symlinked into Home Assistant's `/config/custom_components`; `ha_repl_server` is installed the same way
the compose-based preview used to, just as a one-shot step run with `incus exec` instead of a compose
service with `depends_on`. OpenObserve is **not** part of this instance - it's a separate, shared `incus`
instance (`openobserve`, port 5080) that any product's preview or test environment can send logs to, so
only one copy of it runs on devenv1.

## Starting

```bash
mise run preview-start          # starts the instance (a no-op if already running) and seeds it
mise run preview-start --open   # the same, then open Home Assistant in the browser once it's seeded
```

`mise run preview-open` opens it at any time, and `preview-branch` takes `--open` too.

Seeding (`preview/seed.py`, run again on every `preview-start` - it does nothing once already seeded)
finishes onboarding with `alice` as owner, adds `bob` as a user, both with the password `preview`, then
adds Remote Logger with an OTLP destination: the shared OpenObserve, with its logs page as the web query
URL. The `demo` integration gives it entities that change, for events to log. Log in to Home Assistant on
port 9124.

Remote Logger is a symlink into this checkout's own clone inside the instance, so a restart of the
instance (not the whole container - just `incus restart`) picks up code changes once pushed.

| Environment variable | Default                            | Picks                                                               |
|-----------------------|-------------------------------------|----------------------------------------------------------------------|
| `HA_PORT`             | `9124`                              | The port Home Assistant is on                                       |
| `OPENOBSERVE_PORT`    | `5080`                              | The shared OpenObserve's port                                       |
| `PREVIEW_HOST`        | `devenv1.lab.barrsofcloak.org`      | The name or address a browser reaches the preview by                |
| `HA_REPL_VERSION`     | `1.0.3`                             | The `ha_repl_server` release, used only by `preview/provision.sh`   |
| `PREVIEW_INSTANCE`    | `remote-logger-preview`             | The Incus instance name, for running more than one preview          |

## Starting Again

```bash
mise run preview-clean      # delete Home Assistant's state, keeping Remote Logger and ha_repl_server
mise run preview-rebuild    # recreate the instance from scratch and seed a fresh preview
```

## On an Incus Server

`preview/remote.sh` runs a command in the preview's checkout, `/opt/remote_logger`, inside
`remote-logger-preview` (`PREVIEW_INSTANCE` names another), on the `incus` client's default remote. The
`preview-branch` task uses it to check out the branch you're on, as last pushed, and restart the preview
with it.

`preview/provision.sh` creates the instance from scratch - the Home Assistant image, this checkout's
clone, the `remote_logger` symlink, and `ha_repl_server` - run once by hand, or by `mise run
preview-rebuild`:

```bash
preview/provision.sh
```

No podman, no `docker compose`: it's one real service (Home Assistant), so there's no multi-container
ordering to justify compose's extra layer here. OpenObserve, which used to be a second compose service, is
instead the shared `openobserve` instance - set up once, for every preview that wants it:

```bash
incus launch ecr:zinclabs/openobserve:latest openobserve -c boot.autostart=true
incus config set openobserve environment.ZO_ROOT_USER_EMAIL=preview@example.com
incus config set openobserve environment.ZO_ROOT_USER_PASSWORD=Preview-logs-1
incus config set openobserve environment.ZO_DATA_DIR=/data
incus config set openobserve environment.RUST_LOG=warn
incus config device add openobserve oo5080 proxy listen=tcp:0.0.0.0:5080 connect=tcp:127.0.0.1:5080
```

Incus's managed bridge network resolves other instances by name (`openobserve`, or `openobserve.incus`),
which is how `preview/seed.py`'s hardcoded OpenObserve host (`"host": "openobserve"`, left over from when
that name resolved via compose's own embedded DNS instead) still works unchanged.

`ecr:` and `ghcr:` are Incus's built-in OCI remotes for `public.ecr.aws` and `ghcr.io` - not every registry
has one; `incus remote add <name> <url> --protocol oci --public` adds another.

## ha-repl

The preview runs the `ha_repl_server` component, so the live and exec modes of ha-repl, and an agent using
them, reach the running preview. Seeding leaves a long-lived token for `alice` in
`/opt/remote_logger/preview/homeassistant/.preview_token` inside the instance. Name the preview as a server
in `~/.config/ha-repl/config.toml` with it:

```toml
[servers.remote-logger-preview]
url = "http://<the server's address>:9124"
token_command = "incus file pull remote-logger-preview/opt/remote_logger/preview/homeassistant/.preview_token -"
```
