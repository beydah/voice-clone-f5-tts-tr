---
name: video-gen
description: Produces short videos (10-30 s, any requested length) for Instagram, TikTok and YouTube in two modes. `-code` writes scenes as HTML/CSS/SVG, renders them with Playwright, encodes MP4 with ffmpeg, synthesizes audio in code and iterates through a director-judge loop (pass threshold 80/100). `-generative` plans generative-AI video (Veo 3.1, Kling 3.0/4.0, Seedance) - script, staging, reference-image prompts, per-scene video prompts and revision prompts, validated by `scripts/prompt_pack.py`. Both modes start with a 5-question intake. Use for "video-gen", "videogen" and "motion-loop" (old names), "make a video", "prepare a reel / tiktok / short", "reels", "animated video", "motion graphics", "Veo prompt", "Kling prompt", "AI video". Canonical version; a project-level LOCAL.md overrides it.
version: 6
---

# /video-gen - Code and Generative Video

One entry point, two production modes. Old names `videogen` and `motion-loop` route here.
Siblings: `audio-gen` (music and SFX), `video-edit` (real footage: cuts, captions, loudness).

| Call | Mode | Output |
|---|---|---|
| `/video-gen -code` | Scene = HTML, time = `window.__seek(t)`, render = Playwright frames -> ffmpeg, audio = numpy | MP4 + judge score |
| `/video-gen -generative` | Prompt package for Veo / Kling / Seedance (no API calls, no keys) | `00`-`05` Markdown files |
| `/video-gen` | Auto: pick the mode from the intake answers | either |

## Step 0 - Local override
Read `LOCAL.md` next to this file (or `.agents/skills/video-gen/LOCAL.md` in the repo) first; it wins on
conflict. Typical content: brand tokens, default style, output folder, platforms, default model.
Never put project facts into this canonical file.

## Step 1 - Intake: 5 questions (both modes)
Ask exactly these 5, each with a **recommended default** the user can accept in one click. Claude Code:
AskUserQuestion with questions 1-4, then question 5 (max 4 per call). Other harnesses: one numbered message.
**No user channel** (batch / sub-agent run): take every default and list them under `Assumptions` in the report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Platform, format, length** - where will it run, aspect, seconds? | Instagram Reels, 9:16, 15 s |
| 2 | **Purpose, audience, one message** - what should the viewer do or remember? | Awareness; one promise in the hook, one CTA at the end |
| 3 | **Source material** - logo, images, clips, data, copy, reference look, recurring character? | Text + logo only; new character with a sheet first (generative) |
| 4 | **Style and brand** - style preset or realism level, colours, fonts, things to avoid? | Code: `brand` preset with LOCAL.md tokens. Generative: natural documentary realism, daylight; avoid on-screen text, logos, distorted hands |
| 5 | **Audio and delivery** - music/SFX/voice-over, captions, target model, deadline? | Code-made bed + sparse SFX, no voice-over, readable muted; generative: both Veo + Kling, ambience only, VO added in edit |

Record the answers (and which defaults were accepted) in the run folder: `brief.md` (code) or
`00_answers.md` (generative).

## Step 2 - Mode selection
State the mode in **one line with the reason**; the user may switch.
- **generative**: real-looking people or places, live-action feel, a recurring character, acting on camera.
- **code**: text animation, infographics, logos, numbers, brand templates, exact on-screen text
  (generative models garble text), pixel-exact layout.
- **mixed**: generative footage + code-made text/CTA overlay, joined with the `video-edit` skill.

Example: `Mode: generative - the brief needs a realistic recurring character; the end card is made in code mode.`

## Code mode (`-code`)
Requires Python 3 + `playwright` (Chromium) + `imageio-ffmpeg` + `numpy` + `pillow`.
Check: `python scripts/motion_render.py --list-formats --json`. Details: `references/code-mode.md`.

