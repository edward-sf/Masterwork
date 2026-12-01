"""Build the plugin's agents, Facilitator guide and roster from Role sources in roles/.

Usage: python3 tools/build_roles.py [--check]
With --check, writes nothing; prints generated files that are out of date and exits 1.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "plugin" / "scripts"))

from masterwork import MasterworkError, frontmatter, refs, yamlsub  # noqa: E402

SECTIONS = ["Purpose", "Owns / Defers", "Stance", "Method", "Output", "Done when", "Escalate when"]
HALVES = ("workshop", "factory")
MODES = ("proposal", "interview")
FACILITATOR = "workshop-facilitator"
DANGEROUS_WORDS = ("security", "privacy", "compliance", "legal")
STRING_ATTRS = ("name", "description")
LIST_ATTRS = ("disciplines", "reads", "artifacts", "workspace")
REF_ATTRS = ("reads", "artifacts")
ROSTER = Path("scripts/masterwork/roster.json")
FACILITATOR_FILE = Path("facilitator/FACILITATOR.md")
KNOWN_TOOLS = ("Read", "Glob", "Grep", "Write", "Edit", "Bash")  # any other name is refused
SHELL = "Bash"
SHELL_HALF = "factory"  # a Workshop Role has no shell
STAGE_FILE = re.compile(r"^package:factory/\*/[a-z0-9][a-z0-9-]{0,48}\.md$")  # the one form a * may take

# Roles that are written, validated and tested here, and not shipped: the build writes no agent file and no
# roster entry for them. Claude Code gives a plugin no way to keep an agent out of its automatic choice of
# helper, so the three Roles that build a task stay out of the plugin until a build command exists to direct
# them. Releasing them is one change: empty this set, rebuild, and bring the tests that pin it up to date.
HELD = frozenset({"engineer", "test-engineer", "code-reviewer"})


class RoleError(MasterworkError):
    def __init__(self, path: Any, message: str) -> None:
        super().__init__("%s: %s" % (path, message))
        self.path = path
        self.message = message


def _load_tiers(roles_dir: Path) -> Dict[str, str]:
    path = roles_dir / "tiers.yaml"
    try:
        tiers = yamlsub.load(path.read_text(encoding="utf-8"), str(path))
    except (OSError, MasterworkError) as exc:
        raise RoleError(path, str(exc))
    if not isinstance(tiers, dict) or not all(isinstance(v, str) for v in tiers.values()):
        raise RoleError(path, "tiers.yaml must map each tier to a model name")
    return tiers


def _headings(body: str) -> List[str]:
    found, fenced = [], False
    for line in body.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            found.append(line[3:].strip())
    return found


def _validate(path: Path, meta: dict, body: str, tiers: Dict[str, str]) -> None:
    for attr in STRING_ATTRS + ("half", "tier", "mode") + LIST_ATTRS:
        if attr not in meta:
            raise RoleError(path, "missing attribute '%s'" % attr)
    for attr in STRING_ATTRS:
        if not isinstance(meta[attr], str) or not meta[attr].strip():
            raise RoleError(path, "attribute '%s' must be a non-empty string" % attr)
    for attr in LIST_ATTRS:
        value = meta[attr]
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise RoleError(path, "attribute '%s' must be a list of strings" % attr)
    if not meta["disciplines"]:
        raise RoleError(path, "attribute 'disciplines' needs at least one discipline")
    if path.stem != FACILITATOR:  # the Facilitator is the main conversation, which no list limits
        if "tools" not in meta:
            raise RoleError(path, "missing attribute 'tools': an agent without one inherits every tool")
        tools = meta["tools"]
        if (not isinstance(tools, list) or not tools
                or not all(isinstance(t, str) and t.strip() and "," not in t for t in tools)):
            raise RoleError(path, "attribute 'tools' must be a list that names at least one tool, one per item")
        unknown = [t for t in tools if t not in KNOWN_TOOLS]
        if unknown:
            raise RoleError(path, "attribute 'tools' names a tool the build does not know (%s); the tools a Role "
                            "may have are %s" % (", ".join(unknown), ", ".join(KNOWN_TOOLS)))
        if SHELL in tools and meta.get("half") != SHELL_HALF:
            raise RoleError(path, "attribute 'tools': a Workshop Role has no shell; only a Role of the Factory "
                            "half may list %s" % SHELL)
    if meta["half"] not in HALVES:
        raise RoleError(path, "attribute 'half' must be one of %s, not %r" % ("|".join(HALVES), meta["half"]))
    if meta["mode"] not in MODES:
        raise RoleError(path, "attribute 'mode' must be one of %s, not %r" % ("|".join(MODES), meta["mode"]))
    if meta["tier"] not in tiers:
        raise RoleError(path, "attribute 'tier' must be one of %s, not %r"
                        % ("|".join(sorted(tiers)), meta["tier"]))
    for attr in REF_ATTRS:
        for item in meta[attr]:
            if "*" in item:
                if attr != "artifacts" or not STAGE_FILE.match(item):
                    raise RoleError(path, "attribute '%s': a * is allowed only in an artifact of the form "
                                    "package:factory/*/<stage>.md, where it stands for one task" % attr)
                continue
            try:
                refs.parse(item)
            except ValueError as exc:
                raise RoleError(path, "attribute '%s': %s" % (attr, exc))
    headings = _headings(body)
    if headings != SECTIONS:
        for expected, actual in zip(SECTIONS + [None], headings + [None]):
            if expected != actual:
                break
        raise RoleError(path, "sections must be exactly %s, in order; expected '%s' but found %s"
                        % (", ".join("'%s'" % s for s in SECTIONS), expected,
                           "'%s'" % actual if actual else "no more sections"))


def _is_dangerous(disciplines: List[str]) -> bool:
    return any(word in d.lower() for d in disciplines for word in DANGEROUS_WORDS)


def _render(rid: str, meta: dict, body: str, preamble: str, tiers: Dict[str, str]) -> str:
    header = "<!-- Generated from roles/%s.md by tools/build_roles.py. Do not edit. -->" % rid
    out_meta = {"name": rid, "description": meta["description"], "model": tiers[meta["tier"]]}
    if rid != FACILITATOR:
        out_meta["tools"] = ", ".join(meta["tools"])
    text = "%s\n\n%s\n\n%s\n" % (header, preamble.strip(), body.strip())
    return frontmatter.join(out_meta, text)


def _sources(roles_dir: Path) -> Tuple[Dict[str, str], str, List[Tuple[str, dict, str]]]:
    """The tiers, the preamble, and every Role source, validated: (id, attributes, body) in id order."""
    tiers = _load_tiers(roles_dir)
    preamble_path = roles_dir / "_preamble.md"
    try:
        preamble = preamble_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RoleError(preamble_path, "cannot read preamble: %s" % exc)
    found = []
    for path in sorted(roles_dir.glob("*.md")):
        if path.name.startswith("_"):
            continue
        try:
            meta, body = frontmatter.split(path.read_text(encoding="utf-8"), str(path))
        except (OSError, MasterworkError) as exc:
            raise RoleError(path, str(exc))
        _validate(path, meta, body, tiers)  # a held Role is validated exactly like any other
        found.append((path.stem, meta, body))
    return tiers, preamble, found


def _entry(meta: dict) -> Dict[str, Any]:
    return {"name": meta["name"], "half": meta["half"], "disciplines": meta["disciplines"],
            "dangerous": _is_dangerous(meta["disciplines"]), "tier": meta["tier"],
            "mode": meta["mode"], "reads": meta["reads"], "artifacts": meta["artifacts"]}


def render_all(roles_dir: Path) -> Dict[str, str]:
    """Every Role's generated text, keyed by Role id, held Roles included. Nothing is written."""
    tiers, preamble, found = _sources(roles_dir)
    return {rid: _render(rid, meta, body, preamble, tiers) for rid, meta, body in found}


