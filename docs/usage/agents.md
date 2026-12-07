---
icon: material/key-chain-variant
title: Log Access for Agents
description: Give an AI agent such as Claude read access to your logs, Home Assistant and MQTT for a task, through a lease you open, and choose what to send so it can find problems
---
# Log Access for Agents

An AI agent, such as Claude Code, can find a problem across Home Assistant, MQTT and the logs of everything around them much faster than by hand, if it can search them itself. Give it a search over everything Remote Logger and Vector collect, and it can match a Home Assistant error to the device message and the container log line from the same second, then suggest the fix.

Those logs are also a record of your home: who was in, when doors opened, what the cameras saw. They can hold
secrets too, such as a camera's RTSP address with its password in go2rtc's log lines. This page is one way to give an agent access while you stay in control of it:

- **Its own accounts**: each service has an account made for agents, read-only where the service allows it. An
  OpenObserve user of its own, a non-admin Home Assistant user, an MQTT user that can only subscribe
- **No secrets in its environment**: the accounts' passwords and tokens are kept encrypted, and nothing can read them
  until you open a lease, in your own terminal, with a passphrase. The lease ends by itself after an hour, or sooner
  when it's not used
- **Redacted output**: the agent runs commands with a service's secrets, and their values are removed from what it
  sees
- **Changes only when asked**: the agent reads, and suggests changes to config, rather than making them on your
  live install

If a test or development instance will do for the task, give the agent that instead.

## Setting Up a Lease

