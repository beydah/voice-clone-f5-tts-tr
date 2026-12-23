"""video-gen renderer: HTML/WebGL scenes -> frames (Playwright Chromium) -> MP4/GIF/Poster (bundled ffmpeg).

Project folder layout (see references/code-mode.md):
  spec.toon    {"format": "youtube", "duration": 25, "fps": 30, "style": "studio",
                "capture": "png", "crf": 16, "preset": "medium", "webgl": true,
                "audio": "audio.wav", "out": "out.mp4"}
  scenes.html  the .scene blocks (inserted into templates/scene.html)
  extra.js     optional <script> with window.__extraReady and async window.SCENE_UPDATE hooks
  assets/      images, webm clips, svg, local JS modules (e.g. three.min.js)

Usage:
  python motion_render.py reel new <dir> --name <reel> --font sora --install   # default reel pipeline (HTML + GSAP)
  python motion_render.py reel check <reel.html> --json
  python motion_render.py reel render <reel.html> --audio <reel.wav> --out <reel.mp4> --json
  python motion_render.py <project> [--preview-frames 6] [--scale 0.5] [--json]
  python motion_render.py <project> --gif demo.gif --gif-fps 15 --gif-width 960 --json
  python motion_render.py <project> --poster poster.png --poster-at 1.2 --json
"""
from __future__ import annotations

import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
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


# ---------------- reel: HTML + GSAP composition -> check -> HyperFrames render -> -14 LUFS -> contact sheet ----------------
HYPERFRAMES_VERSION = "0.10.61"  # Apache-2.0, needs Node 22.19+; test one composition before raising it
REEL_SAFE = (60, 205, 60, 380)   # left, top, right, bottom px kept clear of the platform UI at 1080x1920
REEL_MIN_FONT, REEL_COVER_FONT, REEL_MIN_CLOSE = 26, 56, 3.0

_REEL_LAYOUT_JS = """
([t, cover]) => {
  const tl = window.__timelines.main, st = document.querySelector('[data-composition-id]').getBoundingClientRect();
  const shown = e => { for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const c = getComputedStyle(n);
      if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < 0.6) return false; } return true; };
  const box = () => { const o = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const n = w.currentNode, e = n.parentElement; if (!n.data.trim() || /^(SCRIPT|STYLE)$/.test(e.tagName)) continue;
      const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (b.width) o.push({ e, s: n.data.trim(), b }); }
    return o; };
  // hidden only by something painted: transparent headline boxes stacked on each other do not cover
  const paints = n => { const c = getComputedStyle(n), alpha = +((c.backgroundColor.match(/[\\d.]+/g) || [])[3] ?? 1);
    return shown(n) && (/^(IMG|CANVAS|VIDEO)$/.test(n.tagName) || (n instanceof SVGGeometryElement ? c.fill !== 'none' && +c.fillOpacity > .5 : c.backgroundImage !== 'none' || alpha > .5)); };
  const covered = (e, x, y) => { for (const n of document.elementsFromPoint(x, y)) { if (n.contains(e) || e.contains(n)) return false; if (paints(n)) return true; } return false; };
  tl.seek(t); const a = box(); tl.seek(t + 0.04); const c = new Map(box().map(x => [x.e, x.b])); tl.seek(t);
  const out = [];
  for (const { e, s, b } of a) { const d = c.get(e); if (!d || !shown(e)) continue;
    if (!cover && Math.abs(d.x - b.x) + Math.abs(d.y - b.y) + Math.abs(d.width - b.width) > 1.5) continue;
    const x = b.x + b.width / 2, y = b.y + b.height / 2; if (covered(e, x, y)) continue;
    let clip = 0, hid = false; for (let n = e; n && n !== document.body; n = n.parentElement) { const k = getComputedStyle(n);
      if (k.overflowX === 'hidden' && !n.hasAttribute('data-composition-id')) { const q = n.getBoundingClientRect();
        if (y < q.top || y > q.bottom) hid = true; clip = Math.max(clip, b.right - q.right); } }
    if (hid) continue;
    const font = parseFloat(getComputedStyle(e).fontSize), pad = Math.min(b.height * .15, font * .15);  // drop the empty line-box margin above and below the glyphs
    out.push({ text: s, x: b.x, y: b.y + pad, r: b.right, b: b.bottom - pad, clip, font }); }
  return out;
}"""


