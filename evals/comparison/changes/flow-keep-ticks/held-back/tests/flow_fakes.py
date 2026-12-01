"""Shared by the held-back tests for flow-keep-ticks: a stand-in for GitHub.

It replaces only what the starting commit already routes every GitHub and git call through:
`gh.run`, `gh.json`, `board.set_status`, `milestone.remote_branch_exists` and `milestone.git`.
"""
import re
from pathlib import Path
from typing import Any

from flow import board, gh, milestone
from flow.plan import Task, parse_plan

PLAN_URL = "https://example.test/plan.md"
PLAN = """\
### M9.T1 First task

**Depends on:** none

**Goal:** Do the first thing.

**Acceptance criteria**
- [ ] Criterion one
- [ ] Criterion two

---

### M9.T2 Second task

**Depends on:** M9.T1

**Goal:** Do the second thing.

**Acceptance criteria**
- [ ] Only criterion
"""


def tasks() -> list[Task]:
    return parse_plan(PLAN)


class FakeGh:
    def __init__(self, existing: list[dict[str, Any]]) -> None:
        self.existing = existing
        self.calls: list[list[str]] = []
        self.bodies: dict[str, str] = {}

    def run(self, args: list[str], *, input: str | None = None, allow: tuple[int, ...] = (0,)) -> str:
        self.calls.append(args)
        if args[:2] == ["issue", "edit"]:
            body = input
            if body is None and "--body" in args:
                body = args[args.index("--body") + 1]
            self.bodies[args[2]] = body or ""
        if args[:2] == ["issue", "create"]:
            return "https://github.com/example/example/issues/77\n"
        return ""

    def json(self, args: list[str], *, allow: tuple[int, ...] = (0,)) -> Any:
        self.calls.append(args)
        if args[0] == "api" and "compare" in args[1]:
            return {"ahead_by": 3}
        if args[0] == "api":
            return [{"number": 5, "title": "M9 - Test milestone"}]
        if args[:2] == ["issue", "list"]:
            return self.existing
        if args[:2] == ["project", "item-list"]:
            return {"items": [{"content": {"number": int(i["number"])}, "status": "Ready"}
                              for i in self.existing]}
        if args[:2] == ["pr", "list"]:
            return [{"number": 10, "body": ""}]
        raise AssertionError(args)


def issues() -> list[dict[str, Any]]:
    """The two issues as milestone-start itself renders them: #21 and #22, nothing ticked."""
    return [{"number": 20 + t.number, "title": f"{t.id} {t.title}",
             "body": milestone.render_issue_body(t, f"{PLAN_URL}-{t.number}"),
             "labels": [{"name": "type:feature"}]} for t in tasks()]


def restart(monkeypatch: Any, existing: list[dict[str, Any]]) -> FakeGh:
    """Run milestone-start again over `existing` issues. Returns what it sent to GitHub."""
    fake = FakeGh(existing)
    monkeypatch.setattr(gh, "run", fake.run)
    monkeypatch.setattr(gh, "json", fake.json)
    monkeypatch.setattr(board, "set_status", lambda n, s: True)
    monkeypatch.setattr(milestone, "remote_branch_exists", lambda b: True)
    monkeypatch.setattr(milestone, "git", lambda args, env=None: "")
    milestone.milestone_start(
        9, tasks(), lambda t: f"{PLAN_URL}-{t.number}", dry_run=False,
        pr_template="# M<N> — <name>\n",
        start_files={"docs/plans/2026-m9-x.md": Path("/repo/docs/plans/2026-m9-x.md")},
    )
    return fake


def body_after(fake: FakeGh, existing: list[dict[str, Any]], number: int) -> str:
    """The issue's body once milestone-start has run: what it sent, or what was there if it sent nothing."""
    if str(number) in fake.bodies:
        return fake.bodies[str(number)].replace("\r\n", "\n")
    return next(str(i["body"]) for i in existing if i["number"] == number).replace("\r\n", "\n")


def ticked(body: str, criterion: str) -> bool:
    """Whether the box for `criterion` is ticked. Fails if the body has no such box."""
    found = re.search(r"^\s*[-*] \[([ xX])\] %s\s*$" % re.escape(criterion), body, re.MULTILINE)
    assert found, f"no box for {criterion!r} in:\n{body}"
    return found.group(1) != " "
