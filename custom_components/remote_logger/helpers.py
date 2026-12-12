import datetime as dt
from typing import Any

from homeassistant.helpers.redact import REDACTED
from homeassistant.util import dt as dt_util

from custom_components.remote_logger.const import REDACT_KEYS


def flatten_event_data(prefix: str, value: Any, state_only: bool) -> list[tuple[str, Any]]:
    """Flatten a value into (key, scalar) pairs using dotted key notation.

    If the value has an ``as_dict`` method it is called first.  The resulting
    dict (or any plain dict) is recursively expanded.  Any other value is
    returned as-is as a single pair.  Values of sensitive keys are redacted.
    """
    if hasattr(value, "as_dict"):
        value = value.as_dict()
    if hasattr(value, "value"):
        value = value.value
    if isinstance(value, dict):
        result: list[tuple[str, Any]] = []
        for k, v in value.items():
            if k not in ("attributes", "context") or not state_only:
                result.extend(flatten_event_data(f"{prefix}.{k}", REDACTED if k in REDACT_KEYS else v, state_only))
        return result
    return [(prefix, value)]


def isotimestamp(time_value: float) -> str | None:
    if isinstance(time_value, (float, int)) and time_value > 0:
        ts = dt.datetime.fromtimestamp(time_value, tz=dt_util.get_default_time_zone())
        if ts.utcoffset() == dt.timedelta(0):
            return f"{ts.replace(tzinfo=None).isoformat(timespec='microseconds')}Z"
        return ts.isoformat(timespec="microseconds")
    return None
