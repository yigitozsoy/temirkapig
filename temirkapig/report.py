"""Hesap raporu (PDF) ve sonuç tablosu (CSV).

Rapor bir mühendislik bürosunun onaya verebileceği biçimdedir: başlık bloğu (proje, müşteri, belge no, revizyon,
hazırlayan / kontrol eden / onaylayan, firma logosu), amaç, yöntem ve standartlar, varsayımlar, bölümlü girdi ve
sonuç tabloları, teknik çizim, formüller, uygunluk değerlendirmesi, sabitlenmiş karşılaştırma, imza bloğu ve yasal not.
Proje raporu birden çok hesabı kapak + içindekiler (sayfa numaralı) + özet ile tek PDF'te toplar.

Sayfalar elle çizilir: QTextDocument içerik alanı boyunda sayfalanır, her sayfa QPainter ile (doc.drawContents, sayfa
kaydırarak) çizilir, üst bilgi / alt bilgi ("Sayfa x / y") ayrıca eklenir. 2B çizim PDF'e vektör olarak, baskı
renkleriyle girer (QTextObjectInterface: belge içinde nesne, diagrams.DIAGRAMS işleviyle doğrudan çizilir); 2B çizimi
olmayan hesapta 3B görüntü (açık temayla yeniden çizilmiş kare) resim olarak girer.

Rapor dili arayüz dilinden bağımsızdır (lang="tr" | "en"); metinler bu dosyada (TR, EN) ikilisi olarak durur.

Dışa açık işlevler:
  export(win, project=False)   rapor penceresi (report_ui.ReportDialog); kaydedilen yol ya da None
  write_pdf(path, win, cids=None, opts=None, meta=None, lang=None)   seçeneksiz: açık hesabın raporu
  write_csv(path, win, cids=None, lang=None)                         Türkçe Excel'e uygun (; ayraç, ondalık virgül)
  project_calcs(win)            girdisi olan hesaplar (proje raporu için)
  Report(...).page_images(dpi)  önizleme sayfaları
"""
import csv
import datetime
import html
import math
import os
from contextlib import contextmanager

from PyQt6.QtCore import QMarginsF, QObject, QPointF, QRectF, QSizeF, Qt, QUrl
from PyQt6.QtGui import (QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen,
                         QTextCharFormat, QTextCursor, QTextDocument, QTextFormat, QTextObjectInterface, QTransform)

from . import __version__, diagrams, links, overlay, project, units
from . import calc as calcs
from .calc import checks, groups
from .calc.base import CalcError, fmt, formula_html
from .config import prefs

# ------------------------------------------------------------------ sayfa
PAGE_W, PAGE_H = 210.0, 297.0                       # A4, mm
M_LEFT, M_RIGHT, M_TOP, M_BOTTOM = 20.0, 15.0, 26.0, 20.0
HEAD_Y, FOOT_Y = 19.5, PAGE_H - 13.0                # üst bilgi çizgisi, alt bilgi çizgisi
RES = 300                                           # PDF çözünürlüğü (dpi)

OPTS = {"checks": True, "drawing": True, "view3d": False, "formulas": True, "refs": True, "sign": True}
META_KEYS = ("title", "company", "project", "client", "doc_no", "rev", "prepared", "checked", "approved", "date",
             "logo", "scope")

LEVEL_MARK = {checks.OK: "✓", checks.WARN: "!", checks.BAD: "✗"}
LEVEL_COLOR = {checks.OK: "#2f8f52", checks.WARN: "#b9770e", checks.BAD: "#cc3b37"}
LEVEL_TINT = {checks.OK: "#eaf4ed", checks.WARN: "#fbf2e2", checks.BAD: "#f9e5e4"}

# baskı renkleri: diagrams.Ctx için (theme.canvas_colors ile aynı anahtarlar)
PRINT_COLORS = {
    "bg": "#ffffff", "bg2": "#f0f0f0", "fill": "#f4f4f4", "line": "#2b2b2b", "faint": "#8c8c8c", "dim": "#3a3a3a",
    "ink": "#000000", "hl": "#000000", "hl_fill": "#e2e2e2", "hl_fg": "#ffffff",
}

class Cancelled(Exception):
    """Kullanıcı ilerleme penceresinde vazgeçti (progress çağrısı yükseltir)."""


T_STEP = {
    "3d": ("3B görünümler alınıyor", "Capturing 3D views"),
    "layout": ("Sayfalar diziliyor", "Laying out pages"),
    "toc": ("İçindekiler sayfa numaraları", "Table of contents page numbers"),
    "paint": ("Sayfa {} / {} yazılıyor", "Writing page {} / {}"),
}

T = {
    "report": ("Hesap Raporu", "Calculation Report"),
    "project_report": ("Proje Hesap Raporu", "Project Calculation Report"),
    "company": ("Firma", "Company"), "project": ("Proje", "Project"), "client": ("Müşteri", "Client"),
    "doc_no": ("Belge no", "Document no."), "rev": ("Revizyon", "Revision"), "date": ("Tarih", "Date"),
    "calc": ("Hesap", "Calculation"), "code": ("Hesap kodu", "Calculation code"),
    "prepared": ("Hazırlayan", "Prepared by"), "checked": ("Kontrol eden", "Checked by"),
    "approved": ("Onaylayan", "Approved by"),
    "name": ("Ad Soyad", "Name"), "signature": ("İmza", "Signature"),
    "page": ("Sayfa {} / {}", "Page {} of {}"),
    "purpose": ("Amaç ve kapsam", "Purpose and scope"),
    "scope": ("Açıklama / kapsam", "Description / scope"),
    "method": ("Yöntem ve standartlar", "Method and standards"),
    "method_none": ("Ders kitabı yöntemleri (Akkurt, Shigley, Roloff/Matek).",
                    "Textbook methods (Akkurt, Shigley, Roloff/Matek)."),
    "assume": ("Varsayımlar", "Assumptions"),
    "inputs": ("Girdiler", "Inputs"), "results": ("Sonuçlar", "Results"), "formulas": ("Formüller", "Formulas"),
    "figure": ("Şema", "Diagram"), "view3d": ("3B görünüm", "3D view"),
    "check": ("Uygunluk değerlendirmesi", "Design assessment"),
    "sign": ("Onay", "Approval"),
    "sym": ("Sembol", "Symbol"), "qty": ("Büyüklük", "Quantity"), "value": ("Değer", "Value"),
    "unit": ("Birim", "Unit"), "formula": ("Formül", "Formula"), "result": ("Sonuç", "Result"),
    "pinned": ("Sabit", "Pinned"), "now": ("Şimdi", "Current"), "delta": ("Fark", "Change"),
    "compare_note": ("Karşılaştırma: “Sabit” sütunu sabitlenmiş girdilerle hesaplanan önceki durumdur.",
                     "Comparison: the “Pinned” column is the earlier state computed from the pinned inputs."),
    "no": ("No", "No."), "item": ("Konu", "Item"),
    "fig_cap": ("Şekil {}: {} (balon numaraları aşağıdaki listeyle eşleşir)",
                "Figure {}: {} (balloon numbers refer to the list below)"),
    "fig_cap3d": ("Şekil {}: {}, 3B görünüm", "Figure {}: {}, 3D view"),
    "contents": ("İçindekiler", "Contents"), "summary": ("Özet", "Summary"),
    "verdict": ("Genel değerlendirme", "Overall assessment"),
    "v_ok": ("Tasarım uygun", "Design adequate"), "v_warn": ("Dikkat: sınırda konular var", "Caution: marginal items"),
    "v_bad": ("Yetersiz", "Inadequate"), "v_none": ("Denetim tanımlı değil", "No checks defined"),
    "v_err": ("Hesaplanamadı", "Not computed"),
    "counts": ("{} uygun · {} dikkat · {} yetersiz", "{} adequate · {} caution · {} inadequate"),
    "no_checks": ("Bu hesap için tanımlı uygunluk denetimi yok; sonuçları ilgili standartla değerlendirin.",
                  "No checks are defined for this calculation; assess the results against the relevant standard."),
    "invalid": ("Bu girdilerle hesaplanamıyor", "Can't be calculated with these inputs"),
    "error": ("Hesap hatası", "Calculation error"),
    "legal": ("Bu rapor temir kapıg {} ile hazırlanmıştır. Değerler ders kitabı yöntemleri ve belirtilen standartlarla "
              "hesaplanmıştır ve yön göstericidir; imalattan ya da uygulamadan önce ilgili standartla ve yetkili "
              "mühendisçe doğrulanmalıdır. Girdilerin doğruluğu hazırlayanın sorumluluğundadır.",
              "This report was prepared with temir kapıg {}. Values follow textbook methods and the standards cited and "
              "are indicative; verify them against the relevant standard and by a responsible engineer before "
              "manufacture or construction. The preparer is responsible for the correctness of the inputs."),
    "chapter_of": ("Hesap {}", "Calculation {}"),
}

