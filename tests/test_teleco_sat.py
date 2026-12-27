# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Tests against a simulated antenna, nothing moves."""

import asyncio
import json
import re
from pathlib import Path
from unittest.mock import patch

import pytest
from bleak.exc import BleakError
from dbus_fast import BusType
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.teleco_sat import config_flow, pairing
from custom_components.teleco_sat import coordinator as co
from custom_components.teleco_sat import protocol as pr
from custom_components.teleco_sat.const import DOMAIN

ADDR = "AA:BB:CC:00:11:22"
H = bytes.fromhex


class Dev:
    name = "TeleSat (0000)"
    address = ADDR


class FakeAntenna:
    """Simulated antenna that replies like a real one."""

    def __init__(self):
        self.state = 0x0C
        self.sat = 1
        self.control = []
        self.queries = []
        self.conns = 0
        self.open = 0
        self.deaf = False
        self.mute = False
        self.refuse = False
        self.drop_at = None
        self.task = None
        self.search = 0.25
        self.park = 0.12
        self.paired = True
        self.allows_pairing = False
        self.agents = 0

    def status(self):
        if self.state in (4, 5, 6, 7):
            return b"%02X%02dAstra1######019.2E" % (self.state, self.sat)
        return b"%02X" % self.state + b"#" * 20

    def move(self, p):
        if self.deaf:
            return
        if self.task:
            self.task.cancel()

        async def up():
            self.state = 5
            await asyncio.sleep(self.search)
            self.state = 6

        async def down():
            self.state = 2
            await asyncio.sleep(self.park)
            self.state = 0x0B

        if p[:1] == b"4":
            self.sat = int(p[-2:])
        self.task = asyncio.get_running_loop().create_task(down() if p[:1] == b"0" else up())


antenna = None


class Bus:
    """System bus that only takes a pairing agent."""

    def __init__(self, bus_type):
        assert bus_type is BusType.SYSTEM

    async def connect(self):
        return self

    async def call(self, message):
        assert (message.member, message.body[1]) == ("RegisterAgent", "NoInputNoOutput")
        antenna.agents += 1

    def disconnect(self):
        antenna.agents -= 1


class Client:
    def __init__(self):
        self.cb = None
        self.up = True

    async def start_notify(self, u, cb):
        assert u == co.NOTIFY_UUID
        self.cb = cb

    async def write_gatt_char(self, u, d, response):
        assert u == co.WRITE_UUID and response is False
        if not self.up:
            raise BleakError("Not connected")
        d = bytes(d)
        x = 0
        for b in d[1:-2]:
            x ^= b
        assert d[0] == 36 and d[1] == len(d) - 2 and d[-2] == x and d[-1] == 13
        c, p = d[2:6].decode(), d[6:-2]
        if c == "000C":
            antenna.control.append(p)
            antenna.move(p)
            if antenna.drop_at == "control":
                antenna.drop_at = None
                self.up = False
            return
        antenna.queries.append(c)
        if antenna.mute:
            return
        r = {
            "0B00": ("00B0", antenna.status()),
            "0P00": ("00P0", b"12125"),
            "0500": ("0050", b"0004" + b"01020304" + b"#" * 70),
            "0400": (
                "0040",
                {
                    b"01": b"01019.2EAstra1",
                    b"02": b"02013.0EHotbird",
                    b"03": b"03023.5EAstra3",
                    b"04": b"04004.8EAstra4",
                }.get(p, b"")
                + b"\0" * 30,
            ),
        }[c]
        self.cb(None, bytearray(pr.frame(r[0], r[1].decode("latin1")) + b"04"))

    async def disconnect(self):
        antenna.open -= 1
        self.up = False


@pytest.fixture(autouse=True)
async def ble(hass):
    global antenna
    antenna = FakeAntenna()

    async def est(cls, dev, name, **k):
        if antenna.refuse:
            raise BleakError("refused")
        if not antenna.paired:
            if not (k["pair"] and antenna.allows_pairing):
                raise BleakError("AuthenticationCanceled")
            # Like BlueZ: without an agent, the pairing is gone after this connection.
            antenna.paired = antenna.agents > 0
        antenna.conns += 1
        antenna.open += 1
        assert antenna.open == 1
        return Client()

    with (
        patch.object(co, "establish_connection", est),
        patch.object(co.bluetooth, "async_ble_device_from_address", return_value=Dev()) as d,
        patch.multiple(
            co,
            REPLY_SECONDS=0.03,
            WATCH_STEP_SECONDS=0.02,
            SETTLE_SECONDS=0.1,
            REACTION_SECONDS=0.3,
            RECONNECT_SECONDS=0.02,
        ),
        patch.multiple(pairing, MessageBus=Bus, PAIR_RETRY_SECONDS=0.01),
        patch.object(config_flow, "PAIR_SECONDS", 0.3),
    ):
        yield d
        if antenna.task:
            antenna.task.cancel()
            await asyncio.gather(antenna.task, return_exceptions=True)


