# Holyiot BLE

Home Assistant custom integration for Holyiot nRF52 tags running the **stock firmware**.
It listens passively to the `0x5242` service data frame through every Bluetooth adapter
and ESPHome Bluetooth proxy that HA already has. It needs no flashing, no connection and no extra libraries.

Frame layout (confirmed on a tag with stock firmware):
byte 1 = battery %, bytes 2-7 = MAC, byte 10 = event type, byte 11 = triggered flag.
`06 00` = idle, `06 01` = button pressed, `04 01` = vibration.

The `0x5242` frame is sent in the **scan response**, so the adapter or proxy that hears the tag
must scan **actively** (ESPHome: `esp32_ble_tracker: scan_parameters: active: true`).

## Install

Copy `custom_components/holyiot_ble` into your HA `config/custom_components/` and restart.
The tag should be discovered automatically. If it isn't, add **Holyiot BLE** via *Settings → Devices & services*.

## Entities

| Entity | Notes |
|---|---|
| Vibration (binary sensor) | On while vibration frames arrive; turns off after the off delay (default 5 s) |
| Battery | Byte 1 |
| Button (event) | Only created once a button code is set in the options |
| Signal strength, Event code, Raw payload | Diagnostic, disabled by default |

## Options

*Configure* sets the vibration code (default 4), button code (default 6, -1 disables the Button entity)
and vibration off delay (default 5 s). Codes are entered in decimal.

A press fires on the change from idle to `06 01`, so repeated adverts and the release
don't trigger it twice. For extra detail, add `custom_components.holyiot_ble: debug` to `logger:`.
That logs every new frame.
