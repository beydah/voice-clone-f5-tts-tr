# Edit mode reference (real recorded footage)

Read when the input is real footage: events, interviews, talks, screen recordings, promo clips.
All commands run from the skill folder; `scripts/edit_footage.py` prints JSON with `status`.

## 1. Pipeline

| # | Step | Command |
|---|---|---|
| 1 | Analyze | `python scripts/edit_footage.py probe --input raw.mp4 --json`; `python scripts/edit_footage.py scenes --input raw.mp4 --contact-sheet work/scenes.jpg --json` |
| 2 | Transcript | `python scripts/edit_footage.py transcribe raw.mp4 --out work/raw --language en --json` (word times + SRT; non-English needs a multilingual model; ask before the first model download) |
| 3 | EDL + approval | Write `edl.json` (section 3); `python scripts/edit_footage.py timeline --input edl.json --json` gives the total length; show it and render only after a yes |
| 4 | Cut | `python scripts/edit_footage.py cut --input raw.mp4 --segments edl.json --output work/cuts --json` |
| 5 | Reframe / join | `python scripts/edit_footage.py concat --inputs work/cuts/01.mp4 [...] --output work/clip_vertical.mp4 --size 1080x1920 --fit crop --json` (one input = reframe only) |
| 6 | Captions | From transcript: `edit_footage.py srt work/raw.json --out work/clip.srt --json`; karaoke: fill `templates/karaoke-spec.json`, then `edit_footage.py karaoke spec.json --out work/clip.ass --json`; check with `edit_footage.py lint work/clip.ass --json` |
| 7 | Burn-in | `edit_footage.py burn --input work/clip_vertical.mp4 --subs work/clip.ass --fontsdir fonts --output work/clip_subbed.mp4 --json` |
| 8 | Audio | Music only if chosen: `edit_footage.py duck --video in.mp4 --music track.mp3 --output mixed.mp4`; dead air: `edit_footage.py silence --input in.mp4 --json` (`--cut --output` only if the EDL allows); last: `edit_footage.py loudnorm --input in.mp4 --output out.mp4 --target -14 --tp -1 --json` |
| 9 | QA | `edit_footage.py coverage --transcript work/raw.json --subs work/clip.ass --offset -<source start> --json` (fail = spoken words without a caption); `edit_footage.py qa --input out.mp4 --size 1080x1920 --json`; `edit_footage.py frames out.mp4 --out work/qa --times 0.5,mid,end-0.5 --json` |
| 10 | Judge + deliver | Score with section 2; fill `templates/report.toon` (`mode: edit`); deliver only after `qa` and `coverage` are ok |

Order matters: cut -> reframe -> captions -> burn-in -> duck -> loudnorm. Two-pass loudnorm copies the
video stream, so it follows the last re-encode. Work files go to `outputs/<YYYY-MM-DD>_<slug>/` or the
project's own media folder; the raw footage is never modified.

Edit-mode rules:
- Snap cuts to word times, end on the sentence, keep ~1 s margin that does not touch a neighbour word.
- Each EDL range is its own clip; no silent merging, no fade to black.
- Names, titles and organizations come from an official source the user gives; caption brand colours
  come from the client's official site or LOCAL.md.
- Social reels get burned-in captions (no sidecar). Target -14 LUFS integrated, true peak <= -1 dBTP.
- Music: licensed or user-supplied only, ramps >= 0.8 s, offer `v1..vN` options; attribution goes in a
  text file next to the delivery, not on the video.
- Say plainly what you did not watch or listen to end to end; the contact sheet is evidence, not a full review.

## 2. Edit judge rubric (pass >= 80 / 100)

| Dimension | Pts | Pass looks like |
|---|---|---|
| CUT | 25 | No clipped words; sentence-complete ranges; clean margins; no black flashes at joins |
| CAPTIONS | 25 | Coverage ok; lint ok (<= 32 CPL, <= 2 lines, <= 17 CPS); names spelled per source; inside the safe area |
| AUDIO | 20 | `qa` loudness and true peak pass; music ducked under speech; no pumping, no dead air left |
| FRAME | 15 | Correct size/fps/yuv420p; subject not cropped by the 9:16 reframe; tags readable |
| BRIEF | 15 | Intake answers honoured; assumptions listed; naming and delivery as asked |

Below 80: fix the lowest dimension and re-run steps 7-9 (max 3 rounds), then deliver the best version
with the gaps named.

Runtime needs: ffmpeg (PATH or `pip install imageio-ffmpeg`); optional `faster-whisper` (transcribe)
and `pillow` (exact karaoke box widths).

## 3. EDL (edit decision list)

The EDL is one JSON list and also the `--segments` input of `scripts/edit_footage.py cut`.
Show it to the user and get a yes before rendering (single-clip fixes may skip the approval).
Start from the example below (two rows).

```json
[
  {"clip": "raw_interview.mp4", "start": 12.4, "end": 41.9, "name": "01_intro",
   "reason": "intro sentence; ends at sentence end, 1 s margin, neighbour word untouched"},
  {"clip": "raw_interview.mp4", "start": 95.0, "end": 128.2, "name": "02_campus",
   "reason": "answer about the campus"}
]
```

| Field | Meaning |
|---|---|
| `clip` | Source file (documentation; `cut` takes the file from `--input`, so run it once per source with that source's rows) |
| `start`, `end` | Seconds in the source, already snapped to word times with the ~1 s margin; `cut` default `--pad 0` adds nothing |
| `name` | Output file stem (sanitized to ASCII by the script); number it |
| `reason` | Why this range (shown to the user; ignored by the script) |

Check without rendering: `python scripts/edit_footage.py cut --input raw.mp4 --segments edl.json --output cuts/ --dry-run --json`.

## 4. Cutting rules
- Do not cut mid-speech. Snap to transcript word times, extend to the sentence end, add ~1 s margin;
  the margin must not reach into a neighbouring word.
- Each range is its own clip; never merge ranges silently.
- No fade to black at start or end; at most ~0.05 s audio smoothing. A light dip at a montage close is fine.
- `start < end`, no negative times; ranges from one source should not overlap unless intended.

## 5. Known traps
| Trap | Fix |
|---|---|
| Whisper word times drift ~0.2 s | margins absorb it; check neighbour words in the transcript |
| Mapping captions from a merged timeline back to the source drifts | re-run `edit_footage.py coverage` on the final timeline |
| Source with an empty or near-silent audio stream (~2 kb/s) | `concat` synthesizes silence with `anullsrc` for audio-less inputs; treat near-empty ones the same |
| 10-bit HEVC / odd pixel formats | every encode ends in `format=yuv420p` (built into the script) |
| Mixed fps / sample rates before joining | `concat` normalizes fps, timebase, 48 kHz stereo |
| Exact frame grabs | `select=eq(n\,N)` beats `-ss` when a specific frame number matters |
| Loudness before burn-in | two-pass `loudnorm` stream-copies video, so run it after the final burn-in re-encode and after any music duck |
| Stream-copy cuts start on keyframes only | default re-encode is exact; use `--copy` only for rough previews |
| ffmpeg in loops eats stdin | the scripts always pass `-nostdin` |
