# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import date

import httpx


def test_scalar_boolean_optional_and_date_query_serialization(make_sdk_client) -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            status_code=200,
            json={
                "page": 1,
                "page_size": 50,
                "total": 0,
                "items": [],
            },
        )

    client = make_sdk_client(handler)
    client.filings.list(
        "0000320193",
        include_amendments=True,
        from_date=date(2024, 1, 1),
        to_date="2024-12-31",
        page=1,
        page_size=50,
    )

    assert captured["path"] == "/v1/edgar/companies/0000320193/filings"
    params = captured["params"]
    assert params["include_amendments"] == "true"
    assert params["from_date"] == "2024-01-01"
    assert params["to_date"] == "2024-12-31"


def test_none_optional_params_are_omitted(make_sdk_client) -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            status_code=200,
            json={"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}},
        )

    client = make_sdk_client(handler)
    client.companies.resolve("AAPL", as_of=None)

    params = captured["params"]
    assert "as_of" not in params
    assert params["ticker"] == "AAPL"


def test_list_query_params_use_repeated_keys(
    make_sdk_client, derived_metrics_time_series_payload
) -> None:
    seen: dict[str, list[str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["ciks"] = request.url.params.get_list("ciks")
        seen["metrics"] = request.url.params.get_list("metrics")
        return httpx.Response(status_code=200, json=derived_metrics_time_series_payload)

    client = make_sdk_client(handler)
    client.statements.get_derived_metrics_time_series(
        ciks=["0000320193", "0000789019"],
        statement_type="INCOME_STATEMENT",
        metrics=["GROSS_MARGIN", "OPERATING_MARGIN"],
        frequency="annual",
    )

    assert seen["ciks"] == ["0000320193", "0000789019"]
    assert seen["metrics"] == ["GROSS_MARGIN", "OPERATING_MARGIN"]


def test_statuses_and_filing_types_list_serialization(make_sdk_client) -> None:
    captured: dict[str, list[str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/ledger"):
            captured["statuses"] = request.url.params.get_list("statuses")
            return httpx.Response(
                status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
            )
        captured["filing_types"] = request.url.params.get_list("filing_types")
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
        )

    client = make_sdk_client(handler)
    client.filings.list("0000320193", filing_types=["10-K", "10-Q"])
    client.statements.get_reconciliation_ledger(
        "0000320193", "INCOME_STATEMENT", statuses=["PASS", "FAIL"]
    )

    assert captured["filing_types"] == ["10-K", "10-Q"]
    assert captured["statuses"] == ["PASS", "FAIL"]
