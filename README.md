<p align="center"><img src="temirkapig/assets/logo-256.png" width="96" alt=""></p>

<h1 align="center">temir kapıg</h1>
<p align="center"><code>𐱅𐰢𐰼:𐰴𐰯𐰍</code> · Demir Kapı</p>

Makine mühendisliği ders hesapları için bir alet çantası: termodinamik, akışkanlar mekaniği, makine elemanları,
makine dinamiği, mukavemet, ısı transferi. Her hesap numaralı parçalarıyla 3B olarak (döndür, patlat, kesit al) ya da
2B teknik çizim olarak görünür; girdiyi değiştirdikçe model ve sonuçlar anında yenilenir. Bir parçayı çizimde, ağaçta
ya da sonuç tablosunda seçince üçünde birden vurgulanır. Dişliler gerçek evolvent profilli; "Oynat" ile çevrim
oranlarına göre birbirine geçerek döner, malzeme ve kalite (DIN 3961) seçilerek mukavemet denetlenir. "Sonuçları kopyala" girdi ve sonuçları metin olarak panoya alır.

Her sonucun üstünde uygunluk özeti (güvenlik katsayıları, sınır değerler, uyarılar) durur. Çalışma `.tmrkpg` proje
dosyasına kaydedilip yeniden açılır (Ctrl+S / Ctrl+O, geri al Ctrl+Z); bir sonucu "sabitleyip" girdileri değiştirerek iki
durumu yan yana karşılaştırabilir, hesabı çizimi ve formülleriyle PDF rapor olarak alabilirsiniz (Ctrl+P).

tamga uygulama ailesinin bir üyesi: tema, vurgu rengi ve dil tamga'dan ortak ayarlanır.

## Hesaplar (0.2)

| Ders | Hesap |
|---|---|
| Termodinamik | Carnot çevrimi (verim, soğutma / ısı pompası etkinliği) |
| | Rankine çevrimi (buharlı güç santrali, IAPWS-IF97 su özellikleri, T–s diyagramı) |
| | Otto ve Diesel çevrimi (p–v diyagramı, ortalama efektif basınç) |
| | Brayton çevrimi (gaz türbini, kayıplar, rejeneratör) |
| Akışkanlar mekaniği | Boruda basınç kaybı (Reynolds, Darcy–Weisbach, Swamee–Jain) |
| | Boru hattı ve pompa gücü (dirsek / vana / çekvalf kayıpları, yükseklik ve basınç farkı, mil gücü) |
| | Debi ölçümü: orifis, lüle, venturi (ISO 5167 boşalma katsayısı, kalıcı basınç kaybı) |
| Pompa ve türbinler | Santrifüj pompa çarkı (giriş / çıkış hız üçgenleri, Euler denklemi, Wiesner kayması, güç) |
| | Pompa çalışma noktası (pompa ve tesisat eğrileri, tek / paralel / seri bağlama) |
| | Özgül hız ve kavitasyon (n_q, çark tipi, NPSH_mevcut / NPSH_gerekli) |
| | Pelton türbini (jet ve kepçe hız üçgenleri, çark çapı, kepçe sayısı, güç) |
| Dişliler | Düz dişli çifti (ölçüler, kavrama oranı, kuvvetler, Akkurt yöntemiyle diş dibi ve Hertz yüzey mukavemeti) |
| | Helisel dişli çifti (sağ / sol helis, ok dişli, eksenel kuvvet, eşdeğer diş sayısı) |
| | Düz konik dişli çifti (bölüm konileri, koni mesafesi, kuvvetler) |
| | Planet dişli takımı (Willis, üç çalışma biçimi, montaj ve komşuluk şartı) |
| | Diferansiyel (son çevrim oranı, virajda tekerlek devirleri, satelitler) |
| | Konik–helisel redüktör (iki kademe: devirler, momentler, dişli kuvvetleri) |
| | Beş vitesli şanzıman (ara milli, senkromeçli; vites oranları, araç hızı) |
| Cıvata bağlantıları | Öngerilmeli flanş cıvataları (kuvvet-uzama diyagramı, rijitlikler, eşdeğer gerilme, yorulma, sıkma momenti) |
| | Gerekli cıvata sayısı (mukavemet, sızdırmazlık t ≤ 6d, anahtar boşluğu t ≥ 3d) |
| | Enine yüklü sürtünmeli bağlantı (gerekli öngerilme) |
| | Vida mekaniği ve sıkma momenti (kendiliğinden çözülmezlik, verim, yüzey basınçları) |
| Mil ve rulmanlar | Mil yorulması (yatak tepkileri, eğilme + burulma, Goodman, en küçük çap) |
| | Kritik devir (Rayleigh, Dunkerley; rijit / esnek mil) |
| | Rulman ömrü (eşdeğer yük X / Y, L₁₀h, güvenilirlik a₁, statik güvenlik s₀) |
| Kayış ve zincir | Kayış kasnak mekanizması (düz / V kayış, Euler–Eytelwein, mil yükü, kayış sayısı) |
| | Makaralı zincir mekanizması (ISO 606 B, bakla sayısı, eksen aralığı, poligon etkisi, güvenlik) |
| Makine elemanları | Silindirik basma yayı (yay sabiti, gerilme, blok boyu, burkulma, doğal frekans, yorulma) |
| | Kama ve kamalı mil (DIN 6885 uygu kaması, ISO 14 kamalı mil; yüzey basıncı, gereken boy) |
| | Sıkı geçme (DIN 7190: birleşme basıncı, iletilebilir moment, Lamé gerilmeleri, montaj sıcaklığı) |
| | Radyal kaymalı yatak (Sommerfeld, eksantriklik, en küçük film, sürtünme, ısıl denge, geçiş devri) |
| | Volan (gaz momenti eğrisi, enerji dalgalanması, atalet momenti, jant ölçüleri) |
| | ISO 286 tolerans ve geçme (sapmalar, sınır ölçüler, boşluk / sıkılık, sıcaklık etkisi) |
| Mekanizmalar | Dört çubuk mekanizması (Grashof, konum / hız / ivme, iletim açısı, bağlama eğrisi, hızlı dönüş oranı) |
| | Krank-biyel mekanizması (piston yolu / hızı / ivmesi, gaz ve atalet kuvvetleri, krank momenti) |
| Makine dinamiği | Tek serbestlik dereceli titreşim (doğal frekans, sönüm oranı) |
| Mukavemet | Kiriş (basit mesnetli / konsol / iki ucu ankastre; tekil + yayılı yük; dikdörtgen, dolu / boru, IPE kesit; V, M, sehim diyagramları) |
| | Burkulma (Euler ve Johnson, uç bağlantısına göre burkulma boyu, narinlik, güvenlik) |
| | Burulma (dolu ve içi boş mil, kayma gerilmesi, burulma açısı, gereken çap) |
| | Düzlem gerilme ve Mohr dairesi (asal gerilmeler, von Mises, Tresca) |
| | Basınçlı kap (ince cidar ve Lamé, kaynak verimi, gereken et kalınlığı) |
| Isı transferi | Düzlem duvarda iletim |
| Diyagramlar | Moody diyagramı (Colebrook, Swamee–Jain, Haaland, tam pürüzlü sınır) |
| | Demir–karbon faz diyagramı (bölge, kaldıraç kuralı, oda sıcaklığı mikroyapısı) |
| | TTT ve CCT diyagramı (su / yağ / hava / fırın, izotermal; mikroyapı, sertlik, kritik soğuma hızı) |
| | Psikrometrik diyagram (özgül nem, entalpi, çiğ noktası, yaş termometre) |
| Malzemeler | Çelik kütüphanesi (85 çelik ve dökme demir: dayanım, uzama, sertlik, fiziksel özellikler, kaynak / korozyon) |

