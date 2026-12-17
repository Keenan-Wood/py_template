"""Tests for template_project.example. Replace them along with the example module."""

import csv
from pathlib import Path

import pytest

from template_project.example import moving_average


@pytest.mark.parametrize(
    ("values", "window", "expected"),
    [
        ([1.0, 2.0, 3.0], 1, [1.0, 2.0, 3.0]),
        ([1.0, 2.0, 3.0, 4.0], 2, [1.5, 2.5, 3.5]),
        ([1.0, 2.0, 3.0], 3, [2.0]),
        ([0.1, 0.2, 0.3], 3, [0.2]),
    ],
)
def test_moving_average(values: list[float], window: int, expected: list[float]) -> None:
    assert moving_average(values, window) == pytest.approx(expected)


@pytest.mark.parametrize("window", [0, -1, 4])
def test_moving_average_rejects_bad_window(window: int) -> None:
    with pytest.raises(ValueError, match="window must be between 1 and 3"):
        moving_average([1.0, 2.0, 3.0], window)


def test_moving_average_on_fixture_file(fixtures_dir: Path) -> None:
    with (fixtures_dir / "series.csv").open(newline="") as f:
        values = [float(row["value"]) for row in csv.DictReader(f)]

    assert moving_average(values, window=3) == pytest.approx([4.0, 6.0, 8.0, 9.0])
