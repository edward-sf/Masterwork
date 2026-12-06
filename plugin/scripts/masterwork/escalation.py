"""Escalations: classification, recording, and resolution.

The class of an escalation is computed here from the roster and the canon index. It is never
accepted from the caller. Dangerous and user-facing escalations are resolved with the human's answer;
internal ones are settled by the Role that owns the artifact.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional, Set, Union

from . import GuardError, MasterworkError, canon, package, project, refs, screening
from .package import Escalation

ROSTER_PATH = Path(__file__).resolve().parent / "roster.json"
CARD_TEMPLATE = project.TEMPLATES / "escalation-card.md"
ARTIFACT_KINDS = ("canon", "package")
FACILITATOR = "workshop-facilitator"  # the one Role that settles nothing as an owner
RESOLVE_COMMAND = "mw escalation resolve %s %s --decision '<the human's answer>'"
NEEDS_HUMAN = ("marking %s not applicable is a decision for the human: open a disagreement on canon:%s with mw "
               "escalation open, then record the human's answer.")
# The plugin's own file: neither its full path nor Python's message is shown (no output holds exception text).
ROSTER_UNREADABLE = ("Masterwork could not read the plugin's own files (roster.json). Reinstall the plugin, then run "
                     "the command again.")


def load_roster(path: Path = None) -> dict:
    path = Path(path) if path is not None else ROSTER_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise MasterworkError(ROSTER_UNREADABLE) from None
    roles = data.get("roles") if isinstance(data, dict) else None
    if not isinstance(roles, dict):
        raise MasterworkError(ROSTER_UNREADABLE)
    return roles


def template_index() -> List[canon.CanonEntry]:
    """Flags and ownership come from the index shipped with the plugin, never from a project file."""
    return canon.load_index(project.TEMPLATES / "canon" / "index.md")


def effective_index(root: Path, slug: str) -> List[canon.CanonEntry]:
    drafted = package.dir_for(root, slug) / "canon" / "index.md"
    return canon.load_index(drafted if drafted.is_file() else project.index_or_template(root))


def _parse_artifacts(artifacts: List[str]) -> List[refs.Ref]:
    parsed = []
    for text in artifacts:
        if not refs.printable(text):  # never recorded: the manifest would no longer be in the form mw reads
            raise GuardError("%r holds a character that does not print, so it cannot be recorded. Give "
                             "--artifacts in plain characters." % text)
        try:
            ref = refs.parse(text)
        except ValueError as exc:
            raise GuardError(str(exc))
        if ref.kind not in ARTIFACT_KINDS:
            raise GuardError("%r must be a reference that starts with canon: or package:. In --artifacts, write one "
                             "such as canon:PRODUCT.md or package:spec.md." % text)
        if refs.has_unsafe_part(ref.path):  # refused before anyone's ownership is looked up
            raise GuardError("%r has an empty, . or .. part, so it does not name one file clearly. Write the "
                             "path plainly in --artifacts, with no empty, . or .. part." % str(ref))
        parsed.append(ref)
    return parsed


def _check_roles(roster: dict, roles: List[str]) -> None:
    unknown = [r for r in roles if r not in roster]
    if unknown:
        raise GuardError("no Role has the id %s. In --roles, use the id of a Role, such as security-engineer or "
                         "experience-designer." % ", ".join(repr(r) for r in unknown))


def _canon_entry(index: List[canon.CanonEntry], ref: refs.Ref) -> canon.CanonEntry:
    for e in index:
        if e.file == ref.path:
            return e
    raise GuardError("%r is not a project document. In --artifacts, name one of %s exactly."
                     % (str(ref), ", ".join(e.file for e in index)))


def _owned(roster: dict) -> List[tuple]:
    """Each package path a Role owns, with that Role. The Facilitator is left out: it settles no disagreement."""
    owned = []
    for rid in sorted(roster):
        if rid == FACILITATOR:
            continue
        for item in roster[rid].get("artifacts", []):
            ref = refs.parse(item)
            if ref.kind == "package":
                owned.append((ref.path, rid))
    return owned


def _is_task_id(part: str) -> bool:
    return bool(re.match(package.SLUG_RE, part)) and "\n" not in part


def stage_of_pattern(path: str) -> Optional[str]:
    """The stage a roster path of the form factory/*/<stage>.md names; None for any other path.

    The * stands for exactly one task. It is the one pattern the roster may hold, and the build allows no other.
    """
    parts = path.split("/")
    if len(parts) == 3 and parts[0] == "factory" and parts[1] == "*" and parts[2].endswith(".md") \
            and _is_task_id(parts[2][:-len(".md")]):
        return parts[2][:-len(".md")]
    return None


def stage_owner(stage_id: str, roster: Optional[dict] = None) -> Optional[str]:
    """The Role that works a stage: the one whose roster `artifacts` hold factory/*/<stage>.md. None when no
    Role in the plugin does, as for a stage of the closing sequence.

    Read from the plugin's own roster only. Nothing in a project can name a Role for a stage.
    """
    roster = load_roster() if roster is None else roster
    return next((rid for path, rid in _owned(roster) if stage_of_pattern(path) == stage_id), None)


def _package_owner(roster: dict, ref: refs.Ref) -> Optional[str]:
    """The Role whose roster `artifacts` list this package path exactly, or a folder that holds it, or the
    stage file of one task (factory/<task>/<stage>.md) for the Role of that stage; else None.

    The roster is the plugin's own file. Nothing in a project can add an owner.
    """
    parts = ref.path.split("/")
    for path, rid in _owned(roster):
        stage = stage_of_pattern(path)
        if stage is not None:
            if len(parts) == 3 and parts[0] == "factory" and _is_task_id(parts[1]) and parts[2] == stage + ".md":
                return rid
        elif "*" in path:
            continue  # no other pattern owns anything
        elif ref.path == path or (path.endswith("/") and ref.path.startswith(path)):
            return rid
    return None


def _check_package_refs(roster: dict, parsed: List[refs.Ref]) -> None:
    """Every internal escalation needs a Role that can settle it, so a package: ref must have an owner."""
    for ref in parsed:
        if ref.kind != "package" or _package_owner(roster, ref) is not None:
            continue
        owned = _owned(roster)
        files = ["package:%s" % path for path, _ in owned if not path.endswith("/") and "*" not in path]
        stages = sorted(filter(None, (stage_of_pattern(path) for path, _ in owned)))
        if stages:  # one phrase for every stage file, and never a literal *
            listed = stages[0] if len(stages) == 1 else "%s or %s" % (", ".join(stages[:-1]), stages[-1])
            files.append("package:factory/<task>/<stage>.md, where <stage> is %s" % listed)
        folders = sorted(path[:-1] for path, _ in owned if path.endswith("/"))
        raise GuardError("%s cannot be settled, because no Role owns it. In --artifacts, name %sa path under a Role "
                         "directory, package:<role-id>/<path>, where <role-id> is one of %s"
                         % (ref, "".join("%s, or " % f for f in files), ", ".join(folders)))


def classify(roster: dict, index: List[canon.CanonEntry], roles: List[str], artifacts: List[str]) -> str:
    _check_roles(roster, roles)
    parsed = _parse_artifacts(artifacts)
    entries = [_canon_entry(index, r) for r in parsed if r.kind == "canon"]
    # A package: artifact is owned by the Role whose roster artifacts list it, so the contested work takes
    # that Role's class: dangerous for a dangerous Role, and user-facing for a Role that owns a user-facing
    # canonical artifact. For user-facing, Roles merely taking part in the dispute do not count: that would
    # make every dispute with a designer user-facing.
    package_owners = {_package_owner(roster, r) for r in parsed if r.kind == "package"} - {None}
    involved = set(roles) | package_owners
    if any(roster.get(r, {}).get("dangerous") for r in involved) or any(e.dangerous for e in entries):
        return "dangerous"
    owned_user_facing = {e.owner for e in index if e.user_facing}
    if any(e.user_facing for e in entries) or package_owners & owned_user_facing:
        return "user-facing"
    return "internal"


def _owner_of(roster: dict, index: List[canon.CanonEntry], ref: refs.Ref):
    if ref.kind == "package":
        return _package_owner(roster, ref)
    return _canon_entry(index, ref).owner


def _paused(roster: dict, escalations: List[Escalation]) -> Union[List[str], str]:
    live = [e for e in escalations if e.status == "open"]
    if any(e.klass == "dangerous" for e in live):
        return "*"
    contested = [refs.parse(a) for e in live if e.klass == "user-facing" for a in e.artifacts]
    paused = set()
    for rid, role in roster.items():
        reads = [refs.parse(r) for r in role.get("reads", [])]
        if any(refs.overlap(r, c) for r in reads for c in contested):
            paused.add(rid)
    return sorted(paused)


def paused_roles(root: Path, slug: str) -> Union[List[str], str]:
    return _paused(load_roster(), package.load(root, slug).escalations)


def require_no_dangerous(root: Path, slug: str) -> None:
    """A dangerous objection blocks all further shaping until the human's answer is recorded."""
    for e in package.load(root, slug).escalations:
        if e.status == "open" and e.klass == "dangerous":
            raise GuardError("dangerous disagreement %s is open and blocks all shaping until the human's answer is "
                             "recorded: %s" % (e.id, RESOLVE_COMMAND % (slug, e.id)))


