"""Elle izlenebilir test prosedürleri (veri): kimlik, başlık, amaç, ön koşul, adımlar [(yapılacak işlem, beklenen sonuç)].

Uygulama prosedürleri (TP-01…) burada elle yazılı; her ders için "hesap doğrulama" prosedürü (HD-<DERS>) doğrulama
örneklerinden (calc.CASES) kendiliğinden üretilir. Doğrulama penceresinin "Test prosedürleri" sekmesi bunları adım adım
işaretletir (Geçti / Kaldı / Atlandı) ve test kaydını PDF yazar.

Kısayol adları tek yerde: KEYS (pencerenin shortcuts.SHORTCUTS tablosundan okunur, yoksa varsayılan).

Yazdırılabilir belge:  python -m temirkapig.procedures --md docs/TEST_PROSEDURU.md  [--lang en]"""
import datetime
from dataclasses import dataclass, field

from . import __version__

# ------------------------------------------------------------------ kısayollar (tek sözlük)
KEYS = {
    "palette": "Ctrl+K", "help": "F1", "fullscreen": "F11", "sec_mech": "Ctrl+1", "sec_elec": "Ctrl+2",
    "sec_math": "Ctrl+3", "sec_solver": "Ctrl+4", "sec_circuit": "Ctrl+5", "back": "Alt+Left", "forward": "Alt+Right", "search": "Ctrl+F", "sidebar": "Ctrl+B",
    "new": "Ctrl+N", "open": "Ctrl+O", "save": "Ctrl+S", "save_as": "Ctrl+Shift+S", "report": "Ctrl+P",
    "project_report": "Ctrl+Shift+P", "verify": "F9", "focus_input": "Ctrl+E", "copy_results": "Ctrl+Shift+C",
    "pin": "Ctrl+L", "undo": "Ctrl+Z", "redo": "Ctrl+Y", "toggle_mode": "Ctrl+D", "fit": "Ctrl+0",
    "zoom_in": "Ctrl+=", "zoom_out": "Ctrl+-", "deselect": "Esc",
}
try:                                    # pencerenin kısayol tablosu varsa o geçerli (tek kaynak)
    from .shortcuts import SHORTCUTS as _SC
    KEYS.update({s[0]: s[1][0] for s in _SC if s[1]})
except Exception:                       # noqa: BLE001  (Qt yoksa da belge üretilebilsin)
    pass


def K(name):
    return KEYS.get(name, "?")


# ------------------------------------------------------------------ veri
@dataclass
class Step:
    action: tuple                       # (TR, EN) yapılacak işlem
    expect: tuple                       # (TR, EN) beklenen sonuç


@dataclass
class Procedure:
    id: str
    title: tuple
    purpose: tuple
    pre: tuple
    steps: list = field(default_factory=list)
    kind: str = "app"                   # app | calc


def S(a_tr, e_tr, a_en, e_en):
    return Step((a_tr, a_en), (e_tr, e_en))


def P(pid, title, purpose, pre, steps):
    return Procedure(pid, title, purpose, pre, steps)


_APP_OPEN = ("Uygulama açık, Makine bölümü seçili.", "The application is open, Mechanical section selected.")

