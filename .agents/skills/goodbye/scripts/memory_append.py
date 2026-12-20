#!/usr/bin/env python3
"""Append one dated entry to an append-only MEMORY.toon.

MEMORY.toon holds an `entries[N]{date,title,fact,why,follow_up}` table. Dry-run by
default (prints the new row). With --write one row is appended at the end of the table and
the row count is bumped; existing rows are never rewritten. Refuses entries that look like
they contain secrets. The check mode (no --entry) verifies that entry dates ascend.
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

SECRET = re.compile(r"(?i)\b(api[_-]?key|token|password|secret)\s*[:=]\s*\S{8,}")
FIELDS = ["date", "title", "fact", "why", "follow_up"]


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def add_args(p):
    p.add_argument("--file", default="MEMORY.toon")
    p.add_argument("--entry", default="", help="the decision or fact")
    p.add_argument("--title", default="", help="short title")
    p.add_argument("--why", default="", help="why it matters")
    p.add_argument("--follow-up", dest="follow_up", default="", help="next step, if any")
    p.add_argument("--role", default="", help="role folder name, used when the file is new")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    p.add_argument("--write", action="store_true", help="append to the file")


def read(path):
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    return ""


def run(a):
    T = _toon()
    text = read(a.file)
    doc = T.loads(text) if text.strip() else {"role": getattr(a, "role", "") or "", "file": "memory",
                                               "rule": "Append-only: add entries at the end; never edit or delete existing ones.",
                                               "entries": []}
    entries = doc.setdefault("entries", [])
    dates = [str(e.get("date", "")) for e in entries]
    ordered = dates == sorted(dates)
    if not a.entry:
        return {"status": "ok" if ordered else "warn", "entries": len(entries), "ordered": ordered}
    blob = " ".join([a.entry, a.title, getattr(a, "why", ""), getattr(a, "follow_up", "")])
    if SECRET.search(blob):
        return {"status": "fail", "error": "entry looks like it contains a secret"}
    row = {"date": a.date, "title": a.title or a.entry[:40], "fact": a.entry.strip(),
           "why": getattr(a, "why", ""), "follow_up": getattr(a, "follow_up", "")}
    if dates and a.date < dates[-1]:
        return {"status": "fail", "error": f"date {a.date} is before the last entry {dates[-1]} (append-only)"}
    new = dict(doc)
    new["entries"] = entries + [row]
    out = T.dumps(new) + "\n"
    # Append-only guarantee: the old rows must survive byte-for-byte as decoded values.
    assert T.loads(out)["entries"][: len(entries)] == entries
    if a.write:
        with open(a.file, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out)
    return {"status": "ok", "entry": row, "written": bool(a.write)}


def selftest():
    def ns(**kw):
        base = dict(file=path, entry="", title="", why="", follow_up="", role="01_dev", date="", write=False)
        base.update(kw)
        return argparse.Namespace(**base)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "MEMORY.toon")
        first = run(ns(entry="old entry", title="t0", date="2026-01-01", write=True))
        res = run(ns(entry="new fact", title="t", date="2026-01-02", write=True))
        text = read(path)
        bad = run(ns(entry="token = abcdefghijkl", date="2026-01-03", write=True))
        back = run(ns(entry="late", date="2025-01-01", write=True))
        chk = run(ns())
    okay = first["written"] and res["written"] and "new fact" in text and "entries[2]" in text \
        and bad["status"] == "fail" and back["status"] == "fail" and chk["entries"] == 2
    return {"status": "ok" if okay else "fail", "check": "append-only, secret refusal, order"}


def _emit(res, as_json):
    if as_json:
        print(json.dumps(res, indent=2, ensure_ascii=True))
    else:
        for key, val in res.items():
            print(f"{key}: {val}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--selftest", action="store_true",
                        help="run an offline self-check in a temp dir")
    add_args(parser)
    args = parser.parse_args(argv)
    res = selftest() if args.selftest else run(args)
    _emit(res, args.json or args.selftest)
    return 1 if res.get("status") == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
