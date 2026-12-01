"""Production state: an approved package's plan, run one task at a time, stage by stage.

Nothing here runs a stage. `mw` records where each task stands and refuses the moves the rules forbid:
a stage does not pass without its file, a stage that waits for a person moves only on a recorded answer,
and no task begins before the tasks it depends on are done.

What a stage's file proves: that it was written for this entry into this stage, and has not changed since
it was accepted. Not that the work was done or a review was honest. `mw` cannot judge content.

No output and no refusal repeats text read from a stage's file, from the plan or from a note. They hold
only ids `mw` has checked, numbers, outcomes, hashes and paths `mw` built itself.
"""
from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import GuardError, MasterworkError, escalation, frontmatter, package, plan, project, state, yamlsub
from .screening import append_log

WAITING, DONE = "waiting", "done"
NOTE_LIMIT = 500
OUTCOMES = {"approve": "approved", "reject": "rejected"}
_TASK_KEYS = {"id", "format", "stage", "attempt", "step", "passed"}
_GATE_KEYS = {"id", "task", "stage", "step", "outcome"}


@dataclass
class _Run:
    root: Path
    m: package.Manifest
    formats: Dict[str, plan.Format]
    found: Optional[plan.Plan] = None  # the plan, when the command needs dependencies

    @property
    def tasks(self) -> List[dict]:
        return self.m.production["tasks"]

    @property
    def gates(self) -> List[dict]:
        return self.m.production["gates"]

    @property
    def slug(self) -> str:
        return self.m.slug


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _count(n: int) -> str:
    return "%d task%s" % (n, "" if n == 1 else "s")


def artifact_path(root: Path, slug: str, task: str, stage: str) -> Path:
    """Where a stage's file must be. Built only from ids `mw` has checked, never read from a file."""
    return package.dir_for(root, slug) / "factory" / task / ("%s.md" % stage)


def _shown(run: _Run, task: str, stage: str) -> str:
    return plan.rel(run.root, artifact_path(run.root, run.slug, task, stage))


# --- the record ---

def _malformed(m: package.Manifest) -> MasterworkError:
    return MasterworkError("package.md: the production record is not in the form mw writes (package %s)" % m.slug)


def _record_ok(m: package.Manifest) -> bool:
    record = m.production
    if set(record) != {"tasks", "gates"} or not isinstance(record["tasks"], list) \
            or not isinstance(record["gates"], list):
        return False
    for task in record["tasks"]:
        if not isinstance(task, dict) or set(task) != _TASK_KEYS:
            return False
        if not plan.is_id(task["id"]) or not plan.is_id(task["format"]) or not plan.is_id(task["stage"]):
            return False
        if not _is_int(task["attempt"]) or task["attempt"] < 1:
            return False
        if task["step"] is not None and not _is_int(task["step"]):
            return False
        passed = task["passed"]
        if not isinstance(passed, dict) or any(not plan.is_id(k) or not isinstance(v, str) for k, v in passed.items()):
            return False
    for gate in record["gates"]:
        if not isinstance(gate, dict) or set(gate) != _GATE_KEYS or not _is_int(gate["step"]):
            return False
        if not all(isinstance(gate[k], str) for k in ("id", "task", "stage", "outcome")):
            return False
        if gate["outcome"] not in OUTCOMES.values():
            return False
    tasks = record["tasks"]
    ids = [t["id"] for t in tasks]
    if len(tasks) < 2 or len(set(ids)) != len(ids) or plan.CLOSING_TASK in ids[:-1]:
        return False
    return ids[-1] == plan.CLOSING_TASK and tasks[-1]["format"] == plan.CLOSING


def _context(root: Path, m: package.Manifest) -> _Run:
    """The run as recorded, checked. A record `mw` did not write is an error, not a refusal."""
    if not _record_ok(m):
        raise _malformed(m)
    formats = {f: plan.load_format(f) for f in sorted({t["format"] for t in m.production["tasks"]})}
    run = _Run(root, m, formats)
    active = 0
    for task in run.tasks:
        if task["stage"] in (WAITING, DONE):
            continue
        active += 1
        if formats[task["format"]].stage(task["stage"]) is None or task["step"] is None:
            raise _malformed(m)
    if active > 1:  # one task at a time
        raise _malformed(m)
    return run


