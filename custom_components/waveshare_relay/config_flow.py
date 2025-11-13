from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
import homeassistant.helpers.config_validation as cv
from homeassistant.const import CONF_NAME

from .const import (
    DOMAIN,
    CONF_HOST, CONF_PORT, CONF_UNIT_ID, CONF_RELAY_COUNT, CONF_INPUT_COUNT,
    CONF_SCAN_INTERVAL, CONF_TIMEOUT, CONF_PROTOCOL,
    DEFAULT_NAME, DEFAULT_PORT, DEFAULT_UNIT_ID,
    DEFAULT_RELAY_COUNT, DEFAULT_INPUT_COUNT, DEFAULT_SCAN_INTERVAL, DEFAULT_TIMEOUT,
    DEFAULT_PROTOCOL, PROTOCOL_RTU_OVER_TCP, PROTOCOL_TCP
)

PROTOCOL_MAP = {
    PROTOCOL_RTU_OVER_TCP: "RTU su TCP (rtuovertcp)",
    PROTOCOL_TCP: "Modbus TCP (MBAP)",
}

class WaveshareRelayConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)

        schema = vol.Schema({
            vol.Required(CONF_NAME, default=DEFAULT_NAME): cv.string,
            vol.Required(CONF_HOST): cv.string,
            vol.Optional(CONF_PORT, default=DEFAULT_PORT): cv.port,
            vol.Optional(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): vol.All(int, vol.Range(min=1, max=247)),
            vol.Optional(CONF_PROTOCOL, default=DEFAULT_PROTOCOL): vol.In([PROTOCOL_RTU_OVER_TCP, PROTOCOL_TCP]),
            vol.Optional(CONF_RELAY_COUNT, default=DEFAULT_RELAY_COUNT): vol.All(int, vol.Range(min=1, max=30)),
            vol.Optional(CONF_INPUT_COUNT, default=DEFAULT_INPUT_COUNT): vol.All(int, vol.Range(min=0, max=30)),
            vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(int, vol.Range(min=1, max=60)),
            vol.Optional(CONF_TIMEOUT, default=DEFAULT_TIMEOUT): vol.All(int, vol.Range(min=1, max=30)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WaveshareRelayOptionsFlow(config_entry)

class WaveshareRelayOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, entry: config_entries.ConfigEntry) -> None:
        self.entry = entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = {**self.entry.data, **self.entry.options}
        schema = vol.Schema({
            vol.Optional(CONF_PORT, default=data.get(CONF_PORT, DEFAULT_PORT)): cv.port,
            vol.Optional(CONF_UNIT_ID, default=data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)): vol.All(int, vol.Range(min=1, max=247)),
            vol.Optional(CONF_PROTOCOL, default=data.get(CONF_PROTOCOL, DEFAULT_PROTOCOL)): vol.In([PROTOCOL_RTU_OVER_TCP, PROTOCOL_TCP]),
            vol.Optional(CONF_RELAY_COUNT, default=data.get(CONF_RELAY_COUNT, DEFAULT_RELAY_COUNT)): vol.All(int, vol.Range(min=1, max=30)),
            vol.Optional(CONF_INPUT_COUNT, default=data.get(CONF_INPUT_COUNT, DEFAULT_INPUT_COUNT)): vol.All(int, vol.Range(min=0, max=30)),
            vol.Optional(CONF_SCAN_INTERVAL, default=data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)): vol.All(int, vol.Range(min=1, max=60)),
            vol.Optional(CONF_TIMEOUT, default=data.get(CONF_TIMEOUT, DEFAULT_TIMEOUT)): vol.All(int, vol.Range(min=1, max=30)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
