#!/usr/bin/env python3
"""Find spelling candidates in page texts saved by http_probe.py (read-only, stdlib).

Rules (language-neutral unless a word list is given):
  mojibake     double-encoded UTF-8 (e.g. "Ã¼", "â€™") or replacement characters
  repeat       the same word twice in a row ("the the")
  placeholder  lorem ipsum, TODO, {{ }}, [[ ]], "your text here"
  unknown      word not in any --dict word list (plain text, one word per line, e.g. hunspell .dic
               stripped of affixes); site-wide frequent words and ACRONYMS are allow-listed
Candidates are NOT verdicts: a reviewer (sub-agent) decides error | proper-noun | correct.

Input: --probe <run>/probe.jsonl (rows with site, url, text_file). Output: --out spell.json.
Usage:
  python spell_check.py --probe outputs/YYMMDD/probe.jsonl --out outputs/YYMMDD/spell.json [--dict en.txt] --json
  python spell_check.py --selftest --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TOKEN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
MOJIBAKE = re.compile("Ã[\u0080-¿]|Ä[\u0080-¿]|Å[\u0080-¿]|â€[\u0080-¿™œ“”¦˜]|�")
PLACEHOLDER = re.compile(r"lorem\s+ipsum|dolor\s+sit\s+amet|\bTODO\b|\bXXX+\b|\{\{|\[\[|your\s+text\s+here|sample\s+text", re.I)
URLISH = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
REPEAT_OK = {"that", "had", "very"}


def context(text: str, start: int, length: int, width: int = 60) -> str:
    return text[max(0, start - width):start + length + width].replace("\n", " ")


def check_text(text: str, words: set[str] | None, allow: set[str]) -> list[dict]:
    out = []
    for m in MOJIBAKE.finditer(text):
        out.append({"rule": "mojibake", "word": m.group(0), "context": context(text, m.start(), 2)})
    for m in PLACEHOLDER.finditer(text):
        out.append({"rule": "placeholder", "word": m.group(0), "context": context(text, m.start(), len(m.group(0)))})
    clean = URLISH.sub(" ", text)
    toks = list(TOKEN.finditer(clean))
    for a, b in zip(toks, toks[1:]):
        w = a.group(0).lower()
        if w == b.group(0).lower() and len(w) > 1 and w not in REPEAT_OK and clean[a.end():b.start()].strip() == "":
            out.append({"rule": "repeat", "word": f"{a.group(0)} {b.group(0)}", "context": context(clean, a.start(), b.end() - a.start())})
    if words:
        for m in toks:
            t = m.group(0)
            lw = t.lower()
            if len(t) < 3 or t.isupper() or lw in words or lw in allow:
                continue
            out.append({"rule": "unknown", "word": t, "context": context(clean, m.start(), len(t))})
    return out


def site_allowlist(texts: list[str], min_pages: int = 3) -> set[str]:
    pages = Counter()
    for t in texts:
        pages.update({w.lower() for w in TOKEN.findall(t)})
    return {w for w, n in pages.items() if n >= min_pages}


def run(probe: Path, out: Path, dicts: list[Path], max_per_site: int = 60) -> dict:
    words = set()
    for d in dicts:
        words |= {ln.split("/")[0].strip().lower() for ln in d.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()}
    rows = [json.loads(x) for x in probe.read_text(encoding="utf-8").splitlines() if x.strip()]
    base = probe.parent
    by_site = defaultdict(list)
    for r in rows:
        tf = base / r.get("text_file", "")
        if r.get("text_file") and tf.is_file():
            by_site[r["site"]].append((r["url"], tf.read_text(encoding="utf-8")))
    result, total = {}, 0
    for site, pages in by_site.items():
        allow = site_allowlist([t for _, t in pages])
        cands, seen = [], set()
        for url, text in pages:
            for c in check_text(text, words or None, allow):
                key = (c["rule"], c["word"].lower())
                if key in seen:
                    continue
                seen.add(key)
                cands.append({"url": url, **c})
        order = {"mojibake": 0, "placeholder": 1, "repeat": 2, "unknown": 3}
        cands.sort(key=lambda c: order[c["rule"]])
        result[site] = cands[:max_per_site]
        total += len(result[site])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"sites": result}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "ok", "sites": len(result), "candidates": total, "dictionary_words": len(words), "output": str(out)}


def selftest() -> dict:
    t = "Welcome to the the site. Lorem ipsum here. Donâ€™t miss it. Recieve news. NASA rocks."
    c = check_text(t, {"welcome", "to", "the", "site", "lorem", "ipsum", "here", "don't", "miss", "it", "news", "rocks", "don"}, set())
    rules = {x["rule"] for x in c}
    words = {x["word"] for x in c if x["rule"] == "unknown"}
    ok = {"mojibake", "placeholder", "repeat", "unknown"} <= rules and "Recieve" in words and "NASA" not in words
    return {"status": "ok" if ok else "fail", "rules": sorted(rules)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--probe", type=Path, help="probe.jsonl from http_probe.py")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--dict", type=Path, action="append", default=[], help="word list file (repeatable)")
    ap.add_argument("--max-per-site", type=int, default=60)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not (a.probe and a.out):
        res = {"status": "error", "error": "--probe and --out are required"}
    else:
        try:
            res = run(a.probe, a.out, a.dict, a.max_per_site)
        except (OSError, ValueError) as e:
            res = {"status": "error", "error": str(e)}
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
