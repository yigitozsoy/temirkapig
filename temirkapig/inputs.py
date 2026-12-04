"""Girdi kutuları: sayı kutusu (ifade yazılabilir, tekerlek yalnız odaktayken, Shift ince / Ctrl kaba adım), seçmeli
girdi ve etiketi sürükleyerek değer kaydırma (Blender gibi). Güvenli ifade ayrıştırıcı: parse_expr.

Sayı dışı girdiler (In.kind): TextBox (ifade / metin), GridBox (veri tablosu ve matris; Excel'den yapıştırılır).
Hepsi value() / setValue() / valueChanged(object) arayüzüyle NumBox'ın yerine geçer."""
import ast
import math
import operator
import re

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QGuiApplication, QKeySequence, QValidator
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDoubleSpinBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                             QPushButton, QTableWidget, QTableWidgetItem, QToolTip, QVBoxLayout, QWidget)

from .calc.base import fmt

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_NAMES = {"pi": math.pi}
_CHARS = re.compile(r"^[0-9.,+\-*/^()eE\sπpi×·÷:]*$")


def _norm(s):
    s = str(s).strip().replace("π", "pi").replace("×", "*").replace("·", "*").replace("÷", "/").replace(":", "/")
    s = s.replace("^", "**").replace(",", ".")
    return s


def parse_expr(s):
    """'2*3+1', '1,5e3', '450/2', '2^3', 'pi*20^2/4' → sayı; ayrıştırılamazsa None. Yalnız sayılar, + - * / **,
    parantez ve pi; virgül ondalık ayracıdır. eval kullanılmaz (ast)."""
    s = _norm(s)
    if not s or len(s) > 200:
        return None
    try:
        tree = ast.parse(s, mode="eval")
    except (SyntaxError, ValueError):
        return None

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id in _NAMES:
            return _NAMES[n.id]
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            return _UN[type(n.op)](ev(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 64 or (a < 0 and b != int(b))):
                raise ValueError("üs")
            return _BIN[type(n.op)](a, b)
        raise ValueError(type(n).__name__)
    try:
        x = ev(tree)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError, RecursionError):
        return None
    return x if isinstance(x, float) and math.isfinite(x) else None


def _mod_factor(mods):
    """Shift: ince adım (×0,1), Ctrl: kaba adım (×10)."""
    if mods & Qt.KeyboardModifier.ShiftModifier:
        return 0.1
    if mods & Qt.KeyboardModifier.ControlModifier:
        return 10.0
    return 1.0


class NumBox(QDoubleSpinBox):
    """Sayı girdisi. Sondaki gereksiz sıfırları göstermez (3,00 → 3); ifade kabul eder; aralık dışı değer sınırda
    kalır ve ipucu gösterilir; Enter onaylar ve sıradaki girdiye geçer (advance); odaklanınca tümü seçilir."""
    advance = pyqtSignal(bool)          # True: geri (Shift+Enter)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)     # tekerlek odak almasın, paneli kaydırsın
        self.setKeyboardTracking(True)
        self.range_tip = ""
        self.field_unit = ""            # alanın birimi: "5 kN" gibi yazılan değer buna çevrilir

    # -- metin <-> sayı
    def textFromValue(self, v):
        s = self.locale().toString(v, "f", self.decimals())
        dp = self.locale().decimalPoint()
        if dp in s:
            s = s.rstrip("0").rstrip(dp)
        return s

    def _core(self, text):
        s = text
        suf = self.suffix()
        if suf and s.endswith(suf):
            s = s[:-len(suf)]
        elif suf and s.rstrip().endswith(suf.strip()):
            s = s.rstrip()[:-len(suf.strip())]
        return s.strip()

    def _parse(self, s):
        """İfade + isteğe bağlı birim ('5 kN', '3 bar', '2*pi m'): alan birimine çevrilmiş sayı ya da None."""
        x = parse_expr(s)
        if x is not None:
            return x
        from . import units
        num, u = units.split_unit(s)
        if u is None:
            return None
        x = parse_expr(num)
        return None if x is None else units.to_field(x, u, self.field_unit)

    def validate(self, text, pos):
        s = self._core(text)
        if not s:
            return QValidator.State.Intermediate, text, pos
        if len(s) > 200:
            return QValidator.State.Invalid, text, pos
        if self._parse(s) is None:
            return QValidator.State.Intermediate, text, pos       # birim yazılıyor olabilir ("5 k" → "5 kN")
        return QValidator.State.Acceptable, text, pos

    def valueFromText(self, text):
        x = self._parse(self._core(text))
        return self.value() if x is None else x

    def fixup(self, text):
        return text

    def raw(self):
        """Kutudaki ifadenin değeri (sınıra çekilmeden, alan biriminde); yoksa None."""
        return self._parse(self._core(self.lineEdit().text()))

    def _finish(self, raw):
        if raw is not None and (raw < self.minimum() - 1e-12 or raw > self.maximum() + 1e-12):
            self.show_tip()

    def show_tip(self):
        if self.range_tip:
            QToolTip.showText(self.mapToGlobal(QPoint(0, self.height() + 2)), self.range_tip, self, self.rect(), 2500)

    # -- olaylar
    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            raw = self.raw()
            super().keyPressEvent(e)
            self._finish(raw)
            self.advance.emit(bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier))
            return
        if e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            k = _mod_factor(e.modifiers())
            if k != 1.0:
                self._nudge((1 if e.key() == Qt.Key.Key_Up else -1) * k)
                e.accept()
                return
        super().keyPressEvent(e)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        QTimer.singleShot(0, self.selectAll)

    def focusOutEvent(self, e):
        raw = self.raw()
        super().focusOutEvent(e)
        self._finish(raw)

    def _nudge(self, steps):
        step = self.singleStep() * abs(steps)
        if abs(steps) < 1:
            step = max(step, 10 ** -self.decimals())
        self.setValue(self.value() + math.copysign(step, steps))

    def wheelEvent(self, e):
        if not self.hasFocus():
            e.ignore()                                    # paneli kaydırsın, değer kazara değişmesin
            return
        d = e.angleDelta().y() or e.angleDelta().x()
        if d:
            self._nudge((d / 120.0) * _mod_factor(e.modifiers()))
        e.accept()


