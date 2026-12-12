#!/usr/bin/env python3
"""Find broken relative links and dead path references in Markdown docs.

Scans *.md under --root (skipping .git, node_modules, outputs) for inline
links `[text](target)` whose target is a relative path, and reports those that
do not exist. URLs, anchors-only and mailto links are ignored. Read-only.
"""
import argparse
import json
import os
import re
import sys
import tempfile

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP = {".git", "node_modules", "outputs", "__pycache__"}


def add_args(p):
    p.add_argument("--root", default=".", help="folder to scan")


def check(root):
    broken, scanned = [], 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            if not name.endswith(".md"):
                continue
            scanned += 1
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8", errors="replace") as fh:
                in_code = False
                for no, line in enumerate(fh, 1):
                    if line.lstrip().startswith("```"):
                        in_code = not in_code
                    if in_code:
                        continue
                    for target in LINK.findall(line):
                        if re.match(r"^(https?:|mailto:|#|tel:)", target):
                            continue
                        rel = target.split("#")[0]
                        if rel and not os.path.exists(os.path.join(dirpath, rel)):
                            broken.append({"file": os.path.relpath(path, root).replace("\\", "/"),
                                           "line": no, "target": target})
    return scanned, broken


def run(a):
    scanned, broken = check(a.root)
    return {"status": "warn" if broken else "ok", "scanned": scanned, "broken": broken}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "a.md"), "w", encoding="utf-8") as fh:
            fh.write("[ok](b.md) [web](https://x.io) [bad](missing.md) [anc](#x)\n"
                     "```\n[code](nope.md)\n```\n")
        with open(os.path.join(tmp, "b.md"), "w", encoding="utf-8") as fh:
            fh.write("hi\n")
        scanned, broken = check(tmp)
    okay = scanned == 2 and len(broken) == 1 and broken[0]["target"] == "missing.md"
    return {"status": "ok" if okay else "fail", "check": "one broken link found"}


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