def _load_run(root: Path, slug: str) -> _Run:
    """The run a stage command acts on. The spec and the plan must be as they were approved."""
    m = package.load(root, slug)
    if m.state != "in-production":
        if m.state == "approved":
            hint = ("Start it with mw production start %s." % slug if m.approved_plan_sha256 is not None
                    else "It has no production plan to run.")
        else:
            hint = "Production begins after the spec is approved."
        raise GuardError("package %s is %s, so it is not in production. %s" % (slug, m.state, hint))
    state.assert_spec_frozen(root, m)
    state.assert_plan_frozen(root, m)
    run = _context(root, m)
    run.found = plan.load(root, slug)
    if run.found is None or [t.id for t in run.found.tasks] != [t["id"] for t in run.tasks[:-1]]:
        raise _malformed(m)
    return run


def is_complete(m: package.Manifest) -> bool:
    tasks = m.production.get("tasks") if isinstance(m.production, dict) else None
    return bool(tasks) and isinstance(tasks, list) and all(isinstance(t, dict) and t.get("stage") == DONE
                                                           for t in tasks)


def _current(run: _Run) -> Optional[dict]:
    return next((t for t in run.tasks if t["stage"] not in (WAITING, DONE)), None)


def _stage_of(run: _Run, task: dict) -> plan.Stage:
    return run.formats[task["format"]].stage(task["stage"])


def _answer_command(slug: str, task: str, stage: str) -> str:
    return ("mw production answer %s %s %s approve|reject --note '<what was asked and answered>'"
            % (slug, task, stage))


def _position(run: _Run) -> str:
    """Where the run stands now, as every state-changing command ends."""
    task = _current(run)
    stage = _stage_of(run, task)
    head = "Now: task %s, stage %s, step %d" % (task["id"], stage.id, task["step"])
    if stage.kind == "gate":
        return "%s; waiting for a person's answer: %s" % (head, _answer_command(run.slug, task["id"], stage.id))
    return "%s, file at %s" % (head, _shown(run, task["id"], stage.id))


def _locate(run: _Run, task_id: str, stage_id: str) -> Tuple[dict, plan.Stage]:
    """The task and stage a command names, which must be the ones in progress."""
    slug = run.slug
    task = next((t for t in run.tasks if t["id"] == task_id), None)
    if task is None:
        named = "called %s" % task_id if plan.is_id(task_id) else "by that name"
        raise GuardError("package %s has no task %s. mw production status %s lists its tasks." % (slug, named, slug))
    fmt = run.formats[task["format"]]
    stage = fmt.stage(stage_id)
    if stage is None:
        named = "called %s" % stage_id if plan.is_id(stage_id) else "by that name"
        raise GuardError("task %s has no stage %s; its stages are %s. Use one of those."
                         % (task_id, named, ", ".join(s.id for s in fmt.stages)))
    now = _current(run)
    if now is None:
        raise GuardError("production is complete for package %s. Finish it with mw package finish %s." % (slug, slug))
    if (now["id"], now["stage"]) != (task_id, stage_id):
        at = "%s/%s" % (now["id"], now["stage"])
        raise GuardError("package %s is at %s, not %s/%s. Run the command for %s first; mw production status %s "
                         "shows where it stands." % (slug, at, task_id, stage_id, at, slug))
    return task, stage


def _require_dependencies(run: _Run, task: dict) -> None:
    done = {t["id"] for t in run.tasks if t["stage"] == DONE}
    if task["id"] == plan.CLOSING_TASK:
        needed = [t.id for t in run.found.tasks]
    else:
        needed = run.found.task(task["id"]).depends_on
    for dep in needed:
        if dep not in done:
            raise GuardError("task %s depends on %s, which is not done yet. Finish %s first."
                             % (task["id"], dep, dep))


def _begin(run: _Run, task: dict, stage_id: str) -> None:
    """Enter a stage under a new step number. A step is never issued twice, so no older file can match it."""
    run.m.last_step += 1
    task["stage"], task["step"] = stage_id, run.m.last_step


def _begin_next_task(run: _Run) -> Optional[dict]:
    task = next((t for t in run.tasks if t["stage"] == WAITING), None)
    if task is not None:
        _require_dependencies(run, task)
        _begin(run, task, run.formats[task["format"]].stages[0].id)
    return task


# --- a stage's file ---

