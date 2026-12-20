import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "beat_grid.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("beat_grid", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_toon_input(tmp_path):
    f = tmp_path / "g.toon"
    f.write_text("bpm: 60\nduration: 3\n", encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 0 and out == {"status": "ok", "result": [0.0, 1.0, 2.0]}


def test_invalid_tempo_fails(tmp_path):
    f = tmp_path / "g.json"
    f.write_text('{"bpm": 0, "duration": 3}', encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 1 and out["status"] == "fail"
