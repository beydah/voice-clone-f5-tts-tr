import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "motion_render.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"


def test_list_formats_contract():
    code, out = run("--list-formats", "--json")
    assert code == 0 and out["status"] == "ok" and "reel" in out["formats"]


def test_scene_template_is_toon_with_placeholders():
    sys.path.insert(0, str(SKILL / "scripts"))
    import motion_render
    html = motion_render.read_data(motion_render.TEMPLATE)["html"]
    for ph in ("__SCENES__", "__SPEC__"):
        assert ph in html


def test_project_without_spec(tmp_path):
    code, out = run(tmp_path, "--json")
    assert code != 0 and out["status"] == "error" and "spec.toon" in out["error"]


sys.path.insert(0, str(SKILL / "scripts"))
import motion_render as mr  # noqa: E402

REEL_OK = ('<div data-composition-id="main" data-width="1080" data-height="1920" data-duration="12" data-fps="30"></div>'
           '<script id="cues">{"bpm":120,"cuts":[2.5,8.5],"cues":[[1,"tick"]]}</script>'
           '<script src="shared/gsap.min.js"></script><script>tl.to(a, { x: -40 }, 1.5);</script>')


def test_reel_static_accepts_clean_composition():
    got = mr.reel_static(REEL_OK)
    assert got["errors"] == [] and got["warnings"] == [] and got["duration"] == 12.0


@pytest.mark.parametrize("old,new,word", [
    ("</div>", "</div><script>x = Math.random()</script>", "deterministic"),
    ("shared/gsap.min.js", "https://cdn.example.com/gsap.js", "remote file"),
    ("tl.to(a, { x: -40 }, 1.5);", "\nsay(tl, '#t1', -.25);\n", "negative start"),
    (' data-fps="30"', "", "data-fps"),
    ('[1,"tick"]', '[13,"tick"]', "effects outside"),
])
def test_reel_static_rejects(old, new, word):
    assert any(word in e for e in mr.reel_static(REEL_OK.replace(old, new, 1))["errors"])


@pytest.mark.parametrize("cuts,word", [("[2.3,8.5]", "off the beat"), ("[2.5,10]", "closing scene")])
def test_reel_static_warns_on_rhythm(cuts, word):
    assert any(word in w for w in mr.reel_static(REEL_OK.replace("[2.5,8.5]", cuts))["warnings"])


def test_reel_judge_splits_clipped_unsafe_tiny_and_parked_text():
    box = lambda text, x, y, r, b, clip=0, font=40: {"text": text, "x": x, "y": y, "r": r, "b": b, "clip": clip, "font": font}
    got = mr.reel_judge([(1.0, [box("fine", 84, 300, 900, 400), box("cut", 84, 300, 1100, 400, 40), box("low", 84, 1700, 500, 1760),
                                box("parked", 84, 2000, 500, 2100), box("wide", 900, 600, 1200, 700), box("tiny", 84, 900, 300, 920, font=18)])], 1080, 1920)
    assert got["errors"] == ["clipped text: cut (1.00 s)", "off frame: wide (1.00 s)"]
    assert got["warnings"] == ["outside safe area: low (1.00 s)", "type under 26 px: tiny (1.00 s)"]


def test_reel_new_writes_starter_and_keeps_existing_files(tmp_path):
    code, out = run("reel", "new", tmp_path, "--json")
    assert code == 0 and "reel.html" in out["wrote"] and "gsap.min.js" in out["missing"]
    (tmp_path / "reel.html").write_text("mine", encoding="utf-8")
    code, out = run("reel", "new", tmp_path, "--json")
    assert code == 0 and out["wrote"] == [] and (tmp_path / "reel.html").read_text(encoding="utf-8") == "mine"


def test_reel_cmd_pins_version(tmp_path):
    cmd = mr.reel_cmd(tmp_path, "x.html", tmp_path / "o.mp4", 2, "draft")
    assert f"hyperframes@{mr.HYPERFRAMES_VERSION}" in cmd and cmd[cmd.index("-c") + 1] == "x.html"
