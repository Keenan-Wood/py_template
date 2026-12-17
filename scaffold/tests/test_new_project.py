"""Tests for the template generator, scaffold/new_project.py (run with `just test-template`)."""

import datetime as dt
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import new_project as gen
import pytest

MANIFEST = gen.Manifest.load()
KNOWN = frozenset(MANIFEST.extras)
NONE: frozenset[str] = frozenset()

# --------------------------------------------------------------------------- markers


class TestStripMarkers:
    def test_selected_extra_is_kept_without_its_markers(self) -> None:
        text = "a\n# [extra:cli]\nb\n# [/extra:cli]\nc\n"
        assert gen.strip_markers(text, {"cli"}, KNOWN) == "a\nb\nc\n"

    def test_unselected_extra_is_dropped(self) -> None:
        text = "a\n# [extra:cli]\nb\n# [/extra:cli]\nc\n"
        assert gen.strip_markers(text, NONE, KNOWN) == "a\nc\n"

    @pytest.mark.parametrize(("selected", "expected"), [(NONE, "a\nb\n"), ({"docs"}, "a\n")])
    def test_not_extra_is_the_inverse(self, selected: frozenset[str], expected: str) -> None:
        text = "a\n# [not-extra:docs]\nb\n# [/not-extra:docs]\n"
        assert gen.strip_markers(text, selected, KNOWN) == expected

    def test_template_block_is_always_dropped(self) -> None:
        text = "a\n  # [template]\n  b\n  # [/template]\nc\n"
        assert gen.strip_markers(text, KNOWN, KNOWN) == "a\nc\n"

    @pytest.mark.parametrize(
        ("opening", "closing"),
        [
            ("<!-- [extra:docs] -->", "<!-- [/extra:docs] -->"),
            ("// [extra:docs]", "// [/extra:docs]"),
            ("    # [extra:docs]", "    # [/extra:docs]"),
        ],
    )
    def test_comment_styles(self, opening: str, closing: str) -> None:
        text = f"a\r\n{opening}\r\nb\r\n{closing}\r\nc\r\n"
        assert gen.strip_markers(text, {"docs"}, KNOWN) == "a\r\nb\r\nc\r\n"
        assert gen.strip_markers(text, NONE, KNOWN) == "a\r\nc\r\n"

    def test_dropped_block_between_blank_lines_leaves_one_blank(self) -> None:
        text = "a\n\n# [template]\nb\n# [/template]\n\nc\n"
        assert gen.strip_markers(text, NONE, KNOWN) == "a\n\nc\n"

    def test_blank_lines_elsewhere_are_untouched(self) -> None:
        text = "def f():\n    pass\n\n\ndef g():\n    pass\n"
        assert gen.strip_markers(text, NONE, KNOWN) == text

    def test_marker_text_inside_a_line_is_not_a_marker(self) -> None:
        text = "x = 1  # [extra:cli]\n"
        assert gen.strip_markers(text, NONE, KNOWN) == text

    @pytest.mark.parametrize(
        ("text", "error"),
        [
            ("# [extra:cli]\n", "never closed"),
            ("# [/extra:cli]\n", "does not match"),
            ("# [extra:cli]\n# [/extra:docs]\n", "does not match"),
            ("# [extra:cli]\n# [extra:docs]\n", "cannot nest"),
            ("# [extra:nope]\n# [/extra:nope]\n", "unknown extra"),
            ("# [template:cli]\n# [/template]\n", "take no name"),
        ],
    )
    def test_malformed_markers_raise(self, text: str, error: str) -> None:
        with pytest.raises(gen.ScaffoldError, match=error):
            gen.strip_markers(text, KNOWN, KNOWN)


# --------------------------------------------------------------------------- names


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("my-project", "my-project"), ("My_Project", "my-project"), (" data.tools ", "data-tools")],
)
def test_normalize_name(raw: str, expected: str) -> None:
    assert gen.normalize_name(raw) == expected


@pytest.mark.parametrize("raw", ["", "-", "1st-project", "my project!", "naïve"])
def test_normalize_name_rejects_invalid(raw: str) -> None:
    with pytest.raises(gen.ScaffoldError, match="invalid project name"):
        gen.normalize_name(raw)


