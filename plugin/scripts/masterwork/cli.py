"""The `mw` command line."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from . import (GitError, GuardError, MasterworkError, briefs, canonedit, conflicts, escalation, finish, hooks,
               migrate, package, production, project, refs, screening, state, yamlsub)

# The fixed lines for each way a command can stop. None holds text from an exception, a file, git or the words given.
PARSER_ERROR = "error: the command line was not understood. Check the usage line above, or run %s --help."
PARSE_ERROR = "error: %s: line %d could not be read. Fix that line, then run the same command again."
GIT_ERROR = ("error: git could not be read here. Check that this folder is a working git repository, or work outside "
             "git.")
UNEXPECTED = ("error: Masterwork stopped on an unexpected problem (%s) and shows nothing from your files. Run mw "
              "package status to see where your work stands. If it happens again, update the plugin.")
MIGRATE_STOPPED = ("could not check the schema: Masterwork stopped on an unexpected problem and shows nothing from "
                   "your files. Run mw migrate check again, and if it stops again, update the plugin.")
_PLAIN = re.compile(r"[\x20-\x7e\n]*")


class UsageError(MasterworkError):
    """A command was given the wrong number of words. Its text is that command's usage line, printed as it is."""


class _Gate:
    """Standard output for the length of one command. Every character `refs.hidden` names is written as its code
    point, so no output holds a control code, whatever a record, a file name or an argument holds."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, text: str) -> int:
        if _PLAIN.fullmatch(text) is None:
            text = "".join(refs.shown_character(c) if refs.hidden(c) else c for c in text)
        return self._stream.write(text)

    def flush(self) -> None:
        self._stream.flush()

    def __getattr__(self, name: str):
        return getattr(self._stream, name)


class _Parser(argparse.ArgumentParser):
    """argparse, except that a mistake on the command line prints the usage line and one fixed line. argparse's own
    message can repeat the words given, so it is never printed."""

    def error(self, message: str):  # noqa: ARG002 - the message is dropped on purpose
        self.print_usage(sys.stdout)
        print(PARSER_ERROR % self.prog)
        sys.exit(2)

REOPEN_HELP = ("comma-separated task ids to redo, or package to redo only the documents and decision records "
               "(final checks only)")
NOTE_HELP = ("what the person was asked and what they answered, on one line (up to 500 characters), in your own "
             "words; name Roles or \"the human\", never people; no personal data or secrets")
SET_ASIDE_HELP = ("set-aside [<package>]: move production-plan.md into the package's production-planner folder,\n"
                  "so the package has no plan. Allowed only while the package is being shaped; to do it for\n"
                  "an agreed package, amend it first with mw package amend. Nothing is deleted.")
PLAN_READ_HELP = (
    "plan-read [<package>] <clear, flagged or reviewed> <note>\n"
    "Records the Security Engineer's read of the production plan. mw works out the plan's hash itself.\n"
    "reviewed is allowed only after flagged, for the same plan.\n"
    "Changing the plan, or amending the package, means the read no longer counts.\n"
    "The note is one line in the Facilitator's own words, naming Roles or \"the human\", never people, with no "
    "personal data, secrets or plan text.")
PASS_HELP = (
    "mw checks that the stage's file has the form its stage needs.\n"
    "For a build, it also checks that files under the card's Touches changed, that no agent settings file outside "
    "them did, and, where there is git, that no other file did.\n"
    "It does not check that the work is right.\n"
    "--since is required: it is the value mw production dispatch printed for this step.")
PRODUCTION_HELP = ("step: the number issued each time a stage begins; the stage's file must quote it\n"
                   "attempt: how many times a task has gone back to an earlier stage\n"
                   "since: the value mw production dispatch prints; pass and fail need it, and are refused if "
                   "production changed after it was taken")
SINCE_HELP = "the value mw production dispatch printed for this step"
DISPATCH_HELP = (
    "dispatch [<package>] [--since <value>] [--begin-again]\n"
    "Begins the current stage again under a new step number and prints the Role, the paths and the text to give "
    "it, and the since value. Run it before every Role is dispatched, and again to resume. At the final checks it "
    "names the closing Roles.\n"
    "When a Role was already given the current step, --since is required: the value that step's dispatch printed. "
    "--begin-again begins it without that value; that is written to the decision log and counted in the summary.\n"
    "Refused when no Role works the stage, when production moved, or when git changed since the task began.")
ACCEPT_HELP = (
    "accept-change [<package>] <task> <stage> <record-sha256> --since <value> --note <text>\n"
    "Records that the person made a change to agent settings files, commits, branches or staging themselves, for "
    "the refusal whose record has this sha256. Never for git's own settings or where git is.\n"
    "The note is what the person was asked and what they answered, on one line (up to 500 characters), in your "
    "own words; name Roles or \"the human\", never people; no personal data or secrets. Quote nothing from the "
    "settings file or the git change.")
SUMMARY_HELP = (
    "summary [<package>]\n"
    "Shows what the final approval covers: the counts of changed files and their risky kinds, the outcome of each "
    "final check, how many documents and decision records are drafted, and a since value, which you hand back to "
    "mw production answer to approve. It changes nothing.\n"
    "Refused except at the final approval, and refused when a file changed after the final checks read it.")
ANSWER_HELP = ("record a person's answer to a stage that waits for one. To approve the final approval, --since is "
               "required: it is the value mw production summary printed with what the person was shown.")
SAY_HELP = (
    "say [<package>] [--path <path>] [--since <value>], with the person's words on standard input\n"
    "say [<package>] --withdraw [--since <value>]\n"
    "Records one line of the person's own words, at most 500 characters, read from standard input in the quoted "
    "here-document the guide shows, never from the command line. mw keeps them in one record, and no command prints "
    "them. The dispatch at the build, the test, the review, the review of the whole change and the privacy read "
    "names that record.\n"
    "--path names a file or folder the words say holds made-up data: at most 20 ordinary files, and no environment, "
    "key, credential, git or agent settings file. That entry is dropped once the data there changes.\n"
    "--withdraw takes back every entry. When a Role was already given the current step, --since is required: the "
    "value that step's dispatch printed. The new since value is then printed last.")
RUN_NOTE_HELP = (
    "note [<package>] <task> --note <text>\n"
    "Adds one line to the run's notes file. Nothing else writes it, and no command prints it.\n"
    "The note is one line of up to 500 characters, in your own words: what happened and why. Name Roles or "
    "\"the human\", never people. Paths from the project's top folder only. Never paste text from a report, a "
    "card, a record or a command's output, and never include personal data, an environment value or a secret.")


def _build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="mw", description="Masterwork project tool")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True
    mig = sub.add_parser("migrate", help="schema versioning")
    mig_sub = mig.add_subparsers(dest="action", metavar="<action>")
    mig_sub.required = True
    mig_sub.add_parser("check", help="report files with a missing or newer schema_version")
    pkg = sub.add_parser("package", help="work packages")
    pkg_sub = pkg.add_subparsers(dest="action", metavar="<action>")
    pkg_sub.required = True
    create = pkg_sub.add_parser("create", help="create a package")
    create.add_argument("slug", nargs="?")
    create.add_argument("--slug", dest="slug_opt", help=argparse.SUPPRESS)
    create.add_argument("--kind", required=True, help="one of: %s" % ", ".join(package.KINDS))
    create.add_argument("--title", required=True)
    create.add_argument("--owner")
    create.add_argument("--brief")
    _named(pkg_sub.add_parser("status", help="describe a package, or list them all"))
    pkg_sub.add_parser("list", help="list the open packages, marking the current one")
    _named(pkg_sub.add_parser("resume", help="make a package the current one"))
    esc = sub.add_parser("escalation", help="disagreements between Roles")
    esc_sub = esc.add_subparsers(dest="action", metavar="<action>")
    esc_sub.required = True
    eopen = esc_sub.add_parser("open", help="open an escalation and print its card")
    _named(eopen)
    eopen.add_argument("--roles", required=True, help="comma-separated Role ids")
    eopen.add_argument("--artifacts", required=True, help="comma-separated canon:/package: references")
    eopen.add_argument("--question", required=True)
    eopen.add_argument("--position", action="append", default=[], help='"role: text" (repeatable)')
    settle = esc_sub.add_parser("settle", help="settle an internal escalation as the owning Role")
    _named(settle, "E-id")
    settle.add_argument("--owner-role", required=True)
    settle.add_argument("--decision", required=True)
    eres = esc_sub.add_parser("resolve", help="record the human's answer to a user-facing or dangerous escalation")
    _named(eres, "E-id")
    eres.add_argument("--decision", required=True)
    _named(esc_sub.add_parser("paused-roles", help="list the Roles paused by open disagreements"))
    _named(pkg_sub.add_parser("advance", help="move a package to its next state"), "state")
    amd = pkg_sub.add_parser("amend", help="return an approved package to shaping")
    _named(amd)
    amd.add_argument("--reason", required=True)
    _named(pkg_sub.add_parser("finish", help="write an approved package's drafts into the project"))
    _named(pkg_sub.add_parser("abandon", help="archive an abandoned package"))
    _named(pkg_sub.add_parser("conflicts", help="list overlapping amendments in other open packages"))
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
    scr = sub.add_parser("screening", help="security and privacy screening")
    scr_sub = scr.add_subparsers(dest="action", metavar="<action>")
    scr_sub.required = True
    srec = scr_sub.add_parser("record", help="record a screening outcome")
    _named(srec, "role", "clear|flagged", "note")
    srev = scr_sub.add_parser("reviewed", help="mark a flagged screen as fully reviewed")
    _named(srev, "role", "note")
    _named(scr_sub.add_parser("plan-read", description=PLAN_READ_HELP,
                              formatter_class=argparse.RawDescriptionHelpFormatter,
                              help="record the Security Engineer's read of a package's production plan; approval "
                                   "needs one that is clear or reviewed, for the plan as it is now"),
           "clear|flagged|reviewed", "note")
    onb = sub.add_parser("onboarding", help="the user's onboarding marker")
    onb_sub = onb.add_subparsers(dest="action", metavar="<action>")
    onb_sub.required = True
    onb_sub.add_parser("mark-toured", help="record that this user has taken the tour")
    cn = sub.add_parser("canon", help="project documents")
    cn_sub = cn.add_subparsers(dest="action", metavar="<action>")
    cn_sub.required = True
    sset = cn_sub.add_parser("set-state", help="set a project document's state in the package's drafted index")
    _named(sset, "file", "state")
    sset.add_argument("--reason")
    sset.add_argument("--escalation")
    amend = cn_sub.add_parser("amend", help="declare a section of a project document this package changes")
    _named(amend, "ref")
    base = cn_sub.add_parser("baseline", help="record a document as it is now as the draft's starting point")
    _named(base, "file")
    prod = sub.add_parser("production", help="production state of an approved package",
                          description=PRODUCTION_HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    prod_sub = prod.add_subparsers(dest="action", metavar="<action>")
    prod_sub.required = True
    _named(prod_sub.add_parser("start", help="start production of an approved package that has a production plan"))
    pdisp = prod_sub.add_parser("dispatch", description=DISPATCH_HELP,
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                help="begin the current stage again under a new step and print what to give its "
                                     "Role; refused where no Role works")
    _named(pdisp)
    pdisp.add_argument("--since", help="the value the last dispatch of this step printed; needed when a Role was "
                                       "already given the step")
    pdisp.add_argument("--begin-again", action="store_true",
                       help="begin a step a Role was already given without its since value; logged and counted")
    ppass = prod_sub.add_parser("pass", description=PASS_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
                                help="record a stage's file as passed and move to the next stage")
    _named(ppass, "task", "stage")
    ppass.add_argument("--since", help=SINCE_HELP)  # a missing value is refused in plain words, not as a usage error
    pfail = prod_sub.add_parser("fail", help="record that a check failed and go back")
    _named(pfail, "task", "stage")
    pfail.add_argument("--reopen", help=REOPEN_HELP)
    pfail.add_argument("--since", help=SINCE_HELP)
    pacc = prod_sub.add_parser("accept-change", description=ACCEPT_HELP,
                               formatter_class=argparse.RawDescriptionHelpFormatter,
                               help="record that the person made a change to agent settings files, commits, "
                                    "branches or staging themselves; bound to one refusal")
    _named(pacc, "task", "stage", "record-sha256")
    pacc.add_argument("--since", help=SINCE_HELP)
    pacc.add_argument("--note", help=NOTE_HELP)
    psay = prod_sub.add_parser("say", description=SAY_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
                               help="record one line of the person's own words, read from standard input, for the "
                                    "Roles; or take them back")
    _named(psay)
    psay.add_argument("--path", help="a file or folder the words say holds made-up data, from the project's top "
                                     "folder")
    psay.add_argument("--since", help="the value the last dispatch of this step printed; needed when a Role was "
                                      "already given the step")
    psay.add_argument("--withdraw", action="store_true", help="take back every entry; nothing is read")
    pnote = prod_sub.add_parser("note", description=RUN_NOTE_HELP,
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                help="add one line to the run's notes file; nothing else writes it")
    _named(pnote, "task")
    pnote.add_argument("--note", help="one line, up to 500 characters, in your own words")
    pans = prod_sub.add_parser("answer", help=ANSWER_HELP, description=ANSWER_HELP)
    _named(pans, "task", "stage", "approve|reject")
    pans.add_argument("--note", help=NOTE_HELP)  # a missing note is refused in plain words, not as a usage error
    pans.add_argument("--reopen", help=REOPEN_HELP)
    pans.add_argument("--since", help="the value mw production summary printed with what the person was shown")
    _named(prod_sub.add_parser("summary", description=SUMMARY_HELP,
                               formatter_class=argparse.RawDescriptionHelpFormatter,
                               help="print what the final approval covers; allowed only at the final approval"))
    _named(prod_sub.add_parser("status", help="show each task's stage and the answers recorded"))
    _named(prod_sub.add_parser("set-aside", description=SET_ASIDE_HELP,
                               formatter_class=argparse.RawDescriptionHelpFormatter,
                               help="set a plan aside so the package has no plan; only while it is being shaped, "
                                    "and nothing is deleted"))
    return parser


def _spoken(word: str) -> str:
    """A choice of words as the help says it, with no bar: `clear|flagged|reviewed` is `clear, flagged or reviewed`."""
    choices = word.split("|")
    return choices[0] if len(choices) == 1 else "%s or %s" % (", ".join(choices[:-1]), choices[-1])


def _named(parser: argparse.ArgumentParser, *rest: str) -> None:
    """Give a command an optional package name, followed by the words `rest`. The usage line keeps argparse's
    `a|b` form; the help says the choice in words."""
    shape = " ".join(["[<package>]", *("<%s>" % word for word in rest)])
    spoken = " ".join(["[<package>]", *("<%s>" % _spoken(word) for word in rest)])
    parser.add_argument("words", nargs="*", default=[], metavar="word", help=spoken)
    parser.set_defaults(arity=len(rest), usage_line="%s %s" % (parser.prog, shape))


def _name_and(words: List[str], arity: int) -> Tuple[Optional[str], List[str]]:
    """Split a command's words into the package name, if given, and the `arity` words after it."""
    if len(words) == arity:
        return None, list(words)
    if len(words) == arity + 1:
        return words[0], list(words[1:])
    raise ValueError("expected %d or %d words, got %d" % (arity, arity + 1, len(words)))


