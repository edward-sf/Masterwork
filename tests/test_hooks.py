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

from conftest import run_mw
from masterwork import approvals, gitops, hooks, package, screening, state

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


@pytest.mark.parametrize("kind", package.KINDS)
def test_only_an_adoption_package_record_holds_the_drafts_hash(initialized, kind):
    assert run_mw(initialized, "package", "create", "pk", "--kind", kind, "--title", "T")[0] == 0
    drafts = package.dir_for(initialized, "pk") / "canon"
    drafts.mkdir(exist_ok=True)
    (drafts / "PRODUCT.md").write_text("# Product\n", encoding="utf-8")
    prompt(initialized, "/masterwork:approve-package pk")
    (rec,) = approvals.read(initialized, "pk")
    assert rec.spec_sha256 == package.spec_sha256(initialized, "pk")
    expected = package.delivery_sha256(initialized, "pk") if kind == "adoption" else None
    assert rec.delivery_sha256 == expected


def test_package_approval_records_nothing_when_the_kind_cannot_be_read(feature_pkg):
    (package.dir_for(feature_pkg, "export-csv") / "package.md").unlink()
    out = prompt(feature_pkg, "/masterwork:approve-package export-csv")
    assert "NO approval" in ctx(out) and "package.md" in ctx(out)
    assert approvals.read(feature_pkg, "export-csv") == []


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
    gitops.run(feature_pkg, "branch", "masterwork/other-thing", "main")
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
    assert approvals.read(feature_pkg, "export-csv") == []


NOT_ON_A_PACKAGE = ("you are not on a package branch; run /masterwork:package-status to find your package, "
                    "then /masterwork:resume-package <package-name>")


@pytest.mark.parametrize("command, gate", [("approve-package", "package"), ("approve-delivery", "delivery")])
def test_no_name_means_the_package_on_the_current_branch(feature_pkg, command, gate):
    out = prompt(feature_pkg, "/masterwork:%s" % command)
    rec = approvals.read(feature_pkg, "export-csv")[0]
    assert (rec.id, rec.gate, rec.decision, rec.command) == ("A-001", gate, "approved", "/masterwork:%s" % command)
    assert ctx(out) == "Masterwork recorded approval A-001 (%s) for export-csv." % gate


@pytest.mark.parametrize("command", ["approve-package", "approve-delivery"])
@pytest.mark.parametrize("checkout", [
    ("main",), ("--detach",), ("-b", "masterwork/Not_A_Slug"), ("-b", "masterwork-export-csv")])
def test_no_name_off_a_package_branch_records_nothing(feature_pkg, command, checkout):
    gitops.run(feature_pkg, "checkout", "-q", *checkout)
    out = prompt(feature_pkg, "/masterwork:%s" % command)
    assert ctx(out) == "Masterwork recorded NO approval: %s." % NOT_ON_A_PACKAGE
    gitops.run(feature_pkg, "checkout", "-q", "masterwork/export-csv")
    assert approvals.read(feature_pkg, "export-csv") == []


def test_no_name_on_a_branch_without_that_package_records_nothing(feature_pkg):
    gitops.run(feature_pkg, "checkout", "-q", "-b", "masterwork/other-thing", "main")
    out = prompt(feature_pkg, "/masterwork:approve-package")
    assert ctx(out) == ("Masterwork recorded NO approval: package other-thing has no directory "
                        "on this branch.")


@pytest.mark.parametrize("command", ["approve-package", "approve-delivery"])
@pytest.mark.parametrize("args", ["export-csv other", "other export-csv"])
def test_two_names_record_nothing(feature_pkg, command, args):
    out = prompt(feature_pkg, "/masterwork:%s %s" % (command, args))
    assert ctx(out) == "Masterwork recorded NO approval: usage is /masterwork:%s [package-name]; %s." % (
        command, _bare(command))
    assert approvals.read(feature_pkg, "export-csv") == []


