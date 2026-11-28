# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json

import httpx
import pytest
from arche_sdk import RequestOptions
from arche_sdk.errors import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from arche_sdk.transport import _sent_request_id


@pytest.mark.parametrize(
    ("status", "code", "exc_type"),
    [
        (400, "VALIDATION_ERROR", ValidationError),
        (401, "UNAUTHENTICATED", AuthenticationError),
        (403, "FORBIDDEN", PermissionDeniedError),
        (404, "NOT_FOUND", NotFoundError),
        (409, "CONFLICT", ConflictError),
        (422, "VALIDATION_ERROR", ValidationError),
        (429, "RATE_LIMITED", RateLimitError),
        (500, "INTERNAL_ERROR", ServerError),
        (502, "UPSTREAM_ERROR", ServerError),
        (503, "UPSTREAM_ERROR", ServerError),
        (504, "UPSTREAM_ERROR", ServerError),
    ],
)
def test_status_error_mapping_matrix(
    make_sdk_client,
    sample_trace_id: str,
    sample_request_id: str,
    status: int,
    code: str,
    exc_type: type[Exception],
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=status,
            json={
                "error": {
                    "code": code,
                    "http_status": status,
                    "message": "boom",
                    "details": {"x": 1},
                    "trace_id": sample_trace_id,
                }
            },
            headers={"X-Request-ID": sample_request_id},
        )

    client = make_sdk_client(handler)
    with pytest.raises(exc_type) as exc:
        client.companies.resolve("AAPL")

    err = exc.value
    assert err.status_code == status
    assert err.code == code
    assert err.message == "boom"
    assert err.details == {"x": 1}
    assert err.trace_id == sample_trace_id
    assert err.request_id == sample_request_id


def test_rate_limit_headers_preserved(make_sdk_client, sample_trace_id: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=429,
            json={
                "error": {
                    "code": "RATE_LIMITED",
                    "http_status": 429,
                    "message": "too many",
                    "details": {},
                    "trace_id": sample_trace_id,
                }
            },
            headers={
                "Retry-After": "30",
                "X-RateLimit-Limit": "100",
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "1700000000",
                "X-Request-ID": "req-rate",
            },
        )

    client = make_sdk_client(handler)
    with pytest.raises(RateLimitError) as exc:
        client.companies.resolve("AAPL")

    err = exc.value
    assert err.retry_after == "30"
    assert err.rate_limit_limit == "100"
    assert err.rate_limit_remaining == "0"
    assert err.rate_limit_reset == "1700000000"
    assert err.request_id == "req-rate"


def test_non_json_error_fallback(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=500, content="plain-failure", headers={"X-Request-ID": "req-1"}
        )

    client = make_sdk_client(handler)
    with pytest.raises(ServerError) as exc:
        client.companies.resolve("AAPL")

    assert exc.value.code == "API_ERROR"
    assert exc.value.request_id == "req-1"
    assert exc.value.details == {"raw": "plain-failure"}


def test_malformed_error_envelope_fallback(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=400,
            content=json.dumps({"error": {"message": "bad input"}}),
            headers={"Content-Type": "application/json"},
        )

    client = make_sdk_client(handler)
    with pytest.raises(ValidationError) as exc:
        client.companies.resolve("AAPL")

    assert exc.value.code == "API_ERROR"
    assert exc.value.message == "bad input"


def test_error_json_without_error_envelope_fallback(make_sdk_client) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=400, json={"unexpected": "shape"})

    client = make_sdk_client(handler)
    with pytest.raises(ValidationError) as exc:
        client.companies.resolve("AAPL")

    assert exc.value.details == {"body": {"unexpected": "shape"}}


def test_error_keeps_the_sent_request_id_when_the_response_omits_it(make_sdk_client) -> None:
    """A refusal answered without X-Request-ID still carries the id the SDK sent."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=401,
            json={
                "error": {
                    "code": "INVALID_API_KEY",
                    "http_status": 401,
                    "message": "Invalid API key",
                    "details": {},
                    "trace_id": "trace-1972",
                }
            },
        )

    client = make_sdk_client(handler)
    with pytest.raises(AuthenticationError) as exc:
        client.companies.get("0000320193", options=RequestOptions(request_id="sent-1972"))

    assert exc.value.request_id == "sent-1972"
    assert exc.value.trace_id == "trace-1972"


def test_error_without_a_request_has_no_request_id() -> None:
    """A response built without a request yields no request id rather than raising."""
    assert _sent_request_id(httpx.Response(status_code=401)) is None
