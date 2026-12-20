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
    assert run("crop_box.py", "--selftest") == (0, {"status": "ok", "result": [200, 0, 800, 1000]})


def test_json_status_and_square_crop(tmp_path):
    f = tmp_path / "in.toon"
    f.write_text("width: 1920\nheight: 1080\nratio: 1\n", encoding="utf-8")
    code, out = run("crop_box.py", "--input", str(f), "--json")
    assert code == 0 and out["status"] == "ok" and out["result"] == [420, 0, 1080, 1080]


def test_negative_ratio_fails(tmp_path):
    f = tmp_path / "in.json"
    f.write_text('{"width":100,"height":100,"ratio":0}', encoding="utf-8")
    code, out = run("crop_box.py", "--input", str(f), "--json")
    assert code == 1 and out["status"] == "fail"


def test_codec_found_without_kit_tools_folder(tmp_path):
    """Global install: only skills/<name> and the sibling welcome skill exist, no kit tools/ above."""
    import shutil
    skills = Path(__file__).resolve().parents[2]
    for name in ("image-gen", "welcome"):
        shutil.copytree(skills / name, tmp_path / "skills" / name,
                        ignore=shutil.ignore_patterns("tests", "outputs", "__pycache__"))
    script = tmp_path / "skills" / "image-gen" / "scripts" / "crop_box.py"
    f = tmp_path / "in.toon"
    f.write_text("width: 1920\nheight: 1080\nratio: 1\n", encoding="utf-8")
    p = subprocess.run([sys.executable, str(script), "--input", str(f), "--json"], capture_output=True, text=True)
    assert p.returncode == 0 and json.loads(p.stdout)["result"] == [420, 0, 1080, 1080]