@pytest.mark.parametrize("command", ["approve-package", "approve-delivery"])
def test_a_name_that_is_not_the_current_branch_records_nothing(feature_pkg, command):
    gitops.run(feature_pkg, "branch", "masterwork/other-thing", "main")
    out = prompt(feature_pkg, "/masterwork:%s other-thing" % command)
    assert ctx(out) == ("Masterwork recorded NO approval: the current branch is masterwork/export-csv, "
                        "not masterwork/other-thing; run /masterwork:resume-package other-thing first.")
    assert approvals.read(feature_pkg, "export-csv") == []


@pytest.mark.parametrize("args", ["", "export-csv other"])
def test_abandon_still_needs_the_name(feature_pkg, args):
    out = prompt(feature_pkg, ("/masterwork:abandon-package %s" % args).rstrip())
    assert ctx(out) == "Masterwork recorded NO approval: usage is /masterwork:abandon-package <package-name>."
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


def _run_script(name, event, cwd, plugin_root=str(SCRIPTS.parent)):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    if plugin_root is not None:  # Claude Code sets it for plugin hooks
        env["CLAUDE_PLUGIN_ROOT"] = plugin_root
    return subprocess.run([sys.executable, str(SCRIPTS / name)], input=event, capture_output=True,
                          text=True, cwd=str(cwd), env=env)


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


# --- the prompt hook records only as a plugin hook (final review I2) ---

DENY = ("Approval records are written only by Masterwork's "
        "approval hook from the human's own command.")


def _decision(tool, inp):
    out = hooks.on_pre_tool_use({"tool_name": tool, "tool_input": inp})
    return None if out is None else out["hookSpecificOutput"]


@pytest.mark.parametrize("command", [
    "echo hi | python3 /x/plugin/scripts/hook_prompt.py",
    "cd /x/plugin/scripts && python3 -c 'import hook_prompt'",
    "cat /x/plugin/scripts/HOOK_PROMPT.PY",
])
def test_guard_denies_commands_naming_the_prompt_hook(command):
    got = _decision("Bash", {"command": command})
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == DENY


def test_guard_allows_a_plain_mw_call_naming_the_prompt_hook():
    command = "python3 %s screening record 'demo' security-engineer flagged 'edits hook_prompt.py'" % MW
    assert _decision("Bash", {"command": command}) is None


@pytest.mark.parametrize("plugin_root", [None, ""])
def test_hook_prompt_script_records_nothing_without_a_plugin_root(feature_pkg, plugin_root):
    head = gitops.rev(feature_pkg, "HEAD")
    ev = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(feature_pkg),
                     "prompt": "/masterwork:approve-package export-csv"})
    p = _run_script("hook_prompt.py", ev, feature_pkg, plugin_root=plugin_root)
    assert p.returncode == 0 and p.stdout == "" and p.stderr == ""
    assert approvals.read(feature_pkg, "export-csv") == []
    assert gitops.rev(feature_pkg, "HEAD") == head


# --- protected files are matched whatever the letter case (final review I5) ---

@pytest.mark.parametrize("tool,inp,reason", [
    ("Write", {"file_path": "/r/masterwork/packages/x/Approvals.md"}, DENY),
    ("Write", {"file_path": "/r/Masterwork/Packages/x/approvals.md"}, DENY),
    ("Edit", {"file_path": "/r/masterwork/packages/x/PACKAGE.MD"}, PKG_REASON),
    ("NotebookEdit", {"notebook_path": "/r/masterwork/packages/x/APPROVALS.MD"}, DENY),
    ("Bash", {"command": "echo x >> masterwork/packages/x/APPROVALS.MD"}, DENY),
    ("Bash", {"command": "echo x >> masterwork/packages/x/approval\u017f.md"}, DENY),
    ("Bash", {"command": "echo x > masterwork/packages/x/Package.md"}, PKG_REASON),
    ("Bash", {"command": "CP /tmp/p masterwork/packages/x/package.MD"}, PKG_REASON),
])
def test_guard_ignores_letter_case(tool, inp, reason):
    got = _decision(tool, inp)
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == reason


