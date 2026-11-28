# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed statement-adjacent models (DQ, overrides, as-of financials)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from arche_sdk.models.edgar import EdgarStatementVersion, NormalizedFact


class FactQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    metric: str
    dimension_key: str
    severity: str
    is_present: bool
    is_non_negative: bool | None = None
    is_consistent_with_history: bool | None = None
    has_known_issue: bool
    details: dict[str, str] | None = None


class DQAnomaly(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric: str | None = None
    dimension_key: str | None = None
    rule_code: str
    severity: str
    message: str
    details: dict[str, str] | None = None


class StatementDQOverlay(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    accession_id: str
    accounting_standard: str
    statement_date: date
    currency: str
    max_severity: str | None = None
    facts: list[NormalizedFact] = Field(default_factory=list)
    fact_quality: list[FactQuality] = Field(default_factory=list)
    anomalies: list[DQAnomaly] = Field(default_factory=list)


class OverrideRuleApplication(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    scope: str
    priority: int
    action: str
    source_concept: str | None = None
    target_metric_code: str | None = None
    target_dimension_key: str | None = None
    is_effective: bool
    reason: str | None = None
    contributes_to_metrics: bool


class StatementOverrideTrace(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    accession_id: str
    gaap_concept: str | None = None
    canonical_metric_code: str | None = None
    dimension_key: str | None = None
    total_facts_evaluated: int
    total_facts_remapped: int
    total_facts_suppressed: int
    rules: list[OverrideRuleApplication] = Field(default_factory=list)


class EdgarFinancialsAsOf(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    as_of_date: str
    as_of_timestamp: datetime
    snapshot_hash: str
    verify_url: str | None = None
    meta: dict[str, object] | None = Field(default=None, alias="_meta")
    statements: list[EdgarStatementVersion] = Field(default_factory=list)


class EdgarFinancialsAsOfPage(EdgarFinancialsAsOf):
    """One filtered page of a company's as-of statements."""

    snapshot_statement_count: int
    matched_count: int
    selected_count: int
