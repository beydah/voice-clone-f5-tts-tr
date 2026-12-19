#!/usr/bin/env python3
"""Create a new incident note from templates/incident.toon (dry run unless --write).

File name: <dir>/YYMMDD_<slug>.toon; an existing file is never overwritten (-2, -3 suffixes).
Usage:
  python incident_new.py "Site returns 502" --system web --dir docs/incidents --write --json
  python incident_new.py --selftest --json
"""
import argparse
import json
import re
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "incident.toon"


def slugify(title: str) -> str:
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:60] or "incident"


def plan(title: str, base: Path, system: str = "", day: date | None = None, template: Path = TEMPLATE):
    day = day or date.today()
    stem = f"{day:%y%m%d}_{slugify(title)}"
    path, n = base / f"{stem}.toon", 2
    while path.exists():
        path, n = base / f"{stem}-{n}.toon", n + 1
    body = template.read_text(encoding="utf-8")
    values = dict(title=title, date=day.isoformat(), system=system or "-", status="open")
    body = re.sub(r'"\{\{(title|date|system|status)\}\}"',
                  lambda m: json.dumps(values[m[1]], ensure_ascii=False), body)
    return path, body


def selftest() -> dict:
    with tempfile.TemporaryDirectory() as t:
        p1, body = plan("Disk full on app server!", Path(t), "linux", date(2026, 1, 2))
        p1.write_text(body, encoding="utf-8")
        p2, _ = plan("Disk full on app server!", Path(t), "linux", date(2026, 1, 2))
    ok = p1.name == "260102_disk-full-on-app-server.toon" and p2.name.endswith("-2.toon") and "{{" not in body
    return {"status": "ok" if ok else "fail"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("title", nargs="?")
    ap.add_argument("--dir", type=Path, default=Path("docs/incidents"), help="incident folder")
    ap.add_argument("--system", default="", help="affected system, e.g. web, db, dns, queue")
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    ap.add_argument("--write", action="store_true", help="create the file (default: dry run)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.title:
        res = {"status": "error", "error": "title is required"}
    else:
        try:
            day = date.fromisoformat(a.date) if a.date else None
            path, body = plan(a.title, a.dir, a.system, day)
            if a.write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            res = {"status": "ok", "path": path.as_posix(), "written": a.write}
        except (OSError, ValueError) as e:
            res = {"status": "error", "error": str(e)}
    print(json.dumps(res, indent=2) if a.json else f"{res['status']}: {res.get('path', res.get('error', ''))}")
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
