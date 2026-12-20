---
name: video-gen
description: Produces and edits short social videos (Instagram, TikTok, YouTube) in three modes. `-code` renders HTML/CSS/SVG scenes with Playwright and ffmpeg, synthesizes audio in code and runs a director-judge loop (pass 80/100). `-generative` writes prompt packages for Veo 3.1, Kling 3.0/4.0 and Seedance, validated by `scripts/prompt_pack.py`. `-edit` turns real recorded footage into delivery-ready clips - transcript, approved EDL cuts, vertical reframe, burned-in karaoke captions, music ducking, -14 LUFS loudness, QA gate. All modes start with a 5-question intake. Use for "video-gen", "videogen", "motion-loop", "video-edit" (old names), "make a video", "reel / tiktok / short", "reels from raw clips", "edit my footage", "cut the video", "add subtitles", "burn captions", "convert to vertical", "normalize loudness", "motion graphics", "Veo prompt", "Kling prompt", "AI video". Not for music beds (audio-gen). A project-level LOCAL.md overrides it.
version: 7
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

Ask these five in one round, each with a recommended default. Claude Code: AskUserQuestion (4 + 1).
Other harnesses: one numbered message. With no user channel (batch or sub-agent run), take every
default and list them under `assumptions` in the report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Platform, format, length** - where it runs, aspect, seconds per clip? | Instagram Reels, 9:16 1080x1920, 15 s (edit: 30-60 s per clip) |
| 2 | **Purpose, audience, one message** - what should the viewer do or remember? | One promise in the hook, one CTA at the end; edit: keep complete answers carrying one idea each |
| 3 | **Source material** - files, logo, data, copy, speakers' names, reference look, recurring character? | Only the files given; names from an official list; a new character gets a sheet first (generative) |
| 4 | **Style and brand** - preset or realism level, colours, fonts, caption look, things to avoid? | Code: `brand` preset with LOCAL.md tokens. Generative: natural documentary realism, daylight, no on-screen text. Edit: karaoke captions in a dark rounded box |
| 5 | **Audio and delivery** - music/SFX/voice-over, caption language, loudness, deadline, naming? | Code-made bed + sparse SFX, readable muted; edit: no music unless supplied, -14 LUFS / -1 dBTP, `<name>_vertical.mp4` |

Record the answers in the run folder `outputs/<YYYY-MM-DD>_<slug>/` (`brief.md`, or `00_answers.md` in
generative mode).

## Workflow by mode

**Code** - storyboard (hook in the first 1 s, CTA in the last 2-3 s; show the table and ask for
approval over 30 s or for brand work) -> pick one of 5 style presets -> import assets -> write
`spec.json`, `scenes.html`, `cues.json` from the templates -> preview frames -> render -> check -> judge.
Read `references/code-mode.md` for the scene contract, motion rules, audio plan, formats, safe areas and
styles; `references/example-reel-15s.html` is a worked reel.

```
python scripts/motion_render.py --list-formats --json            # toolchain check
python scripts/motion_check.py import <path-or-url> --project <dir> --json
python scripts/motion_audio.py cues.json --out audio.wav --json
python scripts/motion_render.py <dir> --preview-frames 6 --scale 0.5 --json
python scripts/motion_render.py <dir> --json
python scripts/motion_check.py <dir> --json                     # writes contact.png
```

**Generative** - script -> staging -> reference-image prompts -> per-scene video prompts -> revision
prompts, then `python scripts/prompt_pack.py outputs/<run> --json` until `status` is `ok`. Read
`references/generative.md` for the file chain, the `videoprompt` block format, model templates, realism
vocabulary and dated model limits (machine copy `references/model-limits.json`; re-check before a large
production).

**Edit** - probe and scene-detect -> word-timed transcript -> EDL, shown for approval before any render
-> cut -> reframe/join -> captions -> burn-in -> duck music -> loudnorm last -> QA (`qa`, caption
`coverage`, contact sheet) -> judge. Every step is a subcommand of `scripts/edit_footage.py`; read
`references/edit-mode.md` for the commands, EDL format, cutting rules, the edit rubric and ffmpeg traps.

