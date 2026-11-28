# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Root client for Arche Python SDK."""

from __future__ import annotations

import httpx

from arche_sdk.config import SDKConfig
from arche_sdk.resources.as_of import AsOfClient
from arche_sdk.resources.bulk import BulkClient
from arche_sdk.resources.companies import CompaniesClient
from arche_sdk.resources.filings import FilingsClient
from arche_sdk.resources.narratives import NarrativesClient
from arche_sdk.resources.query import QueryClient
from arche_sdk.resources.statements import StatementsClient
from arche_sdk.transport import HTTPTransport


class ArcheClient:
    """Synchronous Arche client.

    Args:
        api_key: Optional API key for `X-Api-Key` authentication.
        bearer_token: Optional bearer token for `Authorization` authentication.
        base_url: Base API URL.
        timeout_seconds: Default request timeout in seconds.
        user_agent: Optional custom user-agent header.
        http_client: Optional preconfigured `httpx.Client`.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        bearer_token: str | None = None,
        base_url: str = "https://api.arche.fi",
        timeout_seconds: float = 30.0,
        user_agent: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._config = SDKConfig(
            api_key=api_key,
            bearer_token=bearer_token,
            base_url=base_url,
            timeout_seconds=timeout_seconds,
            user_agent=user_agent,
        )
        self._transport = HTTPTransport(self._config, http_client=http_client)

        self.companies = CompaniesClient(self._transport)
        self.filings = FilingsClient(self._transport)
        self.statements = StatementsClient(self._transport)
        self.narratives = NarrativesClient(self._transport)
        self.bulk = BulkClient(self._transport)
        self.as_of = AsOfClient(self._transport)
        self.query = QueryClient(self._transport)

    def close(self) -> None:
        """Close underlying HTTP transport resources."""
        self._transport.close()

    def __enter__(self) -> ArcheClient:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()
