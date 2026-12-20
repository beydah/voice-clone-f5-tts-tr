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


def test_selftest():
    code, out = run("build_artifact.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_inlines_css(tmp_path):
    (tmp_path / "a.css").write_text("body{color:red}", encoding="utf-8")
    (tmp_path / "in.html").write_text('<html><head><link rel="stylesheet" href="a.css"></head><body><h1>x</h1></body></html>', encoding="utf-8")
    out_file = tmp_path / "out.html"
    code, out = run("build_artifact.py", "--entry", str(tmp_path / "in.html"), "--out", str(out_file), "--write")
    assert code == 0 and out["status"] in ("ok", "warn")
    assert "color:red" in out_file.read_text(encoding="utf-8")


def test_dry_run_writes_nothing(tmp_path):
    (tmp_path / "in.html").write_text("<html><body><h1>x</h1></body></html>", encoding="utf-8")
    run("build_artifact.py", "--entry", str(tmp_path / "in.html"), "--out", str(tmp_path / "o.html"))
    assert not (tmp_path / "o.html").exists()


def test_missing_entry_fails(tmp_path):
    code, out = run("build_artifact.py", "--entry", str(tmp_path / "nope.html"), "--out", str(tmp_path / "o.html"))
    assert code == 1 and out["status"] == "fail"
