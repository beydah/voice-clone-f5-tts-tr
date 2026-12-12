#!/usr/bin/env python3
"""List uncommitted files per repo and flag the ones that must not be committed.

For each --repo (default: current dir) runs `git status --porcelain`, groups
files into staged / modified / untracked and flags secret-looking names (.env,
keys, credentials, secrets folders). The suggested staging list excludes flagged
files; commits must stage by name, never `git add -A`. Read-only.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile

RISKY = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12)|credentials[^/]*|secrets?/.*|id_rsa.*)$", re.I)


def add_args(p):
    p.add_argument("--repo", action="append", default=[], help="repo path (repeatable)")


def scan(repo):
    out = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True)
    if out.returncode != 0:
        return {"repo": repo, "error": out.stderr.strip()[:200]}
    staged, modified, untracked = [], [], []
    for line in out.stdout.splitlines():
        code, path = line[:2], line[3:].split(" -> ")[-1].strip().strip('"')
        if code == "??":
            untracked.append(path)
        else:
            if code[0] != " ":
                staged.append(path)
            if code[1] != " ":
                modified.append(path)
    allf = sorted(set(staged + modified + untracked))
    risky = [f for f in allf if RISKY.search(f)]
    return {"repo": repo, "staged": staged, "modified": modified, "untracked": untracked,
            "risky": risky, "stage_by_name": [f for f in allf if f not in risky]}


def run(a):
    repos = [scan(r) for r in (a.repo or ["."])]
    if any("error" in r for r in repos):
        status = "fail"
    elif any(r["risky"] for r in repos) or any(r["stage_by_name"] for r in repos):
        status = "warn"
    else:
        status = "ok"
    return {"status": status, "repos": repos}


def selftest():
    import os
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        for name in ("a.txt", ".env"):
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                fh.write("x")
        res = scan(tmp)
    okay = res["risky"] == [".env"] and res["stage_by_name"] == ["a.txt"]
    return {"status": "ok" if okay else "fail", "check": "untracked + risky split"}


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
