# Development guide

This guide explains how the project is set up, why each choice was made, and how to change
it. For the day-to-day commands, see the README.

## Environment

- **uv owns the environment.** `uv sync` creates `.venv/` using the Python version in
  `.python-version` (the minimum supported version, so you can't accidentally depend on newer
  features). It installs the package in editable mode plus the default dependency groups.
  `uv run <cmd>` syncs first, so commands always see the locked dependencies. You never need to
  activate the venv, but you can (`.venv\Scripts\activate` on Windows,
  `source .venv/bin/activate` elsewhere).
- **Testing on another Python version:** `uv run --isolated --python 3.15 python -m pytest`.
  uv downloads the interpreter if needed and runs in a temporary environment, leaving `.venv`
  untouched. Without `--isolated`, uv would rebuild `.venv` on that version.
- **src layout:** the package lives in `src/template_project/`, so neither tests nor scripts can
  import it by accident from the working directory. They always exercise the installed
  package, the same way users will.

## Why these tools

| Choice | Reason |
| ------ | ------ |
| uv, `pyproject.toml`, `uv.lock` | One fast tool for Python installs, environments, locking and building, configured by Python packaging standards (PEP 621, 735, 639). The lockfile works across platforms, so Windows and Linux CI resolve identically. |
| `uv_build` backend | uv's own build backend: no configuration needed for a src layout, and fast. |
| Dependency groups (PEP 735) instead of `[project.optional-dependencies]` | Dev tools never leak into the published package's metadata. Groups can include each other. |
| Ruff | One fast tool for linting and formatting. The rule set is explicit (`select`), so upgrading Ruff never silently changes what is checked. |
| Pyright (strict on `src/`) | The same engine as VS Code's Pylance, so editor and CI agree. Strict mode on package code catches missing annotations and `Any` leaks, while tests stay in standard mode to avoid annotation busywork. |
| pytest 9 native TOML config with `strict = true` | Typos in config or marker names fail loudly instead of being silently ignored. |
| Coverage only via `just cov` | Measuring coverage on every run interferes with debuggers, so the plain test run stays fast and debuggable. CI enforces the threshold. |
| just | Short names for commands that work the same on Windows (PowerShell) and Unix. `make` isn't available on Windows by default. |
| prek for git hooks | A fast, compatible replacement for pre-commit. The Ruff hooks call `uv run`, so hook, editor and CI share one Ruff version from `uv.lock`. |
| SHA-pinned actions, least-privilege tokens, zizmor | Tags on third-party actions can be moved by an attacker, but commit SHAs can't. zizmor catches common workflow vulnerabilities. |
| Dependabot with a 7-day cooldown | Grouped weekly updates keep the noise low. The cooldown avoids adopting a release in the window when compromised versions are usually discovered. |
| `.gitattributes` with `eol=lf` | The same bytes on every OS, so Windows checkouts don't produce whole-file diffs or hook churn. |

## Configuration reference

Everything except git hooks, tasks and editor settings is configured in `pyproject.toml`.

### Changing the minimum Python version

Update all of these together:

1. `[project] requires-python` and the `Programming Language :: Python :: 3.x` classifiers.
2. `.python-version` (the development interpreter, so set it to the new minimum).
3. `[tool.pyright] pythonVersion`.
4. The `python-version` matrix in `.github/workflows/ci.yml`.

Ruff infers its target version from `requires-python`. Afterwards, run `uv lock` and
`just fmt`; Ruff's `UP` rules upgrade any syntax that is now outdated.

### Adjusting strictness

