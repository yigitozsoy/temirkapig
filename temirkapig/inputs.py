"""Girdi kutuları: sayı kutusu (ifade yazılabilir, tekerlek yalnız odaktayken, Shift ince / Ctrl kaba adım), seçmeli
girdi ve etiketi sürükleyerek değer kaydırma (Blender gibi). Güvenli ifade ayrıştırıcı: parse_expr."""
import ast
import math
import operator
import re

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QValidator
from PyQt6.QtWidgets import QComboBox, QDoubleSpinBox, QLabel, QToolTip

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

    def validate(self, text, pos):
        s = self._core(text)
        if not s:
            return QValidator.State.Intermediate, text, pos
        if not _CHARS.match(s):
            return QValidator.State.Invalid, text, pos
        if parse_expr(s) is None:
            return QValidator.State.Intermediate, text, pos
        return QValidator.State.Acceptable, text, pos

    def valueFromText(self, text):
        x = parse_expr(self._core(text))
        return self.value() if x is None else x

    def fixup(self, text):
        return text

    def raw(self):
        """Kutudaki ifadenin değeri (sınıra çekilmeden); yoksa None."""
        return parse_expr(self._core(self.lineEdit().text()))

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
        self.setCursor(Qt.CursorShape.SizeHorCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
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
