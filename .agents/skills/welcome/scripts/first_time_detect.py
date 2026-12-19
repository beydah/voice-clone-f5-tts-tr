#!/usr/bin/env python3
"""Decide whether /welcome runs first-time setup or the returning brief.

Mode is `first-time` when `.agents/` or the welcome state file is missing, and
`returning` otherwise. For returning mode it compares the HEAD recorded in
state/context.toon (a line `HEAD: <sha>`) with the current git HEAD to say whether
the cache is fresh. Read-only.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")


def git_head(root):
    try:
        out = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True,
                             text=True)
        return out.stdout.strip() if out.returncode == 0 else ""
    except OSError:
        return ""


def detect(root):
    agents = os.path.join(root, ".agents")
    ctx = os.path.join(agents, "skills", "welcome", "state", "context.md")
    preferred = os.path.join(os.path.dirname(ctx), "context.toon")
    if os.path.isfile(preferred):
        ctx = preferred
    head = git_head(root)
    if not os.path.isdir(agents) or not os.path.isfile(ctx):
        return {"mode": "first-time", "has_agents": os.path.isdir(agents),
                "git_head": head, "cache": "none"}
    with open(ctx, encoding="utf-8") as fh:
        m = re.search(r'^HEAD:\s*"?([0-9a-f]{7,40})', fh.read(), re.M)
    cached = m.group(1) if m else ""
    fresh = bool(head and cached and head.startswith(cached[:7]))
    return {"mode": "returning", "has_agents": True, "git_head": head,
            "cached_head": cached, "cache": "fresh" if fresh else "stale"}


def run(a):
    res = detect(a.root)
    res["status"] = "ok"
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        first = detect(tmp)
        state = os.path.join(tmp, ".agents", "skills", "welcome", "state")
        os.makedirs(state)
        with open(os.path.join(state, "context.md"), "w", encoding="utf-8") as fh:
            fh.write("HEAD: abcdef1\n")
        back = detect(tmp)
    okay = first["mode"] == "first-time" and back["mode"] == "returning" \
        and back["cache"] == "stale"
    return {"status": "ok" if okay else "fail", "check": "first-time vs returning"}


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
