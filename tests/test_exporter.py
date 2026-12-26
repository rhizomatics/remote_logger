"""The base LogExporter's handling of Home Assistant events, through the OTLP exporter"""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.helpers.area_registry import EVENT_AREA_REGISTRY_UPDATED
from homeassistant.helpers.category_registry import EVENT_CATEGORY_REGISTRY_UPDATED
from homeassistant.helpers.device_registry import EVENT_DEVICE_REGISTRY_UPDATED
from homeassistant.helpers.entity_registry import EVENT_ENTITY_REGISTRY_UPDATED
from homeassistant.helpers.floor_registry import EVENT_FLOOR_REGISTRY_UPDATED
from homeassistant.helpers.label_registry import EVENT_LABEL_REGISTRY_UPDATED

from custom_components.remote_logger.exporter import _event_data_serializer
from custom_components.remote_logger.otel.exporter import OtlpLogExporter

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


@pytest.fixture
def exporter(hass: HomeAssistant, mock_entry_otel: MagicMock) -> OtlpLogExporter:
    return OtlpLogExporter(hass, mock_entry_otel)


def _event(event_type: str, data: dict[str, Any]) -> MagicMock:
    event = MagicMock()
    event.event_type = event_type
    event.time_fired.timestamp.return_value = 1700000000.0
    event.data = data
    return event


def _body(exporter: OtlpLogExporter) -> str:
    return str(exporter._buffer[0].payload["body"]["stringValue"])


@pytest.mark.parametrize(
    ("event_type", "key"),
    [
        (EVENT_DEVICE_REGISTRY_UPDATED, "device_id"),
        (EVENT_ENTITY_REGISTRY_UPDATED, "entity_id"),
        (EVENT_LABEL_REGISTRY_UPDATED, "label_id"),
        (EVENT_AREA_REGISTRY_UPDATED, "area_id"),
        (EVENT_CATEGORY_REGISTRY_UPDATED, "category_id"),
        (EVENT_FLOOR_REGISTRY_UPDATED, "floor_id"),
    ],
)
def test_registry_update_names_what_changed(exporter: OtlpLogExporter, event_type: str, key: str) -> None:
    exporter.handle_ha_event(str(event_type), _event(str(event_type), {key: "kitchen_thing", "action": "update"}))
    body = _body(exporter)
    assert "kitchen_thing" in body
    assert "update" in body


def test_registry_update_without_action(exporter: OtlpLogExporter) -> None:
    event_type = str(EVENT_AREA_REGISTRY_UPDATED)
    exporter.handle_ha_event(event_type, _event(event_type, {"area_id": "kitchen"}))
    assert "???" in _body(exporter)


def test_autoarm_change_message(exporter: OtlpLogExporter) -> None:
    data = {"original_state": "disarmed", "new_state": "armed_home", "change_source": "calendar"}
    exporter.handle_ha_event("autoarm_change", _event("autoarm_change", data))
    body = _body(exporter)
    assert "disarmed" in body
    assert "armed_home" in body
    assert "calendar" in body


def test_system_log_write_call_is_not_counted_twice(exporter: OtlpLogExporter) -> None:
    data = {"domain": "system_log", "service": "write"}
    exporter.handle_ha_event(EVENT_CALL_SERVICE, _event(EVENT_CALL_SERVICE, data))
    assert len(exporter._buffer) == 0


def test_entry_from_remote_logger_itself_is_dropped(exporter: OtlpLogExporter) -> None:
    entry = {"name": "x", "message": ["loop"], "source": ("custom_components/remote_logger/otel/exporter.py", 9)}
    exporter.handle_entry(entry, MagicMock())
    assert len(exporter._buffer) == 0


def test_event_data_serializer_uses_an_enum_value() -> None:
    class Colour(StrEnum):
        RED = "red"

    assert _event_data_serializer(Colour.RED) == "red"


async def test_flush_loop_flushes_until_stopped(exporter: OtlpLogExporter) -> None:
    async def flush_once() -> None:
        exporter.flushing.clear()

    with (
        patch("custom_components.remote_logger.exporter.sleep", AsyncMock()),
        patch.object(exporter, "flush", AsyncMock(side_effect=flush_once)) as flush,
    ):
        await exporter.flush_loop()
    flush.assert_awaited_once()
