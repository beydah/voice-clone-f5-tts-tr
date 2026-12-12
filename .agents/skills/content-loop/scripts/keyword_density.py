#!/usr/bin/env python3
"""Measure keyword count and density in a text file.

Reports, per keyword: occurrences, density (% of words), presence in the first
100 words, and whether density sits inside --min/--max. Read-only.

Usage:
  python keyword_density.py --file draft.md --keyword "main phrase" --min 0.5 --max 2.0 --json
  python keyword_density.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

WORD = re.compile(r"[^\W_]+(?:['\u2019-][^\W_]+)*", re.UNICODE)


def words(text):
    return [w.lower() for w in WORD.findall(text)]


def count_phrase(tokens, phrase):
    target = words(phrase)
    if not target:
        return 0
    n = len(target)
    return sum(1 for i in range(len(tokens) - n + 1) if tokens[i:i + n] == target)


def analyze(text, keywords, lo, hi):
    tokens = words(text)
    total = len(tokens)
    rows = []
    status = "ok"
    for kw in keywords:
        n = count_phrase(tokens, kw)
        kw_len = max(len(words(kw)), 1)
        density = round(100.0 * n * kw_len / total, 2) if total else 0.0
        in_first = count_phrase(tokens[:100], kw) > 0
        flags = []
        if n == 0:
            flags.append("missing")
        elif density < lo:
            flags.append("below_min")
        elif density > hi:
            flags.append("above_max")
        if not in_first:
            flags.append("not_in_first_100_words")
        if flags:
            status = "warn" if status != "fail" else status
        if n == 0:
            status = "fail"
        rows.append({"keyword": kw, "count": n, "density_pct": density,
                     "in_first_100_words": in_first, "flags": flags})
    return {"status": status, "total_words": total, "min": lo, "max": hi, "keywords": rows}


def selftest():
    text = ("Solar panels cut bills. " * 3) + ("Other words fill the space here. " * 20)
    res = analyze(text, ["solar panels", "absent term"], 0.5, 5.0)
    assert res["keywords"][0]["count"] == 3, res
    assert res["keywords"][0]["in_first_100_words"] is True
    assert res["keywords"][1]["flags"][0] == "missing"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "t.txt"
        f.write_text(text, encoding="utf-8")
        assert analyze(f.read_text(encoding="utf-8"), ["solar panels"], 0.5, 9)["status"] == "ok"
    return {"status": "ok", "selftest": "keyword_density"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file")
    p.add_argument("--keyword", action="append")
    p.add_argument("--min", type=float, default=0.5, help="min density percent")
    p.add_argument("--max", type=float, default=2.0, help="max density percent")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.file or not a.keyword:
        result = {"status": "fail", "error": "--file and at least one --keyword are required"}
    elif not Path(a.file).is_file():
        result = {"status": "fail", "error": f"file not found: {a.file}"}
    else:
        text = Path(a.file).read_text(encoding="utf-8", errors="replace")
        result = analyze(text, a.keyword, a.min, a.max)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