APP = [
    P("TP-01", ("Kurulum ve ilk açılış", "Installation and first start"),
      ("Kurulumun temiz bir sistemde çalıştığını, uygulamanın ilk açılışta düzgün geldiğini doğrulamak.",
       "Verify that the installer works on a clean system and the application starts correctly."),
      ("Windows 10/11 64-bit; temir kapıg kurulu değil; kurulum dosyası (temirkapig-setup-<sürüm>.exe) elde.",
       "Windows 10/11 64-bit; temir kapıg not installed; installer (temirkapig-setup-<version>.exe) at hand."), [
        S("Kurulum dosyasını çalıştır, varsayılan seçeneklerle kur.", "Kurulum hatasız biter; Başlat menüsünde “temir kapıg” görünür.",
          "Run the installer with default options.", "Setup finishes without errors; “temir kapıg” appears in the Start menu."),
        S("Başlat menüsünden temir kapıg'ı aç.", "Pencere birkaç saniyede açılır; başlık “temir kapıg”, logo görev çubuğunda.",
          "Start temir kapıg from the Start menu.", "The window opens within seconds; title “temir kapıg”, logo in the taskbar."),
        S("Pencerenin altındaki sürüm yazısına bak.", "Sürüm, kurulan sürümle aynı.",
          "Read the version label at the bottom of the window.", "The version matches the installed one."),
        S("Uygulamayı ikinci kez başlat.", "İkinci pencere açılmaz; var olan pencere öne gelir (tek örnek).",
          "Start the application a second time.", "No second window; the existing one comes to the front (single instance)."),
        S("Bir .tmrkpg dosyasına Gezgin'de çift tıkla.", "Dosya çalışan temir kapıg'da açılır.",
          "Double-click a .tmrkpg file in Explorer.", "The file opens in the running temir kapıg."),
        S("Pencereyi taşı, boyutlandır, kapat ve yeniden aç.", "Pencere aynı yerde, aynı boyutta ve son hesapla açılır.",
          "Move, resize, close and reopen the window.", "The window reopens at the same place, size and last calculation."),
        S("Denetim Masası > Programlar'dan kaldır.", "Kaldırma hatasız; Başlat menüsü kısayolu silinir.",
          "Uninstall from Control Panel > Programs.", "Uninstall succeeds; the Start menu entry is removed."),
    ]),
    P("TP-02", ("Hesap seçme, arama ve komut paleti", "Selecting, searching, command palette"),
      ("Hesaplara ağaçtan, aramayla ve komut paletiyle ulaşılabildiğini doğrulamak.",
       "Verify that calculations can be reached from the tree, search and the command palette."),
      _APP_OPEN, [
        S("Soldaki ağaçta bir ders başlığını aç, bir hesaba tıkla.", "Hesap ortada çizilir, sağda girdileri ve sonuçlarıyla açılır.",
          "Expand a course in the left tree and click a calculation.", "The calculation opens: view in the centre, inputs and results on the right."),
        S(f"{K('search')} ile aramaya geç, “kiris” yaz (ı yerine i).", "Ağaçta yalnız kirişle ilgili hesaplar kalır (Türkçe harf duyarsız).",
          f"Press {K('search')}, type “kiris”.", "Only beam-related calculations remain in the tree (Turkish letters folded)."),
        S("Arama kutusunu temizle.", "Ağaç eski haline döner.", "Clear the search box.", "The tree returns to normal."),
        S(f"{K('palette')} ile komut paletini aç, “rankine” yaz, Enter'a bas.", "Palet kapanır, Rankine çevrimi açılır.",
          f"Open the command palette with {K('palette')}, type “rankine”, press Enter.", "The palette closes, the Rankine cycle opens."),
        S(f"{K('palette')} ile paleti aç, bir eylem (ör. “tema”) ara ve çalıştır.", "Eylem çalışır; palette son kullanılanlar üstte görünür.",
          f"Open the palette ({K('palette')}), search an action (e.g. “theme”) and run it.", "The action runs; recent items show at the top."),
        S(f"{K('back')} ve {K('forward')} ile önceki / sonraki hesaba git.", "Ziyaret sırasıyla geri ve ileri gidilir.",
          f"Use {K('back')} / {K('forward')}.", "Navigation follows the visiting order."),
        S(f"{K('sec_mech')}, {K('sec_elec')}, {K('sec_math')}, {K('sec_solver')}, {K('sec_circuit')} ile bölümler "
          "arasında geç.", "Makine, Elektrik Elektronik, Matematik ve Bilgisayar, Denklem çözücü ve Devre açılır; "
          "hesap bölümlerinde yalnız kendi dersleri görünür.",
          f"Switch sections with {K('sec_mech')}, {K('sec_elec')}, {K('sec_math')}, {K('sec_solver')}, "
          f"{K('sec_circuit')}.", "Mechanical, Electrical & Electronics, Math & Computing, Equation solver and Circuit "
          "open; calculation sections show only their own courses."),
        S(f"{K('help')} ile kısayol listesini aç.", "Kısayollar gruplu listelenir; listede olan kısayollar çalışır.",
          f"Open the shortcut list with {K('help')}.", "Shortcuts are listed by group and work as listed."),
    ]),
    P("TP-03", ("Girdi girme, sınırlar, ifadeler, birimler", "Input entry, limits, expressions, units"),
      ("Girdi kutularının değer, ifade ve sınırları doğru işlediğini doğrulamak.",
       "Verify that input boxes handle values, expressions and limits correctly."),
      ("Düz dişli çifti hesabı açık, girdiler varsayılan.", "Spur gear pair open, inputs at defaults."), [
        S(f"{K('focus_input')} ile ilk girdiye geç, 4 yaz, Enter'a bas.", "Modül 4 olur, sonuçlar ve çizim anında güncellenir; odak sıradaki girdiye geçer.",
          f"Press {K('focus_input')}, type 4, press Enter.", "Module becomes 4, results and view update; focus moves to the next input."),
        S("Diş genişliğine “2*20+5” yaz, Enter.", "Değer 45 mm olur (ifade hesaplanır).",
          "Type “2*20+5” into face width, Enter.", "The value becomes 45 mm (expression evaluated)."),
        S("Bir girdiye “1,5e1” yaz (ondalık virgül).", "Değer 15 olur.", "Type “1,5e1” (decimal comma).", "The value becomes 15."),
        S("Modüle aralık dışı bir değer (ör. 1000) yaz.", "Sınır değer alınır, kısa bir uyarı (aralık …) görünür.",
          "Type an out-of-range module (e.g. 1000).", "The limit is taken and a short range notice appears."),
        S("Girdi odaktayken ↑ / ↓, Shift+↑, Ctrl+↑ bas; tekerleği çevir.", "Değer bir adım / ince / kaba adımla değişir.",
          "With an input focused press ↑ / ↓, Shift+↑, Ctrl+↑; turn the wheel.", "The value steps normally / finely / coarsely."),
        S("Girdi etiketini fareyle sağa sola sürükle.", "Değer sürüklemeyle değişir.", "Drag an input label left and right.", "The value scrubs with the drag."),
        S("Seçmeli bir girdiyi (malzeme) değiştir.", "Açılır listeden seçilen etiket görünür, sonuçlar güncellenir.",
          "Change a choice input (material).", "The chosen label shows and results update."),
        S("Fiziksel olarak anlamsız girdi ver (ör. Carnot'ta T_H < T_L).", "Sonuçlar yerine anlaşılır bir hata mesajı görünür; uygulama çökmez.",
          "Enter physically impossible inputs (e.g. Carnot T_H < T_L).", "A clear error message replaces the results; no crash."),
        S("Birim etiketlerini incele.", "Her girdi ve sonucun birimi yazılı (mm, kW, MPa…).",
          "Check unit labels.", "Every input and result shows its unit (mm, kW, MPa…)."),
    ]),
    P("TP-04", ("Geri al / yinele", "Undo / redo"),
      ("Girdi değişikliklerinin geri alınıp yinelenebildiğini doğrulamak.", "Verify that input changes can be undone and redone."),
      ("Herhangi bir hesap açık.", "Any calculation open."), [
        S("Üç girdiyi sırayla değiştir.", "Sonuçlar her değişiklikte güncellenir.", "Change three inputs in turn.", "Results update after each change."),
        S(f"{K('undo')} ile üç kez geri al.", "Girdiler ters sırayla eski değerlerine döner.", f"Undo three times ({K('undo')}).",
          "Inputs return to previous values in reverse order."),
        S(f"{K('redo')} ile iki kez yinele.", "Son iki değişiklik geri gelir.", f"Redo twice ({K('redo')}).", "The last two changes come back."),
        S("Başka hesaba geçip geri dön, yeniden geri al.", "Geri alma geçmişi hesaba göre doğru işler, yanlış hesaba değer yazılmaz.",
          "Switch to another calculation and back, undo again.", "Undo history behaves per calculation; nothing lands in the wrong one."),
        S("Varsayılanlar düğmesine bas, sonra geri al.", "Girdiler varsayılana döner; geri al öncekileri getirir.",
          "Press Defaults, then undo.", "Inputs reset; undo restores them."),
    ]),
    P("TP-05", ("Uygunluk özeti", "Assessment summary"),
      ("Uygunluk kartının sınır değerlere göre doğru değerlendirme yaptığını doğrulamak.",
       "Verify that the assessment card judges limits correctly."),
      ("Kiriş hesabı açık, varsayılan girdiler.", "Beam calculation open, default inputs."), [
        S("Sonuçların üstündeki uygunluk kartına bak.", "“Tasarım uygun” ve yeşil işaret.", "Look at the assessment card above the results.",
          "“Design adequate” with a green mark."),
        S("Tekil yükü 200 kN yap.", "Kart “Yetersiz”e döner, kırmızı işaret; sorunlu madde (gerilme) yazılı.",
          "Set the point load to 200 kN.", "The card turns “Inadequate” (red) naming the problem (stress)."),
        S("Yükü sınıra yakın bir değere getir.", "Gerekirse “Dikkat” (turuncu) görünür.", "Bring the load close to the limit.",
          "“Caution” (orange) appears where applicable."),
        S("Kartı aç / kapat.", "Maddeler listelenir; her madde gerçek değer ve sınırla yazılı.", "Expand / collapse the card.",
          "Items are listed with actual value and limit."),
    ]),
    P("TP-06", ("2B çizim: seçim ve yakınlaştırma", "2D drawing: selection and zoom"),
      ("Teknik çizimin okunur olduğunu, parça seçiminin ve yakınlaştırmanın çalıştığını doğrulamak.",
       "Verify the drawing is legible and selection and zoom work."),
      ("Mil mukavemeti hesabı açık.", "Shaft strength calculation open."), [
        S(f"Çizim kipine geç ({K('toggle_mode')} ya da Çizim düğmesi).", "2B teknik çizim görünür; yazılar çakışmaz, ölçüler okunur.",
          f"Switch to the drawing ({K('toggle_mode')} or the Drawing button).", "The 2D drawing shows; labels don't overlap, dimensions legible."),
        S("Tekerlekle yakınlaştır, sürükleyerek kaydır, çift tıkla.", "Yakınlaşır, kayar; çift tık sığdırır.",
          "Zoom with the wheel, pan by dragging, double-click.", "Zooms, pans; double-click fits."),
        S(f"{K('zoom_in')}, {K('zoom_out')}, {K('fit')} kısayollarını dene.", "Aynı işlemler klavyeyle yapılır.",
          f"Try {K('zoom_in')}, {K('zoom_out')}, {K('fit')}.", "The same actions work from the keyboard."),
        S("Numaralı bir balona tıkla.", "Parça vurgulanır, ağaçta ve sonuç listesinde aynı numara seçilir.",
          "Click a numbered balloon.", "The part highlights; the same number is selected in the tree and results."),
        S(f"{K('deselect')} bas.", "Seçim kalkar.", f"Press {K('deselect')}.", "Selection clears."),
        S("Numaralar / Ölçüler / Eksenler düğmelerini aç / kapat.", "İlgili katman gizlenir / görünür.",
          "Toggle Numbers / Dimensions / Centre lines.", "The layer hides / shows."),
        S("Çizime sağ tıkla, “Görüntüyü kopyala” ve “PNG olarak kaydet”i dene.", "Görüntü panoya kopyalanır; PNG dosyası açılabilir.",
          "Right-click the drawing; try “Copy image” and “Save as PNG”.", "Image is copied; the PNG opens."),
    ]),
    P("TP-07", ("3B görünüm: döndür, patlat, kesit, oynat", "3D view: orbit, explode, section, play"),
      ("3B sahnenin doğru kurulduğunu ve görünüm araçlarının çalıştığını doğrulamak.",
       "Verify the 3D scene builds correctly and the view tools work."),
      ("Konik–helisel redüktör hesabı açık, 3B kipi.", "Bevel–helical reducer open, 3D mode."), [
        S("Sürükleyerek döndür, sağ tıkla sürükleyerek kaydır, tekerlekle yakınlaştır.", "Görünüm akıcı döner / kayar / yakınlaşır.",
          "Orbit by dragging, pan with right-drag, zoom with the wheel.", "The view orbits / pans / zooms smoothly."),
        S("Bakış yönünü İzometrik / Önden / Üstten / Yandan yap.", "Kamera seçilen yöne geçer.", "Set the view to Isometric / Front / Top / Side.",
          "The camera moves to that direction."),
        S("Patlat kaydırıcısını sonuna kadar çek.", "Parçalar birbirinden ayrılır; geri çekince birleşir.", "Drag the explode slider to the end.",
          "Parts separate; they join again when moved back."),
        S("Kesit düğmesini aç.", "Ön yarı kaldırılır, iç parçalar görünür.", "Turn on Section.", "The front half is removed, inner parts visible."),
        S("Oynat'a bas.", "Dişliler birbirine geçerek, doğru çevrim oranıyla döner; dişler iç içe girmez.",
          "Press Play.", "Gears turn meshing at the correct ratios; teeth don't intersect."),
        S("Krank-biyel hesabında Oynat'a bas.", "Krank, biyel ve piston gerçek kinematikle hareket eder.",
          "Press Play on the slider-crank.", "Crank, rod and piston move with true kinematics."),
        S("Elektrik hesabına geç.", "3B düğmesi kapalı, yalnız 2B çizim.", "Switch to an electrical calculation.", "3D is disabled; 2D drawing only."),
    ]),
    P("TP-08", ("Parça seçimi: ağaç, çizim ve sonuç eşleşmesi", "Part selection: tree, drawing and results"),
      ("Numaralı parçaların ağaç, çizim, 3B ve sonuç listesinde aynı olduğunu doğrulamak.",
       "Verify numbered parts are consistent across tree, drawing, 3D and results."),
      ("Cıvatalı flanş hesabı açık.", "Preloaded flange bolts open."), [
        S("Ağaçta hesabın altındaki parçalardan birine tıkla.", "Aynı numara çizimde / 3B'de vurgulanır, büyük etiket görünür.",
          "Click a part under the calculation in the tree.", "The same number highlights in the drawing / 3D with a large label."),
        S("Sonuç listesinde bir satıra tıkla.", "İlgili parça vurgulanır.", "Click a result row.", "The related part highlights."),
        S("3B'de bir parçaya tıkla.", "Ağaçta ve sonuçta aynı parça seçilir.", "Click a part in 3D.", "The same part is selected in the tree and results."),
        S("Ağaçtaki parça değerini sonuç değeriyle karşılaştır.", "Değer ve birim aynı.", "Compare the tree value with the result value.",
          "Same value and unit."),
        S("Girdi değiştir.", "Seçim korunur, değerler güncellenir.", "Change an input.", "Selection stays, values update."),
    ]),
    P("TP-09", ("Proje dosyası: kaydet, aç, son dosyalar", "Project file: save, open, recent files"),
      ("Proje dosyasının girdileri, sabitlemeleri ve notu eksiksiz sakladığını doğrulamak.",
       "Verify the project file keeps inputs, pins and note."),
      ("Herhangi bir hesap açık.", "Any calculation open."), [
        S("İki farklı hesapta girdileri değiştir.", "Başlıkta değişiklik işareti (•) görünür.", "Change inputs in two calculations.",
          "The title shows the modified mark (•)."),
        S(f"{K('save')} ile kaydet, ad ver.", ".tmrkpg dosyası yazılır; başlıkta proje adı görünür.", f"Save ({K('save')}) and name it.",
          "A .tmrkpg file is written; the title shows the project name."),
        S(f"{K('new')} ile yeni proje başlat.", "Girdiler varsayılana döner.", f"Start a new project ({K('new')}).", "Inputs reset to defaults."),
        S(f"{K('open')} ile kaydedilen dosyayı aç.", "İki hesabın girdileri ve son açık hesap geri gelir.", f"Open the saved file ({K('open')}).",
          "Both calculations' inputs and the last open calculation return."),
        S("Dosya > Son dosyalar menüsüne bak.", "Dosya listede; tıklayınca açılır.", "Check File > Recent files.", "The file is listed and opens on click."),
        S("Değişiklik yapıp pencereyi kapat.", "Kaydetme sorulur; İptal pencereyi açık bırakır.", "Make a change and close the window.",
          "Save is offered; Cancel keeps the window open."),
        S("Başka bir uygulamanın JSON dosyasını .tmrkpg uzantısıyla açmayı dene.", "Anlaşılır hata mesajı; uygulama çökmez.",
          "Try to open a foreign JSON file renamed to .tmrkpg.", "A clear error message; no crash."),
    ]),
    P("TP-10", ("Sabitle ve karşılaştır", "Pin and compare"),
      ("Sonuçları sabitleyip değişiklikten sonra karşılaştırmanın çalıştığını doğrulamak.",
       "Verify pinning results and comparing after changes."),
      ("Düz dişli çifti açık.", "Spur gear pair open."), [
        S(f"Sabitle düğmesine ya da {K('pin')} bas.", "Düğme işaretli; sonuçların yanında sabit değer sütunu açılır.",
          f"Press the pin button or {K('pin')}.", "The button is checked; a pinned column appears beside results."),
        S("Modülü değiştir.", "Değişen sonuçlar altı çizili; sabit değerler yerinde.", "Change the module.",
          "Changed results are underlined; pinned values stay."),
        S("Proje olarak kaydet ve yeniden aç.", "Sabitleme korunur.", "Save as a project and reopen.", "The pin is kept."),
        S("Sabitlemeyi kaldır.", "Karşılaştırma sütunu kaybolur.", "Unpin.", "The comparison column disappears."),
    ]),
    P("TP-11", ("PDF rapor: tek hesap ve proje raporu", "PDF report: single and project report"),
      ("Raporların eksiksiz ve okunur olduğunu doğrulamak.", "Verify reports are complete and legible."),
      ("Kiriş hesabı açık; PDF okuyucu kurulu.", "Beam calculation open; a PDF reader installed."), [
        S(f"{K('report')} ile rapor al.", "Kayıt yeri sorulur; PDF açılır.", f"Create a report with {K('report')}.", "A save dialog appears; the PDF opens."),
        S("Raporu incele.", "Başlık, tarih, sürüm, uygunluk, görünüm resmi, bölümlü girdi / sonuç tabloları, formüller ve kaynaklar var.",
          "Inspect the report.", "Title, date, version, assessment, view image, grouped tables, formulas and references are present."),
        S("Değerleri ekrandakilerle karşılaştır.", "Bütün değerler ve birimler aynı.", "Compare values with the screen.", "All values and units match."),
        S("Sonuçları sabitleyip girdiyi değiştir, yeniden rapor al.", "Raporda sabit / şimdi sütunları yan yana.",
          "Pin results, change an input, report again.", "Pinned / current columns appear side by side."),
        S(f"Birkaç hesabı olan projede {K('project_report')} ile proje raporu al.", "Her hesap ayrı bölüm; içindekiler doğru.",
          f"In a project with several calculations, create a project report ({K('project_report')}).",
          "Each calculation has its own section; contents are correct."),
        S("Raporu A4 yazıcıya gönder.", "Kenar boşlukları doğru, tablo bölünmesi okunur.", "Print the report on A4.",
          "Margins are correct, table breaks are readable."),
    ]),
    P("TP-12", ("Sonuçları kopyala", "Copy results"),
      ("Sonuçların başka programlara doğru biçimde kopyalandığını doğrulamak.", "Verify results copy correctly to other programs."),
      ("Herhangi bir hesap açık; bir metin düzenleyici ve Excel açık.", "Any calculation open; a text editor and Excel open."), [
        S(f"{K('copy_results')} ile sonuçları kopyala, metin düzenleyiciye yapıştır.", "Ad, değer ve birim satır satır; Türkçede ondalık virgül.",
          f"Copy results ({K('copy_results')}) and paste into a text editor.", "Name, value and unit per line; decimal comma in Turkish."),
        S("Aynı metni Excel'e yapıştır.", "Değerler ayrı sütunlarda, sayı olarak.", "Paste the same text into Excel.", "Values land in separate columns as numbers."),
        S("Bir sonuç satırına çift tıkla.", "Yalnız o değer kopyalanır; “Kopyalandı” bildirimi.", "Double-click a result row.",
          "Only that value is copied; a “Copied” notice."),
        S("Sonuca sağ tıkla, “Formülü kopyala”yı seç.", "Formül metni kopyalanır.", "Right-click a result, choose “Copy formula”.", "The formula text is copied."),
    ]),
    P("TP-13", ("Tema ve dil (tamga)", "Theme and language (tamga)"),
      ("Tema ve dil değişikliklerinin her yere uygulandığını doğrulamak.", "Verify theme and language changes apply everywhere."),
      ("tamga kurulu (ortak tercihler); temir kapıg açık.", "tamga installed (shared preferences); temir kapıg open."), [
        S("Komut paletinden açık temaya geç.", "Bütün pencere, çizim ve 3B açık renklere geçer; yazılar okunur.",
          "Switch to the light theme from the palette.", "Window, drawing and 3D switch to light; text readable."),
        S("Koyu temaya geri dön.", "Koyu tema geri gelir.", "Switch back to dark.", "Dark theme returns."),
        S("tamga'da vurgu rengini değiştir.", "Seçim vurgusu yeni renkte; varsayılan gri. Mor / eflatun hiçbir yerde yok.",
          "Change the accent colour in tamga.", "Selection uses the new colour; default grey. No purple anywhere."),
        S("Dili İngilizceye çevir.", "Menüler, hesap adları, girdiler, sonuçlar ve raporlar İngilizce; ondalık nokta.",
          "Switch the language to English.", "Menus, names, inputs, results and reports are English; decimal point."),
        S("Türkçeye geri dön.", "Bütün metinler Türkçe; ondalık virgül.", "Switch back to Turkish.", "All texts Turkish; decimal comma."),
    ]),
    P("TP-14", ("Elektrik Elektronik hesapları", "Electrical & Electronics calculations"),
      ("Elektrik bölümündeki hesapların açıldığını, 2B çizimlerinin ve sonuçlarının doğru olduğunu doğrulamak.",
       "Verify electrical calculations open with correct drawings and results."),
      ("Uygulama açık.", "Application open."), [
        S(f"{K('sec_elec')} ile Elektrik Elektronik bölümüne geç.", "Elektrik dersleri ağaçta; Makine dersleri gizli.",
          f"Switch to Electrical & Electronics ({K('sec_elec')}).", "Electrical courses in the tree; mechanical ones hidden."),
        S("Her dersin ilk hesabını aç.", "2B devre / tek hat şeması çizilir; 3B düğmesi kapalı.", "Open the first calculation of each course.",
          "A 2D circuit / single-line diagram is drawn; 3D is disabled."),
        S("Girdileri değiştir; uygunluk kartına bak.", "Sonuçlar güncellenir; kablo, sigorta vb. seçimleri standart değer.",
          "Change inputs; check the assessment.", "Results update; cable, fuse etc. selections are standard values."),
        S("İlgili doğrulama prosedürünü (HD-…) uygula.", "Bütün adımlar geçer.", "Run the related verification procedure (HD-…).", "All steps pass."),
    ]),
    P("TP-15", ("Devre simülatörü", "Circuit simulator"),
      ("Gömülü devre simülatörünün açıldığını, devre ve kodun korunduğunu doğrulamak.",
       "Verify the embedded circuit simulator opens and keeps the circuit and code."),
      ("Uygulama açık.", "Application open."), [
        S(f"{K('sec_circuit')} ile Devre bölümüne geç.", "Devre düzenleyici yüklenir; tema uygulamayla aynı.",
          f"Switch to Circuit ({K('sec_circuit')}).", "The circuit editor loads with the app's theme."),
        S("Bir LED, direnç ve Arduino yerleştir, kabloları bağla.", "Parçalar yerleşir, bağlantılar çizilir.",
          "Place an LED, resistor and Arduino; wire them.", "Parts are placed and wired."),
        S("Örnek “blink” kodunu yaz, Simülasyon'a bas.", "LED simülasyonda yanıp söner.", "Write a blink sketch, press Simulation.",
          "The LED blinks in simulation."),
        S("Uygulamayı kapatıp aç, Devre bölümüne dön.", "Devre ve kod aynen geri gelir.", "Restart the app, return to Circuit.",
          "Circuit and code are restored."),
        S("Temayı değiştir.", "Devre sayfası yeniden yüklenmeden yeni temaya geçer.", "Change the theme.", "The page restyles without reloading."),
    ]),
    P("TP-16", ("Gerçek kart: PlatformIO derle, yükle, seri monitör", "Real board: PlatformIO build, upload, serial monitor"),
      ("Kodun gerçek karta derlenip yüklendiğini ve seri monitörün çalıştığını doğrulamak.",
       "Verify code builds and uploads to a real board and the serial monitor works."),
      ("PlatformIO kurulu (ya da Kart sekmesinden kurulabilir); USB ile bağlı bir Arduino Uno ya da ESP32.",
       "PlatformIO installed (or installable from the Board tab); an Arduino Uno or ESP32 connected by USB."), [
        S("Devre bölümünde “Gerçek kart” çubuğundan kartı ve portu seç.", "Kart ve COM portu listede.",
          "Choose the board and port in the “Real board” bar.", "Board and COM port are listed."),
        S("Derle'ye bas.", "Günlükte derleme çıktısı akar, “başarılı” ile biter. (İlk ESP32 derlemesi araç zinciri indirir.)",
          "Press Build.", "Build output streams and ends with success. (First ESP32 build downloads the toolchain.)"),
        S("Yükle'ye bas.", "Kod karta yüklenir; LED gerçek kartta yanıp söner.", "Press Upload.", "Code uploads; the LED blinks on the board."),
        S("Seri monitörü 115200 baud ile aç.", "Karttan gelen satırlar görünür; gönderilen metin karta gider.",
          "Open the serial monitor at 115200 baud.", "Lines from the board appear; sent text reaches the board."),
        S("Seri monitör açıkken yeniden yükle.", "Port yükleme için kapanır, bitince yeniden açılır; “port meşgul” hatası yok.",
          "Upload again with the monitor open.", "The port closes for upload and reopens; no “port busy” error."),
        S("Kodda bilerek sözdizimi hatası yap, derle.", "Hata satırıyla birlikte anlaşılır biçimde gösterilir.",
          "Introduce a syntax error and build.", "The error is shown clearly with its line."),
    ]),
    P("TP-17", ("Kütüphaneler", "Libraries"),
      ("Kütüphane arama, kurma ve derlemede kullanmanın çalıştığını doğrulamak.", "Verify searching, installing and using libraries."),
      ("İnternet bağlantısı; PlatformIO kurulu.", "Internet connection; PlatformIO installed."), [
        S("Kart sekmesinde kütüphaneler listesini aç.", "Önerilen 50 kütüphane ve kurulu olanlar görünür.",
          "Open the library list in the Board tab.", "The 50 recommended and the installed libraries show."),
        S("“DHT” ara ve kur.", "Kayıt API'sinden sonuç gelir; kurulum biter, kurulu olarak işaretlenir.",
          "Search “DHT” and install.", "Registry results appear; installation completes and is marked installed."),
        S("Koda #include <DHT.h> ekle, derle.", "Kütüphane ortak klasörden bulunur, derleme başarılı.",
          "Add #include <DHT.h> and build.", "The library is found in the shared folder; build succeeds."),
        S("Kütüphaneyi kaldır.", "Listeden düşer; derleme kütüphane eksik diye uyarır ya da lib_deps ile indirir.",
          "Remove the library.", "It leaves the list; build warns or fetches it via lib_deps."),
    ]),
    P("TP-18", ("VS Code bağlantısı", "VS Code link"),
      ("“VS Code'da aç” ve iki yönlü kod eşitlemesini doğrulamak.", "Verify “Open in VS Code” and two-way sync."),
      ("VS Code ve PlatformIO eklentisi kurulu.", "VS Code with the PlatformIO extension installed."), [
        S("“VS Code'da aç”a bas.", "Belgeler\\PlatformIO\\Projects\\temirkapig-<kart> projesi VS Code'da açılır.",
          "Press “Open in VS Code”.", "Documents\\PlatformIO\\Projects\\temirkapig-<board> opens in VS Code."),
        S("VS Code'da main.ino'yu değiştirip kaydet.", "Değişiklik temir kapıg'daki koda gelir.", "Edit and save main.ino in VS Code.",
          "The change appears in temir kapıg."),
        S("temir kapıg'da kodu değiştir.", "main.ino güncellenir.", "Edit the code in temir kapıg.", "main.ino updates."),
    ]),
    P("TP-19", ("MCP sunucusu (Claude bağlantısı)", "MCP server (Claude link)"),
      ("MCP sunucusunun yalnız izinle ve anahtarla çalıştığını doğrulamak.", "Verify the MCP server runs only when enabled and with the key."),
      ("Kart sekmesi açık; MCP varsayılan kapalı.", "Board tab open; MCP off by default."), [
        S("MCP ayarına bak.", "Varsayılan kapalı.", "Check the MCP setting.", "Off by default."),
        S("MCP'yi aç.", "127.0.0.1:39517/mcp adresi ve anahtar gösterilir.", "Enable MCP.", "The 127.0.0.1:39517/mcp address and key are shown."),
        S("“Claude Code'a ekle” düğmesine bas.", "claude mcp add komutu çalışır; Claude Code araç listesinde temirkapig görünür.",
          "Press “Add to Claude Code”.", "The claude mcp add command runs; temirkapig shows in Claude Code."),
        S("Claude'dan devreyi okumasını ve derlemesini iste.", "Araçlar çalışır; derleme arayüz günlüğünde de görünür.",
          "Ask Claude to read the circuit and build.", "Tools work; the build shows in the app log too."),
        S("Yanlış anahtarla istek gönder (ör. curl).", "401 yanıtı; işlem yapılmaz.", "Send a request with a wrong key (e.g. curl).",
          "401 response; nothing happens."),
        S("MCP'yi kapat.", "Port kapanır; istekler bağlanamaz.", "Disable MCP.", "The port closes; requests fail to connect."),
    ]),
    P("TP-20", ("Doğrulama penceresi", "Verification window"),
      ("Doğrulama örneklerinin ve bu test kaydının kendisinin çalıştığını doğrulamak.",
       "Verify the verification cases and this test record work."),
      ("Uygulama açık.", "Application open."), [
        S(f"{K('verify')} ile doğrulama penceresini aç.", "Örnekler çalışır; özet çubuğunda “N / N örnek geçti”.",
          f"Open the verification window ({K('verify')}).", "Cases run; the summary reads “N / N cases passed”."),
        S("Bir örnek seç.", "Girdiler, beklenen / bulunan / hata % ve kaynak görünür.", "Select a case.",
          "Inputs, expected / found / error % and the source are shown."),
        S("“Hesapta aç”a bas.", "Ana pencerede hesap o girdilerle açılır; sonuçlar beklenenle aynı.",
          "Press “Open in calculation”.", "The calculation opens with those inputs; results match."),
        S("“Yalnız başarısızlar”ı işaretle.", "Yalnız kalan örnekler listelenir (hepsi geçtiyse liste boş).",
          "Tick “Failures only”.", "Only failing cases remain (empty if all pass)."),
        S("“Doğrulama raporu (PDF)” al.", "Tarih, sürüm, özet ve bütün örnek tablosu PDF'te.",
          "Create the verification report (PDF).", "Date, version, summary and full table are in the PDF."),
        S("Test prosedürleri sekmesinde bir adımı G, K, A tuşlarıyla işaretle; ↑↓ ile gez.", "Durum değişir, sıradaki adıma geçilir; ilerleme çubuğu artar.",
          "In Test procedures mark a step with G, K, A; move with ↑↓.", "Status changes, the next step is selected; progress grows."),
        S("Pencereyi kapatıp yeniden aç.", "Son test turu, notlar ve durumlar aynen yüklenir.", "Close and reopen the window.",
          "The last run, notes and statuses reload."),
        S("“Test kaydı (PDF)” al.", "Bütün adımlar, durumlar, notlar, özet ve imza alanı var.", "Create the test record (PDF).",
          "All steps, statuses, notes, summary and signature block are present."),
    ]),
    P("TP-21", ("Birimli girdi ve sonuç gösterim birimi", "Inputs with units and result display units"),
      ("Girdiye başka birimle değer yazılabildiğini ve sonuçların seçilen birimde gösterildiğini doğrulamak.",
       "Verify values can be typed in other units and results are shown in the chosen unit."),
      ("Mil yorulması hesabı açık, girdiler varsayılan.", "Shaft fatigue calculation open, inputs at defaults."), [
        S("Güç girdisine “20 hp” yaz, Enter.", "Değer 14,91 kW olur (birim alanın birimine çevrilir).",
          "Type “20 hp” into power, Enter.", "The value becomes 14.91 kW (converted to the field unit)."),
        S("Bir uzunluk girdisine “2,5 cm” yaz; sonra “3 kg” yaz.", "İlki 25 mm olur; uyumsuz birim kabul edilmez, kutu eski değerde kalır.",
          "Type “2,5 cm” into a length input; then “3 kg”.", "The first becomes 25 mm; the incompatible unit is rejected, the old value stays."),
        S("Girdi kutusunun üstünde bekle.", "İpucunda yazılabilecek birimler listelenir.",
          "Hover over an input box.", "The tooltip lists the units that may be typed."),
        S("Döndürme momenti sonucuna sağ tıkla > Gösterim birimi > kN·m.", "Sonuç kN·m ile yazılır; çizimdeki etiket de aynı birimde.",
          "Right-click the torque result > Display unit > kN·m.", "The result shows in kN·m; the drawing label too."),
        S("Başka bir hesapta N·m birimli bir sonuca bak (ör. kama).", "O da kN·m gösterilir (tercih birim başınadır).",
          "Look at an N·m result in another calculation (e.g. key).", "It also shows kN·m (the preference is per unit)."),
        S(f"Rapor al ({K('report')}) ve sonuçları kopyala ({K('copy_results')}).", "Rapor, CSV ve kopyada aynı gösterim birimi kullanılır.",
          f"Create a report ({K('report')}) and copy results ({K('copy_results')}).", "Report, CSV and copy use the same display unit."),
        S("Sıcaklık birimli bir sonuca sağ tıkla (ör. Rankine).", "Gösterim birimi menüsü yok (sıcaklık farkı karışmasın).",
          "Right-click a temperature result (e.g. Rankine).", "No display-unit menu (temperature differences stay unambiguous)."),
        S("Menüden “(hesap birimi)”ni seç.", "Sonuç yeniden N·m ile gösterilir.", "Choose “(calculation unit)” in the menu.",
          "The result shows in N·m again."),
    ]),
    P("TP-22", ("Hesaplar arası aktarım ve canlı bağ", "Transfer between calculations and live links"),
      ("Bir hesabın sonucunun başka hesabın girdisine aktarıldığını / bağlandığını doğrulamak.",
       "Verify a result can be sent or linked to another calculation's input."),
      ("Mil yorulması hesabı açık.", "Shaft fatigue calculation open."), [
        S("Döndürme momenti sonucuna sağ tıkla > “Değeri başka hesaba aktar…”, listede “Kama” › T'yi seç.",
          "Kama hesabı açılır; T girdisi aynı değeri alır, girdi elle değiştirilebilir kalır; kısa bildirim görünür.",
          "Right-click the torque result > “Send value to another calculation…”, pick “Key” › T.",
          "The key calculation opens; T takes the same value and stays editable; a short notice appears."),
        S("Mile dön, aynı sonuçta “Başka hesabın girdisine bağla…” ile kamanın T girdisine bağla.",
          "Kamada T girdisi kilitlenir, etiketinde bağ simgesi, ipucunda kaynak yazar.",
          "Back in the shaft, use “Link to another calculation's input…” on the same result for the key's T.",
          "In the key, T is locked, shows a link glyph and the source in its tooltip."),
        S("Milde gücü iki katına çıkar, sonra kamayı aç.", "Kamada T de iki katına çıkmış, sonuçlar güncel.",
          "Double the power in the shaft, then open the key.", "The key's T has doubled and its results are current."),
        S("Kamada T etiketine sağ tıkla > “Kaynak hesaba git”.", "Mil hesabı açılır, T sonucu seçili.",
          "Right-click the key's T label > “Go to source calculation”.", "The shaft opens with T selected."),
        S("Kaynağı hedefe bağlamaya çalış (döngü kur).", "Uyarı çıkar, bağ kurulmaz.",
          "Try to link the source back to the target (a loop).", "A warning appears; no link is made."),
        S(f"Projeyi kaydet ({K('save')}), kapat, yeniden aç.", "Bağ korunur; proje raporunda girdinin yanında “← kaynak” yazar.",
          f"Save the project ({K('save')}), close, reopen.", "The link persists; the project report marks the input “← source”."),
        S("Kamada T etiketine sağ tıkla > “Bağı kaldır”.", "Girdi yeniden elle değiştirilebilir, son değer kalır.",
          "Right-click the key's T label > “Remove link”.", "The input is editable again and keeps the last value."),
    ]),
    P("TP-23", ("Denklem çözücü", "Equation solver"),
      ("Denklem takımlarının yazarken çözüldüğünü, birim ve parametrik taramanın çalıştığını doğrulamak.",
       "Verify equation sets solve while typing and units and parametric sweeps work."),
      ("Uygulama açık.", "Application open."), [
        S(f"{K('sec_solver')} ile Denklem çözücüye geç; “x + y = 10” ve “x - y = 2” yaz.", "Sonuç sekmesinde x = 6, y = 4.",
          f"Switch to the equation solver ({K('sec_solver')}); type “x + y = 10” and “x - y = 2”.", "The Solution tab shows x = 6, y = 4."),
        S("Bir satırı bozuk yaz (ör. “x + = 3”).", "Hata satır numarasıyla gösterilir; uygulama çökmez.",
          "Write a broken line (e.g. “x + = 3”).", "The error shows with its line number; no crash."),
        S("Örnekler > “Doğrusal olmayan takım”ı yükle; Değişkenler sekmesinde tahmini değiştir.",
          "Takım çözülür; başka tahminle öteki kök bulunabilir.", "Examples > load “Nonlinear system”; change a guess in Variables.",
          "The set solves; another guess may find the other root."),
        S("Su buharı işlevi kullan: “h = h_PT(1000, 200)”.", "h ≈ 2828 kJ/kg (1 MPa, 200 °C kızgın buhar); birim kendiliğinden gelir.",
          "Use a steam function: “h = h_PT(1000, 200)”.", "h ≈ 2828 kJ/kg (1 MPa, 200 °C superheated); the unit is added automatically."),
        S("Parametrik sekmesinde bir değişkeni 10 adımda tara.", "Tablo ve grafik dolar.", "Sweep a variable in 10 steps in Parametric.",
          "The table and chart fill."),
        S("Projeyi kaydedip yeniden aç.", "Denklemler, tahminler ve tarama ayarları korunur.", "Save and reopen the project.",
          "Equations, guesses and sweep settings persist."),
    ]),
    P("TP-24", ("Matematik bölümü", "Mathematics section"),
      ("İstatistik, sayısal yöntem ve doğrusal cebir hesaplarının tablo girdileriyle çalıştığını doğrulamak.",
       "Verify statistics, numerical and linear algebra calculations work with table inputs."),
      ("Uygulama açık.", "Application open."), [
        S(f"{K('sec_math')} ile Matematik ve Bilgisayar bölümüne geç; Ölçüm serisi ve Chauvenet'i aç.",
          "Ortalama, standart sapma ve atılan aykırı değer gösterilir.",
          f"Switch to Mathematics ({K('sec_math')}); open Measurement series and Chauvenet.", "Mean, standard deviation and the rejected outlier are shown."),
        S("Excel'den iki sütun kopyalayıp tabloya Ctrl+V ile yapıştır.", "Satırlar eklenir, ondalık nokta virgüle çevrilir, sonuçlar güncellenir.",
          "Copy two columns from Excel and paste into the table with Ctrl+V.", "Rows are added, decimal points become commas, results update."),
        S("Doğrusal denklem takımında matrisi değiştir.", "x çözümü ve kalıntı gösterilir; tekil matriste anlaşılır hata.",
          "Change the matrix in Linear system.", "The solution x and residual are shown; a singular matrix gives a clear error."),
        S("Sayısal integralde f(x) alanına “sin(x)” yaz, a = 0, b = pi.", "Sonuç 2'ye çok yakın.",
          "Type “sin(x)” as f(x) in Numerical integral, a = 0, b = pi.", "The result is very close to 2."),
    ]),
    P("TP-25", ("Malzeme kütüphaneleri", "Material libraries"),
      ("Çelik ve demir dışı / plastik kütüphanelerinin değer ve notlarını doğrulamak.",
       "Verify the values and notes of the steel and non-ferrous / plastics libraries."),
      ("Malzeme dersi açık.", "Materials module open."), [
        S("“Alüminyum, bakır, titanyum ve plastik”i aç, EN AW-6082 T6'yı seç.", "R_p0,2 250, R_m 290 MPa; kaynak olarak EN 755-2 yazar.",
          "Open “Aluminium, copper, titanium and plastics”, pick EN AW-6082 T6.", "R_p0.2 250, R_m 290 MPa; the source reads EN 755-2."),
        S("Çizimi incele.", "Solda R_m – yoğunluk (log–log) dağılımı, çelikler gri; sağda σ–ε eğrisi ve σ_em çizgisi.",
          "Inspect the drawing.", "Left: R_m vs density (log–log), steels in grey; right: σ–ε curve and σ_em line."),
        S("PA6'yı seç, emniyet katsayısını 1,5 bırak.", "Uygunlukta sürünme uyarısı (S ≥ 3 önerisi) çıkar.",
          "Pick PA6, keep safety factor 1.5.", "The assessment warns about creep (S ≥ 3 recommended)."),
        S("EN AW-7075'i seç.", "Ergitme kaynağına uygun değil uyarısı çıkar.", "Pick EN AW-7075.", "A not-weldable warning appears."),
        S("Çelik kütüphanesinde C45'i seç.", "Değerler ve notlar önceki sürümle aynı.", "Pick C45 in the steel library.",
          "Values and notes are unchanged from the previous version."),
    ]),
    P("TP-26", ("Büyük proje raporu", "Large project report"),
      ("Çok hesaplı projede raporun donmadan, ilerleme göstererek ve vazgeçilebilir biçimde üretildiğini doğrulamak.",
       "Verify a many-calculation project report runs without freezing, shows progress and can be cancelled."),
      ("En az 20 hesabı olan bir proje açık.", "A project with at least 20 calculations open."), [
        S(f"{K('project_report')} ile proje raporu penceresini aç, “PDF olarak kaydet”.",
          "İlerleme penceresi adımları (3B görünümler, sayfalar, sayfa x / y) gösterir; pencere donmaz.",
          f"Open the project report ({K('project_report')}), “Save as PDF”.",
          "A progress window shows the stages (3D views, pages, page x / y); the window does not freeze."),
        S("Yeniden başlat, yarıda “Vazgeç”e bas.", "İşlem durur, yarım PDF bırakılmaz.", "Start again and press “Cancel” midway.",
          "It stops and no partial PDF is left."),
        S("2B kipteyken 3B görünümü olan bir hesabı (ör. dişli) rapora al.", "3B resim raporda var; ekran 3B'ye geçip titremez.",
          "While in 2D mode, report a calculation with a 3D view (e.g. gears).", "The 3D image is in the report; the screen does not flick to 3D."),
        S("Raporda başlıkları incele.", "Hiçbir başlık sayfa sonunda yalnız kalmaz; içindekiler sayfa numaraları doğru.",
          "Inspect the headings.", "No heading is left alone at a page bottom; contents page numbers are correct."),
    ]),
]


