"""Hesapların teknik çizimleri (QPainter). Her çizim 1000 × 620 mantıksal alanda çizilir; tuval ölçekler.

Çizim işlevi Ctx alır, ctx.part(anahtar, bağlantı noktası, balon noktası) ile numaralı parçaları bildirir.
Numaralar KEYS sırasıdır (ağaç ve tuval aynı numarayı gösterir). Seçili parça vurgu rengiyle çizilir.
"""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QFont, QFontMetricsF, QPainterPath, QPen, QPolygonF

from .calc.base import fmt

W, H = 1000, 620
TECH_FONT = "Bahnschrift"


class Ctx:
    def __init__(self, p, calc, v, r, sel, opts, col, is_tr=True):
        self.p, self.calc, self.v, self.r, self.sel, self.opts, self.col, self.is_tr = p, calc, v, r, sel, opts, col, is_tr
        self.parts = {}
        self.units = {i.key: i.unit for i in calc.inputs}
        self.units.update({o.key: o.unit for o in calc.outputs})
        self.syms = {i.key: i.sym for i in calc.inputs}
        self.syms.update({o.key: o.sym for o in calc.outputs})

    # -- durum
    def on(self, *keys):
        return self.sel in keys

    @property
    def dims(self):
        return self.opts.get("dims", True)

    @property
    def axes(self):
        return self.opts.get("axes", True)

    def val(self, key):
        x = self.r.get(key, self.v.get(key))
        return f"{fmt(x, self.is_tr)} {self.units.get(key, '')}".strip()

    def lab(self, key):
        s = self.syms.get(key, "")
        return f"{s} = {self.val(key)}" if s else self.val(key)

    def part(self, key, ax, ay, bx, by):
        self.parts[key] = (QPointF(ax, ay), QPointF(bx, by))

    # -- kalem / fırça
    def pen(self, kind="line", key=None, w=None):
        if key is not None and self.on(key):
            pn = QPen(self.col["hl"], w or 2.4)
        else:
            c = {"line": self.col["line"], "faint": self.col["faint"], "dim": self.col["dim"], "ink": self.col["ink"],
                 "center": self.col["faint"]}[kind]
            pn = QPen(c, w or {"line": 1.4, "faint": 1.0, "dim": 1.0, "ink": 1.6, "center": 0.9}[kind])
            if kind == "center":
                pn.setStyle(Qt.PenStyle.DashDotLine)
        pn.setCosmetic(True)
        pn.setCapStyle(Qt.PenCapStyle.RoundCap)
        pn.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pn

    def brush(self, kind="fill", key=None):
        if kind is None:
            return QBrush(Qt.BrushStyle.NoBrush)
        if key is not None and self.on(key):
            return QBrush(self.col["hl_fill"])
        return QBrush(self.col[kind])

    # -- ilkel şekiller
    def path(self, path, key=None, fill="fill", kind="line", style=None):
        pn = self.pen(kind, key)
        if style is not None and not (key and self.on(key)):
            pn.setStyle(style)
        self.p.setPen(pn)
        self.p.setBrush(self.brush(fill, key))
        self.p.drawPath(path)

    def line(self, x1, y1, x2, y2, key=None, kind="line", style=None, w=None):
        pn = self.pen(kind, key, w)
        if style is not None and not (key and self.on(key)):
            pn.setStyle(style)
        self.p.setPen(pn)
        self.p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def poly(self, pts, key=None, kind="line", closed=False, style=None, fill=None):
        path = QPainterPath(QPointF(*pts[0]))
        for x, y in pts[1:]:
            path.lineTo(x, y)
        if closed:
            path.closeSubpath()
        self.path(path, key, fill if closed else None, kind, style)

    def circle(self, cx, cy, r, key=None, kind="line", fill=None, style=None):
        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), r, r)
        self.path(path, key, fill, kind, style)

    def rect(self, x, y, w, h, key=None, kind="line", fill="fill"):
        path = QPainterPath()
        path.addRect(QRectF(x, y, w, h))
        self.path(path, key, fill, kind)

    def head(self, x1, y1, x2, y2, key=None, kind="ink", size=11):
        """(x1,y1) → (x2,y2) yönünde, uç (x2,y2)'de dolu ok başı."""
        a = math.atan2(y2 - y1, x2 - x1)
        pts = [QPointF(x2, y2),
               QPointF(x2 - size * math.cos(a - 0.38), y2 - size * math.sin(a - 0.38)),
               QPointF(x2 - size * math.cos(a + 0.38), y2 - size * math.sin(a + 0.38))]
        c = self.col["hl"] if key is not None and self.on(key) else self.pen(kind).color()
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QBrush(c))
        self.p.drawPolygon(QPolygonF(pts))

    def arrow(self, x1, y1, x2, y2, key=None, kind="ink", size=12, w=None):
        a = math.atan2(y2 - y1, x2 - x1)
        self.line(x1, y1, x2 - 0.7 * size * math.cos(a), y2 - 0.7 * size * math.sin(a), key, kind, w=w)
        self.head(x1, y1, x2, y2, key, kind, size)

    def hatch(self, clip, key=None, step=12, kind="faint"):
        """Kesit taraması (45°), clip yolunun içinde."""
        p = self.p
        p.save()
        p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
        b = clip.boundingRect()
        self.p.setPen(self.pen(kind, key, 1.0))
        x = b.left() - b.height()
        while x < b.right():
            p.drawLine(QPointF(x, b.bottom()), QPointF(x + b.height(), b.top()))
            x += step
        p.restore()

    def text(self, x, y, s, key=None, align="c", size=10.0, color="dim", bold=False, valign="c"):
        """Ekran ölçeğinde (yakınlaştırmadan bağımsız) metin. '_' sonrası alt simge olarak yazılır."""
        p = self.p
        p.save()
        pt = p.transform().map(QPointF(x, y))
        p.resetTransform()
        f = QFont(TECH_FONT)
        f.setPointSizeF(size)
        f.setBold(bold)
        fs = QFont(f)
        fs.setPointSizeF(size * 0.72)
        runs = _runs(s)
        fm, fms = QFontMetricsF(f), QFontMetricsF(fs)
        width = sum((fms if sub else fm).horizontalAdvance(t) for t, sub in runs)
        x0 = pt.x() - {"c": width / 2, "l": 0, "r": width}[align]
        yb = pt.y() + {"c": fm.capHeight() / 2, "t": fm.capHeight(), "b": 0}[valign]
        p.setPen(self.col["hl"] if key is not None and self.on(key) else self.col[color])
        for t, sub in runs:
            p.setFont(fs if sub else f)
            p.drawText(QPointF(x0, yb + (fm.capHeight() * 0.35 if sub else 0)), t)
            x0 += (fms if sub else fm).horizontalAdvance(t)
        p.restore()

    def dim(self, x1, y1, x2, y2, label, key=None, side=-1, gap=14):
        """Ölçü çizgisi: iki uçta ok, ortada etiket (çizginin side tarafında)."""
        if not (self.dims or self.on(key)):
            return
        self.line(x1, y1, x2, y2, key, "dim")
        self.head(x2, y2, x1, y1, key, "dim", 9)
        self.head(x1, y1, x2, y2, key, "dim", 9)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        a = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(a) * side, math.cos(a) * side
        self.text(mx + nx * gap, my + ny * gap, label, key, size=9.5)

    def ext(self, x1, y1, x2, y2, key=None):
        if self.dims or self.on(key):
            self.line(x1, y1, x2, y2, key if self.on(key) else None, "faint", w=0.8)


