# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""The llama-index-tools-arche tools call Arche through the framework's own call path."""

from __future__ import annotations

import json

import httpx
from arche_sdk import ArcheClient

from llama_index.tools.arche import arche_tools


def _name(tool: object) -> str:
    name = getattr(tool, "name", None)
    return str(name if isinstance(name, str) else tool.metadata.name)  # type: ignore[attr-defined]


def _client() -> ArcheClient:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/query/verify/rt_1"
        data = {"replay_token": "rt_1", "verdict": "MATCH", "matches_original_result": True}
        return httpx.Response(status_code=200, json={"data": data})

    http_client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.arche.fi"
    )
    return ArcheClient(api_key="test-key", http_client=http_client)


def test_the_four_tools_are_offered() -> None:
    names = sorted(_name(tool) for tool in arche_tools(_client()))
    assert names == [
        "arche_as_of_financials",
        "arche_resolve_company",
        "arche_statements",
        "arche_verify_replay",
    ]


def test_a_tool_runs_through_the_framework() -> None:
    tool = next(t for t in arche_tools(_client()) if _name(t) == "arche_verify_replay")

    result = tool.call(replay_token="rt_1").raw_output

    assert result["verdict"] == "MATCH"
    assert json.dumps(result)
