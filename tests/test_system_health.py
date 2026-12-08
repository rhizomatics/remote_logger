"""Tests for the remote_logger system health info."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.remote_logger.config_flow import OtelLogsConfigFlow
from custom_components.remote_logger.const import DOMAIN
from tests.ha_testing import MockConfigEntry, get_system_health_info

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

UNREACHABLE = {
    "type": "failed",
    "error": "unreachable",
    "more_info": "https://remote-logger.rhizomatics.org.uk/help/troubleshooting/",
}
POSTING_FAILED = {
    "type": "failed",
    "error": "failed",
    "more_info": "https://remote-logger.rhizomatics.org.uk/help/troubleshooting/",
}


@pytest.fixture(autouse=True)
async def setup_system_health(hass: HomeAssistant, enable_custom_integrations: None) -> None:
    assert await async_setup_component(hass, "system_health", {})
    assert await async_setup_component(hass, DOMAIN, {})
    # on older releases, such as 2026.6, the system_health platform is registered by a task after setup returns
    await hass.async_block_till_done()


def _entry(template: MagicMock, **kwargs: Any) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        version=OtelLogsConfigFlow.VERSION,
        minor_version=OtelLogsConfigFlow.MINOR_VERSION,
        title=template.title,
        data=dict(template.data),
        **kwargs,
    )


async def _setup(hass: HomeAssistant, template: MagicMock) -> MockConfigEntry:
    entry = _entry(template)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_no_destinations(hass: HomeAssistant) -> None:
    info = await get_system_health_info(hass, DOMAIN)
    assert info == {"destinations": 0, "endpoints_reachable": "ok", "posted_last_hour": "ok"}


async def test_healthy(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    entry = await _setup(hass, mock_entry_otel)

    info = await get_system_health_info(hass, DOMAIN)

    assert info == {"destinations": 1, "endpoints_reachable": "ok", "posted_last_hour": "ok"}
    await hass.config_entries.async_unload(entry.entry_id)


async def test_endpoint_unreachable_at_last_send(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    entry = await _setup(hass, mock_entry_otel)
    entry.runtime_data.exporter.reachable = False

    info = await get_system_health_info(hass, DOMAIN)

    assert info["endpoints_reachable"] == UNREACHABLE
    await hass.config_entries.async_unload(entry.entry_id)


async def test_entry_not_loaded_is_unreachable(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    """An entry retrying setup, as when its collector is down at startup, has no exporter to ask."""
    _entry(mock_entry_otel, state=ConfigEntryState.SETUP_RETRY).add_to_hass(hass)

    info = await get_system_health_info(hass, DOMAIN)

    assert info["destinations"] == 1
    assert info["endpoints_reachable"] == UNREACHABLE


async def test_disabled_entry_not_counted(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    _entry(mock_entry_otel, disabled_by=ConfigEntryDisabler.USER).add_to_hass(hass)

    info = await get_system_health_info(hass, DOMAIN)

    assert info == {"destinations": 0, "endpoints_reachable": "ok", "posted_last_hour": "ok"}


async def test_posting_error_in_last_hour(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    entry = await _setup(hass, mock_entry_otel)
    entry.runtime_data.exporter.last_posting_error = dt_util.now() - timedelta(minutes=59)

    info = await get_system_health_info(hass, DOMAIN)

    assert info["posted_last_hour"] == POSTING_FAILED
    await hass.config_entries.async_unload(entry.entry_id)


async def test_posting_error_over_an_hour_ago(hass: HomeAssistant, mock_entry_otel: MagicMock) -> None:
    entry = await _setup(hass, mock_entry_otel)
    entry.runtime_data.exporter.last_posting_error = dt_util.now() - timedelta(minutes=61)

    info = await get_system_health_info(hass, DOMAIN)

    assert info["posted_last_hour"] == "ok"
    await hass.config_entries.async_unload(entry.entry_id)
