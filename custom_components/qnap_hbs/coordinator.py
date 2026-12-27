from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HbsAuthError, HbsClient, HbsError
from .const import DOMAIN, IDLE_INTERVAL, RUNNING_INTERVAL

_LOGGER = logging.getLogger(__name__)


class HbsCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: HbsClient) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=IDLE_INTERVAL
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            jobs = await self.client.get_jobs()
        except HbsAuthError as err:
            # Stops polling and asks for the password, so QTS does not block us.
            raise ConfigEntryAuthFailed(str(err)) from err
        except HbsError as err:
            raise UpdateFailed(str(err)) from err

        running = any(
            (job.get("statistics") or {}).get("status") == "Running"
            for job in jobs.values()
        )
        self.update_interval = RUNNING_INTERVAL if running else IDLE_INTERVAL
        return jobs
