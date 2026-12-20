import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "skill_lint.py"
SCRIPTS = ("a", "b", "c", "d", "e")
TEST_BODY = "import pytest\n\npytestmark = pytest.mark.static\n"


def load():
    spec = importlib.util.spec_from_file_location("skill_lint", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def make(root, name, body="Body.\n", files=None):
    """A skill that meets the full contract; `files` adds or overrides paths."""
    d = root / name
    for sub in ("references", "scripts", "templates", "tests", "outputs"):
        (d / sub).mkdir(parents=True)
    (d / "outputs" / ".gitkeep").write_text("", encoding="utf-8")
    for s in SCRIPTS:
        (d / "references" / f"r{s}.toon").write_text("k: v\n", encoding="utf-8")
        (d / "templates" / f"t{s}.md").write_text("x", encoding="utf-8")
        (d / "scripts" / f"{s}.py").write_text("", encoding="utf-8")
        (d / "tests" / f"test_{s}.py").write_text(TEST_BODY, encoding="utf-8")
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test\n---\n{body}", encoding="utf-8")
    for rel, text in (files or {}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text, encoding="utf-8")
    return d


def rules(res):
    return {f["rule"] for f in res["findings"]}


INTAKE5 = "## Intake: 5 questions\n1. a\n2. b\n3. c\n4. d\n5. e\n## Next\n"


def test_clean_skill_passes(tmp_path):
    make(tmp_path, "sup", "See `references/ra.toon` and `tests/test_a.py`.\n")
    assert load().run(tmp_path)["status"] == "pass"


def test_counts_name_mismatch_and_state_fail(tmp_path):
    mod = load()
    d = make(tmp_path, "sup", files={"scripts/f.py": "", "state/.gitkeep": ""})
    (d / "tests" / "test_a.py").unlink()
    (d / "SKILL.md").write_text("---\nname: other\ndescription: x\n---\n", encoding="utf-8")
    res = mod.run(tmp_path)
    assert res["status"] == "fail" and {"count", "frontmatter", "no-state"} <= rules(res)
    assert sum(f["rule"] == "count" for f in res["findings"]) == 2


def test_mixed_extensions_and_non_toon_references(tmp_path):
    mod = load()
    d = make(tmp_path, "sup")
    (d / "templates" / "ta.md").rename(d / "templates" / "ta.html")
    for p in (d / "references").iterdir():
        p.rename(p.with_suffix(".md"))
    res = mod.run(tmp_path)
    assert res["status"] == "fail"
    assert any(f["rule"] == "one-extension" and "templates" in f["detail"] for f in res["findings"])
    assert "references-toon" in rules(res)


def test_tests_folder_contract(tmp_path):
    mod = load()
    d = make(tmp_path, "sup")
    (d / "tests" / "test_a.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    (d / "tests" / "test_b.py").rename(d / "tests" / "check_b.py")
    (d / "tests" / "test_c.py").rename(d / "tests" / "test_zzz.py")
    findings = [f for f in mod.run(tmp_path)["findings"] if f["rule"] == "tests-name"]
    levels = sorted((f["level"], f["detail"].split()[0]) for f in findings)
    assert ("fail", "tests/check_b.py") in levels and ("fail", "tests/test_a.py") in levels
    assert ("warn", "tests/test_zzz.py") in levels


def test_scripts_must_be_python_but_vendored_folder_counts_once(tmp_path):
    mod = load()
    d = make(tmp_path, "sup", files={"scripts/engine/.vendored": "",
                                     **{f"scripts/engine/f{i}.js": "" for i in range(9)}})
    (d / "scripts" / "e.py").unlink()
    (d / "tests" / "test_e.py").write_text(TEST_BODY, encoding="utf-8")
    res = mod.run(tmp_path)
    assert "count" not in rules(res) and "scripts-py" not in rules(res)
    (d / "scripts" / "notes.txt").write_text("x", encoding="utf-8")
    assert {"count", "scripts-py"} <= rules(mod.run(tmp_path))


def test_gen_skill_needs_exactly_five_intake_questions(tmp_path):
    mod = load()
    make(tmp_path, "image-gen", INTAKE5)
    assert mod.run(tmp_path)["status"] == "pass"
    (tmp_path / "image-gen" / "SKILL.md").write_text(
        "---\nname: image-gen\ndescription: x\n---\n## Intake\n1. a\n2. b\n", encoding="utf-8")
    assert [f["rule"] for f in mod.run(tmp_path)["findings"]] == ["intake"]


def test_project_mode_allows_outputs_but_requires_local_md(tmp_path):
    mod = load()
    make(tmp_path, "sup", files={"outputs/run.toon": "x: 1\n"})
    res = mod.run(tmp_path)
    assert res["status"] == "warn" and rules(res) == {"outputs-clean"}
    res = mod.run(tmp_path, project=True)
    assert [f["rule"] for f in res["findings"]] == ["local-md"]
    (tmp_path / "sup" / "LOCAL.md").write_text("none", encoding="utf-8")
    assert mod.run(tmp_path, project=True)["status"] == "pass"
    assert rules(mod.run(tmp_path)) == {"outputs-clean", "local-md"}


def test_harness_mentions_warn(tmp_path):
    body = ("## Harness compatibility\n| Cursor | reads ~/.claude |\n"
            "Ask with AskUserQuestion.\nWorks the same everywhere.\n")
    res = load().run(make(tmp_path, "sup", body).parent)
    hits = [f for f in res["findings"] if f["rule"] == "harness-neutral"]
    assert res["status"] == "warn" and len(hits) == 3


def test_missing_file_map_entry_warns(tmp_path):
    make(tmp_path, "sup", "Run `scripts/gone.py`.\n")
    res = load().run(tmp_path)
    assert res["status"] == "warn" and res["findings"][0]["rule"] == "file-map"


def test_kit_skills_pass_and_cli_reports_json():
    r = subprocess.run([sys.executable, str(TOOL), "--project", "--json"], capture_output=True, text=True, encoding="utf-8")
    data = json.loads(r.stdout)
    assert data["skills"] >= 10 and data["skills"] % 5 == 0
    assert data["status"] in ("pass", "warn"), [f for f in data["findings"] if f["level"] == "fail"]
