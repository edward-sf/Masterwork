"""A small YAML subset: load and dump with the standard library only.

Supported: block mappings, block sequences (of scalars or mappings), flow
sequences of scalars, scalars (null, true/false, integers, bare and quoted
strings), ``#`` comments, 2-space indentation. Anything else raises
YamlSubsetError, whose str() is ``<source>:<line>: <message>``.
"""
from __future__ import annotations

import re
from typing import Any, List, NamedTuple, Optional, Tuple

from . import MasterworkError

INDENT = 2
_INT = re.compile(r"-?[0-9]+\Z")
_BAD_START = "&*!|>{%@`"
_QUOTE_START = "['\"" + _BAD_START  # dump must quote anything the loader rejects
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"'}


class YamlSubsetError(MasterworkError):
    def __init__(self, message: str, source: str = "<string>", line: int = 0):
        super().__init__("%s:%d: %s" % (source, line, message))
        self.message = message
        self.source = source
        self.line = line


class _Line(NamedTuple):
    no: int
    indent: int
    text: str


def _quote_opens(text: str, i: int) -> bool:
    """A quote starts a quoted string only at a token start (not in don't)."""
    return i == 0 or text[i - 1] in " [,"


def _strip_comment(text: str) -> str:
    quote = None
    i = 0
    while i < len(text):
        c = text[i]
        if quote is None:
            if c in "'\"" and _quote_opens(text, i):
                quote = c
            elif c == "#" and (i == 0 or text[i - 1] in " \t"):
                return text[:i]
        elif quote == '"':
            if c == "\\":
                i += 1
            elif c == '"':
                quote = None
        elif c == "'":
            if text[i + 1:i + 2] == "'":
                i += 1
            else:
                quote = None
        i += 1
    return text


def _split_key(text: str) -> Optional[Tuple[str, str]]:
    """Split ``key: rest``; None if the text is not a mapping entry."""
    if text[0] in "'\"[":
        return None
    if text.endswith(":"):
        return text[:-1].rstrip(), ""
    idx = text.find(": ")
    if idx < 0:
        return None
    return text[:idx].rstrip(), text[idx + 2:].strip()


def _parse_quoted(text: str, no: int, source: str) -> Tuple[str, int]:
    """Parse a quoted string at text[0]; return (value, index after it)."""
    q = text[0]
    out: List[str] = []
    i = 1
    while i < len(text):
        c = text[i]
        if q == '"' and c == "\\":
            esc = text[i + 1:i + 2]
            if esc not in _ESCAPES:
                raise YamlSubsetError("unsupported escape '\\%s'" % esc, source, no)
            out.append(_ESCAPES[esc])
            i += 2
        elif c == q:
            if q == "'" and text[i + 1:i + 2] == "'":
                out.append("'")
                i += 2
            else:
                return "".join(out), i + 1
        else:
            out.append(c)
            i += 1
    raise YamlSubsetError("unterminated quoted string", source, no)


def _parse_scalar(text: str, no: int, source: str) -> Any:
    if text[0] in "'\"":
        value, end = _parse_quoted(text, no, source)
        if text[end:].strip():
            raise YamlSubsetError("unexpected text after quoted string", source, no)
        return value
    if text[0] in _BAD_START:
        raise YamlSubsetError(
            "unsupported YAML feature (anchors, aliases, tags, multi-line strings, "
            "flow mappings) near %r" % text, source, no)
    if text == "null":
        return None
    if text == "true":
        return True
    if text == "false":
        return False
    if _INT.match(text):
        return int(text)
    return text


