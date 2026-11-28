# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import date
from typing import Any

import httpx


def _filing(accession_id: str) -> dict[str, Any]:
    return {
        "accession_id": accession_id,
        "cik": "0000320193",
        "filing_type": "FORM_10_K",
        "filing_date": "2024-01-01",
        "is_amendment": False,
    }


def test_filings_list_and_list_raw(make_sdk_client) -> None:
    seen_paths: list[str] = []
    seen_params: list[httpx.QueryParams] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append(request.url.path)
        seen_params.append(request.url.params)
        return httpx.Response(
            status_code=200,
            json={"page": 1, "page_size": 2, "total": 2, "items": [_filing("a1"), _filing("a2")]},
        )

    client = make_sdk_client(handler)
    page = client.filings.list(
        "0000320193",
        filing_types=["10-K"],
        from_date=date(2024, 1, 1),
        to_date="2024-12-31",
        include_amendments=True,
        page=1,
        page_size=2,
    )
    raw = client.filings.list_raw("0000320193", page=1, page_size=2)

    assert seen_paths[0] == "/v1/edgar/companies/0000320193/filings"
    assert seen_params[0].get_list("filing_types") == ["10-K"]
    assert seen_params[0]["include_amendments"] == "true"
    assert page.has_next is False
    assert len(page.items) == 2
    assert raw.total == 2


def test_filings_iter_all_preserves_filters_across_pages(make_sdk_client) -> None:
    calls: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        calls.append(params)
        page = int(params["page"])
        if page == 1:
            return httpx.Response(
                status_code=200,
                json={"page": 1, "page_size": 1, "total": 2, "items": [_filing("a1")]},
            )
        return httpx.Response(
            status_code=200, json={"page": 2, "page_size": 1, "total": 2, "items": [_filing("a2")]}
        )

    client = make_sdk_client(handler)
    items = list(
        client.filings.iter_all(
            "0000320193",
            filing_types=["10-K"],
            include_amendments=False,
            page_size=1,
        )
    )

    assert [item.accession_id for item in items] == ["a1", "a2"]
    assert len(calls) == 2
    assert calls[0]["filing_types"] == "10-K"
    assert calls[1]["filing_types"] == "10-K"
    assert calls[0]["include_amendments"] == "false"
    assert calls[1]["include_amendments"] == "false"


def test_filings_get_and_raw(make_sdk_client) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/edgar/companies/0000320193/filings/a1"
        assert request.url.params["include_statements"] == "true"
        assert request.url.params["include_long_form"] == "false"
        return httpx.Response(status_code=200, json={"data": _filing("a1")})

    client = make_sdk_client(handler)
    filing = client.filings.get(
        "0000320193", "a1", include_statements=True, include_long_form=False
    )
    raw = client.filings.get_raw(
        "0000320193", "a1", include_statements=True, include_long_form=False
    )

    assert filing.accession_id == "a1"
    assert raw.data.cik == "0000320193"


def test_filings_list_statements_and_raw(make_sdk_client, statement_version_item) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/edgar/companies/0000320193/filings/a1/statements"
        assert request.url.params["include_restated"] == "true"
        assert request.url.params["detail"] == "false"
        return httpx.Response(
            status_code=200,
            json={"data": {"filing": _filing("a1"), "items": [statement_version_item]}},
        )

    client = make_sdk_client(handler)
    result = client.filings.list_statements(
        "0000320193",
        "a1",
        statement_type="INCOME_STATEMENT",
        include_restated=True,
        detail=False,
    )
    raw = client.filings.list_statements_raw(
        "0000320193",
        "a1",
        statement_type="INCOME_STATEMENT",
        include_restated=True,
        detail=False,
    )

    assert result.filing is not None
    assert result.items[0].statement_type == "INCOME_STATEMENT"
    assert raw.data.items[0].accession_id == "0000320193-24-000001"
    assert "version_sequence" not in type(raw.data.items[0]).model_fields


def test_filings_list_validates_page_params(make_sdk_client) -> None:
    client = make_sdk_client(
        lambda _: httpx.Response(
            status_code=200, json={"page": 1, "page_size": 1, "total": 0, "items": []}
        )
    )

    try:
        client.filings.list("0000320193", page=0)
    except ValueError as exc:
        assert "page" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid page")


def test_filings_list_accepts_a_non_list_sequence(make_sdk_client) -> None:
    """A tuple of filing types is serialized the same as a list."""
    seen_params: list[httpx.QueryParams] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_params.append(request.url.params)
        return httpx.Response(
            status_code=200,
            json={"page": 1, "page_size": 1, "total": 1, "items": [_filing("a1")]},
        )

    client = make_sdk_client(handler)
    client.filings.list("0000320193", filing_types=("10-K", "10-Q"))

    assert seen_params[0].get_list("filing_types") == ["10-K", "10-Q"]
