# temir kapıg — Test prosedürü

Sürüm 4.1 · belge tarihi 07.12.2026 · 57 prosedür, 426 adım

Bu belge `python -m temirkapig.procedures --md docs/TEST_PROSEDURU.md` ile üretilir; elle düzenlemeyin. Aynı prosedürler uygulamada Doğrulama penceresinin “Test prosedürleri” sekmesinde adım adım işaretlenebilir (F9).

Kullanım: her adımdaki işlemi yapın, sonucu beklenenle karşılaştırın. *Sonuç* sütununa **G** (geçti), **K** (kaldı) ya da **A** (atlandı) yazın; kalan adımlarda gözlemi *Not* sütununa yazın.

## Test turu

| Test eden | Tarih | Sürüm | Bilgisayar / Windows | İmza |
|---|---|---|---|---|
| | | | | |

## Prosedürler

| Kimlik | Başlık | Adım | Sonuç |
|---|---|---|---|
| TP-01 | Kurulum ve ilk açılış | 7 | |
| TP-02 | Hesap seçme, arama ve komut paleti | 8 | |
| TP-03 | Girdi girme, sınırlar, ifadeler, birimler | 9 | |
| TP-04 | Geri al / yinele | 5 | |
| TP-05 | Uygunluk özeti | 4 | |
| TP-06 | 2B çizim: seçim ve yakınlaştırma | 7 | |
| TP-07 | 3B görünüm: döndür, patlat, kesit, oynat | 7 | |
| TP-08 | Parça seçimi: ağaç, çizim ve sonuç eşleşmesi | 5 | |
| TP-09 | Proje dosyası: kaydet, aç, son dosyalar | 7 | |
| TP-10 | Sabitle ve karşılaştır | 4 | |
| TP-11 | PDF rapor: tek hesap ve proje raporu | 6 | |
| TP-12 | Sonuçları kopyala | 4 | |
| TP-13 | Tema ve dil (tamga) | 5 | |
| TP-14 | Elektrik Elektronik hesapları | 4 | |
| TP-15 | Devre simülatörü | 5 | |
| TP-16 | Gerçek kart: PlatformIO derle, yükle, seri monitör | 6 | |
| TP-17 | Kütüphaneler | 4 | |
| TP-18 | VS Code bağlantısı | 3 | |
| TP-19 | MCP sunucusu (Claude bağlantısı) | 6 | |
| TP-20 | Doğrulama penceresi | 8 | |
| TP-21 | Birimli girdi ve sonuç gösterim birimi | 8 | |
| TP-22 | Hesaplar arası aktarım ve canlı bağ | 7 | |
| TP-23 | Denklem çözücü | 6 | |
| TP-24 | Matematik bölümü | 4 | |
| TP-25 | Malzeme kütüphaneleri | 5 | |
| TP-26 | Büyük proje raporu | 4 | |
| HD-THERMO | Hesap doğrulama: Termodinamik | 13 | |
| HD-CHEM | Hesap doğrulama: Kimya ve yanma | 8 | |
| HD-ENGINE | Hesap doğrulama: Motorlar ve itki | 8 | |
| HD-FLUIDS | Hesap doğrulama: Akışkanlar mekaniği | 7 | |
| HD-CVOL | Hesap doğrulama: Kontrol hacmi | 12 | |
| HD-TURBO | Hesap doğrulama: Pompa ve türbinler | 6 | |
| HD-FLUIDPOWER | Hesap doğrulama: Hidrolik ve pnömatik | 11 | |
| HD-GEARS | Hesap doğrulama: Dişliler | 11 | |
| HD-BOLTS | Hesap doğrulama: Cıvata bağlantıları | 6 | |
| HD-WELDS | Hesap doğrulama: Kaynaklı bağlantılar | 7 | |
| HD-SHAFTS | Hesap doğrulama: Mil ve rulmanlar | 5 | |
| HD-DRIVES | Hesap doğrulama: Kayış ve zincir | 3 | |
| HD-ELEM | Hesap doğrulama: Makine elemanları | 10 | |
| HD-MECH | Hesap doğrulama: Mekanizmalar | 4 | |
| HD-DYNAMICS | Hesap doğrulama: Makine dinamiği | 7 | |
| HD-FLIGHT | Hesap doğrulama: Uçuş mekaniği | 9 | |
| HD-BALLISTICS | Hesap doğrulama: Dış balistik | 5 | |
| HD-STRENGTH | Hesap doğrulama: Mukavemet | 11 | |
| HD-FRACTURE | Hesap doğrulama: Kırılma mekaniği | 11 | |
| HD-CIVIL | Hesap doğrulama: Betonarme ve yapı malzemeleri | 15 | |
| HD-HEAT | Hesap doğrulama: Isı transferi | 15 | |
| HD-HVAC | Hesap doğrulama: Isıtma, soğutma ve klima | 14 | |
| HD-MANUF | Hesap doğrulama: İmalat | 9 | |
| HD-CHARTS | Hesap doğrulama: Diyagramlar | 7 | |
| HD-MAT | Hesap doğrulama: Malzemeler | 8 | |
| HD-POWER | Hesap doğrulama: Elektrik tesisatı ve güç | 16 | |
| HD-EMACH | Hesap doğrulama: Elektrik makineleri | 6 | |
| HD-ELECTRONICS | Hesap doğrulama: Elektronik devreler | 21 | |
| HD-STATS | Hesap doğrulama: Ölçme ve veri değerlendirme | 4 | |
| HD-NUMERIC | Hesap doğrulama: Sayısal analiz | 5 | |
| HD-LINALG | Hesap doğrulama: Lineer cebir | 4 | |

## TP-01 · Kurulum ve ilk açılış

**Amaç:** Kurulumun temiz bir sistemde çalıştığını, uygulamanın ilk açılışta düzgün geldiğini doğrulamak.  
**Ön koşul:** Windows 10/11 64-bit; temir kapıg kurulu değil; kurulum dosyası (temirkapig-setup-<sürüm>.exe) elde.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Kurulum dosyasını çalıştır, varsayılan seçeneklerle kur. | Kurulum hatasız biter; Başlat menüsünde “temir kapıg” görünür. | | |
| 2 | Başlat menüsünden temir kapıg'ı aç. | Pencere birkaç saniyede açılır; başlık “temir kapıg”, logo görev çubuğunda. | | |
| 3 | Pencerenin altındaki sürüm yazısına bak. | Sürüm, kurulan sürümle aynı. | | |
| 4 | Uygulamayı ikinci kez başlat. | İkinci pencere açılmaz; var olan pencere öne gelir (tek örnek). | | |
| 5 | Bir .tmrkpg dosyasına Gezgin'de çift tıkla. | Dosya çalışan temir kapıg'da açılır. | | |
| 6 | Pencereyi taşı, boyutlandır, kapat ve yeniden aç. | Pencere aynı yerde, aynı boyutta ve son hesapla açılır. | | |
| 7 | Denetim Masası > Programlar'dan kaldır. | Kaldırma hatasız; Başlat menüsü kısayolu silinir. | | |

## TP-02 · Hesap seçme, arama ve komut paleti

**Amaç:** Hesaplara ağaçtan, aramayla ve komut paletiyle ulaşılabildiğini doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü seçili.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Soldaki ağaçta bir ders başlığını aç, bir hesaba tıkla. | Hesap ortada çizilir, sağda girdileri ve sonuçlarıyla açılır. | | |
| 2 | Ctrl+F ile aramaya geç, “kiris” yaz (ı yerine i). | Ağaçta yalnız kirişle ilgili hesaplar kalır (Türkçe harf duyarsız). | | |
| 3 | Arama kutusunu temizle. | Ağaç eski haline döner. | | |
| 4 | Ctrl+K ile komut paletini aç, “rankine” yaz, Enter'a bas. | Palet kapanır, Rankine çevrimi açılır. | | |
| 5 | Ctrl+K ile paleti aç, bir eylem (ör. “tema”) ara ve çalıştır. | Eylem çalışır; palette son kullanılanlar üstte görünür. | | |
| 6 | Alt+Left ve Alt+Right ile önceki / sonraki hesaba git. | Ziyaret sırasıyla geri ve ileri gidilir. | | |
| 7 | Ctrl+1, Ctrl+2, Ctrl+3, Ctrl+4, Ctrl+5 ile bölümler arasında geç. | Makine, Elektrik Elektronik, Matematik ve Bilgisayar, Denklem çözücü ve Devre açılır; hesap bölümlerinde yalnız kendi dersleri görünür. | | |
| 8 | F1 ile kısayol listesini aç. | Kısayollar gruplu listelenir; listede olan kısayollar çalışır. | | |

## TP-03 · Girdi girme, sınırlar, ifadeler, birimler

