from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "plugin" / "scripts"))

from build_roles import RoleError, build, check  # noqa: E402
from masterwork import MasterworkError, frontmatter  # noqa: E402

SECTIONS = ["Purpose", "Owns / Defers", "Stance", "Method", "Output", "Done when", "Escalate when"]


def role(rid, tier="balanced", disciplines=None, drop=None, sections=None, **over):
    meta = {
        "name": "Role " + rid,
        "description": "d",
        "half": "workshop",
        "disciplines": disciplines or ["Visual Design"],
        "tier": tier,
        "mode": "proposal",
        "reads": ["canon:PRODUCT.md#audience"],
        "artifacts": ["canon:DESIGN.md"],
        "workspace": [".masterwork/x/"],
        "tools": ["Read", "Write"],
    }
    meta.update(over)
    if drop:
        del meta[drop]
    body = "".join("## %s\n\ntext\n\n" % s for s in (sections or SECTIONS))
    return rid, frontmatter.join(meta, body)


def setup(tmp_path, *roles):
    rdir = tmp_path / "roles"
    rdir.mkdir()
    (rdir / "_preamble.md").write_text("PREAMBLE-MARKER\n")
    (rdir / "tiers.yaml").write_text("deep: opus\nbalanced: sonnet\nfast: haiku\n")
    for rid, text in roles:
        (rdir / (rid + ".md")).write_text(text)
    return rdir, tmp_path / "plugin"


def test_build_generates_agent_with_model_and_preamble(tmp_path):
    roles, plugin = setup(tmp_path, role("security-engineer", tier="deep", disciplines=["Security Engineering"]))
    build(roles, plugin)
    meta, body = frontmatter.split((plugin / "agents/security-engineer.md").read_text(), "x")
    assert meta == {"name": "security-engineer", "description": "d", "model": "opus", "tools": "Read, Write"}
    assert body.startswith("<!-- Generated from roles/security-engineer.md")
    assert "PREAMBLE-MARKER" in body
    assert body.index("PREAMBLE-MARKER") < body.index("## Purpose")


def test_facilitator_goes_to_facilitator_dir(tmp_path):
    roles, plugin = setup(tmp_path, role("workshop-facilitator"))
    build(roles, plugin)
    assert (plugin / "facilitator/FACILITATOR.md").exists()
    assert not (plugin / "agents/workshop-facilitator.md").exists()
    assert "workshop-facilitator" in json.loads((plugin / "scripts/masterwork/roster.json").read_text())["roles"]


def test_the_facilitator_needs_no_tools_list_and_gets_none(tmp_path):
    roles, plugin = setup(tmp_path, role("workshop-facilitator", drop="tools"))
    build(roles, plugin)
    meta, _ = frontmatter.split((plugin / "facilitator/FACILITATOR.md").read_text(), "x")
    assert "tools" not in meta


@pytest.mark.parametrize("tools", [[], "Read, Write", [""], ["Read, Write"]])
def test_a_tools_list_must_name_tools_one_by_one(tmp_path, tools):
    # an agent with no usable list would inherit every tool in the session
    roles, plugin = setup(tmp_path, role("x", tools=tools))
    with pytest.raises(RoleError, match="tools"):
        build(roles, plugin)


def test_roster_marks_dangerous(tmp_path):
    roles, plugin = setup(tmp_path, role("privacy-engineer", disciplines=["Privacy Engineering"]),
                          role("visual-designer", disciplines=["Visual Design"]))
    build(roles, plugin)
    r = json.loads((plugin / "scripts/masterwork/roster.json").read_text())["roles"]
    assert r["privacy-engineer"]["dangerous"] is True and r["visual-designer"]["dangerous"] is False
    assert r["visual-designer"]["reads"] == ["canon:PRODUCT.md#audience"]


def test_zero_roles_builds_empty_roster(tmp_path):
    roles, plugin = setup(tmp_path)
    build(roles, plugin)
    assert json.loads((plugin / "scripts/masterwork/roster.json").read_text()) == {"schema_version": 1, "roles": {}}
    assert not (plugin / "agents").exists() and not (plugin / "facilitator").exists()
    assert check(roles, plugin) == []


@pytest.mark.parametrize("missing", ["name", "description", "half", "disciplines", "tier", "mode", "reads", "artifacts", "workspace",
                                     "tools"])
def test_missing_attribute_rejected(tmp_path, missing):
    roles, plugin = setup(tmp_path, role("x", drop=missing))
    with pytest.raises(RoleError, match=missing):
        build(roles, plugin)