def _log_path(root: Path, slug: str) -> Path:
    return package.dir_for(root, slug) / "decision-log.md"


def _card(esc: Escalation, positions: List[str], paused: Union[List[str], str]) -> str:
    if paused == "*":
        paused_text = "All Roles (a dangerous disagreement is open)."
    elif paused:
        paused_text = "Roles: %s." % ", ".join(paused)
    else:
        paused_text = "Nothing."
    # The card is printed as it is written, so each field a person or a Role wrote is kept to one line.
    pos_text = "\n".join("- %s" % refs.one_line(p) for p in positions) or "- (none recorded)"
    template = CARD_TEMPLATE.read_text(encoding="utf-8")
    return template.format(id=esc.id, klass=esc.klass, question=refs.one_line(esc.question),
                           roles=", ".join(esc.roles), artifacts=", ".join(refs.one_line(a) for a in esc.artifacts),
                           positions=pos_text, paused=paused_text)


def open(root: Path, slug: str, roles: List[str], artifacts: List[str], question: str,  # noqa: A001
         positions: List[str]) -> Escalation:
    roles, artifacts = list(roles), list(artifacts)
    question = " ".join((question or "").split())
    if not roles:
        raise GuardError("a disagreement needs at least one Role. Add --roles <role-ids, separated by commas>.")
    if not artifacts:
        raise GuardError("a disagreement needs at least one contested document. Add --artifacts <references, "
                         "separated by commas>.")
    if not question:
        raise GuardError("a disagreement needs a question. Add --question '<what is to be decided>'.")
    m = package.load(root, slug)
    package.require_shaping(m)
    _check_package_refs(load_roster(), _parse_artifacts(artifacts))
    klass = classify(load_roster(), template_index(), roles, artifacts)
    number = max([int(e.id[2:]) for e in m.escalations if re.match(r"^E-\d+$", e.id or "")] + [0]) + 1
    clean = [" ".join(p.split()) for p in positions]
    clean = [p for p in clean if p]
    esc = Escalation(id="E-%03d" % number, klass=klass, roles=roles, artifacts=artifacts,
                     question=question, status="open", resolution=None, positions=clean)
    m.escalations.append(esc)
    screening.append_log(root, slug, _card(esc, clean,
                                  _paused(load_roster(), m.escalations)))
    package.save(root, m)
    return esc


