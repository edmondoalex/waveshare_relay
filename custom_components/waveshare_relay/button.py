from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add_entities: AddEntitiesCallback):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    add_entities([WaveshareAllToggleButton(coordinator, entry)], True)

class WaveshareAllToggleButton(CoordinatorEntity, ButtonEntity):
    _attr_has_entity_name = True
    _attr_name = "Accendi/Spegni Tutti"

    def __init__(self, coordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_all_toggle_btn"

    async def async_press(self) -> None:
        hub = self.coordinator.hub
        coils = (self.coordinator.data or {}).get("coils") or []
        any_off = any(not bool(x) for x in coils) if coils else True
        await hub.async_connect()
        try:
            # Se c'è almeno un relay OFF -> accendi tutti (True), altrimenti spegni tutti (False).
            # L'indirizzo 'all on/off' viene gestito a livello hub con write_all(...), se disponibile,
            # altrimenti fallback: scrivo ogni coil singolarmente.
            write_all = getattr(hub, "write_all", None)
            if callable(write_all):
                await write_all(any_off)
            else:
                # fallback per compatibilità
                count = len(coils) if coils else (getattr(self.coordinator, "relay_count", 8) or 8)
                for i in range(1, count + 1):
                    await hub.write_coil(i-1, True if any_off else False)
        finally:
            await hub.async_close()
        await self.coordinator.async_request_refresh()
