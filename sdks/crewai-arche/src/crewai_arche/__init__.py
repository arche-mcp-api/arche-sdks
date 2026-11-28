# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Arche's SEC financial data tools for CrewAI agents."""

from __future__ import annotations

import json
from typing import Any

from arche_sdk import ArcheClient
from arche_sdk.tools import TOOLS, ArcheTool
from crewai.tools import BaseTool
from pydantic import PrivateAttr

__version__ = "0.1.1"


class ArcheCrewTool(BaseTool):  # type: ignore[misc]
    """One Arche tool as a CrewAI tool; the result is returned as JSON text."""

    _tool: ArcheTool = PrivateAttr()
    _client: ArcheClient = PrivateAttr()

    def _run(self, **kwargs: Any) -> str:
        return json.dumps(self._tool.call(self._client, **kwargs), default=str)


def arche_tools(client: ArcheClient | None = None, **client_kwargs: Any) -> list[ArcheCrewTool]:
    """Return the Arche tools as CrewAI tools.

    Args:
        client: A configured client; one is built from ``client_kwargs`` if omitted.
        **client_kwargs: ``ArcheClient`` arguments, for example ``api_key``.

    Returns:
        One tool each to resolve a company, list its statements, read them as of
        a date and verify a replay token.
    """
    client = client or ArcheClient(**client_kwargs)
    tools: list[ArcheCrewTool] = []
    for tool in TOOLS:
        crew_tool = ArcheCrewTool(
            name=tool.name, description=tool.description, args_schema=tool.args_schema
        )
        crew_tool._tool = tool
        crew_tool._client = client
        tools.append(crew_tool)
    return tools


__all__ = ["ArcheCrewTool", "arche_tools"]
