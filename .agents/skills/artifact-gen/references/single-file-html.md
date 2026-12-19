# Single-file HTML rules

Read this before changing the template/render part of the build script, or when
a page is too large, shows external requests, or breaks when opened offline.

## 1. Self-contained

- One `.html` file: CSS in one `<style>`, JS in one `<script>`, data as an inline JSON block (`<script type="application/json" id="data">`) the page script reads.
- No external requests at view time: no CDN scripts, stylesheets, fonts or analytics. Use a system font stack, or embed a subset font as base64 only if the size budget allows.
- Images: inline SVG, or base64 only for tiny assets (icons, logos). Large images do not belong in the file; summarise instead.
- Opens correctly from `file://` and inside a sandboxed iframe: no `fetch` of relative files, no `localStorage` dependence for core content, no cookies.
- No build step needed to view; no frameworks that need a bundler at view time.

## 2. Size budget

| Size | Verdict |
|---|---|
| < 250 KB | Good |
| 250 KB - 1 MB | Acceptable; check embedded data and fonts |
| 1 - 5 MB | Needs a reason (large tables); trim columns, paginate in the page script |
| > 5 MB | Do not ship; aggregate the data at build time |

Reduce size by: embedding aggregates instead of raw rows, dropping unused CSS, short JSON keys, no duplicated data between the table and the chart.

## 3. Structure

- Semantic landmarks: `<header>`, `<main>`, `<section>` with headings in order (one `h1`).
- Responsive from 360 px to desktop: fluid grid, tables in a horizontal scroll wrapper, no fixed widths that overflow.
- Design tokens as CSS variables at `:root`; follow the project's design language from `AGENTS.md` or `LOCAL.md`.
- Text contrast >= 4.5:1; visible focus styles; interactive elements are real `button`/`a`; charts have a text or table alternative.
- Respect `prefers-reduced-motion`; no autoplay.
- Escape every data value inserted into HTML (build-time escaping, `textContent` in page script) so a row value cannot inject markup.

## 4. Anti-patterns

| Do not | Instead |
|---|---|
| Hand-edit the generated HTML | Edit the script and rebuild |
| Leave `TODO`, lorem ipsum or placeholder numbers | Fail the build when a field is empty |
| Embed credentials, internal hostnames, personal data | Redact at collection time |
| Depend on the current date in the page script for facts | Bake dates in at build time |
