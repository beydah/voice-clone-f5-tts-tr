#!/usr/bin/env python3
"""List yesterday's commits (one-day window) with size, ranked for stand-up.

Runs `git log --after/--before --shortstat` for --repo over a single calendar
day (default: yesterday) and ranks commits by lines changed so the 5 major
items can win over minor ones. Read-only; never runs `git show`.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

STAT = re.compile(r"(\d+) files? changed(?:, (\d+) insertions?\(\+\))?(?:, (\d+) deletions?\(-\))?")


def add_args(p):
    p.add_argument("--repo", default=".")
    p.add_argument("--date", help="YYYY-MM-DD (default: yesterday)")
    p.add_argument("--top", type=int, default=5)


def commits(repo, day):
    nxt = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
    out = subprocess.run(["git", "-C", repo, "log", f"--after={day} 00:00:00",
                          f"--before={nxt} 00:00:00", "--shortstat", "--pretty=@@%h|%ad|%s",
                          "--date=format:%H:%M"], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    items, cur = [], None
    for line in out.stdout.splitlines():
        if line.startswith("@@"):
            sha, when, subject = line[2:].split("|", 2)
            cur = {"sha": sha, "time": when, "subject": subject, "files": 0, "lines": 0}
            items.append(cur)
        elif cur and (m := STAT.search(line)):
            cur["files"] = int(m.group(1))
            cur["lines"] = int(m.group(2) or 0) + int(m.group(3) or 0)
    return items


def run(a):
    day = a.date or (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    items = commits(a.repo, day)
    if items is None:
        return {"status": "fail", "error": "not a git repo"}
    ranked = sorted(items, key=lambda c: -c["lines"])[:a.top]
    return {"status": "ok" if items else "warn", "date": day, "total_commits": len(items),
            "top": ranked}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        env = dict(os.environ, GIT_AUTHOR_DATE="2026-03-10T12:00:00", GIT_COMMITTER_DATE="2026-03-10T12:00:00")
        for name, body in (("a.txt", "1\n2\n3\n"), ("b.txt", "x\n")):
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                fh.write(body)
            subprocess.run(["git", "-C", tmp, "add", name], check=True)
            subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t.t",
                            "commit", "-q", "-m", f"add {name}"], check=True, env=env)
        res = run(argparse.Namespace(repo=tmp, date="2026-03-10", top=5))
    okay = res["total_commits"] == 2 and res["top"][0]["subject"] == "add a.txt"
    return {"status": "ok" if okay else "fail", "check": "one-day window, ranked by size"}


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
