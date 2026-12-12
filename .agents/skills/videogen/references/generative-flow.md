# Generative flow (`/videogen -generative`)

## 1. Questions (AskUserQuestion, 4 + 1)

Call 1 (4 questions), call 2 (question 5). First option of each = recommended default, labelled "(Recommended)".

| # | Header | Question | Options (first = default) |
|---|---|---|---|
| 1 | Format | Goal, platform, length, aspect? | Reels 15-20 s 9:16 awareness / TikTok 20-30 s 9:16 / YouTube 16:9 30 s / Other |
| 2 | Model | Which model(s)? | Both Veo 3.1 + Kling 3.0 / Veo 3.1 only / Kling 3.0 only |
| 3 | Character | Character setup? | New character, series (sheet first) / I have a reference image / One-off, no recurring character |
| 4 | Audio | Voice and sound? | Turkish VO in edit + model ambience / Turkish dialogue on camera (lip-sync risk) / Music only, no voice |
| 5 | Style | Realism and avoid list? | Documentary realism, handheld daylight; avoid text/logos/hands issues / Polished commercial / Stylised (animation) |

Save answers to `00_cevaplar.md`: one row per question, `answer`, `default accepted: yes/no`.

## 2. Files

**01_senaryo.md** - logline; arc (hook 0-2 s / build / payoff / CTA) with timestamps; Turkish VO
or dialogue per beat (3 words/s max); on-screen text list (added in edit, never generated).

**02_sahneleme.md** - `Theme lock` line (palette, light, lens family, grain, motion language);
scene table: `id | start-end | duration | shot size | camera move | lens | light | transition | details law`
(details law = environmental pressure / body micro-action / sound anchor). Split rule: each
scene <= the smallest max duration of the chosen models (Veo 8 s); Veo durations snap to 4/6/8;
a scene using Veo reference images must be 8 s. Chain scenes with last-frame -> first-frame.

**03_referans-gorsel-promptlari.md** - character sheet (front, side, back, 3/4 close-up on neutral
grey, same wardrobe); location plate; key props. One prompt per target: Nano Banana (natural
sentence, edit-friendly), Midjourney (`--ar 9:16 --style raw`, `--cref` for later shots), Firefly
(content type photo, structure reference). Note which image goes to Veo assets (max 3) and to the Kling element (2-4).

**04_video-promptlari.md** - per scene one `videoprompt` block per model (format in SKILL.md),
following `prompt-patterns.md`. Then run `scripts/prompt_pack.py`.

**05_revize-promptlari.md** - symptom -> cause -> fix prompt pattern, at least: face drift, hands/fingers,
lip sync, light jump between shots, garbled text, over-motion / jelly camera. Fixes change one layer only.

## 3. Delivery

Report: folder path, scene table, which images to make first, `prompt_pack.py` status, risks
(Turkish speech, minors/likeness, brand text) and the edit plan (VO, captions, end card via code mode or `video-edit`).