1. **Storyboard** - split the duration (`references/formats-and-styles.md` section 1): hook in the first
   1 s, CTA in the last 2-3 s. Show the table (scene, seconds, message, visual, sound); ask for approval
   when over 30 s or for brand work.
2. **Style** - one of 5 presets (`formats-and-styles.md` section 2); `brand` is the default.
3. **Assets** - `python scripts/motion_assets.py <path-or-url> --project <dir>` (videos -> webm).
   **Ask before downloading from the internet.** Write SVG by hand.
4. **Audio** - `cues.json` -> `python scripts/motion_audio.py cues.json --out audio.wav --json`.
   Voice-over TTS (`--tts`) is experimental and only on explicit request. For a composed bed use `audio-gen`.
5. **Write** - `spec.json`, `scenes.html`, optional `extra.js`, `cues.json`, `assets/`. Start from
   `templates/scene.html` (contract at its top), `templates/spec.json`, `templates/cues.json`;
   worked example `templates/example-reel-15s.html`.
6. **Preview** - `python scripts/motion_render.py <project> --preview-frames 6 --scale 0.5 --json`.
7. **Render + check** - `python scripts/motion_render.py <project> --json`, then
   `python scripts/motion_check.py <project> --json` (writes `contact.png`).
8. **Judge** - score with the rubric below into `templates/judge-report.json`. Below 80: fix the single
   weakest dimension and repeat 6-8 (max 3 rounds). Visual review may go to a small-tier sub-agent.
9. **Deliver** - MP4 path, duration, format, score table, assumptions, remaining risks.

## Generative mode (`-generative`)
Writes a prompt package the user pastes into Veo / Kling / Seedance and an image model. Never calls a
video API, needs no key, uploads nothing. Details: `references/generative.md`; numbers and sources:
`references/model-limits.md` (machine copy `references/model-limits.json`, re-check before big productions).

Folder `outputs/<YYYY-MM-DD>_<slug>/`: `00_answers.md`, `01_script.md`, `02_staging.md`,
`03_reference-image-prompts.md`, `04_video-prompts.md`, `05_revision-prompts.md`.
Then run `python scripts/prompt_pack.py outputs/<run> --json` and fix every violation until `status` is `ok`.

Prompt block format in `04_video-prompts.md` (fenced, info string `videoprompt`):

````
```videoprompt
scene: s01
model: veo-3.1          # key from references/model-limits.json
duration: 8             # seconds
aspect: 9:16
refs: 2                 # reference images attached
prompt:
Medium close-up, handheld at eye level ... (English, one paragraph)
negative:
subtitles, on-screen text, extra fingers
```
````

Required: `scene`, `model`, `duration`, `prompt`. Optional: `aspect`, `refs`, `negative`,
`first_frame` / `last_frame`, `shots` (one per line, Kling 4.0 max 512 chars each), `dialogue` +
`dialogue_lang`. Alternative input: `prompts.json` = `{"scenes": [{same keys}]}`. `prompt_pack.py` checks
fields, model, duration range and allowed set, refs, aspect, prompt/negative length, shot length, and warns
when the dialogue language is not supported by the model.

## Judge rubric (pass >= 80 / 100)
Code mode: `motion_check.py` must report `status: ok` before scoring. Generative mode: score the package
(`prompt_pack.py` ok first) by reading the files as the director would.

| Dimension | Pts | Code mode looks at | Generative mode looks at |
|---|---|---|---|
| HOOK | 20 | Motion + clear promise in the first 1 s; first frame filled within 0.3 s | Shot 1 has a visual question or tension in 0-2 s |
| READ | 20 | Text in safe area, body >= 40 px vertical, contrast >= 4.5:1, >= words/3 s on screen | No text asked of the model; VO <= 3 words/s; text list for edit exists |
| MOTION | 20 | Functional motion, reading order, consistent easing, one-third rule | Every move has a start, end and cause; scene lengths fit model limits |
| DESIGN | 20 | Style tokens, alignment, <= 50 % empty, one hero per scene | Theme lock pasted everywhere; identity lock consistent; banned words absent |
| STORY+SOUND | 20 | Message -> proof -> CTA; audio on cuts, not excessive | Arc hook-build-payoff-CTA; sound tied to action; revision prompts cover top risks |

