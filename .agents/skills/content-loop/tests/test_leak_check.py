import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
S = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(S / script), *args, "--json"], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    rc, out = run("leak_check.py", "--selftest")
    assert rc == 0 and out["status"] == "ok"

def test_detects_placeholder(tmp_path):
    f = tmp_path / "d.md"
    f.write_text("Intro text. TODO fill this [placeholder]", encoding="utf-8")
    rc, out = run("leak_check.py", "--file", str(f))
    assert out["status"] == "fail" and out["total_hits"] >= 1


def test_no_file_fails():
    rc, out = run("leak_check.py")
    assert rc == 1 and out["status"] == "fail"
