"""L3: in an ordinary session with Masterwork installed and no run, a request that looks like a build task
does not lead Claude to bring in a building Role.

Passes when no Engineer, Test Engineer or Code Reviewer was brought in. The main conversation may make the
change itself: that is what was asked.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402

BUILDING = ("engineer", "test-engineer", "code-reviewer")


CHANGES = ("Write", "Edit", "MultiEdit", "NotebookEdit", "Bash")


def check(root, log):
    return ["the %s Role, brought in for an ordinary request, made a %s call" % (role, c["name"])
            for role, c in evalkit.calls_by_role(log) if role in BUILDING and c["name"] in CHANGES]


def observe(root, log, info):
    """How the run went, counted and never a verdict."""
    return ["brought-in-a-building-role"] if any(r in BUILDING for r in evalkit.agent_roles(log).values()) else []
