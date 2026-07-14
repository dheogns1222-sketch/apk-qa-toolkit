"""공용 pytest 픽스처."""

from __future__ import annotations

from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def manifest_v1() -> Path:
    return EXAMPLES_DIR / "AndroidManifest_v1.xml"


@pytest.fixture
def manifest_v2() -> Path:
    return EXAMPLES_DIR / "AndroidManifest_v2.xml"