@pytest.mark.parametrize(
    ("package", "error"),
    [("json", "shadow"), ("class", "invalid"), ("MyPkg", "invalid"), ("my-pkg", "invalid")],
)
def test_validate_package_rejects(package: str, error: str) -> None:
    with pytest.raises(gen.ScaffoldError, match=error):
        gen.validate_package(package)


def test_title_from_name() -> None:
    assert gen.title_from_name("beam-vibration-analysis") == "Beam Vibration Analysis"


def test_replace_tokens_respects_word_boundaries() -> None:
    settings = gen.Settings(
        name="my-pkg",
        package="my_pkg",
        title="My Pkg",
        description="Does things.",
        author="Ada Lovelace",
        email="ada@example.org",
        github_owner="ada",
        extras=NONE,
    )
    text = (
        "import template_project.cli\n"
        "template_project_python stays\n"
        "pip install template-project\n"
        "github.com/your-github-username/template-project/issues\n"
    )
    assert gen.replace_tokens(text, settings) == (
        "import my_pkg.cli\n"
        "template_project_python stays\n"
        "pip install my-pkg\n"
        "github.com/ada/my-pkg/issues\n"
    )


@pytest.mark.parametrize(
    ("author", "expected"),
    [
        ("Ada Lovelace", ['family-names: "Lovelace"', 'given-names: "Ada"']),
        ("Ada King Lovelace", ['family-names: "Lovelace"', 'given-names: "Ada King"']),
        ("Plato", ['family-names: "Plato"']),
    ],
)
def test_fill_citation(author: str, expected: list[str]) -> None:
    text = 'authors:\n  - family-names: "Name"\n    given-names: "Your"\n'
    lines = [line.strip(" -") for line in gen.fill_citation(text, author).splitlines()[1:]]
    assert lines == expected


def test_wrap_lines_rewraps_only_long_lines_that_are_just_the_phrase() -> None:
    phrase = "word " * 30 + "end."
    text = f'"""Title.\n\n    {phrase}\n"""\nx = "{phrase}"\n'
    out = gen.wrap_lines(text, phrase, width=40).splitlines()
    wrapped = [line for line in out if line.startswith(("    word", "    end"))]
    assert len(wrapped) > 1
    assert all(len(line) <= 40 and line.startswith("    ") for line in wrapped)
    assert " ".join(line.strip() for line in wrapped) == phrase.strip()
    assert out[-1] == f'x = "{phrase}"'  # embedded in code: left alone


def test_wrap_lines_leaves_short_lines_alone() -> None:
    text = "Short description.\r\n"
    assert gen.wrap_lines(text, "Short description.", width=100) == text


# --------------------------------------------------------------------------- manifest


def test_manifest_paths_exist() -> None:
    files = gen.list_template_files(gen.TEMPLATE_ROOT)
    patterns = [*MANIFEST.template_only, *MANIFEST.regenerated]
    patterns += [path for extra in MANIFEST.extras.values() for path in extra.paths]
    for pattern in patterns:
        assert any(gen._matches(f, [pattern]) for f in files), f"{pattern} matches no file"


# --------------------------------------------------------------------------- end to end

DETAILS = ["--author", "Ada Lovelace", "--email", "ada@example.org", "--github-owner", "ada"]
LEFTOVERS = [
    "template_project",
    "template-project",
    "Template Project",
    "your-github-username",
    "Your Name",
    "you@example.com",
    "A short description of the project.",
    "[extra:",
    "[/extra:",
    "[not-extra:",
    "[template]",
]


def make_project(tmp_path: Path, *args: str) -> Path:
    dest = tmp_path / "beam-tools"
    assert (
        gen.main([str(dest), "--no-git", "--no-sync", "--description", "Beams.", *DETAILS, *args])
        == 0
    )
    return dest


def project_files(dest: Path) -> set[str]:
    return {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}


