#!/usr/bin/env python3
"""Bootstrap the `.agents/` surface for a repo (welcome, first-time path).

Reports which of roles/, skills/, tools/, tests/, flows/ exist under
<root>/.agents. Dry-run by default; --write creates the missing folders (with a
.gitkeep) and never touches existing content.
"""
import argparse
import json
import os
import sys
import tempfile

FOLDERS = ["roles", "skills", "tools", "tests", "flows"]


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")
    p.add_argument("--write", action="store_true", help="create missing folders")


def run(a):
    base = os.path.join(a.root, ".agents")
    missing = [f for f in FOLDERS if not os.path.isdir(os.path.join(base, f))]
    created = []
    if a.write:
        for name in missing:
            path = os.path.join(base, name)
            os.makedirs(path, exist_ok=True)
            with open(os.path.join(path, ".gitkeep"), "w", encoding="utf-8"):
                pass
            created.append(name)
    status = "ok" if (not missing or a.write) else "warn"
    return {"status": status, "missing": [] if a.write else missing, "created": created}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        dry = run(argparse.Namespace(root=tmp, write=False))
        done = run(argparse.Namespace(root=tmp, write=True))
        again = run(argparse.Namespace(root=tmp, write=False))
    okay = dry["status"] == "warn" and len(done["created"]) == 5 and again["status"] == "ok"
    return {"status": "ok" if okay else "fail", "check": "dry-run, create, idempotent"}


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
