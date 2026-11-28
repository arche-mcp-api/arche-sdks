# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed company models for EDGAR company endpoints."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class EdgarCompanyProfileSource(BaseModel):
    model_config = ConfigDict(extra="allow")

    provider: str
    dataset: str
    as_of: date
    fetched_at: datetime


class EdgarCompanyProfile(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    entity_name: str
    tickers: list[str] = Field(default_factory=list)
    exchanges: list[str] = Field(default_factory=list)
    sic: str | None = None
    sic_description: str | None = None
    state_of_incorporation: str | None = None
    fiscal_year_end: str | None = None
    last_updated_at: datetime
    source: EdgarCompanyProfileSource


class EdgarCompanyResolve(BaseModel):
    model_config = ConfigDict(extra="allow")

    ticker: str
    exchange: str | None = None
    as_of: date
    cik: str


class EdgarCompanyCompleteness(BaseModel):
    model_config = ConfigDict(extra="allow")

    cik: str
    latest_filing_accession: str | None = None
    latest_filed_at: datetime | None = None
    latest_period_end: date | None = None
    statement_types_available: list[str] = Field(default_factory=list)
    statements_count_by_statement_type: dict[str, int] = Field(default_factory=dict)
    last_updated_at: datetime | None = None
