# Formats, styles and brand

Read when choosing the platform format and storyboard timing (section 1), the visual
style preset (section 2), or applying a product brand (section 3).

## 1. Formats and duration templates

| spec.format | Size | Ratio | Safe area (left/right/top/bottom) | Platform |
|---|---|---|---|---|
| reel | 1080x1920 | 9:16 | 7/12/11/20 % | Instagram Reels |
| tiktok | 1080x1920 | 9:16 | 7/14/9/22 % | TikTok (right icon column, bottom caption) |
| shorts | 1080x1920 | 9:16 | 7/12/9/18 % | YouTube Shorts |
| story | 1080x1920 | 9:16 | 6/6/13/16 % | Instagram Story |
| feed45 | 1080x1350 | 4:5 | 6/6/6/8 % | Instagram feed |
| square | 1080x1080 | 1:1 | 6/6/6/8 % | Square post |
| youtube | 1920x1080 | 16:9 | 5/5/6/8 % | YouTube landscape |
| linkedin | 1920x1080 | 16:9 | 5/5/6/8 % | LinkedIn 16:9 Launch |
| github | 1280x720 | 16:9 | 5/5/6/8 % | GitHub README 16:9 |
| youtube4k | 3840x2160 | 16:9 | 5/5/6/8 % | YouTube 4K (slow render) |

FPS: 30 by default. For an "on twos" feel in paper/pixel styles, quantize `t` in `extra.js`
with `Math.floor(t*12)/12`. Render time is about 3-4x the video duration (1080p PNG pipe).

### Duration templates (scene boundaries, seconds)
| Duration | Hook | Body | CTA |
|---|---|---|---|
| 10 | 0-2.5 | 2.5-7.5 (1-2 scenes) | 7.5-10 |
| 15 | 0-3 | 3-11 (2 scenes) | 11-15 |
| 20 | 0-3 | 3-16 (3 scenes) | 16-20 |
| 25 | 0-3.5 | 3.5-21.5 (4 scenes) | 21.5-25 |
| 30 | 0-3.5 | 3.5-26 (4 scenes) | 26-30 |
Other durations: hook 15-20 %, CTA 15-20 %, split the body into equal scenes (3-5 s each).
For a looping video, make the last frame match the first.

## 2. Styles

`spec.style` selects the `[data-style]` token set in `templates/scene.html`. Every style defines
these tokens: `--bg --card --line --ink --ink2 --mute --accent --accent2 --warn
--font --mono --display --radius`. Define the same tokens when adding a new style.

| # | style | Look | Motion | Fits | Risk |
|---|---|---|---|---|---|
| 01 | `brand` **(default)** | Geist + Geist Mono, light theme #f9fafb, white card, #e5e7eb line, 10px radius, mono uppercase eyebrow, badge | rise/fade, short stagger, counter, line drawing | Reports, product, education, corporate announcements | Very plain, so the hook must be strong |
| 02 | `editorial` | Cream paper, Instrument Serif headline, thin rules, orange accent | Slow wipe, one big number, real-scale comparison | Data stories, news, research | Slow pace can bore in short formats |
| 03 | `kinetic` | Black ground, neon lime accent, giant type, square corners | Fast pop/scale, word by word, beat-locked cuts | TikTok/Reels hooks, campaigns, announcements | Legibility: >= 0.3 s per word |
| 04 | `cinematic` | Navy ground + radial light, serif headline, gold secondary accent | Blur-in, slow Ken Burns, long transitions | Brand film, premium, travel/study abroad | Low-contrast text on dark |
| 05 | `playful` | Warm cream, thick black outline, rounded corners, coral/blue | back/spring easing, pop, bounce | Students, summer school, social content | Loses seriousness for corporate topics |
| 06 | `studio` | Obsidian #09090b + cyan #06b6d4 glow, glass cards, Inter + JetBrains Mono, tabular-nums | expo easing, 3D tilt-in, reveal-up, beat-synced WebGL | DevTools, SaaS, 3D/CAD, GitHub & LinkedIn launches | Avoid low-contrast gray body text |

### Topic-specific custom style
If the topic calls for another language (blueprint, risograph, VHS, 8-bit, map), define a new
`[data-style="x"]` block in the `<style>` at the top of `scenes.html`.
Rules: derive the palette from the style's real source, at most 2 font families, one dominant
accent color, text contrast >= 4.5:1. Mix styles (2) only as one main style plus one texture layer.

### Brand overlay
When a product brand is requested, overlay the tokens from the brand table below (or `LOCAL.md`)
on top of the style (`[data-style="brand"]{--accent:#...}`) and put the logo SVG under `assets/`.

## 3. Brand tokens - product-specific

Fill this file per project (or put the values in `LOCAL.md`). Write `TODO (verify)` for unknown fields.

| Field | Value |
|---|---|
| Product / site | TODO (verify) |
| Primary color (`--accent`) | TODO (verify) |
| Secondary color (`--accent2`) | TODO (verify) |
| Font | TODO (verify) (else the style's font) |
| Logo SVG path | TODO (verify) |
| CTA text / URL | TODO (verify) |
| Default style | brand |

Usage: put
`<style>[data-style="brand"]{--accent:#...;--accent2:#...}</style>` at the top of `scenes.html`.