class ChoiceBox(QComboBox):
    """Seçmeli girdi (M16, 8.8): NumBox gibi value / setValue / valueChanged(float). Tekerlek yalnız odaktayken."""
    valueChanged = pyqtSignal(float)

    def __init__(self, inp, tr_):
        super().__init__()
        self.setObjectName("ChoiceBox")
        self.setFixedWidth(150)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._vals = [float(v) for v, _ in inp.choices]
        for v, lab in inp.choices:
            self.addItem(fmt(lab, tr_))
        self.currentIndexChanged.connect(lambda i: self.valueChanged.emit(self._vals[i]) if i >= 0 else None)

    def value(self):
        return self._vals[self.currentIndex()]

    def setValue(self, x):
        self.setCurrentIndex(min(range(len(self._vals)), key=lambda i: abs(self._vals[i] - float(x))))

    def wheelEvent(self, e):
        if not self.hasFocus():
            e.ignore()
            return
        super().wheelEvent(e)


class ScrubLabel(QLabel):
    """Girdi etiketi: yatay sürükleyince değeri kaydırır (6 piksel = 1 adım; Shift ince, Ctrl kaba); tıklayınca
    kutuya odaklanır."""
    PX = 6

    def __init__(self, text, box):
        super().__init__(text)
        self.box = box
        self._x0 = None
        self._moved = False
        self.menu_cb = None             # menu_cb(global_pos): sağ tık menüsü (bağla / aktar)
        self.setCursor(Qt.CursorShape.SizeHorCursor)

    def contextMenuEvent(self, e):
        if self.menu_cb is not None:
            self.menu_cb(e.globalPos())
            e.accept()
            return
        super().contextMenuEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.box.isEnabled():
            self._x0, self._v0, self._moved = e.globalPosition().x(), self.box.value(), False
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._x0 is None:
            return super().mouseMoveEvent(e)
        dx = e.globalPosition().x() - self._x0
        if abs(dx) > 3:
            self._moved = True
        if self._moved:
            n = round(dx / self.PX)
            step = self.box.singleStep() * _mod_factor(e.modifiers())
            step = max(step, 10 ** -self.box.decimals())
            self.box.setValue(self._v0 + n * step)
        e.accept()

    def mouseReleaseEvent(self, e):
        if self._x0 is not None and e.button() == Qt.MouseButton.LeftButton:
            if not self._moved:
                self.box.setFocus(Qt.FocusReason.MouseFocusReason)
                self.box.selectAll()
            self._x0 = None
            e.accept()
            return
        super().mouseReleaseEvent(e)


# ------------------------------------------------------------------ sayı dışı girdiler
def _mono():
    f = QFont("Cascadia Mono")
    f.setStyleHint(QFont.StyleHint.Monospace)
    return f


