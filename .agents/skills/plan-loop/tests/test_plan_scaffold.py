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
    code, res = run("plan_scaffold.py", "--selftest")
    assert code == 0 and res["status"] == "ok", res


def test_json_has_status():
    code, res = run("plan_scaffold.py", "--json", *ARGS_JSON)
    assert "status" in res and res["status"] in ("ok", "warn", "fail"), res
ARGS_JSON = ["--title", "x", "--role", "r", "--date", "2026-01-01", "--out-dir", "."]


def test_writes_toon_plan_that_lints(tmp_path):
    code, res = run("plan_scaffold.py", "--json", "--title", "Add Retry", "--role", "r - why",
                    "--date", "2026-01-02", "--out-dir", str(tmp_path), "--write")
    path = Path(res["path"])
    assert code == 0 and path.suffix == ".toon" and path.is_file(), res
    code, lint = run("plan_lint.py", "--json", "--file", str(path))
    assert not lint["failures"], lint


def test_refuses_overwrite(tmp_path):
    args = ["--json", "--title", "t", "--role", "r", "--date", "2026-01-02", "--out-dir", str(tmp_path), "--write"]
    run("plan_scaffold.py", *args)
    _, res = run("plan_scaffold.py", *args)
    assert res["status"] == "warn", res
