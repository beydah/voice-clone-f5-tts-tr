# Judge rubric (threshold >= 80 / 100)

Input: `contact.png` (8-12 frames), `motion_check` JSON, storyboard, brief.
`motion_check.status` must be `ok` first; if not, do not score - fix the technical problem.

| Dimension | Points | What to look at |
|---|---|---|
| HOOK | 20 | Motion + clear promise in the first 1 s; first frame is not empty (or fills within 0.3 s) |
| READ | 20 | Text inside the safe area, readable on a phone (body >= 40 px in vertical), contrast, enough reading time |
| MOTION | 20 | Motion is functional, reading order is right, stagger/easing consistent, one-third rule |
| DESIGN | 20 | Fidelity to style tokens, alignment, balanced space (no more than 50 % of the screen empty), single hero element |
| STORY+SOUND | 20 | Message -> proof -> CTA flow; audio locked to cuts and not excessive; brand/CTA correct |

Output format:
```
| Dimension | Score | Evidence (frame no.) | Fix |
| HOOK | 17/20 | f1-f2 title arrives at 0.4 s | ... |
Total: 84 -> PASS
```
Common causes of low scores: small text in vertical, empty lower half of the scene, late hook,
more than one message in the CTA, pale text on a dark style, too many SFX.
