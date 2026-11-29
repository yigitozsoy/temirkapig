"""2B çizim ve 3B görünüm için ortak işaretler (ekran pikselinde, QPainter): numaralı balonlar, seçili parçanın
büyük etiketi, ölçü çizgileri, alt simgeli yazı."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPen, QPolygonF

TECH_FONT = "Bahnschrift"


def runs(s):
    """'d_a1 = 66' → [('d', False), ('a1', True), (' = 66', False)]"""
    out = []
    while "_" in s:
        i = s.index("_")
        out.append((s[:i], False))
        j = i + 1
        while j < len(s) and s[j].isalnum():
            j += 1
        out.append((s[i + 1:j], True))
        s = s[j:]
    out.append((s, False))
    return [r for r in out if r[0]]


def _sub_font(font):
    fs = QFont(font)
    fs.setPointSizeF(font.pointSizeF() * 0.72)
    return fs


def runs_width(s, font):
    fs = _sub_font(font)
    fm, fms = QFontMetricsF(font), QFontMetricsF(fs)
    return sum((fms if sub else fm).horizontalAdvance(t) for t, sub in runs(s))


def draw_runs(p, x, y, s, font, color):
    """(x, y) taban çizgisinden başlayarak; '_' sonrası alt simge. Bitiş x'ini döndürür."""
    fs = _sub_font(font)
    fm, fms = QFontMetricsF(font), QFontMetricsF(fs)
    p.setPen(color)
    for t, sub in runs(s):
        p.setFont(fs if sub else font)
        p.drawText(QPointF(x, y + (fm.capHeight() * 0.35 if sub else 0)), t)
        x += (fms if sub else fm).horizontalAdvance(t)
    return x


def text_at(p, pt, s, color, size=9.5, align="c", bold=False):
    f = QFont(TECH_FONT)
    f.setPointSizeF(size)
    f.setBold(bold)
    w = runs_width(s, f)
    x = pt.x() - {"c": w / 2, "l": 0, "r": w}[align]
    draw_runs(p, x, pt.y() + QFontMetricsF(f).capHeight() / 2, s, f, color)


def head(p, a, b, color, size=9):
    """a → b yönünde, ucu b'de dolu ok başı."""
    ang = math.atan2(b.y() - a.y(), b.x() - a.x())
    pts = [b, QPointF(b.x() - size * math.cos(ang - 0.38), b.y() - size * math.sin(ang - 0.38)),
           QPointF(b.x() - size * math.cos(ang + 0.38), b.y() - size * math.sin(ang + 0.38))]
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawPolygon(QPolygonF(pts))


def dim(p, a, b, label, color, away=None, width=1.0):
    """Ölçü çizgisi: iki uçta ok, etiket çizginin `away` noktasından uzak yanında (yoksa üstünde)."""
    p.setPen(QPen(color, width))
    p.drawLine(a, b)
    head(p, b, a, color)
    head(p, a, b, color)
    if not label:
        return
    mid = (a + b) / 2
    d = b - a
    ln = math.hypot(d.x(), d.y()) or 1
    n = QPointF(-d.y() / ln, d.x() / ln)
    if away is not None:
        if (mid + n - away).manhattanLength() < (mid - n - away).manhattanLength():
            n = -n
    elif n.y() > 0:
        n = -n
    f = QFont(TECH_FONT)
    f.setPointSizeF(9.5)
    w = runs_width(label, f)
    c = mid + n * 13
    if abs(d.y()) > abs(d.x()):           # dikey ölçü: etiket yanında
        c = mid + n * (w / 2 + 8)
    draw_runs(p, c.x() - w / 2, c.y() + QFontMetricsF(f).capHeight() / 2, label, f, color)


