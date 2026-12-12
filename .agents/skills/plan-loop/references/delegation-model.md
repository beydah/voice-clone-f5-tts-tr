# Delegasyon Modeli — Model Kademelendirmesi ve Alt-Agent Kuralları

Bu dosya `plan-loop` Aşama 7'nin ayrıntılı sözleşmesidir. Skill ailesindeki
diğer skill'ler de delegasyon yaparken buraya atıf verir.

## Temel konumlanma

Bu skill'i çalıştıran model **yönetici/yönlendiricidir**, uygulayıcı değil.
İşi üçe indirgenir:

1. İşi birbirinden bağımsız, tek başına anlamlı parçalara ayır.
2. Her parçayı **o parçaya yeten en ucuz modele** ver.
3. Dönen her çıktıyı **kendi çalıştırdığı bir komutla** doğrula.

Alt-agent'ın "tamamlandı" beyanı doğrulama kanıtı **değildir**. Doğrulama en
az şunu içerir: değişen dosyaların gerçekten yazıldığını okumak, ilgili
lint/build/test komutunu çalıştırmak, plan dosyasındaki done kriterinin
somut kanıtla karşılandığını teyit etmek.

## Model seçim tablosu

Ortam varsayılanını **miras bırakma** — her alt-agent için bilinçli seç.

| İş tipi | Codex effort | Örnek |
| --- | --- | --- |
| Mekanik: taşıma, yeniden adlandırma, sayım, biçim düzeltme | low | 67 dosyayı hedef dizine taşımak |
| Arama / keşif / envanter | low–medium | Birden çok depoda bir örüntüyü bulmak |
| Görsel yorumlama ve inceleme | low–medium | Ekran görüntüsünü inceleyip düzeni raporlamak |
| Çok adımlı, karar gerektiren | medium–high | Rol yönergelerini güncel durumla hizalamak |
| Mimari / tasarım kararı | high | Birden fazla yaklaşım arasından seçim yapmak |

**Görsel işler özellikle delege edilir.** Ekran görüntüsü incelemek, sayfa
düzeni yorumlamak, tasarım karşılaştırması yapmak yüksek token maliyetli ama
düşük muhakeme gerektiren işlerdir. Bunları uygun Codex effort düzeyinde ele alıp
**metin raporu** iste — görselin kendisini yönetici modelin bağlamına
sokma.

## Delege ETME eşiği

Delegasyonun kendi maliyeti var: her alt-agent kendi bağlam penceresini
taşır. Küçük işlerde bu maliyet faydayı aşar — ölçümlerde kolay görevlerde
delegasyon **%60 markup** ekleyip hiçbir performans kazancı sağlamıyor.

Şu durumlarda **delege etme, doğrudan yap**:

- İş tek dosyada ve tek geçişte bitiyor
- İşin tarifi, işin kendisinden uzun
- Sonuç zaten yönetici modelin bağlamında duruyor (yeniden okutmak israf)

Şu durumlarda **delege et**:

- İş çok dosya/çok depo geziyor ve ara çıktı yönetici bağlamına gereksiz
- Paralel yürüyebilecek bağımsız parçalar var
- Ham girdi büyük ama sonuç küçük (arama, envanter, görsel inceleme)

## Alt-agent sayısı ve kapsam ayrımı

- En fazla **5** alt-agent.
- Aralarında **sıkı sıra bağımlılığı olmamalı**. Varsa sırayla, tek tek devret.
- **Kapsamlar dosya/dizin bazında ayrılır ve her prompt'ta açıkça yazılır.**
  İki agent aynı dosyaya yazarsa biri diğerinin düzenlemesini kaybeder.
  Her prompt'a "şu yollara DOKUNMA, paralel çalışan başka agent var" bloğu koy.
- Her alt-agent'a plan dosyasındaki ilgili "Proposed Changes" bölümünü ve
  karşılık gelen "Verification Plan" maddesini **birebir** ver; kendi başına
  kapsam yorumlamasına izin verme.

## Alt-agent prompt'unda zorunlu bloklar

1. **Kapsam sınırı** — dokunulacak ve dokunulmayacak yollar
2. **Yapılacak işler** — numaralı, her biri doğrulanabilir
3. **Git sınırı** — Git salt okunur; no init, stage, commit, push, stash,
   checkout, reset or clean. Report the final status only.
4. **Uydurma yasağı** — kanıtı bulunamayan bir şey yazılmaz, "açık kaldı"
   olarak raporlanır
5. **Rapor formatı** — ne yapıldı, ne yapılamadı, hangi komutla doğrulandı
6. **Render kanıtı (UI işi)** — UI görevi, ajan sayfayı **tohum veriyle**
   (headless tarayıcı, `file://`) yükleyip ekran görüntüsünü okuyup gördüklerini
   listelemeden bitmiş sayılmaz. "node --check geçti / tarayıcıda açmadım"
   bir tamamlanma beyanı değildir (tekrarlayan ders: 2026-09-28, 2026-10-04).
7. **Sözleşme çakışması kuralı** — bir sözleşme testi veya denetim istenen
   özelliği engelliyorsa dur ve raporla. Kuralı asla dolanma (string
   birleştirme, yeniden adlandırma, kontrolü silme); kuralın mı isteğin mi
   değişeceğine koordinatör karar verir.

### Her prompt'a kelimesi kelimesine konan satırlar

Alt-agent `RULES.md` okumaz; bu yüzden aşağıdaki satırlar prompt'a yazılır
(paralel çalışmada yaşanan dersler):

- `Bu işi KENDİN yap. Alt-agent başlatma.`
- `Commit YAPMA. git stash / checkout / reset / clean KULLANMA — paralel çalışan başka bir agent aynı çalışma ağacında.`
- `Şu yollara DOKUNMA: <diğer agent'ın kapsamı>.` (kapsam dosya/dizin bazında ayrılır)
- Canlı sisteme dokunabilecek işte: `Canlı sisteme istek atma.` Canlı
  yazma/okuma koordinatörde kalır; deponun canlı sunucu güvenlik kuralları
  (`LOCAL.md`/`RULES.md`: 403/429/zaman aşımında dur, WAF yoklama yasak vb.)
  alt-agent'a devredilmez.

Dönen raporu koordinatör **kendi komutuyla** doğrular (grep, test,
`git status`). Paylaşılan ağaçta alt-agent'ın `git stash` çalıştırdığını
söylemesi bile bir uyarıdır — paralel agent'ın değişikliklerini yerinde kontrol et.

## Görev sayısı kuralı

Kullanıcı 5'ten az görev verdiyse, yönetici model eksiği **kendisi bulup
5'e tamamlar** — depo durumundan, açık `TASKS.md` maddelerinden, başarısız
testlerden. Uydurma
görev eklemez; her ek görevin kanıtı gösterilir.

## Kapanış

Tüm görevler bittiğinde:

1. Do not mutate Git state. Report the final status and leave any commit,
   push or other Git mutation for a separate explicit user request.
2. Sohbete kısa bir kapanış özeti:
   - **Tamamlananlar** — ne yapıldı, hangi komutla doğrulandı
   - **Engelden tamamlanamayanlar** — ne, neden, engeli kim kaldırabilir
   - **Sıradaki 5 öneri** — her biri kanıtlı