# --- tripwires: approval commands handed to another prompt source ---

TYPED_ONLY = ("Masterwork's approval commands are typed by the human. Do not schedule, send or run one: "
              "ask the human to type it.")


@pytest.mark.parametrize("name", ["approve-package", "approve-delivery", "abandon-package", "resolve-escalation"])
@pytest.mark.parametrize("tool,key", [("CronCreate", "prompt"), ("ScheduleWakeup", "prompt"),
                                      ("SendMessage", "message"), ("SendMessage", "prompt"),
                                      ("CronCreate", "message")])
def test_guard_denies_tools_that_would_submit_an_approval_command(tool, key, name):
    got = _decision(tool, {key: " \n\t/masterwork:%s export-csv" % name})
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == TYPED_ONLY


@pytest.mark.parametrize("tool,inp", [
    ("CronCreate", {"cron": "*/5 * * * *", "prompt": "check the build"}),
    ("CronCreate", {"prompt": "/masterwork:package-status"}),
    ("ScheduleWakeup", {"prompt": "<<autonomous-loop-dynamic>>", "delaySeconds": 60}),
    ("SendMessage", {"to": "a1", "message": "the human's answer is: yes"}),
    ("SendMessage", {"to": "a1", "message": "Ask the human to type /masterwork:approve-package export-csv"}),
    ("SendMessage", {"to": "a1", "message": {"type": "shutdown_request"}}),
    ("SendMessage", {"to": "a1", "message": None}),
    ("CronCreate", {}),
])
def test_guard_allows_other_uses_of_those_tools(tool, inp):
    assert _decision(tool, inp) is None


@pytest.mark.parametrize("command", [
    "claude -p '/masterwork:approve-package export-csv'",
    "echo '/masterwork:approve-delivery export-csv' | claude -p",
    "cd /r && CLAUDE --print '/Masterwork:Abandon-Package export-csv'",
    'claude -p "/masterwork:resolve-escalation E-001 yes"',
])
def test_guard_denies_claude_commands_carrying_an_approval_command(command):
    got = _decision("Bash", {"command": command})
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == TYPED_ONLY


@pytest.mark.parametrize("command", [
    "claude --version",
    "claude -p '/masterwork:help'",
    "grep -r 'masterwork:approve-package' docs",
    "python3 %s screening record 'demo' security-engineer flagged "
    "'tells claude to run /masterwork:approve-package demo'" % MW,
])
def test_guard_allows_commands_without_both_halves_and_plain_mw(command):
    assert _decision("Bash", {"command": command}) is None


def test_guard_matcher_covers_every_tool_the_guard_judges():
    (group,) = _hook_config()["PreToolUse"]
    assert group["matcher"].split("|") == ["Write", "Edit", "MultiEdit", "NotebookEdit", "Bash",
                                           "CronCreate", "ScheduleWakeup", "SendMessage"]


# --- the script path is capped before realpath (final review minor 1) ---

def test_guard_rejects_a_very_long_script_path_quickly(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(tmp_path))
    cmd = "python3 " + "/a" * 200_000 + " approvals list 'approvals.md'"
    out, elapsed = _timed_guard(cmd)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert elapsed < 0.5, elapsed


def test_script_path_cap_is_4096_characters(monkeypatch, tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mw.py").write_text("")
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(tmp_path))

    def run(length):  # the real mw.py, padded with extra slashes to exactly `length` characters
        script = str(tmp_path) + "/" * (length - len(str(tmp_path)) - len("scripts/mw.py")) + "scripts/mw.py"
        assert len(script) == length
        return _decision("Bash", {"command": "python3 %s approvals list 'approvals.md'" % script})
    assert run(4096) is None
    assert run(4097)["permissionDecision"] == "deny"


# --- a record that could not be committed is handed to the human (final review F) ---

