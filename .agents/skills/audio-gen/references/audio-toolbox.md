# Audio toolbox: music and SFX in code (researched 2026-12-10)

Reference for `video-gen`'s `motion_audio.py` work and for richer hand-written mixes. Everything below
is either an installable library or a pattern; nothing is downloaded at render time.

## 5 skills worth borrowing from
| Skill | Idea taken |
|---|---|
| audiocraft-audio-generation (Orchestra-Research / NousResearch hermes-agent) | MusicGen text-to-music + AudioGen SFX; good when a GPU is available, too heavy for CPU-only runs |
| code-to-music (cam10001110101/claude-skills-base) | compose with music21: chords/progressions as data, render via synth |
| generating-sounds-with-ai (raphaelsalaja/skill) | UI sound rules: short, soft attack, key-matched, quieter than music |
| in-app-audio (horace4444/extend-my-claude-code) | UI/interaction SFX categories (tap, confirm, transition) |
| audiogen (zeveck/audiogen) | ElevenLabs music/SFX via API (paid key; ask before using) |

## 5 python tools
| Tool | Use |
|---|---|
| ffmpeg (imageio-ffmpeg) | mux, two-pass `loudnorm`, `ebur128` measurement |
| pyfxr | sfxr-style procedural game SFX (Cython, wheels for Win/Mac/Linux) |
| FluidSynth (pyfluidsynth) + a CC0/GPL soundfont | realistic instruments from MIDI |
| pyo | real-time DSP synthesis server, many generators |
| AudioCraft (MusicGen/AudioGen) | generative music/SFX when GPU present |

## 5 python libraries
| Library | Use |
|---|---|
| numpy + scipy.signal | oscillators, Karplus-Strong plucks, filtered-noise whooshes, envelopes |
| pedalboard (Spotify) | Reverb, Chorus, Compressor, Limiter, filters, VST3 hosting |
| pretty_midi / mido | write the arrangement as MIDI, render with FluidSynth |
| music21 | theory: scales, chord progressions, voice leading |
| pydub / soundfile | slicing, crossfades, file IO |

## Recipe for a promo/advert bed (no samples)
- Tempo chosen so scene cuts land on bar lines (bar = cut interval / n).
- I-V-vi-IV in a major key, pluck arpeggio (Karplus-Strong) + detuned saw pad (lowpass + chorus)
  + offbeat bass + soft four-on-floor kick, clap 2/4, hats.
- Intro sparse, groove at first cut, breakdown before the logo, final chord on the logo.
- SFX synthesized in key: bandpassed-noise whoosh, damped-sine "tock", sine-partial bell; 18-24 dB under music.
- Master: highpass 30 Hz, gentle compressor, limiter, loudnorm -16..-19 LUFS for web.
