---
name: videogen
description: Produces short videos (10-30 s, any requested length) for Instagram, TikTok and YouTube in two modes. `-code` writes scenes as HTML/CSS/SVG, renders them with Playwright, encodes MP4 with ffmpeg, synthesizes audio in code and iterates through a director-judge loop (pass threshold 80/100). `-generative` plans generative-AI video (Veo 3.1, Kling 3.0) - asks 5 questions, then writes script, staging, reference-image prompts, per-scene video prompts and revision prompts, validated by `scripts/prompt_pack.py`. Use for "videogen", "motion-loop" (old name), "make a video", "prepare a reel / tiktok / short", "reels", "animated video", "motion graphics", "Veo prompt", "Kling prompt", "AI video". Canonical version; a project-level LOCAL.md overrides it.
version: 3
---

# /videogen - Code and Generative Video

Two production modes behind one entry point. Formerly `motion-loop`; old triggers still route here
and default to the code mode logic below.

| Call | Mode | Output |
|---|---|---|
| `/videogen -code` | **Code mode**: scene = HTML, time = `window.__seek(t)`, render = Playwright frames -> bundled ffmpeg, audio = numpy | MP4 + judge score |
| `/videogen -generative` | **Generative mode**: prompt package for Veo 3.1 / Kling 3.0 (no API calls, no keys) | `00`-`05` Markdown files |
| `/videogen` (no flag) | **Auto mode**: pick a mode from the brief (below) | either |

## Mode selection (auto mode)

Infer the mode from the brief and state it in **one line with the reason**; the user may object and switch.

- **generative** when the brief needs: real-looking people, places or live-action footage,
  cinematic realism, a recurring character, acting/dialogue on camera.
- **code** when the brief needs: text animation, infographics, logos, data/numbers, a brand
  template, exact on-screen text (generative models garble text), pixel-exact layout.
- Mixed briefs: generative for the footage, code for the text/CTA overlay, joined in the
  `video-edit` skill. Say so in the same line.

Example: `Mode: generative - the brief asks for a realistic recurring student character; end card text will be added in code mode.`

## Step 0 - Local override (first thing, every run)

1. If `LOCAL.md` exists next to this `SKILL.md` (or at `.agents/skills/videogen/LOCAL.md`
   in the working repo), read it. Its rules override this file; where it is silent, this file applies.
   Typical content: brand tokens, default style, output folder, platform list, default model.
2. Never edit this canonical file for repo-specific facts; put them in `LOCAL.md`
   (the brand-token table in `references/formats-and-styles.md` is meant to be filled per project;
   write `TODO (verify)` for unknown fields).

## Harness compatibility

| Harness | Skill location | Notes |
|---|---|---|
| Claude Code | `.agents/skills/videogen/` (repo) or `~/.claude/skills/videogen/` | Sub-agents via the Agent tool; questions via AskUserQuestion |
| Codex | `~/.codex/skills/videogen/` or repo `.agents/skills/` | Ask the 5 questions as one numbered chat message |
| Antigravity / Gemini | repo `.agents/skills/` or `~/.gemini/antigravity/skills/videogen/` | Use the built-in agent mechanism |

Sub-agent model mapping (visual inspection of `contact.png` is cheap; use the small tier):

| Tier | Claude | Codex | Gemini |
|---|---|---|---|
| small | haiku | sol | flash_lite |
| medium | sonnet | terra | flash |
| large | opus | luna | pro |

## Global install

If this skill is not installed globally for the current harness, copy the repo folder
`.agents/skills/videogen/` (without `outputs/`) into `~/.claude/skills/`, `~/.codex/skills/`
or `~/.gemini/antigravity/skills/`, or run `python .agents/tools/skill_sync.py --install-global`.

---

## Code mode (`-code`)

Unchanged motion-loop flow. It does not generate realistic people or live-action footage; it works
with typography, graphics, SVG, images and ready-made video clips.

**Requirements:** Python 3 + `playwright` (Chromium installed) + `imageio-ffmpeg` + `numpy` + `pillow`.
Check: `python scripts/motion_render.py --list-formats --json`.

