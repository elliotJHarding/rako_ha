"""Light platform for RAKO Bridge integration."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import RAKOBridgeAPI
from .const import CMD_ALL_ON, CMD_OFF, DOMAIN, MANUFACTURER, MODEL_LIGHT
from .coordinator import RAKODataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RAKO light entities from a config entry.

    Args:
        hass: Home Assistant instance
        entry: Config entry
        async_add_entities: Callback to add entities
    """
    coordinator: RAKODataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    api: RAKOBridgeAPI = hass.data[DOMAIN][entry.entry_id]["api"]

    # Create light entities
    lights = []
    for light_data in coordinator.data.get("lights", []):
        lights.append(RAKOLight(coordinator, api, light_data))

    async_add_entities(lights)


class RAKOLight(CoordinatorEntity[RAKODataUpdateCoordinator], LightEntity):
    """Representation of a RAKO light."""

    _attr_has_entity_name = True
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_supported_features = LightEntityFeature.EFFECT

    def __init__(
        self,
        coordinator: RAKODataUpdateCoordinator,
        api: RAKOBridgeAPI,
        light_data: dict[str, Any],
    ) -> None:
        """Initialize the light.

        Args:
            coordinator: Data update coordinator
            api: RAKO Bridge API client
            light_data: Light data from coordinator
        """
        super().__init__(coordinator)
        self._api = api

        self._room_id = light_data["room_id"]
        self._room_name = light_data["room_name"]
        self._channel_id = light_data["channel_id"]
        self._channel_name = light_data["channel_name"]
        self._scenes = light_data.get("scenes", [])

        # Set unique ID
        self._attr_unique_id = f"rako_{self._room_id}_{self._channel_id}_light"

        # Set device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, f"room_{self._room_id}")},
            "name": self._room_name,
            "manufacturer": MANUFACTURER,
            "model": MODEL_LIGHT,
        }

    @property
    def name(self) -> str:
        """Return the name of the light."""
        return self._channel_name

    @property
    def is_on(self) -> bool:
        """Return true if light is on."""
        return self.brightness > 0

    @property
    def brightness(self) -> int:
        """Return the brightness of this light between 0..255."""
        for light in self.coordinator.data.get("lights", []):
            if (
                light["room_id"] == self._room_id
                and light["channel_id"] == self._channel_id
            ):
                return light["brightness"]
        return 0

    @property
    def effect_list(self) -> list[str]:
        """Return the list of supported effects (scenes)."""
        return [scene["name"] for scene in self._scenes]

    @property
    def effect(self) -> str | None:
        """Return the current effect (scene).

        Note: The RAKO bridge doesn't report the active scene,
        so we return None. Scenes can still be selected via effect_list.
        """
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on.

        Args:
            **kwargs: Additional arguments (brightness, effect)
        """
        try:
            # Handle scene selection
            if ATTR_EFFECT in kwargs:
                scene_name = kwargs[ATTR_EFFECT]
                # Find scene ID by name
                for scene in self._scenes:
                    if scene["name"] == scene_name:
                        await self._api.set_scene(self._room_id, scene["id"])
                        _LOGGER.debug(
                            "Set scene '%s' for room %s", scene_name, self._room_id
                        )
                        break

            # Handle brightness adjustment
            elif ATTR_BRIGHTNESS in kwargs:
                target_brightness = kwargs[ATTR_BRIGHTNESS]
                current_brightness = self.brightness

                if target_brightness > current_brightness:
                    # Fade up
                    await self._api.fade_channel(
                        self._room_id, self._channel_id, "up_start"
                    )
                    # Calculate approximate delay (rough estimate)
                    delay = (target_brightness - current_brightness) / 255 * 2  # ~2 sec
                    await asyncio.sleep(delay)
                    await self._api.fade_channel(
                        self._room_id, self._channel_id, "up_stop"
                    )
                elif target_brightness < current_brightness:
                    # Fade down
                    await self._api.fade_channel(
                        self._room_id, self._channel_id, "down_start"
                    )
                    delay = (current_brightness - target_brightness) / 255 * 2
                    await asyncio.sleep(delay)
                    await self._api.fade_channel(
                        self._room_id, self._channel_id, "down_stop"
                    )

                _LOGGER.debug(
                    "Set brightness to %s for room %s, channel %s",
                    target_brightness,
                    self._room_id,
                    self._channel_id,
                )

            # Simple turn on
            else:
                await self._api.send_command(
                    self._room_id, self._channel_id, CMD_ALL_ON
                )
                _LOGGER.debug(
                    "Turned on room %s, channel %s", self._room_id, self._channel_id
                )

            # Request coordinator refresh after a short delay
            await asyncio.sleep(0.5)
            await self.coordinator.async_request_refresh()

        except Exception as err:
            _LOGGER.error("Error turning on light: %s", err)
            raise

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off.

        Args:
            **kwargs: Additional arguments (unused)
        """
        try:
            await self._api.send_command(self._room_id, self._channel_id, CMD_OFF)
            _LOGGER.debug(
                "Turned off room %s, channel %s", self._room_id, self._channel_id
            )

            # Request coordinator refresh after a short delay
            await asyncio.sleep(0.5)
            await self.coordinator.async_request_refresh()

        except Exception as err:
            _LOGGER.error("Error turning off light: %s", err)
            raise