**Amaç:** Girdi kutularının değer, ifade ve sınırları doğru işlediğini doğrulamak.  
**Ön koşul:** Düz dişli çifti hesabı açık, girdiler varsayılan.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+E ile ilk girdiye geç, 4 yaz, Enter'a bas. | Modül 4 olur, sonuçlar ve çizim anında güncellenir; odak sıradaki girdiye geçer. | | |
| 2 | Diş genişliğine “2*20+5” yaz, Enter. | Değer 45 mm olur (ifade hesaplanır). | | |
| 3 | Bir girdiye “1,5e1” yaz (ondalık virgül). | Değer 15 olur. | | |
| 4 | Modüle aralık dışı bir değer (ör. 1000) yaz. | Sınır değer alınır, kısa bir uyarı (aralık …) görünür. | | |
| 5 | Girdi odaktayken ↑ / ↓, Shift+↑, Ctrl+↑ bas; tekerleği çevir. | Değer bir adım / ince / kaba adımla değişir. | | |
| 6 | Girdi etiketini fareyle sağa sola sürükle. | Değer sürüklemeyle değişir. | | |
| 7 | Seçmeli bir girdiyi (malzeme) değiştir. | Açılır listeden seçilen etiket görünür, sonuçlar güncellenir. | | |
| 8 | Fiziksel olarak anlamsız girdi ver (ör. Carnot'ta T_H < T_L). | Sonuçlar yerine anlaşılır bir hata mesajı görünür; uygulama çökmez. | | |
| 9 | Birim etiketlerini incele. | Her girdi ve sonucun birimi yazılı (mm, kW, MPa…). | | |

## TP-04 · Geri al / yinele

**Amaç:** Girdi değişikliklerinin geri alınıp yinelenebildiğini doğrulamak.  
**Ön koşul:** Herhangi bir hesap açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Üç girdiyi sırayla değiştir. | Sonuçlar her değişiklikte güncellenir. | | |
| 2 | Ctrl+Z ile üç kez geri al. | Girdiler ters sırayla eski değerlerine döner. | | |
| 3 | Ctrl+Y ile iki kez yinele. | Son iki değişiklik geri gelir. | | |
| 4 | Başka hesaba geçip geri dön, yeniden geri al. | Geri alma geçmişi hesaba göre doğru işler, yanlış hesaba değer yazılmaz. | | |
| 5 | Varsayılanlar düğmesine bas, sonra geri al. | Girdiler varsayılana döner; geri al öncekileri getirir. | | |

## TP-05 · Uygunluk özeti

**Amaç:** Uygunluk kartının sınır değerlere göre doğru değerlendirme yaptığını doğrulamak.  
**Ön koşul:** Kiriş hesabı açık, varsayılan girdiler.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Sonuçların üstündeki uygunluk kartına bak. | “Tasarım uygun” ve yeşil işaret. | | |
| 2 | Tekil yükü 200 kN yap. | Kart “Yetersiz”e döner, kırmızı işaret; sorunlu madde (gerilme) yazılı. | | |
| 3 | Yükü sınıra yakın bir değere getir. | Gerekirse “Dikkat” (turuncu) görünür. | | |
| 4 | Kartı aç / kapat. | Maddeler listelenir; her madde gerçek değer ve sınırla yazılı. | | |

## TP-06 · 2B çizim: seçim ve yakınlaştırma

**Amaç:** Teknik çizimin okunur olduğunu, parça seçiminin ve yakınlaştırmanın çalıştığını doğrulamak.  
**Ön koşul:** Mil mukavemeti hesabı açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Çizim kipine geç (Ctrl+D ya da Çizim düğmesi). | 2B teknik çizim görünür; yazılar çakışmaz, ölçüler okunur. | | |
| 2 | Tekerlekle yakınlaştır, sürükleyerek kaydır, çift tıkla. | Yakınlaşır, kayar; çift tık sığdırır. | | |
| 3 | Ctrl+=, Ctrl+-, Ctrl+0 kısayollarını dene. | Aynı işlemler klavyeyle yapılır. | | |
| 4 | Numaralı bir balona tıkla. | Parça vurgulanır, ağaçta ve sonuç listesinde aynı numara seçilir. | | |
| 5 | Esc bas. | Seçim kalkar. | | |
| 6 | Numaralar / Ölçüler / Eksenler düğmelerini aç / kapat. | İlgili katman gizlenir / görünür. | | |
| 7 | Çizime sağ tıkla, “Görüntüyü kopyala” ve “PNG olarak kaydet”i dene. | Görüntü panoya kopyalanır; PNG dosyası açılabilir. | | |

## TP-07 · 3B görünüm: döndür, patlat, kesit, oynat

**Amaç:** 3B sahnenin doğru kurulduğunu ve görünüm araçlarının çalıştığını doğrulamak.  
**Ön koşul:** Konik–helisel redüktör hesabı açık, 3B kipi.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Sürükleyerek döndür, sağ tıkla sürükleyerek kaydır, tekerlekle yakınlaştır. | Görünüm akıcı döner / kayar / yakınlaşır. | | |
| 2 | Bakış yönünü İzometrik / Önden / Üstten / Yandan yap. | Kamera seçilen yöne geçer. | | |
| 3 | Patlat kaydırıcısını sonuna kadar çek. | Parçalar birbirinden ayrılır; geri çekince birleşir. | | |
| 4 | Kesit düğmesini aç. | Ön yarı kaldırılır, iç parçalar görünür. | | |
| 5 | Oynat'a bas. | Dişliler birbirine geçerek, doğru çevrim oranıyla döner; dişler iç içe girmez. | | |
| 6 | Krank-biyel hesabında Oynat'a bas. | Krank, biyel ve piston gerçek kinematikle hareket eder. | | |
| 7 | Elektrik hesabına geç. | 3B düğmesi kapalı, yalnız 2B çizim. | | |

## TP-08 · Parça seçimi: ağaç, çizim ve sonuç eşleşmesi

**Amaç:** Numaralı parçaların ağaç, çizim, 3B ve sonuç listesinde aynı olduğunu doğrulamak.  
**Ön koşul:** Cıvatalı flanş hesabı açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ağaçta hesabın altındaki parçalardan birine tıkla. | Aynı numara çizimde / 3B'de vurgulanır, büyük etiket görünür. | | |
| 2 | Sonuç listesinde bir satıra tıkla. | İlgili parça vurgulanır. | | |
| 3 | 3B'de bir parçaya tıkla. | Ağaçta ve sonuçta aynı parça seçilir. | | |
| 4 | Ağaçtaki parça değerini sonuç değeriyle karşılaştır. | Değer ve birim aynı. | | |
| 5 | Girdi değiştir. | Seçim korunur, değerler güncellenir. | | |

## TP-09 · Proje dosyası: kaydet, aç, son dosyalar

**Amaç:** Proje dosyasının girdileri, sabitlemeleri ve notu eksiksiz sakladığını doğrulamak.  
**Ön koşul:** Herhangi bir hesap açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | İki farklı hesapta girdileri değiştir. | Başlıkta değişiklik işareti (•) görünür. | | |
| 2 | Ctrl+S ile kaydet, ad ver. | .tmrkpg dosyası yazılır; başlıkta proje adı görünür. | | |
| 3 | Ctrl+N ile yeni proje başlat. | Girdiler varsayılana döner. | | |
| 4 | Ctrl+O ile kaydedilen dosyayı aç. | İki hesabın girdileri ve son açık hesap geri gelir. | | |
| 5 | Dosya > Son dosyalar menüsüne bak. | Dosya listede; tıklayınca açılır. | | |
| 6 | Değişiklik yapıp pencereyi kapat. | Kaydetme sorulur; İptal pencereyi açık bırakır. | | |
| 7 | Başka bir uygulamanın JSON dosyasını .tmrkpg uzantısıyla açmayı dene. | Anlaşılır hata mesajı; uygulama çökmez. | | |

## TP-10 · Sabitle ve karşılaştır

**Amaç:** Sonuçları sabitleyip değişiklikten sonra karşılaştırmanın çalıştığını doğrulamak.  
**Ön koşul:** Düz dişli çifti açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Sabitle düğmesine ya da Ctrl+L bas. | Düğme işaretli; sonuçların yanında sabit değer sütunu açılır. | | |
| 2 | Modülü değiştir. | Değişen sonuçlar altı çizili; sabit değerler yerinde. | | |
| 3 | Proje olarak kaydet ve yeniden aç. | Sabitleme korunur. | | |
| 4 | Sabitlemeyi kaldır. | Karşılaştırma sütunu kaybolur. | | |

## TP-11 · PDF rapor: tek hesap ve proje raporu

**Amaç:** Raporların eksiksiz ve okunur olduğunu doğrulamak.  
**Ön koşul:** Kiriş hesabı açık; PDF okuyucu kurulu.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+P ile rapor al. | Kayıt yeri sorulur; PDF açılır. | | |
| 2 | Raporu incele. | Başlık, tarih, sürüm, uygunluk, görünüm resmi, bölümlü girdi / sonuç tabloları, formüller ve kaynaklar var. | | |
| 3 | Değerleri ekrandakilerle karşılaştır. | Bütün değerler ve birimler aynı. | | |
| 4 | Sonuçları sabitleyip girdiyi değiştir, yeniden rapor al. | Raporda sabit / şimdi sütunları yan yana. | | |
| 5 | Birkaç hesabı olan projede Ctrl+Shift+P ile proje raporu al. | Her hesap ayrı bölüm; içindekiler doğru. | | |
| 6 | Raporu A4 yazıcıya gönder. | Kenar boşlukları doğru, tablo bölünmesi okunur. | | |

## TP-12 · Sonuçları kopyala

**Amaç:** Sonuçların başka programlara doğru biçimde kopyalandığını doğrulamak.  
**Ön koşul:** Herhangi bir hesap açık; bir metin düzenleyici ve Excel açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+Shift+C ile sonuçları kopyala, metin düzenleyiciye yapıştır. | Ad, değer ve birim satır satır; Türkçede ondalık virgül. | | |
| 2 | Aynı metni Excel'e yapıştır. | Değerler ayrı sütunlarda, sayı olarak. | | |
| 3 | Bir sonuç satırına çift tıkla. | Yalnız o değer kopyalanır; “Kopyalandı” bildirimi. | | |
| 4 | Sonuca sağ tıkla, “Formülü kopyala”yı seç. | Formül metni kopyalanır. | | |

## TP-13 · Tema ve dil (tamga)

**Amaç:** Tema ve dil değişikliklerinin her yere uygulandığını doğrulamak.  
**Ön koşul:** tamga kurulu (ortak tercihler); temir kapıg açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Komut paletinden açık temaya geç. | Bütün pencere, çizim ve 3B açık renklere geçer; yazılar okunur. | | |
| 2 | Koyu temaya geri dön. | Koyu tema geri gelir. | | |
| 3 | tamga'da vurgu rengini değiştir. | Seçim vurgusu yeni renkte; varsayılan gri. Mor / eflatun hiçbir yerde yok. | | |
| 4 | Dili İngilizceye çevir. | Menüler, hesap adları, girdiler, sonuçlar ve raporlar İngilizce; ondalık nokta. | | |
| 5 | Türkçeye geri dön. | Bütün metinler Türkçe; ondalık virgül. | | |

## TP-14 · Elektrik Elektronik hesapları

**Amaç:** Elektrik bölümündeki hesapların açıldığını, 2B çizimlerinin ve sonuçlarının doğru olduğunu doğrulamak.  
**Ön koşul:** Uygulama açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+2 ile Elektrik Elektronik bölümüne geç. | Elektrik dersleri ağaçta; Makine dersleri gizli. | | |
| 2 | Her dersin ilk hesabını aç. | 2B devre / tek hat şeması çizilir; 3B düğmesi kapalı. | | |
| 3 | Girdileri değiştir; uygunluk kartına bak. | Sonuçlar güncellenir; kablo, sigorta vb. seçimleri standart değer. | | |
| 4 | İlgili doğrulama prosedürünü (HD-…) uygula. | Bütün adımlar geçer. | | |

## TP-15 · Devre simülatörü

**Amaç:** Gömülü devre simülatörünün açıldığını, devre ve kodun korunduğunu doğrulamak.  
**Ön koşul:** Uygulama açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+5 ile Devre bölümüne geç. | Devre düzenleyici yüklenir; tema uygulamayla aynı. | | |
| 2 | Bir LED, direnç ve Arduino yerleştir, kabloları bağla. | Parçalar yerleşir, bağlantılar çizilir. | | |
| 3 | Örnek “blink” kodunu yaz, Simülasyon'a bas. | LED simülasyonda yanıp söner. | | |
| 4 | Uygulamayı kapatıp aç, Devre bölümüne dön. | Devre ve kod aynen geri gelir. | | |
| 5 | Temayı değiştir. | Devre sayfası yeniden yüklenmeden yeni temaya geçer. | | |

## TP-16 · Gerçek kart: PlatformIO derle, yükle, seri monitör

**Amaç:** Kodun gerçek karta derlenip yüklendiğini ve seri monitörün çalıştığını doğrulamak.  
**Ön koşul:** PlatformIO kurulu (ya da Kart sekmesinden kurulabilir); USB ile bağlı bir Arduino Uno ya da ESP32.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Devre bölümünde “Gerçek kart” çubuğundan kartı ve portu seç. | Kart ve COM portu listede. | | |
| 2 | Derle'ye bas. | Günlükte derleme çıktısı akar, “başarılı” ile biter. (İlk ESP32 derlemesi araç zinciri indirir.) | | |
| 3 | Yükle'ye bas. | Kod karta yüklenir; LED gerçek kartta yanıp söner. | | |
| 4 | Seri monitörü 115200 baud ile aç. | Karttan gelen satırlar görünür; gönderilen metin karta gider. | | |
| 5 | Seri monitör açıkken yeniden yükle. | Port yükleme için kapanır, bitince yeniden açılır; “port meşgul” hatası yok. | | |
| 6 | Kodda bilerek sözdizimi hatası yap, derle. | Hata satırıyla birlikte anlaşılır biçimde gösterilir. | | |

## TP-17 · Kütüphaneler

**Amaç:** Kütüphane arama, kurma ve derlemede kullanmanın çalıştığını doğrulamak.  
**Ön koşul:** İnternet bağlantısı; PlatformIO kurulu.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Kart sekmesinde kütüphaneler listesini aç. | Önerilen 50 kütüphane ve kurulu olanlar görünür. | | |
| 2 | “DHT” ara ve kur. | Kayıt API'sinden sonuç gelir; kurulum biter, kurulu olarak işaretlenir. | | |
| 3 | Koda #include <DHT.h> ekle, derle. | Kütüphane ortak klasörden bulunur, derleme başarılı. | | |
| 4 | Kütüphaneyi kaldır. | Listeden düşer; derleme kütüphane eksik diye uyarır ya da lib_deps ile indirir. | | |

## TP-18 · VS Code bağlantısı

**Amaç:** “VS Code'da aç” ve iki yönlü kod eşitlemesini doğrulamak.  
**Ön koşul:** VS Code ve PlatformIO eklentisi kurulu.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “VS Code'da aç”a bas. | Belgeler\PlatformIO\Projects\temirkapig-<kart> projesi VS Code'da açılır. | | |
| 2 | VS Code'da main.ino'yu değiştirip kaydet. | Değişiklik temir kapıg'daki koda gelir. | | |
| 3 | temir kapıg'da kodu değiştir. | main.ino güncellenir. | | |

## TP-19 · MCP sunucusu (Claude bağlantısı)

**Amaç:** MCP sunucusunun yalnız izinle ve anahtarla çalıştığını doğrulamak.  
**Ön koşul:** Kart sekmesi açık; MCP varsayılan kapalı.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | MCP ayarına bak. | Varsayılan kapalı. | | |
| 2 | MCP'yi aç. | 127.0.0.1:39517/mcp adresi ve anahtar gösterilir. | | |
| 3 | “Claude Code'a ekle” düğmesine bas. | claude mcp add komutu çalışır; Claude Code araç listesinde temirkapig görünür. | | |
| 4 | Claude'dan devreyi okumasını ve derlemesini iste. | Araçlar çalışır; derleme arayüz günlüğünde de görünür. | | |
| 5 | Yanlış anahtarla istek gönder (ör. curl). | 401 yanıtı; işlem yapılmaz. | | |
| 6 | MCP'yi kapat. | Port kapanır; istekler bağlanamaz. | | |

## TP-20 · Doğrulama penceresi

**Amaç:** Doğrulama örneklerinin ve bu test kaydının kendisinin çalıştığını doğrulamak.  
**Ön koşul:** Uygulama açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | F9 ile doğrulama penceresini aç. | Örnekler çalışır; özet çubuğunda “N / N örnek geçti”. | | |
| 2 | Bir örnek seç. | Girdiler, beklenen / bulunan / hata % ve kaynak görünür. | | |
| 3 | “Hesapta aç”a bas. | Ana pencerede hesap o girdilerle açılır; sonuçlar beklenenle aynı. | | |
| 4 | “Yalnız başarısızlar”ı işaretle. | Yalnız kalan örnekler listelenir (hepsi geçtiyse liste boş). | | |
| 5 | “Doğrulama raporu (PDF)” al. | Tarih, sürüm, özet ve bütün örnek tablosu PDF'te. | | |
| 6 | Test prosedürleri sekmesinde bir adımı G, K, A tuşlarıyla işaretle; ↑↓ ile gez. | Durum değişir, sıradaki adıma geçilir; ilerleme çubuğu artar. | | |
| 7 | Pencereyi kapatıp yeniden aç. | Son test turu, notlar ve durumlar aynen yüklenir. | | |
| 8 | “Test kaydı (PDF)” al. | Bütün adımlar, durumlar, notlar, özet ve imza alanı var. | | |

## TP-21 · Birimli girdi ve sonuç gösterim birimi

**Amaç:** Girdiye başka birimle değer yazılabildiğini ve sonuçların seçilen birimde gösterildiğini doğrulamak.  
**Ön koşul:** Mil yorulması hesabı açık, girdiler varsayılan.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Güç girdisine “20 hp” yaz, Enter. | Değer 14,91 kW olur (birim alanın birimine çevrilir). | | |
| 2 | Bir uzunluk girdisine “2,5 cm” yaz; sonra “3 kg” yaz. | İlki 25 mm olur; uyumsuz birim kabul edilmez, kutu eski değerde kalır. | | |
| 3 | Girdi kutusunun üstünde bekle. | İpucunda yazılabilecek birimler listelenir. | | |
| 4 | Döndürme momenti sonucuna sağ tıkla > Gösterim birimi > kN·m. | Sonuç kN·m ile yazılır; çizimdeki etiket de aynı birimde. | | |
| 5 | Başka bir hesapta N·m birimli bir sonuca bak (ör. kama). | O da kN·m gösterilir (tercih birim başınadır). | | |
| 6 | Rapor al (Ctrl+P) ve sonuçları kopyala (Ctrl+Shift+C). | Rapor, CSV ve kopyada aynı gösterim birimi kullanılır. | | |
| 7 | Sıcaklık birimli bir sonuca sağ tıkla (ör. Rankine). | Gösterim birimi menüsü yok (sıcaklık farkı karışmasın). | | |
| 8 | Menüden “(hesap birimi)”ni seç. | Sonuç yeniden N·m ile gösterilir. | | |

## TP-22 · Hesaplar arası aktarım ve canlı bağ

**Amaç:** Bir hesabın sonucunun başka hesabın girdisine aktarıldığını / bağlandığını doğrulamak.  
**Ön koşul:** Mil yorulması hesabı açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Döndürme momenti sonucuna sağ tıkla > “Değeri başka hesaba aktar…”, listede “Kama” › T'yi seç. | Kama hesabı açılır; T girdisi aynı değeri alır, girdi elle değiştirilebilir kalır; kısa bildirim görünür. | | |
| 2 | Mile dön, aynı sonuçta “Başka hesabın girdisine bağla…” ile kamanın T girdisine bağla. | Kamada T girdisi kilitlenir, etiketinde bağ simgesi, ipucunda kaynak yazar. | | |
| 3 | Milde gücü iki katına çıkar, sonra kamayı aç. | Kamada T de iki katına çıkmış, sonuçlar güncel. | | |
| 4 | Kamada T etiketine sağ tıkla > “Kaynak hesaba git”. | Mil hesabı açılır, T sonucu seçili. | | |
| 5 | Kaynağı hedefe bağlamaya çalış (döngü kur). | Uyarı çıkar, bağ kurulmaz. | | |
| 6 | Projeyi kaydet (Ctrl+S), kapat, yeniden aç. | Bağ korunur; proje raporunda girdinin yanında “← kaynak” yazar. | | |
| 7 | Kamada T etiketine sağ tıkla > “Bağı kaldır”. | Girdi yeniden elle değiştirilebilir, son değer kalır. | | |

## TP-23 · Denklem çözücü

**Amaç:** Denklem takımlarının yazarken çözüldüğünü, birim ve parametrik taramanın çalıştığını doğrulamak.  
**Ön koşul:** Uygulama açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+4 ile Denklem çözücüye geç; “x + y = 10” ve “x - y = 2” yaz. | Sonuç sekmesinde x = 6, y = 4. | | |
| 2 | Bir satırı bozuk yaz (ör. “x + = 3”). | Hata satır numarasıyla gösterilir; uygulama çökmez. | | |
| 3 | Örnekler > “Doğrusal olmayan takım”ı yükle; Değişkenler sekmesinde tahmini değiştir. | Takım çözülür; başka tahminle öteki kök bulunabilir. | | |
| 4 | Su buharı işlevi kullan: “h = h_PT(1000, 200)”. | h ≈ 2828 kJ/kg (1 MPa, 200 °C kızgın buhar); birim kendiliğinden gelir. | | |
| 5 | Parametrik sekmesinde bir değişkeni 10 adımda tara. | Tablo ve grafik dolar. | | |
| 6 | Projeyi kaydedip yeniden aç. | Denklemler, tahminler ve tarama ayarları korunur. | | |

## TP-24 · Matematik bölümü

**Amaç:** İstatistik, sayısal yöntem ve doğrusal cebir hesaplarının tablo girdileriyle çalıştığını doğrulamak.  
**Ön koşul:** Uygulama açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+3 ile Matematik ve Bilgisayar bölümüne geç; Ölçüm serisi ve Chauvenet'i aç. | Ortalama, standart sapma ve atılan aykırı değer gösterilir. | | |
| 2 | Excel'den iki sütun kopyalayıp tabloya Ctrl+V ile yapıştır. | Satırlar eklenir, ondalık nokta virgüle çevrilir, sonuçlar güncellenir. | | |
| 3 | Doğrusal denklem takımında matrisi değiştir. | x çözümü ve kalıntı gösterilir; tekil matriste anlaşılır hata. | | |
| 4 | Sayısal integralde f(x) alanına “sin(x)” yaz, a = 0, b = pi. | Sonuç 2'ye çok yakın. | | |

## TP-25 · Malzeme kütüphaneleri

**Amaç:** Çelik ve demir dışı / plastik kütüphanelerinin değer ve notlarını doğrulamak.  
**Ön koşul:** Malzeme dersi açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Alüminyum, bakır, titanyum ve plastik”i aç, EN AW-6082 T6'yı seç. | R_p0,2 250, R_m 290 MPa; kaynak olarak EN 755-2 yazar. | | |
| 2 | Çizimi incele. | Solda R_m – yoğunluk (log–log) dağılımı, çelikler gri; sağda σ–ε eğrisi ve σ_em çizgisi. | | |
| 3 | PA6'yı seç, emniyet katsayısını 1,5 bırak. | Uygunlukta sürünme uyarısı (S ≥ 3 önerisi) çıkar. | | |
| 4 | EN AW-7075'i seç. | Ergitme kaynağına uygun değil uyarısı çıkar. | | |
| 5 | Çelik kütüphanesinde C45'i seç. | Değerler ve notlar önceki sürümle aynı. | | |

## TP-26 · Büyük proje raporu

**Amaç:** Çok hesaplı projede raporun donmadan, ilerleme göstererek ve vazgeçilebilir biçimde üretildiğini doğrulamak.  
**Ön koşul:** En az 20 hesabı olan bir proje açık.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | Ctrl+Shift+P ile proje raporu penceresini aç, “PDF olarak kaydet”. | İlerleme penceresi adımları (3B görünümler, sayfalar, sayfa x / y) gösterir; pencere donmaz. | | |
| 2 | Yeniden başlat, yarıda “Vazgeç”e bas. | İşlem durur, yarım PDF bırakılmaz. | | |
| 3 | 2B kipteyken 3B görünümü olan bir hesabı (ör. dişli) rapora al. | 3B resim raporda var; ekran 3B'ye geçip titremez. | | |
| 4 | Raporda başlıkları incele. | Hiçbir başlık sayfa sonunda yalnız kalmaz; içindekiler sayfa numaraları doğru. | | |

## HD-THERMO · Hesap doğrulama: Termodinamik

**Amaç:** Termodinamik hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Carnot çevrimi” hesabını aç (Termodinamik). Örnek: 652 °C ile 30 °C arasında Carnot makinesi. Şu girdileri gir: T_H = 652 °C; T_L = 30 °C; diğerleri varsayılan. | η = 0,672; T_H = 925,15 K (± %0,2). Kaynak: Çengel & Boles, Termodinamik, Örnek 6-13 (η = %67,2) | | |
| 2 | “Carnot çevrimi” hesabını aç (Termodinamik). Örnek: Isı pompası, 21 °C iç / −6 °C dış. Şu girdileri gir: T_H = 21 °C; T_L = -6 °C; diğerleri varsayılan. | COP_HP = 10,894; COP_R = 9,8944 (± %0,5). Kaynak: Elle hesap: COP_IP = T_H/(T_H − T_L) | | |
| 3 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: İdeal Rankine, 3 MPa / 350 °C / 75 kPa. Şu girdileri gir: p_k = 30 bar; T₃ = 350 °C; p_y = 75 kPa; η_T = 1; η_P = 1; P_net = 10 MW; diğerleri varsayılan. | h₁ = 384,44 kJ/kg; w_P = 3,03 kJ/kg; h₃ = 3116,1 kJ/kg; h₄ = 2403 kJ/kg; x₄ = 0,8861; q_g = 2728,6 kJ/kg; η = 0,26 (± %0,5). Kaynak: Çengel & Boles, Termodinamik, Örnek 10-1 | | |
| 4 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: Kazan 3 MPa / 350 °C, yoğuşturucu 10 kPa. Şu girdileri gir: p_k = 30 bar; T₃ = 350 °C; p_y = 10 kPa; η_T = 1; η_P = 1; P_net = 10 MW; diğerleri varsayılan. | h₁ = 191,81 kJ/kg; h₄ = 2136,1 kJ/kg; x₄ = 0,8128; η = 0,334 (± %0,5). Kaynak: Çengel & Boles, Örnek 10-3 (a) | | |
| 5 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: Kızdırma 600 °C'ye çıkarılınca. Şu girdileri gir: p_k = 30 bar; T₃ = 600 °C; p_y = 10 kPa; η_T = 1; η_P = 1; P_net = 10 MW; diğerleri varsayılan. | h₃ = 3682,8 kJ/kg; h₄ = 2380,3 kJ/kg; x₄ = 0,915; η = 0,373 (± %0,5). Kaynak: Çengel & Boles, Örnek 10-3 (b) | | |
| 6 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: Kazan basıncı 15 MPa'ya çıkarılınca. Şu girdileri gir: p_k = 150 bar; T₃ = 600 °C; p_y = 10 kPa; η_T = 1; η_P = 1; P_net = 10 MW; diğerleri varsayılan. | h₃ = 3583,1 kJ/kg; h₄ = 2115,3 kJ/kg; x₄ = 0,804; η = 0,43 (± %0,5). Kaynak: Çengel & Boles, Örnek 10-3 (c) | | |
| 7 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: Doyma sıcaklığı 1 MPa. Şu girdileri gir: p_k = 10 bar; T₃ = 300 °C; p_y = 10 kPa; η_T = 0,85; η_P = 0,8; P_net = 10 MW; diğerleri varsayılan. | T_d = 179,89 °C (± %0,0001). Kaynak: IAPWS-IF97, doğrulama tablosu 35: T_s(1 MPa) = 453,035632 K | | |
| 8 | “Rankine çevrimi” hesabını aç (Termodinamik). Örnek: Doyma sıcaklığı 10 MPa. Şu girdileri gir: p_k = 100 bar; T₃ = 500 °C; p_y = 10 kPa; η_T = 0,85; η_P = 0,8; P_net = 10 MW; diğerleri varsayılan. | T_d = 311 °C (± %0,0001). Kaynak: IAPWS-IF97, doğrulama tablosu 35: T_s(10 MPa) = 584,149488 K | | |
| 9 | “Otto ve Diesel çevrimi” hesabını aç (Termodinamik). Örnek: İdeal Otto, ε = 8, 17 °C, 800 kJ/kg. Şu girdileri gir: Çevrim = Otto (benzinli); ε = 8; T₁ = 17 °C; p₁ = 1 bar; q_g = 800 kJ/kg; k = 1,4; c_p = 1,005 kJ/(kg·K); diğerleri varsayılan. | η = 0,56473; T₂ = 393,44 °C; p₂ = 18,379 bar; T₃ = 1507,9 °C; w_net = 451,78 kJ/kg; p_e = 6,1972 bar (± %0,5). Kaynak: Çengel & Boles, Örnek 9-2 verileri, soğuk hava standardı (elle) | | |
| 10 | “Otto ve Diesel çevrimi” hesabını aç (Termodinamik). Örnek: İdeal Diesel, ε = 18, kesme oranı 2. Şu girdileri gir: Çevrim = Diesel; ε = 18; T₁ = 26,85 °C; p₁ = 1 bar; q_g = 958,07 kJ/kg; k = 1,4; c_p = 1,005 kJ/(kg·K); diğerleri varsayılan. | η = 0,632; ρ = 2; T₂ = 680,15 °C (± %0,2). Kaynak: Çengel & Boles, Örnek 9-6 (η = %63,2) | | |
| 11 | “Brayton çevrimi (gaz türbini)” hesabını aç (Termodinamik). Örnek: İdeal Brayton, r_p = 8, soğuk hava standardı. Şu girdileri gir: r_p = 8; T₁ = 26,85 °C; T₃ = 1026,85 °C; η_K = 1; η_T = 1; ε_r = 0; k = 1,4; c_p = 1,005 kJ/(kg·K); P_net = 5 MW; diğerleri varsayılan. | η = 0,448; η_i = 0,448 (± %0,2). Kaynak: Çengel & Boles, Örnek 9-5 (sabit özgül ısıyla η = 0,448) | | |
| 12 | “Brayton çevrimi (gaz türbini)” hesabını aç (Termodinamik). Örnek: Kayıplı Brayton, η_K = 0,80, η_T = 0,85. Şu girdileri gir: r_p = 8; T₁ = 26,85 °C; T₃ = 1026,85 °C; η_K = 0,8; η_T = 0,85; ε_r = 0; k = 1,4; c_p = 1,005 kJ/(kg·K); P_net = 5 MW; diğerleri varsayılan. | T₂ = 331,14 °C; T₄ = 531,86 °C; w_K = 305,81 kJ/kg; w_T = 497,46 kJ/kg; w_net = 191,65 kJ/kg; η = 0,27411 (± %0,5). Kaynak: Çengel & Boles, Örnek 9-6 verileri, sabit özgül ısıyla elle hesap | | |
| 13 | “Brayton çevrimi (gaz türbini)” hesabını aç (Termodinamik). Örnek: Rejeneratörlü Brayton, ε_r = 0,80. Şu girdileri gir: r_p = 8; T₁ = 26,85 °C; T₃ = 1026,85 °C; η_K = 0,8; η_T = 0,85; ε_r = 0,8; k = 1,4; c_p = 1,005 kJ/(kg·K); P_net = 5 MW; diğerleri varsayılan. | q_g = 537,81 kJ/kg; η = 0,35635; ṁ = 26,089 kg/s (± %0,5). Kaynak: Çengel & Boles, Örnek 9-7 verileri, sabit özgül ısıyla elle hesap | | |

## HD-CHEM · Hesap doğrulama: Kimya ve yanma

**Amaç:** Kimya ve yanma hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Yanma denklemi ve baca gazı” hesabını aç (Kimya ve yanma). Örnek: Metan, stokiyometrik, kuru hava. Şu girdileri gir: Yakıt = Metan; Hava miktarı = λ (hava fazlalık katsayısı); λ = 1; φ = 0 %; diğerleri varsayılan. | (H/Y)_st = 17,12 kg/kg; CO₂,maks = 11,737 %; x_H2O = 19,011 %; H_u = 50,016 MJ/kg; H_o = 55,528 MJ/kg; T_çiğ = 59,26 °C (± %0,3). Kaynak: Turns, An Introduction to Combustion, Tablo B.1 (CH₄: H_u 50 016, H_o 55 528 kJ/kg, (A/F)st 17,1); elle: CO₂,maks = 1/(1 + 7,52), x_H2O = 2/10,52, p_H2O = 19,26 kPa; Çengel Tablo A-4 (55 °C 15,763, 60 °C 19,947 kPa) logaritmik aradeğer → 59,26 °C | | |
| 2 | “Yanma denklemi ve baca gazı” hesabını aç (Kimya ve yanma). Örnek: Propan, %50 hava fazlası. Şu girdileri gir: Yakıt = Propan; Hava miktarı = λ (hava fazlalık katsayısı); λ = 1,5; φ = 0 %; diğerleri varsayılan. | (H/Y)_st = 15,571 kg/kg; H/Y = 23,357 kg/kg; O₂,k = 7,418 %; H_u = 46,357 MJ/kg (± %0,3). Kaynak: Turns Tablo B.1 (C₃H₈ H_u 46 357 kJ/kg); elle: C₃H₈ + 7,5(O₂ + 3,76 N₂) → 3 CO₂ + 4 H₂O + 2,5 O₂ + 28,2 N₂; (H/Y)st = 5·4,76·28,851/44,097; O₂,k = 2,5/33,7 | | |
| 3 | “Yanma denklemi ve baca gazı” hesabını aç (Kimya ve yanma). Örnek: Hidrojen. Şu girdileri gir: Yakıt = Hidrojen; Hava miktarı = λ (hava fazlalık katsayısı); λ = 1; φ = 0 %; diğerleri varsayılan. | (H/Y)_st = 34,06 kg/kg; H_u = 119,95 MJ/kg; H_o = 141,78 MJ/kg (± %0,3). Kaynak: Turns Tablo B.1 (H₂: H_u 119 950, H_o 141 780 kJ/kg); elle: (H/Y)st = 0,5·4,76·28,851/2,016 | | |
| 4 | “Yanma denklemi ve baca gazı” hesabını aç (Kimya ve yanma). Örnek: O₂ ölçümünden λ (metan, %3 O₂). Şu girdileri gir: Yakıt = Metan; Hava miktarı = Ölçülen O₂ (kuru); O₂ = 3 %; φ = 0 %; diğerleri varsayılan. | λ = 1,1491; CO₂,k = 10,061 % (± %0,2). Kaynak: Elle: kuru gaz 1 + 7,52λ + 2(λ − 1) = 9,52λ − 1; 2(λ − 1)/(9,52λ − 1) = 0,03 → λ = 1,97/1,7108; CO₂,k = 1/(9,52λ − 1) | | |
| 5 | “Adyabatik alev sıcaklığı” hesabını aç (Kimya ve yanma). Örnek: Metan / hava, λ = 1, 298 K, 1 atm. Şu girdileri gir: Yakıt = Metan; λ = 1; T_yakıt = 25 °C; T_hava = 25 °C; φ = 0 %; P = 101,325 kPa; diğerleri varsayılan. | T_ad = 2226 K (± %0,3). Kaynak: Turns, Tablo B.1: CH₄ adyabatik alev sıcaklığı 2226 K (denge) | | |
| 6 | “Adyabatik alev sıcaklığı” hesabını aç (Kimya ve yanma). Örnek: Propan / hava, λ = 1. Şu girdileri gir: Yakıt = Propan; λ = 1; T_yakıt = 25 °C; T_hava = 25 °C; φ = 0 %; P = 101,325 kPa; diğerleri varsayılan. | T_ad = 2267 K (± %0,3). Kaynak: Turns, Tablo B.1: C₃H₈ 2267 K | | |
| 7 | “Adyabatik alev sıcaklığı” hesabını aç (Kimya ve yanma). Örnek: Hidrojen / hava, λ = 1. Şu girdileri gir: Yakıt = Hidrojen; λ = 1; T_yakıt = 25 °C; T_hava = 25 °C; φ = 0 %; P = 101,325 kPa; diğerleri varsayılan. | T_ad = 2383 K (± %0,3). Kaynak: Turns, Tablo B.1: H₂ 2383 K | | |
| 8 | “Kazan verimi (baca gazı analizi)” hesabını aç (Kimya ve yanma). Örnek: Doğal gaz kazanı, Siegert. Şu girdileri gir: Yakıt = Doğal gaz (tipik); Hava miktarı = Ölçülen O₂ (kuru); O₂ = 3 %; T_bg = 180 °C; CO = 0 ppm; q_y = 0 %; T_hava = 20 °C; φ = 0 %; diğerleri varsayılan. | q_A,S = 7,3067 % (± %0,2). Kaynak: Elle, 1. BImSchV doğal gaz katsayıları A₂ = 0,66, B = 0,009: (180 − 20)·(0,66/18 + 0,009) = 7,307 | | |

## HD-ENGINE · Hesap doğrulama: Motorlar ve itki

**Amaç:** Motorlar ve itki hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Motor performansı ve ısı bilançosu” hesabını aç (Motorlar ve itki). Örnek: 4 silindirli benzinli, dinamometre noktası (elle). Şu girdileri gir: Çevrim = 4 zamanlı; z = 4; D = 86 mm; s = 86 mm; ε = 10,5; n = 5500 1/min; Yük verisi = Döndürme momenti; M_d = 180 N·m; p_mr = 0 bar; Yakıt = Benzin; ṁ_y = 27 kg/h; Hava verisi = Ölçülen hava debisi; ṁ_h = 370 kg/h; p_e = 100 kPa; T_e = 25 °C; diğerleri varsayılan. | V_H = 1,9982 L; c_m = 15,767 m/s; P_e = 103,67 kW; p_me = 11,32 bar; p_mr = 3,3075 bar; p_mi = 14,627 bar; b_e = 260,44 g/kWh; η_e = 31,203 %; (H/Y)_st = 14,715 kg/kg; λ = 0,9313; λ_d = 96,044 %; P_L = 51,882 kW/L (± %0,2). Kaynak: Elle (ayrı betik): V_H = 4·π·0,086²/4·0,086; P = 2π·(5500/60)·180; p_me = 2P/(V_H·n); Barnes-Moss p_mr = 97 + 15·5,5 + 5·5,5² kPa; b_e = 27/P; η_e = P/(ṁ_y·44,3 MJ/kg); (H/Y)_st = (0,855/12,011 + 0,145/(4·1,008))·(31,998 + 3,76·28,014) = 14,715; ρ = 100/(0,287 05·298,15), λ_d = 2·ṁ_h/(ρ·V_H·n) | | |
| 2 | “Motor performansı ve ısı bilançosu” hesabını aç (Motorlar ve itki). Örnek: Motorin, güçten ve λ'dan (elle). Şu girdileri gir: Çevrim = 4 zamanlı; z = 6; D = 120 mm; s = 140 mm; ε = 17; n = 1800 1/min; Yük verisi = Efektif güç; P_e = 250 kW; p_mr = 1,5 bar; Yakıt = Motorin; ṁ_y = 52 kg/h; Hava verisi = λ (lambda sondası); λ = 1,6; p_e = 250 kPa; T_e = 45 °C; T_eg = 450 °C; diğerleri varsayılan. | V_H = 9,5002 L; p_me = 17,544 bar; p_mi = 19,044 bar; b_e = 208 g/kWh; η_e = 40,25 %; (H/Y)_st = 14,556 kg/kg; H/Y = 23,29 kg/kg; Q̇_y = 621,11 kW (± %0,2). Kaynak: Elle (ayrı betik): V_H = 6·π·0,12²/4·0,14; p_me = 2·250/(V_H·30) kPa; b_e = 52/250 kg/kWh; Q̇_y = 52/3600·43 MJ/kg; (H/Y)_st = (0,862/12,011 + 0,138/(4·1,008))·137,33, H/Y = 1,6·(H/Y)_st | | |
| 3 | “Motor çevrimi benzetimi (Wiebe, Woschni)” hesabını aç (Motorlar ve itki). Örnek: Oktan, λ = 1: silindir dolgusu ve çevrim yakıtı (elle). Şu girdileri gir: D = 86 mm; s = 86 mm; ε = 10,5; Yakıt = Oktan (sıvı); λ = 1; p₁ = 100 kPa; T₁ = 50 °C; x_r = 4 %; diğerleri varsayılan. | m_d = 620,45 mg; m_y = 37,163 mg (± %0,1). Kaynak: Elle (ayrı betik): C₈H₁₈ + 12,5 (O₂ + 3,76 N₂); M_taze = 1830,9 / 60,5 = 30,264, M_ürün = 1830,9 / 64 = 28,608 g/mol; artık %4: M = 1 / (0,96/30,264 + 0,04/28,608) = 30,192, R = 275,38 J/(kg·K); V₁ = π/4·0,086²·0,086·10,5/9,5; m_d = 100 kPa·V₁ / (R·323,15 K) = 620,45 mg; m_y = 0,96·m_d·114,23/1830,9 = 37,163 mg | | |
| 4 | “Turbojet çevrimi” hesabını aç (Motorlar ve itki). Örnek: Mattingly modeli: M₀ = 2, 11 km, yakınsak-ıraksak. Şu girdileri gir: Gaz modeli = Sabit c_p, iki bölge (Mattingly); H = 11000 m; M₀ = 2; π_K = 10; T_t4 = 1800 K; h_PR = 42,8 MJ/kg; c_pc = 1,004 kJ/(kg·K); γ_c = 1,4; c_pt = 1,239 kJ/(kg·K); γ_t = 1,3; Lüle = Yakınsak-ıraksak (tam genişleme); diğerleri varsayılan. | T_t3 = 810,01 K; P_t3 = 1605,3 kPa; f = 0,035299; T_t5 = 1467,9 K; π_T = 0,37457; V₉ = 1380,9 m/s; M₉ = 2,7102; T₉ = 698,42 K; F/ṁ₀ = 839,67 N·s/kg; S = 42,038 g/(kN·s) (± %0,01). Kaynak: Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), π_T = τ_T^(γ_t/((γ_t−1)·e_T)); P₉ = P₀, η_r = 1 − 0,075(M₀ − 1)^1,35; ISA 11 km: 216,65 K, 22,632 kPa | | |
| 5 | “Turbojet çevrimi” hesabını aç (Motorlar ve itki). Örnek: Mattingly modeli: deniz seviyesi statik, tıkalı yakınsak lüle. Şu girdileri gir: Gaz modeli = Sabit c_p, iki bölge (Mattingly); H = 0 m; M₀ = 0; π_K = 12; T_t4 = 1400 K; h_PR = 42,8 MJ/kg; c_pc = 1,004 kJ/(kg·K); γ_c = 1,4; c_pt = 1,239 kJ/(kg·K); γ_t = 1,3; Lüle = Yakınsak (tıkanabilir); diğerleri varsayılan. | f = 0,027016; T_t5 = 1124,2 K; P₉ = 212,74 kPa; T₉ = 977,58 K; V₉ = 602,8 m/s; F/ṁ₀ = 868,49 N·s/kg; F = 43,424 kN; S = 31,108 g/(kN·s) (± %0,01). Kaynak: Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), π_T = τ_T^(γ_t/((γ_t−1)·e_T)); tıkalı lüle: P_t9/P₉ = ((γ_t + 1)/2)^(γ_t/(γ_t − 1)), M₉ = 1, basınç itkisi (1 + f)·R_t·T₉/V₉·(1 − P₀/P₉) | | |
| 6 | “Turbojet çevrimi” hesabını aç (Motorlar ve itki). Örnek: Mattingly modeli: art yakıcı, M₀ = 1,5, 9 km. Şu girdileri gir: Gaz modeli = Sabit c_p, iki bölge (Mattingly); H = 9000 m; M₀ = 1,5; π_K = 15; T_t4 = 1700 K; h_PR = 42,8 MJ/kg; c_pc = 1,004 kJ/(kg·K); γ_c = 1,4; c_pt = 1,239 kJ/(kg·K); γ_t = 1,3; Lüle = Yakınsak-ıraksak (tam genişleme); Art yakıcı = Var; T_t7 = 2100 K; diğerleri varsayılan. | f = 0,032695; f_AB = 0,025537; T_t5 = 1340,4 K; V₉ = 1551,6 m/s; F/ṁ₀ = 1186,4 N·s/kg; S = 49,083 g/(kN·s) (± %0,01). Kaynak: Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), π_T = τ_T^(γ_t/((γ_t−1)·e_T)); art yakıcı: f_AB = (1 + f)(τ_λAB − τ_λ·τ_T)/(η_AB·h_PR/(c_pc·T₀) − τ_λAB), τ_λAB = c_pt·T_t7/(c_pc·T₀); ISA 9 km: 229,65 K, 30,742 kPa | | |
| 7 | “Turbofan çevrimi (ayrık lüleler)” hesabını aç (Motorlar ve itki). Örnek: Mattingly modeli: seyir, α = 5,5, yakınsak-ıraksak. Şu girdileri gir: Gaz modeli = Sabit c_p, iki bölge (Mattingly); h_PR = 42,8 MJ/kg; c_pc = 1,004 kJ/(kg·K); γ_c = 1,4; c_pt = 1,239 kJ/(kg·K); γ_t = 1,3; Lüle = Yakınsak-ıraksak (tam genişleme); diğerleri varsayılan. | T_t13 = 286,74 K; T_t3 = 725,92 K; f = 0,027884; T_t5 = 942,42 K; π_T = 0,10669; V₉ = 827,48 m/s; V₁₉ = 354,41 m/s; F_ç = 14,158 kN; F_F = 14,897 kN; F/ṁ₀ = 193,7 N·s/kg; S = 22,147 g/(kN·s) (± %0,01). Kaynak: Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), π_T = τ_T^(γ_t/((γ_t−1)·e_T)); fan lülesi: T₁₉/T₀ = τ_r·τ_F/(P_t19/P₁₉)^((γ_c−1)/γ_c); H = 10 700 m, M₀ = 0,8, π_K = 30, π_F = 1,6, T_t4 = 1500 K | | |
| 8 | “Turbofan çevrimi (ayrık lüleler)” hesabını aç (Motorlar ve itki). Örnek: Mattingly modeli: seyir, iki lüle de tıkalı. Şu girdileri gir: Gaz modeli = Sabit c_p, iki bölge (Mattingly); h_PR = 42,8 MJ/kg; c_pc = 1,004 kJ/(kg·K); γ_c = 1,4; c_pt = 1,239 kJ/(kg·K); γ_t = 1,3; Lüle = Yakınsak (tıkanabilir); diğerleri varsayılan. | P₉ = 58,239 kPa; V₉ = 551,91 m/s; P₁₉ = 29,655 kPa; V₁₉ = 309,78 m/s; F/ṁ₀ = 189,6 N·s/kg; S = 22,625 g/(kN·s) (± %0,01). Kaynak: Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), π_T = τ_T^(γ_t/((γ_t−1)·e_T)); tıkalı lüleler: çekirdekte γ_t, fanda γ_c ile kritik basınç oranı | | |

## HD-FLUIDS · Hesap doğrulama: Akışkanlar mekaniği

