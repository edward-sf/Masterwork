"""References to files or sections: ``kind:path`` or ``kind:path#section``."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

KINDS = ("canon", "package", "brief")


@dataclass(frozen=True)
class Ref:
    kind: str
    path: str
    section: Optional[str] = None

    def __str__(self) -> str:
        if self.section is None:
            return "%s:%s" % (self.kind, self.path)
        return "%s:%s#%s" % (self.kind, self.path, self.section)


def parse(text: str) -> Ref:
    kind, sep, rest = text.partition(":")
    if not sep or kind not in KINDS:
        raise ValueError("invalid reference %r: expected one of %s followed by ':'"
                         % (text, "|".join(KINDS)))
    path, hash_sep, section = rest.partition("#")
    if not path:
        raise ValueError("invalid reference %r: empty path" % text)
    if hash_sep and not section:
        raise ValueError("invalid reference %r: empty section" % text)
    return Ref(kind, path, section if hash_sep else None)


def overlap(a: Ref, b: Ref) -> bool:
    if a.kind != b.kind or a.path != b.path:
        return False
    return a.section is None or b.section is None or a.section == b.section


_SECTION_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789 -"


def section_id(heading: str) -> str:
    """The section name a heading gives, by the rule common Markdown viewers link by.

    Lowercase; every character that is not an ASCII letter, a digit, a space or a hyphen is dropped; each
    space becomes a hyphen. So ``## Who it's for`` is the section ``who-its-for``.
    """
    lowered = (c.lower() if c.isascii() else c for c in heading.strip(" \t"))
    return "".join(c for c in lowered if c in _SECTION_CHARS).replace(" ", "-")


def has_unsafe_part(path: str) -> bool:
    """True when a path has an empty, ``.`` or ``..`` part, so it may not name what it seems to."""
    return any(part in ("", ".", "..") for part in path.split("/"))
