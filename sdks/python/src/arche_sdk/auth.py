# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Authentication header utilities for Arche SDK."""

from __future__ import annotations

from arche_sdk.config import SDKConfig


class AuthHeaderProvider:
    """Build auth headers for outgoing requests."""

    def __init__(self, config: SDKConfig) -> None:
        self._config = config

    def headers(self) -> dict[str, str]:
        """Return authentication headers.

        Returns:
            A dictionary containing either `X-Api-Key`, `Authorization`, or empty.
        """
        if self._config.api_key:
            return {"X-Api-Key": self._config.api_key}
        if self._config.bearer_token:
            return {"Authorization": f"Bearer {self._config.bearer_token}"}
        return {}
