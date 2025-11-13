from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add_entities: AddEntitiesCallback):
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    cfg = data["config"]

    inputs = (coordinator.data or {}).get("inputs") or []
    if not inputs:
        return  # non creare nulla se non ci sono ingressi

    count = min(len(inputs), int(cfg.get("input_count", len(inputs))))
    entities = [WaveshareInputBinarySensor(coordinator, entry, i + 1) for i in range(count)]
    add_entities(entities, True)

class WaveshareInputBinarySensor(CoordinatorEntity, BinarySensorEntity):
    def __init__(self, coordinator, entry: ConfigEntry, index: int):
        super().__init__(coordinator)
        self._index = index
        self._attr_has_entity_name = True
        self._attr_name = f"Ingresso {index}"
        self._attr_unique_id = f"{entry.entry_id}_input_{index}"

    @property
    def is_on(self) -> bool | None:
        bits = (self.coordinator.data or {}).get("inputs") or []
        i = self._index - 1
        if i < 0 or i >= len(bits):
            return None
        return bool(bits[i])
