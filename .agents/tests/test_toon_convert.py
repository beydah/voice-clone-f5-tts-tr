"""Static tests for tools/toon_convert.py (md-flow, to-toon, check)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import _toon  # noqa: E402

CONVERT = ROOT / "tools" / "toon_convert.py"


def test_convert_md_flow_and_check(tmp_path):
    md = tmp_path / "demo.md"
    md.write_text("---\nname: demo\ndescription: Demo flow.\nskills: [sup]\n---\n# demo\n\n## Purpose\nDo it.\n\n"
                  "## Steps\n1. Run `python tools/tools_audit.py --json`.\n2. Ask the user to approve.\n\n"
                  "## Outputs\n- report\n\n## Done criteria\n- [ ] done\n", encoding="utf-8")
    out = tmp_path / "demo.toon"
    r = subprocess.run([sys.executable, str(CONVERT), "md-flow", str(md), "--out", str(out), "--json"],
                       capture_output=True, text=True)
    assert json.loads(r.stdout)["status"] == "ok"
    flow = _toon.load(out)
    assert flow["name"] == "demo" and flow["skills"] == ["sup"]
    assert [(s["kind"], s["auto"]) for s in flow["steps"]] == [("tool", True), ("approval", False)]
    r = subprocess.run([sys.executable, str(CONVERT), "check", str(out), "--json"], capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["status"] == "ok"


def test_convert_json_round_trip(tmp_path):
    src = tmp_path / "x.json"
    src.write_text(json.dumps({"a": [{"b": 1}, {"b": 2}]}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(CONVERT), "to-toon", str(src)], capture_output=True, text=True)
    assert r.stdout.strip() == "a[2]{b}:\n  1\n  2"
