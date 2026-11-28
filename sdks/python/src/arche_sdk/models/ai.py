# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed AI models for narratives endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NarrativeCitation(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric_code: str
    period: str
    value: str
    comparison: str | None = None


class Narrative(BaseModel):
    model_config = ConfigDict(extra="allow")

    company_id: str
    cik: str
    as_of_timestamp: datetime
    narrative_type: str
    window_label: str
    input_hash: str
    narrative_text: str
    citations: list[NarrativeCitation]
    created_at: datetime
