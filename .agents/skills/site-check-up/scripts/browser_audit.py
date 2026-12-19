#!/usr/bin/env python3
"""Real-browser audit of selected pages (optional Playwright; imported lazily).

Each page opens at desktop (1366x900) and mobile (375x812). Measured:
  - console errors and uncaught JS errors (first-party only),
  - same-origin CSS/JS/font requests that fail, unstyled page (no stylesheets),
  - horizontal overflow per viewport with the widest offending selectors,
  - broken images, Core Web Vitals-like metrics (TTFB, LCP, CLS, transferred KB),
  - screenshots: <out-dir>/shots/<site>/<slug>-desktop.jpg, -mobile.jpg, -full.jpg (capped 4000px),
  - optional contact sheets <out-dir>/sheets/<site>-NN.jpg (needs Pillow) for cheap visual review.
Never fills forms, logs in, or clicks anything. Same safety stop as http_probe.py (403/406/429 or a
challenge page stops the WHOLE run, no retries). Trackers/analytics requests are blocked.

Output: <out-dir>/browser.jsonl. Status: ok | partial | blocked | skipped (Playwright missing) | error.

Usage:
  python browser_audit.py --selection selection.json --out-dir outputs/YYMMDD [--delay 3] [--resume] --json
  python browser_audit.py --selftest --json
Setup (optional): pip install playwright pillow && python -m playwright install chromium
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from http_probe import BLOCK_MARKERS, BLOCK_STATUSES, NOT_FOUND_MARKERS, UA, slugify  # noqa: E402

TRACKERS = ("google-analytics", "googletagmanager", "doubleclick", "facebook.net", "hotjar", "clarity.ms",
            "tiktok", "linkedin.com/px", "yandex", "criteo")
NOISE = ("resizeobserver loop", "favicon", "net::err_blocked_by_client")
PERF_INIT_JS = """
window.__m={lcp:null,cls:0};
try{new PerformanceObserver(l=>{for(const e of l.getEntries())window.__m.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__m.cls+=e.value}).observe({type:'layout-shift',buffered:true});}catch(e){}
"""
PERF_READ_JS = """() => {const n=performance.getEntriesByType('navigation')[0]||{};
const r=performance.getEntriesByType('resource');let kb=(n.transferSize||0);for(const x of r)kb+=(x.transferSize||0);
return {ttfb:n.responseStart||null,lcp:window.__m?window.__m.lcp:null,cls:window.__m?window.__m.cls:null,weight_kb:kb/1024,requests:r.length+1}}"""
MEASURE_JS = """() => {const W=document.documentElement.clientWidth;const off=[];
for(const el of document.querySelectorAll('body *')){const r=el.getBoundingClientRect();
if(r.right>W+4&&r.width>0&&getComputedStyle(el).position!=='fixed'){let s=el.tagName.toLowerCase();
if(el.id)s+='#'+el.id;else if(el.classList.length)s+='.'+[...el.classList].slice(0,2).join('.');off.push([s,Math.round(r.right-W)]);}}
off.sort((a,b)=>b[1]-a[1]);
const broken=[...document.images].filter(i=>i.complete&&i.naturalWidth===0&&i.currentSrc).map(i=>i.currentSrc).slice(0,10);
return {overflow:Math.max(0,document.documentElement.scrollWidth-W),offenders:off.slice(0,3),broken:broken,
sheets:document.styleSheets.length,title:document.title||'',h1:(document.querySelector('h1')||{}).innerText||''}}"""


def perf_issues(m: dict) -> list[dict]:
    out = []
    lcp, cls, ttfb, kb = m.get("lcp_ms"), m.get("cls"), m.get("ttfb_ms"), m.get("weight_kb")
    if lcp is not None and lcp > 2500:
        out.append({"sev": "high" if lcp > 4000 else "medium", "type": "perf-lcp", "msg": f"LCP {lcp / 1000:.1f} s (target <= 2.5 s)"})
    if cls is not None and cls > 0.1:
        out.append({"sev": "high" if cls > 0.25 else "medium", "type": "perf-cls", "msg": f"Layout shift CLS {cls:.2f} (target <= 0.1)"})
    if ttfb is not None and ttfb > 1800:
        out.append({"sev": "medium", "type": "perf-ttfb", "msg": f"Server response slow: TTFB {ttfb / 1000:.1f} s"})
    if kb is not None and kb > 5000:
        out.append({"sev": "medium", "type": "perf-weight", "msg": f"Heavy page: {kb / 1024:.1f} MB transferred"})
    return out


def layout_issues(d: dict, viewport: str) -> list[dict]:
    out = []
    if d["overflow"] > 4:
        out.append({"sev": "high", "type": f"overflow-{viewport}", "msg": f"Horizontal scroll on {viewport}: {d['overflow']} px",
                    "detail": [f"{s} (+{px}px)" for s, px in d["offenders"]]})
    if d.get("broken"):
        out.append({"sev": "high", "type": "broken-image", "msg": f"{len(d['broken'])} broken image(s)", "detail": d["broken"][:5]})
    return out


def own(url: str, host: str) -> bool:
    h = urlsplit(url).netloc.lower()
    host = host.lower()
    return h == host or h.endswith("." + host.removeprefix("www.")) or h == host.removeprefix("www.")


def build_sheets(out_dir: Path, site: str, tiles: list[Path]) -> list[str]:
    try:
        from PIL import Image  # optional
    except ImportError:
        return []
    made, per = [], 6
    for n in range(0, len(tiles), per):
        imgs = []
        for p in tiles[n:n + per]:
            try:
                im = Image.open(p)
                im.thumbnail((640, 1200))
                imgs.append(im)
            except OSError:
                pass
        if not imgs:
            continue
        cols = 3
        rows = (len(imgs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 640, rows * 1200), "white")
        for i, im in enumerate(imgs):
            sheet.paste(im.convert("RGB"), ((i % cols) * 640, (i // cols) * 1200))
        d = out_dir / "sheets"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{site}-{n // per + 1:02d}.jpg"
        sheet.save(p, quality=55)
        made.append(p.relative_to(out_dir).as_posix())
    return made


def audit_page(page, url: str, site: str, out_dir: Path) -> dict:
    host = urlsplit(url).netloc
    console, js_err, bad = [], [], []
    page.on("console", lambda m: m.type == "error" and not any(x in (m.text or "").lower() for x in NOISE)
            and own((m.location or {}).get("url", "") or url, host) and len(console) < 5 and console.append(m.text[:200]))
    page.on("pageerror", lambda e: not any(x in str(e).lower() for x in NOISE) and js_err.append(str(e)[:200]))
    page.on("response", lambda r: r.status >= 400 and own(r.url, host)
            and r.request.resource_type in ("stylesheet", "script", "font") and bad.append(f"{r.status} {r.url}"))
    page.set_viewport_size({"width": 1366, "height": 900})
    issues = []
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:  # noqa: BLE001 - playwright raises its own types
        return {"site": site, "url": url, "status": 0, "timeout": True,
                "issues": [{"sev": "critical", "type": "unreachable", "msg": str(e).splitlines()[0][:120]}]}
    status = resp.status if resp else 0
    body = page.content()[:20000].lower()
    if status in BLOCK_STATUSES or (len(body) < 15000 and any(m in body for m in BLOCK_MARKERS)):
        raise RuntimeError(f"blocked: HTTP {status} at {url}")
    try:
        page.wait_for_load_state("load", timeout=15000)
    except Exception:  # noqa: BLE001
        issues.append({"sev": "medium", "type": "slow", "msg": "Page did not finish loading in 15 s"})
    page.evaluate("async()=>{for(let y=0;y<4000;y+=400){scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}scrollTo(0,0)}")
    page.wait_for_timeout(500)
    pm = page.evaluate(PERF_READ_JS)
    metrics = {"ttfb_ms": pm["ttfb"] and round(pm["ttfb"]), "lcp_ms": pm["lcp"] and round(pm["lcp"]),
               "cls": None if pm["cls"] is None else round(pm["cls"], 3), "weight_kb": round(pm["weight_kb"], 1),
               "requests": pm["requests"]}
    issues += perf_issues(metrics)
    d = page.evaluate(MEASURE_JS)
    if status >= 400:
        issues.append({"sev": "critical", "type": "http", "msg": f"HTTP {status}"})
    elif any(m in f"{d['title']} {d['h1']}".lower() for m in NOT_FOUND_MARKERS):
        issues.append({"sev": "critical", "type": "soft404", "msg": f"Says 'not found' (title: {d['title'][:60]})"})
    css_bad = [b for b in bad if b.split(" ", 1)[1].split("?")[0].endswith(".css")]
    if d["sheets"] == 0 or css_bad:
        issues.append({"sev": "critical", "type": "unstyled", "msg": "Stylesheets missing; page looks unstyled", "detail": css_bad[:3]})
    issues += layout_issues(d, "desktop")
    slug = slugify(url)
    sd = out_dir / "shots" / site
    sd.mkdir(parents=True, exist_ok=True)
    shots = {"desktop": f"shots/{site}/{slug}-desktop.jpg", "full": f"shots/{site}/{slug}-full.jpg"}
    page.screenshot(path=str(out_dir / shots["desktop"]), type="jpeg", quality=60)
    h = min(int(page.evaluate("document.documentElement.scrollHeight")), 4000)
    page.screenshot(path=str(out_dir / shots["full"]), type="jpeg", quality=55, full_page=True,
                    clip={"x": 0, "y": 0, "width": 1366, "height": max(h, 1)})
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(800)
    issues += layout_issues(page.evaluate(MEASURE_JS), "mobile")
    shots["mobile"] = f"shots/{site}/{slug}-mobile.jpg"
    page.screenshot(path=str(out_dir / shots["mobile"]), type="jpeg", quality=60)
    other = [b for b in bad if b not in css_bad]
    if other:
        issues.append({"sev": "medium", "type": "asset-404", "msg": f"{len(other)} JS/font file(s) failed", "detail": other[:4]})
    if js_err:
        issues.append({"sev": "medium", "type": "js-error", "msg": f"{len(js_err)} uncaught JS error(s)", "detail": js_err[:3]})
    if console:
        issues.append({"sev": "medium", "type": "console", "msg": f"{len(console)} console error(s)", "detail": console[:3]})
    return {"site": site, "url": url, "status": status, "metrics": metrics, "shots": shots, "issues": issues}


def run(selection: dict, out_dir: Path, delay: float = 3.0, resume: bool = False) -> dict:
    try:
        from playwright.sync_api import sync_playwright  # optional, lazy
    except ImportError:
        return {"status": "skipped", "reason": "playwright not installed (pip install playwright; python -m playwright install chromium)"}
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "browser.jsonl"
    done = set()
    if resume and path.exists():
        done = {json.loads(x)["url"] for x in path.read_text(encoding="utf-8").splitlines() if x.strip()}
    blocked, n, sheets, first = None, 0, {}, True
    with sync_playwright() as pw, path.open("a" if resume else "w", encoding="utf-8") as f:
        browser = pw.chromium.launch()
        ctx = browser.new_context(user_agent=UA)
        ctx.add_init_script(PERF_INIT_JS)
        ctx.route("**/*", lambda r: r.abort() if any(t in r.request.url for t in TRACKERS) else r.continue_())
        page = ctx.new_page()
        for site, spec in (selection.get("sites") or {}).items():
            tiles = []
            for p in (spec.get("pages") or spec.get("selected") or []):
                url = p["url"] if isinstance(p, dict) else p
                if url in done:
                    continue
                if not first:
                    time.sleep(max(delay, 1.5))
                first = False
                try:
                    row = audit_page(page, url, site, out_dir)
                except RuntimeError as e:
                    blocked = {"site": site, "url": url, "reason": str(e)}
                    break
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                n += 1
                if row.get("shots"):
                    tiles.append(out_dir / row["shots"]["mobile"])
            sheets[site] = build_sheets(out_dir, site, tiles)
            if blocked:
                break
        browser.close()
    return {"status": "blocked" if blocked else "ok", "pages": n, "blocked": blocked, "sheets": sheets, "output": str(path)}


def selftest() -> dict:
    m = perf_issues({"lcp_ms": 4500, "cls": 0.3, "ttfb_ms": 100, "weight_kb": 100})
    lay = layout_issues({"overflow": 40, "offenders": [["div.x", 40]], "broken": ["a.png"]}, "mobile")
    ok = [i["type"] for i in m] == ["perf-lcp", "perf-cls"] and [i["type"] for i in lay] == ["overflow-mobile", "broken-image"] \
        and own("https://cdn.example.com/a.js", "www.example.com") and not own("https://other.com/a.js", "example.com")
    return {"status": "ok" if ok else "fail"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selection", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--delay", type=float, default=3.0)
    ap.add_argument("--resume", action="store_true", help="skip pages already in browser.jsonl")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not (a.selection and a.out_dir):
        res = {"status": "error", "error": "--selection and --out-dir are required"}
    else:
        try:
            res = run(json.loads(a.selection.read_text(encoding="utf-8")), a.out_dir, a.delay, a.resume)
        except (OSError, ValueError) as e:
            res = {"status": "error", "error": str(e)}
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