**Amaç:** Akışkanlar mekaniği hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Boruda basınç kaybı” hesabını aç (Akışkanlar mekaniği). Örnek: Yağ, laminer akış (Re = 500). Şu girdileri gir: ρ = 900 kg/m³; μ = 0,09 Pa·s; V = 1 m/s; D = 50 mm; L = 100 m; ε = 0,045 mm; diğerleri varsayılan. | Re = 500; f = 0,128; Δp = 115,2 kPa; h_f = 13,052 m; Q = 1,9635 L/s (± %0,0001). Kaynak: Çengel & Cimbala, Hagen–Poiseuille f = 64/Re (elle) | | |
| 2 | “Boruda basınç kaybı” hesabını aç (Akışkanlar mekaniği). Örnek: Su, türbülanslı akış, ticari çelik boru. Şu girdileri gir: ρ = 998 kg/m³; μ = 0,001002 Pa·s; V = 2 m/s; D = 50 mm; L = 10 m; ε = 0,045 mm; diğerleri varsayılan. | Re = 99601; f = 0,021841; Δp = 8,7189 kPa; h_f = 0,89086 m (± %1,5). Kaynak: Colebrook–White ile elle (modül Swamee–Jain, ±%1,5) | | |
| 3 | “Boru hattı ve pompa gücü” hesabını aç (Akışkanlar mekaniği). Örnek: 100 mm hat, 200 m, 20 m yükseklik. Şu girdileri gir: ρ = 998 kg/m³; μ = 0,001002 Pa·s; Q = 36 m³/h; D = 100 mm; L = 200 m; ε = 0,045 mm; Δz = 20 m; Δp = 0 bar; 90° dirsek sayısı (K = 0,75) = 0; Sürgülü vana sayısı (K = 0,2) = 0; Çekvalf sayısı (K = 2) = 0; K_d = 0; η = 0,75; diğerleri varsayılan. | V = 1,2732 m/s; Re = 126816; h_f = 3,2254 m; H = 23,225 m; P_h = 2,2731 kW; P = 3,0308 kW (± %1,5). Kaynak: Darcy–Weisbach + Colebrook ile elle (±%1,5) | | |
| 4 | “Boru hattı ve pompa gücü” hesabını aç (Akışkanlar mekaniği). Örnek: Yerel kayıplar: 4 dirsek, 2 vana, çekvalf. Şu girdileri gir: ρ = 998 kg/m³; μ = 0,001002 Pa·s; Q = 18 m³/h; D = 50 mm; L = 0,01 m; ε = 0,045 mm; Δz = 0 m; Δp = 1 bar; 90° dirsek sayısı (K = 0,75) = 4; Sürgülü vana sayısı (K = 0,2) = 2; Çekvalf sayısı (K = 2) = 1; K_d = 1; η = 0,7; diğerleri varsayılan. | V = 2,5465 m/s; ΣK = 6,4; h_m = 2,116 m (± %0,1). Kaynak: Elle: ΣK·v²/2g, K değerleri Çengel & Cimbala Tablo 8-4 | | |
| 5 | “Debi ölçümü: orifis, lüle, venturi” hesabını aç (Akışkanlar mekaniği). Örnek: Orifis β = 0,5, köşe basınç alma. Şu girdileri gir: Ölçer = orifis (köşe basınç alma); D = 200 mm; d = 100 mm; Δp = 50 kPa; ρ = 998 kg/m³; μ = 0,001002 Pa·s; diğerleri varsayılan. | β = 0,5; E = 1,0328; C = 0,60491; Q = 176,82 m³/h; Re_D = 311441 (± %0,1). Kaynak: ISO 5167-2 Reader-Harris/Gallagher, yinelemeli elle hesap | | |
| 6 | “Debi ölçümü: orifis, lüle, venturi” hesabını aç (Akışkanlar mekaniği). Örnek: ISA 1932 lülesi β = 0,7. Şu girdileri gir: Ölçer = ISA 1932 lülesi; D = 100 mm; d = 70 mm; Δp = 20 kPa; ρ = 998 kg/m³; μ = 0,001002 Pa·s; diğerleri varsayılan. | C = 0,93721; Q = 94,3 m³/h (± %0,1). Kaynak: ISO 5167-3, yinelemeli elle hesap | | |
| 7 | “Debi ölçümü: orifis, lüle, venturi” hesabını aç (Akışkanlar mekaniği). Örnek: Klasik venturi β = 0,5. Şu girdileri gir: Ölçer = klasik venturi; D = 150 mm; d = 75 mm; Δp = 10 kPa; ρ = 998 kg/m³; μ = 0,001002 Pa·s; diğerleri varsayılan. | C = 0,995; Q = 73,165 m³/h; Δϖ = 1,2 kPa (± %0,01). Kaynak: ISO 5167-4: C = 0,995, kalıcı kayıp %12 (elle) | | |

## HD-CVOL · Hesap doğrulama: Kontrol hacmi

**Amaç:** Kontrol hacmi hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Jetin plakaya ve kanada çarpması” hesabını aç (Kontrol hacmi). Örnek: Sabit dik plaka: 10 kg/s, 20 m/s → 200 N. Şu girdileri gir: ρ = 1000 kg/m³; d = 25,2313 mm; V = 20 m/s; diğerleri varsayılan. | ṁ = 10 kg/s; F_x = 200 N; P = 0 kW (± %1). Kaynak: Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-7 (sabit plakaya çarpan su jeti, F_R = 200 N) | | |
| 2 | “Jetin plakaya ve kanada çarpması” hesabını aç (Kontrol hacmi). Örnek: Kanat dizisi β = 165°, u = V/2 (elle). Şu girdileri gir: Çarpma yüzeyi = eğri kanat; Hareketli yüzey = kanat dizisi (çark); ρ = 1000 kg/m³; d = 50 mm; V = 25 m/s; u = 12,5 m/s; β = 165 °; k = 1; diğerleri varsayılan. | ṁ = 49,087 kg/s; F_x = 1206,3 N; F_y = 158,81 N; P = 15,079 kW; η = 98,296 % (± %1). Kaynak: Elle: ṁ = 1000·π·0,05²/4·25 = 49,087 kg/s; F_x = ṁ·(V − u)·(1 − cos 165°) = 49,087·12,5·1,96593 = 1206,3 N; F_y = ṁ·12,5·sin 165° = 158,8 N; P = F_x·u = 15,08 kW; η = P/(ṁV²/2) = %98,30 | | |
| 3 | “Jetin plakaya ve kanada çarpması” hesabını aç (Kontrol hacmi). Örnek: Eğik plaka θ = 30°, sabit (elle). Şu girdileri gir: Çarpma yüzeyi = eğik düz plaka; ρ = 1000 kg/m³; d = 50 mm; V = 25 m/s; θ = 30 °; diğerleri varsayılan. | ṁ_1 = 45,799 kg/s; ṁ_2 = 3,2882 kg/s; F_x = 306,8 N; F = 613,59 N (± %1). Kaynak: Elle (White, örnek 3.8 bağıntıları): F_n = ṁV·sin θ = 49,087·25·0,5 = 613,6 N; F_x = F_n·sin θ; ṁ_1 = ṁ(1 + cos θ)/2 = 45,80 kg/s | | |
| 4 | “Boru dirseği ve redüksiyon: ankraj kuvveti” hesabını aç (Kontrol hacmi). Örnek: Saptıran dirsek: 14 kg/s, 30° yukarı, atmosfere boşaltma. Şu girdileri gir: Dirsek düzlemi = düşey düzlem (yukarı saptırır); Bilinen basınç = çıkış basıncı bilinir; ρ = 1000 kg/m³; Q = 14 L/s; D_1 = 119,949 mm; D_2 = 29,8541 mm; θ = 30 °; p_2 = 0 kPa; Δz = 0,3 m; K = 0; β = 1,03; m_d = 0 kg; diğerleri varsayılan. | p_1 = 202,2 kPa; F_Rx = -2053 N; F_Ry = 144,2 N (± %1). Kaynak: Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-8: P_1,gösterge = 202,2 kPa, F_Rx = −2053 N, F_Rz = 144,2 N | | |
| 5 | “Boru dirseği ve redüksiyon: ankraj kuvveti” hesabını aç (Kontrol hacmi). Örnek: Ters dirsek 180°. Şu girdileri gir: Dirsek düzlemi = düşey düzlem (yukarı saptırır); Bilinen basınç = çıkış basıncı bilinir; ρ = 1000 kg/m³; Q = 14 L/s; D_1 = 119,949 mm; D_2 = 29,8541 mm; θ = 180 °; p_2 = 0 kPa; Δz = 0,3 m; K = 0; β = 1,03; m_d = 0 kg; diğerleri varsayılan. | p_1 = 202,2 kPa; F_Rx = -2591 N (± %1). Kaynak: Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-9: F_Rx = −2591 N | | |
| 6 | “Boru dirseği ve redüksiyon: ankraj kuvveti” hesabını aç (Kontrol hacmi). Örnek: Yatay 90° dirsek, eşit çap, K = 0 (elle). Şu girdileri gir: ρ = 1000 kg/m³; Q = 40 L/s; D_1 = 150 mm; D_2 = 150 mm; θ = 90 °; p_1 = 300 kPa; K = 0; β = 1; m_d = 40 kg; diğerleri varsayılan. | F_Rx = -5392 N; F_Ry = 5392 N; F_Rz = 392,27 N (± %1). Kaynak: Elle: A = 0,017 671 m², V = 2,2635 m/s, ṁ = 40 kg/s, p_2 = p_1; F_Rx = −(ṁV + p·A) = −(90,54 + 5301,4) = −5392 N; F_Ry = ṁV + p·A = 5392 N; F_Rz = 40·9,80665 = 392,3 N | | |
| 7 | “Tank doldurma ve boşaltma” hesabını aç (Kontrol hacmi). Örnek: Silindirik tankın boşalması: 4 ft → 2 ft, 0,5 in jet. Şu girdileri gir: D_t = 0,9144 m; H_t = 1,2192 m; h_0 = 1,2192 m; h_2 = 0,6096 m; Çıkış ağzı = ideal, Torricelli (C_d = 1); d = 12,7 mm; Q_g = 0 L/s; diğerleri varsayılan. | t = 12,62 dk (± %1). Kaynak: Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 5 çözümlü örnek (silindirik su tankının boşalması): t = 757 s | | |
| 8 | “Tank doldurma ve boşaltma” hesabını aç (Kontrol hacmi). Örnek: Girişli tank: Q_g = 1 L/s, C_d = 0,61 (elle). Şu girdileri gir: h_2 = 0,8 m; Q_g = 1 L/s; diğerleri varsayılan. | h_d = 0,56866 m; Q_ç = 1,7791 L/s; t = 43,41 dk (± %1). Kaynak: Elle: k = 0,61·π·0,025²/4·√(2·9,80665) = 1,3261·10⁻³; h_d = (0,001/k)² = 0,5687 m; Q_ç = k·√1,8 = 1,779 L/s; 1,8 → 0,8 m süresi ayrı betikte Euler tümlevi (dt = 0,01 s): 43,41 dk | | |
| 9 | “Roket itkisi ve Tsiolkovsky Δv” hesabını aç (Kontrol hacmi). Örnek: Tsiolkovsky: I_sp = 300 s, MR = 3. Şu girdileri gir: ṁ = 10 kg/s; vₑ = 2941,99 m/s; pₑ = 101,325 kPa; pₐ = 101,325 kPa; m_0 = 3000 kg; m_p = 2000 kg; diğerleri varsayılan. | I_sp = 300 s; Δv = 3232,1 m/s; F = 29,42 kN; t_y = 200 s (± %1). Kaynak: Elle: Δv = I_sp·g_0·ln MR = 300·9,80665·ln 3 = 3232,1 m/s (Sutton, denk. 4-6) | | |
| 10 | “Roket itkisi ve Tsiolkovsky Δv” hesabını aç (Kontrol hacmi). Örnek: Basınç itkisi: pₑ = 80 kPa, Dₑ = 400 mm (elle). Şu girdileri gir: ; diğerleri varsayılan. | F_m = 130 kN; F_p = -2,6798 kN; F = 127,32 kN; I_sp = 259,66 s; v_b = 2379,3 m/s; h_b = 62,248 km; h_max = 350,89 km (± %1). Kaynak: Elle: F_m = 50·2600 = 130 kN; F_p = (80 − 101,325)·π·0,4²/4 = −2,680 kN; I_sp = 127 320/(50·9,80665) = 259,7 s; v_b ve h_b ayrı betikte sayısal tümlevle (dt = 1 ms) doğrulandı: 2379 m/s, 62,25 km | | |
| 11 | “Açık sistemde enerji dengesi (sürekli akış)” hesabını aç (Kontrol hacmi). Örnek: Buhar türbini 4 MPa 450 °C → 20 kPa, η = 0,85. Şu girdileri gir: V_1 = 30 m/s; V_2 = 30 m/s; diğerleri varsayılan. | h_1 = 3331,2 kJ/kg; h_2 = 2442,9 kJ/kg; Ẇ = 8882,7 kW (± %1). Kaynak: Çengel & Boles tablo A-5 / A-6 ile elle: h_1 = 3331,2, s_1 = 6,9386; 20 kPa'da x_2s = 0,8631, h_2s = 2286,2; h_2 = 3331,2 − 0,85·1045,0 = 2442,95 kJ/kg; Ẇ = 10·888,25 = 8882,5 kW | | |
| 12 | “Açık sistemde enerji dengesi (sürekli akış)” hesabını aç (Kontrol hacmi). Örnek: Hava kompresörü 100 kPa 27 °C → 800 kPa, η = 0,8 (elle). Şu girdileri gir: Cihaz = kompresör / pompa; Akışkan = ideal gaz; ṁ_1 = 1 kg/s; p_1 = 100 kPa; T_1 = 26,85 °C; V_1 = 0 m/s; p_2 = 800 kPa; η_s = 0,8; V_2 = 0 m/s; diğerleri varsayılan. | T_2s = 270,28 °C; T_2 = 331,14 °C; Ẇ = -305,81 kW (± %1). Kaynak: Elle (Çengel & Boles, bölüm 7): T_2s = 300·8^(0,4/1,4) = 543,43 K; T_2 = 300 + 243,43/0,8 = 604,29 K; Ẇ = −1,005·304,29 = −305,8 kW | | |

## HD-TURBO · Hesap doğrulama: Pompa ve türbinler

**Amaç:** Pompa ve türbinler hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Santrifüj pompa çarkı” hesabını aç (Pompa ve türbinler). Örnek: Çark D₂ = 320 mm, β₂ = 22,5°, 7 kanat. Şu girdileri gir: Q = 180 m³/h; n = 1450 d/dk; D₁ = 150 mm; D₂ = 320 mm; b₁ = 40 mm; b₂ = 20 mm; β₂ = 22,5 °; z = 7; η_h = 0,8; η = 0,7; ρ = 1000 kg/m³; diğerleri varsayılan. | u₂ = 24,295 m/s; c_m2 = 2,4868 m/s; c_u2∞ = 18,291 m/s; H_th∞ = 45,299 m; σ = 0,84157; H = 28,613 m; β₁ = 13,112 °; P = 20,05 kW (± %0,1). Kaynak: Euler denklemi + Wiesner kayması, elle (Gülich, Centrifugal Pumps) | | |
| 2 | “Pompa çalışma noktası” hesabını aç (Pompa ve türbinler). Örnek: Tek pompa, parabolik sistem eğrisi. Şu girdileri gir: H₀ = 40 m; Q_n = 100 m³/h; H_n = 30 m; η_max = 0,8; H_st = 10 m; h_v = 10 m; Bağlantı = tek pompa; ρ = 1000 kg/m³; diğerleri varsayılan. | Q = 122,47 m³/h; H = 25 m; η = 0,75959; P = 10,984 kW (± %0,1). Kaynak: Çengel & Cimbala, bölüm 14-2 yöntemi, elle | | |
| 3 | “Pompa çalışma noktası” hesabını aç (Pompa ve türbinler). Örnek: İki pompa paralel. Şu girdileri gir: H₀ = 40 m; Q_n = 100 m³/h; H_n = 30 m; η_max = 0,8; H_st = 10 m; h_v = 10 m; Bağlantı = iki paralel; ρ = 1000 kg/m³; diğerleri varsayılan. | Q = 154,92 m³/h; H = 34 m; η = 0,75936; P = 18,902 kW (± %0,1). Kaynak: Elle: H = H₀ − a(Q/2)² | | |
| 4 | “Pompa çalışma noktası” hesabını aç (Pompa ve türbinler). Örnek: İki pompa seri. Şu girdileri gir: H₀ = 40 m; Q_n = 100 m³/h; H_n = 30 m; η_max = 0,8; H_st = 10 m; h_v = 10 m; Bağlantı = iki seri; ρ = 1000 kg/m³; diğerleri varsayılan. | Q = 152,75 m³/h; H = 33,333 m; η = 0,57737; P = 24,031 kW (± %0,1). Kaynak: Elle: H = 2(H₀ − aQ²) | | |
| 5 | “Özgül hız ve kavitasyon” hesabını aç (Pompa ve türbinler). Örnek: Q = 360 m³/h, H = 50 m, 2900 d/dk. Şu girdileri gir: Q = 360 m³/h; H = 50 m; n = 2900 d/dk; p₀ = 1,013 bar; p_v = 2,34 kPa; z_s = 3 m; h_s = 1,5 m; NPSH_g = 4 m; ρ = 998 kg/m³; diğerleri varsayılan. | n_q = 48,772; n_s = 178,02; NPSH_m = 5,6079 m; Δ = 1,6079 m (± %0,1). Kaynak: Elle: n_q = n·√Q / H^0,75 (Gülich), NPSH_m | | |
| 6 | “Pelton türbini” hesabını aç (Pompa ve türbinler). Örnek: Pelton, H = 500 m, 4 jet. Şu girdileri gir: H = 500 m; Q = 1,2 m³/s; n = 600 d/dk; z_j = 4; c_v = 0,97; k_u = 0,47; β₂ = 170 °; k_w = 0,9; ρ = 1000 kg/m³; diğerleri varsayılan. | c₁ = 96,074 m/s; u = 46,551 m/s; D = 1481,8 mm; d_j = 63,054 mm; P = 5218,4 kW; η_h = 0,88657 (± %0,1). Kaynak: Elle: hız üçgenleri (Dixon, Fluid Mechanics of Turbomachinery) | | |

## HD-FLUIDPOWER · Hesap doğrulama: Hidrolik ve pnömatik

**Amaç:** Hidrolik ve pnömatik hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Hidrolik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Ø100 / Ø56, 160 bar kuvvetler. Şu girdileri gir: p = 160 bar; D (Piston çapı (ISO 3320)) = Ø100; d (Mil çapı (ISO 3320)) = Ø56; η_hm = 1; diğerleri varsayılan. | A₁ = 78,54 cm²; A₂ = 53,91 cm²; F₁ = 125,7 kN; F₂ = 86,3 kN (± %0,5). Kaynak: Bosch Rexroth CDT3 kataloğu alan / kuvvet tablosu: Ø100/56, 160 bar → 125,6 kN / 86,3 kN | | |
| 2 | “Hidrolik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Varsayılan: boyutlandırma ve Euler burkulması. Şu girdileri gir: ; diğerleri varsayılan. | D_ger = 64,717 mm; D_std = 80 mm; F₁ = 76,404 kN; Q = 30,159 L/min; P_m = 9,4617 kW; F_k = 640,36 kN; S_k = 8,3812 (± %0,2). Kaynak: Elle hesap: D = √(4·50000/(π·16·0,95)), Q = π·80²/4·100·60/10⁶, F_k = π²·210000·(π·56⁴/64)/1250² | | |
| 3 | “Hidrolik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Kısa mil: Tetmajer bölgesi. Şu girdileri gir: D (Piston çapı (ISO 3320)) = Ø125; d (Mil çapı (ISO 3320)) = Ø63; s = 500 mm; L_kapalı = 500 mm; diğerleri varsayılan. | λ = 63,492; F_k = 921,57 kN (± %0,2). Kaynak: Elle hesap (Rexroth): λ = 4·1000/63 < λ_g = 70,6 → F_k = π·63²/4·(335 − 0,62·λ) | | |
| 4 | “Pnömatik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Ø50, 6 bar teorik kuvvetler. Şu girdileri gir: ; diğerleri varsayılan. | F₁,th = 1178 N; F₂,th = 990 N (± %0,2). Kaynak: Festo DSBC-50 kataloğu: 6 bar'da teorik itme 1178 N, çekme 990 N | | |
| 5 | “Pnömatik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Hava tüketimi, hortumsuz. Şu girdileri gir: s = 100 mm; L_h = 0 m; diğerleri varsayılan. | V_ç = 2,5012 Nl; Q = 25,012 Nl/min (± %0,2). Kaynak: Elle hesap: (A₁ + A₂)·s·(6 + 1,013)/1,013, n = 10 1/min | | |
| 6 | “Pnömatik silindir” hesabını aç (Hidrolik ve pnömatik). Örnek: Varsayılan: hortum ölü hacmi ve valf debisi. Şu girdileri gir: ; diğerleri varsayılan. | V_ç = 5,5896 Nl; Q_k = 69,869 Nl/min; Q_v = 407,8 Nl/min (± %0,2). Kaynak: Elle hesap: V_hortum = 2·π·6²/4·1500 mm³, Q_v = A₁·v·(p + p_atm)/p_atm | | |
| 7 | “Hidrolik boru ve hortum” hesabını aç (Hidrolik ve pnömatik). Örnek: Basınç hattı 60 L/min, 200 bar → 20 × 2. Şu girdileri gir: ; diğerleri varsayılan. | d_i = 16 mm; v = 4,9736 m/s; Re = 1729,9; Δp = 1,7806 bar; P_k = 178,06 W; p_em = 309,89 bar (± %0,2). Kaynak: Elle hesap: d_ger = √(4Q/(π·5 m/s)) = 15,96 mm → 20 × 2; λ = 75/Re; p_em = 20·(235/1,5)·1,8/18,2 | | |
| 8 | “Hidrolik boru ve hortum” hesabını aç (Hidrolik ve pnömatik). Örnek: İnce yağ, türbülanslı akış. Şu girdileri gir: ν = 10 mm²/s; diğerleri varsayılan. | Re = 7957,7; λ = 0,0335; Δp = 1,4493 bar (± %0,2). Kaynak: Elle hesap: Blasius λ = 0,3164/Re^0,25 | | |
| 9 | “Hidrolik boru ve hortum” hesabını aç (Hidrolik ve pnömatik). Örnek: Hortum 40 L/min, 250 bar → DN 12. Şu girdileri gir: Q = 40 L/min; p = 250 bar; Hat = hortum (EN 853 2SN); diğerleri varsayılan. | d_ger = 12,423 mm; d_i = 12,7 mm; v = 5,2627 m/s; p_em = 275 bar (± %0,2). Kaynak: EN 853 2SN tablosu (DN 12: 12,7 mm, 275 bar); elle: d_ger = √(4Q/(π·5,5 m/s)) | | |
| 10 | “Hidrolik akümülatör” hesabını aç (Hidrolik ve pnömatik). Örnek: Adyabatik, ΔV = 2 L, 90 / 100 / 200 bar. Şu girdileri gir: ; diğerleri varsayılan. | V₀ = 5,5485 L; V_std = 6 L; p₀,20 = 81,552 bar (± %0,2). Kaynak: Elle hesap (mutlak basınç): V₀ = 2 / ((91/101)^(1/1,4) − (91/201)^(1/1,4)) | | |
| 11 | “Hidrolik akümülatör” hesabını aç (Hidrolik ve pnömatik). Örnek: İzotermal, ΔV = 2 L. Şu girdileri gir: Hal değişimi = izotermal (yavaş, > 3 dk); diğerleri varsayılan. | V₀ = 4,4618 L (± %0,2). Kaynak: Elle hesap (Boyle–Mariotte): V₀ = 2 / (91/101 − 91/201) | | |

## HD-GEARS · Hesap doğrulama: Dişliler

**Amaç:** Dişliler hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Düz dişli çifti” hesabını aç (Dişliler). Örnek: m = 4, z 18/54, 10 kW, 1000 d/dk. Şu girdileri gir: m = 4 mm; z₁ = 18; z₂ = 54; α = 20 °; b = 40 mm; P = 10 kW; n₁ = 1000 d/dk; diğerleri varsayılan. | d₁ = 72 mm; d₂ = 216 mm; a = 144 mm; d_a1 = 80 mm; d_f2 = 206 mm; d_b1 = 67,658 mm; i = 3; M_d1 = 95,5 N·m; M_d2 = 286,5 N·m; F_t = 2652,8 N; F_r = 965,53 N; ε = 1,6488; v = 3,7699 m/s (± %0,1). Kaynak: Elle: ISO 21771 geometrisi, kavrama oranı, F_t = 2M/d | | |
| 2 | “Helisel dişli çifti” hesabını aç (Dişliler). Örnek: m_n = 4, z 25/75, β = 20°. Şu girdileri gir: mₙ = 4 mm; z₁ = 25; z₂ = 75; β = 20 °; Helis yönü = pinyon sol · çark sağ; αₙ = 20 °; b = 50 mm; P = 15 kW; n₁ = 1500 d/dk; diğerleri varsayılan. | mₜ = 4,2567 mm; d₁ = 106,42 mm; d₂ = 319,25 mm; a = 212,84 mm; αₜ = 21,173 °; z_e1 = 30,129; F_t = 1794,8 N; F_a = 653,26 N; F_r = 695,18 N; ε_β = 1,3608 (± %0,1). Kaynak: Elle: alın modülü, eşdeğer diş sayısı, kuvvetler (Shigley 13-16) | | |
| 3 | “Düz konik dişli çifti” hesabını aç (Dişliler). Örnek: m = 5, z 20/60, Σ = 90°. Şu girdileri gir: m = 5 mm; z₁ = 20; z₂ = 60; Σ = 90 °; α = 20 °; b = 30 mm; P = 7,5 kW; n₁ = 1200 d/dk; diğerleri varsayılan. | δ₁ = 18,435 °; δ₂ = 71,565 °; Rₑ = 158,11 mm; d_m1 = 90,513 mm; F_t = 1318,9 N; F_r = 455,4 N; F_a = 151,8 N; z_e1 = 21,082 (± %0,1). Kaynak: Elle: koni açıları, orta çap, kuvvetler (Shigley 13-15) | | |
| 4 | “Planet dişli takımı” hesabını aç (Dişliler). Örnek: Halka sabit: güneş → taşıyıcı. Şu girdileri gir: z_s = 20; z_p = 30; N = 4; m = 2 mm; b = 20 mm; Çalışma biçimi = halka sabit: güneş → taşıyıcı; n_g = 1000 d/dk; M_g = 100 N·m; η = 0,97; diğerleri varsayılan. | z_r = 80; i = 5; n_ç = 200 d/dk; M_ç = 485 N·m; a = 50 mm (± %0,0001). Kaynak: Willis denklemi, elle | | |
| 5 | “Planet dişli takımı” hesabını aç (Dişliler). Örnek: Taşıyıcı sabit: güneş → halka. Şu girdileri gir: z_s = 20; z_p = 30; N = 4; m = 2 mm; b = 20 mm; Çalışma biçimi = taşıyıcı sabit: güneş → halka; n_g = 1000 d/dk; M_g = 100 N·m; η = 0,97; diğerleri varsayılan. | z_r = 80; i = -4; n_ç = -250 d/dk; M_ç = -388 N·m; a = 50 mm (± %0,0001). Kaynak: Willis denklemi, elle | | |
| 6 | “Planet dişli takımı” hesabını aç (Dişliler). Örnek: Güneş sabit: halka → taşıyıcı. Şu girdileri gir: z_s = 20; z_p = 30; N = 4; m = 2 mm; b = 20 mm; Çalışma biçimi = güneş sabit: halka → taşıyıcı; n_g = 1000 d/dk; M_g = 100 N·m; η = 0,97; diğerleri varsayılan. | z_r = 80; i = 1,25; n_ç = 800 d/dk; M_ç = 121,25 N·m; a = 50 mm (± %0,0001). Kaynak: Willis denklemi, elle | | |
| 7 | “Diferansiyel” hesabını aç (Dişliler). Örnek: R = 10 m virajda diferansiyel. Şu girdileri gir: z_p = 10; z_ç = 43; z_sat = 10; z_y = 16; n_k = 3000 d/dk; M_k = 300 N·m; R = 10 m; s = 1,5 m; r_t = 0,3 m; η = 0,95; diğerleri varsayılan. | i₀ = 4,3; n_kutu = 697,67 d/dk; n_sol = 645,35 d/dk; n_sağ = 750 d/dk; M_kutu = 1225,5 N·m; M_sol = 612,75 N·m; V = 78,905 km/h (± %0,0001). Kaynak: Elle: n_sol,sağ = n_k(1 ∓ w/2R) | | |
| 8 | “Konik–helisel redüktör” hesabını aç (Dişliler). Örnek: Konik–helisel redüktör Tip 3: 8,5 kW, 990 d/dk. Şu girdileri gir: N = 8,5 kW; n₁ = 990 d/dk; η = 0,98; z₁ = 20; z₂ = 80; m = 4 mm; b₁ = 40 mm; z₃ = 20; z₄ = 65; mₙ = 5 mm; β = 15 °; b₂ = 80 mm; α = 20 °; diğerleri varsayılan. | M_d1 = 82 N·m; M_d2 = 321,4 N·m; M_d3 = 1023,8 N·m; n₃ = 76,15 d/dk; d_m1 = 70,3 mm; Rₑ = 164,92 mm; F_t1 = 2332,8 N; F_r1 = 823,8 N; F_t3 = 6209,4 N; F_r3 = 2339,8 N; F_a3 = 1663,8 N; a = 220 mm (± %0,1). Kaynak: yigitozsoy.net, Tip 3 konik–helisel redüktör çözümü (Akkurt yöntemi) | | |
| 9 | “Beş vitesli şanzıman” hesabını aç (Dişliler). Örnek: 1. vites. Şu girdileri gir: Vites = 1. vites; n_m = 3000 d/dk; M_m = 180 N·m; η = 0,96; m = 3 mm; z_a = 19; z_b = 31; z₁ₐ = 13; z₁ᵦ = 37; z₂ₐ = 19; z₂ᵦ = 31; z₃ₐ = 24; z₃ᵦ = 26; z₅ₐ = 33; z₅ᵦ = 17; i₀ = 3,9; r_t = 0,31 m; diğerleri varsayılan. | i = 4,6437; n_ç = 646,03 d/dk (± %0,0001). Kaynak: Elle: i = (z_b/z_a)·(z_1b/z_1a) | | |
| 10 | “Beş vitesli şanzıman” hesabını aç (Dişliler). Örnek: 4. vites (direkt). Şu girdileri gir: Vites = 4. vites (direkt); n_m = 3000 d/dk; M_m = 180 N·m; η = 0,96; m = 3 mm; z_a = 19; z_b = 31; z₁ₐ = 13; z₁ᵦ = 37; z₂ₐ = 19; z₂ᵦ = 31; z₃ₐ = 24; z₃ᵦ = 26; z₅ₐ = 33; z₅ᵦ = 17; i₀ = 3,9; r_t = 0,31 m; diğerleri varsayılan. | i = 1; n_ç = 3000 d/dk (± %0,0001). Kaynak: Elle: i = 1 | | |
| 11 | “Beş vitesli şanzıman” hesabını aç (Dişliler). Örnek: 5. vites (overdrive). Şu girdileri gir: Vites = 5. vites; n_m = 3000 d/dk; M_m = 180 N·m; η = 0,96; m = 3 mm; z_a = 19; z_b = 31; z₁ₐ = 13; z₁ᵦ = 37; z₂ₐ = 19; z₂ᵦ = 31; z₃ₐ = 24; z₃ᵦ = 26; z₅ₐ = 33; z₅ᵦ = 17; i₀ = 3,9; r_t = 0,31 m; diğerleri varsayılan. | i = 0,84051; n_ç = 3569,3 d/dk (± %0,0001). Kaynak: Elle: i = (z_b/z_a)·(z_5b/z_5a) | | |

