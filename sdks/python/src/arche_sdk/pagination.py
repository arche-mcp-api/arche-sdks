# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Pagination primitives for Arche SDK."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class Page(Generic[T]):
    """Typed pagination container.

    Args:
        page: Current page number.
        page_size: Page size used.
        total: Total count across all pages.
        items: Page items.
    """

    page: int
    page_size: int
    total: int
    items: list[T]

    @property
    def has_next(self) -> bool:
        """Return whether another page is available."""
        return self.page * self.page_size < self.total
