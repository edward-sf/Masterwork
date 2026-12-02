"""A package's drafts, read once with a size limit and checked before anything is written into the project.

A draft is a file under the package's `canon/` or `adrs/` that finishing copies into `masterwork/`, to be kept
with the project and perhaps shared. Code checks three things in it, and only those: no line holds the project
folder's or the home folder's full path, no character that does not print, and no email address. Three kinds
of address are let through: one at a domain reserved for examples, git's `git@host:` repository address, and,
in a project document's draft only, one the current document of the same name already holds. No git is run and
no person's name is looked for. Everything else about a draft is an instruction to the Roles and the person's
own reading.

No problem repeats text from a draft. A draft is named only when its name is a project document's file name or
a plain lowercase name; any other draft is "a draft whose name cannot be shown".
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Set, Tuple

from . import GuardError, package, plan, project, stages

DRAFT_LIMIT = 1024 * 1024
LISTED = 50
FOLDERS = ("canon", "adrs")
_PLAIN = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")
UNSHOWN = "a draft whose name cannot be shown"
EMAIL = "an email address"
DESCRIBE = ("Where a draft holds an email address, say what kind it is and where to find it, instead of copying it. "
            "An address at example.com is allowed as a made-up example.")
_LOCAL_RUN = re.compile(r"[A-Za-z0-9._%+-]+")
_DOMAIN = re.compile(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
_LETTERS = re.compile(r"^[A-Za-z]{2,}$")
LOCAL_MAX, DOMAIN_MAX = 64, 253
RESERVED_DOMAINS = ("example.com", "example.net", "example.org")
RESERVED_ENDINGS = ("example", "invalid", "test", "localhost")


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


def _reserved(local: str, domain: str) -> bool:
    if local == "git":  # git's own repository address, git@host:owner/repo
        return True
    if domain in RESERVED_DOMAINS or domain.endswith(tuple("." + d for d in RESERVED_DOMAINS)):
        return True
    return domain.rsplit(".", 1)[-1] in RESERVED_ENDINGS


def _addresses(line: str) -> Iterator[str]:
    """Each email address in one line, lowercased, leaving out the reserved ones.

    Driven by finding each `@`: the local part is the run of address characters just before it (at most 64),
    and the domain is matched at one fixed place after it (at most 253 characters), with a last label of two
    or more letters. Each character is looked at a bounded number of times, so a long line costs only its length.
    """
    if "@" not in line:
        return
    run_start = {m.end(): m.start() for m in _LOCAL_RUN.finditer(line)}
    i = line.find("@")
    while i != -1:
        start = run_start.get(i)
        domain = _DOMAIN.match(line, i + 1, i + 1 + DOMAIN_MAX)
        if start is not None and domain is not None:
            local = line[max(start, i - LOCAL_MAX):i].lower()
            host = domain.group(0).lower()
            if _LETTERS.match(host.rsplit(".", 1)[-1]) and not _reserved(local, host):
                yield "%s@%s" % (local, host)
        i = line.find("@", i + 1)


def _kept(root: Path, rel: str) -> Set[str]:
    """The addresses the current project document of the same name already holds, for a document's draft only.

    The document is read once, with the drafts' size limit; one that cannot be read lets nothing through."""
    folder, _, name = rel.partition("/")
    if folder != "canon" or name not in package.document_names():
        return set()
    try:
        text = project.read_bounded(root, project.paths(root).canon / name, DRAFT_LIMIT).decode("utf-8")
    except project.Unreadable:
        return set()
    return {address for line in plan._lines(text) for address in _addresses(line)}


def check(root: Path, texts: Dict[str, bytes]) -> List[str]:
    """Every problem in the drafts' text, in file order: a full path or an email address by line, then a
    character that does not print."""
    problems: List[str] = []
    roots, home = stages.private_paths(root)
    for rel, data in texts.items():
        name = shown(rel)
        text = data.decode("utf-8")
        where_of = (lambda n: "in %s, line %d" % (name, n)) if name else (lambda n: "in %s" % UNSHOWN)
        kept: Optional[Set[str]] = None
        for number, line in enumerate(plan._lines(text), 1):
            rest = line
            for path in roots:
                rest = rest.replace(path, "")
            if rest != line:
                problems.append("the full path of the project folder, %s" % where_of(number))
            if home and home in rest:
                problems.append("the full path of your home folder, %s" % where_of(number))
            found = set(_addresses(line))
            if found:
                if kept is None:
                    kept = _kept(root, rel)
                if found - kept:
                    problems.append("%s, %s" % (EMAIL, where_of(number)))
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
    if any(p.startswith(EMAIL + ",") for p in problems):
        lines.append(DESCRIBE)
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
