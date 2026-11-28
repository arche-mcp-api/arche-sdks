# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
"""The SDK names a public statement by its filing's accession, never by a version id."""

from __future__ import annotations

import inspect

import pytest
from pydantic import BaseModel

from arche_sdk.models import ai, bulk, companies, edgar, fundamentals, reconciliation, statements

_INTERNAL_IDENTIFIERS = (
    "statement_version_id",
    "version_sequence",
    "supersedes_id",
    "superseded_by_id",
    "duplicate_of_statement_version_id",
    "version_source",
    "normalized_payload_version",
    "strategy_id",
    "filing_id",
    "dq_run_id",
    "dq_rule_set_version",
    "dq_executed_at",
    "reconciliation_run_id",
    "reconciliation_executed_at",
    "provenance_id",
    "narrative_id",
    "cache_key_hash",
    "prompt_version",
    "model_version",
    "normalized_payload",
    "pointer_set",
    "source_taxonomy",
)


def _sdk_models() -> list[type[BaseModel]]:
    models: list[type[BaseModel]] = []
    for module in (ai, bulk, companies, edgar, fundamentals, reconciliation, statements):
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BaseModel) and obj.__module__ == module.__name__:
                models.append(obj)
    return models


@pytest.mark.parametrize("model", _sdk_models(), ids=lambda m: m.__name__)
def test_models_declare_no_internal_version_identifier(model: type[BaseModel]) -> None:
    leaked = [
        name
        for name in model.model_fields
        if any(internal in name for internal in _INTERNAL_IDENTIFIERS)
    ]
    assert leaked == []


def test_as_of_snapshot_declares_no_row_identifier() -> None:
    assert "snapshot_id" not in statements.EdgarFinancialsAsOf.model_fields
