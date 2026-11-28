# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import httpx


def test_narratives_list_and_raw(make_sdk_client, narrative_item) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen.update(dict(request.url.params))
        return httpx.Response(
            status_code=200,
            json={"page": 1, "page_size": 50, "total": 1, "items": [narrative_item]},
        )

    client = make_sdk_client(handler)
    page = client.narratives.list(
        "11111111-1111-1111-1111-111111111111",
        as_of="2024-12-31",
        narrative_type="CHANGE_SUMMARY",
        statement_type="INCOME_STATEMENT",
        page=1,
        page_size=50,
    )
    raw = client.narratives.list_raw(
        "11111111-1111-1111-1111-111111111111",
        as_of="2024-12-31",
        narrative_type="CHANGE_SUMMARY",
        statement_type="INCOME_STATEMENT",
        page=1,
        page_size=50,
    )

    assert seen["path"] == "/v1/ai/companies/11111111-1111-1111-1111-111111111111/narratives"
    assert seen["as_of"] == "2024-12-31"
    assert seen["narrative_type"] == "CHANGE_SUMMARY"
    assert page.items[0].narrative_text == "Revenue improved."
    assert raw.items[0].cik == "0000320193"


def test_narratives_iter_all(make_sdk_client, narrative_item) -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        page = int(request.url.params.get("page", "1"))
        item = dict(narrative_item)
        item["narrative_text"] = f"Revenue improved (page {page})."
        if page == 1:
            return httpx.Response(
                status_code=200, json={"page": 1, "page_size": 1, "total": 2, "items": [item]}
            )
        return httpx.Response(
            status_code=200, json={"page": 2, "page_size": 1, "total": 2, "items": [item]}
        )

    client = make_sdk_client(handler)
    items = list(
        client.narratives.iter_all(
            "11111111-1111-1111-1111-111111111111",
            as_of="2024-12-31",
            narrative_type="CHANGE_SUMMARY",
            page_size=1,
        )
    )

    assert calls["count"] == 2
    assert len(items) == 2
