"""Ana pencere: üstte araç çubuğu, solda ders / hesap ağacı, ortada numaralı teknik çizim, sağda inceleme paneli
(girdiler, sonuçlar, formüller), altta durum çubuğu. Çizimde, ağaçta ya da sonuç satırında seçilen parça üçünde birden
vurgulanır."""
import copy
import html
import math
import os
import time

from PyQt6.QtCore import QEvent, QLocale, QPoint, QPointF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QGuiApplication, QIcon, QKeySequence, QPainter, QShortcut, QTransform
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                             QLineEdit, QMainWindow, QMenu, QMessageBox, QFileDialog, QPushButton, QScrollArea,
                             QSizePolicy, QSlider, QSplitter, QStackedWidget, QTabBar, QTreeWidget, QTreeWidgetItem,
                             QVBoxLayout, QWidget)

from . import __version__, calc, diagrams, overlay, project, scene3d, shortcuts, theme
from .calc import checks, groups
from .calc.base import CalcError, fmt, formula_html
from .config import asset, prefs
from .i18n import is_tr, t, tr
from .inputs import ChoiceBox, GridBox, NumBox, ScrubLabel, TextBox
from .palette_cmd import fold

ICON_FONT = '"Segoe Fluent Icons", "Segoe MDL2 Assets"'
PREFIX = {"thermo": "TD", "fluids": "AK", "gears": "DS", "bolts": "CB", "turbo": "PT", "shafts": "MR", "drives": "KZ", "mech": "ME", "dynamics": "MD", "strength": "MK", "heat": "IT", "charts": "DG", "mat": "MZ", "elem": "EL",
          "fluidpower": "HP", "welds": "KB", "manuf": "IM", "power": "ET", "emach": "EM", "electronics": "ED",
          "chem": "YN", "engine": "MT", "cvol": "KH", "flight": "UC", "ballistics": "BL", "fracture": "KM", "civil": "BA", "hvac": "IK",
          "stats": "OV", "numeric": "SA", "linalg": "LC"}
SECTIONS = ("mech", "elec", "math", "solver", "circuit")
PAGE = {"circuit": 1, "solver": 2}                # hesap dışı bölümlerin sayfası (0: hesap sayfası)
CALC_SECS = ("mech", "elec", "math")              # hesap bölümleri (devre sayfası dışındakiler)
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def code(c):
    items = calc.in_module(c.module)
    return f"{PREFIX.get(c.module, 'XX')}-{items.index(c) + 1:02d}"


def _sym(s):
    """'d_a1' → d<sub>a1</sub> (sembollerde alt simge)."""
    if "_" not in s:
        return html.escape(s, quote=False)
    base, sub = s.split("_", 1)
    return f"{html.escape(base, quote=False)}<sub>{html.escape(sub, quote=False)}</sub>"


def _label(text, name=None, wrap=False):
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def _divider(vertical=False):
    d = QFrame()
    d.setObjectName("VDivider" if vertical else "Divider")
    return d


def _icon_btn(glyph, tip, name="IconBtn"):
    b = QPushButton(glyph)
    b.setObjectName(name)
    b.setToolTip(tip)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def _tip(text, sid):
    """İpucu + kısayol: 'Geri  (Alt+Left)'."""
    keys = shortcuts.keys_of(sid)
    return f"{text}  ({shortcuts.native(keys[0])})" if keys else text


class ElideLabel(QLabel):
    """Sığmayan yazı kesik kalmasın: sonu '…' ile kısaltılır."""

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setPen(self.palette().color(self.foregroundRole()))
        r = self.contentsRect()
        p.drawText(r, int(self.alignment()) | int(Qt.AlignmentFlag.AlignVCenter),
                   self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, r.width()))


def _defn(c, key):
    for x in c.inputs + c.outputs:
        if x.key == key:
            return x
    return None


# ------------------------------------------------------------------ tuval
class Canvas(QWidget):
    picked = pyqtSignal(object)
    zoomed = pyqtSignal(float)
    menu_req = pyqtSignal(QPoint)

    def __init__(self):
        super().__init__()
        self.setObjectName("Canvas")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.calc, self.v, self.r, self.err, self.sel, self.hover = None, {}, {}, None, None, None
        self.zoom, self.pan = 1.0, QPointF()
        self.opts = dict(prefs.get("view") or {})
        self._hits, self._drag = [], None

    def set_data(self, c, v, r, err):
        self.calc, self.v, self.r, self.err = c, v, r, err
        self.update()

    def set_sel(self, key):
        self.sel = key
        self.update()

    def set_zoom(self, z, anchor=None):
        z = min(6.0, max(0.4, z))
        if anchor is not None:
            before = self._xf().inverted()[0].map(anchor)
            self.zoom = z
            after = self._xf().map(before)
            self.pan += anchor - after
        else:
            self.zoom = z
        self.zoomed.emit(self.zoom)
        self.update()

    def fit(self):
        self.pan = QPointF()
        self.set_zoom(1.0)

    def _xf(self):
        w, h = self.width(), self.height()
        s = min(w / diagrams.W, h / diagrams.H) * 0.94 * self.zoom
        return QTransform(s, 0, 0, s, w / 2 - diagrams.W / 2 * s + self.pan.x(), h / 2 - diagrams.H / 2 * s + self.pan.y())

    def paintEvent(self, _e):
        cols = theme.canvas_colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), cols["bg"])
        self._hits = []
        if not self.calc or self.calc.id not in diagrams.DIAGRAMS:
            return
        if self.err or not self.r:
            p.setPen(cols["dim"])
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.err or t("invalid"))
            return
        fn, keys = diagrams.DIAGRAMS[self.calc.id]
        p.setTransform(self._xf())
        ctx = diagrams.Ctx(p, self.calc, self.v, self.r, self.sel, self.opts, cols, is_tr())
        try:
            fn(ctx)
        except (ValueError, ZeroDivisionError, OverflowError, KeyError):
            pass
        p.resetTransform()
        xf = self._xf()
        show_nums = self.opts.get("numbers", True)
        for n, key in enumerate(keys, 1):
            if key not in ctx.parts or not (show_nums or key == self.sel):
                continue
            a, b = (xf.map(q) for q in ctx.parts[key])
            self._hits.append((key, b, a))
            overlay.bubble(p, n, a, b, key == self.sel, key == self.hover, cols)
            if key == self.sel:
                d = _defn(self.calc, key)
                overlay.callout(p, self.width(), self.height(), a, b, ctx.lab(key), tr(d.name) if d else "", cols)

    def _hit(self, pos):
        for key, b, a in self._hits:
            if math.hypot(pos.x() - b.x(), pos.y() - b.y()) < 14 or math.hypot(pos.x() - a.x(), pos.y() - a.y()) < 9:
                return key
        return None

    def mousePressEvent(self, e):
        key = self._hit(e.position())
        if e.button() == Qt.MouseButton.LeftButton and key:
            self.picked.emit(key)
            return
        if e.button() == Qt.MouseButton.RightButton:     # sağ tık menüsü (contextMenuEvent)
            return
        self._drag = (e.position(), QPointF(self.pan), e.button() == Qt.MouseButton.MiddleButton)
        if e.button() == Qt.MouseButton.MiddleButton:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def contextMenuEvent(self, e):
        self.menu_req.emit(e.globalPos())

    def keyPressEvent(self, e):
        k = e.key()
        if e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier):
            return super().keyPressEvent(e)
        if k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.set_zoom(self.zoom * 1.15)
        elif k in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
            self.set_zoom(self.zoom / 1.15)
        elif k == Qt.Key.Key_0:
            self.fit()
        elif k in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            d = {Qt.Key.Key_Left: (40, 0), Qt.Key.Key_Right: (-40, 0), Qt.Key.Key_Up: (0, 40), Qt.Key.Key_Down: (0, -40)}[k]
            self.pan += QPointF(*d)
            self.update()
        else:
            super().keyPressEvent(e)

    def mouseMoveEvent(self, e):
        if self._drag:
            start, pan0, _ = self._drag
            d = e.position() - start
            if abs(d.x()) + abs(d.y()) > 3:
                self._drag = (start, pan0, True)
                self.pan = pan0 + d
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                self.update()
            return
        key = self._hit(e.position())
        if key != self.hover:
            self.hover = key
            self.setCursor(Qt.CursorShape.PointingHandCursor if key else Qt.CursorShape.ArrowCursor)
            self.update()

    def mouseReleaseEvent(self, e):
        if self._drag and not self._drag[2] and e.button() == Qt.MouseButton.LeftButton:
            self.picked.emit(None)              # boşluğa tık: seçimi kaldır
        self._drag = None
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseDoubleClickEvent(self, e):
        if not self._hit(e.position()):
            self.fit()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120
        self.set_zoom(self.zoom * (1.15 ** steps), e.position())

    def leaveEvent(self, _e):
        if self.hover:
            self.hover = None
            self.update()


