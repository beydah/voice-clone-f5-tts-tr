#!/usr/bin/env python3
"""Draft up to 5 evidence-backed tasks for tomorrow, or (--summary) the session's "Latest work" block.

Tasks (default): open/doing rows of TASKS.toon files, then TODO/FIXME markers in
files changed or untracked in git. Each task carries its evidence (file:line).
Fewer than 5 is fine; nothing is invented. Output is a suggestion only.
Summary (--summary [--since midnight]): git log --since plus git status, printed
as a short Markdown block (`HEAD: <sha>`, Latest work, Open / awaiting decision)
for the continuity cache and the hand-off.
--write FILE saves the Markdown of either mode. Read-only otherwise.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

MARK = re.compile(r"\b(TODO|FIXME)\b[:\s]*(.*)")


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def add_args(p):
    p.add_argument("--root", "--repo", dest="root", default=".")
    p.add_argument("--write", metavar="FILE")
    p.add_argument("--summary", action="store_true", help="print the session 'Latest work' block instead of tasks")
    p.add_argument("--since", default="midnight", help="git --since value for --summary/--cache")
    p.add_argument("--cache", action="store_true",
                   help="overwrite the welcome continuity cache " + CACHE + " (only if the welcome skill exists)")


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return out.returncode, out.stdout.strip()


CACHE = ".agents/skills/welcome/outputs/context.toon"


def write_cache(repo, since):
    """Overwrite the welcome continuity cache; returns its path or None when welcome is absent."""
    import datetime
    if not os.path.isdir(os.path.join(repo, ".agents", "skills", "welcome")):
        return None
    _, head = git(repo, "rev-parse", "HEAD")
    _, log = git(repo, "log", f"--since={since}", "--pretty=%h %s")
    _, dirty = git(repo, "status", "--porcelain")
    data = {"HEAD": head, "Date": datetime.date.today().isoformat(), "Mode": "returning", "Role": "",
            "summary": [], "latest": [l for l in log.splitlines() if l.strip()][:5],
            "open": [l[3:].strip() for l in dirty.splitlines() if l.strip()][:5]}
    path = os.path.join(repo, *CACHE.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_toon().dumps(data))
    return path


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


def collect(root):
    tasks = []
    for tf in sorted(glob.glob(os.path.join(root, "**", "TASKS.toon"), recursive=True)):
        if ".git" in tf or "node_modules" in tf:
            continue
        with open(tf, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        try:
            rows = _toon().loads(text).get("tasks", []) if text.strip() else []
        except ValueError:
            continue
        rel = os.path.relpath(tf, root).replace(chr(92), '/')
        for r in rows:
            if isinstance(r, dict) and r.get("status") in ("doing", "open"):
                tasks.append({"what": str(r.get("title", "")), "evidence": f"{rel}#{r.get('id', '')}"})
    out = subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True)
    for line in out.stdout.splitlines() if out.returncode == 0 else []:
        rel = line[3:].strip().strip('"')
        path = os.path.join(root, rel)
        if not os.path.isfile(path) or rel.endswith("TASKS.toon"):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                for no, text in enumerate(fh, 1):
                    m = MARK.search(text)
                    if m:
                        tasks.append({"what": (m.group(2) or "resolve marker").strip()[:100],
                                      "evidence": f"{rel}:{no}"})
        except (OSError, UnicodeDecodeError):
            continue
    return tasks[:5]


def run(a):
    if getattr(a, "cache", False):
        path = write_cache(a.root, a.since)
        if path is None:
            return {"status": "warn", "error": "no .agents/skills/welcome here; cache skipped"}
        return {"status": "ok", "cache": os.path.relpath(path, a.root).replace(chr(92), "/")}
    if getattr(a, "summary", False):
        res = summarize(a.root, a.since)
        if res is None:
            return {"status": "fail", "error": "not a git repo or no commits"}
        if a.write:
            with open(a.write, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(res["markdown"] if str(a.write).endswith(".md") else _toon().dumps({"HEAD": res["head"], "commits": res["commits"], "uncommitted": res["uncommitted"]}))
        res["status"] = "warn" if res["uncommitted"] else "ok"
        return res
    tasks = collect(a.root)
    md = "# Tasks for tomorrow\n\n" + "\n".join(
        f"{i}. {t['what']} (evidence: `{t['evidence']}`)" for i, t in enumerate(tasks, 1)) + "\n"
    if a.write:
        with open(a.write, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(md if str(a.write).endswith(".md") else _toon().dumps({"tasks": tasks}))
    return {"status": "ok" if tasks else "warn", "count": len(tasks), "tasks": tasks}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        with open(os.path.join(tmp, "TASKS.toon"), "w", encoding="utf-8") as fh:
            fh.write("tasks[2]{id,status,title,done_at}:\n  T01,done,done,2026-01-01\n  T02,open,ship docs,\"\"\n")
        with open(os.path.join(tmp, "code.py"), "w", encoding="utf-8") as fh:
            fh.write("x = 1\n# TODO: handle errors\n")
        tasks = collect(tmp)
        subprocess.run(["git", "-C", tmp, "add", "code.py"], check=True)
        subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t.t",
                        "commit", "-q", "-m", "feat: first"], check=True)
        summ = summarize(tmp, "1 day ago")
        os.makedirs(os.path.join(tmp, ".agents", "skills", "welcome"))
        cache = write_cache(tmp, "1 day ago")
        cached = _toon().loads(open(cache, encoding="utf-8").read())
    okay = len(tasks) == 2 and tasks[0]["what"] == "ship docs" and tasks[1]["evidence"] == "code.py:2" \
        and summ and summ["commits"] == 1 and "feat: first" in summ["markdown"] \
        and len(cached["HEAD"]) == 40 and cached["latest"][0].endswith("feat: first")
    return {"status": "ok" if okay else "fail", "check": "TASKS item + TODO marker + session summary"}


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
