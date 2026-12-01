"""Markdown files with a YAML-subset frontmatter block delimited by ``---`` lines."""
from __future__ import annotations

import re
from typing import Tuple

from . import yamlsub

DELIM = "---"


def split(text: str, source: str) -> Tuple[dict, str]:
    lines = re.findall(r"[^\n]*\n|[^\n]+", text)  # split on \n only
    if not lines or lines[0].rstrip("\r\n") != DELIM:
        raise yamlsub.YamlSubsetError("missing frontmatter: file must start with '---'", source, 1)
    for i in range(1, len(lines)):
        if lines[i].rstrip("\r\n") == DELIM:
            meta = yamlsub.load("".join(lines[1:i]), source, line_offset=1)
            if not isinstance(meta, dict):
                raise yamlsub.YamlSubsetError("frontmatter must be a mapping", source, 2)
            return meta, "".join(lines[i + 1:])
    raise yamlsub.YamlSubsetError("frontmatter is not closed: missing closing '---'", source, 1)


def join(meta: dict, body: str) -> str:
    return "%s\n%s%s\n%s" % (DELIM, yamlsub.dump(meta), DELIM, body)
