# Prompt patterns (Veo 3.1, Kling 3.0)

Write prompts in **English** (both models), one paragraph per shot, 60-120 words, plain sentences.
Paste the scene's `Theme lock` line from `02_sahneleme.md` into every prompt unchanged.
Dialogue and voice text may be Turkish inside quotes, but see the speech-language warning in model-limits.md.

**Banned vague words** (they render nothing): cinematic, epic, stunning, dynamic camera, high quality,
ultra realistic, 8k, masterpiece. Replace each with a visible fact (lens, light source, material, motion cause).

## Veo 3.1 template

Order: camera -> subject -> action -> context -> style/light -> audio. (Negative goes in the `negative` field.)

```
[Shot size + camera position + move with start/end], [lens mm, focus].
[Subject: age, look, wardrobe - identical wording every shot; "as in reference image N" if refs].
[Action in order, with a physical cause; 1-2 beats per 8 s].
[Place + time of day].
[Light: one named source + direction; texture: grain, skin detail]. [Theme lock].
Audio: [voice line or "no dialogue"], [action foley], [ambience]. No music, no subtitles.
```

Veo notes: 4/6/8 s only; reference images force 8 s; use first/last frame to chain shots
(last frame of sN = first frame of sN+1); keep negatives under 500 chars, as nouns ("subtitles", "extra fingers"), not "no ...".

## Kling 3.0 template

Order (Kling guide): scene -> camera -> action and dialogue. Multi-shot uses labelled shots with timestamps.

```
[Scene: place, time, light source, Theme lock].
Shot 1 (0-4s): [shot size], [camera move]. [Subject as Element 1] [action].
Shot 2 (4-8s): [shot size], [camera move]. [action]. [Speaker (tone, language)]: "line".
Audio: [foley], [ambience]. One continuous long take | hard cut between shots.
```

Kling notes: 3-15 s; bind a recurring character as an Element (2-4 images: front, 3/4, side, full body)
and do not re-describe the voice if the element has one; prompt <= 2500 chars.

## Field checklist (both)

| Field | Ask yourself |
|---|---|
| subject | Would two prompts produce the same person? (same wording, same ref) |
| action | Does each movement have a cause and a weight? |
| camera | Start and end of the move? Handheld or locked? |
| lens | mm or "wide/tele"; focus target |
| light | One named source, direction, time |
| style | Theme lock pasted? Banned words removed? |
| audio | Voice > foley > ambience; "no music, no subtitles" if added in edit |
| negative | Short noun list: on-screen text, subtitles, logos, extra fingers, warped face, flicker |
