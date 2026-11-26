from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import frontmatter, gitops, hooks

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
SKILLS = PLUGIN / "skills"
USER_ONLY = {"approve-package", "resolve-escalation", "abandon-package", "approve-delivery"}
EXPECTED = USER_ONLY | {"onboarding", "help", "package-status", "explore-ideas", "new-feature", "adopt-project",
                        "resume-package", "review-package", "amend-package", "deliver-package"}
FACILITATOR_LED = ["new-feature", "adopt-project", "resume-package", "explore-ideas", "review-package"]
MW = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py"'


def _read(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_exact_command_set():
    assert {p.name for p in SKILLS.iterdir()} == EXPECTED


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_frontmatter(name):
    meta, body = frontmatter.split(_read(name), name)
    assert meta["name"] == name and len(meta["description"]) > 20
    assert meta.get("disable-model-invocation", False) is (name in USER_ONLY)


@pytest.mark.parametrize("name", sorted(USER_ONLY))
def test_user_only_skills_never_write_records(name):
    body = _read(name)
    assert "mw approvals list" in body and "approvals.md" not in body.replace("never write approvals.md", "")


def test_help_lists_every_command():
    body = _read("help")
    assert all(f"/masterwork:{n}" in body for n in EXPECTED)
    assert set(re.findall(r"/masterwork:([a-z-]+)", body)) == EXPECTED


@pytest.mark.parametrize("name", FACILITATOR_LED)
def test_facilitator_led_skills_read_the_guide(name):
    body = _read(name)
    assert "${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md" in body
    assert MW in body


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_skills_use_substituted_root_only(name):
    body = _read(name)
    assert "$CLAUDE_PLUGIN_ROOT" not in body.replace("${CLAUDE_PLUGIN_ROOT}", "")
    assert not re.search(r"(cat|grep|sed|head|tail)\b[^\n]*package\.md", body)


def test_deliver_waits_for_the_approval_record():
    body = _read("deliver-package")
    assert "/masterwork:approve-delivery" in body and "mw approvals list" in body
    assert body.index("mw approvals list") < body.index("package deliver")


# --- session start hook ---

def _ctx(out):
    return out["hookSpecificOutput"]["additionalContext"]


def _start(root):
    return hooks.on_session_start({"hook_event_name": "SessionStart", "cwd": str(root)})


def test_session_start_suggests_onboarding(git_repo):
    ctx = _ctx(_start(git_repo))
    assert "/masterwork:onboarding" in ctx
    assert "/masterwork:adopt-project" not in ctx


def test_session_start_mentions_adoption_for_established_repo(git_repo):
    for i in range(6):
        (git_repo / f"f{i}.txt").write_text("x\n")
    gitops.run(git_repo, "add", "-A")
    gitops.run(git_repo, "commit", "-m", "more files")
    assert "/masterwork:adopt-project" in _ctx(_start(git_repo))


def test_session_start_silent_when_onboarded(initialized, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    assert hooks.on_session_start({"hook_event_name": "SessionStart", "cwd": str(initialized)}) is None


def test_session_start_tour_notice_when_marker_missing(initialized, monkeypatch, tmp_path):
    state = tmp_path / "state"
    monkeypatch.setattr(hooks, "user_state_dir", lambda: state)
    ctx = _ctx(_start(initialized))
    assert "/masterwork:onboarding" in ctx and "/masterwork:adopt-project" not in ctx
    assert not state.exists()  # read-only


def test_session_start_package_branch_counts_as_set_up(feature_pkg, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    gitops.checkout(feature_pkg, "main")
    gitops.run(feature_pkg, "rm", "-r", "-q", "masterwork")
    gitops.run(feature_pkg, "commit", "-m", "drop")
    assert _start(feature_pkg) is None  # a masterwork/* branch exists


def test_session_start_reports_schema_problems(initialized, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    cfg = initialized / "masterwork" / "config.yaml"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 99"),
                   encoding="utf-8")
    assert "schema_version 99" in _ctx(_start(initialized))


def test_session_start_outside_repo(tmp_path):
    assert hooks.on_session_start({"hook_event_name": "SessionStart", "cwd": str(tmp_path)}) is None


def test_user_state_dir_is_under_home(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert hooks.user_state_dir() == tmp_path / ".masterwork"


def test_mark_toured_creates_marker(git_repo, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path / "state")
    code, out = run_mw(git_repo, "onboarding", "mark-toured")
    assert code == 0 and (tmp_path / "state" / "onboarded").is_file()
    assert run_mw(git_repo, "onboarding", "mark-toured")[0] == 0  # idempotent


def test_hook_session_script_end_to_end(git_repo, tmp_path):
    env = dict(os.environ, HOME=str(tmp_path))
    script = str(PLUGIN / "scripts" / "hook_session.py")
    ev = json.dumps({"hook_event_name": "SessionStart", "cwd": str(git_repo)})
    p = subprocess.run([sys.executable, script], input=ev, capture_output=True, text=True,
                       cwd=str(git_repo), env=env)
    assert p.returncode == 0 and "/masterwork:onboarding" in _ctx(json.loads(p.stdout))
    bad = subprocess.run([sys.executable, script], input="nope", capture_output=True, text=True,
                         cwd=str(git_repo), env=env)
    assert bad.returncode == 0
