import asyncio
import logging
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from .const import DOMAIN, CONF_HOST, CONF_PIN, CONF_PORT
from .websocketmanager import WebSocketManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ['light', 'cover', 'switch', 'sensor', 'button']

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Ksenia Lares from a config entry."""
    host = entry.data.get(CONF_HOST)
    pin = entry.data.get(CONF_PIN)
    port = entry.data.get(CONF_PORT, 443)
    use_ssl = entry.options.get("SSL", False)

    ws_manager = WebSocketManager(host, pin, port, _LOGGER)

    # Store per entry_id
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"ws_manager": ws_manager}

    # Connect
    try:
        if use_ssl:
            await ws_manager.connectSecure()
        else:
            await ws_manager.connect()
        # Wait for initial data so platforms have something to build entities with
        await ws_manager.wait_for_initial_data(timeout=20)
    except Exception as err:
        _LOGGER.exception("Failed to connect to Ksenia at %s:%s", host, port)
        # Cleanup on failure
        hass.data[DOMAIN].pop(entry.entry_id, None)
        raise ConfigEntryNotReady from err

    # Forward setup to platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    # Stop manager if present
    mgr = hass.data.get(DOMAIN, {}).get(entry.entry_id, {}).get("ws_manager")
    if mgr:
        try:
            await mgr.stop()
        except Exception:  # best effort
            _LOGGER.debug("Error stopping ws manager", exc_info=True)

    # Remove stored data
    if DOMAIN in hass.data and entry.entry_id in hass.data[DOMAIN]:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unload_ok
