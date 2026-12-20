# Code mode - rendering images from HTML/CSS/SVG

## Size presets (`scripts/render_image.py --list-presets`)

| Preset | Pixels | Use | Safe area |
|---|---|---|---|
| `square` | 1080x1080 | Instagram / LinkedIn feed | 64 px margin all round |
| `portrait` | 1080x1350 | Instagram 4:5 feed (largest feed footprint) | 64 px; keep text out of bottom 120 px on carousels |
| `story` | 1080x1920 | Stories, Reels/TikTok covers | top 250 px and bottom 340 px are UI overlays: no text |
| `og` | 1200x630 | Open Graph / link previews | 60 px; key text centred, platforms may crop to ~1.91:1 or 1:1 |
| `banner` | 1500x500 | X/Twitter header | centre 1000x300; avatar covers bottom-left |
| `thumb` | 1280x720 | YouTube / video thumbnails | bottom-right 200x80 covered by the duration chip |
| `icon` | 512x512 | App / favicon source | 10 % padding; must read at 32 px |

Render at `--scale 2` for crisp retina output when the platform accepts it; deliver the native size otherwise.

## Layout rules

- One message per image: headline <= 8 words, optional support line <= 14 words, one CTA.
- Type ramp for 1080 wide: headline 72-112 px, support 36-44 px, meta 24-28 px. OG: headline 56-72 px.
- Minimum contrast 4.5:1 for body, 3:1 for headline >= 48 px. Never place text on a busy photo without a scrim (linear-gradient 0 -> 60 % ink).
- Grid on 8 px; align to one left edge; keep the logo in a fixed corner across a series.
- Brand tokens come from `LOCAL.md` (`--bg`, `--ink`, `--accent`, `--font-head`, `--font-body`, logo path). Unknown token: use the template default and list it as an assumption.
- Fonts: load web fonts with `<link>` or embed with `@font-face` from a local file; wait for `document.fonts.ready` before the screenshot (the script does this).
- Images inside the template: local files or data URIs; no hot-linked remote images.

## Templates

`templates/social-card.html` and `templates/og-image.html` use `{{placeholder}}` slots and CSS
variables. Fill with `--vars vars.json` (keys = placeholders, plus optional token overrides). The
script fails when a placeholder is left unfilled.

## Engines

1. **Playwright (default)** - `pip install playwright && python -m playwright install chromium`.
   Sets the viewport to the preset, `device_scale_factor` to `--scale`, screenshots the page (or `--selector`).
2. **Pillow fallback** (`--engine pillow`) - simple cards only: solid background, accent bar,
   wrapped title and subtitle with a system font. Use when Chromium is unavailable. No CSS.

## Batch / carousel

Write one vars JSON per slide (`slide-01.json` ...) and loop over them; keep the same template so
the series stays consistent. Name outputs `<topic>-<preset>-NN_YYMMDD.png`.

## Export checks

- File is PNG (or JPG < 1 MB when the platform compresses PNG badly), exact preset size x scale.
- No text in unsafe zones; nothing clipped; emoji/glyphs rendered (no tofu boxes).
- Run a contact-sheet review at 25 % zoom: the headline must still read.


## Code-mode procedure (moved from SKILL.md)

**Requirements:** Python 3 + `playwright` with Chromium; optional `pillow` for the fallback.
Check: `python scripts/render_image.py --list-presets --json`.

1. **Plan** one line per image: preset, headline, support, CTA, visual element. Read
   [references/code-rendering.md](code-rendering.md) for sizes, safe zones and type ramp.
2. **Template**: copy `templates/social-card.html` (feed/story) or `templates/og-image.html`
   (OG/banner/thumb) into `outputs/<job>/`, adjust layout; never edit the canonical templates in place.
3. **Vars**: write `vars.json` with every `{{placeholder}}` plus brand token overrides.
4. **Render**: `python scripts/render_image.py --template outputs/<job>/card.html --vars outputs/<job>/vars.json --preset portrait --scale 2 --out outputs/<job>/card-portrait_YYMMDD.png --json`.
   No Chromium: `--engine pillow --vars ... --preset square --out ...` (simple card only).
5. **Judge** with [references/judge-rubric.md](judge-rubric.md) (a small-tier sub-agent
   looks at the PNG); fix template/vars and re-render until >= 80. Max 3 rounds, then report.
6. **Series**: same template for every slide/size; only vars change.
