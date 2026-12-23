---
name: video-gen
description: Produces and edits short social videos (Instagram, TikTok, YouTube) in three modes. `-code` renders HTML+GSAP reels (or HTML scenes), writes the score in code and runs a director-judge loop (pass 80/100). `-generative` writes prompt packages for Veo 3.1, Kling 3.0/4.0 and Seedance, validated by `scripts/prompt_pack.py`. `-edit` turns real recorded footage into delivery-ready clips - transcript, approved EDL cuts, vertical reframe, burned-in karaoke captions, music ducking, -14 LUFS loudness, QA gate. All modes start with a 5-question intake. Use for "video-gen", "videogen", "motion-loop", "video-edit" (old names), "make a video", "reel / tiktok / short", "reels from raw clips", "edit my footage", "cut the video", "add subtitles", "burn captions", "convert to vertical", "normalize loudness", "motion graphics", "Veo prompt", "Kling prompt", "AI video". Not for music beds (audio-gen). A project-level LOCAL.md overrides it.
version: 10
---

# video-gen

One entry point for short video, three modes. Old names `videogen`, `motion-loop` and `video-edit` route here.
Sibling: `audio-gen` owns composed music and sound effects.

| Call | Use when | Output |
|---|---|---|
| `/video-gen -code` | Text animation, infographics, logos, numbers, exact on-screen text, brand templates | MP4 + judge score |
| `/video-gen -generative` | Real-looking people or places, live-action feel, recurring character | Prompt package `00`-`05` (no API calls, no keys) |
| `/video-gen -edit` | Real recorded footage: events, interviews, talks, screen recordings | Cut, captioned, loudness-normalized MP4 + report |
| `/video-gen` | Mode unclear | Pick from the intake answers; state it in one line with the reason |

Mixed jobs are normal: generative or recorded footage plus a code-made end card, joined in edit mode.

## Local override

Read `LOCAL.md` next to this file first; it wins on conflict. Typical content: brand tokens, caption
font and colours, default style and model, platforms, output and delivery folders, naming suffixes,
approved music sources. Project facts belong there, not here.

## Intake: 5 questions

Ask the user these five in one round, each with a recommended default (a structured question tool if
the environment has one, otherwise one numbered message). With no user channel (batch or sub-agent
run), take every default and list them under `assumptions` in the report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Platform, format, length** - where it runs, aspect, seconds per clip? | Instagram Reels, 9:16 1080x1920, 15 s (edit: 30-60 s per clip) |
| 2 | **Purpose, audience, one message** - what should the viewer do or remember? | One promise in the hook, one CTA at the end; edit: keep complete answers carrying one idea each |
| 3 | **Source material** - files, logo, data, copy, speakers' names, reference look, recurring character? | Only the files given; names from an official list; a new character gets a sheet first (generative) |
| 4 | **Style and brand** - preset or realism level, colours, fonts, caption look, things to avoid? | Code: `brand` preset with LOCAL.md tokens. Generative: natural documentary realism, daylight, no on-screen text. Edit: karaoke captions in a dark rounded box |
| 5 | **Audio and delivery** - music/SFX/voice-over, caption language, loudness, deadline, naming? | Code-made bed + sparse SFX, readable muted; edit: no music unless supplied, -14 LUFS / -1 dBTP, `<name>_vertical.mp4` |

Record the answers in the run folder `outputs/<YYYY-MM-DD>_<slug>/` as the `brief` block of
`report.toon` (generative mode also keeps `00_answers.md`, the first file of its prompt chain).

## Workflow by mode

**Code** - two paths, same judge.

*Reel path (default for 10-25 s social video).* Verify facts at the source -> one visual idea that proves the
claim -> 4-5 scene storyboard with cuts on beats -> one HTML+GSAP file -> check -> score -> render -> review the
2 fps contact sheet, fix the two weakest moments, render again. Read `references/code-mode.toon` §11 first: idea
patterns, hook lines, look, motion, score styles and traps. When something lands, bursts or wipes, use the `impact`, `burst`
and `wipe` helpers with the budget in §12. For a series, every video gets its own idea,
palette, typeface, score and CTA.

