"""The seatbelt hook on the two building Roles' calls (`hook_tool.py`, `masterwork/roleguard.py`).

It acts only on the Engineer's and the Test Engineer's calls, and only refuses: an Edit or Write outside the project,
in git's folder or to `.claude/` or `.mcp.json`; a shell command that runs git with anything but status, diff, log, ls-files or rev-parse;
a shell command that runs `mw`. It prints one fixed answer or nothing, and always exits 0. It is a seatbelt, never a
limit: `sh -c`, a script file or a one-liner gets round it.
"""
from __future__ import annotations

import ast
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import git, make_git_repo
from masterwork import changes, project, roleguard

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
SCRIPTS = PLUGIN / "scripts"
HOOK = SCRIPTS / "hook_tool.py"
MODULE = SCRIPTS / "masterwork" / "roleguard.py"
ENGINEER, TEST_ENGINEER = "masterwork:engineer", "masterwork:test-engineer"
MARK = "MARKER-7f3a"


def _event(tool, tool_input, cwd, agent=ENGINEER, **extra):
    event = {"session_id": MARK + "-session", "transcript_path": "/home/" + MARK + "/t.jsonl", "cwd": str(cwd),
             "permission_mode": "default", "hook_event_name": "PreToolUse", "tool_name": tool,
             "tool_input": tool_input, "tool_use_id": MARK + "-use", "agent_id": MARK + "-agent"}
    if agent is not None:
        event["agent_type"] = agent
    event.update(extra)
    return event


def _bash(command, cwd="/project", agent=ENGINEER):
    return roleguard.decide(_event("Bash", {"command": command, "description": MARK}, cwd, agent))


def _write(file_path, cwd, tool="Write", agent=ENGINEER):
    tool_input = {"file_path": str(file_path), "content": MARK} if tool == "Write" else \
        {"file_path": str(file_path), "old_string": MARK, "new_string": MARK}
    return roleguard.decide(_event(tool, tool_input, cwd, agent))


def _run(stdin_text, cwd):
    return subprocess.run([sys.executable, str(HOOK)], input=stdin_text, capture_output=True, text=True,
                          cwd=str(cwd))


def _frontmatter_tools(path):
    match = re.search(r"^tools: (.*)$", path.read_text(encoding="utf-8"), re.M)
    return [t.strip() for t in match.group(1).split(",")] if match else []


def test_the_names_are_the_shipped_roles_with_a_shell():
    """A third Role given a shell fails here, so the hook's names never fall out of step with the roster."""
    plugin_name = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    with_a_shell = {"%s:%s" % (plugin_name, f.stem) for f in sorted((PLUGIN / "agents").glob("*.md"))
                    if "Bash" in _frontmatter_tools(f)}
    assert roleguard.ROLES == with_a_shell == {ENGINEER, TEST_ENGINEER}


def _module_imports(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add("." * node.level + (node.module or ""))
    return names


def test_the_hot_path_imports():
    """Every Bash, Edit and Write call in every session starts this: it loads only json, os and sys, never the
    rest of `mw`, and opens no file."""
    assert _module_imports(MODULE) == {"__future__", "json", "os", "sys"}
    assert _module_imports(HOOK) == {"os", "sys", "masterwork"}
    calls = [n for n in ast.walk(ast.parse(MODULE.read_text(encoding="utf-8"))) if isinstance(n, ast.Call)]
    assert [c.lineno for c in calls if isinstance(c.func, ast.Name) and c.func.id == "open"] == []
    attributes = {c.func.attr for c in calls if isinstance(c.func, ast.Attribute)}
    assert not attributes & {"open", "fdopen", "system", "popen", "remove", "unlink", "mkdir", "makedirs",
                             "rename", "replace", "write_text", "listdir", "scandir", "walk", "stat"}


def test_only_deny():
    """It never answers allow or ask, which would skip the person's own prompt, and never changes a call."""
    constants = [n.value for n in ast.walk(ast.parse(MODULE.read_text(encoding="utf-8")))
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    assert "allow" not in constants and "ask" not in constants
    assert not any("updatedInput" in c for c in constants)
    assert len(roleguard.REASONS) == 4
    for rule, reason in roleguard.REASONS.items():
        assert roleguard.answer(rule) == {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}
        assert reason.startswith("Masterwork refused this ") and reason.endswith(", and return blocked.")


def _malformed(cwd):
    yield ""
    yield "not json " + MARK
    yield json.dumps([MARK])
    yield json.dumps(MARK)
    yield "{" + MARK
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Bash", "tool_input": MARK, "cwd": MARK})
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Bash", "tool_input": {"command": [MARK]}})
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Write", "tool_input": {"file_path": 7}, "cwd": str(cwd)})
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Write", "tool_input": {"file_path": MARK}, "cwd": None})
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Write", "tool_input": {"file_path": MARK},
                      "cwd": "relative/" + MARK})
    yield json.dumps({"agent_type": ENGINEER, "tool_name": "Write",
                      "tool_input": {"file_path": "a\u0000" + MARK}, "cwd": str(cwd)})
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK}, cwd, agent=[ENGINEER]))
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK}, cwd, agent=7))
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK}, cwd, agent=None))
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK}, cwd, agent="masterwork:code-reviewer"))
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK}, cwd, agent="other:engineer"))
    yield json.dumps(_event("Bash", {"command": "pytest " + MARK}, cwd))
    yield json.dumps(_event("Read", {"file_path": str(cwd / ".git" / "config")}, cwd))