def roster_all(roles_dir: Path) -> Dict[str, Any]:
    """The roster as it would be with no Role held: every Role's entry, keyed by Role id."""
    return {rid: _entry(meta) for rid, meta, _ in _sources(roles_dir)[2]}


def _generate(roles_dir: Path) -> Dict[Path, str]:
    """Return every generated file, keyed by its path relative to the plugin dir. A held Role gets none."""
    tiers, preamble, found = _sources(roles_dir)
    files: Dict[Path, str] = {}
    roster: Dict[str, Any] = {}
    for rid, meta, body in found:
        if rid in HELD:
            continue
        target = FACILITATOR_FILE if rid == FACILITATOR else Path("agents") / (rid + ".md")
        files[target] = _render(rid, meta, body, preamble, tiers)
        roster[rid] = _entry(meta)
    files[ROSTER] = json.dumps({"schema_version": 1, "roles": roster}, indent=2, sort_keys=True) + "\n"
    return files


def _existing(plugin_dir: Path) -> List[Path]:
    found = [p.relative_to(plugin_dir) for p in (plugin_dir / "agents").glob("*.md")]
    if (plugin_dir / FACILITATOR_FILE).exists():
        found.append(FACILITATOR_FILE)
    return found


def build(roles_dir: Path, plugin_dir: Path) -> List[Path]:
    """Write all generated files, removing stale ones. Returns the paths written."""
    files = _generate(roles_dir)
    for rel in _existing(plugin_dir):
        if rel not in files:
            (plugin_dir / rel).unlink()
    written = []
    for rel, text in sorted(files.items()):
        dest = plugin_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(text.encode("utf-8"))
        written.append(dest)
    return written


def check(roles_dir: Path, plugin_dir: Path) -> List[Path]:
    """List generated files that differ from a fresh build (changed, missing or stale)."""
    tmp = Path(tempfile.mkdtemp(prefix="masterwork-build-"))
    try:
        fresh = {p.relative_to(tmp) for p in build(roles_dir, tmp)}
        current = set(_existing(plugin_dir)) | ({ROSTER} if (plugin_dir / ROSTER).exists() else set())
        differing = []
        for rel in sorted(fresh | current):
            a, b = plugin_dir / rel, tmp / rel
            if rel not in fresh or rel not in current or a.read_bytes() != b.read_bytes():
                differing.append(a)
        return differing
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def main(argv: List[str]) -> int:
    if argv not in ([], ["--check"]):
        print("usage: build_roles.py [--check]", file=sys.stderr)
        return 2
    roles_dir, plugin_dir = REPO / "roles", REPO / "plugin"
    try:
        if argv:
            stale = check(roles_dir, plugin_dir)
            for path in stale:
                print("out of date: %s" % path.relative_to(REPO))
            return 1 if stale else 0
        for path in build(roles_dir, plugin_dir):
            print("wrote %s" % path.relative_to(REPO))
        return 0
    except MasterworkError as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
