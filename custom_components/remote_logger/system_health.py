"""System health info for remote_logger: Settings > System > Repairs > System information."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from .const import DOCS_TROUBLESHOOTING_URL, DOMAIN

if TYPE_CHECKING:
    from homeassistant.components.system_health import SystemHealthRegistration
    from homeassistant.core import HomeAssistant

    from .remote_logger import RemoteLoggerConfigEntry

RECENT_POSTING_ERRORS = timedelta(hours=1)


@callback
def async_register(hass: HomeAssistant, register: SystemHealthRegistration) -> None:
    """Register the system health info callback."""
    register.async_register_info(system_health_info)


def _failed(error: str) -> dict[str, str]:
    """The form Home Assistant's own checks give a failure in, shown as one by the frontend."""
    return {"type": "failed", "error": error, "more_info": DOCS_TROUBLESHOOTING_URL}


async def system_health_info(hass: HomeAssistant) -> dict[str, Any]:
    """Whether each destination could be reached, and posted to, as of its last send.

    No new connection is made: an OTLP check would send a test log record, and Syslog over UDP
    can't be checked at all. Every entry sends at least every 120 seconds while it has records.
    """
    entries: list[RemoteLoggerConfigEntry] = hass.config_entries.async_entries(
        DOMAIN, include_ignore=False, include_disabled=False
    )
    # an entry not loaded, such as one retrying setup while its collector is down, has no exporter
    reachable = all(
        entry.state is ConfigEntryState.LOADED and entry.runtime_data.exporter.reachable for entry in entries
    )
    since = dt_util.now() - RECENT_POSTING_ERRORS
    posted = not any(
        entry.state is ConfigEntryState.LOADED
        and (last_error := entry.runtime_data.exporter.last_posting_error) is not None
        and last_error > since
        for entry in entries
    )
    return {
        "destinations": len(entries),
        "endpoints_reachable": "ok" if reachable else _failed("unreachable"),
        "posted_last_hour": "ok" if posted else _failed("failed"),
    }