| Reference | Read when |
|---|---|
| [references/flow.md](references/flow.md) | Starting a run: roles, project folder, scene contract, judge rounds, duration changes |
| [references/formats-and-styles.md](references/formats-and-styles.md) | Choosing format/safe area, duration template, style preset, or applying a brand |
| [references/motion-rules.md](references/motion-rules.md) | Writing scene animation: duration tokens, easing, choreography, determinism |
| [references/audio.md](references/audio.md) | Building `cues.json`, SFX rules, external or TTS audio |
| [references/judge-rubric.md](references/judge-rubric.md) | Scoring a render (step 9) |

1. **Brief** - platform/format, duration (s), goal, audience, style, brand, audio,
   images/clips to use. Ask for what is missing in one round; duration and format are mandatory.
2. **Storyboard** - split the duration into scenes (formats-and-styles section 1). First 1 s is the hook, last 2-3 s is the CTA.
3. **Style** - pick one of 5 presets (formats-and-styles section 2); **01 brand is the default**.
4. **Assets** - fetch images/clips with `scripts/motion_assets.py` (videos -> webm).
   **Ask the user before downloading from the internet.** Write SVG by hand.
5. **Audio** - `cues.json` -> `scripts/motion_audio.py`. TTS (`scripts/motion_tts.py`) is
   **experimental; only when the user explicitly asks.**
6. **Write** - project folder: `spec.json`, `scenes.html`, optional `extra.js`, `cues.json`,
   `assets/`. Contract: top of `templates/scene.html`; samples in `templates/examples/`; blank `templates/spec.json`, `templates/cues.json`, `templates/judge-report.json`.
7. **Preview** - `motion_render.py <project> --preview-frames 6 --scale 0.5`.
8. **Render** - `motion_render.py <project>`, then `motion_check.py <project>`.
9. **Judge** - score `contact.png` + check output with judge-rubric. **Below 80**: fix the weakest
   dimension and repeat 7-9 (max 3 rounds). Visual review may go to a small-tier sub-agent.
10. **Deliver** - MP4 path, duration, format, score table, remaining risks.

---

## Generative mode (`-generative`)

Produces a prompt package the user pastes into Veo / Kling (and an image model). This skill never
calls a video API, never needs a key, never uploads anything.

| Reference | Read when |
|---|---|
| [references/generative-flow.md](references/generative-flow.md) | Every run: question wording, file templates, scene splitting rules |
| [references/model-limits.md](references/model-limits.md) / `model-limits.json` | Splitting scenes, choosing refs, checking prompt length (dated, sourced) |
| [references/prompt-patterns.md](references/prompt-patterns.md) | Writing `04_video-promptlari.md` (Veo and Kling templates) |
| [references/prompt-snippets.md](references/prompt-snippets.md) | Realism vocabulary: camera, light, texture, physics, sound |
| [references/research-skills.md](references/research-skills.md) | Background: ideas adopted from other video-gen skills |

### The 5 questions (ask before writing any prompt)

Ask exactly these 5, each with a **recommended default** the user can accept in one click.
Claude Code: AskUserQuestion with questions 1-4 in the first call and question 5 in the second
(the tool takes at most 4 per call). Other harnesses: one numbered message.

1. **Goal / platform / length / aspect** - default: Instagram Reels, 15-20 s, 9:16, awareness.
2. **Target model** - Veo 3.1 / Kling 3.0 / both. Default: both (Veo for hero shots with audio, Kling for longer multi-shot takes).
3. **Character** - new or existing, reference image available, one-off or series (consistency). Default: new character, build a character sheet first, treat as series.
4. **Audio** - Turkish dialogue or voice-over, music, ambience. Default: Turkish voice-over recorded/TTS in post, model generates ambience only. **Warn:** neither model lists Turkish among native speech languages (see model-limits), so on-camera Turkish lip sync is high risk.
5. **Style / realism / avoid** - default: natural documentary realism, handheld, daylight, brand colours only in wardrobe/props; avoid on-screen text, logos, distorted hands, uncanny smiles.

Record the answers in `00_cevaplar.md` (defaults marked as accepted).

