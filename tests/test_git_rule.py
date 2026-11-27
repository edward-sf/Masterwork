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