def runs_width(s, font):
    fs = QFont(font)
    fs.setPointSizeF(font.pointSizeF() * 0.72)
    fm, fms = QFontMetricsF(font), QFontMetricsF(fs)
    return sum((fms if sub else fm).horizontalAdvance(t) for t, sub in _runs(s))


def draw_runs(p, x, y, s, font, color):
    """(x, y) taban çizgisinden başlayarak; '_' sonrası alt simge."""
    fs = QFont(font)
    fs.setPointSizeF(font.pointSizeF() * 0.72)
    fm, fms = QFontMetricsF(font), QFontMetricsF(fs)
    p.setPen(color)
    for t, sub in _runs(s):
        p.setFont(fs if sub else font)
        p.drawText(QPointF(x, y + (fm.capHeight() * 0.35 if sub else 0)), t)
        x += (fms if sub else fm).horizontalAdvance(t)
    return x


def _runs(s):
    """'d_a1 = 66' → [('d', False), ('a1', True), (' = 66', False)]"""
    out = []
    while "_" in s:
        i = s.index("_")
        out.append((s[:i], False))
        j = i + 1
        while j < len(s) and (s[j].isalnum()):
            j += 1
        out.append((s[i + 1:j], True))
        s = s[j:]
    out.append((s, False))
    return [r for r in out if r[0]]


