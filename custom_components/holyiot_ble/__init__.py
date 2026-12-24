"""Holyiot BLE tags (stock firmware) via passive Bluetooth."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .device import HolyiotDevice

PLATFORMS = [Platform.BINARY_SENSOR, Platform.EVENT, Platform.SENSOR]

type HolyiotConfigEntry = ConfigEntry[HolyiotDevice]


async def async_setup_entry(hass: HomeAssistant, entry: HolyiotConfigEntry) -> bool:
    """Set up a tag from a config entry."""
    device = HolyiotDevice(hass, entry.data[CONF_ADDRESS], entry.title, entry.options)
    entry.runtime_data = device
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(device.async_start())
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HolyiotConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: HolyiotConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
