"""What `mw` prints: plain lines, whatever a record, a folder name or an argument holds.

The sweep runs every leaf command the parser defines, and `--help` for every command, twice:

- once with hostile records and arguments: titles, questions, positions, decisions, a brief, folder names and words
  on the command line that hold control characters, a line break followed by a forged `refused:` line, and a
  marker. No output may hold a character the gate replaces, and no line after the first may begin `refused:`;
- once with records made only of plain ASCII, to check `mw`'s own words: ASCII only, no `==`, and no pipe or
  ellipsis outside the usage line.

No test here checks colour as such. Colour needs ESC, and the gate lets no ESC through, so the character rule
already rules colour out.
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import pytest

from conftest import gate_problems, run_mw, save_index
from masterwork import canon, cli, frontmatter, package
from test_production import PLAN, art, task_record, touch, write_plan

SLUG = "export-csv"  # the package the production helpers work on
MARKER = "zzmarkerzz"
FORGED = "refused: forged %s" % MARKER
# Every kind of character the gate must replace, then a line break and a forged refusal.
HOSTILE = "a\x1b[31mb\rc\x08d\x7fe\x9bf g h​i️jk\tl\x00m\x85n\nrefused: forged %s" % MARKER
PLAIN = "Plain words for a record"
LIMIT = 350  # the longest line the Accessibility Specialist allows (R7), held for every line the sweep provokes


def _leaves(parser: argparse.ArgumentParser, prefix=()):
    """Every command the parser defines that takes no further command word."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, sub in action.choices.items():
                yield from _leaves(sub, prefix + (name,))
            return
    yield prefix


LEAVES = sorted(_leaves(cli._build_parser()))
GROUPS = sorted({leaf[:n] for leaf in LEAVES for n in range(len(leaf))})


class Sweep:
    def __init__(self, root: Path):
        self.root, self.runs = root, []

    def run(self, *argv: str):
        code, out = run_mw(self.root, *argv)
        self.runs.append((argv, code, out))
        return code, out

    def ok(self, *argv: str) -> str:
        code, out = self.run(*argv)
        assert code == 0, (argv, out)
        return out

    def say(self, *argv: str, words: str):
        """`mw production say`, with the words on standard input."""
        class Words:
            buffer = io.BytesIO((words + "\n").encode("utf-8"))

            @staticmethod
            def isatty():
                return False

        old, sys.stdin = sys.stdin, Words()
        try:
            return self.run("production", "say", *argv)
        finally:
            sys.stdin = old

    def leaves_run(self):
        found = set()
        for argv, _, _ in self.runs:
            if "--help" in argv:
                continue
            found.update(leaf for leaf in LEAVES if tuple(argv[:len(leaf)]) == leaf)
        return found


def _plant_free_text(root: Path, slug: str, text: str) -> None:
    """Put `text`, line break and all, in each free-text field of a package's record, as a hand edit would."""
    m = package.load(root, slug)
    m.title = text
    for esc in m.escalations:
        esc.question, esc.positions = text, ["visual-designer: %s" % text]
        if esc.resolution is not None:
            esc.resolution = text
    package.save(root, m)


def _since(out: str) -> str:
    last = out.rstrip("\n").splitlines()[-1]
    return last[len("since "):] if last.startswith("since ") else "0" * 64


