"""video-gen renderer: HTML/WebGL scenes -> frames (Playwright Chromium) -> MP4/GIF/Poster (bundled ffmpeg).

Project folder layout (see references/code-mode.md):
  spec.toon    {"format": "youtube", "duration": 25, "fps": 30, "style": "studio",
                "capture": "png", "crf": 16, "preset": "medium", "webgl": true,
                "audio": "audio.wav", "out": "out.mp4"}
  scenes.html  the .scene blocks (inserted into templates/scene.html)
  extra.js     optional <script> with window.__extraReady and async window.SCENE_UPDATE hooks
  assets/      images, webm clips, svg, local JS modules (e.g. three.min.js)

Usage:
  python motion_render.py <project> [--preview-frames 6] [--scale 0.5] [--json]
  python motion_render.py <project> --gif demo.gif --gif-fps 15 --gif-width 960 --json
  python motion_render.py <project> --poster poster.png --poster-at 1.2 --json
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "scene.toon"

def _toon_codec():
    """TOON codec shared with the sibling welcome skill (welcome/scripts/_toon.py)."""
    here = Path(__file__).resolve().parent
    for folder in (here, here.parents[1] / "welcome" / "scripts", *(p / "tools" for p in here.parents)):
        if (folder / "_toon.py").is_file():
            sys.path.insert(0, str(folder))
            try:
                import _toon
                return _toon
            finally:
                sys.path.pop(0)
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json data file into Python objects."""
    p = Path(path)
    txt = p.read_text(encoding="utf-8-sig")
    return json.loads(txt) if p.suffix.lower() == ".json" else _toon_codec().loads(txt)


def project_file(proj, stem):
    """<proj>/<stem>.toon when present, else the legacy <stem>.json."""
    toon, legacy = Path(proj) / f"{stem}.toon", Path(proj) / f"{stem}.json"
    return legacy if legacy.exists() and not toon.exists() else toon


# Platform presets: size + safe area (fractions of W/H kept clear of platform UI).
FORMATS = {
    "reel":       {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .12, "t": .11, "b": .20}, "label": "Instagram Reels 9:16"},
    "tiktok":     {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .14, "t": .09, "b": .22}, "label": "TikTok 9:16"},
    "shorts":     {"w": 1080, "h": 1920, "safe": {"l": .07, "r": .12, "t": .09, "b": .18}, "label": "YouTube Shorts 9:16"},
    "story":      {"w": 1080, "h": 1920, "safe": {"l": .06, "r": .06, "t": .13, "b": .16}, "label": "Instagram Story 9:16"},
    "feed45":     {"w": 1080, "h": 1350, "safe": {"l": .06, "r": .06, "t": .06, "b": .08}, "label": "Instagram feed 4:5"},
    "square":     {"w": 1080, "h": 1080, "safe": {"l": .06, "r": .06, "t": .06, "b": .08}, "label": "Square 1:1"},
    "youtube":    {"w": 1920, "h": 1080, "safe": {"l": .05, "r": .05, "t": .06, "b": .08}, "label": "YouTube 16:9"},
    "linkedin":   {"w": 1920, "h": 1080, "safe": {"l": .05, "r": .05, "t": .06, "b": .08}, "label": "LinkedIn 16:9 Launch"},
    "github":     {"w": 1280, "h": 720,  "safe": {"l": .05, "r": .05, "t": .06, "b": .08}, "label": "GitHub README 16:9"},
    "youtube4k":  {"w": 3840, "h": 2160, "safe": {"l": .05, "r": .05, "t": .06, "b": .08}, "label": "YouTube 4K 16:9"},
}


