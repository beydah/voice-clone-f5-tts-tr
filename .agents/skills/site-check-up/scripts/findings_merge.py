#!/usr/bin/env python3
"""Merge probe, browser, spell and reviewer files of one run into findings.json (read-only except --out).

Inputs in --dir (all optional except at least one of probe/browser):
  probe.jsonl      http_probe.py rows          browser.jsonl   browser_audit.py rows
  spell.json       spell_check.py candidates   review-*.json   sub-agent verdicts (templates/review.schema.json)
Same issue type on several pages of a site becomes ONE finding listing the pages; spell candidates
count only when a reviewer marked them "error". Every finding gets an action item, an owner role
(developer / designer / content) and evidence (screenshot paths, detail lines).

Output: findings.json = {generated, sites:{name:{metrics, findings[], actions[]}}, totals}.
Usage:
  python findings_merge.py --dir outputs/YYMMDD [--out outputs/YYMMDD/findings.json] --json
  python findings_merge.py --selftest --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
# type -> (category, title, action, owner)
TYPES = {
    "unreachable": ("page", "Page does not load", "Fix the server error or redirect (301) the URL", "developer"),
    "http": ("page", "Page returns an error code", "Fix the page or redirect it (301) to the right URL", "developer"),
    "soft404": ("page", "Page says 'not found' with a 200 code", "Return a real 404/410 or restore the content", "developer"),
    "empty": ("page", "Page is empty or nearly empty", "Fill the page or remove it and redirect", "content"),
    "unstyled": ("page", "Page renders without CSS", "Restore the stylesheet (check path, cache/minify plugin, server response)", "developer"),
    "asset-404": ("page", "A CSS/JS/font file is missing", "Restore the missing file or fix the reference", "developer"),
    "overflow-desktop": ("design", "Horizontal scroll on desktop", "Constrain the offending element to 100% width", "designer"),
    "overflow-mobile": ("design", "Horizontal scroll on mobile", "Constrain the offending element to 100% width on small screens", "designer"),
    "broken-image": ("design", "Broken image", "Replace the image or fix its URL", "developer"),
    "visual": ("design", "Visual design problem", "Fix the reviewed design issue", "designer"),
    "js-error": ("function", "Uncaught JavaScript error", "Fix the script error", "developer"),
    "console": ("console", "Console errors", "Fix the first-party console errors", "developer"),
    "slow": ("performance", "Slow page", "Reduce page weight: compress images, defer non-critical scripts", "developer"),
    "perf-lcp": ("performance", "Main content appears late (LCP)", "Preload/compress the LCP image or heading", "developer"),
    "perf-cls": ("performance", "Layout shifts while loading (CLS)", "Reserve space for images, embeds and fonts", "developer"),
    "perf-ttfb": ("performance", "Slow server response (TTFB)", "Enable page caching / check hosting load", "developer"),
    "perf-weight": ("performance", "Heavy page", "Cut transferred bytes (images, video, third-party scripts)", "developer"),
    "spelling": ("spelling", "Spelling error", "Correct the text", "content"),
}


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def pct(vals, p):
    vals = sorted(v for v in vals if v is not None)
    return None if not vals else vals[min(len(vals) - 1, int(round(p / 100 * (len(vals) - 1))))]


def merge(d: Path) -> dict:
    rows = read_jsonl(d / "probe.jsonl") + read_jsonl(d / "browser.jsonl")
    spell = (read_json(d / "spell.json", {}) or {}).get("sites", {})
    reviews = [read_json(p, {}) for p in sorted(d.glob("review-*.json"))]
    groups: dict = defaultdict(lambda: defaultdict(lambda: {"pages": [], "detail": [], "evidence": [], "sev": "low", "msgs": []}))
    metrics = defaultdict(lambda: {"pages": set(), "lcp": [], "ttfb": [], "weight": []})
    shots_by_url = {}
    for r in rows:
        site, url = r.get("site", "?"), r.get("url", "")
        m = metrics[site]
        m["pages"].add(url)
        mt = r.get("metrics") or {}
        m["lcp"].append(mt.get("lcp_ms"))
        m["ttfb"].append(mt.get("ttfb_ms"))
        m["weight"].append(mt.get("weight_kb"))
        if r.get("shots"):
            shots_by_url[url] = r["shots"]
        for iss in r.get("issues", []):
            g = groups[site][iss["type"]]
            if url not in g["pages"]:
                g["pages"].append(url)
            g["detail"] += [x for x in iss.get("detail", []) if x not in g["detail"]][:5]
            g["msgs"].append(iss.get("msg", ""))
            if SEV_ORDER.get(iss["sev"], 3) < SEV_ORDER[g["sev"]]:
                g["sev"] = iss["sev"]
    for rv in reviews:
        for site, body in (rv.get("sites") or {}).items():
            for f in body.get("findings", []):
                g = groups[site]["visual"]
                g["pages"].append(f.get("url", ""))
                g["msgs"].append(f"{f.get('viewport', '')}: {f.get('msg', '')}".strip(": "))
                if f.get("evidence"):
                    g["evidence"].append(f["evidence"])
                if SEV_ORDER.get(f.get("sev", "medium"), 2) < SEV_ORDER[g["sev"]]:
                    g["sev"] = f.get("sev", "medium")
            for v in body.get("spell_verdicts", []):
                if v.get("verdict") == "error":
                    g = groups[site]["spelling"]
                    g["pages"].append(v.get("url", ""))
                    g["detail"].append(f"{v.get('word')} -> {v.get('suggestion', '?')}")
                    g["sev"] = "medium" if g["sev"] == "low" else g["sev"]
    sites = {}
    totals = defaultdict(int)
    for site in sorted(set(metrics) | set(groups) | set(spell)):
        findings = []
        for typ, g in groups[site].items():
            cat, title, action, owner = TYPES.get(typ, ("other", typ, "Investigate", "developer"))
            ev = list(dict.fromkeys(g["evidence"] + [s for u in g["pages"] for s in (shots_by_url.get(u, {}).get("mobile" if "mobile" in typ else "desktop"),) if s]))[:4]
            findings.append({"sev": g["sev"], "type": typ, "category": cat, "title": title, "owner": owner,
                             "action": action, "pages": list(dict.fromkeys(g["pages"])), "messages": list(dict.fromkeys(g["msgs"]))[:5],
                             "detail": g["detail"][:8], "evidence": ev})
        findings.sort(key=lambda f: (SEV_ORDER.get(f["sev"], 3), -len(f["pages"])))
        for f in findings:
            totals[f["sev"]] += 1
        m = metrics[site]
        sites[site] = {"metrics": {"pages": len(m["pages"]), "lcp_p75_ms": pct(m["lcp"], 75), "ttfb_p75_ms": pct(m["ttfb"], 75),
                                   "weight_p75_kb": pct(m["weight"], 75), "spell_candidates": len(spell.get(site, []))},
                       "findings": findings,
                       "actions": [f"[{f['sev']}] {f['action']} ({len(f['pages'])} page(s), owner: {f['owner']})" for f in findings]}
    return {"generated": dt.datetime.now().isoformat(timespec="seconds"), "sites": sites, "totals": dict(totals)}


def selftest() -> dict:
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        rows = [{"site": "a", "url": f"https://a.test/{i}", "issues": [{"sev": "high", "type": "overflow-mobile", "msg": "x", "detail": ["div.x (+40px)"]}],
                 "metrics": {"lcp_ms": 1000 * i}, "shots": {"mobile": f"shots/a/{i}-mobile.jpg"}} for i in range(3)]
        (d / "browser.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        (d / "review-1.json").write_text(json.dumps({"sites": {"a": {"findings": [{"url": "https://a.test/0", "viewport": "mobile", "sev": "critical", "msg": "menu covers text"}],
                                                                  "spell_verdicts": [{"url": "https://a.test/1", "word": "recieve", "verdict": "error", "suggestion": "receive"}]}}}), encoding="utf-8")
        res = merge(d)
    f = res["sites"]["a"]["findings"]
    ok = f[0]["type"] == "visual" and any(x["type"] == "overflow-mobile" and len(x["pages"]) == 3 for x in f) \
        and any(x["type"] == "spelling" for x in f) and res["sites"]["a"]["metrics"]["pages"] == 3
    return {"status": "ok" if ok else "fail", "totals": res["totals"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.dir or not a.dir.is_dir():
        res = {"status": "error", "error": "--dir must be an existing run folder"}
    else:
        data = merge(a.dir)
        out = a.out or a.dir / "findings.json"
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        res = {"status": "ok" if data["sites"] else "warn", "sites": len(data["sites"]), "totals": data["totals"], "output": str(out)}
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
