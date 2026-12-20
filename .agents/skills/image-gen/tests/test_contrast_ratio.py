import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    code, out = run("contrast_ratio.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_same_colour_is_one(tmp_path):
    f = tmp_path / "in.toon"
    f.write_text('foreground: "#777777"\nbackground: "#777777"\n', encoding="utf-8")
    code, out = run("contrast_ratio.py", "--input", str(f), "--json")
    assert code == 0 and out["status"] == "ok" and abs(float(out["result"]) - 1.0) < 0.01


def test_bad_hex_fails(tmp_path):
    f = tmp_path / "in.json"
    f.write_text('{"foreground":"red","background":"#000000"}', encoding="utf-8")
    code, out = run("contrast_ratio.py", "--input", str(f), "--json")
    assert code == 1 and out["status"] == "fail"
