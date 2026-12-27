# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Connection to the antenna: briefly every five minutes, continuously while it moves."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
import logging

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import protocol as p
from .const import (
    CONF_SATELLITE,
    DOMAIN,
    NOTIFY_UUID,
    POLL_INTERVAL,
    REACTION_SECONDS,
    RECONNECT_SECONDS,
    REPLY_SECONDS,
    SETTLE_SECONDS,
    WATCH_MAX_SECONDS,
    WATCH_STEP_SECONDS,
    WRITE_UUID,
)

_LOGGER = logging.getLogger(__name__)

type TelecoConfigEntry = ConfigEntry[TelecoCoordinator]

ERRORS = (BleakError, TimeoutError, ValueError)


def _error(
    key: str, err: Exception | None = None, cls: type[HomeAssistantError] = HomeAssistantError
) -> HomeAssistantError:
    """Error with a translated message."""
    return cls(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={"error": str(err) or type(err).__name__} if err else None,
    )


@dataclass(frozen=True)
class Reading:
    """Latest values of the antenna."""

    status: p.Status
    voltage: float


class Link:
    """Open connection to the control unit."""

    def __init__(self, client: BleakClientWithServiceCache) -> None:
        self._client = client
        self._parser = p.Parser()
        self._waiting: dict[str, asyncio.Future[bytes]] = {}
        self._lock = asyncio.Lock()

    def on_data(self, _: object, data: bytearray) -> None:
        """Hand replies to the waiting query."""
        for command, payload in self._parser.feed(bytes(data)):
            if (waiting := self._waiting.get(command)) is not None and not waiting.done():
                waiting.set_result(payload)

    async def ask(self, command: str, params: str = "") -> bytes:
        """Send a query that does not move anything."""
        if command not in p.QUERIES:
            raise ValueError(command)
        reply = p.reply_to(command)
        async with self._lock:
            for _ in range(3):
                self._waiting[reply] = asyncio.get_running_loop().create_future()
                await self._write(p.frame(command, params))
                try:
                    return await asyncio.wait_for(self._waiting[reply], REPLY_SECONDS)
                except TimeoutError:
                    continue
        raise TimeoutError(f"no reply to {command}")

    async def control(self, params: str) -> None:
        """Send a movement command, exactly once."""
        async with self._lock:
            await self._write(p.frame(p.CONTROL, params))

    async def _write(self, data: bytes) -> None:
        await self._client.write_gatt_char(WRITE_UUID, data, response=False)


@asynccontextmanager
async def open_link(
    hass: HomeAssistant, address: str, *, pair: bool = False, max_attempts: int = 3
) -> AsyncIterator[Link]:
    """Connect, and always disconnect afterwards."""
    device = bluetooth.async_ble_device_from_address(hass, address, connectable=True)
    if device is None:
        raise _error("out_of_range", cls=UpdateFailed)
    client = await establish_connection(
        BleakClientWithServiceCache,
        device,
        device.name or address,
        max_attempts=max_attempts,
        pair=pair,
    )
    try:
        link = Link(client)
        await client.start_notify(NOTIFY_UUID, link.on_data)
        yield link
    finally:
        await client.disconnect()


