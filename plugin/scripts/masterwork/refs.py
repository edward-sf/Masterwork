"""References to files or sections: ``kind:path`` or ``kind:path#section``."""
from __future__ import annotations

import unicodedata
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
        raise ValueError("invalid reference %r: it must start with %s"
                         % (text, " or ".join([", ".join("%s:" % k for k in KINDS[:-1]), "%s:" % KINDS[-1]])))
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


def hidden(char: str) -> bool:
    """Whether `mw` shows a character as its code point instead of printing it: every control character but the
    line feed (tab, carriage return, backspace, escape, delete and the C1 range among them), every format,
    private-use or surrogate character, the line and paragraph separators and the variation selectors."""
    if char == "\n":
        return False
    code = ord(char)
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        return True
    return unicodedata.category(char) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp")


def printable(text: str) -> bool:
    """Whether every character of a text is one `mw` prints as it is: no line feed, and none that `hidden` names."""
    return "\n" not in text and not any(hidden(char) for char in text)


def shown_character(char: str) -> str:
    """The one form a character `mw` does not print takes in output: its code point in square brackets, such as
    ``[U+001B]``, set apart so that a letter or digit next to it cannot be read as part of it."""
    return "[U+%04X]" % ord(char)


def one_line(text: str) -> str:
    """Text from a record, on one line: a line feed or carriage return in it is shown as its code point, so a
    hand-edited record cannot add a line to the output."""
    return text.replace("\r", shown_character("\r")).replace("\n", shown_character("\n"))
