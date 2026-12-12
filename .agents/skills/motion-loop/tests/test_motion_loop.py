"""motion-loop contract + smoke tests (no network)."""
import json, re, subprocess, sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
TOOLS = ["motion_render", "motion_audio", "motion_assets", "motion_check", "motion_tts"]


def run(tool, *args):
    r = subprocess.run([sys.executable, str(SCRIPTS / f"{tool}.py"), *map(str, args), "--json"],
                       capture_output=True, text=True, encoding="utf-8", timeout=300)
    return r, json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.static
def test_frontmatter_and_references():
    txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    fm = re.match(r"---\n(.*?)\n---", txt, re.S)[1]
    assert re.search(r"^name: motion-loop$", fm, re.M)
    assert "description:" in fm
    for link in re.findall(r"\]\((references/[^)]+)\)", txt):
        assert (SKILL / link).exists(), link
    for ref in ["flow.md", "formats.md", "styles.md", "motion-rules.md", "audio.md", "judge-rubric.md", "brand.md"]:
        assert (SKILL / "references" / ref).exists()


@pytest.mark.static
@pytest.mark.parametrize("tool", [t for t in TOOLS if t != "motion_tts"])
def test_tools_emit_status(tool):
    r, out = run(tool)
    assert r.returncode == 0 and out["status"] == "ok"


@pytest.mark.static
def test_styles_and_formats_consistent():
    tpl = (SKILL / "templates" / "scene.html").read_text(encoding="utf-8")
    styles = re.findall(r'\[data-style="(\w+)"\]\{--bg', tpl)
    assert styles[:5] == ["ilkay", "editorial", "kinetic", "cinematic", "playful"]
    _, out = run("motion_render", "--list-formats")
    doc = (SKILL / "references" / "formats.md").read_text(encoding="utf-8")
    for name in out["formats"]:
        assert f"| {name} |" in doc, name


@pytest.mark.static
def test_render_smoke(tmp_path):
    (tmp_path / "spec.json").write_text(json.dumps(
        {"format": "square", "duration": 1, "fps": 10, "style": "kinetic", "audio": "audio.wav", "out": "out.mp4", "offline": True}))
    (tmp_path / "scenes.html").write_text(
        '<section class="scene" data-start="0" data-end="1"><div class="safe"><div class="h1" data-anim="rise">Test</div>'
        '<div class="big" data-anim="count" data-to="42">0</div></div></section>', encoding="utf-8")
    (tmp_path / "cues.json").write_text(json.dumps({"duration": 1, "mood": "calm", "sfx": [{"t": 0.1, "type": "pop"}]}))
    r, a = run("motion_audio", tmp_path / "cues.json", "--out", "audio.wav")
    assert a["status"] == "ok", r.stderr
    r, v = run("motion_render", tmp_path, "--scale", "0.25")
    assert v["status"] == "ok", r.stderr
    r, c = run("motion_check", tmp_path, "--frames", "4")
    # scale 0.25 renders a smaller file than the format, so only resolution may differ
    assert c["status"] in ("ok", "fail"), r.stderr
    assert c["probe"]["audio"] and abs(c["probe"]["duration"] - 1) < .15
    assert all("resolution" in i for i in c["issues"])
