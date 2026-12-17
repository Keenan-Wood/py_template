# Agent guide

Instructions for AI coding agents (Claude Code, Codex, Copilot, ...) working in this repository.
Human contributors: see `CONTRIBUTING.md`.

## Project

Template Project: A short description of the project.
Python 3.13+, src layout (`src/template_project/`), managed with uv.

## Commands

Run everything through uv; never call `pip`, and never activate or modify `.venv` by hand.

- `uv sync`: install or update the environment from `uv.lock`
- `uv run just check`: **run before declaring any task done** (lint, type check, tests with
  coverage)
- `uv run just fmt`: format and auto-fix
- `uv run just test -k <pattern>`: focused tests
- `uv add <pkg>` / `uv add --group <group> <pkg>`: add dependencies (never edit `uv.lock`)

## Rules

- New or changed behavior needs tests in `tests/` (pytest, `parametrize` for case tables).
  Keep coverage at or above the `fail_under` threshold in `pyproject.toml`.
- `src/` must pass Pyright **strict**: annotate everything, no implicit `Any`. Don't add
  `# type: ignore` or `# pyright: ignore` without a specific rule name and a reason.
- Google-style docstrings on public APIs. Their `Examples:` run as doctests.
- Ruff config is in `pyproject.toml`. Fix the code rather than adding `noqa`, unless the rule
  is truly wrong for that line.
- Don't commit or read large files in `data/` or `results/`; they are git-ignored on purpose.
- Keep changes focused. Update `CHANGELOG.md` (Unreleased) for user-visible changes, and the
  README when commands or setup change.
<!-- [template] -->

## Template repository

This repository is also a project template:

- `scaffold/new_project.py` generates projects. `scaffold/manifest.toml` maps optional extras
  to their files.
- Lines between `[extra:NAME]` / `[not-extra:NAME]` / `[template]` comment markers are kept or
  dropped by the generator. Keep the markers balanced, one per line, and never nested.
- After changing the template, run `uv run just test-template` as well as `uv run just check`.
<!-- [/template] -->
