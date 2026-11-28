# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""As-of financials can carry each fact's value in US dollars."""

from __future__ import annotations

import httpx

from arche_sdk.models import StatementUsd, UsdValue


def test_include_usd_is_sent_and_the_usd_value_parses(make_sdk_client) -> None:
    captured: dict[str, dict[str, str]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        fact = {
            "metric": "REVENUE",
            "unit": "EUR",
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "value": "82151000000",
            "usd": {
                "value": "92881695061.60",
                "usd_per_unit": "1.1306216",
                "rate_basis": "PERIOD_AVERAGE",
                "rate_start": "2025-01-02",
                "rate_end": "2025-12-31",
                "source": "Federal Reserve Board H.10",
            },
        }
        statement = {
            "accession_id": "0001554855-26-000390",
            "cik": "0001002242",
            "statement_type": "INCOME_STATEMENT",
            "accounting_standard": "IFRS",
            "statement_date": "2025-12-31",
            "fiscal_year": 2025,
            "fiscal_period": "FY",
            "currency": "EUR",
            "is_restated": False,
            "filing_type": "20-F",
            "filing_date": "2026-03-20",
            "values": {"REVENUE": "82151000000"},
            "units": {"REVENUE": "EUR"},
            "usd": {
                "values": {"REVENUE": "92881695061.60"},
                "usd_per_unit": "1.1306216",
                "rate_basis": "PERIOD_AVERAGE",
                "rate_start": "2025-01-02",
                "rate_end": "2025-12-31",
                "source": "Federal Reserve Board H.10",
            },
            "content": {
                "statement_type": "INCOME_STATEMENT",
                "accounting_standard": "IFRS",
                "facts": [fact],
            },
        }
        return httpx.Response(
            status_code=200,
            json={
                "data": {
                    "cik": "0001002242",
                    "as_of_date": "2026-10-11",
                    "as_of_timestamp": "2026-10-11T23:59:59Z",
                    "snapshot_hash": "0" * 64,
                    "statements": [statement],
                }
            },
        )

    client = make_sdk_client(handler)
    result = client.statements.get_as_of_financials(
        "2026-10-11", "E", detail=True, include_usd=True
    )

    assert captured["params"] == {"detail": "true", "include_usd": "true"}
    statement = result.statements[0]
    assert isinstance(statement.usd, StatementUsd)
    assert statement.values["REVENUE"] == "82151000000"
    assert statement.usd.values["REVENUE"] == "92881695061.60"
    fact = result.statements[0].content.facts[0]
    assert fact.value == "82151000000"
    assert isinstance(fact.usd, UsdValue)
    assert fact.usd.value == "92881695061.60"
