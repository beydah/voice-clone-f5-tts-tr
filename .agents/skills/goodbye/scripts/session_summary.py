#!/usr/bin/env python3
"""Summarise the work of a session from git: commits, files, uncommitted state.

Reads `git log --since` (default `midnight`) with --shortstat plus
`git status --porcelain` for --repo and prints a short Markdown "Latest work"
block usable for the continuity cache and the hand-off. --write FILE saves the
block. Read-only otherwise.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile


def add_args(p):
    p.add_argument("--repo", default=".")
    p.add_argument("--since", default="midnight", help="git --since value")
    p.add_argument("--write", metavar="FILE", help="save the Markdown block")


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return out.returncode, out.stdout.strip()


def summarize(repo, since):
    code, head = git(repo, "rev-parse", "--short", "HEAD")
    if code != 0:
        return None
    _, log = git(repo, "log", f"--since={since}", "--pretty=%h %s")
    _, dirty = git(repo, "status", "--porcelain")
    commits = [l for l in log.splitlines() if l.strip()]
    lines = ["## Latest work", *(f"- {c}" for c in commits[:5])] if commits else \
        ["## Latest work", "- no commits in this window"]
    open_items = len([l for l in dirty.splitlines() if l.strip()])
    lines += ["## Open / awaiting decision",
              f"- {open_items} uncommitted file(s)" if open_items else "- none"]
    return {"head": head, "commits": len(commits), "uncommitted": open_items,
            "markdown": f"HEAD: {head}\n" + "\n".join(lines) + "\n"}


def run(a):
    res = summarize(a.repo, a.since)
    if res is None:
        return {"status": "fail", "error": "not a git repo or no commits"}
    if a.write:
        with open(a.write, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(res["markdown"])
    res["status"] = "warn" if res["uncommitted"] else "ok"
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        with open(os.path.join(tmp, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write("x")
        subprocess.run(["git", "-C", tmp, "add", "f.txt"], check=True)
        subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t.t",
                        "commit", "-q", "-m", "feat: first"], check=True)
        res = summarize(tmp, "1 day ago")
    okay = res and res["commits"] == 1 and res["uncommitted"] == 0 and "feat: first" in res["markdown"]
    return {"status": "ok" if okay else "fail", "check": "one commit summarised"}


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
