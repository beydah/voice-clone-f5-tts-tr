#!/usr/bin/env python3
"""Extract TODO / FIXME markers from tracked files as candidate "today" items.

Reads `git ls-files` for --repo, scans text files under 200 KB, and returns up
to --limit markers with file:line and text. Falls back to a folder walk when
the folder is not a git repo. Read-only.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

MARK = re.compile(r"\b(TODO|FIXME|HACK)\b[:\s-]*(.*)")
SKIP = {".git", "node_modules", "__pycache__", "vendor"}


def add_args(p):
    p.add_argument("--repo", default=".")
    p.add_argument("--limit", type=int, default=20)


def files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True)
    if out.returncode == 0:
        return out.stdout.splitlines()
    found = []
    for dp, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP]
        found += [os.path.relpath(os.path.join(dp, n), repo) for n in names]
    return found


def extract(repo, limit):
    hits = []
    for rel in files(repo):
        path = os.path.join(repo, rel)
        try:
            if os.path.getsize(path) > 200_000:
                continue
            with open(path, encoding="utf-8") as fh:
                for no, line in enumerate(fh, 1):
                    m = MARK.search(line)
                    if m:
                        hits.append({"where": f"{rel.replace(chr(92), '/')}:{no}", "kind": m.group(1),
                                     "text": m.group(2).strip()[:120]})
        except (OSError, UnicodeDecodeError):
            continue
        if len(hits) >= limit:
            break
    return hits[:limit]


def run(a):
    hits = extract(a.repo, a.limit)
    return {"status": "warn" if hits else "ok", "count": len(hits), "items": hits}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "m.py"), "w", encoding="utf-8") as fh:
            fh.write("a = 1\n# TODO: cache result\n# fixme lowercase ignored\n# FIXME handle empty\n")
        hits = extract(tmp, 10)
    okay = [h["where"] for h in hits] == ["m.py:2", "m.py:4"] and hits[1]["kind"] == "FIXME"
    return {"status": "ok" if okay else "fail", "check": "markers found with file:line"}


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
