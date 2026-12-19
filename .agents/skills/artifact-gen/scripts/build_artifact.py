#!/usr/bin/env python3
"""Inline local assets into one self-contained HTML file.

Reads an entry HTML file and replaces local references with inline content:
<link rel="stylesheet" href="x.css"> becomes <style>, <script src="x.js">
becomes an inline script, <img src="x.png"> becomes a data: URI. Remote
(http/https/protocol-relative) references are left alone and reported. Missing
local files give status fail. Dry run by default; the output file is written
only with --write.

Usage:
  python build_artifact.py --entry src/index.html --out dist/page.html --json
  python build_artifact.py --entry src/index.html --out dist/page.html --write --json
  python build_artifact.py --paged-build PAGES_DIR --title "x" [--lang en] --out dist/deck.html --write --json
  python build_artifact.py --paged-check dist/deck.html [--pages N] --json
  python build_artifact.py --selftest --json

Paged mode: every *.html fragment in PAGES_DIR (sorted by name) becomes one
<section class="slide"> of templates/paged-artifact.html (first = cover). The
check verifies tokens, footer pips/prev/next, page count, external links with
target, and no unfilled placeholders.
"""
import argparse
import base64
import json
import mimetypes
import re
import sys
import tempfile
from pathlib import Path

LINK = re.compile(r"<link\b[^>]*>", re.I)
SCRIPT = re.compile(r"<script\b([^>]*)\bsrc\s*=\s*([\"'])(.*?)\2([^>]*)>\s*</script>", re.I | re.S)
IMG = re.compile(r"(<img\b[^>]*?\bsrc\s*=\s*)([\"'])(.*?)\2", re.I | re.S)
ATTR = lambda name, tag: (re.search(r"\b" + name + r"\s*=\s*([\"'])(.*?)\1", tag, re.I | re.S) or [None, None, None])[2]


def is_remote(ref):
    return ref.lower().startswith(("http://", "https://", "//", "data:", "#", "mailto:"))


def build(entry, report):
    base = entry.parent
    html = entry.read_text(encoding="utf-8")

    def read(ref, kind):
        path = (base / ref.split("?")[0].split("#")[0]).resolve()
        if not path.is_file():
            report["missing"].append(ref)
            return None
        report["inlined"].append({"ref": ref, "kind": kind, "bytes": path.stat().st_size})
        return path

    def do_link(m):
        tag = m.group(0)
        rel, href = (ATTR("rel", tag) or "").lower(), ATTR("href", tag)
        if "stylesheet" not in rel or not href:
            return tag
        if is_remote(href):
            report["remote"].append(href)
            return tag
        p = read(href, "css")
        return tag if p is None else "<style>\n" + p.read_text(encoding="utf-8").replace("</style", "<\\/style") + "\n</style>"

    def do_script(m):
        src = m.group(3)
        if is_remote(src):
            report["remote"].append(src)
            return m.group(0)
        p = read(src, "js")
        if p is None:
            return m.group(0)
        attrs = (m.group(1) + m.group(4)).strip()
        return "<script" + (" " + attrs if attrs else "") + ">\n" + p.read_text(encoding="utf-8").replace("</script", "<\\/script") + "\n</script>"

    def do_img(m):
        src = m.group(3)
        if is_remote(src):
            if not src.startswith(("data:", "#")):
                report["remote"].append(src)
            return m.group(0)
        p = read(src, "image")
        if p is None:
            return m.group(0)
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return f"{m.group(1)}{m.group(2)}data:{mime};base64,{b64}{m.group(2)}"

    html = LINK.sub(do_link, html)
    html = SCRIPT.sub(do_script, html)
    html = IMG.sub(do_img, html)
    return html


def run(entry, out, write):
    e = Path(entry)
    if not e.is_file():
        return {"status": "fail", "error": f"entry not found: {entry}"}
    report = {"inlined": [], "missing": [], "remote": []}
    html = build(e, report)
    status = "fail" if report["missing"] else ("warn" if report["remote"] else "ok")
    res = {"status": status, "entry": str(e), "output": out, "bytes": len(html.encode("utf-8")),
           "written": False, **report}
    if write and out and status != "fail":
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(html, encoding="utf-8")
        res["written"] = True
    elif write and status == "fail":
        res["error"] = "not written: missing local assets"
    return res


PAGED_SHELL = Path(__file__).resolve().parents[1] / "templates" / "paged-artifact.html"
SLIDE = re.compile(r'<section class="slide"', re.I)
PAGED_TOKENS = ("--bg:#f9fafb", "--card:#fff", "--line:#e5e7eb", "Geist", "Geist+Mono")
PAGED_FOOT = ('id="pips"', 'id="prev"', 'id="next"', 'id="count"')
EXT_LINK = re.compile(r'<a\s[^>]*href="https?://[^"]*"[^>]*>', re.I)


