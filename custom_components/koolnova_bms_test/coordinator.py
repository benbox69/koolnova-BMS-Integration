""" for Coordinator integration. """
from __future__ import annotations
from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import (
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    MAX_TOLERATED_POLL_FAILURES,
)

from .koolnova.device import Koolnova

_LOGGER = logging.getLogger(__name__)

class KoolnovaCoordinator(DataUpdateCoordinator):
    """ koolnova coordinator """

    def __init__(self,
                    hass: HomeAssistant, 
                    device: Koolnova,
                    update_interval_seconds:int = DEFAULT_UPDATE_INTERVAL,
                ) -> None:
        """ Class constructor """
        self._device = device
        self._failed_polls = 0
        super().__init__(
            hass,
            _LOGGER,
            # Name of the data. For logging purposes.
            name=DOMAIN,
            update_method=self._async_update_data,
            # Polling interval. Will only be polled if there are subscribers.
            update_interval=timedelta(seconds=update_interval_seconds),
        )

    async def _async_update_data(self) -> dict:
        """ Fetch data from the Koolnova device. """
        try:
            data = await self._device.async_update_all_areas()
            error = None if data is not None else "Koolnova device returned no update data"
        except Exception as err:
            data = None
            error = f"Error communicating with Koolnova device: {err}"

        if data is not None:
            if self._failed_polls:
                _LOGGER.info("Koolnova device answering again after %s failed poll(s)",
                             self._failed_polls)
            self._failed_polls = 0
            return data

        self._failed_polls += 1
        if self.data is not None and self._failed_polls <= MAX_TOLERATED_POLL_FAILURES:
            # Keep the last good values for a short hiccup instead of making
            # every entity unavailable until the next successful poll.
            _LOGGER.warning("%s (failed poll %s/%s, keeping last values)",
                            error, self._failed_polls, MAX_TOLERATED_POLL_FAILURES)
            return self.data
        raise UpdateFailed(error)
