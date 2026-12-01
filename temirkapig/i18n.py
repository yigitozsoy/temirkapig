"""Arayüz metinleri: anahtar -> (Türkçe, English). Hesapların metinleri calc/ içinde kendi tanımlarında."""
from .config import prefs

S = {
    "inputs": ("Girdiler", "Inputs"),
    "results": ("Sonuçlar", "Results"),
    "reset": ("Varsayılanlar", "Defaults"),
    "copy": ("Sonuçları kopyala", "Copy results"),
    "copied": ("Kopyalandı", "Copied"),
    "invalid": ("Bu girdilerle hesaplanamıyor", "Can't be calculated with these inputs"),
    "formula": ("formül", "formula"),
    "reset": ("Varsayılanlar", "Defaults"),
    "tab_calc": ("Hesap", "Calculation"),
    "tab_formulas": ("Formüller", "Formulas"),
    "quantity": ("Büyüklük", "Quantity"),
    "value": ("Değer", "Value"),
    "sidebar": ("Kenar çubuğu", "Sidebar"),
    "back": ("Geri", "Back"),
    "forward": ("İleri", "Forward"),
    "view_numbers": ("Numaralar", "Numbers"),
    "view_dims": ("Ölçüler", "Dimensions"),
    "view_axes": ("Eksenler", "Centre lines"),
    "search": ("Hesap ara", "Search calculations"),
    "courses": ("Dersler", "Courses"),
    "n_calcs": ("{n} hesap", "{n} calculations"),
    "n_courses": ("ders", "courses"),
    "zoom": ("Yakınlaştır", "Zoom"),
    "fit": ("Sığdır", "Fit"),
    "hint": ("Tekerlek: yakınlaştır · sürükle: kaydır · çift tık: sığdır",
             "Wheel: zoom · drag: pan · double-click: fit"),
    "si": ("SI birimleri", "SI units"),
    "sec_mech": ("Makine", "Mechanical"),
    "sec_elec": ("Elektrik Elektronik", "Electrical & Electronics"),
    "sec_math": ("Matematik ve Bilgisayar", "Math & Computing"),
    "sec_solver": ("Denklem çözücü", "Equation solver"),
    "mode_3d": ("3B", "3D"),
    "mode_2d": ("Çizim", "Drawing"),
    "section": ("Kesit", "Section"),
    "section_on": ("Kesit: ön yarı kaldırıldı", "Section: front half removed"),
    "explode": ("Patlat", "Explode"),
    "play": ("Oynat", "Play"),
    "v_iso": ("İzometrik", "Isometric"),
    "v_front": ("Önden", "Front"),
    "v_top": ("Üstten", "Top"),
    "v_side": ("Yandan", "Side"),
    "hint3d": ("Sürükle: döndür · sağ tık sürükle: kaydır · tekerlek: yakınlaştır · çift tık: sığdır",
               "Drag: orbit · right-drag: pan · wheel: zoom · double-click: fit"),
    "no_gl": ("3B görünüm için OpenGL 2.1 gerekiyor", "3D view needs OpenGL 2.1"),
    "nothing_selected": ("Parça seçili değil", "Nothing selected"),
    "range": ("aralık {lo} – {hi} {u}", "range {lo} – {hi} {u}"),
    "v_ok": ("Tasarım uygun", "Design adequate"),
    "v_warn": ("Dikkat: {n} konu sınırda", "Caution: {n} item(s) marginal"),
    "v_bad": ("Yetersiz: {n} sorun", "Inadequate: {n} problem(s)"),
    "pinned": ("Sabit", "Pinned"),
    "pin": ("Sonuçları sabitle: girdileri değiştirince karşılaştır", "Pin results to compare after changing inputs"),
    "unpin": ("Sabitlemeyi kaldır", "Unpin"),
    "report": ("Rapor (PDF)…", "Report (PDF)…"),
    "file": ("Dosya", "File"),
    "f_new": ("Yeni proje", "New project"),
    "f_open": ("Aç…", "Open…"),
    "f_save": ("Kaydet", "Save"),
    "f_save_as": ("Farklı kaydet…", "Save as…"),
    "f_recent": ("Son dosyalar", "Recent files"),
    "f_filter": ("temir kapıg projesi (*.tmrkpg)", "temir kapıg project (*.tmrkpg)"),
    "f_ask": ("“{name}” projesindeki değişiklikler kaydedilsin mi?", "Save changes to “{name}”?"),
    "f_write_err": ("Dosya yazılamadı: {err}", "Could not write file: {err}"),
    # bölümler, komut paleti, kısayollar, menüler
    "sec_circuit": ("Devre", "Circuit"),
    "favorites": ("Sık kullanılanlar", "Favourites"),
    "fav_add": ("Sık kullanılanlara ekle", "Add to favourites"),
    "fav_remove": ("Sık kullanılanlardan çıkar", "Remove from favourites"),
    "open": ("Aç", "Open"),
    "expand_all": ("Tümünü aç", "Expand all"),
    "collapse_all": ("Tümünü kapat", "Collapse all"),
    "copy_value": ("Değeri kopyala", "Copy value"),
    "copy_line": ("“{s}” biçiminde kopyala", "Copy as “{s}”"),
    "copy_formula": ("Formülü kopyala", "Copy formula"),
    "copied_x": ("Kopyalandı: {x}", "Copied: {x}"),
    "copy_image": ("Görüntüyü kopyala", "Copy image"),
    "save_png": ("PNG olarak kaydet…", "Save as PNG…"),
    "image_copied": ("Görüntü panoya kopyalandı", "Image copied to clipboard"),
    "st_hint": ("Ctrl+K komut · F1 kısayollar", "Ctrl+K commands · F1 shortcuts"),
    "pal_hint": ("Hesap, parça ya da komut ara…", "Search calculations, parts or commands…"),
    "theme_light": ("Açık temaya geç", "Switch to light theme"),
    "theme_dark": ("Koyu temaya geç", "Switch to dark theme"),
    "lang_to_en": ("Dili İngilizce yap (English)", "Switch to English"),
    "lang_to_tr": ("Türkçeye geç", "Switch to Turkish (Türkçe)"),
    "go_3d": ("3B görünüm", "3D view"),
    "go_2d": ("Çizim görünümü (2B)", "Drawing view (2D)"),
    "reset_inputs": ("Girdileri varsayılana döndür", "Reset inputs to defaults"),
    "m_project_report": ("Proje raporu (PDF)…", "Project report (PDF)…"),
    "m_csv": ("CSV olarak dışa aktar…", "Export CSV…"),
    "m_verify": ("Doğrulama ve test prosedürleri…", "Verification and test procedures…"),
    "m_procedures": ("Test prosedürleri…", "Test procedures…"),
    "m_shortcuts": ("Kısayollar", "Keyboard shortcuts"),
    "m_palette": ("Komut paleti", "Command palette"),
    "range_clamped": ("Aralık {lo} – {hi} {u}: sınır değer alındı", "Range {lo} – {hi} {u}: clamped to the limit"),
    "part": ("parça", "part"),
    "view_dir": ("Bakış yönü", "View direction"),
    "saved_x": ("Kaydedildi: {x}", "Saved: {x}"),
}


def is_tr():
    return prefs.get("language", "tr") != "en"


def t(key, **kw):
    v = S.get(key)
    s = (v[0] if is_tr() else v[1]) if v else key
    return s.format(**kw) if kw else s


def tr(pair):
    """(Türkçe, English) ikilisinden geçerli dildekini seçer."""
    if isinstance(pair, (tuple, list)):
        return pair[0] if is_tr() or len(pair) < 2 else pair[1]
    return pair
