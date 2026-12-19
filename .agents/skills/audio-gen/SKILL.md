---
name: audio-gen
description: Composes music beds and sound effects for videos, reels, promos and apps entirely in code (numpy + scipy + pedalboard + bundled ffmpeg), so there is no licence or download question. Starts with a 5-question intake, writes a JSON spec (duration, bpm, key, chord progression, section times, SFX cues), renders a warm advert-style mix, loudness-normalises it and can mux it into an existing MP4 without re-encoding the picture. Use for "audio-gen", "audiogen" (old name), "make music", "sound effects", "music for this video", "jingle", "background music", "fix the sound bed", or the audio step of video-gen. Canonical version; a project-level LOCAL.md overrides it.
---

# /audio-gen - Music and SFX in Code

Sibling of `video-gen` (picture from scratch) and `video-edit` (real footage). This skill owns the sound.

## Step 0 - Local override
Read `LOCAL.md` next to this file (or `.agents/skills/audio-gen/LOCAL.md` in the repo); it wins on
conflict (brand sound, default LUFS, output folder).

## Step 1 - Intake: 5 questions
Ask exactly these 5 in one round, each with a **recommended default** the user can accept as is.
Claude Code: AskUserQuestion (4 + 1). Other harnesses: one numbered message. **No user channel:** take
the defaults and list them under `Assumptions` in the report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Use and length** - which video/app/platform, how many seconds, loop or one-shot? | Web promo / reel bed, length = the video, one-shot |
| 2 | **Purpose and feel** - what should the listener feel; 3 mood words? | Warm, confident, light advert drive |
| 3 | **Picture events and sources** - cut times, logo frame, existing video or voice-over file? | Take times from the video source (scene tokens / storyboard), not by ear |
| 4 | **Style and references** - tempo, key, instruments, brand sound, things to avoid? | C major, I-V-vi-IV, 80 bpm, warm palette; no chiptune, no trailer whooshes |
| 5 | **Delivery and constraints** - loudness, voice-over ducking, mux into MP4, deadline? | -20 LUFS (-21..-23 for quiet beds), peak <= -1 dBFS, mux into the MP4, keep wav + spec |

## Modes
| Call | Does |
|---|---|
| `/audio-gen` | Code composition (default): spec -> `scripts/audio_compose.py` -> wav (+ mp4 mux) |
| `/audio-gen -stock` | Licensed library track. **Ask before downloading**; save a `LICENSE.md` with source URLs |
| `/audio-gen -ai` | MusicGen/AudioGen or a paid music API. Needs GPU or a key; **ask first**, never type keys |

## Flow (code mode)
1. **Spec** - copy `templates/spec.json` to the run folder `outputs/<YYYY-MM-DD>_<slug>/`. Set `bpm`,
   `key_root` (MIDI, 48 = C3), `progression` (roman numerals, major scale), `groove_from` (first cut),
   `break` [start, end], `logo`, `melody` window, `sfx` cues (`bell` uses scale `degree`/`octave`, `tock`
   uses `freq`, `whoosh` uses `len`). Worked example: `templates/example-promo-50s.json`.
   Pick a tempo so cuts land on bar lines (bar = 240 / bpm s).
2. **Render** - `python scripts/audio_compose.py spec.json --out mix.wav --video in.mp4 --mux out.mp4 --lufs -22 --json`.
   The spec is validated first (`status: error` + `errors` on bad times or names). Picture is stream-copied;
   audio AAC 160k; output reports `lufs` and `peak_dbfs`.
3. **Check** - judge rubric below. Say plainly that you cannot listen; describe the arrangement by
   timestamps so the owner can judge.
4. **Iterate** - change **one axis** per round from feedback (tempo, key, palette, level, SFX density);
   `references/sound-design.md` maps feedback words to changes. Log each round in the run folder.
5. **Deliver** - MP4 + wav + spec together, assumptions listed; never replace a live asset without the owner's yes.

## Sound rules
- Warm, not chiptune: no raw bright saws/squares/plucks in the foreground; lowpass pads ~850 Hz, master ~9.5 kHz.
- SFX in key, sparse, 18-24 dB under the music peak: bells for arrivals, wooden tocks for UI rows/numbers,
  air for transitions. No cartoon pops, no trailer whooshes.
- Structure: sparse intro -> groove on the first cut -> optional melody -> breakdown -> final chord on the logo.
- Web promo without voice-over: -20..-23 LUFS integrated; with voice-over duck music 6-9 dB
  (or hand the mix to `video-edit` for speech-aware ducking).

## Judge rubric (pass >= 80 / 100)
| Dimension | Pts | Pass looks like |
|---|---|---|
| TECH | 25 | LUFS within +-0.5 of target, peak <= -1 dBFS, duration = video, no clipping, `status: ok` |
| SYNC | 20 | Groove starts on the first cut, final chord on the logo frame, SFX on their events (+-1 frame) |
| TONE | 20 | Matches the 3 mood words; warm palette; no chiptune timbres |
| MIX | 20 | SFX 18-24 dB under music; music leaves room for text/VO; not busy |
| BRIEF | 15 | Intake answers honoured; assumptions stated; one-axis change per round |

Below 80: fix the lowest dimension only, re-render, re-score (max 3 rounds).

## File map
| File | Job |
|---|---|
| `scripts/audio_compose.py` | spec -> warm music + SFX wav, loudness, optional mux; `--selftest --json` |
| `references/audio-toolbox.md` | Researched skills, tools and libraries for code audio |
| `references/sound-design.md` | Case study + feedback-to-change map |
| `templates/spec.json` | Blank 30 s spec |
| `templates/example-promo-50s.json` | Worked 50 s promo spec |

Selftest: `python scripts/audio_compose.py --selftest --json` -> `{"status": "ok"}` (offline; renders only
when deps are installed). Render requirements: numpy, scipy, pedalboard, imageio-ffmpeg.

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/audio-brief.toon`, `templates/cue-sheet.toon`, `templates/example-promo-50s.json`, `templates/mix-report.toon`, `templates/spec.json`
- References: `references/audio-toolbox.md`, `references/example-audio-brief.toon`, `references/example-cue-sheet.toon`, `references/example-mix-report.toon`, `references/sound-design.md`

### Offline checks

Use `--input FILE --json` with the JSON shape shown below or `--selftest` for a built-in example.

- `scripts/beat_grid.py` — Calculate beat timestamps for a clip. `{"bpm":120,"duration":2}`
- `scripts/cue_check.py` — Find effects outside the clip. `{"duration":5,"sfx":[{"t":4,"len":2}]}`
- `scripts/mix_headroom.py` — Estimate worst case summed peak for simultaneous dBFS inputs. `{"peaks_db":[0,0]}`
- `scripts/pcm_budget.py` — Calculate uncompressed PCM payload bytes. `{"duration":1,"channels":2,"bits":16,"sample_rate":48000}`
