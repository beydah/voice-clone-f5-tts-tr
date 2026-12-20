import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "skill_sync.py"


def load():
    spec = importlib.util.spec_from_file_location("skill_sync", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def cli(*args):
    r = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def make_skill(root, name, body="body", local=None):
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test skill\n---\n{body}\n", encoding="utf-8")
    (d / "references").mkdir()
    (d / "references" / "a.md").write_text("ref", encoding="utf-8")
    (d / "tests").mkdir()
    (d / "tests" / "test_a.py").write_text("import pytest\n", encoding="utf-8")
    (d / "outputs").mkdir()
    (d / "outputs" / "x.txt").write_text("skip me", encoding="utf-8")
    if local:
        (d / "LOCAL.md").write_text(local, encoding="utf-8")
    return d


def test_dry_run_writes_nothing(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "welcome")
    res = mod.run(src, home, ["welcome"])
    assert res["status"] == "changes" and res["count"] == 9 and not res["applied"]
    assert not (home / ".claude").exists()


def test_install_global_copies_all_harness_dirs_and_skips_outputs(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "sup", local="source local")
    (home / ".gemini").mkdir(parents=True)
    res = mod.run(src, home, ["sup"], write=True, global_only=True)
    assert res["status"] == "applied"
    for rel in (".claude/skills", ".codex/skills", ".agents/skills", ".gemini/skills", ".gemini/antigravity/skills"):
        assert (home / rel / "sup" / "SKILL.md").is_file()
        assert (home / rel / "sup" / "references" / "a.md").is_file()
        assert (home / rel / "sup" / "tests" / "test_a.py").is_file()
        assert not (home / rel / "sup" / "outputs").exists()
        assert not (home / rel / "sup" / "LOCAL.md").exists()
    assert mod.run(src, home, ["sup"])["status"] == "pass"


def test_local_md_is_preserved_and_updates_propagate(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "goodbye")
    mod.run(src, home, ["goodbye"], write=True)
    target = home / ".claude" / "skills" / "goodbye"
    (target / "LOCAL.md").write_text("my override", encoding="utf-8")
    (src / "goodbye" / "SKILL.md").write_text("---\nname: goodbye\ndescription: v2\n---\n", encoding="utf-8")
    res = mod.run(src, home, ["goodbye"], write=True)
    assert res["status"] == "applied"
    assert "v2" in (target / "SKILL.md").read_text(encoding="utf-8")
    assert (target / "LOCAL.md").read_text(encoding="utf-8") == "my override"


def test_cli_missing_source_fails_with_status(tmp_path):
    code, out = cli("--source", tmp_path / "nope", "--home", tmp_path, "--json")
    assert code == 1 and json.loads(out)["status"] == "fail"


def test_project_target_only_when_skills_dir_exists(tmp_path):
    mod = load()
    src, home, proj = tmp_path / "skills", tmp_path / "home", tmp_path / "proj"
    make_skill(src, "plan-loop")
    proj.mkdir()
    assert len(mod.run(src, home, ["plan-loop"], project=proj)["targets"]) == 3
    (proj / ".agents" / "skills").mkdir(parents=True)
    assert str(proj / ".agents" / "skills") in mod.run(src, home, ["plan-loop"], project=proj)["targets"]


def test_invalid_skill_names_fail_before_writes(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "welcome")
    make_skill(tmp_path, "outside")
    res = mod.run(src, home, ["welcome", "../outside"], write=True)
    assert res["status"] == "fail" and not res["applied"]
    assert not home.exists()


def test_destination_symlink_is_not_followed(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "welcome")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text("keep", encoding="utf-8")
    target = home / ".claude" / "skills" / "welcome"
    target.parent.mkdir(parents=True)
    try:
        target.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    res = mod.run(src, home, ["welcome"], write=True)
    assert res["status"] == "fail" and not res["applied"]
    assert (outside / "SKILL.md").read_text(encoding="utf-8") == "keep"


def test_apply_error_is_reported_as_json_status(tmp_path, monkeypatch):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "welcome")
    def denied(changes):
        raise PermissionError("denied")
    monkeypatch.setattr(mod, "apply", denied)
    res = mod.run(src, home, ["welcome"], write=True)
    assert res["status"] == "fail" and not res["applied"]
    assert res["errors"]