## HD-BOLTS · Hesap doğrulama: Cıvata bağlantıları

**Amaç:** Cıvata bağlantıları hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Öngerilmeli flanş cıvataları” hesabını aç (Cıvata bağlantıları). Örnek: 25 bar flanş, 16 × M20. Şu girdileri gir: p = 25 bar; D_c = 300 mm; D_b = 400 mm; n = 16; d (Cıvata) = M20; Kalite sınıfı = 8.8; l_k = 60 mm; E_p = 210 GPa; k = 1,8; μ = 0,14; diğerleri varsayılan. | F = 176,72 kN; F_i = 11,045 kN; c_c = 708,55 kN/mm; c_p = 2232,1 kN/mm; Φ = 0,24095; F_ön = 28,264 kN; F_max = 30,925 kN; σ = 126,22 MPa; t = 78,54 mm (± %0,2). Kaynak: Akkurt, Makine Elemanları I: kuvvet-uzama diyagramı, elle | | |
| 2 | “Gerekli cıvata sayısı” hesabını aç (Cıvata bağlantıları). Örnek: 40 bar, D_c 250 mm, M16 8.8. Şu girdileri gir: p = 40 bar; D_c = 250 mm; D_b = 340 mm; d (Cıvata) = M16; Kalite sınıfı = 8.8; S = 1,5; k = 1,6; k_t = 1,3; diğerleri varsayılan. | F = 196,35 kN; F_em = 51,528 kN; n_σ = 9,9074; n_s = 11,127; n = 12; n_max = 22 (± %0,1). Kaynak: Elle: n ≥ (1 + k)F/F_em, t ≤ 6d (Akkurt) | | |
| 3 | “Enine yüklü cıvata (sürtünmeli)” hesabını aç (Cıvata bağlantıları). Örnek: Sürtünmeli bağlantı, 6 cıvata, 2 yüzey. Şu girdileri gir: F_Q = 20 kN; n = 6; m = 2; μ = 0,2; S_k = 1,25; d (Cıvata) = M16; Kalite sınıfı = 8.8; μ_G = 0,12; diğerleri varsayılan. | F_ön = 10,417 kN; F_R = 25 kN; σ = 66,348 MPa; τ_k = 8,2893 MPa (± %0,1). Kaynak: Elle: F_ön = S_k·F_Q/(μ·m·n) | | |
| 4 | “Vida mekaniği ve sıkma momenti” hesabını aç (Cıvata bağlantıları). Örnek: M16, F_ön = 50 kN, μ = 0,12. Şu girdileri gir: d (Cıvata) = M16; Kalite sınıfı = 8.8; F_ön = 50 kN; μ_G = 0,12; μ_K = 0,12; diğerleri varsayılan. | φ = 2,4796 °; ρ' = 7,8889 °; M_G = 67,245 N·m; M_K = 62,25 N·m; M_A = 129,5 N·m; σ = 318,47 MPa; σ_v = 381,78 MPa; η = 23,668 % (± %0,2). Kaynak: Elle: ISO 261 diş ölçüleri, VDI 2230 moment bağıntısı | | |
| 5 | “Vida mekaniği ve sıkma momenti” hesabını aç (Cıvata bağlantıları). Örnek: M20 10.9: dayanım ve diş. Şu girdileri gir: d (Cıvata) = M20; Kalite sınıfı = 10.9; F_ön = 100 kN; μ_G = 0,14; μ_K = 0,14; diğerleri varsayılan. | R_m = 1000 MPa; R_e = 900 MPa; P = 2,5 mm; d₂ = 18,376 mm (± %1e-07). Kaynak: ISO 898-1 (R_m 1000, R_e 900), ISO 261 (P 2,5, d₂ 18,376) | | |
| 6 | “Vida mekaniği ve sıkma momenti” hesabını aç (Cıvata bağlantıları). Örnek: M10 12.9: dayanım ve diş. Şu girdileri gir: d (Cıvata) = M10; Kalite sınıfı = 12.9; F_ön = 20 kN; μ_G = 0,14; μ_K = 0,14; diğerleri varsayılan. | R_m = 1200 MPa; R_e = 1080 MPa; P = 1,5 mm; d₂ = 9,026 mm (± %1e-07). Kaynak: ISO 898-1 (R_m 1200, R_e 1080), ISO 261 (P 1,5, d₂ 9,026) | | |

## HD-WELDS · Hesap doğrulama: Kaynaklı bağlantılar

**Amaç:** Kaynaklı bağlantılar hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Köşe kaynağı” hesabını aç (Kaynaklı bağlantılar). Örnek: SCI P363: S275, 8 mm bacak, birim boy dayanımı. Şu girdileri gir: Çelik = S275 · f_u = 430 MPa, β_w = 0,85; a = 5,6 mm; diğerleri varsayılan. | F_w,Rd = 1310 N/mm; F_w,Rd⊥ = 1600 N/mm (± %1). Kaynak: SCI P363 (Blue Book) köşe kaynağı tablosu, S275, s = 8 mm (a = 5,6 mm): boyuna 1,31 kN/mm, enine 1,60 kN/mm | | |
| 2 | “Köşe kaynağı” hesabını aç (Kaynaklı bağlantılar). Örnek: T birleşimi, çift dikiş, N + V + M. Şu girdileri gir: ; diğerleri varsayılan. | A_w = 2000 mm²; n_w = 140 MPa; σ_eş = 204,7 MPa; η = 56,86 % (± %0,2). Kaynak: Elle hesap: A_w = 2·5·200, W_w = 2·5·200²/6, σ⊥ = 140/√2, σ_eş = √(4·98,99² + 3·30²), f_u/(β_w·γ_M2) = 360 | | |
| 3 | “Köşe kaynağı” hesabını aç (Kaynaklı bağlantılar). Örnek: Boru ucu çevresel dikiş, S355. Şu girdileri gir: Çelik = S355 · f_u = 510 MPa, β_w = 0,90; Dikiş düzeni = çevresel (boru ucu); a = 4 mm; D = 114,3 mm; N = 50 kN; V = 10 kN; M = 3 kN·m; T = 2 kN·m; diğerleri varsayılan. | A_w = 1486,6 mm²; W_w = 42577 mm³; σ_eş = 156,24 MPa (± %0,2). Kaynak: Elle hesap (Roloff/Matek halka kesit): A = π/4·(122,3² − 114,3²), I = π/64·(122,3⁴ − 114,3⁴), W = 2I/122,3 | | |
| 4 | “Alın kaynağı” hesabını aç (Kaynaklı bağlantılar). Örnek: Tam nüfuziyet, statik ve yorulma. Şu girdileri gir: ; diğerleri varsayılan. | σ_eş = 92,139 MPa; η = 73,515 %; Δσ = 62,5 MPa; N = 3,9267·10⁶ çevrim (± %0,2). Kaynak: Elle hesap: σ = 150000/2400 + 2·10⁶/80000, τ = 40000/2400, σ_em = 0,8·235/1,5; N = 2·10⁶·(90/(1,15·62,5))³ | | |
| 5 | “Alın kaynağı” hesabını aç (Kaynaklı bağlantılar). Örnek: Kalın levha, FAT 71, 10⁶ çevrim. Şu girdileri gir: t = 40 mm; l = 300 mm; F = 600 kN; V = 0 kN; M = 0 kN·m; FAT (Ayrıntı sınıfı) = FAT 71 · tek taraftan, kök muayeneli; ΔF = 600 kN; N_ist = 1,00000·10⁶; diğerleri varsayılan. | k_s = 0,91029; Δσ_C = 64,63 MPa; Δσ_R = 70,81 MPa (± %0,2). Kaynak: EN 1993-1-9 §7.2.2 (k_s = (25/t)^0,2) ve m = 3 eğrisi, elle: Δσ_R = 64,63·2^(1/3)/1,15 | | |
| 6 | “Eksantrik yüklü kaynak grubu” hesabını aç (Kaynaklı bağlantılar). Örnek: C dikiş grubu, eksantrik yük. Şu girdileri gir: ; diğerleri varsayılan. | x̄ = 40,909 mm; I_p = 4,3915·10⁷ mm⁴; T = 24,727 kN·m; τ_R = 110,87 MPa (± %0,2). Kaynak: Elle hesap (Shigley §9-4 yöntemi): x̄ = b²/(2b + h), I_x = h³/12 + 2b(h/2)², I_y = h·x̄² + 2(b³/12 + b(b/2 − x̄)²) | | |
| 7 | “Eksantrik yüklü kaynak grubu” hesabını aç (Kaynaklı bağlantılar). Örnek: Dikdörtgen çevre dikişi. Şu girdileri gir: Dikiş grubu = dikdörtgen çevre □; a = 5 mm; b = 100 mm; h = 200 mm; e = 100 mm; P = 50 kN; diğerleri varsayılan. | I_p = 2,2500·10⁷ mm⁴; τ_R = 47,14 MPa (± %0,2). Kaynak: Elle hesap: I_p = a·(2h³/12 + 2b(h/2)² + 2b³/12 + 2h(b/2)²), T = P·(e + b/2), köşede vektörel toplam | | |

## HD-SHAFTS · Hesap doğrulama: Mil ve rulmanlar

**Amaç:** Mil ve rulmanlar hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Mil mukavemeti (yorulma)” hesabını aç (Mil ve rulmanlar). Örnek: 22 kW, 1450 d/dk, Ø50 mil. Şu girdileri gir: F = 8 kN; L = 400 mm; a = 150 mm; P = 22 kW; n = 1450 d/dk; d = 50 mm; R_m = 700 MPa; R_e = 420 MPa; k_a = 0,8; K_f = 1,8; K_fs = 1,4; S = 2; diğerleri varsayılan. | T = 144,89 N·m; R_A = 5 kN; M = 750 N·m; σ_a = 110,01 MPa; τ_m = 8,2645 MPa; k_b = 0,81589; S_e = 228,45 MPa; S = 1,9921; S_y = 3,786 (± %0,1). Kaynak: Shigley, Marin k_b (eş. 6-20), Goodman + von Mises; elle | | |
| 2 | “Milin kritik devri” hesabını aç (Mil ve rulmanlar). Örnek: Ø40 mil, 40 kg disk. Şu girdileri gir: d = 40 mm; L = 800 mm; a = 300 mm; m = 40 kg; n = 1000 d/dk; E = 210 GPa; ρ = 7850 kg/m³; diğerleri varsayılan. | I = 125664 mm⁴; δ = 0,1394 mm; n_d = 2533,2 d/dk; n_m = 7616,7 d/dk; n_kr = 2403,8 d/dk (± %0,1). Kaynak: Elle: Rayleigh + Dunkerley (Thomson, Theory of Vibration) | | |
| 3 | “Rulman ömrü” hesabını aç (Mil ve rulmanlar). Örnek: Sabit bilyalı, F_a/C₀ = 0,056. Şu girdileri gir: Rulman tipi = sabit bilyalı; F_r = 4 kN; F_a = 1,4 kN; n = 1200 d/dk; C = 30,7 kN; C₀ = 25 kN; Güvenilirlik = %90; L_h,ist = 10000 h; diğerleri varsayılan. | e = 0,26; Y = 1,71; P = 4,634 kN; L₁₀ = 290,77 10⁶ dev; L₁₀h = 4038,4 h (± %0,1). Kaynak: Shigley Tablo 11-1 (e 0,26, Y 1,71), ISO 281 | | |
| 4 | “Rulman ömrü” hesabını aç (Mil ve rulmanlar). Örnek: Sabit bilyalı, küçük eksenel yük, %99 güvenilirlik. Şu girdileri gir: Rulman tipi = sabit bilyalı; F_r = 5 kN; F_a = 0,5 kN; n = 1000 d/dk; C = 50 kN; C₀ = 40 kN; Güvenilirlik = %99; L_h,ist = 10000 h; diğerleri varsayılan. | X = 1; Y = 0; P = 5 kN; a₁ = 0,25; L_nh = 4166,7 h (± %0,1). Kaynak: ISO 281: X = 1, Y = 0, a₁ = 0,25 | | |
| 5 | “Rulman ömrü” hesabını aç (Mil ve rulmanlar). Örnek: Silindirik makaralı, %95 güvenilirlik. Şu girdileri gir: Rulman tipi = silindirik makaralı; F_r = 3 kN; F_a = 0 kN; n = 750 d/dk; C = 45 kN; C₀ = 40 kN; Güvenilirlik = %95; L_h,ist = 10000 h; diğerleri varsayılan. | P = 3 kN; L₁₀ = 8323,5 10⁶ dev; L₁₀h = 184966 h; a₁ = 0,64; L_nh = 118378 h (± %0,1). Kaynak: ISO 281: p = 10/3, a₁ = 0,64 | | |

## HD-DRIVES · Hesap doğrulama: Kayış ve zincir

**Amaç:** Kayış ve zincir hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Kayış kasnak mekanizması” hesabını aç (Kayış ve zincir). Örnek: Düz kayış, 10 kW, i = 2. Şu girdileri gir: Kayış türü = düz kayış; P = 10 kW; n₁ = 1440 d/dk; i = 2; d₁ = 200 mm; a = 1000 mm; μ = 0,3; α = 38 °; q = 0,3 kg/m; c_B = 1; P_N = 3 kW; diğerleri varsayılan. | v = 15,08 m/s; β₁ = 168,52 °; L = 2952,5 mm; F_t = 0,66315 kN; F₁ = 1,1995 kN; F₂ = 0,53633 kN; F_c = 0,068219 kN (± %0,1). Kaynak: Elle: Euler–Eytelwein, kayış boyu (Roloff/Matek) | | |
| 2 | “Kayış kasnak mekanizması” hesabını aç (Kayış ve zincir). Örnek: V kayış, 7,5 kW, gerekli kayış sayısı. Şu girdileri gir: Kayış türü = V kayış; P = 7,5 kW; n₁ = 1450 d/dk; i = 2,5; d₁ = 125 mm; a = 500 mm; μ = 0,25; α = 38 °; q = 0,12 kg/m; c_B = 1,2; P_N = 3 kW; diğerleri varsayılan. | μ' = 0,76789; F_t = 0,94834 kN; z = 4 (± %0,1). Kaynak: Roloff/Matek: μ' = μ/sin(α/2), c₁ = 1,25(1 − 5^(−β/180°)) | | |
| 3 | “Makaralı zincir mekanizması” hesabını aç (Kayış ve zincir). Örnek: 10B zincir, z 21/63. Şu girdileri gir: Zincir = 10B (15,875 mm); P = 4 kW; n₁ = 960 d/dk; z₁ = 21; i = 3; a₀/p = 40; f_y = 1,2; diğerleri varsayılan. | p = 15,875 mm; z₂ = 63; d₁ = 106,51 mm; d₂ = 318,48 mm; X = 124; a = 642,11 mm; v = 5,334 m/s; F_t = 0,89989 kN; S = 23,95; Δv = 1,1169 % (± %0,1). Kaynak: ISO 606 (p 15,875, F_B 22,2 kN), bakla sayısı formülü; elle | | |

## HD-ELEM · Hesap doğrulama: Makine elemanları

**Amaç:** Makine elemanları hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Silindirik basma yayı” hesabını aç (Makine elemanları). Örnek: Basma yayı d = 4, D = 32, n = 10. Şu girdileri gir: Tel malzemesi = Patentli yay teli DH (dinamik); d = 4 mm; D = 32 mm; n = 10; L₀ = 120 mm; Uçlar = taşlı kapalı · +2 sarım; F₁ = 100 N; F₂ = 300 N; f = 0 Hz; ν (Yataklama katsayısı) = 0,5 · iki ucu paralel kılavuzlu; Bilyeli dövme = yok; diğerleri varsayılan. | c = 7,959 N/mm; w = 8; k = 1,1724; s₂ = 37,693 mm; L_c = 48 mm; τ_k2 = 447,83 MPa; f_e = 141,65 Hz (± %0,1). Kaynak: EN 13906-1 formülleri, elle | | |
| 2 | “Kama ve kamalı mil” hesabını aç (Makine elemanları). Örnek: Ø60 mil, DIN 6885 kama. Şu girdileri gir: Bağlantı = uygu kaması A (yuvarlak uçlu); T = 400 N·m; K_A = 1,25; d = 60 mm; l = 80 mm; i (Kama sayısı) = 1; Göbek malzemesi = Çelik (S355 / C45); diğerleri varsayılan. | b = 18 mm; h = 11 mm; t₁ = 7 mm; p = 67,204 MPa (± %0,1). Kaynak: DIN 6885-1 tablosu (18 × 11, t₁ 7), p = 2T·K_A/(d·(h − t₁)·l_t) | | |
| 3 | “Kama ve kamalı mil” hesabını aç (Makine elemanları). Örnek: Kamalı mil ISO 14 8 × 52 × 58. Şu girdileri gir: Bağlantı = kamalı mil ISO 14 hafif seri; T = 500 N·m; K_A = 1; d = 52 mm; l = 60 mm; i (Kama sayısı) = 1; Göbek malzemesi = Çelik (S355 / C45); diğerleri varsayılan. | b = 10 mm; p = 21,044 MPa (± %0,1). Kaynak: ISO 14 hafif seri; p = 2T/(d_m·0,4(D − d)·l·n·0,75) (Roloff/Matek), elle | | |
| 4 | “Sıkı geçme (DIN 7190)” hesabını aç (Makine elemanları). Örnek: Ø60 H7/s6 sıkı geçme. Şu girdileri gir: T = 600 N·m; K_A = 1,3; d = 60 mm; D_A = 110 mm; l = 70 mm; d_I = 0 mm; Delik toleransı = H7; Mil toleransı = s6; Göbek malzemesi = Çelik (S355 / C45); R_p,M = 490 MPa; μ = 0,12; Rz_M = 4 µm; Rz_D = 6 µm; t_o = 20 °C; diğerleri varsayılan. | U_min = 23 µm; U_maks = 72 µm; p_min = 18,44 MPa; p_maks = 78,678 MPa; T_min = 875,92 N·m; p_em,D = 143,98 MPa (± %0,1). Kaynak: ISO 286-2 (s6 +72/+53), DIN 7190 / Roloff/Matek, elle | | |
| 5 | “Radyal kaymalı yatak” hesabını aç (Makine elemanları). Örnek: Ø100 yatak, 20 kN. Şu girdileri gir: D = 100 mm; B/D = 0,8; ψ = 1,5 ‰; n = 1000 d/dk; F = 20 kN; Yağ sınıfı = ISO VG 68; t_g = 40 °C; Rz_M = 2 µm; Rz_Y = 3 µm; Yatak malzemesi = Beyaz metal (Sn-Sb); diğerleri varsayılan. | p̄ = 2,5 MPa; c = 75 µm; U = 5,236 m/s (± %0,0001). Kaynak: Elle: p_m = F/(B·D), c = ψ·D/2, U = ωR | | |
| 6 | “Volan” hesabını aç (Makine elemanları). Örnek: Dört silindir, 30 kW, 1000 d/dk. Şu girdileri gir: z (Silindir sayısı (4 zamanlı)) = 4; P = 30 kW; n = 1000 d/dk; δ = 0,01; D_m = 500 mm; b = 80 mm; Malzeme = Dökme çelik GS-45; diğerleri varsayılan. | T_m = 286,48 N·m; W_ç = 3600 J; v = 26,18 m/s; n_maks = 1005 d/dk; n_min = 995 d/dk (± %0,0001). Kaynak: Elle: M_o = P/ω, W = 4π·M_o, n_max/min = n(1 ± δ/2) | | |
| 7 | “ISO 286 tolerans ve geçme” hesabını aç (Makine elemanları). Örnek: Ø25 H7/p6. Şu girdileri gir: D = 25 mm; Delik temel sapması = H; Delik kalitesi = IT7; Mil temel sapması = p · hafif pres; Mil kalitesi = IT6; diğerleri varsayılan. | ES = 21 µm; EI = 0 µm; es = 35 µm; ei = 22 µm; S_maks = -1 µm; S_min = -35 µm (± %1e-07). Kaynak: ISO 286-2 tabloları | | |
| 8 | “ISO 286 tolerans ve geçme” hesabını aç (Makine elemanları). Örnek: Ø100 H8/f7. Şu girdileri gir: D = 100 mm; Delik temel sapması = H; Delik kalitesi = IT8; Mil temel sapması = f · normal kaymalı yatak; Mil kalitesi = IT7; diğerleri varsayılan. | ES = 54 µm; es = -36 µm; ei = -71 µm; S_maks = 125 µm; S_min = 36 µm (± %1e-07). Kaynak: ISO 286-2 tabloları | | |
| 9 | “ISO 286 tolerans ve geçme” hesabını aç (Makine elemanları). Örnek: Ø20 H7/k6. Şu girdileri gir: D = 20 mm; Delik temel sapması = H; Delik kalitesi = IT7; Mil temel sapması = k · tokmakla çakılır; Mil kalitesi = IT6; diğerleri varsayılan. | ES = 21 µm; es = 15 µm; ei = 2 µm; S_maks = 19 µm; S_min = -15 µm (± %1e-07). Kaynak: ISO 286-2 tabloları | | |
| 10 | “ISO 286 tolerans ve geçme” hesabını aç (Makine elemanları). Örnek: Ø40 K7/h6. Şu girdileri gir: D = 40 mm; Delik temel sapması = K; Delik kalitesi = IT7; Mil temel sapması = h · birim mil, elle kayar; Mil kalitesi = IT6; diğerleri varsayılan. | ES = 7 µm; EI = -18 µm; es = 0 µm; ei = -16 µm; S_maks = 23 µm; S_min = -18 µm (± %1e-07). Kaynak: ISO 286-2 tabloları | | |

## HD-MECH · Hesap doğrulama: Mekanizmalar

