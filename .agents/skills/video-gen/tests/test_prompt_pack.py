import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prompt_pack.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"


def test_limits_reference_is_toon():
    code, out = run("--selftest", "--json")
    assert out["cases"] >= 10 and not out["fails"]


def test_valid_package(tmp_path):
    (tmp_path / "prompts.json").write_text(json.dumps({"scenes": [{"scene": "s01", "model": "veo-3.1", "duration": 8,
                                                        "aspect": "9:16", "prompt": "A student walks across a schoolyard at dawn."}]}))
    code, out = run(tmp_path, "--json")
    assert code == 0 and out["status"] in ("ok", "warn")


def test_missing_package(tmp_path):
    code, out = run(tmp_path, "--json")
    assert code != 0 and out["status"] == "error"
