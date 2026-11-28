# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import httpx
import pytest
from arche_sdk.errors import ConnectionError, ResponseDecodeError, TimeoutError
from arche_sdk.request_options import RequestOptions


def _resolve_payload() -> dict[str, Any]:
    return {"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}}


def test_request_id_generated_when_absent(make_sdk_client) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler)
    client.companies.resolve("AAPL")
    assert seen.get("x-request-id")


def test_request_id_preserved_when_supplied(make_sdk_client, sample_request_id: str) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler)
    client.companies.resolve("AAPL", options=RequestOptions(request_id=sample_request_id))
    assert seen["x-request-id"] == sample_request_id


def test_request_options_merge_headers_and_timeout(make_sdk_client) -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["headers"] = dict(request.headers)
        seen["timeout"] = request.extensions.get("timeout")
        return httpx.Response(status_code=200, json=_resolve_payload())

    client = make_sdk_client(handler)
    client.companies.resolve(
        "AAPL",
        options=RequestOptions(headers={"X-Custom": "yes"}, timeout_seconds=12.5),
    )

    headers = seen["headers"]
    assert headers["x-custom"] == "yes"
    timeout = seen["timeout"]
    assert timeout is not None
    assert timeout["connect"] == 12.5


def test_non_json_success_raises_decode_error(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, content="not-json")

    client = make_sdk_client(handler)
    with pytest.raises(ResponseDecodeError):
        client.companies.resolve("AAPL")


def test_timeout_maps_to_timeout_error(make_sdk_client) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    client = make_sdk_client(handler)
    with pytest.raises(TimeoutError):
        client.companies.resolve("AAPL")


def test_connection_maps_to_connection_error(make_sdk_client) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connect failure", request=request)

    client = make_sdk_client(handler)
    with pytest.raises(ConnectionError):
        client.companies.resolve("AAPL")
