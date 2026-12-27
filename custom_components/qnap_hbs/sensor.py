from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import parse_time
from .entity import HbsJobEntity, add_job_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    add_job_entities(
        entry,
        async_add_entities,
        lambda coordinator, job_id: (
            StatusSensor(coordinator, job_id, "status"),
            ProgressSensor(coordinator, job_id, "progress"),
            LastRunSensor(coordinator, job_id, "last_run"),
        ),
    )


class StatusSensor(HbsJobEntity, SensorEntity):
    @property
    def native_value(self) -> str | None:
        return self.statistics.get("status")


class ProgressSensor(HbsJobEntity, SensorEntity):
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> float | None:
        value = self.statistics.get("progress")
        return value if isinstance(value, (int, float)) else None


class LastRunSensor(HbsJobEntity, SensorEntity):
    """When the most recent run started."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        return parse_time(self.statistics.get("start_time"))
