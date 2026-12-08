"""Sensor platform for remote_logger."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import CONF_QUERY_URL, DOMAIN

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from custom_components.remote_logger.exporter import LogExporter
    from custom_components.remote_logger.remote_logger import RemoteLoggerConfigEntry

# Sensors read in-memory counters, so updates do no I/O and need no limit
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class RemoteLoggerDiagnosticEntityDescription(SensorEntityDescription):
    """Describes diagnostic sensor entity."""

    value_fn: Callable[[LogExporter], str | int | float | None]
    attr_fn: Callable[[LogExporter], dict[str, Any]] = lambda _: {}


SENSORS: tuple[RemoteLoggerDiagnosticEntityDescription, ...] = (
    RemoteLoggerDiagnosticEntityDescription(
        key="format_errors",
        translation_key="format_errors",
        native_unit_of_measurement="error",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda exporter: exporter.format_error_count,
        attr_fn=lambda exporter: {
            "last_error_time": exporter.last_format_error,
            "last_error_message": exporter.last_format_error_message,
        },
    ),
    RemoteLoggerDiagnosticEntityDescription(
        key="posting_errors",
        translation_key="posting_errors",
        native_unit_of_measurement="error",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda exporter: exporter.posting_error_count,
        attr_fn=lambda exporter: {
            "last_error_time": exporter.last_posting_error,
            "last_error_message": exporter.last_posting_error_message,
        },
    ),
    RemoteLoggerDiagnosticEntityDescription(
        key="events",
        translation_key="events",
        # changes on most polls, so off unless wanted
        entity_registry_enabled_default=False,
        native_unit_of_measurement="event",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda exporter: exporter.event_count,
        attr_fn=lambda exporter: {"last_event_time": exporter.last_event},
    ),
    RemoteLoggerDiagnosticEntityDescription(
        key="postings",
        translation_key="postings",
        # changes on most polls, so off unless wanted
        entity_registry_enabled_default=False,
        native_unit_of_measurement="posting",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda exporter: exporter.posting_count,
        attr_fn=lambda exporter: {"last_posting_time": exporter.last_posting},
    ),
)


class LoggerEntity(SensorEntity):
    """Represent a diagnostic tracking logger."""

    _attr_should_poll = True
    _attr_has_entity_name = True
    entity_description: RemoteLoggerDiagnosticEntityDescription  # ty: ignore[incompatible-mutable-override]

    def __init__(
        self,
        exporter: LogExporter,
        description: RemoteLoggerDiagnosticEntityDescription,
        device_info: DeviceInfo,
        entry_id: str,
        query_url: str | None = None,
    ) -> None:
        super().__init__()
        self._exporter: LogExporter = exporter
        self.entity_description = description  # pyright: ignore[reportIncompatibleVariableOverride]
        # entry_id, not the user-editable entry title, so renaming the entry keeps the same entities
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = device_info
        self._query_url = query_url

    @property
    def native_value(self) -> str | int | float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Entity state."""
        return self.entity_description.value_fn(self._exporter)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Entity state attributes."""
        attributes = self.entity_description.attr_fn(self._exporter)
        if self._query_url:
            # for dashboards and templates to link to the destination's search page
            attributes["query_url"] = self._query_url
        return attributes


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RemoteLoggerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up remote_logger sensors from a config entry."""
    exporter: LogExporter = entry.runtime_data.exporter
    # None, not "", when cleared: the device registry refuses an empty link, and None removes an old one
    query_url: str | None = entry.data.get(CONF_QUERY_URL) or None
    device_info = DeviceInfo(
        entry_type=DeviceEntryType.SERVICE,
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="Rhizomatics",
        name=f"{exporter.name} Remote Logger",
        configuration_url=query_url,
    )
    async_add_entities(
        LoggerEntity(exporter, description, device_info, entry.entry_id, query_url) for description in SENSORS
    )

    # Remove any disabled duplicate devices for this config entry that are not
    # the canonical one (identified by entry.entry_id). These can accumulate
    # when the integration previously used endpoint-derived identifiers.
    registry: dr.DeviceRegistry = dr.async_get(hass)
    canonical_id: tuple[str, str] = (DOMAIN, entry.entry_id)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if canonical_id not in device.identifiers and device.disabled:
            registry.async_remove_device(device.id)
