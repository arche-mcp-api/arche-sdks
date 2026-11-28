# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Arche's SEC financial data tools for LlamaIndex agents."""

from __future__ import annotations

from typing import Any

from arche_sdk import ArcheClient
from arche_sdk.tools import TOOLS, ArcheTool
from llama_index.core.tools import FunctionTool

__version__ = "0.1.1"


def _bound(tool: ArcheTool, client: ArcheClient) -> Any:
    def run(**kwargs: Any) -> Any:
        return tool.call(client, **kwargs)

    run.__name__ = tool.name
    run.__doc__ = tool.description
    return run


def arche_tools(client: ArcheClient | None = None, **client_kwargs: Any) -> list[FunctionTool]:
    """Return the Arche tools as LlamaIndex ``FunctionTool`` objects.

    Args:
        client: A configured client; one is built from ``client_kwargs`` if omitted.
        **client_kwargs: ``ArcheClient`` arguments, for example ``api_key``.

    Returns:
        One tool each to resolve a company, list its statements, read them as of
        a date and verify a replay token.
    """
    client = client or ArcheClient(**client_kwargs)
    return [
        FunctionTool.from_defaults(
            fn=_bound(tool, client),
            name=tool.name,
            description=tool.description,
            fn_schema=tool.args_schema,
        )
        for tool in TOOLS
    ]


__all__ = ["arche_tools"]
