from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import git, run_mw
from masterwork import frontmatter, hooks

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
    git(git_repo, "add", "-A")
    git(git_repo, "commit", "-m", "more files")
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


def test_session_start_an_open_package_counts_as_set_up(git_repo, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    assert _start(git_repo) is not None
    (git_repo / ".masterwork" / "packages").mkdir(parents=True)
    assert _start(git_repo) is not None  # an empty folder holds no package
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert _start(git_repo) is None


def test_session_start_reports_schema_problems(initialized, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    cfg = initialized / "masterwork" / "config.yaml"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 99"),
                   encoding="utf-8")
    assert "schema_version 99" in _ctx(_start(initialized))


def test_session_hook_exits_zero_on_garbage(tmp_path):
    p = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "hook_session.py")], input="not json",
                       capture_output=True, text=True, cwd=str(tmp_path))
    assert (p.returncode, p.stdout) == (0, "")


@pytest.mark.parametrize("files, hidden, adopt", [(6, 0, True), (2, 0, False), (2, 9, False)])
def test_session_start_works_outside_git(tmp_path, monkeypatch, files, hidden, adopt):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path / "state")
    folder = tmp_path / "plain"
    (folder / "sub").mkdir(parents=True)
    (folder / ".cache").mkdir()
    for i in range(files):
        ((folder / "sub" if i % 2 else folder) / ("f%d.txt" % i)).write_text("x\n")
    for i in range(hidden):
        (folder / ".cache" / ("c%d" % i)).write_text("x\n")
    ctx = _ctx(_start(folder))
    assert "/masterwork:onboarding" in ctx and ("/masterwork:adopt-project" in ctx) is adopt
    assert "repository" not in ctx
    assert not (folder / ".masterwork").exists()  # read-only


def test_session_start_from_a_subfolder_sees_the_projects_packages(git_repo, monkeypatch, tmp_path):
    monkeypatch.setattr(hooks, "user_state_dir", lambda: tmp_path)
    (tmp_path / "onboarded").write_text("")
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    (git_repo / "src").mkdir()
    assert _start(git_repo / "src") is None


def test_session_start_says_setup_happens_at_the_first_finish(git_repo):
    ctx = _ctx(_start(git_repo))
    assert "Nothing is added to the project until the first package is finished." in ctx
    assert "with the first package" not in ctx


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
    # every rule bullet shows one wrong and one right example
    bullets = [line for line in sec.splitlines() if line.startswith("- **")]
    assert len(bullets) == 5
    for bullet in bullets:
        assert bullet.count("Wrong:") == 1 and bullet.count("Right:") == 1, bullet
    # the guard rejects a newline even inside single quotes
    assert "each argument on one line" in sec


# a variable holding mw.py (quoted or bare), or python3 run on any variable but the plugin root
_SHELL_VAR = [re.compile(r"""\b\w+=(?:"[^"\n]*|'[^'\n]*|\S*)mw\.py"""),
              re.compile(r'python3\s+"?\$(?!\{CLAUDE_PLUGIN_ROOT\})')]
MW_ONE_CALL = "One `mw` call per Bash command, with no chaining or shell variables."


def _mw_form_errors(body):
    errors = [m.group(0) for pattern in _SHELL_VAR for m in pattern.finditer(body)]
    # every mw.py on a line must belong to an exact-form invocation
    errors += [line for line in body.splitlines() if line.count("mw.py") != line.count(MW)]
    return errors


@pytest.mark.parametrize("body", [
    f"{MW} package status",
    f"Run `{MW} package status 'my-slug'`.",
    f"Run `mw` as `{MW} <subcommand>`. {MW_ONE_CALL}",
    f"`{MW} package status` then `{MW} canon amend 'a' 'b'`",
])
def test_mw_form_check_accepts_the_exact_form(body):
    assert _mw_form_errors(body) == []


@pytest.mark.parametrize("body", [
    "M=/p/scripts/mw.py",
    "M=\"${CLAUDE_PLUGIN_ROOT}/scripts/mw.py\"",
    f"M='{MW}'",
    "python3 \"$M\" screening reviewed 'my-slug' 'security-engineer' 'ok'",
    "python3 $M package status",
    "python3 \"${M}\" canon amend 'my-slug' 'ref'",
    "python3 \"$CLAUDE_PLUGIN_ROOT/scripts/mw.py\" package status",
    "python3 /p/scripts/mw.py package status",
    "\"python3 /p/scripts/mw.py\" package status",
    f"`{MW} package status`, then `python3 /p/scripts/mw.py package status`",
])
def test_mw_form_check_rejects_bad_forms(body):
    assert _mw_form_errors(body) != []


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_skills_show_mw_only_in_the_exact_form(name):
    body = _read(name)
    assert _mw_form_errors(body) == []
    if "mw.py" in body:
        assert MW_ONE_CALL in body


