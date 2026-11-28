# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""Replay token resource client."""

from __future__ import annotations

from urllib.parse import quote

from arche_sdk.envelopes import SuccessEnvelope
from arche_sdk.models.as_of import QueryReplay, QueryVerification
from arche_sdk.request_options import RequestOptions
from arche_sdk.resources._base import BaseResource


def _token_path(replay_token: str) -> str:
    if not replay_token.strip():
        raise ValueError("replay_token must be non-empty")
    return quote(replay_token.strip(), safe="")


class QueryClient(BaseResource):
    """Client for replaying and verifying a query by its replay token."""

    def verify(
        self, replay_token: str, *, options: RequestOptions | None = None
    ) -> QueryVerification:
        return self.verify_raw(replay_token, options=options).data

    def verify_raw(
        self, replay_token: str, *, options: RequestOptions | None = None
    ) -> SuccessEnvelope[QueryVerification]:
        payload = self._get_json(f"/v1/query/verify/{_token_path(replay_token)}", options=options)
        return self._parse_success(payload, QueryVerification)

    def replay(self, replay_token: str, *, options: RequestOptions | None = None) -> QueryReplay:
        return self.replay_raw(replay_token, options=options).data

    def replay_raw(
        self, replay_token: str, *, options: RequestOptions | None = None
    ) -> SuccessEnvelope[QueryReplay]:
        payload = self._get_json(f"/v1/query/replay/{_token_path(replay_token)}", options=options)
        return self._parse_success(payload, QueryReplay)
