# Generative mode reference

Read on every `/video-gen -generative` run: file chain, prompt templates, realism vocabulary.
Model numbers live in section 6 below and in `model-limits.json` (machine copy).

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
If the dialogue language is not in the model's `speech_languages` (see section 6), do not leave
speech to the model: generate ambience only, then add a TTS or recorded voice-over in edit (video-gen edit mode), or use a lip-sync tool that accepts an uploaded audio file. `prompt_pack.py` warns on this.

## 5. Delivery report
Folder path, scene table, which reference images to make first, `prompt_pack.py` status, risks (speech
language, minors/likeness, brand text) and the edit plan (VO, captions, end card via code mode or edit mode).

Ideas adapted (own words) from public skills and guides: shared theme layer and hook-build-payoff-CTA arc,
dramaturgy before syntax with a details law, character sheet before video, camera-first Veo order,
Kling's labelled multi-shot format, and realism guides stressing one light source and cause-driven motion.

## 6. Model limits

Machine-readable copy: `model-limits.json` (read by `scripts/prompt_pack.py`).
Re-check before a large production; these models change every few months.

| Limit | Veo 3.1 (`veo-3.1-generate-001`) | Kling 3.0 (`kling-v3`) |
|---|---|---|
| Clip length | 4 / 6 / 8 s; **8 s only** with reference images [V1][V2] | 3-15 s, free choice [K1] |
| Resolution | out 720p, 1080p, 4K (Fast: no 4K) [V1] | 720p, 1080p [K1]; 4K variant on third-party hosts [K3] |
| Aspect | 9:16, 16:9 [V1] | 16:9, 9:16, 1:1 (host UIs; official guide silent) [K3] |
| FPS | 24 [V1] | not published |
| Reference images | up to **3** subject images of one person/character/product [V2] | Elements: **2-4 images per element**; multi-character (3+) coreference [K1][K2] |
| Start / end frame | yes (first + last frame) [V1] | yes (start & end frame to video) [K1] |
| Extension | yes [V1] | multi-shot in one generation (custom shot count/durations) [K1] |
| Prompt length | not published for 3.1; we cap at **3000 chars** (older Veo docs: 1024 tokens) | **2500 chars** (Replicate, Picsart, Novita hosts) [K3] |
| Negative prompt | yes, `negativePrompt`; 500 chars on GMI host [V2][V3] | yes, `negative_prompt`, 2500 chars [K3] |
| Native audio | yes (sound + dialogue); audio input no [V1] | yes; speech in zh, en, ja, ko, es; **other languages translated into English** [K1] |
| Prompt language | English only [V1] | English recommended |
| Videos/request | up to 4 [V1] | - |

### Conflicts and dates

- **Gemini API vs Vertex:** the Veo 3.1 *preview* IDs (`veo-3.1-generate-preview`, `-fast-`, `-lite-`)
  were shut down in the Gemini API on 2026-10-22; Google AI Studio now points to Gemini Omni Flash
  (3-15 s, native audio, reference images). The GA `-001` models stay on Vertex AI / Gemini Enterprise
  Agent Platform, us-central1, retirement "May 4, 2027 or later" [V1][G1]. If the user only has Gemini
  API access, plan with Omni Flash limits (3-15 s) and treat Veo blocks as Omni-compatible.
- **Veo reference count:** Google says 3; aggregator Runware lists 1-32. We use Google's 3.
- **Kling resolution:** Kling's guide says 1080p/720p; press and Artlist report 4K/2K for 3.0. We validate against 1080p.
- **Kling prompt/negative limits** come from API hosts, not Kling's own docs; Kling's developer docs did not publish a number we could reach.
- **Turkish speech:** neither model lists Turkish. Kling explicitly translates unsupported languages to
  English. Default plan for any unsupported language: voice-over added in edit, model makes ambience only; any on-camera
  Turkish line is a short phrase with revision budget for lip sync.

