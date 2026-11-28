# Copyright (c) 2026 Protos Systems LLC.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from pathlib import Path


def test_public_import_smoke() -> None:
    import arche_sdk
    from arche_sdk import ArcheClient
    from arche_sdk import errors as errors_module

    assert arche_sdk.__version__
    assert ArcheClient is not None
    assert errors_module.APIError is not None
    assert errors_module.ValidationError is not None


def test_py_typed_marker_is_present() -> None:
    """The PEP 561 marker must ship, or consumers see `Any` for everything."""
    import arche_sdk

    marker = Path(arche_sdk.__file__).parent / "py.typed"
    assert marker.is_file(), "py.typed is missing; consumer type checking silently degrades to Any"
