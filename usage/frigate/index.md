# Debugging Frigate

A Frigate problem usually shows in three places at once, and each tells part of the story:

| Source                  | What it shows                                                                                                                         | How it gets to the log store     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Home Assistant          | The Frigate integration's warnings and errors, camera entities going `unavailable`, automations and notifications that ran            | Remote Logger, over OTLP         |
| Frigate's MQTT messages | What Frigate detected and reviewed, and every minute or so its `frigate/stats`: frames per second for each camera, and detector speed | Vector, subscribed to the broker |
| Frigate's own logs      | ffmpeg failing to read a stream, the watchdog restarting it, go2rtc refusing a connection, config errors at start-up                  | Vector, from the Docker logs     |

With all three in one log store, a question such as *why was the back yard camera offline last night?* is a single search: the time the camera entity went `unavailable` in Home Assistant, the stats showing its frame rate drop to 0, and the ffmpeg error that started it. That's the kind of search an agent does well, given read access. See [Log Access for Agents](https://remote-logger.rhizomatics.org.uk/usage/agents/index.md).

The setup here is a working one, running at home: OpenObserve stores the logs, and Vector does most of the work. It builds on the [OpenObserve with Vector example](https://remote-logger.rhizomatics.org.uk/usage/examples/vector_openobserve/index.md).

Info

There's also an [Example Frigate Dashboard](https://remote-logger.rhizomatics.org.uk/usage/dashboards/index.md) that uses this data.

## Home Assistant

Set up Remote Logger to send OTLP to OpenObserve, as in [Logging Services](https://remote-logger.rhizomatics.org.uk/usage/logging_services/#openobserve). For Frigate, these [event settings](https://remote-logger.rhizomatics.org.uk/configuration/events/#event-settings) help:

- **Home Assistant lifecycle events**, so a restart isn't mistaken for a camera fault
- **State changes, without attributes or context**, so camera, motion and object entities going `unavailable` or changing state are recorded, without a column for every attribute
- **Home Assistant core activity**, to see the automations and notifications Frigate's events set off
- **Custom events** for any integration working with Frigate, such as `camera_autonotify_vehicle` from [Camera AutoNotify](#camera-autonotify)

## Frigate's MQTT Messages

Vector subscribes to the MQTT broker Frigate publishes to, and turns each message into a log record with [an MQTT remap](https://remote-logger.rhizomatics.org.uk/usage/examples/vector_openobserve/mqtt_to_json/index.md). The remap gives each record a `log_type`, such as `frigate_event`, `frigate_review`, `frigate_stats` or `frigate_camera_stats`, a `service_name` of `frigate`, a readable `body`, the camera, and a timestamp from Frigate's own time.

These are the parts of `vector.yaml` to add to the example's. Vector fills each `${...}` from its environment, so the passwords can stay out of the file:

```yaml
sources:
  frigate_mqtt:
    type: mqtt
    host: ${MQTT_HOST}
    port: 1883
    user: ${MQTT_USER}
    password: ${MQTT_PASSWORD}
    client_id: vector
    topic:
      - frigate/reviews
      - frigate/triggers
      - frigate/tracked_object_update
      - frigate/events
      - frigate/stats

transforms:
  mqtt_to_json:
    type: remap
    inputs:
      - frigate_mqtt
    file: /etc/vector/mqtt_to_json.vrl
    drop_on_error: true
    reroute_dropped: true

sinks:
  # messages the remap couldn't handle, to see what to fix in it
  mqtt_file_dropped:
    type: "file"
    inputs:
      - "mqtt_to_json.dropped"
    path: "/logs/mqtt_remap_drops.log"
    compression: "none"
    encoding:
      codec: "json"
  # plain JSON rather than OTLP, so each field the remap sets becomes a field in OpenObserve
  openobserve_raw:
    type: http
    inputs:
      - mqtt_to_json
    uri: http://openobserve:5080/api/default/default/_json
    method: post
    auth:
      strategy: basic
      user: ${OPENOBSERVE_USER}
      password: ${OPENOBSERVE_PASSWORD}
    encoding:
      codec: json
      timestamp_format: "rfc3339"
    framing:
      method: character_delimited
      character_delimited:
        delimiter: ","
    batch:
      max_bytes: 1048576
      timeout_secs: 5
    compression: gzip
    request:
      headers:
        Content-Type: application/json
        stream-name: default
```

Give Vector its own MQTT user, allowed only to subscribe to `frigate/#`.

Choose topics by what they explain:

- `frigate/stats` matters most for faults. The remap makes a `frigate_camera_stats` record for each camera, with its `camera`, `camera_fps`, `process_fps`, `skipped_fps` and `detection_fps`, and a `frigate_stats` record with Frigate's version and uptime, and its `detectors`, each with its `inference_speed`, as JSON. A `camera_fps` of 0 means no video from the camera, a rising `skipped_fps` means detection can't keep up. The stats have no top-level timestamp, so the remap dates them from `service.last_updated`
- `frigate/events` and `frigate/reviews` show detection working, or not, and are what notifications are built from.
- `frigate/camera_activity` and the per-camera topics, such as `frigate/<camera>/person`, are frequent and add little that the others don't, so they're left out.

### A Column per Field, Not per Camera

OpenObserve makes a column of every field it's sent, and flattens a nested object into a column for each of its members. Merging a whole MQTT payload into the record makes a column for every camera in Frigate's stats, and one for every member of each event's `before` and `after`: hundreds in all, which slow searches and can reach OpenObserve's limits. The remap avoids that, in a way that suits any MQTT source:

1. Parse the payload into a local variable, `msg, err = parse_json(.message)`, rather than merging it into the record, so nothing from it becomes a column unless the remap says so
1. Copy across only the fields worth searching by, one at a time, such as `.camera = string!(msg.after.camera)`
1. Keep any nested object still worth having as one JSON string, such as `.after = encode_json(msg.after)`
1. Where an object is keyed by name, as Frigate's stats are by camera, make a record for each, all with the same fields: when a remap sets the record to a list, Vector sends each item as a record of its own

## Frigate's Own Logs

Vector's `docker_logs` source in the example collects the logs of every container on its host, Frigate's included, as long as Frigate runs on the same host as Vector. Each record's `service_name` is the container's name, so with a container called `frigate`, the logs and the MQTT messages share one `service_name`, and `source_type` tells them apart: `docker_logs` for the logs, `mqtt` for the messages.

Frigate's own log lines name where they came from, then the level, such as `ffmpeg.<camera>.detect ERROR` or `watchdog.<camera> ERROR`. go2rtc runs in the same container, and its lines use short levels, `WRN` and `ERR`, and name its source file under `github.com/AlexxIT/go2rtc`. They're all plain text rather than JSON, so the Docker remap leaves their severity unset: search the body for the level rather than filtering on severity.

go2rtc's lines can include a camera's RTSP address, with its password, so keep the log store as private as the cameras themselves.

If Frigate runs as a Home Assistant app instead, its logs reach Vector by syslog through the HAOS Logspout app, as the example's syslog remap expects.

## Finding a Fault

In OpenObserve, with the `default` stream:

```sql
-- what Frigate logged about one camera, newest first
SELECT _timestamp, body FROM "default"
WHERE service_name = 'frigate' AND source_type = 'docker_logs' AND str_match(body, 'back_yard')
ORDER BY _timestamp DESC

-- the camera's frame rate over the same time
SELECT _timestamp, camera_fps, skipped_fps FROM "default"
WHERE log_type = 'frigate_camera_stats' AND camera = 'back_yard'
ORDER BY _timestamp DESC
```

Then look at Home Assistant's records from the same minutes. The order things happened in usually points to the cause:

| What's seen                                                                      | Likely cause                                                                                       | Where to look in Frigate's config                                                                                     |
| -------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| ffmpeg errors for one camera, `camera_fps` 0, the watchdog restarting it         | The camera dropped its stream, or ffmpeg can't read it                                             | The camera's `ffmpeg.inputs`, and its `input_args` preset, such as `preset-rtsp-restream` when reading through go2rtc |
| go2rtc errors for a stream, then ffmpeg errors for its camera                    | go2rtc can't reach the camera: wrong address or password, or the camera allows too few connections | `go2rtc.streams`, and the camera's input reading that stream by the same name                                         |
| ffmpeg errors for every camera at once                                           | A hardware acceleration preset that doesn't match the host                                         | `ffmpeg.hwaccel_args`                                                                                                 |
| `skipped_fps` climbing, the detector's `inference_speed` high                    | The detector can't keep up                                                                         | The detector, or each camera's `detect.fps` and resolution                                                            |
| Config errors right after a start                                                | A setting Frigate no longer accepts after an upgrade                                               | The setting named in the error                                                                                        |
| Home Assistant's Frigate entities `unavailable`, nothing wrong in Frigate's logs | Home Assistant can't reach Frigate, or MQTT is down                                                | The Frigate integration, and the broker                                                                               |

Frigate's [troubleshooting guides](https://docs.frigate.video/troubleshooting/faqs) cover each of these in detail.

## Camera AutoNotify

[Camera AutoNotify](https://camera-autonotify.rhizomatics.org.uk) sends Frigate's alerts as notifications, with no automations to write, and its [health checks](https://camera-autonotify.rhizomatics.org.uk/health/) notify when a Frigate server stops responding, or a camera stops sending video, retrying first so a restart passes quietly. Those notifications are often the first sign of a fault, and give its start time for the searches above. Cameras switched off on purpose, by a PoE port or a schedule, are kept quiet.

A [Frigate config health report](https://camera-autonotify.rhizomatics.org.uk/developer/rfcs/rfc0006_config_health_report/) is planned for Camera AutoNotify: a periodic check, written up by a Home Assistant AI Task, of Frigate's config, its Frigate and go2rtc logs, and Home Assistant's own warnings, for the config problems that otherwise go unnoticed for days.

## Supernotify's Notification Archive

Camera AutoNotify sends its notifications through [Supernotify](https://supernotify.rhizomatics.org.uk), which can [archive](https://supernotify.rhizomatics.org.uk/configuration/archiving/) a record of each one: what it said, who it went to, which deliveries were chosen and why, who was home, and what happened to each delivery, errors included. That answers what the other sources can't, such as *why didn't my phone get the alert for that car?*

The archive can go to the log store two ways:

- **As Home Assistant events**: turn on archiving in Supernotify's options, choose which outcomes fire an event with *Event selection*, such as `ALL`, or just `ERROR` and `NO_DELIVERY`, and add the event, `supernotification` unless renamed, to Remote Logger's **Custom events**. Keep **Serialize event data into log body** on, so each record is one JSON body rather than a column per field, and exclude the event from Home Assistant's recorder if it's only wanted in the log store
- **As MQTT messages**: set the archive's MQTT topic, and add it to Vector's MQTT source, with a remap that keeps the notification as one JSON field, as the Frigate remap does with `after`

For the full story of a notification, including its `debug_trace` of every scenario and delivery decision, set the archive's *Diagnostics* to the outcomes being looked into, or switch on debug mode with `debug: true`, either in a notification's `data` or on one of Supernotify's deliveries. Debug records are much larger, so switch it off again once the fault is found.
