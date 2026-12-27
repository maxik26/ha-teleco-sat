# Copyright 2026 maxik26, https://github.com/maxik26/ha-teleco-sat
# SPDX-License-Identifier: Apache-2.0

"""Enable custom integrations and Bluetooth for all tests."""

import pytest


@pytest.fixture(autouse=True)
def _enable(enable_custom_integrations, enable_bluetooth):
    yield