# ------------------------------------------------------------------ hesap doğrulama (CASES'ten)
def _num(x, trb, digits=5):
    from .calc.base import fmt
    return fmt(float(x), trb, digits)


def _pct(tol, trb):
    s = f"{tol * 100:.3g}"
    return ("%" + s.replace(".", ",")) if trb else (s + " %")


def case_step(case, c):
    """Bir doğrulama örneği → adım (TR, EN). c: Calc."""
    from .calc import MODULES
    mname = dict(MODULES).get(c.module, (c.module, c.module))
    v = c.defaults()
    v.update(c.coerce(case.inputs))
    out = []
    for trb in (True, False):
        ins = []
        for i in c.inputs:
            if i.key not in case.inputs or not i.visible(v):
                continue
            nm = i.sym or (i.name[0] if trb else i.name[1])
            if i.choices:
                ins.append(f"{nm} ({i.name[0] if trb else i.name[1]}) = {i.choice_label(v[i.key], trb)}" if i.sym else
                           f"{nm} = {i.choice_label(v[i.key], trb)}")
            elif i.kind != "num":
                ins.append(f"{nm} = {i.full_text(v[i.key], trb)}")
            else:
                ins.append(f"{nm} = {_num(v[i.key], trb, 6)} {i.unit}".rstrip())
        exp = []
        outs = {o.key: o for o in c.outputs}
        for key, want in case.expect.items():
            o = outs.get(key)
            nm = (o.sym or (o.name[0] if trb else o.name[1])) if o else key
            unit = f" {o.unit}" if o and o.unit else ""
            exp.append(f"{nm} = {_num(want, trb)}{unit}")
        tol = _pct(case.tol, trb)
        title = case.title[0] if trb else case.title[1]
        cn, mn = (c.name[0], mname[0]) if trb else (c.name[1], mname[1])
        if trb:
            a = f"“{cn}” hesabını aç ({mn}). Örnek: {title}. Şu girdileri gir: {'; '.join(ins)}; diğerleri varsayılan."
            e = f"{'; '.join(exp)} (± {tol}). Kaynak: {case.source}"
        else:
            a = f"Open “{cn}” ({mn}). Case: {title}. Enter: {'; '.join(ins)}; others at default."
            e = f"{'; '.join(exp)} (± {tol}). Source: {case.source}"
        out.append((a, e))
    return Step((out[0][0], out[1][0]), (out[0][1], out[1][1]))


