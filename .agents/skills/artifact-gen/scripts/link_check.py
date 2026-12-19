#!/usr/bin/env python3
"""Check links and ids inside a local HTML file.

Verifies that every #fragment link has a matching id, that relative file
references (href/src) exist next to the HTML file, and that ids are unique.
External http(s) links are only listed; they are requested (HEAD) only when
--probe-external is given. Read-only.

Usage:
  python link_check.py --file page.html --json
  python link_check.py --file page.html --probe-external --json
  python link_check.py --selftest --json
"""
import argparse
import json
import sys
import tempfile
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

UA = "artifact-gen-script/1.0"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.refs = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.append(a["name"])
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append((tag, key, a[key].strip()))


def analyze(html, base):
    c = Collector()
    c.feed(html)
    ids = set(c.ids)
    dup_ids = sorted({i for i in c.ids if c.ids.count(i) > 1})
    broken_anchors, broken_files, external = [], [], []
    for tag, key, ref in c.refs:
        if not ref or ref.lower().startswith(("data:", "mailto:", "tel:", "javascript:")):
            continue
        if ref.startswith("#"):
            if len(ref) > 1 and unquote(ref[1:]) not in ids and ref[1:] != "top":
                broken_anchors.append(ref)
        elif ref.startswith(("http://", "https://", "//")):
            external.append(ref)
        else:
            path = unquote(urlparse(ref).path)
            if path and not (base / path).exists():
                broken_files.append(ref)
    issues = []
    if broken_anchors:
        issues.append("broken_anchors")
    if broken_files:
        issues.append("missing_local_files")
    if dup_ids:
        issues.append("duplicate_ids")
    status = "fail" if (broken_anchors or broken_files) else ("warn" if dup_ids else "ok")
    return {"status": status, "ids": len(ids), "links_checked": len(c.refs),
            "broken_anchors": sorted(set(broken_anchors)), "missing_local_files": sorted(set(broken_files)),
            "duplicate_ids": dup_ids, "external": sorted(set(external)), "issues": issues}


def probe(urls, timeout=10):
    out = []
    for u in urls:
        u = "https:" + u if u.startswith("//") else u
        try:
            req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out.append({"url": u, "code": r.status})
        except Exception as e:
            out.append({"url": u, "code": getattr(e, "code", None), "error": type(e).__name__})
    return out


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "doc.pdf").write_bytes(b"x")
        good = '<a href="#a">a</a><h2 id="a">A</h2><a href="doc.pdf">d</a><a href="https://example.com">e</a>'
        (t / "good.html").write_text(good, encoding="utf-8")
        res = analyze(good, t)
        assert res["status"] == "ok" and res["external"] == ["https://example.com"], res
        bad = analyze('<a href="#missing">x</a><img src="nope.png"><p id="d"></p><p id="d"></p>', t)
        assert bad["status"] == "fail" and bad["broken_anchors"] == ["#missing"] and bad["duplicate_ids"] == ["d"], bad
    return {"status": "ok", "selftest": "link_check"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file")
    p.add_argument("--probe-external", action="store_true", help="HEAD-request external links (network)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.file or not Path(a.file).is_file():
        result = {"status": "fail", "error": "--file missing or not found"}
    else:
        f = Path(a.file)
        result = analyze(f.read_text(encoding="utf-8", errors="replace"), f.parent)
        if a.probe_external and result["external"]:
            result["probe"] = probe(result["external"])
            if any(not (x["code"] and x["code"] < 400) for x in result["probe"]) and result["status"] == "ok":
                result["status"] = "warn"
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
