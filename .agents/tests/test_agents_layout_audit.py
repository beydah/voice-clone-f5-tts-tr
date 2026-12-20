import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "agents_layout_audit.py"


def load():
    spec = importlib.util.spec_from_file_location("agents_layout_audit", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def cli(*args):
    r = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def build(root):
    (root / "skills" / "welcome").mkdir(parents=True)
    (root / "skills" / "welcome" / "SKILL.md").write_text("x", encoding="utf-8")
    (root / "skills" / "welcome" / "tests").mkdir()
    (root / "tools").mkdir()
    (root / "tests").mkdir()
    (root / "roles" / "01_pm").mkdir(parents=True)
    (root / "flows").mkdir()
    return root


def test_clean_layout_passes(tmp_path):
    mod = load()
    res = mod.audit(build(tmp_path / ".agents"))
    assert res["status"] == "pass", res["findings"]


def test_accepts_project_root_containing_agents(tmp_path):
    mod = load()
    build(tmp_path / ".agents")
    assert mod.audit(tmp_path)["agents_dir"].endswith(".agents")


def test_misplaced_tests_and_singular_output_fail(tmp_path):
    mod = load()
    a = build(tmp_path / ".agents")
    (a / "tools" / "tests").mkdir()
    (a / "skills" / "welcome" / "output").mkdir()
    (a / "skills" / "welcome" / "state").mkdir()
    (a / "skills" / "welcome" / "tests").rmdir()
    types = {f["type"] for f in mod.audit(a)["findings"]}
    assert {"misplaced_tests", "singular_output", "skill_state_folder", "skill_without_tests"} <= types


def test_missing_skill_md_bad_names_and_non_toon_flow(tmp_path):
    mod = load()
    a = build(tmp_path / ".agents")
    (a / "skills" / "empty").mkdir()
    (a / "tools" / "BadName.py").write_text("", encoding="utf-8")
    (a / "tests" / "check_x.py").write_text("", encoding="utf-8")
    (a / "flows" / "f.txt").write_text("", encoding="utf-8")
    res = mod.audit(a)
    types = [f["type"] for f in res["findings"]]
    assert res["status"] == "fail"
    assert "skill_without_skill_md" in types and types.count("bad_name") == 2 and "flow_not_toon" in types


def test_unknown_top_level_warns_and_cli_contract(tmp_path):
    a = build(tmp_path / ".agents")
    (a / "stuff").mkdir()
    code, out = cli("--root", a, "--json")
    data = json.loads(out)
    assert code == 0 and data["status"] == "warn" and data["findings"][0]["type"] == "unknown_top_level"


def test_consumer_size_contract(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("ala", Path(__file__).resolve().parents[1] / "tools" / "agents_layout_audit.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    a = tmp_path / ".agents"
    for i in range(5):
        (a / "flows").mkdir(parents=True, exist_ok=True); (a / "flows" / f"f{i}.toon").write_text("name: x\n")
        (a / "roles" / f"0{i}_r").mkdir(parents=True)
        (a / "skills" / f"s{i}").mkdir(parents=True); (a / "skills" / f"s{i}" / "SKILL.md").write_text("x"); (a / "skills" / f"s{i}" / "tests").mkdir()
        (a / "tools").mkdir(exist_ok=True); (a / "tools" / f"t{i}.py").write_text("")
        (a / "tests").mkdir(exist_ok=True); (a / "tests" / f"test_t{i}.py").write_text("")
    assert mod.audit(tmp_path, consumer=True)["status"] == "pass"
    (a / "tests" / "js").mkdir(); (a / "data").mkdir(); (a / "flows" / "f5.toon").write_text("name: y\n")
    kinds = {f["type"] for f in mod.audit(tmp_path, consumer=True)["findings"]}
    assert {"size_contract", "non_python_test", "data_folder"} <= kinds
    assert mod.audit(tmp_path)["counts"]["fail"] == 0
    for i in range(5, 26):
        (a / "tests" / f"test_x{i}.py").write_text("")
    assert any("at most 25" in f["message"] for f in mod.audit(tmp_path, consumer=True)["findings"])
