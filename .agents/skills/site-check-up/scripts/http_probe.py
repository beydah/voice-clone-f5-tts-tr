#!/usr/bin/env python3
"""Serial, polite HTTP probe of selected pages (stdlib only, read-only on the sites).

For each page: status, response time, <title>, <h1>, visible text length, soft-404 markers,
html lang, and (home page of each site only) same-origin CSS/JS assets that return 4xx/5xx.
Visible text is saved to <out-dir>/text/<site>/<slug>.txt for the spell check.

Safety: one request at a time, --delay seconds between requests (min 1.5), browser-like UA,
no cookies, no cache-busters, no retries. A 403/406/429, a CAPTCHA/WAF body or 3 timeouts in a
row stop the WHOLE run with status "blocked"; nothing is retried.

Input (--selection): {"sites": {"<name>": {"base": "https://...", "pages": [{"url": ...}]}}}
Output: <out-dir>/probe.jsonl (one row per page) and a JSON summary on stdout.
Status: ok | partial (some pages failed) | blocked | error.

Usage:
  python http_probe.py --selection selection.json --out-dir outputs/YYMMDD --json
  python http_probe.py --selftest --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
TIMEOUT = 20
MIN_DELAY = 1.5
BLOCK_STATUSES = {403, 406, 429}
BLOCK_MARKERS = ("imunify360", "captcha", "cf-challenge", "access denied", "attention required",
                 "just a moment", "please wait while we verify")
NOT_FOUND_MARKERS = ("page not found", "404", "not found", "nothing was found", "sayfa bulunamad",
                     "página no encontrada", "pagina nao encontrada", "seite nicht gefunden")
SLOW_MS = 3000


def slugify(url: str) -> str:
    sp = urlsplit(url)
    s = re.sub(r"[^a-z0-9]+", "-", sp.path.lower()).strip("-")[:80]
    return s or "home"


def _text(fragment: str) -> str:
    fragment = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1>", " ", fragment)
    return re.sub(r"\s+", " ", unescape(re.sub(r"(?s)<[^>]+>", " ", fragment))).strip()


def real_fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
            return {"status": r.status, "body": body, "ms": round((time.monotonic() - t0) * 1000)}
    except urllib.error.HTTPError as e:
        body = e.read(200_000).decode("utf-8", "replace") if e.fp else ""
        return {"status": e.code, "body": body, "ms": round((time.monotonic() - t0) * 1000)}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"status": 0, "body": "", "ms": round((time.monotonic() - t0) * 1000),
                "error": str(getattr(e, "reason", e))[:200], "timeout": "timed out" in str(e).lower()}


def is_block(resp: dict) -> str | None:
    if resp["status"] in BLOCK_STATUSES:
        return f"HTTP {resp['status']}"
    low = resp.get("body", "")[:20000].lower()
    for m in BLOCK_MARKERS:
        if m in low and len(low) < 15000:
            return f"challenge marker '{m}'"
    return None


def evaluate(url: str, resp: dict) -> dict:
    html = resp.get("body", "")
    title = _text((re.search(r"(?is)<title[^>]*>(.*?)</title>", html) or [None, ""])[1])
    h1 = _text((re.search(r"(?is)<h1\b[^>]*>(.*?)</h1>", html) or [None, ""])[1])
    lang = (re.search(r'(?is)<html[^>]*\blang=["\']?([A-Za-z-]+)', html) or [None, ""])[1]
    body = (re.search(r"(?is)<body\b.*?</body>", html) or [html])[0]
    text = _text(body)
    issues = []
    st = resp["status"]
    if st == 0:
        issues.append({"sev": "critical", "type": "unreachable", "msg": f"Page did not load: {resp.get('error', '')}"})
    elif st >= 400:
        issues.append({"sev": "critical", "type": "http", "msg": f"HTTP {st}"})
    elif any(m in f"{title} {h1}".lower() for m in NOT_FOUND_MARKERS):
        issues.append({"sev": "critical", "type": "soft404", "msg": f"Returns {st} but says 'not found' (title: {title[:60]})"})
    elif len(text) < 150:
        issues.append({"sev": "critical", "type": "empty", "msg": f"Page looks empty ({len(text)} characters of text)"})
    if st and resp["ms"] > SLOW_MS:
        issues.append({"sev": "medium", "type": "slow", "msg": f"Slow HTML response: {resp['ms'] / 1000:.1f} s"})
    return {"url": url, "status": st, "ms": resp["ms"], "title": title[:200], "h1": h1[:200], "lang": lang,
            "text_len": len(text), "issues": issues, "_text": text}


def extract_assets(html: str, base: str) -> list[str]:
    host = urlsplit(base).netloc
    out = []
    for m in re.finditer(r'(?is)<(?:link[^>]+rel=["\']?stylesheet[^>]*href|script[^>]+src)=["\']([^"\']+)', html):
        u = urljoin(base, unescape(m.group(1)))
        if urlsplit(u).netloc == host and u not in out:
            out.append(u)
    return out[:30]


def run(selection: dict, out_dir: Path, delay: float = 3.0, fetch=real_fetch, sleep=time.sleep) -> dict:
    delay = max(delay, MIN_DELAY)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, blocked, timeouts, first = [], None, 0, True
    for site, spec in (selection.get("sites") or {}).items():
        pages = [p["url"] if isinstance(p, dict) else p for p in (spec.get("pages") or spec.get("selected") or [])]
        for i, url in enumerate(pages):
            if not first:
                sleep(delay)
            first = False
            resp = fetch(url)
            reason = is_block(resp)
            if reason:
                blocked = {"site": site, "url": url, "reason": reason}
                break
            timeouts = timeouts + 1 if resp.get("timeout") else 0
            row = evaluate(url, resp)
            row["site"] = site
            text = row.pop("_text")
            tdir = out_dir / "text" / site
            tdir.mkdir(parents=True, exist_ok=True)
            (tdir / f"{slugify(url)}.txt").write_text(text, encoding="utf-8")
            row["text_file"] = f"text/{site}/{slugify(url)}.txt"
            if i == 0 and resp["status"] == 200:
                bad = []
                for a in extract_assets(resp["body"], url):
                    sleep(delay)
                    ar = fetch(a)
                    if is_block(ar):
                        blocked = {"site": site, "url": a, "reason": is_block(ar)}
                        break
                    if ar["status"] >= 400 or ar["status"] == 0:
                        bad.append(f"{ar['status']} {a}")
                if bad:
                    row["issues"].append({"sev": "high", "type": "asset-404", "msg": f"{len(bad)} CSS/JS file(s) fail", "detail": bad[:5]})
            rows.append(row)
            if timeouts >= 3:
                blocked = {"site": site, "url": url, "reason": "3 timeouts in a row"}
            if blocked:
                break
        if blocked:
            break
    with (out_dir / "probe.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    failed = sum(1 for r in rows if any(i["sev"] == "critical" for i in r["issues"]))
    status = "blocked" if blocked else ("partial" if failed else "ok")
    return {"status": status, "pages": len(rows), "critical_pages": failed, "blocked": blocked,
            "output": str(out_dir / "probe.jsonl")}


def selftest() -> dict:
    pages = {
        "https://a.test/": {"status": 200, "ms": 100, "body": "<html lang=en><title>Home</title><body><h1>Hi</h1>"
                            + "word " * 60 + '<link rel="stylesheet" href="/x.css"></body></html>'},
        "https://a.test/x.css": {"status": 404, "ms": 10, "body": ""},
        "https://a.test/gone": {"status": 200, "ms": 100, "body": "<title>Page not found</title><body>" + "x " * 100 + "</body>"},
    }
    with tempfile.TemporaryDirectory() as d:
        sel = {"sites": {"a": {"base": "https://a.test", "pages": [{"url": "https://a.test/"}, {"url": "https://a.test/gone"}]}}}
        res = run(sel, Path(d), fetch=lambda u: pages[u], sleep=lambda s: None)
        rows = [json.loads(x) for x in (Path(d) / "probe.jsonl").read_text(encoding="utf-8").splitlines()]
        blk = run(sel, Path(d), fetch=lambda u: {"status": 429, "ms": 1, "body": ""}, sleep=lambda s: None)
    ok = (res["status"] == "partial" and rows[0]["issues"][0]["type"] == "asset-404"
          and rows[1]["issues"][0]["type"] == "soft404" and blk["status"] == "blocked")
    return {"status": "ok" if ok else "fail", "checks": {"probe": res["status"], "blocked": blk["status"]}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selection", type=Path, help="selection JSON")
    ap.add_argument("--out-dir", type=Path, help="run folder")
    ap.add_argument("--delay", type=float, default=3.0, help="seconds between requests (min 1.5)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not (a.selection and a.out_dir):
        res = {"status": "error", "error": "--selection and --out-dir are required"}
    else:
        try:
            res = run(json.loads(a.selection.read_text(encoding="utf-8")), a.out_dir, a.delay)
        except (OSError, ValueError) as e:
            res = {"status": "error", "error": str(e)}
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else f"{res['status']}: {res.get('pages', '')} pages")
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