def reel_static(html: str) -> dict:
    """Browser-free checks: size, timeline name, determinism, local files, beat-aligned cuts, closing hold."""
    err, warn = [], []
    m = {k: re.search(rf'data-{k}="([\d.]+)"', html) for k in ("width", "height", "duration", "fps")}
    miss = [k for k, v in m.items() if not v]
    if miss:
        err.append("root element misses: " + ", ".join(f"data-{k}" for k in miss))
    cid = re.search(r'data-composition-id="([^"]+)"', html)
    if not cid or cid.group(1) != "main":
        err.append('data-composition-id must be "main" (same key as window.__timelines.main)')
    for bad in ("Math.random", "Date.now", "new Date", "setInterval", "requestAnimationFrame"):
        if bad in html:
            err.append(f"not deterministic: {bad}")
    if re.search(r'(?:src|href)="https?://|url\(["\']?https?://', html):
        err.append("remote file: fonts, scripts and images must be local")
    if re.search(r"(?:say|up|pop|drive|fromTo|to)\([^;\n]*,\s*-\d*\.\d+\s*[,)]\s*;?\s*$", html, re.M):
        err.append("negative start time: GSAP shifts the whole timeline")
    dur = float(m["duration"].group(1)) if m["duration"] else 0.0
    c = re.search(r'id="cues">(.*?)</script>', html, re.S)
    if c and dur:
        try:
            j = json.loads(c.group(1))
            beat, cuts = 60 / j["bpm"], j.get("cuts") or []
            late = [k for t, k in j["cues"] if not 0 <= t <= dur]
        except (ValueError, KeyError, TypeError) as e:
            err.append(f"cues block unreadable: {type(e).__name__}: {e}")
        else:
            if late:
                err.append(f"effects outside 0..{dur:g} s: {', '.join(late)}")
            off = [x for x in cuts if abs(x / beat - round(x / beat)) * beat > .05]
            if off:
                warn.append(f"cuts off the beat ({beat:.3f} s): {', '.join(f'{x:g}' for x in off)}")
            if cuts and dur - cuts[-1] < REEL_MIN_CLOSE:
                warn.append(f"closing scene holds {dur - cuts[-1]:.1f} s, CTA needs {REEL_MIN_CLOSE:g} s or more")
    return {"errors": err, "warnings": warn, **{k: float(v.group(1)) if v else None for k, v in m.items()}}


def reel_judge(samples: list, width: int, height: int, safe: tuple = REEL_SAFE) -> dict:
    """samples = [(t, [text boxes])]: clipped or off-frame text is an error; unsafe area or tiny type a warning."""
    err, warn = {}, {}
    for t, boxes in samples:
        for b in boxes:
            key = re.sub(r"\d+", "#", b["text"]) if b["text"].isdigit() else b["text"][:40]  # one line per counter
            if b["r"] <= 0 or b["x"] >= width or b["b"] <= 0 or b["y"] >= height:
                continue  # parked outside the stage
            if b["clip"] > 3:
                err.setdefault(f"clipped text: {key}", t)
            elif b["x"] < -2 or b["r"] > width + 2 or b["y"] < -2 or b["b"] > height + 2:
                err.setdefault(f"off frame: {key}", t)
            elif b["x"] < safe[0] or b["r"] > width - safe[2] or b["y"] < safe[1] or b["b"] > height - safe[3]:
                warn.setdefault(f"outside safe area: {key}", t)
            if b.get("font", 99) < REEL_MIN_FONT:
                warn.setdefault(f"type under {REEL_MIN_FONT} px: {key}", t)
    fmt = lambda d: [f"{k} ({v:.2f} s)" for k, v in d.items()]
    return {"errors": fmt(err), "warnings": fmt(warn)}