def _sweep(root: Path, text: str, odd_folder: str) -> Sweep:
    s = Sweep(root)
    run, ok = s.run, s.ok
    for leaf in [()] + GROUPS[1:] + LEAVES:
        ok(*leaf, "--help")

    ok("onboarding", "mark-toured")
    # a folder in .masterwork/packages whose name is not a package name, and a brief file with an odd name
    odd = root / ".masterwork" / "packages" / odd_folder
    odd.mkdir(parents=True)
    (odd / "package.md").write_text("---\nschema_version: 3\n---\n", encoding="utf-8")
    run("migrate", "check")

    # briefs and explorations
    ok("brief", "create", "--title", "%s one" % text)
    ok("brief", "create", "--title", "%s two" % text)
    brief = next((root / ".masterwork" / "briefs").glob("B-0001-*.md"))
    brief.write_text(brief.read_text(encoding="utf-8").replace("title: ", "title: %s\nold_title: " % _quoted(text), 1),
                     encoding="utf-8")
    ok("brief", "list")
    ok("brief", "status", "B-0001", "declined", "--reason", text)
    run("brief", "status", text, "taken", "--package", "x")
    run("brief", "status", "B-0002", text)
    ok("exploration", "record", "--idea", "%s::%s" % (text, text))
    run("exploration", "record", "--idea", text)

    # a package shaped by hand
    run("package", "create", text, "--kind", "feature", "--title", "t")
    run("package", "create", "x", "--kind", text, "--title", "t")
    run("package", "create", "x", "--kind", "feature", "--title", "t", "--brief", text)
    ok("package", "create", "demo", "--kind", "feature", "--title", text, "--brief", "B-0002")
    ok("package", "list")
    ok("package", "status")
    ok("package", "status", "demo")
    run("package", "status", text)
    run("package", "resume", text)
    ok("package", "resume", "demo")
    run("package", "advance", "demo", text)
    ok("package", "advance", "demo", "shaping")
    ok("escalation", "open", "demo", "--roles", "visual-designer", "--artifacts", "canon:DESIGN.md",
       "--question", text, "--position", "visual-designer: %s" % text)
    ok("escalation", "open", "demo", "--roles", "technical-architect", "--artifacts", "canon:ARCHITECTURE.md",
       "--question", text, "--position", "technical-architect: %s" % text)
    run("escalation", "open", "demo", "--roles", text, "--artifacts", "canon:DESIGN.md", "--question", "q")
    run("escalation", "open", "demo", "--roles", "visual-designer", "--artifacts", text, "--question", "q")
    run("escalation", "open", "demo", "--roles", "visual-designer", "--artifacts", "canon:%s" % text,
        "--question", "q")
    run("escalation", "open", "demo", "--roles", "visual-designer", "--artifacts", "package:visual-designer/../%s"
        % text, "--question", "q")
    ok("escalation", "paused-roles", "demo")
    run("escalation", "settle", "demo", text, "--owner-role", "technical-architect", "--decision", "d")
    run("escalation", "settle", "demo", "E-002", "--owner-role", text, "--decision", "d")
    ok("escalation", "settle", "demo", "E-002", "--owner-role", "technical-architect", "--decision", text)
    run("escalation", "resolve", "demo", text, "--decision", "d")
    ok("escalation", "resolve", "demo", "E-001", "--decision", text)
    _plant_free_text(root, "demo", text)
    ok("package", "status", "demo")
    ok("package", "status")
    ok("package", "list")
    run("screening", "record", "demo", text, "clear", "n")
    run("screening", "record", "demo", "security-engineer", text, "n")
    ok("screening", "record", "demo", "security-engineer", "flagged", text)
    ok("screening", "reviewed", "demo", "security-engineer", text)
    run("screening", "reviewed", "demo", text, "n")
    run("screening", "plan-read", "demo", "clear", text)
    run("screening", "plan-read", "demo", text, "n")
    ok("canon", "set-state", "demo", "DESIGN.md", "present")
    run("canon", "set-state", "demo", text, "present")
    run("canon", "set-state", "demo", "DESIGN.md", text)
    run("canon", "set-state", "demo", "DESIGN.md", "not-applicable", "--reason", text)
    run("canon", "set-state", "demo", "SECURITY.md", "not-applicable", "--reason", "r", "--escalation", text)
    ok("canon", "amend", "demo", "canon:DESIGN.md#colour")
    run("canon", "amend", "demo", text)
    run("canon", "amend", "demo", "canon:%s" % text)
    run("canon", "amend", "demo", "canon:DESIGN.md#%s" % text)
    ok("canon", "baseline", "demo", "DESIGN.md")
    run("canon", "baseline", "demo", text)
    ok("package", "conflicts", "demo")
    run("package", "advance", "demo", "approved")
    ok("screening", "record", "demo", "privacy-engineer", "clear", "n")
    ok("package", "advance", "demo", "approved")
    run("package", "advance", "demo", "shaping")
    ok("package", "amend", "demo", "--reason", text)
    ok("screening", "record", "demo", "security-engineer", "clear", "n")
    ok("screening", "record", "demo", "privacy-engineer", "clear", "n")
    ok("package", "advance", "demo", "approved")

    # every field of a record that mw prints or decides by, hand-edited to hold the text: turned away, unrepeated
    ok("package", "create", "forms", "--kind", "feature", "--title", "t")
    record = package.dir_for(root, "forms") / "package.md"
    kept = record.read_bytes()
    for field, value in _form_edits(text):
        meta, body = frontmatter.split(kept.decode("utf-8"), "package.md")
        if field.startswith("escalation "):
            meta["escalations"] = [dict(ESCALATION, **{field.split(" ", 1)[1]: value})]
        else:
            meta[field] = value
        record.write_text(frontmatter.join(meta, body), encoding="utf-8")
        # abandoning prints the brief's id, so a hand-edited brief is turned away before anything moves
        also = (("package", "abandon", "forms"),) if field == "brief" else ()
        for argv in (("package", "status", "forms"), ("package", "list"), ("package", "conflicts", "forms"),
                     ("package", "advance", "forms", "shaping")) + also:
            code, out = run(*argv)
            own = [line for line in out.split("\n") if not line[2:].startswith("demo ")]  # demo's title is text
            assert not [line for line in own if MARKER in line], (field, argv, out)
        if "\n" in text:  # plain words are a valid reference, say: only the hostile text is always turned away
            assert run("package", "status", "forms") == (
                1, "error: package.md: %s is not in the form mw writes (package forms)\n" % field)
    record.write_bytes(kept)

    # a package with a plan, run in production
    ok("package", "create", SLUG, "--kind", "feature", "--title", text)
    write_plan(root)
    ok("package", "advance", SLUG, "shaping")
    ok("screening", "record", SLUG, "security-engineer", "clear", "n")
    ok("screening", "record", SLUG, "privacy-engineer", "clear", "n")
    ok("screening", "plan-read", SLUG, "clear", text)
    ok("package", "advance", SLUG, "approved")
    ok("package", "status", SLUG)
    ok("production", "start", SLUG)
    ok("production", "status", SLUG)
    since = _since(ok("production", "dispatch", SLUG))
    touch(root, "store")
    art(root, "store", "build", task_record(root, "store")["step"])
    ok("production", "pass", SLUG, "store", "build", "--since", since)
    s.say(SLUG, words=text)
    s.say(SLUG, "--path", text, words="plain words")
    s.say(SLUG, "--path", "src", words="plain words")
    s.say(SLUG, words="plain words for the record")
    ok("production", "status", SLUG)
    s.say(SLUG, "--withdraw", words="")
    s.say(SLUG, "--withdraw", words="")
    run("production", "note", SLUG, "store", "--note", text)
    ok("production", "note", SLUG, "store", "--note", "a note in plain words")
    run("production", "note", SLUG, "store", "--note", "")
    run("production", "pass", SLUG, text, "test", "--since", since)
    run("production", "pass", SLUG, "store", text, "--since", text)
    run("production", "fail", SLUG, "store", "build", "--since", since)
    run("production", "fail", SLUG, "store", "test", "--reopen", text, "--since", since)
    run("production", "accept-change", SLUG, "store", "test", text, "--since", text, "--note", text)
    run("production", "answer", SLUG, "store", "test", text, "--note", text)
    run("production", "answer", SLUG, "package", "human-approval", "approve", "--note", text, "--since", text)
    run("production", "summary", SLUG)
    ok("production", "status", SLUG)
    ok("package", "status", SLUG)

    # setting a plan aside, finishing and abandoning
    ok("package", "create", "aside", "--kind", "feature", "--title", text)
    (package.dir_for(root, "aside") / "production-plan.md").write_text(PLAN, encoding="utf-8")
    ok("production", "set-aside", "aside")
    code, _ = run("package", "finish", "demo")  # a hostile reason in the drafted index is refused, so it is kept
    assert code == 0 or text != PLAIN
    if code != 0:
        ok("package", "abandon", "demo")
    ok("package", "abandon", "aside")

    # an adoption whose drafted index has a hand-added undecided entry holding the text, as its name
    ok("package", "create", "adopt", "--kind", "adoption", "--title", "t")
    index = package.dir_for(root, "adopt") / "canon" / "index.md"
    entries = canon.load_index(index)
    entries.append(canon.CanonEntry(file=text, owner="technical-architect", state="undecided", reason=None,
                                    user_facing=False, dangerous=False))
    save_index(index, entries)
    ok("package", "advance", "adopt", "shaping")
    code, out = run("package", "advance", "adopt", "approved")
    assert code == 2 and MARKER not in out and text not in out, out
    ok("package", "status", "adopt")
    ok("package", "abandon", "adopt")
    run("package", "finish", text)
    run("package", "abandon", text)
    run("package", "conflicts", text)
    run("package", "amend", text, "--reason", "r")
    ok("package", "list")
    ok("package", "status")
    run("brief", "list", text)
    run(text)
    return s


