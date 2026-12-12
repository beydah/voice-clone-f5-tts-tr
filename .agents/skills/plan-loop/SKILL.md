---
name: plan-loop
description: >
  Görev veya özellik listesi verildiğinde 7 aşamalı hazırlık ve uygulama
  döngüsü çalıştırır: rol dökümanlarının iyileştirilmesi, 5 internet
  araştırması, 5 skill seçimi/oluşturma, 5 python tool seçimi/oluşturma,
  5 test seçimi/oluşturma, 5 açıklayıcı soruyla bir implementation plan
  planı üretimi (Codex'in etkin planlama ve soru arayüzüyle uyumlu)
  ve onay sonrası uygun olduğunda en fazla 5 alt-agent'a
  kademeli model delegasyonu (görev tipine göre mevcut Codex modelleri) +
  koordinatör tarafından doğrulama. Bu skill'i çalıştıran
  model koordinasyonu yönetir. Kullanıcı $plan-loop çağırdığında veya
  bu planlama akışını açıkça istediğinde tetiklenir. Tüm çıktılar
  hedef deponun belgelenmiş ve yok sayılan plan çıktısı konumuna yazılır.
  `.agents/` yapısı yoksa klasör kurmak yerine planı sohbete verir.
---

# $plan-loop — Görev Hazırlık ve Planlama Döngüsü

Kullanıcı bir görev listesi, özellik isteği veya hedef paylaştıktan sonra
`$plan-loop` dediğinde bu skill devreye girer. Yedi aşamayı sırayla uygular
ve sonunda kararları içeren bir uygulama planını Codex'in etkin arayüzünde
gözden geçirmeye sunar. Hedef süre **25-30 dakika**.

**Codex akışı:** Etkin işbirliği modu ve sistem yönergeleri bu skill'in
üzerindedir; skill kendi başına Plan modunu açamaz veya değiştiremez. Etkin
Plan modunda yalnız salt okunur hazırlık yap ve kararlar tamamlandığında planı
ortamın gerektirdiği `<proposed_plan>` biçiminde sun; dosya yazma veya uygulama
yapma. Diğer modlarda oturumun desteklediği yerleşik plan aracını veya
görüntüsünü kullan; yoksa gözden geçirilebilir planı sohbette göster ve bunu
yerleşik plan dosyası olarak adlandırma. Kullanıcı özellikle plan dosyası
isterse, etkin mod ve dosya yetkileri izin verdiğinde ayrıca yerel kopya yaz.
Soruları uygun soru aracıyla sor; yanıtları beklerken bunlara bağlı olmayan
hazırlığa devam et. Uygulamada oturumda zaten verilmiş yetkiyi değerlendir;
zaman geçmesini yanıt veya onay sayma.

## Öncelik notu

Çalışılan projenin kendi tam `.agents/skills/plan-loop/SKILL.md` dosyası ayrı
bir akış tanımlıyorsa, o proje-özel akış bu genel akıştan **daha spesifiktir
ve önceliklidir**.

Self ve ürünlerdeki bilinçli skill farkları ve eşitleme ölçütleri için
[ürün varyantları](references/product-variants.md) rehberini kullan.

**Depoya özel ek:** bu skill klasöründe `LOCAL.md` varsa onu da oku; çakışmada
LOCAL.md önceliklidir. (Kanonik `SKILL.md` ve `references/` her depoya aynen
kopyalanır; depoya özgü kurallar — rol/plan konumu, canlı sunucu kuralları
gibi — yalnız `LOCAL.md`'ye yazılır.)

---

## Bütçe sınırları (bunları aşma)

Hedef süre **25-30 dakika**. Bu, skill ailesinin en uzun turudur ama yine
de sınırlıdır — yedi aşama, tur başına tek geçiş demektir.

| Aşama | Sınır |
| --- | --- |
| 1. Rol dökümanları | En fazla **5-8 düzeltme**; fazlası plan dosyasının "Açık Notlar"ına. |
| 2. Araştırma | 5 arama, arama başına en fazla 2 kaynak. Derin okuma yok. |
| 3-5. Skill/tool/test | Envanter okuması hedefli; her katman için tek geçiş. |
| 6. Sorular + plan | 5 soru tek turda (araç 4 alıyorsa iki turda), sonra tek plan dosyası. |
| 7. Delegasyon | En fazla 5 alt-agent; model görev tipine göre seçilir (`references/delegation-model.md`). |
| Yeni dosya | Toplam 15 (5+5+5); aşılıyorsa kullanıcı onayı. |

Bir aşamada kanıt hızlı çıkmıyorsa o aşamayı eksik bırakıp plan dosyasına
"doğrulanmalı" notu düş — turu uzatma.

Kardeş skill'lerin tavanları: `$sup` 5-10 dk, `$goodbye` 15-20 dk,
`$plan-loop` 25-30 dk.

---

## Aktif rolün seçimi

Bu skill'in bütün çıktıları **bir role** aittir. Aşama 0'dan önce aktif rolü
belirle:

1. Kullanıcı bir rol adı verdiyse (ör. "product manager olarak", "otomasyon
   rolüyle") onu kullan.
2. Vermediyse `.agents/roles/` altındaki rollerin `AGENT.md` dosyalarını
   okuyup görevin kapsamına en yakın olanı seç ve **seçimi tek cümleyle
   gerekçelendir**.
3. Hâlâ belirsizse `01_product-manager` varsayılanına düş (bu rol yoksa en
   düşük numaralı rol; rol klasörü hiç yoksa Durma koşullarına bak).

Seçilen rolü `$ROL` olarak kullan (ör. `01_product-manager`). Bir tur boyunca rol
değişmez. Self çalışma alanında kök `AGENTS.md` rol ve yönerge seçimini
yönetir; yalnız ilgili rolün gerekli dosyalarını oku.

## Çıktı konumları

Bu skill çıktılarını yalnız hedefin belgelenmiş ve yok sayılan `.agents/` çıktı konumuna, ortam kuralları ve görev yetkisi izin verdiğinde yazar. Konum yoksa planı sohbette sunar. Bu, ekibin standart konvansiyonudur; `.cursor/`, Copilot
talimatları gibi başka araçlara özel yapılar bu skille alakasızdır.

| Çıktı | Yol |
| --- | --- |
| Araştırma notları | `.agents/skills/plan-loop/outputs/plan-research-YYYY-MM-DD.md` |
| Implementation plan | `.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<konu>.md` |
| Oluşturulan skill'ler | `.agents/skills/<skill-adi>/SKILL.md` |
| Oluşturulan tool'lar | `.agents/tools/<tool_adi>.py` |
| Oluşturulan test'ler | `.agents/tests/test_<konu>.py` |

**Skill çıktıları kendi skill klasöründe durur.** Her skill ürettiği plan,
rapor ve durum dosyasını `.agents/skills/<skill>/<kategori>/` altında tutar
(`outputs/` = plan/rapor/araştırma, `state/` = durum; örn. `plan-loop/outputs/`,
`welcome/outputs/`). Kategori klasörünün adı her zaman çoğuldur (`outputs/`,
`output/` değil). Böylece bir skill'i taşımak veya
kaldırmak çıktısını da beraberinde götürür.

**Eski merkezi çıktı klasörü (`.agents/auto/`, varsa) terk edilmiştir.**
Yeni yazma yapılmaz; içeriği `plan-loop/outputs/` altına taşınmıştır.

## Klasörleme ve isimlendirme

Bu skill'in ürettiği her yol `references/naming-standards.md` içindeki
kurallara uyar — yeni bir dosya/klasör açmadan **önce o dosyayı oku**.

Özet: rol klasörü `NN_kebab-case`, tool `snake_case.py`, test
`test_snake_case.py`, skill `kebab-case/`, tarihler ISO 8601. Dosya adlarında
boşluk, Türkçe karakter ve büyük harf yok.

Mevcut bir dosya bu kurallara uymuyorsa **bu skill onu yeniden adlandırmaz**
(kırık referans riski) — yalnız implementation plan'a bir not düşer.

---

## Aşama 0 — Hedef düzenini doğrula

Hedefin mevcut `AGENTS.md`, `README.md` ve `.agents/` yapısını oku. Missing
`.agents/` yapısı veya tool/skill/test envanteri bir bulgudur; bu plan akışı
kendi başına klasör, README, rol, test veya araç oluşturmaz. Planı kaydetmek
için hedef belgelenmiş bir ignored plan-output konumu sağlıyorsa onu kullan;
yoksa planı sohbette sun. Var olan yerel çıktıları asla üzerine yazma.

## Aşama 1 — İlgili rol dökümanlarını incele

Yalnızca hedefin rol yönergelerini ve bu işe doğrudan değen KNOWLEDGE/TASKS
bölümlerini oku. Özel `MEMORY.md` dosyasını yalnızca açıkça istenen devamlılık
bağlamı için oku. Çelişki veya doğrulanabilir eskimeyi raporla ve gerekliyse
plana öneri olarak yaz; hazırlık sırasında rol dosyalarını değiştirme.

## Aşama 2 — Araştırma (5 arama)

`$GÖREV`'i analiz et ve **tam 5** farklı web araması yap. Her arama farklı
bir açıdan bakmalı:

1. **Konu araştırması** — Görevin ana konusu, kavramı veya teknolojisi
   hakkında güncel en iyi uygulamalar ve dokümantasyon.
2. **Rakip / alternatif araştırması** — Aynı sorunu çözen açık kaynak
   projeler, rakip ürünler veya alternatif yaklaşımlar.
3. **Çözüm / uygulama araştırması** — Benzer problemi çözmüş gerçek
   implementasyon örnekleri, blog yazıları veya tartışmalar.
4. **Tuzak / başarısızlık araştırması** — Bu yaklaşımın bilinen sorunları,
   anti-pattern'leri, geri alınmış kararları veya "keşke bilseydik"
   yazıları.
5. **Doğrulama / ölçüm araştırması** — Sonucun doğru olduğu nasıl
   ölçülür: test stratejisi, metrik, denetim aracı veya kabul kriteri.

### Araştırma formatı

Her arama için şunu kaydet:

```markdown
### Arama [1–5]: [arama sorgusu]
- **Kaynak:** [URL]
- **Özet:** 2–3 cümle bulgu
- **Proje etkisi:** Bu bilgi görevimizi nasıl etkiler
```

Araştırma sonuçlarını `.agents/skills/plan-loop/outputs/plan-research-YYYY-MM-DD.md`
dosyasına yaz. Bu dosyaya yazma yetkisi ve uygun çıktı konumu varsa ekle; aynı gün birden fazla `$plan-loop`
çalışırsa alt başlıkla ekle.

### Kısıtlar

- Araştırma sırasında proje dosyalarına yazma yapma (Aşama 0-1 zaten bitti).
- Secret, API key veya credential bulursan kaydetme; yalnız riski bildir.
- Araştırma sonuçlarını doğrudan kopyalama; kendi cümlelerinle özetle.

---

## Aşama 3-5 — Skill / Tool / Test seçimi (her biri 5 slot)

`$GÖREV` ve Aşama 2 bulgularına göre üç katman belirlenir: **5 skill**,
**5 python tool**, **5 test**. Her katman bir öncekinin çıktısına dayanır.

Her slot için karar ağacı aynı: **mevcut yeterli mi?** → seç ve gerekçelendir ·
**mevcut var ama eksik mi?** → güncelleme öner (bu aşamada uygulama) ·
**hiç yok mu?** → göreve gerekiyorsa oluşturmayı öner; planlama sırasında uygulama yapma.

Önce mevcut envantere bak (`.agents/skills/*/SKILL.md` frontmatter'ları,
`.agents/tools/*.py` docstring'leri, `.agents/tests/test_*.py`).

**5 slot zorlama değildir.** Görevle ilgisiz bir skill/tool/test üretip sayı
doldurmaktansa daha az slot doldur ve nedenini yaz. Kanıtsız üretim yasak.

**Yeni dosya oluşturacaksan** — sözleşme kuralları (frontmatter, argparse
`--json`, zorunlu `status` alanı, pytest marker'ları, dosya yolları) için
`references/creation-rules.md` oku. Yalnız seçim yapıyorsan gerek yok.

Çıktı formatı, her katman için:

```markdown
| # | Ad | Durum | Gerekçe |
|---|----|-------|---------|
| 1–5 | ... | Mevcut / Güncellenecek / Yeni | ... |
```

---

## Aşama 6 — 5 Soru + Implementation Plan Dosyası

### Sorular

Önceki aşamalardaki tüm bulguları değerlendir ve kullanıcıya **tam 5**
açıklayıcı soru sor. Sorular şunları hedeflemeli:

1. **Kapsam netleştirme** — Görevin sınırlarını daraltacak veya
   genişletecek bir belirsizlik.
2. **Tasarım kararı** — Birden fazla geçerli yaklaşım varsa tercih.
3. **Öncelik / bağımlılık** — Sıralama, zaman veya başka görevlerle
   ilişki.
4. **Risk / geri alma** — Bir şey ters giderse kabul edilebilir sonuç ne;
   geri alma stratejisi ne olmalı.
5. **Done tanımı** — Bu iş hangi somut kanıtla "bitti" sayılacak.

Soruları bu oturumdaki uygun yapılandırılmış soru aracıyla sor; araç tur
başına sınır koyuyorsa uygun sayıda tura böl. Asenkron araç varsa soruları
gönderdikten sonra yanıtlara bağlı olmayan araştırmayı sürdür. Yanıtı zorunlu
olan kararlarda bekle; zaman geçmesi yanıt sayılmaz. Araç yoksa sohbetten sor.

### Planı sun ve gerekirse kaydet

Kullanıcı yanıtından sonra, etkin Plan modu `<proposed_plan>` gerektiriyorsa
planı o biçimde sun ve dosya yazma. Diğer modlarda, kullanıcı yerel plan dosyası
istediğinde ve yazmaya izin verilen belgelenmiş bir çıktı konumu varsa
`.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<konu>.md`
dosyasına ayrıca planı yaz; yerel Markdown dosyasının Codex'in yerleşik plan
görünümüyle aynı şey olduğunu iddia etme. Şu
bölümleri içermeli:

```markdown
# [Görev Başlığı]

## Rol
$ROL — [seçim gerekçesi tek cümle]

## Rol Dökümanı Güncellemeleri
[Aşama 1'deki değişiklik tablosu]

## Araştırma Özeti
[Aşama 2'den 5 bulgunun özeti]

## Hazırlanan Araçlar
[Aşama 3–5'ten seçilen/oluşturulan skill, tool, test tabloları]

## Kullanıcı Kararları
[Aşama 6'daki 5 soruya verilen yanıtlar]

## Proposed Changes
[Dosya bazlı değişiklik planı — component gruplarına bölünmüş]

## Verification Plan
[Oluşturulan test ve tool'larla doğrulama adımları]
- Canlı duman testi (iş dış sisteme — WordPress, REST, e-posta, CDN, sunucu —
  giden yeni/değişen bir yol içeriyorsa): her yol için ≥1 gerçek çağrı +
  beklenen çıktı + başarısızlıkta ne olacağı. Monkeypatch'li test yalnız
  zincir mantığını kanıtlar; bu satır boş kalırsa iş "tamamlandı" sayılmaz.
  Canlı sisteme dokunmak depo kurallarına (`LOCAL.md`/`RULES.md`) tabidir.

## Açık Notlar
[Doğrulanamayan iddialar, isimlendirme kuralına uymayan mevcut dosyalar]
```

### Onaya sun

Planı göster; uygulama için henüz yetki verilmemişse açık onay bekle. Kullanıcı oturumda bu planı zaten onayladıysa tekrar onay isteme. Etkin ortamın planlama ve yazma sınırlarını izle.

---

## Aşama 7 — Uygulama delegasyonu (en fazla 5 alt-agent)

**Bu skill koordinasyon ve doğrulama rehberidir.** Büyük işler bağımsız
parçalara ayrılabilir; Codex oturumunda alt-agent/delegation imkânı yoksa
koordinatör işi doğrudan yürütür. Her durumda değişen dosyaları oku ve uygun
kontrollerle sonucu doğrula.

İsteğe bağlı delegasyon kılavuzu: `references/delegation-model.md`.

| İş tipi | Codex effort |
| --- | --- |
| Mekanik (taşıma, adlandırma, sayım) | low |
| Arama / envanter / **görsel inceleme** | low–medium |
| Çok adımlı, karar gerektiren | medium–high |
| Mimari / tasarım kararı | high |

Sabit model kuralı yoktur; her alt-agent için görevin gerektirdiği en ucuz
seviyeyi bilinçli seç, ortam varsayılanını miras bırakma. Görsel yorumlama
işleri özellikle delege edilir — görselin kendisini yönetici bağlamına sokma,
alt-agent'tan **metin raporu** iste.

**Delege ETME eşiği:** iş tek dosyada ve tek geçişte bitiyorsa, ya da tarifi
işin kendisinden uzunsa, delegasyon fayda değil maliyet üretir — doğrudan yap.

**Kapsam ayrımı zorunlu.** Paralel çalışan agent'ların kapsamları dosya/dizin
bazında ayrılır ve her prompt'a "şu yollara DOKUNMA, paralel çalışan başka
agent var" bloğu yazılır. İki agent aynı dosyaya yazarsa biri diğerinin
düzenlemesini kaybeder.

**Doğrulama koordinatörde kalır.** Alt-agent'ın "tamamlandı" beyanı kanıt
değildir: değişen dosyaları oku, ilgili test/lint komutunu çalıştır, plan
dosyasındaki done kriterinin karşılandığını teyit et. Doğrulanamayan çıktı
"tamamlandı" sayılmaz.

---

## Aşama 8 — Kapanış

**5 yeni görev önerisi (zorunlu).** Kullanıcının verdiği görevler
tamamlandıktan sonra, kaç görev verilmiş olursa olsun, kapanışta **tam 5 yeni
görev öner**. Öneriler depo durumundan, açık `TASKS.md` maddelerinden,
başarısız testlerden ve bu turda ortaya çıkan bulgulardan gelir; her birinin
kanıtını göster, uydurma görev ekleme. Kullanıcının bu turda reddettiği veya
"bana söyleme" dediği işleri önerme. Öneri yalnız öneridir: kullanıcı
seçmeden uygulama, `TASKS.md`'ye yazma.

**Git varsayılanı salt okunurdur.** Kapanışta Git'i başlatma, dosyaları
stage etme, commit veya push yapma, remote değiştirme. Çalışma ağacının son
durumunu ve önerilen commit mesajını raporla; Git yazımları ayrı kullanıcı
isteğiyle ele alınır.

**Kapanış özeti.** Sohbete kısa bir tablo:

```
## Tamamlananlar
[ne yapıldı / hangi komutla doğrulandı]

## Engelden tamamlanamayanlar
[ne / neden / engeli kim kaldırabilir]

## Sıradaki 5 öneri
[ne / kanıt / neden]
```

---

## Sıra ve neden bu sıra

1. **Hedef düzenini doğrula** — mevcut yönergeler ու çıktı konumu sonraki aşamaların sınırlarını belirler.
2. **Rol dökümanları sonra** — Sonraki aşamaların bağlamı rolün
   `AGENT.md`/`KNOWLEDGE.md`/`MEMORY.md`'sinden gelir; bayat bir bağlamla
   yapılan araştırma da bayat olur.
3. **Araştırma üçüncü** — Dış bilgi olmadan skill/tool seçimi kör kalır.
4. **Skill → Tool → Test** — Her katman bir öncekinin çıktısına dayanır.
5. **Sorular sona yakın** — Tüm bağlam toplandıktan sonra en isabetli
   sorular sorulabilir.
6. **Plan en son** — Tüm girdiler hazır olunca planı etkin Codex modunun
   yerleşik biçiminde sun; istenen ve izin verilen yerel kopya ayrı bir çıktıdır.
7. **Uygulama delegasyonu onaydan sonra** — devredilecek iş tanımı ancak
   onaylanmış plandan çıkar; en fazla 5 alt-agent, model görev tipine göre
   seçilir, doğrulama koordinatörde kalır.

## Durma koşulları

- Görev tanımı belirsiz veya çok geniş → kullanıcıya dönüp daraltmasını iste.
- Aktif rol seçilemiyor ve `.agents/roles/` boş → kullanıcıya sor, uydurma
  rol klasörü açma.
- Araştırmada secret, credential veya kişisel veri bulundu → kaydetme, riski bildir.
- Mevcut bir skill/tool/test ile çakışma → üzerine yazma, güncelleme öner.
- Oluşturulacak **yeni** dosya sayısı 15'i aşıyor (5+5+5) → kullanıcı onayı al.
- Aşama 1'de 8'den fazla düzeltme gerekiyor → ilk 5-8'ini yap, gerisini plan
  dosyasının "Açık Notlar" bölümüne yaz; bu skill denetim turu değildir.
- Proje kendi `$plan-loop` benzeri bir hazırlık akışı tanımlıyor — onu
  önceliklendir, bu genel akışı tekrar çalıştırma.
- Bir alt-agent'ın çıktısı doğrulanamıyor veya done kriterini karşılamıyor →
  "tamamlandı" sayma, kullanıcıya bildir; sessizce bir sonraki maddeye geçme.

Skill ve plan dosyalarını hedef deponun belgelenmiş `.agents/` düzeninde
tut. Kullanıcı kurulumu `~/.agents/skills/` salt kurulum alanıdır; görev
çıktısı buraya yazılmaz ve skill kendini otomatik kurmaz.


## Optional repository maintenance modes

When the request is to inspect or repair the agent surface, read `references/maintenance/agent-surface/guide.md` and run only the listed read-only checks before proposing bounded edits. For workspace inventory or organization planning, use `references/maintenance/workspace-structure/guide.md`; do not reorganize folders without explicit scope. Apply the [safe Git workflow](references/git-workflow.md) for status, named-path review, and user-approved mutations. Never stage, commit, push, force-push, reset, or clean by default.
