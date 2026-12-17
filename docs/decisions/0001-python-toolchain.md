# 0001: Use uv, Ruff, Pyright and pytest as the project toolchain

- Status: Accepted
- Date: 2026-12-16

## Context

The project needs reproducible environments on Windows and Linux. It needs fast feedback on
style and correctness, and one configuration shared by the editor, the git hooks and CI. Older
setups (pip with `requirements.txt`, setuptools, flake8, isort, Black, mypy) need many tools and
config files, and they don't lock dependencies across platforms.

## Decision

- **uv** manages Python versions, the virtual environment, dependencies (`pyproject.toml` and
  a cross-platform `uv.lock`) and builds (`uv_build`). Dev tools go in PEP 735 dependency
  groups.
- **Ruff** lints and formats, with an explicit rule selection.
- **Pyright** checks types: strict for package code, standard for tests and scripts.
- **pytest** with **pytest-cov** tests the code and measures coverage, with strict
  configuration and warnings treated as errors.
- **just** provides task shortcuts, and **prek** runs the git hooks. Both call the tools
  through `uv run`, so every path uses the locked versions.

## Alternatives considered

- **Poetry / PDM / Hatch:** capable, but slower than uv and not as complete. uv also installs
  Python itself.
- **mypy:** mature, but it doesn't match the VS Code (Pylance) experience, and it is slower.
- **basedpyright / ty / Pyrefly:** promising and faster or stricter, but they are a fork or
  still pre-1.0. We'll revisit them once they are stable.
- **Make / nox / poethepoet:** `make` isn't native on Windows; nox is heavier than this project
  needs; poethepoet is fine, but just recipes are easier to read and work in any repository.

## Consequences

- Contributors install only uv and git. Everything else comes from `uv.lock`.
- The lockfile must be committed and kept current. CI enforces this with `uv sync --locked`.
- Strict typing on `src/` adds some annotation work, which pays off in refactoring safety and
  editor support.
