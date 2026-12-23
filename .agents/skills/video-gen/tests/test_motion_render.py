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


def test_reel_helpers_offer_effects_and_stay_deterministic():
    js = mr.read_data(mr.TEMPLATE)["reel_js"]
    for fn in ("burst", "wipe", "impact"):
        assert f"function {fn}(" in js
    assert not any(bad in js for bad in ("Math.random", "Date.now", "requestAnimationFrame"))


def test_reel_effects_draw_nothing_outside_their_time(tmp_path):
    """Any seek order gives the same picture; an effect starts from nothing and ends with nothing."""
    sync = pytest.importorskip("playwright.sync_api")
    js = mr.read_data(mr.TEMPLATE)["reel_js"]
    # a stand-in for GSAP: records the tweened setter, so the helpers run without a download
    stub = """window.gsap = { timeline: () => { const L = []; const add = (o, f, t, a) => { L.push({ o, f, t, a: a || 0 }); return tl; };
      const tl = { fromTo: add, to: (o, t, a) => tl, set: () => tl,
        seek(s) { for (const k of L) if (k.o && '_v' in k.o) { const u = Math.max(0, Math.min(1, (s - k.a) / k.t.duration)); k.o.v = k.f.v + (k.t.v - k.f.v) * u; } } }; return tl; } };"""
    page = f"""<div id="stage" style="width:270px;height:480px;position:relative" data-width="270" data-height="480"></div><script>{stub}</script><script>{js}</script>
    <script>const tl = film(4); burst(tl, 1, {{ x: 135, y: 240, dur: 1.5 }}); wipe(tl, 3, 'iris', {{ color: '#c00' }});
    window.ink = (i, t) => {{ tl.seek(t); const c = document.querySelectorAll('canvas')[i], d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, h = 0;
      for (let k = 3; k < d.length; k += 4) if (d[k]) {{ n++; h = (h * 31 + k + d[k]) >>> 0; }} return [n / (d.length / 4), h]; }};</script>"""
    f = tmp_path / "p.html"
    f.write_text(page, encoding="utf-8")
    with sync.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:
            pytest.skip(f"Chromium not installed: {type(e).__name__}")
        pg = b.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(f.as_uri())
        ink = lambda i, t: pg.evaluate("([i, t]) => ink(i, t)", [i, t])
        assert errors == []
        assert ink(0, .5)[0] == 0 and ink(0, 1.3)[0] > 0 and ink(0, 2.6)[0] == 0
        first = ink(0, 1.4); ink(0, 2.0); assert ink(0, 1.4) == first
        assert ink(1, 2.0)[0] == 0 and ink(1, 3.0)[0] == 1 and ink(1, 3.9)[0] == 0
        b.close()
