#!/usr/bin/env python3
"""Render the two stand-up tables (Yesterday, Today) from a TOON (or JSON) file.

Input (templates/standup-tables.toon): {"date": "...", "yesterday": [row, ...], "today": [row, ...]} where
a row has when, what, why, how, net_value. Output is Markdown with the columns
When / What / Why / How / Net Value. Warns unless each table has exactly 5 rows.
--write FILE saves TOON unless a .md file is explicitly requested.
"""
import argparse
import sys
from pathlib import Path

import json

COLS = [("when", "When"), ("what", "What"), ("why", "Why"), ("how", "How"),
        ("net_value", "Net Value")]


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
    p.add_argument("--input", help="stand-up file: .toon (templates/standup-tables.toon) or .json")
    p.add_argument("--write", metavar="FILE")


def table(rows):
    head = "| " + " | ".join(h for _, h in COLS) + " |\n|" + "---|" * len(COLS) + "\n"
    body = "".join("| " + " | ".join(str(r.get(k, "")).replace("|", "/") for k, _ in COLS) + " |\n"
                   for r in rows)
    return head + body


def render(data):
    md = f"## Yesterday ({data.get('date', '')})\n\n{table(data.get('yesterday', []))}\n"
    md += f"## Today\n\n{table(data.get('today', []))}"
    return md


def run(a):
    if not a.input:
        return {"status": "fail", "error": "--input is required"}
    try:
        with open(a.input, encoding="utf-8") as fh:
            data = toon_codec().loads(fh.read()) if str(a.input).endswith(".toon") else json.load(fh)
    except (OSError, ValueError) as exc:
        return {"status": "fail", "error": str(exc)}
    counts = {k: len(data.get(k, [])) for k in ("yesterday", "today")}
    md = render(data)
    if a.write:
        with open(a.write, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(md if str(a.write).endswith(".md") else toon_codec().dumps(data))
    ok = all(c == 5 for c in counts.values())
    return {"status": "ok" if ok else "warn", "rows": counts, "markdown": md}


def selftest():
    import os
    import tempfile
    row = {"when": "09:00", "what": "w", "why": "y", "how": "h", "net_value": "n|v"}
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "s.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"date": "2026-01-01", "yesterday": [row] * 5, "today": [row] * 4}, fh)
        res = run(argparse.Namespace(input=path, write=None))
    okay = res["status"] == "warn" and res["rows"] == {"yesterday": 5, "today": 4} \
        and "| When | What | Why | How | Net Value |" in res["markdown"] and "n/v" in res["markdown"]
    return {"status": "ok" if okay else "fail", "check": "render + row-count warning"}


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
