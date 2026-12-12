# Akış: yazar–hakem içerik döngüsü

Amaç: bir CMS/ürün deposundaki içeriği **SEO / GEO / AEO / FISHING / TRUST**
açısından yayına hazır kaliteye getirmek. Yazım kuralları
[quality-rules.md](quality-rules.md) dosyasından gelir; bu akış onları
**ölçer ve eşiğe kadar döndürür**. Yayın yok: sonuç `<teslim durumu>` olarak
insan editöre bırakılır.

## Roller

| Rol | Görev | Yazar mı? |
| --- | --- | --- |
| **Koordinatör** | Akışı çalıştıran model. Kaynağı çeker, ajanları başlatır, puanları toplar, revize ister, teslimi doğrular, kullanıcıya raporlar. | Hayır |
| **Yazar ajan** | İçerik başına bir tane. Yalnız kendi taslak dosyasına yazar. Hakeme göndermeden önce otomatik puanı kendisi çalıştırıp hataları sıfırlar. | Evet |
| **Hakem ajan** | Rubriği puanlar, somut revize listesi verir. Metni değiştirmez. | Hayır |

## Eşik (done kriteri)

İkisi birden sağlanmalı:

1. `<score komutu>` → hata listesi boş ve otomatik KPI ≥ %80.
2. Hakem rubriğinde beş boyutun **her biri** ≥ 80.

En fazla **N revize turu** (öneri: 3). Durma koşulları (eşik zorlanmaz,
koordinatör kullanıcıya raporlar):
- Bir turda toplam puan 2 puandan az arttı (durağanlık).
- Puan yükselirken metin insan okuru için doğallığını kaybediyor (rubriğe göre
  şekillenmiş metin).

## 5 boyut rubriği (hakem, her biri 0-100)

| Boyut | Ne ölçülür |
| --- | --- |
| **SEO** | Birincil keyword H1'de ve açılışta; soru formatlı H2/H3; keyword'ler doğal sıklıkta (doldurma yok); özgün meta description; açıklayıcı görsel alt metni; iç link. Ölçülebilir eşikler: quality-rules §2026-10-22 hedef tablosu (yazarla aynı tablo). |
| **GEO** | Yapay zekâ motorlarının alıntılayabileceği doğrulanabilir olgular (tarih, sayı, resmi kaynak adı); çıkarılabilir liste/tablo; şema seti BreadcrumbList, Organization, Service, WebSite, FAQPage (AggregateRating yok). Keyword stuffing puan düşürür. |
| **AEO** | Her ana bölüm 40-60 kelimelik, kendi başına anlaşılır doğrudan cevapla açılır; SSS cevabı 40-60 kelime; SSS gerçek arama sorularına eşlenir ve FAQ JSON-LD ile birebir. |
| **FISHING** (hook/CTR) | Başlık ve meta arama niyetine ve dönüşüme hizmet eder; panik yaratmaz, clickbait değildir; ilk cümle okurun asıl sorusunu yakalar; kardeş içeriklerle aynı kalıp kullanılmaz. |
| **TRUST** (E-E-A-T) | Her iddia kaynakta ya da adı bilinen resmi kaynakta var; tarih ve kaynak doğru; güncel olmayan fiyat/kampanya vaadi yok; iletişim bilgisi kaynaktaki haliyle. |

Hakem çıktısı JSON:
`{"scores": {"SEO": n, "GEO": n, "AEO": n, "FISHING": n, "TRUST": n}, "revisions": {"SEO": ["somut düzeltme", ...], ...}}`.
Revizeler "şu cümleyi/başlığı şöyle değiştir" somutluğunda olur.

## Adımlar

### 1. Hazırla (kaynak + notlar)
```bash
<fetch komutu> --id <ID> --out <taslak klasörü>/<tür>/<ID>_<slug>.json
```
Ham kaynak (RAW), varsa editör notları ve gerekirse güncel resmi kaynaklar
okunur. Aynı türden 2-3 kardeş içeriğin başlık/açılış/SSS/CTA kalıbına bakılır.

### 2. Yaz
Yazar ajan başlık, gövde, meta description, keyword'ler ve JSON-LD alanlarını
quality-rules.md kurallarıyla doldurur. Yalnız kendi dosyasına yazar.

### 3. Ölç
```bash
<score komutu> --draft <dosya>
```
Yazar hataları sıfırladıktan sonra koordinatör hakem ajana taslağı, kaynağı
ve rubriği verir.

### 4. Revize et
Koordinatör, geçmeyen KPI'ları, uyarıları ve hakemin 80 altındaki boyutlarına
ait revizeleri yazar ajana iletir. Adım 3'e döner.

### 5. Teslim et
```bash
<push komutu> --draft <dosya>
```
Araç eşiği yeniden kontrol eder, kaydı `<teslim durumu>` yapar ve geri okuyarak
içeriği doğrular. Koordinatör tur tur puan tablosunu raporlar. Taslak dosyası
`<taslak klasörü>` altında kalır.

## Revizyon modu (editör notu varsa)

