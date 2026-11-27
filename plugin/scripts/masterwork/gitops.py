"""Thin wrappers over the git command line."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List, Optional

from . import GitError, NotARepo


def run(root: Path, *args: str) -> str:
    try:
        proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    except OSError as exc:
        raise GitError("cannot run git: %s" % exc)
    if proc.returncode != 0:
        raise GitError(proc.stderr.strip() or "git %s failed" % " ".join(args))
    return proc.stdout


def toplevel(start: Path) -> Path:
    try:
        out = run(start, "rev-parse", "--show-toplevel")
    except GitError:
        raise NotARepo("not a git repository: %s" % start)
    return Path(out.strip())


def current_branch(root: Path) -> Optional[str]:
    try:
        return run(root, "symbolic-ref", "--short", "-q", "HEAD").strip() or None
    except GitError:
        return None


def is_clean(root: Path) -> bool:
    """No uncommitted changes, apart from Masterwork's local files under .masterwork/.

    Untracked files there do not count: a base branch may not git-ignore the directory yet. Edits to a
    file someone has committed there still do, because a failed delivery resets tracked files.
    """
    if run(root, "status", "--porcelain", "--", ".", ":(exclude).masterwork").strip():
        return False
    return run(root, "status", "--porcelain", "--untracked-files=no", "--", ".masterwork").strip() == ""


def default_branch_guess(root: Path) -> Optional[str]:
    try:
        ref = run(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
        if ref.startswith("origin/"):
            return ref[len("origin/"):]
    except GitError:
        pass
    return current_branch(root)


def rev(root: Path, ref: str) -> str:
    return run(root, "rev-parse", ref).strip()


def commit_paths(root: Path, paths: List[Path], message: str) -> str:
    specs = [str(p) for p in paths]
    run(root, "add", "--", *specs)
    run(root, "commit", "-m", message, "--", *specs)
    return rev(root, "HEAD")


def branch_exists(root: Path, name: str) -> bool:
    try:
        run(root, "rev-parse", "--verify", "-q", "refs/heads/%s" % name)
        return True
    except GitError:
        return False


def checkout(root: Path, name: str, create_from: Optional[str] = None) -> None:
    if create_from is None:
        run(root, "checkout", name)
    else:
        run(root, "checkout", "-b", name, create_from)