def _find(m: package.Manifest, esc_id: str) -> Escalation:
    for e in m.escalations:
        if e.id == esc_id:
            return e
    raise GuardError("no disagreement %r in package %s. mw package status %s lists the open ones."
                     % (esc_id, m.slug, m.slug))


def _open_card(m: package.Manifest, esc_id: str) -> Escalation:
    esc = _find(m, esc_id)
    if esc.status != "open":
        raise GuardError("disagreement %s is already %s, so it cannot be answered again. mw package status %s lists "
                         "the open ones." % (esc_id, esc.status, m.slug))
    return esc


def _close(root: Path, m: package.Manifest, esc: Escalation, decided_by: str, decision: str,
           dissent: List[str]) -> Escalation:
    """Log the decision with the positions it overrules, and resolve the card."""
    lines = ["## %s resolved" % esc.id, "", "- Decided by: %s" % decided_by,
             "- Decision: %s" % decision, "- Dissent:"]
    lines.extend(["  - %s" % d for d in dissent] or ["  - none recorded"])
    screening.append_log(root, m.slug, "\n".join(lines))
    esc.status, esc.resolution = "resolved", decision
    package.save(root, m)
    return esc


def settle_internal(root: Path, slug: str, esc_id: str, owner_role: str, decision: str) -> Escalation:
    decision = " ".join((decision or "").split())
    if not decision:
        raise GuardError("a decision is required. Add --decision '<what was decided>'.")
    m = package.load(root, slug)
    esc = _open_card(m, esc_id)
    if esc.klass != "internal":
        raise GuardError("%s is %s: a human decides it. Record the human's answer with %s"
                         % (esc_id, esc.klass, RESOLVE_COMMAND % (slug, esc_id)))
    index, roster = template_index(), load_roster()
    for ref in _parse_artifacts(esc.artifacts):
        owner = _owner_of(roster, index, ref)
        if owner != owner_role:
            raise GuardError("%r does not own %s, so it cannot settle it. Its owner is %s. Have the owner settle it "
                             "with mw escalation settle %s %s --owner-role <its id> --decision '<decision>'."
                             % (owner_role, ref, owner or "none", slug, esc_id))
    dissent = [p for p in esc.positions if not p.startswith(owner_role + ":")]
    return _close(root, m, esc, owner_role, decision, dissent)


