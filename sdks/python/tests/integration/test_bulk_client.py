# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx
import pytest
from arche_sdk import ChecksumMismatchError
from arche_sdk.errors import NotFoundError, PermissionDeniedError, RateLimitError
from arche_sdk.resources import bulk as bulk_module
from arche_sdk.resources.bulk import INDEX_FILENAME

SNAPSHOT_ID = "20260922T200638Z"
STATEMENTS = "statements/fiscal_year_2025/part-0000.parquet"
COMPANIES = "companies/part-0000.parquet"

STATEMENT_BYTES = b"statements-parquet-bytes"
COMPANY_BYTES = b"companies-parquet-bytes"


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _file(path: str, dataset: str, payload: bytes, *, changed: bool = True) -> dict[str, Any]:
    return {
        "path": path,
        "dataset": dataset,
        "partition": {"fiscal_year": 2025} if dataset == "statements" else None,
        "rows": 10,
        "bytes": len(payload),
        "sha256": _sha256(payload),
        "changed": changed,
    }


def _manifest_payload() -> dict[str, Any]:
    return {
        "data": {
            "snapshot_id": SNAPSHOT_ID,
            "build_kind": "incremental",
            "format_version": 1,
            "previous_snapshot_id": "20260921T180544Z",
            "published_at": "2026-09-22T21:05:00Z",
            "read_at": "2026-09-22T20:06:38Z",
            "rows": 20,
            "bytes": len(STATEMENT_BYTES) + len(COMPANY_BYTES),
            "datasets": [
                {
                    "dataset": "companies",
                    "schema_version": 1,
                    "rows": 10,
                    "bytes": len(COMPANY_BYTES),
                    "files": 1,
                    "changed_files": 0,
                },
                {
                    "dataset": "statements",
                    "schema_version": 1,
                    "rows": 10,
                    "bytes": len(STATEMENT_BYTES),
                    "files": 1,
                    "changed_files": 1,
                },
            ],
            "files": [
                _file(COMPANIES, "companies", COMPANY_BYTES, changed=False),
                _file(STATEMENTS, "statements", STATEMENT_BYTES),
            ],
        }
    }


def _bodies() -> dict[str, bytes]:
    return {STATEMENTS: STATEMENT_BYTES, COMPANIES: COMPANY_BYTES}


def _handler(
    *,
    bodies: dict[str, bytes] | None = None,
    seen: list[str] | None = None,
    signed_headers: list[httpx.Headers] | None = None,
):
    payloads = bodies if bodies is not None else _bodies()

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if seen is not None:
            seen.append(f"{request.url.host}{path}")

        if path == "/v1/bulk/datasets":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "dataset": "companies",
                            "description": "Company profiles.",
                            "key": ["cik"],
                            "partition_column": None,
                            "columns": [
                                {
                                    "name": "cik",
                                    "type": "string",
                                    "nullable": False,
                                    "description": "SEC Central Index Key.",
                                }
                            ],
                        }
                    ]
                },
            )
        if path == "/v1/bulk/snapshots":
            return httpx.Response(
                200,
                json={
                    "page": int(request.url.params.get("page", 1)),
                    "page_size": int(request.url.params.get("page_size", 50)),
                    "total": 1,
                    "items": [
                        {
                            key: value
                            for key, value in _manifest_payload()["data"].items()
                            if key != "files"
                        }
                    ],
                },
            )
        if path.startswith("/v1/bulk/snapshots/") and "/files/" in path:
            file_path = path.split("/files/", 1)[1]
            return httpx.Response(
                200,
                json={
                    "data": {
                        "snapshot_id": SNAPSHOT_ID,
                        "file_path": file_path,
                        "url": f"https://objects.invalid/snapshots/{SNAPSHOT_ID}/{file_path}?sig=x",
                        "expires_at": "2026-09-23T10:10:00Z",
                        "bytes": len(payloads[file_path]),
                        "sha256": _sha256(payloads[file_path]),
                    }
                },
            )
        if path.startswith("/v1/bulk/snapshots/"):
            return httpx.Response(200, json=_manifest_payload())
        if request.url.host == "objects.invalid":
            if signed_headers is not None:
                signed_headers.append(request.headers)
            key = path.split(f"/snapshots/{SNAPSHOT_ID}/", 1)[1]
            return httpx.Response(200, content=payloads[key])
        raise AssertionError(f"unexpected request: {request.url}")

    return handle


