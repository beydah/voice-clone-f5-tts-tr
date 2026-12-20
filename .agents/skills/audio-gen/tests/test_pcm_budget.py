import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "pcm_budget.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("pcm_budget", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_mono_24bit(tmp_path):
    f = tmp_path / "p.toon"
    f.write_text("duration: 2\nchannels: 1\nbits: 24\nsample_rate: 48000\n", encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 0 and out["result"] == 288000


def test_bad_bit_depth_fails(tmp_path):
    f = tmp_path / "p.toon"
    f.write_text("duration: 2\nchannels: 1\nbits: 12\nsample_rate: 48000\n", encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 1 and out["status"] == "fail"
