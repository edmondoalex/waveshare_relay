from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry

from .const import (
    DOMAIN, PLATFORMS,
    CONF_HOST, CONF_PORT, CONF_UNIT_ID,
    CONF_RELAY_COUNT, CONF_INPUT_COUNT, CONF_SCAN_INTERVAL, CONF_TIMEOUT, CONF_PROTOCOL
)
from .coordinator import WaveshareHub, WaveshareCoordinator

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    data = {**entry.data, **entry.options}
    hub = WaveshareHub(
        hass,
        host=data[CONF_HOST],
        port=data[CONF_PORT],
        timeout=data[CONF_TIMEOUT],
        unit_id=data[CONF_UNIT_ID],
        protocol=data.get(CONF_PROTOCOL),
    )
    coordinator = WaveshareCoordinator(
        hass,
        hub,
        relay_count=data[CONF_RELAY_COUNT],
        input_count=data[CONF_INPUT_COUNT],
        scan_seconds=data[CONF_SCAN_INTERVAL],
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "hub": hub,
        "coordinator": coordinator,
        "config": data,
    }

    # ---- Servizi dominio: accendi/spegni tutti ----
    async def _turn_all(value: bool):
        # NON chiudiamo la connessione: è persistente
        await hub.async_connect()
        write_all = getattr(hub, "write_all", None)
        if callable(write_all):
            await write_all(data[CONF_RELAY_COUNT], value)
        else:
            for i in range(data[CONF_RELAY_COUNT]):
                await hub.write_coil(i, value)
        await coordinator.async_request_refresh()

    async def handle_turn_all_on(call):
        await _turn_all(True)

    async def handle_turn_all_off(call):
        await _turn_all(False)

    hass.services.async_register(DOMAIN, "turn_all_on", handle_turn_all_on)
    hass.services.async_register(DOMAIN, "turn_all_off", handle_turn_all_off)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    # CHIUDI la connessione SOLO qui (shutdown dell’entry)
    try:
        hub: WaveshareHub = hass.data[DOMAIN][entry.entry_id]["hub"]
        await hub.async_close()
    except Exception:
        pass
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
