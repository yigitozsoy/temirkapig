<p align="center"><img src="temirkapig/assets/logo-256.png" width="96" alt=""></p>

<h1 align="center">temir kapıg</h1>
<p align="center"><code>𐱅𐰢𐰼:𐰴𐰯𐰍</code> · Demir Kapı</p>

Makine mühendisliği ders hesapları için bir alet çantası: termodinamik, akışkanlar mekaniği, makine elemanları,
makine dinamiği, mukavemet, ısı transferi. Her hesap numaralı parçalarıyla 3B olarak (döndür, patlat, kesit al) ya da
2B teknik çizim olarak görünür; girdiyi değiştirdikçe model ve sonuçlar anında yenilenir. Bir parçayı çizimde, ağaçta
ya da sonuç tablosunda seçince üçünde birden vurgulanır. Dişliler gerçek evolvent profilli; "Oynat" ile çevrim
oranlarına göre birbirine geçerek döner, malzeme ve kalite (DIN 3961) seçilerek mukavemet denetlenir. "Sonuçları kopyala" girdi ve sonuçları metin olarak panoya alır.

tamga uygulama ailesinin bir üyesi: tema, vurgu rengi ve dil tamga'dan ortak ayarlanır.

## Hesaplar (0.2)

| Ders | Hesap |
|---|---|
| Termodinamik | Carnot çevrimi (verim, soğutma / ısı pompası etkinliği) |
| Akışkanlar mekaniği | Boruda basınç kaybı (Reynolds, Darcy–Weisbach, Swamee–Jain) |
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
| Makine dinamiği | Tek serbestlik dereceli titreşim (doğal frekans, sönüm oranı) |
| Mukavemet | Basit mesnetli kiriş, ortada tekil yük |
| Isı transferi | Düzlem duvarda iletim |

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
