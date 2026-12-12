#!/usr/bin/env python3
"""List the diagram-design templates grouped by folder and variant.

Usage:
  python3 scripts/template_index.py [--json] [--group NAME] [--selftest]
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
VARIANT = re.compile(r"-(dark|full|terminal|animated)$")


def build_index(root):
    groups = {}
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        types = {}
        for f in sorted(d.glob("*.html")):
            m = VARIANT.search(f.stem)
            base = f.stem[: m.start()] if m else f.stem
            types.setdefault(base, []).append(f.name)
        groups[d.name] = {"files": sum(len(v) for v in types.values()), "types": types}
    return groups


def run(root):
    root = Path(root)
    if not root.is_dir():
        return {"status": "error", "error": f"templates dir not found: {root}"}
    g = build_index(root)
    return {"status": "ok", "root": str(root), "groups": g,
            "total_files": sum(x["files"] for x in g.values())}


def selftest():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "charts"
        d.mkdir()
        for n in ("example-bar.html", "example-bar-dark.html", "example-line.html"):
            (d / n).write_text("<html></html>")
        r = run(t)
        ok = r["status"] == "ok" and r["total_files"] == 3 and len(r["groups"]["charts"]["types"]["example-bar"]) == 2
    return {"status": "ok" if ok else "error", "selftest": True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--group", help="only this templates subfolder")
    ap.add_argument("--root", default=str(SKILL_DIR / "templates"))
    ap.add_argument("--selftest", action="store_true", help="offline self-test")
    a = ap.parse_args(argv)
    res = selftest() if a.selftest else run(a.root)
    if a.group and res.get("status") == "ok":
        res["groups"] = {k: v for k, v in res["groups"].items() if k == a.group}
        if not res["groups"]:
            res = {"status": "error", "error": f"unknown group {a.group}"}
    if a.json or a.selftest:
        print(json.dumps(res, indent=2))
    elif res["status"] == "ok":
        for k, v in res["groups"].items():
            print(f"{k}: {v['files']} files, {len(v['types'])} types")
    else:
        print(res["error"], file=sys.stderr)
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