ASSUME = (
    ("Girdi değerleri “Girdiler” tablosundaki gibi alınmıştır; birimler tabloda gösterildiği gibidir.",
     "Input values are as listed in the “Inputs” table, in the units shown."),
    ("Yöntem ve katsayılar “Yöntem ve standartlar” bölümündeki kaynaklara dayanır; malzeme özellikleri ve yükler, "
     "aksi belirtilmedikçe nominal değerlerdir.",
     "Method and coefficients follow the sources in “Method and standards”; material properties and loads are "
     "nominal unless stated otherwise."),
    ("Sonuçlar 4 anlamlı basamağa yuvarlanmıştır.", "Results are rounded to 4 significant digits."),
    ("Uygunluk değerlendirmesi ders kitabı ve standartlardaki yaygın sınır değerlere göredir; projeye özgü şartname "
     "daha sıkı sınır koyabilir.",
     "The assessment uses common limits from textbooks and standards; a project specification may be stricter."),
)

OBJ_TYPE = QTextFormat.ObjectTypes.UserObject + 7
OBJ_PROP = QTextFormat.Property.UserProperty + 7


# ------------------------------------------------------------------ yardımcılar
def _esc(s):
    return html.escape(str(s), quote=False)


def _sym(s):
    if not s:
        return ""
    if "_" not in s:
        return _esc(s)
    a, b = s.split("_", 1)
    return f"{_esc(a)}<sub>{_esc(b)}</sub>"


def _code(c):
    try:
        from .window import code
        return code(c)
    except Exception:       # noqa: BLE001  (pencere modülü yüklenemezse sıra numarası)
        items = calcs.in_module(c.module)
        return f"{c.module[:2].upper()}-{items.index(c) + 1:02d}"


def _today(lang):
    d = datetime.date.today()
    return d.strftime("%d.%m.%Y") if lang == "tr" else d.isoformat()


def default_meta():
    """prefs'teki "report_meta" (tarih hariç hatırlanır)."""
    m = dict(prefs.get("report_meta") or {})
    return {k: str(m.get(k) or "") for k in META_KEYS}


def project_calcs(win):
    """Proje raporuna girebilecek hesaplar: girdisi kaydedilmiş olanlar + açık hesap, ağaç sırasıyla."""
    have = set((prefs.get("inputs") or {}).keys())
    cur = getattr(win, "cur", None)
    if cur is not None:
        have.add(cur.id)
    return [c.id for c in calcs.CALCS if c.id in have]


@contextmanager
def _print_theme():
    """3B kareyi açık temayla (beyaz zemin, gri vurgu) çizmek için tercihleri geçici değiştirir (diske yazılmaz)."""
    keys = {"theme": "white", "accent": "gray"}
    miss = object()
    old = {k: prefs.data.get(k, miss) for k in keys}
    prefs.data.update(keys)
    try:
        yield
    finally:
        for k, v in old.items():
            if v is miss:
                prefs.data.pop(k, None)
            else:
                prefs.data[k] = v


def _differs(i, a, b):
    """Sabitlenen girdi şimdikinden farklı mı (sayıda 1e-12 toleransla)."""
    if i.kind == "num":
        try:
            return abs(float(a or 0) - float(b or 0)) > 1e-12
        except (TypeError, ValueError):
            return True
    return a != b


# ------------------------------------------------------------------ hesap sayfası verisi
class Sheet:
    """Bir hesabın rapordaki verisi: girdiler, sonuç, hata, denetimler, sabitlenen karşılaştırma, 3B resim."""

    def __init__(self, c, values, pin=None, linked=None):
        self.c = c
        self.linked = linked or {}
        self.v = c.defaults()
        self.v.update(c.coerce(values))
        self.r, self.err = {}, None
        try:
            self.r = c.run(self.v) or {}
        except CalcError as e:
            self.err = e.pair
        except (ValueError, ZeroDivisionError, OverflowError, KeyError, TypeError):
            self.err = T["invalid"]
        self.notes = checks.run(c, self.v, self.r) if not self.err else []
        self.pin, self.ref = None, None
        if pin:
            try:
                self.ref = c.run(pin)
                self.pin = c.defaults()
                self.pin.update(c.coerce(pin))
            except Exception:       # noqa: BLE001
                self.pin, self.ref = None, None
        self.img3d = None

    @property
    def has2d(self):
        return self.c.id in diagrams.DIAGRAMS

    @property
    def level(self):
        if self.err:
            return None
        return checks.worst(self.notes)


def _sheets(win, cids):
    cur = getattr(win, "cur", None)
    saved = prefs.get("inputs") or {}
    pins = getattr(win, "pins", None) or {}
    out = []
    for cid in cids:
        c = calcs.BY_ID.get(cid)
        if c is None:
            continue
        lk = getattr(win, "links", None) or {}
        if cur is not None and cur.id == cid:
            vals, st = getattr(win, "values", None), getattr(win, "link_state", None) or {}
        elif lk.get(cid):
            vals, _r, st = links.solve(cid, saved, lk)          # bağlı girdiler kaynaktan
        else:
            vals, st = saved.get(cid), {}
        out.append(Sheet(c, vals or {}, pins.get(cid), st))
    return out


# ------------------------------------------------------------------ 3B görüntü
def _need_3d(sh, opts):
    from . import scene3d
    if not opts.get("drawing", True) or sh.err or not scene3d.has(sh.c.id):
        return False
    return not sh.has2d or opts.get("view3d", False)


def _render3d(win, sh, lang):
    """Ana penceredeki 3B görünümle (açık temada) karenin resmi; alınamazsa None."""
    from . import scene3d
    viewer = getattr(win, "viewer", None)
    gl = getattr(viewer, "gl", None) if viewer is not None else None
    if gl is None or not hasattr(gl, "image") or getattr(gl, "_gl", None) is None:
        return None                         # GL bağlamı hiç kurulmadı (3B görünüm hiç gösterilmedi)
    cur = getattr(win, "cur", None)
    current = cur is not None and cur.id == sh.c.id
    keep = (gl.scene, gl.yaw, gl.pitch, gl.pan, gl.zoomf, gl.sel, gl.hover)
    try:
        scene = scene3d.build(sh.c, dict(sh.v), sh.r, lang == "tr")
        if scene is None:
            return None
        gl.set_scene(scene, calc_changed=not current)       # açık hesapta kullanıcının bakışı korunur
        gl.sel, gl.hover = None, None
        with _print_theme():
            img = gl.image(2)
        return None if img is None or img.isNull() else img
    except Exception:       # noqa: BLE001
        return None
    finally:
        try:
            gl.set_scene(keep[0], calc_changed=False)
            gl.yaw, gl.pitch, gl.pan, gl.zoomf, gl.sel, gl.hover = keep[1:]
            gl.zoomed.emit(gl.zoomf)
            gl.update()
        except Exception:       # noqa: BLE001
            pass


