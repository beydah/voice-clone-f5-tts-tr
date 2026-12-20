import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args, "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    code, out = run("artifact_diff.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_identical_builds_ok(tmp_path):
    a = tmp_path / "a.html"
    a.write_text('<h1 id="t">Total 42</h1>', encoding="utf-8")
    code, out = run("artifact_diff.py", "--old", str(a), "--new", str(a))
    assert out["status"] == "ok" and out["size_change_pct"] == 0


def test_removed_id_warns(tmp_path):
    a, b = tmp_path / "a.html", tmp_path / "b.html"
    a.write_text('<h1 id="t">Total 42</h1><p id="gone">x</p>', encoding="utf-8")
    b.write_text('<h1 id="t">Total 43</h1>', encoding="utf-8")
    code, out = run("artifact_diff.py", "--old", str(a), "--new", str(b))
    assert out["status"] == "warn" and "gone" in out["ids_removed"]
