#!/usr/bin/env python3
"""Audit a repo's AI-agent configuration files (first-time setup, step 4).

Looks for AGENTS.md / CLAUDE.md / GEMINI.md, flags oversized instruction files,
a repo-local `.claude/skills/`, and secret-looking assignments in instruction or
settings files. Reports file names and line numbers only, never the values.
Read-only.
"""
import argparse
import json
import os
import re
import sys
import tempfile

DOCS = ["AGENTS.md", "CLAUDE.md", "GEMINI.md"]
SETTINGS = [".claude/settings.json", ".claude/settings.local.json"]
SECRET = re.compile(r"(?i)(api[_-]?key|token|password|secret)\"?\s*[:=]\s*\"?[A-Za-z0-9_\-]{12,}")
MAX_LINES = 300


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")


def audit(root):
    present, issues = [], []
    for rel in DOCS + SETTINGS:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        present.append(rel)
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        if rel in DOCS and len(lines) > MAX_LINES:
            issues.append({"file": rel, "level": "warn", "issue": f"{len(lines)} lines (> {MAX_LINES})"})
        for no, line in enumerate(lines, 1):
            if SECRET.search(line):
                issues.append({"file": rel, "level": "fail", "issue": f"secret-looking value at line {no}"})
    if os.path.isdir(os.path.join(root, ".claude", "skills")):
        issues.append({"file": ".claude/skills", "level": "warn",
                       "issue": "repo-local skills dir; prefer .agents/skills"})
    if not any(d in present for d in DOCS):
        issues.append({"file": "-", "level": "warn", "issue": "no AGENTS.md / CLAUDE.md / GEMINI.md"})
    return present, issues


def run(a):
    present, issues = audit(a.root)
    levels = {i["level"] for i in issues}
    status = "fail" if "fail" in levels else ("warn" if issues else "ok")
    return {"status": status, "present": present, "issues": issues}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        clean = audit(tmp)
        with open(os.path.join(tmp, "AGENTS.md"), "w", encoding="utf-8") as fh:
            fh.write("# Rules\nsafe line\napi_key = abcdefghijklmnop1234\n")
        present, issues = audit(tmp)
    okay = clean[1] and present == ["AGENTS.md"] and \
        any(i["level"] == "fail" for i in issues) and "abcdefgh" not in json.dumps(issues)
    return {"status": "ok" if okay else "fail", "check": "missing docs, secret flagged without value"}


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
