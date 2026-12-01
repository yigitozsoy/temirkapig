"""Kaynak, hidrolik / pnömatik çizimleri. Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile
numaralı parçalar); grafik için diagrams_elem.chart / nice / linmap.

Köşe kaynağı (kesit + görünüş + kök kesitinde gerilme bileşenleri), alın kaynağı (ağız kesiti + görünüş + Wöhler
eğrisi), kaynak grubu (konsol levha, ağırlık merkezi, en zorlanan köşede gerilme vektörleri), hidrolik silindir
(boyuna kesit + burkulma biçimi), pnömatik silindir (devre + kuvvet–basınç), boru / hortum (kesit + hat + hız ölçeği),
akümülatör (üç hal + p–V eğrisi)."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import fluidpower as FP
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _rpath(pts, closed=True):
    p = QPainterPath(QPointF(*pts[0]))
    for x, y in pts[1:]:
        p.lineTo(x, y)
    if closed:
        p.closeSubpath()
    return p


def _solid(ctx, pts, key=None, fill="fill", step=8, hatch=True):
    """Taranmış kesit çokgeni."""
    path = _rpath(pts)
    ctx.path(path, key, fill, "line")
    if hatch:
        ctx.hatch(path, key if ctx.on(key) else None, step)
    return path


def _moment(ctx, cx, cy, r, a0, a1, key=None, label=None, lx=None, ly=None):
    """Eğri moment oku: a0 → a1 (derece, matematik yönü), uçta ok başı."""
    n = 24
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy - r * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
           for k in range(n + 1)]
    ctx.poly(pts[:-1], key, "ink")
    ctx.head(*pts[-3], *pts[-1], key, "ink", 10)
    if label:
        ctx.text(lx if lx is not None else cx, ly if ly is not None else cy - r - 14, label, key, "c", 10, "ink")


def _bar(ctx, x, y, w, frac, key, label, value):
    """Kullanım çubuğu: çerçeve, dolu kısım, %100 çizgisi."""
    h = 14
    ctx.text(x, y - 14, label, key, "l", 9)
    ctx.rect(x, y, w, h, key, "faint", "bg2")
    f = max(0.0, min(frac, 1.25))
    if f > 0:
        ctx.rect(x, y, w * f / 1.25, h, key, "line", "faint")
    x100 = x + w / 1.25
    ctx.line(x100, y - 4, x100, y + h + 4, None, "ink", w=1.4)
    ctx.text(x + w + 8, y + h / 2, value, key, "l", 9.5, "ink")


def _ticks_log(lo, hi):
    return [10 ** k for k in range(math.ceil(math.log10(lo) - 1e-9), math.floor(math.log10(hi) + 1e-9) + 1)]


def _p10(x):
    return "10" + str(int(round(math.log10(x)))).translate(SUP)


# ================================================================ köşe kaynağı
def fillet(ctx):
    v, r = ctx.v, ctx.r
    arr = int(round(v["arr"]))
    a, t1, t2 = v["a"], v["t1"], v["t2"]
    z = a * math.sqrt(2)                                   # bacak boyu (eşit kenarlı dikiş)
    sc = min(150 / (t1 + 2 * z), 14)
    # ---- kesit A–A
    cx, yb = 210, 430
    T1, Z, T2 = t1 * sc, z * sc, min(max(t2 * sc, 10), 100)     # taban kalınlığı görsel sınırlı
    ctx.text(cx, 96, _tr(ctx, "Kesit A–A", "Section A–A"), None, "c", 10, "ink", True)
    _solid(ctx, [(cx - 160, yb), (cx + 160, yb), (cx + 160, yb + T2), (cx - 160, yb + T2)], "t2")
    top = 150
    xl, xr = cx - T1 / 2, cx + T1 / 2
    _solid(ctx, [(xl, top), (xr, top), (xr, yb), (xl, yb)], "t1")
    # kırık çizgi
    ctx.poly([(xl - 6, top + 4), (cx - 4, top - 6), (cx + 4, top + 6), (xr + 6, top - 4)], None, "faint")
    sides = (1, -1) if arr == 1 else (1,) if arr == 2 else (-1,)
    for sg in sides:
        x0 = xr if sg > 0 else xl
        ctx.poly([(x0, yb), (x0 + sg * Z, yb), (x0, yb - Z)], "a", "line", True, fill="faint")
    if arr == 3 and ctx.axes:
        ctx.line(xr + 70, top - 20, xr + 70, yb + T2 + 20, kind="center")
        ctx.text(xr + 76, top - 10, _tr(ctx, "boru ekseni", "tube axis"), None, "l", 8.5)
    sg = sides[0]
    x0 = xr if sg > 0 else xl
    hx, hy = x0 + sg * Z / 2, yb - Z / 2
    ctx.dim(x0, yb, hx, hy, "", "a")
    ctx.text(x0 + sg * (Z + 14), yb - Z - 4, ctx.lab("a"), "a", "l" if sg > 0 else "r", 9.5)
    ctx.ext(xl, top + 40, xl, 186, "t1")
    ctx.ext(xr, top + 40, xr, 186, "t1")
    ctx.line(xl - 40, 196, xl, 196, "t1", "dim")
    ctx.head(xl - 40, 196, xl, 196, "t1", "dim", 9)
    ctx.line(xr, 196, xr + 40, 196, "t1", "dim")
    ctx.head(xr + 40, 196, xr, 196, "t1", "dim", 9)
    ctx.text(xr + 46, 196, ctx.lab("t1"), "t1", "l", 9.5)
    xd = cx - 182
    ctx.dim(xd, yb, xd, yb + T2, "", "t2")
    ctx.text(xd - 6, yb + T2 + 18, ctx.lab("t2"), "t2", "c", 9.5)

    # ---- görünüş
    ex, y0 = 560, 430
    ctx.text(ex, 96, _tr(ctx, "Görünüş", "Elevation"), None, "c", 10, "ink", True)
    base = QPainterPath()
    base.addRect(QRectF(ex - 150, y0, 300, 20))
    ctx.path(base, "t2", "fill", "line")
    ctx.hatch(base, None, 8)
    hw = 100 if arr != 3 else 60
    ytop = 200
    ctx.rect(ex - hw, ytop, 2 * hw, y0 - ytop, "t1", "line", "fill")
    if arr == 3:
        tw = max(6, min(20, t1 * 60 / max(v["D"] / 2, 1)))
        for sg2 in (-1, 1):
            ctx.line(ex + sg2 * (hw - tw), ytop, ex + sg2 * (hw - tw), y0, None, "faint", DASH)
        if ctx.axes:
            ctx.line(ex, ytop - 30, ex, y0 + 40, kind="center")
        for sg2 in (-1, 1):
            ctx.poly([(ex + sg2 * hw, y0), (ex + sg2 * (hw + 14), y0), (ex + sg2 * hw, y0 - 14)], "ltot", "line", True,
                     fill="faint")
        ctx.dim(ex - hw, ytop - 14, ex + hw, ytop - 14, f"D = {_f(ctx, v['D'])} mm", None, -1)
    weld = QPainterPath()
    weld.addRect(QRectF(ex - hw - (14 if arr == 3 else 0), y0 - 7, 2 * hw + (28 if arr == 3 else 0), 7))
    ctx.path(weld, "ltot", "faint", "line")
    lab = ctx.lab("ltot") if arr == 3 else f"l = {_f(ctx, v['L'])} mm · {ctx.lab('ltot')}"
    ctx.ext(ex - hw, y0 + 22, ex - hw, y0 + 58, "ltot")
    ctx.ext(ex + hw, y0 + 22, ex + hw, y0 + 58, "ltot")
    ctx.dim(ex - hw, y0 + 50, ex + hw, y0 + 50, lab, "ltot", 1)
    # yükler
    ctx.arrow(ex, ytop, ex, ytop - 80, "N", "ink", 13, 2.0)
    ctx.text(ex - 12, ytop - 70, "N", "N", "r", 11, "ink")
    ctx.arrow(ex + 20, ytop - 26, ex + 120, ytop - 26, "V", "ink", 12, 2.0)
    ctx.text(ex + 126, ytop - 26, "V", "V", "l", 11, "ink")
    _moment(ctx, ex, 320, 52, 210, -30, "M", "M", ex + 66, 356)
    if arr == 3:
        _moment(ctx, ex, ytop - 60, 34, 200, -20, None, "T", ex - 48, ytop - 92)

    # ---- kök kesiti ayrıntısı
    qx, qy, Lg = 760, 330, 150
    ctx.text(840, 96, _tr(ctx, "Kök kesitinde gerilmeler", "Stresses on the throat"), None, "c", 10, "ink", True)
    ctx.line(qx - 20, qy, qx + Lg + 30, qy, None, "line")
    ctx.line(qx, qy + 20, qx, qy - Lg - 30, None, "line")
    ctx.poly([(qx, qy), (qx + Lg, qy), (qx, qy - Lg)], None, "line", True, fill="bg2")
    ctx.line(qx, qy, qx + Lg / 2, qy - Lg / 2, None, "ink", DASH)
    mx, my = qx + Lg / 4, qy - Lg / 4
    s2 = 1 / math.sqrt(2)
    ctx.arrow(mx, my, mx + 62 * s2, my + 62 * s2, "sp", "ink", 11, 1.8)
    ctx.text(mx + 62 * s2 + 4, my + 62 * s2 + 14, "σ⊥", "sp", "l", 10.5, "ink")
    ox, oy = 9 * s2, 9 * s2
    ctx.arrow(mx - ox, my - oy, mx - ox + 58 * s2, my - oy - 58 * s2, "tp", "ink", 11, 1.8)
    ctx.text(mx - ox + 58 * s2 - 6, my - oy - 58 * s2 - 12, "τ⊥", "tp", "r", 10.5, "ink")
    ctx.circle(mx, my, 7, "tl", "ink", "bg")
    ctx.circle(mx, my, 2, "tl", "ink", "ink")
    ctx.text(mx - 12, my + 10, "τ∥", "tl", "r", 10.5, "ink")
    yt = 400
    for i, k in enumerate(("sp", "tp", "tl")):
        ctx.text(qx - 10, yt + 20 * i, ctx.lab(k), k, "l", 9.5)
    fe, sl = r["fe"], r["sl"]
    _bar(ctx, qx - 10, 490, 150, r["seq"] / fe, "seq", f"σ_eş / f_u/(β_w·γ_M2) = {_f(ctx, r['seq'])} / {_f(ctx, fe)} MPa",
         f"{_f(ctx, 100 * r['seq'] / fe, 3)} %")
    _bar(ctx, qx - 10, 540, 150, r["sp"] / sl, None, f"σ⊥ / 0,9·f_u/γ_M2 = {_f(ctx, r['sp'])} / {_f(ctx, sl)} MPa",
         f"{_f(ctx, 100 * r['sp'] / sl, 3)} %")
    ctx.text(qx - 10, 588, f"η = {_f(ctx, r['util'], 3)} %", "util", "l", 11, "ink", True)

    ctx.part("a", x0 + sg * Z * 0.3, yb - Z * 0.3, x0 + sg * (Z + 50), yb - 16)
    ctx.part("ltot", ex + hw * 0.6, y0 - 4, ex + hw + 50, y0 - 60)
    ctx.part("t1", cx, 300, cx - 110, 260)
    ctx.part("t2", cx + 120, yb + T2 / 2, cx + 140, yb + T2 + 60)
    ctx.part("N", ex, ytop - 45, ex - 60, ytop - 95)
    ctx.part("V", ex + 90, ytop - 26, ex + 150, ytop - 70)
    ctx.part("M", ex - 45, 346, ex - 110, 380)
    ctx.part("sp", mx + 40 * s2, my + 40 * s2, mx + 110, my + 70)
    ctx.part("tp", mx - ox + 40 * s2, my - oy - 40 * s2, mx + 70, my - 110)
    ctx.part("tl", mx - 5, my - 5, qx - 50, qy - 120)
    ctx.part("seq", qx + 20, 497, qx - 50, 520)
    ctx.part("util", qx + 80, 588, qx + 150, 600)


# ================================================================ alın kaynağı
def butt(ctx):
    v, r = ctx.v, ctx.r
    pen = int(round(v["pen"]))
    t, s = v["t"], v["s"]
    sc = min(110 / t, 9)
    T = t * sc
    S = min(s * sc, T * (0.98 if pen == 2 else 0.48))
    cx, top = 230, 150
    bot = top + T
    g = 4
    tg = math.tan(math.radians(30))
    ctx.text(cx, 96, _tr(ctx, "Ağız kesiti", "Groove section"), None, "c", 10, "ink", True)
    if pen == 1:
        o = T * tg
        lp = [(70, top), (cx - g - o, top), (cx - g, bot), (70, bot)]
        rp = [(390, top), (cx + g + o, top), (cx + g, bot), (390, bot)]
        weld = [(cx - g - o, top), (cx + g + o, top), (cx + g, bot), (cx - g, bot)]
        cap = [(cx - g - o - 4, top), (cx, top - 9), (cx + g + o + 4, top)]
        root = [(cx - g - 4, bot), (cx, bot + 6), (cx + g + 4, bot)]
    elif pen == 2:
        o = S * tg
        lp = [(70, top), (cx - o, top), (cx, top + S), (cx, bot), (70, bot)]
        rp = [(390, top), (cx + o, top), (cx, top + S), (cx, bot), (390, bot)]
        weld = [(cx - o, top), (cx + o, top), (cx, top + S)]
        cap = [(cx - o - 4, top), (cx, top - 7), (cx + o + 4, top)]
        root = None
    else:
        o = S * tg
        lp = [(70, top), (cx - o, top), (cx, top + S), (cx, bot - S), (cx - o, bot), (70, bot)]
        rp = [(390, top), (cx + o, top), (cx, top + S), (cx, bot - S), (cx + o, bot), (390, bot)]
        weld = [(cx - o, top), (cx + o, top), (cx, top + S), (cx, bot - S), (cx + o, bot), (cx - o, bot), (cx, bot - S),
                (cx, top + S)]
        cap = [(cx - o - 4, top), (cx, top - 7), (cx + o + 4, top)]
        root = [(cx - o - 4, bot), (cx, bot + 7), (cx + o + 4, bot)]
    _solid(ctx, lp, "t")
    _solid(ctx, rp, "t")
    if pen == 3:
        ctx.poly(weld[:3], "a", "line", True, fill="faint")
        ctx.poly([(cx, bot - S), (cx + o, bot), (cx - o, bot)], "a", "line", True, fill="faint")
    else:
        ctx.poly(weld, "a", "line", True, fill="faint")
    ctx.poly(cap, "a", "line", False)
    if root:
        ctx.poly(root, "a", "line", False)
    if pen != 1:
        ctx.line(cx, top + S, cx, bot - (S if pen == 3 else 0), None, "ink", w=2.2)
        ctx.text(cx + 24, (top + S + bot - (S if pen == 3 else 0)) / 2,
                 _tr(ctx, "kaynaşmamış kök", "unfused root"), None, "l", 8.5)
    ctx.dim(84, top, 84, bot, "", "t")
    ctx.text(96, (top + bot) / 2, ctx.lab("t"), "t", "l", 9.5)
    xa = 430
    if pen == 3:
        ctx.dim(xa, top, xa, top + S, "", "a")
        ctx.dim(xa, bot - S, xa, bot, "", "a")
    else:
        ctx.dim(xa, top, xa, top + (T if pen == 1 else S), "", "a")
    ctx.ext(cx + 20, top, xa + 6, top, "a")
    ctx.text(xa + 10, top + 14, ctx.lab("a"), "a", "l", 9.5)

    # ---- görünüş (levha düzlemi)
    y0, y1 = 350, 560
    ctx.text(cx, 322, _tr(ctx, "Görünüş", "Elevation"), None, "c", 10, "ink", True)
    ctx.rect(80, y0, cx - 4 - 80, y1 - y0, None, "line", "fill")
    ctx.rect(cx + 4, y0, 380 - cx - 4, y1 - y0, None, "line", "fill")
    seam = QPainterPath()
    seam.addRect(QRectF(cx - 4, y0, 8, y1 - y0))
    ctx.path(seam, "L", "faint", "line")
    for k in range(1, 21):
        yy = y0 + (y1 - y0) * k / 21
        ctx.line(cx - 4, yy, cx + 4, yy - 4, "L", "line", w=0.8)
    ym = (y0 + y1) / 2
    ctx.arrow(80, ym, 24, ym, "F", "ink", 12, 2.0)
    ctx.arrow(380, ym, 436, ym, "F", "ink", 12, 2.0)
    ctx.text(30, ym - 16, "F", "F", "c", 11, "ink")
    ctx.text(430, ym - 16, "F", "F", "c", 11, "ink")
    ctx.arrow(cx + 26, ym + 40, cx + 26, ym - 40, "V", "ink", 11, 1.8)
    ctx.arrow(cx - 26, ym - 40, cx - 26, ym + 40, "V", "ink", 11, 1.8)
    ctx.text(cx + 36, ym - 34, "V", "V", "l", 11, "ink")
    _moment(ctx, 150, ym, 36, 230, 130, "M", "M", 150, ym + 52)
    _moment(ctx, 310, ym, 36, -50, 50, "M")
    ctx.ext(cx + 6, y0, 470, y0, "L")
    ctx.ext(cx + 6, y1, 470, y1, "L")
    ctx.dim(462, y0, 462, y1, "", "L")
    ctx.text(470, y1 + 16, ctx.lab("L"), "L", "r", 9.5)

    # ---- Wöhler eğrisi (log–log)
    gx0, gy0, gx1, gy1 = 590, 520, 960, 130
    X = lambda n: gx0 + (gx1 - gx0) * (math.log10(n) - 4) / 5
    Y = lambda sgm: gy0 + (gy1 - gy0) * (math.log10(sgm) - 1) / 2
    ctx.text((gx0 + gx1) / 2, 96, _tr(ctx, "Wöhler eğrisi (sabit genlik)", "S–N curve (constant amplitude)"), None, "c", 10,
             "ink", True)
    for n in _ticks_log(1e4, 1e9):
        ctx.line(X(n), gy0, X(n), gy1, None, "faint", w=0.5)
        ctx.text(X(n), gy0 + 14, _p10(n), None, "c", 8.5)
    for sgm in (10, 20, 50, 100, 200, 500, 1000):
        ctx.line(gx0, Y(sgm), gx1, Y(sgm), None, "faint", w=0.5)
        ctx.text(gx0 - 6, Y(sgm), _f(ctx, sgm), None, "r", 8.5)
    ctx.rect(gx0, gy1, gx1 - gx0, gy0 - gy1, None, "faint", None)
    ctx.text((gx0 + gx1) / 2, gy0 + 34, _tr(ctx, "çevrim sayısı N", "cycles N"), None, "c", 9.5)
    ctx.text(gx0, gy1 - 14, "Δσ, MPa", None, "l", 9.5)
    dsc, dsD = r["dsc"], r["dsD"]
    curve = [(X(n), Y(min(1000, dsc * (2e6 / n) ** (1 / 3)))) for n in (1e4, 3e4, 1e5, 3e5, 1e6, 2e6, 5e6)]
    curve.append((X(1e9), Y(dsD)))
    ctx.poly(curve, "dsc", "ink")
    ctx.circle(X(2e6), Y(dsc), 4, "dsc", "ink", "ink")
    ctx.text(X(2e6) + 8, Y(dsc) - 14, f"FAT {_f(ctx, v['fat'])} · Δσ_C = {_f(ctx, dsc)}", "dsc", "l", 9)
    ctx.text(X(3e8), Y(dsD) + 14, f"Δσ_D = {_f(ctx, dsD)}", "dsc", "c", 8.5)
    ds = r["ds"] * v["gMf"]
    if ds > 10:
        yd = Y(min(ds, 1000))
        ctx.line(gx0, yd, gx1, yd, "ds", "dim", DASH)
        ctx.text(gx0 + 6, yd - 12, f"γ_Mf·Δσ = {_f(ctx, ds)}", "ds", "l", 9)
        Nn = r["Nn"]
        if Nn < math.inf and Nn > 1e4:
            xn = X(min(Nn, 1e9))
            ctx.line(xn, yd, xn, gy0, "N", "dim", DOT)
            ctx.circle(xn, yd, 6, "N", "ink", "bg")
            pn = (xn, yd)
        else:
            ctx.arrow(gx1 - 90, yd + 16, gx1 - 10, yd + 16, "N", "ink", 9)
            ctx.text(gx1 - 94, yd + 16, "N → ∞", "N", "r", 9)
            pn = (gx1 - 40, yd + 16)
    else:
        pn = (gx1 - 40, gy0 - 20)
        ctx.text(*pn, "N → ∞", "N", "r", 9)
        yd = gy0 - 20
    xr_ = X(min(max(v["Nreq"], 1e4), 1e9))
    ctx.line(xr_, gy1, xr_, gy0, None, "faint", DASH)
    ctx.text(xr_ + 4, gy1 + 12, "N_ist", None, "l", 8.5)

    ctx.text(cx, 296, f"σ_eş = {_f(ctx, r['seq'])} MPa  ≤  σ_em = {_f(ctx, r['sall'])} MPa  ({_f(ctx, r['util'], 3)} %)", "seq",
             "c", 9.5, "ink")
    ctx.part("t", 84, (top + bot) / 2 + 10, 40, bot + 40)
    ctx.part("a", cx, top + 4, cx + 60, top - 50)
    ctx.part("L", 462, (y0 + y1) / 2 + 30, 500, (y0 + y1) / 2 + 70)
    ctx.part("F", 400, ym, 410, ym + 60)
    ctx.part("V", cx + 26, ym + 20, cx + 70, ym + 70)
    ctx.part("M", 150 - 30, ym + 18, 110, y1 + 40)
    ctx.part("seq", cx + 120, 296, cx + 200, 330)
    ctx.part("ds", gx0 + 40, yd, gx0 + 40, yd + 50)
    ctx.part("dsc", X(2e6), Y(dsc), X(2e6) - 60, Y(dsc) - 50)
    ctx.part("N", *pn, pn[0] - 10, pn[1] + 60)


# ================================================================ kaynak grubu
def group(ctx):
    v, r = ctx.v, ctx.r
    kind = int(round(v["kind"]))
    b, h, e = v["b"], v["h"], v["e"]
    sc = min(330 / (b + max(e, 0) + 60), 360 / h)
    B, Hh, E = b * sc, h * sc, max(e, 0) * sc
    x0, yc = 150, 330
    # kolon başlığı (ön görünüş) ve konsol levha
    ctx.rect(x0 - 60, 70, B + 60, 520, None, "faint", "bg2")
    ctx.text(x0 - 30, 84, _tr(ctx, "kolon", "column"), None, "c", 8.5)
    xe = x0 + B + E
    ctx.rect(x0, yc - Hh / 2, B + E + 40, Hh, "a", "line", "fill")
    segs = {1: [((0, 1), (1, 1)), ((0, -1), (1, -1))], 2: [((0, 1), (0, -1)), ((1, 1), (1, -1))],
            3: [((0, 1), (1, 1)), ((0, -1), (1, -1)), ((0, 1), (0, -1))],
            4: [((0, 1), (1, 1)), ((0, -1), (1, -1)), ((0, 1), (0, -1)), ((1, 1), (1, -1))]}[kind]
    for (u0, w0), (u1, w1) in segs:
        ctx.line(x0 + u0 * B, yc - w0 * Hh / 2, x0 + u1 * B, yc - w1 * Hh / 2, "a", "ink", w=5)
    # ağırlık merkezi
    gx = x0 + r["xb"] * sc
    ctx.circle(gx, yc, 6, "xb", "ink", "bg")
    ctx.line(gx - 10, yc, gx + 10, yc, "xb", "ink")
    ctx.line(gx, yc - 10, gx, yc + 10, "xb", "ink")
    ctx.text(gx + 10, yc + 16, "G", "xb", "l", 10, "ink")
    _moment(ctx, gx, yc, 34, 150, 30 - 0.01, "Ip", "T", gx, yc - 50)
    # yük
    ctx.arrow(xe, yc - Hh / 2 - 90, xe, yc - Hh / 2, "P", "ink", 13, 2.2)
    ctx.text(xe + 10, yc - Hh / 2 - 74, "P", "P", "l", 12, "ink")
    if ctx.axes:
        ctx.line(xe, yc - Hh / 2, xe, yc + Hh / 2 + 30, kind="center")
        ctx.line(x0 - 40, yc, xe + 60, yc, kind="center")
    # ölçüler
    yd = yc - Hh / 2 - 26
    ctx.dim(x0, yd, x0 + B, yd, ctx.lab("b"), "b", -1)
    if E > 4:
        ctx.dim(x0 + B, yd, xe, yd, ctx.lab("e"), "e", -1)
    else:
        ctx.text(xe + 10, yd, ctx.lab("e"), "e", "l", 9.5)
    ctx.dim(x0 - 30, yc - Hh / 2, x0 - 30, yc + Hh / 2, "", "h")
    ctx.text(x0 - 36, yc + Hh / 2 + 18, ctx.lab("h"), "h", "c", 9.5)
    ydx = yc + Hh / 2 + 34
    if r["xb"] * sc > 6:
        ctx.dim(x0, ydx, gx, ydx, "", "xb")
    ctx.ext(gx, yc + 12, gx, ydx + 6, "xb")
    ctx.text(gx + 8, ydx + 18, ctx.lab("xb"), "xb", "l", 9.5)
    # en zorlanan köşe ve gerilme vektörleri
    px, py = gx + r["rx"] * sc, yc - r["ry"] * sc
    tv, tt = r["tv"], r["tt"]
    T = r["T"] * 1e6
    Ip = r["Ip"]
    tx, ty = T * r["ry"] / Ip, -T * r["rx"] / Ip              # y yukarı
    k = 90 / max(r["tr"], 1e-9)
    ctx.circle(px, py, 5, "tr", "ink", "ink")
    ctx.arrow(px, py, px, py + tv * k, "tv", "dim", 10, 1.6)
    ctx.arrow(px, py, px + tx * k, py - ty * k, "tt", "dim", 10, 1.6)
    ex_, ey_ = px + tx * k, py - (ty - tv) * k
    ctx.arrow(px, py, ex_, ey_, "tr", "ink", 12, 2.2)
    ctx.line(px + tx * k, py - ty * k, ex_, ey_, None, "faint", DASH)
    ctx.line(px, py + tv * k, ex_, ey_, None, "faint", DASH)
    ctx.text(px + 8, py + tv * k + 6, "τ_P", "tv", "l", 9.5)
    ctx.text(px + tx * k + 8, py - ty * k, "τ_T", "tt", "l", 9.5)
    ctx.text(ex_ + 8, ey_ + 4, "τ_R", "tr", "l", 10, "ink")
    # sonuç listesi
    lx = 720
    ctx.text(lx, 120, _tr(ctx, "En zorlanan köşe", "Most stressed corner"), None, "l", 10, "ink", True)
    for i, key in enumerate(("Aw", "Ip", "T", "tv", "tt", "tr", "Fw", "FwRd")):
        ctx.text(lx, 150 + 24 * i, ctx.lab(key), key if key in ("tv", "tt", "tr") else None, "l", 9.5)
    _bar(ctx, lx, 400, 150, r["util"] / 100, "util", _tr(ctx, "F_w,Ed / F_w,Rd", "F_w,Ed / F_w,Rd"),
         f"{_f(ctx, r['util'], 3)} %")

    ctx.part("b", x0 + B * 0.3, yd, x0 + B * 0.3, yd - 46)
    ctx.part("h", x0 - 30, yc + Hh / 4, x0 - 75, yc + Hh / 4 + 40)
    ctx.part("e", x0 + B + E * 0.75, yd, x0 + B + E * 0.75 + 30, yd - 50)
    ctx.part("P", xe, yc - Hh / 2 - 45, xe + 50, yc - Hh / 2 - 100)
    ctx.part("a", x0 + B * 0.6, yc + Hh / 2, x0 + B * 0.6, yc + Hh / 2 + 80)
    ctx.part("xb", gx, yc + 6, gx - 40, yc + 70)
    ctx.part("Ip", gx - 34 * 0.87, yc - 17, gx - 80, yc - 70)
    ctx.part("tv", px, py + tv * k * 0.6, px - 50, py + tv * k + 30)
    ctx.part("tt", px + tx * k * 0.6, py - ty * k * 0.6, px + tx * k + 70, py - ty * k - 30)
    ctx.part("tr", (px + ex_) / 2, (py + ey_) / 2, ex_ + 20, ey_ + 70)
    ctx.part("util", lx + 60, 407, lx + 60, 450)


# ================================================================ silindir (ortak)
def _cyl(ctx, x0, x1, yc, Dp, dp, xp, xr, keys, ports=True, pneu=False, down=False):
    """Boyuna kesit: arka kapak x0, ön kapak x1, piston merkezi xp, mil ucu xr. Dp / dp: piston / mil yüksekliği (px).
    keys: {"D", "d", "p", "Q", "Qret"} -> anahtar ya da None. Kapak ve gövde taranır."""
    w = 10 if not pneu else 7
    top, bot = yc - Dp / 2, yc + Dp / 2
    pw = 26
    # basınçlı oda (arka taraf) ve ön oda
    ctx.rect(x0 + 24, top, xp - pw / 2 - x0 - 24, Dp, keys.get("p"), "faint", "bg2")
    ctx.rect(xp + pw / 2, top, x1 - xp - pw / 2, Dp, None, "faint", "bg")
    for y in (top - w, bot):
        _solid(ctx, [(x0 + 24, y), (x1, y), (x1, y + w), (x0 + 24, y + w)], keys.get("D"), step=7)
    ext = 14 if not pneu else 22
    _solid(ctx, [(x0, top - w - ext), (x0 + 24, top - w - ext), (x0 + 24, bot + w + ext), (x0, bot + w + ext)], None)
    hd = [(x1, top - w - ext), (x1 + 30, top - w - ext), (x1 + 30, yc - dp / 2 - 3), (x1, yc - dp / 2 - 3)]
    _solid(ctx, hd, None)
    _solid(ctx, [(x1, yc + dp / 2 + 3), (x1 + 30, yc + dp / 2 + 3), (x1 + 30, bot + w + ext), (x1, bot + w + ext)], None)
    if pneu:
        for y in (top - w - ext + 6, bot + w + ext - 6):
            ctx.line(x0 + 24, y, x1, y, None, "faint", DASH)
    _solid(ctx, [(xp - pw / 2, top), (xp + pw / 2, top), (xp + pw / 2, bot), (xp - pw / 2, bot)], keys.get("D"), step=7)
    ctx.rect(xp + pw / 2, yc - dp / 2, xr - xp - pw / 2, dp, keys.get("d"), "line", "fill")
    if ctx.axes:
        ctx.line(x0 - 50, yc, xr + 50, yc, kind="center")
    # bağlantı gözleri
    for xe in (x0 - 26, xr + 22):
        ctx.circle(xe, yc, 18, None, "line", "fill")
        ctx.circle(xe, yc, 7, None, "line", "bg")
    ctx.rect(x0 - 26, yc - 10, 26, 20, None, "line", "fill")
    ctx.rect(xr, yc - 10, 8, 20, None, "line", "fill")
    pa = pb = None
    if ports:
        for xx, key in ((x0 + 44, keys.get("Q")), (x1 - 22, keys.get("Qret"))):
            if down:
                ctx.rect(xx - 7, bot, 14, ext + w + 22, key, "line", "fill")
            else:
                ctx.rect(xx - 7, top - w - ext - 22, 14, ext + w + 22, key, "line", "fill")
        yy = bot + w + ext + 22 if down else top - w - ext - 22
        pa, pb = (x0 + 44, yy), (x1 - 22, yy)
    return top - w - ext, bot + w + ext, pa, pb


# ================================================================ hidrolik silindir
def hyd_cyl(ctx):
    v, r = ctx.v, ctx.r
    D, d = v["D"], v["d"]
    Dp = 130
    dp = max(12, Dp * d / D)
    x0, x1, yc = 120, 600, 250
    frac = 0.62
    xmin, xmax = x0 + 24 + 13, x1 - 13
    xp = xmin + frac * (xmax - xmin)
    xr = 840
    tp, bt, pa, pb = _cyl(ctx, x0, x1, yc, Dp, dp, xp, xr, {"D": "D", "d": "d", "p": "p", "Q": "Q", "Qret": "Qret"})
    ctx.text((x0 + xp) / 2 + 20, yc + 6, f"p = {_f(ctx, v['p'])} bar", "p", "c", 10, "ink", True)
    # debiler
    ctx.arrow(pa[0], pa[1] - 50, pa[0], pa[1] - 4, "Q", "ink", 11, 1.8)
    ctx.text(pa[0] + 10, pa[1] - 40, f"Q = {ctx.val('Q')}", "Q", "l", 9.5)
    ctx.arrow(pb[0], pb[1] - 4, pb[0], pb[1] - 50, "Qret", "ink", 11, 1.8)
    ctx.text(pb[0] - 10, pb[1] - 40, _tr(ctx, "dönüş", "return"), "Qret", "r", 9.5)
    ctx.text(pa[0] - 12, pa[1] + 8, "A", None, "r", 9)
    ctx.text(pb[0] + 12, pb[1] + 8, "B", None, "l", 9)
    # kuvvetler
    ctx.arrow(xr + 44, yc, xr + 110, yc, "F1", "ink", 13, 2.2)
    ctx.text(xr + 80, yc - 16, "F₁", "F1", "c", 11, "ink")
    ctx.arrow(xr + 110, yc + 44, xr + 44, yc + 44, "F2", "dim", 11, 1.6)
    ctx.text(xr + 80, yc + 60, "F₂", "F2", "c", 10)
    # ölçüler
    ctx.dim(x0 + 70, yc - Dp / 2, x0 + 70, yc + Dp / 2, "", "D")
    ctx.text(x0 + 78, yc + Dp / 2 - 14, ctx.lab("D"), "D", "l", 9.5)
    xdd = 760
    ctx.dim(xdd, yc - dp / 2, xdd, yc + dp / 2, "", "d")
    ctx.text(xdd + 8, yc + dp / 2 + 14, ctx.lab("d"), "d", "l", 9.5)
    ys = bt + 26
    ctx.ext(xmin, yc + Dp / 2 - 4, xmin, ys + 6, "s")
    ctx.ext(xmax, yc + Dp / 2 - 4, xmax, ys + 6, "s")
    ctx.dim(xmin, ys, xmax, ys, ctx.lab("s"), "s", 1)
    # burkulma: bağlantı boyu ve burkulma biçimi
    ya = 500
    xa, xb = x0 - 26, xr + 22
    ctx.ext(xa, yc + 22, xa, ya + 10, "Lk")
    ctx.ext(xb, yc + 22, xb, ya + 10, "Lk")
    ctx.dim(xa, bt + 80, xb, bt + 80, f"L = L_kapalı + s = {_f(ctx, v['Lc'] + v['s'])} mm", None, 1)
    K = v["K"]
    ctx.line(xa, ya, xb, ya, None, "line", w=2)
    amp = 34
    pts = []
    for i in range(61):
        u = i / 60
        if K >= 1.5:
            w_ = 1 - math.cos(math.pi * u / 2)
        elif K >= 0.85:
            w_ = math.sin(math.pi * u)
        elif K >= 0.6:
            w_ = (math.sin(4.493 * u) - 4.493 * u * math.cos(4.493)) / 4.6 - u * (math.sin(4.493) - 4.493 * math.cos(4.493)) / 4.6
            w_ *= 1.4
        else:
            w_ = (1 - math.cos(2 * math.pi * u)) / 2
        pts.append((xa + (xb - xa) * u, ya - amp * w_))
    ctx.poly(pts, "Lk", "ink", style=DASH)
    # uç işaretleri
    def fixed(x, sg):
        p = QPainterPath()
        p.addRect(QRectF(x - (12 if sg < 0 else 0), ya - 22, 12, 44))
        ctx.hatch(p, None, 6)
        ctx.line(x, ya - 22, x, ya + 22, None, "ink", w=1.8)

    def pin(x):
        ctx.circle(x, ya, 6, None, "ink", "bg")

    left_fixed = K >= 0.6 and K != 1.0
    right_fixed = K <= 0.55
    fixed(xa, -1) if left_fixed else pin(xa)
    if K >= 1.5:
        pass
    elif right_fixed:
        fixed(xb, 1)
    else:
        pin(xb)
        ctx.line(xb - 4, ya + 12, xb + 14, ya + 12, None, "line") if K < 0.85 else None
    ctx.dim(xa, ya + 48, xa + (xb - xa) * min(K, 1.0), ya + 48, ctx.lab("Lk"), "Lk", 1)
    ctx.text(xb, ya + 90, f"S_k = F_k / F₁ = {_f(ctx, r['Fk'])} / {_f(ctx, r['F1'])} = {_f(ctx, r['Sk'], 3)}", "Sk", "r",
             10, "ink", True)
    ctx.text(xa, ya - 56, _tr(ctx, "Burkulma biçimi", "Buckling shape"), None, "l", 9.5)

    ctx.part("D", x0 + 70, yc + 20, x0 - 10, yc + Dp / 2 + 60)
    ctx.part("d", xdd, yc, xdd + 40, yc - 80)
    ctx.part("s", (xmin + xmax) / 2 - 100, ys, (xmin + xmax) / 2 - 140, ys + 40)
    ctx.part("p", (x0 + xp) / 2 + 40, yc + 30, (x0 + xp) / 2 + 60, yc - Dp / 2 - 60)
    ctx.part("Q", pa[0], pa[1] - 30, pa[0] - 50, pa[1] - 50)
    ctx.part("Qret", pb[0], pb[1] - 30, pb[0] + 50, pb[1] - 50)
    ctx.part("F1", xr + 90, yc, xr + 100, yc - 60)
    ctx.part("F2", xr + 60, yc + 44, xr + 40, yc + 100)
    ctx.part("Lk", xa + (xb - xa) * 0.3, ya - amp * 0.8, xa + (xb - xa) * 0.3 + 40, ya - 70)
    ctx.part("Sk", xb - 135, ya + 90, xb - 200, ya + 112)


# ================================================================ pnömatik silindir
def pneu_cyl(ctx):
    v, r = ctx.v, ctx.r
    D, d = v["D"], r["d"]
    Dp = 110
    dp = max(10, Dp * d / D)
    x0, x1, yc = 110, 480, 200
    xmin, xmax = x0 + 37, x1 - 13
    xp = xmin + 0.55 * (xmax - xmin)
    xr = 620
    tp, bt, pa, pb = _cyl(ctx, x0, x1, yc, Dp, dp, xp, xr, {"D": "D", "d": "d", "p": "p"}, True, True, True)
    ctx.text((x0 + xp) / 2 + 20, yc + 6, f"p = {_f(ctx, v['p'])} bar", "p", "c", 10, "ink", True)
    # yük kütlesi ve kızak
    ctx.rect(xr + 42, yc - 40, 90, 80, "m", "line", "fill")
    ctx.text(xr + 87, yc, f"m = {_f(ctx, v['m'])} kg", "m", "c", 9.5, "ink")
    g = QPainterPath()
    g.addRect(QRectF(xr + 20, yc + 40, 150, 8))
    ctx.hatch(g, None, 6)
    ctx.line(xr + 20, yc + 40, xr + 170, yc + 40, None, "line")
    ctx.arrow(xr + 60, yc - 58, xr + 130, yc - 58, "v", "ink", 11, 1.8)
    ctx.text(xr + 136, yc - 58, ctx.lab("v"), "v", "l", 9.5)
    ctx.arrow(xr + 140, yc + 12, xr + 200, yc + 12, "F1", "ink", 12, 2.0)
    ctx.text(xr + 206, yc + 12, "F₁", "F1", "l", 11, "ink")
    ctx.dim(x0 + 60, yc - Dp / 2, x0 + 60, yc + Dp / 2, "", "D")
    ctx.text(x0 + 68, yc + Dp / 2 - 12, ctx.lab("D"), "D", "l", 9.5)
    ctx.dim(560, yc - dp / 2, 560, yc + dp / 2, "", "d")
    ctx.text(566, yc - dp / 2 - 12, ctx.lab("d"), "d", "l", 9.5)
    ys = tp - 30
    ctx.ext(xmin, yc - Dp / 2 + 4, xmin, ys - 6, "s")
    ctx.ext(xmax, yc - Dp / 2 + 4, xmax, ys - 6, "s")
    ctx.dim(xmin, ys, xmax, ys, ctx.lab("s"), "s", -1)
    # 5/2 valf, hortumlar, hava kaynağı
    vx, vy, cw, ch = 300, 440, 70, 46
    for i in range(2):
        ctx.rect(vx - cw + i * cw, vy, cw, ch, "Qv", "line", "fill")
    # sol kutu: P→B, A→R; sağ kutu: P→A, B→R (şematik oklar)
    ctx.arrow(vx - cw + 20, vy + ch - 4, vx - cw + 50, vy + 4, "Qv", "dim", 8)
    ctx.arrow(vx - cw + 50, vy + ch - 4, vx - cw + 20, vy + 4, "Qv", "dim", 8)
    ctx.arrow(vx + 20, vy + ch - 4, vx + 20, vy + 4, "Qv", "dim", 8)
    ctx.arrow(vx + 50, vy + 4, vx + 50, vy + ch - 4, "Qv", "dim", 8)
    ctx.poly([(vx - cw - 14, vy + 8), (vx - cw - 14, vy + ch - 8)], None, "line")
    ctx.text(vx + cw + 8, vy + ch / 2, "5/2", None, "l", 9)
    # hortumlar: A (arka) ve B (ön) portlardan valfin üstüne
    ha = [(pa[0], pa[1]), (pa[0], vy - 50), (vx + 20, vy - 50), (vx + 20, vy)]
    hb = [(pb[0], pb[1]), (pb[0], vy - 28), (vx + 50, vy - 28), (vx + 50, vy)]
    ctx.poly(ha, "Lh", "ink")
    ctx.poly(hb, "Lh", "ink")
    ctx.text(pa[0] + 8, (pa[1] + vy - 50) / 2, ctx.lab("Lh"), "Lh", "l", 9)
    # besleme
    sx, sy = vx + 20, vy + ch + 70
    ctx.line(vx + 20, vy + ch, sx, sy - 22, "Q", "ink")
    ctx.circle(sx, sy, 22, "Q", "line", "fill")
    ctx.poly([(sx - 9, sy + 8), (sx, sy - 10), (sx + 9, sy + 8)], "Q", "ink", True, fill="ink")
    ctx.text(sx + 30, sy, _tr(ctx, f"kompresör · Q_k = {ctx.val('Qc')}", f"compressor · Q_k = {ctx.val('Qc')}"), "Q", "l", 9)
    for xx in (vx - 30, vx + 50):
        ctx.poly([(xx - 7, vy + ch + 16), (xx + 7, vy + ch + 16), (xx, vy + ch + 4)], None, "line", True)
        ctx.line(xx, vy + ch, xx, vy + ch + 4, None, "line")
    ctx.text(vx - cw - 20, vy + ch + 30, f"Q_v = {ctx.val('Qv')}", "Qv", "r", 9)

    # kuvvet – basınç grafiği
    gx0, gy0, gx1, gy1 = 640, 570, 950, 350
    pmax = max(10.0, v["p"] * 1.2)
    fmax = max(r["F1th"] * pmax / max(v["p"], 0.1), v["F"]) * 1.1
    X, Y = linmap(0, pmax, gx0, gx1), linmap(0, fmax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, pmax, 5), nice(0, fmax, 4), _tr(ctx, "basınç p, bar", "pressure p, bar"),
          "F, N", 3, 4)
    k1, k2 = r["F1th"] / v["p"], r["F2th"] / v["p"]
    ctx.line(X(0), Y(0), X(pmax), Y(k1 * pmax), "F1", "ink")
    ctx.line(X(0), Y(0), X(pmax), Y(k2 * pmax), None, "dim", DASH)
    ctx.line(X(0), Y(0), X(pmax), Y(k1 * pmax * r["LRrec"] / 100), None, "faint", DOT)
    ctx.line(gx0, Y(v["F"]), gx1, Y(v["F"]), "m", "dim", DASH)
    ctx.text(gx1 - 4, Y(v["F"]) + 12, _tr(ctx, f"yük F = {_f(ctx, v['F'])} N", f"load F = {_f(ctx, v['F'])} N"), "m", "r", 8.5)
    ctx.text(X(pmax) - 4, Y(k1 * pmax) - 12, "F₁,th", "F1", "r", 9)
    ctx.text(X(pmax) - 4, Y(k2 * pmax) + 14, "F₂,th", None, "r", 9)
    ctx.circle(X(v["p"]), Y(r["F1th"]), 4, "F1", "ink", "ink")
    ctx.text(gx0 + 6, gy1 + 14, _tr(ctx, f"··· %{_f(ctx, r['LRrec'])} yük oranı", f"··· {_f(ctx, r['LRrec'])} % load ratio"),
             None, "l", 8.5)
    ctx.text(gx0, 296, f"V_ç = {ctx.val('Vc')}  ·  Q = {ctx.val('Q')}", "Vc", "l", 9.5, "ink")

    ctx.part("D", x0 + 60, yc + 18, x0 + 20, bt + 50)
    ctx.part("d", 560, yc, 590, yc + 70)
    ctx.part("s", (xmin + xmax) / 2 - 70, ys, (xmin + xmax) / 2 - 70, ys - 36)
    ctx.part("p", (x0 + xp) / 2 - 20, yc - 30, (x0 + xp) / 2 + 20, bt + 70)
    ctx.part("F1", xr + 180, yc + 12, xr + 220, yc + 60)
    ctx.part("m", xr + 120, yc + 30, xr + 170, yc + 90)
    ctx.part("v", xr + 100, yc - 58, xr + 100, yc - 100)
    ctx.part("Lh", pa[0], (pa[1] + vy - 50) / 2 + 10, pa[0] - 60, (pa[1] + vy - 50) / 2 + 40)
    ctx.part("Qv", vx - cw + 10, vy + ch / 2, vx - cw - 60, vy - 10)
    ctx.part("Q", sx - 16, sy + 16, sx - 70, sy + 20)
    ctx.part("Vc", gx0 + 4, 296, gx0 - 40, 326)


# ================================================================ hidrolik boru / hortum
def hyd_line(ctx):
    v, r = ctx.v, ctx.r
    hose = round(v["hose"]) == 2
    di, OD = r["di"], r["OD"]
    cx, cy, Ro = 200, 290, 120
    if hose:
        Ri = Ro * 0.55
        ctx.circle(cx, cy, Ro, None, "line", "fill")
        for rr in (Ro * 0.68, Ro * 0.8):
            ctx.circle(cx, cy, rr, None, "faint", None, DASH)
        ctx.circle(cx, cy, Ro * 0.9, None, "line", None)
        ctx.text(cx, cy - Ro - 16, _tr(ctx, "iç kauçuk · 2 tel örgü · dış kılıf", "inner tube · 2 wire braids · cover"),
                 None, "c", 8.5)
    else:
        Ri = Ro * di / OD
        ring = QPainterPath()
        ring.addEllipse(QPointF(cx, cy), Ro, Ro)
        ring.addEllipse(QPointF(cx, cy), Ri, Ri)
        ring.setFillRule(Qt.FillRule.OddEvenFill)
        ctx.path(ring, "pperm", "fill", "line")
        ctx.hatch(ring, "pperm" if ctx.on("pperm") else None, 8)
        ctx.dim(cx - Ro, cy + Ro + 26, cx + Ro, cy + Ro + 26, f"d_a = {_f(ctx, OD)} mm", None, 1)
    inner = QPainterPath()
    inner.addEllipse(QPointF(cx, cy), Ri, Ri)
    ctx.path(inner, "v", "bg2", "line")
    rq = Ri * min(1.0, r["dreq"] / di)
    ctx.circle(cx, cy, rq, "dreq", "dim", None, DOT)
    ctx.dim(cx - Ri, cy, cx + Ri, cy, "", "di")
    ctx.text(cx, cy + 16, ctx.lab("di"), "di", "c", 9.5, "ink")
    ctx.circle(cx, cy - Ri * 0.5, 8, "v", "ink", "bg")
    ctx.line(cx - 5, cy - Ri * 0.5 - 5, cx + 5, cy - Ri * 0.5 + 5, "v", "ink")
    ctx.line(cx - 5, cy - Ri * 0.5 + 5, cx + 5, cy - Ri * 0.5 - 5, "v", "ink")
    ctx.text(cx + 14, cy - Ri * 0.5, ctx.lab("v"), "v", "l", 9.5)
    ctx.text(cx, 110, fmt(r["name"], ctx.is_tr), None, "c", 10, "ink", True)

    # hat şeması: pompa → hat → tüketici
    px, py = 480, 170
    ctx.circle(px, py, 24, None, "line", "fill")
    ctx.poly([(px - 10, py + 12), (px, py - 14), (px + 10, py + 12)], None, "ink", True, fill="ink")
    ctx.line(px, py + 24, px, py + 54, None, "line")
    ctx.rect(px - 40, py + 54, 80, 26, None, "faint", "bg2")
    ctx.text(px, py + 67, _tr(ctx, "tank", "tank"), None, "c", 8.5)
    run = [(px + 24, py), (700, py), (700, 260), (900, 260)]
    for p0, p1 in zip(run[:-1], run[1:]):
        ctx.line(*p0, *p1, "L", "ink", w=4)
    ctx.rect(900, 236, 50, 48, None, "line", "fill")
    ctx.text(925, 260, _tr(ctx, "tük.", "load"), None, "c", 8.5)
    ctx.arrow(560, py - 16, 640, py - 16, "Q", "ink", 11, 1.8)
    ctx.text(600, py - 32, ctx.lab("Q"), "Q", "c", 9.5)
    ctx.text(720, 216, f"L = {_f(ctx, v['L'])} m · ΣK = {_f(ctx, v['K'])}", "L", "l", 9)
    ctx.text(px + 30, py + 30, f"p = {_f(ctx, v['p'])} bar", "p", "l", 9.5, "ink")
    # basınç düşüşü (hat boyunca, abartılı)
    gx0, gy0, gx1, gy1 = 480, 430, 950, 330
    ctx.line(gx0, gy0, gx1, gy0, None, "faint")
    ctx.line(gx0, gy0, gx0, gy1 - 10, None, "faint")
    ctx.text(gx0, gy1 - 22, _tr(ctx, "hat boyunca basınç", "pressure along the line"), None, "l", 9)
    pts = [(gx0, gy1 + 6), (gx0 + 200, gy1 + 30), (gx0 + 220, gy1 + 46), (gx1, gy1 + 80)]
    ctx.poly(pts, "dp", "ink")
    ctx.line(gx1 - 30, gy1 + 6, gx1 + 4, gy1 + 6, None, "faint", DASH)
    ctx.dim(gx1 - 10, gy1 + 6, gx1 - 10, gy1 + 80, "", "dp")
    ctx.text(gx1 - 18, gy1 + 50, ctx.lab("dp"), "dp", "r", 9.5, "ink")
    ctx.text(gx0 + 206, gy1 + 60, _tr(ctx, "yerel kayıp", "fitting loss"), None, "l", 8.5)
    ctx.text(gx0 + 10, gy0 + 16, f"P_k = {ctx.val('Pl')} · Re = {ctx.val('Re')}", "Pl", "l", 9)

    # önerilen hız ölçeği
    sx0, sx1, sy = 480, 950, 520
    X = linmap(0, 7, sx0, sx1)
    ctx.text(sx0, sy - 34, _tr(ctx, "akış hızı, m/s", "flow velocity, m/s"), None, "l", 9)
    for i, (lo, hi) in FP.V_RANGE.items():
        y = sy - 14 + 12 * (i - 1)
        ctx.rect(X(lo), y, X(hi) - X(lo), 9, None, "faint", "bg2" if i != round(v["kind"]) else "faint")
        ctx.text(X(hi) + 6, y + 5, fmt(FP.LINE[i - 1][1], ctx.is_tr).split(" (")[0], None, "l", 8)
    ctx.line(sx0, sy + 26, sx1, sy + 26, None, "line")
    for k in range(8):
        ctx.line(X(k), sy + 26, X(k), sy + 31, None, "line")
        ctx.text(X(k), sy + 42, str(k), None, "c", 8.5)
    xv = X(min(r["v"], 7))
    ctx.line(xv, sy - 20, xv, sy + 30, "v", "ink", w=2)
    ctx.head(xv, sy - 30, xv, sy - 18, "v", "ink", 9)
    # izin verilen basınç
    ctx.text(cx, cy + Ro + 58, f"p_em = {ctx.val('pperm')} ≥ p = {_f(ctx, v['p'])} bar", "pperm", "c", 9.5)

    ctx.part("Q", 620, py - 16, 680, py - 60)
    ctx.part("p", px + 20, py + 14, px + 90, py + 70)
    ctx.part("L", 800, 260, 800, 300)
    ctx.part("di", cx - Ri * 0.5, cy, cx - Ri - 70, cy + 60)
    ctx.part("dreq", cx + rq * 0.7, cy + rq * 0.7, cx + Ro + 40, cy + Ro)
    ctx.part("v", xv, sy, xv + 30, sy + 60)
    ctx.part("dp", gx0 + 300, gy1 + 56, gx0 + 300, gy1 + 110)
    ctx.part("pperm", cx + Ro * 0.75, cy - Ro * 0.6 if not hose else cy - Ro * 0.9, cx + Ro + 40, cy - Ro - 20)
    ctx.part("Pl", gx0 + 4, gy0 + 16, gx0 - 50, gy0 + 40)


# ================================================================ akümülatör
def accum(ctx):
    v, r = ctx.v, ctx.r
    Vs = r["Vs"]
    states = (("p0", Vs, 1.0), ("p1", r["V1"], r["V1"] / Vs), ("p2", r["V2"], r["V2"] / Vs))
    w, top, bot = 92, 150, 450
    levels = {}
    for i, (key, V, f) in enumerate(states):
        cx = 110 + 140 * i
        shell = QPainterPath()
        shell.addRoundedRect(QRectF(cx - w / 2 - 7, top - 7, w + 14, bot - top + 14), 50, 50)
        inner = QPainterPath()
        inner.addRoundedRect(QRectF(cx - w / 2, top, w, bot - top), 44, 44)
        wall = QPainterPath(shell)
        wall.addPath(inner)
        wall.setFillRule(Qt.FillRule.OddEvenFill)
        ctx.path(inner, None, "bg2", "faint")
        ctx.path(wall, None, "fill", "line")
        ctx.hatch(wall, None, 7)
        yl = top + (bot - top) * f
        levels[key] = yl
        if f < 0.995:
            oil = QPainterPath()
            oil.addRect(QRectF(cx - w / 2, yl, w, bot - yl))
            clip = oil.intersected(inner)
            ctx.path(clip, None, "faint", "faint")
        # kese (gaz)
        bl = QPainterPath()
        bl.addRoundedRect(QRectF(cx - w / 2 + 6, top + 4, w - 12, max(yl - top - 8, 20)), 36, 36)
        ctx.path(bl, key, "fill", "ink", DASH)
        ctx.text(cx, top + (yl - top) / 2, _tr(ctx, "gaz", "gas"), key, "c", 9)
        if f < 0.9:
            ctx.text(cx, (yl + bot) / 2, _tr(ctx, "yağ", "oil"), None, "c", 9)
        ctx.rect(cx - 7, top - 26, 14, 20, None, "line", "fill")
        ctx.rect(cx - 12, bot + 6, 24, 22, None, "line", "fill")
        ctx.text(cx, bot + 46, ctx.lab(key), key, "c", 9.5, "ink")
        ctx.text(cx, top - 40, ("0", "1", "2")[i], None, "c", 10, "ink", True)
    ctx.ext(110 + 140 + w / 2 + 8, levels["p1"], 110 + 280 + w / 2 + 30, levels["p1"], "dVs")
    xdv = 110 + 280 + w / 2 + 24
    ctx.dim(xdv, levels["p1"], xdv, levels["p2"], "", "dVs")
    ctx.text(xdv + 6, levels["p2"] + 16, "ΔV", "dVs", "l", 9.5)

    # p–V grafiği (mutlak)
    n = r["nn"]
    p0, p1, p2 = v["p0"] + 1, v["p1"] + 1, v["p2"] + 1
    gx0, gy0, gx1, gy1 = 580, 520, 950, 130
    X, Y = linmap(0, Vs * 1.08, gx0, gx1), linmap(0, p2 * 1.12, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, Vs * 1.08, 5), nice(0, p2 * 1.12, 5),
          _tr(ctx, "gaz hacmi V, L", "gas volume V, L"), _tr(ctx, "p (mutlak), bar", "p (absolute), bar"), 3, 4)
    pv = lambda V: p0 * (Vs / V) ** n
    V2, V1 = r["V2"], r["V1"]
    area = QPainterPath(QPointF(X(V2), Y(0)))
    for k in range(41):
        V = V2 + (V1 - V2) * k / 40
        area.lineTo(X(V), Y(pv(V)))
    area.lineTo(X(V1), Y(0))
    area.closeSubpath()
    ctx.path(area, "W", "bg2", "faint")
    ctx.hatch(area, "W" if ctx.on("W") else None, 10)
    vmin = max(Vs * (p0 / (p2 * 1.1)) ** (1 / n), Vs * 0.1)
    ctx.poly([(X(vmin + (Vs - vmin) * k / 60), Y(pv(vmin + (Vs - vmin) * k / 60))) for k in range(61)], None, "ink")
    for (V, p, lab, key) in ((Vs, p0, "0", "Vs"), (V1, p1, "1", "V1"), (V2, p2, "2", "V2")):
        ctx.circle(X(V), Y(p), 5, key, "ink", "ink")
        ctx.text(X(V) + 8, Y(p) - 12, lab, key, "l", 10, "ink", True)
        ctx.line(X(V), Y(p), X(V), gy0, key, "faint", DOT)
    ctx.text((X(V1) + X(V2)) / 2, Y(0) - 22, "W", "W", "c", 11, "ink")
    ctx.dim(X(V2), gy0 + 46, X(V1), gy0 + 46, "", "dVs")
    ctx.text(gx1, gy1 - 14, f"p·V^n = sabit, n = {_f(ctx, n)}" if ctx.is_tr else f"p·V^n = const, n = {_f(ctx, n)}",
             None, "r", 9)

    ctx.part("p0", 110, top + 60, 60, top - 50)
    ctx.part("p1", 250, top + 40, 200, top - 50)
    ctx.part("p2", 390, top + 30, 340, top - 50)
    ctx.part("Vs", X(Vs), Y(p0), X(Vs) - 20, Y(p0) - 60)
    ctx.part("V1", X(V1), Y(p1), X(V1) - 50, Y(p1) - 80)
    ctx.part("V2", X(V2), Y(p2), X(V2) - 50, Y(p2) - 40)
    ctx.part("dVs", xdv, (levels["p1"] + levels["p2"]) / 2, xdv + 50, (levels["p1"] + levels["p2"]) / 2 + 60)
    ctx.part("W", (X(V1) + X(V2)) / 2, Y(0) - 50, (X(V1) + X(V2)) / 2 + 60, Y(0) - 110)


# hesap kimliği -> (çizim işlevi, [anahtar, ...]); anahtar sırası numara sırasıdır
PROD_DIAGRAMS = {
    "fillet_weld": (fillet, ["a", "ltot", "t1", "t2", "N", "V", "M", "sp", "tp", "tl", "seq", "util"]),
    "butt_weld": (butt, ["t", "a", "L", "F", "V", "M", "seq", "ds", "dsc", "N"]),
    "weld_group": (group, ["b", "h", "e", "P", "a", "xb", "Ip", "tv", "tt", "tr", "util"]),
    "hyd_cylinder": (hyd_cyl, ["D", "d", "s", "p", "Q", "Qret", "F1", "F2", "Lk", "Sk"]),
    "pneu_cylinder": (pneu_cyl, ["D", "d", "s", "p", "F1", "m", "v", "Lh", "Qv", "Q", "Vc"]),
    "hyd_line": (hyd_line, ["Q", "p", "L", "di", "dreq", "v", "dp", "pperm", "Pl"]),
    "accumulator": (accum, ["p0", "p1", "p2", "Vs", "V1", "V2", "dVs", "W"]),
}
