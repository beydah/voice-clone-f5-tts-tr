#!/usr/bin/env python3
"""frames (video-edit skill): grab frames at given times (or N evenly spaced) and tile them into a contact sheet.

  python frames.py in.mp4 --out qa/ --times 0.5,7.2,14.5 --tile 3x1 --json
  python frames.py in.mp4 --out qa/ --count 8 --json            (evenly spaced, auto grid)
  python frames.py --selftest --json                             (offline, stdlib)

Frames are written as <out>/f01.png ...; the sheet as <out>/contact.png. Use the sheet for visual QA:
captions inside the safe area, no black flashes at cuts, subject not cropped by the vertical reframe.
ffmpeg: PATH, else imageio-ffmpeg if installed.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def parse_times(text: str, duration: float | None = None) -> list[float]:
    """'0.5,mid,end-0.5' -> seconds. 'mid' and 'end' need the duration."""
    out = []
    for tok in [t.strip() for t in text.split(",") if t.strip()]:
        if tok == "mid" or tok.startswith("end"):
            if duration is None:
                raise ValueError(f"'{tok}' needs a known duration")
            if tok == "mid":
                out.append(round(duration / 2, 3))
            else:
                m = re.fullmatch(r"end(?:-([\d.]+))?", tok)
                if not m:
                    raise ValueError(f"bad time {tok!r}")
                out.append(round(max(0.0, duration - float(m[1] or 0.04)), 3))
        else:
            out.append(float(tok))
    return out


def even_times(duration: float, n: int) -> list[float]:
    """n frames at the centres of n equal slices (never the black first/last frame)."""
    return [round(duration * (i + 0.5) / n, 3) for i in range(max(1, n))]


def grid(n: int, vertical: bool, tile: str | None = None) -> tuple[int, int]:
    if tile:
        m = re.fullmatch(r"(\d+)x(\d+)", tile)
        if not m or int(m[1]) * int(m[2]) < n:
            raise ValueError(f"tile {tile!r} cannot hold {n} frames")
        return int(m[1]), int(m[2])
    cols = min(n, 4 if vertical else 3)
    return cols, -(-n // cols)


def duration_of(ff: str, path: Path) -> tuple[float | None, bool]:
    err = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="ignore").stderr
    d = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    sz = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err)
    vertical = bool(sz and int(sz[2]) > int(sz[1]))
    return (int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else None), vertical


def run(video: Path, out: Path, times: str | None, count: int, tile: str | None, width: int) -> dict:
    ff = find_ffmpeg()
    if not ff:
        return {"status": "error", "error": "ffmpeg not found"}
    if not video.exists():
        return {"status": "error", "error": f"input not found: {video}"}
    dur, vertical = duration_of(ff, video)
    ts = parse_times(times, dur) if times else even_times(dur or 1.0, count)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for i, t in enumerate(ts, 1):
        f = out / f"f{i:02d}.png"
        subprocess.run([ff, "-nostdin", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={width}:-2", "-y", str(f)], check=True)
        files.append(str(f))
    cols, rows = grid(len(ts), vertical, tile)
    sheet = out / "contact.png"
    subprocess.run([ff, "-nostdin", "-v", "error", "-framerate", "1", "-i", str(out / "f%02d.png"),
                    "-vf", f"tile={cols}x{rows}:padding=8:margin=8:color=white", "-frames:v", "1", "-y", str(sheet)], check=True)
    return {"status": "ok", "times": ts, "frames": files, "contact_sheet": str(sheet), "grid": f"{cols}x{rows}", "duration": dur}


def selftest() -> dict:
    fails = []
    if parse_times("0.5,mid,end-0.5", 10.0) != [0.5, 5.0, 9.5]:
        fails.append("parse_times")
    try:
        parse_times("mid")
        fails.append("mid without duration accepted")
    except ValueError:
        pass
    if even_times(8.0, 4) != [1.0, 3.0, 5.0, 7.0]:
        fails.append("even_times")
    if grid(8, True) != (4, 2) or grid(5, False) != (3, 2) or grid(3, True, "3x1") != (3, 1):
        fails.append("grid")
    try:
        grid(4, True, "3x1")
        fails.append("small tile accepted")
    except ValueError:
        pass
    return {"status": "ok" if not fails else "fail", "selftest": "frames.py", "failures": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, nargs="?")
    ap.add_argument("--out", type=Path, default=Path("frames"))
    ap.add_argument("--times", help="comma list of seconds; also 'mid', 'end', 'end-0.5'")
    ap.add_argument("--count", type=int, default=8, help="evenly spaced frames when --times is absent")
    ap.add_argument("--tile", help="grid like 3x1 (default: auto)")
    ap.add_argument("--width", type=int, default=360, help="thumbnail width px")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.video:
        res = {"status": "error", "error": "video path required"}
    else:
        try:
            res = run(a.video, a.out, a.times, a.count, a.tile, a.width)
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
