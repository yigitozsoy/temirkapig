"""Mukavemet ve akışkanlar (yeni hesaplar) 2B çizimleri: kiriş (yük şeması + V / M / sehim diyagramları, kesit),
burkulma (burkulma biçimi + σ_k–λ eğrisi), burulma (mil + kesitte kayma dağılımı), Mohr dairesi, basınçlı kap
(kesit + cidar boyunca Lamé gerilmeleri), boru hattı (şema + enerji çizgisi), debi ölçer (kesit + basınç profili).
Grafiklerde eksen bölmeleri sayılarla yazılır (diagrams_elem.chart)."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import strength as ST
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH = Qt.PenStyle.DashLine


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _ground(ctx, x, y, w=60):
    g = QPainterPath()
    g.addRect(QRectF(x - w / 2, y, w, 9))
    ctx.hatch(g, None, 7)
    ctx.line(x - w / 2, y, x + w / 2, y, kind="line")


def _pin(ctx, x, y, roller=False, key=None):
    """Mafsal (üçgen) ya da kayar mesnet (üçgen + makaralar); y kirişin alt yüzü."""
    ctx.poly([(x, y), (x - 18, y + 28), (x + 18, y + 28)], key, "line", closed=True, fill="fill")
    gy = y + 28
    if roller:
        for dx in (-9, 9):
            ctx.circle(x + dx, gy + 5, 5, key, "line", "fill")
        gy += 10
    _ground(ctx, x, gy)
    return gy


def _wall(ctx, x, y0, y1, side=-1, key=None):
    """Ankastre duvar: x'te dikey çizgi, side tarafında tarama."""
    w = QPainterPath()
    w.addRect(QRectF(x + (side * 16 if side < 0 else 0), y0, 16, y1 - y0))
    ctx.hatch(w, key, 8)
    ctx.line(x, y0, x, y1, key, "ink", w=1.8)


def _section(ctx, cx, cy, sec, shape, scale, key=None):
    """Kesit çizimi (ölçekli), merkez (cx, cy)."""
    H, B = sec["H"] * scale, sec["B"] * scale
    p = QPainterPath()
    if shape == 1:
        p.addRect(QRectF(cx - B / 2, cy - H / 2, B, H))
    elif shape in (2, 3):
        p.addEllipse(QPointF(cx, cy), H / 2, H / 2)
        if shape == 3:
            ri = sec["di"] * scale / 2
            p.addEllipse(QPointF(cx, cy), ri, ri)
    else:
        tw, tf = max(sec["tw"] * scale, 1.5), max(sec["tf"] * scale, 1.5)
        pts = [(-B / 2, -H / 2), (B / 2, -H / 2), (B / 2, -H / 2 + tf), (tw / 2, -H / 2 + tf), (tw / 2, H / 2 - tf),
               (B / 2, H / 2 - tf), (B / 2, H / 2), (-B / 2, H / 2), (-B / 2, H / 2 - tf), (-tw / 2, H / 2 - tf),
               (-tw / 2, -H / 2 + tf), (-B / 2, -H / 2 + tf)]
        p.moveTo(cx + pts[0][0], cy + pts[0][1])
        for x, y in pts[1:]:
            p.lineTo(cx + x, cy + y)
        p.closeSubpath()
    p.setFillRule(Qt.FillRule.OddEvenFill)
    ctx.path(p, key, "fill", "line")
    ctx.hatch(p, key if ctx.on(key) else None, 7)
    if ctx.axes:
        ctx.line(cx - B / 2 - 14, cy, cx + B / 2 + 14, cy, kind="center")
        ctx.line(cx, cy - H / 2 - 14, cx, cy + H / 2 + 14, kind="center")
    return H, B


