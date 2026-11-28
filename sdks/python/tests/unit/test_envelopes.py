# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import httpx
import pytest
from pydantic import ValidationError as PydanticValidationError


def test_success_envelope_parsed_for_unwrapped_and_raw(
    make_sdk_client, success_company_profile_payload
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=success_company_profile_payload)

    client = make_sdk_client(handler)
    unwrapped = client.companies.get("0000320193")
    raw = client.companies.get_raw("0000320193")

    assert unwrapped.cik == "0000320193"
    assert raw.data.entity_name == "APPLE INC"


def test_malformed_success_envelope_raises_validation_error(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json={"not_data": {"cik": "0000320193"}})

    client = make_sdk_client(handler)
    with pytest.raises(PydanticValidationError):
        client.companies.get("0000320193")


def test_paginated_envelope_parsed(make_sdk_client, paginated_filings_payload) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json=paginated_filings_payload)

    client = make_sdk_client(handler)
    page = client.filings.list("0000320193")
    raw = client.filings.list_raw("0000320193")

    assert page.page == 1
    assert page.page_size == 2
    assert page.total == 3
    assert len(page.items) == 2
    assert raw.items[0].accession_id == "0000320193-24-000001"


def test_malformed_paginated_envelope_raises_validation_error(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json={"page": 1, "items": []})

    client = make_sdk_client(handler)
    with pytest.raises(PydanticValidationError):
        client.filings.list("0000320193")
