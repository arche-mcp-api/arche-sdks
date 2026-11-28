# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import date

import httpx


def test_companies_get_and_get_raw(make_sdk_client, success_company_profile_payload) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        return httpx.Response(status_code=200, json=success_company_profile_payload)

    client = make_sdk_client(handler)
    profile = client.companies.get("0000320193")
    raw = client.companies.get_raw("0000320193")

    assert seen["path"] == "/v1/edgar/companies/0000320193"
    assert profile.entity_name == "APPLE INC"
    assert raw.data.cik == "0000320193"


def test_companies_resolve_builds_query_and_parses(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(dict(request.url.params))
        return httpx.Response(
            status_code=200,
            json={
                "data": {
                    "ticker": "AAPL",
                    "exchange": "XNAS",
                    "as_of": "2024-12-31",
                    "cik": "0000320193",
                }
            },
        )

    client = make_sdk_client(handler)
    resolved = client.companies.resolve("AAPL", as_of=date(2024, 12, 31))

    assert seen["ticker"] == "AAPL"
    assert seen["as_of"] == "2024-12-31"
    assert "exchange" not in seen
    assert resolved.cik == "0000320193"
    assert resolved.exchange == "XNAS"


def test_companies_get_completeness(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        return httpx.Response(
            status_code=200,
            json={"data": {"cik": "0000320193", "statement_types_available": ["INCOME_STATEMENT"]}},
        )

    client = make_sdk_client(handler)
    result = client.companies.get_completeness("0000320193")
    raw = client.companies.get_completeness_raw("0000320193")

    assert seen["path"] == "/v1/edgar/companies/0000320193/completeness"
    assert result.cik == "0000320193"
    assert raw.data.statement_types_available == ["INCOME_STATEMENT"]


def test_companies_resolve_validates_empty_ticker(make_sdk_client) -> None:
    client = make_sdk_client(lambda _: httpx.Response(status_code=200, json={"data": {}}))

    try:
        client.companies.resolve("   ")
    except ValueError as exc:
        assert "ticker" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty ticker")