# ================================================================ kiriş
def beam(ctx):
    v, r = ctx.v, ctx.r
    cv = r["curves"]
    sup = round(v["support"])
    L = v["L"]
    x0, x1, yb = 70, 690, 140
    X = linmap(0, L, x0, x1)
    th = 14
    ctx.rect(x0, yb - th, x1 - x0, th, "sec" if ctx.on("sec") else None, "line", "fill")
    if ctx.axes:
        ctx.line(x0 - 20, yb - th / 2, x1 + 20, yb - th / 2, kind="center")
    # mesnetler
    if sup == 1:
        _pin(ctx, x0, yb, False, "RA")
        _pin(ctx, x1, yb, True, "RB")
    elif sup == 2:
        _wall(ctx, x0, yb - 60, yb + 40, -1, "RA")
    else:
        _wall(ctx, x0, yb - 60, yb + 40, -1, "RA")
        _wall(ctx, x1, yb - 60, yb + 40, 1, "RB")
    # tepki okları
    ctx.arrow(x0, yb + 88, x0, yb + 50, "RA", "ink", 11, 1.8)
    ctx.text(x0 + 10, yb + 80, f"R_A = {_f(ctx, r['RA'])} kN" if ctx.dims else "R_A", "RA", "l", 9)
    if sup != 2:
        ctx.arrow(x1, yb + 88, x1, yb + 50, "RB", "ink", 11, 1.8)
        ctx.text(x1 - 10, yb + 80, f"R_B = {_f(ctx, r['RB'])} kN" if ctx.dims else "R_B", "RB", "r", 9)
    # yayılı yük
    q = v["q"]
    if q > 0:
        yq = yb - th - 34
        ctx.line(x0, yq, x1, yq, "q", "ink")
        for k in range(13):
            x = x0 + (x1 - x0) * k / 12
            ctx.arrow(x, yq, x, yb - th - 2, "q", "dim", 7)
        ctx.text(x0 + 10, yq - 12, f"q = {_f(ctx, q)} kN/m", "q", "l", 9.5)
    # tekil yük
    xa = X(v["a"])
    if v["F"] > 0:
        top = yb - th - (92 if q > 0 else 70)
        ctx.arrow(xa, top, xa, yb - th - 1, "F", "ink", 13, 2.2)
        ctx.text(xa + 10, top + 6, f"F = {_f(ctx, v['F'])} kN", "F", "l", 10, "ink")
        if ctx.dims and 0 < v["a"] < L:
            ctx.dim(x0, yb + 104, xa, yb + 104, f"a = {_f(ctx, v['a'])} m", None, -1, 10)
    ctx.dim(x0, yb + 124, x1, yb + 124, ctx.lab("L"), "L", 1, 11)

    # diyagramlar: V, M, y
    rows = [("V", cv["V"], 1e-3, "kN", "Vmax", 345), ("M", cv["M"], 1e-3, "kN·m", "Mmax", 450),
            ("y", cv["y"], 1e3, "mm", "delta", 548)]
    peak = {}
    for lab, arr, k, unit, key, yc in rows:
        vals = [a * k for a in arr]
        amax = max(abs(a) for a in vals) or 1.0
        h = 36
        Y = lambda a: yc + (a / amax) * h * (1 if lab == "y" else -1)
        path = QPainterPath(QPointF(x0, yc))
        for xx, a in zip(cv["x"], vals):
            path.lineTo(X(xx), Y(a))
        path.lineTo(x1, yc)
        path.closeSubpath()
        ctx.path(path, key, "bg2", "line")
        ctx.line(x0, yc, x1, yc, None, "line")
        ctx.text(x0 - 12, yc, lab, key, "r", 10.5, "ink", True)
        ctx.text(x0 - 12, yc + 14, unit, None, "r", 8)
        i = max(range(len(vals)), key=lambda j: abs(vals[j]))
        xi, yi = X(cv["x"][i]), Y(vals[i])
        ctx.circle(xi, yi, 3, key, "ink", "ink")
        peak[key] = (xi, yi, yi > yc)
        ctx.text(xi + 8, yi + (12 if (yi > yc) else -10), _f(ctx, vals[i]), key, "l", 9)
        if lab == "M":
            for j in (0, len(vals) - 1):
                xx, a = cv["x"][j], vals[j]
                if abs(a) > 1e-6 * amax and j != i:
                    ctx.text(X(xx) + (8 if xx == 0 else -8), Y(a) - 10, _f(ctx, a), None, "l" if xx == 0 else "r", 8.5)
    # kesit
    sec = cv["sec"]
    scale = min(150 / sec["H"], 150 / sec["B"])
    cx, cy = 830, 190
    H, B = _section(ctx, cx, cy, sec, round(v["shape"]), scale, "sec")
    ctx.text(cx, cy + H / 2 + 28, r["sec"], "sec", "c", 10, "ink", True)
    if ctx.dims:
        ctx.text(cx, cy + H / 2 + 46, f"I = {_f(ctx, r['I'])} cm⁴", "sec", "c", 9)
        ctx.text(cx, cy + H / 2 + 62, f"W = {_f(ctx, r['W'])} cm³", "sec", "c", 9)
    # gerilme dağılımı (kesit yanında, en büyük moment kesitinde)
    sx, sw = cx + B / 2 + 50, 30
    top, bot = cy - H / 2, cy + H / 2
    ctx.line(sx, top - 6, sx, bot + 6, None, "faint")
    ctx.poly([(sx, top), (sx - sw, top), (sx, cy)], "sigma", "ink", closed=True, fill="bg2")
    ctx.poly([(sx, cy), (sx + sw, bot), (sx, bot)], "sigma", "ink", closed=True, fill="bg2")
    ctx.text(sx - sw - 4, top, "−", "sigma", "r", 10)
    ctx.text(sx + sw + 4, bot, "+", "sigma", "l", 10)
    ctx.text(sx + 6, top - 12, f"σ = {_f(ctx, r['sigma'])} MPa", "sigma", "c", 9)
    ctx.text(x0, 606, _tr(ctx, "sehim ölçeği abartılı", "deflection exaggerated"), None, "l", 8.5, "faint")

    ctx.part("F", xa, yb - th - 40, xa - 50, 40)
    ctx.part("q", x0 + (x1 - x0) * 0.8, yb - th - 34, x0 + (x1 - x0) * 0.86, 40)
    ctx.part("RA", x0, yb + 70, x0 - 40, yb + 96)
    ctx.part("RB", x1, yb + 70 if sup != 2 else yb - th / 2, x1 + 40, yb + 115)          # konsolda serbest uç: R_B = 0
    for key in ("Vmax", "Mmax", "delta"):
        xi, yi, down = peak[key]
        ctx.part(key, xi, yi, xi - 46 if xi > x0 + 60 else xi + 46, yi + (30 if down else -30))
    ctx.part("sec", cx - B / 2, cy + H / 2 - 8, cx - B / 2 - 40, cy + H / 2 + 20)
    ctx.part("sigma", sx + sw * 0.6, bot - H * 0.15, sx + 20, bot + 40)


