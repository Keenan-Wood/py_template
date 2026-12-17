# Template Project

[![CI](https://github.com/your-github-username/template-project/actions/workflows/ci.yml/badge.svg)](https://github.com/your-github-username/template-project/actions/workflows/ci.yml)
<!-- [extra:docs] -->
[![Docs](https://github.com/your-github-username/template-project/actions/workflows/docs.yml/badge.svg)](https://your-github-username.github.io/template-project/)
<!-- [/extra:docs] -->

A short description of the project.

<!-- [template] -->
> [!NOTE]
> **This repository is a project template.** It is a complete, working Python project, and
> it also contains a generator that turns it into *your* project. The generator renames
> everything, fills in your details, and leaves out the optional extras you don't ask for.
> Everything below "Using this template" is the README that generated projects start with.

## Using this template

### Option A: generate from a local clone (recommended)

```sh
git clone https://github.com/your-github-username/template-project.git python-template
cd python-template
uv run scaffold/new_project.py ../my-project --with notebooks --description "What it does."
```

This creates `../my-project/` with the package `my_project`. It initializes git with
everything staged but not committed, creates `uv.lock` and `.venv`, and installs the git hooks.
Then run:

```sh
cd ../my-project
uv run just check
git commit -m "Initial commit from template"
```

### Option B: GitHub's "Use this template" button

Mark this repository as a template (Settings → General → **Template repository**). Then click
**Use this template** to create the new repository, clone it, and rewrite the clone in place:

```sh
uv run scaffold/new_project.py --in-place --name my-project --with cli
git commit -m "Initialize project from template"
git push
```

### Optional extras

Every extra is **left out unless you ask for it**. Pass `--with NAME ...` or `--with all`, or list
the extras in a spec file.

| Extra       | Adds                                                                                      |
| ----------- | ----------------------------------------------------------------------------------------- |
| `notebooks` | `notebooks/`, an `ipykernel` dependency group, and a hook that strips notebook outputs on commit |
| `docs`      | Documentation website (Zensical with a mkdocstrings API reference), deployed to GitHub Pages |
| `cli`       | A console command (`argparse`), `python -m` support, and tests                            |
| `release`   | A tag-triggered workflow that publishes to PyPI with Trusted Publishing (no tokens)        |

### Generator options

```text
uv run scaffold/new_project.py DEST [--with EXTRA ... | --with all] [--spec FILE]
    [--name NAME] [--package PKG] [--title TITLE] [--description TEXT]
    [--author NAME] [--email EMAIL] [--github-owner OWNER]
    [--no-git] [--no-sync] [--dry-run] [--list-extras]
```

- Values are resolved in this order: **flags, then spec file, then `git config` (author and
  email), then placeholders.** The generator warns you about any placeholder it leaves in place.
- `--spec` reads the same settings from a TOML file. See
  [`scaffold/project-spec.example.toml`](scaffold/project-spec.example.toml).
- `--dry-run` shows the files that would be written. `--list-extras` describes each extra.
- The name is normalized the way PyPI does it (`My_Tool` → `my-tool`). The import package is
  derived from it (`my_tool`). Names that clash with the standard library are refused.
- `just new ../my-project --with cli` is shorthand for the same command.

### Maintaining the template

- **What gets copied:** every file that git tracks or would track, so ignored files such as
  `.venv/` and data never leak. Files listed in
  [`scaffold/manifest.toml`](scaffold/manifest.toml) are left out: the template-only machinery
  (`scaffold/`, `.github/workflows/template.yml`) and the files of extras that weren't selected.
  `uv.lock` is regenerated instead of copied.
- **Extra-specific lines in shared files** sit between comment markers. The generator keeps or
  drops each block and always removes the marker lines:
  - `# [extra:NAME]` … `# [/extra:NAME]`: kept only when the extra is selected.
  - `# [not-extra:NAME]` … `# [/not-extra:NAME]`: kept only when it is *not* selected.
  - `# [template]` … `# [/template]`: never copied.

  Markdown uses `<!-- [extra:NAME] -->`, and JSONC uses `// [extra:NAME]`. Blocks can't nest.
- **Renaming:** whole-word occurrences of `template_project`, `template-project` and
  `Template Project` are replaced, along with the placeholders (`Your Name`, `you@example.com`,
  `your-github-username`, and the default description).
- **Tests:** `just test-template` runs the generator's own tests. The **Template** workflow
  generates projects with no extras and with all extras on Linux and Windows, then runs each
  project's full checks.
<!-- [/template] -->

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.6 or newer. uv installs
  the right Python version (3.13+) for you.
- [git](https://git-scm.com/)
- Optional: [just](https://just.systems) on your PATH, so you can type `just check` instead of
  `uv run just check`. Install it once with `uv tool install rust-just`.

## Quick start

```sh
git clone https://github.com/your-github-username/template-project.git
cd template-project
uv sync                  # create .venv with Python and every dev tool, pinned by uv.lock
uv run prek install      # install git hooks (format + lint on each commit)
uv run just check        # lint, type check, and tests with coverage
```

Open the folder in VS Code and accept the recommended extensions. The editor picks up `.venv`,
formats with Ruff on save, and type-checks with the same settings as CI.

## Project layout

```text
├── src/template_project/   the package (src layout: tests run against the installed code)
│   ├── __init__.py          exposes __version__
│   ├── example.py           example module; replace with your own
│   └── py.typed             marks the package as typed for downstream users
├── tests/                   pytest tests; shared fixtures in conftest.py, test data in fixtures/
├── data/                    datasets, git-ignored (raw/, interim/, processed/, external/)
├── results/                 generated figures, tables and model outputs, git-ignored
├── scripts/                 one-off and pipeline scripts that use the package
├── docs/                    project documentation (development guide, decision records)
├── .github/                 CI workflows, Dependabot, issue and pull-request templates
├── pyproject.toml           metadata, dependencies, and every tool's configuration
├── uv.lock                  exact, cross-platform dependency pins (commit it; never edit by hand)
├── justfile                 task shortcuts (`just` lists them)
└── .pre-commit-config.yaml  git hooks
```

## Tools

| Tool | Role | Configured in |
| ---- | ---- | ------------- |
| [uv](https://docs.astral.sh/uv/) | Installs Python, manages `.venv`, resolves and locks dependencies, builds the package | `pyproject.toml` (`[project]`, `[dependency-groups]`, `[tool.uv]`), `uv.lock`, `.python-version` |
| [Ruff](https://docs.astral.sh/ruff/) | Linter and formatter (replaces flake8, isort, Black, pyupgrade) | `[tool.ruff]` |
| [Pyright](https://microsoft.github.io/pyright/) | Static type checker: strict on `src/`, standard elsewhere. Same engine as VS Code's Pylance | `[tool.pyright]` |
| [pytest](https://docs.pytest.org/) | Test runner, including the examples in docstrings (doctests) | `[tool.pytest]` |
| [pytest-cov](https://pytest-cov.readthedocs.io/) / coverage.py | Measures test coverage (branches included); fails below 80% | `[tool.coverage.*]` |
| [just](https://just.systems) | Task runner: short, cross-platform names for common commands | `justfile` |
| [prek](https://github.com/j178/prek) | Runs the git hooks (a faster, compatible replacement for pre-commit) | `.pre-commit-config.yaml` |
| [zizmor](https://docs.zizmor.sh/) | Security audit of the GitHub Actions workflows | — |
| GitHub Actions and Dependabot | CI on every push and pull request; weekly grouped dependency updates | `.github/` |

All of these tools are dev dependencies pinned in `uv.lock`, so your machine, the git hooks
and CI run the exact same versions.

## Everyday commands

| Command | What it does |
| ------- | ------------ |
| `just` | List all recipes |
| `just sync` | Create or update `.venv` from `uv.lock` |
| `just fmt` | Format code and apply safe lint fixes |
| `just lint` | Lint and check formatting, without changing anything |
| `just typecheck` | Run Pyright |
| `just test [ARGS]` | Run pytest, e.g. `just test -k average -x` |
| `just cov [ARGS]` | Run tests with coverage (terminal, `coverage.xml`, and `htmlcov/index.html`) |
| `just check` | **Everything CI checks**: lint, type check, tests with coverage |
| `just hooks` | Run every git hook on all files |
| `just audit` | Audit the GitHub Actions workflows |
| `just upgrade` | Upgrade all dependencies within their allowed ranges |
| `just build` | Build the sdist and wheel into `dist/` |
| `just clean` | Delete caches and build output |

Prefer running tools directly? Every recipe is a plain `uv run ...` command, which you can read
in the `justfile`.

## Development workflow

1. **Branch:** `git switch -c short-description`
2. **Write code and tests together.** Put new logic in `src/template_project/` and tests in
   `tests/test_<module>.py`.
3. **Check locally:** run `just fmt`, then `just check`.
4. **Commit.** The hooks run Ruff and the hygiene checks (trailing whitespace, YAML/TOML
   syntax, large files, `uv.lock` up to date). If a hook changes a file, the commit stops: review
   the change, `git add` it, and commit again. If a hook fails, fix what it reports and commit
   again. VS Code's commit error popup shows only the *first* line of hook output (usually a
   check that passed), so click **Show Command Output**, or run `just hooks`, to see which hook
   failed.
5. **Push and open a pull request.** CI runs lint, type checking, the workflow audit and the
   hooks. It also runs the tests on Linux (Python 3.13, 3.14, 3.15) and Windows. Merge once
   **CI passed** is green.
6. **Record user-visible changes** in [`CHANGELOG.md`](CHANGELOG.md) under *Unreleased*.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for conventions, and the
[development guide](docs/development.md) for the reasoning behind each choice and how to adapt
it.

## Managing dependencies

```sh
uv add numpy                       # runtime dependency: pyproject.toml + uv.lock
uv add --group test hypothesis     # dev-only dependency in a dependency group
uv remove numpy
uv lock --upgrade-package numpy    # upgrade one package
just upgrade                       # upgrade everything
```

- `pyproject.toml` holds the **allowed ranges**, and `uv.lock` holds the **exact versions**.
  Commit both. CI installs with `uv sync --locked`, which fails if the lockfile is stale.
- Dev tools live in [dependency groups](https://peps.python.org/pep-0735/) (`dev`, `test`,
  `lint`), which are never part of the published package.
- Dependabot opens one grouped pull request a week. It skips releases younger than 7 days, as a
  buffer against compromised packages.

## Testing

- `tests/` mirrors `src/`. Shared fixtures live in `tests/conftest.py`, and small test-data
  files live in `tests/fixtures/`.
- `Examples` sections in docstrings run as doctests, so documented examples stay correct.
- Warnings are turned into errors, so deprecations surface early. Silence a specific warning
  with an `ignore::...` entry in `[tool.pytest] filterwarnings`.
- Unknown markers, misspelled config keys and passing `xfail` tests are errors (`strict = true`).
  Use `@pytest.mark.slow` and `@pytest.mark.integration`, and deselect them with
  `just test -m "not slow"`.
- Coverage is not collected by plain `just test`, so debugger breakpoints keep working. Run
  `just cov` to measure it.

## Type checking

Code in `src/` must pass Pyright's **strict** mode, so every function needs full annotations.
Tests and scripts use **standard** mode. To silence a single finding, use
`# pyright: ignore[ruleName]` with a comment explaining why. If a library ships without type
information, look for a `types-<name>` or `<name>-stubs` package and add it with
`uv add --group lint`.

## Data and results

`data/` and `results/` are **ignored by git**; only their folder structure and READMEs are
committed. Treat `data/raw/` as read-only, and regenerate everything else from code. See
[`data/README.md`](data/README.md) for the conventions and options for versioning large data.

## Continuous integration

| Workflow | Runs on | What it does |
| -------- | ------- | ------------ |
| `ci.yml` | Pushes to `main` and pull requests | Lint, type check, workflow audit, hooks; tests on a Python and OS matrix |
| `dependabot.yml` | Weekly | Grouped update pull requests for Python dependencies and GitHub Actions |

Actions are pinned to full commit SHAs, which Dependabot updates. Jobs get a read-only token and
don't keep git credentials. In branch protection, require the single **CI passed** check. Its
name stays the same however the test matrix changes.
<!-- [extra:cli] -->

## Command-line interface

The package installs a `template-project` command, defined in
`src/template_project/cli.py` and registered under `[project.scripts]`:

```sh
uv run template-project 1 2 3 4 --window 2      # -> 1.5 2.5 3.5
uv run python -m template_project --help        # same entry point, via __main__.py
```

`main(argv)` returns an exit code instead of exiting, which makes it easy to test (see
`tests/test_cli.py`). `-v`/`-vv` turn on info/debug logging.
<!-- [/extra:cli] -->
<!-- [extra:notebooks] -->

## Notebooks

Exploratory notebooks live in `notebooks/`. Notebook support (`ipykernel`, `nbstripout`) is
installed by `uv sync`. Open a notebook in VS Code and pick the `.venv` kernel, or run
`just lab` for JupyterLab, which is installed on demand rather than as a project dependency.

- **Outputs are stripped on commit**, so diffs stay readable and data doesn't end up in git.
- Ruff lints and formats notebooks too.
- Import reusable code from the package instead of copying it between notebooks. See
  [`notebooks/README.md`](notebooks/README.md).
<!-- [/extra:notebooks] -->
<!-- [extra:docs] -->

## Documentation

The documentation site is built with [Zensical](https://zensical.org/) from the Markdown in
`docs/`. The API reference is generated from docstrings by
[mkdocstrings](https://mkdocstrings.github.io/).

```sh
just docs          # live-reloading preview at http://localhost:8000
just docs-build    # build into site/ (warnings are errors, as in CI)
```

`docs.yml` builds the site on every pull request and deploys it to GitHub Pages from `main`.
One-time setup: Settings → Pages → Source: **GitHub Actions**.
<!-- [/extra:docs] -->
<!-- [not-extra:docs] -->

## Documentation

Project documentation is plain Markdown in [`docs/`](docs/), rendered directly by GitHub.
Docstrings follow the Google style, so the project can grow into a generated API reference
later.
<!-- [/not-extra:docs] -->
<!-- [extra:release] -->

## Releasing

Versions follow [Semantic Versioning](https://semver.org/). The version lives in
`pyproject.toml`, and the package reads it at runtime (`template_project.__version__`).

```sh
just bump minor                    # or patch / major: updates pyproject.toml and uv.lock
# move the Unreleased notes in CHANGELOG.md under the new version, then:
git commit -am "Release v$(uv version --short)"
git tag "v$(uv version --short)"
git push --follow-tags
```

Pushing the tag runs `release.yml`, which checks that the tag matches the version, runs every
check, builds, and publishes to PyPI with
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/). One-time setup is described at
the top of `.github/workflows/release.yml`.
<!-- [/extra:release] -->

## Citation

If you use this project in your work, please cite it. GitHub's **Cite this repository** button
reads [`CITATION.cff`](CITATION.cff).

## License

[MIT](LICENSE)