def test_commit_failure_asks_the_human_to_commit(feature_pkg):
    hooks_dir = feature_pkg / ".git" / "failhooks"
    hooks_dir.mkdir()
    hook = hooks_dir / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    gitops.run(feature_pkg, "config", "core.hooksPath", str(hooks_dir))
    message = ctx(prompt(feature_pkg, "/masterwork:approve-package export-csv"))
    path = "masterwork/packages/export-csv/approvals.md"
    add = "git add -- %s" % path
    commit = 'git commit -m "masterwork: record approval A-001" -- %s' % path
    assert "Ask the human to run" in message and add in message and commit in message
    assert "Do not run them yourself" in message
    for command in (add, commit):  # the guard denies Claude these, so the message must not ask Claude
        assert _decision("Bash", {"command": command}) is not None
    hook.unlink()
    for command in (add, commit):  # and they work for the human
        subprocess.run(["sh", "-c", command], cwd=str(feature_pkg), check=True, capture_output=True)
    assert gitops.is_clean(feature_pkg)


# --- a typed deliver-package: the delivery approval only when there is nothing new to approve ---

NOT_RECORDED = "Masterwork recorded no delivery approval from this command: %s."
HAS_DRAFTS = ("the package has decision records or document drafts to review, "
              "so delivery needs /masterwork:approve-delivery")


def _screened(root, slug):
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(root, slug, role, "clear", "ok")


def _approved(root, slug="export-csv"):
    state.advance(root, slug, "shaping")
    _screened(root, slug)
    prompt(root, "/masterwork:approve-package")
    state.advance(root, slug, "approved")
    return root


def _gates(root, slug="export-csv"):
    return [r.gate for r in approvals.read(root, slug)]


def _not_recorded(root, command, reason, slug="export-csv"):
    head = gitops.rev(root, "HEAD")
    assert ctx(prompt(root, command)) == NOT_RECORDED % reason
    assert gitops.rev(root, "HEAD") == head


def test_deliver_package_records_the_delivery_approval(feature_pkg):
    _approved(feature_pkg)
    out = prompt(feature_pkg, "/masterwork:deliver-package")
    assert ctx(out) == "Masterwork recorded approval A-002 (delivery) for export-csv."
    rec = approvals.read(feature_pkg, "export-csv")[-1]
    assert (rec.gate, rec.decision, rec.spec_sha256) == ("delivery", "approved", None)
    assert rec.delivery_sha256 == package.delivery_sha256(feature_pkg, "export-csv")
    assert gitops.is_clean(feature_pkg)


def test_deliver_package_on_a_package_still_shaping_records_nothing(feature_pkg):
    state.advance(feature_pkg, "export-csv", "shaping")
    _screened(feature_pkg, "export-csv")
    prompt(feature_pkg, "/masterwork:approve-package")
    _not_recorded(feature_pkg, "/masterwork:deliver-package", "the package is shaping, not approved")
    assert _gates(feature_pkg) == ["package"]


def test_deliver_package_after_an_amendment_records_nothing(feature_pkg):
    _approved(feature_pkg)
    state.amend(feature_pkg, "export-csv", "scope grew")
    _not_recorded(feature_pkg, "/masterwork:deliver-package", "the package is shaping, not approved")
    assert "delivery" not in _gates(feature_pkg)


@pytest.mark.parametrize("approved", [False, True])
def test_deliver_package_on_an_adoption_records_nothing(initialized, approved):
    assert run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")[0] == 0
    if approved:  # the state is set directly: only the kind decides here
        m = package.load(initialized, "adopt")
        m.state, m.approved_spec_sha256 = "approved", package.spec_sha256(initialized, "adopt")
        package.save(initialized, m)
    _not_recorded(initialized, "/masterwork:deliver-package", "an adoption is delivered on its package approval")
    assert approvals.read(initialized, "adopt") == []