# ================================================================ burkulma
def column(ctx):
    v, r = ctx.v, ctx.r
    ends = round(v["ends"])
    xb, y0, y1 = 190, 540, 120                  # alt, üst
    H = y0 - y1
    amp = 34
    # burkulma biçimi
    pts = []
    for k in range(61):
        s = k / 60
        if ends == 1:
            w = math.sin(math.pi * s)
        elif ends == 2:
            w = 1 - math.cos(math.pi * s / 2)
        elif ends == 3:                         # alt ankastre, üst mafsal: ilk mod (βL = 4,4934)
            b = 4.4934
            w = math.sin(b * s) + b * (1 - math.cos(b * s)) - b * s          # tan β = β
        else:
            w = 1 - math.cos(2 * math.pi * s)
        pts.append((s, w))
    wmax = max(abs(w) for _, w in pts) or 1
    curve = [(xb + amp * w / wmax, y0 - H * s) for s, w in pts]
    ctx.line(xb, y0, xb, y1, None, "faint", style=DASH)
    ctx.poly(curve, "Le", "ink")
    # uç bağlantıları
    if ends in (2, 3, 4):
        ctx.rect(xb - 60, y0, 120, 12, None, "line", "fill")
        g = QPainterPath()
        g.addRect(QRectF(xb - 60, y0, 120, 12))
        ctx.hatch(g, None, 7)
    else:
        _pin(ctx, xb, y0, False)
    if ends in (1, 3):
        ctx.poly([(xb, y1), (xb - 16, y1 - 26), (xb + 16, y1 - 26)], None, "line", closed=True, fill="fill")
        ctx.line(xb - 40, y1 - 26, xb + 40, y1 - 26, None, "line")
    elif ends == 4:
        g = QPainterPath()
        g.addRect(QRectF(xb - 60, y1 - 12, 120, 12))
        ctx.hatch(g, None, 7)
        ctx.line(xb - 60, y1, xb + 60, y1, None, "ink")
    # yük
    ctx.arrow(xb + (amp if ends == 2 else 0), y1 - 100, xb + (amp if ends == 2 else 0), y1 - 4, "F", "ink", 13, 2.2)
    ctx.text(xb + 14, y1 - 88, f"F = {_f(ctx, v['F'])} kN", "F", "l", 10, "ink")
    ctx.dim(xb - 80, y0, xb - 80, y1, "", "L")
    ctx.text(xb - 92, (y0 + y1) / 2, ctx.lab("L"), "L", "r", 9.5)
    ctx.text(xb + 70, (y0 + y1) / 2, ctx.lab("Le"), "Le", "l", 9.5)
    # kesit
    sec = ST.section(v)
    scale = min(90 / sec["H"], 90 / sec["B"])
    cx, cy = 360, 200
    Hh, Bb = _section(ctx, cx, cy, sec, round(v["shape"]), scale, "sec")
    ctx.text(cx, cy + Hh / 2 + 24, r["sec"], "sec", "c", 9.5, "ink", True)
    ctx.text(cx, cy + Hh / 2 + 40, f"i = {_f(ctx, r['i'])} mm", "sec", "c", 9)

    # σ_k – λ eğrisi
    gx0, gy0, gx1, gy1 = 520, 520, 950, 120
    E, Re = v["E"] * 1000, v["Re"]
    lam1 = r["lam1"]
    lmax = max(250.0, r["lam"] * 1.25)
    Xl = linmap(0, lmax, gx0, gx1)
    Ys = linmap(0, Re * 1.1, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, Xl, Ys, nice(0, lmax, 5), nice(0, Re * 1.1, 4),
          _tr(ctx, "narinlik λ", "slenderness λ"), "σ_k, MPa", 4, 4)
    eu = [(Xl(l), Ys(math.pi ** 2 * E / l ** 2)) for l in [lam1 * 0.55 + k * (lmax - lam1 * 0.55) / 80 for k in range(81)]]
    eu = [(x, max(y, gy1)) for x, y in eu]
    ctx.poly(eu, None, "faint", style=DASH)
    jo = [(Xl(l), Ys(Re - (Re * l / (2 * math.pi)) ** 2 / E)) for l in [lam1 * k / 60 for k in range(61)]]
    ctx.poly(jo, "sk", "ink")
    ctx.poly([(Xl(l), Ys(math.pi ** 2 * E / l ** 2)) for l in [lam1 + k * (lmax - lam1) / 60 for k in range(61)]], "sk", "ink")
    ctx.line(Xl(lam1), gy0, Xl(lam1), Ys(Re / 2), None, "faint", style=DASH)
    ctx.text(Xl(lam1), Ys(Re / 2) - 12, "λ₁", None, "c", 9)
    ctx.text(Xl(lam1 * 0.45), Ys(Re) - 14, "Johnson", None, "c", 8.5, "faint")
    ctx.text(Xl(min(lmax * 0.85, lam1 * 1.5)), Ys(math.pi ** 2 * E / (lam1 * 1.5) ** 2) - 16, "Euler", None, "c", 8.5, "faint")
    px, py = Xl(r["lam"]), Ys(r["sk"])
    ctx.line(px, gy0, px, py, "lam", "dim", style=DASH)
    ctx.circle(px, py, 5, "sk", "ink", "ink")
    sy = Ys(r["sigma"])
    if gy1 <= sy <= gy0:
        ctx.line(gx0, sy, gx1, sy, "sigma", "dim", style=DASH)
        ctx.text(gx1 - 4, sy - 10, "σ = F/A", "sigma", "r", 8.5)

    ctx.part("F", xb, y1 - 60, xb - 60, y1 - 90)
    ctx.part("L", xb - 80, y0 - H * 0.3, xb - 140, y0 - H * 0.3 + 40)
    ctx.part("Le", curve[30][0], curve[30][1], curve[30][0] + 90, curve[30][1] + 60)
    ctx.part("sec", cx + Bb / 2, cy - Hh / 2 + 6, cx + Bb / 2 + 40, cy - Hh / 2 - 30)
    ctx.part("lam", px, gy0 - 20, px + 30, gy0 - 60)
    ctx.part("sk", px, py, px + 40, py - 40)
    if gy1 <= sy <= gy0:
        ctx.part("sigma", gx0 + 60, sy, gx0 + 90, sy + 34)
    else:
        ctx.part("sigma", gx0 + 60, gy0, gx0 + 90, gy0 - 34)