async def setup(hass, options=None):
    e = MockConfigEntry(
        domain="teleco_sat",
        title="TeleSat BT",
        data={"address": ADDR},
        options=options or {},
        unique_id="aa:bb:cc:00:11:22",
    )
    e.add_to_hass(hass)
    await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    return e


def v(hass, x):
    return hass.states.get(x).state


def press(hass, k):
    return hass.services.async_call(
        "button", "press", {"entity_id": f"button.sat_antenna_{k}"}, blocking=True
    )


def pick(hass, o):
    return hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.sat_antenna_satellite", "option": o},
        blocking=True,
    )


async def until(f, t=3):
    async with asyncio.timeout(t):
        while not f():
            await asyncio.sleep(0.01)


async def test_frames_match_tested_bytes():
    assert pr.frame("0B00") == H("240630423030740d") and pr.frame("0P00") == H("240630503030660d")
    assert pr.frame("000C", pr.DEPLOY) == H("24113030304331" + "23" * 10 + "530d") and pr.frame(
        "000C", pr.RETRACT
    ) == H("24113030304330" + "23" * 10 + "520d")
    assert pr.goto(1) == "4########01" and len(pr.goto(12)) == 11
    for bad in (0, 100):
        with pytest.raises(ValueError):
            pr.goto(bad)


async def test_parser_real_replies():
    P = pr.Parser()
    assert P.feed(pr.frame("0030", "EU000000") + b"04") == [("0030", b"EU000000")]
    r = P.feed(H("241c303042303043" + "23" * 20 + "1d0d"))
    s = pr.parse_status(r[0][1])
    assert (s.key, s.number, s.satellite) == ("retracted", None, None)
    f = pr.frame("00B0", "0601Astra1######019.2E")
    assert P.feed(f[:9]) == [] and P.feed(f[9:20]) == []
    r = P.feed(f[20:] + b"xx")
    s = pr.parse_status(r[0][1])
    assert (s.key, s.satellite) == ("found", 1)
    assert (
        P.feed(f[:-2] + b"\x00\r") == []
        and P.feed(b"$") == []
        and P.feed(b"$\x01abc") == []
        and len(P.feed(f + f)) == 2
    )
    assert P.feed(f[:12]) == [] and len(P.feed(f)) == 1
    assert (
        pr.parse_voltage(b"12125") == 12.5
        and pr.parse_satellite(b"04004.8EAstra4\0\0") == (4, "Astra4 (4.8° E)")
        and pr.parse_satellite(b"02013.0EHotbird\0")[1] == "Hotbird (13° E)"
    )
    satellites = b"001601020304051107080610131412151920" + b"#" * 46
    assert pr.parse_satellite_list(satellites)[:6] == [1, 2, 3, 4, 5, 11]
    assert len(pr.parse_satellite_list(satellites)) == 16
    assert (
        pr.Status(10, 7).key == "no_antenna"
        and pr.Status(14, 8).key == "no_lnb"
        and pr.Status(10, 3).key == "error"
        and pr.Status(99, None).key == "unknown_state"
    )


async def test_setup_only_reads(hass):
    e = await setup(hass)
    assert e.state is ConfigEntryState.LOADED
    assert (
        v(hass, "sensor.sat_antenna_status") == "retracted"
        and v(hass, "sensor.sat_antenna_voltage") == "12.5"
        and v(hass, "select.sat_antenna_satellite") == "unknown"
    )
    assert hass.states.get("select.sat_antenna_satellite").attributes["options"] == [
        "Astra1 (19.2° E)",
        "Hotbird (13° E)",
        "Astra3 (23.5° E)",
        "Astra4 (4.8° E)",
    ]
    assert antenna.control == [] and antenna.open == 0 and antenna.conns == 1
    await e.runtime_data.async_refresh()
    assert antenna.queries.count("0500") == 1 and antenna.control == [] and antenna.open == 0
    assert await hass.config_entries.async_unload(e.entry_id) and antenna.control == []


