# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import date
from typing import Any

import httpx
import pytest

_ACCESSION_ID = "0000320193-24-000001"


def _statement_version_item() -> dict[str, Any]:
    return {
        "accession_id": "0000320193-24-000001",
        "cik": "0000320193",
        "company_name": "APPLE INC",
        "statement_type": "INCOME_STATEMENT",
        "accounting_standard": "US_GAAP",
        "statement_date": "2024-09-28",
        "fiscal_year": 2024,
        "fiscal_period": "FY",
        "currency": "USD",
        "is_restated": False,
        "filing_type": "FORM_10_K",
        "filing_date": "2024-11-01",
    }


def test_statements_list_list_raw_and_iter_all(make_sdk_client) -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        page = int(request.url.params.get("page", "1"))
        if page == 1:
            return httpx.Response(
                status_code=200,
                json={"page": 1, "page_size": 1, "total": 2, "items": [_statement_version_item()]},
            )
        item = _statement_version_item()
        item["accession_id"] = "0000320193-24-000002"
        return httpx.Response(
            status_code=200, json={"page": 2, "page_size": 1, "total": 2, "items": [item]}
        )

    client = make_sdk_client(handler)
    page = client.statements.list(
        "0000320193",
        statement_type="INCOME_STATEMENT",
        from_date=date(2020, 1, 1),
        to_date="2024-12-31",
        include_restated=False,
        page=1,
        page_size=1,
    )
    raw = client.statements.list_raw("0000320193", page=1, page_size=1)
    all_items = list(
        client.statements.iter_all("0000320193", statement_type="INCOME_STATEMENT", page_size=1)
    )

    assert page.items[0].accession_id == "0000320193-24-000001"
    assert "version_sequence" not in type(page.items[0]).model_fields
    assert raw.items[0].cik == "0000320193"
    assert [i.accession_id for i in all_items] == [
        "0000320193-24-000001",
        "0000320193-24-000002",
    ]
    assert calls["count"] >= 3


