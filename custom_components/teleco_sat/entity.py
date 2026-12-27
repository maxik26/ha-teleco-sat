# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Common base of the entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TelecoCoordinator


class TelecoEntity(CoordinatorEntity[TelecoCoordinator]):
    """Entity of the antenna."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: TelecoCoordinator, platform: str, key: str) -> None:
        super().__init__(coordinator)
        self.entity_id = f"{platform}.sat_antenna_{key}"
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer="Teleco",
            model="TeleSat BT",
            translation_key="antenna",
        )
