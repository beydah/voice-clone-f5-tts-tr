# Code mode reference

Read when running `/video-gen -code`: project layout, scene contract, WebGL/Three.js determinism, motion rules, audio plan, judge rounds.

## 1. Roles and project folder
- **Director** (you): intake -> storyboard -> scene code -> render.
- **Judge**: `contact.png` + `motion_check.py` output -> rubric in SKILL.md (pass >= 80).
  Visual review may go to a small-tier sub-agent; ask it for a text report, not the image.

```
outputs/<YYYY-MM-DD>_<slug>/
  spec.json     {"format":"youtube","duration":25,"fps":30,"style":"studio","capture":"png","crf":16,"audio":"audio.wav","out":"out.mp4"}
  scenes.html   <section class="scene" data-start data-end> blocks
  extra.js      optional: window.__extraReady (Promise) & async window.SCENE_UPDATE(scene, localT, t)
  cues.json     audio plan (48kHz stereo)
  assets/       images, webm clips, svg, local three.min.js
  preview/      preview frames            (git-ignored)
  out.mp4, contact.png                    (git-ignored)
```

## 2. Scene contract (`templates/scene.html`)
- `.scene[data-start][data-end]` in seconds; `data-in` / `data-out` set the scene fade time. Final scene automatically stays visible at `t == duration` (never blank).
- Children: `data-anim` = `fade | rise | drop | left | right | scale | zoom-in | pop | blur | wipe | reveal-up | tilt-in | type | count | draw`
  - `data-at` (or `data-delay`, seconds relative to the scene), `data-dur`, `data-ease` = `expo | out | quart | inout | expoInOut | back | spring | linear`
  - `data-exit` = `fade | rise | drop | scale | left | right | blur`, `data-exit-at`, `data-exit-dur`.
  - `tilt-in`: optional `data-ry` (default `-10`) and `data-rx` (default `6`) for Linear/Vercel 3D perspective settles.
  - `count`: `data-to`, `data-from`, `data-dec`, `data-prefix`, `data-suffix`. `draw`: SVG stroke reveal.
- `[data-kb=".08"]` slow zoom on an image (Ken Burns).
- `<video data-src="assets/x.webm" data-offset="2" loop>` plays frame-locked.
- Classes: `.safe`, `.eyebrow`, `.h1`, `.h2`, `.body`, `.big`, `.card`, `.glass`, `.pill`, `.accent`, `.media`, `.stage-grid`, `.device-3d`, `.tabular`.
- Unit `var(--u)` = 1% of the short side; the type scale grows automatically in vertical formats.
- Worked example: `references/example-reel-15s.html` (spec and cues in its header comment).

## 3. Deterministic WebGL / Three.js inside scenes
- `motion_render.py` launches Chromium with `--enable-webgl --ignore-gpu-blocklist --use-angle=swiftshader --enable-unsafe-swiftshader` by default (`spec.webgl: true`).
- Never drive Three.js with `requestAnimationFrame`! Instead:
  1. Load Three.js locally from `assets/` via `spec.head_html` (`<script src="assets/three.min.js"></script>`).
  2. Create `new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true })`.
  3. Set `window.__extraReady = Promise.resolve(...)` if loading assets/textures asynchronously.
  4. In `window.SCENE_UPDATE = (scene, localT, t) => { ... }`, compute mesh rotation, camera position, and material color purely as functions of `localT` / `t`, then call `renderer.render(threeScene, camera)` synchronously!

## 4. Motion & encoding rules
| Token | Seconds | Use |
|---|---|---|
| micro | 0.15-0.25 | badge, tick, pop |
| short | 0.35-0.55 | text entrance (rise/reveal-up/fade) |
| medium | 0.65-0.95 | card, 3D tilt-in, media, line drawing |
| long | 1.1-1.5 | counter, large transition, blur-in |
| scene-in/out | 0.18-0.30 | scene opacity transition |

- Default capture is lossless `png` pipe (`spec.capture: "png"`) encoded at `libx264 -profile:v high -level 4.1 -crf 16` with explicit `bt709` color metadata (`lanczos+accurate_rnd+full_chroma_int`) and `+faststart` for crystal-clear UI typography.
- Export README GIF & poster directly from the rendered MP4:
  `python scripts/motion_render.py <project> --gif demo.gif --gif-fps 15 --gif-width 960 --poster poster.png --poster-at 1.5 --json`
