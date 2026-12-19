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
- Worked example: `templates/example-reel-15s.html` (spec and cues in its header comment).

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
