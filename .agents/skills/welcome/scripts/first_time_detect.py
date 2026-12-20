#!/usr/bin/env python3
"""Decide whether /welcome runs first-time setup or the returning brief.

Mode is `first-time` when `.agents/` or the welcome continuity cache is missing, and
`returning` otherwise. The cache is `.agents/skills/welcome/outputs/context.toon`; the legacy
paths `state/context.toon`, `state/context.md` and `outputs/context.md` are still read. For
returning mode it compares the HEAD recorded in the cache (a line `HEAD: <sha>`) with the
current git HEAD to say whether the cache is fresh. Read-only.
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


CACHE_PATHS = [("outputs", "context.toon"), ("state", "context.toon"),
               ("state", "context.md"), ("outputs", "context.md")]


def find_cache(agents):
    """Return the first existing cache path (new location first), else the new location."""
    base = os.path.join(agents, "skills", "welcome")
    for folder, name in CACHE_PATHS:
        path = os.path.join(base, folder, name)
        if os.path.isfile(path):
            return path
    return os.path.join(base, *CACHE_PATHS[0])


def detect(root):
    agents = os.path.join(root, ".agents")
    ctx = find_cache(agents)
    head = git_head(root)
    if not os.path.isdir(agents) or not os.path.isfile(ctx):
        return {"mode": "first-time", "has_agents": os.path.isdir(agents),
                "git_head": head, "cache": "none"}
    with open(ctx, encoding="utf-8") as fh:
        m = re.search(r'^HEAD:\s*"?([0-9a-f]{7,40})', fh.read(), re.M)
    cached = m.group(1) if m else ""
    fresh = bool(head and cached and head.startswith(cached[:7]))
    return {"mode": "returning", "has_agents": True, "git_head": head,
            "cache_path": os.path.relpath(ctx, root).replace("\\", "/"),
            "cached_head": cached, "cache": "fresh" if fresh else "stale"}


def run(a):
    res = detect(a.root)
    res["status"] = "ok"
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        first = detect(tmp)
        out = os.path.join(tmp, ".agents", "skills", "welcome", "outputs")
        os.makedirs(out)
        with open(os.path.join(out, "context.toon"), "w", encoding="utf-8") as fh:
            fh.write("HEAD: abcdef1\n")
        back = detect(tmp)
    okay = first["mode"] == "first-time" and back["mode"] == "returning" \
        and back["cache"] == "stale" and back["cache_path"].endswith("outputs/context.toon")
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
