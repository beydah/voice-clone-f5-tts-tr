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
    code, res = run("plan_lint.py", "--selftest")
    assert code == 0 and res["status"] == "ok", res


def test_json_has_status():
    code, res = run("plan_lint.py", "--json", *ARGS_JSON)
    assert "status" in res and res["status"] in ("ok", "warn", "fail"), res
ARGS_JSON = ["--file", "no-such-plan.toon"]


def test_template_plan_has_all_sections(tmp_path):
    f = tmp_path / "p.toon"
    f.write_text((SCRIPTS.parent / "templates" / "implementation-plan.toon").read_text(encoding="utf-8"), encoding="utf-8")
    _, res = run("plan_lint.py", "--json", "--file", str(f))
    assert res["failures"] == [] and "unresolved placeholders" in res["warnings"], res


def test_secret_fails(tmp_path):
    f = tmp_path / "p.toon"
    f.write_text('title: t\nrole: r\napi_key: "abcdef123456"\n', encoding="utf-8")
    code, res = run("plan_lint.py", "--json", "--file", str(f))
    assert code == 1 and res["status"] == "fail", res
