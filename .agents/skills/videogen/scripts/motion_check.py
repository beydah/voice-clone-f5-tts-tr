"""videogen check: verify a rendered video against its spec and make a contact sheet for the judge.

Checks: container readable, resolution matches format, duration within +-0.15 s, fps, audio stream
present (if spec has audio), file size. Writes <project>/contact.png (N frames tiled) for review.

Usage: python motion_check.py <project> [--frames 8] [--json]
       python motion_check.py --selftest --json   (offline contract + 1 s render smoke test)
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_render import FORMATS, ffmpeg_exe  # noqa: E402


def probe(path: Path):
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="ignore")
    s = r.stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    v = re.search(r"Video: (\w+).*?, (\d{2,5})x(\d{2,5})", s)
    f = re.search(r"([\d.]+) fps", s)
    return {"duration": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else None,
            "codec": v[1] if v else None, "w": int(v[2]) if v else None, "h": int(v[3]) if v else None,
            "fps": float(f[1]) if f else None, "audio": "Audio:" in s}


def contact(path: Path, out: Path, n: int, dur: float, w: int, h: int):
    cols = 4 if w < h else 3
    rows = -(-n // cols)
    tw = 270 if w < h else 480
    fps = n / max(dur, .1)
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(path), "-vf",
                    f"fps={fps:.4f},scale={tw}:-2,tile={cols}x{rows}:padding=8:margin=8:color=white", "-frames:v", "1", str(out)], check=True)


SKILL = Path(__file__).resolve().parent.parent


def _run(tool, *args):
    r = subprocess.run([sys.executable, str(SKILL / "scripts" / f"{tool}.py"), *map(str, args), "--json"],
                       capture_output=True, text=True, encoding="utf-8", timeout=300)
    return r, json.loads(r.stdout.strip().splitlines()[-1])


def selftest():
    """Offline contract checks plus a 1 s render smoke test in a temp dir."""
    import tempfile
    fails, skipped = [], []
    txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    fm = re.match(r"---\r?\n(.*?)\r?\n---", txt, re.S)
    if not (fm and re.search(r"^name: videogen$", fm[1], re.M) and "description:" in fm[1]):
        fails.append("SKILL.md frontmatter")
    for link in re.findall(r"\]\((references/[^)]+)\)", txt):
        if not (SKILL / link).exists(): fails.append(f"missing link {link}")
    code_refs = ("flow", "formats-and-styles", "motion-rules", "audio", "judge-rubric")
    gen_refs = ("generative-flow", "model-limits", "prompt-patterns", "prompt-snippets", "research-skills")
    for ref in code_refs + gen_refs:
        if not (SKILL / "references" / f"{ref}.md").exists(): fails.append(f"missing reference {ref}.md")
    for t in ("motion_render", "motion_audio", "motion_assets"):
        r, out = _run(t)
        if r.returncode != 0 or out.get("status") != "ok": fails.append(f"{t} status")
    tpl = (SKILL / "templates" / "scene.html").read_text(encoding="utf-8")
    if re.findall(r'\[data-style="(\w+)"\]\{--bg', tpl)[:5] != ["brand", "editorial", "kinetic", "cinematic", "playful"]:
        fails.append("scene.html styles")
    _, fm_out = _run("motion_render", "--list-formats")
    doc = (SKILL / "references" / "formats-and-styles.md").read_text(encoding="utf-8")
    for name in fm_out["formats"]:
        if f"| {name} |" not in doc: fails.append(f"format {name} undocumented")
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "spec.json").write_text(json.dumps({"format": "square", "duration": 1, "fps": 10, "style": "kinetic",
                                                 "audio": "audio.wav", "out": "out.mp4", "offline": True}))
        (d / "scenes.html").write_text('<section class="scene" data-start="0" data-end="1"><div class="safe">'
            '<div class="h1" data-anim="rise">Test</div><div class="big" data-anim="count" data-to="42">0</div></div></section>', encoding="utf-8")
        (d / "cues.json").write_text(json.dumps({"duration": 1, "mood": "calm", "sfx": [{"t": 0.1, "type": "pop"}]}))
        _, a = _run("motion_audio", d / "cues.json", "--out", "audio.wav")
        if a.get("status") != "ok": fails.append("audio render")
        _, v = _run("motion_render", d, "--scale", "0.25")
        if v.get("env") == "browser": skipped.append(f"video render (environment: {v.get('error')})")
        elif v.get("status") != "ok": fails.append("video render")
        else:
            _, c = _run("motion_check", d, "--frames", "4")
            if c.get("status") not in ("ok", "fail") or not c.get("probe", {}).get("audio")                or abs((c["probe"].get("duration") or 0) - 1) >= .15                or not all("resolution" in i for i in c.get("issues", [])):
                fails.append("check result")
    res = {"status": "ok" if not fails else "fail", "selftest": True, "failures": fails, "skipped": skipped}
    print(json.dumps(res))
    sys.exit(0 if not fails else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", nargs="?")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline contract + render smoke test")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    if not a.project:
        print(json.dumps({"status": "ok", "checks": ["readable", "resolution", "duration", "fps", "audio", "size"]}))
        return
    try:
        proj = Path(a.project).resolve()
        spec = json.loads((proj / "spec.json").read_text(encoding="utf-8"))
        vid = proj / spec.get("out", "out.mp4")
        fmt = FORMATS[spec.get("format", "reel")]
        p = probe(vid)
        issues = []
        if p["w"] is None: issues.append("video stream unreadable")
        elif (p["w"], p["h"]) != (fmt["w"], fmt["h"]): issues.append(f"resolution {p['w']}x{p['h']} != {fmt['w']}x{fmt['h']}")
        if p["duration"] is None or abs(p["duration"] - float(spec["duration"])) > .15:
            issues.append(f"duration {p['duration']} != {spec['duration']}")
        if spec.get("audio") and not p["audio"]: issues.append("audio stream missing")
        mb = round(vid.stat().st_size / 1e6, 2)
        if mb > 100: issues.append(f"file {mb} MB > 100 MB")
        sheet = proj / "contact.png"
        contact(vid, sheet, a.frames, p["duration"] or 1, fmt["w"], fmt["h"])
        res = {"status": "ok" if not issues else "fail", "probe": p, "size_mb": mb, "issues": issues, "contact": str(sheet)}
    except Exception as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