def bubble(p, n, a, b, on, hov, cols):
    """Numaralı balon ve bağlantı çizgisi (b balon, a bağlantı noktası)."""
    col = cols["hl"] if on else (cols["ink"] if hov else cols["line"])
    d = a - b
    ln = math.hypot(d.x(), d.y()) or 1
    p.setPen(QPen(col, 1.6 if on else 1.0))
    p.drawLine(b + d * (13 / ln), a)
    p.setBrush(col)
    p.drawEllipse(a, 2.4, 2.4)
    p.setBrush(cols["hl"] if on else cols["bg"])
    p.setPen(QPen(col, 1.4 if (on or hov) else 1.1))
    p.drawEllipse(b, 12, 12)
    f = QFont("Segoe UI")
    f.setPointSizeF(8.5)
    f.setBold(on)
    p.setFont(f)
    p.setPen(cols["hl_fg"] if on else col)
    p.drawText(QRectF(b.x() - 12, b.y() - 12, 24, 24), Qt.AlignmentFlag.AlignCenter, str(n))


def callout(p, W, H, a, b, title, sub, cols):
    """Seçili parçanın büyük etiketi: değer (teknik yazı), altında adı, aralarında çizgi.
    Balonun dışa doğru yanına konur; sığmazsa üstüne / altına, sonra öbür yana."""
    ft = QFont(TECH_FONT)
    ft.setPointSizeF(14)
    fs = QFont("Segoe UI")
    fs.setPointSizeF(9.5)
    fms = QFontMetricsF(fs)
    w = max(runs_width(title, ft), fms.horizontalAdvance(sub)) + 10
    dx = b.x() - a.x()
    h_ = ["r", "l"] if dx >= 0 else ["l", "r"]
    v_ = ["t", "b"] if b.y() <= a.y() else ["b", "t"]
    x0 = y = ln = None
    for sd in (h_[0], v_[0], h_[1], v_[1]):
        if sd == "r" and b.x() + 22 + w < W - 8:
            x0, y, ln = b.x() + 22, b.y(), (b.x() + 12, b.x() + 22 + w)
        elif sd == "l" and b.x() - 22 - w > 8:
            x0, y, ln = b.x() - 22 - w, b.y(), (b.x() - 12, b.x() - 22 - w)
        elif sd in "tb":
            x0 = min(max(b.x() - w / 2, 8), W - 8 - w)
            y = b.y() - 30 if sd == "t" else b.y() + 46
            ln = (x0, x0 + w)
        else:
            continue
        break
    if x0 is None:
        x0, y, ln = 8, b.y(), (8, 8 + w)
    y = min(max(y, 34), H - 24)
    bgc = QColor(cols["bg"])
    bgc.setAlpha(225)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(bgc)
    p.drawRoundedRect(QRectF(x0 - 2, y - 30, w + 4, 52), 4, 4)
    draw_runs(p, x0 + 4, y - 7, title, ft, cols["hl"])
    p.setPen(QPen(cols["hl"], 1.2))
    p.drawLine(QPointF(ln[0], y), QPointF(ln[1], y))
    p.setFont(fs)
    p.setPen(cols["dim"])
    p.drawText(QPointF(x0 + 4, y + fms.ascent() + 4), sub)


def layout_bubbles(anchors, center, W, H, dist=62, margin=22):
    """anchors: [(anahtar, QPointF)] → {anahtar: balon noktası}. Balonlar merkezden dışa itilir, birbirinden ayrılır."""
    out = {}
    for key, a in anchors:
        d = a - center
        ln = math.hypot(d.x(), d.y())
        if ln < 1:
            d, ln = QPointF(0.7, -0.7), 1.0
        out[key] = a + d * (dist / ln)
    keys = list(out)
    for _ in range(40):
        moved = False
        for i, k1 in enumerate(keys):
            for k2 in keys[i + 1:]:
                d = out[k2] - out[k1]
                ln = math.hypot(d.x(), d.y())
                if ln < 30:
                    push = (d / (ln or 1)) * ((30 - ln) / 2 + 0.5) if ln > 0.01 else QPointF(15, 0)
                    out[k1] -= push
                    out[k2] += push
                    moved = True
        for k in keys:
            b = out[k]
            out[k] = QPointF(min(max(b.x(), margin), W - margin), min(max(b.y(), margin), H - margin))
        if not moved:
            break
    return out
