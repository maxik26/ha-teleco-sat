# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Choice of the satellite."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TelecoConfigEntry, TelecoCoordinator
from .entity import TelecoEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TelecoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the select entity."""
    async_add_entities([TelecoSatelliteSelect(entry.runtime_data)])


class TelecoSatelliteSelect(TelecoEntity, SelectEntity):
    """Remembers the choice while retracted, goes there right away while deployed."""

    _attr_icon = "mdi:satellite-variant"

    def __init__(self, coordinator: TelecoCoordinator) -> None:
        super().__init__(coordinator, "select", "satellite")

    @property
    def options(self) -> list[str]:
        return list(self.coordinator.satellites.values())

    @property
    def current_option(self) -> str | None:
        number = self.coordinator.satellite
        return None if number is None else self.coordinator.satellites.get(number)

    async def async_select_option(self, option: str) -> None:
        for number, label in self.coordinator.satellites.items():
            if label == option:
                await self.coordinator.choose(number)
