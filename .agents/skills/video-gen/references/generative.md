# Generative mode reference

Read on every `/video-gen -generative` run: file chain, prompt templates, realism vocabulary.
Model numbers live in `model-limits.md` / `model-limits.json`.

## 1. File chain (`outputs/<YYYY-MM-DD>_<slug>/`)

| File | Content |
|---|---|
| `00_answers.md` | The 5 intake answers; one row each with `default accepted: yes/no` |
| `01_script.md` | Logline; arc hook (0-2 s) / build / payoff / CTA with timestamps; VO or dialogue per beat (<= 3 words/s); on-screen text list (added in edit, never generated) |
| `02_staging.md` | `Theme lock` line (palette, light, lens family, grain, motion language); table `id, start-end, duration, shot size, camera move, lens, light, transition, details law` |
| `03_reference-image-prompts.md` | Character sheet (front, side, back, 3/4 close-up on neutral grey, same wardrobe), location plate, key props; one prompt per image model; note which images feed Veo assets (max 3) or a Kling element (2-4) |
| `04_video-prompts.md` | Per scene one `videoprompt` block per target model (format in SKILL.md); validate with `scripts/prompt_pack.py` |
| `05_revision-prompts.md` | symptom -> cause -> fix prompt: face drift, hands/fingers, lip sync, light jump between shots, garbled text, jelly camera. A fix changes one layer only |

Rules for `02_staging.md`:
- Each scene <= the smallest max duration of the chosen models; Veo snaps to 4/6/8 s and must be 8 s with reference images.
- Chain shots: last frame of sN = first frame of sN+1.
- **Details law** per scene: one environmental pressure, one body micro-action, one sound anchor.
- **Three jobs:** every shot changes emotion, advances action or raises pressure; otherwise cut it.

## 2. Prompt rules (all models)
- English, one paragraph per shot, 60-120 words, plain sentences. Paste the `Theme lock` line unchanged.
- **Banned vague words:** cinematic, epic, stunning, dynamic camera, high quality, ultra realistic, 8k,
  masterpiece. Replace each with a visible fact (lens, light source, material, cause of motion).
- Negatives are short noun lists (`subtitles, on-screen text, logos, extra fingers, warped face, flicker`), not "no ...".
- Never ask the model for readable text; add text in code mode or editing.

### Veo template (camera -> subject -> action -> context -> style/light -> audio)
```
[Shot size + camera position + move with start/end], [lens mm, focus].
[Subject: age, look, wardrobe - identical wording every shot; "as in reference image N" if refs].
[Action in order, with a physical cause; 1-2 beats per 8 s]. [Place + time of day].
[Light: one named source + direction; texture: grain, skin detail]. [Theme lock].
Audio: [voice line or "no dialogue"], [action foley], [ambience]. No music, no subtitles.
```

### Kling template (scene -> camera -> action and dialogue; labelled shots)
```
[Scene: place, time, light source, Theme lock].
Shot 1 (0-4s): [shot size], [camera move]. [Subject as Element 1] [action].
Shot 2 (4-8s): [shot size], [camera move]. [action]. [Speaker (tone, language)]: "line".
Audio: [foley], [ambience]. One continuous long take | hard cut between shots.
```
Bind a recurring character as an Element (2-4 images: front, 3/4, side, full body); do not re-describe its voice.

### Field checklist
| Field | Ask yourself |
|---|---|
| subject | Would two prompts produce the same person? Same wording, same reference |
| action | Does each movement have a cause and a weight? |
| camera | Start and end of the move? Handheld or locked? |
| light | One named source, direction, time of day |
| audio | Voice > foley > ambience; "no music, no subtitles" if added in edit |

## 3. Realism vocabulary (adapt, do not paste blindly)
- **Camera:** handheld eye-level with small organic reframes; locked-off at table height; long telephoto
  from a low hide; "starts low, then cranes up slowly"; single continuous shot; every jolt has a physical cause.
- **Light:** low morning sun through a window as the only source; soft window light from the left;
  overcast flat daylight (forgiving for skin); faint bounce fill so shadows keep detail.
- **Texture:** visible skin pores, no beauty filter; fine film grain, gentle highlight roll-off; shallow focus;
  name materials ("matte ceramic", "pale oak table", "worn denim").
- **Physics:** objects have weight (small wrist corrections); footsteps compress gravel; dust hangs and falls;
  hair and fabric follow one stated wind direction.
- **Sound:** tie each sound to a visible action; quiet room tone as the floor.
- **Identity lock:** repeat the wardrobe line word for word; "same face, hair and clothes as reference image 1".

## 4. Speech in languages the model does not support
If the dialogue language is not in the model's `speech_languages` (see `model-limits.md`), do not leave
speech to the model: generate ambience only, then add a TTS or recorded voice-over in edit (`video-edit`
skill), or use a lip-sync tool that accepts an uploaded audio file. `prompt_pack.py` warns on this.

## 5. Delivery report
Folder path, scene table, which reference images to make first, `prompt_pack.py` status, risks (speech
language, minors/likeness, brand text) and the edit plan (VO, captions, end card via code mode or `video-edit`).

Ideas adapted (own words) from public skills and guides: shared theme layer and hook-build-payoff-CTA arc,
dramaturgy before syntax with a details law, character sheet before video, camera-first Veo order,
Kling's labelled multi-shot format, and realism guides stressing one light source and cause-driven motion.
