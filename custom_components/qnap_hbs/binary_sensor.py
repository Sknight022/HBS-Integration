from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import PROBLEM_STATUSES
from .entity import HbsJobEntity, add_job_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    add_job_entities(
        entry,
        async_add_entities,
        lambda coordinator, job_id: (ProblemSensor(coordinator, job_id, "problem"),),
    )


class ProblemSensor(HbsJobEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool | None:
        status = self.statistics.get("status")
        return None if status is None else status in PROBLEM_STATUSES