# ------------------------------------------------------------------ inceleme paneli
class Row(QFrame):
    """Sonuç satırı: sembol, ad, değer, birim. Tıklanınca parçayı seçer; çift tık değeri kopyalar; sağ tık menüsü
    (değer, "sembol = değer birim", formül); üstüne gelince formül ipucu."""
    clicked = pyqtSignal(str)
    copied = pyqtSignal(str)

    def __init__(self, o):
        super().__init__()
        self.key, self.o = o.key, o
        self.setObjectName("Row")
        self.setProperty("sel", False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if o.formula and o.formula not in ("girdi", "input"):
            fx = formula_html(o.formula)
            self.setToolTip(f"{_sym(o.sym)} = {fx}" if o.sym else fx)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.setSpacing(8)
        s = _label(_sym(o.sym), "Sym")
        s.setFixedWidth(46)
        lay.addWidget(s)
        nm = _label(tr(o.name), "RowName", wrap=True)          # uzun adlar paneli genişletmesin
        nm.setMinimumWidth(40)
        lay.addWidget(nm, 1)
        self.ref = _label("", "RefVal")                         # sabitlenen sonuç (karşılaştırma)
        self.ref.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.ref.setMaximumWidth(90)
        self.ref.hide()
        lay.addWidget(self.ref)
        self.value = _label("—", "Value", wrap=True)            # metin sonuçları (karar) satıra sığsın
        self.value.setMaximumWidth(150)
        self.value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.value)
        u = _label(o.unit, "Unit")
        u.setFixedWidth(48)
        lay.addWidget(u)

    def fit_value(self):
        """Kısa değer seçilince (kalın) iki satıra kırılmasın: en küçük genişlik kalın yazıya göre."""
        f = QFont(self.value.font())
        f.setBold(True)
        w = QFontMetrics(f).horizontalAdvance(self.value.text()) + 6
        self.value.setMinimumWidth(min(150, w))

    def set_sel(self, on):
        if self.property("sel") != on:
            self.setProperty("sel", on)
            for w in [self] + self.findChildren(QLabel):
                w.style().unpolish(w)
                w.style().polish(w)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.key)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._copy(self.text_value())

    def text_value(self):
        v = self.value.text()
        return "" if v == "—" else v

    def text_line(self):
        v = self.text_value()
        s = f"{self.o.sym} = {v}" if self.o.sym else v
        if isinstance(getattr(self, "raw", None), (tuple, str)):     # metin sonuçta birim yok
            return s
        return f"{s} {self.o.unit}".rstrip()

    def _copy(self, text):
        if text:
            QGuiApplication.clipboard().setText(text)
            self.copied.emit(text)

    def contextMenuEvent(self, e):
        self.clicked.emit(self.key)
        m = QMenu(self)
        m.setObjectName("Menu")
        has = bool(self.text_value())
        m.addAction(t("copy_value"), lambda: self._copy(self.text_value())).setEnabled(has)
        line = self.text_line()
        m.addAction(t("copy_line", s=(line if len(line) < 40 else line[:38] + "…").replace("&", "&&")),
                    lambda: self._copy(self.text_line())).setEnabled(has)
        if self.o.formula and self.o.formula not in ("girdi", "input"):
            f = f"{self.o.sym} = {self.o.formula}" if self.o.sym else self.o.formula
            m.addAction(t("copy_formula"), lambda: self._copy(f))
        m.exec(e.globalPos())


GLYPH = {checks.OK: "", checks.WARN: "", checks.BAD: ""}
LEVEL_TITLE = {checks.OK: "v_ok", checks.WARN: "v_warn", checks.BAD: "v_bad"}


class Verdict(QFrame):
    """Sonuçların başındaki özet: tasarım uygun mu, değilse neden (calc/checks.py)."""
    picked = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.setObjectName("Verdict")
        self.setProperty("level", "none")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(12, 9, 12, 10)
        self.lay.setSpacing(5)
        self.hide()

    def set_notes(self, notes):
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().hide()
                it.widget().deleteLater()
            elif it.layout():
                _clear(it.layout())
        if not notes:
            self.hide()
            return
        lvl = checks.worst(notes)
        self.setProperty("level", ("ok", "warn", "bad")[lvl])
        self.style().unpolish(self)
        self.style().polish(self)
        nbad = sum(1 for lv, _ in notes if lv == lvl)
        head = QHBoxLayout()
        head.setSpacing(8)
        g = _label(GLYPH[lvl], "VGlyph")
        g.setProperty("level", ("ok", "warn", "bad")[lvl])
        head.addWidget(g)
        head.addWidget(_label(t(LEVEL_TITLE[lvl], n=nbad), "VTitle"), 1)
        self.lay.addLayout(head)
        for lv, msg in sorted(notes, key=lambda x: -x[0]):
            row = QHBoxLayout()
            row.setSpacing(8)
            gl = _label(GLYPH[lv], "VGlyphSmall")
            gl.setProperty("level", ("ok", "warn", "bad")[lv])
            gl.setFixedWidth(16)
            row.addWidget(gl, 0, Qt.AlignmentFlag.AlignTop)
            tx = _label(tr(msg), "VText" if lv else "VTextOk", wrap=True)
            tx.setTextFormat(Qt.TextFormat.PlainText)
            row.addWidget(tx, 1)
            self.lay.addLayout(row)
        self.show()


def _clear(layout):
    while layout.count():
        it = layout.takeAt(0)
        if it.widget():
            it.widget().hide()
            it.widget().deleteLater()
        elif it.layout():
            _clear(it.layout())


class GroupHead(QPushButton):
    """Katlanır bölüm başlığı (calc/groups.py)."""

    def __init__(self, text, open_):
        super().__init__()
        self.setObjectName("GroupHead")
        self.setCheckable(True)
        self.setChecked(open_)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 0, 4, 0)
        lay.setSpacing(6)
        self.glyph = _label("", "GroupGlyph")
        self.text = _label(text, "GroupText")
        for w in (self.glyph, self.text):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(self.glyph)
        lay.addWidget(self.text, 1)
        self.toggled.connect(self._sync)
        self._sync(open_)

    def _sync(self, on):
        self.glyph.setText("" if on else "")


