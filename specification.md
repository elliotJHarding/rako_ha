
# RAKO Home Assistant Integration

This project will contain a home assistant integration that will allow 
home assistant to:
- Connect to a RAKO Bridge (RA-BRIDGE) on the network
- Sync available devices from the bridge to home assistant devices and entities
- Provide control of the rako devices in home assistant 
- Sync the current state of devices to home assistant

## Important technical information

The RAKO bridge is a device on the local network
It is currently accessible at http://192.168.4.34/

Accessing http://192/168.4.34/rako.xml provides the current RF devices connected to the bridge.

```xml
<rako>
    <info>
        <version>2.5.0 RA</version>
        <buildDate>Sep 26 2019 16:03:54</buildDate>
        <hostName>RAKOBRIDGE</hostName>
        <hostIP>192.168.4.34</hostIP>
        <hostMAC>00:04:A3:4B:F8:D0</hostMAC>
        <hwStatus>15</hwStatus>
        <dbVersion>-18</dbVersion>
    </info>
    <config>
        <requirepassword/>
        <passhash>NAN</passhash>
        <charset>UTF-8</charset>
    </config>
    <rooms>
        <Room id="9">
            <Type>Lights</Type>
            <Title>Cinema</Title>
            <mode>4+OFF</mode>
            <Scene id="1">
                <Name>On</Name>
            </Scene>
            <Scene id="2">
                <Name>Dimmed</Name>
            </Scene>
            <Scene id="3">
                <Name>Rear Only</Name>
            </Scene>
            <Scene id="4">
                <Name>Movie</Name>
            </Scene>
            <Channel id="1">
                <type>Slider</type>
                <Name>Front Spotlights</Name>
                <Levels>FF4D0000000000000000000000000000</Levels>
            </Channel>
            <Channel id="2">
                <type>Slider</type>
                <Name>Rear Spotlights</Name>
                <Levels>FF804C00000000000000000000000000</Levels>
            </Channel>
            <Channel id="3">
                <type>Slider</type>
                <Name>Picture</Name>
                <Levels>FF00FF00000000000000000000000000</Levels>
            </Channel>
            <Channel id="4">
                <type>Default</type>
                <Name>Front LEDs</Name>
                <Levels>FF000000000000000000000000000000</Levels>
            </Channel>
        </Room>
        <Room id="10">
            <Type>Blinds</Type>
            <Title>Cinema</Title>
            <Channel id="1">
                <type>Slider</type>
                <Name>Blinds</Name>
                <Levels>8CBF7F3F000000000000000000000000</Levels>
            </Channel>
        </Room>
    </rooms>
</rako>
```

This describes a single room with both lights and blinds. 

The webpage presented at the above IP has a remote control function.
By inspecting the web requests sent when performing actions
I have determined the commands are sent by http requests to the bridge

All Lights on:
curl 'http://192.168.4.34/rako.cgi?room=9&ch=All&com=3' \
  -X 'POST' \

Rear lights 

off:
curl 'http://192.168.4.34/rako.cgi?room=9&ch=2&com=0' \
  -X 'POST' \

fade up (2 requests sent):
curl 'http://192.168.4.34/rako.cgi?room=9&ch=2&com=1' \
  -X 'POST' 
curl 'http://192.168.4.34/rako.cgi?room=9&ch=2&com=15' \
  -X 'POST' 
