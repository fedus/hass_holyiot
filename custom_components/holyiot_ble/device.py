"""Passive BLE listener holding the state of one Holyiot tag."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import logging
import time
from typing import Any

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later

from .const import (
    CONF_BUTTON_CODE,
    CONF_OFF_DELAY,
    CONF_VIBRATION_CODE,
    DEFAULT_BUTTON_CODE,
    DEFAULT_OFF_DELAY,
    DEFAULT_VIBRATION_CODE,
    EVENT_PRESS,
    REFRESH_INTERVAL,
    SERVICE_UUID,
)
from .parser import HolyiotFrame, parse

_LOGGER = logging.getLogger(__name__)

Listener = Callable[[str | None], None]


class HolyiotDevice:
    """Receives advertisements from every adapter/proxy and tracks state."""

    def __init__(
        self, hass: HomeAssistant, address: str, name: str, options: Mapping[str, Any]
    ) -> None:
        self.hass = hass
        self.address = address
        self.name = name
        self.vibration_code = int(options.get(CONF_VIBRATION_CODE, DEFAULT_VIBRATION_CODE))
        self.button_code = int(options.get(CONF_BUTTON_CODE, DEFAULT_BUTTON_CODE))
        self.off_delay = float(options.get(CONF_OFF_DELAY, DEFAULT_OFF_DELAY))

        self.frame: HolyiotFrame | None = None
        self.rssi: int | None = None
        self.available = False
        self.vibration = False

        self._listeners: list[Listener] = []
        self._off_unsub: CALLBACK_TYPE | None = None
        self._last_notify = 0.0

    @callback
    def async_add_listener(self, listener: Listener) -> CALLBACK_TYPE:
        """Register an entity; called with an event name or None."""
        self._listeners.append(listener)

        @callback
        def _remove() -> None:
            self._listeners.remove(listener)

        return _remove

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Start listening; returns a function that stops everything."""
        unsubs = [
            bluetooth.async_register_callback(
                self.hass,
                self._async_handle_adv,
                BluetoothCallbackMatcher(address=self.address, connectable=False),
                BluetoothScanningMode.PASSIVE,
            ),
            bluetooth.async_track_unavailable(
                self.hass, self._async_handle_unavailable, self.address, connectable=False
            ),
        ]
        # Seed battery/RSSI from the cache, without replaying events.
        if info := bluetooth.async_last_service_info(
            self.hass, self.address, connectable=False
        ):
            self._process(info, replay=True)

        @callback
        def _stop() -> None:
            for unsub in unsubs:
                unsub()
            self._cancel_off_timer()

        return _stop

    @callback
    def _async_handle_adv(
        self, service_info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        self._process(service_info, replay=False)

    @callback
    def _process(self, service_info: BluetoothServiceInfoBleak, *, replay: bool) -> None:
        changed = not self.available
        self.available = True
        self.rssi = service_info.rssi
        event: str | None = None

        frame = parse(service_info.service_data.get(SERVICE_UUID))
        if frame is not None:
            prev = self.frame

            # Vibration: every matching advert keeps it on, timer turns it off.
            if not replay and frame.event == self.vibration_code and frame.state:
                self._restart_off_timer()
                if not self.vibration:
                    self.vibration = True
                    changed = True

            if prev is None or frame.raw != prev.raw:
                # Button: fire on the edge into a button frame, not on repeats.
                if (
                    not replay
                    and prev is not None
                    and self.button_code >= 0
                    and frame.event == self.button_code
                    and frame.state  # 06 01 = pressed, 06 00 = idle
                    and (prev.event, prev.state) != (frame.event, frame.state)
                ):
                    event = EVENT_PRESS
                _LOGGER.debug(
                    "%s frame %s (event=0x%02x state=0x%02x battery=%s)",
                    self.address, frame.raw.hex(), frame.event, frame.state, frame.battery,
                )
                self.frame = frame
                changed = True

        now = time.monotonic()
        if changed or event or now - self._last_notify >= REFRESH_INTERVAL:
            self._last_notify = now
            self._notify(event)

    @callback
    def _async_handle_unavailable(self, _info: BluetoothServiceInfoBleak) -> None:
        _LOGGER.debug("%s is no longer seen", self.address)
        self.available = False
        self.vibration = False
        self._cancel_off_timer()
        self._notify(None)

    @callback
    def _restart_off_timer(self) -> None:
        self._cancel_off_timer()
        self._off_unsub = async_call_later(self.hass, self.off_delay, self._async_vibration_off)

    @callback
    def _cancel_off_timer(self) -> None:
        if self._off_unsub:
            self._off_unsub()
            self._off_unsub = None

    @callback
    def _async_vibration_off(self, _now: Any) -> None:
        self._off_unsub = None
        self.vibration = False
        self._notify(None)

    @callback
    def _notify(self, event: str | None) -> None:
        for listener in list(self._listeners):
            listener(event)
