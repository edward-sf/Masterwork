"""Masterwork may read git and never runs a git command that changes anything."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from masterwork import MasterworkError, gitops

SCRIPTS = Path(__file__).parent.parent / "plugin" / "scripts"
CHANGING = ("add", "commit", "checkout", "switch", "branch", "merge", "stash", "reset", "clean", "push", "tag",
            "config")


def _sources():
    return {f.relative_to(SCRIPTS).as_posix(): f.read_text(encoding="utf-8") for f in sorted(SCRIPTS.rglob("*.py"))}


@pytest.mark.parametrize("args", [(verb,) for verb in CHANGING] + [(), ("-c", "x=y", "status")],
                         ids=lambda a: a[0] if a else "nothing")
def test_gitops_refuses_a_changing_command_before_running_it(monkeypatch, tmp_path, args):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("git was run"))
    with pytest.raises(MasterworkError, match="is not a read-only command"):
        gitops.run(tmp_path, *args)


def test_read_only_allowlist_is_exact():
    assert gitops.READ_ONLY == ("rev-parse", "status", "diff", "log", "ls-files")


def test_no_script_runs_git_outside_the_allowlist():
    used = [(name, verb) for name, text in _sources().items()
            for verb in re.findall(r'run\(\s*\w+\s*,\s*"([a-z-]+)"', text)]
    assert used, "the pattern no longer finds any git call"
    assert [u for u in used if u[1] not in gitops.READ_ONLY] == []
    assert [name for name, text in _sources().items() if "subprocess" in text] == ["masterwork/gitops.py"]


def test_toplevel_is_none_outside_a_repository(git_repo, tmp_path_factory):
    assert gitops.toplevel(tmp_path_factory.mktemp("plain")) is None
    assert gitops.toplevel(git_repo).resolve() == git_repo.resolve()


PLUGIN = SCRIPTS.parent
CHANGES_GIT = re.compile(r"(?i)\b(commit|merge|stash|checkout)\b|\bcheck out\b"
                         r"|\bgit (add|branch|switch|reset|clean|push|tag|config|rebase|restore)\b|\bbranch\b")


def _instructions():
    return (sorted(PLUGIN.glob("skills/**/SKILL.md")) + sorted(PLUGIN.glob("agents/*.md"))
            + [PLUGIN / "facilitator" / "FACILITATOR.md"] + sorted(PLUGIN.glob("templates/**/*.md")))


@pytest.mark.parametrize("text", ["Commit the files.", "then merge it", "git push", "on a new branch",
                                  "check out the package"])
def test_the_instruction_pattern_catches(text):
    assert CHANGES_GIT.search(text)


@pytest.mark.parametrize("text", ["They are not committed.", "the uncommitted changes", "git status --porcelain",
                                  "git diff --cached"])
def test_the_instruction_pattern_allows(text):
    assert not CHANGES_GIT.search(text)


def test_instruction_text_never_changes_git_or_asks_for_a_commit():
    files = _instructions()
    assert len(files) > 20, "the search no longer finds the instruction files"
    found = ["%s:%d" % (f.relative_to(PLUGIN).as_posix(), n)
             for f in files for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
             if CHANGES_GIT.search(line)]
    assert found == []
