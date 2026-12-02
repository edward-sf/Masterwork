"""A package's drafts, read once with a size limit and checked before anything is written into the project.

A draft is a file under the package's `canon/` or `adrs/` that finishing copies into `masterwork/`, to be kept
with the project and perhaps shared. Code checks four things in it, and only those: no line holds the project
folder's or the home folder's full path, no character that does not print, no email address, and not the
person's own name as git has it. Three kinds of address are let through: one at a domain reserved for examples,
git's `git@host:` repository address, and, in a project document's draft only, one the current document of the
same name already holds; the name is let through in the same place. The name is read once per check, through
the one fixed `git var GIT_AUTHOR_IDENT`, only when there is a draft, and is held in memory only: never written,
hashed or printed. Everything else about a draft is an instruction to the Roles and the person's own reading.

No problem repeats text from a draft. A draft is named only when its name is a project document's file name or
a plain lowercase name; any other draft is "a draft whose name cannot be shown". A file under `canon/` whose name
is not a project document's cannot be a draft at all: such files are only counted, never named (`strays`).
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Set, Tuple, Union

from . import GuardError, gitops, package, plan, project, stages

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
NAME = "a person's name from git's settings"
NAME_DESCRIBE = ("Where a draft holds a person's name, write the Role, or the human, instead. If the words are not a "
                 "name, reword them.")
NAME_MAX, NAME_WORDS, NAME_LETTERS = 128, 2, 5
STRAY_ONE = "a file in %s is not a project document, so it cannot be a draft"
STRAY_MANY = "%d files in %s are not project documents, so they cannot be drafts"
STRAY_DESCRIBE = ("A project document draft is named for the document, such as PRODUCT.md. Move any other file into "
                  "its Role's own folder.")


class _Read:
    """The default for `check`'s `name`: read it from git, once, when there is a draft."""


READ = _Read()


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


def strays(root: Path, slug: str) -> int:
    """How many entries under the package's `canon/` end in `.md` but are not named for a project document.

    The folder is listed only when it is a real folder, never through a link (the link refusals deal with that).
    No name is ever returned: a name there is text someone else chose."""
    folder = package.dir_for(root, slug) / "canon"
    if project.symlink_on_path(root, folder) is not None or not folder.is_dir():
        return 0
    known = set(package.document_names())
    return sum(1 for name in os.listdir(str(folder)) if name.endswith(".md") and name not in known)


def stray_problem(root: Path, slug: str, listed: bool = False) -> Optional[str]:
    """The one problem for every file under `canon/` that cannot be a draft, by the folder's built path and a count,
    or None when there is none. In the approval list (`listed`) it carries its own way on; in the drafts list the
    way on is said once, after the list (`STRAY_DESCRIBE`)."""
    count = strays(root, slug)
    if not count:
        return None
    folder = (package.dir_for(root, slug) / "canon").relative_to(root).as_posix() + "/"
    if count == 1:
        return STRAY_ONE % folder + (". Move it into its Role's own folder." if listed else "")
    return STRAY_MANY % (count, folder) + (". Move them into their Role's own folder." if listed else "")


def _is_stray(problem: str) -> bool:
    return problem.endswith(("so it cannot be a draft", "so they cannot be drafts"))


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


def _usable(name: Optional[str]) -> Optional[str]:
    """The name with its whitespace runs as one space, or None when it is not checked: none, longer than 128
    characters, fewer than two words, or fewer than five letters in all."""
    if not name or len(name) > NAME_MAX:
        return None
    words = name.split()
    if len(words) < NAME_WORDS or sum(1 for char in name if char.isalpha()) < NAME_LETTERS:
        return None
    return " ".join(words)


def _holds(line: str, name: str) -> bool:
    """Whether a line holds the whole name, written the same way, as separate words: its whitespace runs count as
    one, and the characters either side are not letters or digits. One normalised copy of the line, then a
    `find` loop, so the work grows with the line's length."""
    if name.split(" ", 1)[0] not in line:  # normalising changes only whitespace, which the first word has none of
        return False
    text = " ".join(line.split())
    i = text.find(name)
    while i != -1:
        end = i + len(name)
        if (i == 0 or not text[i - 1].isalnum()) and (end == len(text) or not text[end].isalnum()):
            return True
        i = text.find(name, i + 1)
    return False


def _kept(root: Path, rel: str, name: Optional[str] = None) -> Tuple[Set[str], bool]:
    """The addresses the current project document of the same name already holds, and whether it holds the name,
    for a document's draft only.

    The document is read once, with the drafts' size limit; one that cannot be read lets nothing through."""
    folder, _, doc = rel.partition("/")
    if folder != "canon" or doc not in package.document_names():
        return set(), False
    try:
        text = project.read_bounded(root, project.paths(root).canon / doc, DRAFT_LIMIT).decode("utf-8")
    except project.Unreadable:
        return set(), False
    lines = plan._lines(text)
    return ({address for line in lines for address in _addresses(line)},
            name is not None and any(_holds(line, name) for line in lines))


def check(root: Path, texts: Dict[str, bytes], name: Union[_Read, Optional[str]] = READ) -> List[str]:
    """Every problem in the drafts' text, in file order: a full path, an email address or the person's name by
    line, then a character that does not print.

    The name is read from git once, at the start, and only when there is a draft; a caller may give it instead.
    It is held in this call only, and no problem holds it, a part of it or its length."""
    problems: List[str] = []
    if isinstance(name, _Read):
        name = gitops.author_name(root) if texts else None
    person = _usable(name)
    roots, home = stages.private_paths(root)
    for rel, data in texts.items():
        shown_as = shown(rel)
        text = data.decode("utf-8")
        where_of = (lambda n: "in %s, line %d" % (shown_as, n)) if shown_as else (lambda n: "in %s" % UNSHOWN)
        kept: Optional[Tuple[Set[str], bool]] = None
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
                    kept = _kept(root, rel, person)
                if found - kept[0]:
                    problems.append("%s, %s" % (EMAIL, where_of(number)))
            if person is not None and _holds(line, person):
                if kept is None:
                    kept = _kept(root, rel, person)
                if not kept[1]:
                    problems.append("%s, %s" % (NAME, where_of(number)))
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
    if any(p.startswith(NAME + ",") for p in problems):
        lines.append(NAME_DESCRIBE)
    if any(_is_stray(p) for p in problems):
        lines.append(STRAY_DESCRIBE)
    lines.append("Ask the Role that owns each document to redo its draft without these problems, then run %s again."
                 % again)
    return GuardError("\n".join(lines))


def take(root: Path, slug: str, again: str) -> Dict[str, bytes]:
    """The drafts, read and checked, or a refusal that lists every problem at once: first any file under `canon/`
    that cannot be a draft, counted and never named."""
    stray = stray_problem(root, slug)
    texts, problems = read(root, slug)
    problems = ([stray] if stray else []) + problems + check(root, texts)
    if problems:
        raise refusal(slug, problems, again)
    return texts


def refuse_problems(root: Path, slug: str, again: str) -> None:
    take(root, slug, again)


def hashes(texts: Dict[str, bytes]) -> Dict[str, str]:
    """What a record keeps of the drafts: each one's SHA-256, by `canon/<name>` or `adrs/<name>`."""
    return {rel: hashlib.sha256(data).hexdigest() for rel, data in sorted(texts.items())}