def resolve(root: Path, slug: str, esc_id: str, decision: str) -> Escalation:
    """Record the human's answer to a user-facing or dangerous card. Every position stays as dissent."""
    decision = " ".join((decision or "").split())
    if not decision:
        raise GuardError("a decision is required. Add --decision '<what was decided>'.")
    m = package.load(root, slug)
    esc = _open_card(m, esc_id)
    if esc.klass == "internal":
        raise GuardError("%s is internal: the Role that owns it settles it with mw escalation settle" % esc_id)
    return _close(root, m, esc, "human", decision, esc.positions)


def human_settled(esc: Escalation, file: str) -> bool:
    """True if `esc` is a resolved dangerous escalation on canon:`file`; only a human's answer resolves one."""
    return esc.klass == "dangerous" and "canon:%s" % file in esc.artifacts and esc.status == "resolved"


def _not_applicable_in_project(root: Path) -> Set[str]:
    """The files the project's own documents index marks not applicable; none without a readable index."""
    index = project.paths(root).index
    if not index.is_file():
        return set()
    try:
        return {e.file for e in canon.load_index(index) if e.state == "not-applicable"}
    except MasterworkError:
        return set()


def unapproved_removals(root: Path, m: package.Manifest) -> List[str]:
    """One problem per dangerous artifact this package newly marks not applicable without a human decision.

    The package's drafted index can be edited directly, so approval and finish recheck it against the
    project's documents index instead of trusting that every change went through `mw canon set-state`.
    """
    drafted = package.dir_for(root, m.slug) / "canon" / "index.md"
    if not drafted.is_file() and not project.paths(root).index.is_file():
        return []
    dangerous = {e.file for e in template_index() if e.dangerous}
    marked = {e.file for e in effective_index(root, m.slug) if e.state == "not-applicable"} & dangerous
    new = sorted(marked - _not_applicable_in_project(root))
    return ["%s (it is not marked so in the project's documents index)" % (NEEDS_HUMAN % (f, f)).rstrip(".")
            for f in new if not any(human_settled(e, f) for e in m.escalations)]


def render_card(root: Path, slug: str, esc_id: str) -> str:
    """The card text as written to decision-log.md."""
    text = _log_path(root, slug).read_text(encoding="utf-8")
    m = re.search(r"^## %s:.*?(?=^## |\Z)" % re.escape(esc_id), text, re.S | re.M)
    return m.group(0).rstrip("\n") if m else ""
