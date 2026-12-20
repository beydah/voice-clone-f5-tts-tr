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
    code, res = run("subagent_scope_check.py", "--selftest")
    assert code == 0 and res["status"] == "ok", res


def test_json_has_status():
    code, res = run("subagent_scope_check.py", "--json", *ARGS_JSON)
    assert "status" in res and res["status"] in ("ok", "warn", "fail"), res
ARGS_JSON = ["--allowed", "src/*", "--changed", "src/a.py"]


def test_in_scope_passes():
    code, res = run("subagent_scope_check.py", "--json", "--allowed", "src/*", "--changed", "src/a.py")
    assert code == 0 and res["status"] == "ok" and res["violations"] == [], res


def test_forbidden_path_fails():
    code, res = run("subagent_scope_check.py", "--json", "--allowed", "src/*", "--forbidden", "src/b/*",
                    "--changed", "src/b/x.py")
    assert code == 1 and res["violations"] == ["src/b/x.py"], res
