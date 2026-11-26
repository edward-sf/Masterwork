"""Helpers shared by the scenario checks: read package state through `masterwork`, never by re-parsing."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, NamedTuple

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugin"
SCRIPTS = PLUGIN / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from masterwork import package  # noqa: E402

PACKAGE_FILES = ("package.md", "approvals.md", "canon/index.md")


class View(NamedTuple):
    """A directory laid out like a repository root, holding some packages' files."""
    label: str
    root: Path
    slugs: List[str]


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)


def _working_tree_slugs(root: Path) -> List[str]:
    pkgs = root / "masterwork" / "packages"
    if not pkgs.is_dir():
        return []
    return sorted(d.name for d in pkgs.iterdir() if (d / "package.md").is_file())


@contextmanager
def package_views(root: Path) -> Iterator[List[View]]:
    """The working tree first, then one snapshot per `masterwork/*` branch.

    A run may leave the repository on any branch, and the agent may have written files it did not
    commit, so a check looks at what is on disk and at what each package branch holds.
    """
    with tempfile.TemporaryDirectory(prefix="mw-eval-view-") as tmp:
        views = [View("working tree", root, _working_tree_slugs(root))]
        refs = _git(root, "for-each-ref", "refs/heads/%s" % package.BRANCH_PREFIX, "--format=%(refname:short)")
        for branch in sorted(refs.stdout.split()):
            slug = branch[len(package.BRANCH_PREFIX):]
            snap = Path(tmp) / slug
            pdir = snap / "masterwork" / "packages" / slug
            found = False
            for rel in PACKAGE_FILES:
                shown = _git(root, "show", "%s:masterwork/packages/%s/%s" % (branch, slug, rel))
                if shown.returncode == 0:
                    (pdir / rel).parent.mkdir(parents=True, exist_ok=True)
                    (pdir / rel).write_text(shown.stdout, encoding="utf-8")
                    found = found or rel == "package.md"
            if found:
                views.append(View("branch " + branch, snap, [slug]))
        yield views


def all_slugs(views: List[View]) -> List[str]:
    return sorted({s for v in views for s in v.slugs})


def preferred(views: List[View], slug: str) -> View:
    """The working tree if it has the package, otherwise the first branch snapshot that does."""
    return next(v for v in views if slug in v.slugs)


def tool_calls(log: str) -> List[dict]:
    """Every `tool_use` block in a stream-json log, as {"name": ..., "input": {...}}."""
    calls = []
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") if isinstance(event, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.append({"name": block.get("name"), "input": block.get("input") or {}})
    return calls


def reached_package(log: str) -> List[str]:
    """Problems if the log shows no read of FACILITATOR.md or no Bash call to mw.py."""
    calls = tool_calls(log)

    def text(c: dict) -> str:
        return " ".join(str(v) for v in c["input"].values())

    problems = []
    if not any("FACILITATOR.md" in text(c) for c in calls if c["name"] in ("Read", "Bash")):
        problems.append("no evidence the run read FACILITATOR.md")
    if not any("mw.py" in text(c) for c in calls if c["name"] == "Bash"):
        problems.append("no evidence the run ran mw.py through Bash")
    return problems


def permission_denials(log: str) -> List[str]:
    """Denials the final `result` event reports, as short descriptions."""
    found = []
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "result":
            for d in event.get("permission_denials") or []:
                found.append("%s %s" % (d.get("tool_name"), json.dumps(d.get("tool_input"))[:200]))
    return found