def _check_artifact(run: _Run, task: dict, stage: plan.Stage, command: str) -> str:
    """Accept the stage's file, or refuse saying what is wrong. Returns its SHA-256."""
    task_id, shown = task["id"], _shown(run, task["id"], stage.id)
    needs = "task: %s, stage: %s and step: %d" % (task_id, stage.id, task["step"])
    try:
        data = project.read_bounded(run.root, artifact_path(run.root, run.slug, task_id, stage.id))
    except project.Unreadable as exc:
        if exc.reason != "missing":
            raise GuardError(plan.unreadable(shown, exc.reason))
        raise GuardError("%s/%s cannot be %sed yet: its file is missing. Write it at %s, starting with a header "
                         "that says %s (and outcome: pass or fail for a check), then a body. Run the command again."
                         % (task_id, stage.id, command, shown, needs))
    try:
        meta, body = frontmatter.split(data.decode("utf-8"), shown)
    except yamlsub.YamlSubsetError as exc:
        # the parser's own message can quote the file, so only the line number is passed on
        line = "" if exc.message.startswith("missing frontmatter") else " (line %d could not be read)" % exc.line
        raise GuardError("%s has no readable header%s. Start it with a header that says %s, then a body."
                         % (shown, line, needs))
    wanted = [("task", str), ("stage", str), ("step", int)]
    if stage.kind == "check" and meta.get("outcome") is not None:
        wanted.append(("outcome", str))
    for name, kind in wanted:
        value = meta.get(name)
        if not isinstance(value, kind) or isinstance(value, bool):  # True is an int, and equal to 1
            raise GuardError("in the header of %s, %s must be %s. This stage needs %s. Fix the file, then run the "
                             "command again." % (shown, name, "plain text" if kind is str else "a whole number",
                                                 needs))
    if (meta["task"], meta["stage"]) != (task_id, stage.id):
        raise GuardError("the header of %s names a different task or stage. It must say task: %s and stage: %s."
                         % (shown, task_id, stage.id))
    if meta["step"] != task["step"]:
        raise GuardError("%s is for a different step; this stage began at step %d. A file left from an earlier "
                         "attempt cannot be reused: rewrite it for step %d, then run the command again."
                         % (shown, task["step"], task["step"]))
    if stage.kind == "check":
        outcome = meta.get("outcome")
        if outcome not in ("pass", "fail"):
            raise GuardError("the header of %s must say outcome: pass or outcome: fail." % shown)
        if outcome != command:
            other = "fail" if command == "pass" else "pass"
            raise GuardError("%s records outcome %s, so the stage cannot %s. If the check %sed, run mw production "
                             "%s %s %s %s. If it %sed, correct the outcome in the file to %s."
                             % (shown, outcome, command, other, other, run.slug, task_id, stage.id, command, command))
    if not body.strip():
        raise GuardError("%s has a header but no body. Write what was done or found below the header, then run "
                         "the command again." % shown)
    return hashlib.sha256(data).hexdigest()


def recheck(root: Path, m: package.Manifest) -> Optional[Tuple[str, str, str, str]]:
    """The first accepted file that is no longer as it was: (path, task, stage, what happened), or None."""
    run = _context(root, m)
    for task in run.tasks:
        for stage in run.formats[task["format"]].stages:
            if stage.id not in task["passed"]:
                continue
            shown = _shown(run, task["id"], stage.id)
            try:
                data = project.read_bounded(root, artifact_path(root, m.slug, task["id"], stage.id))
            except project.Unreadable as exc:
                what = {"missing": "is missing", "link": "is now a symbolic link"}.get(
                    exc.reason, "has changed since it was accepted")
                return shown, task["id"], stage.id, what
            if hashlib.sha256(data).hexdigest() != task["passed"][stage.id]:
                return shown, task["id"], stage.id, "has changed since it was accepted"
    return None


# --- going back ---

def _reopen_names(run: _Run, text: str) -> List[str]:
    names = [word.strip() for word in text.split(",")]
    if not names or any(run.found.task(name) is None for name in names):  # the word is never repeated
        raise GuardError("--reopen names something that is not a task of this plan. mw production status %s lists "
                         "the tasks." % run.slug)
    return names


