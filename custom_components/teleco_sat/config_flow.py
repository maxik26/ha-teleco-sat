# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Setup through the user interface, including pairing."""

from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers.device_registry import format_mac

from .const import DOMAIN, PAIR_SECONDS
from .pairing import async_pair

TITLE = "TeleSat BT"


class TelecoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the antenna and pair with it."""

    VERSION = 1

    def __init__(self) -> None:
        self._address = ""
        self._pairing: asyncio.Task[None] | None = None

    async def _use(self, address: str) -> None:
        self._address = address.upper()
        await self.async_set_unique_id(format_mac(address))
        self._abort_if_unique_id_configured()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """An antenna was discovered."""
        await self._use(discovery_info.address)
        return await self.async_step_confirm()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The user adds the integration by hand."""
        if user_input is not None:
            await self._use(user_input[CONF_ADDRESS])
            return await self.async_step_confirm()
        found = {
            info.address: f"{info.name} ({info.address})"
            for info in async_discovered_service_info(self.hass, connectable=True)
            if (info.name or "").startswith("TeleSat")
        }
        if not found:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(found)})
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Explain what comes next."""
        if user_input is not None:
            return await self.async_step_pair()
        self._set_confirm_only()
        return self.async_show_form(step_id="confirm")

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Wait until the user allows pairing on the antenna."""
        if self._pairing is None:
            self._pairing = self.hass.async_create_task(self._pair(), eager_start=False)
        if not self._pairing.done():
            return self.async_show_progress(
                step_id="pair", progress_action="pair", progress_task=self._pairing
            )
        try:
            await self._pairing
        except TimeoutError:
            return self.async_show_progress_done(next_step_id="pairing_failed")
        finally:
            self._pairing = None
        return self.async_show_progress_done(next_step_id="finish")

    async def _pair(self) -> None:
        async with asyncio.timeout(PAIR_SECONDS):
            await async_pair(self.hass, self._address)

    async def async_step_pairing_failed(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer another try."""
        if user_input is not None:
            return await self.async_step_pair()
        self._set_confirm_only()
        return self.async_show_form(step_id="pairing_failed")

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Paired."""
        return self.async_create_entry(title=TITLE, data={CONF_ADDRESS: self._address})