### Sources

- [V1] Google Cloud, Veo 3.1 Generate model page: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/veo/3-1-generate
- [V2] Google Cloud, Use reference images: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/video/use-reference-images-to-guide-video-generation
- [V3] GMI Cloud Veo 3.1 quickstart (negative prompt 500 chars): https://docs.gmicloud.ai/model-quickstarts/video/veo-3-1-generate-001
- [G1] Google AI Studio video docs (preview shutdown): https://aistudio.google.com/docs/video
- [K1] Kling, VIDEO 3.0 user guide: https://kling.ai/quickstart/klingai-video-3-model-user-guide
- [K2] Kling blog, VIDEO 3.0 features: https://kling.ai/blog/kling-video-3-0-ai-director-features-guide
- [K3] Host API pages: https://replicate.com/kwaivgi/kling-v3-video , https://picsart.com/api-platform/models/kling-v3/advanced , https://novita.ai/docs/api-reference/model-apis-kling-v3.0-pro-t2v , https://help.artlist.io/hc/en-us/articles/33829664754077-Kling-3-0

### Kling 4.0 and Seedance 2.5 (added 2026-12-10)

| Limit | Kling 4.0 | Seedance 2.5 |
|---|---|---|
| Clip length | 3-30 s, whole seconds [K4] | 4-30 s [S1] |
| Resolution | 720p, 1080p; 4K only on some aggregators (not verified) [K4] | **720p validated**; sources conflict: API 480p/720p, some pages 1080p/4K [S1] |
| References | 15 assets total: max **10 images**, 5 videos (<= 30 s total), audio profile, elements [K4] | 30 images + 10 videos (<= 30 s total) + 10 audios (<= 30 s total), 50 total [S1] |
| Prompt length | max 8000 **tokens** (estimated here as 4 chars/token, warn only; `limit_unit: tokens`); multi-shot: **512 chars per shot** [K4] | no published limit found (null) |
| Dialogue | native audio; zh, en, ja, ko, es | dialogue in double quotes; en, zh, ja, ko, es, fr, de, pt, ru, ar [S2] |
| Turkish speech | not listed | not listed |

`prompt_pack.py` extras: optional keys `shots:` (one shot per line, Kling 4.0 512-char cap), `dialogue:` and
`dialogue_lang:`. Turkish dialogue (`dialogue_lang: tr` or the characters g-breve, u-umlaut, s-cedilla, dotless i, o-umlaut, c-cedilla in `dialogue`) on a model with
`turkish_speech: false` gives a **warning** (status stays `ok`). Seedance 2.0 speech list is kept under
`speech_only_models` in the JSON (its other limits are not verified). Every model carries `speech_languages`
and `turkish_speech`.

### Speech languages (Turkish as the worked example)

No model lists official Turkish speech (Veo 3.1 English-centric, Kling 3.0/4.0 zh/en/ja/ko/es, Seedance 2.0/2.5
without Turkish). Do not leave Turkish speech to the model. Recommended path: generate Turkish TTS (for example
Gemini 3.1 Flash TTS, 70+ languages, or ElevenLabs), then Kling Lip Sync (accepts an uploaded audio file) [K5],
or keep the clip as ambience and add the voice-over in edit (video-gen edit mode).
Cross-model audio comparison: [V4]. December 2026.

- [K4] Kling 4.0 usage guide: https://kling.ai/document-api/api/usage-guide/kling-4-0
- [K5] Kling lip-sync and native audio guide: https://kling.ai/blog/kling-video-3-omni-native-lip-sync-audio-guide
- [S1] Seedance 2.5 (limits vary by host, conflicts noted above)
- [S2] Seedance 2.5 languages: https://runware.ai/docs/models/bytedance-seedance-2-5/guides/multilingual
- [V4] Native audio comparison: https://www.atlascloud.ai/blog/guides/ai-video-models-native-audio-compared
