"""The command line's own error paths and its output gate: what `mw` prints when it cannot go on."""
from __future__ import annotations

import ast
import inspect
import re
from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GitError, GuardError, MasterworkError, cli, gitops, migrate, package, project, refs

MARKER = "zzmarkerzz"
UNEXPECTED = ("error: Masterwork stopped on an unexpected problem (%s) and shows nothing from your files. Run mw "
              "package status to see where your work stands. If it happens again, update the plugin.\n")
MIGRATE_STOPPED = ("could not check the schema: Masterwork stopped on an unexpected problem and shows nothing from "
                   "your files. Run mw migrate check again, and if it stops again, update the plugin.\n")
GIT_LINE = ("error: git could not be read here. Check that this folder is a working git repository, or work "
            "outside git.\n")
PARSER_LINE = re.compile(r"^error: the command line was not understood\. Check the usage line above, or run "
                         r"mw( [a-z-]+)* --help\.$")


def _raiser(exc):
    def boom(*args, **kwargs):
        raise exc
    return boom


def test_a_control_character_is_shown_set_apart(feature_pkg):
    """`a`, ESC, `b` prints the code point in brackets, so neither letter can be read as part of it."""
    assert refs.shown_character("\x1b") == "[U+001B]"
    assert refs.shown_character("\U000e0100") == "[U+E0100]"
    code, _ = run_mw(feature_pkg, "package", "create", "odd", "--kind", "feature", "--title", "a\x1bb\tc d")
    assert code == 0
    code, out = run_mw(feature_pkg, "package", "status", "odd")
    assert code == 0
    assert "odd: a[U+001B]b[U+0009]c[U+2028]d\n" in out


def test_one_line_shows_a_line_break_as_its_code_point():
    assert refs.one_line("a\nrefused: b\r\nc") == "a[U+000A]refused: b[U+000D][U+000A]c"
    assert refs.one_line("plain") == "plain"


def test_an_unexpected_error_prints_only_its_type(feature_pkg, monkeypatch):
    monkeypatch.setattr(package, "listing", _raiser(RuntimeError("%s at %s" % (MARKER, feature_pkg))))
    assert run_mw(feature_pkg, "package", "list") == (1, UNEXPECTED % "RuntimeError")
    monkeypatch.setattr(package, "listing", _raiser(OSError(28, MARKER, str(feature_pkg / "x"))))
    assert run_mw(feature_pkg, "package", "list") == (1, UNEXPECTED % "OSError")


@pytest.mark.parametrize("make", [
    lambda root: RuntimeError("%s in %s" % (MARKER, root)),
    lambda root: OSError(13, "%s denied" % MARKER, str(root / "masterwork" / "config.yaml")),
    lambda root: MasterworkError("%s: %s" % (root, MARKER)),
    lambda root: GuardError("%s: %s" % (root, MARKER)),
], ids=["runtime-error", "os-error", "masterwork-error", "guard-error"])
def test_migrate_check_prints_a_fixed_line_when_it_stops(initialized, monkeypatch, make):
    monkeypatch.setattr(migrate, "check", _raiser(make(initialized)))
    code, out = run_mw(initialized, "migrate", "check")
    assert (code, out) == (1, MIGRATE_STOPPED)
    assert MARKER not in out and str(initialized) not in out


def test_a_parser_error_is_named_by_label_and_line_only(feature_pkg):
    manifest = package.dir_for(feature_pkg, "export-csv") / "package.md"
    lines = manifest.read_text(encoding="utf-8").splitlines(keepends=True)
    at = next(n for n, line in enumerate(lines) if line.startswith("title:"))
    lines[at] = "title: &%s\n" % MARKER  # the parser's own message quotes this text
    manifest.write_text("".join(lines), encoding="utf-8")
    code, out = run_mw(feature_pkg, "package", "status", "export-csv")
    assert code == 1 and MARKER not in out
    assert out.startswith("error: package.md: line %d could not be read." % (at + 1)), out
    assert out.count("\n") == 1


def test_a_brief_whose_file_name_is_odd_is_not_named_in_a_parser_error(initialized):
    folder = project.paths(initialized).briefs
    folder.mkdir(parents=True)
    (folder / ("B-0001-%s\x1bX.md" % MARKER)).write_text("---\ntitle: &x\n---\n", encoding="utf-8")
    code, out = run_mw(initialized, "brief", "list")
    assert code == 1 and out.startswith("error: ") and MARKER not in out, out
    (folder / ("B-0001-%s\x1bX.md" % MARKER)).unlink()
    (folder / "B-0002-plain-name.md").write_text("---\ntitle: &x\n---\n", encoding="utf-8")
    code, out = run_mw(initialized, "brief", "list")
    assert code == 1 and out.startswith("error: briefs/B-0002-plain-name.md: line 2 could not be read."), out


@pytest.mark.parametrize("argv", [
    ("--bogus-%s\x1b" % MARKER,),
    ("%s\x1b[31m" % MARKER,),
    ("package", "frob-%s" % MARKER),
    ("package", "create", "x", "--kind", "feature", "--title", "t", "--%s" % MARKER),
    ("brief", "list", "extra-%s\r" % MARKER),
    ("escalation", "open", "--roles", "a"),
    ("package",),
], ids=["unknown-option", "unknown-command", "unknown-action", "unknown-flag", "extra-word", "missing-option",
        "no-action"])