# --- final review I9: drafts are written before the delivery approval, and not after it ---

def test_delivery_drafts_come_before_the_approval_and_stay_unchanged_after_it():
    skill = _read("deliver-package")
    steps = skill[skill.index("1. Run `mw package status"):]  # the hook-line notes above them ask for nothing
    assert steps.index("`package/adrs/`") < steps.index("/masterwork:approve-delivery")
    guide = FACILITATOR_MD.read_text(encoding="utf-8")
    guide = guide[guide.index("### Delivery (0.1)"):guide.index("### Adoption")]
    assert guide.index("package:adrs/") < guide.index("/masterwork:approve-delivery")
    unchanged = "The approval covers the drafts in `canon/` and `adrs/` exactly as they are"
    for text in (skill, guide, GENERATED_MD.read_text(encoding="utf-8"), _read("approve-delivery")):
        assert unchanged in text


# --- final review I8 and D ---

GUIDE_SKILLS = {"adopt-project", "amend-package", "approve-delivery", "approve-package", "deliver-package",
                "explore-ideas", "new-feature", "resolve-escalation", "resume-package", "review-package"}
GUIDE_LINE = "If you cannot read the guide, stop and tell the human; do not continue without it."


def test_every_skill_that_uses_the_guide_is_listed():
    assert {name for name in EXPECTED if "facilitator/FACILITATOR.md" in _read(name)} == GUIDE_SKILLS


@pytest.mark.parametrize("name", sorted(GUIDE_SKILLS))
def test_skills_fail_closed_when_the_guide_cannot_be_read(name):
    body = _read(name)
    assert body.count(GUIDE_LINE) == 1
    # said where the guide is first named, before any step that relies on it
    paragraph = next(p for p in body.split("\n") if "facilitator/FACILITATOR.md" in p)
    assert GUIDE_LINE in paragraph


def test_onboarding_names_the_merge_locally_exception():
    (line,) = [x for x in _read("onboarding").splitlines() if "never commits to your default branch" in x]
    assert "unless you opt in to `delivery: merge-locally`" in line


# --- an adoption's package approval covers its drafts, and approving it again leads on to delivery ---

UNCHANGED = "The approval covers the drafts in `canon/` and `adrs/` exactly as they are"
REPO = PLUGIN.parent


def _section(text, start, end):
    return text[text.index(start):text.index(end, text.index(start) + len(start))]


@pytest.mark.parametrize("path", [FACILITATOR_MD, GENERATED_MD])
def test_guide_pins_an_adoptions_drafts_and_leads_a_second_approval_to_delivery(path):
    text = path.read_text(encoding="utf-8")
    adoption = _section(text, "### Adoption", "\n### ")
    assert UNCHANGED in adoption and "change nothing in them after it" in adoption
    assert "`/masterwork:approve-package` again" in adoption
    assert "already approved" in adoption
    approval = _section(text, "### Approval", "\n### ")
    assert "already approved" in approval and "`mw package deliver <slug>`" in approval
    delivery = _section(text, "### Delivery (0.1)", "\n### ")
    assert "An adoption is not delivered through this section" in delivery


def test_adopt_project_says_the_approval_pins_the_drafts():
    body = _read("adopt-project")
    assert UNCHANGED in body and "change nothing in them after it" in body
    assert "`/masterwork:approve-package` again" in body and "already approved" in body


def test_approve_package_leads_an_approved_adoption_on_to_delivery():
    body = _read("approve-package")
    assert "`kind: adoption`" in body and "already approved" in body and UNCHANGED in body
    assert body.index("package advance '<slug>' approved") < body.index("`mw package deliver '<slug>'`")
    assert "canon/ and adrs/" in frontmatter.split(body, "approve-package")[0]["description"]


def test_deliver_package_does_not_redraft_an_adoption():
    body = _read("deliver-package")
    (line,) = [x for x in body.splitlines() if "`kind: adoption`" in x]
    assert "skip steps 2 to 5" in line and "draft nothing" in line
    assert body.index(line) < body.index("2. Compare what was built")


@pytest.mark.parametrize("path", [PLUGIN / "README.md", REPO / "README.md", REPO / "CHANGELOG.md"],
                         ids=["plugin-readme", "root-readme", "changelog"])
def test_the_minimum_claude_code_version_is_stated(path):
    assert "Claude Code 2.1.328 or later" in path.read_text(encoding="utf-8")


def test_plugin_readme_states_the_version_in_quick_start_and_gives_the_reason():
    text = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert "Claude Code 2.1.328 or later" in _section(text, "## Quick start", "## Commands")
    recorder = _section(text, "**Prompt approval recorder**", "**Approval-write guard**")
    assert "before 2.1.328" in recorder and "Code Mode" in recorder and "model controls" in recorder


