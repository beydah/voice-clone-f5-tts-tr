# Code mode reference

Read when running `/video-gen -code`: project layout, scene contract, motion rules, audio plan, judge rounds.

## 1. Roles and project folder
- **Director** (you): intake -> storyboard -> scene code -> render.
- **Judge**: `contact.png` + `motion_check.py` output -> rubric in SKILL.md (pass >= 80).
  Visual review may go to a small-tier sub-agent; ask it for a text report, not the image.

```
outputs/<YYYY-MM-DD>_<slug>/
  spec.json     {"format":"reel","duration":15,"fps":30,"style":"brand","audio":"audio.wav","out":"out.mp4"}
  scenes.html   <section class="scene" data-start data-end> blocks
  extra.js      optional: window.SCENE_UPDATE = (scene, localT, t) => {...}
  cues.json     audio plan
  assets/       images, webm clips, svg
  preview/      preview frames            (git-ignored)
  out.mp4, contact.png                    (git-ignored)
```

## 2. Scene contract (`templates/scene.html`)
- `.scene[data-start][data-end]` in seconds; `data-in` / `data-out` set the scene fade time.
- Children: `data-anim` = fade | rise | drop | left | right | scale | pop | blur | wipe | type | count | draw
  - `data-at` (seconds relative to the scene), `data-dur`, `data-ease` = out | inout | back | spring | expo | linear
  - `data-exit-at`, `data-exit-dur` for the exit.
  - `count`: `data-to`, `data-from`, `data-dec`, `data-suffix`. `draw`: SVG path/line/circle is stroked in.
- `[data-kb=".08"]` slow zoom on an image (Ken Burns).
- `<video data-src="assets/x.webm" data-offset="2" loop>` plays frame-locked.
- Classes: `.safe` (safe area), `.eyebrow .h1 .h2 .body .big .card .pill .accent .media`.
- Unit `var(--u)` = 1% of the short side; the type scale grows automatically in vertical formats.
- Worked example: `templates/example-reel-15s.html` (spec and cues in its header comment).

## 3. Motion rules
| Token | Seconds | Use |
|---|---|---|
| micro | 0.15-0.25 | badge, tick, pop |
| short | 0.4-0.6 | text entrance (rise/fade) |
| medium | 0.7-1.0 | card, media, line drawing |
| long | 1.2-1.6 | counter, large transition, blur-in |
| scene-in/out | 0.2-0.35 | scene opacity transition |

- Easing: `out` default entrance; `inout` repositioning/exit; `back`/`spring` only for playful/kinetic or one
  emphasis element; `expo` counters; `linear` only progress bars.
- Reading order = entrance order: eyebrow -> title -> visual -> detail -> CTA. Stagger 0.08-0.15 s,
  at most 5 entrances per scene, at most 1 primary + 2 secondary motions at once, one hero element per scene.
- On-screen time >= words / 3 s + 0.5 s. First 1 s = motion + promise; last 2-3 s = one CTA, readable while still.
- Cuts on beats: multiples of `60/bpm`.
- **Determinism:** compute everything from `t`. No CSS animation/transition, `Math.random`, `Date.now`,
  `setInterval`. Seed any randomness from `t` or the element index.

## 4. Audio plan (`cues.json` -> `scripts/motion_audio.py`)
Sources in priority order: the user's own file (`motion_assets.py <file> --audio-only` -> `files`), code
synthesis (default), then TTS voice-over (`motion_audio.py --tts "text"`, Windows only, experimental,
**only on explicit request**). For a richer composed bed use the `audio-gen` skill and pass its wav as `spec.audio`.

```json
{"duration": 15, "bpm": 104, "mood": "upbeat",
 "sfx": [{"t": 0.15, "type": "pop"}, {"t": 3.0, "type": "whoosh"}, {"t": 7.0, "type": "rise"}, {"t": 7.0, "type": "hit"}],
 "files": [{"path": "assets/voice.wav", "t": 0.5, "gain": 1.0}],
 "duck": 0.35, "music_gain": 1.0, "sfx_gain": 1.0}
```
- mood: `upbeat` (kick + hat + chords), `calm` (pad), `cinematic` (pad + texture), `none`.
- SFX: whoosh, swoosh_down, hit, click, tick, pop, chime, rise (`rise` **ends** on its cue).
- At most 1 whoosh per cut; hit/chime only for emphasis; SFX count <= scenes x 2. Mix peaks at -1 dBFS.
- The video must work muted: text carries the message, sound supports it.

## 5. Judge rounds and duration changes
- `motion_check.py` `status: fail` -> fix the technical problem first; do not score.
- Below 80 -> fix the **single** root cause of the lowest dimension; max 3 rounds, then deliver the best
  version and name the gaps.
- `spec.duration` and `cues.duration` must match. When the length changes, rescale scene boundaries with the
  storyboard proportions (`formats-and-styles.md`) and shift the cues.
