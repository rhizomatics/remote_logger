import datetime as dt
from collections.abc import Mapping
from typing import Any

from homeassistant.helpers.redact import REDACTED
from homeassistant.util import dt as dt_util

from custom_components.remote_logger.const import REDACT_KEYS

# OTLP holds nanoseconds since 1970 in 64 bits, which run out in 2262
MAX_TIMESTAMP_SECONDS = 2**63 / 1_000_000_000


def redact(value: Any) -> Any:
    """Copy a value with those of sensitive keys redacted, at any depth.

    Home Assistant's ``async_redact_data`` doesn't look inside tuples, or objects with an ``as_dict`` method.
    As it does, this leaves empty values alone, since they give nothing away.
    """
    if hasattr(value, "as_dict"):
        value = value.as_dict()
    if isinstance(value, Mapping):
        return {k: REDACTED if k in REDACT_KEYS and v is not None and v != "" else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact(v) for v in value)
    return value


def flatten_event_data(prefix: str, value: Any, state_only: bool) -> list[tuple[str, Any]]:
    """Flatten a value into (key, scalar) pairs using dotted key notation.

    If the value has an ``as_dict`` method it is called first.  The resulting
    dict (or any plain dict) is recursively expanded.  Any other value, lists
    included, is returned as a single pair.  Values of sensitive keys are
    redacted, inside lists too.
    """
    if hasattr(value, "as_dict"):
        value = value.as_dict()
    if hasattr(value, "value"):
        value = value.value
    if isinstance(value, Mapping):
        result: list[tuple[str, Any]] = []
        for k, v in value.items():
            if k not in ("attributes", "context") or not state_only:
                result.extend(flatten_event_data(f"{prefix}.{k}", REDACTED if k in REDACT_KEYS else v, state_only))
        return result
    return [(prefix, redact(value))]


def record_timestamp(data: Mapping[str, Any], fallback: float) -> float:
    """Seconds since 1970 from a ``timestamp`` field, or the fallback if it's missing or not usable as that.

    The field is only sure to be a number in Home Assistant's own log events. Other events can have a field of
    the same name holding anything, and multiplying text to get nanoseconds would repeat it a billion times.
    """
    value = data.get("timestamp")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < MAX_TIMESTAMP_SECONDS:
        return value
    return fallback


def isotimestamp(time_value: float) -> str | None:
    if isinstance(time_value, (float, int)) and time_value > 0:
        ts = dt.datetime.fromtimestamp(time_value, tz=dt_util.get_default_time_zone())
        if ts.utcoffset() == dt.timedelta(0):
            return f"{ts.replace(tzinfo=None).isoformat(timespec='microseconds')}Z"
        return ts.isoformat(timespec="microseconds")
    return None