def test_deliver_package_on_an_internal_bug_fix_records_nothing(initialized):
    assert run_mw(initialized, "package", "create", "fix-it", "--kind", "bugfix", "--title", "Fix it")[0] == 0
    _screened(initialized, "fix-it")
    state.advance(initialized, "fix-it", "in_production")
    _not_recorded(initialized, "/masterwork:deliver-package",
                  "this bug fix has no package approval, so delivery needs /masterwork:approve-delivery")
    assert approvals.read(initialized, "fix-it") == []


def test_deliver_package_without_a_package_approval_records_nothing(feature_pkg):
    m = package.load(feature_pkg, "export-csv")
    m.state = "approved"  # a state only a hand edit can produce
    package.save(feature_pkg, m)
    _not_recorded(feature_pkg, "/masterwork:deliver-package",
                  "this package has no package approval, so delivery needs /masterwork:approve-delivery")
    assert approvals.read(feature_pkg, "export-csv") == []


@pytest.mark.parametrize("entry", ["canon/PRODUCT.md", "adrs/01-x.md", "canon/.DS_Store", "adrs/sub/",
                                   "canon/link"])
def test_deliver_package_with_anything_in_the_draft_folders_records_nothing(feature_pkg, entry):
    _approved(feature_pkg)
    path = package.dir_for(feature_pkg, "export-csv") / entry
    path.parent.mkdir(parents=True, exist_ok=True)
    if entry.endswith("/"):
        path.mkdir()
    elif entry.endswith("link"):
        path.symlink_to(feature_pkg.parent / "nowhere")
    else:
        path.write_text("x\n", encoding="utf-8")
    _not_recorded(feature_pkg, "/masterwork:deliver-package", HAS_DRAFTS)
    assert _gates(feature_pkg) == ["package"]


@pytest.mark.parametrize("checkout", [("main",), ("--detach",)])
def test_deliver_package_with_no_name_off_a_package_branch_records_nothing(feature_pkg, checkout):
    _approved(feature_pkg)
    gitops.run(feature_pkg, "checkout", "-q", *checkout)
    _not_recorded(feature_pkg, "/masterwork:deliver-package", NOT_ON_A_PACKAGE)
    gitops.run(feature_pkg, "checkout", "-q", "masterwork/export-csv")
    assert _gates(feature_pkg) == ["package"]


def test_deliver_package_with_a_name_that_is_not_the_current_branch_records_nothing(feature_pkg):
    _approved(feature_pkg)
    gitops.run(feature_pkg, "branch", "masterwork/other-thing", "main")
    _not_recorded(feature_pkg, "/masterwork:deliver-package other-thing",
                  "the current branch is masterwork/export-csv, not masterwork/other-thing; "
                  "run /masterwork:resume-package other-thing first")
    assert _gates(feature_pkg) == ["package"]


@pytest.mark.parametrize("args", ["export-csv other", "Not_A_Slug"])
def test_deliver_package_with_other_arguments_records_nothing(feature_pkg, args):
    _approved(feature_pkg)
    _not_recorded(feature_pkg, "/masterwork:deliver-package %s" % args,
                  "usage is /masterwork:deliver-package [package-name]; %s" % _bare("deliver-package"))
    assert _gates(feature_pkg) == ["package"]


def test_deliver_package_on_a_branch_without_that_package_records_nothing(feature_pkg):
    gitops.run(feature_pkg, "checkout", "-q", "-b", "masterwork/other-thing", "main")
    _not_recorded(feature_pkg, "/masterwork:deliver-package",
                  "package other-thing has no directory on this branch")


def test_deliver_package_that_cannot_read_the_package_records_nothing(feature_pkg):
    (package.dir_for(feature_pkg, "export-csv") / "package.md").unlink()
    message = ctx(prompt(feature_pkg, "/masterwork:deliver-package"))
    assert message.startswith("Masterwork recorded no delivery approval from this command: ")
    assert "package.md" in message and approvals.read(feature_pkg, "export-csv") == []


