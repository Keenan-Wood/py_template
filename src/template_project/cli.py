"""Command-line interface: ``template-project`` or ``python -m template_project``."""

import argparse
import logging
import sys
from collections.abc import Sequence
from importlib.metadata import metadata

from template_project import __version__
from template_project.example import moving_average

logger = logging.getLogger(__name__)

_LOG_LEVELS = (logging.WARNING, logging.INFO, logging.DEBUG)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (kept separate so tests and docs can inspect it)."""
    parser = argparse.ArgumentParser(
        prog="template-project",
        # Read from the installed package's metadata, so the description lives only in
        # pyproject.toml.
        description=metadata("template-project")["Summary"],
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="show more log output (-v for info, -vv for debug)",
    )
    parser.add_argument("values", nargs="+", type=float, help="numbers to average")
    parser.add_argument(
        "-w", "--window", type=int, default=3, help="points per average (default: %(default)s)"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the process exit code."""
    args = build_parser().parse_args(argv)
    verbosity: int = args.verbose
    logging.basicConfig(
        level=_LOG_LEVELS[min(verbosity, len(_LOG_LEVELS) - 1)],
        format="%(levelname)s %(name)s: %(message)s",
    )

    values: list[float] = args.values
    window: int = args.window
    logger.info("averaging %d values with window %d", len(values), window)
    try:
        averages = moving_average(values, window)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(" ".join(f"{x:g}" for x in averages))
    return 0