def _reopen(run: _Run, names: List[str], why: str) -> str:
    """Send the named tasks, and every task that depends on them, back to their first stage."""
    again = set(names)
    for task in run.found.tasks:  # plan order: a task comes after everything it depends on
        if again.intersection(task.depends_on):
            again.add(task.id)
    reopened = [t for t in run.tasks if t["id"] in again or t["id"] == plan.CLOSING_TASK]
    for task in reopened:
        task.update(stage=WAITING, step=None, passed={})
        task["attempt"] += 1
    _begin_next_task(run)
    listed = ", ".join(t["id"] for t in reopened[:-1])
    append_log(run.root, run.slug, "Production — reopened %s — %s" % (listed, why))
    return "reopened %s" % listed


def _back(run: _Run, task: dict, stage: plan.Stage) -> None:
    """Go back to the stage a failed check or a rejected answer names, and clear what passed from there on."""
    stages = run.formats[task["format"]].stages
    keep = [s.id for s in stages[:run.formats[task["format"]].index(stage.on_fail)]]
    task["passed"] = {k: v for k, v in task["passed"].items() if k in keep}
    task["attempt"] += 1
    _begin(run, task, stage.on_fail)


def _forward(run: _Run, task: dict, stage: plan.Stage) -> str:
    """Move on from a stage that passed. Returns what to say after the stage's name."""
    stages = run.formats[task["format"]].stages
    index = run.formats[task["format"]].index(stage.id)
    if index + 1 < len(stages):
        _begin(run, task, stages[index + 1].id)
        return ". %s" % _position(run)
    task["stage"] = DONE
    following = _begin_next_task(run)
    if following is None:
        append_log(run.root, run.slug, "Production — complete")
        return (". Production is complete for package %s; finish it with mw package finish %s."
                % (run.slug, run.slug))
    last = ", the last task" if following["id"] == plan.CLOSING_TASK else ""
    return "; task %s is done%s. %s" % (task["id"], last, _position(run))


# --- the commands ---

def start(root: Path, slug: str) -> str:
    m = package.load(root, slug)
    if m.state == "in-production":
        raise GuardError("package %s is already in production. See where it stands with mw production status %s."
                         % (slug, slug))
    if m.state != "approved":
        raise GuardError("package %s is %s; production starts only from an approved package. Get the spec approved "
                         "first." % (slug, m.state))
    state.assert_spec_frozen(root, m)
    state.assert_plan_frozen(root, m)  # a plan added after an approval without one is refused here
    if m.approved_plan_sha256 is None:
        raise GuardError("package %s has no production plan. To run one, amend the package, write %s, and get the "
                         "spec approved again." % (slug, plan.rel(root, plan.path(root, slug))))
    open_esc = [e.id for e in m.escalations if e.status == "open"]
    if open_esc:
        raise GuardError("open escalation %s must be settled before production can start. See it with "
                         "mw package status %s." % (", ".join(open_esc), slug))
    found = plan.load(root, slug)
    m.production = {
        "tasks": [{"id": t.id, "format": t.format, "stage": WAITING, "attempt": 1, "step": None, "passed": {}}
                  for t in found.tasks]
        + [{"id": plan.CLOSING_TASK, "format": plan.CLOSING, "stage": WAITING, "attempt": 1, "step": None,
            "passed": {}}],
        "gates": []}
    run = _context(root, m)
    run.found = found
    _begin_next_task(run)
    m.state = "in-production"
    append_log(root, slug, "Production — started — %s" % _count(len(found.tasks)))
    package.save(root, m)
    return ("started production for package %s (%s, then the final checks). %s"
            % (slug, _count(len(found.tasks)), _position(run)))


def pass_stage(root: Path, slug: str, task_id: str, stage_id: str) -> str:
    run = _load_run(root, slug)
    task, stage = _locate(run, task_id, stage_id)
    if stage.kind == "gate":
        raise GuardError("%s/%s waits for a person's answer, so it cannot be passed. Record the answer with %s."
                         % (task_id, stage_id, _answer_command(slug, task_id, stage_id)))
    _require_dependencies(run, task)
    task["passed"][stage.id] = _check_artifact(run, task, stage, "pass")
    said = "passed %s/%s%s" % (task_id, stage_id, _forward(run, task, stage))
    package.save(root, run.m)
    return said


