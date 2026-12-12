#!/usr/bin/env python3
"""Scan content for leaks that must never reach publication.

Detects unreplaced placeholders, TODO/FIXME markers, lorem ipsum, prompt or
assistant phrasing, tool names, local hosts and paths, and credential-looking
strings. Any hit gives status fail. Read-only.

Usage:
  python leak_check.py --file draft.md [--file other.md] --json
  python leak_check.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

RULES = [
    ("placeholder", r"\{\{[^}]*\}\}|\[\[[^\]]*\]\]|\bXXX+\b|\bTBD\b|\bTK\b"),
    ("todo_marker", r"\b(TODO|FIXME|HACK)\b"),
    ("lorem_ipsum", r"lorem ipsum|dolor sit amet"),
    ("prompt_leak", r"\bas an ai\b|\blanguage model\b|\bsystem prompt\b|\bhere is the (revised|rewritten)\b|\bI cannot\b"),
    ("editor_note", r"\b(editor'?s? note|internal note|do not publish|draft only)\b"),
    ("local_host", r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0)|\bstaging\.|\.local\b"),
    ("local_path", r"\b[A-Za-z]:\\[^\s]+|(?<!\w)/(home|Users|var|etc)/[^\s]+"),
    ("secret_like", r"\b(sk|pk|ghp|xox[bp])[-_][A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|(api[_-]?key|token|password)\s*[:=]\s*\S{6,}"),
]
COMPILED = [(name, re.compile(rx, re.I)) for name, rx in RULES]


def scan_text(text):
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, rx in COMPILED:
            m = rx.search(line)
            if m:
                hits.append({"line": lineno, "rule": name, "match": m.group(0)[:60]})
    return hits


def run(files):
    report, total = [], 0
    for f in files:
        p = Path(f)
        if not p.is_file():
            report.append({"file": f, "error": "not found", "hits": []})
            total += 1
            continue
        hits = scan_text(p.read_text(encoding="utf-8", errors="replace"))
        total += len(hits)
        report.append({"file": f, "hits": hits})
    return {"status": "fail" if total else "ok", "total_hits": total, "files": report}


def selftest():
    dirty = "Intro text.\nTODO fix this\nVisit http://localhost:3000/x\nname: {{title}}\nAs an AI model I cannot."
    hits = scan_text(dirty)
    rules = {h["rule"] for h in hits}
    assert {"todo_marker", "local_host", "placeholder", "prompt_leak"} <= rules, rules
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / "clean.md"
        clean.write_text("A clean paragraph about gardens.\n", encoding="utf-8")
        assert run([str(clean)])["status"] == "ok"
    return {"status": "ok", "selftest": "leak_check"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file", action="append")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.file:
        result = {"status": "fail", "error": "at least one --file is required"}
    else:
        result = run(a.file)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
