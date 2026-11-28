# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Arche SDK exception hierarchy and API error types."""

from __future__ import annotations


class ArcheSDKError(Exception):
    """Base exception for all SDK errors."""


class TransportError(ArcheSDKError):
    """Transport-level error while making a request."""


class TimeoutError(TransportError):
    """Request timed out."""


class ConnectionError(TransportError):
    """Failed to connect to API."""


class ResponseDecodeError(ArcheSDKError):
    """Response body could not be decoded."""


class ChecksumMismatchError(ArcheSDKError):
    """A downloaded file's SHA-256 differs from the checksum the manifest records."""

    def __init__(self, *, path: str, expected: str, actual: str) -> None:
        self.path = path
        self.expected = expected
        self.actual = actual
        super().__init__(f"{path}: expected sha256 {expected}, downloaded {actual}")


class APIError(ArcheSDKError):
    """Base API error returned by server."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, object] | None,
        trace_id: str | None,
        request_id: str | None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        self.trace_id = trace_id
        self.request_id = request_id
        super().__init__(f"{status_code} {code}: {message}")


class ValidationError(APIError):
    """Input validation error."""


class AuthenticationError(APIError):
    """Authentication failed."""


class PermissionDeniedError(APIError):
    """Permission denied."""


class BulkLicenseNotAcceptedError(PermissionDeniedError):
    """The organization has not accepted the current bulk-data license."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, object] | None,
        trace_id: str | None,
        request_id: str | None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            code=code,
            message=(
                f"{message} With this SDK, read it with client.bulk.license() and "
                "accept it with client.bulk.accept_license(name=..., email=...)."
            ),
            details=details,
            trace_id=trace_id,
            request_id=request_id,
        )


class NotFoundError(APIError):
    """Resource not found."""


class ConflictError(APIError):
    """Conflict error."""


class RateLimitError(APIError):
    """Rate limit exceeded."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, object] | None,
        trace_id: str | None,
        request_id: str | None,
        retry_after: str | None,
        rate_limit_limit: str | None,
        rate_limit_remaining: str | None,
        rate_limit_reset: str | None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            code=code,
            message=message,
            details=details,
            trace_id=trace_id,
            request_id=request_id,
        )
        self.retry_after = retry_after
        self.rate_limit_limit = rate_limit_limit
        self.rate_limit_remaining = rate_limit_remaining
        self.rate_limit_reset = rate_limit_reset


class ServerError(APIError):
    """Server-side error (5xx)."""