# ================================================================ burulma
def torsion(ctx):
    v, r = ctx.v, ctx.r
    D, d = v["D"], v["d"]
    x0, x1, yc = 100, 600, 260
    R = 70
    ri = R * d / D
    body = QPainterPath()
    body.addRect(QRectF(x0, yc - R, x1 - x0, 2 * R))
    ctx.path(body, "D", "fill", "line")
    if d > 0:
        ctx.line(x0, yc - ri, x1, yc - ri, "d", "faint", style=DASH)
        ctx.line(x0, yc + ri, x1, yc + ri, "d", "faint", style=DASH)
    if ctx.axes:
        ctx.line(x0 - 30, yc, x1 + 30, yc, kind="center")
    # sabit uç
    _wall(ctx, x0, yc - R - 40, yc + R + 40, -1)
    # burulma çizgisi: üst ana çizgi uçta φ kadar döner (görsel: eğik çizgi)
    phi = min(abs(r["phi"]), 40)
    shift = R * math.tan(math.radians(phi)) * 1.6
    ctx.line(x0, yc - R * 0.5, x1, yc - R * 0.5 + min(shift, R * 0.9), "phi", "ink")
    ctx.line(x0, yc - R * 0.5, x1, yc - R * 0.5, None, "faint", style=DASH)
    # moment oku (uçta)
    arc = QPainterPath()
    ex = x1 + 22
    arc.arcMoveTo(QRectF(ex - 24, yc - R - 20, 48, 2 * R + 40), 70)
    arc.arcTo(QRectF(ex - 24, yc - R - 20, 48, 2 * R + 40), 70, -140)
    ctx.path(arc, "T", None, "ink")
    end = arc.currentPosition()
    ctx.head(end.x() - 8, end.y() - 6, end.x(), end.y(), "T", "ink", 11)
    ctx.text(ex + 32, yc - R - 10, f"M_b = {_f(ctx, v['T'])} N·m", "T", "l", 10, "ink")
    ctx.dim(x0, yc + R + 60, x1, yc + R + 60, ctx.lab("L"), "L", 1, 12)
    ctx.dim(x0 + 40, yc - R, x0 + 40, yc + R, "", "D")
    ctx.text(x0 + 52, yc + R - 16, ctx.lab("D"), "D", "l", 9.5)
    ctx.text((x0 + x1) / 2 + 60, yc - R * 0.5 + shift / 2 - 14, f"φ = {_f(ctx, r['phi'])}°", "phi", "l", 9.5)
    # kesit + kayma dağılımı
    cx, cy, Rs = 800, 260, 95
    sec = QPainterPath()
    sec.addEllipse(QPointF(cx, cy), Rs, Rs)
    if d > 0:
        sec.addEllipse(QPointF(cx, cy), Rs * d / D, Rs * d / D)
    sec.setFillRule(Qt.FillRule.OddEvenFill)
    ctx.path(sec, "D", "fill", "line")
    ctx.hatch(sec, None, 8)
    if ctx.axes:
        ctx.line(cx - Rs - 14, cy, cx + Rs + 14, cy, kind="center")
        ctx.line(cx, cy - Rs - 14, cx, cy + Rs + 14, kind="center")
    # τ doğrusal: merkezde 0, dış yüzeyde τ_max (dikey çap boyunca, sağa)
    tl = 70
    ri_s = Rs * d / D
    tri = [(cx, cy - Rs), (cx + tl, cy - Rs), (cx + tl * ri_s / Rs, cy - ri_s), (cx, cy - ri_s)]
    tri2 = [(cx, cy + ri_s), (cx - tl * ri_s / Rs, cy + ri_s), (cx - tl, cy + Rs), (cx, cy + Rs)]
    ctx.poly(tri, "tau", "ink", closed=True, fill="bg2")
    ctx.poly(tri2, "tau", "ink", closed=True, fill="bg2")
    ctx.text(cx + tl + 8, cy - Rs, f"τ_max = {_f(ctx, r['tau'])} MPa", "tau", "l", 9.5)
    if d > 0:
        ctx.text(cx, cy + Rs + 22, f"d = {_f(ctx, d)} mm", "d", "c", 9)

    ctx.part("T", ex + 20, yc - R + 6, ex + 70, yc - R - 50)
    ctx.part("D", x0 + 40, yc + R * 0.6, x0 + 10, yc + R + 30)
    ctx.part("d", cx + ri_s * 0.7 if d > 0 else cx, cy + ri_s * 0.7 if d > 0 else cy, cx - Rs - 40, cy + Rs + 20)
    ctx.part("L", (x0 + x1) / 2 + 80, yc + R + 60, (x0 + x1) / 2 + 120, yc + R + 96)
    ctx.part("phi", x1 - 40, yc - R * 0.5 + min(shift, R * 0.9) * 0.92, x1 - 80, yc - R - 40)
    ctx.part("tau", cx + tl * 0.7, cy - Rs + 3, cx + tl + 40, cy - Rs - 40)


