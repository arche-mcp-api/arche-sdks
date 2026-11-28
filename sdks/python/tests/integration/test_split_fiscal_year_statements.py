# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""A fiscal year split at a business combination: two OTHER statements of one filing."""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx

_CIK = "0001823575"
_ACCESSION = "0000950170-23-010666"


def _split_statement(*, start: str, end: str, entity: str) -> dict[str, Any]:
    return {
        "accession_id": _ACCESSION,
        "cik": _CIK,
        "statement_type": "INCOME_STATEMENT",
        "accounting_standard": "US_GAAP",
        "statement_date": end,
        "fiscal_year": 2023,
        "fiscal_period": "OTHER",
        "period_start": start,
        "reporting_entity": entity,
        "currency": "USD",
        "is_restated": False,
        "filing_type": "FORM_10_K",
        "filing_date": "2023-04-28",
        "content": {
            "statement_type": "INCOME_STATEMENT",
            "accounting_standard": "US_GAAP",
            "statement_date": end,
            "fiscal_year": 2023,
            "fiscal_period": "OTHER",
            "period_start": start,
            "reporting_entity": entity,
            "facts": [],
        },
    }


def test_statement_models_read_the_period_start_and_reporting_entity(make_sdk_client) -> None:
    items = [
        _split_statement(start="2022-08-04", end="2023-01-31", entity="REGISTRANT"),
        _split_statement(start="2022-02-01", end="2022-08-03", entity="PREDECESSOR"),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 2, "items": items}
        )

    client = make_sdk_client(handler)
    page = client.statements.list(_CIK, statement_type="INCOME_STATEMENT")

    successor, predecessor = page.items
    assert (successor.period_start, successor.statement_date) == (
        date(2022, 8, 4),
        date(2023, 1, 31),
    )
    assert successor.reporting_entity == "REGISTRANT"
    assert predecessor.reporting_entity == "PREDECESSOR"
    assert predecessor.period_start == date(2022, 2, 1)
    assert predecessor.content is not None
    assert predecessor.content.reporting_entity == "PREDECESSOR"
    assert predecessor.content.period_start == date(2022, 2, 1)


def test_statement_models_default_to_the_registrant() -> None:
    from arche_sdk.models.edgar import EdgarStatementVersion

    item = _split_statement(start="2022-08-04", end="2023-01-31", entity="REGISTRANT")
    del item["reporting_entity"], item["period_start"]
    statement = EdgarStatementVersion.model_validate(item)

    assert statement.reporting_entity == "REGISTRANT"
    assert statement.period_start is None


def test_statement_date_names_one_statement_of_the_filing(make_sdk_client) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        path = request.url.path
        if path.endswith("/audit-chain"):
            data: dict[str, Any] = {
                "metric_name": "REVENUE",
                "cik": _CIK,
                "statement_type": "INCOME_STATEMENT",
                "fiscal_year": 2023,
                "fiscal_period": "OTHER",
                "accession_id": _ACCESSION,
                "overrides": [],
            }
        elif path.endswith("/reconciliation/ledger"):
            return httpx.Response(
                status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
            )
        elif path.endswith("/overrides/trace"):
            data = {
                "cik": _CIK,
                "statement_type": "INCOME_STATEMENT",
                "fiscal_year": 2023,
                "fiscal_period": "OTHER",
                "accession_id": _ACCESSION,
                "total_facts_evaluated": 0,
                "total_facts_remapped": 0,
                "total_facts_suppressed": 0,
                "rules": [],
            }
        else:
            data = {
                "cik": _CIK,
                "statement_type": "INCOME_STATEMENT",
                "fiscal_year": 2023,
                "fiscal_period": "OTHER",
                "accession_id": _ACCESSION,
                "accounting_standard": "US_GAAP",
                "statement_date": "2022-08-03",
                "currency": "USD",
                "facts": [],
                "fact_quality": [],
                "anomalies": [],
            }
        return httpx.Response(status_code=200, json={"data": data})

    client = make_sdk_client(handler)
    client.statements.get_dq_overlay(
        _CIK, "INCOME_STATEMENT", 2023, "OTHER", _ACCESSION, statement_date=date(2022, 8, 3)
    )
    client.statements.get_override_trace(
        _CIK, "INCOME_STATEMENT", 2023, "OTHER", _ACCESSION, statement_date="2022-08-03"
    )
    client.statements.get_metric_audit_chain(
        _CIK,
        _ACCESSION,
        "INCOME_STATEMENT",
        2023,
        "OTHER",
        "REVENUE",
        statement_date=date(2022, 8, 3),
    )
    client.statements.get_reconciliation_ledger(
        _CIK,
        "INCOME_STATEMENT",
        fiscal_year=2023,
        fiscal_period="OTHER",
        accession_id=_ACCESSION,
        statement_date="2022-08-03",
    )
    # Without a date no parameter is sent: the server names the dates to choose from.
    client.statements.get_metric_audit_chain(
        _CIK, _ACCESSION, "INCOME_STATEMENT", 2023, "OTHER", "REVENUE"
    )

    assert [request.url.params.get("statement_date") for request in seen] == [
        "2022-08-03",
        "2022-08-03",
        "2022-08-03",
        "2022-08-03",
        None,
    ]


def test_comparisons_name_one_period_of_a_split_year(make_sdk_client) -> None:
    seen: list[httpx.Request] = []
    _AMENDMENT = "0000950170-23-020000"

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        identity = {
            "cik": _CIK,
            "statement_type": "INCOME_STATEMENT",
            "fiscal_year": 2023,
            "fiscal_period": "OTHER",
        }
        if request.url.path.endswith("/ledger"):
            data: dict[str, Any] = {**identity, "total_hops": 0, "entries": []}
        else:
            data = {
                **identity,
                "from_version": {"accession_id": _ACCESSION, "form_type": "10-K"},
                "to_version": {"accession_id": _AMENDMENT, "form_type": "10-K/A"},
                "summary": {
                    "total_metrics_compared": 1,
                    "total_metrics_changed": 1,
                    "has_material_change": True,
                },
                "deltas": [],
            }
        return httpx.Response(status_code=200, json={"data": data})

    client = make_sdk_client(handler)
    client.statements.get_restatement_delta(
        _CIK,
        "INCOME_STATEMENT",
        2023,
        "OTHER",
        from_accession=_ACCESSION,
        to_accession=_AMENDMENT,
        statement_date=date(2022, 8, 3),
    )
    client.statements.get_restatement_ledger(
        _CIK, "INCOME_STATEMENT", 2023, "OTHER", statement_date="2022-08-03"
    )
    # Without a date no parameter is sent: the server compares the later period.
    client.statements.get_restatement_ledger(_CIK, "INCOME_STATEMENT", 2023, "OTHER")

    assert [request.url.params.get("statement_date") for request in seen] == [
        "2022-08-03",
        "2022-08-03",
        None,
    ]


def test_reconciliation_summary_bucket_reads_its_statement_date(make_sdk_client) -> None:
    buckets = [
        {
            "fiscal_year": 2023,
            "fiscal_period": "OTHER",
            "accession_id": _ACCESSION,
            "statement_date": end,
            "rule_category": "IDENTITY",
            "pass_count": 1,
            "fail_count": 0,
        }
        for end in ("2022-08-03", "2023-01-31")
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json={"data": buckets})

    client = make_sdk_client(handler)
    summary = client.statements.get_reconciliation_summary(_CIK, "INCOME_STATEMENT")

    assert [bucket.statement_date for bucket in summary] == [date(2022, 8, 3), date(2023, 1, 31)]
