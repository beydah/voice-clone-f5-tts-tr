#!/usr/bin/env python3
"""subtitles (video-edit skill): SRT/ASS lint, karaoke ASS builder, transcript coverage, transcript -> SRT.

Subcommands:
  lint      SRT or ASS: chars per line, lines per cue, reading speed (CPS), min duration, overlaps
  karaoke   JSON spec -> ASS with rounded caption boxes and per-word karaoke highlight
  coverage  word-timed transcript JSON vs ASS: spoken words with no caption cue (fail) and orphan cues
  srt       word-timed transcript JSON -> SRT, re-chunked to fit CPL / lines / duration limits

Transcript JSON: {"segments": [{"start", "end", "text", "words": [{"w", "start", "end"}]}]}
(the format written by transcribe.py). Pillow is optional: with it, karaoke boxes hug the measured
text width; without it widths are estimated (0.55 x font size per character).
Selftest: `python subtitles.py --selftest --json` (offline, stdlib).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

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

def selftest() -> dict:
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
    return {"status": "ok" if not fails else "fail", "selftest": "subtitles.py", "failures": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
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
            res = selftest()
        elif a.cmd == "lint":
            res = lint(load_cues(a.file), a.max_cpl, a.max_lines, a.max_cps, a.min_duration)
        elif a.cmd == "karaoke":
            text, rep = build_karaoke(json.loads(a.spec.read_text(encoding="utf-8")))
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


if __name__ == "__main__":
    sys.exit(main())
