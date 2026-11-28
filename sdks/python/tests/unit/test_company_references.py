# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Methods naming a company accept a CIK or a ticker symbol."""

from __future__ import annotations

import httpx
import pytest

from arche_sdk.resources._base import companies_param, company_param, company_path


def test_company_param_sends_digits_as_cik_and_anything_else_as_ticker() -> None:
    assert company_param("0000320193") == {"cik": "0000320193"}
    assert company_param("CIK320193") == {"cik": "CIK320193"}
    assert company_param("AAPL") == {"ticker": "AAPL"}


def test_companies_param_sends_one_kind_per_request() -> None:
    assert companies_param(["0000320193", "789019"]) == {"ciks": ["0000320193", "789019"]}
    assert companies_param(["AAPL", "MSFT"]) == {"tickers": ["AAPL", "MSFT"]}
    with pytest.raises(ValueError, match="not a mix"):
        companies_param(["AAPL", "0000789019"])


def test_company_path_escapes_a_ticker_into_one_segment() -> None:
    assert company_path("AAPL") == "AAPL"
    assert company_path(" BRK/B ") == "BRK%2FB"


def test_a_path_method_takes_a_ticker(make_sdk_client) -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
        )

    client = make_sdk_client(handler)
    client.filings.list("AAPL")

    assert captured["path"] == "/v1/edgar/companies/AAPL/filings"


def test_a_query_method_sends_a_ticker_as_ticker(make_sdk_client) -> None:
    captured: dict[str, dict[str, str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(status_code=200, json={"data": []})

    client = make_sdk_client(handler)
    client.statements.get_reconciliation_summary("AAPL", "INCOME_STATEMENT")

    assert captured["params"]["ticker"] == "AAPL"
    assert "cik" not in captured["params"]


def test_a_list_method_sends_tickers_as_tickers(
    make_sdk_client, derived_metrics_time_series_payload
) -> None:
    seen: dict[str, list[str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["tickers"] = request.url.params.get_list("tickers")
        seen["ciks"] = request.url.params.get_list("ciks")
        return httpx.Response(status_code=200, json=derived_metrics_time_series_payload)

    client = make_sdk_client(handler)
    client.statements.get_derived_metrics_time_series(
        ciks=["AAPL", "MSFT"],
        statement_type="INCOME_STATEMENT",
        metrics=["GROSS_MARGIN"],
        frequency="annual",
    )

    assert seen == {"tickers": ["AAPL", "MSFT"], "ciks": []}
