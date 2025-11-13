from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional, List

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    CONF_RELAY_COUNT,
)
from .coordinator import WaveshareCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class WaveshareSwitchEntityDescription(SwitchEntityDescription):
    coil_address: int


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Crea le entità switch dai dati del config entry."""
    data = hass.data[DOMAIN][entry.entry_id]["config"]
    relay_count: int = int(data.get(CONF_RELAY_COUNT, 8))
    coordinator: WaveshareCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: List[WaveshareSwitch] = []
    for addr in range(relay_count):
        desc = WaveshareSwitchEntityDescription(
            key=f"relay_{addr}",
            name=f"Waveshare Relay {addr+1}",
            coil_address=addr,
        )
        entities.append(WaveshareSwitch(coordinator, entry.entry_id, desc))

    async_add_entities(entities)


class WaveshareSwitch(CoordinatorEntity[WaveshareCoordinator], SwitchEntity):
    """Entity Switch per un singolo relè."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: WaveshareCoordinator,
        entry_id: str,
        description: WaveshareSwitchEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._entry_id = entry_id
        self._attr_unique_id = f"{entry_id}_relay_{description.coil_address}"
        # Stato ottimistico: aggiorniamo subito, poi il coordinator conferma
        self._attr_is_on: Optional[bool] = None

    @property
    def available(self) -> bool:
        # Disponibile finché non falliscono più cicli di polling consecutivi
        return (self.coordinator.fail_seq < 3) and self.coordinator.last_update_success

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data or {}
        coils = data.get("coils")
        if isinstance(coils, list) and len(coils) > self.entity_description.coil_address:
            return bool(coils[self.entity_description.coil_address])
        return bool(self._attr_is_on)

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._entry_id)},
            "name": "Waveshare Relay",
            "manufacturer": "Waveshare",
            "model": "Modbus Relay",
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        addr = self.entity_description.coil_address
        hub = self.coordinator.hub
        await hub.write_coil(addr, True)  # serializzato + retry + reconnect
        self._attr_is_on = True
        self._attr_available = True
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        addr = self.entity_description.coil_address
        hub = self.coordinator.hub
        await hub.write_coil(addr, False)
        self._attr_is_on = False
        self._attr_available = True
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