class TextBox(QLineEdit):
    """İfade / metin girdisi (In.kind == "text"): yazmayı bırakınca (400 ms) ya da Enter'da valueChanged(str)."""
    valueChanged = pyqtSignal(object)
    advance = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TextBox")
        self.setFont(_mono())
        self._last = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(400)
        self._timer.timeout.connect(self._emit)
        self.textEdited.connect(lambda _s: self._timer.start())
        self.editingFinished.connect(self._emit)

    def _emit(self):
        self._timer.stop()
        if self.text() != self._last:
            self._last = self.text()
            self.valueChanged.emit(self._last)

    def value(self):
        return self.text()

    def setValue(self, x):
        """NumBox gibi: değer değişirse valueChanged yayılır (geri al bunu kullanır)."""
        x = str(x)
        if x != self.text():
            self.setText(x)
            self.setCursorPosition(0)
        if x != self._last:
            self._last = x
            self.valueChanged.emit(x)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._emit()
            self.advance.emit(bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier))
            return
        super().keyPressEvent(e)


def cell_num(s):
    """Hücre metni → sayı: '1,5' ve '1.5' ikisi de olur; '1.234,5' (binlik nokta) ve ifade de. Olmazsa None."""
    s = str(s).strip().replace(" ", "").replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    return parse_expr(s)


def parse_grid(text):
    """Pano metni (Excel: sekme; CSV: noktalı virgül; ya da boşluk) → satır listesi. Sayı olmayan ilk satır başlık
    sayılıp atlanır; sonraki satırlarda sayı olmayan hücre varsa None."""
    lines = [ln for ln in str(text).replace("\r", "").split("\n") if ln.strip()]
    if not lines:
        return None
    sep = "\t" if "\t" in lines[0] else (";" if ";" in lines[0] else None)
    grid = []
    for ln in lines:
        cells = [c for c in (ln.split(sep) if sep else ln.split())]
        vals = [cell_num(c) for c in cells]
        if any(v is None for v in vals):
            if not grid:
                continue
            return None
        grid.append(vals)
    return grid or None


