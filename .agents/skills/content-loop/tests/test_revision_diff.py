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
    rc, out = run("revision_diff.py", "--selftest")
    assert rc == 0 and out["status"] == "ok"

def test_detects_added_heading(tmp_path):
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_text("# T\n\nBody text here.\n", encoding="utf-8")
    b.write_text("# T\n\nBody text here.\n\n## FAQ\n\nMore.\n", encoding="utf-8")
    rc, out = run("revision_diff.py", "--old", str(a), "--new", str(b))
    assert rc == 0 and "h2: FAQ" in out["headings_added"]


def test_missing_files_fail(tmp_path):
    rc, out = run("revision_diff.py", "--old", str(tmp_path / "x"), "--new", str(tmp_path / "y"))
    assert rc == 1 and out["status"] == "fail"
