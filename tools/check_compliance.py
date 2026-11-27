"""Check a plugin folder against Anthropic's plugin-directory rules.

Usage: python3 tools/check_compliance.py plugin
Prints one violation per line and exits 1 if there are any.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Iterator, List

MAX_FILES = 512
MAX_FILE_BYTES = 256 * 1024
MIN_README_WORDS = 40
# Quoted, so a plugin path with a space stays one argument. Matched with fullmatch: nothing may follow.
HOOK_COMMAND = re.compile(r'python3 "\$\{CLAUDE_PLUGIN_ROOT\}/scripts/[a-z_]+\.py"')
IGNORED_DIRS = {"__pycache__"}


def _files(plugin_dir: Path) -> List[Path]:
    return sorted(
        p for p in plugin_dir.rglob("*")
        if p.is_file() and not IGNORED_DIRS.intersection(p.relative_to(plugin_dir).parts)
    )


def _is_binary(data: bytes) -> bool:
    if b"\x00" in data:
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def _commands(node: Any) -> Iterator[Any]:
    """Yield every value stored under a `command` key, at any depth."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "command":
                yield value
            else:
                yield from _commands(value)
    elif isinstance(node, list):
        for item in node:
            yield from _commands(item)


def _check_files(plugin_dir: Path, files: List[Path]) -> List[str]:
    violations: List[str] = []
    if len(files) > MAX_FILES:
        violations.append(f"plugin has {len(files)} files; the limit is {MAX_FILES} files")
    for path in files:
        rel = path.relative_to(plugin_dir)
        if path.stat().st_size > MAX_FILE_BYTES:
            violations.append(f"{rel} is over 256 KiB")
        if _is_binary(path.read_bytes()):
            violations.append(f"{rel} is a binary file")
    return violations


def _check_readme(plugin_dir: Path) -> List[str]:
    readme = plugin_dir / "README.md"
    if not readme.is_file():
        return ["README.md is missing"]
    words = len(readme.read_text(encoding="utf-8", errors="replace").split())
    if words < MIN_README_WORDS:
        return [f"README.md has {words} words; at least {MIN_README_WORDS} are required"]
    return []


def _check_license(plugin_dir: Path) -> List[str]:
    if (plugin_dir / "LICENSE").is_file():
        return []
    manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        return []  # reported by _check_manifest_exists
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f".claude-plugin/plugin.json is not valid JSON: {exc}"]
    if isinstance(data, dict) and data.get("license"):
        return []
    return ["no license: add a LICENSE file or a license field in plugin.json"]


def _check_manifest_exists(plugin_dir: Path) -> List[str]:
    if (plugin_dir / ".claude-plugin" / "plugin.json").is_file():
        return []
    return [".claude-plugin/plugin.json is missing"]


def _check_hooks(plugin_dir: Path) -> List[str]:
    hooks_file = plugin_dir / "hooks" / "hooks.json"
    if not hooks_file.is_file():
        return []
    try:
        data = json.loads(hooks_file.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"hooks/hooks.json is not valid JSON: {exc}"]
    violations = []
    for command in _commands(data):
        if not isinstance(command, str) or not HOOK_COMMAND.fullmatch(command):
            violations.append(
                f"hook command {command!r} must match "
                "'python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/<file>.py\"'"
            )
    return violations


def check(plugin_dir: Path) -> List[str]:
    """Return a list of violations; an empty list means compliant."""
    plugin_dir = Path(plugin_dir)
    violations: List[str] = []
    violations += _check_files(plugin_dir, _files(plugin_dir))
    violations += _check_readme(plugin_dir)
    violations += _check_manifest_exists(plugin_dir)
    violations += _check_license(plugin_dir)
    violations += _check_hooks(plugin_dir)
    return violations


def main(argv: List[str]) -> int:
    if len(argv) != 1:
        print("usage: check_compliance.py <plugin-dir>", file=sys.stderr)
        return 2
    violations = check(Path(argv[0]))
    for violation in violations:
        print(violation)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
