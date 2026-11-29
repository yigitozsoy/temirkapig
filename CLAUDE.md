# temir kapıg — Claude için proje notları

**temir kapıg** (`temirkapig`): tamga ailesinin makine mühendisliği hesap alet çantası. PyQt6, yalnızca Windows 10/11 64-bit.
Kullanıcıyla çalışma tarzı (Türkçe, sade varsayılanlar, gri vurgu, mor yok, eski adlar gamma/alpha/beta/delta hiçbir yerde
görünmesin, derleme/commit/push yalnızca istenince) kamug'un CLAUDE.md'siyle aynı: `..\kamug\CLAUDE.md` bölüm 2.

## Ad
- Görünen ad her yerde küçük harfle **temir kapıg** (pencere başlığı, kurulum, README).
- ASCII kimlik **temirkapig**: paket, exe, klasörler (`%LOCALAPPDATA%\temirkapig`), depo, AppUserModelID `tamga.temirkapig`.
- Göktürk yazımı `𐱅𐰢𐰼:𐰴𐰯𐰍` yalnızca süs (README, hakkında).

## Yapı
```
main.py                  kaynaktan başlatıcı
temirkapig/app.py        tek örnek (QLocalServer "temirkapig-<kullanıcı>"), tamga_sync kurulumu
temirkapig/window.py     araç çubuğu, solda ders / hesap / parça ağacı, ortada 3B görünüm ya da 2B çizim, sağda inceleme paneli
                         (girdiler + sonuçlar Calc tanımından kendiliğinden kurulur), altta patlatma / bakış / durum çubuğu
temirkapig/viewer3d.py   3B görünüm (OpenGL 2.1). kamug/model_viewer.py'den uyarlandı: yerel QOpenGLWindow + createWindowContainer
                         (QOpenGLWidget ana pencereyi OpenGL'li yeniden kurar, kullanma). Vurgu, patlatma, renk kimliğiyle seçme,
                         balon / ölçü / etiketler QPainter ile GL'den sonra.
temirkapig/scene3d.py    hesap başına 3B sahne: parçalar (mesh.py), çizgiler, ölçüler, yazılar, balon bağlantı noktaları
temirkapig/mesh.py       numpy katı modeller: kutu, silindir, boru (kesik), koni, ok, prizma, dişli (ring_extrude), yay (sweep)
temirkapig/scene_gears.py dişli sahneleri: düz / helisel / konik çift, planet, diferansiyel, redüktör, şanzıman.
                         Evolvent dişliler (mesh.gear_outline / gear_solid / bevel_solid), birbirine geçecek fazda;
                         parça `motion(faz) -> (R, t)` ile döner (viewer Oynat). Yalnız 3B: 2B çizimi yok, Çizim kapalı.
temirkapig/diagrams.py   aynı hesapların 2B teknik çizimi ("Çizim" kipi)
temirkapig/diagrams_bolts.py, scene3d_bolts.py  cıvata bağlantılarının 2B çizimleri ve 3B sahneleri (DIAGRAMS / SCENES'e eklenir)
temirkapig/diagrams_turbo.py, scene3d_turbo.py  pompa / türbin: hız üçgenleri (triangle), H–Q eğrileri, NPSH, Pelton;
                         scene3d_turbo ortak 3B yardımcıları da tutar (revolve, sphere, strip, spin, board_box)
temirkapig/diagrams_shafts.py, scene3d_shafts.py  mil (yük + moment diyagramı), kritik devir, rulman (ball_bearing)
temirkapig/overlay.py    2B ve 3B ortak işaretler: numaralı balon, seçili parçanın büyük etiketi, ölçü çizgisi, alt simgeli yazı
temirkapig/calc/base.py  In / Out / Calc / CalcError, fmt (TR'de ondalık virgül, 4 anlamlı basamak, aşırı değerde m·10ⁿ)
temirkapig/calc/bolts.py cıvata modülü (Akkurt ekolü: F_ön, F_i, F_k, c_c / c_p, Φ, kuvvet-uzama diyagramı); ISO 261 diş
                         tablosu THREADS, kalite sınıfı → R_m / R_e, Thread / tightening / stiffness yardımcıları
temirkapig/calc/turbo.py pompa çarkı (Euler, Wiesner kayması), çalışma noktası (tek / paralel / seri), n_q ve NPSH, Pelton
temirkapig/calc/shafts.py mil yorulması (Goodman, d_min), kritik devir (Rayleigh + Dunkerley), rulman ömrü (ISO 281, a₁)
temirkapig/calc/*.py     her ders bir modül, CALCS listesi; calc/__init__.py MODULES sırası ve BY_ID
temirkapig/theme.py      stil sayfası, ThemeManager.apply() (tamga_sync çağırır) → window.restyle()
temirkapig/palette.py    tamga/palette.py'nin birebir kopyası
temirkapig/tamga_sync.py tamga/sync/tamga_sync.py'nin birebir kopyası (değiştirme; ana kopya tamga'da)
packaging/               build.ps1, temirkapig.spec, installer.iss (AppId {EA819D24-4297-4D6D-989A-E1E762DD083A} DEĞİŞTİRME),
                         make_meta.py, make_logo.py
```