**Amaç:** Mekanizmalar hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Dört çubuk mekanizması” hesabını aç (Mekanizmalar). Örnek: Kol-sarkaç, θ₂ = 45°. Şu girdileri gir: a = 40 mm; b = 120 mm; c = 80 mm; d = 100 mm; θ₂ = 45 °; n = 100 d/dk; p = 60 mm; δ = 0 °; diğerleri varsayılan. | θ₃ = 19,573 °; θ₄ = 58,877 °; ω₃ = -1,3217 rad/s; ω₄ = 3,5491 rad/s; μ = 39,304 °; μ_min = 26,384 °; μ_max = 86,417 ° (± %0,2). Kaynak: Norton, Design of Machinery: Freudenstein (açık kol), elle | | |
| 2 | “Dört çubuk mekanizması” hesabını aç (Mekanizmalar). Örnek: Kol-sarkaç, θ₂ = 120°. Şu girdileri gir: a = 40 mm; b = 120 mm; c = 80 mm; d = 100 mm; θ₂ = 120 °; n = 100 d/dk; p = 60 mm; δ = 0 °; diğerleri varsayılan. | θ₃ = 21,964 °; θ₄ = 96,25 °; ω₃ = 1,4604 rad/s; ω₄ = 5,3859 rad/s; μ = 74,286 °; μ_min = 26,384 °; μ_max = 86,417 ° (± %0,2). Kaynak: Norton, Design of Machinery: Freudenstein (açık kol), elle | | |
| 3 | “Krank-biyel mekanizması” hesabını aç (Mekanizmalar). Örnek: Krank-biyel, θ = 90°. Şu girdileri gir: r = 50 mm; l = 200 mm; n = 2400 d/dk; θ = 90 °; D = 90 mm; p_g = 20 bar; m_o = 0,8 kg; diğerleri varsayılan. | s = 56,351 mm; v = 12,566 m/s; a = -815,46 m/s²; β = 14,478 °; F_g = 12,723 kN (± %0,001). Kaynak: Elle: kapalı biçim türevler (θ = 90°'de v = rω) | | |
| 4 | “Krank-biyel mekanizması” hesabını aç (Mekanizmalar). Örnek: Krank-biyel, θ = 0 (ÜÖN). Şu girdileri gir: r = 50 mm; l = 200 mm; n = 2400 d/dk; θ = 0 °; D = 90 mm; p_g = 20 bar; m_o = 0,8 kg; diğerleri varsayılan. | s = 0 mm; a = 3947,8 m/s²; H = 100 mm; v_m = 8 m/s (± %0,001). Kaynak: Elle: a = rω²(1 + λ) | | |

## HD-DYNAMICS · Hesap doğrulama: Makine dinamiği

**Amaç:** Makine dinamiği hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Tek serbestlik dereceli titreşim” hesabını aç (Makine dinamiği). Örnek: m = 5 kg, k = 20 kN/m, c = 100 N·s/m. Şu girdileri gir: m = 5 kg; k = 20000 N/m; c = 100 N·s/m; diğerleri varsayılan. | ωₙ = 63,246 rad/s; c_kr = 632,46 N·s/m; ζ = 0,15811; fₙ = 10,066 Hz; ω_d = 62,45 rad/s (± %0,001). Kaynak: Elle: ω_n = √(k/m), ζ = c/2√(km) | | |
| 2 | “Tahrik ve motor seçimi” hesabını aç (Makine dinamiği). Örnek: Konveyör: 1 t, 0,5 m/s, μ 0,05, Ø250 tambur (elle). Şu girdileri gir: ; diğerleri varsayılan. | F = 490,33 N; n_L = 38,197 1/dk; i = 37,961; P_st = 0,28674 kW; M_st = 1,8884 N·m; J_L' = 0,010843 kg·m²; P_N = 0,55 kW (± %1). Kaynak: Elle: F = 1000·9,807·0,05 = 490,3 N; P_st = 490,3·0,5/(0,9·0,95) = 286,7 W; n_L = 0,5·60/(π·0,25) = 38,20; i = 1450/38,20 = 37,96; J' = 1000·0,125²/37,96² = 0,010 84; 0,37 kW: 1,5·M_N = 3,66 < M_H = 3,94 N·m → 0,55 kW | | |
| 3 | “Tahrik ve motor seçimi” hesabını aç (Makine dinamiği). Örnek: Vinç: 1 t, 0,2 m/s, Ø300 tambur (elle). Şu girdileri gir: Uygulama = kaldırma (vinç); v = 0,2 m/s; D = 300 mm; diğerleri varsayılan. | P_st = 2,294 kW; i = 113,88; M_st = 15,107 N·m; P_N = 3 kW (± %1). Kaynak: Elle: P = m·g·v / (η_L·η_G) = 9807·0,2/0,855 = 2294 W → standart 3 kW (IEC 100L) | | |
| 4 | “Tahrik ve motor seçimi” hesabını aç (Makine dinamiği). Örnek: Döner tabla: 500 kg, Ø1500, 5 1/dk (elle). Şu girdileri gir: Uygulama = döner tabla; m = 500 kg; t_a = 2 s; diğerleri varsayılan. | M_L = 61,292 N·m; P_st = 0,037535 kW; J_L' = 0,0016721 kg·m²; i = 290; P_N = 0,18 kW (± %1). Kaynak: Elle: J = 500·1,5²/8 = 140,6 kg·m²; M_L = 0,05·500·9,807·0,25 = 61,29 N·m; i = 1450/5 = 290; J' = 140,6/290² = 0,001 672 kg·m² | | |
| 5 | “Titreşim yalıtımı (takoz seçimi)” hesabını aç (Makine dinamiği). Örnek: δ_st = 10 mm, r = 3, sönümsüz: T = 1/8. Şu girdileri gir: n = 897,125 1/dk; Takoz verisi = statik çökmeden (katalog); δ_st = 10 mm; ζ = 0,001; diğerleri varsayılan. | f_n = 4,984 Hz; r = 3; T = 0,125; η_y = 87,5 % (± %1). Kaynak: Rao, Mechanical Vibrations: T = 1/(r² − 1) (sönümsüz) → r = 3 için 1/8; f_n = √(g/δ)/2π = 4,984 Hz | | |
| 6 | “Titreşim yalıtımı (takoz seçimi)” hesabını aç (Makine dinamiği). Örnek: 1 t, 4 takoz × 400 N/mm, 1500 1/dk, ζ = 0,1 (elle). Şu girdileri gir: m = 1000 kg; n = 1500 1/dk; N = 4; k = 400 N/mm; ζ = 0,1; diğerleri varsayılan. | f_n = 6,3662 Hz; r = 3,927; T = 0,088042; δ_st = 6,1292 mm (± %1). Kaynak: Elle: ω_n = √(1,6·10⁶/1000) = 40 rad/s; r = 25/6,366 = 3,927; T = √(1 + 0,7854²)/√((1 − 15,42)² + 0,7854²) = 0,0880 | | |
| 7 | “Titreşim yalıtımı (takoz seçimi)” hesabını aç (Makine dinamiği). Örnek: %90 yalıtım, 1500 1/dk: gereken δ_st. Şu girdileri gir: n = 1500 1/dk; ζ = 0,001; η_hedef = 90 %; diğerleri varsayılan. | r_gerek = 3,3166; f_gerek = 7,5378 Hz; δ_gerek = 4,3719 mm (± %1). Kaynak: Sönümsüz: r = √(1 + 1/0,1) = √11; f_n = 25/√11 = 7,538 Hz; δ = g/(2π·f_n)² = 4,372 mm (elle) | | |

## HD-FLIGHT · Hesap doğrulama: Uçuş mekaniği

**Amaç:** Uçuş mekaniği hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Standart atmosfer (ISA)” hesabını aç (Uçuş mekaniği). Örnek: ISA 11 000 m (tropopoz). Şu girdileri gir: h = 11000 m; diğerleri varsayılan. | T = 216,65 K; p = 22,632 kPa; ρ = 0,36392 kg/m³; a = 295,07 m/s; μ = 1,4216·10⁻⁵ Pa·s (± %1). Kaynak: ICAO Doc 7488/3 tablosu, H = 11 000 m: 216,65 K, 226,32 hPa, 0,363 92 kg/m³, 295,07 m/s, 1,4216·10⁻⁵ Pa·s | | |
| 2 | “Standart atmosfer (ISA)” hesabını aç (Uçuş mekaniği). Örnek: Geometrik 3000 m. Şu girdileri gir: İrtifa türü = geometrik irtifa z; h = 3000 m; diğerleri varsayılan. | T = 268,66 K; p = 70,121 kPa; ρ = 0,90925 kg/m³; a = 328,58 m/s; μ = 1,6938·10⁻⁵ Pa·s (± %0,2). Kaynak: U.S. Standard Atmosphere 1976 (0–20 km'de ICAO ile aynı), z = 3000 m tablo değerleri | | |
| 3 | “Standart atmosfer (ISA)” hesabını aç (Uçuş mekaniği). Örnek: Geometrik 20 000 m. Şu girdileri gir: İrtifa türü = geometrik irtifa z; h = 20000 m; diğerleri varsayılan. | T = 216,65 K; p = 5,5293 kPa; ρ = 0,08891 kg/m³ (± %0,2). Kaynak: U.S. Standard Atmosphere 1976, z = 20 000 m: 5,5293 kPa, 0,088 910 kg/m³ | | |
| 4 | “Standart atmosfer (ISA)” hesabını aç (Uçuş mekaniği). Örnek: ISA+20, basınç irtifası 1000 m: yoğunluk irtifası. Şu girdileri gir: h = 1000 m; ΔT = 20 °C; diğerleri varsayılan. | p = 89,875 kPa; ρ = 1,0379 kg/m³; H_ρ = 1692,9 m (± %1). Kaynak: Elle (ayrı betik): T = 281,65 + 20 K, p = p_0(T_ISA/T_0)^5,2559 = 89,87 kPa, ρ = p/RT = 1,0379; H_ρ = (T_0/L)·[1 − (ρ/ρ_0)^(1/4,2559)] = 1693 m | | |
| 5 | “Kanat kaldırma ve sürükleme” hesabını aç (Uçuş mekaniği). Örnek: CP-1 (Cessna 210 benzeri): (L/D)_max. Şu girdileri gir: m = 1338,1 kg; S = 16,1651 m²; b = 10,9118 m; e = 0,8; C_D0 = 0,025; diğerleri varsayılan. | AR = 7,3657; (L/D)_max = 13,6 (± %1). Kaynak: Anderson, Introduction to Flight, bölüm 6 (CP-1: W = 2950 lb, S = 174 ft², b = 35,8 ft, C_D0 = 0,025, e = 0,8): (L/D)_max = 13,6 | | |
| 6 | “Kanat kaldırma ve sürükleme” hesabını aç (Uçuş mekaniği). Örnek: 1100 kg, deniz seviyesi, 50 m/s (elle). Şu girdileri gir: h = 0 m; V = 50 m/s; diğerleri varsayılan. | C_L = 0,43486; C_D = 0,037074; D = 919,66 N; V_s = 26,922 m/s; α = 3,067 °; V_md = 39,078 m/s (± %1). Kaynak: Elle: q = 1531,25 Pa, C_L = 10 787/(1531,25·16,2) = 0,4349; K = 1/(π·0,8·7,469) = 0,05327; C_D = 0,027 + K·C_L² = 0,03707; a = 2π·AR/(2 + √(4 + AR²)) = 4,822/rad; V_s = √(2W/ρSC_Lmax) = 26,92 m/s | | |
| 7 | “Uçak performansı” hesabını aç (Uçuş mekaniği). Örnek: Dönüş 30°, 55 m/s ve Breguet (pervaneli, elle). Şu girdileri gir: ; diğerleri varsayılan. | n = 1,1547; R_d = 534,28 m; ω = 5,8982 °/s; R_max = 1152,3 km; E_max = 8,6213 h; (L/D)_max = 12,35 (± %1). Kaynak: Elle: n = 1/cos 30°; R = V²/(g·tan φ) = 534,3 m; R_max = η/(c·g)·(L/D)_max·ln(1100/1000), c = 0,30 kg/kWh → 8,172·10⁻⁷ 1/m; E_max = η/c·C_L^1,5/C_D·√(2ρS)·(W_1^−½ − W_0^−½), ρ(2500 m) = 0,9569 | | |
| 8 | “Uçak performansı” hesabını aç (Uçuş mekaniği). Örnek: Kalkış ve iniş yer koşusu (Anderson, elle). Şu girdileri gir: ; diğerleri varsayılan. | V_LO = 30,346 m/s; s_K = 121,3 m; s_İ = 126,97 m (± %1). Kaynak: Anderson, Introduction to Flight, denk. 6.95 ve 6.111 ile elle: V_LO = 1,2·V_s; s = 1,44·W²/(gρSC_Lmax·[T − D − μ(W − L)]) 0,7·V_LO'da, φ = (16h/b)²/(1 + (16h/b)²), T = η·P/V | | |
| 9 | “Uçak performansı” hesabını aç (Uçuş mekaniği). Örnek: Jet: 20 t, 10 km, Breguet (elle). Şu girdileri gir: m = 20000 kg; S = 60 m²; b = 20 m; C_Lmax = 1,4; C_L,K = 1,9; C_L,İ = 2,4; Motor = jet (turbofan / turbojet); F_0 = 60 kN; L_p = 2000 m; h = 10000 m; V = 220 m/s; m_y = 4000 kg; Yapı sınıfı (yük katsayısı sınırı) = CS-25 nakliye (n = 2,5); diğerleri varsayılan. | E_max = 4,3393 h; R_max = 2678,3 km (± %1). Kaynak: Elle (Anderson bölüm 6.13): E_max = (L/D)_max/c_t·ln(W_0/W_1); R_max = V·(√C_L/C_D)… C_L = √(C_D0/3K), c_t = 0,6 1/h, ρ(10 km) = 0,4135 kg/m³ | | |

## HD-BALLISTICS · Hesap doğrulama: Dış balistik

**Amaç:** Dış balistik hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Atış hareketi (sürüklemesiz)” hesabını aç (Dış balistik). Örnek: Halliday: kurtarma uçağı, 55 m/s, 500 m yükseklikten yatay bırakma. Şu girdileri gir: v₀ = 55 m/s; θ = 0 °; h₀ = 500 m; g = 9,8 m/s²; diğerleri varsayılan. | t_u = 10,101 s; R = 555,58 m (± %1). Kaynak: Halliday–Resnick–Walker, Fundamentals of Physics, örnek problem 4 (kurtarma uçağı): t = 10,1 s, x = 555,5 m | | |
| 2 | “Atış hareketi (sürüklemesiz)” hesabını aç (Dış balistik). Örnek: Halliday: korsan gemisi, v₀ = 82 m/s, 560 m: θ = 27° ve 63°. Şu girdileri gir: v₀ = 82 m/s; θ = 45 °; h₀ = 0 m; x_h = 560 m; y_h = 0 m; g = 9,8 m/s²; diğerleri varsayılan. | θ₁ = 27,352 °; θ₂ = 62,648 °; R_max = 686,12 m; θ_opt = 45 ° (± %1). Kaynak: Halliday–Resnick–Walker, örnek problem 4 (korsan gemisi): θ₀ = 27° ve 63°, en büyük menzil 686 m | | |
| 3 | “Sürüklemeli yörünge” hesabını aç (Dış balistik). Örnek: Halliday: yağmur damlası R = 1,5 mm, C = 0,60 → v_t = 7,4 m/s. Şu girdileri gir: Cisim = özel (m, d, C_D elle); m = 1,41372·10⁻⁵ kg; d = 3 mm; C_D = 0,6; v₀ = 0 m/s; θ = 0 °; h₀ = 1200 m; ρ₀ = 1,2 kg/m³; Yoğunluk = sabit; g = 9,8 m/s²; diğerleri varsayılan. | v_t = 7,38 m/s; v_ç = 7,3786 m/s; v_ç0 = 153,36 m/s (± %1). Kaynak: Halliday–Resnick–Walker, örnek problem 6 (yağmur damlası, h = 1200 m): v_t = 7,4 m/s, sürüklemesiz 153 m/s | | |
| 4 | “Sürüklemeli yörünge” hesabını aç (Dış balistik). Örnek: Sabit yoğunlukta düşey düşme: kapalı çözüm. Şu girdileri gir: Cisim = özel (m, d, C_D elle); m = 0,145 kg; d = 73 mm; C_D = 0,35; v₀ = 0 m/s; θ = 0 °; h₀ = 100 m; Yoğunluk = sabit; diğerleri varsayılan. | v_t = 39,81 m/s; v_ç = 33,542 m/s; t_u = 4,9929 s (± %0,2). Kaynak: Elle: v_t = √(2mg/(ρC_DA)) = 39,81 m/s; v = v_t·√(1 − e^(−2gh/v_t²)) = 33,54 m/s; t = v_t/g·arcosh(e^(gh/v_t²)) = 4,993 s | | |
| 5 | “Sürüklemeli yörünge” hesabını aç (Dış balistik). Örnek: C_D = 0: sürüklemesiz menzil v₀²/g. Şu girdileri gir: Cisim = özel (m, d, C_D elle); m = 1 kg; d = 100 mm; C_D = 0; v₀ = 20 m/s; θ = 45 °; h₀ = 0 m; diğerleri varsayılan. | R = 40,789 m; t_u = 2,8842 s; H = 10,197 m (± %0,2). Kaynak: Halliday: R = v₀²·sin 2θ / g = 400/9,80665 = 40,79 m; t = 2·v₀·sin θ / g = 2,884 s | | |

## HD-STRENGTH · Hesap doğrulama: Mukavemet

**Amaç:** Mukavemet hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Kiriş: mesnet ve yük tipleri” hesabını aç (Mukavemet). Örnek: Basit mesnetli, yayılı yük, 100 × 200 kesit. Şu girdileri gir: Mesnet = basit mesnetli; L = 4 m; F = 0 kN; a = 2 m; q = 5 kN/m; Kesit = dikdörtgen; b = 100 mm; h = 200 mm; E = 200 GPa; R_e = 235 MPa; diğerleri varsayılan. | M_max = 10 kN·m; R_A = 10 kN; V_max = 10 kN; W = 666,67 cm³; I = 6666,7 cm⁴; σ_max = 15 MPa; τ_max = 0,75 MPa; δ_max = 1,25 mm (± %0,1). Kaynak: Beer & Johnston, Ek D: M = qL²/8, δ = 5qL⁴/384EI | | |
| 2 | “Kiriş: mesnet ve yük tipleri” hesabını aç (Mukavemet). Örnek: Konsol IPE 240, uçta tekil yük. Şu girdileri gir: Mesnet = konsol (sol ucu ankastre); L = 2 m; F = 12 kN; a = 2 m; q = 0 kN/m; Kesit = I profil (IPE); Profil = IPE 240; E = 210 GPa; R_e = 235 MPa; diğerleri varsayılan. | M_A = -24 kN·m; R_A = 12 kN; I = 3892 cm⁴; σ_max = 74,006 MPa; δ_max = 3,9152 mm (± %0,3). Kaynak: EN 10365 (I_y 3892 cm⁴, W_y 324,3 cm³), δ = FL³/3EI | | |
| 3 | “Kiriş: mesnet ve yük tipleri” hesabını aç (Mukavemet). Örnek: İki ucu ankastre, ortada tekil yük. Şu girdileri gir: Mesnet = iki ucu ankastre; L = 3 m; F = 20 kN; a = 1,5 m; q = 0 kN/m; Kesit = dolu daire; D = 80 mm; E = 210 GPa; R_e = 235 MPa; diğerleri varsayılan. | M_A = -7,5 kN·m; M_max = 7,5 kN·m; R_A = 10 kN; δ_max = 6,6611 mm (± %0,1). Kaynak: Hibbeler, Ek C: M = FL/8, δ = FL³/192EI | | |
| 4 | “Burkulma (Euler, Johnson)” hesabını aç (Mukavemet). Örnek: Ø40 çubuk, 2 m, mafsallı (Euler). Şu girdileri gir: Uç bağlantısı = iki ucu mafsallı (K = 1); L = 2 m; F = 20 kN; Kesit = dolu daire; D = 40 mm; E = 210 GPa; R_e = 235 MPa; S_k = 3; diğerleri varsayılan. | i = 10 mm; λ = 200; λ₁ = 132,81; σ_k = 51,815 MPa; F_k = 65,113 kN (± %0,1). Kaynak: Elle: σ_k = π²E/λ² | | |
| 5 | “Burkulma (Euler, Johnson)” hesabını aç (Mukavemet). Örnek: Ø40 çubuk, ankastre–mafsallı (Johnson). Şu girdileri gir: Uç bağlantısı = ankastre – mafsallı (K = 0,7); L = 1,5 m; F = 20 kN; Kesit = dolu daire; D = 40 mm; E = 210 GPa; R_e = 235 MPa; S_k = 3; diğerleri varsayılan. | λ = 105; σ_k = 161,56 MPa (± %0,1). Kaynak: Shigley: Johnson parabolü, elle | | |
| 6 | “Burkulma (Euler, Johnson)” hesabını aç (Mukavemet). Örnek: 30 × 10 lama, konsol, zayıf eksen. Şu girdileri gir: Uç bağlantısı = ankastre – serbest (K = 2); L = 2 m; F = 1 kN; Kesit = dikdörtgen; b = 30 mm; h = 10 mm; E = 210 GPa; R_e = 235 MPa; S_k = 3; diğerleri varsayılan. | I_min = 0,25 cm⁴; λ = 1385,6; F_k = 0,32385 kN (± %0,1). Kaynak: Elle: I_min, K = 2 | | |
| 7 | “Burulma: dolu ve içi boş mil” hesabını aç (Mukavemet). Örnek: İçi boş mil Ø60/Ø40, 1500 N·m. Şu girdileri gir: M_b = 1500 N·m; n = 1000 d/dk; D = 60 mm; d = 40 mm; L = 1,5 m; G = 80 GPa; R_e = 350 MPa; S = 2; diğerleri varsayılan. | I_p = 102,1 cm⁴; τ_max = 44,074 MPa; φ = 1,5783 °; P = 157,08 kW (± %0,1). Kaynak: Hibbeler, Mukavemet bölüm 5 formülleri, elle | | |
| 8 | “Burulma: dolu ve içi boş mil” hesabını aç (Mukavemet). Örnek: Dolu mil Ø25, 200 N·m. Şu girdileri gir: M_b = 200 N·m; n = 0 d/dk; D = 25 mm; d = 0 mm; L = 1 m; G = 80 GPa; R_e = 350 MPa; S = 2; diğerleri varsayılan. | τ_max = 65,19 MPa; D_gr = 21,607 mm (± %0,1). Kaynak: Elle: τ = 16T/πD³, gerekli çap | | |
| 9 | “Düzlem gerilme ve Mohr dairesi” hesabını aç (Mukavemet). Örnek: σ_x 50, σ_y −10, τ 40 MPa. Şu girdileri gir: σ_x = 50 MPa; σ_y = -10 MPa; τ_xy = 40 MPa; R_e = 250 MPa; diğerleri varsayılan. | σ₁ = 70 MPa; σ₂ = -30 MPa; τ_max = 50 MPa; θ_p = 26,6 °; σ_ort = 20 MPa (± %0,2). Kaynak: Beer & Johnston, Örnek 7.01 (σ₁ 70, σ₂ −30, τ_max 50, θ_p 26,6°) | | |
| 10 | “Düzlem gerilme ve Mohr dairesi” hesabını aç (Mukavemet). Örnek: σ_x −40, σ_y 60, τ −30 MPa. Şu girdileri gir: σ_x = -40 MPa; σ_y = 60 MPa; τ_xy = -30 MPa; R_e = 300 MPa; diğerleri varsayılan. | σ_vM = 101,49 MPa; R = 58,309 MPa; τ_mut = 58,309 MPa (± %0,1). Kaynak: Elle: von Mises, Mohr yarıçapı | | |
| 11 | “Basınçlı kap (silindirik)” hesabını aç (Mukavemet). Örnek: 20 bar, Ø1000 × 10 kap. Şu girdileri gir: p = 20 bar; D_i = 1000 mm; t = 10 mm; z = 1; R_e = 300 MPa; S = 1,5; diğerleri varsayılan. | σ_t = 100 MPa; σ_a = 50 MPa; σ_t,i = 101,01 MPa; t_gr = 5,0251 mm (± %0,1). Kaynak: Elle: ince cidar + Lamé (Hibbeler 8-1) | | |

## HD-FRACTURE · Hesap doğrulama: Kırılma mekaniği

**Amaç:** Kırılma mekaniği hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Gerilme şiddet faktörü K_I” hesabını aç (Kırılma mekaniği). Örnek: Tada: merkez çatlak, 2a/W = 0,5, σ = 100 MPa. Şu girdileri gir: Geometri = merkez çatlaklı levha (CCT); W = 100 mm; B = 50 mm; a = 25 mm; σ = 100 MPa; diğerleri varsayılan. | Y = 1,1862; K_I = 33,244 MPa√m (± %1). Kaynak: Tada–Paris–Irwin, merkez çatlak: Y = (1 − 0,025·0,5² + 0,06·0,5⁴)·√sec(π/4) = 1,1862; K = 100·√(π·0,025)·1,1862 = 33,24 MPa√m (elle) | | |
| 2 | “Gerilme şiddet faktörü K_I” hesabını aç (Kırılma mekaniği). Örnek: Tada tablosu: kenar çatlağı a/W = 0,5 → F = 2,83. Şu girdileri gir: Geometri = kenar çatlaklı levha (SENT); W = 100 mm; B = 50 mm; a = 50 mm; σ = 100 MPa; diğerleri varsayılan. | Y = 2,826; K_I = 112 MPa√m (± %0,5). Kaynak: Tada–Paris–Irwin, tek kenar çatlaklı levha tablosu: a/W = 0,5 → F = 2,83; K = 100·√(π·0,05)·2,826 = 112,0 MPa√m | | |
| 3 | “Gerilme şiddet faktörü K_I” hesabını aç (Kırılma mekaniği). Örnek: ASTM E399 tablosu: SENB a/W = 0,5 → f = 2,66. Şu girdileri gir: Geometri = üç nokta eğme numunesi (SENB, S = 4W); W = 50 mm; B = 25 mm; a = 25 mm; P = 10 kN; diğerleri varsayılan. | Y = 2,66; K_I = 19,033 MPa√m (± %0,2). Kaynak: ASTM E399, Tablo A3.1: f(0,500) = 2,66; K = 10 kN·200 mm / (25·50^1,5)·2,66 = 19,03 MPa√m | | |
| 4 | “Gerilme şiddet faktörü K_I” hesabını aç (Kırılma mekaniği). Örnek: ASTM E399 tablosu: CT a/W = 0,5 → f = 9,66. Şu girdileri gir: Geometri = kompakt çekme numunesi (CT); W = 50 mm; B = 25 mm; a = 25 mm; P = 20 kN; diğerleri varsayılan. | Y = 9,66; K_I = 34,561 MPa√m (± %0,2). Kaynak: ASTM E399, Tablo A4.1: f(0,500) = 9,66; K = 20 kN / (25·√50)·9,66 = 34,56 MPa√m | | |
| 5 | “Gerilme şiddet faktörü K_I” hesabını aç (Kırılma mekaniği). Örnek: Newman–Raju: yarı dairesel, a/t = 0,5, σ = 100 MPa. Şu girdileri gir: Geometri = yarı eliptik yüzey çatlağı (levha); W = 100 mm; B = 50 mm; a = 25 mm; c = 25 mm; σ = 100 MPa; diğerleri varsayılan. | K_I = 24,927 MPa√m; Y = 0,88945 (± %1). Kaynak: Newman & Raju (1981) elle: Q = 2,464, M = 1,0838, f_w = 1,0849; derin nokta K = 20,99, yüzey noktası (g = 1,1875) K = 24,93 MPa√m → yüzey belirleyici | | |
| 6 | “Kritik çatlak boyu ve artık dayanım” hesabını aç (Kırılma mekaniği). Örnek: Geniş levha kenar çatlağı: a_c = (K_IC / 1,1215σ)² / π. Şu girdileri gir: Geometri = geniş levhada kenar çatlağı (Y = 1,122); σ = 250 MPa; a = 5 mm; Malzeme = 34CrNiMo6 / AISI 4340, 425 °C menevişli; diğerleri varsayılan. | a_c = 30,931 mm; σ_c = 621,8 MPa (± %1). Kaynak: Elle (Dowling bölüm 8): K_IC = 87,4 MPa√m, σ = 250 MPa → a_c = (87,4/280,4)²/π = 30,93 mm; σ_c = 87,4 / (1,1215·√(π·0,005)) = 621,8 MPa | | |
| 7 | “Kritik çatlak boyu ve artık dayanım” hesabını aç (Kırılma mekaniği). Örnek: Merkez çatlak W = 200: Tada Y(a) ile ikiye bölme. Şu girdileri gir: Geometri = merkez çatlaklı levha; W = 200 mm; σ = 250 MPa; a = 5 mm; S_K = 2; Malzeme = 34CrNiMo6 / AISI 4340, 425 °C menevişli; diğerleri varsayılan. | a_c = 33,714 mm; a_em = 9,6195 mm; K_I = 31,379 MPa√m (± %1). Kaynak: Ayrı betikle elle: Tada merkez çatlak bağıntısı, σ·√(πa)·Y = 87,4 → a_c = 33,71 mm; = 43,7 → a_em = 9,620 mm | | |
| 8 | “Sızıntı-kırılma öncesi (basınçlı kap)” hesabını aç (Kırılma mekaniği). Örnek: A517-F kap: D 1500, t 20, p 60 bar. Şu girdileri gir: D_i = 1500 mm; t = 20 mm; p = 60 bar; σ_f/R_e = 1,15; Malzeme = ASTM A517-F yüksek dayanımlı levha çeliği; diğerleri varsayılan. | σ_θ = 228 MPa; M = 1,0164; K_I = 58,087 MPa√m; a_c,K = 108,77 mm; a_c/t = 5,4384 (± %1). Kaynak: Elle: σ_θ = 6·760/20 = 228 MPa; z = 4t/D_m = 0,05263, M = 1,0164; K = 228·1,0164·√(π·0,02) = 58,09; Folias M(a) ile ikiye bölme → a_c = 108,8 mm | | |
| 9 | “Sızıntı-kırılma öncesi (basınçlı kap)” hesabını aç (Kırılma mekaniği). Örnek: 7075-T651 ince kap: sızıntı-kırılma öncesi sağlanmaz. Şu girdileri gir: D_i = 500 mm; t = 5 mm; p = 40 bar; σ_f/R_e = 1,15; Malzeme = Al 7075-T651 alüminyum alaşımı; diğerleri varsayılan. | σ_θ = 202 MPa; a_c,K = 4,4082 mm; a_c/t = 0,88164; p_c = 37,457 bar (± %1). Kaynak: Elle: σ_θ = 4·252,5/5 = 202 MPa, K_IC = 24 → a_c = 4,41 mm < t = 5 mm; p_c = 37,46 bar | | |
| 10 | “Yorulma çatlak ilerlemesi (Paris)” hesabını aç (Kırılma mekaniği). Örnek: Kapalı çözüm: Y sabit, m = 3, R = 0. Şu girdileri gir: Geometri = geniş levhada kenar çatlağı (Y = 1,122); σ_max = 150 MPa; R = 0; a₀ = 2 mm; Çatlak ilerleme verisi = çelik, ferritik-perlitik (Barsom); Malzeme = 25CrMo4 / AISI 4130 ıslah çeliği; diğerleri varsayılan. | a_c = 136,1 mm; N_f = 215168 çevrim; ΔK₀ = 13,335 MPa√m (± %1). Kaynak: Dowling bölüm 11 kapalı çözüm: N = 2/((m−2)·C·(YΔσ√π)^m)·(a₀^(1−m/2) − a_c^(1−m/2)), C = 6,89·10⁻¹², Y = 1,1215, a_c = (110/(1,1215·150))²/π = 136,1 mm → N = 215 168 | | |
| 11 | “Yorulma çatlak ilerlemesi (Paris)” hesabını aç (Kırılma mekaniği). Örnek: Kapalı çözüm + Walker: martenzitik, R = 0,5. Şu girdileri gir: Geometri = geniş levhada kenar çatlağı (Y = 1,122); σ_max = 300 MPa; R = 0,5; a₀ = 1 mm; Çatlak ilerleme verisi = çelik, martenzitik (Barsom); w = 0,5; Malzeme = 34CrNiMo6 / AISI 4340, 425 °C menevişli; diğerleri varsayılan. | a_c = 21,48 mm; N_f = 55130 çevrim; ΔK_eş = 4,0423 MPa√m (± %1). Kaynak: Elle: ΔK̄ = ΔK/(1 − R)^0,5, C = 1,36·10⁻¹⁰, m = 2,25 (Barsom), kapalı çözüm N = 55 130; ΔK_eş = 7,03·(1 − 0,85·0,5) = 4,042 MPa√m | | |

## HD-CIVIL · Hesap doğrulama: Betonarme ve yapı malzemeleri

**Amaç:** Betonarme ve yapı malzemeleri hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Betonarme kiriş: eğilme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C25 / B420C, 300 × 500, M_d = 120 kN·m (tek donatılı). Şu girdileri gir: ; diğerleri varsayılan. | d = 454 mm; a = 67,16 mm; c = 79,011 mm; A_s = 781,53 mm²; ρ_maks = 0,017421; ρ_min = 0,002629; A_s,mevcut = 804,25 mm²; M_r = 123,2 kN·m (± %0,1). Kaynak: Elle hesap: TS 500 7.1, M_d = 0,85·f_cd·b·a·(d − a/2); 4Ø16 ile M_r = A_s·f_yd·(d − a/2) | | |
| 2 | “Betonarme kiriş: eğilme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C30 / B500C, 250 × 450, M_d = 260 kN·m (çift donatılı). Şu girdileri gir: Beton sınıfı = C30/37; Donatı çeliği = B500C; b_w = 250 mm; h = 450 mm; c_c = 25 mm; Ø_w (Etriye çapı) = Ø10; Ø (Boyuna donatı çapı) = Ø20; M_d = 260 kN·m; diğerleri varsayılan. | d = 405 mm; a = 163,68 mm; A_s = 1824,8 mm²; A_s' = 234,03 mm²; ρ_maks = 0,015802 (± %0,1). Kaynak: Elle hesap: Ersoy & Özcebe çift donatı yöntemi: A_s1 = 0,85ρ_b·b·d, ΔM = M_d − M_1 | | |
| 3 | “Betonarme kiriş: eğilme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Küçük moment: en az donatı belirleyici. Şu girdileri gir: Beton sınıfı = C20/25; b_w = 250 mm; h = 400 mm; c_c = 25 mm; Ø (Boyuna donatı çapı) = Ø12; M_d = 25 kN·m; diğerleri varsayılan. | d = 361 mm; A_s = 210,87 mm²; ρ_min = 0,002337 (± %0,1). Kaynak: Elle hesap: ρ_min = 0,8·f_ctd / f_yd (TS 500 7.3) | | |
| 4 | “Betonarme kiriş: kesme ve etriye” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C25 / B420C, 300 × 500, V_d = 150 kN. Şu girdileri gir: ; diğerleri varsayılan. | V_cr = 106,24 kN; V_c = 84,989 kN; V_maks = 499,4 kN; A_sw/s = 392,09 mm²/m; (A_sw/s)_min = 295,71 mm²/m; s_hesap = 256,4 mm; s_maks = 227 mm; s_orta = 220 mm; s_sar = 120 mm; V_r = 160,76 kN (± %0,1). Kaynak: Elle hesap: TS 500 8.1.3–8.1.5, TBDY 2018 7.4.4 | | |
| 5 | “Betonarme kiriş: kesme ve etriye” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C30, 400 × 600, V_d = 420 kN, N_d = 500 kN. Şu girdileri gir: Beton sınıfı = C30/37; b_w = 400 mm; h = 600 mm; Ø_l (Boyuna donatı çapı (en küçük)) = Ø20; Ø_w (Etriye çapı) = Ø10; V_d = 420 kN; N_d = 500 kN; diğerleri varsayılan. | V_cr = 207,55 kN; V_c = 166,04 kN; V_maks = 968 kN; A_sw/s = 1264,3 mm²/m; s_hesap = 124,24 mm; s_orta = 120 mm; V_r = 428,98 kN (± %0,1). Kaynak: Elle hesap: V_cr = 0,65·f_ctd·b_w·d·(1 + 0,07·N_d/A_c) | | |
| 6 | “Betonarme kiriş: kesme ve etriye” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Düşük kesme: en az etriye. Şu girdileri gir: V_d = 60 kN; diğerleri varsayılan. | A_sw/s = 295,71 mm²/m; s_hesap = 339,96 mm; s_orta = 220 mm (± %0,1). Kaynak: Elle hesap: (A_sw/s)_min = 0,3·f_ctd·b_w / f_ywd | | |
| 7 | “Betonarme kolon: N–M etkileşimi” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C30 / B420C, 400 × 400, 6Ø20 iki yüzde, N_d = 1200 kN. Şu girdileri gir: Beton sınıfı = C30/37; b = 400 mm; h = 400 mm; Ø (Boyuna donatı çapı) = Ø20; n_b = 3; n_h = 2; N_d = 1200 kN; M_d = 150 kN·m; diğerleri varsayılan. | A_st = 1885 mm²; N_0 = 3376,4 kN; N_t = -688,42 kN; N_b = 1204,1 kN; M_b = 236,76 kN·m; M_r = 236,68 kN·m (± %0,1). Kaynak: Elle hesap: gerinim uyumu, iki sıra donatı (dengeli durum c_b = 600d/(600 + f_yd)) | | |
| 8 | “Betonarme kolon: N–M etkileşimi” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C25 / B500C, 300 × 600, 8Ø22, N_d = 500 kN. Şu girdileri gir: Beton sınıfı = C25/30; Donatı çeliği = B500C; b = 300 mm; h = 600 mm; c_c = 25 mm; Ø_w (Etriye çapı) = Ø10; Ø (Boyuna donatı çapı) = Ø22; n_b = 4; n_h = 2; N_d = 500 kN; M_d = 300 kN·m; diğerleri varsayılan. | A_st = 3041,1 mm²; N_0 = 3829,1 kN; N_t = -1322,2 kN; N_b = 1138,9 kN; M_b = 520,07 kN·m; M_r = 452,77 kN·m (± %0,1). Kaynak: Elle hesap: gerinim uyumu, iki sıra donatı | | |
| 9 | “Tek doğrultuda çalışan döşeme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Kenar açıklık 3,6 m, h = 130 mm, g = 1,5, q = 2 kN/m². Şu girdileri gir: ; diğerleri varsayılan. | h_min = 120 mm; d = 105 mm; G = 4,75 kN/m²; p_d = 9,85 kN/m²; M_açıklık = 11,605 kN·m/m; M_mesnet = 12,766 kN·m/m; A_s,açıklık = 314,79 mm²/m; A_s,mesnet = 347,73 mm²/m; A_s,min = 210 mm²/m (± %0,1). Kaynak: Elle hesap: TS 500 11.2; M = p_d·l²/11 ve p_d·l²/10 | | |
| 10 | “Tek doğrultuda çalışan döşeme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Basit mesnetli 3,0 m, C30 / B500C. Şu girdileri gir: Beton sınıfı = C30/37; Donatı çeliği = B500C; Mesnet durumu = tek açıklık, basit mesnetli; l_k = 3 m; l_u = 7,5 m; h = 120 mm; c_c = 15 mm; Ø (Ana donatı çapı) = Ø8; g_k = 2 kN/m²; q_k = 3,5 kN/m²; diğerleri varsayılan. | h_min = 120 mm; p_d = 12,6 kN/m²; M_açıklık = 14,175 kN·m/m; A_s,açıklık = 337,19 mm²/m (± %0,1). Kaynak: Elle hesap: M = p_d·l²/8 | | |
| 11 | “Tek doğrultuda çalışan döşeme” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Konsol 1,5 m, q = 5 kN/m². Şu girdileri gir: Mesnet durumu = konsol; l_k = 1,5 m; l_u = 6 m; h = 150 mm; Ø (Ana donatı çapı) = Ø12; q_k = 5 kN/m²; diğerleri varsayılan. | h_min = 125 mm; p_d = 15,35 kN/m²; M_mesnet = 17,269 kN·m/m; A_s,mesnet = 397,76 mm²/m (± %0,1). Kaynak: Elle hesap: M = p_d·l²/2, h ≥ l/12 | | |
| 12 | “Beton karışım tasarımı” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C25/30, XC1, S3, D_maks 22,4 mm, 7 gün. Şu girdileri gir: ; diğerleri varsayılan. | f_cm = 33 MPa; (s/ç)_dayanım = 0,498; S = 202,7 kg/m³; Ç = 407,03 kg/m³; Sıkışmış hava = 1,7001 %; V_a = 651,08 L; A_ince = 724,65 kg/m³; A_iri = 1000,7 kg/m³; β_cc = 0,77843; f_cm(t) = 25,688 MPa (± %0,1). Kaynak: Elle hesap: ACI 211.1 Çizelge 6.3.3 / 6.3.4 ara değer, mutlak hacim; β_cc = exp(0,25(1 − √(28/t))) | | |
| 13 | “Beton karışım tasarımı” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C30/37, σ = 5 MPa, XC4, S2, D_maks 31,5 mm, %10 katkı, 3 gün / 10 °C. Şu girdileri gir: Beton sınıfı = C30/37; Standart sapma = biliniyor (Δ = 1,48·σ); σ = 5 MPa; Çevresel etki sınıfı = XC4 (ıslanma – kuruma döngüsü); Kıvam (çökme) sınıfı = S2 (50–90 mm); D_maks (En büyük agrega tane boyutu) = 31,5 mm; Katkıyla su azaltımı = 10 %; Çimento sınıfı (dayanım gelişimi) = R: CEM 42,5 R, 52,5 N / R (s = 0,20); t = 3 gün; T = 10 °C; diğerleri varsayılan. | f_cm = 37,4 MPa; (s/ç)_dayanım = 0,446; S = 167,54 kg/m³; Ç = 375,66 kg/m³; V_a = 701,05 L; A_ince = 780,27 kg/m³; β_cc = 0,56079; f_cm(t) = 20,974 MPa; t_fck = 10,282 gün (± %0,1). Kaynak: Elle hesap: f_cm = f_ck + 1,48σ; TS EN 1992-1-1 (B.10) sıcaklık düzeltmeli yaş | | |
| 14 | “Beton karışım tasarımı” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: C40/50, XS1, S1, D_maks 16 mm (Abrams uzatması). Şu girdileri gir: Beton sınıfı = C40/50; Çevresel etki sınıfı = XS1 (deniz havası); Kıvam (çökme) sınıfı = S1 (10–40 mm); D_maks (En büyük agrega tane boyutu) = 16 mm; diğerleri varsayılan. | f_cm = 48 MPa; (s/ç)_dayanım = 0,35173; S = 193,69 kg/m³; Ç = 550,69 kg/m³ (± %0,1). Kaynak: Elle hesap: 40 MPa üstünde s/ç = 0,42 − 0,05·ln(f/40)/ln(40/35) | | |
| 15 | “Beton karışım tasarımı” hesabını aç (Betonarme ve yapı malzemeleri). Örnek: Dayanım gelişimi: CEM 42,5 N, 7 gün (β_cc = e^(−0,25)). Şu girdileri gir: T = 20 °C; diğerleri varsayılan. | β_cc = 0,77843 (± %0,1). Kaynak: TS EN 1992-1-1 (3.2): s = 0,25, t = 7 gün → β_cc ≈ 0,779 | | |

## HD-HEAT · Hesap doğrulama: Isı transferi

**Amaç:** Isı transferi hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Düzlem duvarda iletim” hesabını aç (Isı transferi). Örnek: 3 × 5 m duvar, 0,3 m, k = 0,9. Şu girdileri gir: k = 0,9 W/m·K; A = 15 m²; L = 300 mm; T₁ = 16 °C; T₂ = 2 °C; diğerleri varsayılan. | Q̇ = 630 W; R = 0,022222 K/W (± %0,1). Kaynak: Çengel, Isı ve Kütle Transferi, Örnek 3-1 (Q̇ = 630 W) | | |
| 2 | “Çok katmanlı duvar ve yalıtım” hesabını aç (Isı transferi). Örnek: Sıvalı tuğla + 60 mm EPS duvar (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | R_T = 2,1722 m²K/W; U = 0,46036 W/m²K; d_gerek = 53,111 mm; d_seç = 60 mm (± %0,1). Kaynak: Elle hesap: R_T = R_si + Σd/λ + R_se (TS 825 / EN ISO 6946) | | |
| 3 | “Çok katmanlı duvar ve yalıtım” hesabını aç (Isı transferi). Örnek: Tek katman 200 mm betonarme, elle λ = 2,5. Şu girdileri gir: Katman sayısı = 1; 1. katman malzemesi = elle λ; d_1 = 200 mm; λ_1 = 2,5 W/m·K; T_i = 20 °C; T_e = 0 °C; φ_i = 50 %; diğerleri varsayılan. | U = 4 W/m²K; q″ = 80 W/m²; T_si = 9,6 °C (± %0,1). Kaynak: Elle hesap: U = 1/(0,13 + 0,2/2,5 + 0,04) = 4,0 W/m²K | | |
| 4 | “Yalıtımlı boru: ısı kaybı ve yüzey sıcaklığı” hesabını aç (Isı transferi). Örnek: Yalıtımlı buhar borusu, h_o = 18. Şu girdileri gir: Boru (EN 10255 / EN 10220) = elle (dış çap); D_d = 55 mm; s = 2,5 mm; λ_b = 80 W/m·K; Yalıtım malzemesi = elle λ; λ_y = 0,05 W/m·K; δ = 30 mm; T_f = 320 °C; h_i = 60 W/m²K; T_a = 5 °C; Konum / dış katsayı = elle h_o; h_o = 18 W/m²K; diğerleri varsayılan. | q′ = 121 W/m (± %1). Kaynak: Çengel & Ghajar, Bölüm 3, yalıtımlı buhar borusundan ısı kaybı örneği (121 W/m) | | |
| 5 | “Kanatçık ve soğutucu” hesabını aç (Isı transferi). Örnek: Uzun bakır çubuk, D = 5 mm. Şu girdileri gir: Kanat tipi = iğne (dairesel); Uç koşulu = yalıtılmış uç; Malzeme = elle λ; λ = 398 W/m·K; L = 500 mm; D = 5 mm; W = 50 mm; B = 50 mm; N = 1; h = 100 W/m²K; T_b = 100 °C; T_∞ = 25 °C; diğerleri varsayılan. | Q̇_k = 8,3 W (± %1). Kaynak: Incropera, Bölüm 3.6, çok uzun çubuk kanat örneği (bakır, k = 398, 8,3 W) | | |
| 6 | “Kanatçık ve soğutucu” hesabını aç (Isı transferi). Örnek: Alüminyum dikdörtgen kanat, yalıtılmış uç. Şu girdileri gir: Kanat tipi = düz (dikdörtgen kesitli); Uç koşulu = yalıtılmış uç; Malzeme = elle λ; λ = 200 W/m·K; L = 30 mm; t = 1,5 mm; B = 60 mm; h = 40 W/m²K; T_b = 80 °C; T_∞ = 25 °C; diğerleri varsayılan. | Q̇_k = 7,5119 W (± %0,1). Kaynak: Elle hesap: Q̇ = √(hPλA_c)·θ_b·tanh(mL) | | |
| 7 | “Isı değiştirici (LMTD ve ε-NTU)” hesabını aç (Isı transferi). Örnek: Ters akış yağ soğutucu: gereken alan. Şu girdileri gir: Akış düzeni = ters akış; Hesap kipi = sıcak çıkış hedefi → gereken alan; T_h1 = 100 °C; ṁ_h = 0,1 kg/s; c_ph = 2,131 kJ/kg·K; T_c1 = 30 °C; ṁ_c = 0,2 kg/s; c_pc = 4,178 kJ/kg·K; U = 38,1 W/m²K; R_f = 0 m²K/W; T_h2 = 60 °C; diğerleri varsayılan. | Q̇ = 8,524 kW; T_c2 = 40,2 °C; A = 5,18 m² (± %1). Kaynak: Incropera, Örnek 11.1 (eş merkezli borulu ters akış, A = πDL = 5,18 m², L = 65,9 m) | | |
| 8 | “Isı değiştirici (LMTD ve ε-NTU)” hesabını aç (Isı transferi). Örnek: Ters akış, NTU = 2, C_r = 0,5. Şu girdileri gir: Akış düzeni = ters akış; Hesap kipi = U ve A belli → çıkış sıcaklıkları; T_h1 = 100 °C; ṁ_h = 1 kg/s; c_ph = 1 kJ/kg·K; T_c1 = 0 °C; ṁ_c = 2 kg/s; c_pc = 1 kJ/kg·K; U = 1000 W/m²K; R_f = 0 m²K/W; A = 2 m²; diğerleri varsayılan. | ε = 0,7746; NTU = 2 (± %0,1). Kaynak: Elle hesap: ε = (1 − e^(−NTU(1−C_r))) / (1 − C_r·e^(−NTU(1−C_r))) | | |
| 9 | “Taşınım katsayısı” hesabını aç (Isı transferi). Örnek: Rüzgârda buhar borusu (film 60 °C). Şu girdileri gir: Durum = silindire dik akış (çapraz); Akışkan = hava (1 atm); T_∞ = 4 °C; T_s = 116 °C; V = 8 m/s; D = 100 mm; L = 1 m; diğerleri varsayılan. | Re = 42190; Nu = 124 (± %1). Kaynak: Çengel & Ghajar, Bölüm 7, rüzgârdaki buhar borusu örneği (özellikler 60 °C, Nu = 124) | | |
| 10 | “Taşınım katsayısı” hesabını aç (Isı transferi). Örnek: Yatay sıcak su borusu, doğal taşınım. Şu girdileri gir: Durum = yatay silindirde doğal taşınım; Akışkan = hava (1 atm); T_∞ = 20 °C; T_s = 70 °C; D = 80 mm; L = 6 m; diğerleri varsayılan. | Ra = 1,8670·10⁶; Nu = 17,4; Q̇ = 443 W (± %1). Kaynak: Çengel & Ghajar, Bölüm 9, yatay sıcak su borusu örneği (6 m, Ø8 cm, Q̇ = 443 W) | | |
| 11 | “Taşınım katsayısı” hesabını aç (Isı transferi). Örnek: Boruda su ısıtma, Dittus–Boelter. Şu girdileri gir: Durum = boru içinde zorlanmış akış; Akışkan = su; T_∞ = 40 °C; T_s = 80 °C; V = 0,2358 m/s; D = 30 mm; L = 5 m; Türbülans bağıntısı = Dittus–Boelter; diğerleri varsayılan. | Re = 10750; Nu = 69,4; h = 1460 W/m²K (± %1). Kaynak: Çengel & Ghajar, Bölüm 8, borudaki suyun elektrikle ısıtılması örneği (40 °C, D = 3 cm, h = 1460 W/m²K) | | |
| 12 | “Işınımla ısı geçişi” hesabını aç (Isı transferi). Örnek: Paralel levhalar, 800 K / 500 K. Şu girdileri gir: Geometri = paralel büyük levhalar; T₁ = 526,85 °C; T₂ = 226,85 °C; ε₁ = 0,2; ε₂ = 0,7; A = 1 m²; n = 0; diğerleri varsayılan. | q″ = 3625 W/m² (± %0,5). Kaynak: Çengel & Ghajar, Bölüm 13, paralel levhalar arası ışınım örneği (3625 W/m²) | | |
| 13 | “Işınımla ısı geçişi” hesabını aç (Isı transferi). Örnek: Aynı levhalar, ε = 0,1 alüminyum kalkan. Şu girdileri gir: Geometri = paralel büyük levhalar; T₁ = 526,85 °C; T₂ = 226,85 °C; ε₁ = 0,2; ε₂ = 0,7; A = 1 m²; n = 1; ε_k = 0,1; diğerleri varsayılan. | q″ = 806 W/m² (± %0,5). Kaynak: Çengel & Ghajar, Bölüm 13, ışınım kalkanı örneği (806 W/m²) | | |
| 14 | “Toplu kapasite: ısınma ve soğuma süresi” hesabını aç (Isı transferi). Örnek: Isıl çift bağlantısı, %99'a varma. Şu girdileri gir: Cisim = küre; D = 1 mm; Malzeme = elle (ρ, c, λ); ρ = 8500 kg/m³; c = 320 J/kg·K; λ = 35 W/m·K; h = 210 W/m²K; T_i = 0 °C; T_∞ = 100 °C; Hesap kipi = hedef sıcaklık → süre; T_h = 99 °C; diğerleri varsayılan. | t = 10 s (± %1). Kaynak: Çengel & Ghajar, Örnek 4-1 (t ≈ 10 s) | | |
| 15 | “Toplu kapasite: ısınma ve soğuma süresi” hesabını aç (Isı transferi). Örnek: Isıl çift, τ = 1 s, 199 °C'ye varma. Şu girdileri gir: Cisim = küre; D = 0,706 mm; Malzeme = elle (ρ, c, λ); ρ = 8500 kg/m³; c = 400 J/kg·K; λ = 20 W/m·K; h = 400 W/m²K; T_i = 25 °C; T_∞ = 200 °C; Hesap kipi = hedef sıcaklık → süre; T_h = 199 °C; diğerleri varsayılan. | τ = 1 s; t = 5,2 s (± %1). Kaynak: Incropera, Örnek 5.1 (D = 0,706 mm, t = 5,2 s) | | |

## HD-HVAC · Hesap doğrulama: Isıtma, soğutma ve klima

**Amaç:** Isıtma, soğutma ve klima hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Bina ısı kaybı ve kazan gücü” hesabını aç (Isıtma, soğutma ve klima). Örnek: Ankara, 100 m² müstakil konut (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | Φ_HL = 7,6512 kW; q_A = 76,512 W/m²; Q_seç = 24 kW (± %0,1). Kaynak: Elle hesap: EN 12831 basitleştirilmiş, Φ = (ΣbUA + ΔU_KB·ΣA)·ΔT + 0,34·V̇·ΔT; TS 825 b = 0,8 / 0,5 | | |
| 2 | “Bina ısı kaybı ve kazan gücü” hesabını aç (Isıtma, soğutma ve klima). Örnek: İstanbul dairesi, pilotili, sızıntı belirleyici. Şu girdileri gir: İl (TS 2164 dış sıcaklık) = İstanbul · −3 °C · 2. bölge; A_f = 80 m²; h = 2,8 m; A_D = 80 m²; U_D = 0,5 W/m²K; A_P = 12 m²; U_P = 2,4 W/m²K; A_T = 80 m²; U_T = 0,5 W/m²K; Çatı / tavan türü = düz çatı / dış havaya (b = 1,0); A_t = 80 m²; U_t = 0,7 W/m²K; Döşeme türü = dış hava üstünde (pilotiler, b = 1,0); ΔU_KB (Isıl köprü payı) = 0,05 · iyi çözülmüş detaylar (EN ISO 14683); n_min = 0,3 1/h; n_50 = 6 1/h; e (Rüzgâr korunma katsayısı) = çok cephe, korunaksız (e = 0,05); z = 0 %; Kullanım sıcak suyu = yalnız ısıtma; diğerleri varsayılan. | Φ_HL = 5,1312 kW; V̇_s = 134,4 m³/h; Q_seç = 12 kW (± %0,1). Kaynak: Elle hesap: İstanbul T_e = −3 °C (TS 2164), V̇_s = 2·V·n₅₀·e = 134,4 m³/h > n_min·V | | |
| 3 | “Soğutma yükü ve klima seçimi” hesabını aç (Isıtma, soğutma ve klima). Örnek: Güney cepheli 25 m² oda (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | Q_top = 2,0033 kW; SHR = 0,80716; Q_seç = 9000 BTU/h (± %0,2). Kaynak: Elle hesap: ASHRAE CLTD (13 + 1,6 K), SHGF = 344 W/m², SC·CLF = 0,6·0,75, Magnus nem oranı | | |
| 4 | “Soğutma yükü ve klima seçimi” hesabını aç (Isıtma, soğutma ve klima). Örnek: Batı cepheli ofis, düz çatı, 6 kişi. Şu girdileri gir: A_f = 40 m²; Dış cephe yönü = batı; A_D = 15 m²; A_P = 6 m²; Çatı = düz çatı, güneşe açık; A_T = 40 m²; n = 6; q_ayd = 10 W/m²; P_cih = 900 W; z = 0 %; diğerleri varsayılan. | Q_D = 194,4 W; Q_T = 473,6 W; Q_güneş = 1838,7 W (± %0,1). Kaynak: Elle hesap: ASHRAE CLTD batı duvar 20 K, düz çatı 28 K; SHGF batı 681 W/m² | | |
| 5 | “Panel radyatör seçimi” hesabını aç (Isıtma, soğutma ve klima). Örnek: Tip 22 / 600, 70/55/20 °C (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | ΔT_ln = 42,055 K; q = 1203,5 W; L_gerek = 1246,3 mm; L_seç = 1400 mm (± %0,1). Kaynak: Elle hesap: EN 442, ΔT_ln = 15/ln(50/35) = 42,06 K, q = q₅₀·(ΔT/50)^1,33 | | |
| 6 | “Panel radyatör seçimi” hesabını aç (Isıtma, soğutma ve klima). Örnek: Katalog: 1515 W'lık panel 90/70/20 °C'de. Şu girdileri gir: Φ = 1515 W; Radyatör tipi = elle (q₅₀ ve n); q_50 = 1515 W/m; n = 1,33; T_g = 90 °C; T_d = 70 °C; T_i = 20 °C; diğerleri varsayılan. | f = 1,2586; q = 1906,8 W (± %0,2). Kaynak: EN 442 dönüşümü: ΔT_ln(90/70/20) = 59,44 K, f = (59,44/50)^1,33 = 1,259 (katalog dönüşüm tabloları) | | |
| 7 | “Yerden ısıtma” hesabını aç (Isıtma, soğutma ve klima). Örnek: EN 1264 temel karakteristik: 100 W/m² ↔ 9 K. Şu girdileri gir: Φ = 2000 W; A_F = 20 m²; diğerleri varsayılan. | θ_F,m = 29 °C; q_G = 100 W/m² (± %0,3). Kaynak: TS EN 1264-2: q = 8,92·(θ_F,m − θ_i)^1,1; 29 °C / 20 °C sınır eğrisinde q_G = 100 W/m² | | |
| 8 | “Yerden ısıtma” hesabını aç (Isıtma, soğutma ve klima). Örnek: Seramik, T = 150 mm, 16 mm boru (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | q = 60 W/m²; K_H = 5,1855 W/m²K; Δθ_H = 11,571 K (± %0,3). Kaynak: Elle hesap: EN 1264-2 A tipi, B = 6,7; a_B = 0,9822, a_T^−1, a_u^0, a_D^−1 (Ek A çizelgeleri, R = 0,01) | | |
| 9 | “Isıtma tesisatı pompası ve genleşme tankı” hesabını aç (Isıtma, soğutma ve klima). Örnek: 25 kW, 70/50 °C, DN 25 çelik (varsayılan). Şu girdileri gir: ; diğerleri varsayılan. | V̇ = 1,0935 m³/h; DN = 25; R = 134,12 Pa/m; V_n = 23,02 L (± %1). Kaynak: Elle hesap (ayrı betik): ρ = 983,3, μ = 0,467 mPa·s (60 °C), Swamee–Jain; EN 12828 V_n = (V_e + V_WR)(p_e+1)/(p_e−p_0) | | |
| 10 | “Isıtma tesisatı pompası ve genleşme tankı” hesabını aç (Isıtma, soğutma ve klima). Örnek: Genleşme katsayısı 70 °C: %2,27. Şu girdileri gir: ; diğerleri varsayılan. | e = 2,27 %; V_e = 5,675 L (± %0,5). Kaynak: Recknagel / genleşme kabı üretici tabloları: suyun 10 → 70 °C genleşmesi %2,27 | | |
| 11 | “Isı pompası: COP, SCOP ve maliyet” hesabını aç (Isıtma, soğutma ve klima). Örnek: Carnot COP: W35 / A−10, yaklaşma 5 / 8 K. Şu girdileri gir: ; diğerleri varsayılan. | COP_C = 5,3991; COP_t = 2,9695; COP_A = 4,2008 (± %0,1). Kaynak: Çengel & Boles: COP_C = T_H/(T_H − T_L); T_H = 40 °C, T_L = −18 °C (tasarım), −1 °C (A7) | | |
| 12 | “Isı pompası: COP, SCOP ve maliyet” hesabını aç (Isıtma, soğutma ve klima). Örnek: EN 14825 ortalama iklim, 10 kW bina, 12 kW ısı pompası. Şu girdileri gir: ; diğerleri varsayılan. | Q_yıl = 20656 kWh; SCOP = 4,1759; T_iv = -4,4669 °C (± %0,3). Kaynak: Elle hesap (ayrı betik): EN 14825 bin saatleri, PLR = (16 − T_j)/26, T_g = 20 + 15·PLR^(1/1,3) | | |
| 13 | “Güneşli su ısıtıcı” hesabını aç (Isıtma, soğutma ve klima). Örnek: Ankara, 4 kişi, 2 düz kolektör (4 m²). Şu girdileri gir: Boyutlandırma = kolektör sayısı belli; n_k = 2; diğerleri varsayılan. | Q_g = 7,6758 kWh/gün; V_d = 300 L; f = 80,61 % (± %1). Kaynak: Elle hesap (ayrı betik): Duffie–Beckman eğik yüzey + EN 15316-4-3 f-chart (1,029Y − 0,065X − …) | | |
| 14 | “Güneşli su ısıtıcı” hesabını aç (Isıtma, soğutma ve klima). Örnek: Kolektör verim eğrisi, ΔT = 50 K, G = 800. Şu girdileri gir: T_sc = 80 °C; T_ş = 20 °C; Kolektör tipi = elle (η₀, a₁, a₂); η_0 = 0,8; a_1 = 3,5 W/m²K; a_2 = 0,015 W/m²K²; diğerleri varsayılan. | η = 60,595 % (± %0,1). Kaynak: EN ISO 9806: η = η₀ − a₁·ΔT/G − a₂·ΔT²/G; ΔT = (80 + 20)/2 − 11,875 (Ankara yıllık ort.) = 38,1 K | | |

## HD-MANUF · Hesap doğrulama: İmalat

**Amaç:** İmalat hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Tornalama: kesme değerleri ve güç” hesabını aç (İmalat). Örnek: Kalpakjian örnek: Ø12,7 mm çubuk, 400 1/dk, 8 in/dk ilerleme. Şu girdileri gir: D = 12,7 mm; L = 152,4 mm; v_c = 15,9593 m/dk; f = 0,508 mm/dev; a_p = 0,254 mm; r_ε = 0,8 mm; diğerleri varsayılan. | n = 400 1/dk; v_f = 203,2 mm/dk; t_c = 0,75 dk (± %1). Kaynak: Kalpakjian & Schmid, Manufacturing Engineering and Technology, örnek 'Material-removal rate and cutting force in turning' (6 in boy, 0,5 in çap, N = 400 1/dk, 8 in/dk → t = 0,75 dk) | | |
| 2 | “Tornalama: kesme değerleri ve güç” hesabını aç (İmalat). Örnek: Kienzle elle hesap: C45, v_c 200, f 0,3, a_p 3, κ_r 90°, γ₀ 0°. Şu girdileri gir: İş parçası malzemesi = Islah çeliği (C45, 42CrMo4); D = 80 mm; v_c = 200 m/dk; f = 0,3 mm/dev; a_p = 3 mm; κ_r = 90 °; γ₀ = 0 °; r_ε = 1,2 mm; η = 0,8; diğerleri varsayılan. | k_c = 2297 N/mm²; F_c = 2067,3 N; P_c = 6,891 kW; P_mot = 8,614 kW; R_t = 9,375 µm; R_a = 2,344 µm; n = 795,77 1/dk (± %1). Kaynak: Elle: h = 0,3 mm, 0,3^−0,25 = 1,3512; k_c = 1700·1,3512 = 2297,0 N/mm², F_c = k_c·3·0,3 = 2067,3 N, P_c = 200·3·0,3·2297,0/60000 = 6,891 kW, P_mot = 6,891/0,8, R_t = 0,09/9,6·1000 = 9,375 µm | | |
| 3 | “Frezeleme: kesme değerleri ve güç” hesabını aç (İmalat). Örnek: Elle hesap: Ø50, z 4, a_e 25 (yarım), f_z 0,1, v_c 157,08. Şu girdileri gir: İş parçası malzemesi = Yapı çeliği (S235, C15); D_c = 50 mm; z = 4; v_c = 157,08 m/dk; f_z = 0,1 mm/diş; a_e = 25 mm; a_p = 4 mm; κ_r = 90 °; γ₀ = 0 °; L = 200 mm; diğerleri varsayılan. | n = 1000 1/dk; v_f = 400 mm/dk; φ = 90 °; h_m = 0,063662 mm; Q = 40 cm³/dk; k_c = 2986,2 N/mm²; P_c = 1,9908 kW; t_c = 0,625 dk (± %1). Kaynak: Elle: n = 157,08·1000/(π·50) = 1000; v_f = 0,1·4·1000 = 400; φ = arccos(0) = 90°; h_m = 0,1·(2·25/50)/(π/2) = 0,063 66; k_c = 1500·0,063 66^−0,25 = 2986,2; P_c = 4·25·400·2986,2/6·10⁷ = 1,991 kW; t = (200 + 50)/400 = 0,625 dk | | |
| 4 | “Delme: kesme değerleri, moment ve itme” hesabını aç (İmalat). Örnek: Kalpakjian örnek: Ø10 mm, f 0,2 mm/dev, 800 1/dk. Şu girdileri gir: D_c = 10 mm; v_c = 25,1327 m/dk; f = 0,2 mm/dev; diğerleri varsayılan. | n = 800 1/dk; v_f = 160 mm/dk; Q = 12,566 cm³/dk (± %1). Kaynak: Kalpakjian & Schmid, 'Material-removal rate and torque in drilling': MRR = π·10²/4·0,2·800 = 12 570 mm³/dk (210 mm³/s) | | |
| 5 | “Delme: kesme değerleri, moment ve itme” hesabını aç (İmalat). Örnek: Elle hesap: yapı çeliği Ø20, σ 118°, f 0,25, v_c 25, γ₀ 0°. Şu girdileri gir: İş parçası malzemesi = Yapı çeliği (S235, C15); D_c = 20 mm; σ (Uç açısı) = 118°; v_c = 25 m/dk; f = 0,25 mm/dev; L = 40 mm; γ₀ = 0 °; diğerleri varsayılan. | h_m = 0,10715 mm; k_c = 2621,7 N/mm²; M_c = 32,771 N·m; F_f = 2809,1 N; P_c = 1,3655 kW; l_a = 6,0086 mm (± %1). Kaynak: Elle: h_m = 0,125·sin 59° = 0,107 15; k_c = 1500·0,107 15^−0,25 = 2621,7; M_c = k_c·D²·f/8000 = 2621,7·400·0,25/8000 = 32,77 N·m; F_f = 0,5·2621,7·10·0,25·sin 59° = 2809,1 N; l_a = 10/tan 59° = 6,009 mm | | |
| 6 | “Sac büküm: açınım ve pres kuvveti” hesabını aç (İmalat). Örnek: DIN 6935: t 2, r_i 2, 90°, a 50, b 30. Şu girdileri gir: t = 2 mm; r_i = 2 mm; β = 90 °; a = 50 mm; b = 30 mm; K faktörü = DIN 6935 bağıntısından; diğerleri varsayılan. | K = 0,325; BA = 4,1626 mm; OSSB = 4 mm; BD = 3,8374 mm; L_a = 76,163 mm; V = 16 mm (± %1). Kaynak: DIN 6935: k = 0,65 + 0,5·lg(1) = 0,65 → K = 0,325; BA = π/2·(2 + 0,65) = 4,1626; BD = 2·4 − 4,1626 = 3,8374; L = 80 − 3,8374 (elle) | | |
| 7 | “Sac büküm: açınım ve pres kuvveti” hesabını aç (İmalat). Örnek: Abkant tonaj tablosu: σ_b 45 kgf/mm², t 2, V 16 → ≈ 16 t/m. Şu girdileri gir: t = 2 mm; r_i = 2,5 mm; L_b = 1000 mm; R_m = 441,299 MPa; diğerleri varsayılan. | F = 16 t; V = 16 mm (± %1). Kaynak: Hava bükümü tonaj tablosu (yumuşak çelik σ_b = 45 kgf/mm²): t = 2 mm, V = 16 mm → 16 t/m | | |
| 8 | “Tolerans zinciri (boyut zinciri)” hesabını aç (İmalat). Örnek: Varsayılan zincir: yatak + burç + yatak (elle). Şu girdileri gir: ; diğerleri varsayılan. | L₀ = 0,3 mm; ES₀ = 0,39 mm; EI₀ = -0,05 mm; T₀ = 0,44 mm; T_RSS = 0,22091 mm; μ₀ = 0,47 mm (± %1). Kaynak: Elle: L₀ = 60 − 20 − 19,7 − 20 = 0,3; ES = 0,1 + 0,12 + 0,05 + 0,12 = 0,39; EI = 0 − 0 − 0,05 − 0 = −0,05; T_RSS = √(0,1² + 0,12² + 0,1² + 0,12²) = 0,2209 | | |
| 9 | “Tolerans zinciri (boyut zinciri)” hesabını aç (İmalat). Örnek: İki halka, ±0,1 ve ±0,1: RSS = 0,2·√2/2. Şu girdileri gir: Halka sayısı = 2; L_1 = 50 mm; es_1 = 0,1 mm; ei_1 = -0,1 mm; 1. halka yönü = artıran (+); L_2 = 30 mm; es_2 = 0,1 mm; ei_2 = -0,1 mm; 2. halka yönü = azaltan (−); G_min = 19,6 mm; G_max = 20,4 mm; diğerleri varsayılan. | L₀ = 20 mm; T₀ = 0,4 mm; T_RSS = 0,28284 mm; L_max = 20,2 mm; L_min = 19,8 mm (± %1). Kaynak: Elle: T_RSS = √(0,2² + 0,2²) = 0,2828 | | |

## HD-CHARTS · Hesap doğrulama: Diyagramlar

**Amaç:** Diyagramlar hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Moody diyagramı” hesabını aç (Diyagramlar). Örnek: Re = 10⁵, ε/D = 0,0002. Şu girdileri gir: Re = 100000; ε/D = 2,00000·10⁻⁴; diğerleri varsayılan. | f = 0,019005 (± %0,001). Kaynak: Colebrook–White, yinelemeli elle hesap | | |
| 2 | “Moody diyagramı” hesabını aç (Diyagramlar). Örnek: Pürüzsüz boru, Re = 10⁶. Şu girdileri gir: Re = 1,00000·10⁶; ε/D = 0; diğerleri varsayılan. | f = 0,011645 (± %0,001). Kaynak: Colebrook–White, yinelemeli elle hesap | | |
| 3 | “Moody diyagramı” hesabını aç (Diyagramlar). Örnek: Tam pürüzlü, ε/D = 0,01. Şu girdileri gir: Re = 1,00000·10⁸; ε/D = 0,01; diğerleri varsayılan. | f_∞ = 0,037904; f = 0,037904 (± %0,01). Kaynak: von Kármán: 1/√f = 2·log(3,7/(ε/D)) | | |
| 4 | “Moody diyagramı” hesabını aç (Diyagramlar). Örnek: Laminer, Re = 1500. Şu girdileri gir: Re = 1500; ε/D = 0,001; diğerleri varsayılan. | f = 0,042667 (± %1e-07). Kaynak: f = 64/Re | | |
| 5 | “Demir–karbon faz diyagramı” hesabını aç (Diyagramlar). Örnek: %0,35 C, ötektoidin hemen altı. Şu girdileri gir: C = 0,35 %; T = 726 °C; diğerleri varsayılan. | W₁ = 95 %; A₁ = 727 °C (± %0,5). Kaynak: Callister, Örnek Problem 9.4 (W_α = 0,95) | | |
| 6 | “TTT ve CCT diyagramı” hesabını aç (Diyagramlar). Örnek: C45 martenzit başlangıcı. Şu girdileri gir: Çelik = C45 (AISI 1045); İşlem = sürekli soğuma (CCT); Soğutma ortamı (CCT) = yağ; T_i = 400 °C; t_i = 300 s; diğerleri varsayılan. | Mₛ = 328,89 °C (± %1). Kaynak: Andrews (1965): M_s = 539 − 423C − 30,4Mn (C 0,45, Mn 0,65) | | |
| 7 | “Psikrometrik diyagram” hesabını aç (Diyagramlar). Örnek: 25 °C, %50 bağıl nem, deniz seviyesi. Şu girdileri gir: t = 25 °C; φ = 50 %; p = 101,325 kPa; diğerleri varsayılan. | p_ws = 3,1699 kPa; x = 9,8832 g/kg; h = 50,328 kJ/kg; t_ç = 13,86 °C; v = 0,85805 m³/kg (± %0,3). Kaynak: ASHRAE Fundamentals, bölüm 1 (p_ws 3,1699 kPa) ve tablolar | | |

## HD-MAT · Hesap doğrulama: Malzemeler

**Amaç:** Malzemeler hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Makine bölümü (Ctrl+1). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Çelik kütüphanesi” hesabını aç (Malzemeler). Örnek: S235JR akma dayanımı. Şu girdileri gir: Malzeme = S235JR · 1.0038; S = 2; diğerleri varsayılan. | R_p0,2 = 235 MPa; σ_em = 117,5 MPa (± %1e-07). Kaynak: EN 10025-2 (t ≤ 16 mm) | | |
| 2 | “Çelik kütüphanesi” hesabını aç (Malzemeler). Örnek: S355J2 akma dayanımı. Şu girdileri gir: Malzeme = S355J2 · 1.0577; S = 2; diğerleri varsayılan. | R_p0,2 = 355 MPa; σ_em = 177,5 MPa (± %1e-07). Kaynak: EN 10025-2 (t ≤ 16 mm) | | |
| 3 | “Çelik kütüphanesi” hesabını aç (Malzemeler). Örnek: 42CrMo4 +QT akma dayanımı. Şu girdileri gir: Malzeme = 42CrMo4 · 1.7225; S = 2; diğerleri varsayılan. | R_p0,2 = 750 MPa; σ_em = 375 MPa (± %1e-07). Kaynak: EN 10083-3 (16 < d ≤ 40 mm) | | |
| 4 | “Çelik kütüphanesi” hesabını aç (Malzemeler). Örnek: 1.4301 akma dayanımı. Şu girdileri gir: Malzeme = X5CrNi18-10 · 1.4301; S = 2; diğerleri varsayılan. | R_p0,2 = 230 MPa; σ_em = 115 MPa (± %1e-07). Kaynak: EN 10088-2 | | |
| 5 | “Alüminyum, bakır, titanyum ve plastik” hesabını aç (Malzemeler). Örnek: EN AW-6082 T6 profil akma dayanımı. Şu girdileri gir: Malzeme = EN AW-6082 T6 · alüminyum; S = 2; diğerleri varsayılan. | R_p0,2 = 250 MPa; R_m = 290 MPa; σ_em = 125 MPa (± %1e-07). Kaynak: EN 755-2:2016 tablo, 6082 T6 açık profil e ≤ 5 mm: R_p0,2 ≥ 250, R_m ≥ 290 MPa | | |
| 6 | “Alüminyum, bakır, titanyum ve plastik” hesabını aç (Malzemeler). Örnek: Ti-6Al-4V tavlı akma dayanımı. Şu girdileri gir: Malzeme = Ti-6Al-4V tavlı · titanyum; S = 1,5; diğerleri varsayılan. | R_p0,2 = 828 MPa; R_m = 895 MPa; σ_em = 552 MPa (± %1e-07). Kaynak: ASTM B348 Grade 5: R_p0,2 ≥ 828 MPa (120 ksi), R_m ≥ 895 MPa (130 ksi) | | |
| 7 | “Alüminyum, bakır, titanyum ve plastik” hesabını aç (Malzemeler). Örnek: CuAl10Fe5Ni5-C kum döküm. Şu girdileri gir: Malzeme = CuAl10Fe5Ni5-C GS (kum döküm) · bakır; S = 2; diğerleri varsayılan. | R_p0,2 = 250 MPa; R_m = 600 MPa; A = 13 % (± %1e-07). Kaynak: EN 1982:2017, CC333G GS: R_p0,2 ≥ 250, R_m ≥ 600 MPa, A ≥ %13 | | |
| 8 | “Alüminyum, bakır, titanyum ve plastik” hesabını aç (Malzemeler). Örnek: Alüminyum kayma modülü. Şu girdileri gir: Malzeme = EN AW-6082 T6 · alüminyum; S = 1; diğerleri varsayılan. | G = 26,316 GPa (± %0,01). Kaynak: Elle: G = E / 2(1 + ν) = 70 / (2 · 1,33) = 26,316 GPa | | |

## HD-POWER · Hesap doğrulama: Elektrik tesisatı ve güç

**Amaç:** Elektrik tesisatı ve güç hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Elektrik Elektronik bölümü (Ctrl+2). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Kablo kesiti ve gerilim düşümü” hesabını aç (Elektrik tesisatı ve güç). Örnek: Varsayılan: 30 kW, 400 V, 50 m, C yöntemi, PVC. Şu girdileri gir: ; diğerleri varsayılan. | I_b = 50,94 A; I_n = 63 A; S = 16 mm²; I_z = 76 A; ΔU = 1,365 %; ΔU = 5,46 V (± %1). Kaynak: Elle hesap: I_b = 30000/(√3·400·0,85); IEC 60364-5-52 B.52.4 C sütunu 16 mm² → 76 A; ΔU = 50,94·(0,0225·50/16·0,85 + 0,08e-3·50·0,527) / 230,9 | | |
| 2 | “Kablo kesiti ve gerilim düşümü” hesabını aç (Elektrik tesisatı ve güç). Örnek: Schneider örneği: 35 mm² Cu, 50 m, 100 A, cos φ 0,8. Şu girdileri gir: Yük verisi = akım ve cos φ; I_b = 100 A; cos φ = 0,8; S (Kesit) = 35 mm²; diğerleri varsayılan. | ΔU = 5 V; ΔU = 1,25 % (± %3). Kaynak: Schneider Electric Installation Guide, bölüm G §5.2 örnek: tablo 1 V/A/km → 5 V (%1,25); tablo değeri yuvarlatılmış olduğundan %3 tolerans | | |
| 3 | “Kablo kesiti ve gerilim düşümü” hesabını aç (Elektrik tesisatı ve güç). Örnek: Tablo değerleri: B1, 25 mm², 40 °C, 3 devre. Şu girdileri gir: S (Kesit) = 25 mm²; Döşeme yöntemi = B1 · tek damarlı iletken, duvar üstünde boruda / kanalda; T_a = 40 °C; n_g = 3; diğerleri varsayılan. | k_T = 0,87; k_G = 0,7; I_z = 54,201 A (± %0,6). Kaynak: IEC 60364-5-52 Tablo B.52.4 (B1, 25 mm²: 89 A), B.52.14 (PVC 40 °C: 0,87), B.52.17 (3 devre: 0,70) | | |
| 4 | “Reaktif güç kompanzasyonu” hesabını aç (Elektrik tesisatı ve güç). Örnek: kW başına kVAr tablosu: 0,75 → 0,98. Şu girdileri gir: cos φ₂ = 0,98; diğerleri varsayılan. | Q_c = 67,9 kVAr (± %0,2). Kaynak: Schneider Electric Installation Guide, bölüm L, Şekil L15: 0,75 → 0,98 için 0,679 kVAr/kW | | |
| 5 | “Reaktif güç kompanzasyonu” hesabını aç (Elektrik tesisatı ve güç). Örnek: kW başına kVAr tablosu: 200 kW, 0,80 → 0,95. Şu girdileri gir: P = 200 kW; cos φ₁ = 0,8; cos φ₂ = 0,95; diğerleri varsayılan. | Q_c = 84,2 kVAr (± %0,3). Kaynak: Schneider Electric Installation Guide, bölüm L, Şekil L15: 0,80 → 0,95 için 0,421 kVAr/kW | | |
| 6 | “Reaktif güç kompanzasyonu” hesabını aç (Elektrik tesisatı ve güç). Örnek: 50 kVAr üçgen bağlı, 400 V 50 Hz. Şu girdileri gir: P = 100 kW; cos φ₁ = 0,8; cos φ₂ = 0,970143; diğerleri varsayılan. | Q_c = 50 kVAr; C = 331,6 µF; I_c = 72,17 A (± %0,2). Kaynak: Elle hesap: tan φ₂ = 0,25 → Q_c = 100·(0,75 − 0,25) = 50 kVAr; C = 50000 / (3·2π·50·400²) = 331,6 µF; I_c = 50000 / (√3·400) = 72,17 A | | |
| 7 | “AG kısa devre akımı” hesabını aç (Elektrik tesisatı ve güç). Örnek: Varsayılan: 500 MVA, 630 kVA %6, 95 mm² 50 m. Şu girdileri gir: ; diğerleri varsayılan. | I_k3 = 16,15 kA; i_p = 36,6 kA; I_k1min = 5,84 kA; I_2n = 909,3 A (± %1). Kaynak: Elle hesap (IEC 60909-0 adımları): Z_Q = 1,1·400²/500e6, K_T = 0,95·1,1/(1 + 0,6·0,0591) = 1,009, Z_k = 2,679 + j15,50 mΩ → I_k3 = 440/(√3·15,73 mΩ); κ = 1,02 + 0,98·e^(−3·0,173) | | |
| 8 | “AG kısa devre akımı” hesabını aç (Elektrik tesisatı ve güç). Örnek: Sonsuz şebeke, 1000 kVA %6, c = 1,05. Şu girdileri gir: S_k" = 100000 MVA; S_n = 1000 kVA; u_k = 6 %; P_k = 10500 W; c_max (Gerilim toleransı) = +%6 (c_max 1,05 · c_min 0,95); diğerleri varsayılan. | I_k3 = 26,2 kA; K_T = 0,9634 (± %0,5). Kaynak: Elle hesap (IEC 60909-0): Z_T = 0,06·400²/1e6 = 9,6 mΩ, R_T = 1,68 mΩ, x_T = 0,0591, K_T = 0,95·1,05/(1 + 0,6·0,0591) = 0,9634; I_k3 = 1,05·400/(√3·0,9634·9,6 mΩ) = 26,2 kA | | |
| 9 | “Üç fazlı güç ve fazörler” hesabını aç (Elektrik tesisatı ve güç). Örnek: Dengeli yıldız: 3 × 10 kW, cos φ 0,8. Şu girdileri gir: P_1 = 10 kW; cos φ_1 = 0,8; P_2 = 10 kW; cos φ_2 = 0,8; P_3 = 10 kW; cos φ_3 = 0,8; diğerleri varsayılan. | I_L1 = 54,13 A; I_N = 0 A; S = 37,5 kVA; Q = 22,5 kVAr (± %1). Kaynak: Elle hesap: I = 10000 / (230,94·0,8) = 54,13 A; S = 30/0,8 = 37,5 kVA; Q = 30·0,75 = 22,5 kVAr | | |
| 10 | “Üç fazlı güç ve fazörler” hesabını aç (Elektrik tesisatı ve güç). Örnek: Dengesiz omik yıldız: 10 / 5 / 0 kW. Şu girdileri gir: P_1 = 10 kW; cos φ_1 = 1; P_2 = 5 kW; cos φ_2 = 1; P_3 = 0 kW; cos φ_3 = 1; diğerleri varsayılan. | I_L1 = 43,3 A; I_L2 = 21,65 A; I_N = 37,5 A (± %1). Kaynak: Elle hesap: I_N = √(43,30² + 21,65² − 43,30·21,65) = 37,50 A (120° arayla iki fazör) | | |
| 11 | “Üç fazlı güç ve fazörler” hesabını aç (Elektrik tesisatı ve güç). Örnek: Dengeli üçgen: 3 × 10 kW omik, 400 V. Şu girdileri gir: Bağlantı = üçgen (Δ); P_1 = 10 kW; cos φ_1 = 1; P_2 = 10 kW; cos φ_2 = 1; P_3 = 10 kW; cos φ_3 = 1; diğerleri varsayılan. | I_1 = 25 A; I_L1 = 43,3 A (± %1). Kaynak: Elle hesap: I_faz = 10000/400 = 25 A, I_hat = √3·25 = 43,30 A | | |
| 12 | “Topraklama direnci” hesabını aç (Elektrik tesisatı ve güç). Örnek: Çubuk 3 m × 20 mm, ρ = 100 Ω·m. Şu girdileri gir: n = 1; diğerleri varsayılan. | R_1 = 32,31 Ω; R_A = 32,31 Ω (± %1). Kaynak: Elle hesap, Dwight: 100/(2π·3)·(ln(8·3/0,02) − 1) = 5,305·6,090 = 32,31 Ω | | |
| 13 | “Topraklama direnci” hesabını aç (Elektrik tesisatı ve güç). Örnek: IEEE 142: 5/8 in × 10 ft çubuk, 100 Ω·m. Şu girdileri gir: L = 3,048 m; d = 15,875 mm; n = 1; diğerleri varsayılan. | R_1 = 33,1 Ω (± %1). Kaynak: IEEE Std 142 Tablo 4-5 Dwight formülü, elle: 100/(2π·3,048)·(ln(4·3,048/0,0079375) − 1) = 33,1 Ω | | |
| 14 | “Topraklama direnci” hesabını aç (Elektrik tesisatı ve güç). Örnek: 4 çubuk bir sırada, s = 6 m. Şu girdileri gir: ; diğerleri varsayılan. | R_A = 9,503 Ω; R_A,max = 166,7 Ω (± %0,5). Kaynak: BS 7430 Tablo 4 (n = 4: λ = 2,15), elle: α = 100/(2π·32,31·6) = 0,0821; R = 32,31·(1 + 2,15·0,0821)/4 = 9,50 Ω; 50 V / 0,3 A = 166,7 Ω | | |
| 15 | “İç aydınlatma (lümen yöntemi)” hesabını aç (Elektrik tesisatı ve güç). Örnek: Ofis 10 × 8 m, 500 lx, 4000 lm. Şu girdileri gir: ; diğerleri varsayılan. | k = 2,067; N_h = 20,83; N = 24; E_m = 576 lx (± %1). Kaynak: Elle hesap: k = 80/(2,15·18); N = 500·80/(4000·0,6·0,8) = 20,83; 6 × 4 yerleşim; E = 24·1920/80 = 576 lx | | |
| 16 | “UPS ve akü seçimi” hesabını aç (Elektrik tesisatı ve güç). Örnek: 5 kW, 30 dk, 192 V, 45 Ah. Şu girdileri gir: ; diğerleri varsayılan. | I_DC = 28,31 A; n_s = 16; C_gerek = 43 Ah; n_p = 1; S_UPS = 10 kVA (± %1). Kaynak: Elle hesap: I = 5000/0,92/192 = 28,31 A; Peukert 20·28,31·(0,5/20)^(1/1,2) = 26,17 Ah; ÷0,8 × 1/(1 − 0,05) × 1,25 = 43,0 Ah; S = 5,56 kVA / 0,8 = 6,94 → 10 kVA | | |

## HD-EMACH · Hesap doğrulama: Elektrik makineleri

**Amaç:** Elektrik makineleri hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Elektrik Elektronik bölümü (Ctrl+2). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Asenkron motor” hesabını aç (Elektrik makineleri). Örnek: 15 kW, 4 kutup, 1465 d/dk. Şu girdileri gir: ; diğerleri varsayılan. | n_s = 1500 d/dk; s = 2,333 %; M_n = 97,78 N·m; I_n = 27,95 A; I_kY = 68,02 A (± %1). Kaynak: Elle hesap: M = 15000/(2π·1465/60) = 97,78 N·m; I = 15000/(0,922·√3·400·0,84) = 27,95 A; I_kY = 7,3·27,95/3 | | |
| 2 | “Asenkron motor” hesabını aç (Elektrik makineleri). Örnek: Kloss devrilme kayması: s = %3, M_k/M_n = 2,5. Şu girdileri gir: n = 1455 d/dk; M_k/M_n = 2,5; diğerleri varsayılan. | s = 3 %; s_k = 14,37 % (± %0,2). Kaynak: Elle hesap: s_k = 0,03·(2,5 + √(2,5² − 1)) = 0,03·4,7913 = 0,1437 | | |
| 3 | “Asenkron motor” hesabını aç (Elektrik makineleri). Örnek: IE3 sınırı 11 kW 4 kutup. Şu girdileri gir: P_n = 11 kW; η = 91,4 %; diğerleri varsayılan. | η_IE3 = 91,4 % (± %0,05). Kaynak: IEC 60034-30-1:2014 Tablo 2, 11 kW 4 kutup IE3: %91,4 | | |
| 4 | “Dağıtım transformatörü” hesabını aç (Elektrik makineleri). Örnek: 1000 kVA %6, P₀ 750 W, P_k 8200 W, β 0,75, cos φ 0,9. Şu girdileri gir: ; diğerleri varsayılan. | I_2n = 1443,4 A; u_r = 0,82 %; P_v = 5362,5 W; η = 99,212 %; β_opt = 0,3024; I_k2 = 24,06 kA (± %0,2). Kaynak: Elle hesap: I = 1e6/(√3·400); P_v = 750 + 0,5625·8200 = 5362,5 W; η = 675/(675 + 5,3625) kW; β_opt = √(750/8200) | | |
| 5 | “Dağıtım transformatörü” hesabını aç (Elektrik makineleri). Örnek: Regülasyon, β = 1, cos φ = 0,8. Şu girdileri gir: β = 1; cos φ = 0,8; diğerleri varsayılan. | ε = 4,313 % (± %0,2). Kaynak: Elle hesap (IEC 60076-1): u_r = 0,82, u_x = 5,9437; ε = 0,656 + 3,566 + (4,755 − 0,492)²/200 = 4,313 % | | |
| 6 | “Jeneratör gücü seçimi” hesabını aç (Elektrik makineleri). Örnek: 120 kW, 30 kW motor yıldız-üçgen. Şu girdileri gir: ; diğerleri varsayılan. | S_s = 112,94 kVA; S_k = 87,53 kVA; S_ΔU = 59,52 kVA; S_gerek = 141,18 kVA; S_G = 150 kVA (± %0,3). Kaynak: Elle hesap: S_s = 96/0,85 = 112,9 kVA; I_n = 30000/(√3·400·0,93·0,86) = 54,15 A; S_k = √3·400·7·54,15/3 = 87,53 kVA; S_ΔU = 87,53·0,12·0,85/0,15 = 59,5 kVA; 112,9/0,8 = 141,2 → 150 kVA | | |

## HD-ELECTRONICS · Hesap doğrulama: Elektronik devreler

**Amaç:** Elektronik devreler hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Elektrik Elektronik bölümü (Ctrl+2). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “LED ön direnci” hesabını aç (Elektronik devreler). Örnek: Kırmızı LED, 5 V, 20 mA. Şu girdileri gir: V_S = 5 V; V_F = 2 V; I_F = 20 mA; n = 1; Direnç serisi = E24 (%5); diğerleri varsayılan. | R_hes = 150 Ω; R = 150 Ω; I = 20 mA; P_R = 60 mW (± %0,1). Kaynak: Elle hesap: (5 − 2) / 0,02 = 150 Ω (E24'te var), P = 0,02²·150 = 60 mW | | |
| 2 | “LED ön direnci” hesabını aç (Elektronik devreler). Örnek: 3 beyaz LED seri, 12 V. Şu girdileri gir: V_S = 12 V; V_F = 3,1 V; I_F = 20 mA; n = 3; Direnç serisi = E24 (%5); diğerleri varsayılan. | R_hes = 135 Ω; R = 150 Ω; I = 18 mA; P_R = 48,6 mW; η = 77,5 % (± %0,1). Kaynak: Elle hesap: (12 − 9,3) / 0,02 = 135 Ω → E24 üstteki 150 Ω, I = 2,7 / 150 = 18 mA, P = 48,6 mW | | |
| 3 | “LED ön direnci” hesabını aç (Elektronik devreler). Örnek: 3,3 V, 10 mA, E12. Şu girdileri gir: V_S = 3,3 V; V_F = 2 V; I_F = 10 mA; n = 1; Direnç serisi = E12 (%10); diğerleri varsayılan. | R_hes = 130 Ω; R = 150 Ω; I = 8,6667 mA (± %0,1). Kaynak: Elle hesap: 1,3 / 0,01 = 130 Ω (E12'de yok) → 150 Ω, I = 1,3 / 150 = 8,667 mA | | |
| 4 | “Gerilim bölücü” hesabını aç (Elektronik devreler). Örnek: 5 V → 3,3 V, E24, ~10 kΩ. Şu girdileri gir: V_in = 5 V; V_out = 3,3 V; R_1+R_2 = 10 kΩ; R_L = 0 kΩ; Direnç serisi = E24 (%5); t (Direnç toleransı) = %5; diğerleri varsayılan. | R_1 = 4,7 kΩ; R_2 = 9,1 kΩ; V_out = 3,2971 V (± %0,05). Kaynak: Elle arama: E24 oranları R₂/R₁ = 1,9412 hedefine en yakın 9,1/4,7 = 1,9362 → 5·9,1/13,8 = 3,2971 V | | |
| 5 | “Gerilim bölücü” hesabını aç (Elektronik devreler). Örnek: 10 V → 5 V, %1, ~20 kΩ. Şu girdileri gir: V_in = 10 V; V_out = 5 V; R_1+R_2 = 20 kΩ; R_L = 0 kΩ; Direnç serisi = E24 (%5); t (Direnç toleransı) = %1; diğerleri varsayılan. | R_1 = 10 kΩ; R_2 = 10 kΩ; V_out = 5 V; V_min = 4,95 V; V_max = 5,05 V; R_th = 5 kΩ; I = 0,5 mA; P = 5 mW (± %0,1). Kaynak: Elle hesap: 10 k / 10 k, V_maks = 10·10,1/(9,9 + 10,1) = 5,05 V, R_th = 5 kΩ, I = 0,5 mA, P = 5 mW | | |
| 6 | “Pasif filtre (RC, RL, RLC)” hesabını aç (Elektronik devreler). Örnek: RC alçak geçiren 1 kΩ, 100 nF, 1 kHz. Şu girdileri gir: Filtre = RC alçak geçiren; R = 1000 Ω; C = 100 nF; f = 1000 Hz; diğerleri varsayılan. | f_c = 1591,5 Hz; τ = 0,1 ms; G = -1,4446 dB; φ = -32,142 ° (± %0,1). Kaynak: Elle hesap: f_c = 1/(2π·10⁻⁴) = 1591,5 Hz; \|H\| = 1/√(1 + 0,6283²) → −1,445 dB, φ = −atan 0,6283 | | |
| 7 | “Pasif filtre (RC, RL, RLC)” hesabını aç (Elektronik devreler). Örnek: Seri RLC bant geçiren 100 Ω, 10 mH, 100 nF. Şu girdileri gir: Filtre = seri RLC bant geçiren (R üzerinden); R = 100 Ω; L = 10 mH; C = 100 nF; f = 5032,92 Hz; diğerleri varsayılan. | f_c = 5032,9 Hz; Q = 3,1623; B = 1591,5 Hz; G = 0 dB (± %0,1). Kaynak: Nilsson–Riedel 14.4 bağıntıları: ω₀ = 1/√(LC) = 31623 rad/s, Q = √(L/C)/R = 3,162, β = R/L = 10⁴ rad/s | | |
| 8 | “İşlemsel kuvvetlendirici (op-amp)” hesabını aç (Elektronik devreler). Örnek: Eviren ×10, 741 benzeri (1 MHz, 0,5 V/µs). Şu girdileri gir: Devre = eviren; \|G\| = 10 V/V; R_1 = 10 kΩ; GBW = 1 MHz; SR = 0,5 V/µs; v_i = 0,5 V; f = 10 kHz; diğerleri varsayılan. | R_f = 100 kΩ; G = -10 V/V; β⁻¹ = 11 V/V; f_−3dB = 90,909 kHz; f_p = 15,915 kHz; \|G(f)\| = 9,94 V/V; R_3 = 9,1 kΩ (± %0,1). Kaynak: Elle hesap: f_−3dB = 1 MHz / 11 = 90,9 kHz; f_p = 0,5 V/µs / (2π·5 V) = 15,9 kHz; R₁∥R_f = 9,09 k → 9,1 k | | |
| 9 | “İşlemsel kuvvetlendirici (op-amp)” hesabını aç (Elektronik devreler). Örnek: Evirmeyen ×2,5. Şu girdileri gir: Devre = evirmeyen; \|G\| = 2,5 V/V; R_1 = 10 kΩ; GBW = 10 MHz; diğerleri varsayılan. | R_f = 15 kΩ; G = 2,5 V/V; f_−3dB = 4000 kHz (± %0,1). Kaynak: Elle hesap: R_f = 1,5·10 k = 15 k (E24), f_−3dB = 10 MHz / 2,5 = 4 MHz | | |
| 10 | “İşlemsel kuvvetlendirici (op-amp)” hesabını aç (Elektronik devreler). Örnek: Fark kuvvetlendirici ×10, %1 dirençler. Şu girdileri gir: Devre = fark kuvvetlendirici; \|G\| = 10 V/V; R_1 = 10 kΩ; t (Direnç toleransı) = %1; diğerleri varsayılan. | R_f = 100 kΩ; R_g = 20 kΩ; CMRR = 48,786 dB (± %0,1). Kaynak: Analog Devices MT-068 / Franco 2.3: CMRR_min = (1 + G)/(4t) = 11/0,04 = 275 → 48,8 dB | | |
| 11 | “555 zamanlayıcı” hesabını aç (Elektronik devreler). Örnek: Kararsız 10 k / 47 k / 100 nF. Şu girdileri gir: Çalışma = kararsız: R₁, R₂, C'den; R_1 = 10 kΩ; R_2 = 47 kΩ; R₂'ye paralel diyot = yok; C = 100 nF; diğerleri varsayılan. | t_H = 3,9509 ms; t_L = 3,2578 ms; f = 138,72 Hz; D = 54,808 % (± %0,1). Kaynak: NE555 veri sayfası bağıntıları: t_H = 0,693·57 k·100 n, t_L = 0,693·47 k·100 n, f = 1,44/((R₁ + 2R₂)C) | | |
| 12 | “555 zamanlayıcı” hesabını aç (Elektronik devreler). Örnek: Tek kararlı 100 k, 10 µF. Şu girdileri gir: Çalışma = tek kararlı (monostable); R_1 = 100 kΩ; C = 10000 nF; diğerleri varsayılan. | T = 1098,6 ms (± %0,2). Kaynak: NE555 veri sayfası: t_w = 1,1·R·C = 1,1 s (ln 3 = 1,0986) | | |
| 13 | “555 zamanlayıcı” hesabını aç (Elektronik devreler). Örnek: Hedef 1 kHz, %60, 10 nF, E24. Şu girdileri gir: Çalışma = kararsız: hedef f ve görev oranından; f = 1000 Hz; D = 60 %; Direnç serisi = E24 (%5); R₂'ye paralel diyot = yok; C = 10 nF; diğerleri varsayılan. | R_1 = 30 kΩ; R_2 = 56 kΩ; f = 1016 Hz; D = 60,56 % (± %0,1). Kaynak: Elle hesap: R₂ = 0,4 ms/(0,693·10 nF) = 57,7 k → 56 k; R₁ = 86,6 k − 56 k = 30,6 k → 30 k; f = 1/(0,693·142 k·10 n) | | |
| 14 | “Doğrusal regülatör ve soğutucu” hesabını aç (Elektronik devreler). Örnek: 7805, 12 V → 5 V, 0,5 A. Şu girdileri gir: V_in = 12 V; V_out = 5 V; I_L = 500 mA; I_q = 5 mA; T_a = 40 °C; T_j,maks = 125 °C; R_θjc = 5 K/W; R_θcs = 0,5 K/W; R_θsa = 10 K/W; R_θja = 65 K/W; diğerleri varsayılan. | P_D = 3,56 W; η = 41,254 %; T_j0 = 271,4 °C; R_θsa,ger = 18,376 K/W; T_j = 95,18 °C (± %0,1). Kaynak: Elle hesap: P = 7·0,5 + 12·0,005 = 3,56 W; R_θsa = 85/3,56 − 5,5 = 18,38 K/W | | |
| 15 | “DC-DC dönüştürücü (buck, boost)” hesabını aç (Elektronik devreler). Örnek: Buck 12 V → 5 V, 2 A, 500 kHz. Şu girdileri gir: Topoloji = buck (düşürücü); V_in,min = 12 V; V_in,maks = 12 V; V_out = 5 V; I_out = 2 A; f_sw = 500 kHz; r = 30 %; ΔV_out = 20 mV; ESR = 10 mΩ; η = 90 %; diğerleri varsayılan. | D_maks = 46,296 %; L_ger = 10,803 µH; L = 12 µH; ΔI_L = 0,54012 A; I_L,tepe = 2,2701 A; C_out = 9,2494 µF (± %0,1). Kaynak: TI SLVA477B bağıntıları elle: D = 5/(12·0,9), L = 7·D/(500 k·0,6), ΔI = 7·D/(12 µ·500 k), C = ΔI/(8f·(20 − 5,4) mV) | | |
| 16 | “DC-DC dönüştürücü (buck, boost)” hesabını aç (Elektronik devreler). Örnek: Boost 5 V → 12 V, 0,5 A. Şu girdileri gir: Topoloji = boost (yükseltici); V_in,min = 5 V; V_in,maks = 5 V; V_out = 12 V; I_out = 0,5 A; f_sw = 500 kHz; r = 30 %; ΔV_out = 50 mV; ESR = 10 mΩ; η = 90 %; diğerleri varsayılan. | D_maks = 62,5 %; L_ger = 15,625 µH; L = 18 µH; ΔI_L = 0,34722 A; I_L,tepe = 1,5069 A; C_out = 17,893 µF (± %0,1). Kaynak: TI SLVA372C bağıntıları elle: D = 1 − 5·0,9/12, I_L = 0,5/0,375, L = 5·D/(500 k·0,4), C = I_o·D/(f·(50 − 15,07) mV) | | |
| 17 | “PCB iz genişliği (IPC-2221)” hesabını aç (Elektronik devreler). Örnek: 1 A, ΔT 10 °C, 1 oz dış. Şu girdileri gir: I = 1 A; ΔT = 10 °C; t (Bakır kalınlığı) = 1 oz (35 µm); Katman = dış katman; diğerleri varsayılan. | A = 16,294 mil²; w = 11,824 mil; w = 0,30034 mm (± %0,2). Kaynak: IPC-2221B 6.2 bağıntısı elle: A = (1/(0,048·10^0,44))^(1/0,725) = 16,29 mil², w = A/1,378 = 11,8 mil | | |
| 18 | “PCB iz genişliği (IPC-2221)” hesabını aç (Elektronik devreler). Örnek: 1 A, ΔT 10 °C, 1 oz iç. Şu girdileri gir: I = 1 A; ΔT = 10 °C; t (Bakır kalınlığı) = 1 oz (35 µm); Katman = iç katman; d_via = 0,3 mm; t_kap = 25 µm; diğerleri varsayılan. | A = 42,38 mil²; w = 30,755 mil; I_via = 1,6854 A (± %0,2). Kaynak: IPC-2221B elle: k = 0,024 → 42,38 mil²; via 0,3 mm / 25 µm kesiti 33,48 mil² (dış k) → 1,685 A | | |
| 19 | “Pil ömrü (gömülü sistem)” hesabını aç (Elektronik devreler). Örnek: Sensör düğümü, kayıpsız pil. Şu girdileri gir: C = 2000 mAh; k_kul = 100 %; s_d = 0 %/ay; k_P = 1; T = 60 s; I_a = 20 mA; t_a = 0,5 s; I_tx = 120 mA; t_tx = 0,1 s; I_s = 10 µA; diğerleri varsayılan. | I_ort = 0,37657 mA; t = 5311,1 h; t = 221,3 gün (± %0,1). Kaynak: Elle hesap: (20·0,5 + 120·0,1 + 0,01·59,4) / 60 = 0,37657 mA; 2000 / 0,37657 = 5311 h | | |
| 20 | “Pil ömrü (gömülü sistem)” hesabını aç (Elektronik devreler). Örnek: Sensör düğümü, %80 kullanılabilir, %2/ay. Şu girdileri gir: C = 2000 mAh; k_kul = 80 %; s_d = 2 %/ay; k_P = 1; T = 60 s; I_a = 20 mA; t_a = 0,5 s; I_tx = 120 mA; t_tx = 0,1 s; I_s = 10 µA; diğerleri varsayılan. | I_sd = 55,556 µA; t = 3702,7 h (± %0,1). Kaynak: Elle hesap: I_sd = 2000·0,02/720 = 0,05556 mA; 1600 / (0,37657 + 0,05556) = 3702,7 h | | |
| 21 | “MOSFET kayıpları ve ısınma” hesabını aç (Elektronik devreler). Örnek: 24 V, 5 A, 100 kHz. Şu girdileri gir: V_DS = 24 V; I_D = 5 A; D = 50 %; R_DS(on) = 10 mΩ; k_T = 1,5; f_sw = 100 kHz; t_r = 20 ns; t_f = 20 ns; C_oss = 500 pF; Q_g = 30 nC; V_GS = 10 V; R_θja = 40 K/W; T_a = 40 °C; diğerleri varsayılan. | P_ilt = 0,1875 W; P_sw = 0,24 W; P_oss = 0,0144 W; P_top = 0,4419 W; T_j = 57,676 °C; P_g = 0,03 W; I_g = 3 mA (± %0,1). Kaynak: Elle hesap (Vishay AN608A bağıntıları): 25·0,015·0,5; ½·24·5·40 ns·100 kHz; ½·500 pF·24²·100 kHz | | |

## HD-STATS · Hesap doğrulama: Ölçme ve veri değerlendirme

**Amaç:** Ölçme ve veri değerlendirme hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Matematik ve Bilgisayar bölümü (Ctrl+3). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Ölçüm serisi ve Chauvenet” hesabını aç (Ölçme ve veri değerlendirme). Örnek: Taylor örneği: 1,8 atılır. Şu girdileri gir: x_i = [3,8; 3,5; 3,9; 3,9; 3,4; 1,8]; Aykırı değer eleme = Chauvenet; Güven düzeyi = %95; a = 0; diğerleri varsayılan. | n' = 5; x̄ = 3,7; s = 0,23452; t = 2,7764; ±Δ = 0,29119 (± %0,2). Kaynak: J. R. Taylor, An Introduction to Error Analysis, 2. bs., örnek 6.2 (x̄ = 3,7, σ ≈ 0,24); t(0,975; 4) = 2,776 Student-t tablosu; s ve Δ elle | | |
| 2 | “Ölçüm serisi ve Chauvenet” hesabını aç (Ölçme ve veri değerlendirme). Örnek: Elemesiz, B türü katkılı. Şu girdileri gir: x_i = [10; 10,2; 9,9; 10,1; 10,3; 9,8; 10; 10,1; 9,9; 10,2]; Aykırı değer eleme = Yok; Güven düzeyi = %95; a = 0,05; k (Kapsam katsayısı) = k = 2  (≈ %95); diğerleri varsayılan. | x̄ = 10,05; s = 0,15811; t = 2,2622; u_B = 0,028868; u_c = 0,057735; U = 0,11547 (± %0,2). Kaynak: Elle hesap: Σ(x−x̄)² = 0,225, s = √(0,225/9); t(0,975; 9) = 2,262 (tablo); u_B = 0,05/√3, u_c = √(0,05² + 0,02887²) | | |
| 3 | “Belirsizlik yayılımı (GUM)” hesabını aç (Ölçme ve veri değerlendirme). Örnek: Güç P = V²/R. Şu girdileri gir: y = f = a^2/b; a = 12; u(a) = 0,05; b = 4,7; u(b) = 0,047; k (Kapsam katsayısı) = k = 2  (≈ %95); diğerleri varsayılan. | y = 30,638; u_c = 0,39882; u_c/y = 1,3017 %; U = 0,79764; p_a = 40,984 %; p_b = 59,016 % (± %0,1). Kaynak: Elle hesap: ∂P/∂V = 2V/R = 5,1064, ∂P/∂R = −V²/R² = −6,5188; u = √(0,25532² + 0,30638²); bağıl = √((2·0,05/12)² + (0,047/4,7)²) | | |
| 4 | “Belirsizlik yayılımı (GUM)” hesabını aç (Ölçme ve veri değerlendirme). Örnek: Silindir yoğunluğu ρ = 4m/(πd²h). Şu girdileri gir: y = f = 4*a/(pi*b^2*c); a = 100; u(a) = 0,1; b = 20; u(b) = 0,02; c = 40; u(c) = 0,05; diğerleri varsayılan. | y = 0,0079577; u_c/y = 0,25617 % (± %0,1). Kaynak: Elle hesap (çarpım kuralı): u/ρ = √((0,1/100)² + (2·0,02/20)² + (0,05/40)²) = 0,25617 % | | |

## HD-NUMERIC · Hesap doğrulama: Sayısal analiz

**Amaç:** Sayısal analiz hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Matematik ve Bilgisayar bölümü (Ctrl+3). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Sayısal integral” hesabını aç (Sayısal analiz). Örnek: Polinom, n = 4. Şu girdileri gir: f(x) = 0.2+25*x-200*x^2+675*x^3-900*x^4+400*x^5; a = 0; b = 0,8; Yöntem = Simpson 1/3 (bileşik); n = 4; diğerleri varsayılan. | I_ref = 1,6405; I_T = 1,4848; I_S = 1,6235 (± %0,1). Kaynak: Chapra & Canale, Numerical Methods for Engineers, örnek 21.2 (yamuk n = 4: 1,4848) ve 21.5 (Simpson n = 4: 1,623467); tam değer 1,640533 | | |
| 2 | “Sayısal integral” hesabını aç (Sayısal analiz). Örnek: ∫ sin x, 0…π. Şu girdileri gir: f(x) = sin(x); a = 0; b = 3,14159; Yöntem = Gauss–Legendre; n = 4; n_G = 3; diğerleri varsayılan. | I_ref = 2; I_T = 1,8961; I_S = 2,0046; I_G = 2,0014 (± %0,05). Kaynak: Elle hesap: yamuk (π/8)·2·(√2/2 + 1 + √2/2); Simpson (π/12)·(4√2 + 2); Gauss 3 nokta (π/2)(8/9 + 10/9·sin(π/2·(1 − √0,6))) | | |
| 3 | “Kök bulma” hesabını aç (Sayısal analiz). Örnek: e⁻ˣ − x = 0, Newton. Şu girdileri gir: f(x) = exp(-x) - x; Yöntem = Newton–Raphson; a = 0; diğerleri varsayılan. | x* = 0,56714 (± %1e-05). Kaynak: Chapra & Canale, örnek 6.3 (kök 0,56714329) | | |
| 4 | “Kök bulma” hesabını aç (Sayısal analiz). Örnek: x³ − x − 2, ikiye bölme. Şu girdileri gir: f(x) = x^3 - x - 2; Yöntem = İkiye bölme; a = 1; b = 2; d = 10; N = 100; diğerleri varsayılan. | x* = 1,5214 (± %1e-06). Kaynak: Burden & Faires, Numerical Analysis, 2.1 alıştırması; Cardano ile elle: x = ∛(1 + √(26/27)) + ∛(1 − √(26/27)) = 1,5213797 | | |
| 5 | “Kök bulma” hesabını aç (Sayısal analiz). Örnek: cos x − x, kiriş. Şu girdileri gir: f(x) = cos(x) - x; Yöntem = Kiriş (sekant); a = 0,5; b = 0,7854; diğerleri varsayılan. | x* = 0,73909 (± %1e-06). Kaynak: Burden & Faires, Numerical Analysis, örnek 2.3.3 (p = 0,7390851332) | | |

## HD-LINALG · Hesap doğrulama: Lineer cebir

**Amaç:** Lineer cebir hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.  
**Ön koşul:** Uygulama açık, Matematik ve Bilgisayar bölümü (Ctrl+3). Girdiler “Hesapta aç” ile (F9 doğrulama penceresi) ya da elle girilir.

| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |
|---|---|---|---|---|
| 1 | “Doğrusal denklem takımı” hesabını aç (Lineer cebir). Örnek: 3×3 Gauss eliminasyonu. Şu girdileri gir: ; diğerleri varsayılan. | x_1 = 3; ‖x‖ = 8,0156; det A = 210,35; r = 3 (± %0,01). Kaynak: Chapra & Canale, Numerical Methods for Engineers, örnek 9.5 (x = 3; −2,5; 7); det ve ‖x‖ elle (kofaktör açılımı: 3·69,94 + 0,1·1,09 − 0,2·(−2,12)) | | |
| 2 | “Doğrusal denklem takımı” hesabını aç (Lineer cebir). Örnek: 2×2. Şu girdileri gir: A = [2 1; 1 3]; b = [3; 5]; diğerleri varsayılan. | x_1 = 0,8; ‖x‖ = 1,6125; det A = 5; κ₂ = 2,618 (± %0,001). Kaynak: Elle hesap: Cramer x = (4/5, 7/5); κ₂ = λ_max/λ_min = (5+√5)/(5−√5) (simetrik) | | |
| 3 | “Özdeğerler” hesabını aç (Lineer cebir). Örnek: Simetrik 3×3. Şu girdileri gir: ; diğerleri varsayılan. | ρ(A) = 11; tr A = 14; det A = 22 (± %0,0001). Kaynak: Elle hesap: blok [2] ve [[3, 4], [4, 9]] → λ = 2; 1; 11 (λ² − 12λ + 11 = 0) | | |
| 4 | “Özdeğerler” hesabını aç (Lineer cebir). Örnek: Simetrik olmayan 2×2. Şu girdileri gir: A = [4 1; 2 3]; diğerleri varsayılan. | ρ(A) = 5; tr A = 7; det A = 10 (± %0,0001). Kaynak: Elle hesap: λ² − 7λ + 10 = 0 → λ = 5; 2 | | |

## Özet ve onay

| Toplam adım | Geçti | Kaldı | Atlandı |
|---|---|---|---|
| 426 | | | |

| | Ad soyad | İmza | Tarih |
|---|---|---|---|
| Test eden | | | |
| Onaylayan | | | |
