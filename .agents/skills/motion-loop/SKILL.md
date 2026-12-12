---
name: motion-loop
description: Create and review short-form motion graphics for reels, social videos and animated explainers using the target project's visual identity and output rules.
version: 1
---

# motion-loop — motion graphics workflow

Kod ile kısa video üretir: **sahne = HTML**, **zaman = `window.__seek(t)`**,
**render = Playwright kareleri → gömülü ffmpeg (imageio-ffmpeg)**, **ses = numpy**.
Gerçekçi insan/çekim üretmez; tipografi, grafik, SVG, görsel ve hazır video
klipleriyle çalışır.

## Target instructions and brand

Read the nearest `AGENTS.md`, `README.md` and the target's existing brand or
design guide. A project-local skill takes precedence when it adds project rules.
Never copy or install this package into the target repository. Use the
`ilkay` style only for personal Self artifacts or when the user selects it;
never apply it over an established product brand.

## Gereksinimler

Python 3 + `playwright` (Chromium kurulu) + `imageio-ffmpeg` + `numpy` + `pillow`.
Kontrol: `python scripts/motion_render.py --list-formats --json`.

## Döngü (özet) — tam akış: [references/flow.md](references/flow.md)

1. **Brief** — platform/format, süre (sn), amaç, hedef kitle, stil, marka, ses,
   kullanılacak görsel/video. Kullanıcının belirttiği değerleri kullan; eksik
   ve sonucu etkileyen değerleri makul varsayımlarla belirle veya gerekirse sor.
2. **Storyboard** — süreyi sahnelere böl ([references/formats.md](references/formats.md)
   süre şablonları). İlk 1 sn kanca, son 2-3 sn CTA.
3. **Stil** — choose from [references/styles.md](references/styles.md) or use
   the target's documented brand. Ask when a material visual direction is
   missing; do not silently apply a personal style to a product.
4. **Varlıklar** — `scripts/motion_assets.py` ile görsel/video al (videolar webm'e
   çevrilir). İndirme ve yayın için mevcut kullanıcı yetkisini ve hedefin
   kurallarını uygula; daha önce verilmiş yetkiyi tekrar isteme. SVG'yi elle yaz.
5. **Ses** — `cues.json` → `scripts/motion_audio.py` (müzik altlığı + sahne
   kesimlerine kilitli SFX). Dış ses dosyası `files` ile miks edilir.
   TTS (`scripts/motion_tts.py`) **deneysel; kullanıcı açıkça istemedikçe kullanma.**
   Ayrıntı: [references/audio.md](references/audio.md).
6. **Yaz** — proje klasörü: `spec.json`, `scenes.html`, (opsiyonel) `extra.js`,
   `cues.json`, `assets/`. Şablon sözleşmesi: `templates/scene.html` başı;
   örnekler: `examples/`.
7. **Önizle** — `motion_render.py <proje> --preview-frames 6 --scale 0.5`.
8. **Render** — `motion_render.py <proje>`; sonra `motion_check.py <proje>`.
9. **Hakem** — `contact.png` ve kontrol çıktısını
   [references/judge-rubric.md](references/judge-rubric.md) ile puanla. **<80 ise**
   en düşük boyutu düzelt, 7-9'u tekrarla (en fazla 3 tur). Görsel inceleme bir
   alt-ajana, yalnız oturumda delegasyon yetkisi varsa devredilebilir.
10. **Teslim** — MP4 yolu, süre, format, puan tablosu, kalan riskler.

## Kurallar

- Hareket işlevsel olmalı: her animasyon bir bilgiyi ortaya çıkarır
  ([references/motion-rules.md](references/motion-rules.md)).
- Metin platform güvenli alanının içinde (`.safe`); okuma süresi: 3 kelime/sn.
- Telif: yalnız kullanıcının dosyaları, lisansı uygun içerik veya kodla üretilen
  ses/görsel. Gerçek kişi/marka taklidi yok.
- Kullanıcının belirttiği hedefi veya hedef deponun belgelenmiş ve yok sayılan
  çıktı alanını kullan; kurulu skill paketine yazma. Kare, wav ve mp4 dosyalarını
  özel içerik olarak koru; Git'e eklemek ayrı yetki gerektirir.

## Araçlar (hepsi `--json`, zorunlu `status`)

| Araç | İş |
| --- | --- |
| `scripts/motion_render.py` | HTML → kare → MP4, ses miks, önizleme kareleri, format listesi |
| `scripts/motion_audio.py` | numpy müzik altlığı + SFX + dış wav miks, ducking |
| `scripts/motion_assets.py` | yerel/URL görsel-video-ses al; video → VP9 webm, kırpma |
| `scripts/motion_check.py` | çözünürlük/süre/fps/ses doğrulama + kontak sayfası |
| `scripts/motion_tts.py` | Windows TTS (deneysel, yalnız istenirse) |

Test: `python -m pytest tests -m static` (sözleşme + 1 sn render duman testi).