def test_the_dataset_contract_and_snapshot_listing_are_typed(make_sdk_client) -> None:
    seen: list[str] = []
    client = make_sdk_client(_handler(seen=seen))

    datasets = client.bulk.datasets()
    page = client.bulk.snapshots(page=1, page_size=10)

    assert [item.dataset for item in datasets] == ["companies"]
    assert datasets[0].columns[0].name == "cik"
    assert page.has_next is False
    (snapshot,) = page.items
    assert snapshot.snapshot_id == SNAPSHOT_ID
    assert snapshot.read_at is not None
    assert {item.dataset: item.changed_files for item in snapshot.datasets} == {
        "companies": 0,
        "statements": 1,
    }
    assert seen == ["api.arche.fi/v1/bulk/datasets", "api.arche.fi/v1/bulk/snapshots"]


def test_the_manifest_lists_every_file_with_its_checksum(make_sdk_client) -> None:
    client = make_sdk_client(_handler())

    manifest = client.bulk.snapshot()

    assert manifest.snapshot_id == SNAPSHOT_ID
    assert [item.path for item in manifest.files] == [COMPANIES, STATEMENTS]
    assert manifest.files[1].partition == {"fiscal_year": 2025}
    assert manifest.files[0].changed is False


def test_latest_is_the_default_snapshot(make_sdk_client) -> None:
    seen: list[str] = []
    client = make_sdk_client(_handler(seen=seen))

    client.bulk.snapshot()
    client.bulk.snapshot(SNAPSHOT_ID)

    assert seen == [
        "api.arche.fi/v1/bulk/snapshots/latest",
        f"api.arche.fi/v1/bulk/snapshots/{SNAPSHOT_ID}",
    ]


def test_a_multi_segment_file_path_reaches_the_download_route(make_sdk_client) -> None:
    seen: list[str] = []
    client = make_sdk_client(_handler(seen=seen))

    issued = client.bulk.download_url(SNAPSHOT_ID, STATEMENTS)

    assert seen == [f"api.arche.fi/v1/bulk/snapshots/{SNAPSHOT_ID}/files/{STATEMENTS}"]
    assert issued.file_path == STATEMENTS
    assert issued.bytes == len(STATEMENT_BYTES)


def test_a_presigned_url_is_fetched_without_the_api_key(make_sdk_client, tmp_path: Path) -> None:
    """The URL carries its own credentials; an API key would leak to storage."""
    signed: list[httpx.Headers] = []
    client = make_sdk_client(_handler(signed_headers=signed))

    client.bulk.download_file(SNAPSHOT_ID, STATEMENTS, tmp_path)

    (headers,) = signed
    assert "x-api-key" not in headers
    assert "authorization" not in headers
    assert headers["user-agent"].startswith("arche-python-sdk/")


def test_a_download_lands_at_its_snapshot_relative_path(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())

    written = client.bulk.download_file(SNAPSHOT_ID, STATEMENTS, tmp_path)

    assert written == tmp_path / STATEMENTS
    assert written.read_bytes() == STATEMENT_BYTES
    assert not list(tmp_path.rglob("*.part"))


def test_a_download_to_a_named_file_keeps_that_name(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())
    target = tmp_path / "nested" / "chosen.parquet"

    written = client.bulk.download_file(SNAPSHOT_ID, STATEMENTS, target)

    assert written == target
    assert target.read_bytes() == STATEMENT_BYTES


