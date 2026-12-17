"""Shared pytest fixtures. Every test module can use these without importing them."""

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    """Directory of small, committed data files used by tests."""
    return FIXTURES_DIR
