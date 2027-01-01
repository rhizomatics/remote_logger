```text
# MQTT messages from Frigate and anpr2mqtt, as log records for OpenObserve
#
# The payload is parsed into a local variable, msg, rather than merged onto the record. OpenObserve makes a column
# of every field it's sent, flattening nested objects into a column per member, so merging the payload made a column
# per camera from Frigate's stats, and one per member of each event's before and after. Only the fields named below
# become columns; a nested object worth keeping is stored whole, as one JSON string, with encode_json.
topic = string!(.topic)
msg, err = parse_json(.message)
if err != null {
  msg = null
}
.topic = topic

if starts_with(topic, "anpr2mqtt/anpr/cameras") || starts_with(topic, "anpr2mqtt/face/cameras") {
  .log_type     = "anpr"
  no_plate      = "No Plate"
  if starts_with(topic, "anpr2mqtt/face/cameras") {
    .log_type = "face"
    no_plate  = "No Face"
  }
  .service_name = "anpr2mqtt"
  .plate        = string(msg.plate) ?? no_plate
  .target       = string(msg.target) ?? "Unknown Target"
  .target_type  = string(msg.target_type) ?? ""
  .camera       = string(msg.camera) ?? "No Camera"
  .description  = string(msg.description) ?? ""
  .body         = upcase(.log_type) + " " + .camera + " " + .target_type + " " + .target + " " + .description
  .timestamp    = from_unix_timestamp(to_int(msg.timestamp) ?? 0, "seconds") ?? now()
  # the rest, such as vehicle registration details, kept as one field
  .payload      = encode_json(msg)

} else if topic == "frigate/events" {
  .log_type       = "frigate_event"
  .service_name   = "frigate"
  .event_id       = string!(msg.after.id)
  .event_type     = string!(msg.type)
  .camera         = string!(msg.after.camera)
  .label          = string!(msg.after.label)
  .sub_label      = msg.after.sub_label
  .top_score      = float!(msg.after.top_score)
  .score          = float!(msg.after.score)
  .false_positive = bool!(msg.after.false_positive)
  .start_time     = float!(msg.after.start_time)
  .end_time       = msg.after.end_time
  .current_zones  = msg.after.current_zones
  .entered_zones  = msg.after.entered_zones
  .has_snapshot   = bool!(msg.after.has_snapshot)
  .has_clip       = bool!(msg.after.has_clip)
  .body           = "frigate_event: " + .camera + " " + .label + " " + .event_type
  .timestamp      = from_unix_timestamp(to_int!(msg.after.frame_time), "seconds") ?? now()
  if is_array(msg.after.recognized_license_plate) {
    .plate            = string(msg.after.recognized_license_plate[0]) ?? null
    .plate_confidence = float(msg.after.recognized_license_plate[1]) ?? null
  }
  .after          = encode_json(msg.after)

} else if topic == "frigate/reviews" {
  .log_type     = "frigate_review"
  .service_name = "frigate"
  .review_id    = string!(msg.after.id)
  .review_type  = string!(msg.type)
  .camera       = string!(msg.after.camera)
  .severity     = string!(msg.after.severity)
  .objects      = msg.after.data.objects
  .detections   = msg.after.data.detections
  .start_time   = float!(msg.after.start_time)
  .end_time     = msg.after.end_time
  .body         = "frigate_review: " + .camera + " " + (join(array(msg.after.data.objects) ?? [], ", ") ?? "")
  .timestamp    = from_unix_timestamp(to_int!(msg.after.start_time), "seconds") ?? now()
  .after        = encode_json(msg.after)

  # Reviews carry the severity, and GenAI's threat level in their metadata
  threat_level = to_int(msg.after.data.metadata.potential_threat_level) ?? 0
  if .severity == "detection" {
    .severity_number = 5   # DEBUG
    .severity_text   = "DEBUG"
  } else if .severity == "alert" {
    if threat_level == 0 {
      .severity_number = 13  # WARN
      .severity_text   = "WARN"
    } else if threat_level == 1 {
      .severity_number = 17  # ERROR
      .severity_text   = "ERROR"
    } else {
      .severity_number = 21  # FATAL
      .severity_text   = "FATAL"
    }
  } else {
    .severity_number = 1   # TRACE fallback
    .severity_text   = "TRACE"
  }

} else if topic == "frigate/tracked_object_update" {
  .log_type     = "frigate_tracked_object"
  .service_name = "frigate"
  .event_type   = string!(msg.type)
  .event_id     = string(msg.id) ?? null
  .camera       = string(msg.camera) ?? null
  if .event_type == "description" {
    .body      = "frigate_tracked_object: " + (string(msg.description) ?? "")
    .timestamp = now()
  } else {
    .label     = string(msg.label) ?? null
    .score     = float(msg.score) ?? null
    .timestamp = from_unix_timestamp(to_int(msg.frame_time) ?? 0, "seconds") ?? now()
    if .event_type == "lpr" {
      .body = "frigate_tracked_object: " + (string(msg.plate) ?? "") + " " + (string(msg.name) ?? "")
    } else if .event_type == "face" || .event_type == "classification" {
      detail = string(msg.model) ?? ""
      if .event_type == "face" {
        detail = string(msg.name) ?? ""
      }
      .body = "frigate_tracked_object: " + (string(.camera) ?? "") + " " + detail
    } else {
      .body = "frigate_tracked_object: " + .event_type
    }
  }

} else if topic == "frigate/stats" {
  # Stats have no top-level timestamp: to_int(null) is 0, which dated them 1970, and OpenObserve refused them
  stats_time = now()
  if msg.service.last_updated != null {
    stats_time = from_unix_timestamp(to_int(msg.service.last_updated) ?? 0, "seconds") ?? now()
  }
  stats_ms = to_unix_timestamp(stats_time, unit: "milliseconds")

  # Stats are keyed by camera name, so each camera gets a record of its own, with the same columns as the others,
  # rather than a column per camera. One more record has Frigate's own figures, with the detectors as JSON.
  records = [{
    "log_type": "frigate_stats",
    "service_name": "frigate",
    "source_type": "mqtt",
    "topic": topic,
    "body": "frigate_stats: version " + (string(msg.service.version) ?? "unknown"),
    "version": msg.service.version,
    "uptime": msg.service.uptime,
    "detection_fps": msg.detection_fps,
    "detectors": encode_json(msg.detectors),
    "timestamp": stats_time,
    "_timestamp": stats_ms
  }]
  for_each(object(msg.cameras) ?? {}) -> |name, camera| {
    records = push(records, {
      "log_type": "frigate_camera_stats",
      "service_name": "frigate",
      "source_type": "mqtt",
      "topic": topic,
      "camera": name,
      "body": "frigate_camera_stats: " + name + " " + to_string(float(camera.camera_fps) ?? 0.0) + " fps",
      "camera_fps": camera.camera_fps,
      "process_fps": camera.process_fps,
      "skipped_fps": camera.skipped_fps,
      "detection_fps": camera.detection_fps,
      "timestamp": stats_time,
      "_timestamp": stats_ms
    })
  }
  # an array makes Vector send each record as an event of its own
  . = records

} else if topic == "frigate/camera_activity" {
  .log_type     = "frigate_camera_activity"
  .service_name = "frigate"
  camera_data = filter(object(msg) ?? {}) -> |_key, value| { is_object(value) && is_object(value.config) }
  enabled  = length(filter(camera_data) -> |_key, value| { value.config.enabled == true })
  disabled = length(filter(camera_data) -> |_key, value| { value.config.enabled == false })
  .body      = "frigate_camera_activity: " + to_string(enabled) + " enabled, " + to_string(disabled) + " disabled"
  .timestamp = now()

} else {
  .log_type     = "frigate_other"
  .service_name = "frigate"
  .timestamp    = now()
  .body         = topic + ": " + (to_string(.message) ?? "")
}

if is_object(.) {
  ._timestamp = to_unix_timestamp(timestamp!(.timestamp), unit: "milliseconds")
  .source_type = "mqtt"
  del(.message)
}
```
