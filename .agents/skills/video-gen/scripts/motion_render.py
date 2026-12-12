"""video-gen renderer: HTML scenes -> frames (Playwright Chromium) -> MP4 (bundled ffmpeg).

Project folder layout (see references/code-mode.md):
  spec.json    {"format": "reel", "duration": 15, "fps": 30, "style": "brand", "audio": "audio.wav", "out": "out.mp4"}
  scenes.html  the .scene blocks (inserted into templates/scene.html)
  extra.js     optional <script> with window.SCENE_UPDATE hooks
  assets/      images, webm clips, svg

Usage:
  python motion_render.py <project> [--preview-frames 6] [--scale 0.5] [--json]
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "scene.html"

# Platform presets: size + safe area (fractions of W/H kept clear of platform UI).
FORMATS = {
    "reel":       {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .12, "t": .11, "b": .20}, "label": "Instagram Reels 9:16"},
    "tiktok":     {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .14, "t": .09, "b": .22}, "label": "TikTok 9:16"},
    "shorts":     {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .12, "t": .09, "b": .18}, "label": "YouTube Shorts 9:16"},
    "story":      {"w": 1080, "h": 1920, "safe": {"l": .06, "r": .06, "t": .13, "b": .16}, "label": "Instagram Story 9:16"},
    "feed45":     {"w": 1080, "h": 1350, "safe": {"l": .06, "r": .06, "t": .06, "b": .08}, "label": "Instagram feed 4:5"},
    "square":     {"w": 1080, "h": 1080, "safe": {"l": .06, "r": .06, "t": .06, "b": .08}, "label": "Square 1:1"},
    "youtube":    {"w": 1920, "h": 1080, "safe": {"l": .06, "r": .06, "t": .08, "b": .12}, "label": "YouTube 16:9"},
    "youtube4k":  {"w": 3840, "h": 2160, "safe": {"l": .06, "r": .06, "t": .08, "b": .12}, "label": "YouTube 4K 16:9"},
}


def ffmpeg_exe():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def build_html(project: Path, spec: dict) -> Path:
    fmt = FORMATS[spec.get("format", "reel")]
    full = {"w": fmt["w"], "h": fmt["h"], "safe": spec.get("safe", fmt["safe"]), "style": spec.get("style", "brand"),
            "locale": spec.get("locale", "tr-TR"), "duration": spec["duration"], "fps": spec.get("fps", 30)}
    tpl = TEMPLATE.read_text(encoding="utf-8")
    scenes = (project / "scenes.html").read_text(encoding="utf-8")
    extra = (project / "extra.js").read_text(encoding="utf-8") if (project / "extra.js").exists() else ""
    if spec.get("offline"):
        tpl = "\n".join(l for l in tpl.splitlines() if "fonts.googleapis.com" not in l)
    html = tpl.replace("__SCENES__", scenes).replace("__SPEC__", json.dumps(full)).replace(
        "__EXTRA_JS__", f"<script>\n{extra}\n</script>" if extra else "")
    out = project / "_build.html"
    out.write_text(html, encoding="utf-8")
    return out


def render(project: Path, spec: dict, preview: int = 0, scale: float = 1.0):
    from playwright.sync_api import sync_playwright
    fmt = FORMATS[spec.get("format", "reel")]
    fps, dur = int(spec.get("fps", 30)), float(spec["duration"])
    W, H = fmt["w"], fmt["h"]
    html = build_html(project, spec)
    n = int(round(dur * fps))
    frames_idx = list(range(n)) if not preview else [int(i * (n - 1) / max(1, preview - 1)) for i in range(preview)]
    out = project / spec.get("out", "out.mp4")
    pdir = project / "preview"
    t0 = time.time()
    with sync_playwright() as p:
        launch_args = ["--autoplay-policy=no-user-gesture-required", "--disable-web-security",
                       "--allow-file-access-from-files"]
        br, browser, first = None, None, ""
        for ch in (None, "msedge", "chrome"):  # bundled Chromium first, then system Edge / Chrome
            try:
                br = p.chromium.launch(args=launch_args, **({"channel": ch} if ch else {}))
                browser = ch or "chromium"
                break
            except Exception as e:
                if not first:
                    first = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
        if br is None:
            return {"status": "error", "env": "browser", "error": f"No browser could be launched (chromium, msedge, chrome): {first}",
                    "hint": "Playwright browser install is missing or broken (run `python -m playwright install chromium`); "
                            "the ms-playwright folder under LOCALAPPDATA needs a complete chromium_headless_shell (icudtl.dat, *.pak)."}
        page = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
        page.goto(html.as_uri())
        page.wait_for_function("window.__ready !== undefined")
        page.evaluate("window.__ready")
        page.wait_for_timeout(300)
        if preview:
            pdir.mkdir(exist_ok=True)
            paths = []
            for i in frames_idx:
                page.evaluate(f"window.__seek({i / fps})")
                pth = pdir / f"f{i:05d}.png"
                page.screenshot(path=str(pth))
                paths.append(str(pth))
            br.close()
            return {"status": "ok", "mode": "preview", "browser": browser, "frames": paths, "seconds": round(time.time() - t0, 1)}
        ow, oh = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
        cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-"]
        audio = spec.get("audio")
        if audio and (project / audio).exists():
            cmd += ["-i", str(project / audio)]
        cmd += ["-vf", f"scale={ow}:{oh}:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", str(spec.get("crf", 18)),
                "-pix_fmt", "yuv420p", "-r", str(fps)]
        if audio and (project / audio).exists():
            cmd += ["-c:a", "aac", "-b:a", "192k", "-af", f"afade=t=out:st={max(0, dur - .4):.2f}:d=0.4"]
        cmd += ["-t", f"{dur}", "-movflags", "+faststart", str(out)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in frames_idx:
            page.evaluate(f"window.__seek({i / fps})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=95))
        ff.stdin.close()
        rc = ff.wait()
        br.close()
    if rc != 0:
        return {"status": "error", "error": f"ffmpeg exit {rc}"}
    return {"status": "ok", "mode": "video", "browser": browser, "out": str(out), "frames": n, "w": ow, "h": oh, "fps": fps,
            "seconds": round(time.time() - t0, 1)}


def selftest():
    """Offline: HTML assembly from a temp project (no browser, no ffmpeg) and format table sanity."""
    import tempfile
    failures = []
    if "reel" not in FORMATS or FORMATS["reel"]["w"] * 16 != FORMATS["reel"]["h"] * 9:
        failures.append("reel format missing or not 9:16")
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp)
        (proj / "scenes.html").write_text("<section>scene</section>", encoding="utf-8")
        built = build_html(proj, {"format": "reel", "duration": 2}).read_text(encoding="utf-8")
        if "__SCENES__" in built or "__SPEC__" in built or "<section>scene</section>" not in built:
            failures.append("build_html left placeholders or dropped scenes")
    return {"status": "ok" if not failures else "fail", "selftest": "motion_render.py", "failures": failures}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", help="project folder with spec.json + scenes.html")
    ap.add_argument("--preview-frames", type=int, default=0, help="write N evenly spaced PNG frames instead of a video")
    ap.add_argument("--scale", type=float, default=1.0, help="output scale (0.5 = half size draft)")
    ap.add_argument("--list-formats", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline self-check (no browser/ffmpeg)")
    a = ap.parse_args()
    if a.selftest:
        res = selftest()
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["status"] == "ok" else 1)
    if a.list_formats or not a.project:
        res = {"status": "ok", "formats": FORMATS}
    else:
        proj = Path(a.project).resolve()
        try:
            spec = json.loads((proj / "spec.json").read_text(encoding="utf-8"))
            if spec.get("format", "reel") not in FORMATS:
                raise ValueError(f"unknown format {spec.get('format')}")
            if not 1 <= float(spec["duration"]) <= 180:
                raise ValueError("duration must be 1-180 s")
            res = render(proj, spec, a.preview_frames, a.scale)
        except Exception as e:  # report, do not crash the loop
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False, indent=None if a.json else 2))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
