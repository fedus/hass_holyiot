"""Constants for the Holyiot BLE integration."""

from __future__ import annotations

DOMAIN = "holyiot_ble"

# Service data UUID the stock Holyiot firmware uses for its sensor frame.
SERVICE_UUID = "00005242-0000-1000-8000-00805f9b34fb"

CONF_VIBRATION_CODE = "vibration_code"
CONF_BUTTON_CODE = "button_code"
CONF_OFF_DELAY = "off_delay"

DEFAULT_VIBRATION_CODE = 0x04
DEFAULT_BUTTON_CODE = 0x06  # -1 = button event entity disabled
DEFAULT_OFF_DELAY = 5.0

# Re-publish unchanged state (RSSI) at most this often, to keep HA quiet.
REFRESH_INTERVAL = 30.0

EVENT_PRESS = "press"
