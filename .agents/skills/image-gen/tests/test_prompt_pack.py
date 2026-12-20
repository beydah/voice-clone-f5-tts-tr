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
    f.write_text(json.dumps({"images": [{"id": "a", "model": "gpt-image", "aspect": "9:16",
                 "prompt": "Wide shot, soft light, editorial photograph."}]}), encoding="utf-8")
    code, out = run("prompt_pack.py", str(f), "--json")
    assert code == 1 and out["status"] == "fail" and any(e["rule"] == "aspect" for e in out["errors"])


def test_unreadable_pack_is_error(tmp_path):
    code, out = run("prompt_pack.py", str(tmp_path / "missing.toon"), "--json")
    assert code == 1 and out["status"] == "error"