def _words(args: argparse.Namespace) -> Tuple[Optional[str], List[str]]:
    try:
        return _name_and(args.words, args.arity)
    except ValueError:
        raise UsageError("usage: %s (with that command's options)" % args.usage_line)


def _target(args: argparse.Namespace, root: Path) -> Tuple[str, List[str]]:
    """The open package a command is about, and the words after its name."""
    name, rest = _words(args)
    return package.resolve(root, name), rest


def _slug_args(argv: List[str]) -> List[str]:
    """Let a new package's name that starts with '-' reach validation instead of being read as a flag."""
    if len(argv) > 2 and argv[:2] == ["package", "create"]:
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
    if args.command == "migrate":
        return _migrate_check(cwd)
    root = project.find_root(cwd)
    if args.command == "package":
        return _package(args, root)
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
    if args.command == "production":
        return _production(args, root)
    return 1


def _migrate_check(cwd: Path) -> int:
    """`mw migrate check`: the problems found, one to a line, or one fixed line if the check itself stops. The
    session runs it when the session-start notice says to, so nothing from an exception is printed, not its type."""
    try:
        problems = migrate.check(project.find_root(cwd))
    except Exception:  # noqa: BLE001 - every failure, a refusal included, is the one fixed line
        print(MIGRATE_STOPPED)
        return 1
    if problems:
        print("\n".join(problems))
        return 1
    print("schema ok")
    return 0


