# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from arche_sdk import RequestOptions
from arche_sdk.errors import APIError, ConnectionError, TimeoutError, TransportError
from arche_sdk.resources.bulk import (
    INDEX_FILENAME,
    BulkClient,
    _digest_of,
    _entry_from_json,
    _IndexEntry,
    _safe_target,
)


def _snapshot(page: int, page_size: int, total: int, ids: list[str]) -> dict[str, Any]:
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "items": [
            {
                "snapshot_id": snapshot_id,
                "build_kind": "incremental",
                "format_version": 1,
                "published_at": "2026-09-22T21:05:00Z",
                "rows": 0,
                "bytes": 0,
                "datasets": [],
            }
            for snapshot_id in ids
        ],
    }


def test_iter_snapshots_walks_every_page(make_sdk_client) -> None:
    pages = {
        1: _snapshot(1, 2, 3, ["s3", "s2"]),
        2: _snapshot(2, 2, 3, ["s1"]),
    }

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=pages[int(request.url.params["page"])])

    client = make_sdk_client(handle)

    assert [item.snapshot_id for item in client.bulk.iter_snapshots(page_size=2)] == [
        "s3",
        "s2",
        "s1",
    ]


@pytest.mark.parametrize(("page", "page_size"), [(0, 50), (1, 0), (-1, -1)])
def test_a_listing_refuses_a_page_outside_the_contract(
    make_sdk_client, page: int, page_size: int
) -> None:
    client = make_sdk_client(lambda request: httpx.Response(200, json=_snapshot(1, 1, 0, [])))

    with pytest.raises(ValueError, match="page and page_size"):
        client.bulk.snapshots(page=page, page_size=page_size)


