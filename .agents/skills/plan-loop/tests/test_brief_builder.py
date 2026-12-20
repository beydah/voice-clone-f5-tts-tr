import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(name, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout.strip() else {}


def test_selftest_passes():
    code, res = run("brief_builder.py", "--selftest")
    assert code == 0 and res["status"] == "ok", res


def test_json_has_status():
    code, res = run("brief_builder.py", "--json", *ARGS_JSON)
    assert "status" in res and res["status"] in ("ok", "warn", "fail"), res
ARGS_JSON = ["--goal", "g"]


def test_brief_has_template_keys(tmp_path):
    out = tmp_path / "b.toon"
    _, res = run("brief_builder.py", "--json", "--goal", "g", "--scope", "src/a", "--forbid", "src/b",
                 "--tier", "cheap", "--done", "d", "--verify", "pytest", "--write", str(out))
    assert res["status"] == "ok" and out.is_file(), res
    text = out.read_text(encoding="utf-8")
    for key in ("agent:", "tier: cheap", "forbid", "rules", "work_items"):
        assert key in text, key


def test_incomplete_brief_warns():
    _, res = run("brief_builder.py", "--json")
    assert res["status"] == "warn" and "goal" in res["missing"], res
