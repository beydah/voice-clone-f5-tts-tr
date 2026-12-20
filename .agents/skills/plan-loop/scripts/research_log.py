#!/usr/bin/env python3
"""Keep the Stage 2 research log (exactly 5 findings) for plan-loop.

Check mode (default): count `### N.` entries in a research-notes file and warn
unless there are exactly 5. Add mode: `--add --query Q --url U --takeaway T
--write` appends the next numbered entry (refuses a 6th).
"""
import argparse
import sys
from pathlib import Path

import json
import os
import re
import tempfile

ENTRY = re.compile(r"^### (\d+)\.", re.M)
LIMIT = 5


# A synced skill set shares the same audited TOON implementation.
def toon_codec():
    here = Path(__file__).resolve().parent
    for folder in (here, here.parents[1] / "welcome" / "scripts", *(p / "tools" for p in here.parents)):
        if (folder / "_toon.py").is_file():
            sys.path.insert(0, str(folder))
            try:
                import _toon
                return _toon
            finally:
                sys.path.pop(0)
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def add_args(p):
    p.add_argument("--file", default="research-notes.toon", help="research notes file")
    p.add_argument("--add", action="store_true", help="append an entry")
    p.add_argument("--query", default="")
    p.add_argument("--url", default="")
    p.add_argument("--takeaway", default="")
    p.add_argument("--write", action="store_true", help="persist the appended entry")


def read(path):
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    return ""


def run(a):
    text = read(a.file)
    structured = str(a.file).endswith(".toon")
    if structured:
        data = toon_codec().loads(text) if text.strip() else {"searches": []}
        rows = data.setdefault("searches", [])
        count = sum(bool(row.get("query") and row.get("finding")) for row in rows)
    else:
        count = len(ENTRY.findall(text))
    if not a.add:
        status = "ok" if count == LIMIT else "warn"
        return {"status": status, "entries": count, "expected": LIMIT, "file": a.file}
    if count >= LIMIT:
        return {"status": "fail", "error": "already 5 entries", "entries": count}
    if not (a.query and a.takeaway):
        return {"status": "fail", "error": "--query and --takeaway are required"}
    block = (f"\n### {count + 1}. {a.query}\n- Source: {a.url or 'n/a'}\n"
             f"- Finding: {a.takeaway}\n- Impact: <how it changes the plan>\n")
    if a.write and structured:
        row = next((r for r in rows if not r.get("query") and not r.get("finding")), None)
        if row is None:
            if len(rows) >= LIMIT:
                return {"status":"fail", "error":"Complete partially filled rows first"}
            row = {}
            rows.append(row)
        row.update(query=a.query, source=a.url, finding=a.takeaway)
        toon_codec().dump(data, a.file)
    elif a.write:
        with open(a.file, "a", encoding="utf-8", newline="\n") as fh:
            if not text:
                fh.write("# Research notes\n")
            fh.write(block)
    return {"status": "ok", "entries": count + 1, "written": bool(a.write)}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "r.toon")
        last = None
        for i in range(5):
            last = run(argparse.Namespace(file=path, add=True, query=f"q{i}", url="u",
                                          takeaway="t", write=True))
        check = run(argparse.Namespace(file=path, add=False))
        sixth = run(argparse.Namespace(file=path, add=True, query="x", url="",
                                       takeaway="t", write=True))
    okay = last["status"] == "ok" and check["status"] == "ok" and sixth["status"] == "fail"
    return {"status": "ok" if okay else "fail", "check": "add x5, count, refuse 6th"}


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
