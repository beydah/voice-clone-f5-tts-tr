# Formatlar ve süre şablonları

| spec.format | Boyut | Oran | Güvenli alan (sol/sağ/üst/alt) | Platform |
|---|---|---|---|---|
| reel | 1080×1920 | 9:16 | 7/12/11/20 % | Instagram Reels |
| tiktok | 1080×1920 | 9:16 | 7/14/9/22 % | TikTok (sağ ikon sütunu, alt açıklama) |
| shorts | 1080×1920 | 9:16 | 7/12/9/18 % | YouTube Shorts |
| story | 1080×1920 | 9:16 | 6/6/13/16 % | Instagram Story |
| feed45 | 1080×1350 | 4:5 | 6/6/6/8 % | Instagram akış |
| square | 1080×1080 | 1:1 | 6/6/6/8 % | Kare paylaşım |
| youtube | 1920×1080 | 16:9 | 6/6/8/12 % | YouTube yatay |
| youtube4k | 3840×2160 | 16:9 | 6/6/8/12 % | YouTube 4K (yavaş render) |

FPS: 30 varsayılan. Kağıt/piksel stilinde "on twos" hissi için `extra.js`'te `t`'yi
`Math.floor(t*12)/12` ile basamakla. Render süresi ≈ 3-4 × video süresi (1080p).

## Süre şablonları (sahne sınırı, saniye)
| Süre | Kanca | Gövde | CTA |
|---|---|---|---|
| 10 | 0–2.5 | 2.5–7.5 (1-2 sahne) | 7.5–10 |
| 15 | 0–3 | 3–11 (2 sahne) | 11–15 |
| 20 | 0–3 | 3–16 (3 sahne) | 16–20 |
| 25 | 0–3.5 | 3.5–21 (3-4 sahne) | 21–25 |
| 30 | 0–3.5 | 3.5–26 (4 sahne) | 26–30 |
Diğer süreler: kanca %15-20, CTA %15-20, gövde sahneleri eşit böl (sahne 3-5 sn).
Döngü (loop) videoda son kare ilk kareyle uyumlu olsun.