# ================================================================ Mohr dairesi
def mohr(ctx):
    v, r = ctx.v, ctx.r
    sx, sy, txy = v["sx"], v["sy"], v["txy"]
    # gerilme elemanı
    ex, ey, a = 190, 300, 100
    ctx.rect(ex - a / 2, ey - a / 2, a, a, None, "line", "fill")
    L = 46
    for sgn in (-1, 1):
        if abs(sx) > 1e-9:
            out = sx > 0
            xa, xb = (ex + sgn * a / 2, ex + sgn * (a / 2 + L)) if out else (ex + sgn * (a / 2 + L), ex + sgn * a / 2)
            ctx.arrow(xa, ey, xb, ey, "sx", "ink", 11, 2.0)
        if abs(sy) > 1e-9:
            out = sy > 0
            ya, yb_ = (ey - sgn * a / 2, ey - sgn * (a / 2 + L)) if out else (ey - sgn * (a / 2 + L), ey - sgn * a / 2)
            ctx.arrow(ex, ya, ex, yb_, "sy", "ink", 11, 2.0)
    if abs(txy) > 1e-9:
        s = 1 if txy > 0 else -1
        o = a / 2 + 10
        ctx.arrow(ex + o, ey + s * 30, ex + o, ey - s * 30, "txy", "dim", 9)
        ctx.arrow(ex - o, ey - s * 30, ex - o, ey + s * 30, "txy", "dim", 9)
        ctx.arrow(ex - s * 30, ey - o, ex + s * 30, ey - o, "txy", "dim", 9)
        ctx.arrow(ex + s * 30, ey + o, ex - s * 30, ey + o, "txy", "dim", 9)
    ctx.text(ex + a / 2 + L + 8, ey, "σ_x", "sx", "l", 10)
    ctx.text(ex, ey - a / 2 - L - 12, "σ_y", "sy", "c", 10)
    ctx.text(ex + a / 2 + 16, ey - a / 2 - 14, "τ_xy", "txy", "l", 9.5)
    # asal eleman (döndürülmüş)
    px, py, pa = 190, 520, 62
    th = math.radians(r["tp"])
    corners = []
    for cxs, cys in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = cxs * pa / 2, cys * pa / 2
        corners.append((px + x * math.cos(th) + y * math.sin(th), py - x * math.sin(th) + y * math.cos(th)))
    ctx.poly(corners, "tp", "line", closed=True, fill="fill")
    for sgn in (-1, 1):
        dx, dy = math.cos(th) * sgn, -math.sin(th) * sgn
        q0, q1 = (px + dx * pa / 2, py + dy * pa / 2), (px + dx * (pa / 2 + 34), py + dy * (pa / 2 + 34))
        ctx.arrow(*(q0 + q1 if r["s1"] > 0 else q1 + q0), "s1", "ink", 9)
    ctx.text(px + 70, py + 44, f"θ_p = {_f(ctx, r['tp'])}°", "tp", "l", 9.5)
    # Mohr dairesi
    c, R = r["c"], r["R"]
    span = max(abs(c) + R, 1e-6) * 1.15
    gx0, gy0, gx1, gy1 = 420, 560, 960, 60
    cxp = (gx0 + gx1) / 2
    lo, hi = min(0.0, c - R) - 0.1 * R - 1e-6, max(0.0, c + R) + 0.1 * R + 1e-6
    half = max(hi - lo, 2 * R * 1.25) / 2
    mid = (lo + hi) / 2
    sc = min((gx1 - gx0) / (2 * half), (gy0 - gy1) / (2 * max(R * 1.25, 1e-6)))
    X = lambda s: cxp + (s - mid) * sc
    ymid = (gy0 + gy1) / 2
    Y = lambda t: ymid + t * sc                                 # τ aşağı pozitif (mühendislik kuralı)
    xt = nice(mid - half, mid + half, 6)
    for tk in xt:
        x = X(tk)
        if gx0 <= x <= gx1:
            ctx.line(x, ymid - 4, x, ymid + 4, None, "faint")
            ctx.text(x, ymid + 16, _f(ctx, tk, 3), None, "c", 8)
    ctx.line(gx0, ymid, gx1, ymid, None, "line")
    if gx0 <= X(0) <= gx1:
        ctx.line(X(0), gy1, X(0), gy0, None, "line")
    ctx.text(gx1, ymid - 12, "σ, MPa", None, "r", 9)
    ctx.text(X(0) + 6 if gx0 <= X(0) <= gx1 else gx0, gy1 + 6, "τ", None, "l", 10)
    circ = QPainterPath()
    circ.addEllipse(QPointF(X(c), ymid), R * sc, R * sc)
    ctx.path(circ, "R", None, "ink")
    A, B = (X(sx), Y(txy)), (X(sy), Y(-txy))
    ctx.line(*A, *B, "txy", "dim")
    ctx.circle(*A, 4, "sx", "ink", "ink")
    ctx.circle(*B, 4, "sy", "ink", "ink")
    ctx.text(A[0] + 8, A[1] + 12, "X", "sx", "l", 9.5)
    ctx.text(B[0] - 8, B[1] - 10, "Y", "sy", "r", 9.5)
    for key, s in (("s1", r["s1"]), ("s2", r["s2"])):
        ctx.circle(X(s), ymid, 4.5, key, "ink", "bg")
        ctx.text(X(s), ymid - 14, f"{'σ₁' if key == 's1' else 'σ₂'} = {_f(ctx, s)}", key, "c", 9)
    ctx.line(X(c), ymid, X(c), ymid - R * sc, "tmax", "dim", style=DASH)
    ctx.text(X(c) + 6, ymid - R * sc - 10, f"τ_max = {_f(ctx, R)}", "tmax", "l", 9)
    ctx.circle(X(c), ymid, 3, None, "ink", "ink")

    ctx.part("sx", ex + a / 2 + 30, ey, ex + a / 2 + 70, ey + 40)
    ctx.part("sy", ex, ey - a / 2 - 30, ex - 50, ey - a / 2 - 60)
    ctx.part("txy", ex + a / 2 + 10, ey - 10, ex + a / 2 + 60, ey - 60)
    ctx.part("tp", px + pa / 2 - 6, py, px + 90, py - 40)
    ctx.part("s1", X(r["s1"]), ymid, X(r["s1"]) + 30, ymid + 50)
    ctx.part("s2", X(r["s2"]), ymid, X(r["s2"]) - 30, ymid + 50)
    ctx.part("R", X(c) + R * sc * 0.707, ymid + R * sc * 0.707, X(c) + R * sc * 0.707 + 40, ymid + R * sc * 0.707 + 30)
    ctx.part("tmax", X(c), ymid - R * sc * 0.6, X(c) - 40, ymid - R * sc * 0.6 - 30)


