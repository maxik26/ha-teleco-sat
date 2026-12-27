# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Automatic satellite antenna Teleco TeleSat BT."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import TelecoConfigEntry, TelecoCoordinator

PLATFORMS = [Platform.BUTTON, Platform.SELECT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: TelecoConfigEntry) -> bool:
    """Set up the antenna."""
    coordinator = TelecoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TelecoConfigEntry) -> bool:
    """Unload the antenna."""
    await entry.runtime_data.shutdown()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
