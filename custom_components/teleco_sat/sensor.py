# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Status and battery voltage."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfElectricPotential
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import Reading, TelecoConfigEntry, TelecoCoordinator
from .entity import TelecoEntity
from .protocol import STATE_KEYS

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TelecoSensorDescription(SensorEntityDescription):
    """Description with a value function."""

    value_fn: Callable[[Reading], str | float]


SENSORS = (
    TelecoSensorDescription(
        key="status",
        icon="mdi:satellite-uplink",
        device_class=SensorDeviceClass.ENUM,
        options=STATE_KEYS,
        value_fn=lambda r: r.status.key,
    ),
    TelecoSensorDescription(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
        value_fn=lambda r: r.voltage,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TelecoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    async_add_entities(TelecoSensor(entry.runtime_data, d) for d in SENSORS)


class TelecoSensor(TelecoEntity, SensorEntity):
    """A value of the antenna."""

    entity_description: TelecoSensorDescription

    def __init__(
        self, coordinator: TelecoCoordinator, description: TelecoSensorDescription
    ) -> None:
        super().__init__(coordinator, "sensor", description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | float:
        return self.entity_description.value_fn(self.coordinator.data)