## Elektrik Elektronik

Üstteki **Elektrik Elektronik** sekmesi [yigitozsoy.net](https://yigitozsoy.net)'teki devre tasarım ve simülasyon aracını
uygulamanın içinde açar: Arduino, ESP32/ESP8266, STM32 ve Pico kartları, 200'ü aşkın parça, canlı DC/geçici rejim
simülasyonu, 3B masa görünümü ve kod editörü.

- **Gerçek kart** (kod editörünün altında): skeçi PlatformIO ile derleyip USB'deki karta yükler, seri monitörü açar, kodu
  VS Code'da açar. Kısayollar: Ctrl+U yükle, Ctrl+B derle, Ctrl+M seri monitör.
- **Kart sekmesi** (sağ panel):
  - PlatformIO durumu; kurulu değilse tek düğmeyle kurulur (VS Code'daki PlatformIO eklentisi kuruluysa gerekmez).
  - Kütüphaneler: en çok kullanılan 50 kütüphane tek tıkla (≈190 MB), PlatformIO kayıtlarında arama, ad ya da GitHub
    adresiyle ekleme. Kurulanlar bütün kartlarda kullanılır.
  - VS Code: kod PlatformIO projesi olarak açılır; VS Code'da kaydedilen değişiklik editöre, editördeki VS Code'a gelir.
  - Claude (MCP sunucusu): açılınca Claude devreyi okuyup kurabilir, kod yazıp derleyebilir, karta yükleyebilir ve seri
    porttan okuyabilir. Yalnızca bu bilgisayardan, anahtarla bağlanılır; "Claude Code'a ekle" düğmesi kaydı yapar.

## Çalıştırma

Windows 10/11 64-bit, Python 3.11+.

```powershell
pip install -r requirements.txt
python main.py
```

Test: `python tests/smoke_test.py` · Logo: `python packaging/make_logo.py` · Kurulum dosyası: `packaging\build.ps1`

## Ad ve işaret

Temir Kapıg, Orhun yazıtlarında geçen Demir Kapı geçidi. İşaret, adın baş harfleri olan Göktürk 𐰴 (k) ve 𐱅 (t)
harflerinin sırtlarını birleştirip üstüne bir lento koymasıyla oluşur: tek direkli bir kapı.

## Lisans

GPL-3.0
