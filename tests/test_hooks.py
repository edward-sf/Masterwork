from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from masterwork import approvals, gitops, hooks, package

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"


def prompt(root, text):
    return hooks.on_prompt({"hook_event_name": "UserPromptSubmit", "prompt": text, "cwd": str(root)})


def ctx(out):
    return out["hookSpecificOutput"]["additionalContext"]


def test_approve_package_records_spec_hash(feature_pkg):
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    rec = approvals.read(feature_pkg, "export-csv")[0]
    assert (rec.id, rec.gate, rec.source, rec.decision) == ("A-001", "package", "session", "approved")
    assert rec.spec_sha256 == package.spec_sha256(feature_pkg, "export-csv")
    assert rec.command == "/masterwork:approve-package export-csv"
    assert out["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert ctx(out) == "Masterwork recorded approval A-001 (package) for export-csv."


def test_command_line_only_is_stored(feature_pkg):
    prompt(feature_pkg, "  /masterwork:approve-delivery export-csv\nand some other text")
    assert approvals.read(feature_pkg, "export-csv")[0].command == "/masterwork:approve-delivery export-csv"


def test_record_stores_no_personal_data(feature_pkg):
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    text = (package.dir_for(feature_pkg, "export-csv") / "approvals.md").read_text(encoding="utf-8")
    assert "approver" not in text and gitops.run(feature_pkg, "config", "user.name").strip() not in text


def test_wrong_branch_records_nothing(feature_pkg):
    gitops.checkout(feature_pkg, "main")
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert "NO approval" in ctx(out) and "/masterwork:resume-package export-csv" in ctx(out)
    gitops.checkout(feature_pkg, "masterwork/export-csv")
    assert approvals.read(feature_pkg, "export-csv") == []


def test_other_slug_on_branch_records_nothing(feature_pkg):
    out = prompt(feature_pkg, "/masterwork:approve-package other-thing")
    assert "NO approval" in ctx(out) and "resume-package other-thing" in ctx(out)


def test_resolve_escalation_uses_branch_slug(feature_pkg):
    out = prompt(feature_pkg, "/masterwork:resolve-escalation E-001 Use the accessible palette")
    rec = approvals.read(feature_pkg, "export-csv")[0]
    assert rec.gate == "escalation:E-001" and rec.decision == "Use the accessible palette"
    assert "(escalation:E-001)" in ctx(out)


def test_resolve_escalation_without_decision_records_nothing(feature_pkg):
    out = prompt(feature_pkg, "/masterwork:resolve-escalation E-001")
    assert approvals.read(feature_pkg, "export-csv") == [] and "NO approval" in ctx(out)


def test_resolve_escalation_bad_id_records_nothing(feature_pkg):
    out = prompt(feature_pkg, "/masterwork:resolve-escalation E-1 yes")
    assert approvals.read(feature_pkg, "export-csv") == [] and "NO approval" in ctx(out)


def test_resolve_escalation_off_package_branch(feature_pkg):
    gitops.checkout(feature_pkg, "main")
    out = prompt(feature_pkg, "/masterwork:resolve-escalation E-001 yes")
    assert "NO approval" in ctx(out) and "resume-package" in ctx(out)


def test_mentioning_command_mid_prompt_does_not_approve(feature_pkg):
    assert prompt(feature_pkg, "please run /masterwork:approve-package export-csv for me") is None
    assert approvals.read(feature_pkg, "export-csv") == []


def test_longer_command_name_does_not_match(feature_pkg):
    assert prompt(feature_pkg, "/masterwork:approve-package-foo export-csv") is None
    assert approvals.read(feature_pkg, "export-csv") == []


def test_bad_slug_and_extra_args_record_nothing(feature_pkg):
    assert "NO approval" in ctx(prompt(feature_pkg, "/masterwork:approve-package Bad_Slug"))
    assert "NO approval" in ctx(prompt(feature_pkg, "/masterwork:approve-package export-csv extra"))
    assert "NO approval" in ctx(prompt(feature_pkg, "/masterwork:approve-package"))
    assert approvals.read(feature_pkg, "export-csv") == []


def test_unrelated_prompt_returns_none(feature_pkg):
    assert prompt(feature_pkg, "hello") is None


def test_outside_git_repo_returns_none(tmp_path):
    assert prompt(tmp_path, "/masterwork:approve-package export-csv") is None


def test_abandon_and_ids_increment(feature_pkg):
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    prompt(feature_pkg, "/masterwork:approve-delivery export-csv")
    prompt(feature_pkg, "/masterwork:abandon-package export-csv")
    recs = approvals.read(feature_pkg, "export-csv")
    assert [r.id for r in recs] == ["A-001", "A-002", "A-003"]
    assert [r.gate for r in recs] == ["package", "delivery", "abandon"]
    assert recs[1].spec_sha256 is None


@pytest.mark.parametrize("tool,inp", [
    ("Write", {"file_path": "/r/masterwork/packages/x/approvals.md"}),
    ("Edit", {"file_path": "/r/masterwork/packages/x/approvals.md"}),
    ("MultiEdit", {"file_path": "/r/masterwork/packages/x/approvals.md"}),
    ("Write", {"file_path": "masterwork/packages/x/approvals.md"}),
    ("Write", {"file_path": "/r/masterwork/packages/x/../x/approvals.md"}),
    ("NotebookEdit", {"notebook_path": "/r/masterwork/packages/x/approvals.md"}),
    ("Bash", {"command": "echo hi >> masterwork/packages/x/approvals.md"}),
])
def test_guard_denies(tool, inp):
    out = hooks.on_pre_tool_use({"tool_name": tool, "tool_input": inp})
    h = out["hookSpecificOutput"]
    assert h["hookEventName"] == "PreToolUse" and h["permissionDecision"] == "deny"
    assert h["permissionDecisionReason"] == ("Approval records are written only by Masterwork's "
                                             "approval hook from the human's own command.")


@pytest.mark.parametrize("tool,inp", [
    ("Write", {"file_path": "/r/masterwork/packages/x/spec.md"}),
    ("Write", {"file_path": "/r/other/approvals.md"}),
    ("Read", {"file_path": "/r/masterwork/packages/x/approvals.md"}),
    ("Bash", {"command": "ls"}),
])
def test_guard_allows_other(tool, inp):
    assert hooks.on_pre_tool_use({"tool_name": tool, "tool_input": inp}) is None


def test_guard_tolerates_malformed_events():
    assert hooks.on_pre_tool_use({}) is None
    assert hooks.on_pre_tool_use({"tool_name": "Write", "tool_input": None}) is None


def _run_script(name, event, cwd):
    return subprocess.run([sys.executable, str(SCRIPTS / name)], input=event, capture_output=True,
                          text=True, cwd=str(cwd))


def test_entry_points_exit_zero_on_garbage(tmp_path):
    for name in ("hook_prompt.py", "hook_guard.py"):
        assert _run_script(name, "not json", tmp_path).returncode == 0


def test_hook_prompt_script_end_to_end(feature_pkg):
    ev = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(feature_pkg),
                     "prompt": "/masterwork:approve-package export-csv"})
    p = _run_script("hook_prompt.py", ev, feature_pkg)
    assert p.returncode == 0
    assert "recorded approval A-001" in json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]