- **Lint rules:** add codes to `[tool.ruff.lint] select`, or silence them with `ignore` (whole
  project) or `per-file-ignores`. For a single line, use `# noqa: CODE` with a reason. Browse
  the [rule list](https://docs.astral.sh/ruff/rules/) before enabling a whole family.
- **Docstring rules:** add `"D"` to `select` and set `[tool.ruff.lint.pydocstyle] convention =
  "google"` to enforce docstrings on public code.
- **Type checking:** `strict = ["src"]` lists the paths held to strict mode. Remove an entry to
  relax it, or add `"tests"` to tighten it. Rules can be tuned one at a time, for example
  `reportMissingTypeStubs = false`.
- **Coverage threshold:** `[tool.coverage.report] fail_under`.
- **Warnings as errors:** `[tool.pytest] filterwarnings`. Add entries such as
  `"ignore::DeprecationWarning:some_library.*"` for third-party noise you can't fix.

### Git hooks

`uv run prek install` installs them into `.git/hooks/`, once per clone. The hooks:

- run Ruff (check with safe fixes, then format) on Python files and notebooks;
- keep `uv.lock` in step with `pyproject.toml`;
- fix trailing whitespace, final newlines and CRLF line endings;
- validate YAML and TOML syntax;
- block merge-conflict markers and files over 1 MB.
<!-- [extra:notebooks] -->

They also strip notebook outputs.
<!-- [/extra:notebooks] -->

Pyright is not a hook because it is too slow to run on every commit; the editor and CI run it.
`just update-hooks` bumps the remote hook versions. Bypassing the hooks with
`git commit --no-verify` is possible, but CI runs the same checks.

## First-time GitHub setup

1. Create an empty repository named `template-project` under `your-github-username`, then push:
   `git remote add origin https://github.com/your-github-username/template-project.git`, followed by
   `git push -u origin main`.
2. **Branch protection** (Settings → Rules → Rulesets → New branch ruleset, targeting `main`):
   require a pull request and the status check **CI passed**.
3. **Security** (Settings → Advanced Security): enable Dependabot alerts and security updates.
   Version updates are already configured in `.github/dependabot.yml`.
4. **Actions** (Settings → Actions → General): set *Workflow permissions* to read-only. The
   workflows request any extra permissions they need themselves.
<!-- [extra:docs] -->
5. **Pages** (Settings → Pages): set *Source* to **GitHub Actions**. The next push to `main`
   publishes the docs.
<!-- [/extra:docs] -->
<!-- [extra:release] -->
6. **PyPI publishing:** on PyPI, add a (pending) trusted publisher for this repository with
   workflow `release.yml` and environment `pypi`. Then create the `pypi` environment in
   Settings → Environments, optionally requiring reviewers so every release needs approval.
<!-- [/extra:release] -->

## Optional hardening (not enabled by default)

| Addition | When it's worth it |
| -------- | ------------------ |
| macOS in the CI matrix | You ship platform-specific code. macOS runners use ~10× the private-repo minutes. |
| A lowest-direct resolution job (`uv sync --resolution lowest-direct`) | You publish a library and want to prove your lower version bounds actually work. |
| `[tool.uv] exclude-newer = "7 days"` | You want the 7-day supply-chain buffer for local `uv lock` too, not just for Dependabot. |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Property-based tests for numerical or parsing code with large input spaces. |
| [pytest-xdist](https://pytest-xdist.readthedocs.io/) | The suite gets slow (`just test -n auto`). |
| basedpyright or ty | You want stricter checks or a faster checker. Both read similar configuration. |
| A dev container | Collaborators need an identical, zero-setup environment. |

## Troubleshooting

- **`uv sync --locked` fails in CI with "lockfile needs to be updated":** run `uv lock`, then
  commit `uv.lock`. The `uv-lock` hook normally catches this.
- **The editor can't resolve imports:** select the `.venv` interpreter (VS Code: *Python: Select
  Interpreter*), then run `uv sync`.
- **A commit is blocked, but the message shows a hook that "Passed":** VS Code's error popup
  shows only the first line of the hooks' output, and the first hook is the large-file check.
  Click **Show Command Output** (or run `just hooks`) to see the hook that actually failed,
  usually `ruff check`.
- **A hook keeps modifying files:** run `just fmt`, then `git add`, then commit again. Line-ending
  churn on Windows means `.gitattributes` wasn't applied; run `git add --renormalize .` once.
- **"An Application Control policy has blocked this file" (os error 4551) on Windows:**
  Smart App Control blocks unfamiliar `.exe` files, including the launchers uv creates in
  `.venv\Scripts\`. The recipes and hooks already run Python tools as `python -m <tool>`;
  do the same for any tool you run by hand (`uv run python -m pytest`).
- **`just` is not found:** use `uv run just ...`, or install it globally with
  `uv tool install rust-just`.
- **On Windows, `just` recipes run in PowerShell** (set in the `justfile`), so recipes stick to
  plain `uv run ...` commands that behave the same in every shell.
