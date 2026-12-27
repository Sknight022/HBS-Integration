from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HbsCoordinator


class HbsJobEntity(CoordinatorEntity[HbsCoordinator]):
    """One device per HBS job."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HbsCoordinator, job_id: str, key: str) -> None:
        super().__init__(coordinator)
        self.job_id = job_id
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{job_id}_{key}"
        self._attr_translation_key = key
        job = coordinator.data[job_id]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{job_id}")},
            name=f"HBS {job.get('name') or job_id}",
            manufacturer="QNAP",
            model=f"HBS 3 {job.get('job_type', '')} job".replace("  ", " "),
        )

    @property
    def job(self) -> dict[str, Any]:
        return self.coordinator.data.get(self.job_id, {})

    @property
    def statistics(self) -> dict[str, Any]:
        return self.job.get("statistics") or {}

    @property
    def available(self) -> bool:
        return super().available and self.job_id in self.coordinator.data


def add_job_entities(
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[HbsCoordinator, str], Iterable[Entity]],
) -> None:
    """Add entities for current jobs and for jobs created later."""
    coordinator: HbsCoordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_new() -> None:
        new = set(coordinator.data) - known
        known.update(new)
        if new:
            async_add_entities(e for job_id in new for e in factory(coordinator, job_id))

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))