def _parse_flow(text: str, no: int, source: str) -> list:
    items: List[Any] = []
    i = 1
    n = len(text)
    while True:
        while i < n and text[i] == " ":
            i += 1
        if i >= n:
            raise YamlSubsetError("unterminated flow sequence: missing ']'", source, no)
        if text[i] == "]":
            if items:
                raise YamlSubsetError("trailing comma in flow sequence", source, no)
            i += 1
            break
        if text[i] == "[":
            raise YamlSubsetError("nested flow sequences are not supported", source, no)
        if text[i] in "'\"":
            item: Any
            item, used = _parse_quoted(text[i:], no, source)
            i += used
        else:
            j = i
            while j < n and text[j] not in ",]":
                j += 1
            raw = text[i:j].strip()
            if not raw:
                raise YamlSubsetError("empty item in flow sequence", source, no)
            item = _parse_scalar(raw, no, source)
            i = j
        items.append(item)
        while i < n and text[i] == " ":
            i += 1
        if i < n and text[i] == ",":
            i += 1
            continue
        if i < n and text[i] == "]":
            i += 1
            break
        raise YamlSubsetError("unterminated flow sequence: missing ']'", source, no)
    if text[i:].strip():
        raise YamlSubsetError("unexpected text after flow sequence", source, no)
    return items


def _parse_value(text: str, no: int, source: str) -> Any:
    if text == "{}":
        return {}
    if text[0] == "[":
        return _parse_flow(text, no, source)
    return _parse_scalar(text, no, source)


class _Parser:
    def __init__(self, lines: List[_Line], source: str):
        self.lines = lines
        self.source = source
        self.i = 0

    def err(self, message: str, line: _Line) -> YamlSubsetError:
        return YamlSubsetError(message, self.source, line.no)

    def parse_block(self, indent: int) -> Any:
        line = self.lines[self.i]
        if line.text == "-" or line.text.startswith("- "):
            return self.parse_sequence(indent)
        return self.parse_mapping(indent)

    def child_indent(self, parent: _Line, indent: int) -> bool:
        """True if the next line is a child block of the given parent."""
        if self.i >= len(self.lines) or self.lines[self.i].indent <= indent:
            return False
        nxt = self.lines[self.i]
        if nxt.indent != indent + INDENT:
            raise self.err("bad indentation: expected %d spaces, found %d"
                           % (indent + INDENT, nxt.indent), nxt)
        return True

    def parse_mapping(self, indent: int) -> dict:
        result: dict = {}
        while self.i < len(self.lines):
            line = self.lines[self.i]
            if line.indent < indent:
                break
            if line.indent > indent:
                raise self.err("bad indentation: unexpected indent", line)
            if line.text == "-" or line.text.startswith("- "):
                raise self.err("unexpected sequence item in mapping", line)
            split = _split_key(line.text)
            if split is None:
                raise self.err("expected 'key: value'", line)
            key, rest = split
            if not key or key[0] in _BAD_START + "[\"'":
                raise self.err("unsupported or empty mapping key %r" % key, line)
            if key in result:
                raise self.err("duplicate key %r" % key, line)
            self.i += 1
            if rest:
                result[key] = _parse_value(rest, line.no, self.source)
            elif self.child_indent(line, indent):
                result[key] = self.parse_block(indent + INDENT)
            else:
                result[key] = None
        return result

    def parse_sequence(self, indent: int) -> list:
        result: list = []
        while self.i < len(self.lines):
            line = self.lines[self.i]
            if line.indent < indent:
                break
            if line.indent > indent:
                raise self.err("bad indentation: unexpected indent", line)
            if not (line.text == "-" or line.text.startswith("- ")):
                raise self.err("expected '- ' sequence item", line)
            rest = line.text[1:].strip()
            if not rest:
                self.i += 1
                result.append(self.parse_block(indent + INDENT)
                              if self.child_indent(line, indent) else None)
            elif rest.startswith("- ") or rest == "-":
                raise self.err("nested sequences are not supported", line)
            elif _split_key(rest) is not None:
                # "- key: value": reinterpret as a mapping aligned 2 past the dash.
                self.lines[self.i] = _Line(line.no, indent + INDENT, rest)
                result.append(self.parse_mapping(indent + INDENT))
            else:
                self.i += 1
                result.append(_parse_value(rest, line.no, self.source))
        return result


