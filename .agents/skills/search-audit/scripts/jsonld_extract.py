#!/usr/bin/env python3
"""Extract and sanity-check JSON-LD structured data from a page.

Finds every application/ld+json block, parses it (including @graph), lists the
@type values and flags invalid JSON, missing @context and missing recommended
properties for Organization, Article, Product, BreadcrumbList and FAQPage.
The network is used only when the source is an http(s) URL. Read-only.

Usage:
  python jsonld_extract.py --source https://example.com/ --json
  python jsonld_extract.py --source page.html --json
  python jsonld_extract.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

UA = "search-audit-script/1.0"
BLOCK = re.compile(r"<script[^>]+type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", re.I | re.S)
RECOMMENDED = {
    "Organization": ["name", "url", "logo"],
    "Article": ["headline", "datePublished", "author", "image"],
    "NewsArticle": ["headline", "datePublished", "author", "image"],
    "BlogPosting": ["headline", "datePublished", "author", "image"],
    "Product": ["name", "image", "offers"],
    "BreadcrumbList": ["itemListElement"],
    "FAQPage": ["mainEntity"],
}


def load(source, timeout=15):
    if source.lower().startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    return Path(source).read_text(encoding="utf-8", errors="replace")


def flatten(data):
    if isinstance(data, list):
        for x in data:
            yield from flatten(x)
    elif isinstance(data, dict):
        if "@graph" in data:
            yield from flatten(data["@graph"])
        else:
            yield data


def analyze(html):
    blocks = BLOCK.findall(html)
    entities, errors, warnings = [], [], []
    for i, raw in enumerate(blocks, 1):
        try:
            data = json.loads(raw.strip())
        except ValueError as e:
            errors.append({"block": i, "error": f"invalid JSON: {e}"})
            continue
        if isinstance(data, dict) and "@context" not in data and "@graph" not in data:
            warnings.append({"block": i, "warning": "missing @context"})
        for node in flatten(data):
            types = node.get("@type", [])
            types = [types] if isinstance(types, str) else list(types)
            for t in types:
                missing = [k for k in RECOMMENDED.get(t, []) if k not in node]
                entities.append({"block": i, "type": t, "missing_recommended": missing})
                if missing:
                    warnings.append({"block": i, "warning": f"{t} missing {', '.join(missing)}"})
    if errors:
        status = "fail"
    elif not blocks or warnings:
        status = "warn"
    else:
        status = "ok"
    return {"status": status, "blocks": len(blocks),
            "types": sorted({e["type"] for e in entities}),
            "entities": entities, "errors": errors, "warnings": warnings or
            ([{"warning": "no JSON-LD found"}] if not blocks else [])}


SAMPLE = """<html><head><script type="application/ld+json">
{"@context":"https://schema.org","@type":"Organization","name":"Ex","url":"https://example.com","logo":"https://example.com/l.png"}
</script><script type="application/ld+json">
{"@context":"https://schema.org","@graph":[{"@type":"BreadcrumbList","itemListElement":[]}]}
</script></head></html>"""


def selftest():
    res = analyze(SAMPLE)
    assert res["status"] == "ok" and res["types"] == ["BreadcrumbList", "Organization"], res
    assert analyze('<script type="application/ld+json">{bad</script>')["status"] == "fail"
    assert analyze("<html></html>")["status"] == "warn"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.html"
        f.write_text(SAMPLE, encoding="utf-8")
        assert analyze(load(str(f)))["blocks"] == 2
    return {"status": "ok", "selftest": "jsonld_extract"}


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
        except Exception as e:
            result = {"status": "fail", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
