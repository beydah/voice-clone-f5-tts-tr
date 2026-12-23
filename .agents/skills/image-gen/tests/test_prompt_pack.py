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
    code, out = run("prompt_pack.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_template_pack_validates():
    code, out = run("prompt_pack.py", str(SCRIPTS.parent / "templates" / "prompt-pack.toon"), "--json")
    assert code == 0 and out["status"] in ("ok", "warn")


def test_aspect_rule_from_toon_limits(tmp_path):
    f = tmp_path / "pack.json"
    f.write_text(json.dumps({"images": [{"id": "a", "model": "gpt-image", "aspect": "4:1",
                 "prompt": "Wide shot, soft light, editorial photograph."}]}), encoding="utf-8")
    code, out = run("prompt_pack.py", str(f), "--json")
    assert code == 1 and out["status"] == "fail" and any(e["rule"] == "aspect" for e in out["errors"])


def test_unreadable_pack_is_error(tmp_path):
    code, out = run("prompt_pack.py", str(tmp_path / "missing.toon"), "--json")
    assert code == 1 and out["status"] == "error"


def _pack(tmp_path, **image):
    f = tmp_path / "t.json"
    base = {"id": "a", "aspect": "1:1", "prompt": "Product shot of a blue mug, studio background, soft key light, 50 mm lens, photo style, clean"}
    f.write_text(json.dumps({"images": [{**base, **image}]}), encoding="utf-8")
    return run("prompt_pack.py", str(f), "--json")


def test_transparent_needs_a_model_with_real_alpha(tmp_path):
    code, out = _pack(tmp_path, model="nano-banana-3", transparent=True)
    assert not [e for e in out["errors"] if e["rule"] == "alpha"]
    code, out = _pack(tmp_path, model="nano-banana-pro", transparent=True)
    assert code == 1 and [e["rule"] for e in out["errors"]] == ["alpha"]


def test_transparent_prompt_must_not_describe_a_checkerboard(tmp_path):
    code, out = _pack(tmp_path, model="gpt-image", transparent=True, prompt="A mug on a checkerboard background, studio light, 50 mm lens, photo style")
    assert "checkerboard" in [w["rule"] for w in out["warnings"]]


def test_gpt_image_takes_feed_and_story_ratios(tmp_path):
    for aspect in ("4:5", "9:16"):
        code, out = _pack(tmp_path, model="gpt-image", aspect=aspect)
        assert not [e for e in out["errors"] if e["rule"] == "aspect"]