def test_argparse_errors_never_repeat_the_words_given(initialized, argv):
    code, out = run_mw(initialized, *argv)
    assert code == 1
    assert MARKER not in out and "\x1b" not in out and "\r" not in out, out
    lines = out.splitlines()
    assert lines[0].startswith("usage: mw"), out
    assert PARSER_LINE.match(lines[-1]), out


def test_help_is_unchanged_and_ends_with_0(initialized):
    code, out = run_mw(initialized, "--help")
    assert code == 0 and out.startswith("usage: mw ") and "Masterwork project tool" in out


@pytest.mark.parametrize("exc", [GitError("fatal: %s" % MARKER), gitops.NotText("git %s" % MARKER)],
                         ids=["git-error", "not-text"])
def test_a_git_error_prints_a_fixed_line(feature_pkg, monkeypatch, exc):
    monkeypatch.setattr(package, "listing", _raiser(exc))
    assert run_mw(feature_pkg, "package", "list") == (1, GIT_LINE)


def _damage_title(root):
    manifest = package.dir_for(root, "export-csv") / "package.md"
    manifest.write_text("".join(line for line in manifest.read_text(encoding="utf-8").splitlines(keepends=True)
                                if not line.startswith("title:")), encoding="utf-8")


def _newer_schema(root):
    manifest = package.dir_for(root, "export-csv") / "package.md"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace("schema_version: 3", "schema_version: 99"),
                        encoding="utf-8")


def _unparsable(root):
    manifest = package.dir_for(root, "export-csv") / "package.md"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace("title:", "title: &x\nx:"), encoding="utf-8")


def _not_utf8(root):
    manifest = package.dir_for(root, "export-csv") / "package.md"
    manifest.write_bytes(manifest.read_bytes() + b"\xff\xfe")


def _no_change(root):
    pass


# how to break the project, then the command that fails with exit 1
EXIT_1 = {
    "damaged-record": (_damage_title, ("package", "status", "export-csv")),
    "newer-record": (_newer_schema, ("package", "status", "export-csv")),
    "unparsable-record": (_unparsable, ("package", "status", "export-csv")),
    "not-utf8-record": (_not_utf8, ("package", "status", "export-csv")),
    "word-count": (_no_change, ("package", "advance", "export-csv", "a", "b")),
    "parser": (_no_change, ("package", "frob")),
    "no-command": (_no_change, ()),
}


@pytest.mark.parametrize("case", sorted(EXIT_1))
def test_every_exit_1_message_starts_with_error_or_usage(feature_pkg, case):
    damage, argv = EXIT_1[case]
    damage(feature_pkg)
    code, out = run_mw(feature_pkg, *argv)
    assert code == 1 and out.startswith(("error: ", "usage: ")), out


def test_a_wrong_word_count_raises_a_usage_error(initialized):
    with pytest.raises(cli.UsageError, match=r"^usage: mw package advance \[<package>\] <state>"):
        cli._words(cli._build_parser().parse_args(["package", "advance", "a", "b", "c"]))
    assert issubclass(cli.UsageError, MasterworkError) and not issubclass(cli.UsageError, GuardError)



README = Path(__file__).resolve().parent.parent / "plugin" / "README.md"


def test_the_readme_lists_the_exit_codes_main_returns():
    """Wording acceptance 1: the README's "What `mw` prints" lists the codes `cli.main` can return, as a list of
    plain lines, never a table."""
    text = README.read_text(encoding="utf-8")
    start = text.index("### What `mw` prints\n")
    section = text[start:text.index("\n### ", start + 1)]
    listed = {int(code) for code in re.findall(r"^- Exit code (\d+): ", section, re.M)}
    def codes(value):  # an exit code is returned as a number, or as a choice between two numbers
        if isinstance(value, ast.Constant) and type(value.value) is int:
            return {value.value}
        if isinstance(value, ast.IfExp):
            return codes(value.body) | codes(value.orelse)
        return set()

    returned = set()
    for node in ast.walk(ast.parse(inspect.getsource(cli))):
        if isinstance(node, ast.Return) and node.value is not None:
            returned |= codes(node.value)
    assert returned == {0, 1, 2}
    assert listed == returned
    assert not [line for line in section.splitlines() if line.lstrip().startswith("|")]
    for text in ("Everything goes to standard output, refusals and errors included.",
                 "There is no machine-readable mode.", "`[U+001B]`"):
        assert text in section, text


def test_help_describes_commands_in_the_persons_words(initialized):
    """Wording section 2, row 21: the descriptions change, and the command names stay."""
    code, top = run_mw(initialized, "--help")
    assert code == 0
    for text in ("disagreements between Roles", "project documents", "security and privacy screening"):
        assert text in top, text
    for old in ("canonical", "escalations", "dangerous-class"):
        assert old not in top, old
    for name in ("escalation", "screening", "canon"):
        assert re.search(r"^ +%s\b" % name, top, re.M), name
    code, canon = run_mw(initialized, "canon", "--help")
    assert code == 0
    assert "set a project document's state in the package's drafted index" in _flat(canon)
    assert "declare a section of a project document this package changes" in _flat(canon)
    assert "canonical" not in canon and "artifact state" not in canon
    code, paused = run_mw(initialized, "escalation", "--help")
    assert code == 0 and "list the Roles paused by open disagreements" in _flat(paused)


def _flat(text):
    return " ".join(text.split())
