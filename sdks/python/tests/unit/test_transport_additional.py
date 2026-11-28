# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import httpx
import pytest
from arche_sdk import ArcheClient
from arche_sdk.errors import APIError, ServerError, TransportError


def test_generic_request_error_maps_to_transport_error(make_sdk_client) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.RequestError("generic request error", request=request)

    client = make_sdk_client(handler)
    with pytest.raises(TransportError):
        client.companies.resolve("AAPL")


def test_error_list_json_fallback_to_details_body_list(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=500, json=[{"error": "oops"}])

    client = make_sdk_client(handler)
    with pytest.raises(ServerError) as exc:
        client.companies.resolve("AAPL")
    assert exc.value.details == {"body": [{"error": "oops"}]}


def test_unmapped_http_status_raises_api_error(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=418,
            json={
                "error": {
                    "code": "TEAPOT",
                    "http_status": 418,
                    "message": "short and stout",
                    "details": {"kind": "teapot"},
                    "trace_id": "trace-418",
                }
            },
            headers={"X-Request-ID": "req-418"},
        )

    client = make_sdk_client(handler)
    with pytest.raises(APIError) as exc:
        client.companies.resolve("AAPL")

    assert exc.value.status_code == 418
    assert exc.value.code == "TEAPOT"
    assert exc.value.trace_id == "trace-418"
    assert exc.value.request_id == "req-418"


def test_transport_close_owned_client() -> None:
    # Exercise HTTPTransport._owns_client=True close branch via default client creation.
    client = ArcheClient(api_key="k", base_url="https://api.arche.fi")
    transport = client._transport
    assert transport._owns_client is True
    assert not transport._client.is_closed
    client.close()
    assert transport._client.is_closed