ESCALATION = {"id": "E-001", "class": "internal", "roles": ["technical-architect"],
              "artifacts": ["canon:ARCHITECTURE.md"], "question": "q", "positions": [], "status": "open",
              "resolution": None}


def _form_edits(text: str):
    """Each field of a package's record that has a fixed form, holding `text` (a line break and a marker, in the
    hostile run). yamlsub reads no mapping key with a line break, so a key holds the text's printable words."""
    word = "".join(c for c in text if c.isalnum()) or "x"
    return [("slug", text), ("kind", text), ("state", text), ("screening", {"security-engineer": text}),
            ("screening", {"security-engineer-%s" % word: "pending"}), ("amends", ["canon:DESIGN.md#a" + text]),
            ("baselines", {"DESIGN.md": text}), ("baselines", {"%s.md" % word: None}),
            ("escalation id", "E-001" + text), ("escalation class", text), ("escalation status", text),
            ("escalation roles", [text]), ("escalation artifacts", ["canon:DESIGN.md#" + text]), ("brief", text)]


def _quoted(text: str) -> str:
    """`text` as a double-quoted YAML string, the way a hand edit would put a line break in a record."""
    escapes = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return '"%s"' % "".join(escapes.get(c, c) for c in text)


@pytest.fixture
def home(tmp_path_factory, monkeypatch):
    folder = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(folder))
    return folder