def test_hook_guard_script_end_to_end(tmp_path):
    ev = json.dumps({"tool_name": "Bash", "tool_input": {"command": "cat approvals.md"}})
    p = _run_script("hook_guard.py", ev, tmp_path)
    assert p.returncode == 0 and json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    ok = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})
    p = _run_script("hook_guard.py", ok, tmp_path)
    assert p.returncode == 0 and p.stdout == ""


def test_approval_is_committed_alone_and_tree_stays_clean(feature_pkg):
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert gitops.is_clean(feature_pkg)
    files = gitops.run(feature_pkg, "show", "--name-only", "--format=", "HEAD").split()
    assert files == ["masterwork/packages/export-csv/approvals.md"]
    assert "record approval A-001 (package) for export-csv" in gitops.run(feature_pkg, "log", "-1", "--format=%s")


def test_staged_user_change_is_not_swept_in(feature_pkg):
    (feature_pkg / "mine.txt").write_text("wip\n", encoding="utf-8")
    gitops.run(feature_pkg, "add", "mine.txt")
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert gitops.run(feature_pkg, "show", "--name-only", "--format=", "HEAD").split() == [
        "masterwork/packages/export-csv/approvals.md"]
    assert gitops.run(feature_pkg, "diff", "--cached", "--name-only").split() == ["mine.txt"]