def test_corrupted_bytes_are_refused_and_not_left_behind(make_sdk_client, tmp_path: Path) -> None:
    """A truncated Parquet file that looks complete is worse than an absent one."""
    bodies = dict(_bodies())
    corrupt = _handler(bodies=bodies)

    def handle(request: httpx.Request) -> httpx.Response:
        response = corrupt(request)
        if request.url.host == "objects.invalid":
            return httpx.Response(200, content=b"truncated")
        return response

    client = make_sdk_client(handle)

    with pytest.raises(ChecksumMismatchError) as caught:
        client.bulk.download_file(SNAPSHOT_ID, STATEMENTS, tmp_path)

    assert caught.value.expected == _sha256(STATEMENT_BYTES)
    assert caught.value.actual == _sha256(b"truncated")
    assert not (tmp_path / STATEMENTS).exists()
    assert not list(tmp_path.rglob("*.part"))


def test_sync_fetches_every_file_then_nothing(make_sdk_client, tmp_path: Path) -> None:
    seen: list[str] = []
    client = make_sdk_client(_handler(seen=seen))

    first = client.bulk.sync(tmp_path)
    fetched_after_first = [path for path in seen if path.startswith("objects.invalid")]
    second = client.bulk.sync(tmp_path)
    fetched_after_second = [path for path in seen if path.startswith("objects.invalid")]

    assert first.snapshot_id == SNAPSHOT_ID
    assert set(first.downloaded) == {COMPANIES, STATEMENTS}
    assert first.skipped == ()
    assert first.bytes_downloaded == len(STATEMENT_BYTES) + len(COMPANY_BYTES)
    assert (tmp_path / STATEMENTS).read_bytes() == STATEMENT_BYTES

    # The second sync transfers nothing: every file already hashes to the
    # checksum the manifest records.
    assert set(second.skipped) == {COMPANIES, STATEMENTS}
    assert second.downloaded == ()
    assert second.bytes_downloaded == 0
    assert second.bytes_skipped == len(STATEMENT_BYTES) + len(COMPANY_BYTES)
    assert fetched_after_second == fetched_after_first


def test_sync_refetches_only_a_file_whose_bytes_changed(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())
    client.bulk.sync(tmp_path)

    (tmp_path / STATEMENTS).write_bytes(b"stale-and-different-length")
    result = client.bulk.sync(tmp_path)

    assert result.downloaded == (STATEMENTS,)
    assert result.skipped == (COMPANIES,)
    assert (tmp_path / STATEMENTS).read_bytes() == STATEMENT_BYTES


def test_sync_rehashes_a_file_touched_since_it_was_recorded(
    make_sdk_client, tmp_path: Path
) -> None:
    """Same size, different bytes: the recorded digest must not be trusted."""
    client = make_sdk_client(_handler())
    client.bulk.sync(tmp_path)
    target = tmp_path / STATEMENTS
    target.write_bytes(b"x" * len(STATEMENT_BYTES))

    result = client.bulk.sync(tmp_path)

    assert result.downloaded == (STATEMENTS,)
    assert target.read_bytes() == STATEMENT_BYTES


def test_sync_rehashes_a_same_size_rewrite_that_kept_its_mtime(
    make_sdk_client, tmp_path: Path
) -> None:
    """A coarse clock gives the rewrite, its record and the index one timestamp."""
    client = make_sdk_client(_handler())
    client.bulk.sync(tmp_path)
    target = tmp_path / STATEMENTS
    recorded = json.loads((tmp_path / INDEX_FILENAME).read_text(encoding="utf-8"))
    tick = recorded["files"][STATEMENTS]["mtime_ns"]
    target.write_bytes(b"x" * len(STATEMENT_BYTES))
    os.utime(target, ns=(tick, tick))
    os.utime(tmp_path / INDEX_FILENAME, ns=(tick, tick))

    result = client.bulk.sync(tmp_path)

    assert result.downloaded == (STATEMENTS,)
    assert target.read_bytes() == STATEMENT_BYTES