## Judge (pass >= 80 / 100)

Score only after the mode's tool reports ok (`motion_check.py`, `prompt_pack.py`, or edit `qa` +
`coverage`). Fill `templates/report.toon`. Below 80, fix the single weakest dimension and repeat, at
most 3 rounds; visual review may go to a small-tier sub-agent.

| Dimension | Pts | Code mode | Generative mode |
|---|---|---|---|
| HOOK | 20 | Motion + clear promise in 1 s; first frame filled within 0.3 s | Shot 1 poses a visual question in 0-2 s |
| READ | 20 | Safe area, body >= 40 px vertical, contrast >= 4.5:1, >= words/3 s on screen | No text asked of the model; VO <= 3 words/s |
| MOTION | 20 | Functional motion, reading order, consistent easing | Every move has a start, end and cause; lengths fit model limits |
| DESIGN | 20 | Style tokens, alignment, <= 50 % empty, one hero per scene | Theme and identity locks consistent; banned words absent |
| STORY+SOUND | 20 | Message -> proof -> CTA; audio on cuts, not excessive | Hook-build-payoff-CTA arc; sound tied to action |

Edit mode uses its own rubric (CUT, CAPTIONS, AUDIO, FRAME, BRIEF) in `references/edit-mode.md`.
Common failures: small text in vertical, late hook, two messages in the CTA, too many SFX, vague prompt
adjectives, character drift, clipped words at cuts, captions missing spoken words.

## Output contract

- Everything for a run lives in `outputs/<YYYY-MM-DD>_<slug>/`; frames, WAV and MP4 stay out of git.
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

## Harness notes

| Harness | Skill location | Questions | Sub-agent tiers (small / medium / large) |
|---|---|---|---|
| Claude Code | `.agents/skills/video-gen/` or `~/.claude/skills/video-gen/` | AskUserQuestion | haiku / sonnet / opus |
| Codex | repo `.agents/skills/` or `~/.codex/skills/video-gen/` | one numbered message | small / medium / large tier |
| Gemini / Antigravity | repo `.agents/skills/` or `~/.gemini/antigravity/skills/video-gen/` | one numbered message | flash-lite / flash / pro |

## Files

| File | Job |
|---|---|
| `references/code-mode.md` | Project folder, scene contract, motion and encoding rules, audio plan, formats, safe areas, styles, brand tokens |
| `references/generative.md` | File chain, prompt block format, Veo/Kling templates, realism vocabulary, model limits with sources |
| `references/model-limits.json` | Machine copy of model limits read by `prompt_pack.py` |
| `references/edit-mode.md` | Edit pipeline commands, EDL format, cutting rules, edit rubric, ffmpeg traps |
| `references/example-reel-15s.html` | Worked 15 s code-mode reel (spec and cues in its header comment) |
| `scripts/motion_render.py` | HTML/WebGL -> frames -> BT.709 MP4, preview frames, GIF/poster, format list |
| `scripts/motion_check.py` | Render check + contact sheet, skill contract selftest; `import` brings images, video, audio into `assets/` |
| `scripts/motion_audio.py` | 48 kHz stereo music bed + 16 SFX + ducking and bus mastering from `cues.json` |
| `scripts/prompt_pack.py` | Validate a generative prompt package |
| `scripts/edit_footage.py` | Real footage: probe, scenes, cut, concat, silence, loudnorm, duck, burn, qa, lint, karaoke, coverage, srt, transcribe, frames, timeline |
| `templates/scene.html` | Scene runtime + 5 style token sets |
| `templates/spec.json`, `templates/cues.json` | Blank code-mode project spec and audio plan |
| `templates/karaoke-spec.json` | Karaoke caption spec (font, box, events with word onsets) |
| `templates/report.toon` | Run report for every mode: brief, assumptions, checks, scores, deliverables, risks |

Selftests (offline, stdlib): each script with `--selftest --json` prints `{"status": "ok"}`;
`motion_check.py --selftest --smoke --json` adds a real 1 s render.
