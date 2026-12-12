# Ideas adopted from other video-gen skills (read 2026-12-10)

Short notes in our own words; nothing copied. What we took is marked **Adopted**.

| Skill | Core idea | Adopted into videogen |
|---|---|---|
| aicontentskills/ai-video-storyboard-skill ([GitHub](https://github.com/aicontentskills/ai-video-storyboard-skill)) | One shared "theme layer" (palette, light, lens, film look, motion language) that every shot inherits; hook-build-payoff-CTA arc; per-shot audio line; 40-80 word prompts; post-production checklist | **Adopted:** a `Theme lock` paragraph at the top of `02_sahneleme.md` that is pasted into every prompt; arc labels in `01_senaryo.md`; prompt length target 60-120 words |
| smixs/visual-skills, `video` ([GitHub](https://github.com/smixs/visual-skills)) | Dramaturgy before syntax; every shot must change emotion, advance action or raise pressure; per-shot "details law" (one environmental pressure, one body micro-action, one sound anchor); ban vague words like "cinematic", "epic" | **Adopted:** the three-jobs rule (SKILL.md rules), the details law as a checklist line per scene in `02_sahneleme.md`, banned-word list in `prompt-patterns.md` |
| H4pplness/storyboard-skill ([GitHub](https://github.com/H4pplness/storyboard-skill)) | Character reference sheet before video; storyboard poster; short interview before generating | **Adopted:** `03_referans-gorsel-promptlari.md` always starts with a front/side/back character sheet; the 5-question interview |
| veo3-prompter (Smithery, [skills.sh](https://skills.sh/smithery/ai/veo3-prompter)) | Formula: cinematography + subject + action + context + style and audio | **Adopted:** Veo template order in `prompt-patterns.md` (camera first, audio last) |
| Kling prompt skills: maciejdzierzek/kling-ai-prompt-generator ([GitHub](https://github.com/maciejdzierzek/kling-ai-prompt-generator)), aedev-tools/kling-3-prompting-skill ([skills.sh](https://www.skills.sh/aedev-tools/kling-3-prompting-skill/kling-3-prompting)) | Ask clarifying questions first; "direction, not description" (tell the camera and actor what to do over time) | **Adopted:** Kling template uses `Shot 1 / Shot 2` with timestamps and speaker labels (also Kling's own guide) |

Also used: Kling's own 3.0 guide (scene -> camera -> action/dialogue order, speaker labels with tone,
"one continuous long take"), Runware's HappyWan guide (crew-order layers, sound loudest-to-quietest),
Higgsfield's realism blog (one named light source, weight and inertia, foley tied to action).
Links in `prompt-snippets.md`.
