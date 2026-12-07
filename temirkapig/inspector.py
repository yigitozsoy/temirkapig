"""Sağdaki inceleme paneli (Inspector): girdi formu, sonuç satırları (Row), uygunluk özeti (Verdict), katlanır bölüm
başlıkları (GroupHead); gösterim birimi ve hesaplar arası bağ menüleri."""
import html
import math

from PyQt6.QtCore import QEvent, QLocale, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QGuiApplication
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton, QScrollArea, QStackedWidget,
                             QTabBar, QVBoxLayout, QWidget)

from . import links, units
from .calc import checks, groups
from .calc.base import fmt, formula_html
from .config import prefs
from .i18n import is_tr, t, tr
from .inputs import ChoiceBox, GridBox, NumBox, ScrubLabel, TextBox
from .ui_common import code, _sym, _label, _divider, _icon_btn, _tip, _clear


class Row(QFrame):
    """Sonuç satırı: sembol, ad, değer, birim. Tıklanınca parçayı seçer; çift tık değeri kopyalar; sağ tık menüsü
    (değer, "sembol = değer birim", formül); üstüne gelince formül ipucu."""
    clicked = pyqtSignal(str)
    copied = pyqtSignal(str)
    unit_changed = pyqtSignal()
    action = pyqtSignal(str, str)           # (anahtar, "transfer" | "link")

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
        u = _label(units.preferred(o.unit), "Unit")
        u.setFixedWidth(48)
        lay.addWidget(u)
        self.unit_lbl = u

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
        return f"{s} {self.unit_lbl.text()}".rstrip()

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
        num = isinstance(getattr(self, "raw", None), (int, float)) and not isinstance(self.raw, bool)
        alt = units.choices(self.o.unit)
        if alt and num:
            m.addSeparator()
            sub = m.addMenu(t("unit_menu"))
            sub.setObjectName("Menu")
            cur = units.preferred(self.o.unit)
            for u in alt:
                a = sub.addAction(u + ("   " + t("unit_native") if u == self.o.unit else ""),
                                  lambda u_=u: self._set_unit(u_))
                a.setCheckable(True)
                a.setChecked(u == cur)
        if num:
            m.addSeparator()
            m.addAction(t("lnk_transfer"), lambda: self.action.emit(self.key, "transfer"))
            m.addAction(t("lnk_link_out"), lambda: self.action.emit(self.key, "link"))
        m.exec(e.globalPos())

    def _set_unit(self, u):
        units.set_preferred(self.o.unit, u)
        self.unit_changed.emit()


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
    unit_changed = pyqtSignal()
    out_action = pyqtSignal(str, str)          # sonuç satırı: aktar / bağla
    in_menu = pyqtSignal(str, object)          # girdi etiketi sağ tık: (anahtar, ekran konumu)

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
        self.tabs.currentChanged.connect(self._tab)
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
        self.calc, self.result = c, {}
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
                    sp.field_unit = i.unit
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
                    if units.dim(i.unit) is not None:
                        tip += "\n" + t("unit_hint")
                    nm = ScrubLabel(text, sp)
                    nm.menu_cb = lambda pos, k=i.key: self.in_menu.emit(k, pos)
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
                row.unit_changed.connect(self.unit_changed.emit)
                row.action.connect(self.out_action.emit)
                row.copied.connect(lambda x: self.toast(t("copied_x", x=x if len(x) < 48 else x[:46] + "…")))
                box.addWidget(row)
                self.rows[o.key], self.vals[o.key] = row, row.value
            self._group(lay, c, "out", gname, box, [o.key for o in items])
        lay.addStretch(1)
        self.stack.addWidget(self._scroll(page))

        self.f_vals = {}
        self.stack.addWidget(QWidget())         # formüller sayfası ilk açılışta kurulur (_formulas)
        self._f_built = False
        if self.tabs.currentIndex() == 1:
            self._formulas()
        self.stack.setCurrentIndex(self.tabs.currentIndex())

    def _tab(self, i):
        if i == 1:
            self._formulas()
        self.stack.setCurrentIndex(i)

    def _formulas(self):
        """Formüller sekmesi: hesap değişiminde kurulmaz (her hesapta ~10 ms), sekme ilk açılınca kurulur."""
        if self._f_built or self.calc is None:
            return
        self._f_built = True
        c = self.calc
        fpage = QWidget()
        fpage.setObjectName("Pane")
        fl = QVBoxLayout(fpage)
        fl.setContentsMargins(16, 14, 12, 14)
        fl.setSpacing(12)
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
        old = self.stack.widget(1)
        self.stack.insertWidget(1, self._scroll(fpage))
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()
        res = getattr(self, "result", None)
        for k, lb in self.f_vals.items():
            lb.setText(f"= {c.show(k, res.get(k), is_tr())}" if res else "")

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
        if gid in closed:                       # yalnız gizle: üst öğesiz kutuda setVisible(True) ayrı pencere açar
            box.hide()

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

    def mark_links(self, state):
        """Başka hesaba bağlı girdiler: kutu kilitli, etiketin önünde bağ simgesi, ipucunda kaynak."""
        for k, sp in self.spins.items():
            nm = self.in_labels.get(k)
            if not isinstance(sp, NumBox) or nm is None:
                continue
            base = getattr(nm, "_plain", None)
            if base is None:
                nm._plain, nm._tip0 = nm.text(), nm.toolTip()
                base = nm._plain
            st = state.get(k)
            sp.setEnabled(st is None)
            if st is None:
                nm.setText(base)
                nm.setToolTip(nm._tip0)
                nm.setProperty("linked", False)
                continue
            scid, skey, err = st
            glyph = "<span style=\"font-family:'Segoe Fluent Icons'\">&#xE71B;</span>&nbsp;"
            nm.setText(glyph + base)
            note = {"cycle": t("lnk_cycle"), "fail": t("lnk_fail"), "unit": t("lnk_fail"),
                    "clamped": t("lnk_clamped")}.get(err, "")
            nm.setToolTip(t("lnk_from", src=links.describe(scid, skey, is_tr())) + (f"\n{note}" if note else ""))
            nm.setProperty("linked", True)
        for k, nm in self.in_labels.items():
            nm.style().unpolish(nm)
            nm.style().polish(nm)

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
            row.ref.setText(fmt(units.display(row.o.unit, a)[0], is_tr()))
            changed = isinstance(a, (int, float)) and isinstance(b, (int, float)) and not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
            changed |= not isinstance(a, (int, float)) and fmt(a, is_tr()) != fmt(b, is_tr())
            row.value.setProperty("changed", bool(changed))
            row.value.style().unpolish(row.value)
            row.value.style().polish(row.value)
        for k, lb in self.vals.items():
            row = self.rows[k]
            x = result.get(k) if result else None
            xv, uu = units.display(row.o.unit, x)
            lb.setText(fmt(xv, is_tr()) if result else "—")
            row.unit_lbl.setText(uu if isinstance(xv, (int, float)) else row.o.unit)
            row.raw = x
            row.fit_value()
        for k, lb in self.f_vals.items():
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
