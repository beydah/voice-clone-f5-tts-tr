"""Static tests for tools/flow_lint.py."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
ROOT = Path(__file__).resolve().parents[1]
LINT = ROOT / "tools" / "flow_lint.py"
RUN = ROOT / "tools" / "flow_run.py"


def cli(tool, *args):
    r = subprocess.run([sys.executable, str(tool), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def kit(tmp_path, flow_text):
    """Minimal kit: tools (copied), one skill, one role, one flow."""
    shutil.copytree(ROOT / "tools", tmp_path / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "skills" / "sup").mkdir(parents=True)
    (tmp_path / "skills" / "sup" / "SKILL.md").write_text("x", encoding="utf-8")
    (tmp_path / "roles" / "01_pm").mkdir(parents=True)
    (tmp_path / "roles" / "01_pm" / "AGENT.md").write_text("x", encoding="utf-8")
    (tmp_path / "flows").mkdir()
    (tmp_path / "flows" / "demo.toon").write_text(flow_text, encoding="utf-8")
    return tmp_path


GOOD = """name: demo
description: Demo.
skills[1]: sup
tools[1]: toon_convert.py
roles[1]: 01_pm
purpose: Test.
inputs[1]: none
steps[3]{id,kind,auto,text,run}:
  s1,tool,true,Check flow file,python tools/toon_convert.py check <root> --json
  s2,approval,false,User approves,""
  s3,manual,false,Write report,""
outputs[1]: report
done[1]: ok
"""


def test_project_flows_pass():
    code, out = cli(LINT, "--json")
    res = json.loads(out)
    assert code == 0 and res["status"] == "pass" and len(res["flows"]) == 5 and not res["legacy_md"]


def test_lint_catches_bad_references(tmp_path):
    bad = GOOD.replace("skills[1]: sup", "skills[1]: nope").replace("s3,manual", "s1,weird") \
              .replace("check <root> --json", "check <root> --apply")
    root = kit(tmp_path, bad)
    (root / "flows" / "old.md").write_text("x", encoding="utf-8")
    code, out = cli(root / "tools" / "flow_lint.py", "--root", root, "--json")
    errs = json.loads(out)["flows"][0]["errors"]
    assert code == 1
    assert any("unknown skill" in e for e in errs) and any("duplicate id" in e for e in errs)
    assert any("not in" in e for e in errs) and any("must not write" in e for e in errs)


def test_lint_mermaid(tmp_path):
    root = kit(tmp_path, GOOD)
    code, out = cli(root / "tools" / "flow_lint.py", "--root", root, "--mermaid", "--json")
    assert code == 0 and json.loads(out)["flows"][0]["mermaid"].startswith("flowchart TD")
