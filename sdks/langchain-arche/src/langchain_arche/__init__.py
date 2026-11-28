# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Arche's SEC financial data tools for LangChain agents."""

from __future__ import annotations

from typing import Any

from arche_sdk import ArcheClient
from arche_sdk.tools import TOOLS, ArcheTool
from langchain_core.tools import StructuredTool

__version__ = "0.1.2"


def _bound(tool: ArcheTool, client: ArcheClient) -> Any:
    def run(**kwargs: Any) -> Any:
        return tool.call(client, **kwargs)

    return run


def arche_tools(client: ArcheClient | None = None, **client_kwargs: Any) -> list[StructuredTool]:
    """Return the Arche tools as LangChain ``StructuredTool`` objects.

    Args:
        client: A configured client; one is built from ``client_kwargs`` if omitted.
        **client_kwargs: ``ArcheClient`` arguments, for example ``api_key``.

    Returns:
        One tool each to resolve a company, list its statements, read them as of
        a date and verify a replay token.
    """
    client = client or ArcheClient(**client_kwargs)
    return [
        StructuredTool.from_function(
            func=_bound(tool, client),
            name=tool.name,
            description=tool.description,
            args_schema=tool.args_schema,
        )
        for tool in TOOLS
    ]


__all__ = ["arche_tools"]