def test_error_names_file_and_is_masterwork_error(tmp_path):
    roles, plugin = setup(tmp_path, role("x", half="moon"))
    with pytest.raises(MasterworkError, match=r"x\.md.*half"):
        build(roles, plugin)


def test_sections_out_of_order_rejected(tmp_path):
    roles, plugin = setup(tmp_path, role("x", sections=["Stance", "Purpose"] + SECTIONS[2:]))
    with pytest.raises(RoleError, match="Purpose"):
        build(roles, plugin)


def test_missing_section_rejected(tmp_path):
    roles, plugin = setup(tmp_path, role("x", sections=SECTIONS[:-1]))
    with pytest.raises(RoleError, match="Escalate when"):
        build(roles, plugin)


def test_bad_tier_rejected(tmp_path):
    roles, plugin = setup(tmp_path, role("x", tier="huge"))
    with pytest.raises(RoleError, match="tier"):
        build(roles, plugin)


@pytest.mark.parametrize("field,value", [("mode", "chat"), ("reads", ["nope:x"]), ("artifacts", ["canon:"])])
def test_bad_values_rejected(tmp_path, field, value):
    roles, plugin = setup(tmp_path, role("x", **{field: value}))
    with pytest.raises(RoleError, match=field):
        build(roles, plugin)


def test_check_detects_hand_edit(tmp_path):
    roles, plugin = setup(tmp_path, role("security-engineer"))
    build(roles, plugin)
    assert check(roles, plugin) == []
    (plugin / "agents/security-engineer.md").write_text("edited")
    assert check(roles, plugin) == [plugin / "agents/security-engineer.md"]


def test_check_detects_added_and_removed_files(tmp_path):
    roles, plugin = setup(tmp_path, role("a"))
    build(roles, plugin)
    (roles / "b.md").write_text(role("b")[1])
    (roles / "a.md").unlink()
    assert check(roles, plugin) == [
        plugin / "agents/a.md", plugin / "agents/b.md", plugin / "scripts/masterwork/roster.json"]


def test_build_is_deterministic_and_removes_stale_agents(tmp_path):
    roles, plugin = setup(tmp_path, role("a"), role("b"))
    build(roles, plugin)
    first = (plugin / "scripts/masterwork/roster.json").read_bytes()
    (roles / "b.md").unlink()
    build(roles, plugin)
    assert not (plugin / "agents/b.md").exists()
    (roles / "b.md").write_text(role("b")[1])
    build(roles, plugin)
    assert (plugin / "scripts/masterwork/roster.json").read_bytes() == first


