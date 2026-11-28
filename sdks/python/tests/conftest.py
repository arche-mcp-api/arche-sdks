# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

import httpx
import pytest
from arche_sdk import ArcheClient


@pytest.fixture
def base_url() -> str:
    return "https://api.arche.fi"


@pytest.fixture
def sample_request_id() -> str:
    return "req-123"


@pytest.fixture
def sample_trace_id() -> str:
    return "trace-123"


@pytest.fixture
def make_sdk_client(base_url: str) -> Callable[..., ArcheClient]:
    def _make(
        handler: Callable[[httpx.Request], httpx.Response],
        *,
        api_key: str | None = "test-key",
        bearer_token: str | None = None,
        user_agent: str | None = None,
    ) -> ArcheClient:
        http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url=base_url)
        return ArcheClient(
            api_key=api_key,
            bearer_token=bearer_token,
            base_url=base_url,
            user_agent=user_agent,
            http_client=http_client,
        )

    return _make


@pytest.fixture
def success_company_profile_payload() -> dict[str, Any]:
    return {
        "data": {
            "cik": "0000320193",
            "entity_name": "APPLE INC",
            "tickers": ["AAPL"],
            "exchanges": ["XNAS"],
            "last_updated_at": "2026-03-01T00:00:00Z",
            "source": {
                "provider": "sec",
                "dataset": "submissions",
                "as_of": "2026-03-01",
                "fetched_at": "2026-03-01T00:00:00Z",
            },
        }
    }


@pytest.fixture
def paginated_filings_payload() -> dict[str, Any]:
    return {
        "page": 1,
        "page_size": 2,
        "total": 3,
        "items": [
            {
                "accession_id": "0000320193-24-000001",
                "cik": "0000320193",
                "filing_type": "FORM_10_K",
                "filing_date": "2024-01-01",
                "is_amendment": False,
            },
            {
                "accession_id": "0000320193-24-000002",
                "cik": "0000320193",
                "filing_type": "FORM_10_Q",
                "filing_date": "2024-03-31",
                "is_amendment": False,
            },
        ],
    }


@pytest.fixture
def error_payload_factory(sample_trace_id: str) -> Callable[[int, str], dict[str, Any]]:
    def _make(status: int, code: str) -> dict[str, Any]:
        return {
            "error": {
                "code": code,
                "http_status": status,
                "message": "failure",
                "details": {"reason": "bad-input"},
                "trace_id": sample_trace_id,
            }
        }

    return _make


@pytest.fixture
def statement_version_item() -> dict[str, Any]:
    return {
        "accession_id": "0000320193-24-000001",
        "cik": "0000320193",
        "company_name": "APPLE INC",
        "statement_type": "INCOME_STATEMENT",
        "accounting_standard": "US_GAAP",
        "statement_date": "2024-09-28",
        "fiscal_year": 2024,
        "fiscal_period": "FY",
        "currency": "USD",
        "is_restated": False,
        "filing_type": "FORM_10_K",
        "filing_date": "2024-11-01",
    }


@pytest.fixture
def narrative_item() -> dict[str, Any]:
    return {
        "company_id": "11111111-1111-1111-1111-111111111111",
        "cik": "0000320193",
        "as_of_timestamp": "2024-12-31T00:00:00Z",
        "narrative_type": "CHANGE_SUMMARY",
        "window_label": "ttm",
        "input_hash": "h",
        "narrative_text": "Revenue improved.",
        "citations": [{"metric_code": "REVENUE", "period": "FY2024", "value": "1.00"}],
        "created_at": "2024-12-31T00:00:00Z",
    }


@pytest.fixture
def derived_metrics_time_series_payload() -> dict[str, Any]:
    return {
        "data": {
            "ciks": ["0000320193"],
            "statement_type": "INCOME_STATEMENT",
            "frequency": "annual",
            "from_date": date(2020, 1, 1).isoformat(),
            "to_date": date(2024, 12, 31).isoformat(),
            "points": [],
            "view": None,
        }
    }
