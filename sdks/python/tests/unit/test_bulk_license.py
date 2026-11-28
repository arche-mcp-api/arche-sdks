# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from arche_sdk import BulkLicenseNotAcceptedError, PermissionDeniedError

_LICENSE = {
    "license_version": "bulk-data-v1",
    "license_sha256": "a" * 64,
    "text": "Bulk data license.",
    "accepted": False,
    "acceptance": None,
}


def test_accept_license_echoes_the_version_and_digest_it_read(make_sdk_client) -> None:
    posted: list[dict[str, str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path == "/v1/bulk/license":
            return httpx.Response(200, json={"data": _LICENSE})
        assert request.method == "POST"
        assert request.url.path == "/v1/bulk/license/acceptance"
        posted.append(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "data": {
                    "license_version": "bulk-data-v1",
                    "license_sha256": "a" * 64,
                    "accepted_at": "2026-10-11T09:00:00Z",
                    "accepted_by_name": "Jane Doe",
                    "accepted_by_email": "jane@example.com",
                }
            },
        )

    client = make_sdk_client(handle)

    record = client.bulk.accept_license(name="Jane Doe", email="jane@example.com")

    assert posted == [
        {
            "license_version": "bulk-data-v1",
            "license_sha256": "a" * 64,
            "accepted_by_name": "Jane Doe",
            "accepted_by_email": "jane@example.com",
        }
    ]
    assert record.accepted_by_name == "Jane Doe"
    assert record.license_version == "bulk-data-v1"


def test_license_reads_whether_the_organization_accepted(make_sdk_client) -> None:
    client = make_sdk_client(lambda request: httpx.Response(200, json={"data": _LICENSE}))

    current = client.bulk.license()

    assert current.accepted is False
    assert current.acceptance is None
    assert current.license_sha256 == "a" * 64


def test_sync_without_an_acceptance_names_the_helper(make_sdk_client, tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={
                "error": {
                    "code": "BULK_LICENSE_NOT_ACCEPTED",
                    "message": "This organization has not accepted bulk-data-v1.",
                    "details": {"license_version": "bulk-data-v1"},
                    "trace_id": "t-1",
                }
            },
        )

    client = make_sdk_client(handle)

    with pytest.raises(BulkLicenseNotAcceptedError) as caught:
        client.bulk.sync(tmp_path)

    assert isinstance(caught.value, PermissionDeniedError)
    assert caught.value.code == "BULK_LICENSE_NOT_ACCEPTED"
    assert "client.bulk.accept_license" in caught.value.message
    assert caught.value.details == {"license_version": "bulk-data-v1"}


def test_another_403_stays_a_plain_permission_error(make_sdk_client) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={"error": {"code": "TIER_REQUIRED", "message": "Upgrade.", "trace_id": "t"}},
        )

    client = make_sdk_client(handle)

    with pytest.raises(PermissionDeniedError) as caught:
        client.bulk.license()

    assert not isinstance(caught.value, BulkLicenseNotAcceptedError)
