# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Agent tools over Arche, defined once for every framework."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field

from arche_sdk.client import ArcheClient

StatementType = Literal["INCOME_STATEMENT", "BALANCE_SHEET", "CASH_FLOW_STATEMENT"]


class ResolveCompanyArgs(BaseModel):
    """Arguments of ``arche_resolve_company``."""

    ticker: str = Field(description="Ticker symbol, for example AAPL.")
    as_of: str | None = Field(
        default=None,
        description="Resolve the ticker as it stood on this date (YYYY-MM-DD).",
    )


class StatementsArgs(BaseModel):
    """Arguments of ``arche_statements``."""

    company: str = Field(description="CIK or ticker symbol.")
    statement_type: StatementType = Field(description="The statement type to list.")
    from_date: str | None = Field(
        default=None, description="Earliest statement date (YYYY-MM-DD)."
    )
    to_date: str | None = Field(default=None, description="Latest statement date (YYYY-MM-DD).")
    page_size: int = Field(default=20, ge=1, le=100, description="Statements to return.")


class AsOfFinancialsArgs(BaseModel):
    """Arguments of ``arche_as_of_financials``."""

    cik: str = Field(description="CIK or ticker symbol.")
    as_of_date: str = Field(
        description="Return the statements as they were known on this date (YYYY-MM-DD)."
    )


class VerifyReplayArgs(BaseModel):
    """Arguments of ``arche_verify_replay``."""

    replay_token: str = Field(description="The replay token an earlier Arche response carried.")


@dataclass(frozen=True)
class ArcheTool:
    """One tool: what an agent sees and what it runs.

    Attributes:
        name: The tool's name.
        description: What the tool does, for the agent.
        args_schema: The arguments' Pydantic model.
        run: Calls the API with a client and validated arguments.
    """

    name: str
    description: str
    args_schema: type[BaseModel]
    run: Callable[[ArcheClient, Any], Any]

    def call(self, client: ArcheClient, **kwargs: Any) -> Any:
        """Validate ``kwargs`` against the schema and run the tool."""
        return self.run(client, self.args_schema(**kwargs))


def _dump(value: Any) -> Any:
    return value.model_dump(mode="json") if isinstance(value, BaseModel) else value


def _resolve(client: ArcheClient, args: ResolveCompanyArgs) -> Any:
    return _dump(client.companies.resolve(args.ticker, as_of=args.as_of))


def _statements(client: ArcheClient, args: StatementsArgs) -> Any:
    page = client.statements.list(
        args.company,
        statement_type=args.statement_type,
        from_date=args.from_date,
        to_date=args.to_date,
        page_size=args.page_size,
    )
    return {"total": page.total, "items": [_dump(item) for item in page.items]}


def _as_of(client: ArcheClient, args: AsOfFinancialsArgs) -> Any:
    return _dump(client.as_of.financials(args.cik, args.as_of_date))


def _verify(client: ArcheClient, args: VerifyReplayArgs) -> Any:
    return _dump(client.query.verify(args.replay_token))


TOOLS: tuple[ArcheTool, ...] = (
    ArcheTool(
        name="arche_resolve_company",
        description=(
            "Resolve a ticker symbol to the SEC registrant (CIK and name) it named, "
            "now or on a past date."
        ),
        args_schema=ResolveCompanyArgs,
        run=_resolve,
    ),
    ArcheTool(
        name="arche_statements",
        description=(
            "List a company's normalized income statements, balance sheets or cash "
            "flows from its SEC filings, one statement type at a time, newest first, "
            "with each figure's filing."
        ),
        args_schema=StatementsArgs,
        run=_statements,
    ),
    ArcheTool(
        name="arche_as_of_financials",
        description=(
            "Return a company's statements exactly as they were known on a past date, "
            "with no later restatement, and a hash and URL to verify the snapshot."
        ),
        args_schema=AsOfFinancialsArgs,
        run=_as_of,
    ),
    ArcheTool(
        name="arche_verify_replay",
        description=(
            "Check that an earlier Arche answer, named by its replay token, is "
            "reproduced from the same SEC data today."
        ),
        args_schema=VerifyReplayArgs,
        run=_verify,
    ),
)

__all__ = [
    "TOOLS",
    "ArcheTool",
    "AsOfFinancialsArgs",
    "ResolveCompanyArgs",
    "StatementsArgs",
    "VerifyReplayArgs",
]
