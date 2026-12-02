"""A package's drafts, read once with a size limit and checked before anything is written into the project.

A draft is a file under the package's `canon/` or `adrs/` that finishing copies into `masterwork/`, to be kept
with the project and perhaps shared. Code checks two things in it, and only those: no line holds the project
folder's or the home folder's full path, and no character that does not print. Everything else about a draft
is an instruction to the Roles and the person's own reading.

No problem repeats text from a draft. A draft is named only when its name is a project document's file name or
a plain lowercase name; any other draft is "a draft whose name cannot be shown".
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import GuardError, package, plan, project, stages

DRAFT_LIMIT = 1024 * 1024
LISTED = 50
FOLDERS = ("canon", "adrs")
_PLAIN = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")
UNSHOWN = "a draft whose name cannot be shown"


def shown(rel: str) -> Optional[str]:
    """The name a draft may be called by in output, or None. `rel` is `canon/<name>` or `adrs/<name>`."""
    folder, _, name = rel.partition("/")
    if folder == "canon" and name in package.document_names():
        return name
    if folder == "adrs" and len(name) <= 200 and _PLAIN.match(name):
        return name
    return None


def _named(rel: str) -> str:
    return shown(rel) or UNSHOWN


def read(root: Path, slug: str) -> Tuple[Dict[str, bytes], List[str]]:
    """Every draft's bytes by `canon/<name>` or `adrs/<name>`, read once, and the problems of the ones that could
    not be read: a link, something that is not a regular file, a file over the limit, or text that is not UTF-8."""
    pdir = package.dir_for(root, slug)
    texts: Dict[str, bytes] = {}
    problems: List[str] = []
    for folder in FOLDERS:
        for path in sorted((pdir / folder).glob("*.md")):
            rel = "%s/%s" % (folder, path.name)
            try:
                texts[rel] = project.read_bounded(root, path, DRAFT_LIMIT)
            except project.Unreadable as exc:
                problems.append({"too-large": "%s is larger than 1 MiB" % _named(rel),
                                 "not-utf8": "%s is not valid UTF-8 text" % _named(rel)}.get(
                    exc.reason, "%s is a symbolic link or not a regular file" % _named(rel)))
    return texts, problems


def check(root: Path, texts: Dict[str, bytes]) -> List[str]:
    """Every problem in the drafts' text, in file order: a full path, then a character that does not print."""
    problems: List[str] = []
    roots, home = stages.private_paths(root)
    for rel, data in texts.items():
        name = shown(rel)
        text = data.decode("utf-8")
        where_of = (lambda n: "in %s, line %d" % (name, n)) if name else (lambda n: "in %s" % UNSHOWN)
        for number, line in enumerate(plan._lines(text), 1):
            rest = line
            for path in roots:
                rest = rest.replace(path, "")
            if rest != line:
                problems.append("the full path of the project folder, %s" % where_of(number))
            if home and home in rest:
                problems.append("the full path of your home folder, %s" % where_of(number))
        for number, code in plan.hidden_characters(text):
            problems.append("a character that does not print (U+%04X), %s" % (code, where_of(number)))
    return problems


def refusal(slug: str, problems: List[str], again: str) -> GuardError:
    total = len(problems)
    lines = ["%d problem%s in the drafts of package %s, so nothing was recorded."
             % (total, "" if total == 1 else "s", slug)]
    lines += ["draft problem: %s" % p for p in problems[:LISTED]]
    if total > LISTED:
        lines.append("and %d more problems, not listed; fix the ones above, then run %s again"
                     % (total - LISTED, again))
    lines.append("Ask the Role that owns each document to redo its draft without these problems, then run %s again."
                 % again)
    return GuardError("\n".join(lines))


def take(root: Path, slug: str, again: str) -> Dict[str, bytes]:
    """The drafts, read and checked, or a refusal that lists every problem at once."""
    texts, problems = read(root, slug)
    problems += check(root, texts)
    if problems:
        raise refusal(slug, problems, again)
    return texts


def refuse_problems(root: Path, slug: str, again: str) -> None:
    take(root, slug, again)


def hashes(texts: Dict[str, bytes]) -> Dict[str, str]:
    """What a record keeps of the drafts: each one's SHA-256, by `canon/<name>` or `adrs/<name>`."""
    return {rel: hashlib.sha256(data).hexdigest() for rel, data in sorted(texts.items())}