def _pol(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy - r * math.sin(a)


# ---------------------------------------------------------------- dişli çifti
def _gear_path(cx, cy, z, m, s, alpha, phase):
    rp = m * z / 2
    ra, rf = rp + m, max(rp - 1.25 * m, 0.2 * rp)
    p = math.pi * m
    tg = math.tan(alpha)

    def half(r):                       # dişin r yarıçapındaki yarım açısı (kremayer yaklaşımı)
        t = p / 2 + 2 * (rp - r) * tg
        t = min(max(t, 0.12 * m), p - 0.12 * m)
        return t / (2 * r)

    radii = [rf + (ra - rf) * k / 5 for k in range(6)]
    pts = []
    for k in range(z):
        th = phase + 2 * math.pi * k / z
        for r in radii:
            pts.append((r, th - half(r)))
        for r in reversed(radii):
            pts.append((r, th + half(r)))
        mid = th + math.pi / z
        pts.append((rf, mid))
    path = QPainterPath()
    for i, (r, a) in enumerate(pts):
        x, y = cx + r * s * math.cos(a), cy - r * s * math.sin(a)
        path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
    path.closeSubpath()
    return path


def spur(ctx):
    v, r = ctx.v, ctx.r
    m, z1, z2 = v["m"], max(3, round(v["z1"])), max(3, round(v["z2"]))
    al = math.radians(v["alpha"])
    d1, d2, a = m * z1, m * z2, r["a"]
    ra1, ra2 = d1 / 2 + m, d2 / 2 + m
    s = min(840 / (ra1 + a + ra2), 450 / (2 * max(ra1, ra2)))
    total = (ra1 + a + ra2) * s
    c1x, cy = 500 - total / 2 + ra1 * s, 345
    c2x = c1x + a * s

    if ctx.axes:
        ctx.line(c1x - ra1 * s - 30, cy, c2x + ra2 * s + 30, cy, kind="center")
        for cx, ra in ((c1x, ra1), (c2x, ra2)):
            ctx.line(cx, cy - ra * s - 25, cx, cy + ra * s + 25, kind="center")

    for cx, z, key, ph in ((c1x, z1, ("da1", "df1"), 0.0), (c2x, z2, ("da2", "df2"), math.pi + math.pi / z2)):
        body = _gear_path(cx, cy, z, m, s, al, ph)
        ctx.path(body, None, "fill", "line")
        rp = m * z / 2
        hub = QPainterPath()
        hub.addEllipse(QPointF(cx, cy), max(0.42 * (rp - 1.25 * m), 0.25 * rp) * s, max(0.42 * (rp - 1.25 * m), 0.25 * rp) * s)
        ctx.path(hub, None, None, "faint")
        bore = QPainterPath()
        rb = max(0.16 * rp, 0.6 * m) * s
        bore.addEllipse(QPointF(cx, cy), rb, rb)
        ctx.path(bore, None, "bg", "line")
        ctx.rect(cx - rb * 0.28, cy - rb - rb * 0.3, rb * 0.56, rb * 0.45, None, "line", "bg")

    for cx, d, key in ((c1x, d1, "d1"), (c2x, d2, "d2")):
        ctx.circle(cx, cy, d / 2 * s, key, "center")
    for key, cx, d in (("da1", c1x, ra1 * 2), ("da2", c2x, ra2 * 2), ("df1", c1x, d1 - 2.5 * m), ("df2", c2x, d2 - 2.5 * m),
                       ("db1", c1x, r["db1"]), ("db2", c2x, r["db2"])):
        if ctx.on(key):
            ctx.circle(cx, cy, d / 2 * s, key)
    # adım: pinyon bölüm dairesinde iki diş arası yay
    if ctx.on("p"):
        arc = QPainterPath()
        R = d1 / 2 * s
        arc.arcMoveTo(QRectF(c1x - R, cy - R, 2 * R, 2 * R), 90 - 180 / z1)
        arc.arcTo(QRectF(c1x - R, cy - R, 2 * R, 2 * R), 90 - 180 / z1, 360 / z1)
        ctx.path(arc, "p", None)

    # eksenler arası ölçüsü
    yd = cy - max(ra1, ra2) * s - 28
    ctx.ext(c1x, cy - ra1 * s - 6, c1x, yd - 6, "a")
    ctx.ext(c2x, cy - ra2 * s - 6, c2x, yd - 6, "a")
    ctx.dim(c1x, yd, c2x, yd, ctx.lab("a"), "a", side=-1)

    R1, R2 = d1 / 2 * s, d2 / 2 * s
    put = lambda key, cx, rr, deg, out: ctx.part(key, *_pol(cx, cy, rr, deg), *_pol(cx, cy, rr + out, deg))
    put("d1", c1x, R1, 128, ra1 * s - R1 + 60)
    put("da1", c1x, ra1 * s, 165, 55)
    put("df1", c1x, (d1 / 2 - 1.25 * m) * s, 200, ra1 * s - (d1 / 2 - 1.25 * m) * s + 55)
    put("db1", c1x, r["db1"] / 2 * s, 236, ra1 * s - r["db1"] / 2 * s + 55)
    put("p", c1x, R1, 90, ra1 * s - R1 + 75)
    put("d2", c2x, R2, 52, ra2 * s - R2 + 60)
    put("da2", c2x, ra2 * s, 15, 55)
    put("df2", c2x, (d2 / 2 - 1.25 * m) * s, -20, ra2 * s - (d2 / 2 - 1.25 * m) * s + 55)
    put("db2", c2x, r["db2"] / 2 * s, -56, ra2 * s - r["db2"] / 2 * s + 55)
    ctx.part("a", c1x + (c2x - c1x) * 0.3, yd, c1x + (c2x - c1x) * 0.3, yd - 42)


# ---------------------------------------------------------------- boru
def pipe(ctx):
    r = ctx.r
    x0, x1, yc, R, t = 110, 890, 300, 78, 16
    top, bot = yc - R, yc + R
    fluid = QPainterPath()
    fluid.addRect(QRectF(x0, top, x1 - x0, 2 * R))
    ctx.path(fluid, "q", "bg2", "faint")
    for y0 in (top - t, bot):
        wall = QPainterPath()
        wall.addRect(QRectF(x0, y0, x1 - x0, t))
        ctx.path(wall, None, "fill", "line")
        ctx.hatch(wall, None, 9)
    # yüzey pürüzlülüğü: alt duvarın iç yüzünde büyüteç
    ctx.line(x0, bot, x1, bot, "eps", "line")
    if ctx.axes:
        ctx.line(x0 - 30, yc, x1 + 30, yc, kind="center")
    # kırık uç işaretleri
    for x in (x0, x1):
        ctx.poly([(x, top - t - 8), (x - 6, yc - 30), (x + 6, yc + 30), (x, bot + t + 8)], kind="faint")

    # hız profili (laminer: parabol, türbülanslı: 1/7 kuvvet yasası)
    lam = r.get("re", 1e5) < 2300
    xp, L = 500, 150
    prof = []
    for k in range(41):
        y = -1 + k / 20
        u = (1 - y * y) if lam else max(0.0, 1 - abs(y)) ** (1 / 7)
        prof.append((xp + u * L, yc + y * R))
    ctx.line(xp, top, xp, bot, "v", "line")
    ctx.poly(prof, "v", "ink")
    for k in range(-3, 4):
        y = k / 4
        u = (1 - y * y) if lam else max(0.0, 1 - abs(y)) ** (1 / 7)
        if u * L > 14:
            ctx.arrow(xp, yc + y * R, xp + u * L, yc + y * R, "v", "dim", 9)

    # basınç göstergeleri
    gx = (230, 770)
    for i, x in enumerate(gx):
        ctx.rect(x - 5, 118, 10, top - t - 118, "dp", "line", "fill")
        ctx.circle(x, 100, 30, "dp", "line", "bg")
        ang = 40 if i == 0 else 120            # giriş basıncı yüksek, çıkış düşük
        ctx.line(x, 100, *_pol(x, 100, 22, ang), "dp", "ink")
        ctx.circle(x, 100, 3, "dp", "ink", "ink")
        ctx.text(x + 40, 100, f"p_{i + 1}", "dp", "l", 10, "dim")
    ctx.dim(gx[0] + 34, 52, gx[1] - 34, 52, ctx.lab("dp"), "dp", side=-1)

    # boy ve çap ölçüleri
    yl = bot + t + 52
    ctx.ext(gx[0], bot + t + 6, gx[0], yl + 6, "L")
    ctx.ext(gx[1], bot + t + 6, gx[1], yl + 6, "L")
    ctx.dim(gx[0], yl, gx[1], yl, ctx.lab("L"), "L", side=1)
    xd = 160
    ctx.dim(xd, top, xd, bot, "", "d")
    if ctx.dims or ctx.on("d"):
        ctx.text(xd + 12, yc - 10, ctx.lab("d"), "d", "l", 9.5)

    # debi oku
    ctx.arrow(x1 - 120, yc + R * 0.55, x1 - 20, yc + R * 0.55, "q", "ink", 13, 2.0)
    ctx.text(x1 - 70, yc + R * 0.55 - 18, "Q", "q", size=11, color="ink")
    # pürüzlülük büyüteci
    zx, zy, zr = 660, bot + 95, 34
    ctx.line(*_pol(zx, zy, zr, 115), 640, bot, "eps", "faint")
    ctx.circle(zx, zy, zr, "eps", "line", "bg")
    pts = [(zx - zr + 4 + k * 4, zy - 2 + (6 if k % 2 else -2)) for k in range(int((2 * zr - 8) / 4) + 1)]
    ctx.poly(pts, "eps", "ink")
    ctx.text(zx + zr + 8, zy, "ε", "eps", "l", 11)

    ctx.part("d", xd, yc + 30, xd - 50, yc + 120)
    ctx.part("L", (gx[0] + gx[1]) / 2 - 120, yl, (gx[0] + gx[1]) / 2 - 120, yl + 38)
    ctx.part("v", xp + L * 0.8, yc - R * 0.5, xp + L + 60, yc - R - 45)
    ctx.part("dp", gx[1] + 21, 79, gx[1] + 80, 40)
    ctx.part("eps", zx + 24, zy + 24, zx + 70, zy + 50)
    ctx.part("q", x1 - 40, yc + R * 0.55, x1 - 10, yc + R + 60)


# ---------------------------------------------------------------- tek serbestlik dereceli titreşim
def _zigzag(x, y0, y1, n=7, w=18):
    pts = [(x, y0), (x, y0 + 14)]
    h = (y1 - y0 - 28) / (2 * n)
    for k in range(2 * n):
        pts.append((x + (w if k % 2 == 0 else -w), y0 + 14 + h * (k + 0.5)))
    pts += [(x, y1 - 14), (x, y1)]
    return pts


def sdof(ctx):
    r = ctx.r
    cx = 290
    # tavan
    ceil = QPainterPath()
    ceil.addRect(QRectF(cx - 140, 92, 280, 14))
    ctx.hatch(ceil, None, 9)
    ctx.line(cx - 140, 106, cx + 140, 106, kind="line")
    my0, my1 = 330, 420
    ctx.poly(_zigzag(cx - 55, 106, my0), "k", "line")
    # sönümleyici
    dx = cx + 55
    ctx.line(dx, 106, dx, 190, "c")
    ctx.poly([(dx - 22, 180), (dx - 22, 250), (dx + 22, 250), (dx + 22, 180)], "c", "line")
    ctx.line(dx - 16, 226, dx + 16, 226, "c", w=2.6)
    ctx.line(dx, 226, dx, my0, "c")
    # kütle
    ctx.rect(cx - 110, my0, 220, my1 - my0, "m", "line", "fill")
    ctx.text(cx, (my0 + my1) / 2, "m", "m", size=14, color="ink")
    ctx.arrow(cx + 150, (my0 + my1) / 2, cx + 150, (my0 + my1) / 2 + 70, None, "dim", 10)
    ctx.text(cx + 160, (my0 + my1) / 2 + 40, "x(t)", None, "l", 10)

    # serbest titreşim yanıtı, x(0) = 1, ẋ(0) = 0
    zeta = r.get("zeta", 0.1)
    px0, px1, py, A = 560, 950, 300, 120
    if ctx.axes:
        ctx.line(px0, py, px1 + 10, py, kind="faint")
        ctx.line(px0, py - A - 20, px0, py + A + 20, kind="faint")
    ctx.text(px1 + 14, py, "t", None, "l", 10)
    ctx.text(px0 - 14, py - A - 14, "x", None, "r", 10)
    under = zeta < 1
    wd = math.sqrt(max(1e-9, 1 - zeta * zeta))
    tau_max = (6 * 2 * math.pi / wd) if under else 12
    tau_max = min(tau_max, 60 if under else 40)

    def x_of(tau):
        if under:
            return math.exp(-zeta * tau) * (math.cos(wd * tau) + zeta / wd * math.sin(wd * tau))
        if abs(zeta - 1) < 1e-6:
            return (1 + tau) * math.exp(-tau)
        q = math.sqrt(zeta * zeta - 1)
        s1, s2 = -zeta + q, -zeta - q
        return (s2 * math.exp(s1 * tau) - s1 * math.exp(s2 * tau)) / (s2 - s1)

    N = 400
    X = lambda tau: px0 + (px1 - px0) * tau / tau_max
    curve = [(X(tau_max * k / N), py - A * x_of(tau_max * k / N)) for k in range(N + 1)]
    ctx.poly(curve, None, "ink")
    if under:
        env = [(X(tau_max * k / N), py - A * math.exp(-zeta * tau_max * k / N)) for k in range(N + 1)]
        ctx.poly(env, "zeta", "faint", style=Qt.PenStyle.DashLine)
        ctx.poly([(x, 2 * py - y) for x, y in env], "zeta", "faint", style=Qt.PenStyle.DashLine)
        T = 2 * math.pi / wd
        yt = py + A + 26
        ctx.ext(X(0), py - A * 0.1, X(0), yt + 6, "wd")
        ctx.ext(X(T), py - A * x_of(T) + 8, X(T), yt + 6, "wd")
        ctx.dim(X(0), yt, X(T), yt, "T_d", "wd", side=1)
        ctx.part("wd", X(T * 0.7), yt, X(T * 0.7) + 30, yt + 44)
        ctx.part("zeta", X(T * 2.5), py - A * math.exp(-zeta * T * 2.5), X(T * 2.5) + 40, py - A - 50)
    else:
        ctx.text((px0 + px1) / 2, py + 40, "ζ ≥ 1", "zeta", size=10)
        ctx.part("zeta", X(tau_max * 0.2), py - A * x_of(tau_max * 0.2), X(tau_max * 0.2) + 40, py - A - 30)

    ctx.part("k", cx - 55 + 18, 200, cx - 175, 190)
    ctx.part("c", dx + 22, 215, dx + 90, 160)
    ctx.part("m", cx - 110, my1 - 15, cx - 170, my1 + 50)


# ---------------------------------------------------------------- kiriş
def beam(ctx):

    x0, x1, y0, y1 = 150, 850, 250, 280
    yc = (y0 + y1) / 2
    mid = (x0 + x1) / 2
    ctx.rect(x0, y0, x1 - x0, y1 - y0, None, "line", "fill")
    if ctx.on("sigma"):
        ctx.line(mid - 70, y0, mid + 70, y0, "sigma")
        ctx.line(mid - 70, y1, mid + 70, y1, "sigma")
    if ctx.axes:
        ctx.line(x0 - 30, yc, x1 + 30, yc, kind="center")
        ctx.line(mid, 120, mid, 560, kind="center")
    # mesnetler
    for x, roller in ((x0, False), (x1, True)):
        ctx.poly([(x, y1), (x - 20, y1 + 32), (x + 20, y1 + 32)], None, "line", closed=True, fill="fill")
        gy = y1 + 32
        if roller:
            for dx in (-10, 10):
                ctx.circle(x + dx, gy + 6, 6, None, "line", "fill")
            gy += 12
        ground = QPainterPath()
        ground.addRect(QRectF(x - 30, gy, 60, 9))
        ctx.hatch(ground, None, 7)
        ctx.line(x - 30, gy, x + 30, gy, kind="line")
        ctx.arrow(x, gy + 70, x, gy + 14, "R", "ink", 12, 1.8)
        ctx.text(x + 12, gy + 52, "R", "R", "l", 10)
    # yük
    ctx.arrow(mid, 140, mid, y0 - 2, "F", "ink", 14, 2.2)
    ctx.text(mid + 14, 150, "F", "F", "l", 11, "ink")
    # sehim eğrisi (abartılı)
    amp = 38
    pts = []
    for k in range(81):
        xi = k / 80
        e = xi if xi <= 0.5 else 1 - xi
        pts.append((x0 + (x1 - x0) * xi, yc + amp * (3 * e - 4 * e ** 3)))
    ctx.poly(pts, "delta", "dim", style=Qt.PenStyle.DashLine)
    if ctx.dims or ctx.on("delta"):
        ctx.line(mid + 40, yc, mid + 40, yc + amp, "delta", "dim")
        ctx.head(mid + 40, yc + amp - 10, mid + 40, yc + amp, "delta", "dim", 8)
        ctx.text(mid + 50, yc + amp + 14, "δ", "delta", "l", 10)
    # mesnette dönme
    th = math.atan(3 * amp / (x1 - x0))
    if ctx.on("theta") or ctx.dims:
        arc = QPainterPath()
        R = 70
        arc.arcMoveTo(QRectF(x0 - R, yc - R, 2 * R, 2 * R), 0)
        arc.arcTo(QRectF(x0 - R, yc - R, 2 * R, 2 * R), 0, -math.degrees(th))
        ctx.path(arc, "theta", None, "dim")
        ctx.text(x0 + R + 10, yc + 18, "θ", "theta", "l", 10)
    # moment diyagramı
    by, mh = 440, 100
    mp = QPainterPath(QPointF(x0, by))
    mp.lineTo(mid, by + mh)
    mp.lineTo(x1, by)
    mp.closeSubpath()
    ctx.path(mp, "M", "bg2", "line")
    for k in range(1, 24):
        x = x0 + (x1 - x0) * k / 24
        e = min(x - x0, x1 - x) / ((x1 - x0) / 2)
        ctx.line(x, by, x, by + mh * e, "M" if ctx.on("M") else None, "faint", w=0.8)
    ctx.line(x0 - 20, by, x1 + 20, by, kind="line")
    ctx.text(mid + 12, by + mh + 16, "M_max", "M", "l", 10)
    ctx.text(x0 - 26, by, "M", None, "r", 10)
    # açıklık ölçüsü
    yl = 585
    ctx.ext(x0, y1 + 50, x0, yl + 6, "L")
    ctx.ext(x1, y1 + 62, x1, yl + 6, "L")
    ctx.dim(x0, yl, x1, yl, ctx.lab("L"), "L", side=-1)

    ctx.part("F", mid, 190, mid - 70, 130)
    ctx.part("R", x1, y1 + 90, x1 + 70, y1 + 120)
    ctx.part("M", mid + 160, by + mh * 0.54, mid + 250, by + mh + 8)
    ctx.part("delta", x0 + (x1 - x0) * 0.72, yc + amp * 0.85, x0 + (x1 - x0) * 0.8, yc + 120)
    ctx.part("theta", x0 + 66, yc + 12, x0 + 40, yc - 90)
    ctx.part("sigma", mid + 60, y0, mid + 120, y0 - 70)
    ctx.part("L", x0 + 120, yl, x0 + 120, yl - 36)


# ---------------------------------------------------------------- düzlem duvar
def wall(ctx):
    v = ctx.v
    wx0, wx1, wy0, wy1 = 420, 580, 110, 430
    slab = QPainterPath()
    slab.addRect(QRectF(wx0, wy0, wx1 - wx0, wy1 - wy0))
    ctx.path(slab, "k", "fill", "line")
    ctx.hatch(slab, "k" if ctx.on("k") else None, 14)
    t1, t2 = v["t1"], v["t2"]
    lo, hi = min(t1, t2), max(t1, t2)
    span = (hi - lo) or 1
    Y = lambda t: 360 - (t - lo) / span * 180
    y1, y2 = Y(t1), Y(t2)
    ctx.line(200, y1, wx0, y1, "t1", "ink", w=2.0)
    ctx.line(wx0, y1, wx1, y2, None, "ink", w=2.0)
    ctx.line(wx1, y2, 800, y2, "t2", "ink", w=2.0)
    ctx.text(190, y1, ctx.lab("t1") if ctx.dims or ctx.on("t1") else "T_1", "t1", "r", 10)
    ctx.text(810, y2, ctx.lab("t2") if ctx.dims or ctx.on("t2") else "T_2", "t2", "l", 10)
    ctx.text(wx0 - 90, wy0 + 6, "1", None, "c", 10, "faint")
    ctx.text(wx1 + 90, wy0 + 6, "2", None, "c", 10, "faint")
    # ısı akışı
    ya = 470
    fwd = t1 >= t2
    xa, xb = (330, 670) if fwd else (670, 330)
    ctx.arrow(xa, ya, xb, ya, "q", "ink", 14, 2.2)
    ctx.text(500, ya - 16, "Q̇", "q", size=11, color="ink")
    if ctx.on("qf"):
        ctx.text(500, ya + 20, ctx.lab("qf"), "qf", size=10)
    # kalınlık ölçüsü
    yd = 80
    ctx.ext(wx0, wy0 - 4, wx0, yd - 6, "L")
    ctx.ext(wx1, wy0 - 4, wx1, yd - 6, "L")
    ctx.dim(wx0, yd, wx1, yd, ctx.lab("L"), "L", side=-1)
    # ısıl devre
    cy = 560
    ctx.line(330, cy, 445, cy, "R")
    ctx.poly([(445, cy)] + [(450 + k * 10, cy + (-9 if k % 2 == 0 else 9)) for k in range(10)] + [(555, cy)], "R", "ink")
    ctx.line(555, cy, 670, cy, "R")
    for x, k in ((330, "t1"), (670, "t2")):
        ctx.circle(x, cy, 5, k, "ink", "bg")
    ctx.text(500, cy - 22, "R", "R", size=10)
    ctx.text(316, cy, "T_1", "t1", "r", 9.5)
    ctx.text(684, cy, "T_2", "t2", "l", 9.5)

    ctx.part("k", wx1 - 30, wy1 - 40, wx1 + 60, wy1 + 0)
    ctx.part("L", wx0 + 30, yd, wx0 - 40, yd - 30)
    ctx.part("t1", 290, y1, 300, y1 - 50)
    ctx.part("t2", 710, y2, 700, y2 + 50)
    ctx.part("q", 400, ya, 350, ya + 40)
    ctx.part("qf", 600, ya, 650, ya + 40)
    ctx.part("R", 530, cy + 9, 575, cy + 42)


# ---------------------------------------------------------------- Carnot
def carnot(ctx):
    r = ctx.r
    ox, oy, xm, ym = 210, 540, 840, 80
    TH, TL = r["thk"], r["tlk"]
    tmax = TH * 1.15
    Y = lambda T: oy - (T / tmax) * (oy - ym)
    yH, yL = Y(TH), Y(TL)
    sa, sb = 380, 700
    # alanlar
    qh = QPainterPath()
    qh.addRect(QRectF(sa, yH, sb - sa, oy - yH))
    ql = QPainterPath()
    ql.addRect(QRectF(sa, yL, sb - sa, oy - yL))
    wk = QPainterPath()
    wk.addRect(QRectF(sa, yH, sb - sa, yL - yH))
    if ctx.on("cophp"):
        ctx.path(qh, "cophp", "bg2", "faint")
    elif ctx.on("copr"):
        ctx.path(ql, "copr", "bg2", "faint")
    ctx.path(wk, "eta", "fill", "faint")
    ctx.hatch(ql, "copr" if ctx.on("copr") else None, 16)
    # eksenler
    ctx.arrow(ox, oy, xm + 20, oy, None, "line", 11)
    ctx.arrow(ox, oy, ox, ym - 20, None, "line", 11)
    ctx.text(xm + 30, oy, "s", None, "l", 11)
    ctx.text(ox, ym - 36, "T", None, "c", 11)
    ctx.text(ox - 8, oy + 14, "0 K", None, "r", 9, "faint")
    # çevrim
    ctx.line(sa, yH, sb, yH, "thk", "ink", w=2.0)
    ctx.line(sb, yH, sb, yL, None, "ink", w=2.0)
    ctx.line(sb, yL, sa, yL, "tlk", "ink", w=2.0)
    ctx.line(sa, yL, sa, yH, None, "ink", w=2.0)
    ctx.head(sa, yH, (sa + sb) / 2 + 6, yH, "thk", "ink", 12)
    ctx.head(sb, yH, sb, (yH + yL) / 2 + 6, None, "ink", 12)
    ctx.head(sb, yL, (sa + sb) / 2 - 6, yL, "tlk", "ink", 12)
    ctx.head(sa, yL, sa, (yH + yL) / 2 - 6, None, "ink", 12)
    for (x, y), n, dx, dy in (((sa, yH), "1", -12, -12), ((sb, yH), "2", 12, -12), ((sb, yL), "3", 12, 14),
                              ((sa, yL), "4", -12, 14)):
        ctx.circle(x, y, 4, None, "ink", "ink")
        ctx.text(x + dx, y + dy, n, None, "c", 9.5, "dim")
    for y, key in ((yH, "thk"), (yL, "tlk")):
        ctx.line(ox, y, sa, y, key if ctx.on(key) else None, "faint", Qt.PenStyle.DashLine)
        ctx.text(ox - 10, y, ctx.lab(key) if ctx.dims or ctx.on(key) else ctx.syms[key], key, "r", 9.5)
    ctx.text((sa + sb) / 2, (yH + yL) / 2, "W_net", "eta", size=11, color="ink")
    ctx.text((sa + sb) / 2, (yL + oy) / 2, "Q_L", "copr", size=10.5)
    ctx.text(sb + 60, (yL + oy) / 2, "Q_H", "cophp", "l", 10.5)

    ctx.part("thk", (sa + sb) / 2 - 80, yH, (sa + sb) / 2 - 80, yH - 46)
    ctx.part("tlk", sa + 60, yL, sa - 50, yL + 50)
    ctx.part("eta", sa + 50, (yH + yL) / 2 + 20, sa - 60, (yH + yL) / 2 + 70)
    ctx.part("copr", sb - 40, (yL + oy) / 2 + 30, sb + 50, oy - 20)
    ctx.part("cophp", sb, yH + (yL - yH) * 0.25, sb + 70, yH - 10)


# anahtar sırası = numara sırası
DIAGRAMS = {
    "spur_pair": (spur, ["d1", "d2", "a", "da1", "da2", "df1", "df2", "db1", "db2", "p"]),
    "pipe_loss": (pipe, ["d", "L", "v", "dp", "eps", "q"]),
    "sdof": (sdof, ["m", "k", "c", "zeta", "wd"]),
    "beam_center": (beam, ["F", "R", "M", "delta", "theta", "sigma", "L"]),
    "plane_wall": (wall, ["L", "k", "t1", "t2", "q", "qf", "R"]),
    "carnot": (carnot, ["thk", "tlk", "eta", "copr", "cophp"]),
}


def keys(cid):
    return DIAGRAMS.get(cid, (None, []))[1]
