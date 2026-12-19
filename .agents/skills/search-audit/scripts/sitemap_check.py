#!/usr/bin/env python3
"""Validate an XML sitemap or sitemap index.

Counts entries, detects duplicates, non-absolute or non-http(s) locations,
malformed lastmod dates, mixed hosts and the 50,000-URL limit. With --probe N
the first N page URLs are requested with HEAD (network, explicit opt-in).
The network is otherwise used only when the source is an http(s) URL. Read-only.

Usage:
  python sitemap_check.py --source https://example.com/sitemap.xml --json
  python sitemap_check.py --source sitemap.xml --json
  python sitemap_check.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

UA = "search-audit-script/1.0"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ][\d:.]+(Z|[+-]\d{2}:?\d{2})?)?$")


def load(source, timeout=15):
    if source.lower().startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    return Path(source).read_bytes()


def local(tag):
    return tag.rsplit("}", 1)[-1]


def analyze(data):
    root = ET.fromstring(data)
    kind = local(root.tag)
    if kind not in ("urlset", "sitemapindex"):
        return {"status": "fail", "error": f"unexpected root element: {kind}"}
    locs, bad_dates = [], []
    for node in root:
        loc = lastmod = None
        for ch in node:
            if local(ch.tag) == "loc":
                loc = (ch.text or "").strip()
            elif local(ch.tag) == "lastmod":
                lastmod = (ch.text or "").strip()
        if loc:
            locs.append(loc)
            if lastmod and not DATE.match(lastmod):
                bad_dates.append(loc)
    dupes = sorted({u for u in locs if locs.count(u) > 1})
    bad_loc = [u for u in locs if urlparse(u).scheme not in ("http", "https") or not urlparse(u).netloc]
    hosts = sorted({urlparse(u).netloc for u in locs if urlparse(u).netloc})
    issues = []
    if not locs:
        issues.append("empty")
    if len(locs) > 50000:
        issues.append("over_50000_entries")
    if dupes:
        issues.append("duplicate_urls")
    if bad_loc:
        issues.append("invalid_locations")
    if bad_dates:
        issues.append("bad_lastmod_format")
    if len(hosts) > 1:
        issues.append("multiple_hosts")
    status = "fail" if ("empty" in issues or "invalid_locations" in issues) else ("warn" if issues else "ok")
    return {"status": status, "type": kind, "entries": len(locs), "hosts": hosts,
            "duplicates": dupes[:20], "invalid_locations": bad_loc[:20],
            "bad_lastmod": bad_dates[:20], "issues": issues, "sample": locs[:5], "_locs": locs}


def probe(urls, timeout=10):
    out = []
    for u in urls:
        try:
            req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out.append({"url": u, "code": r.status})
        except Exception as e:
            out.append({"url": u, "error": type(e).__name__, "code": getattr(e, "code", None)})
    return out


SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://example.com/</loc><lastmod>2026-01-01</lastmod></url>
<url><loc>https://example.com/about</loc><lastmod>2026-01-02T10:00:00Z</lastmod></url>
</urlset>"""


def selftest():
    res = analyze(SAMPLE)
    assert res["status"] == "ok" and res["entries"] == 2, res
    dup = SAMPLE.replace(b"/about", b"/")
    assert "duplicate_urls" in analyze(dup)["issues"]
    assert analyze(b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></sitemapindex>')["status"] == "fail"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "sitemap.xml"
        f.write_bytes(SAMPLE)
        assert analyze(load(str(f)))["entries"] == 2
    return {"status": "ok", "selftest": "sitemap_check"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--source", help="sitemap URL or local XML file")
    p.add_argument("--probe", type=int, default=0, metavar="N", help="HEAD-request the first N URLs")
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
            locs = result.pop("_locs", [])
            result["source"] = a.source
            if a.probe and locs:
                result["probe"] = probe(locs[:a.probe])
                if any(x.get("code") != 200 for x in result["probe"]) and result["status"] == "ok":
                    result["status"] = "warn"
        except Exception as e:
            result = {"status": "fail", "error": f"{type(e).__name__}: {e}"}
    result.pop("_locs", None)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
