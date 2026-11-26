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


# --- argument safety and hook-result binding ---

SLUG_SKILLS = sorted((USER_ONLY - {"resolve-escalation"})
                     | {"package-status", "resume-package", "review-package", "amend-package", "deliver-package"})
SLUG_PATTERN = "^[a-z0-9][a-z0-9-]{0,48}$"


def _code_spans(body):
    return re.findall(r"`([^`\n]*)`", body)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_no_allowed_tools_preapproval(name):
    meta, _ = frontmatter.split(_read(name), name)
    assert "allowed-tools" not in meta


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_arguments_never_inside_a_code_span(name):
    assert not any("$ARGUMENTS" in span for span in _code_spans(_read(name)))


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_slugs_in_mw_commands_are_single_quoted(name):
    for span in _code_spans(_read(name)):
        if span.startswith("mw ") and "<slug>" in span:
            assert span.count("<slug>") == span.count("'<slug>'"), span


@pytest.mark.parametrize("name", SLUG_SKILLS)
def test_slug_skills_validate_the_argument_first(name):
    body = _read(name)
    assert SLUG_PATTERN in body
    assert body.index(SLUG_PATTERN) < min(body.index("`mw " + sub) for sub in ("package", "approvals") if "`mw " + sub in body)
    assert "run nothing" in body


@pytest.mark.parametrize("name", ["approve-package", "approve-delivery", "abandon-package", "resolve-escalation"])
def test_user_only_skills_bind_to_this_prompts_hook_result(name):
    body = _read(name)
    assert "Masterwork recorded NO approval" in body
    assert "Masterwork recorded approval A-00N" in body
    assert "same id A-00N" in body
    assert body.index("NO approval") < body.index("mw approvals list")
    assert "refused:" in body and "Do not work around it" in body


# --- Task 15c: how commands are run (the write guard exempts one plain mw call) ---
FACILITATOR_MD = Path(__file__).resolve().parent.parent / "roles" / "workshop-facilitator.md"
GENERATED_MD = PLUGIN / "facilitator" / "FACILITATOR.md"


def _running_mw_section(path):
    text = path.read_text(encoding="utf-8")
    start = text.index("### Running mw")
    return text[start:text.index("\n### ", start + 1)]


@pytest.mark.parametrize("path", [FACILITATOR_MD, GENERATED_MD])
def test_facilitator_command_rules(path):
    sec = _running_mw_section(path)
    # 1. one mw call per Bash command, no chaining, no shell variables
    assert "one `mw` call per bash command" in sec.lower()
    assert "`;`" in sec and "`&&`" in sec and "`|`" in sec and "M=" in sec
    # 2. the exact form: python3 is its own word, only the path is quoted
    assert 'python3 "' in sec and "separate word" in sec
    # 4. files are written with Write/Edit, never shell redirection or heredocs
    assert "Write and Edit tools" in sec
    for token in ("`>`", "`>>`", "heredoc", "`tee`"):
        assert token in sec
    # 5. files are read with Read, state comes from mw
    assert "Read tool" in sec and "mw package status" in sec
    # 6. a denied command is reissued in the allowed form, not rephrased around the guard
    assert "denies" in sec and "rephrase" in sec


_SHELL_VAR = re.compile(r"\b[A-Za-z_]+=\S*mw\.py|\"\$[A-Za-z_{][^\"]*\"\s+(?:screening|package|canon)")


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_skills_show_mw_only_in_the_exact_form(name):
    body = _read(name)
    for line in body.splitlines():
        if "mw.py" not in line:
            continue
        assert MW in line, line
        assert not _SHELL_VAR.search(line), line
        assert "$M" not in line
