"""Vibration binary sensor for Holyiot BLE."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HolyiotConfigEntry
from .entity import HolyiotEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: HolyiotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([HolyiotVibration(entry.runtime_data, "vibration")])


class HolyiotVibration(HolyiotEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.VIBRATION

    @property
    def is_on(self) -> bool:
        return self._device.vibration
