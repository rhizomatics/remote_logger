---
icon: material/flask-outline
title: Preview Environment
description: Home Assistant running this checkout's Remote Logger, sending to an OpenObserve beside it, for UI testing and previews
---
# Preview Environment

A Home Assistant running this checkout's Remote Logger, sending to an [OpenObserve](https://openobserve.ai) of its
own, for trying out the UI, previewing changes, and checking behaviour on a real instance, by hand or by an AI
agent using [ha-repl](https://homeassistant-repl.rhizomatics.org.uk).

It's a single [Incus](https://linuxcontainers.org/incus/) **OCI** instance, `remote-logger-preview`, in a
[preview slot](https://hq.rhizomatics.org.uk/capabilities/incus/usage/#previews), running the official
`ghcr.io/home-assistant/home-assistant` image directly - no `docker compose`, no nested container. This checkout's
`custom_components/remote_logger` is git-cloned into the instance and symlinked into Home Assistant's
`/config/custom_components`, and `ha_repl_server` is installed beside it. OpenObserve runs in the same instance, as a
second service of the image's own supervisor, and its logs go when the preview does.

## Starting

```bash
mise run preview-start          # creates and seeds the preview, or starts the one there is
mise run preview-start --open   # the same, then open Home Assistant in the browser once it's seeded
```

`mise run preview-open` opens it at any time, and `preview-branch` takes `--open` too.

Seeding (`preview/seed.py`, run again on every `preview-start` - it does nothing once already seeded)
finishes onboarding with `alice` as owner, adds `bob` as a user, both with the password `preview`, then
adds Remote Logger with an OTLP destination: the preview's OpenObserve, with its logs page as the web query
URL. The `demo` integration gives it entities that change, for events to log. Seeding prints the address of the
logs page; log in there as `preview@example.com`, password `Preview-logs-1`.

Remote Logger is a symlink into this checkout's own clone inside the instance, so a restart of the
instance (not the whole container - just `incus restart`) picks up code changes once pushed.

Which server it runs on, and its addresses, depend on which preview slot was free. To print them again:

```bash
mise run preview-slot url remote-logger-preview                 # Home Assistant
mise run preview-slot url remote-logger-preview --service web   # OpenObserve
```

A preview takes one of a few slots, and 2 GiB of memory, so delete it when you've finished: `mise run preview-stop`.
It's marked to expire after a week.

| Environment variable | Default                 | Picks                                                             |
|----------------------|-------------------------|-------------------------------------------------------------------|
| `HA_REPL_VERSION`    | `1.5.1`                 | The `ha_repl_server` release, used only by `preview/provision.sh` |
| `PREVIEW_INSTANCE`   | `remote-logger-preview` | The Incus instance name, for running more than one preview        |

## Starting Again

```bash
mise run preview-clean      # delete Home Assistant's state, keeping the components and the logs
mise run preview-rebuild    # recreate the instance from scratch and seed a fresh preview
mise run preview-stop       # delete it, freeing its slot
```

## On an Incus Server

The tasks need Incus and its [preview slots](https://hq.rhizomatics.org.uk/capabilities/incus/setup/#4-preview-slots-optional)
set up on this machine, and no repo names a server. They use these, in `preview/`:

- `provision.sh` creates the instance: the Home Assistant image, the clone, the `remote_logger` symlink, `ha_repl_server`
  and OpenObserve. `preview-start` runs it when there's no preview, and `preview-rebuild` every time.
- `openobserve.sh` runs inside the instance, and installs a pinned release of OpenObserve, checked by its SHA-256. To move to
  another release, change both there. Its caches are kept small: it uses about 400 MB.
- `remote.sh` runs a command in the preview's checkout, `/opt/remote_logger`. `preview-branch` uses it to check out the branch
  you're on, as last pushed.

## ha-repl

The preview runs the `ha_repl_server` component, so the live and exec modes of ha-repl, and an agent using
them, reach the running preview. Seeding leaves a long-lived token for `alice` in
`/opt/remote_logger/preview/homeassistant/.preview_token` inside the instance. Name the preview as a server
in `~/.config/ha-repl/config.toml` with it:

```toml
[servers.remote-logger-preview]
url = "http://<the address preview-start prints>"
token_command = "incus file pull <remote>:remote-logger-preview/opt/remote_logger/preview/homeassistant/.preview_token -"
```

`mise run preview-slot where remote-logger-preview` prints the `<remote>:remote-logger-preview` part. Both can change when
the preview is recreated.
