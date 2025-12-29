# RAKO Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/custom-components/hacs)

Home Assistant custom integration for RAKO Bridge (RA-BRIDGE) lighting and blind control.

## Features

- **Light Control**: Full control of RAKO lights including on/off, brightness, and scene selection
- **Scene Support**: Access predefined scenes (On, Dimmed, Movie, etc.) as light effects
- **Blind Control**: Control RAKO blinds with open/close and position setting
- **Auto Discovery**: Automatically discovers all rooms and channels from your RAKO Bridge
- **Local Polling**: Fast response times with 15-second polling interval
- **UI Configuration**: Easy setup through Home Assistant's UI (no YAML required)

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Click on "Integrations"
3. Click the three dots in the top right corner
4. Select "Custom repositories"
5. Add this repository URL: `https://github.com/elliot/rako-ha`
6. Select "Integration" as the category
7. Click "Add"
8. Search for "RAKO Bridge" in HACS
9. Click "Download"
10. Restart Home Assistant

### Manual Installation

1. Download the `custom_components/rako` folder from this repository
2. Copy it to your Home Assistant `custom_components` directory
3. Restart Home Assistant

## Configuration

1. Go to **Settings** → **Devices & Services**
2. Click **Add Integration**
3. Search for **RAKO Bridge**
4. Enter the IP address of your RAKO Bridge (e.g., `192.168.4.34`)
5. Click **Submit**

The integration will automatically discover all lights and blinds configured on your RAKO Bridge.

## Usage

### Lights

All RAKO light channels are added as light entities in Home Assistant:

- **Turn On/Off**: Use standard Home Assistant light controls
- **Brightness**: Adjust brightness using the slider (uses fade up/down commands)
- **Scenes**: Select predefined scenes from the "Effects" dropdown

**Example Automation:**
```yaml
automation:
  - alias: "Cinema Movie Mode"
    trigger:
      - platform: state
        entity_id: media_player.living_room
        to: "playing"
    action:
      - service: light.turn_on
        target:
          entity_id: light.cinema_front_spotlights
        data:
          effect: "Movie"
```

### Blinds

RAKO blind channels are added as cover entities:

- **Open/Close**: Use standard cover controls
- **Position**: Set specific position (0-100%)

**Example Automation:**
```yaml
automation:
  - alias: "Open Blinds at Sunrise"
    trigger:
      - platform: sun
        event: sunrise
    action:
      - service: cover.open_cover
        target:
          entity_id: cover.cinema_blinds
```

## Supported Devices

- **RAKO Bridge** (RA-BRIDGE) - All versions
- **Light Channels** - All RAKO light channels
- **Blind Channels** - All RAKO blind/cover channels

## Known Limitations

1. **Brightness Control**: Uses timed fade commands, so brightness adjustments are approximate
2. **No Push Updates**: The integration polls the bridge every 15 seconds (no real-time state updates)
3. **Scene State**: The bridge doesn't report which scene is active, so the current effect is not displayed
4. **Password Protection**: Password-protected bridges are not currently supported

## Troubleshooting

### Cannot Connect to Bridge

- Verify the RAKO Bridge is powered on and connected to your network
- Check that the IP address is correct
- Ensure Home Assistant can reach the bridge (same network/VLAN)
- Try accessing `http://<bridge-ip>/rako.xml` in a browser to test connectivity

### Devices Not Appearing

- The integration only discovers devices that are configured in the RAKO Bridge
- Check your bridge configuration at `http://<bridge-ip>`
- Try reloading the integration: **Settings** → **Devices & Services** → **RAKO Bridge** → **⋮** → **Reload**

### State Not Updating

- State updates occur every 15 seconds
- If a device was physically controlled, wait up to 15 seconds for the state to sync
- Check Home Assistant logs for any errors

## Development

This integration was built from scratch following Home Assistant best practices:

- Uses `DataUpdateCoordinator` for efficient polling
- Implements `CoordinatorEntity` to prevent duplicate updates
- Full async/await support
- Comprehensive error handling
- Type hints throughout

## Support

For issues, feature requests, or questions:
- [GitHub Issues](https://github.com/elliot/rako-ha/issues)

## License

MIT License - See LICENSE file for details

## Credits

Developed based on the RAKO Bridge HTTP API specification and Home Assistant developer documentation.

## Changelog

### 1.0.0 (Initial Release)
- Light control with brightness and scenes
- Blind control with position setting
- UI-based configuration flow
- Auto-discovery of devices
- HACS compatibility
