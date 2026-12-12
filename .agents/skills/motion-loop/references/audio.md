# Ses

## Kaynaklar (öncelik sırası)
1. **Kullanıcının ses/müzik dosyası** → `motion_assets.py <dosya> --audio-only` → `cues.files`.
2. **Kodla sentez** (varsayılan) → `motion_audio.py cues.json`.
3. **TTS (deneysel)** → `motion_tts.py` — yalnız kullanıcı açıkça seslendirme isterse;
   çıktı `cues.files`'a eklenir, müzik otomatik kısılır (`duck`).

## cues.json
```json
{"duration": 15, "bpm": 104, "mood": "upbeat",
 "sfx": [{"t": 0.15, "type": "pop"}, {"t": 3.0, "type": "whoosh"}, {"t": 7.0, "type": "rise"}, {"t": 7.0, "type": "hit"}],
 "files": [{"path": "assets/voice.wav", "t": 0.5, "gain": 1.0}],
 "duck": 0.35, "music_gain": 1.0, "sfx_gain": 1.0}
```
- mood: `upbeat` (kick + hat + akor), `calm` (pad), `cinematic` (pad + doku), `none`.
- SFX: whoosh, swoosh_down, hit, click, tick, pop, chime, rise (rise cue'da **biter**).
- Kural: her sahne kesiminde en fazla 1 whoosh; vurgu (sayaç, CTA) için hit/chime;
  SFX sayısı ≈ sahne sayısı × 2'yi geçmesin. Mix −1 dBFS'e normalize edilir, son 0.4 sn fade.
- Sessiz platform izlemesi için video sessiz de anlaşılır olmalı (metin taşır, ses destekler).
