# Sound design lessons (one promo case study, 6 rounds of owner feedback)

Feedback is paraphrased into English; the mapping from words to changes is what matters.

| Round | Owner said | Lesson |
|---|---|---|
| v1 stock upbeat (123 bpm) + 24 UI SFX | "the effects sound fake" | Few SFX; no cartoon pops/clicks; SFX quieter than music |
| v1 cinematic whoosh | "I don't like the transition sound" | Transitions = barely audible air, not trailer whooshes |
| v2 piano stock | "softer" | Advert beds should not fight on-screen text |
| v3 ambient stock | "sounds like sleep music" | Too soft loses the advert drive; keep a pulse |
| v4 code, D major, 107 bpm, plucks/saws | "the effects are good" | In-key bells + wooden tocks + air = natural SFX |
| v5 C major 90 bpm | "not 8-bit, make it full" | Bright raw saws/plucks/hats read as chiptune; use FM e-piano, lowpassed pad (<900 Hz), saturated sine bass, deep kick, soft snare, master lowpass ~9.5 kHz |
| v6 80 bpm, -23 LUFS | (accepted) | Quiet beds preferred: -21..-23 LUFS for web promo with no voice-over |

Defaults that came out of this: major key (C), I-V-vi-IV, 80 bpm, warm palette, sparse intro,
groove at first cut, breakdown before the logo, final chord + kick on the logo frame, music -3 dB vs SFX bus.

## Feedback -> change map
| Feedback word | Change one axis |
|---|---|
| fake, cartoonish, too much | fewer SFX, -3..-6 dB SFX bus, swap pops/clicks for tocks/bells |
| harsh, 8-bit, thin | lower pad cutoff, master lowpass 9-10 kHz, add sine/saturated bass |
| sleepy, flat | raise bpm 5-10, add kick/clap pulse from the first cut |
| busy, fights the text | drop melody, keep pad + bass, -2 dB music |
| too loud / too quiet | change `--lufs` only, nothing else |

Stock-library notes: free libraries (e.g. Mixkit, Pixabay) differ on attribution, resale and Content ID;
check each track's licence page. Code-made audio avoids the question.
