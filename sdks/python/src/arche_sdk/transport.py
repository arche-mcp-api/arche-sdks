# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""HTTP transport abstraction for Arche SDK."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any

import httpx
from pydantic import ValidationError as PydanticValidationError

from arche_sdk._version import __version__
from arche_sdk.auth import AuthHeaderProvider
from arche_sdk.config import SDKConfig
from arche_sdk.envelopes import ErrorEnvelope
from arche_sdk.errors import (
    APIError,
    AuthenticationError,
    BulkLicenseNotAcceptedError,
    ConflictError,
    ConnectionError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ResponseDecodeError,
    ServerError,
    TimeoutError,
    TransportError,
    ValidationError,
)
from arche_sdk.request_options import RequestOptions


class HTTPTransport:
    """Synchronous HTTP transport with centralized request/error handling."""

    def __init__(self, config: SDKConfig, http_client: httpx.Client | None = None) -> None:
        self._config = config
        self._auth = AuthHeaderProvider(config)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(base_url=config.base_url)

    def close(self) -> None:
        """Close underlying HTTP client if owned by this transport."""
        if self._owns_client:
            self._client.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        options: RequestOptions | None = None,
    ) -> Any:
        """Execute request and return decoded JSON payload.

        Raises:
            TransportError: On client/network failures.
            APIError: On non-2xx API responses.
            ResponseDecodeError: When response JSON cannot be decoded.
        """
        request_id = options.request_id if options and options.request_id else str(uuid.uuid4())
        headers = {
            "Accept": "application/json",
            "X-Request-ID": request_id,
            "User-Agent": self._config.user_agent or f"arche-python-sdk/{__version__}",
        }
        headers.update(self._auth.headers())
        if json_body is not None or method.upper() in {"POST", "PUT", "PATCH"}:
            headers["Content-Type"] = "application/json"
        if options and options.headers:
            headers.update(options.headers)
        timeout = (
            options.timeout_seconds
            if options and options.timeout_seconds
            else self._config.timeout_seconds
        )

        try:
            response = self._client.request(
                method=method,
                url=path,
                params=params,
                json=json_body,
                headers=headers,
                timeout=timeout,
            )
        except httpx.TimeoutException as exc:
            raise TimeoutError(str(exc)) from exc
        except httpx.ConnectError as exc:
            raise ConnectionError(str(exc)) from exc
        except httpx.RequestError as exc:
            raise TransportError(str(exc)) from exc

        if response.status_code >= 400:
            self._raise_api_error(response)

        try:
            return response.json()
        except ValueError as exc:
            raise ResponseDecodeError(
                f"Failed to decode JSON response (status={response.status_code}, request_id={response.headers.get('X-Request-ID')})"
            ) from exc

    def download_to_file(
        self,
        url: str,
        destination: Path,
        *,
        chunk_bytes: int = 1024 * 1024,
        options: RequestOptions | None = None,
    ) -> tuple[int, str]:
        """Stream an absolute URL to a local path, returning its size and SHA-256.

        Raises:
            TransportError: On client/network failures.
            APIError: On a non-2xx response.
        """
        destination.parent.mkdir(parents=True, exist_ok=True)
        partial = destination.with_name(destination.name + ".part")
        digest = hashlib.sha256()
        written = 0
        timeout = (
            options.timeout_seconds
            if options and options.timeout_seconds
            else self._config.timeout_seconds
        )
        headers = {"User-Agent": self._config.user_agent or f"arche-python-sdk/{__version__}"}
        if options and options.headers:
            headers.update(options.headers)

        try:
            with self._client.stream(
                "GET", url, headers=headers, timeout=timeout, follow_redirects=True
            ) as response:
                if response.status_code >= 400:
                    response.read()
                    self._raise_api_error(response)
                with partial.open("wb") as handle:
                    for chunk in response.iter_bytes(chunk_bytes):
                        handle.write(chunk)
                        digest.update(chunk)
                        written += len(chunk)
        except httpx.TimeoutException as exc:
            partial.unlink(missing_ok=True)
            raise TimeoutError(str(exc)) from exc
        except httpx.ConnectError as exc:
            partial.unlink(missing_ok=True)
            raise ConnectionError(str(exc)) from exc
        except httpx.RequestError as exc:
            partial.unlink(missing_ok=True)
            raise TransportError(str(exc)) from exc
        except BaseException:
            partial.unlink(missing_ok=True)
            raise

        partial.replace(destination)
        return written, digest.hexdigest()

    def _raise_api_error(self, response: httpx.Response) -> None:
        status = response.status_code
        request_id = response.headers.get("X-Request-ID") or _sent_request_id(response)

        code = "API_ERROR"
        message = f"HTTP {status}"
        details: dict[str, object] | None = None
        trace_id: str | None = None

        parsed_json: Any | None = None
        try:
            parsed_json = response.json()
        except ValueError:
            parsed_json = None

        if isinstance(parsed_json, dict) and "error" in parsed_json:
            try:
                envelope = ErrorEnvelope.model_validate(parsed_json)
                code = envelope.error.code
                message = envelope.error.message
                details = envelope.error.details
                trace_id = envelope.error.trace_id
            except PydanticValidationError:
                # Fallback to best-effort extraction for malformed envelopes.
                error_obj = parsed_json.get("error")
                if isinstance(error_obj, dict):
                    code = str(error_obj.get("code") or code)
                    message = str(error_obj.get("message") or message)
                    raw_details = error_obj.get("details")
                    details = raw_details if isinstance(raw_details, dict) else None
                    trace_id = (
                        str(error_obj.get("trace_id"))
                        if error_obj.get("trace_id") is not None
                        else None
                    )
        elif isinstance(parsed_json, dict) or isinstance(parsed_json, list):
            details = {"body": parsed_json}
        elif response.text:
            details = {"raw": response.text}

        kwargs = {
            "status_code": status,
            "code": code,
            "message": message,
            "details": details,
            "trace_id": trace_id,
            "request_id": request_id,
        }

        if status in (400, 422):
            raise ValidationError(**kwargs)
        if status == 401:
            raise AuthenticationError(**kwargs)
        if status == 403:
            if code == "BULK_LICENSE_NOT_ACCEPTED":
                raise BulkLicenseNotAcceptedError(**kwargs)
            raise PermissionDeniedError(**kwargs)
        if status == 404:
            raise NotFoundError(**kwargs)
        if status == 409:
            raise ConflictError(**kwargs)
        if status == 429:
            raise RateLimitError(
                **kwargs,
                retry_after=response.headers.get("Retry-After"),
                rate_limit_limit=response.headers.get("X-RateLimit-Limit"),
                rate_limit_remaining=response.headers.get("X-RateLimit-Remaining"),
                rate_limit_reset=response.headers.get("X-RateLimit-Reset"),
            )
        if status >= 500:
            raise ServerError(**kwargs)
        raise APIError(**kwargs)


def _sent_request_id(response: httpx.Response) -> str | None:
    """Return the X-Request-ID the SDK sent, for a response that did not echo it."""
    try:
        return response.request.headers.get("X-Request-ID")
    except RuntimeError:
        return None
