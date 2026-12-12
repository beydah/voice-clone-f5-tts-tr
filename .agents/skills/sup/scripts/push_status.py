#!/usr/bin/env python3
"""Report whether each repo has a remote and unpushed commits (no network).

For each --repo uses local refs only: current branch, upstream (if any), and
ahead/behind counts from `git rev-list --left-right --count`. Tells the stand-up
whether the one-line "push?" question is needed. Never fetches or pushes.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile


def add_args(p):
    p.add_argument("--repo", action="append", default=[], help="repo path (repeatable)")


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return out.returncode, out.stdout.strip()


def status_of(repo):
    code, branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if code != 0:
        return {"repo": repo, "error": "not a git repo or no commits"}
    _, remotes = git(repo, "remote")
    res = {"repo": repo, "branch": branch, "has_remote": bool(remotes), "upstream": None,
           "ahead": 0, "behind": 0, "ask_push": False}
    code, up = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if code == 0:
        res["upstream"] = up
        _, counts = git(repo, "rev-list", "--left-right", "--count", f"HEAD...{up}")
        res["ahead"], res["behind"] = (int(x) for x in counts.split())
        res["ask_push"] = res["ahead"] > 0
    else:
        res["ask_push"] = res["has_remote"]
        res["note"] = "no upstream: tell the user before pushing with -u"
    return res


def run(a):
    repos = [status_of(r) for r in (a.repo or ["."])]
    if any("error" in r for r in repos):
        return {"status": "fail", "repos": repos}
    return {"status": "warn" if any(r["ask_push"] for r in repos) else "ok", "repos": repos}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        with open(os.path.join(tmp, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write("x")
        subprocess.run(["git", "-C", tmp, "add", "f.txt"], check=True)
        subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t.t",
                        "commit", "-q", "-m", "m"], check=True)
        local = status_of(tmp)
        subprocess.run(["git", "-C", tmp, "remote", "add", "origin", "https://example.invalid/r.git"], check=True)
        remote = status_of(tmp)
    okay = local["has_remote"] is False and local["ask_push"] is False \
        and remote["has_remote"] and remote["ask_push"]
    return {"status": "ok" if okay else "fail", "check": "no remote vs remote without upstream"}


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
