# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Narratives resource client."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

from arche_sdk.envelopes import PaginatedEnvelope
from arche_sdk.models.ai import Narrative
from arche_sdk.pagination import Page
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource


class NarrativesClient(BaseResource):
    """Client for AI narratives endpoints."""

    def list(
        self,
        company_id: str,
        *,
        as_of: date | str | None = None,
        narrative_type: str | None = None,
        statement_type: str | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Page[Narrative]:
        return self._to_page(
            self.list_raw(
                company_id,
                as_of=as_of,
                narrative_type=narrative_type,
                statement_type=statement_type,
                page=page,
                page_size=page_size,
                options=options,
            )
        )

    def list_raw(
        self,
        company_id: str,
        *,
        as_of: date | str | None = None,
        narrative_type: str | None = None,
        statement_type: str | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> PaginatedEnvelope[Narrative]:
        params: dict[str, object] = {"page": page, "page_size": page_size}
        if as_of is not None:
            params["as_of"] = as_of.isoformat() if isinstance(as_of, date) else as_of
        if narrative_type is not None:
            params["narrative_type"] = narrative_type
        if statement_type is not None:
            params["statement_type"] = statement_type

        payload = self._get_json(
            f"/v1/ai/companies/{company_id}/narratives", params=params, options=options
        )
        return self._parse_paginated(payload, Narrative)

    def iter_all(
        self,
        company_id: str,
        *,
        as_of: date | str | None = None,
        narrative_type: str | None = None,
        statement_type: str | None = None,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Iterator[Narrative]:
        page = 1
        while True:
            env = self.list_raw(
                company_id,
                as_of=as_of,
                narrative_type=narrative_type,
                statement_type=statement_type,
                page=page,
                page_size=page_size,
                options=options,
            )
            for item in env.items:
                yield item
            if page * page_size >= env.total:
                break
            page += 1