class TelecoCoordinator(DataUpdateCoordinator[Reading]):
    """Keeps the state of the antenna and carries out movement commands."""

    config_entry: TelecoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TelecoConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=POLL_INTERVAL
        )
        self.address: str = entry.data[CONF_ADDRESS]
        self.satellites: dict[int, str] = {}
        self._last_satellite: int | None = None
        self._connection = asyncio.Lock()
        self._driving = asyncio.Lock()
        self._link: Link | None = None
        self._watch_task: asyncio.Task[None] | None = None
        self._settled_at = 0.0

    # --- Satellite --------------------------------------------------------------

    @property
    def satellite(self) -> int | None:
        """Current satellite, else the chosen one, else the one reported last."""
        if (current := self.data.status.satellite) is not None:
            return current
        return self.config_entry.options.get(CONF_SATELLITE, self._last_satellite)

    async def choose(self, number: int) -> None:
        """Remember the satellite. If the dish is up, go there right away."""
        if self.data.status.code in p.RAISED:
            await self._drive(
                p.goto(number), lambda s: s.satellite == number or s.code in p.PARKED
            )
        self.hass.config_entries.async_update_entry(
            self.config_entry,
            options={**self.config_entry.options, CONF_SATELLITE: number},
        )
        self.async_update_listeners()

    # --- Movement ----------------------------------------------------------------------

    async def deploy(self) -> None:
        """Deploy and search for the satellite."""
        chosen = self.config_entry.options.get(CONF_SATELLITE)
        params = p.DEPLOY if chosen in (None, self._last_satellite) else p.goto(chosen)
        await self._drive(params, lambda s: s.code not in p.PARKED)

    async def retract(self) -> None:
        """Retract."""
        await self._drive(p.RETRACT, lambda s: s.code in p.PARKED | p.PARKING)

    async def _drive(self, params: str, reacted: Callable[[p.Status], bool]) -> None:
        async with self._driving:
            if (link := self._link) is None:
                ready: asyncio.Future[Link] = self.hass.loop.create_future()
                self._watch_task = self.config_entry.async_create_background_task(
                    self.hass, self._watch(ready), f"{DOMAIN} movement", eager_start=False
                )
                link = await ready
            self._settled_at = self.hass.loop.time() + SETTLE_SECONDS
            try:
                await link.control(params)
            except BleakError as err:
                raise _error("not_sent", err) from err
            end = self.hass.loop.time() + REACTION_SECONDS
            while self.hass.loop.time() < end:
                await asyncio.sleep(WATCH_STEP_SECONDS / 2)
                if reacted(self.data.status):
                    return
        raise _error("no_reaction")

    async def _watch(self, ready: asyncio.Future[Link]) -> None:
        """Keep the connection and read the status until the dish has stopped."""
        loop = self.hass.loop
        end = loop.time() + WATCH_MAX_SECONDS
        failures = 0
        try:
            while True:
                try:
                    async with self._session() as link:
                        self._link = link
                        self._settled_at = max(self._settled_at, loop.time() + SETTLE_SECONDS)
                        if not ready.done():
                            ready.set_result(link)
                        try:
                            while loop.time() < end:
                                self.async_set_updated_data(await self._read(link))
                                failures = 0
                                if (
                                    self.data.status.code not in p.MOVING
                                    and loop.time() > self._settled_at
                                ):
                                    return
                                await asyncio.sleep(WATCH_STEP_SECONDS)
                            return
                        finally:
                            self._link = None
                except (*ERRORS, UpdateFailed) as err:
                    if not ready.done():
                        ready.set_exception(
                            err if isinstance(err, UpdateFailed) else _error("unreachable", err)
                        )
                        return
                    failures += 1
                    if failures >= 5:
                        self.async_set_update_error(err)
                        return
                    _LOGGER.debug("Connection lost while moving: %s", err)
                    await asyncio.sleep(RECONNECT_SECONDS)
        finally:
            if not ready.done():
                ready.cancel()
            if self._watch_task is asyncio.current_task():
                self._watch_task = None

    async def shutdown(self) -> None:
        """Release the connection. The dish stays as it is."""
        if (task := self._watch_task) is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    # --- Reading -----------------------------------------------------------------------

    async def _async_update_data(self) -> Reading:
        if self._link is not None:
            return self.data
        try:
            async with self._session() as link:
                reading = await self._read(link)
                if not self.satellites:
                    await self._read_satellites(link)
                return reading
        except ERRORS as err:
            raise _error("unreachable", err, UpdateFailed) from err

    async def _read(self, link: Link) -> Reading:
        status = p.parse_status(await link.ask(p.STATUS))
        if status.satellite is not None:
            self._last_satellite = status.satellite
        return Reading(status, p.parse_voltage(await link.ask(p.VOLTAGE)))

    async def _read_satellites(self, link: Link) -> None:
        found: dict[int, str] = {}
        for number in p.parse_satellite_list(await link.ask(p.SATELLITE_LIST)):
            key, label = p.parse_satellite(await link.ask(p.SATELLITE, f"{number:02d}"))
            found[key] = f"{label} #{key}" if label in found.values() else label
        self.satellites = found

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[Link]:
        """Connect. There is never more than one connection."""
        async with self._connection, open_link(self.hass, self.address) as link:
            yield link
