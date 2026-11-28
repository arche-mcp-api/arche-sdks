# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import httpx
from arche_sdk import ArcheClient


def _resolve_response() -> dict[str, object]:
    return {"data": {"ticker": "AAPL", "as_of": "2026-03-01", "cik": "0000320193"}}


def test_client_context_manager_enter_exit_calls_transport_close(base_url: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=_resolve_response())

    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url=base_url)
    with ArcheClient(api_key="k", base_url=base_url, http_client=http_client) as client:
        closed = {"called": 0}
        original_close = client._transport.close

        def _wrapped_close() -> None:
            closed["called"] += 1
            original_close()

        client._transport.close = _wrapped_close
        same = client.__enter__()
        assert same is client
        assert not http_client.is_closed
        client.companies.resolve("AAPL")
    assert closed["called"] == 1


def test_client_close_idempotent_and_delegates_to_transport(base_url: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=_resolve_response())

    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url=base_url)
    client = ArcheClient(api_key="k", base_url=base_url, http_client=http_client)
    closed = {"called": 0}
    original_close = client._transport.close

    def _wrapped_close() -> None:
        closed["called"] += 1
        original_close()

    client._transport.close = _wrapped_close
    client.close()
    client.close()
    assert closed["called"] == 2
