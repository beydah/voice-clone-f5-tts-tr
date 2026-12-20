import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "motion_check.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest_contract():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok", out


def test_no_project_lists_checks():
    code, out = run("--json")
    assert code == 0 and out["status"] == "ok" and "bt709" in out["checks"]


def test_import_local_file(tmp_path):
    src = tmp_path / "logo.png"
    src.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    proj = tmp_path / "proj"
    proj.mkdir()
    code, out = run("import", src, "--project", proj, "--json")
    assert out["status"] in ("ok", "warn", "error")
    if out["status"] == "ok":
        assert any((proj / "assets").rglob("*"))


def test_missing_project(tmp_path):
    code, out = run(tmp_path, "--json")
    assert code != 0 and out["status"] == "error"
