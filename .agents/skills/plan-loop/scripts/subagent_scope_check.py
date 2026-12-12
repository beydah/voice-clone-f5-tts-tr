#!/usr/bin/env python3
"""Check that a sub-agent only changed files inside its allowed scope.

Changed files come from repeated --changed values or, with --repo, from
`git status --porcelain`. A file passes when it matches an --allowed glob and no
--forbidden glob. Any violation gives status fail. Read-only.
"""
import argparse
import fnmatch
import json
import os
import subprocess
import sys
import tempfile


def add_args(p):
    p.add_argument("--allowed", action="append", default=[], help="allowed glob (repeatable)")
    p.add_argument("--forbidden", action="append", default=[], help="forbidden glob (repeatable)")
    p.add_argument("--changed", action="append", default=[], help="changed path (repeatable)")
    p.add_argument("--repo", help="read changes from git status in this repo")


def git_changed(repo):
    out = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True,
                         text=True, check=True).stdout
    return [line[3:].split(" -> ")[-1].strip().strip('"') for line in out.splitlines() if line]


def match(path, globs):
    path = path.replace("\\", "/")
    return any(fnmatch.fnmatch(path, g) or path.startswith(g.rstrip("*")) and g.endswith("/**")
               for g in globs)


def check(changed, allowed, forbidden):
    bad = []
    for path in changed:
        if match(path, forbidden) or (allowed and not match(path, allowed)):
            bad.append(path)
    return bad


def run(a):
    changed = list(a.changed)
    if a.repo:
        try:
            changed += git_changed(a.repo)
        except (OSError, subprocess.CalledProcessError) as exc:
            return {"status": "fail", "error": f"git failed: {exc}"}
    bad = check(changed, a.allowed, a.forbidden)
    status = "fail" if bad else ("ok" if changed else "warn")
    return {"status": status, "checked": len(changed), "violations": bad}


def selftest():
    good = check(["src/a/x.py"], ["src/a/*"], ["src/b/*"])
    bad = check(["src/a/x.py", "src/b/y.py", "docs/z.md"], ["src/a/*"], ["src/b/*"])
    with tempfile.TemporaryDirectory() as tmp:
        empty = run(argparse.Namespace(allowed=["*"], forbidden=[], changed=[], repo=None))
    okay = good == [] and bad == ["src/b/y.py", "docs/z.md"] and empty["status"] == "warn"
    return {"status": "ok" if okay else "fail", "check": "scope globs"}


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
