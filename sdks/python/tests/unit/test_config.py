# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import pytest
from arche_sdk.config import SDKConfig


def test_config_rejects_non_positive_timeout() -> None:
    with pytest.raises(ValueError, match="timeout_seconds"):
        SDKConfig(timeout_seconds=0)


def test_config_rejects_empty_base_url() -> None:
    with pytest.raises(ValueError, match="base_url"):
        SDKConfig(base_url="")
