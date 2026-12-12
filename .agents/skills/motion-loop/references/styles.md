# Stiller

`spec.style` → `templates/scene.html` içindeki `[data-style]` token seti. Her stil şu
token'ları tanımlar: `--bg --card --line --ink --ink2 --mute --accent --accent2 --warn
--font --mono --display --radius`. Yeni stil eklerken aynı token'ları tanımla.

| # | style | Görünüm | Hareket | Uygun | Risk |
|---|---|---|---|---|---|
| 01 | `ilkay` **(varsayılan)** | Geist + Geist Mono, açık tema #f9fafb, beyaz kart, #e5e7eb çizgi, 10px köşe, mono büyük harf eyebrow, rozet | rise/fade, kısa stagger, sayaç, çizgi çizimi | Rapor, ürün, eğitim, kurumsal duyuru | Fazla sade → kanca güçlü olmalı |
| 02 | `editorial` | Krem kağıt, Instrument Serif başlık, ince kural çizgileri, turuncu vurgu | Yavaş wipe, büyük tek sayı, gerçek ölçek karşılaştırma | Veri hikâyesi, haber, araştırma | Yavaş tempo kısa formatta sıkabilir |
| 03 | `kinetic` | Siyah zemin, neon lime vurgu, dev tipografi, köşesiz | Hızlı pop/scale, kelime kelime, ritme kilitli kesme | TikTok/Reels kancası, kampanya, duyuru | Okunabilirlik: kelime başı ≥0.3 sn |
| 04 | `cinematic` | Lacivert zemin + radyal ışık, serif başlık, altın ikinci vurgu | Blur-in, yavaş Ken Burns, uzun geçiş | Marka filmi, premium, yurtdışı/seyahat | Karanlıkta düşük kontrast metin |
| 05 | `playful` | Sıcak krem, kalın siyah kontur, yuvarlak köşe, mercan/mavi | back/spring easing, pop, zıplama | Öğrenci, yaz okulu, sosyal içerik | Kurumsal konularda ciddiyet kaybı |

## Konuya göre özel stil
Konu başka bir dil istiyorsa (ör. blueprint, risograph, VHS, 8-bit, harita) yeni bir
`[data-style="x"]` bloğu `scenes.html` başındaki `<style>` içinde tanımlanabilir.
Kurallar: paleti stilin gerçek kaynağından türet, en fazla 2 font ailesi, bir vurgu
rengi baskın, kontrast ≥ 4.5:1 metin için. Stil çarpıştırma (2 stil) yalnız bir
ana stil + bir doku katmanı olarak.

## Marka
Ürün markası istenirse `references/brand.md`'deki token'ları stilin üstüne yaz
(`[data-style="ilkay"]{--accent:#...}`), logo SVG'sini `assets/` altına koy.
