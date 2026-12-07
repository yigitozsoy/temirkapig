"""2B teknik çizim tuvali (Canvas): numaralı balonlar, seçme / üzerine gelme, yakınlaştırma ve kaydırma."""
import math

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QPainter, QTransform
from PyQt6.QtWidgets import QWidget

from . import diagrams, overlay, theme
from .config import prefs
from .i18n import is_tr, t, tr
from .ui_common import _defn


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
        items = [(key, xf.map(ctx.parts[key][0]), xf.map(ctx.parts[key][1])) for key in keys if key in ctx.parts]
        sig = (tuple((k, a.x(), a.y(), b.x(), b.y()) for k, a, b in items),
               tuple((r.x(), r.y(), r.width(), k) for r, k in ctx.texts), self.width(), self.height())
        if getattr(self, "_placed", (None,))[0] != sig:          # yalnız çizim / görünüm değişince (üzerine gelme değil)
            self._placed = (sig, overlay.place_bubbles(items, ctx.texts, 12.0, QRectF(self.rect())))
        placed = self._placed[1]
        for n, key in enumerate(keys, 1):
            if key not in ctx.parts or not (show_nums or key == self.sel):
                continue
            a, b = xf.map(ctx.parts[key][0]), placed.get(key) or xf.map(ctx.parts[key][1])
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
