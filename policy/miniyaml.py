"""A small YAML reader used when PyYAML is not installed.

Supports the subset the policy files and case files use: comments, nested mappings,
block lists (of scalars or mappings), flow mappings {a: 1} and flow lists [1, 2],
quoted and plain scalars, numbers, booleans and null. Not supported: anchors/aliases,
multi-line strings, multiple documents. If PyYAML is available, checks.py uses it.
"""

from __future__ import annotations

import re

_NUM = re.compile(r"^[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$")


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(text: str):
    t = text.strip()
    if t == "" or t in ("~", "null", "Null", "NULL"):
        return None
    if t in ("true", "True", "TRUE"):
        return True
    if t in ("false", "False", "FALSE"):
        return False
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
        body = t[1:-1]
        if t[0] == '"':
            body = body.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8") \
                if "\\" in body else body
        return body
    if t.startswith("{") or t.startswith("["):
        return _flow(t)
    if _NUM.match(t):
        return float(t) if any(c in t for c in ".eE") else int(t)
    return t


def _split_flow(body: str) -> list[str]:
    parts, depth, quote, cur = [], 0, None, []
    for ch in body:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def _split_key(text: str):
    """Split 'key: value' at the first top-level colon followed by space or end."""
    depth, quote = 0, None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == ":" and depth == 0 and (i + 1 == len(text) or text[i + 1] in " \t"):
            return text[:i].strip(), text[i + 1:].strip()
    return None


def _flow(text: str):
    t = text.strip()
    if t.startswith("{"):
        out = {}
        for part in _split_flow(t[1:-1]):
            kv = _split_key(part.strip())
            if kv is None:
                raise ValueError(f"cannot parse flow mapping entry: {part!r}")
            out[_scalar(kv[0])] = _scalar(kv[1])
        return out
    return [_scalar(p) for p in _split_flow(t[1:-1])]


def loads(text: str):
    lines = []
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if line.strip() and line.strip() != "---":
            lines.append((len(line) - len(line.lstrip(" ")), line.strip()))
    value, _ = _block(lines, 0, lines[0][0] if lines else 0)
    return value


def _block(lines, i, indent):
    if i >= len(lines):
        return None, i
    if lines[i][1].startswith("- ") or lines[i][1] == "-":
        return _seq(lines, i, indent)
    return _map(lines, i, indent)


def _map(lines, i, indent, out=None):
    out = {} if out is None else out
    while i < len(lines) and lines[i][0] == indent and not lines[i][1].startswith("- "):
        kv = _split_key(lines[i][1])
        if kv is None:
            raise ValueError(f"cannot parse line: {lines[i][1]!r}")
        key, rest = kv
        i += 1
        if rest:
            rest, i = _continuation(lines, i, indent, rest)
            out[_scalar(key)] = _scalar(rest)
        elif i < len(lines) and lines[i][0] > indent and _is_plain_value(lines[i][1]):
            rest, i = _continuation(lines, i + 1, indent, lines[i][1])
            out[_scalar(key)] = _scalar(rest)
        elif i < len(lines) and (lines[i][0] > indent or
                                 (lines[i][0] == indent and lines[i][1].startswith("- "))):
            out[_scalar(key)], i = _block(lines, i, lines[i][0])
        else:
            out[_scalar(key)] = None
    return out, i


def _is_plain_value(text: str) -> bool:
    """A deeper line that is a value on its own, not a key or list item."""
    return not text.startswith("- ") and text != "-" and (
        text.startswith(("[", "{", '"', "'")) or _split_key(text) is None)


def _continuation(lines, i, indent, rest):
    """Join wrapped plain or quoted scalars: deeper lines that are not keys or items."""
    if rest.startswith(("[", "{")) and _balanced(rest):
        return rest, i
    if rest[:1] in "\"'" and len(rest) > 1 and rest[-1] == rest[0]:
        return rest, i
    parts = [rest]
    while i < len(lines) and lines[i][0] > indent and (
            rest[:1] in "\"'[{" or _is_plain_value(lines[i][1])):
        parts.append(lines[i][1])
        i += 1
        joined = " ".join(parts)
        if joined[:1] in "\"'" and len(joined) > 1 and joined[-1] == joined[0]:
            break
        if joined[:1] in "[{" and _balanced(joined):
            break
    return " ".join(parts), i


def _balanced(text: str) -> bool:
    depth, quote = 0, None
    for ch in text:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
    return depth == 0


def _seq(lines, i, indent):
    out = []
    while i < len(lines) and lines[i][0] == indent and (lines[i][1].startswith("- ") or lines[i][1] == "-"):
        item = lines[i][1][1:].strip()
        i += 1
        if not item:
            val, i = _block(lines, i, lines[i][0]) if i < len(lines) and lines[i][0] > indent else (None, i)
            out.append(val)
        elif _split_key(item) and not item.startswith(("{", "[", '"', "'")):
            # "- key: value" starts a mapping whose other keys sit at indent + 2
            key, rest = _split_key(item)
            child_indent = indent + 2
            m = {}
            if rest:
                rest, i = _continuation(lines, i, child_indent, rest)
                m[_scalar(key)] = _scalar(rest)
            elif i < len(lines) and lines[i][0] > child_indent:
                m[_scalar(key)], i = _block(lines, i, lines[i][0])
            else:
                m[_scalar(key)] = None
            if i < len(lines) and lines[i][0] == child_indent and not lines[i][1].startswith("- "):
                m, i = _map(lines, i, child_indent, m)
            out.append(m)
        else:
            item, i = _continuation(lines, i, indent, item)
            out.append(_scalar(item))
    return out, i
