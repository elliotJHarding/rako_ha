"""Data update coordinator for RAKO Bridge."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import RAKOBridgeAPI
from .const import DOMAIN, ROOM_TYPE_BLINDS, ROOM_TYPE_LIGHTS, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class RAKODataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching RAKO Bridge data."""

    def __init__(self, hass: HomeAssistant, api: RAKOBridgeAPI) -> None:
        """Initialize the coordinator.

        Args:
            hass: Home Assistant instance
            api: RAKO Bridge API client
        """
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from RAKO Bridge.

        Returns:
            Dictionary with lights and covers data

        Raises:
            UpdateFailed: If update fails
        """
        try:
            raw_data = await self.api.get_devices()
            return self._transform_data(raw_data)

        except Exception as err:
            raise UpdateFailed(f"Error communicating with RAKO Bridge: {err}") from err

    def _transform_data(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Transform raw API data into entity-friendly format.

        Args:
            raw_data: Raw data from API

        Returns:
            Transformed data with separate lights and covers lists
        """
        lights = []
        covers = []

        for room in raw_data.get("rooms", []):
            room_id = room["id"]
            room_name = room["title"]
            room_type = room["type"]
            scenes = room.get("scenes", [])

            for channel in room.get("channels", []):
                channel_data = {
                    "room_id": room_id,
                    "room_name": room_name,
                    "channel_id": channel["id"],
                    "channel_name": channel["name"],
                    "brightness": channel["brightness"],
                }

                # Categorize based on room type
                if room_type == ROOM_TYPE_LIGHTS:
                    channel_data["scenes"] = scenes
                    lights.append(channel_data)
                elif room_type == ROOM_TYPE_BLINDS:
                    # Convert brightness (0-255) to position (0-100)
                    channel_data["position"] = int((channel["brightness"] / 255) * 100)
                    covers.append(channel_data)
                else:
                    # Unknown room type, default to light
                    _LOGGER.warning(
                        "Unknown room type '%s' for room %s, treating as light",
                        room_type,
                        room_name,
                    )
                    channel_data["scenes"] = scenes
                    lights.append(channel_data)

        return {
            "lights": lights,
            "covers": covers,
            "bridge": raw_data.get("bridge", {}),
        }