def _trim(img, pad=0.04):
    """Resmin zemin renginde kalan kenarlarını kırpar (3B karede parça ortada küçük kalmasın)."""
    try:
        import numpy as np
        im = img.convertToFormat(QImage.Format.Format_RGB32)
        ptr = im.constBits()
        ptr.setsize(im.sizeInBytes())
        a = np.frombuffer(ptr, np.uint32).reshape(im.height(), im.bytesPerLine() // 4)[:, :im.width()]
        bg = a[0, 0]
        diff = (np.abs((a >> 16 & 255).astype(int) - int(bg >> 16 & 255)) + np.abs((a >> 8 & 255).astype(int) - int(bg >> 8 & 255))
                + np.abs((a & 255).astype(int) - int(bg & 255))) > 24
        ys, xs = np.nonzero(diff)
        if not len(xs):
            return img
        m = int(pad * max(im.width(), im.height()))
        x0, x1 = max(0, xs.min() - m), min(im.width(), xs.max() + m)
        y0, y1 = max(0, ys.min() - m), min(im.height(), ys.max() + m)
        return im.copy(int(x0), int(y0), int(x1 - x0), int(y1 - y0))
    except Exception:       # noqa: BLE001
        return img


def prepare_3d(win, sheets, opts, lang):
    """Gereken 3B resimleri alır. Bağlam bir kez kurulduysa görünüm gizliyken de ekran dışı çizilir; hiç kurulmadıysa
    (oturumda 3B hiç açılmadı) 3B görünüm kurulsun diye geçici olarak gösterilir."""
    need = [sh for sh in sheets if _need_3d(sh, opts)]
    if not need or getattr(win, "viewer", None) is None:
        return
    views = getattr(win, "views", None)
    gl = getattr(win.viewer, "gl", None)
    old = None
    try:
        if views is not None and views.currentIndex() != 0 and getattr(gl, "_gl", None) is None:
            from PyQt6.QtWidgets import QApplication
            old = views.currentIndex()
            views.setCurrentIndex(0)
            for _ in range(4):
                QApplication.processEvents()
        for sh in need:
            img = _render3d(win, sh, lang)
            sh.img3d = _trim(img) if img is not None else None
    finally:
        if old is not None:
            views.setCurrentIndex(old)


# ------------------------------------------------------------------ 2B çizim (vektör)
class _PrintCtx(diagrams.Ctx):
    """Baskı: çizgi kalınlıkları ekranın ~0,2–0,35 mm karşılığı (kalemler cosmetic, aygıt pikseli)."""

    def __init__(self, *a, wk=1.0, **kw):
        super().__init__(*a, **kw)
        self.wk = wk

    def pen(self, kind="line", key=None, w=None):
        pn = super().pen(kind, key, w)
        pn.setWidthF(pn.widthF() * self.wk)
        return pn

    def text(self, x, y, s, key=None, align="c", size=10.0, color="dim", bold=False, valign="c"):
        """Ctx.text ile aynı; yazı ölçüleri ekranın değil çizilen aygıtın (PDF, 300 dpi) çözünürlüğünde."""
        p = self.p
        p.save()
        pt = p.transform().map(QPointF(x, y))
        p.resetTransform()
        f = QFont(diagrams.TECH_FONT)
        f.setPointSizeF(size)
        f.setBold(bold)
        fs = QFont(f)
        fs.setPointSizeF(size * 0.72)
        runs = diagrams._runs(s)
        dev = p.device()
        fm, fms = QFontMetricsF(f, dev), QFontMetricsF(fs, dev)
        width = sum((fms if sub else fm).horizontalAdvance(t) for t, sub in runs)
        x0 = pt.x() - {"c": width / 2, "l": 0, "r": width}[align]
        yb = pt.y() + {"c": fm.capHeight() / 2, "t": fm.capHeight(), "b": 0}[valign]
        self.texts.append((QRectF(x0, yb - fm.capHeight(), width, fm.capHeight() * 1.35), key))
        p.setPen(self.col["hl"] if key is not None and self.on(key) else self.col[color])
        for t, sub in runs:
            p.setFont(fs if sub else f)
            p.drawText(QPointF(x0, yb + (fm.capHeight() * 0.35 if sub else 0)), t)
            x0 += (fms if sub else fm).horizontalAdvance(t)
        p.restore()


def draw_diagram(p, rect, c, v, r, is_tr=True, dpi=RES, numbers=True):
    """Hesabın 2B çizimi rect içine (aygıt pikseli), baskı renkleriyle; numaralı balonlar dahil."""
    if c.id not in diagrams.DIAGRAMS:
        return
    mm = dpi / 25.4
    cols = {k: QColor(x) for k, x in PRINT_COLORS.items()}
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setClipRect(rect)
    p.fillRect(rect, cols["bg"])
    base = p.transform()
    s = min(rect.width() / diagrams.W, rect.height() / diagrams.H) * 0.97
    xf = QTransform(s, 0, 0, s, rect.center().x() - diagrams.W / 2 * s, rect.center().y() - diagrams.H / 2 * s)
    p.setTransform(xf, True)
    fn, keys = diagrams.DIAGRAMS[c.id]
    ctx = _PrintCtx(p, c, dict(v), r, None, {"numbers": True, "dims": True, "axes": True}, cols, is_tr,
                    wk=0.30 * mm / 1.4)
    try:
        fn(ctx)
    except (ValueError, ZeroDivisionError, OverflowError, KeyError, TypeError, IndexError):
        pass
    p.setTransform(base)
    if numbers:
        inv = base.inverted()[0]                     # yazı kutuları aygıt koordinatında, balonlar base içinde
        items = [(key, xf.map(ctx.parts[key][0]), xf.map(ctx.parts[key][1])) for key in keys if key in ctx.parts]
        placed = overlay.place_bubbles(items, [(inv.mapRect(r), k) for r, k in ctx.texts], 2.2 * mm, QRectF(rect))
        for n, key in enumerate(keys, 1):
            if key in ctx.parts:
                _bubble(p, n, xf.map(ctx.parts[key][0]), placed[key], mm, cols)
    p.restore()


def _bubble(p, n, a, b, mm, cols):
    rad = 2.2 * mm
    d = a - b
    ln = math.hypot(d.x(), d.y()) or 1
    pen = QPen(cols["ink"], 0.18 * mm)
    p.setPen(pen)
    if ln > rad:
        p.drawLine(b + d * (rad / ln), a)
    p.setBrush(cols["ink"])
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(a, 0.35 * mm, 0.35 * mm)
    p.setBrush(cols["bg"])
    p.setPen(QPen(cols["ink"], 0.22 * mm))
    p.drawEllipse(b, rad, rad)
    f = QFont("Segoe UI")
    f.setPointSizeF(6.8 if n < 10 else 6.0)
    f.setBold(True)
    p.setFont(f)
    p.setPen(cols["ink"])
    p.drawText(QRectF(b.x() - rad, b.y() - rad, 2 * rad, 2 * rad), Qt.AlignmentFlag.AlignCenter, str(n))


class _Figures(QObject, QTextObjectInterface):
    """Belgedeki çizim nesneleri: yer tutucu karakter, çizilirken diagrams işleviyle vektör çizim."""

    def __init__(self, size, dpi, lang):
        super().__init__()
        self.size, self.dpi, self.lang = size, dpi, lang
        self.items = {}

    def intrinsicSize(self, doc, pos, f):
        return self.size

    def drawObject(self, p, rect, doc, pos, f):
        sh = self.items.get(int(f.property(OBJ_PROP) or 0))
        if sh is None:
            return
        draw_diagram(p, rect, sh.c, sh.v, sh.r, self.lang == "tr", self.dpi)
        p.save()
        p.setPen(QPen(QColor("#9a9a9a"), 0.15 * self.dpi / 25.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(rect)
        p.restore()


# ------------------------------------------------------------------ rapor
class Report:
    """win: ana pencere (ya da cur / values / pins / file / note / viewer taşıyan benzeri).
    cids None ise açık hesabın tek raporu; liste verilirse proje raporu (project=True da proje biçimini zorlar)."""

    def __init__(self, win, cids=None, opts=None, meta=None, lang=None, project_mode=None, prepare=True, progress=None):
        self.win = win
        self.progress = progress          # progress(metin ya da (TR, EN) ya da None): ilerleme / olay döngüsü
        self.lang = lang if lang in ("tr", "en") else ("en" if prefs.get("language", "tr") == "en" else "tr")
        self.opts = dict(OPTS)
        self.opts.update(opts or {})
        m = default_meta() if meta is None else {k: str((meta or {}).get(k) or "") for k in META_KEYS}
        if not m["project"] and getattr(win, "file", None):
            m["project"] = project.title(win.file) or ""
        if not m["scope"]:
            m["scope"] = str(getattr(win, "note", "") or "")
        if not m["date"]:
            m["date"] = _today(self.lang)
        self.meta = m
        if cids is None:
            cur = getattr(win, "cur", None)
            cids = [cur.id] if cur is not None else []
        self.project = bool(project_mode) if project_mode is not None else len(cids) > 1
        self.sheets = _sheets(win, cids)
        if prepare and win is not None:
            if any(_need_3d(sh, self.opts) for sh in self.sheets):
                self._step(T_STEP["3d"])
            prepare_3d(win, self.sheets, self.opts, self.lang)
        self.logo = None
        if m["logo"] and os.path.isfile(m["logo"]):
            img = QImage(m["logo"])
            self.logo = None if img.isNull() else img
        self.doc = None
        self.chapter_pages = []

    # -- dil
    def t(self, key, *a):
        s = T[key][0 if self.lang == "tr" else 1]
        return s.format(*a) if a else s

    def tr(self, pair):
        if isinstance(pair, (tuple, list)):
            return pair[0] if self.lang == "tr" or len(pair) < 2 else pair[1]
        return "" if pair is None else str(pair)

    @property
    def is_tr(self):
        return self.lang == "tr"

    @property
    def title(self):
        return self.meta["title"] or self.t("project_report" if self.project else "report")

    # -- ölçüler (aygıt pikseli)
    def _px(self, mm):
        return mm * self.dpi / 25.4

    def _cpx(self, css_px):
        """CSS piksel: Qt bunu aygıtta 1/96 inç sayar (çözünürlükten bağımsız); kesirli değerler yuvarlanır."""
        return max(1, round(css_px))

    @property
    def content(self):
        return QSizeF(self._px(PAGE_W - M_LEFT - M_RIGHT), self._px(PAGE_H - M_TOP - M_BOTTOM))

    # ------------------------------------------------------------------ HTML
    def _css(self):
        q = self._cpx
        return f"""
body {{ font-family: 'Segoe UI'; font-size: 9pt; color: #1a1a1a; }}
h1 {{ font-size: 14pt; font-weight: 600; margin-top: 0px; margin-bottom: {q(6)}px; }}
h2 {{ font-size: 10.5pt; font-weight: 600; margin-top: {q(14)}px; margin-bottom: {q(5)}px; }}
p {{ margin-top: {q(2)}px; margin-bottom: {q(4)}px; }}
.small {{ color: #6a6a6a; font-size: 7.5pt; }}
.muted {{ color: #6a6a6a; }}
.cap {{ color: #4a4a4a; font-size: 8pt; }}
table.t {{ border-collapse: collapse; }}
table.t td {{ padding: {q(2.5)}px {q(5)}px; border-bottom: {q(1)}px solid #dcdcdc; }}
td.h {{ font-weight: 600; color: #505050; font-size: 7.5pt; border-bottom: {q(1.5)}px solid #8a8a8a; }}
td.g {{ font-weight: 600; color: #1a1a1a; font-size: 8pt; padding-top: {q(7)}px; background-color: #f3f3f3; }}
td.s {{ font-family: 'Cambria'; color: #404040; }}
td.v {{ text-align: right; font-weight: 600; }}
td.r {{ text-align: right; color: #6a6a6a; }}
td.u {{ color: #6a6a6a; }}
td.f {{ font-family: 'Cambria'; font-size: 9.5pt; }}
td.mk {{ font-family: 'Segoe UI Symbol'; font-weight: 700; text-align: center; }}
td.k {{ color: #5a5a5a; font-size: 7.5pt; background-color: #f5f5f5; }}
td.big {{ font-size: 15pt; font-weight: 600; }}
td.sig {{ height: {q(46)}px; }}
"""

    def _section(self, num, key_or_text):
        txt = self.t(key_or_text) if key_or_text in T else key_or_text
        return f"<h2>{num} {_esc(txt)}</h2>"

    def _tb(self):
        return (f"<table width='100%' border='1' cellspacing='0' cellpadding='{self._cpx(4)}' "
                "style='border-collapse: collapse; border-color: #8a8a8a; border-style: solid'>")

    def _field_rows(self, pairs):
        rows = []
        for i in range(0, len(pairs), 2):
            cells = []
            for k, val in pairs[i:i + 2]:
                cells.append(f"<td class='k' width='16%'>{_esc(self.t(k))}</td><td width='34%'>{_esc(val) or '&nbsp;'}</td>")
            if len(cells) == 1:
                cells.append("<td class='k'>&nbsp;</td><td>&nbsp;</td>")
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return "".join(rows)

    def _people(self, sign=False):
        m = self.meta
        roles = ("prepared", "checked", "approved")
        h = (f"{self._tb()}<tr><td class='k' width='16%'>&nbsp;</td>"
             + "".join(f"<td class='k' width='28%'>{_esc(self.t(r))}</td>" for r in roles) + "</tr>")
        h += (f"<tr><td class='k'>{_esc(self.t('name'))}</td>"
              + "".join(f"<td>{_esc(m[r]) or '&nbsp;'}</td>" for r in roles) + "</tr>")
        if sign:
            h += (f"<tr><td class='k'>{_esc(self.t('date'))}</td>"
                  + "".join(f"<td>{_esc(m['date']) if r == 'prepared' else '&nbsp;'}</td>" for r in roles) + "</tr>")
            h += (f"<tr><td class='k sig'>{_esc(self.t('signature'))}</td>"
                  + "".join("<td class='sig'>&nbsp;<br>&nbsp;<br>&nbsp;</td>" for _ in roles) + "</tr>")
        return h + "</table>"

    def _title_block(self, sh=None):
        m = self.meta
        logo = (f"<img src='tk://logo' height='{round(14 * 96 / 25.4)}'>" if self.logo is not None else "&nbsp;")
        sub = ""
        if sh is not None:
            sub = f"<br><span style='font-size:10pt; font-weight:400'>{_esc(self.tr(sh.c.name))} · {_esc(_code(sh.c))}</span>"
        comp = f"<br><span class='small'>{_esc(m['company'])}</span>" if m["company"] else ""
        h = [f"{self._tb()}<tr><td width='22%' align='center' valign='middle'>{logo}{comp}</td>"
             f"<td class='big' colspan='3' valign='middle'>{_esc(self.title)}{sub}</td></tr>"]
        pairs = [("project", m["project"]), ("doc_no", m["doc_no"]), ("client", m["client"]), ("rev", m["rev"])]
        if sh is not None:
            pairs += [("calc", self.tr(sh.c.name)), ("date", m["date"])]
        else:
            pairs += [("date", m["date"])]
        h.append(self._field_rows(pairs))
        h.append("</table>")
        h.append(f"<p style='margin-top:{self._cpx(4)}px'></p>")
        h.append(self._people())
        return "".join(h)

    def _verdict_box(self, sheets):
        notes = [n for sh in sheets for n in sh.notes]
        if any(sh.err for sh in sheets):
            lvl = checks.BAD
            title = self.t("v_err")
        elif not notes:
            return ""
        else:
            lvl = checks.worst(notes)
            title = self.t(("v_ok", "v_warn", "v_bad")[lvl])
        cnt = [sum(1 for lv, _ in notes if lv == x) for x in (checks.OK, checks.WARN, checks.BAD)]
        return (f"<table width='100%' cellspacing='0' cellpadding='{self._cpx(6)}' style='margin-top:{self._cpx(8)}px'>"
                f"<tr><td width='4' style='padding: 0px; background-color:{LEVEL_COLOR[lvl]}'></td>"
                f"<td style='background-color:{LEVEL_TINT[lvl]}'><span class='muted'>{_esc(self.t('verdict'))}:</span> "
                f"<b style='color:{LEVEL_COLOR[lvl]}'>{_esc(title)}</b>"
                f"<span class='muted'>&nbsp;&nbsp;·&nbsp;&nbsp;{_esc(self.t('counts', *cnt))}</span></td></tr></table>")

    # -- bir hesabın bölümleri
    def _chapter(self, sh, pre, figno):
        c, r, trb = sh.c, sh.r, self.is_tr
        out, n = [], [0]

        def sec(key):
            n[0] += 1
            return self._section(f"{pre}{n[0]}{'' if pre else '.'}", key)

        # amaç
        out.append(sec("purpose"))
        out.append(f"<p>{formula_html(self.tr(c.desc))}</p>")
        if self.meta["scope"] and not self.project:
            out.append(f"<p><span class='muted'>{_esc(self.t('scope'))}:</span> "
                       f"{_esc(self.meta['scope']).replace(chr(10), '<br>')}</p>")
        if sh.err:
            out.append(f"<p style='color:{LEVEL_COLOR[checks.BAD]}'><b>{_esc(self.t('error'))}: "
                       f"{_esc(self.tr(sh.err))}</b></p>")
        # yöntem
        if self.opts.get("refs", True):
            out.append(sec("method"))
            if c.refs:
                out.append("<table class='t' width='100%'>" + "".join(
                    f"<tr><td width='6%' class='muted'>[{i}]</td><td>{_esc(self.tr(x))}</td></tr>"
                    for i, x in enumerate(c.refs, 1)) + "</table>")
            else:
                out.append(f"<p>{_esc(self.t('method_none'))}</p>")
        # varsayımlar
        out.append(sec("assume"))
        items = [self.tr(a) for a in (getattr(c, "assumptions", None) or ())] + [self.tr(a) for a in ASSUME]
        out.append("<ul style='margin-top:0px'>" + "".join(f"<li>{_esc(x)}</li>" for x in items) + "</ul>")
        # girdiler
        out.append(sec("inputs"))
        out.append(self._inputs_table(sh))
        # çizim
        if self.opts.get("drawing", True) and not sh.err:
            if sh.has2d:
                figno[0] += 1
                out.append(sec("figure"))
                out.append(f"<p align='center'>@@FIG{figno[0]}@@</p>")
                self._figs[figno[0]] = sh
                out.append(f"<p class='cap' align='center'>{_esc(self.t('fig_cap', figno[0], self.tr(c.name)))}</p>")
                out.append(self._legend(sh))
            if sh.img3d is not None:
                figno[0] += 1
                if not sh.has2d:
                    out.append(sec("view3d"))
                key = f"tk://view3d/{len(self._images)}"
                self._images[key] = sh.img3d
                w = self.content.width() * (0.86 if sh.has2d else 0.92)
                h = w * sh.img3d.height() / max(1, sh.img3d.width())
                if h > self.content.height() * 0.55:
                    w *= self.content.height() * 0.55 / h
                out.append(f"<p align='center'><img src='{key}' width='{round(w * 96 / self.dpi)}'></p>")
                out.append(f"<p class='cap' align='center'>{_esc(self.t('fig_cap3d', figno[0], self.tr(c.name)))}</p>")
                if not sh.has2d:
                    out.append(self._legend(sh))
        # sonuçlar
        out.append(sec("results"))
        out.append(self._results_table(sh))
        # formüller
        fl = [o for o in c.outputs if o.formula and o.formula not in ("girdi", "input")]
        if self.opts.get("formulas", True) and fl:
            out.append(sec("formulas"))
            rows = [f"<tr><td class='h' width='34%'>{_esc(self.t('qty'))}</td><td class='h'>{_esc(self.t('formula'))}</td>"
                    f"<td class='h' align='right' width='20%'>{_esc(self.t('result'))}</td></tr>"]
            for o in fl:
                lhs = f"{_sym(o.sym)} = " if o.sym else ""
                xv, ou = _disp(o, r.get(o.key) if r else None)
                val = fmt(xv, trb) if r else "—"
                rows.append(f"<tr><td>{_esc(self.tr(o.name))}</td><td class='f'>{lhs}{formula_html(o.formula)}</td>"
                            f"<td class='v'>{_esc(val)} <span class='small'>{_esc(ou)}</span></td></tr>")
            out.append("<table class='t' width='100%'>" + "".join(rows) + "</table>")
        # uygunluk
        if self.opts.get("checks", True):
            out.append(sec("check"))
            if sh.notes:
                out.append(self._verdict_box([sh]))
                rows = []
                for lv, msg in sorted(sh.notes, key=lambda x: -x[0]):
                    rows.append(f"<tr><td class='mk' width='5%' style='color:{LEVEL_COLOR[lv]}'>{LEVEL_MARK[lv]}</td>"
                                f"<td>{_esc(self.tr(msg))}</td>"
                                f"<td width='14%' class='r'>{_esc(self.tr(checks.LEVEL_NAME[lv]))}</td></tr>")
                out.append("<table class='t' width='100%'>" + "".join(rows) + "</table>")
            elif not sh.err:
                out.append(f"<p class='muted'>{_esc(self.t('no_checks'))}</p>")
        self._nsec = n[0]
        return "".join(out)

    def _inputs_table(self, sh):
        c, trb = sh.c, self.is_tr
        pin = sh.pin
        diff = pin is not None and any(_differs(i, pin.get(i.key), sh.v.get(i.key)) for i in c.inputs)
        cols = 5 if diff else 4
        head = (f"<tr><td class='h' width='11%'>{_esc(self.t('sym'))}</td><td class='h'>{_esc(self.t('qty'))}</td>"
                + (f"<td class='h' align='right' width='15%'>{_esc(self.t('pinned'))}</td>" if diff else "")
                + f"<td class='h' align='right' width='24%'>{_esc(self.t('value'))}</td>"
                  f"<td class='h' width='11%'>{_esc(self.t('unit'))}</td></tr>")
        rows, grids = [head], []
        for gname, items in groups.sections(c, "in"):
            vis = [i for i in items if i.visible(sh.v)]
            if not vis:
                continue
            if gname:
                rows.append(f"<tr><td class='g' colspan='{cols}'>{_esc(self.tr(gname))}</td></tr>")
            for i in vis:
                x = sh.v[i.key]
                val = i.text(x, trb) if i.kind != "num" else (i.choice_label(x, trb) or fmt(x, trb, 6))
                if i.kind in ("table", "matrix"):
                    grids.append(i)
                pc = ""
                if diff:
                    px = pin.get(i.key, x)
                    ptxt = i.text(px, trb) if i.kind != "num" else (i.choice_label(px, trb) or fmt(px, trb, 6))
                    pc = f"<td class='r'>{_esc(ptxt) if _differs(i, px, x) else ''}</td>"
                unit = "" if i.choices or i.kind in ("table", "matrix") else _esc(i.unit)
                lk = sh.linked.get(i.key)
                note = (f"<br><span class='small'>← {_esc(links.describe(lk[0], lk[1], trb))}</span>" if lk else "")
                rows.append(f"<tr><td class='s'>{_sym(i.sym)}</td><td>{_esc(self.tr(i.name))}{note}</td>{pc}"
                            f"<td class='v'>{_esc(val)}</td><td class='u'>{unit}</td></tr>")
        out = "<table class='t' width='100%'>" + "".join(rows) + "</table>"
        for i in grids:
            out += self._grid_table(i, sh.v[i.key])
        return out

    GRID_MAX = 60                       # raporda en çok bu kadar veri satırı; fazlası "… n satır daha"

    def _grid_table(self, i, x):
        """Tablo / matris girdisinin verisi: küçük, sayı sütunları sağa yaslı."""
        trb = self.is_tr
        n, m = len(x), len(x[0])
        heads = list(i.cols) if i.cols and len(i.cols) == m else [str(j + 1) for j in range(m)]
        w = max(8, min(16, 90 // (m + 1)))
        rows = [f"<tr><td class='h' width='6%'>#</td>"
                + "".join(f"<td class='h' align='right' width='{w}%'>{_sym(h)}</td>" for h in heads) + "<td></td></tr>"]
        for r, row in enumerate(x[:self.GRID_MAX]):
            rows.append(f"<tr><td class='u'>{r + 1}</td>"
                        + "".join(f"<td class='v'>{_esc(fmt(v, trb, 6))}</td>" for v in row) + "<td></td></tr>")
        if n > self.GRID_MAX:
            more = n - self.GRID_MAX
            rows.append(f"<tr><td class='u' colspan='{m + 2}'>… {more} {'satır daha' if trb else 'more rows'}</td></tr>")
        cap = f"<p class='small'>{_sym(i.sym)} — {_esc(self.tr(i.name))}</p>" if i.sym else             f"<p class='small'>{_esc(self.tr(i.name))}</p>"
        return cap + "<table class='t'>" + "".join(rows) + "</table>"

    def _results_table(self, sh):
        c, r, ref, trb = sh.c, sh.r, sh.ref, self.is_tr
        cols = 6 if ref else 4
        head = (f"<tr><td class='h' width='11%'>{_esc(self.t('sym'))}</td><td class='h'>{_esc(self.t('qty'))}</td>"
                + (f"<td class='h' align='right' width='14%'>{_esc(self.t('pinned'))}</td>" if ref else "")
                + f"<td class='h' align='right' width='16%'>{_esc(self.t('now') if ref else self.t('value'))}</td>"
                + (f"<td class='h' align='right' width='10%'>{_esc(self.t('delta'))}</td>" if ref else "")
                + f"<td class='h' width='11%'>{_esc(self.t('unit'))}</td></tr>")
        rows = [head]
        for gname, items in groups.sections(c, "out"):
            if gname:
                rows.append(f"<tr><td class='g' colspan='{cols}'>{_esc(self.tr(gname))}</td></tr>")
            for o in items:
                x = r.get(o.key) if r else None
                xv, ou = _disp(o, x)
                val = fmt(xv, trb) if r else "—"
                extra = ""
                if ref:
                    y = ref.get(o.key)
                    d = ""
                    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and y and x != y \
                            and math.isfinite(x) and math.isfinite(y):
                        pct = (x - y) / abs(y) * 100
                        d = (f"{pct:+.1f} %" if abs(pct) < 1e4 else "—").replace(".", "," if trb else ".")
                    extra = f"<td class='r'>{_esc(fmt(_disp(o, y)[0], trb))}</td>"
                    rows.append(f"<tr><td class='s'>{_sym(o.sym)}</td><td>{_esc(self.tr(o.name))}</td>{extra}"
                                f"<td class='v'>{_esc(val)}</td><td class='r'>{_esc(d)}</td>"
                                f"<td class='u'>{_esc(ou)}</td></tr>")
                else:
                    rows.append(f"<tr><td class='s'>{_sym(o.sym)}</td><td>{_esc(self.tr(o.name))}</td>"
                                f"<td class='v'>{_esc(val)}</td><td class='u'>{_esc(ou)}</td></tr>")
        out = "<table class='t' width='100%'>" + "".join(rows) + "</table>"
        if ref:
            out += f"<p class='small'>{_esc(self.t('compare_note'))}</p>"
        return out

    def _legend(self, sh):
        """Balon numaraları: No, büyüklük, değer (iki sütun yan yana)."""
        c = sh.c
        keys = diagrams.keys(c.id)
        items = []
        for n, key in enumerate(keys, 1):
            d = next((x for x in c.inputs + c.outputs if x.key == key), None)
            name = c.part_name(key) or (d.name if d else key)
            x = sh.r.get(key, sh.v.get(key)) if sh.r else sh.v.get(key)
            val = c.show(key, x, self.is_tr) if x is not None else "—"
            sym = d.sym if d else ""
            items.append((n, sym, self.tr(name), val))
        if not items:
            return ""
        half = (len(items) + 1) // 2
        rows = []
        for i in range(half):
            cells = []
            for it in (items[i], items[i + half] if i + half < len(items) else None):
                if it is None:
                    cells.append("<td colspan='3'>&nbsp;</td>")
                    continue
                n, sym, name, val = it
                lab = f"{_sym(sym)} · " if sym else ""
                cells.append(f"<td width='5%' class='mk'>{n}</td><td width='27%'>{lab}{_esc(name)}</td>"
                             f"<td width='18%' class='v'>{_esc(val)}</td>")
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return f"<table class='t' width='100%' style='font-size:8pt'>{''.join(rows)}</table>"

    def _sign(self, num):
        return self._section(num, "sign") + self._people(sign=True)

    def _legal(self):
        return f"<p class='small' style='margin-top:{self._cpx(14)}px'>{_esc(self.t('legal', __version__))}</p>"

    def html(self, pages=None):
        """Raporun HTML'i; pages: proje raporunda bölüm başlangıç sayfaları (içindekiler için)."""
        self._figs, self._images = {}, {}
        figno = [0]
        parts = [f"<html><head><style>{self._css()}</style></head><body>"]
        if not self.project:
            sh = self.sheets[0] if self.sheets else None
            parts.append(self._title_block(sh))
            if sh is not None and self.opts.get("checks", True):
                parts.append(self._verdict_box([sh]))
            if sh is not None:
                parts.append(self._chapter(sh, "", figno))
                if self.opts.get("sign", True):
                    parts.append(self._sign(f"{self._nsec + 1}."))
            parts.append(self._legal())
        else:
            parts.append(self._cover(pages))
            for i, sh in enumerate(self.sheets, 1):
                parts.append(f"<h1 style='page-break-before: always'><a name='ch{i}'>{i}. {_esc(self.tr(sh.c.name))}</a>"
                             f" <span style='font-size:9pt; color:#6a6a6a; font-weight:400'>{_esc(_code(sh.c))}</span></h1>")
                parts.append(self._chapter(sh, f"{i}.", figno))
            if self.opts.get("sign", True):
                parts.append(f"<h1 style='page-break-before: always'><a name='ch{len(self.sheets) + 1}'>"
                             f"{len(self.sheets) + 1}. {_esc(self.t('sign'))}</a></h1>")
                parts.append(self._people(sign=True))
            parts.append(self._legal())
        parts.append("</body></html>")
        return "".join(parts)

    def _cover(self, pages):
        m = self.meta
        h = [self._title_block(None)]
        if m["scope"]:
            h.append(f"<h2>{_esc(self.t('scope'))}</h2><p>{_esc(m['scope']).replace(chr(10), '<br>')}</p>")
        h.append(f"<h2>{_esc(self.t('contents'))}</h2><table class='t' width='100%'>")
        for i, sh in enumerate(self.sheets, 1):
            pg = str(pages[i - 1]) if pages and i - 1 < len(pages) else "&nbsp;&nbsp;"
            h.append(f"<tr><td width='6%'>{i}.</td><td>{_esc(self.tr(sh.c.name))}</td>"
                     f"<td width='12%' class='muted'>{_esc(_code(sh.c))}</td><td width='8%' align='right'>{pg}</td></tr>")
        if self.opts.get("sign", True):
            i = len(self.sheets) + 1
            pg = str(pages[i - 1]) if pages and i - 1 < len(pages) else "&nbsp;&nbsp;"
            h.append(f"<tr><td>{i}.</td><td>{_esc(self.t('sign'))}</td><td>&nbsp;</td><td align='right'>{pg}</td></tr>")
        h.append("</table>")
        if self.opts.get("checks", True):
            h.append(f"<h2>{_esc(self.t('summary'))}</h2>")
            h.append(self._verdict_box(self.sheets))
            h.append(f"<table class='t' width='100%' style='margin-top:{self._cpx(6)}px'>"
                     f"<tr><td class='h' width='6%'>{_esc(self.t('no'))}</td><td class='h'>{_esc(self.t('calc'))}</td>"
                     f"<td class='h' width='5%'>&nbsp;</td><td class='h' width='34%'>{_esc(self.t('verdict'))}</td></tr>")
            for i, sh in enumerate(self.sheets, 1):
                lv = sh.level
                if sh.err:
                    mk, col, txt = "✗", LEVEL_COLOR[checks.BAD], self.t("v_err")
                elif lv is None:
                    mk, col, txt = "–", "#8a8a8a", self.t("v_none")
                else:
                    mk, col, txt = LEVEL_MARK[lv], LEVEL_COLOR[lv], self.t(("v_ok", "v_warn", "v_bad")[lv])
                h.append(f"<tr><td>{i}.</td><td>{_esc(self.tr(sh.c.name))} <span class='small'>{_esc(_code(sh.c))}</span></td>"
                         f"<td class='mk' style='color:{col}'>{mk}</td><td>{_esc(txt)}</td></tr>")
            h.append("</table>")
        return "".join(h)

    # ------------------------------------------------------------------ yerleşim
    def layout(self, device, dpi):
        """Belgeyi aygıt için kurar ve sayfalar; proje raporunda içindekiler sayfa numaralarıyla yeniden kurulur."""
        self.device, self.dpi = device, dpi
        self._breaks = []
        self._step(T_STEP["layout"])
        self._build(None)
        if self.project:
            self._step(T_STEP["toc"])
            for _ in range(3):
                pages = self._chapter_starts()
                self._build(pages)
                if self._chapter_starts() == pages:
                    break
        self.chapter_pages = self._chapter_starts() if self.project else [1]
        return self.doc

    def _build(self, pages):
        s = self.html(pages)
        doc = QTextDocument()
        doc.documentLayout().setPaintDevice(self.device)
        doc.setDocumentMargin(0)
        f = QFont("Segoe UI")
        f.setPointSizeF(9)
        doc.setDefaultFont(f)
        doc.setPageSize(self.content)
        if self.logo is not None:
            doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl("tk://logo"), self.logo)
        for key, img in self._images.items():
            doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), img)
        w = self.content.width()
        handler = _Figures(QSizeF(w, w * diagrams.H / diagrams.W), self.dpi, self.lang)
        handler.items = dict(self._figs)
        doc.documentLayout().registerHandler(OBJ_TYPE, handler)
        doc._tk_handler = handler                     # ömrü belgeyle
        doc.setHtml(s)
        if self._figs:                                 # yer tutucular tek geçişte (doc.find her seferinde baştan arar)
            found = []
            b = doc.begin()
            while b.isValid():
                t = b.text()
                k = t.find("@@FIG")
                while k >= 0:
                    e = t.find("@@", k + 5)
                    if e < 0:
                        break
                    if t[k + 5:e].isdigit():
                        found.append((b.position() + k, e + 2 - k, int(t[k + 5:e])))
                    k = t.find("@@FIG", e + 2)
                b = b.next()
            cur = QTextCursor(doc)
            cur.beginEditBlock()
            for pos, ln, n in reversed(found):         # sondan başa: önceki konumlar kaymaz
                if n not in self._figs:
                    continue
                c = QTextCursor(doc)
                c.setPosition(pos)
                c.setPosition(pos + ln, QTextCursor.MoveMode.KeepAnchor)
                cf = QTextCharFormat()
                cf.setObjectType(OBJ_TYPE)
                cf.setProperty(OBJ_PROP, n)
                c.insertText("￼", cf)
            cur.endEditBlock()
        self.doc = doc
        self._relayout()
        self._step()
        self._keep_with_next()

    def _relayout(self, start=0):
        """Belge değiştikten sonra yerleşimi (start konumundan) sonuna kadar yeniden yaptırır: Qt büyük belgede
        yerleşimi parça parça, gecikmeli yapar; sayfa hesabı ve çizim tam yerleşim ister."""
        self.doc.markContentsDirty(start, self.doc.characterCount() - start)
        self.doc.pageCount()

    def _rect(self, b):
        return self.doc.documentLayout().blockBoundingRect(b)

    def _step(self, text=None):
        """İlerleme bildirimi (self.progress(metin) çağrılabilirse); arayüz donmasın diye olay döngüsünü de döndürür."""
        cb = getattr(self, "progress", None)
        if cb is not None:
            cb(text)

    def _orphan(self, b, ch):
        """Başlık bloğu sayfa sonunda yalnız mı kalıyor (sonraki dolu blok sonraki sayfaya taşıyor)?"""
        nb = b.next()
        while nb.isValid() and not nb.text().strip() and nb.next().isValid() and self._rect(nb).height() < self._px(2):
            nb = nb.next()
        if not nb.isValid():
            return False
        top, nr = self._rect(b).top(), self._rect(nb)
        ptop = int(top // ch)
        return nr.height() < ch * 0.8 and int((nr.bottom() - 1) // ch) != ptop and top - ptop * ch > self._px(3)

    def _break_before(self, blocks):
        """Bloklara 'önce sayfa sonu' koyar; tek düzenleme bloğu: Qt yerleşimi bir kez yeniler."""
        from PyQt6.QtGui import QTextBlockFormat
        brk = QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore
        cur = QTextCursor(self.doc)
        cur.beginEditBlock()
        for b in blocks:
            nf = QTextBlockFormat(b.blockFormat())
            nf.setPageBreakPolicy(brk)
            QTextCursor(b).setBlockFormat(nf)
        cur.endEditBlock()

    def _keep_with_next(self):
        """Başlık sayfa sonunda tek kalmasın: sonraki blok başka sayfaya taşıyorsa başlık da yeni sayfadan başlar.
        Her taşıma yerleşimi bütün belgede yeniletir (pahalı), bu yüzden geçiş başına zorunlu sayfa sonlarıyla ayrılan
        her bölümün yalnız İLK yalnız başlığı taşınır (bölümler birbirinden bağımsız dizilir) ve hepsi tek düzenlemede
        uygulanır; yeni yalnız başlık kalmayınca durur. Önceki kurulumun kararları (proje raporunun içindekiler sayfa
        numaralı ikinci kurulumu aynı bloklara sahiptir) önce uygulanır."""
        ch = self.content.height()
        brk = QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore
        done = []
        hint = [self.doc.findBlockByNumber(n) for n, t in getattr(self, "_breaks", ())]
        hint = [b for b, (_n, t) in zip(hint, self._breaks) if b.isValid() and b.text() == t] if hint else []
        if hint:
            self._break_before(hint)
            done += [(b.blockNumber(), b.text()) for b in hint]
        for _ in range(60):
            new, seg_done = [], False
            b = self.doc.begin()
            while b.isValid():
                bf = b.blockFormat()
                if bf.pageBreakPolicy() == brk:
                    seg_done = False
                elif not seg_done and bf.headingLevel() and self._orphan(b, ch):
                    new.append(b)
                    seg_done = True
                b = b.next()
            if not new:
                break
            done += [(b.blockNumber(), b.text()) for b in new]
            self._break_before(new)
            self._step()
        self._breaks = done

    def _chapter_starts(self):
        """Proje raporunda her bölümün (ve imza bölümünün) başladığı sayfa (1'den)."""
        found = {}
        ch = self.content.height()
        b = self.doc.begin()
        while b.isValid():
            it = b.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    for nm in frag.charFormat().anchorNames():
                        if nm.startswith("ch") and nm[2:].isdigit() and nm not in found:
                            # sayfa sonu öncesi blokta üst kenar önceki sayfanın sonunda kalır: yukarı yuvarla
                            p0 = self._rect(b).top() / ch
                            brk = b.blockFormat().pageBreakPolicy() == QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore
                            found[nm] = (math.ceil(p0 - 1e-6) if brk else math.floor(p0)) + 1
                it += 1
            b = b.next()
        n = len(self.sheets) + (1 if self.opts.get("sign", True) else 0)
        return [found.get(f"ch{i}", 0) for i in range(1, n + 1)]

    def page_count(self):
        return max(1, self.doc.pageCount()) if self.doc is not None else 0

    def _page_title(self, i):
        """Sayfanın üst bilgisindeki hesap adı."""
        if not self.project:
            return f"{self.tr(self.sheets[0].c.name)}  ·  {_code(self.sheets[0].c)}" if self.sheets else ""
        idx = None
        for k, start in enumerate(self.chapter_pages):
            if start and i + 1 >= start:
                idx = k
        if idx is None:
            return self.title
        if idx < len(self.sheets):
            sh = self.sheets[idx]
            return f"{idx + 1}. {self.tr(sh.c.name)}  ·  {_code(sh.c)}"
        return self.t("sign")

    # ------------------------------------------------------------------ çizim
    def paint_page(self, p, i):
        """i. sayfa (0'dan): içerik + üst / alt bilgi. Painter aygıtı sayfanın tamamıdır."""
        px = self._px
        cw, ch = self.content.width(), self.content.height()
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.translate(px(M_LEFT), px(M_TOP) - i * ch)
        self.doc.drawContents(p, QRectF(0, i * ch, cw, ch))
        p.restore()
        self._paint_frame(p, i)

    def _paint_frame(self, p, i):
        px = self._px
        m = self.meta
        n = self.page_count()
        x0, x1 = px(M_LEFT), px(PAGE_W - M_RIGHT)
        grey, dark = QColor("#7a7a7a"), QColor("#1a1a1a")
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = QFont("Segoe UI")
        f.setPointSizeF(7.5)
        fb = QFont(f)
        fb.setBold(True)
        fb.setPointSizeF(8)
        fm, fmb = QFontMetricsF(f, p.device()), QFontMetricsF(fb, p.device())
        # üst bilgi
        x = x0
        if self.logo is not None:
            lh = px(7)
            lw = lh * self.logo.width() / max(1, self.logo.height())
            lw = min(lw, px(30))
            p.drawImage(QRectF(x, px(HEAD_Y - 1.5) - lh, lw, lh), self.logo)
            x += lw + px(3)
        first = m["company"] or m["project"] or "temir kapıg"
        second = m["project"] if m["company"] else (m["client"] or "")
        p.setFont(fb)
        p.setPen(dark)
        p.drawText(QPointF(x, px(HEAD_Y - 5.2)), first)
        p.setFont(f)
        p.setPen(grey)
        if second:
            p.drawText(QPointF(x, px(HEAD_Y - 1.6)), second)
        right1 = self._page_title(i)
        right2 = " · ".join(s for s in ((f"{self.t('doc_no')} {m['doc_no']}" if m["doc_no"] else ""),
                                       (f"Rev. {m['rev']}" if m["rev"] else ""), self.title) if s)
        p.setFont(fb)
        p.setPen(dark)
        r1 = fmb.horizontalAdvance(right1)
        p.drawText(QPointF(x1 - r1, px(HEAD_Y - 5.2)), right1)
        p.setFont(f)
        p.setPen(grey)
        p.drawText(QPointF(x1 - fm.horizontalAdvance(right2), px(HEAD_Y - 1.6)), right2)
        p.setPen(QPen(QColor("#9a9a9a"), px(0.2)))
        p.drawLine(QPointF(x0, px(HEAD_Y)), QPointF(x1, px(HEAD_Y)))
        # alt bilgi
        p.drawLine(QPointF(x0, px(FOOT_Y)), QPointF(x1, px(FOOT_Y)))
        p.setPen(grey)
        y = px(FOOT_Y + 4.2)
        left = f"temir kapıg {__version__}"
        p.drawText(QPointF(x0, y), left)
        mid = m["date"]
        p.drawText(QPointF((x0 + x1) / 2 - fm.horizontalAdvance(mid) / 2, y), mid)
        pg = self.t("page", i + 1, n)
        p.setFont(fb)
        p.setPen(dark)
        p.drawText(QPointF(x1 - fmb.horizontalAdvance(pg), y), pg)
        p.restore()

    # ------------------------------------------------------------------ çıktılar
    def write_pdf(self, path):
        w = QPdfWriter(path)
        w.setTitle(f"{self.title} — {self._page_title(0) if not self.project else self.meta['project'] or 'temir kapıg'}")
        w.setCreator(f"temir kapıg {__version__}")
        w.setResolution(RES)
        w.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                    QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter))
        self.layout(w, RES)
        w.setTitle(f"{self.title} — {self.meta['project'] or self._page_title(0)}")
        p = QPainter()
        if not p.begin(w):
            raise OSError(f"PDF yazılamadı / could not write PDF: {path}")
        try:
            n = self.page_count()
            for i in range(n):
                if i:
                    w.newPage()
                if i % 4 == 0:
                    self._step((T_STEP["paint"][0].format(i + 1, n), T_STEP["paint"][1].format(i + 1, n)))
                self.paint_page(p, i)
        finally:
            p.end()
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise OSError(f"PDF yazılamadı / could not write PDF: {path}")
        return path

    def page_images(self, dpi=110, pages=None):
        """Önizleme: sayfaların resmi (beyaz zemin). Yerleşim bu çözünürlükte yeniden kurulur."""
        dpm = round(dpi / 0.0254)
        dev = QImage(4, 4, QImage.Format.Format_ARGB32)
        dev.setDotsPerMeterX(dpm)
        dev.setDotsPerMeterY(dpm)
        self.layout(dev, dpi)
        out = []
        n = self.page_count()
        for i in range(n):
            if pages is not None and i not in pages:
                continue
            if i % 4 == 0:
                self._step((T_STEP["paint"][0].format(i + 1, n), T_STEP["paint"][1].format(i + 1, n)))
            img = QImage(round(self._px(PAGE_W)), round(self._px(PAGE_H)), QImage.Format.Format_ARGB32)
            img.setDotsPerMeterX(dpm)
            img.setDotsPerMeterY(dpm)
            img.fill(QColor("#ffffff"))
            p = QPainter(img)
            self.paint_page(p, i)
            p.end()
            out.append(img)
        return out


# ------------------------------------------------------------------ dışa açık işlevler
def write_pdf(path, win, cids=None, opts=None, meta=None, lang=None, project_mode=None):
    """PDF yazar. Seçeneksiz: açık hesabın raporu, prefs'teki başlık bilgileriyle, arayüz dilinde."""
    rep = Report(win, cids, opts, meta, lang, project_mode)
    return rep.write_pdf(path)


def build_html(win, image_url=None):
    """Açık hesabın rapor HTML'i (eski API; çizim yer tutucusu yerine verilen resim)."""
    rep = Report(win, None, prepare=False)
    rep.device, rep.dpi = None, 96
    s = rep.html()
    for n in list(rep._figs):
        s = s.replace(f"@@FIG{n}@@", f"<img src='{image_url}' width='520'>" if image_url else "")
    return s


def _disp(o, x):
    """Sonucun raporda gösterilecek (değer, birim) çifti: kullanıcının seçtiği gösterim birimi (units.display)."""
    xv, u = units.display(o.unit, x)
    return xv, (u if isinstance(xv, (int, float)) and not isinstance(xv, bool) else o.unit)


def _num(x, trb):
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, (int, float)):
        if not math.isfinite(x):
            return ""
        s = f"{x:.10g}"
        return s.replace(".", ",") if trb else s
    return fmt(x, trb)


def write_csv(path, win, cids=None, lang=None):
    """Girdi ve sonuçlar: Türkçe Excel için ';' ayraç, ondalık virgül, UTF-8 BOM (İngilizcede ',' ve nokta)."""
    lang = lang if lang in ("tr", "en") else ("en" if prefs.get("language", "tr") == "en" else "tr")
    trb = lang == "tr"
    rep = Report(win, cids, {"view3d": False, "drawing": False}, None, lang, prepare=False)
    t = rep.t
    sep = ";" if trb else ","
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=sep, quoting=csv.QUOTE_MINIMAL)
        m = rep.meta
        w.writerow([f"temir kapıg {__version__}", rep.title])
        for k in ("project", "client", "doc_no", "rev", "date"):
            if m[k]:
                w.writerow([t(k), m[k]])
        for sh in rep.sheets:
            c = sh.c
            w.writerow([])
            w.writerow([_code(c), rep.tr(c.name)])
            if sh.err:
                w.writerow([t("error"), rep.tr(sh.err)])
            w.writerow([t("inputs"), t("sym"), t("qty"), t("value"), t("unit")])
            for gname, items in groups.sections(c, "in"):
                for i in items:
                    if not i.visible(sh.v):
                        continue
                    x = sh.v[i.key]
                    if i.kind in ("table", "matrix"):
                        w.writerow([rep.tr(gname) if gname else "", i.sym, rep.tr(i.name), i.text(x, trb), ""])
                        for row in x:
                            w.writerow(["", "", ""] + [_num(v, trb) for v in row])
                        continue
                    val = x if i.kind == "text" else (i.choice_label(x, trb) if i.choices else _num(x, trb))
                    w.writerow([rep.tr(gname) if gname else "", i.sym, rep.tr(i.name), val, "" if i.choices else i.unit])
            head = [t("results"), t("sym"), t("qty"), t("value"), t("unit")]
            if sh.ref:
                head += [t("pinned")]
            w.writerow(head)
            for gname, items in groups.sections(c, "out"):
                for o in items:
                    xv, ou = _disp(o, sh.r.get(o.key) if sh.r else None)
                    row = [rep.tr(gname) if gname else "", o.sym, rep.tr(o.name), _num(xv, trb) if sh.r else "", ou]
                    if sh.ref:
                        row.append(_num(_disp(o, sh.ref.get(o.key))[0], trb))
                    w.writerow(row)
            if sh.notes:
                w.writerow([t("check")])
                for lv, msg in sorted(sh.notes, key=lambda x: -x[0]):
                    w.writerow([rep.tr(checks.LEVEL_NAME[lv]), LEVEL_MARK[lv], rep.tr(msg)])
    return path


def export(win, project=False):
    """Dosya > Rapor (Ctrl+P): rapor penceresi. project=True proje raporu seçili açılır. Kaydedilen yol ya da None."""
    from .report_ui import ReportDialog
    dlg = ReportDialog(win, project=project)
    dlg.exec()
    return dlg.saved_path
