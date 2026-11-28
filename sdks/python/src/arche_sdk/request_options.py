# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Per-request override options."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RequestOptions:
    """Request-level overrides.

    Args:
        headers: Additional headers merged into request headers.
        timeout_seconds: Per-request timeout override.
        request_id: Explicit request ID; generated when omitted.
    """

    headers: dict[str, str] | None = None
    timeout_seconds: float | None = None
    request_id: str | None = None