def _production(args: argparse.Namespace, root: Path) -> int:
    slug, words = _target(args, root)
    if args.action == "start":
        print(production.start(root, slug))
    elif args.action == "dispatch":
        print(production.dispatch(root, slug, since=args.since, begin_again=args.begin_again))
    elif args.action == "pass":
        print(production.pass_stage(root, slug, *words, since=args.since, required=True))
    elif args.action == "fail":
        print(production.fail_stage(root, slug, *words, reopen=args.reopen, since=args.since, required=True))
    elif args.action == "accept-change":
        task, stage, record = words
        print(production.accept_change(root, slug, task, stage, record, args.since, args.note, required=True))
    elif args.action == "note":
        print(production.note(root, slug, words[0], args.note))
    elif args.action == "say":  # the words come on standard input only, never as an argument
        print(production.say(root, slug, sys.stdin, path=args.path, since=args.since, withdraw=args.withdraw))
    elif args.action == "answer":
        task, stage, word = words
        print(production.answer(root, slug, task, stage, word, args.note, reopen=args.reopen, since=args.since))
    elif args.action == "summary":
        print(production.summary(root, slug))
    elif args.action == "set-aside":
        print(production.set_aside(root, slug))
    else:
        print(production.status(root, slug))
    return 0


def _brief(args: argparse.Namespace, root: Path) -> int:
    if args.action == "create":
        b = briefs.create(root, args.title)
        print("created %s: %s" % (b.id, b.path.relative_to(root)))
    elif args.action == "status":
        b = briefs.set_status(root, args.id, args.status, package=args.package, reason=args.reason)
        print("%s: %s" % (refs.one_line(b.id), refs.one_line(b.status)))
    else:
        found = briefs.list_all(root)
        if not found:
            print("no briefs")
        for b in found:
            print("%s  %s  %s" % (refs.one_line(b.id), refs.one_line(b.status), refs.one_line(b.title)))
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
    slug, words = _target(args, root)
    if args.action == "record":
        role, outcome, note = words
        screening.record(root, slug, role, outcome, note)
        print("recorded %s: %s" % (role, outcome))
    elif args.action == "plan-read":
        outcome, note = words
        screening.plan_read(root, slug, outcome, note)
        print("recorded %s plan read: %s" % (screening.READER, outcome))
    else:
        role, note = words
        screening.reviewed(root, slug, role, note)
        print("recorded %s: reviewed" % role)
    return 0


