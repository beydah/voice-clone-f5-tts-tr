#!/usr/bin/env python3
"""Scaffold a plan-loop implementation-plan file from the template.

Reads ../templates/implementation-plan.toon (built-in skeleton if missing), fills
title, role and date, and targets
`<out-dir>/plan-implementation-YYYY-MM-DD-<slug>.toon`. Dry-run by default; pass
--write to create the file. Never overwrites an existing plan.
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

FALLBACK = 'title: "{{TITLE}}"\nrole: "{{ROLE}}"\ndate: "{{DATE}}"\n'


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:48] or "task"


def load_template():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "templates", "implementation-plan.toon")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    return FALLBACK


def add_args(p):
    p.add_argument("--title", default="Untitled task", help="plan title")
    p.add_argument("--role", default="<role> - <reason>", help="active role line")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    p.add_argument("--out-dir", default="outputs", help="target folder")
    p.add_argument("--write", action="store_true", help="create the file")


def run(a):
    values = {"TITLE": a.title, "ROLE": a.role, "DATE": a.date}
    text = re.sub(r'"\{\{(TITLE|ROLE|DATE)\}\}"',
                  lambda m: json.dumps(values[m[1]], ensure_ascii=False), load_template())
    path = os.path.join(a.out_dir, f"plan-implementation-{a.date}-{slugify(a.title)}.toon")
    res = {"status": "ok", "path": path, "written": False, "bytes": len(text)}
    if os.path.exists(path):
        res.update(status="warn", note="file exists; not overwritten")
    elif a.write:
        os.makedirs(a.out_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        res["written"] = True
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        ns = argparse.Namespace(title="Add Retry!", role="r - x", date="2026-01-02",
                                out_dir=tmp, write=True)
        first = run(ns)
        second = run(ns)
        okay = (first["written"] and os.path.isfile(first["path"])
                and second["status"] == "warn" and "add-retry" in first["path"])
    return {"status": "ok" if okay else "fail", "check": "scaffold + no-overwrite"}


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