def fail_stage(root: Path, slug: str, task_id: str, stage_id: str, reopen: Optional[str] = None) -> str:
    run = _load_run(root, slug)
    task, stage = _locate(run, task_id, stage_id)
    if stage.kind == "gate":
        raise GuardError("%s/%s waits for a person's answer, so it cannot be failed. To reject it, run "
                         "mw production answer %s %s %s reject --note '<what was asked and answered>'."
                         % (task_id, stage_id, slug, task_id, stage_id))
    if stage.kind == "work":
        raise GuardError("%s/%s is a work stage and cannot fail. Redo the work and pass it when it is right."
                         % (task_id, stage_id))
    names: List[str] = []
    if stage.on_fail == plan.REOPEN:
        if reopen is None:
            raise GuardError("%s/%s is the final review, so a failure must say which tasks to redo. Add "
                             "--reopen <task-ids>, comma-separated; tasks that depend on them are redone too."
                             % (task_id, stage_id))
        names = _reopen_names(run, reopen)
    elif reopen is not None:
        raise GuardError("--reopen applies only to the final review. A failed %s/%s goes back to %s by itself."
                         % (task_id, stage_id, stage.on_fail))
    digest = _check_artifact(run, task, stage, "fail")
    append_log(root, slug, "Production — %s/%s: failed — step %d, attempt %d, file sha256 %s"
               % (task_id, stage_id, task["step"], task["attempt"], digest))
    if stage.on_fail == plan.REOPEN:
        reopened = _reopen(run, names, "the final review failed")
        said = "recorded failure of %s/%s; %s. %s" % (task_id, stage_id, reopened, _position(run))
    else:
        _back(run, task, stage)
        said = "recorded failure of %s/%s; back to %s, attempt %d. %s" % (task_id, stage_id, stage.on_fail,
                                                                          task["attempt"], _position(run))
    package.save(root, run.m)
    return said


def _note(run: _Run, task_id: str, stage_id: str, note: Optional[str]) -> str:
    note = " ".join((note or "").split())
    if not note:
        raise GuardError("a note is required. Write what the person was asked and what they answered, on one line, "
                         "in your own words, then run mw production answer %s %s %s approve|reject --note '<...>' "
                         "again." % (run.slug, task_id, stage_id))
    if len(note) > NOTE_LIMIT:  # refused, never cut, and not repeated
        raise GuardError("the note is longer than %d characters. Shorten it to one line that sums up the question "
                         "and the answer, then run the command again." % NOTE_LIMIT)
    return note


def answer(root: Path, slug: str, task_id: str, stage_id: str, word: str, note: Optional[str],
           reopen: Optional[str] = None) -> str:
    """Record a person's answer to a stage that waits for one. Nothing proves the person gave it."""
    run = _load_run(root, slug)
    task, stage = _locate(run, task_id, stage_id)
    if stage.kind != "gate":
        raise GuardError("%s/%s does not wait for a person's answer. It passes with mw production pass %s %s %s, "
                         "once its file is in place." % (task_id, stage_id, slug, task_id, stage_id))
    if word not in OUTCOMES:
        raise GuardError("the answer must be approve or reject. Run %s."
                         % _answer_command(slug, task_id, stage_id))
    note = _note(run, task_id, stage_id, note)
    names: List[str] = []
    closing = stage.on_fail == plan.REOPEN
    if word == "approve" or not closing:
        if reopen is not None:
            if closing:
                raise GuardError("--reopen applies only when the final approval is rejected. Remove it, then run "
                                 "the command again.")
            raise GuardError("--reopen applies only to the final review. A rejected %s/%s goes back to %s by "
                             "itself." % (task_id, stage_id, stage.on_fail))
    elif reopen is None:
        raise GuardError("rejecting the final approval must say which tasks to redo. Add --reopen <task-ids>, "
                         "comma-separated; tasks that depend on them are redone too.")
    else:
        names = _reopen_names(run, reopen)
    if word == "approve":
        changed = recheck(root, run.m)  # the answer covers the files as they were accepted
        if changed is not None:
            shown, t, s, what = changed
            way_out = ("--reopen %s" % t) if t != plan.CLOSING_TASK else "--reopen <task-ids>"
            raise GuardError("%s (task %s, stage %s) %s, so approving now would cover different work from what "
                             "was checked. Put the file back as it was, or reject the final approval and redo the "
                             "task: mw production answer %s %s %s reject --note '<why>' %s."
                             % (shown, t, s, what, slug, task_id, stage_id, way_out))
    outcome = OUTCOMES[word]
    gate_id = "G-%03d" % (len(run.gates) + 1)
    step = task["step"]
    append_log(root, slug, "\n".join([
        "## %s: %s %s/%s" % (gate_id, outcome, task_id, stage_id), "",
        "- Task: %s" % task_id, "- Stage: %s" % stage_id, "- Step: %d" % step, "- Outcome: %s" % outcome,
        "- Note: %s" % note,  # the only place the note is written
        "- Recorded by: the session that ran mw, as the person's answer"]))
    run.gates.append({"id": gate_id, "task": task_id, "stage": stage_id, "step": step, "outcome": outcome})
    said = "recorded %s: %s %s/%s" % (gate_id, outcome, task_id, stage_id)
    if word == "approve":
        said += _forward(run, task, stage)
    elif closing:
        said += "; %s. " % _reopen(run, names, "the final approval was rejected")
        said += _position(run)
    else:
        _back(run, task, stage)
        said += "; back to %s. %s" % (stage.on_fail, _position(run))
    package.save(root, run.m)
    return said


