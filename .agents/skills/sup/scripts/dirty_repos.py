#!/usr/bin/env python3
"""Find git repos with uncommitted work under a workspace root.

Checks --root itself and every child folder down to --depth that is a git repo
(has a `.git` entry), and reports each one's uncommitted file count and branch.
Read-only.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile


def add_args(p):
    p.add_argument("--root", default=".")
    p.add_argument("--depth", type=int, default=2, help="folder depth to search (default 2)")


def find_repos(root, depth):
    found = []

    def walk(path, level):
        if os.path.exists(os.path.join(path, ".git")):
            found.append(path)
            return
        if level >= depth:
            return
        try:
            names = sorted(os.listdir(path))
        except OSError:
            return
        for n in names:
            sub = os.path.join(path, n)
            if os.path.isdir(sub) and n not in ("node_modules", ".git"):
                walk(sub, level + 1)

    walk(root, 0)
    return found


def state(repo):
    st = subprocess.run(["git", "-C", repo, "status", "--porcelain", "-b"], capture_output=True, text=True)
    lines = st.stdout.splitlines()
    branch = lines[0][3:].split("...")[0] if lines else "?"
    return {"repo": repo, "branch": branch, "uncommitted": max(len(lines) - 1, 0)}


def run(a):
    repos = [state(r) for r in find_repos(a.root, a.depth)]
    dirty = [r for r in repos if r["uncommitted"]]
    return {"status": "warn" if dirty else "ok", "repos": len(repos), "dirty": dirty}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        a_repo, b_repo = os.path.join(tmp, "a"), os.path.join(tmp, "b")
        for r in (a_repo, b_repo):
            os.makedirs(r)
            subprocess.run(["git", "init", "-q", r], check=True)
        with open(os.path.join(a_repo, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write("x")
        res = run(argparse.Namespace(root=tmp, depth=2))
    okay = res["repos"] == 2 and len(res["dirty"]) == 1 and res["dirty"][0]["uncommitted"] == 1
    return {"status": "ok" if okay else "fail", "check": "2 repos, 1 dirty"}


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