# ================================================================ basınçlı kap
def vessel(ctx):
    v, r = ctx.v, ctx.r
    Di, t = v["Di"], v["t"]
    # boyuna kesit (gövde + bombeli başlıklar), sol
    x0, x1, yc = 70, 470, 300
    Rv = 120
    tv = max(4.0, min(30.0, Rv * t / (Di / 2)))
    outer, inner = QPainterPath(), QPainterPath()
    for path, Rr in ((outer, Rv + tv), (inner, Rv)):
        path.moveTo(x0 + Rr * 0.5, yc - Rr)
        path.lineTo(x1 - Rr * 0.5, yc - Rr)
        path.cubicTo(x1 + Rr * 0.2, yc - Rr, x1 + Rr * 0.2, yc + Rr, x1 - Rr * 0.5, yc + Rr)
        path.lineTo(x0 + Rr * 0.5, yc + Rr)
        path.cubicTo(x0 - Rr * 0.2, yc + Rr, x0 - Rr * 0.2, yc - Rr, x0 + Rr * 0.5, yc - Rr)
        path.closeSubpath()
    shell = QPainterPath(outer)
    shell.addPath(inner)
    shell.setFillRule(Qt.FillRule.OddEvenFill)
    ctx.path(inner, "p", "bg2", "faint")
    ctx.path(shell, "t", "fill", "line")
    ctx.hatch(shell, "t" if ctx.on("t") else None, 7)
    if ctx.axes:
        ctx.line(x0 - 50, yc, x1 + 50, yc, kind="center")
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cx, cy = (x0 + x1) / 2, yc
        ctx.arrow(cx + 38 * math.cos(a), cy + 38 * math.sin(a), cx + 92 * math.cos(a), cy + 92 * math.sin(a), "p", "dim", 7)
    ctx.text((x0 + x1) / 2, yc + 6, f"p = {_f(ctx, v['p'])} bar", "p", "c", 10, "ink", True)
    ctx.dim(x1 - 80, yc - Rv, x1 - 80, yc + Rv, "", "Di")
    ctx.text(x1 - 92, yc + Rv - 26, ctx.lab("Di"), "Di", "r", 9.5)
    ctx.text(x0 + 235, yc + Rv + tv + 16, ctx.lab("t"), "t", "c", 9.5)
    # çevresel / eksenel gerilme okları (gövde üstünde küçük eleman)
    ex, ey = 230, yc - Rv - tv / 2
    ctx.arrow(ex - 30, ey, ex - 62, ey, "sa", "ink", 9)
    ctx.arrow(ex + 30, ey, ex + 62, ey, "sa", "ink", 9)
    ctx.text(ex + 66, ey - 12, "σ_a", "sa", "l", 9.5)
    ctx.circle(ex, ey, 4, "st", "ink", "ink")
    ctx.text(ex - 6, ey - 26, "σ_t (⊙)", "st", "c", 9)

    # cidar boyunca Lamé gerilmeleri (grafik), sağ
    ri, ro = Di / 2, Di / 2 + t
    p = v["p"] / 10
    gx0, gy0, gx1, gy1 = 600, 520, 950, 110
    st_o = p * 2 * ri ** 2 / (ro ** 2 - ri ** 2)
    hi = max(r["stl"], r["st"]) * 1.15
    lo = -p * 1.4
    X = linmap(ri, ro, gx0, gx1)
    Y = linmap(lo, hi, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(ri, ro, 4), nice(lo, hi, 5), _tr(ctx, "yarıçap r, mm", "radius r, mm"),
          "σ, MPa", 4, 3)
    rr = [ri + (ro - ri) * k / 40 for k in range(41)]
    A_ = p * ri ** 2 / (ro ** 2 - ri ** 2)
    ctx.poly([(X(x), Y(A_ * (1 + ro ** 2 / x ** 2))) for x in rr], "stl", "ink")
    ctx.poly([(X(x), Y(A_ * (1 - ro ** 2 / x ** 2))) for x in rr], "sr", "ink", style=DASH)
    ctx.line(gx0, Y(r["st"]), gx1, Y(r["st"]), "st", "dim", style=Qt.PenStyle.DotLine)
    ctx.line(gx0, Y(0), gx1, Y(0), None, "line")
    ctx.text(gx1 - 6, Y(st_o) - 12, "σ_t (Lamé)", "stl", "r", 9)
    ctx.text(gx1 - 6, Y(-p * 0.1) + 14, "σ_r", "sr", "r", 9)
    ctx.text(gx0 + 8, Y(r["st"]) - 10, _tr(ctx, "σ_t ince cidar", "σ_t thin wall"), "st", "l", 8.5)

    ctx.part("p", (x0 + x1) / 2 + 60, yc + 60, (x0 + x1) / 2 + 110, yc + Rv + 60)
    ctx.part("Di", x1 - 80, yc + Rv * 0.6, x1 + 30, yc + Rv + 60)
    ctx.part("t", x0 + 160, yc + Rv + tv / 2, x0 + 130, yc + Rv + 60)
    ctx.part("st", ex, ey, ex - 60, ey - 60)
    ctx.part("sa", ex + 50, ey, ex + 90, ey - 46)
    ctx.part("stl", X(ri), Y(r["stl"]), X(ri) + 40, Y(r["stl"]) - 40)
    ctx.part("sr", X(ri), Y(-p), X(ri) + 40, Y(-p) + 40)


