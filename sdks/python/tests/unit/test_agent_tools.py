# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""The agent tools call the endpoints they describe."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from arche_sdk.tools import TOOLS


def _by_name(name: str) -> Any:
    return next(tool for tool in TOOLS if tool.name == name)


@pytest.mark.parametrize(
    ("name", "kwargs", "path", "data"),
    [
        (
            "arche_resolve_company",
            {"ticker": "AAPL"},
            "/v1/edgar/companies:resolve",
            {"cik": "0000320193", "ticker": "AAPL", "as_of": "2026-10-30"},
        ),
        (
            "arche_as_of_financials",
            {"cik": "0000320193", "as_of_date": "2024-06-30"},
            "/v1/edgar/as-of/2024-06-30/financials/0000320193",
            {"cik": "0000320193", "as_of_date": "2024-06-30", "statements": []},
        ),
        (
            "arche_verify_replay",
            {"replay_token": "rt_abc/1"},
            "/v1/query/verify/rt_abc%2F1",
            {"replay_token": "rt_abc/1", "verdict": "MATCH", "matches_original_result": True},
        ),
    ],
)
def test_each_tool_calls_its_endpoint_and_returns_json(
    make_sdk_client: Any, name: str, kwargs: dict[str, Any], path: str, data: dict[str, Any]
) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.raw_path.decode().split("?")[0]
        return httpx.Response(status_code=200, json={"data": data})

    result = _by_name(name).call(make_sdk_client(handler), **kwargs)

    assert seen["path"] == path
    for key, value in data.items():
        assert result[key] == value


def test_the_statements_tool_returns_the_page(make_sdk_client: Any) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(dict(request.url.params))
        return httpx.Response(
            status_code=200, json={"page": 1, "page_size": 5, "total": 0, "items": []}
        )

    result = _by_name("arche_statements").call(
        make_sdk_client(handler), company="AAPL", statement_type="BALANCE_SHEET", page_size=5
    )

    assert result == {"total": 0, "items": []}
    assert seen["statement_type"] == "BALANCE_SHEET"
    assert seen["page_size"] == "5"


def test_arguments_are_validated_before_any_call(make_sdk_client: Any) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no request expected")

    with pytest.raises(ValueError):
        _by_name("arche_statements").call(make_sdk_client(handler), company="AAPL", page_size=0)


def test_the_statements_tool_requires_the_statement_type_the_route_requires(
    make_sdk_client: Any,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no request expected")

    with pytest.raises(ValueError):
        _by_name("arche_statements").call(make_sdk_client(handler), company="AAPL")

    schema = _by_name("arche_statements").args_schema.model_json_schema()
    assert "statement_type" in schema["required"]


def test_every_tool_is_named_described_and_schematized() -> None:
    names = [tool.name for tool in TOOLS]
    assert len(set(names)) == len(names) == 4
    for tool in TOOLS:
        assert tool.description
        assert tool.args_schema.model_json_schema()["properties"]
