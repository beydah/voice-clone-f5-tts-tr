# Generative mode - prompt packs for image models

The skill never calls a paid API by itself. It writes a prompt pack the user (or a later, approved
step) runs in the model's own interface. `scripts/prompt_pack.py` validates it against
`references/model-limits.json`.

## Models (route by need)

| Need | First choice | Notes |
|---|---|---|
| Photoreal people, product shots, consistent character across many images | `nano-banana-pro` | Many reference images; strong in-image text; conversational edits |
| Fast iterations, simple edits | `nano-banana` | Fewer refs; keep prompts short |
| Exact text, posters, UI-like layouts, instruction-following | `gpt-image` | Only 1:1, 3:2, 2:3; crop afterwards for other ratios |
| Stylised art, mood boards, painterly looks | `midjourney` | `--ar`, `--no`, `--sref` style ref, `--oref` object/character ref |
| Open-weight / self-hosted, precise edits with a reference | `flux` | No negative prompt: phrase avoidances positively |

Google Imagen models are deprecated (2026); do not plan with them.

## Prompt blocks (every image prompt)

Write each prompt as natural prose built from these blocks, in this order:

1. **Subject** - who/what, count, pose or action, expression, wardrobe/material.
2. **Setting** - place, time of day, props, background depth.
3. **Composition** - shot size (close-up / medium / wide), angle, lens feel (35 mm, 85 mm), framing, negative space for text, rule of thirds.
4. **Lighting** - key direction, quality (soft/hard), colour temperature, time of day.
5. **Style** - photographic / illustration / 3D / flat vector; palette from brand tokens (name colours, give hex in words when supported); film stock or medium.
6. **Text rendering** (only if text must appear) - exact string in double quotes, font style, placement, size relation; max ~6 words. Long or legal text: leave space and add it in code mode.
7. **Aspect ratio and output** - ratio from limits, intended use (feed, OG, story).
8. **Constraints** - avoid list: in `negative` for models that support it, otherwise as positive phrasing ("clean background with no text", "hands relaxed, five fingers").

## Reference-image consistency

- Build a **character sheet** first: neutral pose, front + 3/4 + profile, plain background; reuse it as ref 1 in every later prompt.
- Name the character the same way in every prompt ("Mira, the student with the green scarf") and restate 3 fixed traits.
- Keep a **style ref** (palette/lighting sample) as ref 2; product or logo as ref 3.
- Record per image which refs were used (`refs` list in the pack) so revisions are reproducible.

## Edit / inpainting prompts

Describe only the change and what must stay: "Replace the mug with a glass of orange juice; keep the
hand, lighting, framing and background unchanged." One change per edit turn; mask the region when
the tool supports masks. For outpainting, name the new aspect ratio and what fills the new area.

## Revision prompts

After each review, write a revision prompt that names the defect, the fix and the lock list:
`Fix: left hand has six fingers -> relaxed hand, five fingers. Keep: face, outfit, background, light.`
Max 3 revision rounds per image; then change the base prompt or the model.

## Pack format (`templates/prompt-pack.json`)

Top level: `title`, `purpose`, `brand` (tokens used), `refs` (id, description, path), `images` (list).
Each image: `id`, `model`, `aspect`, `prompt`, optional `negative`, `refs` (ids), `text` (exact
in-image strings), `edit` (bool, with `edit_of` id), `revisions` (list of strings).

Rights: only use reference photos the user owns or may use; no real public figures, no logos of
third parties, no imitation of a living artist by name.
