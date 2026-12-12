#!/usr/bin/env python3
"""Collect the repo traces for the returning "where were we" brief.

Gathers: uncommitted file count (git status --porcelain), open/doing task rows in
`.agents/roles/*/TASKS.toon`, and plan files in `.agents/skills/*/outputs/plan-*`
that no role TASKS.toon or MEMORY.toon mentions ("not linked yet"). Read-only; a
missing folder is not an error.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile


def _toon():
    """Import the stdlib TOON codec: the vendored scripts/_toon.py (a copy of the kit's
    tools/_toon.py, kept identical by tests) or, failing that, the nearest parent kit's."""
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    for i in range(6):
        cand = os.path.join(here, "_toon.py") if i == 0 else os.path.join(here, "tools", "_toon.py")
        if i == 0 and not os.path.isfile(cand):
            cand = os.path.join(here, "tools", "_toon.py")
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        here = os.path.dirname(here)
    raise SystemExit("tools/_toon.py not found above this script")


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def dirty_count(root):
    try:
        out = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                             capture_output=True, text=True)
        return len([l for l in out.stdout.splitlines() if l.strip()]) if out.returncode == 0 else None
    except OSError:
        return None


def scan(root):
    agents = os.path.join(root, ".agents")
    open_tasks, corpus = [], ""
    for tasks in sorted(glob.glob(os.path.join(agents, "roles", "*", "TASKS.toon"))):
        role = os.path.basename(os.path.dirname(tasks))
        text = read(tasks)
        corpus += text
        try:
            rows = _toon().loads(text).get("tasks", []) if text.strip() else []
        except ValueError:
            rows = []
        open_tasks += [{"role": role, "task": r.get("title", "")} for r in rows
                       if isinstance(r, dict) and r.get("status") in ("open", "doing")]
    for mem in glob.glob(os.path.join(agents, "roles", "*", "MEMORY.toon")):
        corpus += read(mem)
    plans = glob.glob(os.path.join(agents, "skills", "*", "outputs", "plan-*"))
    unlinked = [os.path.relpath(p, root).replace("\\", "/") for p in sorted(plans)
                if os.path.basename(p) not in corpus]
    return {"dirty_files": dirty_count(root), "open_tasks": open_tasks,
            "unlinked_plans": unlinked}


def run(a):
    res = scan(a.root)
    res["status"] = "warn" if (res["unlinked_plans"] or res["open_tasks"]) else "ok"
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        role = os.path.join(tmp, ".agents", "roles", "01_dev")
        os.makedirs(role)
        with open(os.path.join(role, "TASKS.toon"), "w", encoding="utf-8") as fh:
            fh.write("tasks[2]{id,status,title,done_at}:\n  T01,done,done,2026-01-01\n  T02,open,open one,\"\"\n")
        out = os.path.join(tmp, ".agents", "skills", "plan-loop", "outputs")
        os.makedirs(out)
        with open(os.path.join(out, "plan-x.md"), "w", encoding="utf-8") as fh:
            fh.write("plan")
        res = scan(tmp)
    okay = len(res["open_tasks"]) == 1 and res["unlinked_plans"] and \
        res["unlinked_plans"][0].endswith("plan-x.md")
    return {"status": "ok" if okay else "fail", "check": "open tasks + unlinked plan"}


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
