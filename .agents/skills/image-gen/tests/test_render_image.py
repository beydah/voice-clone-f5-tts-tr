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
    code, out = run("render_image.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_list_presets_json():
    code, out = run("render_image.py", "--list-presets", "--json")
    assert code == 0 and out["status"] == "ok" and out["presets"]["og"] == {"width": 1200, "height": 630, "use": "Open Graph link preview"}
    assert out["presets"]["github_social"]["width"] == 1280 and out["presets"]["github_social"]["height"] == 640
    assert out["presets"]["poster"]["width"] == 1080 and out["presets"]["poster"]["height"] == 1528


def test_toon_template_unfilled_placeholder_errors(tmp_path):
    tpl = SCRIPTS.parent / "templates" / "og-image.toon"
    v = tmp_path / "vars.toon"
    v.write_text("title: Hello\n", encoding="utf-8")
    code, out = run("render_image.py", "--template", str(tpl), "--vars", str(v), "--preset", "og",
                    "--out", str(tmp_path / "x.png"), "--json")
    assert code == 1 and out["status"] == "error" and "unfilled placeholders" in out["error"]


def test_unknown_preset_errors(tmp_path):
    code, out = run("render_image.py", "--engine", "pillow", "--preset", "nope", "--out", str(tmp_path / "x.png"), "--json")
    assert code == 1 and out["status"] == "error"