- Reading order = entrance order: eyebrow -> title -> visual -> detail -> CTA. Stagger 0.08-0.15 s, at most 5 entrances per scene, one hero element per scene.
- On-screen time >= words / 3 s + 0.5 s. First 1 s = motion + promise; last 2-3 s = one CTA, readable while still.
- Cuts on beats: multiples of `60/bpm`.
- **Determinism:** compute everything from `t`. No CSS animation/transition, `Math.random`, `Date.now`, `setInterval`.

## 5. Audio plan (`cues.json` -> `scripts/motion_audio.py` v6)
Synthesizes **48 kHz true stereo** WAV using **SciPy + Spotify Pedalboard** DSP (pure-numpy fallback when absent): pink/brown noise sweeps, modal glass/mechanical UI taps, tape-saturated mono sub-bass, plate reverb, sidechain SFX ducking, Mid/Side low-end tightening, and `-1 dBFS` bus limiter.
```json
{"duration": 24, "bpm": 120, "mood": "tech", "target_rms": 0.14,
 "sfx": [{"t": 0.0, "type": "sub_drop"}, {"t": 4.5, "type": "air_whoosh"}, {"t": 5.2, "type": "glass_tap"}, {"t": 14.8, "type": "warm_confirm"}],
 "files": [{"path": "assets/voice.wav", "t": 0.5, "gain": 1.0}],
 "duck": 0.35, "music_gain": 1.0, "sfx_gain": 0.90}
```
- mood: `tech` (Moog-filtered 8th bass + stereo pluck arp + kick/hat + plate glue), `upbeat`, `calm`, `cinematic`, `none`.
- SFX (16): `whoosh`, `air_whoosh`, `swoosh_down`, `hit`, `sub_drop`, `bass_swell`, `click`, `ui_click`, `glass_tap`, `mech_switch`, `tick`, `pop`, `chime`, `warm_confirm`, `shimmer`, `rise` (`rise`/`bass_swell` climax on cue).
- At most 1 whoosh per cut; hit/sub_drop/shimmer/warm_confirm only for key narrative beats; video must work muted.

## 6. Judge rounds and duration changes
- `motion_check.py` checks resolution, duration, BT.709 tags, audio presence, and **blank opening/ending frames**. Fix `status: fail` before scoring.
- Below 80 -> fix the **single** root cause of the lowest dimension; max 3 rounds.
- `spec.duration` and `cues.duration` must match.

## 7. Formats, styles and brand

Read when choosing the platform format and storyboard timing (section 1), the visual
style preset (section 2), or applying a product brand (section 3).

### 1. Formats and duration templates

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

#### Duration templates (scene boundaries, seconds)
| Duration | Hook | Body | CTA |
|---|---|---|---|
| 10 | 0-2.5 | 2.5-7.5 (1-2 scenes) | 7.5-10 |
| 15 | 0-3 | 3-11 (2 scenes) | 11-15 |
| 20 | 0-3 | 3-16 (3 scenes) | 16-20 |
| 25 | 0-3.5 | 3.5-21.5 (4 scenes) | 21.5-25 |
| 30 | 0-3.5 | 3.5-26 (4 scenes) | 26-30 |
Other durations: hook 15-20 %, CTA 15-20 %, split the body into equal scenes (3-5 s each).
For a looping video, make the last frame match the first.

### 2. Styles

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

#### Topic-specific custom style
If the topic calls for another language (blueprint, risograph, VHS, 8-bit, map), define a new
`[data-style="x"]` block in the `<style>` at the top of `scenes.html`.
Rules: derive the palette from the style's real source, at most 2 font families, one dominant
accent color, text contrast >= 4.5:1. Mix styles (2) only as one main style plus one texture layer.

#### Brand overlay
When a product brand is requested, overlay the tokens from the brand table below (or `LOCAL.md`)
on top of the style (`[data-style="brand"]{--accent:#...}`) and put the logo SVG under `assets/`.

### 3. Brand tokens - product-specific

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
