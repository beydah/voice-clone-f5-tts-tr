"""video-gen assets: bring an image or video (local path or URL) into <project>/assets/.

Images are copied (optionally resized). Videos are trimmed and transcoded to VP9 WebM without
audio, because Playwright's Chromium build cannot decode H.264 MP4. Audio can be pulled out
of a video as WAV with --audio-only.

Downloading from the internet needs the user's OK first (skill rule); this tool does not ask.

Usage:
  python motion_assets.py <src> --project <dir> [--name clip] [--start 0] [--dur 4] [--width 1080] [--audio-only] [--json]
"""
import argparse, json, shutil, subprocess, sys, urllib.request
from pathlib import Path

IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"}
VID = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
AUD = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac"}


def ffmpeg_exe():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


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


def selftest():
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
    return {"status": "ok" if not failures else "fail", "selftest": "motion_assets.py", "failures": failures}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?")
    ap.add_argument("--project", default=".")
    ap.add_argument("--name")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline self-check (no network/ffmpeg)")
    a = ap.parse_args()
    if a.selftest:
        res = selftest()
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


if __name__ == "__main__":
    main()
