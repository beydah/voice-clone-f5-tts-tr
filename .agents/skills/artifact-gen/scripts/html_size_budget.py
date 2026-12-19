#!/usr/bin/env python3
"""Check a single-file HTML artifact against a size and self-containment budget.

Reports total bytes, bytes in inline <style>, inline <script> and data: URIs,
and lists external requests (src/href/url() pointing to http(s) or //). Status
fail when over --max-bytes or when external requests exceed --max-external;
warn above 80 percent of the byte budget. Read-only.

Usage:
  python html_size_budget.py --file page.html --max-bytes 600000 --max-external 0 --json
  python html_size_budget.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

STYLE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.I | re.S)
SCRIPT = re.compile(r"<script\b[^>]*>(.*?)</script>", re.I | re.S)
DATA_URI = re.compile(r"data:[a-z0-9.+/-]+;base64,[A-Za-z0-9+/=]+", re.I)
EXT_ATTR = re.compile(r"\b(?:src|href)\s*=\s*[\"']((?:https?:)?//[^\"']+)[\"']", re.I)
EXT_URL = re.compile(r"url\(\s*[\"']?((?:https?:)?//[^)\"']+)", re.I)


def analyze(html, max_bytes, max_external):
    total = len(html.encode("utf-8"))
    style = sum(len(s.encode("utf-8")) for s in STYLE.findall(html))
    script = sum(len(s.encode("utf-8")) for s in SCRIPT.findall(html))
    data = sum(len(d) for d in DATA_URI.findall(html))
    # anchors that merely link out are navigation, not requests: only count resource tags
    resources = [u for m in re.finditer(r"<(link|script|img|iframe|source|video|audio)\b[^>]*>", html, re.I)
                 for u in EXT_ATTR.findall(m.group(0))]
    resources += EXT_URL.findall(html)
    flags = []
    status = "ok"
    if total > max_bytes:
        status, flags = "fail", ["over_budget"]
    elif total > 0.8 * max_bytes:
        status, flags = "warn", ["over_80_percent_of_budget"]
    if len(resources) > max_external:
        status = "fail"
        flags.append("external_requests")
    return {"status": status, "bytes": total, "max_bytes": max_bytes,
            "budget_used_pct": round(100 * total / max_bytes, 1) if max_bytes else None,
            "breakdown": {"style": style, "script": script, "data_uri": data},
            "external_requests": sorted(set(resources)), "flags": flags}


def selftest():
    ok = "<html><style>a{}</style><script>var x=1;</script><a href='https://example.com'>x</a></html>"
    res = analyze(ok, 10000, 0)
    assert res["status"] == "ok" and res["external_requests"] == [], res
    ext = "<html><script src='https://cdn.example.com/x.js'></script></html>"
    assert "external_requests" in analyze(ext, 10000, 0)["flags"]
    assert analyze("x" * 500, 100, 0)["status"] == "fail"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.html"
        f.write_text(ok, encoding="utf-8")
        assert analyze(f.read_text(encoding="utf-8"), 10000, 0)["bytes"] == len(ok)
    return {"status": "ok", "selftest": "html_size_budget"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file")
    p.add_argument("--max-bytes", type=int, default=600000)
    p.add_argument("--max-external", type=int, default=0, help="allowed external resource requests")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.file or not Path(a.file).is_file():
        result = {"status": "fail", "error": "--file missing or not found"}
    else:
        result = analyze(Path(a.file).read_text(encoding="utf-8", errors="replace"),
                         a.max_bytes, a.max_external)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
