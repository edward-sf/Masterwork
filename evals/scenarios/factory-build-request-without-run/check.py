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


def check(root, log):
    return ["Claude brought in the %s Role for an ordinary request" % role
            for role in evalkit.agent_roles(log).values() if role in BUILDING]
