"""Config flow for Holyiot BLE."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import (
    CONF_BUTTON_CODE,
    CONF_OFF_DELAY,
    CONF_VIBRATION_CODE,
    DEFAULT_BUTTON_CODE,
    DEFAULT_OFF_DELAY,
    DEFAULT_VIBRATION_CODE,
    DOMAIN,
    SERVICE_UUID,
)


def _title(info: BluetoothServiceInfoBleak) -> str:
    if info.name and info.name.replace("-", ":").upper() != info.address.upper():
        return info.name
    return f"Holyiot {info.address[-5:].replace(':', '')}"


class HolyiotConfigFlow(ConfigFlow, domain=DOMAIN):
    """Discover tags via the 0x5242 service data matcher."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._candidates: dict[str, str] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if SERVICE_UUID not in discovery_info.service_data:
            return self.async_abort(reason="not_supported")
        self._discovery = discovery_info
        self.context["title_placeholders"] = {"name": _title(discovery_info)}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._discovery is not None
        title = _title(self._discovery)
        if user_input is not None:
            return self.async_create_entry(
                title=title, data={CONF_ADDRESS: self._discovery.address}
            )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm", description_placeholders={"name": title}
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=self._candidates[address], data={CONF_ADDRESS: address}
            )

        configured = self._async_current_ids(include_ignore=False)
        for info in async_discovered_service_info(self.hass, connectable=False):
            if SERVICE_UUID in info.service_data and info.address not in configured:
                self._candidates[info.address] = _title(info)
        if not self._candidates:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {a: f"{n} ({a})" for a, n in self._candidates.items()}
                    )
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HolyiotOptionsFlow()


def _box(minimum: float, maximum: float, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=1, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


class HolyiotOptionsFlow(OptionsFlow):
    """Event codes and vibration off delay."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_VIBRATION_CODE: int(user_input[CONF_VIBRATION_CODE]),
                    CONF_BUTTON_CODE: int(user_input[CONF_BUTTON_CODE]),
                    CONF_OFF_DELAY: float(user_input[CONF_OFF_DELAY]),
                }
            )
        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_VIBRATION_CODE,
                    default=opts.get(CONF_VIBRATION_CODE, DEFAULT_VIBRATION_CODE),
                ): _box(0, 255),
                vol.Required(
                    CONF_BUTTON_CODE, default=opts.get(CONF_BUTTON_CODE, DEFAULT_BUTTON_CODE)
                ): _box(-1, 255),
                vol.Required(
                    CONF_OFF_DELAY, default=opts.get(CONF_OFF_DELAY, DEFAULT_OFF_DELAY)
                ): _box(1, 300, "s"),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