```
python scripts/motion_render.py reel new <dir> --name <reel> --font sora --install   # npm download: ask first; or --from <earlier shared>: reuses its gsap, fonts and logo
python scripts/motion_render.py reel check <dir>/<reel>.html --json                  # 0 errors before any render
python scripts/motion_audio.py reel <dir>/<reel>.html --out-dir <dir> --json
python scripts/motion_render.py reel render <dir>/<reel>.html --audio <dir>/<reel>.wav --out <reel>.mp4 --json
```

*Scene path (landscape, long, WebGL, token styles, no Node).* Storyboard (hook in the first 1 s, CTA in the last
2-3 s; show the table and ask for approval over 30 s or for brand work) -> pick one of 7 style presets (`story` =
step-by-step sticker story, code-mode §9) -> import assets -> write `spec.toon` and `cues.toon` from
`templates/spec.toon` and `templates/cues.toon`, plus `scenes.html` (blocks inserted into `templates/scene.toon`)
-> preview frames -> render -> check -> judge. `references/code-mode.toon` §1-8 holds the scene contract, motion
rules, audio plan, formats and safe areas; `references/example-reel.toon` is a worked 15 s project. Legacy
`spec.json` / `cues.json` files are still read. Remotion (code-mode §10) only for one-world camera films, license
check first.

```
python scripts/motion_render.py --list-formats --json            # toolchain check
python scripts/motion_check.py import <path-or-url> --project <dir> --json
python scripts/motion_audio.py cues.toon --out audio.wav --json
python scripts/motion_render.py <dir> --preview-frames 6 --scale 0.5 --json
python scripts/motion_render.py <dir> --json
python scripts/motion_check.py <dir> --json                     # writes contact.png
```

**Generative** - script -> staging -> reference-image prompts -> per-scene video prompts -> revision
prompts, then `python scripts/prompt_pack.py outputs/<run> --json` until `status` is `ok`. Read
`references/generative.toon` for the file chain, the `videoprompt` block format, model templates,
realism vocabulary and sources; per-model limits are data in `references/model-limits.toon` (read by
`prompt_pack.py`; re-check dates before a large production).

**Edit** - probe and scene-detect -> word-timed transcript -> EDL, shown for approval before any render
-> cut -> reframe/join -> captions -> burn-in -> duck music -> loudnorm last -> QA (`qa`, caption
`coverage`, contact sheet) -> judge. Every step is a subcommand of `scripts/edit_footage.py`; read
`references/edit-mode.toon` for the commands, EDL format, cutting rules, the edit rubric and ffmpeg traps.
Caption styling starts from `templates/karaoke-spec.toon` (`edit_footage.py karaoke <spec.toon>`).

## Judge (pass >= 80 / 100)

Score only after the mode's tool reports ok (`motion_render.py reel render`, `motion_check.py`, `prompt_pack.py`, or edit `qa` +
`coverage`). Fill `templates/report.toon`. Below 80, fix the single weakest dimension and repeat, at
most 3 rounds; visual review may go to a sub-agent if the environment offers one (cheapest capable model).

| Dimension | Pts | Code mode | Generative mode |
|---|---|---|---|
| HOOK | 20 | Frame 0 works as a cover: headline readable, something moving; clear promise in 1 s | Shot 1 poses a visual question in 0-2 s |
| READ | 20 | Safe area, body >= 40 px vertical, contrast >= 4.5:1, >= words/3 s on screen | No text asked of the model; VO <= 3 words/s |
| MOTION | 20 | Functional motion, reading order, exponential easing, beat every 0.8-2.2 s, no `motion_warnings` stillness (cinetic rules, code-mode §4) | Every move has a start, end and cause; lengths fit model limits |
| DESIGN | 20 | Style tokens, alignment, <= 50 % empty, one hero per scene; reel: the object proves the claim with the headline hidden | Theme and identity locks consistent; banned words absent |
| STORY+SOUND | 20 | Message -> proof -> CTA; audio on cuts, not excessive | Hook-build-payoff-CTA arc; sound tied to action |