def reel_layout(html: Path, step: float, width: int, height: int):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height})
        js: list = []
        pg.on("pageerror", lambda e: js.append(f"JS error: {e}"))
        pg.on("requestfailed", lambda r: js.append(f"missing file: {r.url.rsplit('/', 1)[-1]}"))
        pg.goto(html.resolve().as_uri())
        pg.evaluate("Promise.all([...document.fonts].map(f => f.load().catch(() => 0)))")
        dur = pg.evaluate("window.__timelines && window.__timelines.main ? window.__timelines.main.duration() : 0")
        out = [(i * step, pg.evaluate(_REEL_LAYOUT_JS, [i * step, False])) for i in range(int(dur / step))] if dur else []
        cover = pg.evaluate(_REEL_LAYOUT_JS, [0, True]) if dur else []
        b.close()
    return dur, out, cover, js


def reel_check(html: Path, step: float = .25) -> dict:
    st = reel_static(html.read_text(encoding="utf-8"))
    res = {"status": "fail", "composition": html.name, "duration": st["duration"], "errors": list(st["errors"]), "warnings": list(st["warnings"])}
    if not res["errors"]:
        w, h = int(st["width"]), int(st["height"])
        dur, samples, cover, js = reel_layout(html, step, w, h)
        safe = REEL_SAFE if (w, h) == (1080, 1920) else tuple(int(x) for x in (w * .05, h * .06, w * .05, h * .08))
        j = reel_judge(samples, w, h, safe)
        res["errors"] = js + j["errors"]
        res["warnings"] += j["warnings"]
        if abs(dur - st["duration"]) > .02:
            res["errors"].append(f"timeline {dur:.2f} s, data-duration {st['duration']:.2f} s")
        if not any(b["font"] >= REEL_COVER_FONT and b["x"] >= 0 and b["r"] <= w and 0 <= b["y"] < h for b in cover):
            res["errors"].append("frame 0 shows no readable headline (it is the cover): start it with say(tl, id, 0, end)")
    if not res["errors"]:
        res["status"] = "ok"
    return res


def reel_cmd(folder: Path, comp: str, out: Path, workers: int, quality: str) -> list[str]:
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    return [npx, "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "render", str(folder), "-c", comp, "-o", str(out),
            "-w", str(workers), "-q", quality, "--quiet"]


def _loudness(ff: str, src: Path) -> dict:
    r = subprocess.run([ff, "-nostdin", "-hide_banner", "-i", str(src), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])


