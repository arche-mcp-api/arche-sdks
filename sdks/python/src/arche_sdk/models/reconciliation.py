# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed reconciliation models."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict


class ReconciliationResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    accession_id: str | None = None
    rule_id: str
    rule_category: str
    status: str
    severity: str
    expected_value: str | None = None
    actual_value: str | None = None
    delta: str | None = None
    dimension_key: str | None = None
    dimension_labels: dict[str, str] | None = None
    notes: dict[str, object] | None = None


class ReconciliationSummaryBucket(BaseModel):
    model_config = ConfigDict(extra="allow")

    fiscal_year: int
    fiscal_period: str
    accession_id: str
    rule_category: str
    pass_count: int
    fail_count: int
    statement_date: date | None = None