This uses [fnox](https://github.com/jdx/fnox) to keep the secrets, encrypted with [age](https://age-encryption.org),
and [mise](https://mise.jdx.dev) tasks to open and use a lease. Both are in your home directory, outside every git
repository, so no project carries a secret.

1. Make a passphrase-protected age key for production, `~/.config/fnox/prod-key.age`
2. Add a profile to fnox's config for each service, with the agent account's details
3. Add the lease tasks to your global mise config

??? example "fnox config"

    ```toml
    --8<-- "examples/agent_access/fnox.toml"
    ```

??? example "mise lease tasks"

    ```toml
    --8<-- "examples/agent_access/mise-tasks.toml"
    ```

Then, for a task:

```bash
mise run lease-start openobserve hass     # you, in your own terminal: asks for the passphrase
mise run -q lease-status                  # what's open, and which secrets were read, by name only
mise run -q prod-run openobserve -- <command>    # the agent, while the lease is open
mise run lease-end                        # you, or the agent once the task is done
```

`prod-run` gives the command that one service's secrets as environment variables. A search of OpenObserve, for
example, with the query in a file:

```bash
mise run -q prod-run openobserve -- bash -c 'curl -s -u "$OPENOBSERVE_USER:$OPENOBSERVE_PASSWORD" \
  -H "Content-Type: application/json" -d @query.json "$OPENOBSERVE_URL/api/$OPENOBSERVE_ORG_ID/_search"'
```

```json
{"query": {"sql": "SELECT _timestamp, body FROM \"default\" WHERE service_name = 'frigate' ORDER BY _timestamp DESC",
           "start_time": 1765000000000000, "end_time": 1765003600000000, "size": 100}}
```

The single quotes around `bash -c` matter: the variables are filled in by `prod-run`, not by the agent's shell.
For Home Assistant itself, [Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk) gives the agent
entity states, the recorder database and the live API, and can take its token from the lease in the same way.

### Telling the Agent

Put the rules where the agent reads them every session, such as `~/.claude/CLAUDE.md` for Claude Code, or a
project's `AGENTS.md`:

```markdown
## Production: Home Assistant, OpenObserve, MQTT

Reached only when I ask in this session, through a lease I open.

- `mise run -q lease-status` shows what lease is open
- `mise run -q prod-run <service> -- <command>` runs a command with that service's secrets, output redacted
- With no lease, ask me to run `mise run lease-start <service>`. Never open one, or read secrets with fnox
- Addresses are only in fnox: name the key, such as `HASS_URL`, never the address, in anything you write

OpenObserve's `default` stream has Home Assistant's logs and events (`service_name` `homeassistant.core`), Frigate's
logs and MQTT messages (`service_name` `frigate`, `log_type` for each kind of message), and Docker and syslog from
the rest of the network.
```

The last part saves the agent working out where things are each time. Say what's in your own log store.

If the agent runs in a sandbox that limits the network, allow the hosts it needs for the task only, and take them
away after.

## What to Send

An agent can only find what was recorded, and searches faster when each record says what it's about.

!!! tip
    OpenTelemetry doesn't stop at logs - it can handle metrics and traces, and compatible logging stores / analytics like OpenObserve will accept these. One example in Home Assistant is using the EMQX OTel metrics support to get messaging statistics, or it could be CPU, network traffic etc (though this may take a lot more space and compute power to store usably).

### Home Assistant

In Remote Logger's [event settings](../configuration/events.md#event-settings):

- **Minimum log level** of `INFO` puts start-up, reconnect and retry messages around each error, which often explain
  it. Use `WARNING` if the volume is too much for your log store
- **Home Assistant lifecycle events**, so a restart is seen as one, not as everything going wrong at once
- **Home Assistant core activity**: which automations ran and which actions they called, the answer to *why did that
  happen?*
- **State changes, without attributes or context**: a timeline of every entity, small enough to keep. Turn on the
  full state changes only while looking into something that needs the attributes, since they make a field for each
- **Serialize event data into log body**: each event's data as JSON in its body, which an agent reads as easily as
  separate fields, without a field in the log store for every attribute name
- **Custom events** for integrations that fire their own, such as `zha_event`

See [Event Logging](events.md) for what each setting sends.

### MQTT

Devices and services that talk over MQTT, such as Frigate or Zigbee2MQTT, say more there than in their own logs.
With Vector subscribed to the broker:

- Subscribe to topics that explain behaviour, such as events, availability and state changes, and leave out
  frequent telemetry that adds little
- Copy across only the fields worth searching by, rather than merging the whole payload into the record, and keep
  any nested object as one JSON field, so the log store doesn't gain a column for every member. See
  [A Column per Field, Not per Camera](frigate.md#a-column-per-field-not-per-camera)
- Give each record a `service_name`, a `log_type` for the kind of message, a short readable `body`, and the message's
  own time, as the [MQTT remap](examples/vector_openobserve/mqtt_to_json.md) does for Frigate
- Keep messages the remap couldn't handle in a file, to see what it's missing

An MQTT account for the agent, allowed only to subscribe, lets it read what's live too, such as the retained
messages saying what's online:

```bash
mise run -q prod-run mqtt -- bash -c \
  'mosquitto_sub -h "$MQTT_HOST" -p "$MQTT_PORT" -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t "frigate/#" -v -W 10'
```

## Fixing Frigate

[Debugging Frigate](frigate.md) sets up the three sources a Frigate problem shows in: Home Assistant, Frigate's
MQTT messages and Frigate's own logs. With those, and a lease on OpenObserve and Frigate, an agent can work through a
fault much as you would, only faster:

1. **When**: you describe the symptom, such as *the back yard camera keeps going offline*. The agent finds when,
   from the camera entity going `unavailable` in Home Assistant, or the camera's `camera_fps` dropping to 0 in
   `frigate/stats`
2. **Why**: it reads Frigate's log lines from those minutes: ffmpeg failing to read the stream, the watchdog restarting
   it, go2rtc unable to reach the camera, a hardware acceleration error on every camera at once, or the detector
   falling behind as `skipped_fps` climbs
3. **The config**: it reads Frigate's config from Frigate's API, `/api/config`, in which Frigate leaves out the
   MQTT, ONVIF and go2rtc passwords, and finds the setting behind the fault
4. **The fix**: it suggests the change, such as a different `input_args` preset, reading the camera through a go2rtc
   restream so it isn't asked for too many connections, a `hwaccel_args` preset that matches the host, or a lower
   `detect.fps`, and you apply it
5. **Checked**: after Frigate restarts, the agent looks again: the errors stopped, and the camera's frame rate steady

The same works for other Frigate config: labels reported as the wrong object, zones that never match, or
notifications that should have been sent, by comparing Frigate's events and reviews with its config.

[Camera AutoNotify](https://camera-autonotify.rhizomatics.org.uk) helps at both ends: its
[health checks](https://camera-autonotify.rhizomatics.org.uk/health/) notify when Frigate stops responding or a
camera stops sending video, which is often how you find out there's something to fix, and they tell you when it's
back. A [Frigate config health report](https://camera-autonotify.rhizomatics.org.uk/developer/design/rfcs/rfc0006_config_health_report/)
is planned for it, bringing this kind of check into Home Assistant: an AI Task reviewing Frigate's config and logs on
a schedule, and sending what it finds, with no agent access to set up.