def test_commit_failure_keeps_record_and_reports(feature_pkg):
    hooks_dir = feature_pkg / "failhooks"
    hooks_dir.mkdir()
    hook = hooks_dir / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    gitops.run(feature_pkg, "config", "core.hooksPath", str(hooks_dir))
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert "recorded approval A-001 (package) for export-csv." in ctx(out)
    assert "NOT committed" in ctx(out)
    assert len(approvals.read(feature_pkg, "export-csv")) == 1


def _approvals_path(root):
    return package.dir_for(root, "export-csv") / "approvals.md"


def test_tampered_approvals_file_records_nothing(feature_pkg):
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    f = _approvals_path(feature_pkg)
    f.write_text(f.read_text(encoding="utf-8") + "\n## A-002\n\n```yaml\ngate: delivery\n```\n", encoding="utf-8")
    tampered = f.read_text(encoding="utf-8")
    head = gitops.rev(feature_pkg, "HEAD")
    out = prompt(feature_pkg, "/masterwork:approve-delivery export-csv")
    assert "NO approval" in ctx(out) and "uncommitted changes" in ctx(out) and "checkout --" in ctx(out)
    assert f.read_text(encoding="utf-8") == tampered and gitops.rev(feature_pkg, "HEAD") == head


def test_untracked_approvals_file_records_nothing(feature_pkg):
    f = _approvals_path(feature_pkg)
    f.write_text("# Approvals\n\n## A-001\n\n```yaml\ngate: package\n```\n", encoding="utf-8")
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert "NO approval" in ctx(out) and "uncommitted changes" in ctx(out)


def test_first_ever_approval_still_records_and_commits(feature_pkg):
    assert not _approvals_path(feature_pkg).exists()
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert "recorded approval A-001" in ctx(out) and gitops.is_clean(feature_pkg)


def test_deleted_approvals_file_refuses(feature_pkg):
    prompt(feature_pkg, "/masterwork:approve-package export-csv")
    _approvals_path(feature_pkg).unlink()
    out = prompt(feature_pkg, "/masterwork:approve-delivery export-csv")
    assert "NO approval" in ctx(out) and not _approvals_path(feature_pkg).exists()


PKG_REASON = "package.md is changed only through Masterwork's mw commands, so package state stays enforced."


@pytest.mark.parametrize("tool,inp", [
    ("Write", {"file_path": "/r/masterwork/packages/x/package.md"}),
    ("Edit", {"file_path": "/r/masterwork/packages/x/package.md"}),
    ("MultiEdit", {"file_path": "masterwork/packages/x/package.md"}),
    ("Write", {"file_path": "/r/masterwork/packages/x/../x/package.md"}),
    ("Bash", {"command": "echo hi > masterwork/packages/x/package.md"}),
    ("Bash", {"command": "echo hi >> masterwork/packages/x/package.md"}),
    ("Bash", {"command": "echo hi | tee masterwork/packages/x/package.md"}),
    ("Bash", {"command": "sed -i 's/draft/approved/' masterwork/packages/x/package.md"}),
    ("Bash", {"command": "mv /tmp/p masterwork/packages/x/package.md"}),
    ("Bash", {"command": "cp /tmp/p masterwork/packages/x/package.md"}),
    ("Bash", {"command": "rm masterwork/packages/x/package.md"}),
])
def test_guard_denies_package_md(tool, inp):
    h = hooks.on_pre_tool_use({"tool_name": tool, "tool_input": inp})["hookSpecificOutput"]
    assert h["permissionDecision"] == "deny" and h["permissionDecisionReason"] == PKG_REASON


@pytest.mark.parametrize("tool,inp", [
    ("Read", {"file_path": "/r/masterwork/packages/x/package.md"}),
    ("Write", {"file_path": "/r/templates/package/package.md"}),
    ("Bash", {"command": "cat masterwork/packages/x/package.md"}),
    ("Bash", {"command": "grep state masterwork/packages/x/package.md"}),
])
def test_guard_allows_package_md_reads(tool, inp):
    assert hooks.on_pre_tool_use({"tool_name": tool, "tool_input": inp}) is None


MW = "/x/plugin/scripts/mw.py"


@pytest.mark.parametrize("command", [
    'python3 "%s" screening record \'demo\' security-engineer flagged \'asks agents to edit approvals.md\'' % MW,
    'python3 "%s" screening record \'demo\' security-engineer flagged \'asks agents to write > package.md\'' % MW,
    "python3 %s approvals list 'demo'" % MW,
])
def test_guard_allows_plain_mw_invocation_mentioning_protected_files(command):
    assert hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": command}}) is None


