# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Base resource helpers."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar
from urllib.parse import quote

from pydantic import BaseModel

from arche_sdk.envelopes import PaginatedEnvelope, SuccessEnvelope
from arche_sdk.pagination import Page
from arche_sdk.request_options import RequestOptions
from arche_sdk.transport import HTTPTransport

TModel = TypeVar("TModel", bound=BaseModel)


def _is_cik(value: str) -> bool:
    text = value.strip()
    if text.upper().startswith("CIK"):
        text = text[3:].strip()
    return text.isdigit()


def company_path(company: str) -> str:
    """Return a CIK or ticker as one URL path segment."""
    return quote(company.strip(), safe="")


def company_param(company: str) -> dict[str, str]:
    """Return the query parameter naming one company by CIK or by ticker."""
    return {"cik": company} if _is_cik(company) else {"ticker": company}


def companies_param(companies: Sequence[str]) -> dict[str, list[str]]:
    """Return the query parameter naming several companies by CIK or by ticker.

    Raises:
        ValueError: When the list mixes CIKs and tickers, which one request
            cannot carry.
    """
    values = list(companies)
    kinds = {_is_cik(value) for value in values}
    if len(kinds) > 1:
        raise ValueError("companies must be all CIKs or all tickers, not a mix")
    return {"ciks": values} if kinds == {True} else {"tickers": values}


class BaseResource:
    """Shared behavior for resource clients."""

    def __init__(self, transport: HTTPTransport) -> None:
        self._transport = transport

    def _get_json(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        options: RequestOptions | None = None,
    ) -> Any:
        return self._transport.request("GET", path, params=params, options=options)

    def _parse_success(self, payload: Any, model: type[TModel]) -> SuccessEnvelope[TModel]:
        envelope = SuccessEnvelope[Any].model_validate(payload)
        return SuccessEnvelope[TModel](data=model.model_validate(envelope.data))

    def _parse_success_list(
        self, payload: Any, model: type[TModel]
    ) -> SuccessEnvelope[list[TModel]]:
        envelope = SuccessEnvelope[Any].model_validate(payload)
        items = [model.model_validate(item) for item in envelope.data]
        return SuccessEnvelope[list[TModel]](data=items)

    def _parse_paginated(self, payload: Any, model: type[TModel]) -> PaginatedEnvelope[TModel]:
        envelope = PaginatedEnvelope[Any].model_validate(payload)
        items = [model.model_validate(item) for item in envelope.items]
        return PaginatedEnvelope[TModel](
            page=envelope.page,
            page_size=envelope.page_size,
            total=envelope.total,
            items=items,
        )

    @staticmethod
    def _to_page(envelope: PaginatedEnvelope[TModel]) -> Page[TModel]:
        return Page(
            page=envelope.page,
            page_size=envelope.page_size,
            total=envelope.total,
            items=envelope.items,
        )
