#!/usr/bin/env python3
"""Lint a plan-loop implementation-plan file against the plan contract.

Checks: required sections present, at most 5 delegation rows, 5 decision rows,
no unresolved `{{...}}` placeholders, no secret-looking assignments. Missing
sections or secrets fail; leftovers and counts warn. Read-only.
"""
import argparse
import sys
from pathlib import Path

import json
import re

REQUIRED = ["Role", "Research Summary", "Prepared Tooling", "User Decisions",
            "Proposed Changes", "Delegation", "Verification Plan", "Rollback"]
SECRET = re.compile(r"(?i)\b(api[_-]?key|token|password|secret)\s*[:=]\s*\S{6,}")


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
    p.add_argument("--file", help="plan file to lint")


def section(text, name):
    m = re.search(rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def rows(body):
    lines = [l for l in (body or "").splitlines() if l.strip().startswith("|")]
    return [l for l in lines[2:] if re.search(r"[A-Za-z0-9]", l.replace("|", "").strip()[:1] or "")]


def lint(text):
    fails, warns = [], []
    if re.search(r"^(title|role):", text, re.M):
        try:
            plan = toon_codec().loads(text)
        except ValueError:
            return ["invalid TOON"], []
        for name in REQUIRED:
            if name.lower().replace(" ", "_") not in plan:
                fails.append(f"missing section: {name}")
        for key in ("delegation", "user_decisions"):
            if not isinstance(plan.get(key, []), list):
                fails.append(f"{key} must be a list")
        if not fails:
            if len(plan["delegation"]) > 5:
                warns.append("more than 5 delegation rows")
            if len(plan["user_decisions"]) not in (0, 5):
                warns.append("User Decisions should have 5 rows")
        if SECRET.search(text):
            fails.append("secret-looking assignment found")
        if "{{" in text:
            warns.append("unresolved placeholders")
        return fails, warns
    for name in REQUIRED:
        if section(text, name) is None:
            fails.append(f"missing section: {name}")
    if SECRET.search(text):
        fails.append("secret-looking assignment found")
    if "{{" in text:
        warns.append("unresolved {{placeholder}}")
    if len(rows(section(text, "Delegation"))) > 5:
        warns.append("more than 5 delegation rows")
    if len(rows(section(text, "User Decisions"))) not in (0, 5):
        warns.append("User Decisions should have 5 rows")
    return fails, warns


def run(a):
    if not a.file:
        return {"status": "fail", "error": "--file is required"}
    try:
        with open(a.file, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        return {"status": "fail", "error": str(exc)}
    fails, warns = lint(text)
    status = "fail" if fails else ("warn" if warns else "ok")
    return {"status": status, "failures": fails, "warnings": warns}


def selftest():
    good = "".join(f"## {n}\nx\n" for n in REQUIRED)
    f1, w1 = lint(good)
    f2, _ = lint("## Role\nx\n")
    f3, _ = lint(good + "\ntoken = abcdef123456\n")
    okay = not f1 and not w1 and f2 and f3
    return {"status": "ok" if okay else "fail", "check": "good, missing sections, secret"}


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
