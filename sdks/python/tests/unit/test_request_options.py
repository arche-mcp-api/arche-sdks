# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import httpx
from arche_sdk.request_options import RequestOptions


def test_no_request_options_uses_defaults(make_sdk_client) -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["timeout"] = request.extensions.get("timeout")
        seen["headers"] = dict(request.headers)
        return httpx.Response(
            status_code=200,
            json={"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}},
        )

    client = make_sdk_client(handler)
    client.companies.resolve("AAPL")
    assert seen["headers"]["accept"] == "application/json"
    assert seen["timeout"]["connect"] == 30.0


def test_request_options_override_timeout_headers_and_request_id(make_sdk_client) -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["timeout"] = request.extensions.get("timeout")
        seen["headers"] = dict(request.headers)
        return httpx.Response(
            status_code=200,
            json={"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}},
        )

    client = make_sdk_client(handler)
    options = RequestOptions(timeout_seconds=3.5, headers={"X-Extra": "1"}, request_id="rid-1")
    client.companies.resolve("AAPL", options=options)

    assert seen["timeout"]["connect"] == 3.5
    assert seen["headers"]["x-extra"] == "1"
    assert seen["headers"]["x-request-id"] == "rid-1"