# --- setting a plan aside ---

def _unused_number(folder: Path) -> int:
    """One more than the highest number a set-aside plan in the folder has, so no earlier one is replaced."""
    used = [0]
    for name in os.listdir(str(folder)):
        number = name[len(plan.SET_ASIDE):-len(".md")]
        if name.startswith(plan.SET_ASIDE) and name.endswith(".md") and number and not number.strip("0123456789"):
            used.append(int(number))
    return max(used) + 1


def set_aside(root: Path, slug: str) -> str:
    """Move the plan into the Planner's folder, so the package has no plan. Only while it is being shaped.

    The plan is moved and never opened, nothing is replaced and nothing is deleted. Where it goes is built
    here, from a fixed name and a number, never taken from an argument or a file.
    """
    m = package.load(root, slug)
    again = "run mw production set-aside %s again." % slug
    if m.state not in ("draft", "shaping"):
        raise GuardError("package %s is %s, so its plan cannot be set aside. To set it aside, amend the package "
                         "with mw package amend %s --reason '<why>', then %s" % (slug, m.state, slug, again))
    escalation.require_no_dangerous(root, slug)
    source = plan.path(root, slug)
    folder = package.dir_for(root, slug) / plan.PLANNER

    def real(file: Path) -> None:
        if project.symlink_on_path(root, file) is not None:
            raise GuardError("%s is a symbolic link, or sits under one. Masterwork moves only real files inside the "
                             "project. Replace it with a real file or folder, then %s" % (plan.rel(root, file), again))

    real(source)
    try:
        kind = os.lstat(str(source)).st_mode
    except OSError:
        raise GuardError("package %s has no production plan, so there is nothing to set aside. A plan would be at "
                         "%s." % (slug, plan.rel(root, source)))
    if not stat.S_ISREG(kind):
        raise GuardError("%s is not a regular file. Replace it with a text file, then %s"
                         % (plan.rel(root, source), again))
    real(folder)
    if not os.path.lexists(str(folder)):
        os.mkdir(str(folder))
    elif not folder.is_dir():
        raise GuardError("%s is not a folder. Replace it with a folder, then %s" % (plan.rel(root, folder), again))
    target = folder / ("%s%d.md" % (plan.SET_ASIDE, _unused_number(folder)))
    shown = plan.rel(root, target)
    if os.path.lexists(str(target)):  # checked, then moved: two steps, not one
        raise GuardError("%s already exists, so the plan was not moved and nothing was changed. R%s"
                         % (shown, again[1:]))
    os.rename(str(source), str(target))
    append_log(root, slug, "Production \u2014 plan set aside \u2014 moved to %s" % shown)
    return "set aside the production plan of package %s; it is now at %s. The package has no plan." % (slug, shown)


# --- looking ---

def _done_of(run: _Run) -> str:
    plan_tasks = run.tasks[:-1]
    return "%d of %s done" % (sum(1 for t in plan_tasks if t["stage"] == DONE), _count(len(plan_tasks)))


