#!/usr/bin/env python3
"""Snapshot row counts from SQLite, CSV and JSON sources.

Use it to capture the facts an artifact will display, then compare them with
the numbers on the page. SQLite is opened read-only (mode=ro). Status warn when
a source is empty or a requested table is missing; fail on unreadable sources.
The snapshot is printed; it is written to a file only with --write (TOON for
.toon paths via the nearest tools/_toon.py, JSON for .json paths).

Usage:
  python data_snapshot.py --sqlite app.db --csv inventory.csv --json-file summary.json --json
  python data_snapshot.py --sqlite app.db --write outputs/snapshot.toon --json
  python data_snapshot.py --selftest --json
"""
import argparse
import csv
import json
import sqlite3
import sys
import tempfile
from pathlib import Path


def _toon():
    """Load the TOON codec: this skill's scripts/, the sibling welcome skill, then a parent kit's tools/."""
    import importlib.util
    here = Path(__file__).resolve().parent
    for cand in (here / "_toon.py", here.parents[1] / "welcome" / "scripts" / "_toon.py",
                 *(d / "tools" / "_toon.py" for d in here.parents)):
        if cand.is_file():
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def write_snapshot(path, snapshot):
    path = Path(path)
    if path.suffix == ".toon":
        T = _toon()
        if T is None:
            raise RuntimeError("tools/_toon.py not found; write a .json path instead")
        path.write_text(T.dumps(snapshot) + "\n", encoding="utf-8")
    else:
        path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")


def snap_sqlite(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
    finally:
        con.close()


def snap_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return {"rows": max(len(rows) - 1, 0), "columns": len(rows[0]) if rows else 0,
            "header": rows[0] if rows else []}


def snap_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"type": "list", "items": len(data)}
    if isinstance(data, dict):
        return {"type": "object", "keys": len(data),
                "lengths": {k: len(v) for k, v in data.items() if isinstance(v, (list, dict))}}
    return {"type": type(data).__name__}


def run(sqlite_paths, csv_paths, json_paths, only_tables=None):
    out = {"sqlite": {}, "csv": {}, "json": {}}
    errors, warns = [], []
    for kind, paths, fn in (("sqlite", sqlite_paths, snap_sqlite), ("csv", csv_paths, snap_csv),
                            ("json", json_paths, snap_json)):
        for p in paths or []:
            if not Path(p).is_file():
                errors.append(f"{kind}: not found: {p}")
                continue
            try:
                out[kind][p] = fn(p)
            except Exception as e:
                errors.append(f"{kind}: {p}: {type(e).__name__}: {e}")
    for p, tables in out["sqlite"].items():
        for t in only_tables or []:
            if t not in tables:
                warns.append(f"table missing in {p}: {t}")
        if not tables:
            warns.append(f"no tables in {p}")
        elif all(n == 0 for n in tables.values()):
            warns.append(f"all tables empty in {p}")
    for p, s in out["csv"].items():
        if s["rows"] == 0:
            warns.append(f"csv has no data rows: {p}")
    status = "fail" if errors else ("warn" if warns else "ok")
    return {"status": status, "snapshot": out, "errors": errors, "warnings": warns}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        db = t / "a.db"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE items (id INTEGER)")
        con.executemany("INSERT INTO items VALUES (?)", [(1,), (2,), (3,)])
        con.commit()
        con.close()
        (t / "a.csv").write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
        (t / "a.json").write_text(json.dumps({"rows": [1, 2], "meta": {"x": 1}}), encoding="utf-8")
        res = run([str(db)], [str(t / "a.csv")], [str(t / "a.json")], ["items"])
        s = res["snapshot"]
        assert res["status"] == "ok", res
        assert s["sqlite"][str(db)]["items"] == 3 and s["csv"][str(t / "a.csv")]["rows"] == 2
        assert s["json"][str(t / "a.json")]["lengths"]["rows"] == 2
        assert run([str(db)], [], [], ["ghost"])["status"] == "warn"
        assert run([str(t / "none.db")], [], [])["status"] == "fail"
    return {"status": "ok", "selftest": "data_snapshot"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sqlite", action="append", help="SQLite file (read-only)")
    p.add_argument("--csv", action="append", help="CSV file with a header row")
    p.add_argument("--json-file", action="append", help="JSON data file")
    p.add_argument("--table", action="append", help="table that must exist in each SQLite file")
    p.add_argument("--write", metavar="PATH", help="write the snapshot to PATH (.toon preferred, .json)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not (a.sqlite or a.csv or a.json_file):
        result = {"status": "fail", "error": "give at least one of --sqlite, --csv, --json-file"}
    else:
        result = run(a.sqlite, a.csv, a.json_file, a.table)
        if a.write and result["status"] != "fail":
            try:
                write_snapshot(a.write, result["snapshot"])
                result["written"] = a.write
            except RuntimeError as e:
                result = {"status": "fail", "error": str(e)}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