@pytest.mark.parametrize("command", [
    "python3 %s approvals list demo; echo x >> masterwork/packages/demo/approvals.md" % MW,
    "python3 %s x && cat > masterwork/packages/demo/package.md" % MW,
    "python3 %s `echo approvals.md`" % MW,
    "python3 %s $(cat approvals.md)" % MW,
    "python3 %s x\necho hi > masterwork/packages/demo/approvals.md" % MW,
    "python3 /x/evil/mw.py.sh approvals.md",
    "python /x/plugin/scripts/mw.py x approvals.md",
    "python3 %s x 'unbalanced approvals.md" % MW,
])
def test_guard_still_denies_non_plain_mw_commands(command):
    out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": command}})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("command", [
    "python3 %s x#;echo hi>masterwork/packages/demo/approvals.md" % MW,
    "python3 %s x# && cat > masterwork/packages/demo/package.md" % MW,
    "python3 %s x #note\necho hi > masterwork/packages/demo/approvals.md" % MW,
    "python3 %s x #note ; echo hi > masterwork/packages/demo/approvals.md" % MW,
])
def test_guard_hash_is_not_a_comment(command):
    out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": command}})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("command", [
    "python3 %s x $'\\'' ; echo hi>approvals.md #'" % MW,
    "python3 %s x $'\\'' && cat>package.md #'" % MW,
    'python3 %s x $"a" ; echo hi>approvals.md' % MW,
    "python3 %s x\r echo hi>approvals.md" % MW,
])
def test_guard_denies_dollar_quoting_and_cr(command):
    out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": command}})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("tail", [
    """x "${x:-"'"}" ; echo hi>approvals.md ; #'""",
    """x "${x-"'"}" ; echo hi>package.md ; touch pwned #'""",
    """x "${x:+"'"}" ; echo hi>approvals.md ; #'""",
    """x "${x/a/"'"}" ; echo hi>approvals.md ; #'""",
    """x "${x#"'"}" ; echo hi>approvals.md ; #'""",
    'x "approvals.md"',
    "x\tapprovals.md",
    "x #approvals.md",
    "x =approvals.md",
])
def test_guard_denies_grammar_escapes(tail):
    cmd = "python3 %s %s" % (MW, tail)
    out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_guard_denies_relative_script_and_tab_after_python():
    for cmd in ("python3 plugin/scripts/mw.py x approvals.md", "python3\t%s x approvals.md" % MW):
        out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}})
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_guard_allows_apostrophe_idiom_and_realistic_substituted_command(monkeypatch, tmp_path):
    root = tmp_path / "Application Support" / "plugin"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "mw.py").write_text("")
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(root))
    for cmd in (
        """python3 "%s/scripts/mw.py" screening record 'demo' qa flagged 'it'\\''s validated, see approvals.md'"""
        % root,
        """python3 "%s/scripts/mw.py" package show 'demo' --kind 'spec' --json""" % root,
    ):
        assert hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}}) is None


def test_guard_pins_mw_script_to_plugin_root(monkeypatch, tmp_path):
    (tmp_path / "scripts").mkdir()
    real = tmp_path / "scripts" / "mw.py"
    real.write_text("")
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(tmp_path))

    def guard(path):
        cmd = "python3 %s screening record 'demo' x flagged 'mentions approvals.md'" % path
        return hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}})
    assert guard(real) is None
    assert guard("/tmp/x/scripts/mw.py")["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_guard_suffix_check_when_plugin_root_unset(monkeypatch):
    monkeypatch.delenv("CLAUDE_PLUGIN_ROOT", raising=False)
    cmd = "python3 %s approvals list 'demo' 'approvals.md'" % MW
    assert hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}}) is None


# R24: the exemption must run in linear time. The R23 regex backtracked catastrophically on failing
# input, and a guard hook that times out lets the command through, so each case has a time bound.
LONG = 10_000


def _timed_guard(cmd):
    start = time.perf_counter()
    out = hooks.on_pre_tool_use({"tool_name": "Bash", "tool_input": {"command": cmd}})
    return out, time.perf_counter() - start