async def test_deploy_and_retract(hass):
    e = await setup(hass)
    await press(hass, "deploy")
    assert v(hass, "sensor.sat_antenna_status") == "searching" and antenna.control == [
        b"1##########"
    ]
    await until(lambda: v(hass, "sensor.sat_antenna_status") == "found")
    assert v(hass, "select.sat_antenna_satellite") == "Astra1 (19.2° E)"
    await until(lambda: antenna.open == 0)
    assert antenna.conns == 2 and v(hass, "sensor.sat_antenna_status") == "found"
    await press(hass, "retract")
    await until(lambda: v(hass, "sensor.sat_antenna_status") == "retracted")
    await until(lambda: antenna.open == 0)
    assert (
        antenna.control == [b"1##########", b"0##########"]
        and v(hass, "select.sat_antenna_satellite") == "Astra1 (19.2° E)"
        and e.runtime_data._watch_task is None
    )


async def test_retract_while_searching_same_connection(hass):
    antenna.search = 30
    await setup(hass)
    await press(hass, "deploy")
    assert antenna.open == 1
    await press(hass, "retract")
    assert antenna.conns == 2 and antenna.control[-1] == b"0##########"
    await until(lambda: v(hass, "sensor.sat_antenna_status") == "retracted")
    await until(lambda: antenna.open == 0)


async def test_no_reaction(hass):
    await setup(hass)
    antenna.deaf = True
    with pytest.raises(HomeAssistantError, match="did not react"):
        await press(hass, "deploy")
    assert len(antenna.control) == 1
    await until(lambda: antenna.open == 0)
    assert v(hass, "sensor.sat_antenna_status") == "retracted"


async def test_drop_during_move_reconnects_without_resending(hass):
    await setup(hass)
    antenna.drop_at = "control"
    await press(hass, "deploy")
    await until(lambda: v(hass, "sensor.sat_antenna_status") == "found")
    await until(lambda: antenna.open == 0)
    assert antenna.conns == 3 and antenna.control == [b"1##########"]


async def test_lost_during_move_goes_unavailable_and_recovers(hass):
    antenna.search = 30
    e = await setup(hass)
    await press(hass, "deploy")
    antenna.mute = True
    await until(lambda: v(hass, "sensor.sat_antenna_status") == "unavailable")
    await until(lambda: antenna.open == 0)
    assert e.runtime_data._watch_task is None
    antenna.mute = False
    await e.runtime_data.async_refresh()
    assert v(hass, "sensor.sat_antenna_status") == "searching" and len(antenna.control) == 1


async def test_unreachable(hass, ble):
    e = await setup(hass)
    antenna.refuse = True
    with pytest.raises(HomeAssistantError, match="cannot be reached"):
        await press(hass, "deploy")
    assert antenna.control == [] and e.runtime_data._watch_task is None
    antenna.refuse = False
    ble.return_value = None
    with pytest.raises(HomeAssistantError, match="out of range"):
        await press(hass, "retract")
    ble.return_value = Dev()
    await press(hass, "deploy")
    assert len(antenna.control) == 1
    await until(lambda: antenna.open == 0)


async def test_select(hass):
    e = await setup(hass)
    await pick(hass, "Hotbird (13° E)")
    assert (
        antenna.control == []
        and v(hass, "select.sat_antenna_satellite") == "Hotbird (13° E)"
        and e.options == {"satellite": 2}
    )
    await press(hass, "deploy")
    assert antenna.control == [b"4########02"]
    await until(lambda: antenna.open == 0)
    await pick(hass, "Astra3 (23.5° E)")
    assert antenna.control[-1] == b"4########03"
    await until(lambda: antenna.open == 0)
    assert e.options == {"satellite": 3} and e.state is ConfigEntryState.LOADED
    await press(hass, "retract")
    await until(lambda: antenna.open == 0)
    await press(hass, "deploy")
    assert antenna.control[-1] == b"1##########"
    await until(lambda: antenna.open == 0)


async def test_unload_while_moving(hass):
    antenna.search = 30
    e = await setup(hass)
    await press(hass, "deploy")
    assert await hass.config_entries.async_unload(e.entry_id)
    assert antenna.open == 0 and len(antenna.control) == 1


