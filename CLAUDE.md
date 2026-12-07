> **Ortak hafıza:** Çalışma tarzı, tasarım zevki ve iş akışı kuralları `C:\Users\yigit\Documents\bilig\AGENTS.md` dosyasında (tek kaynak, tüm hesaplar ve Gemini için).
> İşe başlarken onu ve `C:\Users\yigit\Documents\bilig\20 Projeler\Uygulamalar\temir kapıg\DEVIR.md` dosyasını oku; kullanıcı "devret" deyince DEVIR.md'nin en üstüne kayıt ekle.
> Uygulamalar `C:\Users\yigit\OneDrive\Desktop\apps\<ad>` altında.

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
temirkapig/config.py     tercihler (prefs): set / update diske 400 ms gecikmeyle toplu yazar (ortak tamga anahtarları ve olay
                         döngüsü yokken hemen); çıkışta flush. Diskten hemen okuyan kod önce prefs.flush() çağırmalı
temirkapig/window.py     araç çubuğu, solda ders / hesap / parça ağacı, ortada 3B görünüm ya da 2B çizim, sağda inceleme paneli
                         (girdiler + sonuçlar Calc tanımından kendiliğinden kurulur), altta patlatma / bakış / durum çubuğu.
                         Üç bölüm: Makine / Elektrik Elektronik / Devre (calc.SECTION, calc.modules_in); ağaç yalnız geçerli
                         bölümün modüllerini gösterir, show_calc(cid) gerekirse bölümü değiştirir, bölüm başına son hesap
                         prefs "sec_last". 3B sahnesi olmayan hesapta (scene3d.has) 2B'ye düşer. Parçaları:
temirkapig/inspector.py  sağ panel: Inspector (girdi formu, mark_links; Formüller sekmesi ilk açılınca kurulur), Row (sonuç satırı: gösterim birimi, aktar / bağla
                         menüsü), Verdict (uygunluk özeti), GroupHead (katlanır bölüm başlığı)
temirkapig/canvas.py     2B çizim tuvali (Canvas: balonlar, seçme, yakınlaştırma / kaydırma)
temirkapig/ui_common.py  ortak küçük parçalar: PREFIX, code(c), _label, _icon_btn, _tip, ElideLabel, _defn, _clear
temirkapig/links_ui.py   LinksMixin (MainWindow karışımı): aktarım / canlı bağ eylemleri, seçme listesi (palette_cmd.PickList)
temirkapig/units.py      birim tablosu (UNITS: boyut, katsayı, kayma; CHOICES menüleri), convert, split_unit ("5 kN" yazımı,
                         NumBox._parse), sonuç gösterim birimi tercihi prefs "units" {hesap birimi: gösterim}; install()
                         calc.base.DISPLAY'i kurar, Calc.show sonuçları gösterim biriminde yazar. Sonuçta sıcaklık çevrilmez
                         (K çıktısı çoğu kez sıcaklık farkı), girdide çevrilir
temirkapig/links.py      hesaplar arası canlı bağlar {hedef: {girdi: [kaynak, çıktı]}} (prefs "links", .tmrkpg "links"):
                         solve() kaynağı kaydedilmiş girdileriyle özyinelemeli çözer, birim çevirir, aralığa çeker; döngü /
                         derinlik (MAX_DEPTH) denetimi; targets / sources aday listeleri (aynı sembol önce)