def ffmpeg_exe():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def build_html(project: Path, spec: dict) -> Path:
    fmt = FORMATS[spec.get("format", "reel")]
    full = {
        "w": fmt["w"],
        "h": fmt["h"],
        "safe": spec.get("safe", fmt["safe"]),
        "style": spec.get("style", "brand"),
        "locale": spec.get("locale", "en-US"),
        "duration": float(spec["duration"]),
        "fps": int(spec.get("fps", 30)),
    }
    tpl = read_data(TEMPLATE)["html"]
    scenes = (project / "scenes.html").read_text(encoding="utf-8")
    extra = (project / "extra.js").read_text(encoding="utf-8") if (project / "extra.js").exists() else ""
    head_extra = spec.get("head_html", "")
    if spec.get("offline"):
        tpl = "\n".join(l for l in tpl.splitlines() if "fonts.googleapis.com" not in l)
    html = (
        tpl.replace("__HEAD_EXTRA__", head_extra)
        .replace("__SCENES__", scenes)
        .replace("__SPEC__", json.dumps(full))
        .replace("__EXTRA_JS__", f"<script>\n{extra}\n</script>" if extra else "")
    )
    out = project / "_build.html"
    out.write_text(html, encoding="utf-8")
    return out


def _launch_args(spec: dict) -> list[str]:
    args = [
        "--autoplay-policy=no-user-gesture-required",
        "--disable-web-security",
        "--allow-file-access-from-files",
        "--hide-scrollbars",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
        "--font-render-hinting=none",
    ]
    webgl = spec.get("webgl", True)
    backend = spec.get("webgl_backend", "swiftshader")
    if webgl:
        args += ["--enable-webgl", "--ignore-gpu-blocklist"]
        if backend == "swiftshader":
            args += ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        elif backend == "vulkan":
            args += ["--use-angle=vulkan", "--enable-features=Vulkan,UseSkiaRenderer"]
    return args


def _launch_browser(p, spec: dict):
    args = _launch_args(spec)
    first = ""
    for ch in (None, "msedge", "chrome"):  # bundled Chromium first, then system Edge / Chrome
        try:
            br = p.chromium.launch(args=args, **({"channel": ch} if ch else {}))
            return br, ch or "chromium", ""
        except Exception as e:
            if not first:
                first = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    return None, None, first


def export_gif(video_path: Path, gif_path: Path, start_s: float = 0.0, duration_s: float = 0.0,
               fps: int = 15, width: int = 960) -> dict:
    """Two-pass high-quality palettegen/paletteuse GIF export for GitHub READMEs and docs."""
    palette = gif_path.with_suffix(".palette.png")
    vf_base = f"fps={fps},scale={width}:-1:flags=lanczos"
    trim = []
    if start_s > 0:
        trim += ["-ss", f"{start_s:.3f}"]
    if duration_s > 0:
        trim += ["-t", f"{duration_s:.3f}"]
    try:
        subprocess.run(
            [ffmpeg_exe(), "-y", "-loglevel", "error", *trim, "-i", str(video_path),
             "-vf", f"{vf_base},palettegen=max_colors=256:stats_mode=diff", str(palette)],
            check=True,
        )
        subprocess.run(
            [ffmpeg_exe(), "-y", "-loglevel", "error", *trim, "-i", str(video_path), "-i", str(palette),
             "-lavfi", f"{vf_base}[x];[x][1:v]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
             "-loop", "0", str(gif_path)],
            check=True,
        )
    finally:
        if palette.exists():
            palette.unlink()
    return {"status": "ok", "gif": str(gif_path), "size_mb": round(gif_path.stat().st_size / 1e6, 2)}


def export_poster(video_path: Path, poster_path: Path, at_s: float = 1.0) -> dict:
    """Extract a lossless PNG poster frame from a rendered MP4."""
    subprocess.run(
        [ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{max(0.0, at_s):.3f}",
         "-i", str(video_path), "-frames:v", "1", str(poster_path)],
        check=True,
    )
    return {"status": "ok", "poster": str(poster_path), "size_kb": round(poster_path.stat().st_size / 1024, 1)}


