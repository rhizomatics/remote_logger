"""Shared fixtures for remote_logger tests."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.remote_logger.handler import ExportingLogHandler

if TYPE_CHECKING:
    from collections.abc import Iterator


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "real_connection_check: don't stub the exporters' setup connection check")
    config.addinivalue_line("markers", "heavy: needs a real log store, so only run by `mise run test-heavy`")


@pytest.fixture(autouse=True)
def remove_leaked_log_handlers() -> Iterator[None]:
    """Remove log handlers left on the root logger by entries a test set up but didn't unload.

    Otherwise they outlive the test's hass, and later log records schedule flushes on its closed loop.
    """
    yield
    for handler in [h for h in logging.root.handlers if isinstance(h, ExportingLogHandler)]:
        logging.root.removeHandler(handler)


@pytest.fixture(autouse=True)
def mock_connection_check(request: pytest.FixtureRequest) -> Iterator[AsyncMock | None]:
    """Stub the connection check async_setup_entry runs, so setup doesn't reach the network."""
    if request.node.get_closest_marker("real_connection_check"):
        yield None
        return
    check = AsyncMock(return_value=None)
    with (
        patch("custom_components.remote_logger.otel.exporter.OtlpLogExporter.async_check_connection", check),
        patch("custom_components.remote_logger.syslog.exporter.SyslogExporter.async_check_connection", check),
    ):
        yield check


@pytest.fixture
def mock_entities_callback() -> AddConfigEntryEntitiesCallback:
    return MagicMock(spec=AddConfigEntryEntitiesCallback)


@pytest.fixture
def mock_entry_otel() -> ConfigEntry:
    """Create a mock ConfigEntry for OTEL backend."""
    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_otel_entry"
    entry.domain = "remote_logger"
    entry.title = "OTel Remote Logger"
    entry.data = {
        "host": "localhost",
        "port": 4318,
        "use_tls": False,
        "encoding": "json",
        "batch_max_size": 20,
        "resource_attributes": "",
        "backend": "otel",
    }
    entry.options = {}
    return entry


@pytest.fixture
def mock_entry_otel_protobuf() -> ConfigEntry:
    """Create a mock ConfigEntry for OTEL backend with protobuf encoding."""
    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_otel_proto_entry"
    entry.domain = "remote_logger"
    entry.title = "OTel Remote Logger"
    entry.data = {
        "host": "localhost",
        "port": 4318,
        "use_tls": False,
        "encoding": "protobuf",
        "batch_max_size": 20,
        "resource_attributes": "env=prod,region=us-east-1",
        "backend": "otel",
    }
    entry.options = {}
    return entry


@pytest.fixture
def mock_entry_syslog() -> ConfigEntry:
    """Create a mock ConfigEntry for syslog backend."""
    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_syslog_entry"
    entry.domain = "remote_logger"
    entry.title = "Syslog Remote Logger"
    entry.data = {
        "host": "syslog.example.com",
        "port": 514,
        "protocol": "udp",
        "use_tls": False,
        "app_name": "homeassistant",
        "facility": "local0",
        "backend": "syslog",
    }
    entry.options = {}
    return entry


@pytest.fixture
def sample_log_event(sample_event_data: dict[str, Any]) -> Event:
    return Event("system_log_event", data=sample_event_data)


@pytest.fixture
def sample_event_data() -> dict[str, Any]:
    """Create a sample system_log_event data dict."""
    return {
        "name": "homeassistant.components.sensor",
        "message": ["Something went wrong"],
        "level": "ERROR",
        "source": ("homeassistant/components/sensor/__init__.py", 42),
        "timestamp": 1700000000.0,
        "exception": "Traceback (most recent call last):\n  File ...\nValueError: bad value",
        "count": 3,
        "first_occurred": 1699999000.0,
    }


@pytest.fixture
def minimal_log_event(minimal_event_data: dict[str, Any]) -> Event:
    return Event("system_log_event", data=minimal_event_data)


@pytest.fixture
def minimal_event_data() -> dict[str, Any]:
    """Create a minimal system_log_event data dict."""
    return {
        "message": ["Simple info message"],
        "level": "INFO",
        "timestamp": 1700000000.0,
    }


@pytest.fixture
def mock_event(sample_event_data: dict[str, Any]) -> Event:
    """Create a mock HA Event with sample data."""
    event = MagicMock(spec=Event)
    event.data = sample_event_data
    return event


@pytest.fixture
def mock_event_minimal(minimal_event_data: dict[str, Any]) -> Event:
    """Create a mock HA Event with minimal data."""
    event = MagicMock(spec=Event)
    event.data = minimal_event_data
    return event
