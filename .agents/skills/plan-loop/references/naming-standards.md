# Klasörleme, Dosyalama ve İsimlendirme Standartları

`plan-loop`'un ürettiği her yol bu kurallara uyar. Skill ailesindeki diğer
skill'ler de yeni dosya açarken buraya atıf verir.

Bu skill'in ürettiği her yol aşağıdaki kurallara uyar. Mevcut bir dosya bu
kurallara uymuyorsa **bu skill onu yeniden adlandırmaz** (kırık referans
riski) — yalnız implementation plan'a bir not düşer.

| Varlık | Kural | Örnek |
| --- | --- | --- |
| Rol klasörü | `NN_kebab-case` (iki haneli sıra + tire) | `02_automation-engineer` |
| Plan / araştırma klasörü | Skill'in kendi altında `outputs/` (durum için `state/`) | `.agents/skills/plan-loop/outputs/` |
| Araştırma dosyası | `plan-research-YYYY-MM-DD.md` | `plan-research-2026-09-04.md` |
| Plan dosyası | `plan-implementation-YYYY-MM-DD-<konu>.md` | `plan-implementation-2026-09-04-ssr-parite.md` |
| Skill klasörü | `kebab-case/SKILL.md` | `.agents/skills/ssr-veri-paritesi/SKILL.md` |
| Tool dosyası | `snake_case.py` | `.agents/tools/render_parity_audit.py` |
| Test dosyası | `test_snake_case.py` | `.agents/tests/test_render_parity.py` |

Genel kurallar:

- Dosya adlarında **boşluk, Türkçe karakter ve büyük harf yok**; yalnız
  `a-z`, `0-9`, `-` ve `_`.
- Tarih her yerde **ISO 8601** (`YYYY-MM-DD`), yerel format kullanılmaz.
- `<konu>` alanı en fazla 5 kelime, kebab-case, görevi tanır.
- Aynı gün ikinci bir araştırma turu olursa **yeni dosya açma**; mevcut
  `plan-research-YYYY-MM-DD.md` dosyasına alt başlıkla ekle (append-only).
- Aynı gün ikinci bir plan gerekiyorsa `<konu>` farklı olduğu için ayrı
  dosya olur — bu normaldir.
- Bir dizine dosya eklemeden önce o dizinin var olduğunu doğrula; yoksa
  oluştur.

---
