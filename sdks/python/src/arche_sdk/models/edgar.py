# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed EDGAR models for filings/statements/derived metrics/restatements."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ReportingEntity = Literal["REGISTRANT", "PREDECESSOR"]
"""Whose results a statement presents."""


class UsdValue(BaseModel):
    """A fact's value in US dollars, present when ``include_usd`` was requested."""

    model_config = ConfigDict(extra="allow")

    value: str
    usd_per_unit: str
    rate_basis: str
    rate_start: date | None = None
    rate_end: date | None = None
    source: str | None = None


class StatementUsd(BaseModel):
    """A statement's values in US dollars, present when ``include_usd`` was requested."""

    model_config = ConfigDict(extra="allow")

    values: dict[str, str] = Field(default_factory=dict)
    usd_per_unit: str
    rate_basis: str
    rate_start: date | None = None
    rate_end: date | None = None
    source: str | None = None


class NormalizedFact(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric: str
    label: str | None = None
    unit: str
    period_start: date
    period_end: date
    value: str
    dimension: dict[str, str] | None = None
    source_line_item: str | None = None
    usd: UsdValue | None = None


class NormalizedStatement(BaseModel):
    model_config = ConfigDict(extra="allow")

    statement_type: str
    accounting_standard: str
    statement_date: date | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    period_start: date | None = None
    reporting_entity: ReportingEntity = "REGISTRANT"
    currency: str | None = None
    cik: str | None = None
    unit_multiplier: int = 0
    source_accession_id: str | None = None
    meta: dict[str, object] | None = Field(default=None, alias="_meta")
    facts: list[NormalizedFact] = Field(default_factory=list)


class EdgarFiling(BaseModel):
    model_config = ConfigDict(extra="allow")

    accession_id: str
    cik: str
    company_name: str | None = None
    filing_type: str
    filing_date: date
    period_end_date: date | None = None
    is_amendment: bool
    amendment_sequence: int | None = None
    primary_document: str | None = None
    accepted_at: datetime | None = None


class QualityFailedCheck(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    severity: str
    expected_value: str | None = None
    actual_value: str | None = None
    delta: str | None = None
    tolerance: str | None = None


class QualitySkippedCheck(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    reason: str | None = None


class QualityCheckGroup(BaseModel):
    """One group of reconciliation rules; pass_rate is None when nothing was checked."""

    model_config = ConfigDict(extra="allow")

    passed_count: int
    failed_count: int
    skipped_count: int
    pass_rate: str | None = None
    failed_rules: list[QualityFailedCheck] = Field(default_factory=list)
    skipped_rules: list[QualitySkippedCheck] = Field(default_factory=list)


class StatementReconciliationQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    identity: QualityCheckGroup
    cross_statement: QualityCheckGroup
    rollforward: QualityCheckGroup
    calendar: QualityCheckGroup


class StatementCompletenessQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    metrics_expected: int
    metrics_populated: int
    completeness_ratio: str
    missing_metrics: list[str] = Field(default_factory=list)
    metrics_not_reported: int = 0
    metrics_unresolved: int = 0
    reported_completeness_ratio: str | None = None


class DataQualityFlagItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric_name: str
    rule_name: str
    severity: str


class StatementDataQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    evaluated_rule_count: int
    passed_rule_count: int
    failed_rule_count: int
    total_rule_count: int
    not_evaluated_metric_count: int
    pass_rate: str | None = None
    flags: list[DataQualityFlagItem] = Field(default_factory=list)


class StatementMappingQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    mapping_type_counts: dict[str, int] = Field(default_factory=dict)
    overridden_metrics: list[str] = Field(default_factory=list)
    corrected_metrics: list[str] = Field(default_factory=list)
    withheld_metrics: list[str] = Field(default_factory=list)
    metrics_from_other_filings: list[str] = Field(default_factory=list)


class StatementQuality(BaseModel):
    """A statement's quality block, the same on every route that returns a statement."""

    model_config = ConfigDict(extra="allow")

    completeness: StatementCompletenessQuality | None = None
    reconciliation: StatementReconciliationQuality | None = None
    data_quality: StatementDataQuality | None = None
    mapping: StatementMappingQuality | None = None


class EdgarStatementVersion(BaseModel):
    model_config = ConfigDict(extra="allow")

    accession_id: str
    cik: str
    company_name: str | None = None
    statement_type: str
    accounting_standard: str
    statement_date: date
    fiscal_year: int
    fiscal_period: str
    # First day of the reported span; None for a balance sheet.
    period_start: date | None = None
    reporting_entity: ReportingEntity = "REGISTRANT"
    currency: str
    is_restated: bool
    # Accession of the latest later filing whose comparative column restated this period; None when
    # none did.
    restated_by_accession_id: str | None = None
    filing_type: str
    filing_date: date
    accepted_at: datetime | None = None
    # The statement's consolidated figures for its own period, keyed by metric
    # code, each a decimal string; units holds each one's unit.
    values: dict[str, str] = Field(default_factory=dict)
    units: dict[str, str] = Field(default_factory=dict)
    # Returned only when the request sets include_usd=true and the values convert.
    usd: StatementUsd | None = None
    # Returned only when the request sets detail=true.
    content: NormalizedStatement | None = None
    quality: StatementQuality | None = None


class EdgarStatementList(BaseModel):
    model_config = ConfigDict(extra="allow")

    filing: EdgarFiling | None = None
    items: list[EdgarStatementVersion] = Field(default_factory=list)


class MetricOverrideAudit(BaseModel):
    model_config = ConfigDict(extra="allow")

    applied_at: datetime
    reason: str | None = None
    source: str | None = None
    prior_value_hash: str | None = None
    new_value_hash: str | None = None


class StatementMetricAuditChain(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric_name: str
    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    accession_id: str
    filing_accession: str | None = None
    xbrl_concept: str | None = None
    mapping_type: str | None = None
    overrides: list[MetricOverrideAudit] = Field(default_factory=list)


class RestatementMetricDelta(BaseModel):
    model_config = ConfigDict(extra="allow")

    metric: str
    old_value: str | None = None
    new_value: str | None = None
    diff: str | None = None


class RestatementSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    total_metrics_compared: int
    total_metrics_changed: int
    has_material_change: bool


class RestatementDeltaVersion(BaseModel):
    """The filing one side of a restatement delta resolved to."""

    model_config = ConfigDict(extra="allow")

    accession_id: str
    form_type: str
    accepted_at: datetime | None = None


class RestatementDelta(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    from_version: RestatementDeltaVersion
    to_version: RestatementDeltaVersion
    summary: RestatementSummary
    deltas: list[RestatementMetricDelta] = Field(default_factory=list)
    metrics_only_in_from: list[str] = Field(default_factory=list)
    metrics_only_in_to: list[str] = Field(default_factory=list)
    comparability_warning: bool = False


class RestatementLedgerEntry(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    from_version: RestatementDeltaVersion
    to_version: RestatementDeltaVersion
    summary: RestatementSummary
    deltas: list[RestatementMetricDelta] = Field(default_factory=list)


class RestatementLedger(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    total_hops: int
    entries: list[RestatementLedgerEntry] = Field(default_factory=list)


class RestatementMetricTimeline(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    fiscal_year: int
    fiscal_period: str
    by_metric: dict[str, list[list[str]]] = Field(default_factory=dict)
    restatement_frequency: dict[str, int] = Field(default_factory=dict)
    per_metric_max_delta: dict[str, str] = Field(default_factory=dict)
    total_hops: int
    timeline_severity: str


class EdgarDerivedMetricSpec(BaseModel):
    model_config = ConfigDict(extra="allow")

    code: str
    category: str
    description: str
    is_experimental: bool
    required_statement_types: list[str] = Field(default_factory=list)
    required_inputs: list[str] = Field(default_factory=list)
    uses_history: bool
    window_requirements: dict[str, int] = Field(default_factory=dict)


class EdgarDerivedMetricsCatalog(BaseModel):
    model_config = ConfigDict(extra="allow")

    metrics: list[EdgarDerivedMetricSpec] = Field(default_factory=list)


class UnavailableDerivedMetric(BaseModel):
    model_config = ConfigDict(extra="allow")

    reason: str
    missing_inputs: list[str] = Field(default_factory=list)


class EdgarDerivedMetricsPoint(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    statement_type: str
    accounting_standard: str
    statement_date: date
    fiscal_year: int
    fiscal_period: str
    currency: str
    metrics: dict[str, str | None]
    unavailable: dict[str, UnavailableDerivedMetric] = Field(default_factory=dict)
    dividend_period_basis: str | None = None
    payout_ratio_period_basis: str | None = None
    filing_accession: str | None = None
    filing_date: date | None = None
    accepted_at: datetime | None = None


class EdgarDerivedMetricsTimeSeries(BaseModel):
    model_config = ConfigDict(extra="allow")

    ciks: list[str]
    statement_type: str
    frequency: str
    from_date: date
    to_date: date
    points: list[EdgarDerivedMetricsPoint]
    view: str | None = None
