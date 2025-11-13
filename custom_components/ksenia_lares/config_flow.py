
import voluptuous as vol
from homeassistant import config_entries
import homeassistant.helpers.config_validation as cv

from .const import DOMAIN, CONF_HOST, CONF_PIN, CONF_PORT

# Validation form schema
DATA_SCHEMA = vol.Schema({
    vol.Required(CONF_HOST): cv.string,
    vol.Required(CONF_PIN): cv.string,
    vol.Optional(CONF_PORT, default=443): cv.positive_int,
    vol.Optional("SSL", default=True): cv.boolean,
})

class KseniaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Ksenia Lares."""

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            host = user_input.get(CONF_HOST)
            port = user_input.get(CONF_PORT, 443)
            # Ensure one entry per host:port
            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()

            title = f"Ksenia @ {host}"
            return self.async_create_entry(title=title, data=user_input)

        return self.async_show_form(step_id="user", data_schema=DATA_SCHEMA, errors=errors)