def _canon(args: argparse.Namespace, root: Path) -> int:
    slug, words = _target(args, root)
    if args.action == "set-state":
        file, new_state = words
        canonedit.set_state(root, slug, file, new_state, reason=args.reason, escalation_id=args.escalation)
        print("%s: %s" % (file, new_state))
    elif args.action == "baseline":
        (file,) = words
        canonedit.record_baseline(root, slug, file)
        print("%s: starting point recorded" % file)
    else:
        (ref,) = words
        canonedit.declare_amendment(root, slug, ref)
        print("amends %s" % refs.one_line(ref))
    return 0


def _escalation(args: argparse.Namespace, root: Path) -> int:
    split = lambda text: [x.strip() for x in text.split(",") if x.strip()]  # noqa: E731
    slug, words = _target(args, root)
    if args.action == "open":
        esc = escalation.open(root, slug, split(args.roles), split(args.artifacts),
                              args.question, args.position)
        print(escalation.render_card(root, slug, esc.id))
    elif args.action == "settle":
        esc = escalation.settle_internal(root, slug, words[0], args.owner_role, args.decision)
        print("settled %s: %s" % (esc.id, refs.one_line(esc.resolution)))
    elif args.action == "resolve":
        esc = escalation.resolve(root, slug, words[0], args.decision)
        print("resolved %s: %s" % (esc.id, refs.one_line(esc.resolution)))
    else:
        paused = escalation.paused_roles(root, slug)
        if paused == "*":
            print("all Roles are paused (a dangerous disagreement is open)")
        else:
            print("\n".join(paused) if paused else "no Roles are paused")
    return 0