## Yeni hesap eklemek (hesap kısmı)
1. İlgili `calc/<ders>.py` içinde bir fonksiyon (`v` sözlüğü → sonuç sözlüğü) ve `Calc(...)` tanımı; `CALCS`'a ekle.
2. Girdiler arayüz birimiyle gelir (mm, kPa, GPa…): fonksiyon içinde SI'ya çevir, sonucu `Out.unit` biriminde döndür.
3. Seçmeli girdi (M16, 8.8): `In(..., choices=((değer, etiket), ...))` → açılır liste (window.ChoiceBox); değer yine sayı.
   Ekranda / kopyada etiket için `calc.show(key, x, tr)` kullan, `fmt` değil.
4. Geçersiz girdide `CalcError(tr, en)` at; arayüz mesajı gösterir. Metin içeren sonuç `(TR, EN)` demeti olabilir.
5. Yeni ders modülü ise `calc/__init__.py` içinde MODULES'a ve içe aktarmaya ekle (spec calc/ altını kendisi toplar).
6. `tests/smoke_test.py`'ye elle doğrulanmış bir örnek ekle.

## Parça numaraları
- `diagrams.DIAGRAMS[id][1]` anahtar sırası numaradır; ağaç, 2B çizim ve 3B sahne aynı listeyi kullanır.
- 2B çizimi olmayan hesapta (dişliler) numaralar `Calc.parts` [(anahtar, (TR, EN))]: ağaçta parça adı, seçilince
  büyük etikette `S.info[anahtar]` (yoksa S.lab). Dişli mukavemeti calc/gears.py başındaki Akkurt formülleri;
  yigitozsoy.net Tip 3 konik–helisel redüktör sayıları smoke testte doğrulanır.
- Dişli fazı: dış çiftte pinyon dişi çarka bakar, çarkta boşluk (`local_angle + π/z`); konik çiftte `bevel_pair`,
  planette güneş dişinin sapması planete z_s/z_p ile taşınır. Dönüş hızları `roll_rate` ile temas noktasından.
- Yeni hesap: 2B çizim (diagrams.py) ve 3B sahne (scene3d.py) ekle; her anahtar için `ctx.part` / `S.anchor` olmalı
  (smoke test denetler). 3B parçada `keys` = seçilince vurgu rengi, `rel` = hafif boya, `explode` = patlatma yolu (mm).
- Vurgu: gri vurguda (varsayılan) metin rengi, tamga'da renkli vurgu seçilince o renk (kırmızıda ekran görüntüsündeki görünüm).
- Ekran görüntüsü: 3B görünüm yerel pencere, `window.grab()` onu yakalamaz; `viewer.gl.image()` ile ayrıca alınır.

## Logo
- İşaret: Göktürk 𐰴 (q) + 𐱅 (t), Segoe UI Historic'ten (`seguihis.ttf`), sırt sırta bitişik, üstte iki yana %7 taşan lento.
  İki harf neredeyse birbirinin aynası; işaret ayna simetrik kalmalı (döndürmeli / çarklı biçimler svastikaya benzer).
- `logo.png` beyaz-saydam, arayüzde `theme.tinted` ile boyanır. `logo.ico` açık gri karo üstünde koyu işaret.
  `seal.png` mühür (halka + kiriş lento). Hepsi `python packaging/make_logo.py` ile.

## Test
`python tests/smoke_test.py` (TEMIRKAPIG_DATA_DIR geçici klasöre, QT_QPA_PLATFORM=offscreen).
