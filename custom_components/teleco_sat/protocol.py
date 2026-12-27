# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Messages of the Teleco control unit."""

from __future__ import annotations

from dataclasses import dataclass

# Only these queries are ever sent. They do not move anything.
STATUS = "0B00"
VOLTAGE = "0P00"
SATELLITE_LIST = "0500"
SATELLITE = "0400"
QUERIES = frozenset({STATUS, VOLTAGE, SATELLITE_LIST, SATELLITE})

# The only movement command. The first character of the data selects the action.
CONTROL = "000C"
RETRACT = "0##########"
DEPLOY = "1##########"

PARKING = {2, 3}
PARKED = {11, 12}
MOVING = {2, 3, 4, 5}
RAISED = {4, 5, 6, 7, 13}

STATES = {
    0: "unknown_state",
    1: "ready",
    2: "retracting",
    3: "retracting",
    4: "selecting",
    5: "searching",
    6: "found",
    7: "not_found",
    8: "rotation_error",
    9: "elevation_error",
    10: "error",
    11: "retracted",
    12: "retracted",
    13: "manual",
    14: "alarm",
    15: "standby",
}
FAULTS = {7: "no_antenna", 8: "no_lnb"}
STATE_KEYS = list(dict.fromkeys([*STATES.values(), *FAULTS.values()]))


def goto(number: int) -> str:
    """Data for going to a stored satellite."""
    if not 1 <= number <= 99:
        raise ValueError(number)
    return f"4########{number:02d}"


def frame(command: str, params: str = "") -> bytes:
    """Build a message with length and checksum."""
    body = (command + params).encode("ascii")
    length = len(body) + 2
    check = length
    for byte in body:
        check ^= byte
    return b"$" + bytes([length]) + body + bytes([check]) + b"\r"


def reply_to(command: str) -> str:
    """Command of the reply to a query, e.g. 0B00 -> 00B0."""
    return f"00{command[1]}0"


class Parser:
    """Puts replies together from Bluetooth packets."""

    def __init__(self) -> None:
        self._buffer = b""

    def feed(self, data: bytes) -> list[tuple[str, bytes]]:
        """Return complete replies as (command, data)."""
        # Old bytes sometimes follow a reply, so a packet starting with $ is a new start.
        self._buffer = data if data.startswith(b"$") else self._buffer + data
        found: list[tuple[str, bytes]] = []
        while (start := self._buffer.find(b"$")) >= 0:
            self._buffer = self._buffer[start:]
            if len(self._buffer) < 2:
                return found
            length = self._buffer[1]
            if length >= 6 and len(self._buffer) < length + 2:
                return found
            check = 0
            for byte in self._buffer[1:length]:
                check ^= byte
            if length < 6 or check != self._buffer[length] or self._buffer[length + 1] != 13:
                self._buffer = self._buffer[1:]
                continue
            found.append((self._buffer[2:6].decode("latin1"), self._buffer[6:length]))
            self._buffer = self._buffer[length + 2 :]
        self._buffer = b""
        return found


@dataclass(frozen=True)
class Status:
    """State of the antenna."""

    code: int
    number: int | None

    @property
    def key(self) -> str:
        """Key of the state shown to the user."""
        if self.code in (10, 14) and self.number in FAULTS:
            return FAULTS[self.number]
        return STATES.get(self.code, "unknown_state")

    @property
    def satellite(self) -> int | None:
        """Number of the satellite, if the antenna currently reports one."""
        return self.number if self.code in (4, 5, 6, 7) else None


def _text(data: bytes) -> str:
    return data.split(b"\0")[0].decode("latin1").strip("# ")


def parse_status(data: bytes) -> Status:
    """Reply 00B0."""
    number = _text(data[2:4])
    return Status(int(data[0:2], 16), int(number) if number.isdigit() else None)


def parse_voltage(data: bytes) -> float:
    """Reply 00P0, volts."""
    return int(data[2:5]) / 10


def parse_satellite_list(data: bytes) -> list[int]:
    """Reply 0050, numbers of the stored satellites."""
    count = int(data[2:4])
    pairs = [data[4 + 2 * i : 6 + 2 * i] for i in range(count)]
    return list(dict.fromkeys(int(p) for p in pairs if p.isdigit() and int(p) > 0))


def parse_satellite(data: bytes) -> tuple[int, str]:
    """Reply 0040, (number, name with position)."""
    number = int(data[0:2])
    position, name = _text(data[2:8]), _text(data[8:20])
    if position[-1:] in ("E", "W"):
        position = f"{float(position[:-1]):g}° {position[-1]}"
    return number, f"{name or number} ({position})"
