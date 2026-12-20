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
    code, out = run("link_check.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_valid_anchor_ok(tmp_path):
    f = tmp_path / "p.html"
    f.write_text('<a href="#s1">go</a><section id="s1"></section>', encoding="utf-8")
    code, out = run("link_check.py", "--file", str(f))
    assert code == 0 and out["status"] == "ok"


def test_broken_anchor_and_file_fail(tmp_path):
    f = tmp_path / "p.html"
    f.write_text('<a href="#missing">x</a><img src="nope.png">', encoding="utf-8")
    code, out = run("link_check.py", "--file", str(f))
    assert code == 1 and out["status"] == "fail"
    assert "#missing" in out["broken_anchors"] and "nope.png" in out["missing_local_files"]
