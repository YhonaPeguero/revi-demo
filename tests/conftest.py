from pathlib import Path

import pytest

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.fixture
def eett_cumple() -> str:
    return (SAMPLES / "eett_cumple.md").read_text(encoding="utf-8")


@pytest.fixture
def eett_no_cumple() -> str:
    return (SAMPLES / "eett_no_cumple.md").read_text(encoding="utf-8")
