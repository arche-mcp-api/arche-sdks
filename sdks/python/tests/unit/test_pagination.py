# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import httpx
from arche_sdk.pagination import Page


def _filing(accession_id: str) -> dict[str, Any]:
    return {
        "accession_id": accession_id,
        "cik": "0000320193",
        "filing_type": "FORM_10_K",
        "filing_date": "2024-01-01",
        "is_amendment": False,
    }


def test_page_has_next_property() -> None:
    assert Page(page=1, page_size=50, total=100, items=[]).has_next
    assert not Page(page=2, page_size=50, total=100, items=[]).has_next


def test_empty_paginated_page(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
        )

    client = make_sdk_client(handler)
    page = client.filings.list("0000320193")
    assert page.items == []
    assert not page.has_next


def test_iter_all_traverses_multiple_pages_and_stops(make_sdk_client) -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        page = int(request.url.params.get("page", "1"))
        if page == 1:
            return httpx.Response(
                status_code=200,
                json={"page": 1, "page_size": 1, "total": 2, "items": [_filing("a1")]},
            )
        return httpx.Response(
            status_code=200, json={"page": 2, "page_size": 1, "total": 2, "items": [_filing("a2")]}
        )

    client = make_sdk_client(handler)
    items = list(client.filings.iter_all("0000320193", page_size=1))
    assert calls["count"] == 2
    assert [item.accession_id for item in items] == ["a1", "a2"]


def test_iter_all_single_page(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 10, "total": 1, "items": [_filing("a1")]}
        )

    client = make_sdk_client(handler)
    items = list(client.filings.iter_all("0000320193", page_size=10))
    assert [item.accession_id for item in items] == ["a1"]


def test_iter_all_empty_first_page(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 0, "items": []}
        )

    client = make_sdk_client(handler)
    assert list(client.filings.iter_all("0000320193")) == []


def test_iter_all_handles_inconsistent_total_without_infinite_loop(make_sdk_client) -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        page = int(request.url.params.get("page", "1"))
        return httpx.Response(
            status_code=200,
            json={"page": page, "page_size": 50, "total": 75, "items": []},
        )

    client = make_sdk_client(handler)
    items = list(client.filings.iter_all("0000320193", page_size=50))
    assert items == []
    assert calls["count"] == 2


def test_iter_all_total_smaller_than_page_size(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 50, "total": 1, "items": [_filing("a1")]}
        )

    client = make_sdk_client(handler)
    items = list(client.filings.iter_all("0000320193", page_size=50))
    assert len(items) == 1