def load(text: str, source: str = "<string>", line_offset: int = 0) -> Any:
    """Parse the YAML subset. ``line_offset`` shifts reported line numbers."""
    lines: List[_Line] = []
    # Split only on \n: str.splitlines also breaks on \x0c, \x85, \u2028 etc.
    raw_lines = text.split("\n")
    if raw_lines[-1] == "":
        raw_lines.pop()
    for no, raw in enumerate(raw_lines, start=1 + line_offset):
        body = _strip_comment(raw.rstrip("\r")).rstrip(" \t")
        if not body.strip():
            continue
        stripped = body.lstrip(" ")
        if stripped.startswith("\t") or "\t" in body[:len(body) - len(stripped)]:
            raise YamlSubsetError("tabs are not allowed for indentation", source, no)
        lines.append(_Line(no, len(body) - len(stripped), stripped))
    if not lines:
        return {}
    parser = _Parser(lines, source)
    if lines[0].indent != 0:
        raise parser.err("bad indentation: document must start at column 0", lines[0])
    value = parser.parse_block(0)
    if parser.i < len(lines):
        raise parser.err("bad indentation: unexpected content", lines[parser.i])
    return value


# ---------------------------------------------------------------- dump

def _dump_error(message: str) -> YamlSubsetError:
    return YamlSubsetError(message, "<dump>", 0)


def _needs_quotes(s: str, in_flow: bool) -> bool:
    if s == "" or s != s.strip() or s[0] in _QUOTE_START or s[0] == "-" and s[1:2] in ("", " "):
        return True
    if s in ("null", "true", "false") or _INT.match(s):
        return True
    if ": " in s or " #" in s or s.endswith(":") or "\n" in s or "\t" in s or "\r" in s:
        return True
    if s[0] == "#" or (in_flow and any(c in s for c in ",[]")):
        return True
    return False


def _dump_string(s: str, in_flow: bool = False) -> str:
    if not _needs_quotes(s, in_flow):
        return s
    out = s.replace("\\", "\\\\").replace('"', '\\"')
    out = out.replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")
    return '"%s"' % out


def _dump_scalar(v: Any, in_flow: bool = False) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return _dump_string(v, in_flow)
    raise _dump_error("cannot dump value of type %s" % type(v).__name__)


def _is_scalar(v: Any) -> bool:
    return not isinstance(v, (dict, list))


def _dump_key(k: Any) -> str:
    if not isinstance(k, str) or not k or _needs_quotes(k, True) or k != _dump_string(k):
        raise _dump_error("unsupported mapping key %r" % (k,))
    return k


def _dump_mapping(d: dict, indent: int, first_prefix: str = "") -> List[str]:
    lines: List[str] = []
    pad = " " * indent
    for n, (k, v) in enumerate(d.items()):
        prefix = first_prefix if n == 0 and first_prefix else pad
        key = _dump_key(k)
        if isinstance(v, dict):
            if not v:
                lines.append("%s%s: {}" % (prefix, key))
                continue
            lines.append("%s%s:" % (prefix, key))
            lines.extend(_dump_mapping(v, indent + INDENT))
        elif isinstance(v, list):
            if all(_is_scalar(x) for x in v):
                lines.append("%s%s: %s" % (prefix, key, _dump_flow(v)))
            else:
                lines.append("%s%s:" % (prefix, key))
                lines.extend(_dump_sequence(v, indent + INDENT))
        else:
            lines.append("%s%s: %s" % (prefix, key, _dump_scalar(v)))
    return lines


def _dump_flow(items: list) -> str:
    return "[%s]" % ", ".join(_dump_scalar(x, True) for x in items)


def _dump_sequence(items: list, indent: int) -> List[str]:
    lines: List[str] = []
    pad = " " * indent
    for item in items:
        if isinstance(item, dict):
            if not item:
                lines.append("%s- {}" % pad)
                continue
            lines.extend(_dump_mapping(item, indent + INDENT, pad + "- "))
        elif isinstance(item, list):
            raise _dump_error("cannot dump nested sequences")
        else:
            lines.append("%s- %s" % (pad, _dump_scalar(item)))
    return lines


def dump(data: Any) -> str:
    """Serialize to the YAML subset, preserving dict order, ending in a newline."""
    if isinstance(data, dict):
        lines = _dump_mapping(data, 0)
    elif isinstance(data, list):
        lines = _dump_sequence(data, 0)
    else:
        raise _dump_error("top-level value must be a mapping or a sequence")
    return "".join(line + "\n" for line in lines)
