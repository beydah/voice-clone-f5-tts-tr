# videogen flow

## Roles
- **Director** (you): brief -> storyboard -> scene code -> render.
- **Judge**: `contact.png` + `motion_check` output -> rubric score (threshold >= 80).
  You may hand visual review to a sub-agent; ask for a text report, not the image.

## Project folder
```
outputs/2026-11-05_language-school-reel/
  spec.json     {"format":"reel","duration":15,"fps":30,"style":"brand","audio":"audio.wav","out":"out.mp4"}
  scenes.html   <section class="scene" data-start data-end> blocks
  extra.js      optional: window.SCENE_UPDATE = (scene, localT, t) => {...}
  cues.json     audio plan
  assets/       images, webm clips, svg
  preview/      preview frames (not in git)
  out.mp4, contact.png (not in git)
```

## Scene contract (templates/scene.html)
- `.scene[data-start][data-end]` - seconds. `data-in` / `data-out` set the scene fade (opacity) time.
- Children: `data-anim` = fade | rise | drop | left | right | scale | pop | blur | wipe | type | count | draw
  - `data-at` (seconds relative to the scene), `data-dur`, `data-ease` = out | inout | back | spring | expo | linear
  - `data-exit-at`, `data-exit-dur` for the exit.
  - `count`: `data-to`, `data-from`, `data-dec`, `data-suffix`.
  - `draw`: SVG path/line/circle is stroked in.
- `[data-kb=".08"]` slow zoom on an image (Ken Burns).
- `<video data-src="assets/x.webm" data-offset="2" loop>` plays frame-locked.
- Classes: `.safe` (safe area), `.eyebrow .h1 .h2 .body .big .card .pill .accent .media`.
- Unit `var(--u)` = 1% of the short side; the type scale grows automatically in vertical formats.
- Custom animation: `SCENE_UPDATE` in `extra.js` - depend only on `t` and stay deterministic
  (no `Math.random`, no `Date.now`, no CSS transition/animation; compute everything from `t`).

## Steps
1. Brief -> 2. storyboard table (scene, second range, message, visual, sound) shown to the user
   (ask for approval if over 30 s or brand work) -> 3. style -> 4. assets -> 5. audio -> 6. code ->
   7. preview (half scale, 6 frames) -> 8. render + check -> 9. judge -> 10. deliver.

## Judge round
- If `motion_check` reports `status: fail`, fix the technical problem first (no scoring).
- Rubric < 80: fix the **single** root cause of the lowest dimension; do not change everything in one round.
- If 80 is not reached in 3 rounds, deliver the best version and state the gaps plainly.

## Duration flexibility
`spec.duration` and `cues.duration` must match. If the duration changes, rescale scene boundaries
using the storyboard proportions (templates in formats-and-styles.md) and shift the audio plan too.