def test_cli_check_passes_on_real_repo():
    r = subprocess.run([sys.executable, str(ROOT / "tools/build_roles.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_factory_role_builds(tmp_path):
    """A Role of the Factory half is generated like any other, and the roster records its half and what it owns."""
    roles, plugin = setup(tmp_path, role("workshop-facilitator"),
                          role("production-planner", tier="deep", half="factory", disciplines=["Production Planning"],
                               reads=["package:spec.md"],
                               artifacts=["package:production-plan.md", "package:production-planner/"],
                               tools=["Read", "Glob", "Grep", "Write", "Edit"]))
    build(roles, plugin)
    meta, _ = frontmatter.split((plugin / "agents/production-planner.md").read_text(), "x")
    assert meta["model"] == "opus" and meta["tools"] == "Read, Glob, Grep, Write, Edit"
    entry = json.loads((plugin / "scripts/masterwork/roster.json").read_text())["roles"]["production-planner"]
    assert entry["half"] == "factory" and entry["dangerous"] is False
    assert entry["artifacts"] == ["package:production-plan.md", "package:production-planner/"]
    assert check(roles, plugin) == []


# --- tools, the stage-file pattern, and Roles held out of the plugin ---

import build_roles  # noqa: E402

FIVE = ["Read", "Glob", "Grep", "Write", "Edit"]


def stage_role(rid="engineer", stage="build", tools=None, **over):
    return role(rid, half="factory", disciplines=["Software Engineering"], reads=[],
                artifacts=["package:factory/*/%s.md" % stage, "package:%s/" % rid],
                tools=tools or FIVE + ["Bash"], **over)


@pytest.mark.parametrize("tool", ["WebFetch", "WebSearch", "Agent", "Task", "bash", "Bash(pytest:*)", "mcp__x__y"])
def test_an_unknown_tool_is_refused(tmp_path, tool):
    roles, plugin = setup(tmp_path, role("x", half="factory", tools=["Read", tool]))
    with pytest.raises(RoleError, match="tools"):
        build(roles, plugin)


def test_the_build_refuses_a_shell_outside_the_factory(tmp_path):
    roles, plugin = setup(tmp_path, role("x", tools=FIVE + ["Bash"]))
    with pytest.raises(RoleError, match="a Workshop Role has no shell"):
        build(roles, plugin)


def test_bash_is_written_as_a_bare_tool_name(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset())
    roles, plugin = setup(tmp_path, stage_role())
    build(roles, plugin)
    meta, _ = frontmatter.split((plugin / "agents/engineer.md").read_text(), "x")
    assert meta["tools"] == "Read, Glob, Grep, Write, Edit, Bash"
    assert set(meta) == {"name", "description", "model", "tools"}


@pytest.mark.parametrize("attr, value", [
    ("artifacts", ["package:factory/*/"]), ("artifacts", ["package:*/build.md"]),
    ("artifacts", ["package:factory/*/*.md"]), ("artifacts", ["package:factory/*/Build.md"]),
    ("artifacts", ["package:factory/*/x/build.md"]), ("artifacts", ["package:factory/*/build.txt"]),
    ("artifacts", ["canon:*.md"]), ("reads", ["package:factory/*/build.md"]), ("reads", ["canon:*"])])
def test_a_star_is_allowed_only_as_a_stage_file_artifact(tmp_path, monkeypatch, attr, value):
    monkeypatch.setattr(build_roles, "HELD", frozenset())
    roles, plugin = setup(tmp_path, role("x", half="factory", **{attr: value}))
    with pytest.raises(RoleError, match=r"\*"):
        build(roles, plugin)
    (tmp_path / "ok").mkdir()
    again, plugin2 = setup(tmp_path / "ok", stage_role())
    build(again, plugin2)
    entry = json.loads((plugin2 / "scripts/masterwork/roster.json").read_text())["roles"]["engineer"]
    assert entry["artifacts"] == ["package:factory/*/build.md", "package:engineer/"]


def test_a_held_role_is_validated_like_any_other(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset({"engineer"}))
    roles, plugin = setup(tmp_path, stage_role(sections=SECTIONS[:-1]))
    with pytest.raises(RoleError, match="Escalate when"):
        build(roles, plugin)


def test_a_held_role_is_rendered_but_not_written(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset({"engineer"}))
    roles, plugin = setup(tmp_path, stage_role(), role("visual-designer"))
    written = build(roles, plugin)
    assert not (plugin / "agents/engineer.md").exists()
    assert (plugin / "agents/visual-designer.md").exists()
    assert all("engineer" not in p.name for p in written)
    rendered = build_roles.render_all(roles)
    assert sorted(rendered) == ["engineer", "visual-designer"]
    meta, body = frontmatter.split(rendered["engineer"], "x")
    assert meta["tools"] == "Read, Glob, Grep, Write, Edit, Bash" and "PREAMBLE-MARKER" in body
    assert rendered["visual-designer"] == (plugin / "agents/visual-designer.md").read_text()
    assert check(roles, plugin) == []


def test_a_held_role_is_left_out_of_the_roster(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset({"engineer"}))
    roles, plugin = setup(tmp_path, stage_role(), role("visual-designer"))
    build(roles, plugin)
    shipped = json.loads((plugin / "scripts/masterwork/roster.json").read_text())["roles"]
    assert sorted(shipped) == ["visual-designer"]
    everyone = build_roles.roster_all(roles)
    assert sorted(everyone) == ["engineer", "visual-designer"]
    assert everyone["engineer"]["artifacts"] == ["package:factory/*/build.md", "package:engineer/"]
    assert everyone["visual-designer"] == shipped["visual-designer"]


def test_a_stale_agent_file_for_a_held_role_is_removed_and_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset())
    roles, plugin = setup(tmp_path, stage_role(), role("visual-designer"))
    build(roles, plugin)  # not held yet: the agent file is written
    assert (plugin / "agents/engineer.md").exists()
    monkeypatch.setattr(build_roles, "HELD", frozenset({"engineer"}))
    assert plugin / "agents/engineer.md" in check(roles, plugin)
    build(roles, plugin)
    assert not (plugin / "agents/engineer.md").exists()
    assert check(roles, plugin) == []


def test_emptying_held_releases_the_roles(tmp_path, monkeypatch):
    monkeypatch.setattr(build_roles, "HELD", frozenset())
    roles, plugin = setup(tmp_path, stage_role())
    build(roles, plugin)
    assert (plugin / "agents/engineer.md").exists()
    assert "engineer" in json.loads((plugin / "scripts/masterwork/roster.json").read_text())["roles"]
