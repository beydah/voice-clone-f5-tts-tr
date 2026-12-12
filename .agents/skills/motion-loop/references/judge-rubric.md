# Hakem rubriği (eşik ≥80 / 100)

Girdi: `contact.png` (8-12 kare), `motion_check` JSON, storyboard, brief.
Önce `motion_check.status == ok` olmalı; değilse puanlama yapma, teknik sorunu düzelt.

| Boyut | Puan | Ne bakılır |
|---|---|---|
| HOOK | 20 | İlk 1 sn hareket + net vaat; ilk kare boş değil (veya 0.3 sn içinde doluyor) |
| READ | 20 | Metin güvenli alanda, telefonda okunur (dikeyde gövde ≥ 40 px), kontrast, okuma süresi yeterli |
| MOTION | 20 | Hareket işlevsel, okuma sırası doğru, stagger/easing tutarlı, 1/3 kuralı |
| DESIGN | 20 | Stil token'larına sadakat, hizalama, boşluk dengesi (ekranın ≥ %50'si boş değil), tek kahraman öğe |
| STORY+SOUND | 20 | Mesaj → kanıt → CTA akışı; ses kesimlere kilitli, aşırı değil; marka/CTA doğru |

Çıktı formatı:
```
| Boyut | Puan | Kanıt (kare no) | Düzeltme |
| HOOK | 17/20 | f1-f2 başlık 0.4 sn'de geliyor | ... |
Toplam: 84 → GEÇTİ
```
Yaygın düşük puan nedenleri: dikeyde küçük yazı, sahnenin alt yarısı boş, kanca geç,
CTA'da birden fazla mesaj, karanlık stilde soluk metin, çok fazla SFX.