async def test_not_ready_then_retry(hass):
    antenna.mute = True
    e = await setup(hass)
    assert e.state is ConfigEntryState.SETUP_RETRY and antenna.open == 0 and antenna.control == []


async def test_queries_guarded(hass):
    link = co.Link(Client())
    for c in ("000C", "0200", "0005"):
        with pytest.raises(ValueError):
            await link.ask(c)


class Info:
    address = ADDR
    name = "TeleSat (0000)"


async def discover(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=Info()
    )
    assert result["step_id"] == "confirm" and antenna.conns == 0
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == "progress" and result["progress_action"] == "pair"
    return result["flow_id"]


async def finish(hass, flow_id):
    """Wait for the pairing task, then fetch the next step like the frontend does."""
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_configure(flow_id)
    await hass.async_block_till_done()
    return result


async def test_pairing_waits_until_allowed(hass):
    antenna.paired = False
    flow_id = await discover(hass)
    await asyncio.sleep(0.05)
    assert not hass.config_entries.async_entries(DOMAIN) and not antenna.paired
    antenna.allows_pairing = True
    assert (await finish(hass, flow_id))["type"] == "create_entry"
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.state is ConfigEntryState.LOADED and entry.data == {"address": ADDR}
    assert v(hass, "sensor.sat_antenna_status") == "retracted"
    assert antenna.paired and antenna.agents == 0 and antenna.open == 0 and antenna.control == []


async def test_already_paired(hass):
    assert (await finish(hass, await discover(hass)))["type"] == "create_entry"
    assert hass.config_entries.async_entries(DOMAIN)[0].state is ConfigEntryState.LOADED


async def test_pairing_fails_then_works(hass):
    antenna.paired = False
    flow_id = await discover(hass)
    assert (await finish(hass, flow_id))["step_id"] == "pairing_failed" and antenna.agents == 0
    antenna.allows_pairing = True
    result = await hass.config_entries.flow.async_configure(flow_id, {})
    assert result["type"] == "progress"
    assert (await finish(hass, flow_id))["type"] == "create_entry"
    assert hass.config_entries.async_entries(DOMAIN)[0].state is ConfigEntryState.LOADED


async def test_pairing_that_was_not_stored_does_not_count(hass):
    antenna.paired = False
    antenna.allows_pairing = True
    with patch.object(pairing, "MessageBus", side_effect=FileNotFoundError):
        result = await finish(hass, await discover(hass))
    assert result["step_id"] == "pairing_failed" and antenna.conns > 0
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_closing_the_dialog_stops_pairing(hass):
    antenna.paired = False
    flow_id = await discover(hass)
    await asyncio.sleep(0.02)
    assert antenna.agents == 1
    hass.config_entries.flow.async_abort(flow_id)
    await until(lambda: antenna.agents == 0)
    assert antenna.open == 0


async def test_added_by_hand(hass):
    start = {"context": {"source": SOURCE_USER}}
    result = await hass.config_entries.flow.async_init(DOMAIN, **start)
    assert result["reason"] == "no_devices_found"
    with patch.object(config_flow, "async_discovered_service_info", return_value=[Info()]):
        result = await hass.config_entries.flow.async_init(DOMAIN, **start)
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": ADDR}
        )
        assert result["step_id"] == "confirm"
        await hass.config_entries.flow.async_configure(result["flow_id"], {})
        await finish(hass, result["flow_id"])
        assert len(hass.config_entries.async_entries(DOMAIN)) == 1
        result = await hass.config_entries.flow.async_init(DOMAIN, **start)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": ADDR}
        )
    assert result["reason"] == "already_configured"


async def test_device_name_follows_language(hass):
    hass.config.language = "de"
    entry = await setup(hass)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.name == "Sat-Antenne"
    assert (
        hass.states.get("button.sat_antenna_deploy").attributes["friendly_name"]
        == "Sat-Antenne Ausfahren"
    )


@pytest.mark.parametrize("language", ["de", "en"])
def test_translations_complete(language):
    folder = Path(co.__file__).parent
    texts = json.loads((folder / "translations" / f"{language}.json").read_text("utf-8"))
    assert set(texts["entity"]["sensor"]["status"]["state"]) == set(pr.STATE_KEYS)
    used = set(re.findall(r'_error\(\s*"(\w+)"', (folder / "coordinator.py").read_text("utf-8")))
    assert set(texts["exceptions"]) == used
