# Skill / Tool / Test Seçim ve Oluşturma Kuralları

`plan-loop` Aşama 3-5'in tam sözleşmesi. Bir slot için **yeni** bir skill,
tool veya test oluşturmadan önce bu dosyayı oku.

---

## Aşama 3 — Skill seçimi / oluşturma (5 adet)

`$GÖREV` ve Aşama 2 bulgularına göre en fazla 5 ilgili skill belirle.

### Önce mevcut envantere bak

`.agents/skills/*/SKILL.md` dosyalarının `name` ve `description`
frontmatter'larını oku. Görevle ilgili olanları listele. Projedeki
`.agents/skills/` envanteri tek kaynaktır; genel (global) bir skill ile
aynı işi yapan ikinci bir yerel skill açma.

### Karar ağacı

Her slot için:

1. **Mevcut skill yeterli mi?** → Seç ve neden yeterli olduğunu açıkla.
2. **Mevcut skill var ama eksik mi?** → Güncelleme öner (bu aşamada
   güncelleme yapma; notu implementation plan'a ekle).
3. **Hiç mevcut skill yok mu?** → Gerekçeli yeni skill öner; planlama sırasında oluşturma.

**5 slot zorlama değildir:** gerçekten 5 ilgili skill yoksa mevcut olanı
seçmek de bir slottur. Kanıtsız/uydurma skill yaratma — 5'e ulaşmak için
görevle ilgisiz skill üretmektense daha az slot doldur ve nedenini yaz.

### Yeni skill oluşturma kuralları

- Yol: `.agents/skills/<kebab-case-ad>/SKILL.md`
- YAML frontmatter zorunlu: `name` ve `description` alanları.
- `description` tek cümle, 120 karakter altında, tetiklenebilir olmalı.
- İçerik: somut kurallar, kod örnekleri ve done kriterleri içermeli.
- Mevcut bir skill'i çoğaltma; farklı bir sorumluluğu kapsamalı.

### Çıktı formatı

```markdown
| # | Skill | Durum | Gerekçe |
|---|-------|-------|---------|
| 1–5 | [ad] | Mevcut / Güncellenecek / Yeni | [neden bu skill] |
```

---

## Aşama 4 — Tool seçimi / oluşturma (5 adet)

`$GÖREV` ve önceki aşamalara göre en fazla 5 ilgili Python tool belirle.

### Önce mevcut envantere bak

`.agents/tools/*.py` dosyalarını listele. Her birinin ne yaptığını dosya
başındaki docstring veya argparse description'ından oku.

### Karar ağacı

Aşama 3 ile aynı: mevcut seç → güncelle → yeni oluştur. 5 slot zorlama
değildir; kanıtsız tool üretme.

### Yeni tool oluşturma kuralları

- Yol: `.agents/tools/<snake_case_ad>.py`
- Python 3.11+ uyumlu.
- `argparse` ile `--json` flag'i zorunlu.
- JSON çıktısında `status` alanı zorunlu (`pass` / `fail` / `needs_review`).
- Çıktı `stdout`'a yazılır; `stderr` yalnız hata için.
- Dış bağımlılık ekleme; yalnız Python standart kütüphanesi + proje
  dosya sistemi kullan.
- Dosya başında tek satır docstring: aracın ne yaptığı.

### Çıktı formatı

```markdown
| # | Tool | Durum | İşlev |
|---|------|-------|-------|
| 1–5 | [ad] | Mevcut / Güncellenecek / Yeni | [tek cümle] |
```

---

## Aşama 5 — Test seçimi / oluşturma (5 adet)

`$GÖREV` ve önceki aşamalara göre en fazla 5 ilgili Python test dosyası belirle.

### Önce mevcut envantere bak

`.agents/tests/test_*.py` dosyalarını listele.

### Karar ağacı

Aşama 3 ile aynı: mevcut seç → güncelle → yeni oluştur. 5 slot zorlama
değildir; jenerik test üretip sayı doldurmaktansa az test yaz.

### Yeni test oluşturma kuralları

- Yol: `.agents/tests/test_<konu>.py`
- Python 3.11+ uyumlu.
- `pytest` marker'ı zorunlu: `@pytest.mark.static` (dosya sistemi taraması)
  veya `@pytest.mark.live` (çalışan sunucu gerektirir).
- Her test fonksiyonu `test_` ile başlar ve açıklayıcı isim taşır.
- `assert` ifadeleri açıklayıcı mesaj içerir.
- Dış bağımlılık yalnız `pytest`; geri kalan standart kütüphane.
- Test yalnız doğrulanabilir, deterministik bir koşulu kontrol eder.
  Jenerik "test var mı" testleri yazma.

### Çıktı formatı

```markdown
| # | Test | Durum | Ne doğrular |
|---|------|-------|-------------|
| 1–5 | [ad] | Mevcut / Güncellenecek / Yeni | [tek cümle] |
```

---
