# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Pairing with the control unit during setup."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from dbus_fast import BusType, DBusError, Message, MessageType
from dbus_fast.aio import MessageBus

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import protocol as p
from .const import PAIR_RETRY_SECONDS
from .coordinator import ERRORS, open_link

_LOGGER = logging.getLogger(__name__)


async def async_pair(hass: HomeAssistant, address: str) -> None:
    """Try to pair until the antenna allows it. Returns at once if it is already paired."""
    async with _stored_pairing():
        while True:
            try:
                async with open_link(hass, address, pair=True, max_attempts=1) as link:
                    await link.ask(p.STATUS)
                # Only a pairing that was stored survives a new connection.
                async with open_link(hass, address) as link:
                    await link.ask(p.STATUS)
            except (*ERRORS, UpdateFailed) as err:
                _LOGGER.debug("Not paired yet: %s", err)
                await asyncio.sleep(PAIR_RETRY_SECONDS)
            else:
                return


@asynccontextmanager
async def _stored_pairing() -> AsyncIterator[None]:
    """Make BlueZ store new pairings.

    It only does so while an agent is registered. The agent has no methods, so BlueZ cannot
    get a consent from it: pairings started by other devices are refused. The registration
    ends with the connection to the bus. Bluetooth proxies do not need any of this.
    """
    bus = None
    try:
        bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        reply = await bus.call(
            Message(
                destination="org.bluez",
                path="/org/bluez",
                interface="org.bluez.AgentManager1",
                member="RegisterAgent",
                signature="os",
                body=["/teleco_sat/agent", "NoInputNoOutput"],
            )
        )
        if reply is None or reply.message_type is MessageType.ERROR:
            _LOGGER.debug("No pairing agent: %s", reply and reply.body)
    except (OSError, EOFError, DBusError) as err:
        _LOGGER.debug("No pairing agent: %s", err)
    try:
        yield
    finally:
        if bus is not None:
            bus.disconnect()
