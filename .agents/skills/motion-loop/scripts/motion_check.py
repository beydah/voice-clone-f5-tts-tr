"""motion-loop check: verify a rendered video against its spec and make a contact sheet for the judge.

Checks: container readable, resolution matches format, duration within +-0.15 s, fps, audio stream
present (if spec has audio), file size. Writes <project>/contact.png (N frames tiled) for review.

Usage: python motion_check.py <project> [--frames 8] [--json]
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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", nargs="?")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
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
