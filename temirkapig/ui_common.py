"""Ana pencerenin ortak parçaları: hesap kodu (PREFIX), simge düğmesi, etiket, ayırıcı, ipucu, kısaltılan etiket."""
import html

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton

from . import calc, shortcuts


ICON_FONT = '"Segoe Fluent Icons", "Segoe MDL2 Assets"'
PREFIX = {"thermo": "TD", "fluids": "AK", "gears": "DS", "bolts": "CB", "turbo": "PT", "shafts": "MR", "drives": "KZ", "mech": "ME", "dynamics": "MD", "strength": "MK", "heat": "IT", "charts": "DG", "mat": "MZ", "elem": "EL",
          "fluidpower": "HP", "welds": "KB", "manuf": "IM", "power": "ET", "emach": "EM", "electronics": "ED",
          "chem": "YN", "engine": "MT", "cvol": "KH", "flight": "UC", "ballistics": "BL", "fracture": "KM", "civil": "BA", "hvac": "IK",
          "stats": "OV", "numeric": "SA", "linalg": "LC"}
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
def _clear(layout):
    while layout.count():
        it = layout.takeAt(0)
        if it.widget():
            it.widget().hide()
            it.widget().deleteLater()
        elif it.layout():
            _clear(it.layout())
