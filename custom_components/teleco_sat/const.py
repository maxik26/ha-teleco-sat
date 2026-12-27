# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Constants for the Teleco satellite antenna."""

from datetime import timedelta

DOMAIN = "teleco_sat"

NOTIFY_UUID = "0003cdd1-0000-1000-8000-00805f9b0131"
WRITE_UUID = "0003cdd2-0000-1000-8000-00805f9b0131"

POLL_INTERVAL = timedelta(minutes=5)
REPLY_SECONDS = 2.5
# While the dish moves, the connection stays open and the status is read continuously.
WATCH_STEP_SECONDS = 1.5
SETTLE_SECONDS = 10.0
WATCH_MAX_SECONDS = 420.0
REACTION_SECONDS = 12.0
RECONNECT_SECONDS = 3.0
# Time to allow pairing on the antenna, and the pause between two attempts.
PAIR_SECONDS = 180.0
PAIR_RETRY_SECONDS = 2.0

CONF_SATELLITE = "satellite"
