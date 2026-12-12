#!/usr/bin/env python3
"""Extract on-page SEO head signals from a URL or local HTML file.

Reports title, meta description, robots meta, canonical, html lang, hreflang
alternates, Open Graph tags, viewport and H1 count, with length and presence
checks. The network is used only when the source is an http(s) URL. Read-only.

Usage:
  python fetch_head.py --source https://example.com/ --json
  python fetch_head.py --source page.html --json
  python fetch_head.py --selftest --json
"""
import argparse
import json
import sys
import tempfile
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

UA = "search-audit-script/1.0"


def load(source, timeout=15):
    if source.lower().startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    return Path(source).read_text(encoding="utf-8", errors="replace")


class Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = None
        self._in_title = False
        self.meta = {}
        self.og = {}
        self.canonical = None
        self.hreflang = []
        self.lang = None
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title" and self.title is None:
            self._in_title, self.title = True, ""
        elif tag == "meta":
            name = a.get("name", "").lower()
            prop = a.get("property", "").lower()
            if name:
                self.meta[name] = a.get("content", "")
            if prop.startswith("og:"):
                self.og[prop] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonical = a.get("href")
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang.append({"hreflang": a["hreflang"], "href": a.get("href", "")})
        elif tag == "h1":
            self.h1 += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and self.title is not None:
            self.title += data


def analyze(html):
    p = Head()
    p.feed(html)
    title = (p.title or "").strip()
    desc = p.meta.get("description", "").strip()
    issues = []
    if not title:
        issues.append(("fail", "missing_title"))
    elif len(title) > 60:
        issues.append(("warn", "title_over_60_chars"))
    if not desc:
        issues.append(("warn", "missing_meta_description"))
    elif len(desc) > 160:
        issues.append(("warn", "meta_description_over_160_chars"))
    if not p.canonical:
        issues.append(("warn", "missing_canonical"))
    if p.h1 != 1:
        issues.append(("warn", f"h1_count_{p.h1}"))
    if not p.lang:
        issues.append(("warn", "missing_html_lang"))
    if "viewport" not in p.meta:
        issues.append(("warn", "missing_viewport"))
    if "noindex" in p.meta.get("robots", "").lower():
        issues.append(("warn", "noindex_present"))
    codes = [c for _, c in issues]
    status = "fail" if any(s == "fail" for s, _ in issues) else ("warn" if issues else "ok")
    return {
        "status": status, "title": title, "title_length": len(title),
        "meta_description": desc, "meta_description_length": len(desc),
        "robots_meta": p.meta.get("robots"), "canonical": p.canonical,
        "lang": p.lang, "hreflang": p.hreflang, "open_graph": p.og,
        "h1_count": p.h1, "issues": codes,
    }


SAMPLE = """<!doctype html><html lang="en"><head><title>Example page title</title>
<meta name="description" content="A short description."><meta name="viewport" content="width=device-width">
<link rel="canonical" href="https://example.com/"><link rel="alternate" hreflang="de" href="https://example.com/de/">
<meta property="og:title" content="Example"></head><body><h1>Hello</h1></body></html>"""


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.html"
        f.write_text(SAMPLE, encoding="utf-8")
        res = analyze(load(str(f)))
        assert res["status"] == "ok" and res["hreflang"][0]["hreflang"] == "de", res
        assert analyze("<html><body></body></html>")["status"] == "fail"
    return {"status": "ok", "selftest": "fetch_head"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--source", help="http(s) URL or local HTML file")
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.source:
        result = {"status": "fail", "error": "--source is required"}
    else:
        try:
            result = analyze(load(a.source, a.timeout))
            result["source"] = a.source
        except Exception as e:  # network or file errors
            result = {"status": "fail", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
