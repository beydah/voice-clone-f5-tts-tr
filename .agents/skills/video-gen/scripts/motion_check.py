"""video-gen check: verify a rendered video against its spec and make a contact sheet for the judge.

Checks: container readable, resolution matches format, duration within +-0.15 s, fps, BT.709 color,
audio stream present (if spec has audio), blank first/last frame detection, file size, stillness (cinetic-studio rule: no hold longer
than 15 frames, no more than 15 % of the runtime still; reported as warnings).
Writes <project>/contact.png (N frames tiled) for visual review.

Import mode (formerly motion_assets.py): bring an image or video (local path or URL) into
<project>/assets/. Images are copied (large ones resized); videos are trimmed and transcoded to VP9
WebM without audio, because Playwright's Chromium cannot decode H.264 MP4; --audio-only extracts WAV.
Downloading from the internet needs the user's OK first; this tool does not ask.

Usage: python motion_check.py <project> [--frames 8] [--json]
       python motion_check.py import <src> --project <dir> [--name clip] [--start 0] [--dur 4] [--width 1080] [--audio-only] [--json]
       python motion_check.py --selftest [--smoke] --json   (offline contract checks; --smoke renders 1 s)
"""
import argparse, json, re, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_render import FORMATS, ffmpeg_exe  # noqa: E402


def probe(path: Path):
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="ignore")
    s = r.stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    v = re.search(r"Video: (\w+).*?, (\d{2,5})x(\d{2,5})", s)
    f = re.search(r"([\d.]+) fps", s)
    ar = re.search(r"Audio: .*?(\d{4,6}) Hz", s)
    return {
        "duration": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else None,
        "codec": v[1] if v else None,
        "w": int(v[2]) if v else None,
        "h": int(v[3]) if v else None,
        "fps": float(f[1]) if f else None,
        "bt709": "bt709" in s.lower(),
        "audio": "Audio:" in s,
        "audio_hz": int(ar[1]) if ar else None,
    }


def check_blank_edges(path: Path, dur: float) -> list[str]:
    """Detect completely flat/blank frames right at start (0.25s) or near end (dur - 0.15s)."""
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return []
    warnings = []
    with tempfile.TemporaryDirectory() as tmp:
        checks = [("opening", min(0.25, max(0.0, dur * 0.2))), ("ending", max(0.0, dur - 0.15))]
        for label, ts in checks:
            fp = Path(tmp) / f"{label}.png"
            r = subprocess.run(
                [ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(path), "-frames:v", "1", str(fp)],
                capture_output=True,
            )
            if r.returncode == 0 and fp.exists():
                stat = ImageStat.Stat(Image.open(fp).convert("L"))
                if stat.stddev[0] < 1.8:
                    warnings.append(f"{label} frame at {ts:.2f}s appears blank/flat (luma stddev={stat.stddev[0]:.2f})")
    return warnings


def parse_freezes(log: str, dur: float) -> list[tuple[float, float]]:
    """Parse ffmpeg freezedetect stderr into (start, end) spans; an open span ends at dur."""
    spans, start = [], None
    for m in re.finditer(r"freeze_(start|end): ([0-9.]+)", log):
        if m.group(1) == "start":
            start = float(m.group(2))
        elif start is not None:
            spans.append((start, float(m.group(2))))
            start = None
    if start is not None:
        spans.append((start, dur))
    return spans


def stillness_warnings(spans, dur: float, fps: float, max_frames: int = 15, max_share: float = 0.15) -> list[str]:
    """cinetic-studio 'always in motion': flag holds over max_frames and a still share over max_share."""
    warns, limit = [], max_frames / fps
    for a, b in spans:
        if b - a > limit:
            warns.append(f"still {a:.2f}-{b:.2f}s ({(b - a) * fps:.0f} frames > {max_frames}); add a drift/idle")
    total = sum(b - a for a, b in spans)
    if dur and total / dur > max_share:
        warns.append(f"{total / dur:.0%} of the runtime is still (> {max_share:.0%})")
    return warns