def render(project: Path, spec: dict, preview: int = 0, scale: float = 1.0,
           fps_override: int = 0, start_s: float = 0.0, end_s: float = 0.0):
    from playwright.sync_api import sync_playwright
    fmt = FORMATS[spec.get("format", "reel")]
    fps = int(fps_override or spec.get("fps", 30))
    dur = float(spec["duration"])
    W, H = fmt["w"], fmt["h"]
    capture = str(spec.get("capture", "png")).lower()
    if capture not in ("png", "jpeg"):
        capture = "png"

    html = build_html(project, spec)
    n_total = int(round(dur * fps))
    i0 = max(0, int(round(start_s * fps))) if start_s > 0 else 0
    i1 = min(n_total, int(round(end_s * fps))) if end_s > 0 else n_total
    if preview:
        span = max(1, i1 - i0 - 1)
        frames_idx = [i0 + int(k * span / max(1, preview - 1)) for k in range(preview)]
    else:
        frames_idx = list(range(i0, i1))

    out = project / spec.get("out", "out.mp4")
    pdir = project / "preview"
    t0 = time.time()

    with sync_playwright() as p:
        br, browser, first = _launch_browser(p, spec)
        if br is None:
            return {
                "status": "error",
                "env": "browser",
                "error": f"No browser could be launched (chromium, msedge, chrome): {first}",
                "hint": "Playwright browser install is missing or broken (run `python -m playwright install chromium`); "
                        "the ms-playwright folder under LOCALAPPDATA needs a complete chromium_headless_shell (icudtl.dat, *.pak).",
            }
        ff = None
        try:
            page = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            page.goto(html.as_uri(), wait_until="load")
            page.wait_for_function("window.__ready !== undefined", timeout=30000)
            page.evaluate("async () => { await window.__ready; if (window.__extraReady) await window.__extraReady; }")
            page.wait_for_timeout(150)

            if preview:
                pdir.mkdir(exist_ok=True)
                paths = []
                for idx in frames_idx:
                    t_sec = min(dur, idx / fps)
                    page.evaluate("async (t) => await window.__seek(t)", t_sec)
                    pth = pdir / f"f{idx:05d}.png"
                    page.screenshot(path=str(pth), type="png")
                    paths.append(str(pth))
                return {
                    "status": "ok",
                    "mode": "preview",
                    "browser": browser,
                    "frames": paths,
                    "seconds": round(time.time() - t0, 1),
                }

            ow, oh = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
            seg_dur = len(frames_idx) / fps
            vcodec = "png" if capture == "png" else "mjpeg"
            cmd = [
                ffmpeg_exe(), "-y", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", vcodec, "-framerate", str(fps), "-i", "-",
            ]
            audio = spec.get("audio")
            has_audio = bool(audio and (project / audio).exists())
            if has_audio:
                if start_s > 0:
                    cmd += ["-ss", f"{start_s:.3f}"]
                cmd += ["-i", str(project / audio)]

            vf = f"scale={ow}:{oh}:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"
            cmd += [
                "-vf", vf,
                "-c:v", "libx264",
                "-profile:v", "high",
                "-level", "4.1",
                "-preset", str(spec.get("preset", "medium")),
                "-crf", str(spec.get("crf", 16)),
                "-colorspace", "bt709",
                "-color_primaries", "bt709",
                "-color_trc", "bt709",
                "-color_range", "tv",
                "-pix_fmt", "yuv420p",
                "-r", str(fps),
            ]
            if has_audio:
                fade_st = max(0.0, seg_dur - 0.35)
                cmd += [
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                    "-af", f"afade=t=out:st={fade_st:.2f}:d=0.35",
                ]
            cmd += ["-t", f"{seg_dur:.4f}", "-movflags", "+faststart", str(out)]

            ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            shot_kwargs = {"type": "png"} if capture == "png" else {"type": "jpeg", "quality": 95}
            total = len(frames_idx)
            step_log = max(1, total // 10)
            for pos, idx in enumerate(frames_idx):
                t_sec = min(dur, idx / fps)
                page.evaluate("async (t) => await window.__seek(t)", t_sec)
                ff.stdin.write(page.screenshot(**shot_kwargs))
                if (pos + 1) % step_log == 0 or pos + 1 == total:
                    elapsed = round(time.time() - t0, 1)
                    print(f"[video-gen] frame {pos + 1}/{total} ({elapsed}s)", file=sys.stderr, flush=True)
            ff.stdin.close()
            rc = ff.wait()
            ff = None
        finally:
            if ff is not None:
                try:
                    if ff.stdin:
                        ff.stdin.close()
                    ff.kill()
                except Exception:
                    pass
            br.close()

    if rc != 0:
        return {"status": "error", "error": f"ffmpeg exit {rc}"}
    return {
        "status": "ok",
        "mode": "video",
        "browser": browser,
        "capture": capture,
        "out": str(out),
        "frames": len(frames_idx),
        "w": ow,
        "h": oh,
        "fps": fps,
        "seconds": round(time.time() - t0, 1),
    }


def selftest():
    """Offline: HTML assembly from a temp project (no browser, no ffmpeg) and format table sanity."""
    import tempfile
    failures = []
    if "reel" not in FORMATS or FORMATS["reel"]["w"] * 16 != FORMATS["reel"]["h"] * 9:
        failures.append("reel format missing or not 9:16")
    for name in ("youtube", "linkedin", "github"):
        if name not in FORMATS or FORMATS[name]["w"] * 9 != FORMATS[name]["h"] * 16:
            failures.append(f"{name} format missing or not 16:9")
    args = _launch_args({"webgl": True, "webgl_backend": "swiftshader"})
    if "--enable-unsafe-swiftshader" not in args:
        failures.append("swiftshader WebGL launch arg missing")
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp)
        (proj / "scenes.html").write_text("<section>scene</section>", encoding="utf-8")
        built = build_html(proj, {"format": "youtube", "duration": 2, "style": "studio"}).read_text(encoding="utf-8")
        if "__SCENES__" in built or "__SPEC__" in built or "__HEAD_EXTRA__" in built or "<section>scene</section>" not in built:
            failures.append("build_html left placeholders or dropped scenes")
    return {"status": "ok" if not failures else "fail", "selftest": "motion_render.py", "failures": failures}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", help="project folder with spec.toon + scenes.html")
    ap.add_argument("--preview-frames", type=int, default=0, help="write N evenly spaced PNG frames instead of a video")
    ap.add_argument("--scale", type=float, default=1.0, help="output scale (0.5 = half size draft)")
    ap.add_argument("--fps", type=int, default=0, help="override spec fps")
    ap.add_argument("--start-s", type=float, default=0.0, help="optional slice start time in seconds")
    ap.add_argument("--end-s", type=float, default=0.0, help="optional slice end time in seconds")
    ap.add_argument("--gif", default="", help="export a looping GIF from the rendered MP4 to this path")
    ap.add_argument("--gif-start", type=float, default=0.0, help="GIF start offset (s)")
    ap.add_argument("--gif-dur", type=float, default=0.0, help="GIF duration (s, 0 = full)")
    ap.add_argument("--gif-fps", type=int, default=15, help="GIF frame rate")
    ap.add_argument("--gif-width", type=int, default=960, help="GIF width in px")
    ap.add_argument("--poster", default="", help="extract PNG poster frame from the rendered MP4")
    ap.add_argument("--poster-at", type=float, default=1.0, help="poster timestamp in seconds")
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
            spec = read_data(project_file(proj, "spec"))
            if spec.get("format", "reel") not in FORMATS:
                raise ValueError(f"unknown format {spec.get('format')}")
            if not 1 <= float(spec["duration"]) <= 180:
                raise ValueError("duration must be 1-180 s")
            vid = proj / spec.get("out", "out.mp4")
            if (a.gif or a.poster) and not a.preview_frames and vid.exists() and not (a.start_s or a.end_s or a.fps):
                res = {"status": "ok", "mode": "post", "out": str(vid)}
            else:
                res = render(proj, spec, a.preview_frames, a.scale, a.fps, a.start_s, a.end_s)
            if res.get("status") == "ok" and a.gif and vid.exists():
                gpath = Path(a.gif) if Path(a.gif).is_absolute() else proj / a.gif
                res["gif_export"] = export_gif(vid, gpath, a.gif_start, a.gif_dur, a.gif_fps, a.gif_width)
            if res.get("status") == "ok" and a.poster and vid.exists():
                ppath = Path(a.poster) if Path(a.poster).is_absolute() else proj / a.poster
                res["poster_export"] = export_poster(vid, ppath, a.poster_at)
        except Exception as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False, indent=None if a.json else 2))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