def _assert_common(s: Sweep, root: Path, home: Path) -> None:
    missing = sorted(set(LEAVES) - s.leaves_run())
    assert not missing, "leaf commands the sweep never ran: %s" % missing
    found = []
    for argv, code, out in s.runs:
        lines = out.split("\n")
        checks = [
            ("exit code", code in (0, 1, 2)),
            ("character the gate replaces", not gate_problems(out)),
            ("line ending in CR", not any(line.endswith("\r") for line in lines)),
            ("a second refused: line", not [line for line in lines[1:] if line.startswith("refused:")]),
            ("project path", str(root) not in out and str(root.resolve()) not in out),
            ("home path", str(home) not in out and str(home.resolve()) not in out),
        ]
        found += ["%s: %r\n%s" % (what, argv, out) for what, held in checks if not held]
    assert not found, "\n\n".join(found)


def test_every_command_prints_plain_lines(initialized, home):
    """Hostile records, folder names and arguments: nothing the gate replaces, and no forged line."""
    root = initialized
    s = _sweep(root, HOSTILE, "Odd\x1b[2JName\nrefused: forged %s" % MARKER)
    _assert_common(s, root, home)
    shown = "".join(out for _, _, out in s.runs)
    for char in ("\x1b", "\r", "\x08", "\x7f", "\x9b", " "):
        assert "[U+%04X]" % ord(char) in shown, char
    assert "[U+000A]refused: forged %s" % MARKER in shown  # a line break in a record shows as its code point
    assert "\\nrefused: forged %s" % MARKER in shown  # a word repeated in a refusal shows as %r shows it


def _usage_block(lines):
    """Which lines belong to a usage line: the line that starts `usage:` and the indented lines argparse wraps
    it onto."""
    inside, flags = False, []
    for line in lines:
        if line.startswith("usage:"):
            inside = True
        elif not line.startswith(" ") or not line.strip():
            inside = False
        flags.append(inside)
    return flags


def test_mws_own_words_are_plain_ascii(initialized, home):
    """Records made only of plain ASCII, so everything else in the output is `mw`'s own words."""
    root = initialized
    s = _sweep(root, PLAIN, "Odd Name")
    _assert_common(s, root, home)
    found = []
    for argv, code, out in s.runs:
        lines = out.split("\n")
        if not out.isascii():
            found.append("not ASCII: %r\n%s" % (argv, out))
        if "==" in out:
            found.append("==: %r\n%s" % (argv, out))
        for line, in_usage in zip(lines, _usage_block(lines)):
            if not in_usage and ("|" in line or "..." in line):
                found.append("pipe or ellipsis: %r\n%s" % (argv, line))
            if len(line) > LIMIT:
                found.append("%d characters: %r\n%s" % (len(line), argv, line))
    assert not found, "\n\n".join(found)


def test_the_sweep_knows_every_leaf_command():
    assert len(LEAVES) == 36
    assert ("production", "accept-change") in LEAVES and ("migrate", "check") in LEAVES
