"""The `mw` command line."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import (GuardError, MasterworkError, approvals, briefs, canonedit, conflicts, deliver, escalation,
               gitops, hooks, migrate, package, screening, state)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mw", description="Masterwork project tool")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True
    mig = sub.add_parser("migrate", help="schema versioning")
    mig_sub = mig.add_subparsers(dest="action", metavar="<action>")
    mig_sub.required = True
    mig_sub.add_parser("check", help="report files with a missing or newer schema_version")
    pkg = sub.add_parser("package", help="work packages")
    pkg_sub = pkg.add_subparsers(dest="action", metavar="<action>")
    pkg_sub.required = True
    create = pkg_sub.add_parser("create", help="create a package on its own branch")
    _add_slug(create)
    create.add_argument("--kind", required=True, help="one of: %s" % ", ".join(package.KINDS))
    create.add_argument("--title", required=True)
    create.add_argument("--owner")
    create.add_argument("--brief")
    create.add_argument("--base", help="base branch (default: the project's default branch)")
    status = pkg_sub.add_parser("status", help="list packages, or describe one")
    _add_slug(status)
    resume = pkg_sub.add_parser("resume", help="check out a package's branch")
    _add_slug(resume)
    apv = sub.add_parser("approvals", help="approval records")
    apv_sub = apv.add_subparsers(dest="action", metavar="<action>")
    apv_sub.required = True
    _add_slug(apv_sub.add_parser("list", help="list a package's approval records"))
    esc = sub.add_parser("escalation", help="escalations")
    esc_sub = esc.add_subparsers(dest="action", metavar="<action>")
    esc_sub.required = True
    eopen = esc_sub.add_parser("open", help="open an escalation and print its card")
    eopen.add_argument("slug")
    eopen.add_argument("--roles", required=True, help="comma-separated Role ids")
    eopen.add_argument("--artifacts", required=True, help="comma-separated canon:/package: references")
    eopen.add_argument("--question", required=True)
    eopen.add_argument("--position", action="append", default=[], help='"role: text" (repeatable)')
    settle = esc_sub.add_parser("settle", help="settle an internal escalation as the owning Role")
    settle.add_argument("slug")
    settle.add_argument("id")
    settle.add_argument("--owner-role", required=True)
    settle.add_argument("--decision", required=True)
    esc_sub.add_parser("paused-roles", help="list the Roles paused by open escalations").add_argument("slug")
    adv = pkg_sub.add_parser("advance", help="move a package to its next state")
    adv.add_argument("slug")
    adv.add_argument("state")
    amd = pkg_sub.add_parser("amend", help="return an approved package to shaping")
    amd.add_argument("slug")
    amd.add_argument("--reason", required=True)
    _add_slug(pkg_sub.add_parser("deliver", help="prepare a package branch for merge"))
    _add_slug(pkg_sub.add_parser("abandon", help="archive an abandoned package and delete its branch"))
    pkg_sub.add_parser("conflicts", help="list overlapping amendments in other open packages").add_argument("slug")
    brf = sub.add_parser("brief", help="feature briefs")
    brf_sub = brf.add_subparsers(dest="action", metavar="<action>")
    brf_sub.required = True
    bcreate = brf_sub.add_parser("create", help="write a new proposed brief")
    bcreate.add_argument("--title", required=True)
    bstatus = brf_sub.add_parser("status", help="set a brief's status")
    bstatus.add_argument("id")
    bstatus.add_argument("status", help="one of: %s" % ", ".join(briefs.STATUSES))
    bstatus.add_argument("--package", help="the package a taken brief went into")
    bstatus.add_argument("--reason", help="why a brief was declined (required when declined)")
    brf_sub.add_parser("list", help="list feature briefs")
    exp = sub.add_parser("exploration", help="exploration records")
    exp_sub = exp.add_subparsers(dest="action", metavar="<action>")
    exp_sub.required = True
    erec = exp_sub.add_parser("record", help="record the ideas explored in a session and their verdicts")
    erec.add_argument("--idea", action="append", default=[], help='"title::verdict" (repeatable)')
    scr = sub.add_parser("screening", help="dangerous-class screening")
    scr_sub = scr.add_subparsers(dest="action", metavar="<action>")
    scr_sub.required = True
    srec = scr_sub.add_parser("record", help="record a screening outcome")
    srec.add_argument("slug")
    srec.add_argument("role")
    srec.add_argument("outcome", help="clear or flagged")
    srec.add_argument("note")
    srev = scr_sub.add_parser("reviewed", help="mark a flagged screen as fully reviewed")
    srev.add_argument("slug")
    srev.add_argument("role")
    srev.add_argument("note")
    onb = sub.add_parser("onboarding", help="the user's onboarding marker")
    onb_sub = onb.add_subparsers(dest="action", metavar="<action>")
    onb_sub.required = True
    onb_sub.add_parser("mark-toured", help="record that this user has taken the tour")
    cn = sub.add_parser("canon", help="canonical artifacts")
    cn_sub = cn.add_subparsers(dest="action", metavar="<action>")
    cn_sub.required = True
    sset = cn_sub.add_parser("set-state", help="set an artifact state in the package's drafted index")
    sset.add_argument("slug")
    sset.add_argument("file")
    sset.add_argument("state")
    sset.add_argument("--reason")
    sset.add_argument("--escalation")
    amend = cn_sub.add_parser("amend", help="declare a canonical section this package amends")
    amend.add_argument("slug")
    amend.add_argument("ref")
    return parser


def _add_slug(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("slug", nargs="?")
    parser.add_argument("--slug", dest="slug_opt", help=argparse.SUPPRESS)


def _slug_args(argv: List[str]) -> List[str]:
    """Let a slug that starts with '-' reach validation instead of being read as a flag."""
    if len(argv) > 2 and ((argv[0] == "package" and argv[1] in ("create", "status", "resume", "deliver", "abandon"))
                          or (argv[0] == "approvals" and argv[1] == "list")):
        first = argv[2]
        if first.startswith("-") and not first.startswith("--") and first != "-h" and len(first) > 1:
            return argv[:2] + ["--slug=" + first] + argv[3:]
    return argv


def _dispatch(args: argparse.Namespace, cwd: Path) -> int:
    if args.command == "onboarding":
        marker = hooks.user_state_dir() / "onboarded"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("", encoding="utf-8")
        print("marked this user as toured")
        return 0
    root = gitops.toplevel(cwd)
    if args.command == "migrate" and args.action == "check":
        problems = migrate.check(root)
        if problems:
            print("\n".join(problems))
            return 1
        print("schema ok")
        return 0
    if args.command == "package":
        return _package(args, root)
    if args.command == "approvals":
        return _approvals(args, root)
    if args.command == "escalation":
        return _escalation(args, root)
    if args.command == "screening":
        return _screening(args, root)
    if args.command == "canon":
        return _canon(args, root)
    if args.command == "brief":
        return _brief(args, root)
    if args.command == "exploration":
        return _exploration(args, root)
    return 1


def _brief(args: argparse.Namespace, root: Path) -> int:
    if args.action == "create":
        b = briefs.create(root, args.title)
        print("created %s: %s" % (b.id, b.path.relative_to(root)))
    elif args.action == "status":
        b = briefs.set_status(root, args.id, args.status, package=args.package, reason=args.reason)
        print("%s: %s" % (b.id, b.status))
    else:
        found = briefs.list_all(root)
        if not found:
            print("no briefs")
        for b in found:
            print("%s  %s  %s" % (b.id, b.status, b.title))
    return 0


def _exploration(args: argparse.Namespace, root: Path) -> int:
    ideas = []
    for raw in args.idea:
        title, sep, verdict = raw.partition("::")
        if not sep or not title.strip() or not verdict.strip():
            raise GuardError("malformed --idea %r: use \"title::verdict\"" % raw)
        ideas.append((title, verdict))
    path = briefs.record_exploration(root, ideas)
    print("recorded exploration: %s" % path.relative_to(root))
    return 0


def _screening(args: argparse.Namespace, root: Path) -> int:
    if args.action == "record":
        screening.record(root, args.slug, args.role, args.outcome, args.note)
        print("recorded %s: %s" % (args.role, args.outcome))
    else:
        screening.reviewed(root, args.slug, args.role, args.note)
        print("recorded %s: reviewed" % args.role)
    return 0


def _canon(args: argparse.Namespace, root: Path) -> int:
    if args.action == "set-state":
        canonedit.set_state(root, args.slug, args.file, args.state, reason=args.reason,
                            escalation_id=args.escalation)
        print("%s: %s" % (args.file, args.state))
    else:
        canonedit.declare_amendment(root, args.slug, args.ref)
        print("amends %s" % args.ref)
    return 0


def _escalation(args: argparse.Namespace, root: Path) -> int:
    split = lambda text: [x.strip() for x in text.split(",") if x.strip()]  # noqa: E731
    if args.action == "open":
        esc = escalation.open(root, args.slug, split(args.roles), split(args.artifacts),
                              args.question, args.position)
        print(escalation.render_card(root, args.slug, esc.id))
    elif args.action == "settle":
        esc = escalation.settle_internal(root, args.slug, args.id, args.owner_role, args.decision)
        print("settled %s: %s" % (esc.id, esc.resolution))
    else:
        package._check_slug(args.slug)
        paused = escalation.paused_roles(root, args.slug)
        print("all roles (dangerous escalation open)" if paused == "*" else "\n".join(paused))
    return 0


def _approvals(args: argparse.Namespace, root: Path) -> int:
    slug = args.slug_opt if args.slug_opt is not None else args.slug
    if slug is None:
        raise GuardError("a package name is required")
    package._check_slug(slug)
    records = approvals.read(root, slug)
    if not records:
        print("no approvals")
    for r in records:
        print("%s  %s  %s  %s" % (r.id, r.gate, r.decision, r.recorded_at))
    return 0


def _package(args: argparse.Namespace, root: Path) -> int:
    opt = getattr(args, "slug_opt", None)
    slug = opt if opt is not None else args.slug
    if args.action == "create":
        if slug is None:
            raise GuardError("a package name is required")
        m = package.create(root, slug, args.title, args.kind, owner=args.owner, brief=args.brief, base=args.base)
        print("created package %s on branch masterwork/%s (base %s)" % (m.slug, m.slug, m.base))
    elif args.action == "advance":
        m = state.advance(root, args.slug, args.state)
        print("package %s is now %s" % (m.slug, m.state))
    elif args.action == "amend":
        m = state.amend(root, args.slug, args.reason)
        print("package %s returned to shaping" % m.slug)
    elif args.action == "conflicts":
        found = conflicts.find(root, slug)
        for other, ours, theirs in found:
            print("%s: %s overlaps %s" % (other, ours, theirs))
        if not found:
            print("no conflicts")
    elif args.action == "deliver":
        if slug is None:
            raise GuardError("a package name is required")
        r = deliver.deliver(root, slug)
        print(r.next_steps)
    elif args.action == "abandon":
        if slug is None:
            raise GuardError("a package name is required")
        warning = deliver.abandon(root, slug)
        if warning:
            print(warning)
        print("abandoned package %s" % slug)
    elif args.action == "status":
        print(package.describe(root, slug))
    else:
        if slug is None:
            raise GuardError("a package name is required")
        m = package.resume(root, slug)
        print("resumed package %s on branch masterwork/%s (%s)" % (m.slug, m.slug, m.state))
    return 0


def main(argv: List[str], cwd: Optional[Path] = None) -> int:
    parser = _build_parser()
    real_stderr = sys.stderr
    sys.stderr = sys.stdout  # argparse writes usage errors to stderr; the contract is stdout
    try:
        args = parser.parse_args(_slug_args(list(argv)))
    except SystemExit as exc:
        return 0 if exc.code in (0, None) else 1
    finally:
        sys.stderr = real_stderr
    try:
        return _dispatch(args, cwd if cwd is not None else Path.cwd())
    except GuardError as exc:
        print("refused: %s" % exc)
        return 2
    except MasterworkError as exc:
        print(str(exc))
        return 1
    except Exception as exc:  # no tracebacks reach the user
        print("error: %s: %s" % (type(exc).__name__, exc))
        return 1
