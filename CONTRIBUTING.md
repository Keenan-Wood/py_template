# Contributing

Thanks for helping! This guide covers the setup and the conventions the checks expect.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and git, then:

```sh
uv sync               # .venv with Python and every dev tool, pinned by uv.lock
uv run prek install   # git hooks
uv run just check     # make sure everything passes before you start
```

## Workflow

1. Create a branch from `main`: `git switch -c short-description`.
2. Make the change, with tests. Run `just fmt` and `just check` until they pass.
3. Commit in small, focused steps. The hooks format and lint staged files; if they change
   something, `git add` it and commit again.
4. Open a pull request using the template. CI must pass (**CI passed**) before merging.
5. Add a line to [`CHANGELOG.md`](CHANGELOG.md) under **Unreleased** for anything users would
   notice.

## Conventions

- **Style:** Ruff decides formatting and import order. Don't hand-format; run `just fmt`.
  The line length is 100.
- **Types:** annotate everything in `src/` (Pyright strict). Prefer precise types:
  `Sequence[float]` over `list`, and avoid `Any`. Explain every `# pyright: ignore[...]` or
  `# noqa: ...` with a comment.
- **Docstrings:** Google style (`Args:`, `Returns:`, `Raises:`, `Examples:`) on public
  functions, classes and modules. `Examples` run as doctests, so keep them accurate.
- **Errors:** raise specific exceptions with messages that say what was expected. Don't use
  bare `except:`.
- **Logging:** library code uses `logging.getLogger(__name__)` and never configures logging
  or prints. Only entry points (scripts, the CLI) set up handlers.
- **Paths and I/O:** use `pathlib.Path`. Keep I/O at the edges and computation in pure
  functions that are easy to test.
- **Tests:** one test module per source module (`tests/test_<module>.py`). Use
  `pytest.mark.parametrize` for tables of cases, fixtures from `conftest.py`, and small data
  files in `tests/fixtures/`. Every bug fix comes with a test that fails without it.
- **Dependencies:** add with `uv add` (or `uv add --group <group>`) and commit `uv.lock`.
  Before adding a dependency, ask whether the standard library or an existing dependency can do
  the job.
- **Commits:** an imperative subject line under ~72 characters ("Add moving-average window
  validation"), and a body explaining *why* when it isn't obvious.
- **Decisions:** record significant technical decisions in [`docs/decisions/`](docs/decisions/).
<!-- [extra:release] -->

## Releasing

Maintainers release by bumping the version (`just bump patch|minor|major`), moving the
changelog's Unreleased notes under the new version, then committing and pushing a `vX.Y.Z` tag.
The release workflow publishes to PyPI. See the README's *Releasing* section.
<!-- [/extra:release] -->