def _print_finished(root: Path, slug: str, result: finish.Result) -> None:
    print("finished package %s." % slug)
    if not result.written:
        print("Nothing to write; the package is archived.")
        return
    print("Wrote these files. They are not committed:")
    for path in result.written:
        print("  %s" % path.relative_to(root).as_posix())


def _package(args: argparse.Namespace, root: Path) -> int:
    if args.action == "create":
        slug = args.slug_opt if args.slug_opt is not None else args.slug
        if slug is None:
            raise GuardError("a package name is required. Name it after create: mw package create <name> --kind "
                             "<kind> --title '<title>'")
        m = package.create(root, slug, args.title, args.kind, owner=args.owner, brief=args.brief)
        print("created package %s" % m.slug)
        return 0
    if args.action == "list":
        print(package.listing(root))
        return 0
    if args.action == "status":
        name, _ = _words(args)
        slug = package.current(root) if name is None else package.resolve(root, name)
        if slug is None:  # with no name and no current package, what `mw package list` prints
            print(package.listing(root))
            return 0
        print(package.describe(root, slug))
        m = package.load(root, slug)  # more lines, only for a package that has a plan or is in production
        for line in (screening.plan_read_line(root, m), production.status_line(root, m)):
            if line is not None:
                print(line)
        return 0
    slug, words = _target(args, root)
    if args.action == "advance":
        m = state.advance(root, slug, words[0])
        print("package %s is now %s" % (m.slug, m.state))
    elif args.action == "amend":
        before = package.load(root, slug)
        was_running, was_read = before.state == "in-production", before.plan_read is not None
        m = state.amend(root, slug, args.reason)
        print("package %s returned to shaping" % m.slug)
        if was_read:
            print("the security read of the plan no longer counts, because the package went back to shaping. The "
                  "plan needs a new read.")
        if was_running:
            print("production was reset, except where the run began and the reasons for a closer security review; "
                  "the files in %s/factory/ were left where they are."
                  % package.dir_for(root, slug).relative_to(root).as_posix())
    elif args.action == "conflicts":
        found = conflicts.find(root, slug)
        for other, ours, theirs in found:
            print("%s: %s overlaps %s" % (other, ours, theirs))
        if not found:
            print("no conflicts")
    elif args.action == "finish":
        _print_finished(root, slug, finish.finish(root, slug))
    elif args.action == "abandon":
        warning = finish.abandon(root, slug)
        if warning:
            print(warning)
        print("abandoned package %s" % slug)
    else:
        m = package.resume(root, slug)
        print("resumed package %s (%s)" % (m.slug, m.state))
    return 0


def main(argv: List[str], cwd: Optional[Path] = None) -> int:
    """Run one command. Everything goes to standard output through the gate, and nothing to standard error."""
    real_out, real_err = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = _Gate(real_out)
    try:
        return _main(argv, cwd)
    finally:
        sys.stdout, sys.stderr = real_out, real_err


def _main(argv: List[str], cwd: Optional[Path]) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(_slug_args(list(argv)))
    except SystemExit as exc:
        return 0 if exc.code in (0, None) else 1
    try:
        return _dispatch(args, cwd if cwd is not None else Path.cwd())
    except GuardError as exc:
        print("refused: %s" % exc)
        return 2
    except UsageError as exc:
        print(str(exc))
        return 1
    except yamlsub.YamlSubsetError as exc:  # the parser's own message can quote the file: its label and line only
        print(PARSE_ERROR % (exc.source, exc.line) if exc.line > 0 else UNEXPECTED % type(exc).__name__)
        return 1
    except GitError:  # git's own text is never printed
        print(GIT_ERROR)
        return 1
    except MasterworkError as exc:
        print("error: %s" % exc)
        return 1
    except Exception as exc:  # noqa: BLE001 - no traceback and no exception text reaches the output
        print(UNEXPECTED % type(exc).__name__)
        return 1