def calc_procedures():
    """Her ders için bir hesap doğrulama prosedürü (HD-<DERS>), ders sırası calc.MODULES."""
    from . import calc
    procs = []
    for mid, mname in calc.MODULES:
        steps = []
        for c in calc.in_module(mid):
            for k in calc.CASES:
                if k.calc == c.id:
                    steps.append(case_step(k, c))
        if not steps:
            continue
        sec = calc.section_of(mid)
        key = K(f"sec_{sec}")
        sec_name = {"elec": "Elektrik Elektronik", "math": "Matematik ve Bilgisayar"}.get(sec, "Makine")
        sec_en = {"elec": "Electrical & Electronics", "math": "Math & Computing"}.get(sec, "Mechanical")
        procs.append(Procedure(
            f"HD-{mid.upper()}", (f"Hesap doğrulama: {mname[0]}", f"Calculation check: {mname[1]}"),
            (f"{mname[0]} hesaplarının bağımsız kaynaklı örneklerle aynı sonucu verdiğini elle doğrulamak.",
             f"Check by hand that {mname[1].lower()} calculations reproduce independently sourced results."),
            (f"Uygulama açık, {sec_name} bölümü ({key}). Girdiler “Hesapta aç” "
             f"ile ({K('verify')} doğrulama penceresi) ya da elle girilir.",
             f"Application open, {sec_en} section ({key}). Inputs "
             f"are entered by hand or with “Open in calculation” (verification window, {K('verify')})."),
            steps, kind="calc"))
    return procs


