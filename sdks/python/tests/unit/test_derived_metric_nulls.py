# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""A derived time series parses a metric without a value and its reason."""

from __future__ import annotations

from arche_sdk.models import EdgarDerivedMetricsPoint

_POINT = {
    "cik": "0000320193",
    "statement_type": "INCOME_STATEMENT",
    "accounting_standard": "US_GAAP",
    "statement_date": "2024-09-28",
    "fiscal_year": 2024,
    "fiscal_period": "FY",
    "currency": "USD",
}


def test_null_metrics_and_their_reasons_parse() -> None:
    point = EdgarDerivedMetricsPoint.model_validate(
        {
            **_POINT,
            "metrics": {"INTEREST_COVERAGE": None, "DPO": None, "NET_MARGIN": "0.239713"},
            "unavailable": {
                "INTEREST_COVERAGE": {
                    "reason": "MISSING_INPUT",
                    "missing_inputs": ["INTEREST_EXPENSE"],
                },
                "DPO": {"reason": "ZERO_DENOMINATOR", "missing_inputs": []},
            },
        }
    )

    assert point.metrics == {"INTEREST_COVERAGE": None, "DPO": None, "NET_MARGIN": "0.239713"}
    assert point.unavailable["INTEREST_COVERAGE"].reason == "MISSING_INPUT"
    assert point.unavailable["INTEREST_COVERAGE"].missing_inputs == ["INTEREST_EXPENSE"]
    assert point.unavailable["DPO"].missing_inputs == []


def test_a_point_without_reasons_parses() -> None:
    point = EdgarDerivedMetricsPoint.model_validate(
        {**_POINT, "metrics": {"NET_MARGIN": "0.239713"}}
    )

    assert point.metrics == {"NET_MARGIN": "0.239713"}
    assert point.unavailable == {}
