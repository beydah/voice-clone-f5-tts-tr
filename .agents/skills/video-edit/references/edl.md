# EDL (edit decision list) and cutting rules

The EDL is one JSON list and also the `--segments` input of `scripts/video_edit.py cut`.
Show it to the user and get a yes before rendering (single-clip fixes may skip the approval).
Blank copy: `templates/edl.json`.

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

Check without rendering: `python scripts/video_edit.py cut --input raw.mp4 --segments edl.json --output cuts/ --dry-run --json`.

## Cutting rules
- **Never cut mid-speech.** Snap to transcript word times, extend to the sentence end, add ~1 s margin;
  the margin must not reach into a neighbouring word.
- Each range is its own clip; never merge ranges silently.
- No fade to black at start or end; at most ~0.05 s audio smoothing. A light dip at a montage close is fine.
- `start < end`, no negative times; ranges from one source should not overlap unless intended.

## Known traps
| Trap | Fix |
|---|---|
| Whisper word times drift ~0.2 s | margins absorb it; check neighbour words in the transcript |
| Mapping captions from a merged timeline back to the source drifts | re-run `subtitles.py coverage` on the final timeline |
| Source with an empty or near-silent audio stream (~2 kb/s) | `concat` synthesizes silence with `anullsrc` for audio-less inputs; treat near-empty ones the same |
| 10-bit HEVC / odd pixel formats | every encode ends in `format=yuv420p` (built into the script) |
| Mixed fps / sample rates before joining | `concat` normalizes fps, timebase, 48 kHz stereo |
| Exact frame grabs | `select=eq(n\,N)` beats `-ss` when a specific frame number matters |
| Loudness before burn-in | two-pass `loudnorm` stream-copies video, so run it **after** the final burn-in re-encode and after any music duck |
| Stream-copy cuts start on keyframes only | default re-encode is exact; use `--copy` only for rough previews |
| ffmpeg in loops eats stdin | the scripts always pass `-nostdin` |
