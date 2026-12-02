"""Every command about a package takes its name first, or uses the current package when none is given."""
from __future__ import annotations

import pytest

from conftest import run_mw
from masterwork import package

TARGET, OTHER = "demo", "other"
SECTION = "canon:DESIGN.md#colour"


def _ok(root, *args):
    code, out = run_mw(root, *args)
    assert code == 0, out
    return out


def _approve(root):
    _ok(root, "package", "advance", TARGET, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        _ok(root, "screening", "record", TARGET, role, "clear", "ok")
    _ok(root, "package", "advance", TARGET, "approved")


def _flag(root):
    _ok(root, "screening", "record", TARGET, "security-engineer", "flagged", "token handling")


def _overlap(root):
    for slug in (TARGET, OTHER):
        _ok(root, "canon", "amend", slug, SECTION)


def _plan(root):
    (package.dir_for(root, TARGET) / "production-plan.md").write_text(
        "---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n---\n")


def _card(artifact, role):
    def prepare(root):
        _ok(root, "escalation", "open", TARGET, "--roles", role, "--artifacts", artifact, "--question", "q")
    return prepare


# command, the words after the package name, its options, what the target needs first, what it prints
CASES = {
    "package-advance": (("package", "advance"), ("shaping",), (), None, "package demo is now shaping"),
    "package-amend": (("package", "amend"), (), ("--reason", "r"), _approve, "package demo returned to shaping"),
    "package-conflicts": (("package", "conflicts"), (), (), _overlap, "other: %s overlaps %s" % (SECTION, SECTION)),
    "package-status": (("package", "status"), (), (), None, "demo: Demo"),
    "package-finish": (("package", "finish"), (), (), _approve, "finished package demo."),
    "package-abandon": (("package", "abandon"), (), (), None, "abandoned package demo"),
    "screening-record": (("screening", "record"), ("security-engineer", "clear", "note"), (), None,
                         "recorded security-engineer: clear"),
    "screening-reviewed": (("screening", "reviewed"), ("security-engineer", "note"), (), _flag,
                           "recorded security-engineer: reviewed"),
    "canon-set-state": (("canon", "set-state"), ("DESIGN.md", "present"), (), None, "DESIGN.md: present"),
    "canon-amend": (("canon", "amend"), (SECTION,), (), None, "amends %s" % SECTION),
    "canon-baseline": (("canon", "baseline"), ("DESIGN.md",), (), None, "DESIGN.md: starting point recorded"),
    "escalation-open": (("escalation", "open"), (),
                        ("--roles", "visual-designer", "--artifacts", "canon:DESIGN.md", "--question", "q"),
                        None, "E-001"),
    "escalation-settle": (("escalation", "settle"), ("E-001",),
                          ("--owner-role", "technical-architect", "--decision", "d"),
                          _card("canon:ARCHITECTURE.md", "technical-architect"), "settled E-001: d"),
    "escalation-resolve": (("escalation", "resolve"), ("E-001",), ("--decision", "d"),
                           _card("canon:PRODUCT.md", "product-strategist"), "resolved E-001: d"),
    "production-set-aside": (("production", "set-aside"), (), (), _plan,
                             "set aside the production plan of package demo;"),
    "escalation-paused-roles": (("escalation", "paused-roles"), (), (),
                                _card("canon:SECURITY.md", "security-engineer"), "all Roles are paused"),
}
READ_ONLY = ("package-conflicts", "package-status", "escalation-paused-roles")


def _files(root, slug):
    folder = package.dir_for(root, slug)
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in sorted(folder.rglob("*")) if f.is_file()}


@pytest.mark.parametrize("named", [False, True], ids=["current", "named"])
@pytest.mark.parametrize("case", sorted(CASES))
def test_the_package_name_is_optional(initialized, case, named):
    root = initialized
    command, words, options, prepare, expected = CASES[case]
    # The package that is created last is current: the target when no name is given, else the other one.
    for slug in ((TARGET, OTHER) if named else (OTHER, TARGET)):
        _ok(root, "package", "create", slug, "--kind", "feature", "--title", slug.title())
    if prepare is not None:
        prepare(root)
    assert package.current(root) == (OTHER if named else TARGET)
    other, target = _files(root, OTHER), _files(root, TARGET)
    name = (TARGET,) if named else ()
    out = _ok(root, *command, *name, *words, *options)
    assert expected in out, out
    assert _files(root, OTHER) == other
    if case in READ_ONLY:
        assert _files(root, TARGET) == target
    else:
        assert _files(root, TARGET) != target  # a finished or abandoned package has moved away


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_wrong_word_count_is_a_usage_error(initialized, case):
    root = initialized
    command, words, options, _, _ = CASES[case]
    _ok(root, "package", "create", TARGET, "--kind", "feature", "--title", "Demo")
    before = _files(root, TARGET)
    counts = [len(words) + 2] + ([len(words) - 1] if words else [])
    for count in counts:
        code, out = run_mw(root, *command, *(["w"] * count), *options)
        assert code == 1 and out.startswith("usage: mw %s [<package>]" % " ".join(command)), (count, out)
    assert _files(root, TARGET) == before