def test_plugin_readme_says_an_adoption_approval_covers_the_drafts():
    text = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert "does not cover the drafts" not in text
    quick = _section(text, "## Quick start", "## Commands")
    assert "covers the drafts in its `canon/` and `adrs/` folders" in quick
    covers = _section(text, "### What an approval covers", "### Hooks")
    (line,) = [x for x in covers.splitlines() if x.startswith("- An adoption package")]
    assert "SHA-256" in line and "/masterwork:approve-package" in line and "masterwork/canon/" in line


# --- the light path, the delivery flow and the optional package name ---

OFFER = ("This looks like a small change. Nothing risky turned up, and it doesn't alter your project documents. "
         "I can write a short spec for you to approve, or bring in the full team. Which would you like?")
NEVER_ASKED_WITH = ("light path", "screening clear", "canonical", "gate", "hash")
NAME_OPTIONAL = ("approve-delivery", "approve-package", "deliver-package")
GUIDES = [FACILITATOR_MD, GENERATED_MD]
RECORDED = "`Masterwork recorded approval A-00N (delivery) for <slug>.`"
NOT_RECORDED = "`Masterwork recorded no delivery approval from this command: <reason>.`"


def _flat(text):
    return " ".join(text.split())


@pytest.mark.parametrize("path", GUIDES)
def test_guide_light_path_conditions_and_what_it_skips(path):
    text = path.read_text(encoding="utf-8")
    assert text.index("### Screening") < text.index("### The light path") < text.index("### Disagreements")
    sec = _section(text, "### The light path", "\n### ")
    assert "the package kind is `feature`" in sec
    assert "every screening is recorded `clear` (privacy may be `n/a`)" in sec
    assert "no canonical section to amend and no artifact state to change" in sec
    assert "dispatch no Role" in sec
    for heading in ("Intent", "What changes", "What stays the same", "Done when"):
        assert "`## %s`" % heading in sec
    assert "Facilitate, don't absorb" in sec and "nothing for a Role to decide" in sec


@pytest.mark.parametrize("path", GUIDES)
def test_guide_light_path_is_offered_once_in_set_words(path):
    sec = _section(path.read_text(encoding="utf-8"), "### The light path", "\n### ")
    assert "once, right after the first screening of a new feature package" in sec
    assert "never when resuming or amending" in sec
    assert "\n> %s\n" % OFFER in sec
    assert not [word for word in NEVER_ASKED_WITH if re.search(r"\b%s\b" % word, OFFER, re.I)]


@pytest.mark.parametrize("path", GUIDES)
def test_guide_light_path_steps_come_in_order(path):
    sec = _section(path.read_text(encoding="utf-8"), "### The light path", "\n### ")
    steps = sec[sec.index("If the human accepts"):]
    order = ["`decision-log.md`", "`mw package advance <slug> shaping`", "declare no amendment", "`spec.md`",
             "Commit", "Approval"]
    positions = [steps.index(part) for part in order]
    assert positions == sorted(positions), positions


@pytest.mark.parametrize("path", GUIDES)
def test_guide_light_path_becomes_a_normal_package_on_three_triggers(path):
    sec = _section(path.read_text(encoding="utf-8"), "### The light path", "\n### ")
    (upgrade,) = [line for line in sec.splitlines() if "becomes a normal one" in line]
    assert "the human asks for full shaping" in upgrade
    assert "a canonical document would change" in upgrade
    assert "a screening is flagged" in upgrade
    assert "`/masterwork:amend-package <slug>`" in sec


@pytest.mark.parametrize("path", GUIDES)
def test_guide_start_of_a_feature_points_to_the_light_path_after_screening(path):
    start = _section(path.read_text(encoding="utf-8"), "### Starting a feature package", "\n### ")
    (step,) = [line for line in start.splitlines() if line.startswith("4. ")]
    assert "The light path" in step and step.index("screening") < step.index("The light path")


@pytest.mark.parametrize("path", GUIDES)
def test_guide_always_says_the_next_step_in_plain_words(path):
    stance = _section(path.read_text(encoding="utf-8"), "## Stance", "\n## ")
    (bullet,) = [line for line in stance.splitlines() if line.startswith("- **Always say what to do next.**")]
    assert "End every message to the human with the one thing to do next" in bullet
    for word in NEVER_ASKED_WITH:
        assert '"%s"' % word in bullet


@pytest.mark.parametrize("path", GUIDES)
def test_guide_delivery_flow(path):
    text = path.read_text(encoding="utf-8")
    sec = _section(text, "### Delivery (0.1)", "\n### ")
    assert RECORDED in sec and NOT_RECORDED in sec
    (deliver_now,) = [line for line in sec.splitlines()
                      if "nothing is in `canon/` or `adrs/`" in line and "`mw package deliver <slug>`" in line]
    assert "records the delivery approval" in deliver_now and "`mw approvals list <slug>`" in deliver_now
    assert "Otherwise show the human what was written" in sec
    assert "To approve it, type `/masterwork:approve-delivery`." in sec
    assert sec.index(deliver_now) < sec.index("Otherwise show the human what was written")
    assert "Never deliver on an older record" in sec
    assert "confirm that what they built" not in sec  # the typed command is the instruction to deliver
    assert "To approve, type `/masterwork:approve-package`." in _section(text, "### Approval", "\n### ")


