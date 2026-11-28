# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Public envelope models used by Arche."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ErrorObject(BaseModel):
    """Canonical API error object."""

    model_config = ConfigDict(extra="allow")

    code: str
    http_status: int
    message: str
    details: dict[str, object] | None = None
    trace_id: str | None = None


class ErrorEnvelope(BaseModel):
    """Canonical API error envelope."""

    model_config = ConfigDict(extra="allow")

    error: ErrorObject


class SuccessEnvelope(BaseModel, Generic[T]):
    """Canonical success envelope."""

    model_config = ConfigDict(extra="allow")

    data: T


class PaginatedEnvelope(BaseModel, Generic[T]):
    """Canonical paginated envelope."""

    model_config = ConfigDict(extra="allow")

    page: int
    page_size: int
    total: int
    items: list[T]
