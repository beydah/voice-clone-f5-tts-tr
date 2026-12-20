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
    rc, out = run("keyword_density.py", "--selftest")
    assert rc == 0 and out["status"] == "ok"

def test_counts_keyword(tmp_path):
    f = tmp_path / "d.md"
    f.write_text("solar panels are useful. " * 10 + "other words here " * 50, encoding="utf-8")
    rc, out = run("keyword_density.py", "--file", str(f), "--keyword", "solar panels", "--max", "50")
    assert rc == 0 and out["status"] in ("ok", "warn") and out["total_words"] > 0


def test_missing_file_fails(tmp_path):
    rc, out = run("keyword_density.py", "--file", str(tmp_path / "no.md"), "--keyword", "x")
    assert rc == 1 and out["status"] == "fail"
