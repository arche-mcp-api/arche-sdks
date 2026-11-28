# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import httpx
import pytest
from arche_sdk import ArcheClient


def _resolve_payload() -> dict[str, Any]:
    return {"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}}


def test_api_key_auth_header(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler, api_key="api-key")
    client.companies.resolve("AAPL")
    assert seen["x-api-key"] == "api-key"
    assert "authorization" not in seen


def test_bearer_auth_header(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler, api_key=None, bearer_token="bearer")
    client.companies.resolve("AAPL")
    assert seen["authorization"] == "Bearer bearer"
    assert "x-api-key" not in seen


def test_both_auth_modes_rejected() -> None:
    with pytest.raises(ValueError, match="either api_key or bearer_token"):
        ArcheClient(api_key="a", bearer_token="b")


def test_unauthenticated_client_allowed(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler, api_key=None, bearer_token=None)
    client.companies.resolve("AAPL")
    assert "x-api-key" not in seen
    assert "authorization" not in seen


def test_user_agent_accept_and_content_type_headers(make_sdk_client) -> None:
    seen_get: dict[str, str] = {}
    seen_post: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            seen_get.update(request.headers)
            return httpx.Response(status_code=200, json=_resolve_payload())
        seen_post.update(request.headers)
        return httpx.Response(status_code=200, json={"data": {}})

    client = make_sdk_client(handler, user_agent="custom-agent/1.0")
    client.companies.resolve("AAPL")
    # No public SDK method posts; exercise the transport's POST path directly.
    client._transport.request("POST", "/v1/echo")

    assert seen_get["user-agent"] == "custom-agent/1.0"
    assert seen_get["accept"] == "application/json"
    assert "content-type" not in seen_get

    assert seen_post["accept"] == "application/json"
    assert seen_post["content-type"] == "application/json"
