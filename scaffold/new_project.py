#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Create a new project from this template.

Copies the template into a new directory, or rewrites a fresh clone in place. It renames the
package, fills in your details, and leaves out every optional extra you don't ask for.

Examples:
    uv run scaffold/new_project.py ../my-project
    uv run scaffold/new_project.py ../my-project --with cli notebooks --description "..."
    uv run scaffold/new_project.py ../my-project --spec my-spec.toml
    uv run scaffold/new_project.py --in-place --name my-project   # after "Use this template"
    uv run scaffold/new_project.py --list-extras

Only the standard library is used, so the script runs anywhere uv (or Python 3.13+) does.
"""

import argparse
import datetime as dt
import json
import keyword
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCAFFOLD_DIR = Path(__file__).resolve().parent
TEMPLATE_ROOT = SCAFFOLD_DIR.parent
MANIFEST_PATH = SCAFFOLD_DIR / "manifest.toml"

# Identifiers in the template that every generated project replaces.
TEMPLATE_NAME = "template-project"
TEMPLATE_PACKAGE = "template_project"
TEMPLATE_TITLE = "Template Project"
PLACEHOLDER_DESCRIPTION = "A short description of the project."
PLACEHOLDER_AUTHOR = "Your Name"
PLACEHOLDER_EMAIL = "you@example.com"
PLACEHOLDER_OWNER = "your-github-username"

ALL_EXTRAS = "all"
SPEC_KEYS = frozenset(
    {"name", "package", "title", "description", "author", "email", "github_owner", "extras"}
    | {"git", "sync"}
)

MARKER_RE = re.compile(
    r"""^[ \t]*(?:\#|//|<!--)[ \t]*
        \[(?P<close>/)?(?P<kind>extra|not-extra|template)(?::(?P<name>[a-z0-9-]+))?\]
        [ \t]*(?:-->)?\s*$""",
    re.VERBOSE,
)
# Leftovers that must never survive into a generated project.
LEFTOVER_MARKER_RE = re.compile(r"\[/?(?:extra|not-extra):[a-z0-9-]+\]|\[/?template\]")
NAME_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
PACKAGE_RE = re.compile(r"[a-z_][a-z0-9_]*")
OWNER_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?")
EMAIL_RE = re.compile(r"[^@\s\"'\\]+@[^@\s\"'\\]+\.[^@\s\"'\\]+")
UNSAFE_TEXT_RE = re.compile(r"[\"\\\r\n]")


class ScaffoldError(Exception):
    """A problem the user can fix; reported as a one-line error, without a traceback."""


@dataclass(frozen=True)
class Extra:
    name: str
    description: str
    paths: tuple[str, ...]


@dataclass(frozen=True)
class Manifest:
    extras: Mapping[str, Extra]
    template_only: tuple[str, ...]
    regenerated: tuple[str, ...]

    @classmethod
    def load(cls, path: Path = MANIFEST_PATH) -> "Manifest":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        extras = {
            name: Extra(name, spec["description"], tuple(spec["paths"]))
            for name, spec in data["extras"].items()
        }
        return cls(extras, tuple(data["template_only"]), tuple(data["regenerated"]))


@dataclass(frozen=True)
class Settings:
    name: str
    package: str
    title: str
    description: str
    author: str
    email: str
    github_owner: str
    extras: frozenset[str]
    git: bool = True
    sync: bool = True


# --------------------------------------------------------------------------- names


def normalize_name(raw: str) -> str:
    """Normalize a project name the way PyPI does (PEP 503), e.g. ``My_Tool`` -> ``my-tool``."""
    name = re.sub(r"[-_.\s]+", "-", raw.strip().lower()).strip("-")
    if not NAME_RE.fullmatch(name):
        msg = (
            f"invalid project name {raw!r}: use letters, digits and hyphens, "
            "starting with a letter (for example 'my-project')"
        )
        raise ScaffoldError(msg)
    return name


def validate_package(package: str) -> str:
    """Check that ``package`` is a usable, PEP 8 style import name."""
    if not PACKAGE_RE.fullmatch(package) or keyword.iskeyword(package):
        msg = f"invalid package name {package!r}: use lowercase letters, digits and underscores"
        raise ScaffoldError(msg)
    if package in sys.stdlib_module_names:
        msg = f"package name {package!r} would shadow the standard-library module of that name"
        raise ScaffoldError(msg)
    return package


def title_from_name(name: str) -> str:
    """``my-project`` -> ``My Project``."""
    return " ".join(word.capitalize() for word in name.split("-"))


def _check_text(field: str, value: str) -> str:
    if UNSAFE_TEXT_RE.search(value):
        msg = f"{field} must not contain double quotes, backslashes or line breaks: {value!r}"
        raise ScaffoldError(msg)
    return value


# --------------------------------------------------------------------------- text transforms


def strip_markers(
    text: str, selected: Collection[str], known: Collection[str], source: str = "<text>"
) -> str:
    """Apply the ``[extra:NAME]`` / ``[not-extra:NAME]`` / ``[template]`` marker blocks.

    Marker lines are always removed. The lines between them are kept or dropped depending on
    whether the extra is selected; ``[template]`` blocks are always dropped. Blocks cannot nest.
    A dropped block that sat between two blank lines leaves just one.
    """
    out: list[str] = []
    open_block: tuple[str, str | None, int] | None = None
    keep = True
    skip_blank = False  # set after a dropped block that followed a blank line
    for lineno, line in enumerate(text.splitlines(keepends=True), start=1):
        match = MARKER_RE.match(line)
        if match is None:
            if keep and not (skip_blank and not line.strip()):
                out.append(line)
            if keep:
                skip_blank = False
            continue

        kind, name, closing = match["kind"], match["name"], match["close"] is not None
        where = f"{source}:{lineno}"
        if kind == "template" and name is not None:
            msg = f"{where}: [template] markers take no name"
            raise ScaffoldError(msg)
        if kind != "template" and name not in known:
            msg = f"{where}: marker names unknown extra {name!r} (known: {', '.join(known)})"
            raise ScaffoldError(msg)

        if closing:
            if open_block is None or open_block[:2] != (kind, name):
                msg = f"{where}: closing marker does not match an open block"
                raise ScaffoldError(msg)
            if not keep and out and not out[-1].strip():
                skip_blank = True
            open_block, keep = None, True
        else:
            if open_block is not None:
                msg = f"{where}: marker blocks cannot nest (block opened at line {open_block[2]})"
                raise ScaffoldError(msg)
            open_block = (kind, name, lineno)
            keep = (kind == "extra" and name in selected) or (
                kind == "not-extra" and name not in selected
            )

    if open_block is not None:
        msg = f"{source}:{open_block[2]}: marker block is never closed"
        raise ScaffoldError(msg)
    return "".join(out)


def _sub(pattern: str, value: str, text: str) -> str:
    return re.sub(pattern, lambda _: value, text)


def replace_tokens(text: str, s: Settings) -> str:
    """Replace the template's names and placeholders with the project's values."""
    text = _sub(rf"(?<![\w-]){re.escape(TEMPLATE_NAME)}(?![\w-])", s.name, text)
    text = _sub(rf"(?<!\w){re.escape(TEMPLATE_PACKAGE)}(?!\w)", s.package, text)
    text = _sub(rf"\b{re.escape(TEMPLATE_TITLE)}\b", s.title, text)
    for placeholder, value in (
        (PLACEHOLDER_DESCRIPTION, s.description),
        (PLACEHOLDER_AUTHOR, s.author),
        (PLACEHOLDER_EMAIL, s.email),
        (PLACEHOLDER_OWNER, s.github_owner),
    ):
        text = text.replace(placeholder, value)
    return text


def fill_license(text: str, year: int) -> str:
    return re.sub(r"Copyright \(c\) \d{4}", f"Copyright (c) {year}", text)


def fill_citation(text: str, author: str) -> str:
    """Split the author into CITATION.cff's given and family names."""
    if author == PLACEHOLDER_AUTHOR:
        return text
    given, _, family = author.rpartition(" ")
    text = text.replace('family-names: "Name"', f"family-names: {json.dumps(family)}")
    if given:
        return text.replace('given-names: "Your"', f"given-names: {json.dumps(given)}")
    return re.sub(r'^[ \t]*given-names: "Your"\r?\n', "", text, flags=re.MULTILINE)


def ruff_line_length(root: Path = TEMPLATE_ROOT) -> int:
    """The ``[tool.ruff] line-length`` that generated Python code must respect."""
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return int(pyproject.get("tool", {}).get("ruff", {}).get("line-length", 88))


def wrap_lines(text: str, phrase: str, width: int) -> str:
    """Re-wrap lines that consist of just ``phrase`` and are longer than ``width``.

    User-supplied text such as a long description would otherwise produce Python lines
    that fail the project's own line-length lint.
    """
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        if body.strip() == phrase and len(body) > width:
            indent = body[: len(body) - len(body.lstrip())]
            newline = line[len(body) :]
            wrapped = textwrap.wrap(
                phrase,
                width=width,
                initial_indent=indent,
                subsequent_indent=indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
            out.extend(w + newline for w in wrapped)
        else:
            out.append(line)
    return "".join(out)


def render(rel: str, data: bytes, s: Settings, manifest: Manifest, line_length: int = 88) -> bytes:
    """Transform one template file's content for the new project. Binary files pass through."""
    if b"\0" in data:
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    text = strip_markers(text, s.extras, manifest.extras.keys(), rel)
    text = replace_tokens(text, s)
    if rel.endswith(".py"):
        text = wrap_lines(text, s.description, line_length)
    if rel == "LICENSE":
        text = fill_license(text, dt.date.today().year)
    elif rel == "CITATION.cff":
        text = fill_citation(text, s.author)
    return text.encode("utf-8")


# --------------------------------------------------------------------------- file selection


def _matches(rel: str, patterns: Iterable[str]) -> bool:
    return any(rel.startswith(p) if p.endswith("/") else rel == p for p in patterns)


def list_template_files(root: Path) -> list[str]:
    """Files git would track in ``root``: committed or new, but never ignored (.venv, data, ...)."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        msg = "git is required but was not found on PATH"
        raise ScaffoldError(msg) from None
    if result.returncode != 0:
        msg = f"{root} must be a git repository: {result.stderr.decode(errors='replace').strip()}"
        raise ScaffoldError(msg)
    paths = {p for p in result.stdout.decode("utf-8").split("\0") if p}
    return sorted(p for p in paths if (root / p).is_file())


def select_files(files: Iterable[str], manifest: Manifest, extras: Collection[str]) -> list[str]:
    """Drop template-only and regenerated files, and files of extras that were not selected."""
    excluded = [*manifest.template_only, *manifest.regenerated]
    for extra in manifest.extras.values():
        if extra.name not in extras:
            excluded.extend(extra.paths)
    return [f for f in files if not _matches(f, excluded)]


def output_path(rel: str, package: str) -> str:
    """Rename the package directory: ``src/template_project/x.py`` -> ``src/<package>/x.py``."""
    return "/".join(package if part == TEMPLATE_PACKAGE else part for part in rel.split("/"))


# --------------------------------------------------------------------------- generation


def generate(dest: Path, s: Settings, manifest: Manifest, root: Path = TEMPLATE_ROOT) -> list[str]:
    """Write the new project into ``dest`` and return its files (relative, forward slashes)."""
    written: list[str] = []
    line_length = ruff_line_length(root)
    for rel in select_files(list_template_files(root), manifest, s.extras):
        out_rel = output_path(rel, s.package)
        target = dest / out_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(render(rel, (root / rel).read_bytes(), s, manifest, line_length))
        shutil.copymode(root / rel, target)
        written.append(out_rel)
    _check_leftovers(dest, written, s)
    return written


def _check_leftovers(dest: Path, files: Iterable[str], s: Settings) -> None:
    """Fail loudly if a marker or template identifier survived (a bug in the template)."""
    tokens = [] if s.package == TEMPLATE_PACKAGE else [TEMPLATE_PACKAGE, TEMPLATE_NAME]
    problems: list[str] = []
    for rel in files:
        try:
            text = (dest / rel).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if LEFTOVER_MARKER_RE.search(text):
            problems.append(f"{rel}: leftover marker")
        problems.extend(f"{rel}: leftover {token!r}" for token in tokens if token in text)
    if problems:
        msg = "generated project has template leftovers:\n  " + "\n  ".join(problems)
        raise ScaffoldError(msg)


def _subprocess_env() -> dict[str, str]:
    # `uv run scaffold/new_project.py` exports VIRTUAL_ENV for the script's own throwaway
    # environment; drop it so uv commands in the new project use the project's .venv.
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    return env


def run(cmd: Sequence[str], cwd: Path) -> None:
    print(f"$ {' '.join(cmd)}", flush=True)  # flush so output stays in order when piped
    try:
        subprocess.run(cmd, cwd=cwd, check=True, env=_subprocess_env())
    except FileNotFoundError:
        msg = f"{cmd[0]!r} was not found on PATH"
        raise ScaffoldError(msg) from None
    except subprocess.CalledProcessError as exc:
        msg = f"command failed with exit code {exc.returncode}: {' '.join(cmd)}"
        raise ScaffoldError(msg) from None


def post_steps(dest: Path, s: Settings) -> None:
    """Initialize git, lock and install dependencies, install hooks, and stage everything."""
    if s.git and not (dest / ".git").exists():
        run(["git", "init", "-b", "main"], dest)
    if s.sync:
        run(["uv", "lock"], dest)
        run(["uv", "sync"], dest)
        if s.git:
            run(["uv", "run", "prek", "install"], dest)
    if s.git:
        run(["git", "add", "-A"], dest)


def check_destination(dest: Path, root: Path = TEMPLATE_ROOT) -> None:
    if dest.is_relative_to(root):
        msg = f"destination {dest} is inside the template repository; choose a path outside it"
        raise ScaffoldError(msg)
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        msg = f"destination {dest} already exists and is not an empty directory"
        raise ScaffoldError(msg)


def rewrite_in_place(s: Settings, manifest: Manifest, root: Path, *, assume_yes: bool) -> None:
    """Turn a fresh clone of the template (``root``) into the new project, keeping ``.git``."""
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=False
    )
    if status.returncode != 0 or status.stdout.strip():
        msg = "--in-place needs a clean git working tree; commit or stash your changes first"
        raise ScaffoldError(msg)
    if not assume_yes:
        answer = input(f"Rewrite {root} in place as {s.name!r}? This deletes the template. [y/N] ")
        if answer.strip().lower() not in {"y", "yes"}:
            msg = "aborted"
            raise ScaffoldError(msg)

    old_files = list_template_files(root)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "project"
        new_files = generate(staged, s, manifest, root)
        for rel in old_files:
            (root / rel).unlink()
        _remove_empty_dirs(root, old_files)
        for rel in new_files:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged / rel, target)


def _remove_empty_dirs(root: Path, removed_files: Iterable[str]) -> None:
    dirs = {(root / rel).parent for rel in removed_files}
    for directory in sorted(dirs, key=lambda d: len(d.parts), reverse=True):
        current = directory
        while current != root and current.is_dir():
            shutil.rmtree(current / "__pycache__", ignore_errors=True)
            if any(current.iterdir()):
                break
            current.rmdir()
            current = current.parent


# --------------------------------------------------------------------------- settings


def git_config(key: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "config", "--get", key], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        return None
    return result.stdout.strip() or None


def load_spec(path: Path) -> dict[str, Any]:
    try:
        spec = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        msg = f"cannot read spec file {path}: {exc.strerror}"
        raise ScaffoldError(msg) from None
    except tomllib.TOMLDecodeError as exc:
        msg = f"spec file {path} is not valid TOML: {exc}"
        raise ScaffoldError(msg) from None
    unknown = set(spec) - SPEC_KEYS
    if unknown:
        allowed = ", ".join(sorted(SPEC_KEYS))
        msg = f"unknown keys in {path}: {', '.join(sorted(unknown))} (allowed: {allowed})"
        raise ScaffoldError(msg)
    return spec


def resolve_extras(requested: Iterable[str], manifest: Manifest) -> frozenset[str]:
    extras = set(requested)
    if ALL_EXTRAS in extras:
        return frozenset(manifest.extras)
    unknown = extras - set(manifest.extras)
    if unknown:
        available = ", ".join(manifest.extras)
        msg = f"unknown extra(s): {', '.join(sorted(unknown))} (available: {available})"
        raise ScaffoldError(msg)
    return frozenset(extras)


def resolve_settings(
    args: argparse.Namespace,
    spec: Mapping[str, Any],
    default_name: str,
    manifest: Manifest,
    warnings: list[str],
) -> Settings:
    """Merge settings: command-line flags > spec file > git config > placeholders."""

    def pick(key: str) -> Any:
        value = getattr(args, key)
        return value if value is not None else spec.get(key)

    name = normalize_name(pick("name") or default_name)
    package = validate_package(pick("package") or name.replace("-", "_"))
    title = _check_text("title", pick("title") or title_from_name(name))
    description = _check_text("description", pick("description") or PLACEHOLDER_DESCRIPTION)

    author = pick("author") or git_config("user.name")
    if not author:
        author = PLACEHOLDER_AUTHOR
        warnings.append(f"no author given and no git user.name; left {author!r} in place")
    email = pick("email") or git_config("user.email")
    if not email:
        email = PLACEHOLDER_EMAIL
        warnings.append(f"no email given and no git user.email; left {email!r} in place")
    elif not EMAIL_RE.fullmatch(email):
        msg = f"invalid email address {email!r}"
        raise ScaffoldError(msg)

    owner = pick("github_owner")
    if not owner:
        owner = PLACEHOLDER_OWNER
        warnings.append(f"no --github-owner given; URLs and badges point at {owner!r}")
    elif not OWNER_RE.fullmatch(owner):
        msg = f"invalid GitHub user or organization name {owner!r}"
        raise ScaffoldError(msg)

    requested = args.extras if args.extras is not None else spec.get("extras", [])
    return Settings(
        name=name,
        package=package,
        title=title,
        description=description,
        author=_check_text("author", author),
        email=email,
        github_owner=owner,
        extras=resolve_extras(requested, manifest),
        git=not args.no_git and bool(spec.get("git", True)),
        sync=not args.no_sync and bool(spec.get("sync", True)),
    )


# --------------------------------------------------------------------------- command line


def build_parser(manifest: Manifest) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="new_project.py",
        description="Create a new project from this template. Optional extras are left out "
        "unless requested with --with or in a --spec file.",
        epilog="Precedence: command-line flags > spec file > git config > placeholders.",
    )
    parser.add_argument(
        "dest", nargs="?", type=Path, help="directory to create (must not exist, or be empty)"
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="rewrite this clone of the template itself (for GitHub's 'Use this template')",
    )
    parser.add_argument("--spec", type=Path, help="TOML file with any of the settings below")
    parser.add_argument(
        "--with",
        dest="extras",
        nargs="+",
        metavar="EXTRA",
        choices=[*manifest.extras, ALL_EXTRAS],
        help=f"optional extras to include: {', '.join(manifest.extras)}, or '{ALL_EXTRAS}'",
    )
    details = parser.add_argument_group("project details")
    details.add_argument("--name", help="distribution name (default: destination folder name)")
    details.add_argument("--package", help="import name (default: name with '-' -> '_')")
    details.add_argument("--title", help="human-readable title (default: from the name)")
    details.add_argument("--description", help="one-line project description")
    details.add_argument("--author", help="author name (default: git config user.name)")
    details.add_argument("--email", help="author email (default: git config user.email)")
    details.add_argument(
        "--github-owner", help="GitHub user or organization that will host the repository"
    )
    behavior = parser.add_argument_group("behavior")
    behavior.add_argument("--no-git", action="store_true", help="skip git init / staging")
    behavior.add_argument(
        "--no-sync", action="store_true", help="skip uv lock, uv sync and hook installation"
    )
    behavior.add_argument(
        "--dry-run", action="store_true", help="show what would be created, write nothing"
    )
    behavior.add_argument("-y", "--yes", action="store_true", help="don't ask for confirmation")
    behavior.add_argument(
        "--list-extras", action="store_true", help="list the optional extras and exit"
    )
    return parser


def print_summary(s: Settings, manifest: Manifest, target: Path) -> None:
    included = ", ".join(sorted(s.extras)) or "none"
    excluded = ", ".join(sorted(set(manifest.extras) - s.extras)) or "none"
    print(f"Project      {s.title} ({s.name}, import {s.package})")
    print(f"Location     {target}")
    print(f"Author       {s.author} <{s.email}>")
    print(f"GitHub       github.com/{s.github_owner}/{s.name}")
    print(f"Extras       {included}  (left out: {excluded})")


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = Manifest.load()
        args = build_parser(manifest).parse_args(argv)
        if args.list_extras:
            for extra in manifest.extras.values():
                print(f"{extra.name:<10} {extra.description}")
            return 0
        if args.in_place == (args.dest is not None):
            msg = "give a destination directory, or --in-place to rewrite this clone (not both)"
            raise ScaffoldError(msg)

        target: Path = TEMPLATE_ROOT if args.in_place else args.dest.resolve()
        spec = load_spec(args.spec) if args.spec else {}
        warnings: list[str] = []
        settings = resolve_settings(args, spec, target.name, manifest, warnings)
        print_summary(settings, manifest, target)

        if args.dry_run:
            files = select_files(list_template_files(TEMPLATE_ROOT), manifest, settings.extras)
            print(f"\nWould write {len(files)} files:")
            for rel in files:
                print(f"  {output_path(rel, settings.package)}")
            return 0

        if args.in_place:
            rewrite_in_place(settings, manifest, target, assume_yes=args.yes)
        else:
            check_destination(target)
            generate(target, settings, manifest)
        post_steps(target, settings)
    except ScaffoldError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    print(f"\nCreated {settings.name} in {target}\n\nNext steps:")
    if not args.in_place:
        print(f"  cd {target}")
    if not settings.sync:
        print("  uv sync")
        print("  uv run prek install")
    print("  uv run just check")
    print('  git commit -m "Initial commit from template"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
