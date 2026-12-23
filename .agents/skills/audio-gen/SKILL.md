---
name: audio-gen
description: Composes music beds and sound effects for videos, reels, promos and apps in code (numpy + scipy + pedalboard + bundled ffmpeg), so there is no licence or download question. Runs a 5-question intake, writes a TOON spec (duration, bpm, key, progression, section times, SFX cues), renders a warm advert-style mix, loudness-normalises it and can mux it into an existing MP4 without re-encoding the picture. Use for "audio-gen", "audiogen", "make music", "sound effects", "music for this video", "jingle", "background music", "fix the sound bed", or the audio step of video-gen. Not for picture or footage editing (video-gen) or voice-over scripts. A project LOCAL.md overrides this file.
---

# audio-gen - music and SFX in code

Sibling of `video-gen` (picture and footage). This skill owns the sound.

## 0. Local override
Read `LOCAL.md` next to this file; it wins on conflict (brand sound, default LUFS, output folder).

## 1. Intake - 5 questions
Ask all five in one round, each with its default (full wording in `references/judge-rubric.toon`, `intake`).
If no one can answer, take the defaults and list them as assumptions. Record the answers in
`templates/audio-brief.toon`, copied to the run folder `outputs/<YYYY-MM-DD>_<slug>/`.

| # | Question | Default |
|---|---|---|
| 1 | Use and length - which video/app/platform, how many seconds, loop or one-shot? | Web promo / reel bed, length = the video, one-shot |
| 2 | Purpose and feel - what should the listener feel; 3 mood words? | Warm, confident, light advert drive |
| 3 | Picture events and sources - cut times, logo frame, existing video or voice-over file? | Take times from the video source (scene tokens / storyboard), not by ear |
| 4 | Style and references - tempo, key, instruments, brand sound, things to avoid? | C major, I-V-vi-IV, 80 bpm, warm palette; no chiptune, no trailer whooshes |
| 5 | Delivery and constraints - loudness, voice-over ducking, mux into MP4, deadline? | -20 LUFS, peak <= -1 dBFS, mux into the MP4, keep wav + spec |

## Modes
| Call | Does |
|---|---|
| `audio-gen` | Code composition (default): spec -> `scripts/audio_compose.py` -> wav (+ mp4 mux) |
| `audio-gen -stock` | Licensed library track. Ask before downloading; record source URLs and licence in the cue sheet |
| `audio-gen -ai` | Generated music: ACE-Step 1.5 locally (MIT) or a paid API. Model choice, hardware, caption rules: `references/audio-toolbox.toon` (`ai_*`). Fill the `ai` block of the brief. Ask before any download; never enter keys yourself |

Music the user already has: `python scripts/beat_grid.py --audio music.mp3 --json` measures bpm, first beat and bar length;
`python scripts/audio_compose.py loop music.wav --bpm 120 --start <first_beat> --bars 8 --out loop.wav --json` cuts a seamless
loop of whole bars; `seam_ok: false` means a click: move the start by a bar or raise `--xfade`.

## 2. Flow (code mode)
1. **Cue sheet** - map picture events to music and SFX in `templates/cue-sheet.toon`. Take times from
   the video source, not by ear. Choose a bpm so cuts land on bar lines (`scripts/beat_grid.py`).
2. **Spec** - copy `templates/spec.toon` to the run folder and fill it. Field meanings:
   `references/mix-standards.toon` (`spec_fields`). Full worked spec: `templates/spec-example-promo-50s.toon`.
   Check cues with `scripts/cue_check.py --input spec.toon --json`.
3. **Render** - `python scripts/audio_compose.py spec.toon --out mix.wav --video in.mp4 --mux out.mp4 --lufs -22 --json`.
   The spec is validated first (`status: error` + `errors`). Picture is stream-copied; audio AAC 160k;
   output reports `lufs` and `peak_dbfs`.
4. **Judge** - score with `references/judge-rubric.toon` (pass 80/100, max 3 rounds) and write
   `templates/mix-report.toon` as `mix-report-r<N>.toon`. You cannot listen: describe the arrangement by
   timestamps so the owner can judge.
5. **Iterate** - change one axis per round; `references/sound-design.toon` (`feedback_map`) turns feedback
   words into changes.
6. **Deliver** - MP4 + wav + spec + reports together, assumptions listed. Never replace a live asset
   without the owner's yes.

## Sound rules (short form)
Warm, not chiptune; SFX in key, sparse, 18-24 dB under the music; groove on the first cut, final chord
on the logo; -20..-23 LUFS for web promo, peak <= -1 dBFS; duck 6-9 dB under voice-over. Full list with
ids: `references/mix-standards.toon`.

## Files
| File | Job |
|---|---|
| `scripts/audio_compose.py` | spec -> music + SFX wav, loudness, optional mux; `loop` = seamless loop from a track |
| `scripts/beat_grid.py` | beat timestamps for bpm + duration; `--audio` measures the tempo of a file |
| `scripts/cue_check.py` | SFX cues outside the clip |
| `scripts/mix_headroom.py` | worst-case summed peak of simultaneous sources |
| `scripts/pcm_budget.py` | uncompressed PCM size of a wav |
| `references/judge-rubric.toon` | intake questions, rubric, pass rule |
| `references/mix-standards.toon` | sound rules, spec fields, check scripts |
| `references/sound-design.toon` | case study and feedback-to-change map |
| `references/audio-toolbox.toon` | tools and libraries; `-ai` mode: models, hardware, caption rules |
| `references/worked-examples.toon` | filled brief, cue sheet and mix report |
| `templates/*.toon` | audio-brief, cue-sheet, spec, spec-example-promo-50s, mix-report |

Scripts take `--input FILE` (`.toon` preferred, `.json` accepted) or `--selftest`, and print JSON with
`status`. Tests: `python -m pytest skills/audio-gen/tests -q`. Render needs numpy, scipy, pedalboard,
imageio-ffmpeg; selftests run without them.

## Outputs
Everything goes to `outputs/<YYYY-MM-DD>_<slug>/`: records as `.toon`, media as wav/mp4.
