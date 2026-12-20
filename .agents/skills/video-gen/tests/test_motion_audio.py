import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "motion_audio.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"


def test_catalog_contract():
    code, out = run("--json")
    assert out["status"] == "ok" and len(out["sfx"]) == 16


def test_render_template_cues(tmp_path):
    pytest.importorskip("numpy", reason="audio synthesis needs numpy")
    cues = tmp_path / "cues.toon"
    text = (SKILL / "templates" / "cues.toon").read_text(encoding="utf-8")
    head = text.split("sfx[")[0].replace("duration: 15", "duration: 2")
    cues.write_text(head + "sfx[1]{t,type}:\n  0.2,pop\n", encoding="utf-8")
    code, out = run(cues, "--out", "a.wav", "--json")
    assert code == 0 and out["status"] == "ok" and (tmp_path / "a.wav").stat().st_size > 1000


def test_invalid_cues(tmp_path):
    bad = tmp_path / "cues.toon"
    bad.write_text("duration: -1\nmood: nope\n", encoding="utf-8")
    code, out = run(bad, "--out", "a.wav", "--json")
    assert code != 0 and out["status"] == "error"
