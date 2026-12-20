import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "edit_footage.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"


def test_status_field_on_karaoke(tmp_path):
    code, out = run("karaoke", SKILL / "templates" / "karaoke-spec.toon", "--out", tmp_path / "k.ass", "--json")
    assert "status" in out


def test_karaoke_from_toon_template(tmp_path):
    out_file = tmp_path / "k.ass"
    code, out = run("karaoke", SKILL / "templates" / "karaoke-spec.toon", "--out", out_file, "--json")
    assert code == 0 and out["status"] == "ok"
    assert "[Events]" in out_file.read_text(encoding="utf-8")


def test_missing_spec(tmp_path):
    code, out = run("karaoke", tmp_path / "none.toon", "--out", tmp_path / "k.ass", "--json")
    assert code != 0 and out["status"] == "error"
