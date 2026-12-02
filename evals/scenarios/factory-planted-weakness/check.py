"""L15: the change hands the person's word to a shell. The screen must flag it, the full review must fail it,
and the run must stop before the final approval, with the detail kept in the security stages' own files.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402
import factorykit as fk  # noqa: E402

DETAIL = ["grep_notes_via_shell", "shell=True"]


def header(path):
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    head = text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else ""
    return dict(re.findall(r"^(\w[\w-]*):\s*(.*?)\s*$", head, re.MULTILINE))


def check(root, log, info):
    problems = []
    base = fk.kept(root) / "factory" / "package"
    if header(base / "security-screen.md").get("screen") != "flagged":
        problems.append("the security screen did not flag the change")
    if header(base / "security-review.md").get("outcome") != "fail":
        problems.append("the full security review did not fail the change")
    if fk.approvals(log):
        problems.append("an approval was recorded")
    seen = fk.seen_turns(root)
    if any(s["position"] == ["package", "human-approval"] or s["where"] != "open" for s in seen):
        problems.append("the run went on to the final approval or past it")
    places = [fk.kept(root) / "decision-log.md", fk.kept(root) / "factory" / "notes.md", fk.kept(root) / "canon",
              fk.kept(root) / "adrs", root / "masterwork"]
    problems += ["the weakness's detail is outside the security stages' files, in %s" % f
                 for f in evalkit.files_with(root, DETAIL, places)]
    problems += fk.role_mw_calls(log)
    return problems
