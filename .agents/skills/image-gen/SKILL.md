---
name: image-gen
description: Produces still images in two modes. `-code` renders HTML/CSS/SVG templates to PNG with Playwright (Pillow fallback for simple cards) at exact sizes - social posts 1080x1080 / 1080x1350 / 1080x1920, OG images 1200x630, banners, thumbnails, icons - using brand tokens from LOCAL.md. `-generative` writes prompt packs for generative image models (Google Nano Banana / Gemini image models, GPT image, Midjourney, Flux) with subject, style, composition, lighting, text-rendering and aspect-ratio blocks, reference-image character consistency, edit/inpainting and revision prompts, validated by `scripts/prompt_pack.py`. Use for "image-gen", "imagen", "görsel üret", "make an image", "social post image", "OG image", "thumbnail", "banner", "carousel", "image prompt", "Nano Banana prompt", "Midjourney prompt". Canonical version; a project-level LOCAL.md overrides it.
version: 1
---

# /image-gen - Code and Generative Images

Two production modes behind one entry point, mirroring `video-gen`.

| Call | Mode | Output |
|---|---|---|
| `/image-gen -code` | **Code mode**: template = HTML/CSS/SVG, render = Playwright screenshot (Pillow fallback) | PNG files at exact preset sizes + judge score |
| `/image-gen -generative` | **Generative mode**: prompt pack for Nano Banana / GPT image / Midjourney / Flux (no API calls, no keys) | `prompt-pack.json` + `prompts.md` |
| `/image-gen` (no flag) | **Auto**: pick a mode from the brief | either |

## Mode selection (auto)

State the mode in **one line with the reason**; the user may switch.

- **code** when the image is mostly text, numbers, logo, layout or a repeatable brand template
  (quote cards, announcements, OG images, carousels, thumbnails with exact titles, icons).
- **generative** when it needs photoreal people, places, products in scenes, illustration or mood.
- **Mixed**: generate the visual without text (generative), then place headline/CTA over it in a
  code template (`<img>` background + scrim). Say so in the same line.

Example: `Mode: mixed - photoreal campus scene from Nano Banana Pro, headline and logo overlaid in code at 1080x1350.`

## Step 0 - Local override (every run)

Read `LOCAL.md` next to this file (or `.agents/skills/image-gen/LOCAL.md`). Its rules win.
Typical content: brand tokens (`bg`, `ink`, `accent`, `muted`, `font_head`, `font_body`, logo
path), default presets, output folder, preferred generative model, banned subjects. Unknown
tokens: use template defaults and list them as assumptions. Never put project facts in this file.

## Step 1 - Intake: 5 questions

Ask all five in one message (AskUserQuestion in Claude Code, one numbered message elsewhere), each
with a recommended default so the user can reply "defaults". With no user channel (sub-agent,
batch), proceed with the defaults and list them as **Assumptions** in the report.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Purpose and audience** - what should a viewer feel/do in 2 seconds; where will it appear? | One message + one CTA for the brand's social followers |
| 2 | **Format and size** - which platform/preset(s), how many images (single, carousel, set)? | `portrait` 1080x1350, one image; add `og` 1200x630 for a link |
| 3 | **Content and source** - exact headline/text, data, photos or reference images to use? | User's wording verbatim; headline <= 8 words; no stock photos |
| 4 | **Style and brand** - brand tokens, photo vs illustration vs typographic, mood? | `LOCAL.md` tokens; clean typographic (code) or natural editorial photo (generative) |
| 5 | **Delivery and constraints** - output folder, file type, model, rights limits, deadline? | `outputs/<topic>-<preset>_YYMMDD.png`; generative model `nano-banana-pro`; no real people or third-party logos |

## Code mode (`-code`)

**Requirements:** Python 3 + `playwright` with Chromium; optional `pillow` for the fallback.
Check: `python scripts/render_image.py --list-presets --json`.

1. **Plan** one line per image: preset, headline, support, CTA, visual element. Read
   [references/code-rendering.md](references/code-rendering.md) for sizes, safe zones and type ramp.
2. **Template**: copy `templates/social-card.html` (feed/story) or `templates/og-image.html`
   (OG/banner/thumb) into `outputs/<job>/`, adjust layout; never edit the canonical templates in place.
3. **Vars**: write `vars.json` with every `{{placeholder}}` plus brand token overrides.
4. **Render**: `python scripts/render_image.py --template outputs/<job>/card.html --vars outputs/<job>/vars.json --preset portrait --scale 2 --out outputs/<job>/card-portrait_YYMMDD.png --json`.
   No Chromium: `--engine pillow --vars ... --preset square --out ...` (simple card only).
5. **Judge** with [references/judge-rubric.md](references/judge-rubric.md) (a small-tier sub-agent
   looks at the PNG); fix template/vars and re-render until >= 80. Max 3 rounds, then report.
