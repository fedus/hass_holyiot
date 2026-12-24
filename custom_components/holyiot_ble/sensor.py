"""Sensors for Holyiot BLE."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import HolyiotConfigEntry
from .device import HolyiotDevice
from .entity import HolyiotEntity


@dataclass(frozen=True, kw_only=True)
class HolyiotSensorDescription(SensorEntityDescription):
    value_fn: Callable[[HolyiotDevice], StateType]


SENSORS: tuple[HolyiotSensorDescription, ...] = (
    HolyiotSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.frame.battery if d.frame else None,
    ),
    HolyiotSensorDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.rssi,
    ),
    HolyiotSensorDescription(
        key="event_code",
        name="Event code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: f"0x{d.frame.event:02x}/0x{d.frame.state:02x}" if d.frame else None,
    ),
    HolyiotSensorDescription(
        key="raw",
        name="Raw payload",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.frame.raw.hex() if d.frame else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HolyiotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    device = entry.runtime_data
    async_add_entities(HolyiotSensor(device, desc) for desc in SENSORS)


class HolyiotSensor(HolyiotEntity, SensorEntity):
    entity_description: HolyiotSensorDescription

    def __init__(self, device: HolyiotDevice, description: HolyiotSensorDescription) -> None:
        super().__init__(device, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        return self.entity_description.value_fn(self._device)
