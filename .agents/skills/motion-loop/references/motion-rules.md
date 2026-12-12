# Hareket kuralları

## Süre token'ları (saniye)
| Token | Değer | Kullanım |
|---|---|---|
| micro | 0.15–0.25 | rozet, tık, pop |
| short | 0.4–0.6 | metin girişi (rise/fade) |
| medium | 0.7–1.0 | kart, medya, çizgi çizimi |
| long | 1.2–1.6 | sayaç, büyük geçiş, blur-in |
| scene-in/out | 0.2–0.35 | sahne opaklık geçişi |

## Easing
- `out` (cubic) — varsayılan giriş. `inout` — yer değiştirme/çıkış.
- `back` / `spring` — yalnız playful/kinetic veya tek vurgu öğesi.
- `expo` — sayaç. `linear` — yalnız ilerleme çubuğu/zaman.

## Koreografi
- Okuma sırası = giriş sırası: eyebrow → başlık → görsel → detay → CTA.
- Stagger 0.08–0.15 sn; bir sahnede en fazla 5 ayrı giriş.
- 1/3 kuralı: ekranda aynı anda en fazla 1 ana hareket + 2 ikincil.
- Her sahnede bir "kahraman" öğe (en büyük, en geç ve en güçlü hareket).
- Metin ekranda kalma süresi ≥ kelime sayısı / 3 sn (+0.5 sn).
- İlk 1 sn: hareket + net vaat (kanca). Son 2-3 sn: CTA tek mesaj, durağan okunur.
- Kesme noktaları ses vuruşlarına (bpm) denk gelsin: `60/bpm` katları.

## Determinizm
Her şey `t`'den hesaplanır: CSS animation/transition, `Math.random`, `Date.now`,
`setInterval` yok. Rastgelelik gerekiyorsa `t` veya indeks tabanlı sabit tohum.
