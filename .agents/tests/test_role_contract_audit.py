import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "role_contract_audit.py"


def load():
    spec = importlib.util.spec_from_file_location("role_contract_audit", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def cli(*args):
    r = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


MEM_OK = "entries[2]{date,title,fact,why,follow_up}:\n  2026-01-01,a,a,\"\",\"\"\n  2026-02-01,b,b,\"\",\"\"\n"
MEM_BACK = "entries[2]{date,title,fact,why,follow_up}:\n  2026-05-01,a,a,\"\",\"\"\n  2026-01-01,b,b,\"\",\"\"\n"


def make_role(root, name="01_product-manager", skip=(), memory=MEM_OK):
    role = root / ".agents" / "roles" / name
    role.mkdir(parents=True)
    contents = {"AGENT.md": "# Agent", "RULES.toon": "rules[1]{id,added,rule}:\n  R01,2026-01-01,rule one",
                "KNOWLEDGE.toon": "facts: []", "MEMORY.toon": memory,
                "TASKS.toon": "tasks[1]{id,status,title,done_at}:\n  T01,open,t,\"\""}
    for f, c in contents.items():
        if f not in skip:
            (role / f).write_text(c, encoding="utf-8")
    return role


def test_valid_role_passes(tmp_path):
    mod = load()
    make_role(tmp_path)
    res = mod.audit(tmp_path)
    assert res["status"] == "pass" and res["checked_roles"] == ["01_product-manager"]


def test_missing_and_empty_files_fail(tmp_path):
    mod = load()
    role = make_role(tmp_path, skip=("TASKS.toon",))
    (role / "RULES.toon").write_text("  \n", encoding="utf-8")
    res = mod.audit(tmp_path)
    assert res["status"] == "fail"
    assert any("missing TASKS.toon" in i for i in res["issues"]) and any("empty RULES.toon" in i for i in res["issues"])


def test_forbidden_legacy_file_is_case_insensitive(tmp_path):
    mod = load()
    role = make_role(tmp_path)
    (role / "Readme.MD").write_text("x", encoding="utf-8")
    assert any("forbidden" in i for i in mod.audit(tmp_path)["issues"])


def test_memory_order_and_name_pattern_warn(tmp_path):
    mod = load()
    make_role(tmp_path, name="PM", memory=MEM_BACK)
    res = mod.audit(tmp_path)
    assert res["status"] == "warn"
    assert any("chronological" in w for w in res["warnings"]) and any("NN_kebab-name" in w for w in res["warnings"])


def test_missing_roles_dir_fails_via_cli(tmp_path):
    code, out = cli("--root", tmp_path / "nothing", "--json")
    assert code == 1 and json.loads(out)["status"] == "fail"


def test_legacy_markdown_and_bad_toon_fail(tmp_path):
    mod = load()
    role = make_role(tmp_path)
    (role / "RULES.md").write_text("- old", encoding="utf-8")
    (role / "TASKS.toon").write_text("tasks[2]{id,status,title,done_at}:\n  T01,open,t,x\n", encoding="utf-8")
    issues = mod.audit(tmp_path)["issues"]
    assert any("legacy Markdown role file RULES.md" in i for i in issues)
    assert any("TASKS.toon is not valid TOON" in i for i in issues)


def test_unknown_task_status_and_duplicate_rule_ids_fail(tmp_path):
    mod = load()
    role = make_role(tmp_path)
    (role / "TASKS.toon").write_text("tasks[1]{id,status,title,done_at}:\n  T01,someday,t,x", encoding="utf-8")
    (role / "RULES.toon").write_text("rules[2]{id,added,rule}:\n  R01,x,a\n  R01,x,b", encoding="utf-8")
    issues = mod.audit(tmp_path)["issues"]
    assert any("unknown status 'someday'" in i for i in issues) and any("unique" in i for i in issues)


def test_plan_files_are_retired(tmp_path):
    mod = load()
    role = make_role(tmp_path)
    (role / "PLAN.toon").write_text("title: x", encoding="utf-8")
    (role / "PLAN-archive.toon").write_text("title: y", encoding="utf-8")
    issues = mod.audit(tmp_path)["issues"]
    assert len([i for i in issues if "retired role file" in i and "plan-loop/outputs" in i]) == 2


def test_kit_roles_pass():
    mod = load()
    assert mod.audit(Path(__file__).resolve().parents[1])["status"] == "pass"