@pytest.mark.parametrize("path", [SKILLS / name / "SKILL.md" for name in sorted(EXPECTED)] + GUIDES,
                         ids=lambda p: p.parent.name + "/" + p.name)
def test_no_text_asks_for_a_name_on_the_commands_that_do_not_need_one(path):
    pattern = r"/masterwork:(?:%s)[ \t]+[<\['A-Z]" % "|".join(NAME_OPTIONAL)
    assert not re.findall(pattern, path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", NAME_OPTIONAL)
def test_name_optional_skills_take_the_slug_from_the_hooks_line(name):
    body = _read(name)
    assert '\nargument-hint: "[package-name]"\n' in body
    assert "exactly one token" not in body
    assert "Take `<slug>` from that line" in body
    assert "only if it matches `%s`" % SLUG_PATTERN in body
    assert body.index("Take `<slug>` from that line") < body.index("`mw ", body.index("Run `mw` as") + 10)


@pytest.mark.parametrize("name", ["approve-package", "approve-delivery"])
def test_approval_skills_refuse_a_line_for_another_package(name):
    assert "a package other than the one the human typed" in _flat(_read(name))


def test_help_and_onboarding_show_the_three_commands_without_a_name():
    helped, tour = _read("help"), _read("onboarding")
    for name in NAME_OPTIONAL:
        assert "- `/masterwork:%s`" % name in helped
        assert "`/masterwork:%s`" % name in tour
    assert "`/masterwork:abandon-package <package-name>`" in helped
    assert "short spec" in tour


def test_new_feature_offers_the_light_path_between_screening_and_shaping():
    body = _read("new-feature")
    steps = body[body.index("Then:"):]
    assert steps.index("Dispatch screening") < steps.index("The light path") < steps.index("Advance to shaping")


def test_deliver_package_reads_the_hooks_line_before_anything_else():
    body = _read("deliver-package")
    for line in (RECORDED, NOT_RECORDED, "`Masterwork recorded NO approval: ...`"):
        assert line in body
        assert body.index(line) < body.index("`mw package status")
    assert "same id A-00N with gate delivery" in body
    assert "Never deliver on an older record" in body
    assert "`git branch --show-current`" in body
    assert "you started this skill yourself" in body


def test_delivery_names_the_full_amend_command():
    for text in (_read("deliver-package"), FACILITATOR_MD.read_text(encoding="utf-8")):
        assert "`/masterwork:amend-package <slug> <why>`" in text


# --- final review: when a typed delivery stops, and when its record is too old ---

def test_deliver_package_carries_on_only_for_reasons_about_the_package():
    (line,) = [x for x in _read("deliver-package").splitlines() if NOT_RECORDED in x]
    assert "Carry on only if the reason says" in line
    for reason in ("something to review", "no package approval", "an adoption", "not approved"):
        assert reason in line
    assert "For any other reason" in line and "already delivered" in line and "stop, and run nothing" in line


@pytest.mark.parametrize("path", GUIDES)
def test_guide_stops_delivery_on_a_reason_about_what_was_typed(path):
    sec = _section(path.read_text(encoding="utf-8"), "### Delivery (0.1)", "\n### ")
    assert "about what was typed or where the human is" in sec
    assert sec.index("about what was typed or where the human is") < sec.index("1. Compare what was built")


@pytest.mark.parametrize("path", GUIDES + [SKILLS / "deliver-package" / "SKILL.md"],
                         ids=lambda p: p.parent.name + "/" + p.name)
def test_a_record_is_old_once_delivery_stopped_and_the_branch_changed(path):
    text = path.read_text(encoding="utf-8")
    assert "stopped before delivering and the branch has changed since" in text
    assert "type `/masterwork:deliver-package` again" in text


def test_plugin_readme_says_a_delivery_approval_outlives_later_commits():
    covers = _section((PLUGIN / "README.md").read_text(encoding="utf-8"), "### What an approval covers", "### Hooks")
    assert "does not expire when you commit more code" in covers
    assert "no code enforces that" in covers


def test_plugin_readme_discloses_what_the_recorder_reads_to_word_a_refusal():
    recorder = _section((PLUGIN / "README.md").read_text(encoding="utf-8"),
                        "**Prompt approval recorder**", "**Approval-write guard**")
    assert "whether a package branch of that name exists" in recorder
    assert "the subject of the latest commit" in recorder

