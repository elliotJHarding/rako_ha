"""Cover platform for RAKO Bridge integration."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import RAKOBridgeAPI
from .const import DOMAIN, MANUFACTURER, MODEL_COVER
from .coordinator import RAKODataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RAKO cover entities from a config entry.

    Args:
        hass: Home Assistant instance
        entry: Config entry
        async_add_entities: Callback to add entities
    """
    coordinator: RAKODataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    api: RAKOBridgeAPI = hass.data[DOMAIN][entry.entry_id]["api"]

    # Create cover entities
    covers = []
    for cover_data in coordinator.data.get("covers", []):
        covers.append(RAKOCover(coordinator, api, cover_data))

    async_add_entities(covers)


class RAKOCover(CoordinatorEntity[RAKODataUpdateCoordinator], CoverEntity):
    """Representation of a RAKO cover (blind)."""

    _attr_has_entity_name = True
    _attr_device_class = CoverDeviceClass.BLIND
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(
        self,
        coordinator: RAKODataUpdateCoordinator,
        api: RAKOBridgeAPI,
        cover_data: dict[str, Any],
    ) -> None:
        """Initialize the cover.

        Args:
            coordinator: Data update coordinator
            api: RAKO Bridge API client
            cover_data: Cover data from coordinator
        """
        super().__init__(coordinator)
        self._api = api

        self._room_id = cover_data["room_id"]
        self._room_name = cover_data["room_name"]
        self._channel_id = cover_data["channel_id"]
        self._channel_name = cover_data["channel_name"]

        # Set unique ID
        self._attr_unique_id = f"rako_{self._room_id}_{self._channel_id}_cover"

        # Set device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, f"room_{self._room_id}")},
            "name": self._room_name,
            "manufacturer": MANUFACTURER,
            "model": MODEL_COVER,
        }

    @property
    def name(self) -> str:
        """Return the name of the cover."""
        return self._channel_name

    @property
    def is_closed(self) -> bool:
        """Return if the cover is closed."""
        return self.current_cover_position == 0

    @property
    def current_cover_position(self) -> int:
        """Return current position of cover (0 closed, 100 open)."""
        for cover in self.coordinator.data.get("covers", []):
            if (
                cover["room_id"] == self._room_id
                and cover["channel_id"] == self._channel_id
            ):
                return cover["position"]
        return 0

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the cover.

        Args:
            **kwargs: Additional arguments (unused)
        """
        try:
            # Fade up to 100%
            await self._api.fade_channel(self._room_id, self._channel_id, "up_start")
            # Estimate time to fully open (assuming ~3 seconds for full range)
            await asyncio.sleep(3)
            await self._api.fade_channel(self._room_id, self._channel_id, "up_stop")

            _LOGGER.debug(
                "Opened cover for room %s, channel %s", self._room_id, self._channel_id
            )

            # Request coordinator refresh
            await asyncio.sleep(0.5)
            await self.coordinator.async_request_refresh()

        except Exception as err:
            _LOGGER.error("Error opening cover: %s", err)
            raise

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the cover.

        Args:
            **kwargs: Additional arguments (unused)
        """
        try:
            # Fade down to 0%
            await self._api.fade_channel(
                self._room_id, self._channel_id, "down_start"
            )
            # Estimate time to fully close
            await asyncio.sleep(3)
            await self._api.fade_channel(self._room_id, self._channel_id, "down_stop")

            _LOGGER.debug(
                "Closed cover for room %s, channel %s", self._room_id, self._channel_id
            )

            # Request coordinator refresh
            await asyncio.sleep(0.5)
            await self.coordinator.async_request_refresh()

        except Exception as err:
            _LOGGER.error("Error closing cover: %s", err)
            raise

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move the cover to a specific position.

        Args:
            **kwargs: Additional arguments (position required)
        """
        try:
            target_position = kwargs.get(ATTR_POSITION, 50)
            current_position = self.current_cover_position

            if target_position > current_position:
                # Need to open (fade up)
                await self._api.fade_channel(
                    self._room_id, self._channel_id, "up_start"
                )
                # Calculate approximate delay
                # Assuming full range takes ~3 seconds
                delay = (target_position - current_position) / 100 * 3
                await asyncio.sleep(delay)
                await self._api.fade_channel(
                    self._room_id, self._channel_id, "up_stop"
                )

            elif target_position < current_position:
                # Need to close (fade down)
                await self._api.fade_channel(
                    self._room_id, self._channel_id, "down_start"
                )
                delay = (current_position - target_position) / 100 * 3
                await asyncio.sleep(delay)
                await self._api.fade_channel(
                    self._room_id, self._channel_id, "down_stop"
                )

            _LOGGER.debug(
                "Set cover position to %s for room %s, channel %s",
                target_position,
                self._room_id,
                self._channel_id,
            )

            # Request coordinator refresh
            await asyncio.sleep(0.5)
            await self.coordinator.async_request_refresh()

        except Exception as err:
            _LOGGER.error("Error setting cover position: %s", err)
            raise