def test_deliver_package_with_tampered_approvals_keeps_the_approval_warning(feature_pkg):
    _approved(feature_pkg)
    path = package.dir_for(feature_pkg, "export-csv") / "approvals.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8")
    message = ctx(prompt(feature_pkg, "/masterwork:deliver-package"))
    assert message.startswith("Masterwork recorded NO approval: approvals.md has uncommitted changes")
    assert path.read_text(encoding="utf-8").endswith("\nedited\n")


@pytest.mark.parametrize("tool,key", [("CronCreate", "prompt"), ("ScheduleWakeup", "prompt"),
                                      ("SendMessage", "message")])
@pytest.mark.parametrize("text", ["/masterwork:deliver-package demo", "/masterwork:deliver-package"])
def test_guard_denies_tools_that_would_submit_deliver_package(tool, key, text):
    got = _decision(tool, {key: text})
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == hooks.TYPED_ONLY_REASON


def test_guard_denies_a_claude_command_carrying_deliver_package():
    got = _decision("Bash", {"command": 'claude -p "/masterwork:deliver-package demo"'})
    assert got["permissionDecision"] == "deny" and got["permissionDecisionReason"] == hooks.TYPED_ONLY_REASON


# --- final review: a wrong word after a command still leads to a command that works ---

FIND = "run /masterwork:package-status to find your package, then /masterwork:resume-package <package-name>"


def _bare(command, slug="export-csv"):
    return ("to use the package you are on (%s), type /masterwork:%s with nothing after it" % (slug, command))


@pytest.mark.parametrize("command", ["approve-package", "approve-delivery"])
@pytest.mark.parametrize("word", ["please", "thanks"])
def test_a_stray_word_does_not_send_the_human_to_a_missing_package(feature_pkg, command, word):
    out = prompt(feature_pkg, "/masterwork:%s %s" % (command, word))
    assert ctx(out) == "Masterwork recorded NO approval: there is no package named %s; %s." % (word, _bare(command))
    assert approvals.read(feature_pkg, "export-csv") == []
    assert "recorded approval A-001" in ctx(prompt(feature_pkg, "/masterwork:%s" % command))  # the advice works


def test_a_stray_word_after_deliver_package_asks_for_the_command_on_its_own(feature_pkg):
    _approved(feature_pkg)
    _not_recorded(feature_pkg, "/masterwork:deliver-package please",
                  "there is no package named please; %s" % _bare("deliver-package"))
    assert "recorded approval" in ctx(prompt(feature_pkg, "/masterwork:deliver-package"))


@pytest.mark.parametrize("args", ["please", "ship it please", "Not_A_Slug"])
def test_unusable_words_off_a_package_branch_say_how_to_find_a_package(feature_pkg, args):
    gitops.run(feature_pkg, "checkout", "-q", "main")
    message = ctx(prompt(feature_pkg, "/masterwork:approve-package %s" % args))
    expected = "there is no package named please; %s" % FIND if args == "please" else NOT_ON_A_PACKAGE
    assert message == "Masterwork recorded NO approval: %s." % expected


def test_abandon_with_an_unknown_name_never_suggests_the_package_you_are_on(feature_pkg):
    message = ctx(prompt(feature_pkg, "/masterwork:abandon-package export-cvs"))
    assert message == "Masterwork recorded NO approval: there is no package named export-cvs; %s." % FIND
    assert approvals.read(feature_pkg, "export-csv") == []


@pytest.mark.parametrize("command", ["deliver-package", "approve-delivery"])
def test_a_command_typed_again_after_delivery_says_what_is_left_to_do(feature_pkg, command):
    _approved(feature_pkg)
    prompt(feature_pkg, "/masterwork:deliver-package")
    assert run_mw(feature_pkg, "package", "deliver", "export-csv")[0] == 0
    message = ctx(prompt(feature_pkg, "/masterwork:%s" % command))
    assert message.endswith(": package export-csv is already delivered on this branch; "
                            "push masterwork/export-csv and open a pull request.")
    assert gitops.is_clean(feature_pkg)
