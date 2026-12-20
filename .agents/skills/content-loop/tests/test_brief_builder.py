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
    rc, out = run("brief_builder.py", "--selftest")
    assert rc == 0 and out["status"] == "ok"

def test_builds_brief_with_keywords(tmp_path):
    rc, out = run("brief_builder.py", "--title", "Topic X", "--keyword", "k1", "--source", "https://a.example|claim")
    assert rc == 0 and out["status"] in ("ok", "warn")
    assert "Topic X" in json.dumps(out)


def test_write_creates_toon(tmp_path):
    dest = tmp_path / "brief.toon"
    rc, out = run("brief_builder.py", "--title", "T", "--keyword", "k", "--source", "u|c", "--write", str(dest))
    assert rc == 0 and dest.is_file() and "title" in dest.read_text(encoding="utf-8")


def test_missing_title_fails():
    rc, out = run("brief_builder.py")
    assert rc == 1 and out["status"] == "fail"
