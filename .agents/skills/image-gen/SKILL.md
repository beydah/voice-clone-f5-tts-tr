---
name: image-gen
description: Produces still images in two modes. `-code` renders HTML/CSS/SVG templates to PNG with Playwright (Pillow fallback for simple cards) at exact sizes - social posts 1080x1080 / 1080x1350 / 1080x1920, OG images 1200x630, banners, thumbnails, icons - using brand tokens from LOCAL.md. `-generative` writes prompt packs for generative image models (Google Nano Banana / Gemini image models, GPT image, Midjourney, Flux) with subject, style, composition, lighting, text-rendering and aspect-ratio blocks, reference-image character consistency, edit/inpainting and revision prompts, validated by `scripts/prompt_pack.py`. Use for "image-gen", "imagen", "görsel üret", "make an image", "social post image", "OG image", "thumbnail", "banner", "carousel", "image prompt", "Nano Banana prompt", "Midjourney prompt". Not for diagrams or data charts (diagram-gen), full HTML pages or dashboards (artifact-gen) or video (video-gen). Canonical version; a project-level LOCAL.md overrides it.
version: 1
---

# /image-gen - Code and Generative Images

Two production modes behind one entry point, mirroring `video-gen`.

| Call | Mode | Output |
|---|---|---|
| `/image-gen -code` | HTML/CSS/SVG template rendered by Playwright (Pillow fallback) | PNG at exact preset sizes + `review.toon` |
| `/image-gen -generative` | Prompt pack for Nano Banana / GPT image / Midjourney / Flux (no API calls, no keys) | `prompt-pack.toon` + `prompts.toon` |
| `/image-gen` | Auto: pick a mode from the brief | either |

## Mode selection

State the mode in one line with the reason; the user may switch.

- code: mostly text, numbers, logo, layout or a repeatable brand template (quote cards, announcements, OG images, carousels, thumbnails with exact titles, icons).
- generative: photoreal people, places, products in scenes, illustration or mood.
- mixed: generate the visual without text, then place headline/CTA over it in a code template (`<img>` background + scrim).

Example: `Mode: mixed - photoreal campus scene from Nano Banana Pro, headline and logo overlaid in code at 1080x1350.`

## Step 0 - Local override

Read `LOCAL.md` next to this file (or `.agents/skills/image-gen/LOCAL.md`); its rules win. Typical content: brand tokens (`bg`, `ink`, `accent`, `muted`, `font_head`, `font_body`, logo path), default presets, output folder, preferred model, banned subjects. Unknown tokens: template defaults, listed as assumptions. Project facts never go in this file.

## Step 1 - Intake: 5 questions

Ask the user all five in one message, each with a recommended default so "defaults" is a valid reply. With no way to ask (sub-agent, batch run), use the defaults and list them as assumptions. Record the answers in `outputs/<job>/brief.toon` from `templates/asset-brief.toon`.

| # | Question | Default |
|---|---|---|
| 1 | Purpose and audience - what should a viewer feel/do in 2 seconds; where will it appear? | One message + one CTA for the brand's social followers |
| 2 | Format and size - which preset(s), how many images? | `portrait` 1080x1350, one image; add `og` for a link |
| 3 | Content and source - exact text, data, photos or reference images? | User's wording verbatim; headline <= 8 words; no stock photos |
| 4 | Style and brand - tokens, photo vs illustration vs typographic, mood? | `LOCAL.md` tokens; clean typographic (code) or natural editorial photo (generative) |
| 5 | Delivery and constraints - folder, file type, model, rights, deadline? | `outputs/<job>/<topic>-<preset>_YYMMDD.png`; `nano-banana-3`; no real people or third-party logos |

## Code mode (`-code`)

Follow `references/code-rendering.toon` (presets, safe zones, type ramp, engines, 6-step procedure). In short: copy `templates/social-card.toon` (feed/story) or `templates/og-image.toon` (OG/banner/thumb) into `outputs/<job>/`, edit its `html` field there, write `vars.toon` with the keys listed in the template's `vars`, render with `scripts/render_image.py --template ... --vars ... --preset ... --out ... --json`, then judge. A series reuses one template; only vars change.

## Generative mode (`-generative`)

Follow `references/generative-prompting.toon` (model routing, prompt blocks, consistency, edits, revisions, procedure) and `references/model-limits.toon`. Imagen is shut down; do not plan with it. For a set of two or more images settle the `art_direction` axes first and fill `look` in the brief; for a cut-out follow `cutouts`. Start from `templates/prompt-pack.toon`, validate with `python scripts/prompt_pack.py outputs/<job>/prompt-pack.toon --json` until `status` is `ok` (or `warn` with each warning explained), then hand off `outputs/<job>/prompts.toon`.

## Judge and quality bar

Score every image with `references/judge-rubric.toon` - use a sub-agent if the environment offers one (cheapest capable model, given only the images and the rubric). Write one `templates/image-review.toon` per image to `outputs/<job>/review.toon`. Pass = total >= 80/100 and no dimension < 12; max 3 rounds. Hard fails regardless of score: misspelled in-image text, text inside a platform UI zone, wrong pixel size, real public figures or third-party logos, invented claims.

## Rules and delivery

`references/delivery-and-checks.toon` holds the rules, export checks and offline helpers. Key points:

- Outputs only under `outputs/` or the folder `LOCAL.md` names. Records are `.toon`; images are PNG.
- Finished files are measured, not assumed: `python scripts/asset_budget.py --files *.png --expect-size 1080x1350 --limit-kb 1024 --sheet sheet.png --json`, then open the sheet.
- Exact user wording; never invent prices, dates, claims or testimonials.
- Only reference images the user owns or may use; never imitate a living artist by name.
- Paid generation, uploads and publishing are separate steps the user approves.

## File map

| Path | Use |
|---|---|
| `references/code-rendering.toon` | Presets, safe zones, layout rules, engines, code-mode procedure |
| `references/generative-prompting.toon` | Routing, prompt blocks, consistency, edits, revisions, pack format |
| `references/model-limits.toon` | Per-model aspects, max refs, negative/edit support, prompt length |
| `references/judge-rubric.toon` | 5 dimensions, hard fails, report format |
| `references/delivery-and-checks.toon` | Rules, export checks, offline script inputs, output priority |
| `templates/asset-brief.toon` | Intake answers and assumptions (every job) |
| `templates/social-card.toon` | Feed/story card: `vars`, `tokens`, `html` |
| `templates/og-image.toon` | 1200x630 OG card (also banner/thumb) |
| `templates/prompt-pack.toon` | Example generative pack: refs, two images, one edit |
| `templates/image-review.toon` | Judge record per image per round |
| `scripts/render_image.py` | Fill + render (Playwright/Pillow); `--list-presets`, `--selftest` |
| `scripts/prompt_pack.py` | Validate a pack against model limits; `--selftest` |
| `scripts/asset_budget.py` | Finished files: size, weight, real transparency, margin, side-by-side sheet (`--files`, needs Pillow) |
| `scripts/crop_box.py`, `contrast_ratio.py` | Offline checks: `--input FILE(.toon/.json) --json` or `--selftest` |
| `tests/` | `python -m pytest skills/image-gen/tests -q` |
