# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Statements resource client."""

from __future__ import annotations

import builtins
from collections.abc import Iterator, Sequence
from datetime import date

from arche_sdk.envelopes import PaginatedEnvelope, SuccessEnvelope
from arche_sdk.models.edgar import (
    EdgarDerivedMetricsCatalog,
    EdgarDerivedMetricsTimeSeries,
    EdgarStatementVersion,
    RestatementDelta,
    RestatementLedger,
    RestatementMetricTimeline,
    StatementMetricAuditChain,
)
from arche_sdk.models.reconciliation import ReconciliationResult, ReconciliationSummaryBucket
from arche_sdk.models.statements import (
    EdgarFinancialsAsOf,
    EdgarFinancialsAsOfPage,
    StatementDQOverlay,
    StatementOverrideTrace,
)
from arche_sdk.pagination import Page
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource, companies_param, company_param, company_path


class StatementsClient(BaseResource):
    """Client for EDGAR statements and analytics endpoints."""

    def list(
        self,
        cik: str,
        *,
        statement_type: str | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_restated: bool | None = None,
        detail: bool | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Page[EdgarStatementVersion]:
        return self._to_page(
            self.list_raw(
                cik,
                statement_type=statement_type,
                from_date=from_date,
                to_date=to_date,
                include_restated=include_restated,
                detail=detail,
                page=page,
                page_size=page_size,
                options=options,
            )
        )

    def list_raw(
        self,
        cik: str,
        *,
        statement_type: str | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_restated: bool | None = None,
        detail: bool | None = None,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> PaginatedEnvelope[EdgarStatementVersion]:
        params: dict[str, object] = {"page": page, "page_size": page_size}
        if statement_type is not None:
            params["statement_type"] = statement_type
        if from_date is not None:
            params["from_date"] = (
                from_date.isoformat() if isinstance(from_date, date) else from_date
            )
        if to_date is not None:
            params["to_date"] = to_date.isoformat() if isinstance(to_date, date) else to_date
        if include_restated is not None:
            params["include_restated"] = include_restated
        if detail is not None:
            params["detail"] = detail

        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/statements", params=params, options=options
        )
        return self._parse_paginated(payload, EdgarStatementVersion)

    def iter_all(
        self,
        cik: str,
        *,
        statement_type: str | None = None,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        include_restated: bool | None = None,
        detail: bool | None = None,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Iterator[EdgarStatementVersion]:
        page = 1
        while True:
            env = self.list_raw(
                cik,
                statement_type=statement_type,
                from_date=from_date,
                to_date=to_date,
                include_restated=include_restated,
                detail=detail,
                page=page,
                page_size=page_size,
                options=options,
            )
            for item in env.items:
                yield item
            if page * page_size >= env.total:
                break
            page += 1

    def get_restatement_timeline(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        options: RequestOptions | None = None,
    ) -> RestatementMetricTimeline:
        return self.get_restatement_timeline_raw(
            cik,
            statement_type,
            fiscal_year,
            fiscal_period,
            options=options,
        ).data

    def get_restatement_timeline_raw(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[RestatementMetricTimeline]:
        params = {
            "statement_type": statement_type,
            "fiscal_year": fiscal_year,
            "fiscal_period": fiscal_period,
        }
        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/statements/restatement-timeline",
            params=params,
            options=options,
        )
        return self._parse_success(payload, RestatementMetricTimeline)

    def get_dq_overlay(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        accession_id: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> StatementDQOverlay:
        """Return one filing's statement with its data-quality overlay."""
        return self.get_dq_overlay_raw(
            cik,
            statement_type,
            fiscal_year,
            fiscal_period,
            accession_id,
            statement_date=statement_date,
            options=options,
        ).data

    def get_dq_overlay_raw(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        accession_id: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[StatementDQOverlay]:
        params: dict[str, object] = {
            "statement_type": statement_type,
            "fiscal_year": fiscal_year,
            "fiscal_period": fiscal_period,
            "accession_id": accession_id,
        }
        _add_statement_date(params, statement_date)
        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/statements/dq/overlay",
            params=params,
            options=options,
        )
        return self._parse_success(payload, StatementDQOverlay)

    def get_override_trace(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        accession_id: str,
        *,
        gaap_concept: str | None = None,
        canonical_metric_code: str | None = None,
        dimension_key: str | None = None,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> StatementOverrideTrace:
        return self.get_override_trace_raw(
            cik,
            statement_type,
            fiscal_year,
            fiscal_period,
            accession_id,
            gaap_concept=gaap_concept,
            canonical_metric_code=canonical_metric_code,
            dimension_key=dimension_key,
            statement_date=statement_date,
            options=options,
        ).data

    def get_override_trace_raw(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        accession_id: str,
        *,
        gaap_concept: str | None = None,
        canonical_metric_code: str | None = None,
        dimension_key: str | None = None,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[StatementOverrideTrace]:
        params: dict[str, object] = {
            "statement_type": statement_type,
            "fiscal_year": fiscal_year,
            "fiscal_period": fiscal_period,
            "accession_id": accession_id,
        }
        if gaap_concept is not None:
            params["gaap_concept"] = gaap_concept
        if canonical_metric_code is not None:
            params["canonical_metric_code"] = canonical_metric_code
        if dimension_key is not None:
            params["dimension_key"] = dimension_key
        _add_statement_date(params, statement_date)

        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/statements/overrides/trace",
            params=params,
            options=options,
        )
        return self._parse_success(payload, StatementOverrideTrace)

    def get_restatement_delta(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        from_accession: str | None = None,
        to_accession: str | None = None,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> RestatementDelta:
        """Compare the statement two filings report for one period."""
        return self.get_restatement_delta_raw(
            cik,
            statement_type,
            fiscal_year,
            fiscal_period,
            from_accession=from_accession,
            to_accession=to_accession,
            statement_date=statement_date,
            options=options,
        ).data

    def get_restatement_delta_raw(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        from_accession: str | None = None,
        to_accession: str | None = None,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[RestatementDelta]:
        params: dict[str, object] = {
            **company_param(cik),
            "statement_type": statement_type,
            "fiscal_year": fiscal_year,
            "fiscal_period": fiscal_period,
        }
        selectors = {
            "from_accession": from_accession,
            "to_accession": to_accession,
        }
        params.update({key: value for key, value in selectors.items() if value is not None})
        _add_statement_date(params, statement_date)
        payload = self._get_json(
            "/v1/edgar/statements/restatements/delta", params=params, options=options
        )
        return self._parse_success(payload, RestatementDelta)

    def get_restatement_ledger(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> RestatementLedger:
        """Return the hops between the filings that report one statement."""
        return self.get_restatement_ledger_raw(
            cik,
            statement_type,
            fiscal_year,
            fiscal_period,
            statement_date=statement_date,
            options=options,
        ).data

    def get_restatement_ledger_raw(
        self,
        cik: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[RestatementLedger]:
        params: dict[str, object] = {
            **company_param(cik),
            "statement_type": statement_type,
            "fiscal_year": fiscal_year,
            "fiscal_period": fiscal_period,
        }
        _add_statement_date(params, statement_date)
        payload = self._get_json(
            "/v1/edgar/statements/restatements/ledger", params=params, options=options
        )
        return self._parse_success(payload, RestatementLedger)

    def get_metric_audit_chain(
        self,
        cik: str,
        accession_id: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        metric_name: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> StatementMetricAuditChain:
        """Return the audit chain of one metric of one filing's statement."""
        return self.get_metric_audit_chain_raw(
            cik,
            accession_id,
            statement_type,
            fiscal_year,
            fiscal_period,
            metric_name,
            statement_date=statement_date,
            options=options,
        ).data

    def get_metric_audit_chain_raw(
        self,
        cik: str,
        accession_id: str,
        statement_type: str,
        fiscal_year: int,
        fiscal_period: str,
        metric_name: str,
        *,
        statement_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[StatementMetricAuditChain]:
        params: dict[str, object] = {}
        _add_statement_date(params, statement_date)
        payload = self._get_json(
            f"/v1/edgar/companies/{company_path(cik)}/filings/{accession_id}"
            f"/statements/{statement_type}/{fiscal_year}/{fiscal_period}"
            f"/metrics/{metric_name}/audit-chain",
            params=params or None,
            options=options,
        )
        return self._parse_success(payload, StatementMetricAuditChain)

    def get_as_of_financials(
        self,
        date: str,
        cik: str,
        *,
        detail: bool | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarFinancialsAsOf:
        return self.get_as_of_financials_raw(
            date, cik, detail=detail, include_usd=include_usd, options=options
        ).data

    def get_as_of_financials_raw(
        self,
        date: str,
        cik: str,
        *,
        detail: bool | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarFinancialsAsOf]:
        """Fetch a company's financials as known at a date.

        Args:
            date: As-of date (YYYY-MM-DD) or timestamp with an offset.
            cik: Company CIK or ticker.
            detail: When true, each statement also carries its facts, provenance
                and quality, and the snapshot its ``_meta``.
            include_usd: When true, each statement also carries ``usd``: its
                values in US dollars at Federal Reserve Board H.10 rates.
            options: Per-request options.
        """
        params: dict[str, object] = {}
        if detail is not None:
            params["detail"] = detail
        if include_usd is not None:
            params["include_usd"] = include_usd
        payload = self._get_json(
            f"/v1/edgar/as-of/{date}/financials/{company_path(cik)}",
            params=params or None,
            options=options,
        )
        return self._parse_success(payload, EdgarFinancialsAsOf)

    def get_as_of_financials_page(
        self,
        date: str,
        cik: str,
        *,
        limit: int,
        offset: int | None = None,
        statement_type: str | None = None,
        fiscal_year_from: int | None = None,
        fiscal_year_to: int | None = None,
        fiscal_period: str | None = None,
        latest_only: bool | None = None,
        audit_mode: bool | None = None,
        detail: bool | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarFinancialsAsOfPage:
        return self.get_as_of_financials_page_raw(
            date,
            cik,
            limit=limit,
            offset=offset,
            statement_type=statement_type,
            fiscal_year_from=fiscal_year_from,
            fiscal_year_to=fiscal_year_to,
            fiscal_period=fiscal_period,
            latest_only=latest_only,
            audit_mode=audit_mode,
            detail=detail,
            include_usd=include_usd,
            options=options,
        ).data

    def get_as_of_financials_page_raw(
        self,
        date: str,
        cik: str,
        *,
        limit: int,
        offset: int | None = None,
        statement_type: str | None = None,
        fiscal_year_from: int | None = None,
        fiscal_year_to: int | None = None,
        fiscal_period: str | None = None,
        latest_only: bool | None = None,
        audit_mode: bool | None = None,
        detail: bool | None = None,
        include_usd: bool | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarFinancialsAsOfPage]:
        """Fetch only the as-of statements a caller asks for.

        Args:
            date: As-of date (YYYY-MM-DD) or timestamp with an offset.
            cik: Company CIK or ticker.
            limit: Statements per page (1-50).
            offset: Statements of the filtered selection to skip.
            statement_type: Only statements of this type, such as ``INCOME_STATEMENT``.
            fiscal_year_from: Only statements with fiscal_year at or after this year.
            fiscal_year_to: Only statements with fiscal_year at or before this year.
            fiscal_period: Only statements for this fiscal period (``FY``, ``Q1``-``Q4``).
            latest_only: When true, only the most recent statement of each type.
            audit_mode: When true, a restated period also returns the statement
                as first reported.
            detail: When true, each statement also carries its facts, provenance
                and quality.
            include_usd: When true, each statement also carries ``usd``: its
                values in US dollars at Federal Reserve Board H.10 rates.
            options: Per-request options.
        """
        params: dict[str, object] = {"limit": limit}
        optional: dict[str, object | None] = {
            "offset": offset,
            "statement_type": statement_type,
            "fiscal_year_from": fiscal_year_from,
            "fiscal_year_to": fiscal_year_to,
            "fiscal_period": fiscal_period,
            "latest_only": latest_only,
            "audit_mode": audit_mode,
            "detail": detail,
            "include_usd": include_usd,
        }
        params.update({key: value for key, value in optional.items() if value is not None})
        payload = self._get_json(
            f"/v1/edgar/as-of/{date}/financials/{company_path(cik)}/page",
            params=params,
            options=options,
        )
        return self._parse_success(payload, EdgarFinancialsAsOfPage)

    def get_derived_metrics_catalog(
        self,
        *,
        options: RequestOptions | None = None,
    ) -> EdgarDerivedMetricsCatalog:
        return self.get_derived_metrics_catalog_raw(options=options).data

    def get_derived_metrics_catalog_raw(
        self,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarDerivedMetricsCatalog]:
        payload = self._get_json("/v1/edgar/derived-metrics/catalog", options=options)
        return self._parse_success(payload, EdgarDerivedMetricsCatalog)

    def get_derived_metrics_time_series(
        self,
        ciks: Sequence[str],
        statement_type: str,
        metrics: Sequence[str],
        frequency: str,
        *,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> EdgarDerivedMetricsTimeSeries:
        return self.get_derived_metrics_time_series_raw(
            ciks,
            statement_type,
            metrics,
            frequency,
            from_date=from_date,
            to_date=to_date,
            options=options,
        ).data

    def get_derived_metrics_time_series_raw(
        self,
        ciks: Sequence[str],
        statement_type: str,
        metrics: Sequence[str],
        frequency: str,
        *,
        from_date: date | str | None = None,
        to_date: date | str | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[EdgarDerivedMetricsTimeSeries]:
        if not ciks:
            raise ValueError("ciks must be non-empty")
        if not metrics:
            raise ValueError("metrics must be non-empty")

        params: dict[str, object] = {
            **companies_param(ciks),
            "statement_type": statement_type,
            "metrics": metrics,
            "frequency": frequency,
        }
        if from_date is not None:
            params["from_date"] = (
                from_date.isoformat() if isinstance(from_date, date) else from_date
            )
        if to_date is not None:
            params["to_date"] = to_date.isoformat() if isinstance(to_date, date) else to_date

        payload = self._get_json(
            "/v1/edgar/derived-metrics/time-series", params=params, options=options
        )
        return self._parse_success(payload, EdgarDerivedMetricsTimeSeries)

    def get_reconciliation_summary(
        self,
        cik: str,
        statement_type: str,
        *,
        fiscal_year_from: int | None = None,
        fiscal_year_to: int | None = None,
        rule_category: str | None = None,
        limit: int | None = None,
        options: RequestOptions | None = None,
    ) -> builtins.list[ReconciliationSummaryBucket]:
        return self.get_reconciliation_summary_raw(
            cik,
            statement_type,
            fiscal_year_from=fiscal_year_from,
            fiscal_year_to=fiscal_year_to,
            rule_category=rule_category,
            limit=limit,
            options=options,
        ).data

    def get_reconciliation_summary_raw(
        self,
        cik: str,
        statement_type: str,
        *,
        fiscal_year_from: int | None = None,
        fiscal_year_to: int | None = None,
        rule_category: str | None = None,
        limit: int | None = None,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[builtins.list[ReconciliationSummaryBucket]]:
        params: dict[str, object] = {**company_param(cik), "statement_type": statement_type}
        if fiscal_year_from is not None:
            params["fiscal_year_from"] = fiscal_year_from
        if fiscal_year_to is not None:
            params["fiscal_year_to"] = fiscal_year_to
        if rule_category is not None:
            params["rule_category"] = rule_category
        if limit is not None:
            params["limit"] = limit
        if (fiscal_year_from is None) != (fiscal_year_to is None):
            raise ValueError("fiscal_year_from and fiscal_year_to must be provided together")

        payload = self._get_json("/v1/edgar/reconciliation/summary", params=params, options=options)
        return self._parse_success_list(payload, ReconciliationSummaryBucket)

    def get_reconciliation_ledger(
        self,
        cik: str,
        statement_type: str,
        *,
        fiscal_year: int | None = None,
        fiscal_period: str | None = None,
        accession_id: str | None = None,
        statement_date: date | str | None = None,
        rule_category: str | None = None,
        statuses: Sequence[str] | None = None,
        page: int = 1,
        page_size: int = 50,
        limit: int | None = None,
        options: RequestOptions | None = None,
    ) -> Page[ReconciliationResult]:
        return self._to_page(
            self.get_reconciliation_ledger_raw(
                cik,
                statement_type,
                fiscal_year=fiscal_year,
                fiscal_period=fiscal_period,
                accession_id=accession_id,
                statement_date=statement_date,
                rule_category=rule_category,
                statuses=statuses,
                page=page,
                page_size=page_size,
                limit=limit,
                options=options,
            )
        )

    def get_reconciliation_ledger_raw(
        self,
        cik: str,
        statement_type: str,
        *,
        fiscal_year: int | None = None,
        fiscal_period: str | None = None,
        accession_id: str | None = None,
        statement_date: date | str | None = None,
        rule_category: str | None = None,
        statuses: Sequence[str] | None = None,
        page: int = 1,
        page_size: int = 50,
        limit: int | None = None,
        options: RequestOptions | None = None,
    ) -> PaginatedEnvelope[ReconciliationResult]:
        params: dict[str, object] = {
            **company_param(cik),
            "statement_type": statement_type,
            "page": page,
            "page_size": page_size,
        }
        if fiscal_year is not None:
            params["fiscal_year"] = fiscal_year
        if fiscal_period is not None:
            params["fiscal_period"] = fiscal_period
        if accession_id is not None:
            params["accession_id"] = accession_id
        _add_statement_date(params, statement_date)
        if rule_category is not None:
            params["rule_category"] = rule_category
        if statuses:
            params["statuses"] = statuses
        if limit is not None:
            params["limit"] = limit

        payload = self._get_json("/v1/edgar/reconciliation/ledger", params=params, options=options)
        return self._parse_paginated(payload, ReconciliationResult)

    def iter_reconciliation_ledger(
        self,
        cik: str,
        statement_type: str,
        *,
        fiscal_year: int | None = None,
        fiscal_period: str | None = None,
        accession_id: str | None = None,
        statement_date: date | str | None = None,
        rule_category: str | None = None,
        statuses: Sequence[str] | None = None,
        page_size: int = 50,
        limit: int | None = None,
        options: RequestOptions | None = None,
    ) -> Iterator[ReconciliationResult]:
        page = 1
        while True:
            env = self.get_reconciliation_ledger_raw(
                cik,
                statement_type,
                fiscal_year=fiscal_year,
                fiscal_period=fiscal_period,
                accession_id=accession_id,
                statement_date=statement_date,
                rule_category=rule_category,
                statuses=statuses,
                page=page,
                page_size=page_size,
                limit=limit,
                options=options,
            )
            for item in env.items:
                yield item
            if page * page_size >= env.total:
                break
            page += 1


def _add_statement_date(params: dict[str, object], statement_date: date | str | None) -> None:
    """Add ``statement_date`` to a request's query parameters when it is given."""
    if statement_date is not None:
        params["statement_date"] = (
            statement_date.isoformat() if isinstance(statement_date, date) else statement_date
        )