def test_prune_removes_stale_files_but_keeps_local_outputs_and_other_skills(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "sup")
    mod.run(src, home, ["sup"], write=True, global_only=True)
    dst = home / ".claude" / "skills" / "sup"
    (dst / "templates").mkdir()
    (dst / "templates" / "old.md").write_text("stale", encoding="utf-8")
    (dst / "LOCAL.md").write_text("mine", encoding="utf-8")
    (dst / "outputs").mkdir()
    (dst / "outputs" / "run.txt").write_text("keep", encoding="utf-8")
    other = home / ".claude" / "skills" / "other" / "SKILL.md"
    other.parent.mkdir()
    other.write_text("not ours", encoding="utf-8")
    assert mod.run(src, home, ["sup"])["pruned"] == []
    res = mod.run(src, home, ["sup"], prune=True)
    assert res["status"] == "changes" and [Path(p["dst"]).name for p in res["pruned"]] == ["old.md"]
    assert (dst / "templates" / "old.md").exists()
    res = mod.run(src, home, ["sup"], write=True, global_only=True, prune=True)
    assert res["status"] == "applied"
    assert not (dst / "templates").exists()
    assert (dst / "LOCAL.md").read_text(encoding="utf-8") == "mine"
    assert (dst / "outputs" / "run.txt").exists() and other.exists()
    assert mod.run(src, home, ["sup"], prune=True)["status"] == "pass"


def test_openbot_dist_writes_one_zip_per_skill(tmp_path):
    import zipfile
    main = load().main
    src = tmp_path / "skills" / "demo"
    (src / "references").mkdir(parents=True)
    (src / "SKILL.md").write_text("---\nname: demo\ndescription: d\n---\n", encoding="utf-8")
    (src / "references" / "a.md").write_text("x", encoding="utf-8")
    (src / "outputs").mkdir()
    (src / "outputs" / "local.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "dist"
    assert main(["--source", str(tmp_path / "skills"), "--openbot-dist", str(out)]) == 0
    names = zipfile.ZipFile(out / "demo.zip").namelist()
    assert "demo/SKILL.md" in names and "demo/references/a.md" in names
    assert not any("outputs" in n for n in names)


def test_prune_removes_empty_state_but_keeps_state_with_data(tmp_path):
    mod = load()
    src, home = tmp_path / "skills", tmp_path / "home"
    make_skill(src, "sup")
    make_skill(src, "welcome")
    (src / "sup" / "state").mkdir()
    (src / "sup" / "state" / "x.toon").write_text("k: v", encoding="utf-8")
    mod.run(src, home, ["sup", "welcome"], write=True, global_only=True)
    root = home / ".claude" / "skills"
    assert not (root / "sup" / "state").exists()  # a stray source state/ is never copied
    (root / "sup" / "state").mkdir()
    (root / "sup" / "state" / ".gitkeep").write_text("", encoding="utf-8")
    (root / "welcome" / "state").mkdir()
    (root / "welcome" / "state" / "cache.toon").write_text("k: v", encoding="utf-8")
    res = mod.run(src, home, ["sup", "welcome"], prune=True)
    assert res["status"] == "changes" and res["pruned"] == []
    assert res["pruned_state"] == [str(root / "sup" / "state")]
    assert res["state_kept"] == [str(root / "welcome" / "state")]
    res = mod.run(src, home, ["sup", "welcome"], write=True, global_only=True, prune=True)
    assert res["status"] == "applied"
    assert not (root / "sup" / "state").exists()
    assert (root / "welcome" / "state" / "cache.toon").is_file()