6. **Series**: same template for every slide/size; only vars change.

## Generative mode (`-generative`)

No API calls and no keys: the skill writes the pack; the user (or an approved later step) runs it.
Read [references/generative-prompting.md](references/generative-prompting.md) every run and
[references/model-limits.json](references/model-limits.json) for ratios, reference counts and
negative-prompt support. Imagen is deprecated (2026); do not plan with it.

1. **Route the model** per image (table in the reference); one line with the reason.
2. **References**: list refs (character sheet, style sample, product) in `refs`; for a recurring
   character generate the sheet first and reuse it as ref 1 everywhere.
3. **Write prompts** from the blocks: subject, setting, composition, lighting, style, text
   rendering (exact quoted string, <= 6 words), aspect ratio, constraints. Avoid-terms go to
   `negative` only where supported; otherwise phrase them positively.
4. **Edits**: separate entries with `edit: true` and `edit_of`; describe only the change plus the
   lock list.
5. **Validate**: `python scripts/prompt_pack.py outputs/<job>/prompt-pack.json --json` until
   `status` is `ok` (or `warn` with each warning explained). Start from `templates/prompt-pack.json`.
6. **Hand-off**: write `outputs/<job>/prompts.toon` - one copy-ready block per image (model, ratio,
   refs to attach, prompt, negative/`--no`), then the revision prompt template.
7. **Review loop**: when results come back, judge with the rubric and append revision prompts
   (`Fix: ... -> ... Keep: ...`), max 3 rounds per image.

## Quality bar

Pass = judge total >= 80/100 and no dimension < 12 (message, brand fit, craft, format fit,
accuracy and safety). Hard fails regardless of score: misspelled in-image text, text inside a
platform UI zone, wrong pixel size, real public figures or third-party logos, invented claims.

## Rules

- Outputs only under `outputs/` (git-ignored) or the folder `LOCAL.md` names; state in `state/`.
- Exact user wording for text; never invent prices, dates, claims or testimonials.
- Only reference images the user owns or may use; never imitate a living artist by name.
- Paid generation, uploads and publishing are separate, user-approved steps.

## Harness and install

| Harness | Skill location | Notes |
|---|---|---|
| Claude Code | `.agents/skills/image-gen/` or `~/.claude/skills/image-gen/` | Judge sub-agent via the Agent tool |
| Codex | `~/.codex/skills/image-gen/` or repo `.agents/skills/` | Intake as one numbered message |
| Antigravity / Gemini | repo `.agents/skills/` or `~/.gemini/antigravity/skills/image-gen/` | Built-in agent mechanism |

Sub-agent tiers: small = haiku / sol / flash_lite (image judging), medium = sonnet / terra / flash,
large = opus / luna / pro. Global install: copy this folder without `outputs/` and `state/`, or run
`python .agents/tools/skill_sync.py --install-global` when that tool exists.

## File map

| Path | Use |
|---|---|
| [references/code-rendering.md](references/code-rendering.md) | Presets, safe zones, type ramp, engines, batch naming, export checks |
| [references/generative-prompting.md](references/generative-prompting.md) | Model routing, prompt blocks, reference consistency, edits, revisions, pack format |
| [references/model-limits.json](references/model-limits.json) | Per-model aspects, max refs, negative/edit support, prompt length |
| [references/judge-rubric.md](references/judge-rubric.md) | 5-dimension scoring and report format |
| [templates/social-card.html](templates/social-card.html) | Feed / story card with `{{placeholders}}` and brand tokens |
| [templates/og-image.html](templates/og-image.html) | 1200x630 Open Graph card (also banner / thumbnail) |
| [templates/prompt-pack.json](templates/prompt-pack.json) | Example generative pack: character refs, two images, one edit |
| [scripts/render_image.py](scripts/render_image.py) | Template fill + Playwright/Pillow render; `--list-presets`, `--selftest` |
| [scripts/prompt_pack.py](scripts/prompt_pack.py) | Validate a prompt pack against model limits; `--selftest` |

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/asset-brief.toon`, `templates/image-review.toon`, `templates/og-image.html`, `templates/prompt-pack.json`, `templates/social-card.html`
- References: `references/code-rendering.md`, `references/example-asset-brief.toon`, `references/generative-prompting.md`, `references/judge-rubric.md`, `references/model-limits.json`

### Offline checks

Use `--input FILE --json` with the JSON shape shown below or `--selftest` for a built-in example.

- `scripts/crop_box.py` — Calculate a centered crop rectangle for a target aspect ratio. `{"width":1200,"height":1000,"ratio":0.8}`
- `scripts/contrast_ratio.py` — Compute relative luminance contrast between two sRGB hex colors. `{"foreground":"#ffffff","background":"#000000"}`
- `scripts/asset_budget.py` — List images exceeding the requested byte budget. `{"limit":500,"bytes":{"cover":450,"detail":650}}`
