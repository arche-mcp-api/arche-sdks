# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""SDK configuration objects for Arche Python SDK."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_BASE_URL = "https://api.arche.fi"
DEFAULT_TIMEOUT_SECONDS = 30.0


@dataclass(frozen=True)
class SDKConfig:
    """Immutable SDK configuration.

    Args:
        api_key: API key for `X-Api-Key` authentication.
        bearer_token: Bearer token for `Authorization` authentication.
        base_url: API base URL.
        timeout_seconds: Default request timeout in seconds.
        user_agent: Optional user-agent string override.
    """

    api_key: str | None = None
    bearer_token: str | None = None
    base_url: str = DEFAULT_BASE_URL
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    user_agent: str | None = None

    def __post_init__(self) -> None:
        if self.api_key and self.bearer_token:
            raise ValueError("Provide either api_key or bearer_token, not both.")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be > 0")
        if not self.base_url:
            raise ValueError("base_url must be non-empty")