def paged_wrap(fragment, cover=False):
    frag = fragment.strip()
    if frag.startswith('<section class="slide"'):
        return frag
    cls = "wrap cover" if cover else "wrap"
    return f'<section class="slide"><div class="{cls}">\n{frag}\n</div></section>'


def paged_build(pages_dir, title, lang="en", search=""):
    files = sorted(Path(pages_dir).glob("*.html"))
    if not files:
        raise ValueError(f"no .html pages in {pages_dir}")
    slides = "\n".join(paged_wrap(f.read_text(encoding="utf-8"), i == 0) for i, f in enumerate(files))
    html = PAGED_SHELL.read_text(encoding="utf-8")
    html = (html.replace("{{TITLE}}", title).replace("{{LANG}}", lang)
            .replace("{{SEARCH}}", search or title).replace("{{SLIDES}}", slides))
    html = EXT_LINK.sub(lambda m: m.group(0) if "target=" in m.group(0) else m.group(0)[:-1] + ' target="_blank" rel="noopener">', html)
    return html, len(files)


def paged_check(html, pages=None):
    issues = []
    n = len(SLIDE.findall(html))
    if pages and n != pages:
        issues.append(f"page count {n} != {pages}")
    if n < 1:
        issues.append("no slide sections")
    issues += [f"missing token {t}" for t in PAGED_TOKENS if t not in html]
    issues += [f"missing footer {f}" for f in PAGED_FOOT if f not in html]
    if "{{" in html:
        issues.append("unfilled placeholder")
    no_tab = [m.group(0)[:80] for m in EXT_LINK.finditer(html) if "target=" not in m.group(0)]
    if no_tab:
        issues.append(f"{len(no_tab)} external links without target")
    return {"status": "fail" if issues else "ok", "pages": n, "issues": issues}


def paged_selftest():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / "01.html").write_text('<div class="eyebrow"><i></i>X</div><h1>Cover</h1>', encoding="utf-8")
        (p / "02.html").write_text('<h2>Data</h2><a href="https://example.com">k</a>', encoding="utf-8")
        html, n = paged_build(p, "test/x")
        ok = paged_check(html, 2)
        bad = paged_check(html.replace('id="pips"', ""), 3)
    assert ok["status"] == "ok" and n == 2 and "wrap cover" in html, ok
    assert bad["status"] == "fail" and len(bad["issues"]) == 2, bad


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "a.css").write_text("body{color:red}", encoding="utf-8")
        (t / "a.js").write_text("window.x=1;", encoding="utf-8")
        (t / "p.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
        (t / "index.html").write_text(
            '<html><head><link rel="stylesheet" href="a.css"></head><body>'
            '<img src="p.png" alt="p"><script src="a.js"></script></body></html>', encoding="utf-8")
        out = t / "dist" / "out.html"
        res = run(str(t / "index.html"), str(out), True)
        text = out.read_text(encoding="utf-8")
        assert res["status"] == "ok" and res["written"], res
        assert "body{color:red}" in text and "window.x=1;" in text and "data:image/png;base64," in text
        assert 'href="a.css"' not in text and 'src="a.js"' not in text
        (t / "bad.html").write_text('<script src="nope.js"></script>', encoding="utf-8")
        assert run(str(t / "bad.html"), str(t / "o2.html"), True)["status"] == "fail"
        assert not (t / "o2.html").exists()
    paged_selftest()
    return {"status": "ok", "selftest": "build_artifact"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--entry", help="entry HTML file")
    p.add_argument("--out", help="output HTML path")
    p.add_argument("--paged-build", metavar="PAGES_DIR", help="build a paged artifact from page fragments")
    p.add_argument("--paged-check", metavar="FILE", help="verify a paged artifact")
    p.add_argument("--pages", type=int, help="expected page count for --paged-check")
    p.add_argument("--title", default="artifact")
    p.add_argument("--lang", default="en")
    p.add_argument("--write", action="store_true", help="write the output file (default: dry run)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif a.paged_check:
        result = paged_check(Path(a.paged_check).read_text(encoding="utf-8"), a.pages)
    elif a.paged_build:
        html, n = paged_build(a.paged_build, a.title, a.lang)
        result = paged_check(html)
        result["built_pages"] = n
        if a.write and a.out and result["status"] == "ok":
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(html, encoding="utf-8")
            result["written"] = a.out
    elif not a.entry:
        result = {"status": "fail", "error": "--entry is required"}
    elif a.write and not a.out:
        result = {"status": "fail", "error": "--write needs --out"}
    else:
        result = run(a.entry, a.out, a.write)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