def _refused(cwd):
    yield json.dumps(_event("Bash", {"command": "git commit -m " + MARK, "description": MARK}, cwd))
    yield json.dumps(_event("Bash", {"command": "python3 /" + MARK + "/scripts/mw.py production pass"}, cwd,
                            agent=TEST_ENGINEER))
    yield json.dumps(_event("Write", {"file_path": str(cwd / ".claude" / MARK), "content": MARK}, cwd))
    yield json.dumps(_event("Edit", {"file_path": "/" + MARK + "/elsewhere.py", "old_string": MARK,
                                     "new_string": MARK}, cwd))


def _check_output(out, err, code, may_refuse):
    assert code == 0
    assert err == ""
    assert MARK not in out
    if out == "":
        return
    assert may_refuse
    answer = json.loads(out)
    assert answer in [roleguard.answer(rule) for rule in roleguard.REASONS]
    assert out == json.dumps(answer) + "\n"


def test_output_is_silence_or_a_fixed_answer(tmp_path, monkeypatch, capsys):
    """Whatever it is given, the hook exits 0, writes nothing on standard error, and prints nothing or one fixed
    answer holding nothing from the call: no command, path, folder, id or marker."""
    (tmp_path / ".git").mkdir()
    cases = [(text, False) for text in _malformed(tmp_path)] + [(text, True) for text in _refused(tmp_path)]
    for text, may_refuse in cases:
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))
        assert roleguard.main() == 0
        captured = capsys.readouterr()
        _check_output(captured.out, captured.err, 0, may_refuse)
        if may_refuse:
            assert captured.out != "", text

    def boom(event):
        raise RuntimeError(MARK)
    monkeypatch.setattr(roleguard, "decide", boom)
    monkeypatch.setattr(sys, "stdin", io.StringIO(next(_refused(tmp_path))))
    assert roleguard.main() == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_the_script_is_silent_or_answers_once_and_writes_nothing(tmp_path):
    """Run as Claude Code runs it, a few calls through the real entry script: the same answers, and no file
    left in the project or the home folder (no log, no record), apart from Python's own bytecode cache."""
    project_dir, home = tmp_path / "project", tmp_path / "home"
    project_dir.mkdir()
    (project_dir / ".git").mkdir()
    home.mkdir()
    before = sorted(p for p in tmp_path.rglob("*"))
    env = dict(os.environ, HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
    for text, may_refuse in [(t, False) for t in list(_malformed(project_dir))[:6]] + \
                            [(t, True) for t in _refused(project_dir)]:
        p = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True, text=True,
                           cwd=str(project_dir), env=env)
        _check_output(p.stdout, p.stderr, p.returncode, may_refuse)
        if may_refuse:
            assert p.stdout != ""
    assert sorted(p for p in tmp_path.rglob("*")) == before


def test_the_script_fails_open_when_its_module_cannot_be_imported(tmp_path):
    """A broken install or an old Python: the call goes ahead and nothing is printed."""
    scripts = tmp_path / "scripts"
    (scripts / "masterwork").mkdir(parents=True)
    (scripts / "hook_tool.py").write_text(HOOK.read_text(encoding="utf-8"), encoding="utf-8")
    (scripts / "masterwork" / "__init__.py").write_text("", encoding="utf-8")
    (scripts / "masterwork" / "roleguard.py").write_text("raise RuntimeError('%s')\n" % MARK, encoding="utf-8")
    p = subprocess.run([sys.executable, str(scripts / "hook_tool.py")], capture_output=True, text=True,
                       input=next(_refused(tmp_path)), cwd=str(tmp_path))
    assert (p.returncode, p.stdout, p.stderr) == (0, "", "")


class _Watched(dict):
    """An event that records which of its keys were read."""

    def __init__(self, *args):
        super().__init__(*args)
        self.read = []

    def get(self, key, default=None):
        self.read.append(key)
        return super().get(key, default)

    def __getitem__(self, key):
        self.read.append(key)
        return super().__getitem__(key)


