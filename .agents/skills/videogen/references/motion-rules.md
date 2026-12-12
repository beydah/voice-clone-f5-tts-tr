# Motion rules

## Duration tokens (seconds)
| Token | Value | Use |
|---|---|---|
| micro | 0.15-0.25 | badge, tick, pop |
| short | 0.4-0.6 | text entrance (rise/fade) |
| medium | 0.7-1.0 | card, media, line drawing |
| long | 1.2-1.6 | counter, large transition, blur-in |
| scene-in/out | 0.2-0.35 | scene opacity transition |

## Easing
- `out` (cubic) - default entrance. `inout` - repositioning/exit.
- `back` / `spring` - only for playful/kinetic styles or a single emphasis element.
- `expo` - counters. `linear` - only progress bars/time.

## Choreography
- Reading order = entrance order: eyebrow -> title -> visual -> detail -> CTA.
- Stagger 0.08-0.15 s; at most 5 separate entrances per scene.
- One-third rule: at most 1 primary motion + 2 secondary on screen at once.
- One "hero" element per scene (largest, latest, strongest motion).
- On-screen text time >= word count / 3 s (+0.5 s).
- First 1 s: motion + clear promise (hook). Last 2-3 s: a single CTA message, readable while still.
- Align cuts with audio beats (bpm): multiples of `60/bpm`.

## Determinism
Everything is computed from `t`: no CSS animation/transition, `Math.random`, `Date.now`,
or `setInterval`. If randomness is needed, use a fixed seed based on `t` or the index.