class GridBox(QWidget):
    """Veri tablosu (In.kind == "table") ya da matris ("matrix"). Hücreye sayı ya da ifade yazılır; Ctrl+V Excel /
    metin yapıştırır (ondalık virgül olur), Ctrl+C kopyalar. Geçersiz hücre kırmızı kalır, değer değişmez.
    valueChanged(list[list[float]])."""
    valueChanged = pyqtSignal(object)
    MAX_VIS = 8
    ROW_H = 24

    def __init__(self, inp, tr_):
        super().__init__()
        self.setObjectName("GridBox")
        self.inp, self.tr_ = inp, tr_
        self.fixed_cols = inp.kind == "table" and bool(inp.cols)
        self._rows = [[0.0]]
        self._busy = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.table = QTableWidget()
        self.table.setObjectName("Grid")
        self.table.setFont(_mono())
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ContiguousSelection)
        self.table.verticalHeader().setDefaultSectionSize(self.ROW_H)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self._edited)
        self.table.installEventFilter(self)
        self.setFocusProxy(self.table)
        self.table.setMinimumWidth(120)                 # dar panelde yatay kaydırma çubuğu çıksın, panel taşmasın
        lay.addWidget(self.table)
        bar = QHBoxLayout()
        bar.setSpacing(4)
        self.info = QLabel("")
        self.info.setObjectName("Small")
        bar.addWidget(self.info, 1)
        T = (lambda a, b: a) if tr_ else (lambda a, b: b)

        def btn(text, tip, fn):
            b = QPushButton(text)
            b.setObjectName("GridBtn")
            b.setToolTip(tip)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(fn)
            bar.addWidget(b)
        btn(T("+ satır", "+ row"), T("Sona satır ekle", "Append a row"), lambda: self._resize(1, 0))
        btn(T("− satır", "− row"), T("Son satırı sil", "Remove the last row"), lambda: self._resize(-1, 0))
        if not self.fixed_cols:
            btn(T("+ sütun", "+ col"), T("Sütun ekle", "Add a column"), lambda: self._resize(0, 1))
            btn(T("− sütun", "− col"), T("Son sütunu sil", "Remove the last column"), lambda: self._resize(0, -1))
        lay.addLayout(bar)

    # -- değer
    def value(self):
        return [list(r) for r in self._rows]

    def setValue(self, rows):
        try:
            rows = [[float(c) for c in r] for r in rows]
        except (TypeError, ValueError):
            return
        if not rows or not rows[0]:
            return
        if rows != self._rows or self.table.rowCount() != len(rows):
            changed = rows != self._rows
            self._rows = rows
            self._fill()
            if changed:
                self.valueChanged.emit(self.value())

    def _txt(self, x):
        s = f"{x:.10g}"                    # hücrede düzenlenebilir yazım (1,5e-05); fmt'nin m·10ⁿ'i geri okunmaz
        return s.replace(".", ",") if self.tr_ else s

    def _fill(self):
        self._busy = True
        n, m = len(self._rows), len(self._rows[0])
        self.table.setRowCount(n)
        self.table.setColumnCount(m)
        cols = self.inp.cols
        heads = list(cols) if cols and len(cols) == m else [str(j + 1) for j in range(m)]
        self.table.setHorizontalHeaderLabels(heads)
        for i, r in enumerate(self._rows):
            for j, x in enumerate(r):
                it = QTableWidgetItem(self._txt(x))
                it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(i, j, it)
        hh = self.table.horizontalHeader().sizeHint().height()
        self.table.setFixedHeight(hh + self.ROW_H * min(n, self.MAX_VIS) + 4)
        if self.inp.kind == "matrix":
            self.info.setText(f"{n} × {m}")
        else:
            self.info.setText(f"{n} satır" if self.tr_ else f"{n} rows")
        self._busy = False

    def _edited(self, it):
        if self._busy:
            return
        x = cell_num(it.text())
        self._busy = True
        it.setForeground(Qt.GlobalColor.red if x is None else self.table.palette().text())
        self._busy = False
        if x is None:
            return
        r, c = it.row(), it.column()
        if r < len(self._rows) and c < len(self._rows[r]) and self._rows[r][c] != x:
            self._rows[r][c] = x
            self.valueChanged.emit(self.value())

    def _resize(self, dr, dc):
        n, m = len(self._rows), len(self._rows[0])
        n2, m2 = max(1, min(500, n + dr)), max(1, min(50, m + dc))
        if (n2, m2) == (n, m):
            return
        rows = [r[:m2] + [0.0] * (m2 - len(r[:m2])) for r in self._rows[:n2]]
        while len(rows) < n2:
            rows.append(list(rows[-1]) if self.inp.kind == "table" else [0.0] * m2)
        self._rows = rows
        self._fill()
        self.table.scrollToBottom()
        self.valueChanged.emit(self.value())

    # -- pano
    def eventFilter(self, obj, e):
        if obj is self.table and e.type() == e.Type.KeyPress:
            if e.matches(QKeySequence.StandardKey.Paste):
                self.paste(QGuiApplication.clipboard().text())
                return True
            if e.matches(QKeySequence.StandardKey.Copy):
                self.copy()
                return True
        return super().eventFilter(obj, e)

    def paste(self, text):
        """Pano metnini seçili hücreden başlayarak yerleştirir; sığmazsa tablo büyür (sütunlar sabitse kesilir).
        Tek hücre seçiliyken ve yapıştırılan tablonun boyutu farklıysa tablo onunla değişir (sol üstten)."""
        grid = parse_grid(text)
        if not grid:
            return False
        r0 = max(self.table.currentRow(), 0)
        c0 = max(self.table.currentColumn(), 0)
        m = len(self._rows[0])
        width = max(len(g) for g in grid)
        need_m = m if self.fixed_cols else max(m, c0 + width)
        rows = [r + [0.0] * (need_m - len(r)) for r in self._rows]
        while len(rows) < r0 + len(grid):
            rows.append([0.0] * need_m)
        for i, g in enumerate(grid):
            for j, x in enumerate(g):
                if c0 + j < need_m:
                    rows[r0 + i][c0 + j] = x
        self._rows = rows[:500]
        self._fill()
        self.valueChanged.emit(self.value())
        return True

    def copy(self):
        rng = self.table.selectedRanges()
        if rng and (rng[0].rowCount() > 1 or rng[0].columnCount() > 1):
            a = rng[0]
            r0, r1, c0, c1 = a.topRow(), a.bottomRow(), a.leftColumn(), a.rightColumn()
        else:
            r0, r1, c0, c1 = 0, len(self._rows) - 1, 0, len(self._rows[0]) - 1
        txt = "\n".join("\t".join(self._txt(self._rows[i][j]) for j in range(c0, c1 + 1))
                        for i in range(r0, r1 + 1))
        QGuiApplication.clipboard().setText(txt)
