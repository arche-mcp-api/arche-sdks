# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Point-in-time financials resource client."""

from __future__ import annotations

from datetime import date

from arche_sdk.envelopes import SuccessEnvelope
from arche_sdk.models.as_of import AsOfFinancials
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource, company_path


class AsOfClient(BaseResource):
    """Client for the as-of financials snapshot endpoint."""

    def financials(
        self,
        cik: str,
        as_of: date | str,
        *,
        detail: str | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> AsOfFinancials:
        return self.financials_raw(
            cik, as_of, detail=detail, include_usd=include_usd, options=options
        ).data

    def financials_raw(
        self,
        cik: str,
        as_of: date | str,
        *,
        detail: str | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[AsOfFinancials]:
        day = as_of.isoformat() if isinstance(as_of, date) else as_of
        params: dict[str, object] = {}
        if detail is not None:
            params["detail"] = detail
        if include_usd is not None:
            params["include_usd"] = include_usd
        payload = self._get_json(
            f"/v1/edgar/as-of/{day}/financials/{company_path(cik)}",
            params=params or None,
            options=options,
        )
        return self._parse_success(payload, AsOfFinancials)