# ================================================================ boru hattı
def pipe_system(ctx):
    v, r = ctx.v, ctx.r
    dz = v["dz"]
    # şema: alt depo → pompa → yatay → dik yükselme (dirsekler) → üst depo
    lowy, topy = 470, 470 - max(-120, min(260, dz * 12))
    tx0, tx1 = 60, 190
    ctx.rect(tx0, lowy - 70, tx1 - tx0, 90, None, "line", "fill")
    ctx.rect(tx0 + 4, lowy - 46, tx1 - tx0 - 8, 62, "Q", "faint", "bg2")
    ctx.line(tx0 + 4, lowy - 46, tx1 - 4, lowy - 46, None, "ink")
    py = lowy + 6
    ctx.line(tx1, py, 260, py, "d", "ink", w=3)
    pc = (290, py)
    ctx.circle(*pc, 26, "H", "line", "fill")
    ctx.arrow(pc[0] - 12, py + 8, pc[0] + 14, py - 12, "H", "ink", 8)
    ctx.text(pc[0], py + 44, _tr(ctx, "pompa", "pump"), "H", "c", 9)
    route = [(316, py), (520, py), (520, topy + 20), (800, topy + 20)]
    ctx.poly(route, "L", "ink")
    ctx.line(*route[0], *route[1], "d", "ink", w=3)
    for (x, y) in route[1:-1]:
        ctx.circle(x, y, 6, "n_elb", "ink", "bg")
    for x, y in ((420, py), (610, topy + 20)):
        ctx.poly([(x - 10, y - 9), (x + 10, y + 9), (x + 10, y - 9), (x - 10, y + 9)], "n_valve", "ink", closed=True, fill="bg")
    ctx.poly([(470, py - 9), (470, py + 9), (488, py)], "n_valve", "ink", closed=True, fill="bg")
    ux0, ux1 = 800, 950
    ctx.rect(ux0, topy - 60, ux1 - ux0, 100, None, "line", "fill")
    ctx.rect(ux0 + 4, topy - 30, ux1 - ux0 - 8, 66, None, "faint", "bg2")
    ctx.line(ux0 + 4, topy - 30, ux1 - 4, topy - 30, None, "ink")
    # Δz ölçüsü
    if abs(dz) > 1e-6:
        ctx.ext(tx1 + 4, lowy - 46, 975, lowy - 46, "dz")
        ctx.dim(970, lowy - 46, 970, topy - 30, "", "dz")
        ctx.text(962, (lowy - 46 + topy - 30) / 2, ctx.lab("dz"), "dz", "r", 9.5)
    ctx.text(420, py + 26, f"D = {_f(ctx, v['d'])} mm · L = {_f(ctx, v['L'])} m", "L", "c", 9)
    ctx.arrow(350, py - 18, 400, py - 18, "Q", "ink", 9)
    ctx.text(375, py - 32, ctx.lab("Q"), "Q", "c", 9)
    # yük dağılımı çubuğu (H = Δz + Δp/ρg + h_f + h_m)
    bx, by, bw = 90, 120, 600
    parts = [(_tr(ctx, "Δz", "Δz"), max(0.0, dz), "dz"), ("Δp/ρg", max(0.0, v["dp2"] * 1e5 / (v["rho"] * 9.80665)), None),
             ("h_f", r["hf"], "hf"), ("h_m", r["hm"], "hm")]
    tot = sum(p[1] for p in parts) or 1
    x = bx
    for lab, val, key in parts:
        w = bw * val / tot
        if w < 0.5:
            continue
        ctx.rect(x, by, w, 26, key, "line", "bg2" if key != "hf" else "fill")
        if w > 38:
            ctx.text(x + w / 2, by + 13, lab, key, "c", 9)
        x += w
    ctx.text(bx, by - 16, f"H = {_f(ctx, r['H'])} m", "H", "l", 10, "ink", True)
    ctx.text(bx + bw, by - 16, f"P = {_f(ctx, r['Pm'])} kW", "H", "r", 9.5)

    ctx.part("Q", tx0 + 60, lowy - 20, tx0 + 30, lowy + 60)
    ctx.part("d", 240, py, 220, py + 50)
    ctx.part("L", 700, topy + 20, 730, topy + 64)
    ctx.part("dz", 970, topy + 40, 990, topy + 90)
    ctx.part("n_elb", 520, py, 545, py + 45)
    ctx.part("n_valve", 420, py - 9, 400, py - 50)
    ctx.part("H", pc[0] + 18, py - 18, pc[0] + 40, py - 70)
    ctx.part("hf", bx + bw * 0.6, by + 26, bx + bw * 0.6, by + 60)


