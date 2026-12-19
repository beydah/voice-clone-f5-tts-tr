#!/usr/bin/env python3
"""Render findings.json into one self-contained HTML report (one section per site).

Per site: metric cards (pages, LCP p75, TTFB p75, weight p75), findings table (severity, what,
where, evidence) and a numbered action list. Screenshots referenced as evidence are embedded as
base64 JPEG (Pillow optional, used to shrink them); the file stays under --max-mb by dropping
images when needed. Light theme, system fonts; brand tokens can come from LOCAL.md via --css.

Usage:
  python report_html.py --findings outputs/YYMMDD/findings.json --out outputs/YYMMDD/report.html [--title "Site check-up"] --json
  python report_html.py --selftest --json
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import sys
import tempfile
from pathlib import Path

CSS = """:root{--bg:#f9fafb;--card:#fff;--line:#e5e7eb;--ink:#111827;--mute:#6b7280;--ro:#be123c;--am:#b45309;--bl:#1d4ed8;--em:#047857}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px}h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:32px 0 12px}
.eyebrow{font:500 12px ui-monospace,Consolas,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.card b{display:block;font-size:22px}table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;margin-top:12px}
th,td{text-align:left;padding:8px 10px;border-top:1px solid var(--line);vertical-align:top;font-size:14px}th{font-weight:600;background:#f3f4f6}
.b{display:inline-block;padding:1px 8px;border-radius:999px;font:500 12px ui-monospace,monospace}.critical{background:#fff1f2;color:var(--ro)}
.high{background:#fffbeb;color:var(--am)}.medium{background:#eff6ff;color:var(--bl)}.low{background:#ecfdf5;color:var(--em)}
img{max-width:220px;border:1px solid var(--line);border-radius:6px;margin:2px}ol li{margin:4px 0}small{color:var(--mute)}"""


def embed(path: Path, quality: int = 55) -> str | None:
    if not path.is_file():
        return None
    data = path.read_bytes()
    try:
        from PIL import Image  # optional
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((640, 1400))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality)
        data = buf.getvalue()
    except Exception:  # noqa: BLE001 - Pillow missing or unreadable image: embed as is
        pass
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()


def render(data: dict, title: str, base: Path, images: bool = True, css: str = "") -> str:
    e = html.escape
    out = [f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
           f"<title>{e(title)}</title><style>{CSS}{css}</style></head><body><main>",
           f"<div class=eyebrow>Site check-up &middot; {e(data.get('generated', ''))}</div><h1>{e(title)}</h1>"]
    tot = data.get("totals", {})
    out.append("<div class=cards>" + "".join(f"<div class=card><span class='b {s}'>{s}</span><b>{tot.get(s, 0)}</b></div>"
                                              for s in ("critical", "high", "medium", "low")) + "</div>")
    for site, s in data.get("sites", {}).items():
        m = s.get("metrics", {})
        fmt = lambda v, d=1000, u=" s": "-" if v is None else f"{v / d:.1f}{u}"  # noqa: E731
        out.append(f"<h2>{e(site)}</h2><div class=cards><div class=card>Pages<b>{m.get('pages', 0)}</b></div>"
                   f"<div class=card>LCP p75<b>{fmt(m.get('lcp_p75_ms'))}</b></div><div class=card>TTFB p75<b>{fmt(m.get('ttfb_p75_ms'))}</b></div>"
                   f"<div class=card>Weight p75<b>{fmt(m.get('weight_p75_kb'), 1024, ' MB')}</b></div></div>")
        if not s.get("findings"):
            out.append("<p>No problems found.</p>")
            continue
        out.append("<table><tr><th>Severity</th><th>Problem</th><th>Where</th><th>Evidence</th></tr>")
        for f in s["findings"]:
            pages = "<br>".join(f"<a href='{e(u)}'>{e(u)}</a>" for u in f["pages"][:5]) + (f"<br><small>+{len(f['pages']) - 5} more</small>" if len(f["pages"]) > 5 else "")
            msgs = "<br>".join(e(x) for x in f.get("messages", [])[:3] + f.get("detail", [])[:4])
            imgs = ""
            if images:
                imgs = "".join(f"<img alt='evidence' src='{src}'>" for src in (embed(base / p) for p in f.get("evidence", [])[:2]) if src)
            out.append(f"<tr><td><span class='b {f['sev']}'>{f['sev']}</span></td><td><b>{e(f['title'])}</b><br><small>{msgs}</small></td>"
                       f"<td>{pages}</td><td>{imgs or '<small>-</small>'}</td></tr>")
        out.append("</table><h3>Action items</h3><ol>" + "".join(f"<li>{e(a)}</li>" for a in s.get("actions", [])) + "</ol>")
    out.append("</main></body></html>")
    return "".join(out)


def build(findings: Path, out: Path, title: str, max_mb: float = 14, css: str = "") -> dict:
    data = json.loads(findings.read_text(encoding="utf-8"))
    doc = render(data, title, findings.parent, True, css)
    dropped = False
    if len(doc.encode()) > max_mb * 1024 * 1024:
        doc, dropped = render(data, title, findings.parent, False, css), True
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return {"status": "ok", "output": str(out), "bytes": len(doc.encode()), "images_dropped": dropped, "sites": len(data.get("sites", {}))}


def selftest() -> dict:
    data = {"generated": "2026-01-01", "totals": {"high": 1}, "sites": {"a": {"metrics": {"pages": 2, "lcp_p75_ms": 2600},
            "findings": [{"sev": "high", "title": "Horizontal <scroll>", "pages": ["https://a.test/"], "messages": ["x"], "detail": [], "evidence": ["missing.jpg"]}],
            "actions": ["Fix it"]}}}
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "findings.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        res = build(p, Path(t) / "r.html", "Test")
        doc = (Path(t) / "r.html").read_text(encoding="utf-8")
    ok = res["status"] == "ok" and "Horizontal &lt;scroll&gt;" in doc and "2.6 s" in doc and doc.startswith("<!DOCTYPE html>")
    return {"status": "ok" if ok else "fail"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--findings", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--title", default="Site check-up")
    ap.add_argument("--css", type=Path, help="extra CSS file (brand tokens)")
    ap.add_argument("--max-mb", type=float, default=14)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not (a.findings and a.out):
        res = {"status": "error", "error": "--findings and --out are required"}
    else:
        try:
            res = build(a.findings, a.out, a.title, a.max_mb, a.css.read_text(encoding="utf-8") if a.css else "")
        except (OSError, ValueError) as e:
            res = {"status": "error", "error": str(e)}
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