def reel_render(html: Path, out: Path, audio: Path | None, workers: int, quality: str, step: float) -> dict:
    res = reel_check(html, step)
    if res["status"] != "ok":
        return res
    ff, dur = shutil.which("ffmpeg") or ffmpeg_exe(), res["duration"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "raw.mp4"
        r = subprocess.run(reel_cmd(html.parent.resolve(), html.name, raw, workers, quality), cwd=td, capture_output=True, text=True,  # cwd: Chrome drops debug.log there
                           encoding="utf-8", errors="replace", env={**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_NO_TELEMETRY": "1"})
        if r.returncode or not raw.exists():
            return {**res, "status": "fail", "errors": ["render: " + (r.stderr or r.stdout)[-600:]]}
        cmd = [ff, "-nostdin", "-v", "error", "-y", "-i", str(raw)]
        if audio:
            m = _loudness(ff, audio)
            cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-af",
                    f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                    f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(dur)]
        subprocess.run([*cmd, "-c:v", "copy", "-movflags", "+faststart", str(out)], check=True)
    sheet = out.with_suffix(".jpg")
    rows = -(-int(dur * 2 + 1) // 10)
    subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", str(out), "-vf", f"fps=2,scale=240:-2,tile=10x{rows}",
                    "-frames:v", "1", str(sheet)], check=True)
    res.update(output=str(out), contact_sheet=str(sheet))
    import motion_check  # late: motion_check imports this module
    res["warnings"] += motion_check.check_flashes(out, 30)
    if audio:
        m = _loudness(ff, out)
        res["loudness"] = {"lufs": float(m["input_i"]), "true_peak": float(m["input_tp"])}
        if abs(res["loudness"]["lufs"] + 14) > 1 or res["loudness"]["true_peak"] > -1:
            res["warnings"].append("loudness outside -14 +/- 1 LUFS or true peak above -1 dBTP")
    return res


def reel_new(folder: Path, name: str, font: str, source: Path | None, install: bool) -> dict:
    """Write the starter composition and shared/ helpers; never overwrites an existing file."""
    tpl = read_data(TEMPLATE)
    sh = folder / "shared"
    (sh / "fonts").mkdir(parents=True, exist_ok=True)
    pkg = f"@fontsource-variable/{font}"
    if source:
        for f in [source / "gsap.min.js", source / "logo.svg", *(source / "fonts").glob(f"{font}-latin*-wght-normal.woff2")]:
            dst = sh / ("fonts" if f.suffix == ".woff2" else "") / f.name
            if f.is_file() and not dst.exists():
                shutil.copy2(f, dst)
    elif install:
        npm = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
        with tempfile.TemporaryDirectory() as td:
            subprocess.run([npm, "install", "--silent", "--no-audit", "--no-fund", "--ignore-scripts", "--prefix", td, "gsap", pkg], check=True, capture_output=True)
            nm = Path(td) / "node_modules"
            for f in [nm / "gsap/dist/gsap.min.js", *(nm / pkg / "files").glob(f"{font}-latin*-wght-normal.woff2")]:
                dst = sh / ("fonts" if f.suffix == ".woff2" else "") / f.name
                if not dst.exists():
                    shutil.copy2(f, dst)
    face = "".join(f"@font-face{{font-family:ReelFont;src:url('fonts/{font}-{sub}-wght-normal.woff2') format('woff2');font-weight:100 900;unicode-range:{rng};font-display:block}}\n"
                   for sub, rng in (("latin-ext", "U+0100-02FF,U+1E00-1EFF,U+20A0-20C0"),
                                    ("latin", "U+0000-00FF,U+0131,U+0152-0153,U+2000-206F,U+20AC,U+2122,U+2190-2199")))
    wrote = []
    for f, txt in ((folder / f"{name}.html", tpl["reel_html"]), (sh / "reel.js", tpl["reel_js"]), (sh / "reel.css", face + tpl["reel_css"])):
        if not f.exists():
            f.write_text(txt, encoding="utf-8", newline="\n")
            wrote.append(f.name)
    missing = [x for x in ("gsap.min.js", f"fonts/{font}-latin-wght-normal.woff2", f"fonts/{font}-latin-ext-wght-normal.woff2") if not (sh / x).is_file()]
    res = {"status": "ok", "composition": str(folder / f"{name}.html"), "wrote": wrote, "missing": missing}
    if missing:
        res["next"] = "rerun with --install (npm download) or --from <shared folder of an earlier reel>"
    return res


def reel_main(argv) -> int:
    ap = argparse.ArgumentParser(prog="motion_render.py reel", description="Default reel pipeline: HTML + GSAP composition rendered with HyperFrames.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="write a working 12 s starter composition + shared helpers")
    n.add_argument("folder", type=Path); n.add_argument("--name", default="reel"); n.add_argument("--font", default="sora", help="fontsource variable font id")
    n.add_argument("--from", dest="source", type=Path, help="copy GSAP and fonts from an earlier reel's shared folder")
    n.add_argument("--install", action="store_true", help="download GSAP and the font with npm")
    c = sub.add_parser("check", help="static + layout checks, no render")
    r = sub.add_parser("render", help="check, render, normalise audio, contact sheet")
    for x in (c, r):
        x.add_argument("composition", type=Path); x.add_argument("--step", type=float, default=.25)
    r.add_argument("--out", type=Path, required=True); r.add_argument("--audio", type=Path)
    r.add_argument("--workers", type=int, default=3); r.add_argument("--quality", default="delivery", choices=["draft", "looks", "delivery"])
    for x in (n, c, r):
        x.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = (reel_new(a.folder, a.name, a.font, a.source, a.install) if a.cmd == "new" else
               reel_check(a.composition, a.step) if a.cmd == "check" else
               reel_render(a.composition, a.out, a.audio, a.workers, a.quality, a.step))
    except Exception as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False, indent=None if a.json else 2))
    return 0 if res["status"] == "ok" else 1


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
        reel_new(proj / "r", "reel", "sora", None, False)
        st = reel_static((proj / "r" / "reel.html").read_text(encoding="utf-8"))
        if st["errors"] or st["warnings"]:
            failures.append(f"reel starter: {st['errors'] + st['warnings']}")
    return {"status": "ok" if not failures else "fail", "selftest": "motion_render.py", "failures": failures}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "reel":
        sys.exit(reel_main(sys.argv[2:]))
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
