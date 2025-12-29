"""Constants for the RAKO Bridge integration."""
from datetime import timedelta
from typing import Final

DOMAIN: Final = "rako"

# Configuration
CONF_HOST: Final = "host"

# Defaults
DEFAULT_HOST: Final = "192.168.4.34"
DEFAULT_TIMEOUT: Final = 10
DEFAULT_NAME: Final = "RAKO Bridge"

# Update interval
UPDATE_INTERVAL: Final = timedelta(seconds=15)

# Platforms
PLATFORMS: Final = ["light", "cover"]

# RAKO Command mappings
CMD_OFF: Final = 0
CMD_FADE_UP_START: Final = 1
CMD_FADE_DOWN_START: Final = 2
CMD_ALL_ON: Final = 3
CMD_FADE_UP_STOP: Final = 15
CMD_FADE_DOWN_STOP: Final = 16

# Room types
ROOM_TYPE_LIGHTS: Final = "Lights"
ROOM_TYPE_BLINDS: Final = "Blinds"

# Device info
MANUFACTURER: Final = "RAKO"
MODEL_BRIDGE: Final = "RA-BRIDGE"
MODEL_LIGHT: Final = "Light Channel"
MODEL_COVER: Final = "Blind Channel"
