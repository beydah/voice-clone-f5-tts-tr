# Audio

## Sources (priority order)
1. **User's audio/music file** -> `motion_assets.py <file> --audio-only` -> `cues.files`.
2. **Code synthesis** (default) -> `motion_audio.py cues.json`.
3. **TTS (experimental)** -> `motion_tts.py` - only when the user explicitly asks for a voice-over;
   output is added to `cues.files` and the music is ducked automatically (`duck`).

## cues.json
```json
{"duration": 15, "bpm": 104, "mood": "upbeat",
 "sfx": [{"t": 0.15, "type": "pop"}, {"t": 3.0, "type": "whoosh"}, {"t": 7.0, "type": "rise"}, {"t": 7.0, "type": "hit"}],
 "files": [{"path": "assets/voice.wav", "t": 0.5, "gain": 1.0}],
 "duck": 0.35, "music_gain": 1.0, "sfx_gain": 1.0}
```
- mood: `upbeat` (kick + hat + chord), `calm` (pad), `cinematic` (pad + texture), `none`.
- SFX: whoosh, swoosh_down, hit, click, tick, pop, chime, rise (`rise` **ends** on its cue).
- Rules: at most 1 whoosh per scene cut; use hit/chime for emphasis (counter, CTA);
  keep SFX count at or below scene count x 2. The mix is normalized to -1 dBFS with a 0.4 s final fade.
- The video must be understandable muted (text carries the message, sound supports it).
