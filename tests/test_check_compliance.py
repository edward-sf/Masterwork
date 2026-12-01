from __future__ import annotations

import json
from pathlib import Path

import pytest

from check_compliance import check

GOOD_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"'


def make_plugin(
    tmp_path: Path,
    readme_words: int = 45,
    extra_files: int = 0,
    license: bool = True,
    hook_command: str = GOOD_COMMAND,
) -> Path:
    p = tmp_path / "plugin"
    (p / ".claude-plugin").mkdir(parents=True)
    manifest = {"name": "demo", "version": "0.0.1"}
    if license:
        manifest["license"] = "Apache-2.0"
    (p / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest))
    (p / "README.md").write_text(" ".join(["word"] * readme_words))
    for i in range(extra_files):
        (p / f"extra_{i}.md").write_text("x")
    (p / "hooks").mkdir()
    hooks = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": hook_command}]}]}}
    (p / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    return p


def test_compliant_plugin_passes(tmp_path):
    p = make_plugin(tmp_path, readme_words=45)
    assert check(p) == []


def test_too_many_files(tmp_path):
    p = make_plugin(tmp_path, extra_files=513)
    assert any("512 files" in v for v in check(p))


def test_file_over_256_kib(tmp_path):
    p = make_plugin(tmp_path)
    (p / "big.md").write_text("a" * (256 * 1024 + 1))
    assert any("256 KiB" in v and "big.md" in v for v in check(p))


def test_binary_file_flagged(tmp_path):
    p = make_plugin(tmp_path)
    (p / "icon.png").write_bytes(b"\x89PNG\x00\x01")
    assert any("binary" in v for v in check(p))


def test_short_readme(tmp_path):
    assert any("README" in v for v in check(make_plugin(tmp_path, readme_words=10)))


def test_missing_license(tmp_path):
    p = make_plugin(tmp_path, license=False)
    assert any("license" in v.lower() for v in check(p))


def test_license_file_alone_suffices(tmp_path):
    p = make_plugin(tmp_path, license=False)
    (p / "LICENSE").write_text("Apache License")
    assert check(p) == []


def test_missing_hooks_file_is_fine(tmp_path):
    p = make_plugin(tmp_path)
    (p / "hooks" / "hooks.json").unlink()
    assert check(p) == []


def test_pycache_ignored(tmp_path):
    p = make_plugin(tmp_path)
    (p / "scripts" / "__pycache__").mkdir(parents=True)
    (p / "scripts" / "__pycache__" / "x.cpython-39.pyc").write_bytes(b"\x00\x01")
    assert check(p) == []


@pytest.mark.parametrize("cmd", [
    "python3 $HOME/x.py", "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/$(whoami).py",
    "python3 -c 'print(1)'", "npx some-tool@1.0.0", "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*.py",
    "uvx tool", "python3 scripts/hook.py",
    "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py",  # unquoted: splits on a space in the path
    "python3 '${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py'",
    'python3 "$CLAUDE_PLUGIN_ROOT/scripts/hook_session.py"',
    'python3 "${HOME}/scripts/hook_session.py"',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/${NAME}.py"',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/$(whoami).py"',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py" --flag',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"; true',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"\n',
    ' python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"'])
def test_bad_hook_commands(tmp_path, cmd):
    assert check(make_plugin(tmp_path, hook_command=cmd)) != []


def test_good_hook_command(tmp_path):
    assert check(make_plugin(tmp_path, hook_command=GOOD_COMMAND)) == []
