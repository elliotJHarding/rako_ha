"""API client for RAKO Bridge."""
from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import Any

import aiohttp
import async_timeout

from .const import DEFAULT_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class RAKOBridgeAPI:
    """API client for communicating with RAKO Bridge."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        """Initialize the API client.

        Args:
            host: IP address or hostname of the RAKO Bridge
            session: aiohttp ClientSession for making requests
        """
        self.host = host
        self.session = session
        self.base_url = f"http://{host}"

    async def get_devices(self) -> dict[str, Any]:
        """Fetch device information from the RAKO Bridge.

        Returns:
            Dictionary containing bridge info, rooms, channels, and scenes

        Raises:
            aiohttp.ClientError: If the request fails
            ET.ParseError: If XML parsing fails
        """
        url = f"{self.base_url}/rako.xml"

        try:
            async with async_timeout.timeout(DEFAULT_TIMEOUT):
                async with self.session.get(url) as response:
                    response.raise_for_status()
                    xml_data = await response.text()

            return self._parse_rako_xml(xml_data)

        except aiohttp.ClientError as err:
            _LOGGER.error("Error fetching devices from RAKO Bridge: %s", err)
            raise
        except ET.ParseError as err:
            _LOGGER.error("Error parsing XML from RAKO Bridge: %s", err)
            raise

    async def send_command(
        self, room: int, channel: str | int, command: int
    ) -> bool:
        """Send a command to the RAKO Bridge.

        Args:
            room: Room ID
            channel: Channel ID or "All" for all channels
            command: Command code (see const.py for mappings)

        Returns:
            True if command was sent successfully

        Raises:
            aiohttp.ClientError: If the request fails
        """
        url = f"{self.base_url}/rako.cgi"
        params = {"room": room, "ch": channel, "com": command}

        try:
            async with async_timeout.timeout(DEFAULT_TIMEOUT):
                async with self.session.post(url, params=params) as response:
                    response.raise_for_status()
                    _LOGGER.debug(
                        "Sent command: room=%s, ch=%s, com=%s", room, channel, command
                    )
                    return True

        except aiohttp.ClientError as err:
            _LOGGER.error(
                "Error sending command to RAKO Bridge (room=%s, ch=%s, com=%s): %s",
                room,
                channel,
                command,
                err,
            )
            raise

    async def set_scene(self, room: int, scene: int) -> bool:
        """Set a scene for a room.

        Args:
            room: Room ID
            scene: Scene ID (1-4)

        Returns:
            True if scene was set successfully
        """
        # Scene command is just the scene number
        return await self.send_command(room, "All", scene)

    async def fade_channel(
        self, room: int, channel: int, direction: str
    ) -> bool:
        """Start/stop fading a channel.

        Args:
            room: Room ID
            channel: Channel ID
            direction: "up_start", "up_stop", "down_start", or "down_stop"

        Returns:
            True if command was sent successfully
        """
        from .const import (
            CMD_FADE_DOWN_START,
            CMD_FADE_DOWN_STOP,
            CMD_FADE_UP_START,
            CMD_FADE_UP_STOP,
        )

        command_map = {
            "up_start": CMD_FADE_UP_START,
            "up_stop": CMD_FADE_UP_STOP,
            "down_start": CMD_FADE_DOWN_START,
            "down_stop": CMD_FADE_DOWN_STOP,
        }

        if direction not in command_map:
            raise ValueError(f"Invalid direction: {direction}")

        command = command_map[direction]
        return await self.send_command(room, channel, command)

    async def validate_connection(self) -> bool:
        """Validate connection to the RAKO Bridge.

        Returns:
            True if connection is successful, False otherwise
        """
        try:
            await self.get_devices()
            return True
        except (aiohttp.ClientError, ET.ParseError):
            return False

    def _parse_rako_xml(self, xml_string: str) -> dict[str, Any]:
        """Parse XML response from RAKO Bridge.

        Args:
            xml_string: Raw XML string from /rako.xml endpoint

        Returns:
            Dictionary with structured device information
        """
        root = ET.fromstring(xml_string)

        # Parse bridge info
        info = root.find("info")
        bridge_info = {}
        if info is not None:
            bridge_info = {
                "version": info.findtext("version", ""),
                "build_date": info.findtext("buildDate", ""),
                "hostname": info.findtext("hostName", ""),
                "ip": info.findtext("hostIP", ""),
                "mac": info.findtext("hostMAC", ""),
            }

        # Parse rooms and channels
        rooms = []
        rooms_element = root.find("rooms")

        if rooms_element is not None:
            for room in rooms_element.findall("Room"):
                room_id = int(room.get("id", 0))
                room_type = room.findtext("Type", "")
                room_title = room.findtext("Title", f"Room {room_id}")

                # Parse scenes for this room
                scenes = []
                for scene in room.findall("Scene"):
                    scene_id = int(scene.get("id", 0))
                    scene_name = scene.findtext("Name", f"Scene {scene_id}")
                    scenes.append({"id": scene_id, "name": scene_name})

                # Parse channels for this room
                channels = []
                for channel in room.findall("Channel"):
                    channel_id = int(channel.get("id", 0))
                    channel_type = channel.findtext("type", "Default")
                    channel_name = channel.findtext("Name", f"Channel {channel_id}")
                    levels_hex = channel.findtext("Levels", "00" * 16)

                    # Parse first byte of Levels hex string for current brightness
                    # FF = 255 (100%), 00 = 0 (0%)
                    brightness = int(levels_hex[:2], 16) if levels_hex else 0

                    channels.append({
                        "id": channel_id,
                        "type": channel_type,
                        "name": channel_name,
                        "brightness": brightness,
                    })

                rooms.append({
                    "id": room_id,
                    "type": room_type,
                    "title": room_title,
                    "scenes": scenes,
                    "channels": channels,
                })

        return {
            "bridge": bridge_info,
            "rooms": rooms,
        }
