# Log Access for Agents

An AI agent, such as Claude Code, can find a problem across Home Assistant, MQTT and the logs of everything around them much faster than by hand, if it can search them itself. Give it a search over everything Remote Logger and Vector collect, and it can match a Home Assistant error to the device message and the container log line from the same second, then suggest the fix.

Those logs are also a record of your home: who was in, when doors opened, what the cameras saw. They can hold secrets too, such as a camera's RTSP address with its password in go2rtc's log lines. This page is one way to give an agent access while you stay in control of it:

- **Its own accounts**: each service has an account made for agents, read-only where the service allows it. An OpenObserve user of its own, a non-admin Home Assistant user, an MQTT user that can only subscribe
- **No secrets in its environment**: the accounts' passwords and tokens are kept encrypted, and nothing can read them until you open a lease, in your own terminal, with a passphrase. The lease ends by itself after an hour, or sooner when it's not used
- **Redacted output**: the agent runs commands with a service's secrets, and their values are removed from what it sees
- **Changes only when asked**: the agent reads, and suggests changes to config, rather than making them on your live install

If a test or development instance will do for the task, give the agent that instead.

## Setting Up a Lease

This uses [fnox](https://github.com/jdx/fnox) to keep the secrets, encrypted with [age](https://age-encryption.org), and [mise](https://mise.jdx.dev) tasks to open and use a lease. Both are in your home directory, outside every git repository, so no project carries a secret.

1. Make a passphrase-protected age key for production, `~/.config/fnox/prod-key.age`
1. Add a profile to fnox's config for each service, with the agent account's details
1. Add the lease tasks to your global mise config

fnox config

```toml
# ~/.config/fnox/config.toml: outside every git repo, values encrypted with age
[audit]
enabled = true

# Production: the key file is passphrase protected, so nothing can be read until you open a lease.
# A value read through the lease expires 30 minutes after its last read, and 1 hour after the
# passphrase was entered, whichever is first.
[providers.prod]
type = "age"
key_file = "~/.config/fnox/prod-key.age"
cache_ttl = "30m"
max_cache_ttl = "1h"

[daemon]
enabled = true
idle_timeout = "30m"

# One profile per service, each an account made for agents, read-only where the service allows it.
# Add values with `fnox -c ~/.config/fnox/config.toml -P prod-openobserve set ...`, which encrypts them.
[profiles.prod-openobserve.secrets]
OPENOBSERVE_URL = { provider = "prod", value = "age-encrypted...", sensitive = false }
OPENOBSERVE_ORG_ID = { provider = "prod", value = "age-encrypted...", sensitive = false }
OPENOBSERVE_USER = { provider = "prod", value = "age-encrypted..." }
OPENOBSERVE_PASSWORD = { provider = "prod", value = "age-encrypted..." }

[profiles.prod-hass.secrets]
HASS_URL = { provider = "prod", value = "age-encrypted...", sensitive = false }
HASS_LONG_LIVED_TOKEN = { provider = "prod", value = "age-encrypted..." }

[profiles.prod-mqtt.secrets]
MQTT_HOST = { provider = "prod", value = "age-encrypted..." }
MQTT_PORT = { provider = "prod", value = "age-encrypted...", sensitive = false }
MQTT_USER = { provider = "prod", value = "age-encrypted..." }
MQTT_PASSWORD = { provider = "prod", value = "age-encrypted..." }

[profiles.prod-frigate.secrets]
FRIGATE_URL = { provider = "prod", value = "age-encrypted...", sensitive = false }
```

mise lease tasks

```toml
# mise tasks for a lease on production secrets, in the global mise config (~/.config/mise/config.toml)
#
# You open a lease in your own terminal with the passphrase; an agent can't, since lease-start needs a
# terminal. While it's open, the agent runs commands with one service's secrets through prod-run, which
# redacts their values from the output. lease-status shows what's open and which secrets were read.
#
# fnox (as of 1.50.0) runs one daemon per profile set and global flags, so a read reaches the lease only
# with exactly the set and flags that opened it: lease-start records the set in FNOX_LEASE_FILE, and
# prod-run reuses it, narrowed to one service with `exec --only`.
[env]
FNOX_SECRETS = "{{ get_env(name='FNOX_SECRETS', default=env.HOME ~ '/.config/fnox/config.toml') }}"
FNOX_LEASE_FILE = "{{ get_env(name='FNOX_LEASE_FILE', default=env.HOME ~ '/.local/state/fnox/lease-profiles') }}"

[tasks.lease-start]
description = "Break-glass: open a lease on production secrets (asks for the prod passphrase; run it yourself, not an agent)"
usage = 'arg "<service>" var=#true help="one or more prod services, e.g. hass openobserve"'
run = '''
#!/usr/bin/env bash
set -euo pipefail
if [ ! -t 0 ]; then echo "lease-start needs a terminal: the maintainer runs it and types the passphrase" >&2; exit 1; fi
eval "set -- $usage_service"
profiles=$(for s in "$@"; do printf 'prod-%s,' "$s"; done); profiles=${profiles%,}
mise run -q lease-end >/dev/null 2>&1 || true
keys=$(for s in "$@"; do fnox -c "$FNOX_SECRETS" -P "prod-$s" --no-defaults --no-color list | awk 'NR>1 && $1 ~ /^[A-Za-z_]/ {print $1}'; done)
[ -n "$keys" ] || { echo "No secrets defined for $profiles" >&2; exit 1; }
# fnox exits 0 even when the identity fails to decrypt (secrets just come back empty), so its
# exit code proves nothing: check every secret actually arrived (names only, values never printed).
# shellcheck disable=SC2086  # one word per key
if ! fnox -c "$FNOX_SECRETS" -P "$profiles" exec -- \
    bash -c 'for k; do [ -n "${!k:-}" ] || { echo "not decrypted: $k" >&2; exit 97; }; done' bash $keys; then
  mise run -q lease-end >/dev/null 2>&1 || true
  echo "Lease NOT opened for $profiles: secrets did not decrypt (wrong or no passphrase?)" >&2
  exit 1
fi
mkdir -p "$(dirname "$FNOX_LEASE_FILE")"; ( umask 077; echo "$profiles" > "$FNOX_LEASE_FILE" )
echo "Lease open for: $profiles. Ends after the idle timeout, or with: mise run lease-end"
'''

[tasks.lease-end]
description = "End every open lease: stop all fnox daemons and drop their cached secrets"
run = '''
#!/usr/bin/env bash
set -uo pipefail
# Each daemon is stopped by the binary that started it, with its own flags: after an upgrade that
# changes fnox's daemon protocol (1.50.0 did), the new client can't reach an older daemon.
n=0
while read -r pid cmd; do
  bin=${cmd%% *}; args=${cmd#* }; args=${args% daemon serve}
  # shellcheck disable=SC2086  # the daemon's own flags, as it was started
  # `daemon stop` exits 0 even when it reached no daemon, so check the process, and kill it if it's still there.
  "$bin" -c "$FNOX_SECRETS" $args daemon stop >/dev/null 2>&1
  for _ in 1 2 3 4 5; do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
  kill -0 "$pid" 2>/dev/null && kill "$pid" 2>/dev/null && sleep 0.5
  kill -0 "$pid" 2>/dev/null || n=$((n+1))
done < <(ps -U "$(id -u)" -o pid=,command= | grep -E '^ *[0-9]+ [^ ]*fnox .*daemon serve$')
rm -f "$FNOX_LEASE_FILE"
left=$(ps -U "$(id -u)" -o command= | grep -cE '^[^ ]*fnox .*daemon serve$')
echo "Stopped $n fnox daemon(s); $left left running"
[ "$left" -eq 0 ]
'''

[tasks.lease-status]
description = "Is a lease open, which fnox daemons are running, and recent secret reads (names only)"
run = '''
#!/usr/bin/env bash
if [ -f "$FNOX_LEASE_FILE" ]; then echo "Lease profiles: $(cat "$FNOX_LEASE_FILE")"; else echo "No lease recorded"; fi
echo "fnox daemons:"; ps -U "$(id -u)" -o pid=,command= | grep -E 'fnox .*daemon serve$' | sed -E 's#[^ ]*/fnox ##; s# daemon serve$##; s#^#  #' || echo "  none"
echo "Recent reads:"; fnox -c "$FNOX_SECRETS" audit 2>/dev/null | tail -8
'''

[tasks.prod-run]
description = "Run a command with one prod service's secrets, from an open lease; output redacted"
usage = '''
arg "<service>" help="prod service, e.g. openobserve"
arg "<command>" var=#true help="command and arguments, after --"
'''
run = '''
#!/usr/bin/env bash
set -euo pipefail
svc=$usage_service; eval "set -- $usage_command"
ask="the maintainer runs: mise run lease-start $svc"
[ -f "$FNOX_LEASE_FILE" ] || { echo "No lease open for $svc ($ask)" >&2; exit 1; }
profiles=$(cat "$FNOX_LEASE_FILE")
case ",$profiles," in *",prod-$svc,"*) ;; *) echo "The open lease ($profiles) doesn't cover prod-$svc ($ask)" >&2; exit 1 ;; esac
keys=$(fnox -c "$FNOX_SECRETS" -P "prod-$svc" --no-defaults --no-color list | awk 'NR>1 && $1 ~ /^[A-Za-z_]/ {print $1}')
[ -n "$keys" ] || { echo "prod-$svc has no secrets" >&2; exit 1; }
only=(); for k in $keys; do only+=(--only "$k"); done
first=${keys%%$'\n'*}
fnox -c "$FNOX_SECRETS" -P "$profiles" --non-interactive exec --redact "${only[@]}" -- \
  bash -c '[ -n "${!1:-}" ] || { echo "Lease for $2 has ended or is not serving: $3" >&2; exit 97; }; shift 3; exec "$@"' \
  bash "$first" "prod-$svc" "$ask" "$@"
'''
```

Then, for a task:

```bash
mise run lease-start openobserve hass     # you, in your own terminal: asks for the passphrase
mise run -q lease-status                  # what's open, and which secrets were read, by name only
mise run -q prod-run openobserve -- <command>    # the agent, while the lease is open
mise run lease-end                        # you, or the agent once the task is done
```

`prod-run` gives the command that one service's secrets as environment variables. A search of OpenObserve, for example, with the query in a file:

```bash
mise run -q prod-run openobserve -- bash -c 'curl -s -u "$OPENOBSERVE_USER:$OPENOBSERVE_PASSWORD" \
  -H "Content-Type: application/json" -d @query.json "$OPENOBSERVE_URL/api/$OPENOBSERVE_ORG_ID/_search"'
```

```json
{"query": {"sql": "SELECT _timestamp, body FROM \"default\" WHERE service_name = 'frigate' ORDER BY _timestamp DESC",
           "start_time": 1765000000000000, "end_time": 1765003600000000, "size": 100}}
```

The single quotes around `bash -c` matter: the variables are filled in by `prod-run`, not by the agent's shell. For Home Assistant itself, [Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk) gives the agent entity states, the recorder database and the live API, and can take its token from the lease in the same way.

### Telling the Agent

Put the rules where the agent reads them every session, such as `~/.claude/CLAUDE.md` for Claude Code, or a project's `AGENTS.md`:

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

If the agent runs in a sandbox that limits the network, allow the hosts it needs for the task only, and take them away after.

## What to Send

An agent can only find what was recorded, and searches faster when each record says what it's about.

Tip

OpenTelemetry doesn't stop at logs - it can handle metrics and traces, and compatible logging stores / analytics like OpenObserve will accept these. One example in Home Assistant is using the EMQX OTel metrics support to get messaging statistics, or it could be CPU, network traffic etc (though this may take a lot more space and compute power to store usably).

### Home Assistant

In Remote Logger's [event settings](https://remote-logger.rhizomatics.org.uk/configuration/events/#event-settings):

- **Minimum log level** of `INFO` puts start-up, reconnect and retry messages around each error, which often explain it. Use `WARNING` if the volume is too much for your log store
- **Home Assistant lifecycle events**, so a restart is seen as one, not as everything going wrong at once
- **Home Assistant core activity**: which automations ran and which actions they called, the answer to *why did that happen?*
- **State changes, without attributes or context**: a timeline of every entity, small enough to keep. Turn on the full state changes only while looking into something that needs the attributes, since they make a field for each
- **Serialize event data into log body**: each event's data as JSON in its body, which an agent reads as easily as separate fields, without a field in the log store for every attribute name
- **Custom events** for integrations that fire their own, such as `zha_event`

See [Event Logging](https://remote-logger.rhizomatics.org.uk/usage/events/index.md) for what each setting sends.

### MQTT

Devices and services that talk over MQTT, such as Frigate or Zigbee2MQTT, say more there than in their own logs. With Vector subscribed to the broker:

- Subscribe to topics that explain behaviour, such as events, availability and state changes, and leave out frequent telemetry that adds little
- Copy across only the fields worth searching by, rather than merging the whole payload into the record, and keep any nested object as one JSON field, so the log store doesn't gain a column for every member. See [A Column per Field, Not per Camera](https://remote-logger.rhizomatics.org.uk/usage/frigate/#a-column-per-field-not-per-camera)
- Give each record a `service_name`, a `log_type` for the kind of message, a short readable `body`, and the message's own time, as the [MQTT remap](https://remote-logger.rhizomatics.org.uk/usage/examples/vector_openobserve/mqtt_to_json/index.md) does for Frigate
- Keep messages the remap couldn't handle in a file, to see what it's missing

An MQTT account for the agent, allowed only to subscribe, lets it read what's live too, such as the retained messages saying what's online:

```bash
mise run -q prod-run mqtt -- bash -c \
  'mosquitto_sub -h "$MQTT_HOST" -p "$MQTT_PORT" -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t "frigate/#" -v -W 10'
```

## Fixing Frigate

[Debugging Frigate](https://remote-logger.rhizomatics.org.uk/usage/frigate/index.md) sets up the three sources a Frigate problem shows in: Home Assistant, Frigate's MQTT messages and Frigate's own logs. With those, and a lease on OpenObserve and Frigate, an agent can work through a fault much as you would, only faster:

1. **When**: you describe the symptom, such as *the back yard camera keeps going offline*. The agent finds when, from the camera entity going `unavailable` in Home Assistant, or the camera's `camera_fps` dropping to 0 in `frigate/stats`
1. **Why**: it reads Frigate's log lines from those minutes: ffmpeg failing to read the stream, the watchdog restarting it, go2rtc unable to reach the camera, a hardware acceleration error on every camera at once, or the detector falling behind as `skipped_fps` climbs
1. **The config**: it reads Frigate's config from Frigate's API, `/api/config`, in which Frigate leaves out the MQTT, ONVIF and go2rtc passwords, and finds the setting behind the fault
1. **The fix**: it suggests the change, such as a different `input_args` preset, reading the camera through a go2rtc restream so it isn't asked for too many connections, a `hwaccel_args` preset that matches the host, or a lower `detect.fps`, and you apply it
1. **Checked**: after Frigate restarts, the agent looks again: the errors stopped, and the camera's frame rate steady

The same works for other Frigate config: labels reported as the wrong object, zones that never match, or notifications that should have been sent, by comparing Frigate's events and reviews with its config.

[Camera AutoNotify](https://camera-autonotify.rhizomatics.org.uk) helps at both ends: its [health checks](https://camera-autonotify.rhizomatics.org.uk/health/) notify when Frigate stops responding or a camera stops sending video, which is often how you find out there's something to fix, and they tell you when it's back. A [Frigate config health report](https://camera-autonotify.rhizomatics.org.uk/developer/rfcs/rfc0006_config_health_report/) is planned for it, bringing this kind of check into Home Assistant: an AI Task reviewing Frigate's config and logs on a schedule, and sending what it finds, with no agent access to set up.