Report format: `| Dimension | Score | Evidence (frame / file) | Fix |` then `Total: 84 -> PASS`.
Common failures: small text in vertical, empty lower half, late hook, two messages in the CTA, pale text on
dark styles, too many SFX, vague prompt adjectives, character drift between scenes.

## Rules (both modes)
- Motion is functional; each generative shot changes emotion, advances action or raises pressure.
- Text stays inside the safe area; never ask a generative model for readable text.
- Rights and likeness: only the user's files, licensed or generated material. No imitation of real people,
  celebrities or brands; no real minors' likeness.
- Outputs go to `outputs/<YYYY-MM-DD>_<slug>/`; frames, wav and mp4 stay out of git. Do not touch other runs.
- Scope: video-gen creates video from scratch; real footage goes to `video-edit`.

## Harness notes
| Harness | Skill location | Questions | Sub-agent tiers (small / medium / large) |
|---|---|---|---|
| Claude Code | `.agents/skills/video-gen/` or `~/.claude/skills/video-gen/` | AskUserQuestion | haiku / sonnet / opus |
| Codex | repo `.agents/skills/` or `~/.codex/skills/video-gen/` | one numbered message | small / medium / large tier |
| Gemini / Antigravity | repo `.agents/skills/` or `~/.gemini/antigravity/skills/video-gen/` | one numbered message | flash-lite / flash / pro |

## File map
| File | Job |
|---|---|
| `references/code-mode.md` | Project folder, scene contract, motion rules, audio plan, judge rounds |
| `references/formats-and-styles.md` | Formats and safe areas, duration templates, 5 style presets, brand tokens |
| `references/generative.md` | File chain, Veo/Kling templates, realism vocabulary, unsupported speech |
| `references/model-limits.md` | Dated, sourced model limits and conflicts |
| `references/model-limits.json` | Machine copy read by `prompt_pack.py` |
| `scripts/motion_render.py` | HTML/WebGL -> PNG/JPEG frames -> BT.709 MP4, preview frames, GIF/poster export, format list |
| `scripts/motion_check.py` | Resolution/duration/fps/BT.709/audio/blank-edge check + contact sheet; skill contract selftest |
| `scripts/motion_audio.py` | 48kHz stereo SciPy + Pedalboard studio music bed (`tech`/upbeat/calm/cinematic) + 16 tactile SFX (`glass_tap`, `mech_switch`, `air_whoosh`, `warm_confirm`, `bass_swell`, `sub_drop`, `ui_click`, `shimmer`, ...) + sidechain ducking & bus mastering |
| `scripts/motion_assets.py` | Bring local/URL image, video, audio into `assets/` (video -> VP9 webm, trim) |
| `scripts/prompt_pack.py` | Validate a generative prompt package |
| `templates/scene.html` | Scene runtime + 5 style token sets |
| `templates/spec.json`, `templates/cues.json` | Blank project spec and audio plan |
| `templates/judge-report.json` | Judge score sheet |
| `templates/example-reel-15s.html` | Worked 15 s reel (spec + cues in header comment) |

Selftests (offline, stdlib only, print `{"status": "ok"}`): run each script with `--selftest --json`.
`motion_check.py --selftest --smoke --json` adds a real 1 s render.

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/cues.json`, `templates/example-reel-15s.html`, `templates/judge-report.json`, `templates/scene.html`, `templates/spec.json`
- References: `references/code-mode.md`, `references/formats-and-styles.md`, `references/generative.md`, `references/model-limits.json`, `references/model-limits.md`