def test_a_timeout_mid_download_leaves_no_partial_file(make_sdk_client, tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client = make_sdk_client(handle)

    with pytest.raises(TimeoutError):
        client._transport.download_to_file("https://objects.invalid/a.parquet", tmp_path / "a")

    assert list(tmp_path.iterdir()) == []


def test_a_refused_connection_leaves_no_partial_file(make_sdk_client, tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    client = make_sdk_client(handle)

    with pytest.raises(ConnectionError):
        client._transport.download_to_file("https://objects.invalid/a.parquet", tmp_path / "a")

    assert list(tmp_path.iterdir()) == []


def test_a_transport_failure_leaves_no_partial_file(make_sdk_client, tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ProtocolError("broken", request=request)

    client = make_sdk_client(handle)

    with pytest.raises(TransportError):
        client._transport.download_to_file("https://objects.invalid/a.parquet", tmp_path / "a")

    assert list(tmp_path.iterdir()) == []


def test_an_expired_url_surfaces_the_storage_error(make_sdk_client, tmp_path: Path) -> None:
    """A presigned URL outlives its expiry only as a 403 from object storage."""

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="<Error><Code>AccessDenied</Code></Error>")

    client = make_sdk_client(handle)

    with pytest.raises(APIError) as caught:
        client._transport.download_to_file("https://objects.invalid/a.parquet", tmp_path / "a")

    assert caught.value.status_code == 403
    assert list(tmp_path.iterdir()) == []


def test_a_download_creates_the_directories_it_needs(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(lambda request: httpx.Response(200, content=b"rows"))
    target = tmp_path / "financials" / "fiscal_year_2025" / "part-0000.parquet"

    size, digest = client._transport.download_to_file("https://objects.invalid/x", target)

    assert size == 4
    assert digest == _digest_of(target)
    assert target.read_bytes() == b"rows"


def test_per_request_overrides_reach_the_download(make_sdk_client, tmp_path: Path) -> None:
    seen: list[httpx.Headers] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers)
        return httpx.Response(200, content=b"rows")

    client = make_sdk_client(handle)

    client._transport.download_to_file(
        "https://objects.invalid/x",
        tmp_path / "a",
        options=RequestOptions(headers={"X-Trace": "t-1"}, timeout_seconds=120.0),
    )

    (headers,) = seen
    assert headers["x-trace"] == "t-1"


def test_the_index_rejects_anything_it_cannot_trust(tmp_path: Path) -> None:
    assert _entry_from_json(None) is None
    assert _entry_from_json({"size": 1, "mtime_ns": 2}) is None
    assert _entry_from_json({"size": "1", "mtime_ns": 2, "sha256": "a"}) is None
    assert _entry_from_json({"size": 1, "mtime_ns": 2, "sha256": 3}) is None
    assert _entry_from_json({"size": 1, "mtime_ns": 2, "sha256": "a"}) == _IndexEntry(
        size=1, mtime_ns=2, sha256="a"
    )


def test_an_index_from_another_version_is_discarded(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILENAME).write_text(
        json.dumps({"version": 999, "files": {"a": {"size": 1, "mtime_ns": 2, "sha256": "a"}}}),
        encoding="utf-8",
    )

    assert BulkClient._read_index(tmp_path) == {}


def test_an_index_that_is_not_a_mapping_is_discarded(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILENAME).write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    assert BulkClient._read_index(tmp_path) == {}

    (tmp_path / INDEX_FILENAME).write_text(
        json.dumps({"version": 1, "files": "nope"}), encoding="utf-8"
    )
    assert BulkClient._read_index(tmp_path) == {}


def test_an_index_entry_that_is_not_one_is_left_out(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILENAME).write_text(
        json.dumps(
            {
                "version": 1,
                "files": {
                    "good": {"size": 1, "mtime_ns": 2, "sha256": "a"},
                    "bad": {"size": 1},
                },
            }
        ),
        encoding="utf-8",
    )

    assert sorted(BulkClient._read_index(tmp_path)) == ["good"]


def test_an_index_that_cannot_be_written_is_not_an_error(tmp_path: Path) -> None:
    """A read-only destination costs a rehash next time, not a failed sync."""
    missing = tmp_path / "gone"

    BulkClient._write_index(missing, {"a": _IndexEntry(size=1, mtime_ns=2, sha256="a")})

    assert not missing.exists()


@pytest.mark.parametrize(
    "path",
    [
        "../escaped.parquet",
        "statements/../../escaped.parquet",
        "/absolute.parquet",
    ],
)
def test_a_manifest_path_cannot_write_outside_the_destination(tmp_path: Path, path: str) -> None:
    """A server response is not a reason to write outside the caller's directory."""
    with pytest.raises(ValueError, match="outside the destination"):
        _safe_target(tmp_path, path)


def test_a_symlinked_directory_cannot_smuggle_a_write_out(tmp_path: Path) -> None:
    """Why the resolved check exists: no ".." appears, yet the write escapes."""
    root = tmp_path / "corpus"
    root.mkdir()
    (tmp_path / "elsewhere").mkdir()
    (root / "statements").symlink_to(tmp_path / "elsewhere", target_is_directory=True)

    with pytest.raises(ValueError, match="outside the destination"):
        _safe_target(root, "statements/part-0000.parquet")


def test_a_snapshot_relative_path_is_kept_as_given(tmp_path: Path) -> None:
    target = _safe_target(tmp_path, "financials/fiscal_year_2025/part-0000.parquet")

    assert target == tmp_path / "financials" / "fiscal_year_2025" / "part-0000.parquet"


def test_sync_refuses_a_manifest_that_points_outside_the_destination(
    make_sdk_client, tmp_path: Path
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": {
                    "snapshot_id": "20260922T200638Z",
                    "build_kind": "full",
                    "format_version": 1,
                    "rows": 1,
                    "bytes": 1,
                    "datasets": [],
                    "files": [
                        {
                            "path": "../escaped.parquet",
                            "dataset": "companies",
                            "partition": None,
                            "rows": 1,
                            "bytes": 1,
                            "sha256": "a" * 64,
                            "changed": True,
                        }
                    ],
                }
            },
        )

    client = make_sdk_client(handle)

    with pytest.raises(ValueError, match="outside the destination"):
        client.bulk.sync(tmp_path)