- Fetch taslağa editör notlarını ekler.
- Yazar **her notu tek tek** ele alır ve raporda şu tabloyu verir:
  `not → yapılan değişiklik` ya da `not → neden değiştirilmedi`.
- Hakem, notlardaki hataların geri dönüp dönmediğini ayrıca kontrol eder;
  çözülmemiş bir not ilgili boyutu en fazla 70'e sınırlar.

## Hakem kalibrasyonu

Hakem, editörün geçmiş notlarını (öneri: son 20) örnek olarak okur ve bu
notların işaret ettiği hataları rubrikte cezalandırır. Tipik hatalar: yanlış
okur, panik ya da jenerik başlık, kaynak parantezi, özet ile SSS arasında
tekrar, zorlama SSS, aynı kalıpta meta açıklaması.

## Ajan bütçesi

- Bir batch'te toplam **5-10 alt ajan**.
- Model seçimi ürüne özeldir (yerel kopyada belirtilir); varsayılan: yazar güçlü model.
- Keyword'ler yazımdan önce ayrı bir keyword ajanında planlanır: key1-4 içeriğe özgü, en çok aranan ve satışa dönüşmesi beklenen kelimeler (her biri tek satır gerekçe); key5 sabit listeden tek kelime; aynı liste kelimesi başka sayfaya atanmışsa seçilmez.
- Küçük revize turlarında (≤3 içerik) 1 yazar + 1-2 hakem yeterli.

## Paralel ajanlarda dosya kapsamı

- Her ajana hangi dosyalara yazabileceği açıkça verilir; kapsamlar kesişmez.
- Aynı dosyaya birden fazla ajan yazmaz. Ortak dosyaları (kural dosyası,
  indeks, rapor) yalnız koordinatör günceller.
- Hakem hiçbir dosyaya yazmaz; çıktısını yalnız mesaj olarak döner.
- Geçici betikler de kapsamdadır: her ajan ortak geçici klasörde yalnız kendi alt
  klasörüne (`<rol>_<id'ler>/`) yazar; `build.py` gibi genel adlı paylaşılan dosya
  açılmaz, yoksa ajanlar birbirinin betiğini ezip yanlış içeriği çalıştırır.

## Koordinatör doğrulaması

Ajan raporu kanıt sayılmaz. Teslimden önce koordinatör:
- `<score komutu>` çıktısını kendisi çalıştırıp okur.
- Taslağın gerçekten değiştiğini (diff) ve yalnız kapsamdaki dosyalara
  yazıldığını kontrol eder.
- Teslim sonrası kaydı geri okuyup `<teslim durumu>`nu ve içeriği doğrular.

## Dersler

- **Az kural, doğal metin.** Her editör notunu sert kurala çevirmek metni
  robotlaştırır (zorla link, dolgu cümlesi, uydurma olgu). Not önce yumuşak
  ilkeye çevrilir; araç yalnız gerçekten zarar veren yerde engeller.
- **Araç ön kapıdır, done hakemdir.** Otomatik KPI %100 olan taslak hakemde
  düşük alabilir.
- **Kaynak doğrulanır.** Arama motoru özeti kaynak değildir; kritik olgu
  (kapanış, tarih, neden) kaynak sayfada görülmeden yazılmaz.
- **Keyword uydurma üretebilir.** Kaynakta karşılığı olmayan iddiayı zorunlu
  kılan keyword değişir, cümle zorlanmaz.
- **Kardeş kalıbı.** Aynı turda yazılan sayfalar birbirine kayar; yazara her
  sayfa için farklı eksen verilir.
- **Kural gövde + SSS + JSON-LD'de birlikte uygulanır.**
- **Yazarın "araç yanlış" itirazı ciddiye alınır**; metni bozmadan KPI
  geçmiyorsa önce araç şüphelidir.
- **Uygulama değişikliği yayına çıkmadan içerik kararı verilmez.**
- **Yıla bağlı bilgi tek bölümde:** fiyat/tarih gibi yıllık değişen bilgi yıl başlıklı tek bölümde durur; eski yıl yazılmaz. Böylece yıllık güncelleme tek yerde yapılır.
- **Liste/hub sayfası tek bir okulun tanıtımına dönmez**; konuyu anlatır.
- **Çocuk/genç programlarında güvenlik dili yumuşak** (gözetim/kamera çağrışımı yok) ve metin veliye seslenir.
- **Liste/hub sayfası okul görseli taşımaz** (şablon ekliyorsa); soru başlığı yalnız SSS'de, SSS başlığı konuya özgü.

## Yasaklar

- Yayınlama yok; teslim yalnız `<teslim durumu>`.
- Kaynakta ya da resmi kaynakta olmayan olgu yok.
- Aynı dosyaya birden fazla ajan yazmaz.

---

## Ürüne özel (yerel kopyada doldurulur)

- `<fetch komutu>`:
- `<score komutu>`:
- `<push komutu>`:
- `<teslim durumu>`:
- `<taslak klasörü>`:
- Revize turu üst sınırı (N):
- Kimlik bilgilerinin okunduğu yer:
- Engelleyici kapı kuralları (araç hata verir):
- Uyarı kuralları (araç uyarır):
- Yazar / hakem model seçimi:
