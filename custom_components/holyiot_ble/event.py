"""Button event entity for Holyiot BLE (only when a button code is set)."""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HolyiotConfigEntry
from .const import EVENT_PRESS
from .entity import HolyiotEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: HolyiotConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    device = entry.runtime_data
    if device.button_code >= 0:
        async_add_entities([HolyiotButton(device, "button")])


class HolyiotButton(HolyiotEntity, EventEntity):
    _attr_device_class = EventDeviceClass.BUTTON
    _attr_event_types = [EVENT_PRESS]

    @callback
    def _handle_update(self, event: str | None) -> None:
        if event == EVENT_PRESS:
            self._trigger_event(EVENT_PRESS)
        self.async_write_ha_state()
