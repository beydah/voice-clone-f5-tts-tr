import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "mix_headroom.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("mix_headroom", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_single_source_keeps_peak(tmp_path):
    f = tmp_path / "m.toon"
    f.write_text("peaks_db[1]: -6\n", encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 0 and out["result"] == -6.0


def test_empty_peaks_fails(tmp_path):
    f = tmp_path / "m.json"
    f.write_text('{"peaks_db": []}', encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 1 and out["status"] == "fail"
