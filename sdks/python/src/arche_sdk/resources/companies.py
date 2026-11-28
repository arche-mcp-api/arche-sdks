# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Companies resource client."""

from __future__ import annotations

from datetime import date

from arche_sdk.envelopes import SuccessEnvelope
from arche_sdk.models.companies import (
    EdgarCompanyCompleteness,
    EdgarCompanyProfile,
    EdgarCompanyResolve,
)
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource, company_path


class CompaniesClient(BaseResource):
    """Client for EDGAR company profile and lookup endpoints."""

    def get(self, cik: str, *, options: RequestOptions | None = None) -> EdgarCompanyProfile:
        return self.get_raw(cik, options=options).data

    def get_raw(
        self,
        cik: str,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarCompanyProfile]:
        payload = self._get_json(f"/v1/edgar/companies/{company_path(cik)}", options=options)
        return self._parse_success(payload, EdgarCompanyProfile)

    def resolve(
        self,
        ticker: str,
        *,
        as_of: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarCompanyResolve:
        return self.resolve_raw(
            ticker=ticker,
            as_of=as_of,
            options=options,
        ).data

    def resolve_raw(
        self,
        ticker: str,
        *,
        as_of: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarCompanyResolve]:
        if not ticker.strip():
            raise ValueError("ticker must be non-empty")

        params: dict[str, object] = {"ticker": ticker}
        if as_of is not None:
            params["as_of"] = as_of.isoformat() if isinstance(as_of, date) else as_of

        payload = self._get_json("/v1/edgar/companies:resolve", params=params, options=options)
        return self._parse_success(payload, EdgarCompanyResolve)

    def get_completeness(
        self,
        cik: str,
        *,
        options: RequestOptions | None = None,
    ) -> EdgarCompanyCompleteness:
        return self.get_completeness_raw(cik, options=options).data

    def get_completeness_raw(
        self,
        cik: str,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarCompanyCompleteness]:
        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/completeness", options=options
        )
        return self._parse_success(payload, EdgarCompanyCompleteness)
