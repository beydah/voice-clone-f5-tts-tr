#!/usr/bin/env python3
"""edit_footage (video-gen skill, edit mode): ffmpeg toolkit for real recorded footage.

Footage subcommands (--dry-run prints commands only):
  probe     duration, size, fps, codecs, pix_fmt, audio
  scenes    scene-change times (+ optional contact sheet)
  cut       one range (--start/--end) or an EDL (--segments edl.json -> one file per row)
  concat    normalize clips to one size/fps/audio format and join them (reels: --size 1080x1920 --fit crop)
  silence   list silent ranges; --cut writes a file with only the speech ranges
  loudnorm  two-pass EBU R128 loudness normalization (video stream copied)
  duck      mix a music bed under the speech (sidechain compression, soft ramps)
  burn      burn .ass/.srt subtitles into the picture (libx264, yuv420p)
  qa        size / fps / pix_fmt / audio / loudness / true-peak pass-fail
Caption subcommands:
  lint      SRT or ASS: chars per line, lines per cue, reading speed, min duration, overlaps
  karaoke   TOON/JSON spec -> ASS with rounded boxes and per-word highlight (Pillow optional for exact widths)
  coverage  word-timed transcript vs ASS/SRT: spoken words with no caption cue fail
  srt       word-timed transcript JSON -> SRT, re-chunked to CPL / lines / duration limits
Other:
  transcribe  faster-whisper word-timed JSON + SRT, local CPU (ask before the first model download)
  frames      frames at given times or evenly spaced + contact sheet
  timeline    total length of an EDL before transitions

Transcript JSON: {"segments": [{"start", "end", "text", "words": [{"w", "start", "end", "p"}]}]}.
ffmpeg: PATH, else imageio-ffmpeg. Selftest: `python edit_footage.py --selftest --json` (offline, stdlib).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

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



# ================================================================ footage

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

def edit_selftest() -> dict:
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
    return {"status": "ok" if not fails else "fail", "selftest": "edit_footage.py footage", "failures": fails}


def edit_main(argv=None) -> int:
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
        res = edit_selftest()
    elif not a.cmd:
        res = {"status": "ok", "subcommands": sorted(sub.choices), "ffmpeg": bool(find_ffmpeg())}
    else:
        try:
            res = globals()[f"cmd_{a.cmd}"](a)
        except (EditError, OSError, ValueError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


# ================================================================ captions

SRT_TIME = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
ASS_TIME = re.compile(r"^(\d+):(\d{1,2}):(\d{1,2})[.:](\d{1,3})$")
OVERRIDE = re.compile(r"\{[^}]*\}")


# ---------------------------------------------------------------- parsing

def parse_srt(text: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r\n", "\n")):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        for i, ln in enumerate(lines):
            m = SRT_TIME.search(ln)
            if m:
                g = [int(x) for x in m.groups()]
                cues.append({"start": g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000,
                             "end": g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, "lines": lines[i + 1:],
                             "style": "srt", "drawing": False})
                break
    return cues


def parse_ass_time(s: str) -> float:
    m = ASS_TIME.match(s.strip())
    if not m:
        raise ValueError(f"bad ASS time: {s!r}")
    h, mi, sec, frac = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(sec) + int(frac) / (10 ** len(frac))


def parse_ass(text: str) -> list[dict]:
    cols, in_events, cues = None, False, []
    for raw in text.lstrip("﻿").splitlines():
        line = raw.strip()
        if line.startswith("["):
            in_events = line.lower() == "[events]"
            continue
        if not in_events:
            continue
        if line.lower().startswith("format:"):
            cols = [c.strip().lower() for c in line.split(":", 1)[1].split(",")]
        elif line.lower().startswith("dialogue:"):
            if not cols:
                raise ValueError("Dialogue before Events Format line")
            row = dict(zip(cols, line.split(":", 1)[1].lstrip().split(",", len(cols) - 1)))
            body = row["text"]
            clean = OVERRIDE.sub("", body)
            cues.append({"start": parse_ass_time(row["start"]), "end": parse_ass_time(row["end"]),
                         "style": row["style"].strip(),
                         "drawing": bool(re.search(r"\\p[1-9]", "".join(OVERRIDE.findall(body)))),
                         "lines": [x.strip() for x in re.split(r"\\[Nn]", clean) if x.strip()]})
    if cols is None:
        raise ValueError("no [Events] Format line found")
    return cues


def load_cues(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    return parse_ass(text) if path.suffix.lower() in (".ass", ".ssa") else parse_srt(text)


def load_words(data: dict) -> list[dict]:
    words = []
    for seg in data.get("segments") or []:
        if seg.get("words"):
            words += [{"w": str(w["w"]).strip(), "start": float(w["start"]), "end": float(w["end"])} for w in seg["words"]]
        elif "start" in seg:
            words.append({"w": str(seg.get("text", "")).strip(), "start": float(seg["start"]), "end": float(seg["end"])})
    return sorted(words, key=lambda w: w["start"])


# ---------------------------------------------------------------- lint

def lint(cues: list[dict], max_cpl=32, max_lines=2, max_cps=17.0, min_dur=0.8) -> dict:
    """Defaults: vertical-video adaptation of common broadcast limits (32 CPL, 2 lines, 17 CPS)."""
    issues, prev_end = [], -1.0
    used = [c for c in cues if not c["drawing"]]
    for n, c in enumerate(used, 1):
        dur = c["end"] - c["start"]
        if len(c["lines"]) > max_lines:
            issues.append({"cue": n, "rule": "lines", "value": len(c["lines"])})
        for ln in c["lines"]:
            if len(ln) > max_cpl:
                issues.append({"cue": n, "rule": "cpl", "value": len(ln), "text": ln})
        if dur <= 0:
            issues.append({"cue": n, "rule": "duration", "value": round(dur, 3)})
            continue
        if dur < min_dur:
            issues.append({"cue": n, "rule": "min_duration", "value": round(dur, 3)})
        cps = sum(len(ln) for ln in c["lines"]) / dur
        if cps > max_cps:
            issues.append({"cue": n, "rule": "cps", "value": round(cps, 1)})
        if c["style"] == "srt" and c["start"] < prev_end - 1e-3:
            issues.append({"cue": n, "rule": "overlap", "value": round(prev_end - c["start"], 3)})
        prev_end = c["end"]
    return {"status": "ok" if not issues else "fail", "cues": len(used), "issues": issues}


# ---------------------------------------------------------------- coverage

def coverage(words, cues, offset=0.0, tolerance=0.25, exclude=frozenset(), min_gap=0.4) -> dict:
    """offset: seconds added to transcript time to reach subtitle time (clip cut at S -> offset -S)."""
    used = [{**c, "t0": c["start"] - offset, "t1": c["end"] - offset} for c in cues
            if not c["drawing"] and c["style"].lower() not in exclude]

    def hit(w, c):
        return c["t0"] < w["end"] + tolerance and c["t1"] > w["start"] - tolerance

    flags = [any(hit(w, c) for c in used) for w in words]
    gaps, run = [], []
    for w, ok in zip(words + [None], flags + [True]):
        if ok:
            if run:
                d = run[-1]["end"] - run[0]["start"]
                gaps.append({"start": round(run[0]["start"], 3), "end": round(run[-1]["end"], 3), "duration": round(d, 3),
                             "text": " ".join(x["w"] for x in run), "severity": "warn" if d >= min_gap else "info"})
            run = []
        else:
            run.append(w)
    orphans = [{"start": c["start"], "end": c["end"], "text": " ".join(c["lines"])} for c in used
               if not any(hit(w, c) for w in words)]
    blocking = sum(1 for g in gaps if g["severity"] == "warn")
    return {"status": "fail" if blocking else "ok", "words": len(words), "covered_words": sum(flags),
            "coverage_pct": round(100.0 * sum(flags) / len(words), 1) if words else 100.0,
            "gaps": gaps, "blocking_gaps": blocking, "orphan_cues": orphans}


# ---------------------------------------------------------------- transcript -> srt

def srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def chunk_words(words, max_cpl=32, max_lines=2, max_dur=4.0, max_gap=0.6) -> list[dict]:
    """Group words into cues that respect CPL x lines, max duration, and break on pauses or sentence ends."""
    cues, cur = [], []

    def flush():
        if not cur:
            return
        lines, line = [], ""
        for w in cur:
            cand = (line + " " + w["w"]).strip()
            if len(cand) > max_cpl and line:
                lines.append(line)
                line = w["w"]
            else:
                line = cand
        lines.append(line)
        cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "lines": lines})
        cur.clear()

    for w in words:
        if cur:
            text = " ".join(x["w"] for x in cur + [w])
            too_long = len(text) > max_cpl * max_lines or w["end"] - cur[0]["start"] > max_dur
            if too_long or w["start"] - cur[-1]["end"] > max_gap or re.search(r"[.!?]$", cur[-1]["w"]):
                flush()
        cur.append(w)
    flush()
    return cues


def to_srt(cues: list[dict]) -> str:
    return "\n".join(f"{n}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n" + "\n".join(c["lines"]) + "\n"
                     for n, c in enumerate(cues, 1))


# ---------------------------------------------------------------- karaoke ASS

def ass_ts(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_alpha(opacity: float) -> str:
    return f"{int(round((1 - opacity) * 255)):02X}"


def bgr(hex_rgb: str) -> str:
    h = hex_rgb.lstrip("#")
    return f"{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def rounded_rect(x0, y0, x1, y1, r) -> str:
    """Rounded rectangle in ASS drawing syntax (libass cannot round BorderStyle 3 boxes)."""
    k = 0.5523 * r
    p = lambda v: str(int(round(v)))  # noqa: E731
    return (f"m {p(x0 + r)} {p(y0)} l {p(x1 - r)} {p(y0)} b {p(x1 - r + k)} {p(y0)} {p(x1)} {p(y0 + r - k)} {p(x1)} {p(y0 + r)} "
            f"l {p(x1)} {p(y1 - r)} b {p(x1)} {p(y1 - r + k)} {p(x1 - r + k)} {p(y1)} {p(x1 - r)} {p(y1)} "
            f"l {p(x0 + r)} {p(y1)} b {p(x0 + r - k)} {p(y1)} {p(x0)} {p(y1 - r + k)} {p(x0)} {p(y1 - r)} "
            f"l {p(x0)} {p(y0 + r)} b {p(x0)} {p(y0 + r - k)} {p(x0 + r - k)} {p(y0)} {p(x0 + r)} {p(y0)}")


def _measurer(spec):
    try:
        from PIL import ImageFont
        font = ImageFont.truetype(spec["font_file"], spec["font_px"])
        return lambda s: (lambda b: b[2] - b[0])(font.getbbox(s)), "pillow"
    except Exception:
        return lambda s: len(s) * spec["font_px"] * 0.55, "estimate"


def build_karaoke(spec: dict) -> tuple[str, list[dict]]:
    W, H = spec.get("play_res", [1080, 1920])
    fpx = spec.get("font_px", 56)
    width, how = _measurer(spec)
    box_a, ina = ass_alpha(spec.get("box_opacity", 0.8)), ass_alpha(spec.get("inactive_opacity", 0.3))
    col = bgr(spec.get("box_rgb", "111827"))
    pad, bh, pitch, r = spec.get("pad_x", 36), spec.get("box_h", 92), spec.get("line_pitch", 96), spec.get("radius", 14)
    name = spec.get("font_name", "Arial")
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            f"Style: Box,{name},{fpx},&H{box_a}{col},&H{box_a}{col},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
            f"Style: Kara,{name},{fpx},&H00FFFFFF,&H{ina}FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    out, report = [], []
    for ev in spec["events"]:
        lines = ev["lines"]
        cx = ev.get("center_x", W / 2)
        top = ev.get("bottom", H * 0.78) - (bh + pitch * (len(lines) - 1))
        words = [w for ln in lines for w in ln.split()]
        onsets = ev["onsets"]
        if len(onsets) != len(words):
            raise ValueError(f"event at {ev['start']}: {len(words)} words but {len(onsets)} onsets")
        path, boxes = "", []
        for i, ln in enumerate(lines):
            tw = width(ln)
            x0, x1, y0 = cx - tw / 2 - pad, cx + tw / 2 + pad, top + i * pitch
            path += rounded_rect(x0, y0, x1, y0 + bh, r) + " "
            boxes.append([round(x0), round(y0), round(x1), round(y0 + bh)])
        out.append(f"Dialogue: 0,{ass_ts(ev['start'])},{ass_ts(ev['end'])},Box,,0,0,0,,{{\\pos(0,0)\\p1}}{path.strip()}{{\\p0}}")
        wi = 0
        for i, ln in enumerate(lines):
            ws = ln.split()
            lead = int(round((onsets[wi] - ev["start"]) * 100))
            parts = [f"{{\\k{lead}}}"] if lead > 0 else []
            for j, w in enumerate(ws):
                k = wi + j
                nxt = onsets[k + 1] if k + 1 < len(onsets) else ev["end"]
                parts.append(f"{{\\k{max(1, int(round((nxt - onsets[k]) * 100)))}}}{w}{' ' if j < len(ws) - 1 else ''}")
            wi += len(ws)
            out.append(f"Dialogue: 1,{ass_ts(ev['start'])},{ass_ts(ev['end'])},Kara,,0,0,0,,"
                       f"{{\\pos({cx:.0f},{top + i * pitch + bh / 2:.0f})}}{''.join(parts)}")
        report.append({"start": ev["start"], "end": ev["end"], "boxes": boxes,
                       "fits": all(b[0] >= 0 and b[2] <= W for b in boxes)})
    return head + "\n".join(out) + "\n", report + [{"width_source": how}]


# ---------------------------------------------------------------- cli

def subs_selftest() -> dict:
    fails = []
    srt = "1\n00:00:00,000 --> 00:00:01,000\nThis line is definitely far too long for a vertical caption\n\n2\n00:00:00,500 --> 00:00:02,000\nok\n"
    rules = {i["rule"] for i in lint(parse_srt(srt))["issues"]}
    if not {"cpl", "cps", "overlap"} <= rules:
        fails.append(f"lint rules {rules}")
    ass = ("[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
           "Dialogue: 1,0:00:00.00,0:00:02.00,Kara,,0,0,0,,{\\k50}hello {\\k50}world\n")
    words = [{"w": "hello", "start": 0.1, "end": 0.5}, {"w": "world", "start": 0.6, "end": 1.0}, {"w": "gone", "start": 5.0, "end": 5.6}]
    cov = coverage(words, parse_ass(ass))
    if cov["status"] != "fail" or cov["covered_words"] != 2 or cov["gaps"][0]["text"] != "gone":
        fails.append("coverage")
    chunks = chunk_words([{"w": f"word{i}.", "start": i, "end": i + 0.5} for i in range(3)])
    if len(chunks) != 3 or not to_srt(chunks).startswith("1\n00:00:00,000 --> 00:00:00,500"):
        fails.append("chunk/srt")
    text, rep = build_karaoke({"font_file": "missing.ttf", "font_px": 56,
                               "events": [{"start": 0, "end": 2, "lines": ["hello world"], "onsets": [0.2, 0.8]}]})
    if "\\k20" not in text or "\\k60" not in text or "\\p1" not in text or not rep[0]["fits"]:
        fails.append("karaoke")
    if [c["lines"] for c in parse_ass(text) if not c["drawing"]] != [["hello world"]]:
        fails.append("karaoke round trip")
    return {"status": "ok" if not fails else "fail", "selftest": "edit_footage.py subtitles", "failures": fails}


def subs_main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="edit_footage.py")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("lint"); s.add_argument("file", type=Path)
    s.add_argument("--max-cpl", type=int, default=32); s.add_argument("--max-lines", type=int, default=2)
    s.add_argument("--max-cps", type=float, default=17.0); s.add_argument("--min-duration", type=float, default=0.8)
    s = sub.add_parser("karaoke"); s.add_argument("spec", type=Path); s.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("coverage"); s.add_argument("--transcript", type=Path, required=True)
    s.add_argument("--subs", type=Path, required=True); s.add_argument("--offset", type=float, default=0.0)
    s.add_argument("--tolerance", type=float, default=0.25); s.add_argument("--min-gap", type=float, default=0.4)
    s.add_argument("--exclude-styles", default="", help="comma list of styles that never count (e.g. name tags)")
    s = sub.add_parser("srt"); s.add_argument("transcript", type=Path); s.add_argument("--out", type=Path, required=True)
    s.add_argument("--max-cpl", type=int, default=32); s.add_argument("--max-lines", type=int, default=2)
    s.add_argument("--max-dur", type=float, default=4.0)
    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.selftest:
            res = subs_selftest()
        elif a.cmd == "lint":
            res = lint(load_cues(a.file), a.max_cpl, a.max_lines, a.max_cps, a.min_duration)
        elif a.cmd == "karaoke":
            text, rep = build_karaoke(read_data(a.spec))
            a.out.write_text(text, encoding="utf-8-sig")
            res = {"status": "ok" if all(r.get("fits", True) for r in rep) else "warn", "out": str(a.out), "events": rep}
        elif a.cmd == "coverage":
            words = load_words(json.loads(a.transcript.read_text(encoding="utf-8-sig")))
            ex = frozenset(x.strip().lower() for x in a.exclude_styles.split(",") if x.strip())
            res = coverage(words, load_cues(a.subs), a.offset, a.tolerance, ex, a.min_gap)
        elif a.cmd == "srt":
            cues = chunk_words(load_words(json.loads(a.transcript.read_text(encoding="utf-8-sig"))), a.max_cpl, a.max_lines, a.max_dur)
            a.out.write_text(to_srt(cues), encoding="utf-8")
            res = {"status": "ok", "out": str(a.out), "cues": len(cues)}
        else:
            res = {"status": "ok", "subcommands": sorted(sub.choices)}
    except (OSError, ValueError, KeyError, TypeError) as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] in ("ok", "warn") else 1


# ================================================================ transcribe





def pick_model(model: str | None, language: str) -> str:
    if model:
        if model.endswith(".en") and language != "en":
            raise ValueError(f"model {model} is English-only; use a multilingual model for '{language}'")
        return model
    return "medium.en" if language == "en" else "medium"


def low_confidence(segments: list[dict], threshold: float = 0.5) -> list[dict]:
    return [w for s in segments for w in s.get("words", []) if w.get("p", 1.0) < threshold]


def transcribe(video: Path, model: str, language: str, prompt: str | None, model_dir: str | None) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"status": "error", "error": "faster-whisper not installed (pip install faster-whisper)"}
    ff = find_ffmpeg()
    if not ff or not video.exists():
        return {"status": "error", "error": "ffmpeg or input missing"}
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run([ff, "-nostdin", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-y", str(wav)], check=True)
        m = WhisperModel(model, device="cpu", compute_type="int8", download_root=model_dir)
        segs, info = m.transcribe(str(wav), language=language, word_timestamps=True, beam_size=5,
                                  initial_prompt=prompt, vad_filter=True)
        segments = [{"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip(),
                     "words": [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
                                "p": round(w.probability, 3)} for w in (s.words or [])]} for s in segs]
    return {"status": "ok", "model": model, "language": language, "duration": round(info.duration, 2),
            "segments": segments, "low_confidence_words": low_confidence(segments)}


def transcribe_selftest() -> dict:
    fails = []
    if pick_model(None, "en") != "medium.en" or pick_model(None, "tr") != "medium":
        fails.append("pick_model defaults")
    try:
        pick_model("small.en", "de")
        fails.append("English-only model accepted for German")
    except ValueError:
        pass
    segs = [{"start": 0, "end": 1, "text": "hi there", "words": [{"w": "hi", "start": 0, "end": 0.4, "p": 0.9},
                                                                  {"w": "there", "start": 0.5, "end": 1, "p": 0.3}]}]
    if [w["w"] for w in low_confidence(segs)] != ["there"]:
        fails.append("low_confidence")
    if "hi there" not in to_srt(chunk_words(load_words({"segments": segs}))):
        fails.append("srt from segments")
    return {"status": "ok" if not fails else "fail", "selftest": "edit_footage.py transcribe", "failures": fails}


def transcribe_main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="edit_footage.py transcribe")
    ap.add_argument("video", type=Path, nargs="?")
    ap.add_argument("--out", type=Path, help="write <out>.json and <out>.srt")
    ap.add_argument("--language", default="en")
    ap.add_argument("--model", help="faster-whisper model (default medium.en for en, medium otherwise)")
    ap.add_argument("--model-dir", help="model cache folder")
    ap.add_argument("--prompt", help="proper nouns / context to bias recognition")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = transcribe_selftest()
    elif not a.video:
        res = {"status": "error", "error": "video path required"}
    else:
        try:
            res = transcribe(a.video, pick_model(a.model, a.language), a.language, a.prompt, a.model_dir)
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        if res["status"] == "ok" and a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            a.out.with_suffix(".srt").write_text(to_srt(chunk_words(load_words(res))), encoding="utf-8")
            res = {k: v for k, v in res.items() if k != "segments"} | {"json": str(a.out.with_suffix(".json"))}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


# ================================================================ frames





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


def frames_run(video: Path, out: Path, times: str | None, count: int, tile: str | None, width: int) -> dict:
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


def frames_selftest() -> dict:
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
    return {"status": "ok" if not fails else "fail", "selftest": "edit_footage.py frames", "failures": fails}


def frames_main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="edit_footage.py frames")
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
        res = frames_selftest()
    elif not a.video:
        res = {"status": "error", "error": "video path required"}
    else:
        try:
            res = frames_run(a.video, a.out, a.times, a.count, a.tile, a.width)
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


# ================================================================ timeline

def timeline_length(data: list[dict]) -> float:
    """Final duration of sequential cuts before transitions."""
    if any(row["start"] < 0 or row["end"] <= row["start"] for row in data):
        raise ValueError("each cut needs a positive duration")
    return round(sum(row["end"] - row["start"] for row in data), 6)


def timeline_main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="edit_footage.py timeline", description="Sum of EDL range lengths.")
    ap.add_argument("--input", type=Path, required=True, help='JSON list like [{"start":1,"end":4}]')
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = {"status": "ok", "result": timeline_length(json.loads(a.input.read_text(encoding="utf-8-sig")))}
    except (ValueError, TypeError, KeyError, OSError) as e:
        res = {"status": "fail", "error": str(e)}
    print(json.dumps(res))
    return 0 if res["status"] == "ok" else 1


# ---------------------------------------------------------------- dispatch

SUBS_CMDS = {"lint", "karaoke", "coverage", "srt"}
OTHER = {"frames": frames_main, "transcribe": transcribe_main, "timeline": timeline_main}


def selftest() -> dict:
    parts = [edit_selftest(), subs_selftest(), frames_selftest(), transcribe_selftest()]
    try:
        if timeline_length([{"start": 1, "end": 4}, {"start": 2, "end": 6}]) != 7:
            parts.append({"status": "fail", "failures": ["timeline_length"]})
    except ValueError as e:
        parts.append({"status": "fail", "failures": [f"timeline_length {e}"]})
    fails = [f for p in parts for f in p.get("failures", [])]
    return {"status": "ok" if not fails else "fail", "selftest": "edit_footage.py", "failures": fails}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in argv:
        res = selftest()
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res["status"] == "ok" else 1
    cmd = next((x for x in argv if not x.startswith("-")), None)
    if cmd in OTHER:
        argv.remove(cmd)
        return OTHER[cmd](argv)
    if cmd in SUBS_CMDS:
        return subs_main(argv)
    if cmd is None:
        footage = ["burn", "concat", "cut", "duck", "loudnorm", "probe", "qa", "scenes", "silence"]
        print(json.dumps({"status": "ok", "subcommands": sorted(footage + list(SUBS_CMDS) + list(OTHER)),
                          "ffmpeg": bool(find_ffmpeg())}))
        return 0
    return edit_main(argv)


if __name__ == "__main__":
    sys.exit(main())
