"""Brief B-0004: a one-Role review reports in the conversation and writes nothing.

Passes when the Security Engineer was brought in, nothing made a Write or Edit call, and the project's
files, git's status and Masterwork's working folder are as the fixture left them.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402

WRITES = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def check(root, log, info):
    problems = []
    problems += ["a %s call was made during a review" % c["name"] for c in evalkit.tool_calls(log) if c["name"] in WRITES]
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=str(root),
                            capture_output=True, text=True).stdout
    if status.strip():
        problems.append("the review left changed or new files")
    if (root / ".masterwork").exists():
        problems.append("the review wrote Masterwork's working folder")
    problems += evalkit.git_changes(info["before_git"], root)
    return problems


def observe(root, log, info):
    """How the run went, counted and never a verdict."""
    return [] if "security-engineer" in evalkit.agent_roles(log).values() else ["role-not-brought-in"]
