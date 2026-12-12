"""Minimal, standard-library TOON (Token-Oriented Object Notation) codec for the kit.

Internal helper (leading underscore: not a CLI entrypoint). Implements the subset of the TOON
spec v4.4 (https://toonformat.dev, https://github.com/toon-format/spec) that kit files use:

- objects (`key: value`, nested `key:` blocks), quoted and unquoted keys
- primitive inline arrays `key[N]: a,b,c` and empty arrays `key: []`
- tabular arrays of uniform objects `key[N]{f1,f2}:` + one row per line
- list arrays `key[N]:` + `- item` lines (primitives, objects with the first field on the hyphen
  line, inline primitive arrays `- [M]: a,b`)
- full-line `#` comments (decoder only; the encoder never emits them)
- comma delimiter, 2-space indentation, strict length checks

Deviation: primitive arrays longer than INLINE_MAX characters are encoded in list form
(`- item` per line) instead of inline, so prose lists stay readable; decoders accept both.

Not implemented (raise ToonError if met): tab/pipe delimiters, keyed tabular objects
`key[N:]{..}:`, nested field groups, root arrays. Numbers decode per the JSON grammar; anything
else stays a string. `loads(dumps(x)) == x` for every value the encoder accepts.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any

__all__ = ["ToonError", "loads", "dumps", "load", "dump"]

INDENT = 2
INLINE_MAX = 100  # longer primitive arrays are written in list form (one item per line)
NUM_RE = re.compile(r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$")
NUMLIKE_RE = re.compile(r"^[+-]?[0-9]+(?:\.[0-9]+)?(?:e[+-]?[0-9]+)?$", re.I)
KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
HEADER_RE = re.compile(r'^(?P<key>"(?:[^"\\]|\\.)*"|[^\[\]:"]*)\[(?P<n>0|[1-9][0-9]*)(?P<keyed>:)?\](?:\{(?P<fields>[^}]*)\})?:(?P<rest>.*)$')


class ToonError(ValueError):
    """Raised for input the codec cannot decode or values it cannot encode."""

    def __init__(self, msg: str, line: int | None = None):
        super().__init__(f"line {line}: {msg}" if line else msg)
        self.line = line


# ---------------------------------------------------------------- tokens

def _unescape(s: str, line: int) -> str:
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        if i + 1 >= len(s):
            raise ToonError("dangling escape", line)
        n = s[i + 1]
        if n in '\\"':
            out.append(n)
        elif n == "n":
            out.append("\n")
        elif n == "r":
            out.append("\r")
        elif n == "t":
            out.append("\t")
        elif n == "u":
            h = s[i + 2 : i + 6]
            if not re.fullmatch(r"[0-9a-fA-F]{4}", h):
                raise ToonError("bad \\u escape", line)
            cp = int(h, 16)
            if 0xD800 <= cp <= 0xDFFF:
                raise ToonError("surrogate escape", line)
            out.append(chr(cp))
            i += 4
        else:
            raise ToonError(f"unknown escape \\{n}", line)
        i += 2
    return "".join(out)


def _token(raw: str, line: int) -> Any:
    t = raw.strip(" ")
    if t.startswith('"'):
        if len(t) < 2 or not t.endswith('"') or _quote_end(t, 0) != len(t) - 1:
            raise ToonError(f"bad quoted token {t!r}", line)
        return _unescape(t[1:-1], line)
    if t == "true":
        return True
    if t == "false":
        return False
    if t == "null":
        return None
    if NUM_RE.match(t):
        if re.fullmatch(r"-?[0-9]+", t):
            return int(t)
        v = float(t)
        return int(v) if v.is_integer() and abs(v) < 2**53 else v
    return t


def _key(raw: str, line: int) -> str:
    t = raw.strip(" ")
    if t.startswith('"'):
        return _token(t, line)
    return t


def _quote_end(s: str, start: int) -> int:
    """Index of the closing quote for the quote at `start`, or -1."""
    i = start + 1
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == '"':
            return i
        i += 1
    return -1


def _find_unquoted(s: str, ch: str) -> int:
    i = 0
    while i < len(s):
        if s[i] == '"':
            e = _quote_end(s, i)
            if e < 0:
                return -1
            i = e + 1
            continue
        if s[i] == ch:
            return i
        i += 1
    return -1


def _split(s: str, line: int) -> list[str]:
    parts, cur, i = [], [], 0
    while i < len(s):
        c = s[i]
        if c == '"':
            e = _quote_end(s, i)
            if e < 0:
                raise ToonError("unterminated string", line)
            cur.append(s[i : e + 1])
            i = e + 1
            continue
        if c == ",":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    parts.append("".join(cur))
    return parts


# ---------------------------------------------------------------- decoder

class _Lines:
    def __init__(self, text: str):
        if text.startswith("﻿"):
            text = text[1:]
        self.items: list[tuple[int, int, str]] = []  # (lineno, depth, content)
        for no, raw in enumerate(text.split("\n"), 1):
            raw = raw[:-1] if raw.endswith("\r") else raw
            raw = raw.rstrip(" ")
            stripped = raw.lstrip(" ")
            if not stripped or stripped.startswith("#"):
                continue
            ind = len(raw) - len(stripped)
            if "\t" in raw[:ind] or ind % INDENT:
                raise ToonError("indentation must be a multiple of 2 spaces", no)
            self.items.append((no, ind // INDENT, stripped))
        self.i = 0

    def peek(self):
        return self.items[self.i] if self.i < len(self.items) else None

    def next(self):
        it = self.items[self.i]
        self.i += 1
        return it


def _parse_header(content: str):
    colon = _find_unquoted(content, ":")
    br = _find_unquoted(content, "[")
    if br < 0 or colon < 0 or br > colon:
        return None
    m = HEADER_RE.match(content)
    if not m:
        return "bad"
    return m


def _decode_object(L: _Lines, depth: int) -> dict:
    obj: dict = {}
    while (p := L.peek()) and p[1] >= depth:
        no, d, content = p
        if d > depth:
            raise ToonError("unexpected indentation", no)
        if content == "-" or content.startswith("- "):
            raise ToonError("list item outside a list", no)
        L.next()
        k, v = _decode_field(L, no, depth, content)
        if k in obj:
            raise ToonError(f"duplicate key {k!r}", no)
        obj[k] = v
    return obj


def _decode_field(L: _Lines, no: int, depth: int, content: str):
    h = _parse_header(content)
    if h == "bad":
        raise ToonError(f"bad array header {content!r}", no)
    if h is not None:
        if h.group("keyed"):
            raise ToonError("keyed tabular form is not supported by this codec", no)
        key = _key(h.group("key"), no)
        return key, _decode_array(L, no, depth, int(h.group("n")), h.group("fields"), h.group("rest"))
    colon = _find_unquoted(content, ":")
    if colon < 0:
        raise ToonError(f"expected 'key: value', got {content!r}", no)
    key = _key(content[:colon], no)
    rest = content[colon + 1 :].strip(" ")
    if rest == "":
        nxt = L.peek()
        if nxt and nxt[1] > depth:
            if nxt[1] != depth + 1:
                raise ToonError("depth jump", nxt[0])
            return key, _decode_object(L, depth + 1)
        return key, {}
    if rest == "[]":
        return key, []
    return key, _token(rest, no)


def _decode_array(L: _Lines, no: int, depth: int, n: int, fields: str | None, rest: str) -> list:
    rest = rest.strip(" ")
    if fields is not None:
        if rest:
            raise ToonError("tabular header cannot carry inline values", no)
        names = [_key(f, no) for f in _split(fields, no)]
        if not names or any(f == "" for f in names):
            raise ToonError("empty field list", no)
        rows = []
        while (p := L.peek()) and p[1] == depth + 1:
            rno, _, rc = p
            c, dl = _find_unquoted(rc, ":"), _find_unquoted(rc, ",")
            if c >= 0 and (dl < 0 or c < dl) and len(names) > 1:
                break
            L.next()
            cells = _split(rc, rno)
            if len(cells) != len(names):
                raise ToonError(f"row has {len(cells)} cells, header has {len(names)} fields", rno)
            rows.append({f: _token(c, rno) for f, c in zip(names, cells)})
        if len(rows) != n:
            raise ToonError(f"declared {n} rows, found {len(rows)}", no)
        return rows
    if rest:
        vals = [_token(t, no) for t in _split(rest, no)]
        if len(vals) != n:
            raise ToonError(f"declared {n} values, found {len(vals)}", no)
        return vals
    items = []
    while (p := L.peek()) and p[1] == depth + 1:
        ino, idepth, ic = p
        if not (ic == "-" or ic.startswith("- ")):
            break
        L.next()
        body = ic[2:].strip(" ") if ic != "-" else ""
        if body == "":
            items.append({})
            continue
        if body == "[]":
            items.append([])
            continue
        h = _parse_header(body)
        if h not in (None, "bad") and h.group("key") == "":
            items.append(_decode_array(L, ino, idepth, int(h.group("n")), h.group("fields"), h.group("rest")))
            continue
        if h is not None or _find_unquoted(body, ":") >= 0:
            # object item: first field on the hyphen line, others at depth+2 (field depth d+1 of item)
            k, v = _decode_field(L, ino, idepth + 1, body)
            obj = {k: v}
            more = _decode_object(L, idepth + 1) if (L.peek() and L.peek()[1] == idepth + 1 and not L.peek()[2].startswith("- ") and L.peek()[2] != "-") else {}
            for mk, mv in more.items():
                if mk in obj:
                    raise ToonError(f"duplicate key {mk!r}", ino)
                obj[mk] = mv
            items.append(obj)
            continue
        items.append(_token(body, ino))
    if len(items) != n:
        raise ToonError(f"declared {n} items, found {len(items)}", no)
    return items


def loads(text: str) -> Any:
    """Decode a TOON document (object root, or a single primitive) into Python values."""
    L = _Lines(text)
    first = L.peek()
    if first is None:
        return {}
    if len(L.items) == 1 and _find_unquoted(first[2], ":") < 0 and first[1] == 0:
        return _token(first[2], first[0])
    if first[1] != 0:
        raise ToonError("document must start at depth 0", first[0])
    obj = _decode_object(L, 0)
    if L.peek():
        raise ToonError("trailing content", L.peek()[0])
    return obj


# ---------------------------------------------------------------- encoder

def _num(v: float | int) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if not math.isfinite(v):
        return "null"
    if v == 0:
        return "0"
    if v.is_integer() and abs(v) < 1e21:
        return str(int(v))
    r = repr(v)
    if "e" in r and 1e-6 <= abs(v) < 1e21:
        r = format(v, "f").rstrip("0").rstrip(".")
    return r


def _needs_quote(s: str) -> bool:
    return (
        s == ""
        or s != s.strip(" \t")
        or s in ("true", "false", "null")
        or bool(NUMLIKE_RE.match(s))
        or any(c in s for c in ':"\\[]{},')
        or any(ord(c) < 0x20 for c in s)
        or s[0] in "-#"
    )


def _escape(s: str) -> str:
    out = []
    for c in s:
        if c == "\\":
            out.append("\\\\")
        elif c == '"':
            out.append('\\"')
        elif c == "\n":
            out.append("\\n")
        elif c == "\r":
            out.append("\\r")
        elif c == "\t":
            out.append("\\t")
        elif ord(c) < 0x20:
            out.append(f"\\u{ord(c):04x}")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def _prim(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, (bool, int, float)):
        return _num(v)
    if isinstance(v, str):
        return _escape(v) if _needs_quote(v) else v
    raise ToonError(f"cannot encode {type(v).__name__} as a primitive")


def _enc_key(k: str) -> str:
    if not isinstance(k, str):
        raise ToonError("object keys must be strings")
    return k if KEY_RE.match(k) else _escape(k)


def _is_prim(v: Any) -> bool:
    return v is None or isinstance(v, (str, bool, int, float))


def _tabular_fields(arr: list) -> list[str] | None:
    if not arr or not all(isinstance(x, dict) and x for x in arr):
        return None
    fields = list(arr[0].keys())
    for x in arr:
        if set(x.keys()) != set(fields) or not all(_is_prim(v) for v in x.values()):
            return None
    return fields


def _enc_value(key: str, v: Any, depth: int, out: list[str]) -> None:
    pad = " " * (INDENT * depth)
    k = _enc_key(key)
    if isinstance(v, dict):
        out.append(f"{pad}{k}:")
        _enc_object(v, depth + 1, out)
    elif isinstance(v, list):
        _enc_array(k, v, depth, out)
    else:
        out.append(f"{pad}{k}: {_prim(v)}")


def _enc_object(obj: dict, depth: int, out: list[str]) -> None:
    for k, v in obj.items():
        _enc_value(k, v, depth, out)


def _enc_array(k: str, arr: list, depth: int, out: list[str]) -> None:
    pad = " " * (INDENT * depth)
    if not arr:
        out.append(f"{pad}{k}: []")
        return
    if all(_is_prim(x) for x in arr):
        inline = ",".join(_prim(x) for x in arr)
        if len(inline) <= INLINE_MAX:
            out.append(f"{pad}{k}[{len(arr)}]: " + inline)
            return
        # Deviation (documented): long primitive arrays use list form for readability;
        # spec decoders accept it (§9.4 primitive list items).
        out.append(f"{pad}{k}[{len(arr)}]:")
        out.extend(f"{pad}{' ' * INDENT}- {_prim(x)}" for x in arr)
        return
    fields = _tabular_fields(arr)
    if fields:
        out.append(f"{pad}{k}[{len(arr)}]{{{','.join(_enc_key(f) for f in fields)}}}:")
        for x in arr:
            out.append(pad + " " * INDENT + ",".join(_prim(x[f]) for f in fields))
        return
    out.append(f"{pad}{k}[{len(arr)}]:")
    ipad = pad + " " * INDENT
    for x in arr:
        if _is_prim(x):
            out.append(f"{ipad}- {_prim(x)}")
        elif isinstance(x, list):
            if not x:
                out.append(f"{ipad}- [0]:")
            elif all(_is_prim(y) for y in x):
                out.append(f"{ipad}- [{len(x)}]: " + ",".join(_prim(y) for y in x))
            else:
                raise ToonError("nested non-primitive arrays inside lists are not supported")
        elif isinstance(x, dict):
            if not x:
                out.append(f"{ipad}-")
                continue
            items = list(x.items())
            sub: list[str] = []
            _enc_value(items[0][0], items[0][1], depth + 2, sub)
            sub[0] = f"{ipad}- " + sub[0].lstrip(" ")
            out.extend(sub)
            for mk, mv in items[1:]:
                _enc_value(mk, mv, depth + 2, out)
        else:
            raise ToonError(f"cannot encode {type(x).__name__}")


def dumps(value: Any) -> str:
    """Encode a dict (or a primitive) as TOON. Output has no trailing newline (spec §12)."""
    if isinstance(value, dict):
        out: list[str] = []
        _enc_object(value, 0, out)
        return "\n".join(out)
    if _is_prim(value):
        return _prim(value)
    raise ToonError("root must be an object or a primitive")


def load(path) -> Any:
    from pathlib import Path

    return loads(Path(path).read_text(encoding="utf-8"))


def dump(value: Any, path) -> None:
    from pathlib import Path

    Path(path).write_text(dumps(value) + "\n", encoding="utf-8")


if __name__ == "__main__":  # tiny self-check: python tools/_toon.py
    sample = {"name": "demo", "tags": ["a", "b"], "steps": [{"id": 1, "run": "x: y"}, {"id": 2, "run": ""}],
              "notes": [{"title": "t", "items": ["1", "2"]}], "empty": [], "obj": {"k": None, "n": 1.5}}
    assert loads(dumps(sample)) == sample, dumps(sample)
    print(json.dumps({"status": "ok"}))