temirkapig/inputs.py     NumBox (ifade yazılır: parse_expr güvenli ayrıştırıcı; tekerlek yalnız odakta, Shift ince / Ctrl kaba),
                         ChoiceBox, etiketi sürükleyerek değer kaydırma; sayı dışı girdiler: TextBox (In.kind "text"),
                         GridBox ("table" / "matrix": Excel'den Ctrl+V, ondalık virgül olur). Hepsi value / setValue /
                         valueChanged; setValue değer değişince sinyal verir (geri al buna dayanır)
temirkapig/solver_page.py Denklem çözücü bölümü ("solver", Ctrl+4): düzenleyici + Sonuç / Değişkenler (tahmin, sınır, birim) /
                         Parametrik (tarama + grafik) / İşlevler sekmeleri; yazarken çözer; durum prefs "solver" ve
                         .tmrkpg "solver" alanı. Birim: işlevden (eqlib Fn.unit), açıklamadaki [birim]'den, x = a + b aktarımı
temirkapig/shortcuts.py  kısayolların TEK tablosu (SHORTCUTS): QShortcut'lar, F1 listesi, komut paleti ve procedures.KEYS
                         buradan okur; kapsam "app" / "calc" (Devre sayfasında "calc" kısayolları kapalı)
temirkapig/palette_cmd.py komut paleti (Ctrl+K): hesap / parça / eylem, Türkçe harf duyarsız bulanık arama (fold, search saf)
temirkapig/verify.py     doğrulama ve test (F9): calc.CASES motoru (run_case / run_all, Qt'siz), test turu kaydı
                         (%LOCALAPPDATA%\temirkapig\test_runs\*.json), doğrulama raporu ve test kaydı PDF'leri, pencere
temirkapig/procedures.py elle izlenen test prosedürleri (TP-01…) + her ders için CASES'ten üretilen HD-<DERS>;
                         docs/TEST_PROSEDURU.md bundan üretilir: python -m temirkapig.procedures --md docs/TEST_PROSEDURU.md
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
temirkapig/diagrams_cycles.py, scene3d_cycles.py  Rankine (şema + T–s, doyma eğrisi dome()), Otto / Diesel (p–v), Brayton
temirkapig/diagrams_drives.py, scene3d_drives.py  kayış, zincir, krank-biyel; scene3d_drives.engine(): krank / biyel /
                         piston Oynat'ta gerçek kinematikle (biyel motion = pim çevresinde dönme + öteleme), Otto da kullanır
temirkapig/diagrams_mech.py, scene3d_mech.py  dört çubuk: bağlama eğrisi, uç konumlar, θ₄ / μ grafiği; 3B'de krank tam
                         dönmüyorsa kurulabilen aralıkta salınır
temirkapig/diagrams_charts.py, scene3d_charts.py  Moody (log–log), Fe–Fe₃C (x ekseni parçalı: 0–2,11 % genişliğin %55'i),
                         TTT / CCT + mikroyapı sütunu, psikrometrik, çelik R_m–A dağılımı + σ–ε; 3B'de levha + düzenek
temirkapig/diagrams_elem.py, scene3d_elem.py  yay (L₀/L₁/L₂, F–s, burkulma), kama / kamalı mil kesiti, sıkı geçme
                         (tolerans alanı + Lamé), kaymalı yatak (eksantrik muylu, basınç, Stribeck), volan, ISO 286 şeması;
                         3B'de levhalar parçaların dışında (çizgiler her şeyin üstüne çizilir), kama göbeği çeyrek kesik;
                         diagrams_elem.chart / nice / linmap: eksen bölmeli grafik yardımcıları (yeni grafiklerde bunları kullan)
temirkapig/diagrams_strength.py, scene3d_strength.py  kiriş (yük şeması + V / M / sehim, kesit, σ dağılımı), burkulma
                         (biçim + σ_k–λ), burulma, Mohr dairesi, basınçlı kap (Lamé), boru hattı (şema + yük dağılımı), debi ölçer
temirkapig/project.py    .tmrkpg proje dosyası (JSON: format "temirkapig", version, calc, inputs, pins, note). Yalnız bilinen
                         girdiler tutulur, sonuç tutulmaz; yeni sürümün dosyası ProjectError. Kurulum uzantıyı ilişkilendirir,
                         app.py komut satırındaki dosyayı (çalışan örneğe "open <yol>" ile) açar
temirkapig/report.py     PDF hesap / proje raporu ve CSV (QTextDocument + QPdfWriter, A4). Sayfalar elle çizilir (üst / alt
                         bilgi, "Sayfa x / y", başlık bloğu, logo); 2B çizim vektör ve her zaman açık (baskı) renklerde;
                         proje raporu: kapak + içindekiler + özet, her hesap yeni sayfadan. 25 hesap (79 sayfa) ≈3 sn:
                         yalnız başlık taşıma (_keep_with_next) zorunlu sayfa sonlarıyla ayrılan bölüm başına geçiş başına
                         bir başlık, hepsi tek düzenlemede (her setBlockFormat bütün belgeyi yeniden dizer); proje raporunun
                         ikinci kurulumu ilkinin kararlarını (_breaks) yeniden kullanır. progress(metin) çağrısı: rapor
                         penceresi ilerleme + Vazgeç (Cancelled). 3B resim görünüm gizliyken de alınır (viewer3d
                         _make_current: QOffscreenSurface), GL bağlamı hiç kurulmadıysa 3B geçici gösterilir
temirkapig/report_ui.py  rapor penceresi: başlık bloğu (prefs "report_meta", tarih hariç), içerik seçenekleri, önizleme, CSV
temirkapig/overlay.py    2B ve 3B ortak işaretler: numaralı balon, seçili parçanın büyük etiketi, ölçü çizgisi, alt simgeli yazı;
                         place_bubbles: 2B balonu yazı / başka balon / bağlantı noktası üstündeyse bağlantı noktası çevresinde
                         boş yere alır (Ctx.texts yazı kutularını tutar; tuval ve PDF raporu kullanır)
temirkapig/calc/base.py  In / Out / Calc / CalcError / Case (In / Out adları ve Calc.parts cap_name ile ilk harfi büyük tutulur:
                         tanımda küçük yazılabilir), fmt (TR'de ondalık virgül, 4 anlamlı basamak, aşırı değerde m·10ⁿ);
                         Calc.show metin (TR, EN) sonuca birim eklemez
temirkapig/calc/cases.py doğrulama örnekleri (0.6 hesapları): Case(calc, title, inputs, expect, tol, source); kaynak zorunlu
                         (kitap örneği, standart tablosu ya da modülü çağırmadan elle hesap). 0.7 modülleri kendi CASES'ini tutar
temirkapig/calc/bolts.py cıvata modülü (Akkurt ekolü: F_ön, F_i, F_k, c_c / c_p, Φ, kuvvet-uzama diyagramı); ISO 261 diş
                         tablosu THREADS, kalite sınıfı → R_m / R_e, Thread / tightening / stiffness yardımcıları
temirkapig/calc/turbo.py pompa çarkı (Euler, Wiesner kayması), çalışma noktası (tek / paralel / seri), n_q ve NPSH, Pelton
temirkapig/calc/shafts.py mil yorulması (Goodman, d_min), kritik devir (Rayleigh + Dunkerley), rulman ömrü (ISO 281, a₁)
temirkapig/calc/steam.py IAPWS-IF97 bölge 1, 2, 4 (h, s, v; psat / tsat; state_ps / state_ph). Bölge 3 yok: kazan ≤ 165 bar
temirkapig/calc/cycles.py Rankine (IF97), Otto / Diesel ve Brayton (hava standardı); module="thermo"
temirkapig/calc/drives.py kayış (Euler–Eytelwein, V kayış sayısı), makaralı zincir (ISO 606 B tablosu CHAINS)
temirkapig/calc/mechanisms.py dört çubuk (fourbar_pos açık kol, fourbar_vel analitik ω / α, grashof, fourbar_scan) ve krank-biyel (tam kinematik, sayısal türev; gaz + atalet kuvveti, krank momenti)
temirkapig/calc/charts.py Moody (Colebrook), demir–sementit (phase_at, room_structure), TTT / CCT (sim_cont / sim_iso:
                         JMAK + Scheil, Koistinen–Marburger), psikrometri (Hyland–Wexler). Fe–C ve TTT yigitozsoy.net
                         js/sim/iron-carbon.js, steel-model.js ile aynı; TTT eğrileri temsili
temirkapig/calc/materials.py, steel_data.py  çelik kütüphanesi (85 malzeme, sitenin lib-steel.js'inden; notlar yalnız Türkçe)
temirkapig/calc/alloy_data.py  demir dışı ve plastik kütüphanesi (alloy_lib, 30 malzeme): metallerde R_p / R_m / A standardın
                         ASGARİ değeri, kaynak "src" alanında (EN 485-2, EN 755-2, EN 1706, EN 12163/12164/12449, EN 1982,
                         ASTM B209 / B348); plastikler kuru 23 °C tipik. Akma göstermeyen plastikte rp = rm (gevrek eğri)
temirkapig/calc/elements.py "Makine elemanları" (module="elem", EL): basma yayı (DIN EN 13906-1), kama DIN 6885 /
                         kamalı mil ISO 14, sıkı geçme DIN 7190, kaymalı yatak (Ocvirk + Walther), volan (gaz momenti eğrisi),
                         ISO 286 (IT ve temel sapmalar tablodan; K/M/N/P delikte Δ kuralı). Sitenin spring-sim, hub-sim,
                         bearing-sim, iso286-sim modelleri; arayüz testi varsayılanda "—" çıktı kabul etmez (bkz. yay sK)
temirkapig/calc/strength.py kiriş (3 mesnet tipi, tekil + yayılı yük, süperpozisyon; r["curves"] x/V/M/y), burkulma
                         (Euler / Johnson), burulma, düzlem gerilme (Mohr), basınçlı kap; kesitler SHAPES + IPE tablosu (section)
temirkapig/calc/fluids.py boru kaybı, boru hattı + pompa gücü (K katsayıları), debi ölçer (ISO 5167, Re yinelemesi)
temirkapig/calc/welds.py  kaynak (EN 1993-1-8 köşe kaynağı, alın kaynağı + EN 1993-1-9 / IIW yorulma, eksantrik kaynak grubu)
temirkapig/calc/fluidpower.py hidrolik / pnömatik silindir (ISO 3320, ISO 15552), hidrolik hat (EN 10305-4, EN 853), akümülatör
temirkapig/calc/manuf.py tornalama / frezeleme / delme (Kienzle, Sandvik k_c1.1), sac büküm (K faktörü, V kalıp), tolerans zinciri
temirkapig/calc/power.py, emach.py, electronics.py  bölüm "elec": kablo, kompanzasyon, kısa devre (IEC 60909), üç faz, topraklama,
                         aydınlatma, UPS; asenkron motor, trafo, jeneratör; LED, bölücü, filtre, op-amp, 555, regülatör, DC-DC,
                         PCB izi, pil ömrü, MOSFET (electronics.std: E12 / E24 / E96 serileri). Yalnız 2B çizimli
temirkapig/diagrams_heat.py, scene3d_heat.py  ısı transferi (çok katmanlı duvar, boru yalıtımı, kanatçık, ısı değiştirici,
                         taşınım, ışınım, toplu kapasite)
temirkapig/diagrams_prod.py, scene3d_prod.py  kaynak, hidrolik / pnömatik
temirkapig/diagrams_manuf.py, scene3d_manuf.py  imalat (torna, freze, matkap, abkant, tolerans zinciri) ve tahrik seçimi,
                         titreşim yalıtımı
temirkapig/diagrams_power.py, diagrams_electronics.py  tek hat şemaları, fazör / güç üçgeni, devre şemaları (IEC 60617), Bode
temirkapig/calc/eqsys.py denklem makinesi (EES gibi): satır başına denklem, eşleştirme + Tarjan bloklar, blok içinde yırtma
                         (açık atamalar sırayla, kalanlar Newton / aralık arama); hata satır numarasıyla. parametric() tarama
temirkapig/calc/eqlib.py çözücü işlevleri FUNCS (Fn: işlev, bağımsız değişkenler, kategori, (TR, EN), birim) ve sabitler (ad#).
                         Birimler EES SI kipi: T °C, P kPa, h kJ/kg, s kJ/(kg·K). Yeni işlev buraya; yardım listesi buradan
temirkapig/calc/expr.py  hesap girdisi olarak yazılan f(x) için güvenli derleyici (numpy dizileriyle), compile_expr
temirkapig/calc/stats.py, numeric.py, linalg.py  bölüm "math" (Matematik ve Bilgisayar, Ctrl+3): ölçüm serisi + Chauvenet,
                         GUM belirsizlik yayılımı, sayısal integral, kök bulma, Ax = b, özdeğerler; çizimler diagrams_math.py
temirkapig/calc/thermochem.py, thermo_data.py  ideal gaz termokimyası: NASA 7 katsayılı polinomlar (30 tür, NASA TM-4513,
                         Cantera nasa_gas.yaml'dan; thermo_data.py'yi elle değiştirme), h oluşum dahil (kJ/kmol, T kelvin),
                         kimyasal denge (CEA eleman potansiyeli Newton'u, equilibrium), adyabatik alev (flame), yakıtlar FUELS
                         (gaz: tür karışımı, ısıl değer polinomdan; sıvı / katı: elementel analiz + H_u, oluşum entalpisi
                         H_u'dan geri hesap), burn (λ ≥ 1 tam yanma; λ < 1 su gazı dengesi). Kuru hava O₂ + 3,76 N₂
temirkapig/calc/combustion.py, diagrams_chem.py  "Kimya ve yanma" (module="chem"): yanma denklemi ve baca gazı, adyabatik alev
                         sıcaklığı (denge + tam yanma, λ eğrisi), kazan verimi (dolaylı yöntem, Siegert, yoğuşma). Çözücü
                         işlevleri eqlib'de: h_ig(CO2, T) gibi ilk bağımsız değişkeni ad olanlar Fn.spec ile (tür / yakıt adı)
temirkapig/calc/ice.py, jet.py, diagrams_engine.py  "Motorlar ve itki" (module="engine"): ice_perf (dinamometre verisinden
                         güç, p_me, b_e, λ_d, ısı bilançosu; p_mr yoksa Barnes-Moss), ice_sim (tek bölgeli kapalı çevrim AÖN→AÖN,
                         RK4, Wiebe + Woschni, gazlar thermochem'den _Gas tablosu, ayrışma yok), turbojet / turbofan (ISA,
                         Mattingly bileşen kayıpları; gaz modeli NASA ya da sabit c_p iki bölge, CASES ikincisini Mattingly
                         τ–π dizisiyle doğrular). Motorlarda katı yakıt yok (fuel_inputs(solid=False)); elementel analiz sıvı sayılır
temirkapig/calc/hvac.py, diagrams_hvac.py  "Isıtma, soğutma ve klima": EN 12831 ısı kaybı, ASHRAE CLTD soğutma yükü, EN 442
                         radyatör, EN 1264 yerden ısıtma, pompa + EN 12828 genleşme tankı, ısı pompası (EN 14825 bin SCOP),
                         güneş kolektörü (Liu–Jordan, EN 15316-4-3 f-chart). Katalog / iklim tabloları temsili, kaynak refs'te
temirkapig/calc/cvol.py, flight.py, diagrams_aero.py  kontrol hacmi (RTT; kütle / momentum / enerji terimleri ayrı çıktı)
                         ve uçuş (ISA flight.isa(H, dT), flight.Plane performans modeli, diagrams_aero.naca4 profil)
temirkapig/calc/fracture.py, ballistics.py, diagrams_fracture.py  LEFM (Tada / ASTM E399 / Newman–Raju Y(a), BS 7910 FAD,
                         Paris + Walker) ve dış balistik (kütle noktası + karesel sürükleme, RK4, Morrison C_D(Re))
temirkapig/calc/civil.py, diagrams_civil.py  "Betonarme" (TS 500 / TBDY): malzeme tabloları başta (CONCRETE, REBAR, BARS);
                         section_forces / solve_c gerinim uyumu kiriş M_r ve kolon N–M'de ortak; ACI 211.1 karışım
                         Bu dört alanın 3B sahnesi yok (scene3d_*.py boş iskelet); alan testleri tests/test_<alan>.py
temirkapig/calc/checks.py uygunluk denetimleri: CHECKS[id](v, r) -> [(OK/WARN/BAD, (TR, EN))]; sonuç kartı ve raporda
temirkapig/calc/groups.py girdi / sonuç bölümleri: GROUPS[id] = {"in": [(ad, ilk anahtar)], "out": [...]}; bölüm başlıkları katlanır
temirkapig/calc/*.py     her ders bir modül, CALCS listesi; calc/__init__.py MODULES sırası, SECTION ve BY_ID. Modül dosyası
                         isteğe bağlı CASES / CHECKS / GROUPS tutabilir; __init__ ortak listelere ekler
temirkapig/theme.py      stil sayfası, ThemeManager.apply() (tamga_sync çağırır) → window.restyle()
temirkapig/palette.py    tamga/palette.py'nin birebir kopyası
temirkapig/tamga_sync.py tamga/sync/tamga_sync.py'nin birebir kopyası (değiştirme; ana kopya tamga'da)
temirkapig/electro/page.py   "Elektrik Elektronik" bölümü: web/circuit QWebEngineView'de (ilk gösterilişte kurulur), tema CSS
                         değişkeni olarak (theme_css, <style id="tk-theme">), QWebChannel "tk" köprüsü, indirme → kaydet penceresi
temirkapig/electro/flasher.py gerçek karta yükleme: PlatformIO Core (VS Code eklentisinin ~\.platformio\penv\Scripts\pio.exe),
                         kart kimliği → platform/board (BOARDS), proje %LOCALAPPDATA%\temirkapig\pio\<board>; lib_extra_dirs ortak
                         kütüphane klasörü, orada olmayan bilinen #include'lar lib_deps (LIBS)
temirkapig/electro/libs.py   kütüphaneler: ortak klasör %LOCALAPPDATA%\temirkapig\lib (`pio pkg install -g --storage-dir`),
                         önerilen 50 (TOP), kayıt API'sinde arama, kurma sırası (LibManager); PlatformIO kurulumu (get-platformio.py,
                         Python yoksa winget)
temirkapig/electro/vscode.py "VS Code'da aç": Belgeler\PlatformIO\Projects\temirkapig-<board>, main.ino iki yönlü eşitleme (VsLink)
temirkapig/electro/mcp.py    MCP sunucusu: Streamable HTTP (yalnızca JSON), 127.0.0.1:39517/mcp, Bearer anahtar (prefs mcp_token),
                         QTcpServer olay döngüsünde; tercih mcp_on (varsayılan kapalı)
temirkapig/electro/tools.py  MCP araçları (TOOLS): devre / kod (tk-bridge.js window.tkApi üstünden runJavaScript), derle / yükle,
                         seri port, kütüphaneler, VS Code
temirkapig/web/circuit/  yigitozsoy.net devre aracının kopyası: js/sim/circuit-*.js, css/{tokens,tool-theme,circuit}.css, three.js
                         SİTEDEN KOPYA, burada düzenleme (siteden yeniden kopyalanır). Bizim olanlar: calculators/index.html (site
                         gövdesi, üst bar / core.js yok), css/tk.css (tasarım dili), js/tk-bridge.js ("Gerçek kart" çubuğu, "Kart" sekmesi,
                         window.tkApi, kod kalıcılığı, kısayollar, sağ panel genişliği)
packaging/               build.ps1, temirkapig.spec, installer.iss (AppId {EA819D24-4297-4D6D-989A-E1E762DD083A} DEĞİŞTİRME),
                         make_meta.py, make_logo.py
```

## Yeni hesap eklemek (hesap kısmı)
1. İlgili `calc/<ders>.py` içinde bir fonksiyon (`v` sözlüğü → sonuç sözlüğü) ve `Calc(...)` tanımı; `CALCS`'a ekle.
2. Girdiler arayüz birimiyle gelir (mm, kPa, GPa…): fonksiyon içinde SI'ya çevir, sonucu `Out.unit` biriminde döndür.
3. Seçmeli girdi (M16, 8.8): `In(..., choices=((değer, etiket), ...))` → açılır liste (window.ChoiceBox); değer yine sayı.
   Ekranda / kopyada etiket için `calc.show(key, x, tr)` kullan, `fmt` değil.
4. Geçersiz girdide `CalcError(tr, en)` at; arayüz mesajı gösterir. Metin içeren sonuç `(TR, EN)` demeti olabilir.
5. Yeni ders modülü ise `calc/__init__.py` içinde içe aktarmaya, MODULES'a ve _MODS'a ekle; elektrik / elektronikse
   SECTION'a "elec", matematikse "math" yaz (spec calc/ altını kendisi toplar). window.PREFIX'e iki harfli kod ekle.
   Tablo / matris / metin girdisi: `In(..., kind="table", cols=("x", "y"))`, `kind="matrix"`, `kind="text"`; değer
   satır listesi ya da str (Calc.coerce doğrular, rapor ve proje dosyası bunu kullanır).
6. Modülün `CASES` listesine kaynaklı bir doğrulama örneği (`Case`) ekle; doğrulama penceresi, HD prosedürü ve test onu çalıştırır.
7. Koşullu girdi: `In(..., show=lambda v: ...)` (ör. kesit tipine göre ölçüler); gizli girdi formda ve raporda görünmez.
8. Uzun formda `calc/groups.py`'ye bölümler, sınır değerler için `calc/checks.py`'ye denetim ekle (bölümler tüm girdileri
   sırasıyla kapsamalı, smoke test denetler). Formül metninde `M_d1` alt simge olur (base.formula_html); "girdi" yazılmaz.

## Parça numaraları
- `diagrams.DIAGRAMS[id][1]` anahtar sırası numaradır; ağaç, 2B çizim ve 3B sahne aynı listeyi kullanır.
- 2B çizimi olmayan hesapta (dişliler) numaralar `Calc.parts` [(anahtar, (TR, EN))]: ağaçta parça adı, seçilince
  büyük etikette `S.info[anahtar]` (yoksa S.lab). Dişli mukavemeti calc/gears.py başındaki Akkurt formülleri;
  yigitozsoy.net Tip 3 konik–helisel redüktör sayıları smoke testte doğrulanır.
- Dişli fazı: dış çiftte pinyon dişi çarka bakar, çarkta boşluk (`local_angle + π/z`); konik çiftte `bevel_pair`,
  planette güneş dişinin sapması planete z_s/z_p ile taşınır. Dönüş hızları `roll_rate` ile temas noktasından.
- Yeni hesap: 2B çizim (diagrams.py) ekle; 3B sahne (scene3d.py) isteğe bağlı (uygulama önce hesap aracıdır, eğitim
  anlatımı siteye gider). Her anahtar için `ctx.part` (ve sahne varsa `S.anchor`) olmalı (smoke test denetler). 3B parçada `keys` = seçilince vurgu rengi, `rel` = hafif boya, `explode` = patlatma yolu (mm).
- Vurgu: gri vurguda (varsayılan) metin rengi, tamga'da renkli vurgu seçilince o renk (kırmızıda ekran görüntüsündeki görünüm).
- Ekran görüntüsü: 3B görünüm yerel pencere, `window.grab()` onu yakalamaz; `viewer.gl.image()` ile ayrıca alınır.

## Logo
- İşaret: Göktürk 𐰴 (q) + 𐱅 (t), Segoe UI Historic'ten (`seguihis.ttf`), sırt sırta bitişik, üstte iki yana %7 taşan lento.
  İki harf neredeyse birbirinin aynası; işaret ayna simetrik kalmalı (döndürmeli / çarklı biçimler svastikaya benzer).
- `logo.png` beyaz-saydam, arayüzde `theme.tinted` ile boyanır. `logo.ico` açık gri karo üstünde koyu işaret.
  `seal.png` mühür (halka + kiriş lento). Hepsi `python packaging/make_logo.py` ile.

## Elektrik Elektronik
- Siteden güncellemek: `js/sim/circuit-*.js` ve üç css'i kopyala; sayfa gövdesi değiştiyse `calculators/index.html`'i site
  gövdesinden yeniden üret (`?v=` parametreleri, tool-shell.js ve core.js çıkar; qwebchannel.js + tk-bridge.js eklenir).
- QtWebEngine QApplication'dan önce yüklenir ve AA_ShareOpenGLContexts gerekir (app.py). Kurulum ~100 MB büyür.
- restyle() pencereyi yeniden kurar ama ElectroPage aynı nesne kalır (web görünümü yeniden yüklenmez); devre
  localStorage'da (`%LOCALAPPDATA%\temirkapig\web`).
- Yükleme sırasında seri monitör açıksa port kapatılır, bitince yeniden açılır (port meşgul hatası olmasın).
- .ino olarak yazılır: PlatformIO fonksiyon bildirimlerini kendisi üretir. ESP32'de `Servo.h` → `ESP32Servo.h`.
- Kütüphaneler projeye değil ortak klasöre iner; LDF yalnızca #include edilenleri derler (lib_compat_mode soft uyumsuz
  mimaridekileri atlar). Kayıt adı her klasördeki `.piopm`'den okunur. Önerilen 50 ≈190 MB (FastLED, U8g2, TFT_eSPI büyük).
- Site kodu (devre) localStorage'da tutar ama kodu tutmaz: tk-bridge.js kodu `tk-code` anahtarına yazar.
- Sitenin "Yükle & Çalıştır"ı simülasyondur; tk-bridge.js adını "Simülasyon" yapar (gerçek karta yüklemeyle karışmasın).
- MCP araçları uzun sürebilir (ilk ESP32 derlemesi araç zinciri indirir): yanıt süreç bitince yollanır, bağlantı 15 dk sonra
  kesilir. Derleme / yükleme arayüzle aynı Flasher'ı kullanır (aynı anda bir tane; arayüz günlüğü de görür).
- Claude Code'a ekleme: `claude mcp add --transport http --scope user temirkapig <url> --header "Authorization: Bearer <anahtar>"`
  (Kart sekmesindeki düğme bunu çalıştırır). Claude masaüstü yalnızca stdio bilir: `npx mcp-remote` köprüsü (Node.js gerekir).

## Test
`python tests/smoke_test.py` (TEMIRKAPIG_DATA_DIR geçici klasöre, QT_QPA_PLATFORM=offscreen). Sonunda bütün calc.CASES'i ve
alan testlerini (tests/test_<alan>.py içinde run(check); tests/_harness.py) çalıştırır. Yeni alan testinde
_harness.sweep(ids): varsayılan + her seçeneğin her değeri için hesap, denetim ve 2B çizim (gizli girdilerin parçası aranmaz).
Elle denetimler formülü testte yeniden yazar (modülün sonucunu beklenen değer yapma). Modal ileti kutusu açan yol (ör.
döngülü bağ uyarısı) offscreen testte kilitlenir; o yolu links üzerinden sına.
Gözle denetim: `python tests/render_views.py <klasör> <hesap ya da modül ...> [--3d] [--light] [--sel anahtar]` PNG yazar.
offscreen'de ana pencere gösterildikten sonra `app.processEvents()` çöker (3B görünüm); olay döngüsü gereken test pencereden önce.
Ekran dışı 2B çizim görüntüsü için `QT_QPA_PLATFORM=windows` kullan (offscreen'de yazı tipi yok, metin kutu çıkar).
