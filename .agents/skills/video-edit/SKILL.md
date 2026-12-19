---
name: video-edit
description: Edits real recorded footage into delivery-ready social video - 5-question intake, analysis, EDL plan with approval, word-timed transcript, cuts, vertical reframe, burned-in karaoke captions, audio fixes (music ducking, loudnorm -14 LUFS / -1 dBTP, dead-air removal), QA self-check and a delivery report. Ships self-contained ffmpeg scripts (probe/scenes/cut/concat/silence/loudnorm/duck/burn/qa, subtitle lint/karaoke/coverage, frame contact sheets, local transcription). Use for "video-edit", "edit this video", "cut the video", "add subtitles", "burn captions", "make it a reel", "convert to vertical", "fix the audio", "normalize loudness", or any task on real recorded footage (events, interviews, talks, promo clips). For videos generated from scratch use video-gen; for music beds use audio-gen. Canonical version; a project-level LOCAL.md overrides it.
version: 2
---

# /video-edit - Real-Footage Editing Loop

Scope: **real recordings** (cut, captions, audio, reframe, delivery). Nothing is filmed or generated here;
from-scratch motion graphics or AI video go to `video-gen`, composed music to `audio-gen`.
All scripts are Python 3, run with `--json`, print a `status`, and find ffmpeg on PATH or via `imageio-ffmpeg`.

## Step 0 - Local override
Read `LOCAL.md` next to this file (or `.agents/skills/video-edit/LOCAL.md` in the repo) first; it wins on
conflict. Typical content: caption font and colours per client, delivery folder layout, naming suffixes,
language pairs, fonts folder, approved music sources.

## Step 1 - Intake: 5 questions
Ask exactly these 5 in one round, each with a **recommended default**. Claude Code: AskUserQuestion (4 + 1).
Other harnesses: one numbered message. **No user channel:** take the defaults and list them as
`Assumptions` in the delivery report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Platform, format, length** - where will it run, aspect, target length per clip? | Instagram Reels / TikTok, 9:16 1080x1920 crop, 30-60 s per clip |
| 2 | **Purpose, audience, message** - which moments matter, who watches, what must they take away? | Keep complete answers that carry one idea each; drop warm-up and filler |
| 3 | **Source material** - which files, speakers' names/titles, logos, official spellings, music to use? | Only the files given; names from an official list; no music unless supplied |
| 4 | **Style and brand** - caption font/colours, name tag, tone, things to avoid? | Karaoke captions in a dark rounded box, white text; brand colour from the client's official site, never guessed |
| 5 | **Delivery and constraints** - caption language, loudness, deadline, file naming, where to deliver? | Burned-in captions in the speech language (or English if asked), -14 LUFS / -1 dBTP, `<name>_vertical.mp4`, local folder |

## Loop
| # | Step | Command (from the skill folder) |
|---|---|---|
| 1 | Analyze | `python scripts/video_edit.py probe --input raw.mp4 --json`; `python scripts/video_edit.py scenes --input raw.mp4 --contact-sheet work/scenes.jpg --json` |
| 2 | Transcript | `python scripts/transcribe.py raw.mp4 --out work/raw --language en --json` (word times + SRT; non-English needs a multilingual model; ask before the first model download) |
| 3 | EDL + **approval** | Write `edl.json` from `templates/edl.json` (`references/edl.md`); show it; render only after a yes |
| 4 | Cut | `python scripts/video_edit.py cut --input raw.mp4 --segments edl.json --output work/cuts --json` |
| 5 | Reframe / join | `python scripts/video_edit.py concat --inputs work/cuts/01.mp4 [...] --output work/clip_vertical.mp4 --size 1080x1920 --fit crop --json` (one input = reframe only) |
| 6 | Captions | Build from transcript: `python scripts/subtitles.py srt work/raw.json --out work/clip.srt --json`, or karaoke: fill `templates/karaoke-spec.json` -> `python scripts/subtitles.py karaoke spec.json --out work/clip.ass --json`; lint: `python scripts/subtitles.py lint work/clip.ass --json` |
| 7 | Burn-in | `python scripts/video_edit.py burn --input work/clip_vertical.mp4 --subs work/clip.ass --fontsdir fonts --output work/clip_subbed.mp4 --json` |
| 8 | Audio | Music (only if chosen): `video_edit.py duck --video in.mp4 --music track.mp3 --output mixed.mp4`; dead air: `video_edit.py silence --input in.mp4 --json` (add `--cut --output` only if the EDL allows); **last**: `video_edit.py loudnorm --input in.mp4 --output out.mp4 --target -14 --tp -1 --json` |
| 9 | QA self-check | `python scripts/subtitles.py coverage --transcript work/raw.json --subs work/clip.ass --offset -<source start> --json` (fail = spoken words without a caption); `python scripts/video_edit.py qa --input out.mp4 --size 1080x1920 --json`; `python scripts/frames.py out.mp4 --out work/qa --times 0.5,mid,end-0.5 --json` |
| 10 | Judge + deliver | Score with the rubric below; fill `templates/delivery-report.toon`; deliver only after `qa` and `coverage` are ok |

