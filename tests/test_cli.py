"""Tests for the command-line interface."""

import subprocess
import sys
from importlib.metadata import metadata

import pytest

from template_project import __version__
from template_project.cli import build_parser, main


def test_prints_moving_average(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["1", "2", "3", "4", "--window", "2"]) == 0
    assert capsys.readouterr().out.strip() == "1.5 2.5 3.5"


def test_bad_window_exits_with_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["1", "2", "--window", "5"]) == 2
    assert "window must be between" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_parser_uses_package_description() -> None:
    # Compare the parser itself, not --help output: argparse wraps help text to the terminal
    # width and may break lines at hyphens.
    assert build_parser().description == metadata("template-project")["Summary"]


def test_help_exits_cleanly(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Python 3.14+ colors argparse help when FORCE_COLOR is set (as in CI); ask for plain text.
    monkeypatch.setenv("PYTHON_COLORS", "0")
    with pytest.raises(SystemExit) as excinfo:
        main(["--help"])
    assert excinfo.value.code == 0
    assert "usage: template-project" in capsys.readouterr().out


def test_runs_as_module() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "template_project", "2", "4", "-w", "2"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "3"