@pytest.mark.parametrize("filler", ["a", "a'b'", "a\\'", "a ", "'a'#=", "=a"])
def test_guard_denies_long_failing_input_fast(filler):
    head = "python3 %s " % MW
    tail = " ;echo hi>approvals.md"
    cmd = head + (filler * LONG)[: LONG - len(head) - len(tail)] + tail
    assert len(cmd) == LONG
    out, elapsed = _timed_guard(cmd)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert elapsed < 0.05, elapsed


@pytest.mark.parametrize("filler", ["a", "a'b c'\\'d ", "x=1#y "])
def test_guard_allows_long_plain_input_fast(monkeypatch, filler):
    monkeypatch.delenv("CLAUDE_PLUGIN_ROOT", raising=False)
    head = "python3 %s approvals list 'approvals.md' " % MW
    body = filler * ((LONG - len(head) - 1) // len(filler))
    cmd = head + body + "z" * (LONG - len(head) - len(body))
    assert len(cmd) == LONG
    out, elapsed = _timed_guard(cmd)
    assert out is None
    assert elapsed < 0.05, elapsed


def test_guard_hook_has_a_timeout_and_no_hook_fails_closed():
    config = json.loads((SCRIPTS.parent / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    (guard,) = [h for group in config["PreToolUse"] for h in group["hooks"]]
    assert guard["timeout"] == 10
    for groups in config.values():  # R25: a plugin failure (e.g. no python3) must never brick the session
        for group in groups:
            for h in group["hooks"]:
                assert h.get("onFailure", "continue") == "continue"


# The R23 regex, kept only as a test oracle on short inputs (where its backtracking is cheap). The
# R24 scanner must accept exactly the same language, and additionally reject NUL anywhere.
_R23_PIECE = r"(?:[A-Za-z0-9_./@%+,:-][A-Za-z0-9_./@%+,:=#-]*|'[^'\n\r]*'|\\')"
_R23 = re.compile(r'python3 +(/[A-Za-z0-9_./@%%+,:=-]*|"/[^"$`\\!\n\r]*")(?: +%s+)*' % _R23_PIECE)


def _r23_script(cmd):
    m = _R23.fullmatch(cmd)
    if not m or "\0" in cmd:
        return None
    script = m.group(1)
    return script[1:-1] if script.startswith('"') else script


def test_scanner_accepts_exactly_the_r23_grammar():
    rng = random.Random(24)
    alphabet = ["a", "#", "=", "'", "\\", '"', "/", " ", ";", "$", "`", "!", "\t", "\n", "\r", "\0", "-", "é"]
    prefixes = ["python3 /s", "python3 /s ", 'python3 "/s', 'python3 "/s" ', "python3  /", "python3", "python3 ",
                "python3 /s 'a' ", "python3 /s a", "python3 /s a\\'"]
    for _ in range(40_000):
        cmd = rng.choice(prefixes) + "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 10)))
        assert hooks._scan_plain_mw(cmd) == _r23_script(cmd), repr(cmd)


# --- the hook commands themselves, run by a shell (final review C1) ---

def _hook_config():
    return json.loads((SCRIPTS.parent / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]


@pytest.mark.parametrize("event,payload,expected", [
    ("UserPromptSubmit", {"prompt": "/masterwork:approve-package export-csv"}, "recorded approval A-001"),
    ("PreToolUse", {"tool_name": "Write",
                    "tool_input": {"file_path": "/r/masterwork/packages/x/approvals.md"}}, '"deny"'),
    ("SessionStart", {}, "/masterwork:onboarding"),
])
def test_hook_command_starts_its_script_from_a_plugin_root_with_a_space(
        feature_pkg, tmp_path_factory, event, payload, expected):
    root = tmp_path_factory.mktemp("install") / "Application Support" / "masterwork plugin"
    shutil.copytree(str(SCRIPTS.parent), str(root), ignore=shutil.ignore_patterns("__pycache__"))
    (command,) = [h["command"] for group in _hook_config()[event] for h in group["hooks"]]
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(root), HOME=str(tmp_path_factory.mktemp("home")),
               PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"])
    event_json = json.dumps(dict(payload, hook_event_name=event, cwd=str(feature_pkg)))
    p = subprocess.run(["sh", "-c", command], input=event_json, capture_output=True, text=True,
                       cwd=str(feature_pkg), env=env)
    assert p.returncode == 0, p.stderr
    assert expected in p.stdout
