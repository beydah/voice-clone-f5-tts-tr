import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "audio_compose.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("audio_compose", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_template_specs_are_valid():
    mod = load()
    for name in ("spec.toon", "spec-example-promo-50s.toon"):
        assert mod.validate_spec(mod.read_data(SKILL / "templates" / name)) == []


def test_bad_spec_reports_error_status(tmp_path):
    bad = tmp_path / "bad.toon"
    bad.write_text("duration: 10\nbpm: 300\nprogression[1]: IX\n", encoding="utf-8")
    code, out = run(bad, "--out", tmp_path / "x.wav", "--json")
    assert code == 1 and out["status"] == "error"
    assert any("bpm" in e for e in out["errors"]) and any("IX" in e for e in out["errors"])