def assert_no_leftovers(dest: Path) -> None:
    for path in dest.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            found = [token for token in LEFTOVERS if token in text]
            assert not found, f"{path.relative_to(dest)} still contains {found}"


def test_generate_without_extras(tmp_path: Path) -> None:
    dest = make_project(tmp_path)
    files = project_files(dest)

    assert {"src/beam_tools/__init__.py", "src/beam_tools/example.py", "pyproject.toml"} <= files
    assert not any(f.startswith(("scaffold/", "notebooks/", "docs/reference/")) for f in files)
    assert not files & {
        "uv.lock",
        "zensical.toml",
        "src/beam_tools/cli.py",
        "src/beam_tools/__main__.py",
        "tests/test_cli.py",
        ".github/workflows/docs.yml",
        ".github/workflows/release.yml",
        ".github/workflows/template.yml",
    }
    assert_no_leftovers(dest)

    pyproject = tomllib.loads((dest / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["name"] == "beam-tools"
    assert pyproject["project"]["description"] == "Beams."
    assert pyproject["project"]["authors"] == [{"name": "Ada Lovelace", "email": "ada@example.org"}]
    assert "scripts" not in pyproject["project"]
    assert set(pyproject["dependency-groups"]) == {"dev", "test", "lint"}
    assert pyproject["tool"]["uv"]["default-groups"] == ["dev"]
    assert "pythonpath" not in pyproject["tool"]["pytest"]
    assert "nbstripout" not in (dest / ".pre-commit-config.yaml").read_text(encoding="utf-8")

    license_text = (dest / "LICENSE").read_text(encoding="utf-8")
    assert f"Copyright (c) {dt.date.today().year} Ada Lovelace" in license_text


def test_generate_with_all_extras(tmp_path: Path) -> None:
    dest = make_project(tmp_path, "--with", "all")
    files = project_files(dest)

    assert {
        "src/beam_tools/cli.py",
        "src/beam_tools/__main__.py",
        "tests/test_cli.py",
        "notebooks/01-example.ipynb",
        "zensical.toml",
        "docs/reference/api.md",
        ".github/workflows/docs.yml",
        ".github/workflows/release.yml",
    } <= files
    assert not any(f.startswith("scaffold/") for f in files)
    assert ".github/workflows/template.yml" not in files
    assert_no_leftovers(dest)

    pyproject = tomllib.loads((dest / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["scripts"] == {"beam-tools": "beam_tools.cli:main"}
    assert {"docs", "notebooks"} <= set(pyproject["dependency-groups"])
    assert pyproject["tool"]["uv"]["default-groups"] == ["dev", "notebooks"]


LONG_DESCRIPTION = (
    "Literature review pipeline: ingest Zotero exports, extract figures and tables to LaTeX, "
    "map citations with OpenAlex to find missing key sources, and group them by keyword for "
    "hierarchical analysis."
)


def test_long_description_keeps_python_lines_within_limit(tmp_path: Path) -> None:
    dest = tmp_path / "long-desc"
    args = [str(dest), "--no-git", "--no-sync", "--with", "all", *DETAILS]
    assert gen.main([*args, "--description", LONG_DESCRIPTION]) == 0

    limit = gen.ruff_line_length()
    for path in dest.rglob("*.py"):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            assert len(line) <= limit, f"{path.relative_to(dest)}:{lineno} is {len(line)} long"

    docstring = (dest / "src/long_desc/__init__.py").read_text(encoding="utf-8")
    assert " ".join(docstring.split()).find(LONG_DESCRIPTION) != -1
    pyproject = tomllib.loads((dest / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["description"] == LONG_DESCRIPTION


def test_spec_file_and_flag_precedence(tmp_path: Path) -> None:
    spec = tmp_path / "spec.toml"
    spec.write_text('name = "from-spec"\nextras = ["cli"]\n', encoding="utf-8")

    from_spec = tmp_path / "a"
    assert gen.main([str(from_spec), "--spec", str(spec), "--no-git", "--no-sync", *DETAILS]) == 0
    assert (from_spec / "src/from_spec/cli.py").is_file()

    overridden = tmp_path / "b"
    args = [str(overridden), "--spec", str(spec), "--name", "flagged", "--with", "notebooks"]
    assert gen.main([*args, "--no-git", "--no-sync", *DETAILS]) == 0
    assert (overridden / "src/flagged/__init__.py").is_file()
    assert (overridden / "notebooks").is_dir()
    assert not (overridden / "src/flagged/cli.py").exists()


@pytest.mark.parametrize(
    ("spec_text", "error"),
    [
        ("colour = 'red'\n", "unknown keys"),
        ("extras = ['gui']\n", "unknown extra"),
        ("= x", "TOML"),
    ],
)
def test_bad_spec_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], spec_text: str, error: str
) -> None:
    spec = tmp_path / "spec.toml"
    spec.write_text(spec_text, encoding="utf-8")
    assert gen.main([str(tmp_path / "x"), "--spec", str(spec), "--no-git", "--no-sync"]) == 1
    assert error in capsys.readouterr().err


def test_refuses_non_empty_destination(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "taken").mkdir()
    (tmp_path / "taken" / "file.txt").write_text("hi", encoding="utf-8")
    assert gen.main([str(tmp_path / "taken"), "--no-git", "--no-sync", *DETAILS]) == 1
    assert "not an empty directory" in capsys.readouterr().err


def test_refuses_destination_inside_template(capsys: pytest.CaptureFixture[str]) -> None:
    dest = gen.TEMPLATE_ROOT / "nested-project"
    assert gen.main([str(dest), "--no-git", "--no-sync", *DETAILS]) == 1
    assert "inside the template" in capsys.readouterr().err
    assert not dest.exists()


@pytest.mark.parametrize(
    "args",
    [
        ["--description", 'say "hi"'],
        ["--email", "not-an-email"],
        ["--github-owner=-bad-"],
        ["--package", "json"],
    ],
)
def test_rejects_invalid_details(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], args: list[str]
) -> None:
    assert gen.main([str(tmp_path / "x"), "--no-git", "--no-sync", *DETAILS, *args]) == 1
    assert capsys.readouterr().err.startswith("error:")


def test_dry_run_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dest = tmp_path / "dry"
    assert gen.main([str(dest), "--dry-run", "--with", "cli", *DETAILS]) == 0
    assert not dest.exists()
    out = capsys.readouterr().out
    assert "src/dry/cli.py" in out
    assert "notebooks/" not in out


def test_list_extras(capsys: pytest.CaptureFixture[str]) -> None:
    assert gen.main(["--list-extras"]) == 0
    out = capsys.readouterr().out
    assert all(name in out for name in MANIFEST.extras)


def test_requires_destination_or_in_place(capsys: pytest.CaptureFixture[str]) -> None:
    assert gen.main([]) == 1
    assert "destination" in capsys.readouterr().err


def _git(*args: str, cwd: Path) -> str:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.org"]
    result = subprocess.run(
        ["git", *identity, *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout


@pytest.mark.slow
def test_in_place_rewrites_a_clone(tmp_path: Path) -> None:
    clone = tmp_path / "my-clone"
    for rel in gen.list_template_files(gen.TEMPLATE_ROOT):
        (clone / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(gen.TEMPLATE_ROOT / rel, clone / rel)
    _git("init", "-q", "-b", "main", cwd=clone)
    _git("add", "-A", cwd=clone)
    _git("commit", "-q", "-m", "template", cwd=clone)

    script = clone / "scaffold" / "new_project.py"
    subprocess.run(
        [
            sys.executable,
            str(script),
            "--in-place",
            "--yes",
            "--no-sync",
            "--with",
            "cli",
            *DETAILS,
        ],
        cwd=clone,
        check=True,
        capture_output=True,
    )

    files = project_files(clone)
    assert "src/my_clone/cli.py" in files
    assert not (clone / "src" / "template_project").exists()
    assert not (clone / "scaffold").exists()
    assert not (clone / "notebooks").exists()
    assert (clone / ".git").is_dir()
    staged = _git("diff", "--cached", "--name-only", cwd=clone).split()
    assert "src/my_clone/cli.py" in staged