def test_sync_trusts_an_entry_recorded_before_the_index_was_written(
    make_sdk_client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An entry older than the index is the cache working: no rehash, no refetch."""
    client = make_sdk_client(_handler())
    client.bulk.sync(tmp_path)
    recorded = json.loads((tmp_path / INDEX_FILENAME).read_text(encoding="utf-8"))
    tick = recorded["files"][STATEMENTS]["mtime_ns"]
    later = tick + 2_000_000_000
    os.utime(tmp_path / INDEX_FILENAME, ns=(later, later))
    hashed: list[Path] = []
    original = bulk_module._digest_of

    def counting(path: Path, **kwargs: Any) -> str:
        hashed.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(bulk_module, "_digest_of", counting)
    result = client.bulk.sync(tmp_path)

    assert STATEMENTS in result.skipped
    assert tmp_path / STATEMENTS not in hashed


def test_sync_can_be_restricted_to_named_datasets(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())

    result = client.bulk.sync(tmp_path, datasets=["statements"])

    assert result.downloaded == (STATEMENTS,)
    assert result.files == 1
    assert not (tmp_path / COMPANIES).exists()


def test_sync_refuses_a_dataset_the_snapshot_does_not_hold(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())

    with pytest.raises(ValueError, match="ratios"):
        client.bulk.sync(tmp_path, datasets=["ratios"])


def test_sync_reports_progress_per_file(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())
    events = []

    client.bulk.sync(tmp_path, progress=events.append)

    assert [event.action for event in events] == ["downloaded", "downloaded"]
    assert [event.index for event in events] == [1, 2]
    assert {event.total for event in events} == {2}
    assert [event.path for event in events] == [COMPANIES, STATEMENTS]


def test_sync_survives_a_destination_it_cannot_index(make_sdk_client, tmp_path: Path) -> None:
    """The index is a cache; losing it costs a rehash, not the sync."""
    client = make_sdk_client(_handler())
    (tmp_path / INDEX_FILENAME).write_text("not json", encoding="utf-8")

    result = client.bulk.sync(tmp_path)

    assert set(result.downloaded) == {COMPANIES, STATEMENTS}
    index = json.loads((tmp_path / INDEX_FILENAME).read_text(encoding="utf-8"))
    assert sorted(index["files"]) == [COMPANIES, STATEMENTS]


def test_rehash_ignores_the_recorded_digests(make_sdk_client, tmp_path: Path) -> None:
    client = make_sdk_client(_handler())
    client.bulk.sync(tmp_path)
    (tmp_path / INDEX_FILENAME).unlink()

    result = client.bulk.sync(tmp_path, rehash=True)

    assert result.downloaded == ()
    assert set(result.skipped) == {COMPANIES, STATEMENTS}


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (403, "FEATURE_NOT_AVAILABLE", PermissionDeniedError),
        (404, "BULK_SNAPSHOT_NOT_FOUND", NotFoundError),
        (429, "BULK_DOWNLOAD_BUDGET_EXCEEDED", RateLimitError),
    ],
)
def test_api_errors_reach_the_caller_as_typed_exceptions(
    make_sdk_client, status: int, code: str, expected: type[Exception]
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status,
            headers={"Retry-After": "600"},
            json={
                "error": {
                    "code": code,
                    "http_status": status,
                    "message": "refused",
                    "details": {"daily_byte_cap": 21474836480},
                    "trace_id": "trace-1",
                }
            },
        )

    client = make_sdk_client(handle)

    with pytest.raises(expected) as caught:
        client.bulk.snapshot()

    assert caught.value.code == code  # type: ignore[attr-defined]
    if expected is RateLimitError:
        assert caught.value.retry_after == "600"  # type: ignore[attr-defined]
