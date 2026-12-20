import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args, "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)

import sqlite3


def test_selftest():
    code, out = run("data_snapshot.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_sqlite_counts_written_as_toon(tmp_path):
    db = tmp_path / "app.db"
    con = sqlite3.connect(db)
    con.execute("create table users(id int)")
    con.executemany("insert into users values (?)", [(1,), (2,), (3,)])
    con.commit()
    con.close()
    target = tmp_path / "snap.toon"
    code, out = run("data_snapshot.py", "--sqlite", str(db), "--write", str(target))
    assert code == 0 and out["status"] == "ok"
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
    import _toon
    snap = _toon.loads(target.read_text(encoding="utf-8"))
    assert "3" in json.dumps(snap)


def test_no_source_fails():
    code, out = run("data_snapshot.py")
    assert code == 1 and out["status"] == "fail"
