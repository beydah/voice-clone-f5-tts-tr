# motion-loop akışı

## Roller
- **Yönetmen** (sen): brief → storyboard → sahne kodu → render.
- **Hakem**: `contact.png` + `motion_check` çıktısı → rubrik puanı (eşik ≥80).
  Görsel yorumu bir alt-ajana verebilirsin; görseli değil, metin raporu iste.

## Proje klasörü
```
outputs/2026-11-05_bilimevi-dil-okulu-reel/
  spec.json     {"format":"reel","duration":15,"fps":30,"style":"ilkay","audio":"audio.wav","out":"out.mp4"}
  scenes.html   <section class="scene" data-start data-end> blokları
  extra.js      opsiyonel: window.SCENE_UPDATE = (scene, localT, t) => {...}
  cues.json     ses planı
  assets/       görsel, webm klip, svg
  preview/      önizleme kareleri (git dışı)
  out.mp4, contact.png (git dışı)
```

## Sahne sözleşmesi (templates/scene.html)
- `.scene[data-start][data-end]` — saniye. `data-in` / `data-out` sahne geçiş süresi (opaklık).
- Çocuklar: `data-anim` = fade | rise | drop | left | right | scale | pop | blur | wipe | type | count | draw
  - `data-at` (sahneye göre sn), `data-dur`, `data-ease` = out | inout | back | spring | expo | linear
  - `data-exit-at`, `data-exit-dur` çıkış.
  - `count`: `data-to`, `data-from`, `data-dec`, `data-suffix`.
  - `draw`: SVG path/line/circle çizgiyle çizilir.
- `[data-kb=".08"]` görselde yavaş zoom (Ken Burns).
- `<video data-src="assets/x.webm" data-offset="2" loop>` kareye kilitli oynar.
- Sınıflar: `.safe` (güvenli alan), `.eyebrow .h1 .h2 .body .big .card .pill .accent .media`.
- Ölçü birimi `var(--u)` = kısa kenarın %1'i; dikey formatta tip ölçeği otomatik büyür.
- Özel animasyon: `extra.js` içinde `SCENE_UPDATE` — yalnız `t`'ye bağlı, deterministik yaz
  (`Math.random` yok, `Date.now` yok, CSS transition/animation yok; hepsi `t`'den hesaplanır).

## Adımlar
1. Brief → 2. storyboard tablosu (sahne, sn aralığı, mesaj, görsel, ses); mevcut
   kullanıcı talimatları ve yetkisi doğrultusunda ilerle → 3. stil → 4. varlık → 5. ses → 6. kod →
   7. önizleme (yarı ölçek, 6 kare) → 8. render + check → 9. hakem → 10. teslim.

## Hakem turu
- `motion_check` `status: fail` ise önce teknik sorunu düzelt (puanlama yok).
- Rubrik < 80: en düşük boyutun **tek** kök nedenini düzelt; aynı turda her şeyi değiştirme.
- 3 turda 80'e ulaşmazsa en iyi sürümü teslim et ve eksikleri açıkça yaz.

## Süre esnekliği
`spec.duration` ve `cues.duration` aynı olmalı. Süre değişirse sahne sınırlarını
storyboard oranlarıyla yeniden ölçekle (formats.md şablonları), ses planını da kaydır.
