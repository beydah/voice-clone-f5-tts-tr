import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
S = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(S / script), *args, "--json"], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    rc, out = run("readability_score.py", "--selftest")
    assert rc == 0 and out["status"] == "ok"

def test_scores_text(tmp_path):
    f = tmp_path / "d.md"
    f.write_text("The cat sat. The dog ran. We like short words. It is fine.", encoding="utf-8")
    rc, out = run("readability_score.py", "--file", str(f))
    assert rc == 0 and out["status"] in ("ok", "warn")


def test_missing_file_fails(tmp_path):
    rc, out = run("readability_score.py", "--file", str(tmp_path / "no.md"))
    assert rc == 1 and out["status"] == "fail"