class Inspector(QFrame):
    picked = pyqtSignal(object)
    changed = pyqtSignal(str, object)          # sayı; metin / tablo girdisinde str / list
    reset_req = pyqtSignal()
    copy_req = pyqtSignal()
    pin_req = pyqtSignal()
    pdf_req = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("Inspector")
        self.calc, self.spins, self.vals, self.rows, self.in_labels, self.result = None, {}, {}, {}, {}, {}
        self.notes, self.ref_result, self.groups = [], None, []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.tabs = QTabBar()
        self.tabs.setObjectName("Tabs")
        self.tabs.setExpanding(True)
        self.tabs.setDrawBase(False)
        for k in ("tab_calc", "tab_formulas"):
            self.tabs.addTab(t(k))
        lay.addWidget(self.tabs)
        lay.addWidget(_divider())
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)
        self.tabs.currentChanged.connect(self.stack.setCurrentIndex)
        foot = QHBoxLayout()
        foot.setContentsMargins(16, 10, 16, 14)
        foot.setSpacing(8)
        self.btn_copy = QPushButton(t("copy"))
        self.btn_copy.setObjectName("Primary")
        self.btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_copy.clicked.connect(self.copy_req.emit)
        self.btn_copy.setToolTip(_tip(t("copy"), "copy_results"))
        foot.addWidget(self.btn_copy, 1)
        self.btn_pin = _icon_btn("", t("pin"), "IconBtnBox")
        self.btn_pin.setCheckable(True)
        self.btn_pin.clicked.connect(self.pin_req.emit)
        foot.addWidget(self.btn_pin)
        pdf = _icon_btn("", t("report"), "IconBtnBox")
        pdf.clicked.connect(self.pdf_req.emit)
        foot.addWidget(pdf)
        rs = _icon_btn("", t("reset"), "IconBtnBox")
        rs.clicked.connect(self.reset_req.emit)
        foot.addWidget(rs)
        lay.addLayout(foot)

    def _scroll(self, w):
        sc = QScrollArea()
        sc.setObjectName("Scroll")
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setWidget(w)
        return sc

    def build(self, c, values):
        self.calc = c
        while self.stack.count():
            w = self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()

        page = QWidget()
        page.setObjectName("Pane")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(16, 14, 12, 14)
        lay.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(8)
        title = _label(tr(c.name), "InsTitle", wrap=True)
        head.addWidget(title, 1)
        head.addWidget(_label(code(c), "Code"), 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(head)
        lay.addWidget(_label(tr(c.desc), "Small", wrap=True))
        lay.addSpacing(4)
        lay.addWidget(_divider())
        lay.addWidget(_label(t("inputs"), "Section"))

        loc = QLocale(QLocale.Language.Turkish if is_tr() else QLocale.Language.English)
        loc.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
        self.spins, self.in_labels, self.groups = {}, {}, []
        for gname, items in groups.sections(c, "in"):
            g = QGridLayout()
            g.setContentsMargins(0, 0, 0, 0)
            g.setHorizontalSpacing(10)
            g.setVerticalSpacing(6)
            g.setColumnStretch(0, 1)
            r = 0
            for i in items:
                text = html.escape(tr(i.name), quote=False)
                if i.kind != "num":
                    if i.kind == "text":
                        sp = TextBox()
                        sp.advance.connect(lambda back, k=i.key: self.focus_next(k, back))
                        sp.installEventFilter(self)
                        sp.setProperty("key", i.key)
                    else:
                        sp = GridBox(i, is_tr())
                        sp.table.installEventFilter(self)
                        sp.table.setProperty("key", i.key)
                    sp.setValue(values.get(i.key, i.default))
                    sp.valueChanged.connect(lambda val, k=i.key: self.changed.emit(k, val))
                    nm = QLabel(text)
                    tip = i.sym.replace("_", "") if i.sym else ""
                    if i.unit:
                        tip = f"{tip}  ·  {i.unit}" if tip else i.unit
                    nm.setToolTip(tip)
                    nm.setObjectName("InName")
                    nm.setWordWrap(True)
                    nm.setProperty("sel", False)
                    g.addWidget(nm, r, 0, 1, 2)          # geniş girdi: ad üstte, kutu iki sütunu kaplar
                    g.addWidget(sp, r + 1, 0, 1, 2)
                    r += 2
                    self.spins[i.key], self.in_labels[i.key] = sp, nm
                    continue
                if i.choices:
                    sp = ChoiceBox(i, is_tr())
                    sp.setValue(values.get(i.key, i.default))
                    sp.valueChanged.connect(lambda val, k=i.key: self.changed.emit(k, val))
                    nm = QLabel(text)
                    nm.setToolTip(i.sym.replace("_", ""))
                else:
                    sp = NumBox()
                    sp.setLocale(loc)
                    sp.setDecimals(i.dec)
                    sp.setRange(i.lo, i.hi)
                    sp.setSingleStep(i.step)
                    if i.unit:
                        sp.setSuffix(f" {i.unit}")
                    # NoButtons stil sayfasıyla metin alanı 1 piksele iniyor (Qt hatası): düğmeler stilde 0 genişlikte
                    sp.lineEdit().setTextMargins(6, 0, 6, 0)
                    sp.setAlignment(Qt.AlignmentFlag.AlignRight)
                    sp.setValue(values.get(i.key, i.default))
                    sp.valueChanged.connect(lambda val, k=i.key: self.changed.emit(k, val))
                    sp.advance.connect(lambda back, k=i.key: self.focus_next(k, back))
                    sp.lineEdit().installEventFilter(self)
                    sp.lineEdit().setProperty("key", i.key)
                    lo, hi = fmt(i.lo, is_tr()), fmt(i.hi, is_tr())
                    rng = t("range", lo=lo, hi=hi, u=i.unit).strip()
                    tip = f"{i.sym.replace('_', '')}  ·  {rng}" if i.sym else rng
                    sp.range_tip = t("range_clamped", lo=lo, hi=hi, u=i.unit).replace("  ", " ")
                    nm = ScrubLabel(text, sp)
                    nm.setToolTip(tip)
                    sp.setToolTip(tip)
                nm.setObjectName("InName")
                nm.setWordWrap(True)
                nm.setMinimumWidth(40)
                nm.setProperty("sel", False)
                sp.setFixedWidth(150)
                g.addWidget(nm, r, 0)
                g.addWidget(sp, r, 1)
                r += 1
                self.spins[i.key], self.in_labels[i.key] = sp, nm
            self._group(lay, c, "in", gname, g, [i.key for i in items])
        self.update_visible(values)
        lay.addSpacing(6)
        lay.addWidget(_divider())
        lay.addWidget(_label(t("results"), "Section"))
        self.err = _label("", "Error", wrap=True)
        self.err.hide()
        lay.addWidget(self.err)
        self.verdict = Verdict()
        self.verdict.picked.connect(self.picked.emit)
        lay.addWidget(self.verdict)
        hdr = QHBoxLayout()
        hdr.setContentsMargins(8, 0, 8, 0)
        hdr.addWidget(_label(t("quantity"), "ColHead"), 1)
        self.ref_head = _label(t("pinned"), "ColHead")
        self.ref_head.hide()
        hdr.addWidget(self.ref_head)
        hdr.addSpacing(8)
        hdr.addWidget(_label(t("value"), "ColHead"))
        lay.addLayout(hdr)
        self.rows, self.vals = {}, {}
        for gname, items in groups.sections(c, "out"):
            box = QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(1)
            for o in items:
                row = Row(o)
                row.clicked.connect(lambda k: self.picked.emit(k))
                row.copied.connect(lambda x: self.toast(t("copied_x", x=x if len(x) < 48 else x[:46] + "…")))
                box.addWidget(row)
                self.rows[o.key], self.vals[o.key] = row, row.value
            self._group(lay, c, "out", gname, box, [o.key for o in items])
        lay.addStretch(1)
        self.stack.addWidget(self._scroll(page))

        fpage = QWidget()
        fpage.setObjectName("Pane")
        fl = QVBoxLayout(fpage)
        fl.setContentsMargins(16, 14, 12, 14)
        fl.setSpacing(12)
        self.f_vals = {}
        for o in c.outputs:
            if not o.formula or o.formula in ("girdi", "input"):
                continue
            blk = QVBoxLayout()
            blk.setSpacing(1)
            blk.addWidget(_label(html.escape(tr(o.name)), "Small"))
            fx = _label(f"{_sym(o.sym)} = {formula_html(o.formula)}" if o.sym else formula_html(o.formula), "FormulaBig", wrap=True)
            blk.addWidget(fx)
            fv = _label("", "Muted")
            blk.addWidget(fv)
            self.f_vals[o.key] = fv
            fl.addLayout(blk)
        fl.addStretch(1)
        self.stack.addWidget(self._scroll(fpage))
        self.stack.setCurrentIndex(self.tabs.currentIndex())

    def _group(self, lay, c, which, name, inner, keys):
        """Bölüm: başlıksız ise düz eklenir; başlıklı ise katlanır (durumu tercihlerde)."""
        box = QWidget()
        box.setObjectName("Pane")
        box.setLayout(inner)
        if name is None:
            lay.addWidget(box)
            return
        gid = f"{c.id}:{which}:{name[0]}"
        closed = set(prefs.get("collapsed") or [])
        head = GroupHead(tr(name), gid not in closed)
        box.setVisible(gid not in closed)

        def toggle(on, gid=gid, box=box):
            box.setVisible(on)
            cl = set(prefs.get("collapsed") or [])
            (cl.discard if on else cl.add)(gid)
            prefs.set("collapsed", sorted(cl))
        head.toggled.connect(toggle)
        lay.addWidget(head)
        lay.addWidget(box)
        self.groups.append((head, box, keys))

    def update_visible(self, values):
        """Koşullu girdiler (In.show): ilgisiz ölçüler gizlenir."""
        if not self.calc:
            return
        for i in self.calc.inputs:
            if i.show is None or i.key not in self.spins:
                continue
            on = i.visible(values)
            self.spins[i.key].setVisible(on)
            self.in_labels[i.key].setVisible(on)

    def focus_input(self, key):
        sp = self.spins.get(key)
        if sp is None:
            return False
        self.open_group_of(key)
        if self.tabs.currentIndex() != 0:
            self.tabs.setCurrentIndex(0)
        sc = self.stack.widget(0)
        if isinstance(sc, QScrollArea):
            sc.ensureWidgetVisible(sp, 0, 40)
        sp.setFocus(Qt.FocusReason.TabFocusReason)
        if isinstance(sp, NumBox):
            sp.selectAll()
        return True

    def visible_inputs(self):
        if not self.calc:
            return []
        return [i.key for i in self.calc.inputs if i.key in self.spins and i.visible(self._values())]

    def _values(self):
        return {k: sp.value() for k, sp in self.spins.items()}

    def focus_first(self):
        keys = self.visible_inputs()
        return self.focus_input(keys[0]) if keys else False

    def focus_next(self, key, back=False):
        """Enter: sıradaki (Shift+Enter: önceki) görünür girdiye geç; sonuncudan sonra başa döner."""
        keys = self.visible_inputs()
        if key not in keys:
            return
        i = (keys.index(key) + (-1 if back else 1)) % len(keys)
        self.focus_input(keys[i])

    def toast(self, text, ms=1600):
        """Kısa bildirim (Kopyalandı): panelin altında, düğmelerin üstünde."""
        lb = getattr(self, "_toast", None)
        if lb is None:
            lb = self._toast = QLabel(self)
            lb.setObjectName("Toast")
            lb.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self._toast_timer = QTimer(self)
            self._toast_timer.setSingleShot(True)
            self._toast_timer.timeout.connect(lb.hide)
        lb.setText(text)
        lb.adjustSize()
        lb.move(max(8, (self.width() - lb.width()) // 2), self.height() - lb.height() - 64)
        lb.show()
        lb.raise_()
        self._toast_timer.start(ms)

    def open_group_of(self, key):
        """Seçilen anahtar kapalı bir bölümdeyse bölümü açar."""
        for head, box, keys in self.groups:
            if key in keys and not head.isChecked():
                head.setChecked(True)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Type.FocusIn and obj.property("key"):
            self.picked.emit(obj.property("key"))
        return False

    def set_ref(self, ref):
        """Sabitlenen sonuç: her satırda değerin solunda soluk gösterilir; None kaldırır."""
        self.ref_result = ref
        self.ref_head.setVisible(bool(ref))
        for k, row in self.rows.items():
            row.ref.setVisible(bool(ref))
        self.show_result(self.result, self.err.text() or None, self.notes)

    def show_result(self, result, err, notes=()):
        self.result, self.notes = result, list(notes)
        self.err.setVisible(bool(err))
        self.err.setText(err or "")
        self.verdict.set_notes([] if err else self.notes)
        ref = getattr(self, "ref_result", None)
        for k, row in self.rows.items():
            if not ref:
                continue
            a, b = ref.get(k), result.get(k) if result else None
            row.ref.setText(fmt(a, is_tr()))
            changed = isinstance(a, (int, float)) and isinstance(b, (int, float)) and not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
            changed |= not isinstance(a, (int, float)) and fmt(a, is_tr()) != fmt(b, is_tr())
            row.value.setProperty("changed", bool(changed))
            row.value.style().unpolish(row.value)
            row.value.style().polish(row.value)
        for k, lb in self.vals.items():
            lb.setText(fmt(result.get(k), is_tr()) if result else "—")
            self.rows[k].raw = result.get(k) if result else None
            self.rows[k].fit_value()
        for k, lb in self.f_vals.items():
            o = _defn(self.calc, k)
            lb.setText(f"= {self.calc.show(k, result.get(k), is_tr())}" if result else "")

    def set_sel(self, key):
        if key:
            self.open_group_of(key)
        for k, row in self.rows.items():
            row.set_sel(k == key)
        for k, lb in self.in_labels.items():
            on = k == key
            if lb.property("sel") != on:
                lb.setProperty("sel", on)
                lb.style().unpolish(lb)
                lb.style().polish(lb)
        if key in self.rows:
            sc = self.stack.widget(0)
            if isinstance(sc, QScrollArea):
                sc.ensureWidgetVisible(self.rows[key], 0, 40)


# ------------------------------------------------------------------ ana pencere
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("temir kapıg")
        self.setWindowIcon(QIcon(asset("logo.ico")))
        self.setMinimumSize(980, 620)
        self.cur, self.sel, self.values, self.result, self.error = None, None, {}, {}, None
        self.hist, self.hist_i = [], -1
        self.file, self.dirty, self.note = None, False, ""
        self.pins = {}                    # hesap -> sabitlenen girdiler (karşılaştırma)
        self.undo_stack, self.redo_stack, self._undoing = [], [], False
        self.sec = None
        self._scene_timer = QTimer(self)                  # yazarken 3B sahne her tuşta değil, kısa gecikmeyle kurulur
        self._scene_timer.setSingleShot(True)
        self._scene_timer.setInterval(80)
        self._scene_timer.timeout.connect(self._build_scene)
        if prefs.get("section_v") != 2:                  # 0.7 öncesi: "elec" devre sayfasıydı
            if prefs.get("section") == "elec":
                prefs.set("section", "circuit")
            prefs.set("section_v", 2)
        from .electro.page import ElectroPage
        self.electro = ElectroPage()      # tema değişince build() yeniden kurar; web görünümü korunur
        from .solver_page import SolverPage
        self.solver = SolverPage()        # aynı şekilde korunur (yazılan denklemler kaybolmasın)
        self.solver.changed.connect(self._mark_dirty)
        self.build()
        sec = self.sec
        self.show_calc(self._last_of(sec if sec in CALC_SECS else "mech"), switch=False)
        self._install_shortcuts()
        self._title()
        geo = prefs.get("window_geometry")
        if isinstance(geo, list) and len(geo) == 4:
            self.setGeometry(*geo)
        else:
            self.resize(1320, 800)

    # -- kurulum
    def build(self):
        self._dark_titlebar()
        root = QWidget()
        root.setObjectName("Root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._toolbar())
        outer.addWidget(_divider())

        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.setObjectName("Split")
        self.split.setHandleWidth(1)
        self.split.setChildrenCollapsible(False)
        self.split.addWidget(self._sidebar())
        self.split.addWidget(self._center())
        self.inspector = Inspector()
        self.inspector.setMinimumWidth(320)
        self.inspector.picked.connect(self.select)
        self.inspector.changed.connect(self.on_value)
        self.inspector.reset_req.connect(self.reset)
        self.inspector.copy_req.connect(self.copy)
        self.inspector.pin_req.connect(self.toggle_pin)
        self.inspector.pdf_req.connect(self.export_pdf)
        self.split.addWidget(self.inspector)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([270, 700, 340])
        self.pages = QStackedWidget()
        self.pages.addWidget(self.split)
        self.pages.addWidget(self.electro)
        self.pages.addWidget(self.solver)
        outer.addWidget(self.pages, 1)
        outer.addWidget(_divider())
        outer.addWidget(self._statusbar())
        self.side.setVisible(bool(prefs.get("sidebar", True)))
        self.setCentralWidget(root)
        self.set_mode(prefs.get("mode", "3d") if prefs.get("mode") in ("3d", "2d") else "3d")
        sec = self.sec or prefs.get("section", "mech")
        self._apply_section(sec if sec in SECTIONS else "mech", save=False)

    def _toolbar(self):
        self._tools = []
        bar = QFrame()
        self._bar = bar
        bar.setObjectName("Toolbar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 7, 14, 7)
        lay.setSpacing(4)
        logo = QLabel()
        logo.setPixmap(theme.tinted(asset("logo.png"), 18, self.devicePixelRatioF()))
        lay.addWidget(logo)
        lay.addSpacing(6)
        self._appname = _label("temir kapıg", "AppName")
        lay.addWidget(self._appname)
        lay.addSpacing(10)
        self.btn_file = self._tool("\uE8A5", t("file"))
        self.file_menu = QMenu(self.btn_file)
        self.file_menu.setObjectName("Menu")
        self.file_menu.aboutToShow.connect(self._fill_file_menu)
        self.btn_file.setMenu(self.file_menu)
        lay.addWidget(self.btn_file)
        lay.addSpacing(4)
        self.sec_grp = QButtonGroup(bar)
        self.sec_btns = {}
        for sec, glyph in (("mech", ""), ("elec", ""), ("math", ""), ("solver", ""), ("circuit", "")):
            sb = self._tool(glyph, t(f"sec_{sec}"), checkable=True)
            self.sec_grp.addButton(sb)
            sb.clicked.connect(lambda _c=False, s_=sec: self.set_section(s_))
            lay.addWidget(sb)
            self.sec_btns[sec] = sb
        lay.addSpacing(6)
        lay.addWidget(_divider(True))
        lay.addSpacing(6)
        self._tb_lay, self._tb_from = lay, lay.count()     # buradan sonrası yalnızca hesap bölümlerinde
        b = _icon_btn("", _tip(t("sidebar"), "sidebar"))
        b.clicked.connect(self.toggle_sidebar)
        lay.addWidget(b)
        self.btn_back = _icon_btn("", _tip(t("back"), "back"))
        self.btn_back.clicked.connect(lambda: self.go(-1))
        self.btn_fwd = _icon_btn("", _tip(t("forward"), "forward"))
        self.btn_fwd.clicked.connect(lambda: self.go(1))
        lay.addWidget(self.btn_back)
        lay.addWidget(self.btn_fwd)
        lay.addSpacing(6)
        lay.addWidget(_divider(True))
        lay.addSpacing(6)
        self.mode_grp = QButtonGroup(bar)
        self.mode_btns = {}
        for mode, glyph in (("3d", "\uF158"), ("2d", "\uE8A1")):
            mb = self._tool(glyph, t(f"mode_{mode}"), checkable=True)
            mb.setChecked(prefs.get("mode", "3d") == mode)
            self.mode_grp.addButton(mb)
            mb.clicked.connect(lambda _c=False, m=mode: self.set_mode(m))
            lay.addWidget(mb)
            self.mode_btns[mode] = mb
        self.btn_section = self._tool("\uE8C6", t("section"), checkable=True)
        self.btn_section.toggled.connect(lambda on: self.viewer.set_section(on))
        lay.addWidget(self.btn_section)
        self.btn_play = self._tool("", t("play"), checkable=True)
        self.btn_play.setChecked(bool(prefs.get("anim", True)))
        self.btn_play.toggled.connect(self._play)
        lay.addWidget(self.btn_play)
        lay.addSpacing(6)
        lay.addWidget(_divider(True))
        lay.addSpacing(6)
        view = dict(prefs.get("view") or {})
        self.view_btns = {}
        for key, glyph in (("numbers", ""), ("dims", ""), ("axes", "")):
            tb = self._tool(glyph, t(f"view_{key}"), checkable=True)
            tb.setChecked(view.get(key, True))
            tb.toggled.connect(lambda on, k=key: self.set_view(k, on))
            lay.addWidget(tb)
            self.view_btns[key] = tb
        rb = self._tool("", t("reset"))
        rb.clicked.connect(self.reset)
        lay.addWidget(rb)
        self._rb = rb
        lay.addStretch(1)
        self.search = QLineEdit()
        self.search.setObjectName("Search")
        self.search.setPlaceholderText(t("search"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(230)
        self.search.setTextMargins(26, 0, 4, 0)
        sg = _label("", "SearchGlyph")
        sg.setParent(self.search)
        sg.move(10, 0)
        sg.setFixedHeight(32)
        self.search.textChanged.connect(self.filter_tree)
        lay.addWidget(self.search)
        return bar

    def _tool(self, glyph, text, checkable=False):
        """Simge + yazı düğmesi; pencere daralınca yalnız simge kalır (_fit_toolbar), yazı ipucuna geçer."""
        b = QPushButton()
        b.setObjectName("Tool")
        b.setCheckable(checkable)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        inner = QHBoxLayout(b)
        inner.setContentsMargins(10, 0, 12, 0)
        inner.setSpacing(7)
        tx = _label(text, "ToolText")
        for w in (_label(glyph, "ToolGlyph"), tx):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            inner.addWidget(w)
        full = int(tx.sizeHint().width() + 48)
        b.setMinimumWidth(full)
        self._tools.append((b, tx, inner, full))
        return b

    def _fit_toolbar(self):
        """Dar pencerede araç düğmelerinin yazısını gizler (önce görünüm düğmeleri, sonra hepsi), arama kutusunu
        daraltır; sığınca geri getirir."""
        if not getattr(self, "_tools", None) or not hasattr(self, "search"):
            return
        # yazının gizlenme sırası (küçük önce): görünüm düğmeleri, kesit / oynat, 3B / çizim ve dosya, bölümler
        rank = {b: 1 for b in list(self.view_btns.values()) + [self._rb]}
        rank.update({self.btn_section: 2, self.btn_play: 2})
        rank.update({b: 3 for b in list(self.mode_btns.values()) + [self.btn_file]})
        rank.update({b: 4 for b in self.sec_btns.values()})
        sids = {self.sec_btns[s]: "sec_" + s for s in self.sec_btns}
        sids[self.mode_btns["3d"]] = sids[self.mode_btns["2d"]] = "toggle_mode"

        def apply(level):
            for b, tx, inner, wfull in self._tools:
                show = level < rank.get(b, 3)
                tx.setVisible(show)
                inner.setContentsMargins(10, 0, 12, 0) if show else inner.setContentsMargins(0, 0, 0, 0)
                inner.setAlignment(Qt.AlignmentFlag.AlignLeft if show else Qt.AlignmentFlag.AlignCenter)
                b.setMinimumWidth(wfull if show else 36)
                b.setMaximumWidth(16777215 if show else 36)
                sid = sids.get(b)
                b.setToolTip(_tip(tx.text(), sid) if sid else ("" if show else tx.text()))
            self.search.setFixedWidth(230 if level < 2 else 170)
            self._appname.setVisible(level < 3 or self.width() > 900)
            self._bar.layout().invalidate()
            return self._bar.layout().minimumSize().width()
        w = self.width()
        for level in (0, 1, 2, 3, 4):
            if apply(level) <= w or level == 4:
                break

    def _sidebar(self):
        self.side = QFrame()
        self.side.setObjectName("Side")
        self.side.setMinimumWidth(250)
        lay = QVBoxLayout(self.side)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QHBoxLayout()
        head.setContentsMargins(14, 10, 10, 8)
        head.addWidget(_label(t("courses"), "SideHead"))
        head.addStretch(1)
        lay.addLayout(head)
        self.tree = QTreeWidget()
        self.tree.setObjectName("Tree")
        self.tree.setColumnCount(2)
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.setFrameShape(QFrame.Shape.NoFrame)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_menu)
        self.tree_items, self.part_items, self.mod_items = {}, {}, {}
        bold = QFont()
        bold.setWeight(QFont.Weight.DemiBold)
        self._bold = bold
        self.fav_item = QTreeWidgetItem([t("favorites"), ""])        # sık kullanılanlar (varsa en üstte)
        self.fav_item.setData(0, Qt.ItemDataRole.UserRole, ("mod", "_fav"))
        self.fav_item.setFont(0, bold)
        self.fav_item.setFlags(self.fav_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        self.fav_item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.tree.addTopLevelItem(self.fav_item)
        closed = set(prefs.get("tree_closed") or [])
        for mid, name in calc.MODULES:
            items = calc.in_module(mid)
            if not items:                                  # boş modül gösterilmez
                continue
            mi = QTreeWidgetItem([tr(name), str(len(items))])
            mi.setData(0, Qt.ItemDataRole.UserRole, ("mod", mid))
            mi.setFont(0, bold)
            mi.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            mi.setFlags(mi.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.tree.addTopLevelItem(mi)
            self.mod_items[mid] = mi
            for c in items:
                ci = QTreeWidgetItem([tr(c.name), code(c)])
                ci.setData(0, Qt.ItemDataRole.UserRole, ("calc", c.id))
                ci.setToolTip(0, tr(c.name))
                ci.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                mi.addChild(ci)
                self.tree_items[c.id] = ci
                for n, key in enumerate(diagrams.keys(c.id), 1):
                    d = _defn(c, key)
                    nm = tr(c.part_name(key) or (d.name if d else key))
                    pi = QTreeWidgetItem([f"{CIRCLED[n - 1] if n <= len(CIRCLED) else n}  {nm}", ""])
                    pi.setData(0, Qt.ItemDataRole.UserRole, ("part", c.id, key))
                    pi.setToolTip(0, nm)
                    pi.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    ci.addChild(pi)
                    self.part_items[(c.id, key)] = pi
            mi.setExpanded(mid not in closed)
        self.tree.itemClicked.connect(self.on_tree)
        lay.addWidget(self.tree, 1)
        lay.addWidget(_divider())
        foot = QHBoxLayout()
        foot.setContentsMargins(14, 7, 14, 7)
        self.side_n = _label("", "Faint")
        foot.addWidget(self.side_n)
        foot.addStretch(1)
        self.side_m = _label("", "Faint")
        foot.addWidget(self.side_m)
        lay.addLayout(foot)
        return self.side

    def _fill_favs(self):
        """Sık kullanılanlar grubu: geçerli bölümdeki favoriler; yoksa grup gizli."""
        it = self.fav_item
        it.takeChildren()
        sec = self.sec if self.sec in CALC_SECS else "mech"
        favs = [cid for cid in (prefs.get("favorites") or [])
                if cid in calc.BY_ID and calc.section_of(calc.BY_ID[cid].module) == sec]
        for cid in favs:
            c = calc.BY_ID[cid]
            ci = QTreeWidgetItem([tr(c.name), code(c)])
            ci.setData(0, Qt.ItemDataRole.UserRole, ("calc", cid))
            ci.setToolTip(0, tr(c.name))
            ci.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            it.addChild(ci)
        it.setText(1, str(len(favs)) if favs else "")
        it.setHidden(not favs)
        it.setExpanded("_fav" not in set(prefs.get("tree_closed") or []))

    def toggle_favorite(self, cid):
        favs = [x for x in (prefs.get("favorites") or []) if x in calc.BY_ID]
        if cid in favs:
            favs.remove(cid)
        else:
            favs.append(cid)
        prefs.set("favorites", favs)
        self._fill_favs()
        self.filter_tree(self.search.text())

    def _tree_menu(self, pos):
        item = self.tree.itemAt(pos)
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        m = QMenu(self.tree)
        m.setObjectName("Menu")
        if data and data[0] in ("calc", "part"):
            cid = data[1]
            m.addAction(t("open"), lambda: self.show_calc(cid))
            fav = cid in (prefs.get("favorites") or [])
            m.addAction(t("fav_remove" if fav else "fav_add"), lambda: self.toggle_favorite(cid))
        else:
            m.addAction(t("expand_all"), lambda: self._expand_modules(True))
            m.addAction(t("collapse_all"), lambda: self._expand_modules(False))
        m.exec(self.tree.viewport().mapToGlobal(pos))

    def _expand_modules(self, on):
        for mid, mi in list(self.mod_items.items()) + [("_fav", self.fav_item)]:
            if not mi.isHidden():
                mi.setExpanded(on)
        self._save_tree_state()

    def _save_tree_state(self):
        closed = {mid for mid, mi in self.mod_items.items() if not mi.isExpanded()}
        if not self.fav_item.isExpanded():
            closed.add("_fav")
        old = set(prefs.get("tree_closed") or [])
        # gizli (öbür bölümdeki) modüllerin durumu korunur
        keep = {m for m in old if m in self.mod_items and self.mod_items[m].isHidden()}
        prefs.set("tree_closed", sorted((closed - {m for m, mi in self.mod_items.items() if mi.isHidden()}) | keep))

    def _center(self):
        box = QFrame()
        box.setObjectName("Center")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        from .viewer3d import Viewer3D
        self.views = QStackedWidget()
        self.viewer = Viewer3D()
        self.viewer.set_opts(prefs.get("view") or {})
        self.viewer.set_playing(bool(prefs.get("anim", True)))
        self.viewer.picked.connect(self.select)
        self.viewer.zoomed.connect(self._zoom_shown)
        self.canvas = Canvas()
        self.canvas.picked.connect(self.select)
        self.canvas.zoomed.connect(self._zoom_shown)
        self.canvas.menu_req.connect(lambda pos: self._view_menu(pos, False))
        self.viewer.menu_req.connect(lambda pos: self._view_menu(pos, True))
        self.views.addWidget(self.viewer)
        self.views.addWidget(self.canvas)
        lay.addWidget(self.views, 1)
        lay.addWidget(_divider())
        bar = QFrame()
        bar.setObjectName("CanvasBar")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 5, 12, 5)
        bl.setSpacing(8)
        self.ex_box = QWidget()
        el = QHBoxLayout(self.ex_box)
        el.setContentsMargins(0, 0, 0, 0)
        el.setSpacing(8)
        el.addWidget(_label("\uE8B9", "BarGlyph"))
        el.addWidget(_label(t("explode"), "Small"))
        self.exslider = QSlider(Qt.Orientation.Horizontal)
        self.exslider.setObjectName("Zoom")
        self.exslider.setRange(0, 100)
        self.exslider.setMinimumWidth(60)
        self.exslider.setMaximumWidth(150)
        self.exlabel = _label("0%", "Small")
        self.exlabel.setFixedWidth(36)
        self.exslider.valueChanged.connect(self._explode)
        el.addWidget(self.exslider)
        el.addWidget(self.exlabel)
        el.addSpacing(8)
        self.vcombo = QComboBox()
        self.vcombo.setObjectName("ViewCombo")
        for k in ("iso", "front", "top", "side"):
            self.vcombo.addItem(t(f"v_{k}"), k)
        self.vcombo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.vcombo.ensurePolished()
        self.vcombo.setMinimumWidth(self.vcombo.sizeHint().width())
        self.vcombo.activated.connect(lambda i: self.viewer.set_view(self.vcombo.itemData(i)))
        el.addWidget(self.vcombo)
        bl.addWidget(self.ex_box)
        self.zbox = QWidget()
        zl = QHBoxLayout(self.zbox)
        zl.setContentsMargins(0, 0, 0, 0)
        zl.setSpacing(8)
        zl.addWidget(_label("\uE8A3", "BarGlyph"))
        zl.addWidget(_label(t("zoom"), "Small"))
        self.zslider = QSlider(Qt.Orientation.Horizontal)
        self.zslider.setObjectName("Zoom")
        self.zslider.setRange(40, 600)
        self.zslider.setValue(100)
        self.zslider.setMinimumWidth(60)
        self.zslider.setMaximumWidth(160)
        self.zslider.valueChanged.connect(lambda v: self.canvas.set_zoom(v / 100) if abs(v / 100 - self.canvas.zoom) > 0.004 else None)
        zl.addWidget(self.zslider)
        bl.addWidget(self.zbox)
        self.zlabel = _label("100%", "Small")
        self.zlabel.setFixedWidth(44)
        bl.addWidget(self.zlabel)
        bl.addSpacing(10)
        self.hint = ElideLabel(t("hint"))
        self.hint.setObjectName("Faint")
        self.hint.setMinimumWidth(0)
        self.hint.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        bl.addWidget(self.hint, 1)
        fit = QPushButton(t("fit"))
        fit.setObjectName("Flat")
        fit.setCursor(Qt.CursorShape.PointingHandCursor)
        fit.clicked.connect(lambda: (self.viewer.fit() if self.views.currentIndex() == 0 else self.canvas.fit()))
        bl.addWidget(fit)
        lay.addWidget(bar)
        return box

    def _statusbar(self):
        bar = QFrame()
        bar.setObjectName("Status")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 4, 14, 4)
        lay.setSpacing(18)
        self.st_left = _label("", "Faint")
        self.st_left.setMinimumWidth(0)
        self.st_left.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(self.st_left, 3)
        self.st_sel = _label("", "Faint")
        self.st_sel.setMinimumWidth(0)
        self.st_sel.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.st_sel.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(self.st_sel, 2)
        self.st_hint = _label(t("st_hint"), "Faint")
        self.st_hint.setToolTip(t("m_shortcuts"))
        lay.addWidget(self.st_hint)
        lay.addWidget(_label(f"temir kapıg {__version__}", "Faint"))
        return bar

    # -- hesap / seçim
    def _last_of(self, sec):
        """Bölümde son açılan hesap; yoksa bölümün ilk hesabı."""
        cid = (prefs.get("sec_last") or {}).get(sec)
        if sec == "mech" and cid is None:
            cid = prefs.get("last_calc")
        if cid in calc.BY_ID and calc.section_of(calc.BY_ID[cid].module) == sec:
            return cid
        if sec == "mech" and "spur_pair" in calc.BY_ID:
            return "spur_pair"
        mods = calc.modules_in(sec)
        return calc.in_module(mods[0][0])[0].id if mods else "spur_pair"

    def show_calc(self, cid, push=True, switch=True):
        """Hesabı açar. switch: hesap başka bölümdeyse o bölüme geçilir (tema yenilemesinde False)."""
        c = calc.BY_ID[cid]
        sec = calc.section_of(c.module)
        if switch and self.sec != sec:
            self._apply_section(sec)
        if push:
            if self.cur is not None and self.cur.id == cid:
                return
            self.hist = self.hist[:self.hist_i + 1] + [cid]
            self.hist_i = len(self.hist) - 1
        self.cur, self.sel = c, None
        prefs.set("last_calc", cid)
        last = dict(prefs.get("sec_last") or {})
        last[sec] = cid
        prefs.set("sec_last", last)
        saved = (prefs.get("inputs") or {}).get(cid) or {}
        self.values = c.defaults()
        self.values.update(c.coerce(saved))          # bozuk / eski kayıt girdisi atlanır, varsayılan kalır
        self.inspector.build(c, self.values)
        self.canvas.pan = QPointF()
        self.canvas.set_zoom(1.0)
        self.canvas.sel = None
        self._calc_changed = True
        it = self.tree_items[cid]
        for ci in self.tree_items.values():               # yalnız açık hesabın parçaları görünsün
            if ci is not it and ci.isExpanded():
                ci.setExpanded(False)
        mi = self.mod_items.get(c.module)
        if mi is not None and not mi.isExpanded():
            mi.setExpanded(True)
            self._save_tree_state()
        it.setExpanded(True)
        self.tree.setCurrentItem(it)
        mod = dict(calc.MODULES)[c.module]
        self.st_left.setText(f"{t('sec_' + sec)}  ›  {tr(mod)}  ›  {tr(c.name)}  ·  {code(c)}")
        self.btn_back.setEnabled(self.hist_i > 0)
        self.btn_fwd.setEnabled(self.hist_i < len(self.hist) - 1)
        self.mode_btns["2d"].setEnabled(cid in diagrams.DIAGRAMS)
        self.mode_btns["3d"].setEnabled(scene3d.has(cid))
        self.set_mode(prefs.get("mode", "3d") if prefs.get("mode") in ("3d", "2d") else "3d", save=False)
        self.recompute()
        self._apply_pin()
        self.select(None)

    @property
    def panel(self):
        """Testler için: açık hesabın inceleme paneli."""
        return self.inspector

    def recompute(self, scene_now=True):
        """Sonuçlar, uygunluk, 2B çizim ve ağaçtaki değerler hemen; 3B sahne yazarken kısa gecikmeyle (scene_now=False)."""
        c = self.cur
        try:
            self.result, self.error = c.run(self.values), None
        except CalcError as e:
            self.result, self.error = {}, tr(e.pair)
        except (ValueError, ZeroDivisionError, OverflowError):
            self.result, self.error = {}, t("invalid")
        self.notes = checks.run(c, self.values, self.result) if not self.error else []
        self.inspector.show_result(self.result, self.error, self.notes)
        self.canvas.set_data(c, dict(self.values), self.result, self.error)
        if scene_now:
            self._build_scene()
        else:
            self._scene_timer.start()
        units = {o.key: o.unit for o in c.outputs}
        units.update({i.key: i.unit for i in c.inputs})
        for key in diagrams.keys(c.id):
            x = self.result.get(key, self.values.get(key)) if self.result else None
            txt = c.show(key, x, is_tr()) if x is not None else "—"
            it = self.part_items[(c.id, key)]
            it.setText(1, txt if len(txt) <= 14 else txt[:13].rstrip() + "…")   # uzun metin adı sıkıştırmasın
            it.setToolTip(1, txt)

    def _build_scene(self):
        self._scene_timer.stop()
        c = self.cur
        if c is None:
            return
        S = scene3d.build(c, dict(self.values), self.result, is_tr()) if scene3d.has(c.id) else None
        self.viewer.set_scene(S, calc_changed=getattr(self, "_calc_changed", True))
        self._calc_changed = False

    def on_value(self, key, val):
        old = self.values.get(key)
        if not self._undoing and old is not None and old != val:
            now = time.monotonic()
            top = self.undo_stack[-1] if self.undo_stack else None
            if top and top[0] == self.cur.id and top[1] == key and now - top[4] < 1.2:
                self.undo_stack[-1] = (top[0], key, top[2], val, now)     # yazarken tek adım
            else:
                self.undo_stack.append((self.cur.id, key, old, val, now))
                del self.undo_stack[:-200]
            self.redo_stack.clear()
        if old != val:
            self._mark_dirty()
        self.values[key] = val
        self.inspector.update_visible(self.values)
        allv = dict(prefs.get("inputs") or {})
        allv[self.cur.id] = copy.deepcopy(self.values)
        prefs.set("inputs", allv)
        self.recompute(scene_now=False)

    def select(self, key):
        self.sel = key
        self.canvas.set_sel(key)
        self.viewer.set_sel(key)
        self.inspector.set_sel(key)
        pi = self.part_items.get((self.cur.id, key)) if key else None
        self.tree.setCurrentItem(pi or self.tree_items[self.cur.id])
        d = _defn(self.cur, key) if key else None
        pn = self.cur.part_name(key) if key else None
        self.st_sel.setText(tr(pn) if pn else (tr(d.name) if d else t("nothing_selected")))

    def on_tree(self, item, _col):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        if data[0] == "mod":
            item.setExpanded(not item.isExpanded())
            self._save_tree_state()
        elif data[0] == "calc":
            self.show_calc(data[1])
        elif data[0] == "part":
            if self.cur.id != data[1]:
                self.show_calc(data[1])
            self.select(None if self.sel == data[2] else data[2])

    def go(self, step):
        i = self.hist_i + step
        if 0 <= i < len(self.hist):
            self.hist_i = i
            self.show_calc(self.hist[i], push=False)

    def reset(self):
        for i in self.cur.inputs:
            self.inspector.spins[i.key].setValue(i.default)

    def copy(self):
        c = self.cur
        lines = [f"{tr(c.name)} ({code(c)})"]
        for i in c.inputs:
            val = i.text(self.values[i.key], is_tr())
            lines.append(f"{tr(i.name)}  {i.sym + ' = ' if i.sym else ''}{val}".rstrip())
        lines.append("")
        for o in c.outputs:
            v = c.show(o.key, self.result.get(o.key), is_tr()) if self.result else "—"
            lines.append(f"{tr(o.name)}  {o.sym + ' = ' if o.sym else ''}{v}".rstrip())
        QGuiApplication.clipboard().setText("\n".join(lines))
        b = self.inspector.btn_copy
        b.setText(t("copied"))
        QTimer.singleShot(1500, lambda: b.setText(t("copy")))

    # -- görünüm
    def set_view(self, key, on):
        view = dict(prefs.get("view") or {})
        view[key] = on
        prefs.set("view", view)
        self.canvas.opts = view
        self.canvas.update()
        self.viewer.set_opts(view)

    def _play(self, on):
        prefs.set("anim", on)
        self.viewer.set_playing(on)

    def set_mode(self, mode, save=True):
        if save:
            prefs.set("mode", mode)
        if self.cur is not None and not scene3d.has(self.cur.id):
            mode = "2d"                                   # yalnız 2B çizimi olan hesap (elektrik / elektronik)
        elif self.cur is not None and self.cur.id not in diagrams.DIAGRAMS:
            mode = "3d"                                   # yalnız 3B'si olan hesap (dişliler)
        is3d = mode == "3d"
        self.views.setCurrentIndex(0 if is3d else 1)
        self.mode_btns[mode].setChecked(True)
        self.btn_section.setEnabled(is3d)
        self.btn_play.setEnabled(is3d)
        self.ex_box.setVisible(is3d)
        self.zbox.setVisible(not is3d)
        self.hint.setText(t("hint3d" if is3d else "hint"))
        self._zoom_shown(self.viewer.zoomf if is3d else self.canvas.zoom)

    def _explode(self, v):
        self.exlabel.setText(f"{v}%")
        self.viewer.set_explode(v / 100)

    def _zoom_shown(self, z):
        self.zlabel.setText(f"{round(z * 100)}%")
        self.zslider.blockSignals(True)
        self.zslider.setValue(round(z * 100))
        self.zslider.blockSignals(False)

    def toggle_sidebar(self):
        on = not self.side.isVisible()
        self.side.setVisible(on)
        prefs.set("sidebar", on)

    def filter_tree(self, text):
        """Ağaç süzgeci: Türkçe harf duyarsız (ı/i, ş/s, ğ/g, ç/c, ö/o, ü/u); hesap adı, kodu, parça adları."""
        toks = fold(text).split()
        sec = self.sec if self.sec in CALC_SECS else "mech"

        def hit(*texts):
            hay = fold(" ".join(texts))
            return all(tk in hay for tk in toks)
        for mid, mi in self.mod_items.items():
            in_sec = calc.section_of(mid) == sec
            mod_hit = bool(toks) and hit(mi.text(0))
            any_vis = False
            for j in range(mi.childCount()):
                ci = mi.child(j)
                parts = [ci.child(k).text(0) for k in range(ci.childCount())]
                vis = not toks or mod_hit or hit(ci.text(0), ci.text(1), ci.text(1).replace("-", ""), *parts)
                ci.setHidden(not vis)
                any_vis |= vis
            mi.setHidden(not (in_sec and any_vis))
            if toks and any_vis and in_sec:
                mi.setExpanded(True)
        fav_any = False
        for j in range(self.fav_item.childCount()):
            ci = self.fav_item.child(j)
            vis = not toks or hit(ci.text(0), ci.text(1))
            ci.setHidden(not vis)
            fav_any |= vis
        self.fav_item.setHidden(not fav_any)
        if not toks:
            closed = set(prefs.get("tree_closed") or [])
            for mid, mi in self.mod_items.items():
                mi.setExpanded(mid not in closed or (self.cur is not None and self.cur.module == mid))

    def set_section(self, sec, save=True):
        """Bölüm düğmesi / Ctrl+1-3: Makine, Elektrik Elektronik (aynı çalışma alanı, kendi modülleri) ya da Devre
        (web devre simülatörü). Hesap bölümüne geçince o bölümde son açılan hesap gelir."""
        sec = sec if sec in SECTIONS else "mech"
        self._apply_section(sec, save)
        if sec in CALC_SECS and (self.cur is None or calc.section_of(self.cur.module) != sec):
            self.show_calc(self._last_of(sec))

    def _apply_section(self, sec, save=True):
        """Görünürlük: sayfa, araç çubuğunun hesap kısmı, ağaçtaki modüller, kısayollar."""
        self.sec = sec
        work = sec in CALC_SECS
        self.pages.setCurrentIndex(PAGE.get(sec, 0))
        self.sec_btns[sec].setChecked(True)
        for i in range(self._tb_from, self._tb_lay.count()):
            w = self._tb_lay.itemAt(i).widget()
            if w is not None:
                w.setVisible(work)
        for w in (self.st_left, self.st_sel):
            w.setVisible(work)
        if work:
            self._fill_favs()
            self.filter_tree(self.search.text())
            mods = calc.modules_in(sec)
            self.side_n.setText(t("n_calcs", n=sum(len(calc.in_module(m)) for m, _ in mods)))
            self.side_m.setText(f"{len(mods)} {t('n_courses')}")
        for sid, scs in getattr(self, "_shortcuts", {}).items():
            scope = shortcuts.by_id()[sid][3]
            for sc in scs:
                sc.setEnabled(work or scope == "app")
        if save:
            prefs.set("section", sec)
        self._fit_toolbar()

    # -- dosya (.tmrkpg)
    def _fill_file_menu(self):
        """Dosya menüsü. Kısayollar yalnız yazı olarak (asıl kısayol pencerede: QShortcut, belirsizlik olmasın)."""
        m = self.file_menu
        m.clear()

        def add(text, fn, sid=None, menu=m):
            keys = shortcuts.keys_of(sid) if sid else ()
            label = text.replace("&", "&&") + ("\t" + shortcuts.native(keys[0]) if keys else "")
            return menu.addAction(label, lambda f=fn: f())
        add(t("f_new"), self.new_file, "new")
        add(t("f_open"), self.open_file, "open")
        add(t("f_save"), self.save_file, "save")
        add(t("f_save_as"), self.save_as, "save_as")
        recent = [p for p in (prefs.get("recent") or []) if os.path.isfile(p)]
        if recent:
            sub = m.addMenu(t("f_recent"))
            sub.setObjectName("Menu")
            for path in recent[:8]:
                sub.addAction(os.path.basename(path).replace("&", "&&"), lambda p=path: self.open_file(p)).setToolTip(path)
        m.addSeparator()
        work = self.sec in CALC_SECS
        add(t("report"), self.export_pdf, "report").setEnabled(work)
        if self.available("project_report"):
            add(t("m_project_report"), self.export_project_report, "project_report").setEnabled(work)
        if self.available("csv"):
            add(t("m_csv"), self.export_csv).setEnabled(work)
        if self.available("verify"):
            m.addSeparator()
            add(t("m_verify"), self.open_verify, "verify")
        m.addSeparator()
        add(t("m_palette"), self.open_palette, "palette")
        add(t("m_shortcuts"), self.show_shortcuts, "help")

    def _title(self):
        name = project.title(self.file)
        mark = " •" if self.dirty and self.file else ""
        self.setWindowTitle(f"{name}{mark} — temir kapıg" if name else "temir kapıg")

    def _mark_dirty(self):
        if not self.dirty:
            self.dirty = True
            self._title()

    def _remember(self, path):
        rec = [p for p in (prefs.get("recent") or []) if os.path.normcase(p) != os.path.normcase(path)]
        prefs.set("recent", [path] + rec[:9])

    def _ask_save(self):
        """Kaydedilmemiş değişiklik varsa sorar; devam edilebilirse True."""
        if not (self.dirty and self.file):
            return True
        r = QMessageBox.question(self, "temir kapıg", t("f_ask", name=project.title(self.file)),
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                 | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Save)
        if r == QMessageBox.StandardButton.Save:
            return self.save_file()
        return r == QMessageBox.StandardButton.Discard

    def _dialog_dir(self):
        if self.file:
            return os.path.dirname(self.file)
        return prefs.get("file_dir") or os.path.join(os.path.expanduser("~"), "Documents")

    def new_file(self):
        if not self._ask_save():
            return
        self.file, self.dirty, self.note, self.pins = None, False, "", {}
        prefs.set("inputs", {})
        self.undo_stack.clear()
        self.redo_stack.clear()
        cid = self.cur.id
        self.cur = None
        self.show_calc(cid, push=False)
        self._title()

    def open_file(self, path=None):
        if not self._ask_save():
            return False
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, t("f_open"), self._dialog_dir(), t("f_filter"))
            if not path:
                return False
        try:
            d = project.load(path)
        except project.ProjectError as e:
            QMessageBox.warning(self, "temir kapıg", tr(e.pair))
            return False
        prefs.set("inputs", d["inputs"])
        prefs.set("file_dir", os.path.dirname(path))
        self.file, self.dirty, self.note, self.pins = path, False, d["note"], d["pins"]
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._remember(path)
        self.set_section("mech")
        self.cur = None
        self.show_calc(d["calc"] or "spur_pair")
        if d.get("solver"):
            self.solver.set_state(d["solver"])
        self._title()
        return True

    def save_file(self):
        if not self.file:
            return self.save_as()
        return self._write(self.file)

    def save_as(self):
        base = project.title(self.file) or tr(self.cur.name)
        path, _ = QFileDialog.getSaveFileName(self, t("f_save_as"), os.path.join(self._dialog_dir(), base + project.EXT),
                                              t("f_filter"))
        if not path:
            return False
        return self._write(path)

    def _write(self, path):
        data = project.dump(self.cur.id, prefs.get("inputs") or {}, self.pins, self.note, self.solver.state())
        try:
            path = project.save(path, data)
        except OSError as e:
            QMessageBox.warning(self, "temir kapıg", t("f_write_err", err=e.strerror or str(e)))
            return False
        self.file, self.dirty = path, False
        prefs.set("file_dir", os.path.dirname(path))
        self._remember(path)
        self._title()
        return True

    # -- geri al, sabitle
    def undo(self):
        self._step(self.undo_stack, self.redo_stack, True)

    def redo(self):
        self._step(self.redo_stack, self.undo_stack, False)

    def _step(self, src, dst, back):
        if not src or self.pages.currentIndex() != 0:
            return
        item = src.pop()
        cid, key, old, new, _ = item
        dst.append(item)
        if self.cur.id != cid:
            self.show_calc(cid)
        self._undoing = True
        try:
            self.inspector.spins[key].setValue(old if back else new)
        finally:
            self._undoing = False
        self.select(key)

    def toggle_pin(self):
        cid = self.cur.id
        if cid in self.pins:
            del self.pins[cid]
        else:
            self.pins[cid] = copy.deepcopy(self.values)
        self._mark_dirty()
        self._apply_pin()

    def _apply_pin(self):
        pin = self.pins.get(self.cur.id)
        ref = None
        if pin:
            try:
                ref = self.cur.run(pin)
            except (CalcError, ValueError, ZeroDivisionError, OverflowError):
                ref = None
        b = self.inspector.btn_pin
        b.setChecked(bool(pin))
        b.setText("\uE77A" if pin else "\uE718")
        b.setToolTip(_tip(t("unpin" if pin else "pin"), "pin"))
        self.inspector.set_ref(ref)

    def export_pdf(self):
        if self.sec not in CALC_SECS:
            return
        from . import report
        report.export(self)

    # -- rapor, doğrulama (başka modüller: yoksa / yarımsa menü öğesi gizlenir, pencere kırılmaz)
    def available(self, what):
        """İsteğe bağlı özellik var mı: project_report, csv, verify, procedures."""
        try:
            if what == "project_report":
                import inspect
                from . import report
                return "project" in inspect.signature(report.export).parameters
            if what == "csv":
                from . import report
                return callable(getattr(report, "export_csv", None)) or callable(getattr(report, "write_csv", None))
            if what in ("verify", "procedures"):
                from . import verify
                return callable(getattr(verify, "open_dialog", None))
        except Exception:                                 # noqa: BLE001  (yarım modül)
            return False
        return True

    def export_project_report(self):
        if self.sec not in CALC_SECS or not self.available("project_report"):
            return
        from . import report
        report.export(self, project=True)

    def export_csv(self):
        if self.sec not in CALC_SECS or not self.available("csv"):
            return
        from . import report
        if callable(getattr(report, "export_csv", None)):
            report.export_csv(self)
            return
        base = project.title(self.file) or tr(self.cur.name)
        path, _ = QFileDialog.getSaveFileName(self, t("m_csv"), os.path.join(self._dialog_dir(), base + ".csv"),
                                              "CSV (*.csv)")
        if not path:
            return
        try:
            report.write_csv(path, self)
        except OSError as e:
            QMessageBox.warning(self, "temir kapıg", t("f_write_err", err=e.strerror or str(e)))
            return
        self.inspector.toast(t("saved_x", x=os.path.basename(path)))

    def open_verify(self, page="cases"):
        if not self.available("verify"):
            return
        from . import verify
        verify.open_dialog(self, page=page)

    # -- kısayollar, komut paleti
    def _handlers(self):
        return {
            "palette": self.open_palette, "help": self.show_shortcuts, "fullscreen": self.toggle_fullscreen,
            "sec_mech": lambda: self.set_section("mech"), "sec_elec": lambda: self.set_section("elec"),
            "sec_math": lambda: self.set_section("math"), "sec_solver": lambda: self.set_section("solver"),
            "sec_circuit": lambda: self.set_section("circuit"),
            "back": lambda: self.go(-1), "forward": lambda: self.go(1), "search": self.focus_search,
            "sidebar": self.toggle_sidebar, "new": self.new_file, "open": lambda: self.open_file(),
            "save": self.save_file, "save_as": self.save_as, "report": self.export_pdf,
            "project_report": self.export_project_report, "verify": self.open_verify,
            "focus_input": self.focus_input, "copy_results": self.copy, "pin": self.toggle_pin,
            "undo": self.undo, "redo": self.redo, "toggle_mode": self.toggle_mode,
            "fit": self.view_fit, "zoom_in": lambda: self.view_zoom(1.15), "zoom_out": lambda: self.view_zoom(1 / 1.15),
        }

    def _install_shortcuts(self):
        """Tek tablodan (shortcuts.SHORTCUTS) QShortcut'lar. Esc keyPressEvent'te (odaklı alana göre)."""
        self._shortcuts = {}
        h = self._handlers()
        for sid, keys, _grp, scope, _name, _pal in shortcuts.SHORTCUTS:
            if scope == "none" or sid not in h:
                continue
            lst = []
            for k in keys:
                sc = QShortcut(QKeySequence(k), self)
                sc.setContext(Qt.ShortcutContext.WindowShortcut)
                sc.activated.connect(h[sid])
                lst.append(sc)
            self._shortcuts[sid] = lst
        self._apply_section(self.sec, save=False)

    def _calc_page(self):
        return self.sec in CALC_SECS and self.cur is not None

    def focus_search(self):
        if not self._calc_page():
            return
        if not self.side.isVisible():
            self.toggle_sidebar()
        self.search.setFocus()
        self.search.selectAll()

    def focus_input(self):
        if self._calc_page():
            self.inspector.focus_first()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            if getattr(self, "_was_max", False):
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self._was_max = self.isMaximized()
            self.showFullScreen()

    def toggle_mode(self):
        if not self._calc_page():
            return
        cid = self.cur.id
        if cid in diagrams.DIAGRAMS and scene3d.has(cid):
            self.set_mode("2d" if self.views.currentIndex() == 0 else "3d")

    def view_fit(self):
        if not self._calc_page():
            return
        if self.views.currentIndex() == 0:
            self.viewer.fit()
        else:
            self.canvas.fit()

    def view_zoom(self, k):
        if not self._calc_page():
            return
        if self.views.currentIndex() == 0:
            self.viewer.zoom_by(k)
        else:
            self.canvas.set_zoom(self.canvas.zoom * k)

    def show_shortcuts(self):
        dlg = shortcuts.ShortcutsDialog(self, available=self._sc_available)
        dlg.exec()

    def _sc_available(self, sid):
        if sid == "verify":
            return self.available("verify")
        if sid == "project_report":
            return self.available("project_report")
        return True

    def toggle_theme(self):
        dark = theme.is_dark()
        prefs.set("theme", prefs.get("light_variant", "white") if dark else prefs.get("dark_variant", "amoled"))
        self._restyle_all()

    def toggle_language(self):
        prefs.set("language", "en" if is_tr() else "tr")
        self._restyle_all()

    def _restyle_all(self):
        if theme.manager.window is self:
            theme.manager.apply()
            return
        app = QApplication.instance()
        if app:
            app.setStyleSheet(theme.stylesheet())
        self.restyle()

    def palette_entries(self):
        """Komut paleti girdileri: eylemler (kısayol tablosundan), hesaplar, numaralı parçalar."""
        from .palette_cmd import Entry
        out = []
        h = self._handlers()
        sec_names = {s: t("sec_" + s) for s in SECTIONS}
        for sid, keys, _grp, scope, name, pal in shortcuts.SHORTCUTS:
            if not pal or sid not in h or not self._sc_available(sid):
                continue
            if scope == "calc" and self.sec not in CALC_SECS:
                continue
            out.append(Entry(f"act:{sid}", "action", tr(name), hint=shortcuts.native(keys[0]) if keys else "",
                             run=h[sid], glyph="\ue76c"))
        extra = [("theme", t("theme_light" if theme.is_dark() else "theme_dark"), self.toggle_theme, "tema theme"),
                 ("lang", t("lang_to_en" if is_tr() else "lang_to_tr"), self.toggle_language, "dil language"),
                 ("csv", t("m_csv"), self.export_csv, "csv"),
                 ("procedures", t("m_procedures"), lambda: self.open_verify("procedures"), "test prosedur"),
                 ("go_3d", t("go_3d"), lambda: self.set_mode("3d"), "3d 3b"),
                 ("go_2d", t("go_2d"), lambda: self.set_mode("2d"), "2d 2b cizim drawing"),
                 ("reset", t("reset_inputs"), self.reset, "sifirla reset varsayilan")]
        for aid, title, fn, words in extra:
            if aid in ("csv", "procedures") and not self.available(aid):
                continue
            if aid in ("csv", "go_3d", "go_2d", "reset") and not self._calc_page():
                continue
            if aid == "go_3d" and not scene3d.has(self.cur.id):
                continue
            if aid == "go_2d" and self.cur.id not in diagrams.DIAGRAMS:
                continue
            out.append(Entry(f"act:{aid}", "action", title, run=fn, words=words, glyph="\ue76c"))
        mods = dict(calc.MODULES)
        for c in calc.CALCS:
            sec = calc.section_of(c.module)
            mod = mods.get(c.module, ("", ""))
            words = [c.name[-1], mod[-1], c.id, code(c).replace("-", ""), sec_names[sec]]
            for x in c.inputs + c.outputs:
                words += [x.sym, x.sym.replace("_", ""), *x.name] if x.sym else [*x.name]
            out.append(Entry(f"calc:{c.id}", "calc", tr(c.name), sub=tr(mod), hint=code(c),
                             run=lambda cid=c.id: self.show_calc(cid), words=" ".join(words), glyph="\ue8ef"))
            for n, key in enumerate(diagrams.keys(c.id), 1):
                d = _defn(c, key)
                pn = c.part_name(key) or (d.name if d else (key, key))
                num = CIRCLED[n - 1] if n <= len(CIRCLED) else str(n)
                out.append(Entry(f"part:{c.id}:{key}", "part", tr(pn), sub=tr(c.name), hint=num,
                                 run=lambda cid=c.id, k=key: self._open_part(cid, k),
                                 words=" ".join([*pn, key, d.sym if d else "", t("part")]), glyph="\ue7c3"))
        return out

    def _open_part(self, cid, key):
        if self.cur is None or self.cur.id != cid:
            self.show_calc(cid)
        self.select(key)

    def open_palette(self):
        from .palette_cmd import CommandPalette
        old = getattr(self, "_palette", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        self._palette = CommandPalette(self, self.palette_entries(), t("pal_hint"))
        self._palette.popup()

    # -- görünüm menüsü (sağ tık), görüntüyü kopyala / kaydet
    def view_image(self, is3d=None):
        is3d = self.views.currentIndex() == 0 if is3d is None else is3d
        if is3d:
            try:
                return self.viewer.gl.image(2)
            except Exception:                             # noqa: BLE001
                return None
        return self.canvas.grab().toImage()

    def _view_menu(self, pos, is3d):
        m = QMenu(self)
        m.setObjectName("Menu")
        keys = shortcuts.keys_of("fit")
        m.addAction(t("fit") + f"\t{shortcuts.native(keys[0])}", self.view_fit)
        if is3d:
            sub = m.addMenu(t("view_dir"))
            sub.setObjectName("Menu")
            for k in ("iso", "front", "top", "side"):
                sub.addAction(t(f"v_{k}"), lambda k=k: self.viewer.set_view(k))
        m.addSeparator()
        m.addAction(t("copy_image"), lambda: self.copy_view_image(is3d))
        m.addAction(t("save_png"), lambda: self.save_view_image(is3d))
        m.exec(pos)

    def copy_view_image(self, is3d=None):
        img = self.view_image(is3d)
        if img is None or img.isNull():
            return
        QGuiApplication.clipboard().setImage(img)
        self.inspector.toast(t("image_copied"))

    def save_view_image(self, is3d=None):
        img = self.view_image(is3d)
        if img is None or img.isNull():
            return
        is3d = self.views.currentIndex() == 0 if is3d is None else is3d
        base = f"{project.title(self.file) or tr(self.cur.name)} - {t('mode_3d' if is3d else 'mode_2d')}"
        path, _ = QFileDialog.getSaveFileName(self, t("save_png"), os.path.join(self._dialog_dir(), base + ".png"),
                                              "PNG (*.png)")
        if path and not img.save(path, "PNG"):
            QMessageBox.warning(self, "temir kapıg", t("f_write_err", err=path))

    def load_inputs(self, cid, values):
        """Hesabı verilen girdilerle açar (verilmeyenler varsayılan): doğrulama örnekleri, komutlar."""
        c = calc.BY_ID[cid]
        v = c.defaults()
        v.update(c.coerce(values))
        inp = dict(prefs.get("inputs") or {})
        inp[cid] = v
        prefs.set("inputs", inp)
        same = self.cur is not None and self.cur.id == cid
        if same:
            self.show_calc(cid, push=False)
        else:
            self.show_calc(cid)
        self._mark_dirty()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            fw = QApplication.focusWidget()
            if fw is self.search and self.search.text():
                self.search.clear()
            elif self.sel is not None and self._calc_page():
                self.select(None)
            elif self.isFullScreen():
                self.toggle_fullscreen()
            elif fw is not None and (fw is self.search or isinstance(fw.parent(), NumBox)):
                fw.clearFocus()
            return
        super().keyPressEvent(e)

    def restyle(self):
        """Tema / dil değişti: yeniden kur, açık hesabı, bölümü ve seçimi koru."""
        cid, sel, sizes = self.cur.id if self.cur else "spur_pair", self.sel, self.split.sizes()
        self.cur = None
        ex = self.exslider.value()
        self.viewer.release_gl()
        self.build()
        self.exslider.setValue(ex)
        self.split.setSizes(sizes)
        self.show_calc(cid, push=False, switch=False)
        if sel:
            self.select(sel)
        self.electro.restyle()
        self.solver.restyle()

    def _dark_titlebar(self):
        try:
            import ctypes
            val = ctypes.c_int(1 if theme.is_dark() else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(int(self.winId()), 20, ctypes.byref(val), 4)
        except Exception:
            pass

    def closeEvent(self, e):
        if not self._ask_save():
            e.ignore()
            return
        g = self.normalGeometry() if (self.isFullScreen() or self.isMaximized()) else self.geometry()
        prefs.set("window_geometry", [g.x(), g.y(), g.width(), g.height()])
        self.electro.shutdown()
        super().closeEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_sized", False):          # bölücü genişlikleri ancak gösterildikten sonra uygulanır
            self._sized = True
            QTimer.singleShot(0, lambda: self.split.setSizes([270, max(400, self.width() - 270 - 340), 340]))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit_toolbar()

    def sizeHint(self):
        return QSize(1320, 800)

