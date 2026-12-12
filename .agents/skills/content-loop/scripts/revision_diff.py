#!/usr/bin/env python3
"""Compare two versions of a content file for no-regression review.

Reports word-count delta, similarity ratio, headings added/removed, links
added/removed and a short unified diff. Status warn when similarity is very
low (a rewrite rather than a revision) or links/headings were dropped.
Read-only.

Usage:
  python revision_diff.py --old v1.md --new v2.md [--min-similarity 0.4] --json
  python revision_diff.py --selftest --json
"""
import argparse
import difflib
import json
import re
import sys
import tempfile
from pathlib import Path

MD_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*\S)[ \t]*$", re.M)
HTML_HEADING = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1>", re.I | re.S)
LINK = re.compile(r"\]\(([^)\s]+)\)|href=[\"']([^\"']+)[\"']")


def headings(text):
    out = [f"h{len(m.group(1))}: {m.group(2).strip()}" for m in MD_HEADING.finditer(text)]
    out += [f"h{m.group(1)}: {m.group(2).strip()}" for m in HTML_HEADING.finditer(text)]
    return out


def links(text):
    return sorted({a or b for a, b in LINK.findall(text)})


def compare(old, new, min_sim):
    ow, nw = len(old.split()), len(new.split())
    ratio = difflib.SequenceMatcher(None, old, new, autojunk=False).ratio()
    oh, nh = headings(old), headings(new)
    ol, nl = links(old), links(new)
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), "old", "new", n=0, lineterm=""))
    flags = []
    if ratio < min_sim:
        flags.append("low_similarity")
    removed_h = [h for h in oh if h not in nh]
    removed_l = [x for x in ol if x not in nl]
    if removed_h:
        flags.append("headings_removed")
    if removed_l:
        flags.append("links_removed")
    return {
        "status": "warn" if flags else "ok",
        "words_old": ow, "words_new": nw, "word_delta": nw - ow,
        "similarity": round(ratio, 3),
        "headings_added": [h for h in nh if h not in oh],
        "headings_removed": removed_h,
        "links_added": [x for x in nl if x not in ol],
        "links_removed": removed_l,
        "flags": flags,
        "diff_preview": diff[:40],
    }


def selftest():
    old = "# Title\n\nIntro with [link](/a).\n\n## Part\n\nBody text.\n"
    new = "# Title\n\nIntro with [link](/a) and more.\n\n## Part\n\nBody text improved.\n\n## FAQ\n\nQ?\n"
    res = compare(old, new, 0.4)
    assert res["status"] == "ok" and "h2: FAQ" in res["headings_added"], res
    bad = compare(old, "# Title\n\nCompletely different.\n", 0.4)
    assert "headings_removed" in bad["flags"] and "links_removed" in bad["flags"]
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.md", Path(tmp) / "b.md"
        a.write_text(old, encoding="utf-8")
        b.write_text(new, encoding="utf-8")
        assert compare(a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8"), 0.4)["word_delta"] > 0
    return {"status": "ok", "selftest": "revision_diff"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--old")
    p.add_argument("--new")
    p.add_argument("--min-similarity", type=float, default=0.4)
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not (a.old and a.new and Path(a.old).is_file() and Path(a.new).is_file()):
        result = {"status": "fail", "error": "--old and --new must be existing files"}
    else:
        result = compare(Path(a.old).read_text(encoding="utf-8", errors="replace"),
                         Path(a.new).read_text(encoding="utf-8", errors="replace"),
                         a.min_similarity)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
