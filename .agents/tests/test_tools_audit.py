import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "tools_audit.py"


def load():
    spec = importlib.util.spec_from_file_location("tools_audit", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def cli(*args):
    r = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
VALID = '''"""A valid tool."""
import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.parse_args()
    print(json.dumps({"status": "pass"}))


if __name__ == "__main__":
    main()
'''
TEST = "import pytest\n\npytestmark = pytest.mark.static\n"


def layout(tmp_path, tools):
    t, tests = tmp_path / "tools", tmp_path / "tests"
    t.mkdir()
    tests.mkdir()
    for name, src in tools.items():
        (t / f"{name}.py").write_text(src, encoding="utf-8")
        (tests / f"test_{name}.py").write_text(TEST, encoding="utf-8")
    return t, tests


def test_valid_tool_passes(tmp_path):
    mod = load()
    t, tests = layout(tmp_path, {"good": VALID})
    res = mod.audit(t, tests)
    assert res["status"] == "pass" and res["tool_count"] == 1 and res["test_count"] == 1


@pytest.mark.parametrize("broken,needle", [
    (VALID.replace('"""A valid tool."""\n', ""), "docstring"),
    (VALID.replace("--json", "--out"), "--json"),
    (VALID.replace('{"status": "pass"}', '{"ok": 1}'), "status"),
    (VALID.replace('if __name__ == "__main__":\n    main()\n', ""), "__main__"),
    (VALID + "\nPATH = " + repr("C:" + "\\work\\x") + "\n", "absolute path"),
    ("def broken(:\n", "parse"),
])
def test_contract_violations_fail(tmp_path, broken, needle):
    mod = load()
    t, tests = layout(tmp_path, {"bad": broken})
    res = mod.audit(t, tests)
    assert res["status"] == "fail" and any(needle in i for i in res["issues"]), res["issues"]


def test_write_without_opt_in_warns_and_missing_test_warns(tmp_path):
    mod = load()
    writer = VALID.replace("    print(", '    Path("x").write_text("y")\n    print(')
    t, tests = layout(tmp_path, {"w": writer})
    (tests / "test_w.py").unlink()
    res = mod.audit(t, tests)
    assert res["status"] == "warn"
    assert any("opt-in" in w for w in res["warnings"]) and any("no tests/test_w.py" in w for w in res["warnings"])


def test_unmarked_test_fails_and_max_tools(tmp_path):
    mod = load()
    t, tests = layout(tmp_path, {"a": VALID, "b": VALID})
    (tests / "test_a.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    res = mod.audit(t, tests, max_tools=1)
    assert any("marker" in i for i in res["issues"]) and any("exceed" in i for i in res["issues"])


def test_cli_json(tmp_path):
    t, tests = layout(tmp_path, {"good": VALID})
    code, out = cli("--tools-dir", t, "--tests-dir", tests, "--json")
    assert code == 0 and json.loads(out)["status"] == "pass"


# --- skill script smoke tests -------------------------------------------------
import json as _json
import subprocess as _subprocess
import sys as _sys
from pathlib import Path as _Path

_SKILL_SCRIPTS = sorted(
    p for p in (_Path(__file__).resolve().parents[1] / "skills").glob("*/scripts/*.py")
    if "--selftest" in p.read_text(encoding="utf-8", errors="ignore")
)


_MEDIA_SKILLS = {"video-gen", "audio-gen"}  # need numpy/scipy/playwright/ffmpeg, optional extras


# Keep optional media checks independent so missing dependencies skip only that script.
_GROUPED = {"plan-loop", "content-loop", "search-audit", "sup", "artifact-gen",
            "diagram-gen", "site-check-up"}
_CASES = {}
for path in _SKILL_SCRIPTS:
    skill = path.parents[1].name
    key = skill if skill in _GROUPED else f"{skill}/{path.name}"
    _CASES.setdefault(key, []).append(path)


@pytest.mark.parametrize("scripts", _CASES.values(), ids=list(_CASES))
def test_skill_script_selftest(scripts):
    failures = []
    for script in scripts:
        try:
            check_script(script)
        except (AssertionError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
            failures.append(f"{script.name}: {exc}")
    assert not failures, "\n".join(failures)


def check_script(script):
    """Every skill script that offers --selftest must pass it offline with status ok."""
    import importlib.util as _ilu
    import shutil as _shutil
    if script.parents[1].name in _MEDIA_SKILLS:
        missing = [m for m in ("numpy", "scipy", "playwright") if _ilu.find_spec(m) is None]
        if missing or _shutil.which("ffmpeg") is None:
            pytest.skip(f"optional media dependencies missing: {missing or ['ffmpeg']}")
    r = _subprocess.run([_sys.executable, str(script), "--selftest", "--json"],
                        capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-500:]
    assert _json.loads(r.stdout)["status"] == "ok"


SKILLS = TOOL.parents[1] / "skills"


def load_codec():
    spec = importlib.util.spec_from_file_location("_toon", TOOL.parent / "_toon.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_skill_tests_markers_are_audited(tmp_path):
    mod = load()
    t, tests = layout(tmp_path, {"good": VALID})
    sk = tmp_path / "skills" / "demo" / "tests"
    sk.mkdir(parents=True)
    (sk / "test_a.py").write_text(TEST, encoding="utf-8")
    (sk / "test_b.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    res = mod.audit(t, tests, skills_dir=tmp_path / "skills")
    assert res["skill_test_count"] == 2 and res["issues"] == ["demo/tests/test_b.py: no pytest.mark.static / pytest.mark.live marker"]


_IGNORED = {"__pycache__", ".gitkeep", ".pytest_cache"}


@pytest.mark.parametrize("folder", ["references", "scripts", "templates", "tests"])
def test_skill_inventory(folder):
    for root in SKILLS.glob("*/SKILL.md"):
        entries = [p for p in (root.parent / folder).iterdir() if p.name not in _IGNORED] \
            if (root.parent / folder).is_dir() else []
        assert len(entries) == 5, (root.parent.name, folder, [p.name for p in entries])
        if folder in ("references", "templates"):
            assert len({p.suffix for p in entries}) == 1, (root.parent.name, folder, [p.name for p in entries])
        if folder == "tests":
            assert all(p.name.startswith("test_") and p.suffix == ".py" for p in entries), root.parent.name


def test_skill_state_folder_is_retired():
    assert not [p.parent.name for p in SKILLS.glob("*/state")]


@pytest.mark.parametrize("folder", ["references", "templates"])
def test_toon_records_round_trip(folder):
    _toon = load_codec()
    for path in SKILLS.glob(f"*/{folder}/*.toon"):
        record = _toon.load(path)
        assert record and _toon.loads(_toon.dumps(record)) == record, path


def test_scaffold_is_readable_by_plan_linter(tmp_path):
    _toon = load_codec()
    scripts = SKILLS / "plan-loop" / "scripts"
    title = 'Review "a:b", then test'
    subprocess.run([sys.executable, str(scripts / "plan_scaffold.py"), "--title",
                    title, "--write", "--out-dir", str(tmp_path)], check=True)
    plan, = tmp_path.glob("*.toon")
    assert _toon.load(plan)["title"] == title
    result = subprocess.check_output([sys.executable, str(scripts / "plan_lint.py"),
                                      "--file", str(plan), "--json"])
    assert json.loads(result)["status"] == "ok"


def test_role_template_contract():
    _toon = load_codec()
    files = _toon.load(SKILLS / "welcome/templates/role-skeleton.toon")["files"]
    assert {f["name"] for f in files} == {"AGENT.md", "TASKS.toon", "RULES.toon",
                                           "KNOWLEDGE.toon", "MEMORY.toon"}
    for row in files:
        if row["name"].endswith(".toon"):
            body = row["body"].replace("{{ROLE}}", "01_demo").replace("{{DATE}}", "2026-12-13")
            assert _toon.loads(body)["role"] == "01_demo"


def test_pytest_ini_collects_skill_tests():
    import configparser
    ini = configparser.ConfigParser()
    ini.read(TOOL.parents[1] / "pytest.ini", encoding="utf-8")
    assert ini["pytest"]["testpaths"].split() == ["tests", "skills"]
    assert "importlib" in ini["pytest"]["addopts"]
