# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Buttons to deploy and retract the dish."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TelecoConfigEntry, TelecoCoordinator
from .entity import TelecoEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TelecoButtonDescription(ButtonEntityDescription):
    """Description with an action."""

    press_fn: Callable[[TelecoCoordinator], Awaitable[None]]


BUTTONS = (
    TelecoButtonDescription(
        key="deploy", icon="mdi:satellite-uplink", press_fn=lambda c: c.deploy()
    ),
    TelecoButtonDescription(
        key="retract", icon="mdi:arrow-collapse-down", press_fn=lambda c: c.retract()
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TelecoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    async_add_entities(TelecoButton(entry.runtime_data, d) for d in BUTTONS)


class TelecoButton(TelecoEntity, ButtonEntity):
    """Moves the dish."""

    entity_description: TelecoButtonDescription

    def __init__(
        self, coordinator: TelecoCoordinator, description: TelecoButtonDescription
    ) -> None:
        super().__init__(coordinator, "button", description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await self.entity_description.press_fn(self.coordinator)
