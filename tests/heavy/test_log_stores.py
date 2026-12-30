"""Remote Logger, set up in Home Assistant, sending to real log stores (docs/developer/heavy_tests.md)."""

from __future__ import annotations

import json
import logging
import socket
from typing import TYPE_CHECKING, Any

import pytest

from custom_components.remote_logger.config_flow import OtelLogsConfigFlow
from custom_components.remote_logger.const import DOMAIN
from tests.ha_testing import MockConfigEntry

from .stores import STORES, LogStore, StoredRecord

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

    from homeassistant.core import HomeAssistant

pytestmark = [pytest.mark.heavy, pytest.mark.real_connection_check, pytest.mark.usefixtures("socket_enabled")]

SYSLOG = ["udp", "udp-strict", "tcp", "tcp-strict"]
MODES = [*SYSLOG, "otlp"]


@pytest.fixture(params=list(STORES))
async def store(request: pytest.FixtureRequest, tmp_path: Path, socket_enabled: None) -> AsyncIterator[LogStore]:
    log_store = STORES[request.param]()
    try:
        await log_store.start(tmp_path)
        yield log_store
    finally:
        log_store.stop()


async def _setup(hass: HomeAssistant, store: LogStore, mode: str, **settings: Any) -> MockConfigEntry:
    transport, _, strict = mode.partition("-")
    if transport not in store.transports:
        pytest.skip(f"{store.name} doesn't take logs by {transport}")
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=OtelLogsConfigFlow.VERSION,
        minor_version=OtelLogsConfigFlow.MINOR_VERSION,
        data={
            **store.entry_data(transport),
            "batch_max_size": 1000,
            "log_level": "ERROR",
            "log_ha_event_body": True,
            **({"strict_mode": True} if strict else {}),
            **settings,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _only_record(entry: MockConfigEntry, store: LogStore) -> StoredRecord:
    exporter = entry.runtime_data.exporter
    await exporter.flush()
    assert exporter.posting_error_count == 0, exporter.last_posting_error_message
    records = await store.wait_for(1)
    assert len(records) == 1, [r.raw for r in records]
    return records[0]


@pytest.mark.parametrize("mode", MODES)
async def test_event_is_one_record(hass: HomeAssistant, store: LogStore, mode: str) -> None:
    """The event of issue #187, which was split into a record for each line of its JSON."""
    entry = await _setup(hass, store, mode, log_ha_core_activity=True)
    service_data = {"entity_id": ["light.a", "light.b"], "text": 'line 1\nsaid "hi" [ok] C:\\new'}
    hass.bus.async_fire("call_service", {"domain": "light", "service": "turn_on", "service_data": service_data})
    await hass.async_block_till_done()

    record = await _only_record(entry, store)
    assert "call_service" in record.message
    assert "light" in record.message
    assert json.loads(record.attributes["event.data"]) == {"service_data": service_data}


@pytest.mark.parametrize("mode", MODES)
async def test_python_error_is_one_record(
    hass: HomeAssistant, store: LogStore, mode: str, request: pytest.FixtureRequest
) -> None:
    if store.name == "victorialogs" and mode.startswith("tcp"):
        # RFC 5424 allows newlines in a value, but VictoriaLogs cuts one off at the first space if it has any
        request.node.add_marker(pytest.mark.xfail(reason="VictoriaLogs misreads newlines in a value", strict=True))
    entry = await _setup(hass, store, mode)
    try:
        raise ValueError('bad "value" [1]')
    except ValueError:
        logging.getLogger("some.integration").exception("Failed to update\nsecond line")

    record = await _only_record(entry, store)
    names = ("name", "exception") if mode.endswith("strict") else ("code.function.name", "exception.stacktrace")
    logger_name, stacktrace = (record.attributes[name] for name in names)
    assert logger_name == "some.integration"
    # strict mode over UDP can only show newlines, as RFC 5424 has no escape for them
    newline = "\\n" if mode == "udp-strict" else "\n"
    assert stacktrace.startswith(f"Traceback (most recent call last):{newline}  File ")
    assert 'ValueError: bad "value" [1]' in stacktrace
    assert record.message == f"Failed to update{'\\n' if mode.startswith('udp') else '\n'}second line"
    assert not any(name.startswith("event.data") for name in record.attributes)


@pytest.mark.parametrize("mode", SYSLOG)
@pytest.mark.parametrize("hostname", [None, "ha-upstairs"])
async def test_hostname(hass: HomeAssistant, store: LogStore, mode: str, hostname: str | None) -> None:
    entry = await _setup(hass, store, mode, **({"hostname": hostname} if hostname else {}))
    logging.getLogger("some.integration").error("Failed")

    record = await _only_record(entry, store)
    assert record.hostname == (hostname or socket.gethostname())
