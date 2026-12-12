import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "skill_lint.py"


def load():
    spec = importlib.util.spec_from_file_location("skill_lint", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def make(root, name, body="Body.\n", files=None):
    d = root / name
    for sub in ("references", "scripts", "templates", "outputs", "state"):
        (d / sub).mkdir(parents=True)
        (d / sub / ".gitkeep").write_text("", encoding="utf-8")
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test\n---\n{body}", encoding="utf-8")
    for rel, text in (files or {}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text, encoding="utf-8")
    return d


INTAKE5 = "## Intake: 5 questions\n1. a\n2. b\n3. c\n4. d\n5. e\n## Next\n"


def test_clean_skill_passes(tmp_path):
    make(tmp_path, "sup", "See `references/a.md`.\n", {"references/a.md": "x"})
    assert load().run(tmp_path)["status"] == "pass"


def test_file_limit_and_name_mismatch_fail(tmp_path):
    mod = load()
    make(tmp_path, "sup", files={f"scripts/s{i}.py": "" for i in range(6)})
    (tmp_path / "sup" / "SKILL.md").write_text("---\nname: other\ndescription: x\n---\n", encoding="utf-8")
    rules = {f["rule"] for f in mod.run(tmp_path)["findings"]}
    assert {"file-limit", "frontmatter"} <= rules


def test_gen_skill_needs_exactly_five_intake_questions(tmp_path):
    mod = load()
    make(tmp_path, "image-gen", INTAKE5)
    assert mod.run(tmp_path)["status"] == "pass"
    (tmp_path / "image-gen" / "SKILL.md").write_text(
        "---\nname: image-gen\ndescription: x\n---\n## Intake\n1. a\n2. b\n", encoding="utf-8")
    assert [f["rule"] for f in mod.run(tmp_path)["findings"]] == ["intake"]


def test_project_mode_allows_outputs_but_requires_local_md(tmp_path):
    mod = load()
    make(tmp_path, "sup", files={"outputs/run.md": "x", "scripts/engine/.vendored": "",
                                 **{f"scripts/engine/f{i}.js": "" for i in range(9)}})
    res = mod.run(tmp_path)
    assert res["status"] == "warn" and [f["rule"] for f in res["findings"]] == ["outputs-clean"]
    res = mod.run(tmp_path, project=True)
    assert [f["rule"] for f in res["findings"]] == ["local-md"]
    (tmp_path / "sup" / "LOCAL.md").write_text("none", encoding="utf-8")
    assert mod.run(tmp_path, project=True)["status"] == "pass"


def test_missing_file_map_entry_warns(tmp_path):
    make(tmp_path, "sup", "Run `scripts/gone.py`.\n")
    res = load().run(tmp_path)
    assert res["status"] == "warn" and res["findings"][0]["rule"] == "file-map"


def test_project_skills_pass_and_cli_reports_json():
    r = subprocess.run([sys.executable, str(TOOL), "--project", "--json"], capture_output=True, text=True, encoding="utf-8")
    data = json.loads(r.stdout)
    assert data["skills"] % 5 == 0 and data["skills"] > 0
    assert data["status"] in ("pass", "warn"), [f for f in data["findings"] if f["level"] == "fail"]