def test_another_agents_call_passes_unread(tmp_path):
    """The main conversation, other plugins' agents and Masterwork's other Roles: decided on the agent name
    alone, before the tool's input is read."""
    (tmp_path / ".git").mkdir()
    for agent in (None, "masterwork:code-reviewer", "other:engineer", "Engineer", "masterwork:engineer "):
        for tool, tool_input in (("Bash", {"command": "git commit -m x"}),
                                 ("Write", {"file_path": str(tmp_path / ".git" / "config"), "content": "x"})):
            event = _Watched(_event(tool, tool_input, tmp_path, agent=agent))
            assert roleguard.decide(event) is None
            assert event.read == ["agent_type"]


@pytest.fixture
def tree(tmp_path):
    """A project with git's folder, a settings folder, a subfolder, links, and a folder outside it."""
    root = tmp_path / "project"
    for folder in ("src", "sub", ".claude", ".claude/worktrees/wt", "cfg", ".masterwork/packages/p/factory"):
        (root / folder).mkdir(parents=True)
    (root / ".git").mkdir()
    (root / ".claude" / "worktrees" / "wt" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    (root / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "out-link").symlink_to(outside)
    (root / "conf.json").symlink_to(root / ".claude" / "settings.json")
    linked = tmp_path / "linked-project"
    linked.symlink_to(root)
    return root, outside, linked


REFUSED_PATHS = [
    ("guarded", ".git/config"), ("guarded", "sub/.git/hooks/pre-commit"), ("guarded", ".GIT/config"),
    ("guarded", ".claude/worktrees/wt/.git"), ("guarded", ".claude/settings.json"),
    ("guarded", ".Claude/settings.local.json"), ("guarded", ".mcp.json"), ("guarded", ".MCP.json"),
    ("guarded", ".claude"), ("outside", "../elsewhere.py"), ("outside", "out-link/file.py"),
    ("guarded", "conf.json"), ("outside", "src/../../outside/x.py"),
]
PASSED_PATHS = ["src/a.py", "a.py", ".masterwork/packages/p/factory/build.md", "CLAUDE.md", "AGENTS.md",
                "CLAUDE.local.md", ".claude/worktrees/wt/src/a.py", "cfg/settings.json", ".github/workflows/x.yml",
                ".mcp.json.d/notes.md", ".claudex/a.md", "src/.gitignore", "src/git/a.py"]


@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_the_path_table(tree, tool):
    root, outside, linked = tree
    for rule, rel in REFUSED_PATHS:
        assert _write(root / rel, root, tool) == rule, rel
        assert _write(rel, root, tool) == rule, rel
    for rel in PASSED_PATHS:
        assert _write(root / rel, root, tool) is None, rel
        assert _write(rel, root, tool) is None, rel
    # an absolute path outside, and relative paths from a working folder in a subfolder
    assert _write(outside / "x.py", root, tool) == "outside"
    assert _write("a.py", root / "sub", tool) is None
    assert _write("../.git/config", root / "sub", tool) == "guarded"
    assert _write("../../outside/x.py", root / "sub", tool) == "outside"
    # the working folder reached through a link, and the reverse: judged where the write really lands
    assert _write(root / "src" / "a.py", linked, tool) is None
    assert _write(linked / "src" / "a.py", root, tool) is None
    assert _write(linked / ".claude" / "settings.json", root, tool) == "guarded"
    assert _write(root / ".git" / "config", linked, tool) == "guarded"
    # a settings folder that is a link to a folder inside the project is still a settings folder
    (root / ".claude" / "settings.json").unlink()
    (root / ".claude" / "worktrees" / "wt" / ".git").unlink()
    for folder in ((root / ".claude" / "worktrees" / "wt"), (root / ".claude" / "worktrees"), (root / ".claude")):
        folder.rmdir()
    (root / ".claude").symlink_to(root / "cfg")
    assert _write(".claude/settings.json", root, tool) == "guarded"
    # an unusable working folder or path passes: Claude Code always sends an absolute one
    for cwd in ("", "relative"):
        assert _write(".git/config", cwd, tool) is None


def test_a_linked_worktree_is_its_own_project(git_repo, tmp_path_factory):
    """In a linked worktree the real git folder and the main checkout's settings are outside the project."""
    worktree = tmp_path_factory.mktemp("worktrees") / "wt"
    git(git_repo, "worktree", "add", "-q", str(worktree))
    assert _write("src/a.py", worktree) is None
    assert _write(".git", worktree) == "guarded"
    assert _write(git_repo / ".git" / "config", worktree) == "outside"
    assert _write(git_repo / ".claude" / "settings.local.json", worktree) == "outside"
    assert _write(git_repo / "src" / "a.py", worktree) == "outside"


REFUSED_COMMANDS = {
    "git": ["git commit -m x", "git -C sub add .", "cd a && git push", "X=1 git stash", "sudo git config k v",
            "/usr/bin/git reset --hard", "(git checkout main)", "echo $(git tag v)", 'echo "$(git commit -m x)"',
            "echo `git add .`", "if true; then git commit; fi", "ls\ngit add .", "git st", "git -C ${DIR} commit",
            "{ git commit; }", "env GIT_DIR=x git commit", "git -c core.pager=cat branch -D x",
            "git --git-dir .git --work-tree . checkout -- .", "git --no-pager show", "true || git stash pop",
            "pytest | git apply", "exec git push", "nohup git fetch &", "! git commit", "time git commit",
            "git notes add", "git update-ref HEAD x", "git worktree add ../x", 'git "commit"', "g\\it commit",
            "git\tcommit", "while true; do git commit; done", "command git commit", "builtin git commit"],
    "mw": ["python3 /any/path/plugin/scripts/mw.py production pass",
           'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" status', "./mw.py", "mw production pass",
           "python3 plugin/scripts/mw.py package status 'x'", "python mw.py status", "cd x; python3.9 ./mw.py",
           "/usr/bin/python3 -I /p/scripts/mw.py status"],
}
PASSED_COMMANDS = ["git status", "git status --porcelain", "git -C sub diff --stat", "git --no-pager log -3",
                   "git --version", "git", "git --help", 'echo "git commit"', "grep -r 'git push' .",
                   "cat plugin/scripts/mw.py", "pytest", "npm test", "python3 -m pytest tests/", 'sh -c "git commit"',
                   "bash -c 'git push'", "make build", "./build.sh", "pip install -r requirements.txt",
                   "pytest 2>&1 | tail -5", "git diff > /tmp/x.diff", "ls -la", "echo 'git commit'",
                   "git log --oneline && git status", "git ls-files && ls data", "git rev-parse --show-toplevel",
                   "cd /x && git status --short && git ls-files", "python3 scripts/check_mw.py", "cat mw.py.bak",
                   "rg mw.py", "", "   ", "git diff -- mw.py", "echo ${DIR}"]


def test_the_shell_table():
    for rule, commands in REFUSED_COMMANDS.items():
        for command in commands:
            assert _bash(command) == rule, command
            assert _bash(command, agent=TEST_ENGINEER) == rule, command
    for command in PASSED_COMMANDS:
        assert _bash(command) is None, command


def test_the_shell_reader_is_linear():
    """A long or hostile line is read in one pass: no pattern that can backtrack."""
    assert "re" not in _module_imports(MODULE)
    for command in ("(" * 200000, "$(" * 100000, "'" * 200001, '"\\' * 100000, "a=1 " * 50000 + "git commit",
                    "git " + "-c x " * 50000 + "commit", "git status; " * 20000 + "git push"):
        assert _bash(command) in (None, "git", "mw")
    assert _bash("a=1 " * 50000 + "git commit") == "git"
    assert _bash("git status; " * 20000 + "git push") == "git"


def test_held_in_step(tmp_path_factory):
    """The hook keeps its own copies, so as not to load the rest of `mw` on every call. They are held equal to
    `changes`, to the Roles' instructions and to `project.find_root` here."""
    assert set(roleguard.SETTINGS) == {".claude", ".mcp.json"}
    assert set(roleguard.SETTINGS) <= {item.rstrip("/") for item in changes.WATCHED}
    assert tuple(roleguard.SETTINGS_SKIPPED) == changes.WATCHED_SKIPPED
    for role in ("engineer", "test-engineer"):
        text = (Path(__file__).resolve().parent.parent / "roles" / ("%s.md" % role)).read_text(encoding="utf-8")
        assert "git only to read: status, diff, log, ls-files and rev-parse." in text
    assert roleguard.GIT_READS == frozenset({"status", "diff", "log", "ls-files", "rev-parse"})
    git_repo = make_git_repo(tmp_path_factory.mktemp("repo"))
    worktree = tmp_path_factory.mktemp("worktrees") / "linked"
    git(git_repo, "worktree", "add", "-q", str(worktree))
    (git_repo / "sub").mkdir()
    plain = tmp_path_factory.mktemp("plain") / "deep"
    plain.mkdir(parents=True)
    held = tmp_path_factory.mktemp("held")
    (held / ".masterwork").mkdir(parents=True)
    (held / "inner").mkdir()
    configured = tmp_path_factory.mktemp("configured")
    (configured / "masterwork").mkdir(parents=True)
    (configured / "masterwork" / "config.yaml").write_text("schema_version: 1\n", encoding="utf-8")
    (configured / "a" / "b").mkdir(parents=True)
    for start in (git_repo, git_repo / "sub", worktree, plain, held / "inner", configured / "a" / "b"):
        assert os.path.realpath(roleguard.root(str(start))) == os.path.realpath(str(project.find_root(start))), start
