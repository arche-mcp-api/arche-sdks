# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Bulk export resource client: snapshots, file downloads and incremental sync."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from arche_sdk.envelopes import PaginatedEnvelope, SuccessEnvelope
from arche_sdk.errors import ChecksumMismatchError
from arche_sdk.models.bulk import (
    BulkDataset,
    BulkDownloadUrl,
    BulkFile,
    BulkLicense,
    BulkLicenseAcceptanceRecord,
    BulkSnapshot,
    BulkSnapshotManifest,
    SyncProgress,
    SyncResult,
)
from arche_sdk.pagination import Page
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource

#: Snapshot identifier meaning "the newest published snapshot".
LATEST = "latest"

#: Where a sync records what it already holds, inside the destination directory.
INDEX_FILENAME = ".arche-bulk-sync.json"

_INDEX_VERSION = 1


@dataclass(frozen=True)
class _IndexEntry:
    """A local file's identity, so an unchanged file need not be rehashed."""

    size: int
    mtime_ns: int
    sha256: str


class BulkClient(BaseResource):
    """Client for the bulk export endpoints."""

    def license(self, *, options: RequestOptions | None = None) -> BulkLicense:
        """Return the current bulk-data license and whether the organization accepted it."""
        return self.license_raw(options=options).data

    def license_raw(self, *, options: RequestOptions | None = None) -> SuccessEnvelope[BulkLicense]:
        """Return the current bulk-data license in its envelope."""
        payload = self._get_json("/v1/bulk/license", options=options)
        return self._parse_success(payload, BulkLicense)

    def accept_license(
        self,
        *,
        name: str,
        email: str,
        options: RequestOptions | None = None,
    ) -> BulkLicenseAcceptanceRecord:
        """Accept the current bulk-data license for the organization.

        Args:
            name: Name of the person accepting, who confirms they may bind the
                organization.
            email: Email of the person accepting.
            options: Per-request overrides.

        Returns:
            The acceptance on record.

        Raises:
            ValidationError: When the name or email is refused, or the license
                changed between the read and the acceptance.
        """
        current = self.license(options=options)
        payload = self._transport.request(
            "POST",
            "/v1/bulk/license/acceptance",
            json_body={
                "license_version": current.license_version,
                "license_sha256": current.license_sha256,
                "accepted_by_name": name,
                "accepted_by_email": email,
            },
            options=options,
        )
        return self._parse_success(payload, BulkLicenseAcceptanceRecord).data

    def datasets(self, *, options: RequestOptions | None = None) -> list[BulkDataset]:
        """Return the exported dataset contract."""
        return self.datasets_raw(options=options).data

    def datasets_raw(
        self, *, options: RequestOptions | None = None
    ) -> SuccessEnvelope[list[BulkDataset]]:
        """Return the dataset contract in its envelope."""
        payload = self._get_json("/v1/bulk/datasets", options=options)
        return self._parse_success_list(payload, BulkDataset)

    def snapshots(
        self,
        *,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Page[BulkSnapshot]:
        """Return one page of published snapshots, newest first."""
        return self._to_page(self.snapshots_raw(page=page, page_size=page_size, options=options))

    def snapshots_raw(
        self,
        *,
        page: int = 1,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> PaginatedEnvelope[BulkSnapshot]:
        """Return one page of published snapshots in its envelope."""
        if page < 1 or page_size < 1:
            raise ValueError("page and page_size must be >= 1")
        payload = self._get_json(
            "/v1/bulk/snapshots",
            params={"page": page, "page_size": page_size},
            options=options,
        )
        return self._parse_paginated(payload, BulkSnapshot)

    def iter_snapshots(
        self,
        *,
        page_size: int = 50,
        options: RequestOptions | None = None,
    ) -> Iterator[BulkSnapshot]:
        """Yield every published snapshot, newest first."""
        page = 1
        while True:
            envelope = self.snapshots_raw(page=page, page_size=page_size, options=options)
            yield from envelope.items
            if page * page_size >= envelope.total:
                break
            page += 1

    def snapshot(
        self,
        snapshot_id: str = LATEST,
        *,
        options: RequestOptions | None = None,
    ) -> BulkSnapshotManifest:
        """Return one published snapshot's manifest, files included."""
        return self.snapshot_raw(snapshot_id, options=options).data

    def snapshot_raw(
        self,
        snapshot_id: str = LATEST,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[BulkSnapshotManifest]:
        """Return one snapshot's manifest in its envelope."""
        payload = self._get_json(f"/v1/bulk/snapshots/{snapshot_id}", options=options)
        return self._parse_success(payload, BulkSnapshotManifest)

    def download_url(
        self,
        snapshot_id: str,
        file_path: str,
        *,
        options: RequestOptions | None = None,
    ) -> BulkDownloadUrl:
        """Return a short-lived URL for one file of a snapshot."""
        return self.download_url_raw(snapshot_id, file_path, options=options).data

    def download_url_raw(
        self,
        snapshot_id: str,
        file_path: str,
        *,
        options: RequestOptions | None = None,
    ) -> SuccessEnvelope[BulkDownloadUrl]:
        """Return a signed download URL in its envelope."""
        payload = self._get_json(
            f"/v1/bulk/snapshots/{snapshot_id}/files/{file_path.lstrip('/')}",
            options=options,
        )
        return self._parse_success(payload, BulkDownloadUrl)

    def download_file(
        self,
        snapshot_id: str,
        file_path: str,
        destination: str | Path,
        *,
        options: RequestOptions | None = None,
    ) -> Path:
        """Download one snapshot file and verify it against the manifest's checksum.

        Args:
            snapshot_id: Snapshot identifier, or ``latest``.
            file_path: Path within the snapshot, as its manifest lists it.
            destination: Local file path to write, or a directory to write the
                file's snapshot-relative path under.
            options: Per-request overrides.

        Returns:
            The path written.

        Raises:
            ChecksumMismatchError: When the downloaded bytes do not hash to the
                checksum the API reported. The partial file is removed.
            ValueError: When the reported path would write outside the
                destination directory.
        """
        issued = self.download_url(snapshot_id, file_path, options=options)
        target = Path(destination)
        if target.is_dir() or str(destination).endswith("/"):
            target = _safe_target(target, issued.file_path)
        self._fetch_verified(
            url=issued.url,
            target=target,
            path=issued.file_path,
            sha256=issued.sha256,
            options=options,
        )
        return target

    def sync(
        self,
        destination: str | Path,
        *,
        snapshot_id: str = LATEST,
        datasets: Sequence[str] | None = None,
        progress: Callable[[SyncProgress], None] | None = None,
        rehash: bool = False,
        options: RequestOptions | None = None,
    ) -> SyncResult:
        """Bring a local directory up to one snapshot, fetching only what changed.

        Args:
            destination: Directory to hold the snapshot's files.
            snapshot_id: Snapshot identifier, or ``latest``.
            datasets: Restrict the sync to these dataset names; every dataset by
                default.
            progress: Called once per file with a :class:`SyncProgress`.
            rehash: Ignore the recorded digests and hash every local file.
            options: Per-request overrides.

        Returns:
            What was downloaded and what was already held.

        Raises:
            BulkLicenseNotAcceptedError: When the organization has not accepted
                the current bulk-data license; see :meth:`accept_license`.
            ChecksumMismatchError: When a downloaded file does not match its
                recorded checksum. Files already fetched are kept.
            ValueError: When ``datasets`` names a dataset the snapshot does not
                hold, or a manifest path would write outside ``destination``.
        """
        root = Path(destination)
        root.mkdir(parents=True, exist_ok=True)
        manifest = self.snapshot(snapshot_id, options=options)
        wanted = self._selected(manifest, datasets)
        index = {} if rehash else self._read_index(root)

        downloaded: list[str] = []
        skipped: list[str] = []
        bytes_downloaded = 0
        bytes_skipped = 0

        for position, item in enumerate(wanted, start=1):
            target = _safe_target(root, item.path)
            if self._already_held(target=target, item=item, index=index):
                skipped.append(item.path)
                bytes_skipped += item.bytes
                action = "skipped"
            else:
                issued = self.download_url(manifest.snapshot_id, item.path, options=options)
                self._fetch_verified(
                    url=issued.url,
                    target=target,
                    path=item.path,
                    sha256=item.sha256,
                    options=options,
                )
                index[item.path] = self._entry_for(target, item.sha256)
                self._write_index(root, index)
                downloaded.append(item.path)
                bytes_downloaded += item.bytes
                action = "downloaded"
            if progress is not None:
                progress(
                    SyncProgress(
                        path=item.path,
                        bytes=item.bytes,
                        action=action,
                        index=position,
                        total=len(wanted),
                    )
                )

        self._write_index(root, index)
        return SyncResult(
            snapshot_id=manifest.snapshot_id,
            destination=root,
            downloaded=tuple(downloaded),
            skipped=tuple(skipped),
            bytes_downloaded=bytes_downloaded,
            bytes_skipped=bytes_skipped,
        )

    # ---------------------------------------------------------------- helpers

    @staticmethod
    def _selected(manifest: BulkSnapshotManifest, datasets: Sequence[str] | None) -> list[BulkFile]:
        """Return the manifest's files, restricted to the named datasets."""
        if datasets is None:
            return list(manifest.files)
        wanted = set(datasets)
        unknown = wanted - {item.dataset for item in manifest.files}
        if unknown:
            raise ValueError(
                f"snapshot {manifest.snapshot_id} holds no dataset " f"{', '.join(sorted(unknown))}"
            )
        return [item for item in manifest.files if item.dataset in wanted]

    def _fetch_verified(
        self,
        *,
        url: str,
        target: Path,
        path: str,
        sha256: str,
        options: RequestOptions | None,
    ) -> None:
        """Download a URL to a path and delete it unless it matches ``sha256``."""
        _, digest = self._transport.download_to_file(url, target, options=options)
        if digest != sha256:
            target.unlink(missing_ok=True)
            raise ChecksumMismatchError(path=path, expected=sha256, actual=digest)

    def _already_held(self, *, target: Path, item: BulkFile, index: dict[str, _IndexEntry]) -> bool:
        """Return whether the local file is already the manifest's file."""
        try:
            stat = target.stat()
        except OSError:
            return False
        if stat.st_size != item.bytes:
            return False
        recorded = index.get(item.path)
        if (
            recorded is not None
            and recorded.size == stat.st_size
            and recorded.mtime_ns == stat.st_mtime_ns
        ):
            return recorded.sha256 == item.sha256
        held = _digest_of(target)
        index[item.path] = _IndexEntry(size=stat.st_size, mtime_ns=stat.st_mtime_ns, sha256=held)
        return held == item.sha256

    @staticmethod
    def _entry_for(target: Path, sha256: str) -> _IndexEntry:
        """Return the index entry describing a file just written."""
        stat = target.stat()
        return _IndexEntry(size=stat.st_size, mtime_ns=stat.st_mtime_ns, sha256=sha256)

    @staticmethod
    def _read_index(root: Path) -> dict[str, _IndexEntry]:
        """Return the digests a previous sync recorded, or nothing usable."""
        index_path = root / INDEX_FILENAME
        try:
            written_ns = index_path.stat().st_mtime_ns
            raw = json.loads(index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, dict) or raw.get("version") != _INDEX_VERSION:
            return {}
        files = raw.get("files")
        if not isinstance(files, dict):
            return {}
        entries: dict[str, _IndexEntry] = {}
        for path, value in files.items():
            entry = _entry_from_json(value)
            if entry is not None and entry.mtime_ns < written_ns:
                entries[str(path)] = entry
        return entries

    @staticmethod
    def _write_index(root: Path, index: dict[str, _IndexEntry]) -> None:
        """Record the digests held locally, ignoring a directory that cannot hold them."""
        payload: dict[str, Any] = {
            "version": _INDEX_VERSION,
            "files": {
                path: {"size": entry.size, "mtime_ns": entry.mtime_ns, "sha256": entry.sha256}
                for path, entry in sorted(index.items())
            },
        }
        try:
            (root / INDEX_FILENAME).write_text(
                json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
            )
        except OSError:
            # The index is a cache.
            return


def _entry_from_json(raw: object) -> _IndexEntry | None:
    """Rebuild one index entry, or return None when it is not one."""
    if not isinstance(raw, dict):
        return None
    size, mtime_ns, sha256 = raw.get("size"), raw.get("mtime_ns"), raw.get("sha256")
    if not isinstance(size, int) or not isinstance(mtime_ns, int) or not isinstance(sha256, str):
        return None
    return _IndexEntry(size=size, mtime_ns=mtime_ns, sha256=sha256)


def _safe_target(root: Path, path: str) -> Path:
    """Return where a snapshot-relative path may be written under ``root``.

    Raises:
        ValueError: When the path is not relative, or escapes ``root``.
    """
    candidate = Path(path)
    if candidate.is_absolute() or candidate.drive or ".." in candidate.parts:
        raise ValueError(f"refusing to write outside the destination: {path!r}")
    target = (root / candidate).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError(f"refusing to write outside the destination: {path!r}")
    return root / candidate


def _digest_of(path: Path, *, chunk_bytes: int = 1024 * 1024) -> str:
    """Return a file's hex SHA-256, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_bytes):
            digest.update(chunk)
    return digest.hexdigest()


__all__ = ["INDEX_FILENAME", "LATEST", "BulkClient"]