@pytest.mark.parametrize(
    ("method_name", "raw_name", "path", "response_payload", "expected_key", "expected_value"),
    [
        (
            "get_restatement_timeline",
            "get_restatement_timeline_raw",
            "/v1/edgar/companies/0000320193/statements/restatement-timeline",
            {
                "data": {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "by_metric": {},
                    "restatement_frequency": {},
                    "per_metric_max_delta": {},
                    "total_hops": 1,
                    "timeline_severity": "LOW",
                }
            },
            "total_hops",
            1,
        ),
        (
            "get_dq_overlay",
            "get_dq_overlay_raw",
            "/v1/edgar/companies/0000320193/statements/dq/overlay",
            {
                "data": {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "accession_id": _ACCESSION_ID,
                    "accounting_standard": "US_GAAP",
                    "statement_date": "2024-09-28",
                    "currency": "USD",
                    "facts": [],
                    "fact_quality": [],
                    "anomalies": [],
                }
            },
            "currency",
            "USD",
        ),
        (
            "get_override_trace",
            "get_override_trace_raw",
            "/v1/edgar/companies/0000320193/statements/overrides/trace",
            {
                "data": {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "accession_id": _ACCESSION_ID,
                    "total_facts_evaluated": 5,
                    "total_facts_remapped": 1,
                    "total_facts_suppressed": 0,
                    "rules": [],
                }
            },
            "total_facts_evaluated",
            5,
        ),
        (
            "get_restatement_delta",
            "get_restatement_delta_raw",
            "/v1/edgar/statements/restatements/delta",
            {
                "data": {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "from_version": {
                        "accession_id": "0000320193-24-000123",
                        "form_type": "10-K",
                    },
                    "to_version": {
                        "accession_id": "0000320193-25-000008",
                        "form_type": "10-K/A",
                    },
                    "summary": {
                        "total_metrics_compared": 1,
                        "total_metrics_changed": 1,
                        "has_material_change": False,
                    },
                    "deltas": [],
                }
            },
            "fiscal_year",
            2024,
        ),
        (
            "get_restatement_ledger",
            "get_restatement_ledger_raw",
            "/v1/edgar/statements/restatements/ledger",
            {
                "data": {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "total_hops": 1,
                    "entries": [],
                }
            },
            "total_hops",
            1,
        ),
        (
            "get_metric_audit_chain",
            "get_metric_audit_chain_raw",
            "/v1/edgar/companies/0000320193/filings/0000320193-24-000001"
            "/statements/INCOME_STATEMENT/2024/FY/metrics/REVENUE/audit-chain",
            {
                "data": {
                    "metric_name": "REVENUE",
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "accession_id": _ACCESSION_ID,
                    "overrides": [],
                }
            },
            "metric_name",
            "REVENUE",
        ),
        (
            "get_as_of_financials",
            "get_as_of_financials_raw",
            "/v1/edgar/as-of/2024-12-31/financials/0000320193",
            {
                "data": {
                    "cik": "0000320193",
                    "as_of_date": "2024-12-31",
                    "as_of_timestamp": "2024-12-31T23:59:59Z",
                    "snapshot_hash": "hash",
                    "statements": [],
                }
            },
            "snapshot_hash",
            "hash",
        ),
        (
            "get_derived_metrics_catalog",
            "get_derived_metrics_catalog_raw",
            "/v1/edgar/derived-metrics/catalog",
            {"data": {"metrics": []}},
            "metrics",
            [],
        ),
        (
            "get_derived_metrics_time_series",
            "get_derived_metrics_time_series_raw",
            "/v1/edgar/derived-metrics/time-series",
            {
                "data": {
                    "ciks": ["0000320193"],
                    "statement_type": "INCOME_STATEMENT",
                    "frequency": "annual",
                    "from_date": "2020-01-01",
                    "to_date": "2024-12-31",
                    "points": [],
                    "view": None,
                }
            },
            "frequency",
            "annual",
        ),
    ],
)
def test_statements_route_methods(
    make_sdk_client,
    method_name: str,
    raw_name: str,
    path: str,
    response_payload: dict[str, Any],
    expected_key: str,
    expected_value: Any,
) -> None:
    seen_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append(request.url.path)
        return httpx.Response(status_code=200, json=response_payload)

    client = make_sdk_client(handler)

    args_map: dict[str, tuple[Any, ...]] = {
        "get_restatement_timeline": ("0000320193", "INCOME_STATEMENT", 2024, "FY"),
        "get_dq_overlay": ("0000320193", "INCOME_STATEMENT", 2024, "FY", _ACCESSION_ID),
        "get_override_trace": (
            "0000320193",
            "INCOME_STATEMENT",
            2024,
            "FY",
            _ACCESSION_ID,
        ),
        "get_restatement_delta": ("0000320193", "INCOME_STATEMENT", 2024, "FY"),
        "get_restatement_ledger": ("0000320193", "INCOME_STATEMENT", 2024, "FY"),
        "get_metric_audit_chain": (
            "0000320193",
            _ACCESSION_ID,
            "INCOME_STATEMENT",
            2024,
            "FY",
            "REVENUE",
        ),
        "get_as_of_financials": ("2024-12-31", "0000320193"),
        "get_derived_metrics_catalog": tuple(),
        "get_derived_metrics_time_series": (
            ["0000320193"],
            "INCOME_STATEMENT",
            ["GROSS_MARGIN"],
            "annual",
        ),
    }

    method = getattr(client.statements, method_name)
    raw_method = getattr(client.statements, raw_name)

    value = method(*args_map[method_name])
    raw_value = raw_method(*args_map[method_name])

    assert seen_paths[0] == path
    assert getattr(value, expected_key) == expected_value
    assert getattr(raw_value.data, expected_key) == expected_value