def all_procedures():
    """Uygulama prosedürleri + ders başına hesap doğrulama prosedürleri."""
    try:
        return APP + calc_procedures()
    except Exception:                                # noqa: BLE001  hesap modülü yüklenemezse yalnız uygulama
        return list(APP)


def step_key(proc, n):
    """Test kaydında adımın kimliği: 'TP-03/2' (n 1'den)."""
    return f"{proc.id}/{n}"


# ------------------------------------------------------------------ Markdown belge
def _md(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def markdown(procs=None, lang="tr"):
    trb = lang != "en"
    L = (lambda p: p[0]) if trb else (lambda p: p[1])
    procs = all_procedures() if procs is None else procs
    today = datetime.date.today().strftime("%d.%m.%Y" if trb else "%Y-%m-%d")
    n_steps = sum(len(p.steps) for p in procs)
    o = []
    if trb:
        o += ["# temir kapıg — Test prosedürü", "",
              f"Sürüm {__version__} · belge tarihi {today} · {len(procs)} prosedür, {n_steps} adım", "",
              "Bu belge `python -m temirkapig.procedures --md docs/TEST_PROSEDURU.md` ile üretilir; elle düzenlemeyin. "
              "Aynı prosedürler uygulamada Doğrulama penceresinin “Test prosedürleri” sekmesinde adım adım "
              f"işaretlenebilir ({K('verify')}).", "",
              "Kullanım: her adımdaki işlemi yapın, sonucu beklenenle karşılaştırın. *Sonuç* sütununa **G** (geçti), "
              "**K** (kaldı) ya da **A** (atlandı) yazın; kalan adımlarda gözlemi *Not* sütununa yazın.", "",
              "## Test turu", "",
              "| Test eden | Tarih | Sürüm | Bilgisayar / Windows | İmza |", "|---|---|---|---|---|",
              "| | | | | |", "", "## Prosedürler", "", "| Kimlik | Başlık | Adım | Sonuç |", "|---|---|---|---|"]
    else:
        o += ["# temir kapıg — Test procedure", "",
              f"Version {__version__} · generated {today} · {len(procs)} procedures, {n_steps} steps", "",
              "Generated by `python -m temirkapig.procedures --md <file> --lang en`; do not edit by hand. The same "
              f"procedures can be ticked step by step in the app (Verification window, Test procedures, {K('verify')}).", "",
              "Usage: perform each step and compare with the expected result. Write **P** (pass), **F** (fail) or "
              "**S** (skipped) in *Result*; note observations for failures in *Note*.", "",
              "## Test run", "", "| Tester | Date | Version | Computer / Windows | Signature |", "|---|---|---|---|---|",
              "| | | | | |", "", "## Procedures", "", "| ID | Title | Steps | Result |", "|---|---|---|---|"]
    for p in procs:
        o.append(f"| {p.id} | {_md(L(p.title))} | {len(p.steps)} | |")
    for p in procs:
        o += ["", f"## {p.id} · {_md(L(p.title))}", "",
              f"**{'Amaç' if trb else 'Purpose'}:** {L(p.purpose)}  ",
              f"**{'Ön koşul' if trb else 'Precondition'}:** {L(p.pre)}", "",
              ("| # | Yapılacak işlem | Beklenen sonuç | Sonuç | Not |" if trb else
               "| # | Action | Expected result | Result | Note |"), "|---|---|---|---|---|"]
        for n, s in enumerate(p.steps, 1):
            o.append(f"| {n} | {_md(L(s.action))} | {_md(L(s.expect))} | | |")
    if trb:
        o += ["", "## Özet ve onay", "", "| Toplam adım | Geçti | Kaldı | Atlandı |", "|---|---|---|---|", f"| {n_steps} | | | |", "",
              "| | Ad soyad | İmza | Tarih |", "|---|---|---|---|", "| Test eden | | | |", "| Onaylayan | | | |", ""]
    else:
        o += ["", "## Summary and approval", "", "| Total steps | Passed | Failed | Skipped |", "|---|---|---|---|",
              f"| {n_steps} | | | |", "", "| | Name | Signature | Date |", "|---|---|---|---|", "| Tester | | | |",
              "| Approved by | | | |", ""]
    return "\n".join(o)


def check(procs=None):
    """Tutarlılık: kimlikler eşsiz, her prosedürde adım, her adımda iki dilde işlem ve beklenen. Sorun listesi döner."""
    procs = all_procedures() if procs is None else procs
    bad, seen = [], set()
    for p in procs:
        if p.id in seen:
            bad.append(f"{p.id}: yinelenen kimlik")
        seen.add(p.id)
        for nm, pair in (("başlık", p.title), ("amaç", p.purpose), ("ön koşul", p.pre)):
            if len(pair) != 2 or not all(str(x).strip() for x in pair):
                bad.append(f"{p.id}: {nm} boş")
        if not p.steps:
            bad.append(f"{p.id}: adım yok")
        for n, s in enumerate(p.steps, 1):
            for pair in (s.action, s.expect):
                if len(pair) != 2 or not all(str(x).strip() for x in pair):
                    bad.append(f"{p.id}/{n}: boş metin")
    return bad


def main(argv=None):
    import argparse
    import os
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m temirkapig.procedures", description="temir kapıg test prosedürleri")
    ap.add_argument("--md", metavar="DOSYA", help="Markdown belge yaz")
    ap.add_argument("--lang", default="tr", choices=("tr", "en"))
    a = ap.parse_args(argv)
    procs = all_procedures()
    probs = check(procs)
    if probs:
        print("\n".join(probs))
        return 1
    if a.md:
        d = os.path.dirname(os.path.abspath(a.md))
        os.makedirs(d, exist_ok=True)
        with open(a.md, "w", encoding="utf-8", newline="\n") as f:
            f.write(markdown(procs, a.lang))
        print(f"{a.md}: {len(procs)} prosedür, {sum(len(p.steps) for p in procs)} adım")
    else:
        for p in procs:
            print(f"{p.id:14} {len(p.steps):3}  {p.title[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
