import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "motion_render.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"


def test_list_formats_contract():
    code, out = run("--list-formats", "--json")
    assert code == 0 and out["status"] == "ok" and "reel" in out["formats"]


def test_scene_template_is_toon_with_placeholders():
    sys.path.insert(0, str(SKILL / "scripts"))
    import motion_render
    html = motion_render.read_data(motion_render.TEMPLATE)["html"]
    for ph in ("__SCENES__", "__SPEC__"):
        assert ph in html


def test_project_without_spec(tmp_path):
    code, out = run(tmp_path, "--json")
    assert code != 0 and out["status"] == "error" and "spec.toon" in out["error"]
