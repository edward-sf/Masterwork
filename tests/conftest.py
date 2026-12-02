from __future__ import annotations

import os
import subprocess
import unicodedata
from pathlib import Path

import pytest


def git(root: Path, *args: str) -> str:
    """Run any git command, for test setup and assertions; the plugin itself only reads git."""
    return subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True, text=True).stdout


def git_state(root: Path):
    """HEAD, every ref and the staged paths: what Masterwork must leave as it found it."""
    return (git(root, "rev-parse", "HEAD"), git(root, "symbolic-ref", "HEAD"),
            git(root, "for-each-ref", "--format=%(refname) %(objectname)"),
            git(root, "diff", "--cached", "--name-only"))


GIT_IDENTITY = ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL",
                "GIT_CONFIG_PARAMETERS")


@pytest.fixture(scope="session", autouse=True)
def _no_real_git_identity(tmp_path_factory):
    """No test sees the git settings or identity of whoever runs the suite: no system settings, an empty global
    settings file, and git never builds a name from the computer account. A test that wants a name sets a made-up
    one, through git's environment or a scratch repository's own settings (`git_repo` has `Test User`)."""
    empty = tmp_path_factory.mktemp("git-settings") / "gitconfig"
    empty.write_text("", encoding="utf-8")
    saved = dict(os.environ)
    for name in GIT_IDENTITY:
        os.environ.pop(name, None)
    os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_COUNT="1",
                      GIT_CONFIG_KEY_0="user.useConfigOnly", GIT_CONFIG_VALUE_0="true")
    yield
    os.environ.clear()
    os.environ.update(saved)


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A git repo on branch `main` with an identity set and one initial commit."""
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "config", "user.name", "Test User")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("test repo\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-m", "initial commit")
    return tmp_path


def _gated(char: str) -> bool:
    """Whether `mw` may never print this character as it is: every control character but the line feed (tab
    included), every format, private-use and surrogate character, the line and paragraph separators and the
    variation selectors. Written here apart from the plugin's own rule, so the two check each other."""
    if char == "\n":
        return False
    code = ord(char)
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        return True
    return unicodedata.category(char) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp")


def gate_problems(out: str):
    """The characters in an output that the output gate should have replaced, each once, in order."""
    return sorted({char for char in out if _gated(char)}, key=out.index)


def run_mw(root: Path, *args: str):
    """Run the mw CLI in-process from `root`; returns (exit_code, stdout_text).

    Every output in the suite is held to the output contract: no character the gate replaces, and a message at
    exit 1 starts `error:` or `usage:` (`mw migrate check`'s own lines are the one exception)."""
    import io
    import sys

    from masterwork import cli

    buf, old = io.StringIO(), sys.stdout
    sys.stdout = buf
    try:
        code = cli.main(list(args), cwd=root)
    finally:
        sys.stdout = old
    out = buf.getvalue()
    assert not gate_problems(out), (args, gate_problems(out), out)
    if code == 1 and tuple(args[:2]) != ("migrate", "check"):
        assert out.startswith(("error: ", "usage: ")), (args, out)
    return code, out


@pytest.fixture
def initialized(git_repo: Path) -> Path:
    """git_repo with the project layout written and nothing committed."""
    from masterwork import project

    project.scaffold(git_repo)
    return git_repo


@pytest.fixture
def feature_pkg(initialized: Path) -> Path:
    """`initialized` plus a feature package `export-csv`."""
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export to CSV")
    assert code == 0, out
    return initialized


def card(task_id: str, needs=("`package:spec.md` what was agreed",), touches=("`src/app.py`",),
         task="Build this part of the change.", done="- Its tests pass.") -> str:
    """One task card for a production plan, in the form `mw` accepts."""
    return ("## %s\n\n### Task\n%s\n\n### Needs\n%s\n\n### Touches\n%s\n\n### Done when\n%s\n"
            % (task_id, task, "\n".join("- %s" % n for n in needs), "\n".join("- %s" % t for t in touches), done))


def cards(*task_ids: str) -> str:
    """One card for each task id, in the order given."""
    return "\n".join(card(task_id) for task_id in task_ids)


def save_index(path: Path, entries) -> None:
    """Write an index's entries back into it by hand, as a file tool would: `mw` itself writes no index this way."""
    from masterwork import canon

    path.write_text(canon.render_index(path.read_text(encoding="utf-8"), entries), encoding="utf-8")
