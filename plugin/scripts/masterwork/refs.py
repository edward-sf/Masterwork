"""References to files or sections: ``kind:path`` or ``kind:path#section``."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

KINDS = ("canon", "package", "brief", "restricted")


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
