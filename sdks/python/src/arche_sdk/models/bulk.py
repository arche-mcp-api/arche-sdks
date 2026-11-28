# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Typed bulk export models: the dataset contract, snapshots and their files."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class BulkColumn(BaseModel):
    """One column of an exported dataset."""

    model_config = ConfigDict(extra="allow")

    name: str
    type: str
    nullable: bool
    description: str


class BulkDataset(BaseModel):
    """One exported dataset's contract."""

    model_config = ConfigDict(extra="allow")

    dataset: str
    description: str
    key: list[str]
    partition_column: str | None = None
    columns: list[BulkColumn] = Field(default_factory=list)


class BulkDatasetTotals(BaseModel):
    """One dataset's totals within a snapshot."""

    model_config = ConfigDict(extra="allow")

    dataset: str
    schema_version: int
    rows: int
    bytes: int
    files: int
    changed_files: int


class BulkSnapshot(BaseModel):
    """One published snapshot, without its file list."""

    model_config = ConfigDict(extra="allow")

    snapshot_id: str
    build_kind: str
    format_version: int
    previous_snapshot_id: str | None = None
    published_at: datetime
    read_at: datetime | None = None
    rows: int
    bytes: int
    datasets: list[BulkDatasetTotals] = Field(default_factory=list)


class BulkFile(BaseModel):
    """One file of a snapshot, as its manifest lists it."""

    model_config = ConfigDict(extra="allow")

    path: str
    dataset: str
    partition: dict[str, int] | None = None
    rows: int
    bytes: int
    sha256: str
    changed: bool


class BulkSnapshotManifest(BaseModel):
    """Every file of one published snapshot."""

    model_config = ConfigDict(extra="allow")

    snapshot_id: str
    build_kind: str
    format_version: int
    previous_snapshot_id: str | None = None
    published_at: datetime | None = None
    read_at: datetime | None = None
    rows: int
    bytes: int
    datasets: list[BulkDatasetTotals] = Field(default_factory=list)
    files: list[BulkFile] = Field(default_factory=list)


class BulkDownloadUrl(BaseModel):
    """A short-lived URL for one snapshot file."""

    model_config = ConfigDict(extra="allow")

    snapshot_id: str
    file_path: str
    url: str
    expires_at: datetime
    bytes: int
    sha256: str


class BulkLicenseAcceptance(BaseModel):
    """Who accepted the bulk-data license for the organization, and when."""

    model_config = ConfigDict(extra="allow")

    accepted_at: datetime
    accepted_by_name: str
    accepted_by_email: str


class BulkLicense(BaseModel):
    """The current bulk-data license, and whether the organization accepted it."""

    model_config = ConfigDict(extra="allow")

    license_version: str
    license_sha256: str
    text: str
    accepted: bool
    acceptance: BulkLicenseAcceptance | None = None


class BulkLicenseAcceptanceRecord(BaseModel):
    """The organization's acceptance of one license version, as recorded."""

    model_config = ConfigDict(extra="allow")

    license_version: str
    license_sha256: str
    accepted_at: datetime
    accepted_by_name: str
    accepted_by_email: str


@dataclass(frozen=True)
class SyncResult:
    """What one :meth:`arche_sdk.resources.bulk.BulkClient.sync` call did.

    Args:
        snapshot_id: Snapshot the local copy now holds.
        destination: Directory the files were written under.
        downloaded: Paths fetched, in the order they were fetched.
        skipped: Paths already present with the manifest's checksum.
        bytes_downloaded: Bytes actually transferred.
        bytes_skipped: Bytes the local copy already held.
    """

    snapshot_id: str
    destination: Path
    downloaded: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()
    bytes_downloaded: int = 0
    bytes_skipped: int = 0

    @property
    def files(self) -> int:
        """Return how many files the snapshot holds locally."""
        return len(self.downloaded) + len(self.skipped)


@dataclass(frozen=True)
class SyncProgress:
    """One file's outcome, reported to a ``sync`` progress callback.

    Args:
        path: Path within the snapshot.
        bytes: Size of the file.
        action: ``"downloaded"`` or ``"skipped"``.
        index: 1-based position in the file list.
        total: How many files the sync will consider.
    """

    path: str
    bytes: int
    action: str
    index: int
    total: int


__all__ = [
    "BulkColumn",
    "BulkDataset",
    "BulkDatasetTotals",
    "BulkDownloadUrl",
    "BulkFile",
    "BulkLicense",
    "BulkLicenseAcceptance",
    "BulkLicenseAcceptanceRecord",
    "BulkSnapshot",
    "BulkSnapshotManifest",
    "SyncProgress",
    "SyncResult",
]
