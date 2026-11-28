# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Point-in-time financials and replay verification models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class AsOfFinancials(BaseModel):
    """A company's statements as they were known at one date."""

    model_config = ConfigDict(extra="allow")

    cik: str
    as_of_date: str
    snapshot_hash: str | None = None
    verify_url: str | None = None
    statements: Any = None


class QueryVerification(BaseModel):
    """Whether a replay token's original result is reproduced today."""

    model_config = ConfigDict(extra="allow")

    replay_token: str
    verdict: str
    matches_original_result: bool | None = None
    query_type: str | None = None
    as_of_date: str | None = None
    result_hash: str | None = None
    recomputed_result_hash: str | None = None
    verified_at: str | None = None


class QueryReplay(BaseModel):
    """A replay token's stored and recomputed result."""

    model_config = ConfigDict(extra="allow")

    replay_mode: str | None = None
    stored_result_available: bool | None = None
    result: Any = None
    recomputed_result: Any = None
    matches_original_result: bool | None = None