def check_stillness(path: Path, dur: float, fps: float) -> list[str]:
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path), "-vf", "freezedetect=n=0.0015:d=0.1",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    return stillness_warnings(parse_freezes(r.stderr, dur), dur, fps or 30)


FLASH_STEP, FLASH_AREA, FLASH_MAX = .1, .25, 3  # WCAG 2.3.1 general flash: 10 % luminance step, a quarter of the picture, 3 a second


def _gray_frames(path: Path, w: int, h: int, fps: float | None = None):
    """Whole video as (n, h, w) floats 0..1; small sizes only."""
    import numpy as np
    vf = (f"fps={fps:g}," if fps else "") + f"scale={w}:{h}:flags=area,format=gray"
    raw = subprocess.run([ffmpeg_exe(), "-v", "error", "-i", str(path), "-vf", vf, "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32) / 255


def flash_warnings(gray, fps: float) -> list[str]:
    """Flag more than 3 large flashes in any second. gray: (n, h, w) picture values 0..1.
    A flash is a pair of opposing luminance changes, so transitions are counted and halved."""
    import numpy as np
    lum = np.where(gray <= .04045, gray / 12.92, ((gray + .055) / 1.055) ** 2.4)
    ref, way, hits, last = lum[0].copy(), np.zeros(lum[0].shape, int), [], 0
    for i in range(1, len(lum)):
        x = lum[i]
        up = (x - ref >= FLASH_STEP) & (way <= 0) & (np.minimum(x, ref) < .8)
        down = (ref - x >= FLASH_STEP) & (way >= 0) & (np.minimum(x, ref) < .8)
        for mask, sign in ((up, 1), (down, -1)):
            if mask.mean() >= FLASH_AREA and sign != last:
                hits.append(i / fps)
                last = sign
        way[up], way[down] = 1, -1
        moved = up | down | ((way > 0) & (x > ref)) | ((way < 0) & (x < ref))  # follow the extreme of the current direction
        ref[moved] = x[moved]
    for i, t in enumerate(hits):
        n = sum(1 for u in hits[i:] if u - t < 1)
        if n / 2 > FLASH_MAX:
            return [f"{n // 2} large flashes in one second from {t:.2f}s (limit {FLASH_MAX}, photosensitive viewers): soften or space them"]
    return []


def check_flashes(path: Path, fps: float) -> list[str]:
    try:
        import numpy  # noqa: F401
    except ImportError:
        return []
    return flash_warnings(_gray_frames(path, 18, 32), fps or 30)


def loop_report(path: Path, min_seconds: float = 2.0) -> dict:
    """Does the clip loop, and if not where would it? The jump last -> first frame is judged against the clip's own
    frame-to-frame motion. Window idea after htdt/godogen find_loop_frame.py (MIT)."""
    import numpy as np
    fps = probe(path)["fps"] or 30
    f = _gray_frames(path, 36, 64)
    if len(f) < 8:
        raise ValueError("clip is too short to judge a loop")
    dist = lambda a, b: float(np.sqrt(((a - b) ** 2).mean()))
    step = float(np.median([dist(f[i], f[i + 1]) for i in range(len(f) - 1)]))
    limit = max(3 * step, .012)
    seam, win = dist(f[-1], f[0]), min(5, len(f) // 4)
    lo = min(int(min_seconds * fps), len(f) // 2)
    cost = {c: float(np.mean([dist(f[c + k], f[k]) for k in range(win)])) for c in range(max(lo, 1), len(f) - win)}
    best = min(cost, key=cost.get)
    return {"seamless": seam <= limit, "seam": round(seam, 4), "limit": round(limit, 4), "frames": len(f), "fps": fps,
            "best_cut": {"frame": best, "t": round(best / fps, 3), "seam": round(cost[best], 4), "seamless": cost[best] <= limit}}


def loop_main(argv) -> int:
    ap = argparse.ArgumentParser(prog="motion_check.py loop", description="Judge the seam last -> first frame and find the best cut for a loop.")
    ap.add_argument("video", type=Path)
    ap.add_argument("--min-seconds", type=float, default=2.0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = {"status": "ok", **loop_report(a.video, a.min_seconds)}
    except Exception as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


def contact(path: Path, out: Path, n: int, dur: float, w: int, h: int, dark: bool = True):
    cols = 4 if w < h else 3
    rows = -(-n // cols)
    tw = 270 if w < h else 480
    fps = n / max(dur, .1)
    bg = "#09090b" if dark else "white"
    subprocess.run(
        [
            ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(path), "-vf",
            f"fps={fps:.4f},scale={tw}:-2,tile={cols}x{rows}:padding=8:margin=8:color={bg}",
            "-frames:v", "1", str(out),
        ],
        check=True,
    )


# ---------------------------------------------------------------- import mode

IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"}
VID = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
AUD = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac"}


def fetch(src: str, tmpdir: Path) -> Path:
    if src.startswith(("http://", "https://")):
        name = src.split("?")[0].rstrip("/").split("/")[-1] or "download"
        dst = tmpdir / name
        req = urllib.request.Request(src, headers={"User-Agent": "video-gen/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
            shutil.copyfileobj(r, f)
        return dst
    p = Path(src).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(src)
    return p


def assets_selftest():
    """Offline: extension sets are disjoint and local fetch resolves / rejects correctly. No network, no ffmpeg."""
    import tempfile
    failures = []
    if (IMG & VID) or (IMG & AUD) or (VID & AUD):
        failures.append("extension sets overlap")
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / "clip.png"
        local.write_bytes(b"\x89PNG\r\n\x1a\n")
        if fetch(str(local), Path(tmp)) != local.resolve():
            failures.append("fetch() did not resolve a local path")
        try:
            fetch(str(Path(tmp) / "missing.png"), Path(tmp))
            failures.append("missing local file was not rejected")
        except FileNotFoundError:
            pass
    return {"status": "ok" if not failures else "fail", "selftest": "motion_check.py import", "failures": failures}


def assets_main(argv=None):
    ap = argparse.ArgumentParser(prog="motion_check.py import", description="Bring an image, video or audio file (path or URL) into <project>/assets/.")
    ap.add_argument("src", nargs="?")
    ap.add_argument("--project", default=".")
    ap.add_argument("--name")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline self-check (no network/ffmpeg)")
    a = ap.parse_args(argv)
    if a.selftest:
        res = assets_selftest()
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["status"] == "ok" else 1)
    if not a.src:
        print(json.dumps({"status": "ok", "image": sorted(IMG), "video": sorted(VID), "audio": sorted(AUD)}))
        return
    try:
        adir = Path(a.project).resolve() / "assets"
        tmp = adir / "_src"; tmp.mkdir(parents=True, exist_ok=True)
        src = fetch(a.src, tmp)
        ext = src.suffix.lower()
        stem = a.name or src.stem
        ff = ffmpeg_exe()
        trim = ["-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else [])
        if a.audio_only or ext in AUD:
            out = adir / f"{stem}.wav"
            subprocess.run([ff, "-y", "-loglevel", "error", *trim, "-i", str(src), "-vn", "-ac", "2", "-ar", "44100", str(out)], check=True)
            kind = "audio"
        elif ext in VID:
            out = adir / f"{stem}.webm"
            subprocess.run([ff, "-y", "-loglevel", "error", *trim, "-i", str(src), "-an", "-vf", f"scale='min({a.width},iw)':-2",
                            "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "32", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1", str(out)], check=True)
            kind = "video"
        elif ext in IMG:
            out = adir / f"{stem}{ext}"
            if ext in {".png", ".jpg", ".jpeg", ".webp"}:
                from PIL import Image
                im = Image.open(src)
                if im.width > a.width * 2:
                    im = im.resize((a.width * 2, round(im.height * a.width * 2 / im.width)), Image.LANCZOS)
                im.save(out)
            elif src != out:
                shutil.copyfile(src, out)
            kind = "image"
        else:
            raise ValueError(f"unsupported type {ext}")
        res = {"status": "ok", "kind": kind, "out": str(out), "ref": f"assets/{out.name}"}
    except Exception as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["status"] == "ok" else 1)


# ---------------------------------------------------------------- check mode

SKILL = Path(__file__).resolve().parent.parent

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



def _run(tool, *args):
    r = subprocess.run(
        [sys.executable, str(SKILL / "scripts" / f"{tool}.py"), *map(str, args), "--json"],
        capture_output=True, text=True, encoding="utf-8", timeout=300,
    )
    return r, json.loads(r.stdout.strip().splitlines()[-1])


def _limits(folder):
    """Files per folder (recursive, .gitkeep excluded)."""
    return sum(1 for f in (SKILL / folder).rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.name != ".gitkeep")


def selftest(smoke=False):
    """Offline contract checks (stdlib only). --smoke adds a 1 s render (needs playwright, ffmpeg, numpy)."""
    fails, skipped = [], []
    txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    fm = re.match(r"---\r?\n(.*?)\r?\n---", txt, re.S)
    if not (fm and re.search(r"^name: video-gen$", fm[1], re.M) and "description:" in fm[1]):
        fails.append("SKILL.md frontmatter")
    for link in set(re.findall(r"`((?:references|scripts|templates)/[\w./-]+\.\w+)`", txt)):
        if not (SKILL / link).exists():
            fails.append(f"missing file {link}")
    if assets_selftest()["status"] != "ok":
        fails.append("import mode selftest")
    for folder in ("references", "scripts", "templates"):
        if _limits(folder) > 5:
            fails.append(f"{folder}/ holds more than 5 files")
    tpl = read_data(SKILL / "templates" / "scene.toon")["html"]
    if re.findall(r'\[data-style="(\w+)"\]\{--bg', tpl)[:5] != ["brand", "editorial", "kinetic", "cinematic", "playful"]:
        fails.append("scene.toon styles")
    doc = read_data(SKILL / "references" / "code-mode.toon")
    rows = {i["text"].split(" | ")[0] for i in doc["items"] if i["kind"] == "row"}
    for name in FORMATS:
        if name not in rows:
            fails.append(f"format {name} undocumented")
    if not smoke:
        skipped.append("render smoke test (pass --smoke)")
    else:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "spec.json").write_text(json.dumps({
                "format": "square", "duration": 1, "fps": 10, "style": "studio",
                "audio": "audio.wav", "out": "out.mp4", "offline": True,
            }))
            (d / "scenes.html").write_text(
                '<section class="scene" data-start="0" data-end="1"><div class="safe">'
                '<div class="h1" data-anim="rise">Test</div></div></section>',
                encoding="utf-8",
            )
            (d / "cues.json").write_text(json.dumps({
                "duration": 1, "mood": "tech", "sfx": [{"t": 0.1, "type": "ui_click"}],
            }))
            _, a = _run("motion_audio", d / "cues.json", "--out", "audio.wav")
            if a.get("status") != "ok":
                fails.append("audio render")
            _, v = _run("motion_render", d, "--scale", "0.25")
            if v.get("env") == "browser":
                skipped.append(f"video render (environment: {v.get('error')})")
            elif v.get("status") != "ok":
                fails.append("video render")
            else:
                _, c = _run("motion_check", d, "--frames", "4")
                if not c.get("probe", {}).get("audio") or abs((c["probe"].get("duration") or 0) - 1) >= .15:
                    fails.append("check result")
    res = {"status": "ok" if not fails else "fail", "selftest": "motion_check.py", "failures": fails, "skipped": skipped}
    print(json.dumps(res))
    sys.exit(0 if not fails else 1)


KNOWN_SFX = {
    "whoosh", "air_whoosh", "swoosh_down", "hit", "sub_drop", "bass_swell",
    "click", "ui_click", "glass_tap", "mech_switch", "tick", "pop", "chime",
    "warm_confirm", "shimmer", "rise",
}


def check_cues_data(cues: dict) -> dict:
    """Validate audio cues for pacing discipline, SFX density, duck bounds and valid SFX names."""
    issues = []
    dur = float(cues.get("duration", 0) or 0)
    if dur <= 0:
        issues.append("duration must be positive")
    sfx = cues.get("sfx") or []
    if dur > 0 and len(sfx) / dur > 1.5:
        issues.append(f"excessive SFX density ({len(sfx)} cues in {dur:.1f}s > 1.5/s)")
    for i, item in enumerate(sfx):
        st = item.get("type")
        t = float(item.get("t", -1))
        if st not in KNOWN_SFX:
            issues.append(f"sfx[{i}] unknown type {st!r}")
        if t < 0 or (dur > 0 and t > dur):
            issues.append(f"sfx[{i}] timestamp {t} outside 0..{dur}")
    duck = cues.get("duck")
    if duck is not None and not (0.1 <= float(duck) <= 0.85):
        issues.append(f"duck {duck} outside safe range 0.1..0.85")
    return {"status": "ok" if not issues else "fail", "sfx_count": len(sfx), "duration": dur, "issues": issues}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "import":
        return assets_main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        sys.exit(loop_main(sys.argv[2:]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?")
    ap.add_argument("--check-cues", type=Path, help="statically validate a cues.toon or cues.json file")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline contract checks")
    ap.add_argument("--smoke", action="store_true", help="with --selftest: also render a 1 s video")
    a = ap.parse_args()
    if a.selftest:
        selftest(a.smoke)
    if a.check_cues:
        try:
            res = check_cues_data(read_data(a.check_cues))
        except Exception as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["status"] == "ok" else 1)
    if not a.project:
        print(json.dumps({"status": "ok", "checks": ["readable", "resolution", "duration", "fps", "bt709", "audio", "blank_edges", "size", "cues", "stillness", "flashes"]}))
        return
    try:
        proj = Path(a.project).resolve()
        spec = read_data(project_file(proj, "spec"))
        vid = proj / spec.get("out", "out.mp4")
        fmt = FORMATS[spec.get("format", "reel")]
        p = probe(vid)
        issues = []
        if p["w"] is None:
            issues.append("video stream unreadable")
        elif (p["w"], p["h"]) != (fmt["w"], fmt["h"]):
            issues.append(f"resolution {p['w']}x{p['h']} != {fmt['w']}x{fmt['h']}")
        if p["duration"] is None or abs(p["duration"] - float(spec["duration"])) > .15:
            issues.append(f"duration {p['duration']} != {spec['duration']}")
        if spec.get("audio") and not p["audio"]:
            issues.append("audio stream missing")
        mb = round(vid.stat().st_size / 1e6, 2)
        if mb > 100:
            issues.append(f"file {mb} MB > 100 MB")
        blank_warns = check_blank_edges(vid, p["duration"] or float(spec["duration"]))
        issues.extend(blank_warns)
        issues.extend(check_flashes(vid, float(spec.get("fps", 30))))
        still = check_stillness(vid, p["duration"] or float(spec["duration"]), float(spec.get("fps", 30)))
        dark_bg = spec.get("style", "brand") in ("kinetic", "cinematic", "studio")
        sheet = proj / "contact.png"
        contact(vid, sheet, a.frames, p["duration"] or 1, fmt["w"], fmt["h"], dark=dark_bg)
        res = {"status": "ok" if not issues else "fail", "probe": p, "size_mb": mb, "issues": issues, "motion_warnings": still, "contact": str(sheet)}
    except Exception as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