def test_reconciliation_summary_and_ledger_and_iter(make_sdk_client) -> None:
    call_paths: list[str] = []
    ledger_request_params: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        call_paths.append(request.url.path)
        if request.url.path.endswith("/summary"):
            return httpx.Response(
                status_code=200,
                json={
                    "data": [
                        {
                            "fiscal_year": 2024,
                            "fiscal_period": "FY",
                            "accession_id": _ACCESSION_ID,
                            "rule_category": "IDENTITY",
                            "pass_count": 10,
                            "fail_count": 0,
                        }
                    ]
                },
            )
        ledger_request_params.append(dict(request.url.params))
        page = int(request.url.params.get("page", "1"))
        if page == 1:
            items = [
                {
                    "cik": "0000320193",
                    "statement_type": "INCOME_STATEMENT",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "accession_id": _ACCESSION_ID,
                    "rule_id": "RULE_1",
                    "rule_category": "IDENTITY",
                    "status": "PASS",
                    "severity": "LOW",
                }
            ]
            return httpx.Response(
                status_code=200, json={"page": 1, "page_size": 1, "total": 2, "items": items}
            )

        items = [
            {
                "cik": "0000320193",
                "statement_type": "INCOME_STATEMENT",
                "fiscal_year": 2024,
                "fiscal_period": "FY",
                "accession_id": _ACCESSION_ID,
                "rule_id": "RULE_2",
                "rule_category": "IDENTITY",
                "status": "FAIL",
                "severity": "MEDIUM",
            }
        ]
        return httpx.Response(
            status_code=200, json={"page": 2, "page_size": 1, "total": 2, "items": items}
        )

    client = make_sdk_client(handler)

    summary = client.statements.get_reconciliation_summary(
        "0000320193",
        "INCOME_STATEMENT",
        fiscal_year_from=2023,
        fiscal_year_to=2024,
        rule_category="IDENTITY",
        limit=100,
    )
    raw_summary = client.statements.get_reconciliation_summary_raw(
        "0000320193",
        "INCOME_STATEMENT",
        fiscal_year_from=2023,
        fiscal_year_to=2024,
    )

    ledger = client.statements.get_reconciliation_ledger(
        "0000320193",
        "INCOME_STATEMENT",
        fiscal_year=2024,
        fiscal_period="FY",
        accession_id=_ACCESSION_ID,
        rule_category="IDENTITY",
        limit=100,
        statuses=["PASS", "FAIL"],
        page=1,
        page_size=1,
    )
    raw_ledger = client.statements.get_reconciliation_ledger_raw(
        "0000320193",
        "INCOME_STATEMENT",
        fiscal_year=2024,
        fiscal_period="FY",
        accession_id=_ACCESSION_ID,
        rule_category="IDENTITY",
        limit=100,
        statuses=["PASS", "FAIL"],
        page=1,
        page_size=1,
    )
    iter_items = list(
        client.statements.iter_reconciliation_ledger(
            "0000320193",
            "INCOME_STATEMENT",
            statuses=["PASS", "FAIL"],
            page_size=1,
        )
    )

    assert summary[0].fiscal_year == 2024
    assert summary[0].accession_id == _ACCESSION_ID
    assert raw_summary.data[0].rule_category == "IDENTITY"
    assert ledger.items[0].rule_id == "RULE_1"
    assert ledger.items[0].accession_id == _ACCESSION_ID
    assert raw_ledger.items[0].status == "PASS"
    assert [i.rule_id for i in iter_items] == ["RULE_1", "RULE_2"]
    assert "/v1/edgar/reconciliation/summary" in call_paths
    assert "/v1/edgar/reconciliation/ledger" in call_paths
    first_ledger_params = ledger_request_params[0]
    assert first_ledger_params["fiscal_year"] == "2024"
    assert first_ledger_params["fiscal_period"] == "FY"
    assert first_ledger_params["accession_id"] == _ACCESSION_ID
    assert "statement_version_id" not in first_ledger_params
    assert "version_sequence" not in first_ledger_params
    assert "reconciliation_run_id" not in first_ledger_params
    assert first_ledger_params["rule_category"] == "IDENTITY"
    assert first_ledger_params["limit"] == "100"


def test_reconciliation_summary_requires_year_pair(make_sdk_client) -> None:
    client = make_sdk_client(lambda _: httpx.Response(status_code=200, json={"data": []}))
    with pytest.raises(ValueError, match="provided together"):
        client.statements.get_reconciliation_summary(
            "0000320193", "INCOME_STATEMENT", fiscal_year_from=2020
        )


def test_derived_metrics_time_series_requires_non_empty_lists(make_sdk_client) -> None:
    client = make_sdk_client(lambda _: httpx.Response(status_code=200, json={"data": {}}))

    with pytest.raises(ValueError, match="ciks"):
        client.statements.get_derived_metrics_time_series(
            [], "INCOME_STATEMENT", ["GROSS_MARGIN"], "annual"
        )

    with pytest.raises(ValueError, match="metrics"):
        client.statements.get_derived_metrics_time_series(
            ["0000320193"], "INCOME_STATEMENT", [], "annual"
        )


