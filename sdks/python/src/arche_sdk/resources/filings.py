# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Filings resource client."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from datetime import date

from arche_sdk.envelopes import PaginatedEnvelope, SuccessEnvelope
from arche_sdk.models.edgar import EdgarFiling, EdgarStatementList
from arche_sdk.pagination import Page
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource, company_path


class FilingsClient(BaseResource):
    """Client for EDGAR filings endpoints."""

    def list(
        self,
        cik: str,
        *,
        filing_types: Sequence[str] | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_amendments: bool | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Page[EdgarFiling]:
        return self._to_page(
            self.list_raw(
                cik,
                filing_types=filing_types,
                from_date=from_date,
                to_date=to_date,
                include_amendments=include_amendments,
                page=page,
                page_size=page_size,
                options=options,
            )
        )

    def list_raw(
        self,
        cik: str,
        *,
        filing_types: Sequence[str] | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_amendments: bool | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> PaginatedEnvelope[EdgarFiling]:
        if page < 1 or page_size < 1:
            raise ValueError("page and page_size must be >= 1")

        params: dict[str, object] = {"page": page, "page_size": page_size}
        if filing_types:
            params["filing_types"] = filing_types
        if from_date is not None:
            params["from_date"] = (
                from_date.isoformat() if isinstance(from_date, date) else from_date
            )
        if to_date is not None:
            params["to_date"] = to_date.isoformat() if isinstance(to_date, date) else to_date
        if include_amendments is not None:
            params["include_amendments"] = include_amendments

        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/filings", params=params, options=options
        )
        return self._parse_paginated(payload, EdgarFiling)

    def iter_all(
        self,
        cik: str,
        *,
        filing_types: Sequence[str] | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_amendments: bool | None = None,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Iterator[EdgarFiling]:
        page = 1
        while True:
            envelope = self.list_raw(
                cik,
                filing_types=filing_types,
                from_date=from_date,
                to_date=to_date,
                include_amendments=include_amendments,
                page=page,
                page_size=page_size,
                options=options,
            )
            for item in envelope.items:
                yield item
            if page * page_size >= envelope.total:
                break
            page += 1

    def get(
        self,
        cik: str,
        accession_id: str,
        *,
        include_statements: bool | None = None,
        include_long_form: bool | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarFiling:
        return self.get_raw(
            cik,
            accession_id,
            include_statements=include_statements,
            include_long_form=include_long_form,
            options=options,
        ).data

    def get_raw(
        self,
        cik: str,
        accession_id: str,
        *,
        include_statements: bool | None = None,
        include_long_form: bool | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarFiling]:
        params: dict[str, object] = {}
        if include_statements is not None:
            params["include_statements"] = include_statements
        if include_long_form is not None:
            params["include_long_form"] = include_long_form
        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/filings/{accession_id}",
            params=params or None,
            options=options,
        )
        return self._parse_success(payload, EdgarFiling)

    def list_statements(
        self,
        cik: str,
        accession_id: str,
        *,
        statement_type: str | None = None,
        include_restated: bool | None = None,
        detail: bool | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarStatementList:
        return self.list_statements_raw(
            cik,
            accession_id,
            statement_type=statement_type,
            include_restated=include_restated,
            detail=detail,
            options=options,
        ).data

    def list_statements_raw(
        self,
        cik: str,
        accession_id: str,
        *,
        statement_type: str | None = None,
        include_restated: bool | None = None,
        detail: bool | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarStatementList]:
        params: dict[str, object] = {}
        if statement_type is not None:
            params["statement_type"] = statement_type
        if include_restated is not None:
            params["include_restated"] = include_restated
        if detail is not None:
            params["detail"] = detail

        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/filings/{accession_id}/statements",
            params=params or None,
            options=options,
        )
        return self._parse_success(payload, EdgarStatementList)
