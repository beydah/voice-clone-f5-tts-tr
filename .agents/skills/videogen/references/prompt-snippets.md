# Realism prompt snippets

## Source status (HappyWan research, 2026-12-10)

The brief asked for the top 5 realistic HappyWan videos on Higgsfield with their prompts.
**Not found:** the Higgsfield HappyWan page ([higgsfield.ai/happy-wan](https://higgsfield.ai/happy-wan))
shows showcase clips without prompts, and community/explore pages are not reachable without login.
Closest substitutes used instead:

1. Oakgen HappyWan prompt guide ([oakgen.ai](https://oakgen.ai/blog/happywan-prompt-guide)) - five realistic examples
   (street-battle bystander footage, fox in snow, ceramic grinder turntable, overhead egg frying, plus one stylised).
   Only the first has a public clip (creator claim); Oakgen says it ran none itself.
2. Runware HappyWan prompting guide ([runware.ai](https://runware.ai/docs/models/alibaba-happywan/guides/prompting.md)) - Alibaba-side layer order and examples.
3. Higgsfield blog "AI video look real 2026" ([higgsfield.ai](https://higgsfield.ai/blog/ai-video-look-real-2026)).

HappyWan facts from Higgsfield: 2-45 s per generation, up to 1080p, many aspects, up to 50 image /
10 video / 10 audio references, native dialogue and SFX.

Common thread across the five examples: a **physical camera position** (low hide, table height, overhead),
**one named light source**, **a cause for every movement**, and **a sound tied to a visible action**.

## Snippets by category (paraphrased or under 10 words; adapt, do not paste blindly)

### Camera
- "handheld, eye-level, small organic reframes" (H)
- "locked-off at table height" (O3)
- "long telephoto from a low hide" (O2)
- "starts low, then cranes up slowly" - give every move a start and an end (R)
- "single continuous shot, no cuts" (R, K)
- "barely perceptible drift-in over the full shot" (H)
- "every camera jolt has a physical cause" (O1)

### Light
- "low golden morning sun through the window is the only light" (H)
- "soft window light from the left" (O3)
- "overcast, flat grey daylight" (O1) - forgiving for faces and skin
- faint bounce fill so shadows keep detail (H)

### Texture
- visible skin pores, light sheen on cheekbones, no beauty filter (H)
- fine film grain, gentle highlight roll-off (H)
- shallow focus, background in soft bokeh (H)
- name the material: "matte ceramic", "pale oak table", "worn denim" (R, O3)

### Motion physics
- "the cup has real weight; small wrist corrections" (H)
- footsteps compress gravel / creak floorboards (H)
- "falling slabs, hanging dust" - debris obeys gravity and lingers (O1)
- hair and scarf react to wind direction stated once (own)

### Sound
- order: voice > action sounds > ambience (R)
- tie sound to action: "crack of the shells", "crunch of snow" (O2, O5)
- "quiet room tone" as the floor (O3)
- "no music, no subtitles" when music is added in edit (R)

### Identity lock (series)
- repeat the same wardrobe line word-for-word in every prompt (H)
- "same face, hair and clothes as reference image 1" (own, Veo assets / Kling element)

Key: H = Higgsfield realism blog, O1-O5 = Oakgen examples, R = Runware guide, K = Kling 3.0 guide
([kling.ai](https://kling.ai/quickstart/klingai-video-3-model-user-guide)).
