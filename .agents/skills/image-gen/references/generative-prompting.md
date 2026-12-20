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


## Generative-mode procedure (moved from SKILL.md)

No API calls and no keys: the skill writes the pack; the user (or an approved later step) runs it.
Read [references/generative-prompting.md](generative-prompting.md) every run and
[references/model-limits.json](model-limits.json) for ratios, reference counts and
negative-prompt support. Imagen is deprecated (2026); do not plan with it.

1. **Route the model** per image (table in the reference); one line with the reason.
2. **References**: list refs (character sheet, style sample, product) in `refs`; for a recurring
   character generate the sheet first and reuse it as ref 1 everywhere.
3. **Write prompts** from the blocks: subject, setting, composition, lighting, style, text
   rendering (exact quoted string, <= 6 words), aspect ratio, constraints. Avoid-terms go to
   `negative` only where supported; otherwise phrase them positively.
4. **Edits**: separate entries with `edit: true` and `edit_of`; describe only the change plus the
   lock list.
5. **Validate**: `python scripts/prompt_pack.py outputs/<job>/prompt-pack.json --json` until
   `status` is `ok` (or `warn` with each warning explained). Start from `templates/prompt-pack.json`.
6. **Hand-off**: write `outputs/<job>/prompts.toon` - one copy-ready block per image (model, ratio,
   refs to attach, prompt, negative/`--no`), then the revision prompt template.
7. **Review loop**: when results come back, judge with the rubric and append revision prompts
   (`Fix: ... -> ... Keep: ...`), max 3 rounds per image.