### Chain (each step is its own file)

Folder: `outputs/<YYYY-MM-DD>_<slug>/`

| File | Content |
|---|---|
| `00_cevaplar.md` | The 5 answers |
| `01_senaryo.md` | Hook (0-2 s), beats with timestamps, Turkish dialogue/VO, CTA |
| `02_sahneleme.md` | Scene list: id, duration, shot size, camera move, lens, light, transition; every scene <= target model max duration |
| `03_referans-gorsel-promptlari.md` | Character sheet (front / side / back), location, props; prompts for Nano Banana / Midjourney / Firefly |
| `04_video-promptlari.md` | Per scene, one `videoprompt` block per model (format below) |
| `05_revize-promptlari.md` | Targeted fix prompts: face drift, hands/fingers, lip sync, light jumps, text garbling, over-motion |

Then run `python scripts/prompt_pack.py outputs/<run> --json` and fix every violation until `status` is `ok`.

### Prompt block format (`04_video-promptlari.md`)

Every video prompt is a fenced block with the info string `videoprompt`:

````
```videoprompt
scene: s01
model: veo-3.1          # key from references/model-limits.json
duration: 8             # seconds
aspect: 9:16
refs: 2                 # reference images attached (Veo assets / Kling element images)
prompt:
Medium close-up, handheld at eye level ... (English, one paragraph)
negative:
subtitles, on-screen text, extra fingers
```
````

Required: `scene`, `model`, `duration`, `prompt`. Optional: `aspect`, `refs` (default 0),
`negative`, `first_frame` / `last_frame` (yes/no), `shots` (one line per shot; Kling 4.0 multi-shot,
max 512 chars each), `dialogue` + `dialogue_lang` (e.g. `tr`: no model speaks Turkish officially, so
`prompt_pack` warns - deliver Turkish as TTS voice-over via `video_edit.py stitch --voiceover`). `prompt:` and `negative:` may continue on
following lines until the next key. Alternative input: `prompts.json` = `{"scenes": [{same keys}]}`.

`prompt_pack.py` checks: required fields, known model, duration within the model range (and the
allowed set, e.g. Veo 4/6/8 s; 8 s when Veo uses reference images), refs <= limit, aspect allowed,
prompt and negative character limits (token limits estimated as 4 chars/token, warning only),
negative support (warning), shot length, and warns on Turkish dialogue. Output has `warnings`.

## Rules (both modes)

- Motion must be functional (code mode: [references/motion-rules.md](references/motion-rules.md));
  in generative mode each shot must change emotion, advance action or raise pressure.
- Text stays inside the safe area; reading speed 3 words/s. Generative mode never asks the model
  for readable text - add text in code mode or in editing.
- Copyright and likeness: only the user's files, licensed content, or generated material.
  No imitation of real people, celebrities or brands; no real minors' likeness.
- Outputs go to `.agents/skills/videogen/outputs/<YYYY-MM-DD>_<slug>/`; frames, wav and mp4
  stay out of git (`outputs/.gitignore`). Do not touch other runs' outputs.
- Scope: videogen creates video from scratch. For real footage (cuts, subtitles, audio fixes) use
  the `video-edit` skill and `.agents/tools/video_edit.py`.

## Tools (all support `--json` and emit a mandatory `status`)

| Tool | Job |
| --- | --- |
| `scripts/motion_render.py` | HTML -> frames -> MP4, audio mix, preview frames, format list |
| `scripts/motion_audio.py` | numpy music bed + SFX + external wav mix, ducking |
| `scripts/motion_assets.py` | fetch local/URL image-video-audio; video -> VP9 webm, trimming |
| `scripts/motion_check.py` | resolution/duration/fps/audio validation + contact sheet |
| `scripts/motion_tts.py` | Windows TTS (experimental, only on request) |
| `scripts/prompt_pack.py` | validate a generative prompt package against `references/model-limits.json` |

Tests: `python scripts/motion_check.py --selftest --json` and `python scripts/prompt_pack.py --selftest --json`
(both offline, print `{"status": "ok"}`, exit 0).
