# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations


def test_fundamentals_alias_exports() -> None:
    from arche_sdk.models.fundamentals import (
        EdgarDerivedMetricsCatalog,
        EdgarDerivedMetricsTimeSeries,
    )

    assert EdgarDerivedMetricsCatalog is not None
    assert EdgarDerivedMetricsTimeSeries is not None