Edit mode uses its own rubric (CUT, CAPTIONS, AUDIO, FRAME, BRIEF) in `references/edit-mode.toon`.
Common failures: small text in vertical, late hook, two messages in the CTA, too many SFX, vague prompt
adjectives, character drift, clipped words at cuts, captions missing spoken words.

## Output contract

- Everything for a run lives in this skill's `outputs/<YYYY-MM-DD>_<slug>/` unless `LOCAL.md` names a place; frames, WAV and MP4 stay out of git.
- Run records are TOON (`report.toon`, project `spec.toon` / `cues.toon`); the generative prompt chain
  stays Markdown because `prompt_pack.py` parses its `videoprompt` blocks; media is MP4/WAV/PNG by necessity.
- Reusable run data (caption dictionaries, glossaries, last brief) also lives under `outputs/`; there is
  no `state/` folder.
- The final message gives file paths, duration, format, mode, the score table (`Total: 84 -> PASS`),
  assumptions, what was not watched or listened to end to end, and remaining risks.

## Boundaries

- Raw footage is never modified; edit-mode renders start only after the user approves the EDL.
- Ask before downloading from the internet, before the first transcription-model download, and before
  any external upload (social platforms, drives, CMS).
- Rights and likeness: only the user's files, licensed or generated material; no imitation of real
  people, celebrities or brands, no real minors' likeness. Names and brand colours come from an official
  source or LOCAL.md, never guessed.
- Do not ask a generative model for readable text; keep text inside the safe area.
- Leave other runs' folders untouched.

## Files

| File | Job |
|---|---|
| `references/code-mode.toon` | Project folder, scene contract, motion and encoding rules, audio plan, formats, safe areas, styles, brand tokens, story-sticker recipe (§9), Remotion (§10), reel pipeline (§11, default), effects, impact and transitions (§12) |
| `references/generative.toon` | File chain, prompt block format, Veo/Kling/Seedance templates, realism vocabulary, sources |
| `references/model-limits.toon` | Per-model duration, reference and prompt limits read by `prompt_pack.py` |
| `references/edit-mode.toon` | Edit pipeline commands, EDL format, cutting rules, edit rubric, ffmpeg traps |
| `references/example-reel.toon` | Worked 15 s reel: spec, cues, annotated choices and the scenes HTML |
| `templates/spec.toon` | Blank code-mode project spec; copy to `<project>/spec.toon` |
| `templates/cues.toon` | Blank audio plan for `motion_audio.py`; copy to `<project>/cues.toon` |
| `templates/scene.toon` | Scene runtime HTML shell + 7 style token sets, and the reel starter (`reel_*` keys); used by `motion_render.py` (not copied) |
| `templates/karaoke-spec.toon` | Karaoke caption spec (font, box, events with word onsets) for edit mode |
| `templates/report.toon` | Run report for every mode: brief, assumptions, checks, scores, deliverables, risks |
| `scripts/motion_render.py` | `reel new / check / render` (default reels); HTML/WebGL scenes -> BT.709 MP4, preview frames, GIF/poster, format list |
| `scripts/motion_check.py` | Render check, cues pacing gate (`--check-cues`), contact sheet, flash limit, skill contract selftest; `loop <mp4>` judges the seam; `import` brings images, video, audio into `assets/` |
| `scripts/motion_audio.py` | `reel`: original score in 5 styles + 11 effects from the composition's `cues` block; `cues.toon`: music bed + 16 SFX + ducking and mastering |
| `scripts/prompt_pack.py` | Validate a generative prompt package |
| `scripts/edit_footage.py` | Real footage: probe, scenes, cut, concat, silence, loudnorm, duck, burn, qa, lint, karaoke, coverage, srt, transcribe, frames, timeline |

TOON files are read with the codec in the sibling `welcome` skill (welcome/scripts/_toon.py); keep both skills installed
together. Tests: `python -m pytest skills/video-gen/tests -q` (offline, `static`).

Selftests (offline, stdlib): each script with `--selftest --json` prints `{"status": "ok"}`;
`motion_check.py --selftest --smoke --json` adds a real 1 s render.
