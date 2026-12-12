#!/usr/bin/env python3
"""video_edit (video-edit skill): ffmpeg wrapper for real-footage editing.

Subcommands (all print JSON with `status` when --json is given; --dry-run prints commands only):
  probe     duration, size, fps, codecs, pix_fmt, audio
  scenes    scene-change times (+ optional contact sheet)
  cut       one range (--start/--end) or an EDL (--segments edl.json -> one file per row)
  concat    normalize clips to one size/fps/audio format and join them (vertical reels: --size 1080x1920 --fit crop)
  silence   list silent ranges; --cut writes a file with only the speech ranges
  loudnorm  two-pass EBU R128 loudness normalization (video stream copied)
  duck      mix a music bed under the video's speech (sidechain compression, soft ramps)
  burn      burn .ass/.srt subtitles into the picture (libx264, yuv420p)
  qa        size / fps / pix_fmt / audio / loudness / true-peak pass-fail

ffmpeg: PATH, else imageio-ffmpeg if installed. Selftest: `python video_edit.py --selftest --json` (offline, stdlib).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


class EditError(Exception):
    pass


# ---------------------------------------------------------------- binaries

def find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # optional
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def find_ffprobe(ff: str | None) -> str | None:
    exe = shutil.which("ffprobe")
    if exe:
        return exe
    if ff:
        cand = Path(ff).with_name("ffprobe" + Path(ff).suffix)
        if cand.exists():
            return str(cand)
    return None


def need_ff() -> str:
    ff = find_ffmpeg()
    if not ff:
        raise EditError("ffmpeg not found (install it or `pip install imageio-ffmpeg`)")
    return ff


# ---------------------------------------------------------------- pure helpers

def _t(x: float) -> str:
    return f"{x:.3f}"


def _frac(text: str | None) -> float | None:
    if not text:
        return None
    try:
        if "/" in text:
            n, d = text.split("/")
            return round(float(n) / float(d), 3) if float(d) else None
        return round(float(text), 3)
    except ValueError:
        return None


def parse_size(size: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", size)
    if not m:
        raise EditError(f"bad size {size!r}, expected WxH")
    return int(m.group(1)), int(m.group(2))


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "clip"


def parse_probe_stderr(err: str) -> dict:
    """Fallback probe from `ffmpeg -i` stderr."""
    d = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    v = re.search(r"Stream #\S+.*?Video:\s*(\w+)(.*)", err)
    info = {"duration": round(int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), 3) if d else None,
            "width": None, "height": None, "fps": None, "video_codec": v[1] if v else None,
            "pix_fmt": None, "has_audio": bool(re.search(r"Stream #\S+.*?Audio:", err)), "via": "ffmpeg-i"}
    if v:
        rest = v[2]
        sz = re.search(r"(\d{2,5})x(\d{2,5})", rest)
        if sz:
            info["width"], info["height"] = int(sz[1]), int(sz[2])
        pm = re.search(r"\b(yuv\w+|rgb\w*|bgr\w*|gray\w*|nv\d+)\b", rest)
        info["pix_fmt"] = pm[1] if pm else None
        fm = re.search(r"([\d.]+)\s*fps", rest)
        info["fps"] = float(fm[1]) if fm else None
    return info


def build_cut_cmd(ff: str, src: Path, start: float, end: float, out: Path, pad: float = 0.0,
                  copy: bool = False) -> list[str]:
    if end <= start:
        raise EditError(f"end ({end}) must be greater than start ({start})")
    s = max(0.0, start - pad)
    dur = (end + pad) - s
    if copy:
        return [ff, "-nostdin", "-v", "error", "-ss", _t(s), "-i", str(src), "-t", _t(dur),
                "-c", "copy", "-avoid_negative_ts", "make_zero", "-y", str(out)]
    return [ff, "-nostdin", "-v", "error", "-i", str(src), "-ss", _t(s), "-t", _t(dur),
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-y", str(out)]


def validate_edl(rows: list[dict]) -> list[str]:
    errs = []
    for i, r in enumerate(rows):
        try:
            s, e = float(r["start"]), float(r["end"])
        except (KeyError, TypeError, ValueError):
            errs.append(f"row {i}: start/end missing or not numbers")
            continue
        if e <= s:
            errs.append(f"row {i}: end <= start")
        if s < 0:
            errs.append(f"row {i}: negative start")
    return errs


def video_chain(idx: int, w: int, h: int, fit: str, fps: int) -> str:
    if fit == "crop":
        core = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    else:
        core = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black"
    return f"[{idx}:v]{core},setsar=1,fps={fps},settb=AVTB,format=yuv420p[v{idx}]"


def build_concat_cmd(ff: str, infos: list[dict], out: Path, size: str = "1080x1920", fit: str = "crop",
                     fps: int = 30) -> list[str]:
    """infos: [{path, has_audio, duration}]. Audio-less inputs get synthesized silence (anullsrc)."""
    if fit not in ("pad", "crop"):
        raise EditError(f"bad fit {fit!r}")
    if not infos:
        raise EditError("no inputs")
    w, h = parse_size(size)
    cmd = [ff, "-nostdin", "-v", "error"]
    for i in infos:
        cmd += ["-i", str(i["path"])]
    chains, labels, extra, n = [], [], 0, len(infos)
    for idx, info in enumerate(infos):
        chains.append(video_chain(idx, w, h, fit, fps))
        if info.get("has_audio", True):
            src = f"[{idx}:a]"
        else:
            if not info.get("duration"):
                raise EditError(f"duration unknown for audio-less input {info['path']}")
            cmd += ["-f", "lavfi", "-t", _t(info["duration"]), "-i", "anullsrc=r=48000:cl=stereo"]
            src = f"[{n + extra}:a]"
            extra += 1
        chains.append(f"{src}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{idx}]")
        labels.append(f"[v{idx}][a{idx}]")
    chains.append("".join(labels) + f"concat=n={n}:v=1:a=1[v][a]")
    return cmd + ["-filter_complex", ";".join(chains), "-map", "[v]", "-map", "[a]",
                  "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                  "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-y", str(out)]


def loudnorm_filter(target: float = -14.0, tp: float = -1.0, lra: float = 11.0, measured: dict | None = None) -> str:
    f = f"loudnorm=I={target:g}:TP={tp:g}:LRA={lra:g}"
    if measured is None:
        return f + ":print_format=json"
    return (f + f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
            f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
            f":offset={measured['target_offset']}:linear=true:print_format=summary")


def parse_loudnorm_json(stderr: str) -> dict:
    for blk in reversed(re.findall(r"\{[^{}]*\}", stderr, flags=re.S)):
        try:
            d = json.loads(blk)
        except json.JSONDecodeError:
            continue
        if "input_i" in d:
            return d
    raise EditError("could not parse loudnorm measurement (no audio stream?)")


def parse_silence(stderr: str, duration: float | None) -> list[dict]:
    out, cur = [], None
    for line in stderr.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", line)
        if m:
            cur = max(0.0, float(m[1]))
            continue
        m = re.search(r"silence_end:\s*(-?[\d.]+)", line)
        if m and cur is not None:
            end = float(m[1])
            out.append({"start": round(cur, 3), "end": round(end, 3), "duration": round(end - cur, 3)})
            cur = None
    if cur is not None and duration and duration > cur:
        out.append({"start": round(cur, 3), "end": round(duration, 3), "duration": round(duration - cur, 3)})
    return out


def speech_ranges(silences: list[dict], duration: float, pad: float = 0.15, min_len: float = 0.05) -> list[tuple[float, float]]:
    """Complement of silences in [0, duration], widened by pad, merged when overlapping."""
    ranges, pos = [], 0.0
    for s in sorted(silences, key=lambda x: x["start"]):
        if s["start"] - pos > min_len:
            ranges.append((pos, s["start"]))
        pos = max(pos, s["end"])
    if duration - pos > min_len:
        ranges.append((pos, duration))
    merged: list[tuple[float, float]] = []
    for a, b in ranges:
        a, b = max(0.0, a - pad), min(duration, b + pad)
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def build_silence_cut_cmd(ff: str, src: Path, out: Path, ranges: list[tuple[float, float]]) -> list[str]:
    if not ranges:
        raise EditError("no speech ranges to keep")
    chains, labels = [], []
    for i, (a, b) in enumerate(ranges):
        chains.append(f"[0:v]trim=start={_t(a)}:end={_t(b)},setpts=PTS-STARTPTS[v{i}]")
        chains.append(f"[0:a]atrim=start={_t(a)}:end={_t(b)},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    chains.append("".join(labels) + f"concat=n={len(ranges)}:v=1:a=1[v][a]")
    return [ff, "-nostdin", "-v", "error", "-i", str(src), "-filter_complex", ";".join(chains),
            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-y", str(out)]


def parse_scenes(stderr: str) -> list[float]:
    return [round(float(m), 3) for m in re.findall(r"Parsed_showinfo.*?pts_time:\s*([\d.]+)", stderr)]


def escape_filter_path(path) -> str:
    """Escape a path for use inside an ffmpeg filter argument (Windows drive colon, quotes)."""
    s = str(path).replace("\\", "/")
    return s.replace(":", r"\:").replace("'", r"\'").replace(",", r"\,")


def burn_filter(subs: Path, fontsdir: Path | None = None) -> str:
    name = "ass" if subs.suffix.lower() in (".ass", ".ssa") else "subtitles"
    f = f"{name}='{escape_filter_path(subs)}'"
    if fontsdir:
        f += f":fontsdir='{escape_filter_path(fontsdir)}'"
    return f + ",format=yuv420p"


def build_duck_graph(music_db: float = -8.0, ratio: float = 8.0, attack_ms: int = 800, release_ms: int = 1200,
                     duration: float | None = None, fade_in: float = 1.0, fade_out: float = 2.0) -> str:
    if attack_ms < 800 or release_ms < 800:
        raise EditError("ramps shorter than 0.8 s sound like pumping; use >= 800 ms")
    fades = f",afade=t=in:d={fade_in:g}"
    if duration:
        fades += f",afade=t=out:st={max(0.0, duration - fade_out):.3f}:d={fade_out:g}"
    return (f"[1:a]aloop=loop=-1:size=2e9,volume={music_db:g}dB{fades}[m];"
            f"[0:a]asplit=2[sp][key];"
            f"[m][key]sidechaincompress=threshold=0.02:ratio={ratio:g}:attack={attack_ms}:release={release_ms}[md];"
            f"[sp][md]amix=inputs=2:duration=first:normalize=0[a]")


def evaluate_qa(info: dict, loud: dict | None, size: str, fps: float, lufs: float, lufs_tol: float, max_tp: float) -> list[dict]:
    w, h = parse_size(size)
    checks = []

    def add(name, expected, actual, ok):
        checks.append({"check": name, "expected": expected, "actual": actual, "pass": bool(ok)})

    add("size", f"{w}x{h}", f"{info.get('width')}x{info.get('height')}", info.get("width") == w and info.get("height") == h)
    add("fps", fps, info.get("fps"), info.get("fps") is not None and abs(info["fps"] - fps) <= 0.05)
    add("pix_fmt", "yuv420p", info.get("pix_fmt"), info.get("pix_fmt") == "yuv420p")
    add("audio_present", True, info.get("has_audio"), info.get("has_audio"))
    il = float(loud["input_i"]) if loud and loud.get("input_i") not in (None, "-inf") else None
    tp = float(loud["input_tp"]) if loud and loud.get("input_tp") not in (None, "-inf") else None
    add("loudness_lufs", f"{lufs:g} +/- {lufs_tol:g}", il, il is not None and abs(il - lufs) <= lufs_tol)
    add("true_peak_dbtp", f"<= {max_tp:g}", tp, tp is not None and tp <= max_tp)
    return checks


# ---------------------------------------------------------------- runners

def _run(cmd: list[str], dry: bool) -> subprocess.CompletedProcess | None:
    if dry:
        return None
    r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if r.returncode != 0:
        raise EditError("ffmpeg failed: " + r.stderr.strip()[-400:])
    return r


def probe(path: Path) -> dict:
    ff = need_ff()
    if not path.exists():
        raise EditError(f"input not found: {path}")
    fp = find_ffprobe(ff)
    if fp:
        r = subprocess.run([fp, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                           capture_output=True, text=True, check=True)
        data = json.loads(r.stdout)
        st = data.get("streams", [])
        v = next((s for s in st if s.get("codec_type") == "video"), {})
        au = next((s for s in st if s.get("codec_type") == "audio"), None)
        dur = data.get("format", {}).get("duration") or v.get("duration")
        return {"duration": round(float(dur), 3) if dur else None, "width": v.get("width"), "height": v.get("height"),
                "fps": _frac(v.get("avg_frame_rate") or v.get("r_frame_rate")), "video_codec": v.get("codec_name"),
                "pix_fmt": v.get("pix_fmt"), "has_audio": au is not None,
                "audio_bitrate": int(au["bit_rate"]) if au and au.get("bit_rate") else None, "via": "ffprobe"}
    err = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="ignore").stderr
    return parse_probe_stderr(err)


def measure_loudness(src: Path, target=-14.0, tp=-1.0, lra=11.0) -> dict:
    r = subprocess.run([need_ff(), "-nostdin", "-hide_banner", "-nostats", "-i", str(src), "-vn",
                        "-af", loudnorm_filter(target, tp, lra), "-f", "null", "-"], capture_output=True, text=True, errors="ignore")
    return parse_loudnorm_json(r.stderr)


def cmd_probe(a):
    return {"status": "ok", **probe(a.input)}


def cmd_scenes(a):
    ff = need_ff()
    r = subprocess.run([ff, "-nostdin", "-hide_banner", "-nostats", "-i", str(a.input), "-an",
                        "-vf", f"select='gt(scene,{a.threshold:g})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True, errors="ignore")
    times = parse_scenes(r.stderr)
    res = {"status": "ok", "scenes": times, "count": len(times)}
    if a.contact_sheet:
        n = max(1, min(len(times) + 1, 24))
        cols = min(4, n)
        vf = f"select='eq(n,0)+gt(scene,{a.threshold:g})',scale=320:-2,tile={cols}x{-(-n // cols)}"
        _run([ff, "-nostdin", "-v", "error", "-i", str(a.input), "-an", "-vf", vf, "-frames:v", "1",
              "-update", "1", "-y", str(a.contact_sheet)], False)
        res["contact_sheet"] = str(a.contact_sheet)
    return res


def cmd_cut(a):
    ff = need_ff() if not a.dry_run else (find_ffmpeg() or "ffmpeg")
    if a.segments:
        rows = json.loads(Path(a.segments).read_text(encoding="utf-8"))
        bad = validate_edl(rows)
        if bad:
            return {"status": "error", "errors": bad}
        a.output.mkdir(parents=True, exist_ok=True)
        outs, cmds = [], []
        for i, r in enumerate(rows, 1):
            out = a.output / f"{safe_name(r.get('name') or f'{i:02d}')}.mp4"
            cmd = build_cut_cmd(ff, a.input, float(r["start"]), float(r["end"]), out, a.pad, a.copy)
            _run(cmd, a.dry_run)
            outs.append(str(out)); cmds.append(cmd)
        return {"status": "ok", "outputs": outs, "dry_run": a.dry_run, **({"commands": cmds} if a.dry_run else {})}
    if a.start is None or a.end is None:
        return {"status": "error", "error": "--start/--end or --segments required"}
    cmd = build_cut_cmd(ff, a.input, a.start, a.end, a.output, a.pad, a.copy)
    _run(cmd, a.dry_run)
    return {"status": "ok", "output": str(a.output), "dry_run": a.dry_run, **({"command": cmd} if a.dry_run else {})}


def cmd_concat(a):
    ff = need_ff()
    infos = [{"path": p, **probe(p)} for p in a.inputs]
    cmd = build_concat_cmd(ff, infos, a.output, a.size, a.fit, a.fps)
    _run(cmd, a.dry_run)
    return {"status": "ok", "output": str(a.output), "inputs": len(infos), "dry_run": a.dry_run}


def cmd_silence(a):
    ff = need_ff()
    info = probe(a.input)
    r = subprocess.run([ff, "-nostdin", "-hide_banner", "-nostats", "-i", str(a.input), "-vn",
                        "-af", f"silencedetect=noise={a.threshold:g}dB:d={a.min_duration:g}", "-f", "null", "-"],
                       capture_output=True, text=True, errors="ignore")
    sil = parse_silence(r.stderr, info["duration"])
    res = {"status": "ok", "silences": sil, "silent_seconds": round(sum(s["duration"] for s in sil), 2)}
    if a.cut:
        if not a.output:
            return {"status": "error", "error": "--cut needs --output"}
        ranges = speech_ranges(sil, info["duration"], a.pad)
        _run(build_silence_cut_cmd(ff, a.input, a.output, ranges), a.dry_run)
        res.update(output=str(a.output), kept=[[round(x, 3), round(y, 3)] for x, y in ranges])
    return res


def cmd_loudnorm(a):
    m = measure_loudness(a.input, a.target, a.tp, a.lra)
    res = {"status": "ok", "measured": {k: m.get(k) for k in ("input_i", "input_tp", "input_lra")}}
    if a.measure_only:
        return res
    if not a.output:
        return {"status": "error", "error": "--output required (or --measure-only)"}
    _run([need_ff(), "-nostdin", "-v", "error", "-i", str(a.input), "-map", "0:v?", "-map", "0:a",
          "-af", loudnorm_filter(a.target, a.tp, a.lra, m) + ",aresample=48000",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-y", str(a.output)], a.dry_run)
    res["output"] = str(a.output)
    return res


def cmd_duck(a):
    info = probe(a.video)
    if not info["has_audio"]:
        return {"status": "error", "error": "video has no speech track to duck under"}
    graph = build_duck_graph(a.music_db, a.ratio, a.attack_ms, a.release_ms, info["duration"])
    _run([need_ff(), "-nostdin", "-v", "error", "-i", str(a.video), "-i", str(a.music), "-filter_complex", graph,
          "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
          "-movflags", "+faststart", "-y", str(a.output)], a.dry_run)
    return {"status": "ok", "output": str(a.output), "note": "run loudnorm after the duck mix"}


def cmd_burn(a):
    vf = burn_filter(a.subs, a.fontsdir)
    _run([need_ff(), "-nostdin", "-v", "error", "-i", str(a.input), "-vf", vf, "-c:v", "libx264", "-crf", str(a.crf),
          "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", "-y", str(a.output)], a.dry_run)
    return {"status": "ok", "output": str(a.output), "filter": vf}


def cmd_qa(a):
    info = probe(a.input)
    loud = measure_loudness(a.input) if info["has_audio"] else None
    checks = evaluate_qa(info, loud, a.size, a.fps, a.lufs, a.lufs_tol, a.max_tp)
    return {"status": "ok" if all(c["pass"] for c in checks) else "fail", "checks": checks, "probe": info}


# ---------------------------------------------------------------- selftest

def selftest() -> dict:
    fails = []
    cmd = build_cut_cmd("ffmpeg", Path("in.mp4"), 10.0, 12.5, Path("o.mp4"), pad=0.0)
    if cmd[cmd.index("-ss") + 1] != "10.000" or cmd[cmd.index("-t") + 1] != "2.500":
        fails.append("cut times")
    try:
        build_cut_cmd("ffmpeg", Path("a"), 5, 4, Path("b"))
        fails.append("reversed cut accepted")
    except EditError:
        pass
    if validate_edl([{"start": 1, "end": 2}]) or not validate_edl([{"start": 3, "end": 2}, {"end": 1}]):
        fails.append("edl validation")
    c = build_concat_cmd("ffmpeg", [{"path": "a.mp4", "has_audio": True}, {"path": "b.mp4", "has_audio": False, "duration": 2}],
                         Path("o.mp4"), "1080x1920", "crop")
    g = c[c.index("-filter_complex") + 1]
    if "concat=n=2:v=1:a=1" not in g or "anullsrc" not in " ".join(c) or "crop=1080:1920" not in g:
        fails.append("concat graph")
    sil = parse_silence("silence_start: 1.0\nsilence_end: 2.5 | silence_duration: 1.5\nsilence_start: 9.0\n", 10.0)
    if [s["start"] for s in sil] != [1.0, 9.0] or sil[1]["end"] != 10.0:
        fails.append("parse_silence")
    if speech_ranges(sil, 10.0, pad=0.0) != [(0.0, 1.0), (2.5, 9.0)]:
        fails.append("speech_ranges")
    if parse_loudnorm_json('x\n{\n "input_i" : "-20.1",\n "input_tp" : "-3.0"\n}\n')["input_i"] != "-20.1":
        fails.append("loudnorm json")
    if parse_scenes("[Parsed_showinfo_1 @ 0] n:0 pts:1 pts_time:3.2 x") != [3.2]:
        fails.append("parse_scenes")
    if escape_filter_path("C:\\a\\b.ass") != r"C\:/a/b.ass" or not burn_filter(Path("x.srt")).startswith("subtitles="):
        fails.append("burn filter")
    try:
        build_duck_graph(attack_ms=200)
        fails.append("short duck ramp accepted")
    except EditError:
        pass
    p = parse_probe_stderr("Duration: 00:00:12.50, start\nStream #0:0: Video: h264 (High), yuv420p, 1080x1920, 30 fps\nStream #0:1: Audio: aac, 48000 Hz")
    if (p["duration"], p["width"], p["pix_fmt"], p["fps"], p["has_audio"]) != (12.5, 1080, "yuv420p", 30.0, True):
        fails.append("probe fallback parse")
    qa = evaluate_qa({"width": 1080, "height": 1920, "fps": 30.0, "pix_fmt": "yuv420p", "has_audio": True},
                     {"input_i": "-14.3", "input_tp": "-1.5"}, "1080x1920", 30, -14, 1.5, -1)
    if not all(x["pass"] for x in qa):
        fails.append("qa evaluation")
    return {"status": "ok" if not fails else "fail", "selftest": "video_edit.py", "failures": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    def p(name, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--dry-run", action="store_true")
        return sp

    s = p("probe", "media info"); s.add_argument("--input", type=Path, required=True)
    s = p("scenes", "scene changes"); s.add_argument("--input", type=Path, required=True)
    s.add_argument("--threshold", type=float, default=0.3); s.add_argument("--contact-sheet", type=Path)
    s = p("cut", "cut a range or an EDL"); s.add_argument("--input", type=Path, required=True)
    s.add_argument("--start", type=float); s.add_argument("--end", type=float)
    s.add_argument("--segments", type=Path, help="EDL JSON; --output is then a directory")
    s.add_argument("--pad", type=float, default=0.0, help="seconds added around each range (EDL times already include margins)")
    s.add_argument("--copy", action="store_true", help="stream copy (fast, keyframe-inexact)")
    s.add_argument("--output", type=Path, required=True)
    s = p("concat", "normalize + join clips"); s.add_argument("--inputs", type=Path, nargs="+", required=True)
    s.add_argument("--output", type=Path, required=True); s.add_argument("--size", default="1080x1920")
    s.add_argument("--fit", choices=["crop", "pad"], default="crop"); s.add_argument("--fps", type=int, default=30)
    s = p("silence", "silent ranges"); s.add_argument("--input", type=Path, required=True)
    s.add_argument("--threshold", type=float, default=-35.0); s.add_argument("--min-duration", type=float, default=0.6)
    s.add_argument("--cut", action="store_true"); s.add_argument("--output", type=Path); s.add_argument("--pad", type=float, default=0.15)
    s = p("loudnorm", "two-pass loudness"); s.add_argument("--input", type=Path, required=True); s.add_argument("--output", type=Path)
    s.add_argument("--target", type=float, default=-14.0); s.add_argument("--tp", type=float, default=-1.0)
    s.add_argument("--lra", type=float, default=11.0); s.add_argument("--measure-only", action="store_true")
    s = p("duck", "music under speech"); s.add_argument("--video", type=Path, required=True)
    s.add_argument("--music", type=Path, required=True); s.add_argument("--output", type=Path, required=True)
    s.add_argument("--music-db", type=float, default=-8.0); s.add_argument("--ratio", type=float, default=8.0)
    s.add_argument("--attack-ms", type=int, default=800); s.add_argument("--release-ms", type=int, default=1200)
    s = p("burn", "burn subtitles"); s.add_argument("--input", type=Path, required=True)
    s.add_argument("--subs", type=Path, required=True); s.add_argument("--output", type=Path, required=True)
    s.add_argument("--fontsdir", type=Path); s.add_argument("--crf", type=int, default=18)
    s = p("qa", "delivery checks"); s.add_argument("--input", type=Path, required=True)
    s.add_argument("--size", default="1080x1920"); s.add_argument("--fps", type=float, default=30)
    s.add_argument("--lufs", type=float, default=-14.0); s.add_argument("--lufs-tol", type=float, default=1.5)
    s.add_argument("--max-tp", type=float, default=-1.0)

    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.cmd:
        res = {"status": "ok", "subcommands": sorted(sub.choices), "ffmpeg": bool(find_ffmpeg())}
    else:
        try:
            res = globals()[f"cmd_{a.cmd}"](a)
        except (EditError, OSError, ValueError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