def test_restatement_delta_selectors_are_optional(make_sdk_client) -> None:
    seen_params: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_params.append(dict(request.url.params))
        end = {
            "accession_id": "0001069183-25-000019",
            "form_type": "10-K",
            "accepted_at": "2025-02-28T21:22:06Z",
        }
        return httpx.Response(
            status_code=200,
            json={
                "data": {
                    "cik": "0001069183",
                    "statement_type": "BALANCE_SHEET",
                    "fiscal_year": 2024,
                    "fiscal_period": "FY",
                    "from_version": end,
                    "to_version": {
                        **end,
                        "accession_id": "0001069183-25-000075",
                        "form_type": "10-K/A",
                    },
                    "summary": {
                        "total_metrics_compared": 3,
                        "total_metrics_changed": 1,
                        "has_material_change": True,
                    },
                    "deltas": [],
                }
            },
        )

    client = make_sdk_client(handler)
    identity = ("0001069183", "BALANCE_SHEET", 2024, "FY")

    by_accession = client.statements.get_restatement_delta(
        *identity,
        from_accession="0001069183-25-000019",
        to_accession="0001069183-25-000075",
    )
    client.statements.get_restatement_delta(*identity)

    identity_params = {
        "cik": "0001069183",
        "statement_type": "BALANCE_SHEET",
        "fiscal_year": "2024",
        "fiscal_period": "FY",
    }
    assert seen_params == [
        {
            **identity_params,
            "from_accession": "0001069183-25-000019",
            "to_accession": "0001069183-25-000075",
        },
        identity_params,
    ]
    assert by_accession.from_version.accession_id == "0001069183-25-000019"
    assert by_accession.from_version.form_type == "10-K"
    assert by_accession.to_version.form_type == "10-K/A"
    assert by_accession.to_version.accession_id == "0001069183-25-000075"
    assert not hasattr(by_accession.to_version, "statement_version_id")
    assert not hasattr(by_accession.to_version, "version_sequence")


def test_as_of_statements_carry_flat_values_and_ask_for_detail(make_sdk_client) -> None:
    seen: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        statement = {
            **_statement_version_item(),
            "values": {"REVENUE": "391035000000", "DILUTED_EPS": "6.08"},
            "units": {"REVENUE": "USD", "DILUTED_EPS": "USD/share"},
        }
        return httpx.Response(
            status_code=200,
            json={
                "data": {
                    "cik": "0000320193",
                    "as_of_date": "2024-12-31",
                    "as_of_timestamp": "2024-12-31T23:59:59Z",
                    "snapshot_hash": "a" * 64,
                    "statements": [statement],
                }
            },
        )

    client = make_sdk_client(handler)
    flat = client.statements.get_as_of_financials("2024-12-31", "0000320193")
    client.statements.get_as_of_financials("2024-12-31", "0000320193", detail=True)

    assert seen == [{}, {"detail": "true"}]
    assert flat.statements[0].values["REVENUE"] == "391035000000"
    assert flat.statements[0].units["DILUTED_EPS"] == "USD/share"
    assert flat.statements[0].content is None


def test_as_of_page_sends_filters_and_reads_selection_counts(make_sdk_client) -> None:
    seen: list[tuple[str, dict[str, str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, dict(request.url.params)))
        return httpx.Response(
            status_code=200,
            json={
                "data": {
                    "cik": "0000320193",
                    "as_of_date": "2025-03-31",
                    "as_of_timestamp": "2025-03-31T23:59:59Z",
                    "snapshot_hash": "a" * 64,
                    "statements": [_statement_version_item()],
                    "snapshot_statement_count": 203,
                    "matched_count": 1,
                    "selected_count": 1,
                }
            },
        )

    client = make_sdk_client(handler)
    page = client.statements.get_as_of_financials_page(
        "2025-03-31",
        "0000320193",
        limit=10,
        statement_type="INCOME_STATEMENT",
        fiscal_year_from=2024,
        fiscal_year_to=2024,
        fiscal_period="FY",
    )

    assert seen == [
        (
            "/v1/edgar/as-of/2025-03-31/financials/0000320193/page",
            {
                "limit": "10",
                "statement_type": "INCOME_STATEMENT",
                "fiscal_year_from": "2024",
                "fiscal_year_to": "2024",
                "fiscal_period": "FY",
            },
        )
    ]
    assert page.snapshot_statement_count == 203
    assert page.matched_count == 1
    assert page.selected_count == 1
    assert len(page.statements) == 1
