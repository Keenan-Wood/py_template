# Project task runner: https://just.systems
# Run `just` to list recipes. Every recipe goes through `uv run`, so the tool versions always
# come from uv.lock. `just` is installed with the dev group (`uv run just ...`), or globally
# with `uv tool install rust-just`. Python-based tools run as `python -m <tool>`: on Windows,
# Smart App Control can block the per-venv launcher .exe files, but never python.exe itself.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List available recipes
default:
    @just --list --unsorted

# Create or update .venv from uv.lock
sync:
    uv sync

# Format code and apply safe lint fixes
fmt:
    uv run ruff format .
    uv run ruff check --fix .

# Lint and check formatting without changing files
lint:
    uv run ruff check .
    uv run ruff format --check .

# Type-check with pyright
typecheck:
    uv run python -m pyright

# Run tests, e.g. `just test -k average -x`
test *args:
    uv run python -m pytest {{ args }}

# Run tests with coverage (fails under the threshold set in pyproject.toml)
cov *args:
    uv run python -m pytest --cov --cov-report=term-missing --cov-report=xml --cov-report=html {{ args }}

# Everything CI checks: lint, type check, tests with coverage
check: lint typecheck cov

# Run every git hook against all files
hooks:
    uv run prek run --all-files

# Audit GitHub Actions workflows for security problems
audit:
    uv run zizmor --offline .github

# Upgrade all dependencies to the newest allowed versions
upgrade:
    uv lock --upgrade
    uv sync

# Update the pinned versions of the remote git hooks
update-hooks:
    uv run prek auto-update

# Build the sdist and wheel into dist/
build:
    uv build

# Remove caches and build artifacts
[unix]
clean:
    @rm -rf .pytest_cache .ruff_cache htmlcov dist site .coverage coverage.xml

# Remove caches and build artifacts
[windows]
clean:
    @foreach ($p in '.pytest_cache', '.ruff_cache', 'htmlcov', 'dist', 'site', '.coverage', 'coverage.xml') { if (Test-Path $p) { Remove-Item -Recurse -Force $p } }
# [extra:docs]

# Serve the documentation site with live reload
docs:
    uv run --group docs zensical serve

# Build the documentation site into site/ (warnings are errors)
docs-build:
    uv run --group docs zensical build --clean --strict
# [/extra:docs]
# [extra:notebooks]

# Open JupyterLab on notebooks/ (installed on demand, not a project dependency)
lab:
    uv run --with jupyterlab jupyter lab --notebook-dir notebooks
# [/extra:notebooks]
# [extra:release]

# Bump the version in pyproject.toml: just bump patch|minor|major
bump part:
    uv version --bump {{ part }}
# [/extra:release]
# [template]

# Generate a new project from this template, e.g. `just new ../my-project --with cli`
new dest *args:
    uv run scaffold/new_project.py "{{ dest }}" {{ args }}

# Run the template generator's own tests
test-template *args:
    uv run python -m pytest scaffold/tests {{ args }}
# [/template]