Order matters: cut -> reframe -> captions -> burn-in -> duck -> loudnorm (loudnorm copies the video stream,
so it must follow the last re-encode). Keep work files in `outputs/<YYYY-MM-DD>_<slug>/` or the project's own media folder.

## Critical rules
- **Never cut mid-speech**; snap to word times, end on the sentence, ~1 s margin that does not touch a neighbour word.
- Each EDL range is its own clip; no silent merging. No fade to black.
- Names, titles and organizations come from an official source the user gives; caption brand colours come
  from the client's official site or LOCAL.md, never guessed.
- Every spoken word is covered by a caption cue before delivery (`subtitles.py coverage` ok).
- Social reels get **burned-in** captions (no sidecar). Target -14 LUFS integrated, true peak <= -1 dBTP.
- Music: licensed or user-supplied only, soft ramps (>= 0.8 s), offer options `v1..vN` for the user to
  pick; attribution goes in a text file with the delivery, not on the video.
- External uploads (social platforms, cloud drives, CMS) only with the user's explicit approval.
  Large media stays out of git.
- Say plainly what you did not watch or listen to end to end; the contact sheet is evidence, not a full review.

## Judge rubric (pass >= 80 / 100)
| Dimension | Pts | Pass looks like |
|---|---|---|
| CUT | 25 | No clipped words; sentence-complete ranges; margins clean; no black flashes at joins |
| CAPTIONS | 25 | Coverage ok; lint ok (<= 32 CPL, <= 2 lines, <= 17 CPS); names spelled per source; inside the safe area |
| AUDIO | 20 | `qa` loudness and true peak pass; music ducked under speech; no pumping, no dead air left in |
| FRAME | 15 | Correct size/fps/yuv420p; subject not cropped by the 9:16 reframe; tags readable |
| BRIEF | 15 | Intake answers honoured; assumptions listed; naming and delivery as asked |

Below 80: fix the lowest dimension only and re-run steps 7-9 (max 3 rounds), then deliver the best version
with the gaps named.

## File map
| File | Job |
|---|---|
| `scripts/video_edit.py` | probe, scenes, cut (EDL), concat/reframe, silence, loudnorm, duck, burn, qa |
| `scripts/subtitles.py` | SRT/ASS lint, karaoke ASS builder, transcript coverage, transcript -> SRT |
| `scripts/transcribe.py` | faster-whisper word-timed transcript (+ SRT), local CPU |
| `scripts/frames.py` | Frames at given times or evenly spaced + contact sheet |
| `references/edl.md` | EDL format, cutting rules, known ffmpeg/transcript traps |
| `templates/edl.json` | Blank EDL |
| `templates/karaoke-spec.json` | Karaoke caption spec (font, box, events with word onsets) |
| `templates/delivery-report.toon` | Delivery report with intake answers, QA results and judge score |

Selftests (offline, stdlib only): `python scripts/<name>.py --selftest --json` -> `{"status": "ok"}` for all four.
Runtime needs: ffmpeg (PATH or `pip install imageio-ffmpeg`); optional `faster-whisper` (transcribe),
`pillow` (exact karaoke box widths).

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/caption-review.toon`, `templates/delivery-report.toon`, `templates/edit-brief.toon`, `templates/edl.json`, `templates/karaoke-spec.json`
- References: `references/edl.md`, `references/example-caption-review.toon`, `references/example-cut-review.toon`, `references/example-delivery-report.toon`, `references/example-edit-brief.toon`

### Offline checks

Use `--input FILE --json` with the JSON shape shown below or `--selftest` for a built-in example.

- `scripts/timeline_length.py` — Calculate final duration for sequential cuts before transitions. `[{"start":1,"end":4},{"start":2,"end":6}]`