# ================================================================ debi ölçer
def orifice(ctx):
    v, r = ctx.v, ctx.r
    kind = round(v["kind"])
    x0, x1, yc, R = 60, 940, 200, 80
    rd = R * r["beta"]
    xm = 420
    top, bot = QPainterPath(), QPainterPath()
    if kind == 3:                                              # venturi: 21° yakınsak, 7° ıraksak
        conv = (R - rd) / math.tan(math.radians(10.5))
        div = (R - rd) / math.tan(math.radians(3.5))
        prof = [(x0, R), (xm - conv - 40, R), (xm - 40, rd), (xm + 40, rd), (xm + 40 + min(div, x1 - xm - 80), R), (x1, R)]
    elif kind == 2:
        prof = [(x0, R), (xm - 30, R)] + [(xm - 30 + 50 * k / 12, R - (R - rd) * math.sin(math.pi / 2 * k / 12)) for k in range(13)] \
               + [(xm + 40, rd), (xm + 40, R), (x1, R)]
    else:
        prof = [(x0, R), (xm - 4, R), (xm - 4, rd), (xm + 4, rd + 4), (xm + 4, R), (x1, R)]
    for path, sg in ((top, -1), (bot, 1)):
        path.moveTo(x0, yc + sg * (R + 16))
        for x, y in prof:
            path.lineTo(x, yc + sg * y)
        path.lineTo(x1, yc + sg * (R + 16))
        path.closeSubpath()
        ctx.path(path, "dd", "fill", "line")
        ctx.hatch(path, "dd" if ctx.on("dd") else None, 8)
    if ctx.axes:
        ctx.line(x0 - 20, yc, x1 + 20, yc, kind="center")
    # akış çizgileri
    for f in (-0.6, -0.3, 0.3, 0.6):
        pts = []
        for k in range(81):
            x = x0 + (x1 - x0) * k / 80
            rr = R
            for (xa, ya), (xb, yb) in zip(prof, prof[1:]):
                if xa <= x <= xb and xb > xa:
                    rr = ya + (yb - ya) * (x - xa) / (xb - xa)
            if kind == 1 and xm < x < xm + 160:                # vena contracta
                rr = min(R, rd * 0.8 + (R - rd * 0.8) * (x - xm - 60) / 100) if x > xm + 60 else rd * (1 - 0.2 * (x - xm) / 60)
            pts.append((x, yc + f * rr))
        ctx.poly(pts, "Q", "faint")
    ctx.arrow(x0 + 20, yc, x0 + 110, yc, "Q", "ink", 12, 2.0)
    ctx.text(x0 + 65, yc - 16, "Q", "Q", "c", 11, "ink")
    # basınç alma ve manometre
    pa, pb = xm - (40 if kind == 3 else 60), xm + (0 if kind == 3 else 40)
    for x in (pa, pb):
        ctx.line(x, yc - R - 16, x, yc - R - 60, "dp", "ink")
    ctx.line(pa, yc - R - 60, pb, yc - R - 60, "dp", "faint", style=DASH)
    ctx.text((pa + pb) / 2, yc - R - 74, ctx.lab("dp"), "dp", "c", 9.5)
    ctx.dim(xm + 120, yc - R, xm + 120, yc + R, "", "D")
    ctx.text(xm + 132, yc + R - 14, ctx.lab("D"), "D", "l", 9.5)
    ctx.text(xm, yc + R + 34, f"d = {_f(ctx, v['dd'])} mm · β = {_f(ctx, r['beta'], 3)}", "dd", "c", 9.5)

    # boru boyunca basınç profili
    gx0, gy0, gx1, gy1 = x0 + 40, 580, x1 - 20, 360
    dp = v["dp"]
    Y = linmap(-dp * 1.08, dp * 0.08, gy0, gy1)
    X = linmap(x0, x1, gx0, gx1)
    chart(ctx, gx0, gy0, gx1, gy1, lambda u: u, Y, [], nice(-dp, 0, 4), _tr(ctx, "boru boyunca", "along the pipe"),
          "p − p₁, kPa", 3, 3)
    loss = r["loss"]
    prof_p = []
    for k in range(121):
        x = x0 + (x1 - x0) * k / 120
        if x < xm - 60:
            pr = 0.0
        elif x < xm + 30:
            pr = -dp * ((x - (xm - 60)) / 90) ** 1.6
        else:
            rec = min(1.0, (x - xm - 30) / (260 if kind == 3 else 200))
            pr = -dp + (dp - loss) * (1 - (1 - rec) ** 2)
        prof_p.append((X(x), Y(pr)))
    ctx.poly(prof_p, "dp", "ink")
    ctx.line(X(xm + 300), Y(-loss), gx1, Y(-loss), "loss", "dim", style=DASH)
    ctx.dim(gx1 - 30, Y(0), gx1 - 30, Y(-loss), "", "loss")
    ctx.text(gx1 - 40, (Y(0) + Y(-loss)) / 2, f"Δϖ = {_f(ctx, loss)} kPa", "loss", "r", 9)

    ctx.part("D", xm + 120, yc + R * 0.5, xm + 170, yc + R + 30)
    ctx.part("dd", xm, yc - rd - 6, xm - 60, yc - R - 110)
    ctx.part("dp", pb, yc - R - 40, pb + 50, yc - R - 90)
    ctx.part("Q", x0 + 90, yc, x0 + 70, yc + R + 50)
    ctx.part("loss", gx1 - 30, (Y(0) + Y(-loss)) / 2 + 10, gx1 - 70, gy0 - 30)
    ctx.part("beta", xm, yc + rd, xm + 40, yc + R + 60)


STRENGTH_DIAGRAMS = {
    "beam": (beam, ["F", "q", "RA", "RB", "Vmax", "Mmax", "delta", "sec", "sigma"]),
    "column": (column, ["F", "L", "Le", "sec", "lam", "sk", "sigma"]),
    "torsion": (torsion, ["T", "D", "d", "L", "phi", "tau"]),
    "combined": (mohr, ["sx", "sy", "txy", "s1", "s2", "tp", "R", "tmax"]),
    "vessel": (vessel, ["p", "Di", "t", "st", "sa", "stl", "sr"]),
    "pipe_system": (pipe_system, ["Q", "d", "L", "dz", "n_elb", "n_valve", "H", "hf"]),
    "orifice": (orifice, ["Q", "D", "dd", "dp", "beta", "loss"]),
}