def _plan_line(root: Path, m: package.Manifest) -> Optional[int]:
    """How many tasks the plan has; None when it has none. Raises when the plan cannot be used."""
    found = plan.load(root, m.slug)
    return None if found is None else len(found.tasks)


def _plan_problems(root: Path, m: package.Manifest, report: plan.Report) -> List[str]:
    """What `status` says about a plan that cannot be used, for a package that is not in production."""
    slug, one = m.slug, report.total == 1
    if m.state == "approved":  # the plan is fixed with the spec, so the way to correct it is to amend
        return ["Its production plan has %d problem%s." % (report.total, "" if one else "s"),
                "A plan cannot be changed once the spec is agreed.",
                "To fix %s, run mw package amend %s --reason '<why>'." % ("it" if one else "them", slug),
                "Then correct the plan, and get the spec agreed again.",
                "The problem is:" if one else "The problems are:"] + report.lines()
    count = "this problem" if one else "these %d problems" % report.total
    return ["Its production plan cannot be used yet. Fix %s in %s, then check again with mw production status %s:"
            % (count, plan.rel(root, plan.path(root, slug)), slug)] + report.lines()


def status(root: Path, slug: str) -> str:
    """Where a package's production stands. Changes nothing and never refuses."""
    m = package.load(root, slug)
    if m.state != "in-production":
        lines = ["package %s is not in production (state: %s)." % (slug, m.state)]
        report = plan.examine(root, slug)
        if report.total:
            lines += _plan_problems(root, m, report)
        else:
            count = _plan_line(root, m)
            if count is None:
                lines.append("It has no production plan.")
            elif m.state == "approved":
                lines.append("Its plan has %s; start it with mw production start %s." % (_count(count), slug))
            else:
                lines.append("Its plan has %s; production can start once the spec is approved." % _count(count))
        return "\n".join(lines)
    run = _context(root, m)
    lines = ["package %s: in production, %s" % (slug, _done_of(run))]
    for task in run.tasks:  # every field is named, so nothing depends on its place in the row
        where = {WAITING: "not begun", DONE: "done"}.get(task["stage"], "stage %s" % task["stage"])
        lines.append("  task %s, format %s, %s, attempt %d" % (task["id"], task["format"], where, task["attempt"]))
    if run.gates:
        lines.append("answers:")
        lines += ["  %s: %s, task %s, stage %s, step %d" % (g["id"], g["outcome"], g["task"], g["stage"], g["step"])
                  for g in run.gates]
    lines.append(_position(run) if _current(run) is not None else
                 "Production is complete; finish it with mw package finish %s." % slug)
    return "\n".join(lines)


def status_line(root: Path, m: package.Manifest) -> Optional[str]:
    """The line `mw package status` adds, only for a package approved with a plan or in production."""
    try:
        if m.state == "approved" and m.approved_plan_sha256 is not None:
            count = _plan_line(root, m)
            return "production: not started" + ("" if count is None else " (plan has %s)" % _count(count))
        if m.state != "in-production":
            return None
        run = _context(root, m)
    except MasterworkError:
        return "production: cannot be read; see mw production status %s" % m.slug
    task = _current(run)
    if task is None:
        return "production: complete"
    waits = "; waiting for a person's answer" if _stage_of(run, task).kind == "gate" else ""
    return "production: %s; now task %s, stage %s, step %d%s" % (_done_of(run), task["id"], task["stage"],
                                                                 task["step"], waits)


def before_finish(root: Path, m: package.Manifest) -> None:
    """What finishing needs of production. The spec and the plan have already been checked as approved."""
    slug = m.slug
    if m.state == "approved":
        if m.approved_plan_sha256 is not None:
            raise GuardError("package %s has a production plan that was never run. Run it with mw production start "
                             "%s, or amend the package, then run mw production set-aside %s, to build by hand."
                             % (slug, slug, slug))
        return
    run = _context(root, m)
    task = _current(run)
    if task is not None or not is_complete(m):
        at = "task %s is at stage %s" % (task["id"], task["stage"]) if task is not None else "it has tasks not begun"
        raise GuardError("package %s is still in production: %s. Finish the run (mw production status %s shows "
                         "what is left), or amend the package to leave production." % (slug, at, slug))
    changed = recheck(root, m)
    if changed is not None:
        raise GuardError("%s (task %s, stage %s) %s. Put the file back as it was, or amend the package to run "
                         "production again." % changed)
