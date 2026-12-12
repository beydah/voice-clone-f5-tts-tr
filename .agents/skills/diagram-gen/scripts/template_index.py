#!/usr/bin/env python3
"""List the diagram-gen templates: standalone files and the example cards inside each gallery.

Usage:
  python3 scripts/template_index.py [--json] [--group NAME] [--selftest]

A gallery is an HTML file whose cards are <section ... id="example-..."> elements; each card
embeds one complete standalone diagram (iframe srcdoc). Link to a card as gallery.html#id.
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CARD = re.compile(r'<section class="card" id="([A-Za-z0-9_-]+)"')


def build_index(root):
    groups = {}
    for f in sorted(Path(root).glob("*.html")):
        ids = CARD.findall(f.read_text(encoding="utf-8", errors="ignore"))
        groups[f.stem] = {"file": f.name, "kind": "gallery" if ids else "template", "examples": ids}
    return groups


def run(root):
    root = Path(root)
    if not root.is_dir():
        return {"status": "error", "error": f"templates dir not found: {root}"}
    g = build_index(root)
    return {"status": "ok", "root": str(root), "groups": g,
            "total_files": len(g), "total_examples": sum(len(x["examples"]) for x in g.values())}


def selftest():
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "gallery-x.html").write_text(
            '<section class="card" id="example-bar"></section><section class="card" id="example-line"></section>')
        (Path(t) / "template.html").write_text("<html></html>")
        r = run(t)
        ok = (r["status"] == "ok" and r["total_files"] == 2 and r["total_examples"] == 2
              and r["groups"]["template"]["kind"] == "template")
    return {"status": "ok" if ok else "error", "selftest": True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--group", help="only this template file stem, e.g. gallery-charts")
    ap.add_argument("--root", default=str(SKILL_DIR / "templates"))
    ap.add_argument("--selftest", action="store_true", help="offline self-test")
    a = ap.parse_args(argv)
    res = selftest() if a.selftest else run(a.root)
    if a.group and res.get("status") == "ok" and not a.selftest:
        res["groups"] = {k: v for k, v in res["groups"].items() if k == a.group}
        if not res["groups"]:
            res = {"status": "error", "error": f"unknown group {a.group}"}
    if a.json or a.selftest:
        print(json.dumps(res, indent=2))
    elif res["status"] == "ok":
        for k, v in res["groups"].items():
            print(f"{v['file']}: {v['kind']}, {len(v['examples'])} examples")
    else:
        print(res["error"], file=sys.stderr)
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
