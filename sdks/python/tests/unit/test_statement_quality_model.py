# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""A statement's quality block parses into typed models on every statement."""

from __future__ import annotations

from arche_sdk.models import EdgarStatementVersion, StatementQuality

_GROUP_EMPTY = {
    "passed_count": 0,
    "failed_count": 0,
    "skipped_count": 0,
    "pass_rate": None,
    "failed_rules": [],
    "skipped_rules": [],
}

_STATEMENT = {
    "accession_id": "0000320193-24-000123",
    "cik": "0000320193",
    "statement_type": "BALANCE_SHEET",
    "accounting_standard": "US_GAAP",
    "statement_date": "2024-09-28",
    "fiscal_year": 2024,
    "fiscal_period": "FY",
    "currency": "USD",
    "is_restated": False,
    "filing_type": "10-K",
    "filing_date": "2024-11-01",
    "quality": {
        "completeness": {
            "metrics_expected": 20,
            "metrics_populated": 19,
            "completeness_ratio": "0.950",
            "missing_metrics": ["INVENTORIES"],
            "metrics_not_reported": 1,
            "metrics_unresolved": 0,
            "reported_completeness_ratio": "1.000",
        },
        "reconciliation": {
            "identity": {
                "passed_count": 1,
                "failed_count": 1,
                "skipped_count": 1,
                "pass_rate": "0.5000",
                "failed_rules": [
                    {
                        "rule_id": "bs_assets_eq_liab_plus_equity",
                        "severity": "LOW",
                        "expected_value": "100",
                        "actual_value": "101",
                        "delta": "1",
                        "tolerance": "0.5",
                    }
                ],
                "skipped_rules": [
                    {
                        "rule_id": "bs_assets_eq_current_plus_noncurrent",
                        "reason": "MISSING_REQUIRED_METRICS",
                    }
                ],
            },
            "cross_statement": _GROUP_EMPTY,
            "rollforward": _GROUP_EMPTY,
            "calendar": _GROUP_EMPTY,
        },
        "data_quality": None,
        "mapping": {
            "mapping_type_counts": {"DIRECT": 19, "UNKNOWN": 0},
            "overridden_metrics": [],
            "corrected_metrics": [],
            "withheld_metrics": [],
            "metrics_from_other_filings": [],
        },
    },
}


def test_a_statement_parses_its_quality_block() -> None:
    statement = EdgarStatementVersion.model_validate(_STATEMENT)

    quality = statement.quality
    assert isinstance(quality, StatementQuality)
    assert quality.completeness is not None
    assert quality.completeness.missing_metrics == ["INVENTORIES"]
    assert quality.reconciliation is not None
    identity = quality.reconciliation.identity
    assert identity.pass_rate == "0.5000"
    assert identity.failed_rules[0].delta == "1"
    assert identity.skipped_rules[0].reason == "MISSING_REQUIRED_METRICS"
    assert quality.reconciliation.rollforward.pass_rate is None
    assert quality.data_quality is None
    assert quality.mapping is not None
    assert quality.mapping.mapping_type_counts["DIRECT"] == 19


def test_a_statement_without_a_quality_block_still_parses() -> None:
    statement = EdgarStatementVersion.model_validate(
        {key: value for key, value in _STATEMENT.items() if key != "quality"}
    )

    assert statement.quality is None
