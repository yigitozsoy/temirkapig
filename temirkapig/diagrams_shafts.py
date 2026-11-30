"""Mil ve rulmanların 2B çizimleri: mil yükleri ve moment diyagramı, kritik devir, rulman kesiti ve ömür eğrisi."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc.base import fmt
from .diagrams_elem import nice


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _bearing_sym(ctx, x, y, h, key=None):
    """Yatak simgesi: mil altında üçgen mesnet + iki küçük daire (sabit / serbest ayrımı yok)."""
    ctx.rect(x - 16, y - h, 32, 2 * h, key, "line", "bg2")
    ctx.line(x - 16, y, x + 16, y, key, "faint")
    ctx.circle(x, y - h / 2, h * 0.32, key, "line", "fill")
    ctx.circle(x, y + h / 2, h * 0.32, key, "line", "fill")


def _shaft_body(ctx, x0, x1, xa, xb, xl, yc, d_px, key=None):
    """Kademeli mil: yataklarda 0,8·d, yük kesitinde d, uçta kasnak / dişli göbeği."""
    ds = 0.8 * d_px
    path = QPainterPath()
    path.addRect(QRectF(x0, yc - ds / 2, x1 - x0, ds))
    mid = QPainterPath()
    mid.addRect(QRectF(xa + 34, yc - d_px / 2, xb - xa - 68, d_px))
    path = path.united(mid)
    ctx.path(path, key, "fill", "line")


# ---------------------------------------------------------------- mil yorulması
def shaft(ctx):
    v, r = ctx.v, ctx.r
    L, a = v["L"], v["a"]
    xa, xb, yc = 150, 850, 230
    s = (xb - xa) / L
    xl = xa + a * s
    d_px = max(24, min(70, v["d"] * 1.0))
    _shaft_body(ctx, xa - 60, xb + 50, xa, xb, xl, yc, d_px, "sa" if ctx.on("sa") else ("tm" if ctx.on("tm") else None))
    if ctx.axes:
        ctx.line(xa - 80, yc, xb + 70, yc, kind="center")
    # dişli
    gh = 2.6 * d_px
    ctx.rect(xl - 22, yc - gh / 2, 44, gh, None, "line", "fill")
    for k in range(7):
        y = yc - gh / 2 + gh * k / 6
        ctx.line(xl - 22, y, xl + 22, y, None, "faint")
    for x, key in ((xa, "RA"), (xb, "RB")):
        _bearing_sym(ctx, x, yc, d_px * 0.8)
        ctx.arrow(x, yc + d_px + 90, x, yc + d_px * 0.8 + 6, key, "ink", 11, w=2.0)
    ctx.text(xa + 14, yc + d_px + 74, "R_A", "RA", "l", 10)
    ctx.text(xb + 14, yc + d_px + 74, "R_B", "RB", "l", 10)
    ctx.text(xa, yc - d_px - 26, "A", None, "c", 11, "ink", True)
    ctx.text(xb, yc - d_px - 26, "B", None, "c", 11, "ink", True)
    ctx.arrow(xl, yc - gh / 2 - 90, xl, yc - gh / 2 - 4, "F", "ink", 12, w=2.2)
    ctx.text(xl + 12, yc - gh / 2 - 70, "F", "F", "l", 11)
    # burulma: sol uçta dönen ok
    arc = QPainterPath()
    rx, ry = 14, d_px * 0.75
    rect = QRectF(xa - 50 - rx, yc - ry, 2 * rx, 2 * ry)
    arc.arcMoveTo(rect, 100)
    arc.arcTo(rect, 100, 250)
    ctx.path(arc, "T", None, "ink")
    ea = math.radians(350)
    ctx.head(xa - 50 + rx * math.cos(ea) - 3, yc - ry * math.sin(ea) - 8, xa - 50 + rx * math.cos(ea),
             yc - ry * math.sin(ea), "T", "ink", 9)
    ctx.text(xa - 50, yc - ry - 16, "T", "T", "c", 11)
    # en küçük çap (kesik), yük kesitinde
    dm = d_px * r["dmin"] / v["d"]
    ctx.rect(xl + 26, yc - dm / 2, 18, dm, "dmin", "dim", None)
    ctx.text(xl + 50, yc + dm / 2 + 12, "d_min", "dmin", "l", 9)
    # ölçüler
    yd = yc - gh / 2 - 110
    ctx.dim(xa, yc + d_px + 120, xl, yc + d_px + 120, f"a = {ctx.val('a')}", None, side=1)
    ctx.dim(xa, yd + 0, xb, yd + 0, f"L = {ctx.val('L')}", None, side=-1)
    # moment diyagramı
    ym, mh = 560, 120
    ctx.poly([(xa, ym), (xl, ym - mh), (xb, ym)], "M", "line", True, fill="bg2")
    ctx.line(xa - 20, ym, xb + 20, ym, None, "line")
    ctx.line(xl, ym, xl, ym - mh, "M", "faint", style=Qt.PenStyle.DashLine)
    ctx.text(xl + 10, ym - mh - 14, ctx.lab("M"), "M", "l", 10)
    ctx.text(xa - 30, ym - mh / 2, "M_e", None, "r", 10)
    # gerilmeler
    ctx.text(xl - 30, yc + d_px / 2 + 16, "σ_a", "sa", "r", 9.5)
    ctx.text(xl - 30, yc - d_px / 2 - 12, "τ_m", "tm", "r", 9.5)

    ctx.part("F", xl, yc - gh / 2 - 50, xl + 60, yc - gh / 2 - 80)
    ctx.part("RA", xa, yc + d_px + 40, xa - 60, yc + d_px + 70)
    ctx.part("RB", xb, yc + d_px + 40, xb + 60, yc + d_px + 70)
    ctx.part("M", (xa + xl) / 2, ym - mh / 2, (xa + xl) / 2 - 40, ym - mh - 20)
    ctx.part("T", xa - 50 - rx, yc, xa - 100, yc - 70)
    ctx.part("sa", xl - 10, yc + d_px / 2, xl - 80, yc + d_px + 30)
    ctx.part("tm", xl - 10, yc - d_px / 2, xl - 90, yc - d_px - 40)
    ctx.part("dmin", xl + 44, yc, xl + 110, yc - 50)


# ---------------------------------------------------------------- kritik devir
def critical(ctx):
    v, r = ctx.v, ctx.r
    L, a = v["L"], v["a"]
    xa, xb, yc = 90, 520, 260
    s = (xb - xa) / L
    xl = xa + a * s
    dp = max(10, min(30, v["d"] * 0.6))
    amp = 55.0                                      # abartılı çökme (px)
    b = L - a

    def defl(x):                                    # tekil yük altında elastik eğri (biçim), 0..1
        if x <= a:
            y = x * (L * L - b * b - x * x)
        else:
            xx = L - x
            y = xx * (L * L - a * a - xx * xx)
        y0 = a * (L * L - b * b - a * a)
        return y / y0 if y0 else 0
    ctx.rect(xa - 30, yc - dp / 2, xb - xa + 60, dp, None, "faint", "fill")
    pts = [(xa + L * k / 60 * s, yc + amp * defl(L * k / 60)) for k in range(61)]
    ctx.poly(pts, "delta", "ink")
    ctx.poly([(x, y - dp / 2) for x, y in pts], "delta", "faint")
    ctx.poly([(x, y + dp / 2) for x, y in pts], "delta", "faint")
    ctx.rect(xl - 14, yc + amp - 70, 28, 140, "m", "line", "fill")
    ctx.text(xl + 22, yc + amp - 60, "m", "m", "l", 12)
    for x in (xa, xb):
        _bearing_sym(ctx, x, yc, dp * 0.9 + 4)
    if ctx.axes:
        ctx.line(xa - 50, yc, xb + 50, yc, kind="center")
    ctx.dim(xl + 40, yc, xl + 40, yc + amp, "δ", "delta", side=-1)
    ctx.text((xa + xb) / 2, yc - 110, _tr(ctx, "çökme abartılı", "deflection exaggerated"), None, "c", 9)
    # rezonans eğrisi
    gx0, gx1, gy = 580, 960, 520
    nk = r["nkr"]
    nmax = max(2.2 * nk, 1.3 * v["n"])
    X = lambda n: gx0 + (gx1 - gx0) * n / nmax
    Hh = 360
    band = QPainterPath()
    band.addRect(QRectF(X(0.7 * nk), gy - Hh, X(1.3 * nk) - X(0.7 * nk), Hh))
    ctx.path(band, "nkr", "bg2", "faint")
    ctx.arrow(gx0, gy, gx1 + 20, gy, None, "dim", 9)
    ctx.arrow(gx0, gy, gx0, gy - Hh - 20, None, "dim", 9)
    ctx.text(gx1 + 24, gy, "n", None, "l", 10)
    ctx.text(gx0, gy - Hh - 30, _tr(ctx, "genlik", "amplitude"), None, "c", 9.5)
    pts, seg = [], []
    for k in range(301):
        n = nmax * k / 300
        q = n / nk
        A = 1 / max(abs(1 - q * q), 1e-3)
        y = gy - min(A / 6, 1.0) * Hh
        seg.append((X(n), y))
    ctx.poly(seg, None, "ink")
    ctx.line(X(nk), gy, X(nk), gy - Hh, "nkr", "ink", style=Qt.PenStyle.DashLine, w=2.2 if ctx.on("nkr") else 1.2)
    ctx.text(X(nk), gy + 18, "n_kr", "nkr", "c", 9.5)
    for key, nn, lab in (("nd", r["nd"], "n_d"), ("ns", r["ns"], "n_m")):
        if nn <= nmax:
            ctx.line(X(nn), gy - 6, X(nn), gy + 6, key, "line")
            ctx.text(X(nn), gy + 34 + (14 if abs(nn - nk) < 0.08 * nmax else 0), lab, key, "c", 9)
        else:
            ctx.text(gx1, gy + 34, f"{lab} →", key, "r", 9)
    xn = X(v["n"])
    yn = gy - min(1 / max(abs(1 - (v["n"] / nk) ** 2), 1e-3) / 6, 1) * Hh
    ctx.line(xn, gy, xn, yn, "ratio", "ink", w=2.6 if ctx.on("ratio") else 1.6)
    ctx.circle(xn, yn, 5, "ratio", "ink", "ink")
    ctx.text(xn + 8, yn - 12, _tr(ctx, "çalışma", "running"), "ratio", "l", 9.5)
    ctx.text((gx0 + gx1) / 2, gy + 74, ctx.val("state"), "ratio", "c", 10, "ink", True)

    ctx.part("m", xl + 14, yc + amp + 30, xl + 70, yc + amp + 100)
    ctx.part("delta", xl + 40, yc + amp / 2, xl + 100, yc - 40)
    ctx.part("nkr", X(nk), gy - Hh * 0.6, X(nk) + 50, gy - Hh - 10)
    ctx.part("ratio", xn, yn, xn + 40, yn - 50)
    ctx.part("nd", X(min(r["nd"], nmax)), gy, X(min(r["nd"], nmax)) - 30, gy + 70)
    ctx.part("ns", X(min(r["ns"], nmax)), gy, X(min(r["ns"], nmax)) + 10, gy + 80)


# ---------------------------------------------------------------- rulman ömrü
def bearing(ctx):
    v, r = ctx.v, ctx.r
    ball = round(v["type"]) == 1
    cx, cy = 230, 300
    B, Do, di = 110, 300, 140                       # kesit (px): genişlik, dış çap, iç çap
    Dpw = (Do + di) / 2
    dw = (Do - di) / 2 * 0.62
    for sgn in (-1, 1):
        yb = cy + sgn * Dpw / 2
        # dış bilezik
        yo0, yo1 = cy + sgn * Do / 2, yb + sgn * dw * 0.32
        outer = QPainterPath()
        outer.addRect(QRectF(cx - B / 2, min(yo0, yo1), B, abs(yo1 - yo0)))
        yi0, yi1 = cy + sgn * di / 2, yb - sgn * dw * 0.32
        inner = QPainterPath()
        inner.addRect(QRectF(cx - B / 2, min(yi0, yi1), B, abs(yi1 - yi0)))
        if ball:
            groove = QPainterPath()
            groove.addEllipse(QRectF(cx - dw * 0.52, yb - dw * 0.52, dw * 1.04, dw * 1.04))
            outer, inner = outer.subtracted(groove), inner.subtracted(groove)
        ctx.path(outer, None, "fill", "line")
        ctx.hatch(outer, None, 9)
        ctx.path(inner, "Fr" if ctx.on("Fr") else None, "fill", "line")
        ctx.hatch(inner, None, 13)
        if ball:
            ctx.circle(cx, yb, dw / 2, "s0", "ink", "fill")
        else:
            ctx.rect(cx - dw * 0.55, yb - dw / 2, dw * 1.1, dw, "s0", "ink", "fill")
    # mil
    ctx.rect(cx - B / 2 - 120, cy - di / 2, B + 240, di, None, "faint", None)
    if ctx.axes:
        ctx.line(cx - B / 2 - 150, cy, cx + B / 2 + 150, cy, kind="center")
        ctx.line(cx, cy - Do / 2 - 30, cx, cy + Do / 2 + 30, kind="center")
    ctx.arrow(cx, cy - Do / 2 - 110, cx, cy - di / 2 - 4, "Fr", "ink", 12, w=2.2)
    ctx.text(cx + 12, cy - Do / 2 - 90, "F_r", "Fr", "l", 11)
    if v["Fa"] > 0:
        ctx.arrow(cx - B / 2 - 140, cy + 30, cx - B / 2 - 4, cy + 30, "Fa", "ink", 12, w=2.2)
        ctx.text(cx - B / 2 - 110, cy + 48, "F_a", "Fa", "c", 11)
    ctx.text(cx, cy + Do / 2 + 40, f"{ctx.val('type')}  ·  C = {ctx.val('C')}", None, "c", 10)
    # ömür eğrisi: L_h(P) = (C/P)^p·10⁶/(60n)
    gx0, gx1, gy0, gy1 = 560, 950, 520, 120
    p = 3.0 if ball else 10 / 3
    Pmax = 2.5 * r["P"]
    Lh = lambda P, C: (C / P) ** p * 1e6 / (60 * v["n"])
    Lmax = max(v["Lreq"], r["L10h"]) * 4
    X = lambda P: gx0 + (gx1 - gx0) * P / Pmax

    def Y(L):
        lo = math.log10(Lmax / 1000)
        return gy0 - (gy0 - gy1) * (math.log10(max(L, 10 ** lo)) - lo) / (math.log10(Lmax) - lo)
    ctx.arrow(gx0, gy0, gx1 + 20, gy0, None, "dim", 9)
    ctx.arrow(gx0, gy0, gx0, gy1 - 20, None, "dim", 9)
    ctx.text(gx1 + 24, gy0, "P, kN", None, "l", 10)
    ctx.text(gx0, gy1 - 32, _tr(ctx, "L_h, saat (log)", "L_h, hours (log)"), None, "c", 9.5)
    for P in nice(0, Pmax, 5)[1:]:                       # bölme sayıları
        ctx.line(X(P), gy0, X(P), gy0 + 5, None, "dim")
        ctx.text(X(P), gy0 + 34, fmt(P, ctx.is_tr), None, "c", 8)
    lo_ = math.ceil(math.log10(Lmax / 1000) - 1e-9)
    for e in range(lo_, int(math.floor(math.log10(Lmax))) + 1):
        ctx.line(gx0 - 5, Y(10 ** e), gx0, Y(10 ** e), None, "dim")
        ctx.text(gx0 - 8, Y(10 ** e), fmt(10.0 ** e, ctx.is_tr), None, "r", 8)
    for key, C, kind in (("L10h", v["C"], "ink"), ("Creq", r["Creq"], "faint")):
        pts = [(X(Pmax * k / 100), Y(Lh(Pmax * k / 100, C))) for k in range(2, 101) if Lh(Pmax * k / 100, C) <= Lmax]
        ctx.poly(pts, key, kind, style=Qt.PenStyle.DashLine if key == "Creq" else None)
    ctx.text(X(Pmax * 0.95), Y(Lh(Pmax * 0.95, r["Creq"])) - 12, "C_gerekli", "Creq", "r", 9)
    ctx.line(gx0, Y(v["Lreq"]), gx1, Y(v["Lreq"]), None, "faint", style=Qt.PenStyle.DotLine)
    ctx.text(gx1, Y(v["Lreq"]) - 10, "L_h,ist", None, "r", 9)
    xp = X(r["P"])
    ctx.line(xp, gy0, xp, Y(r["L10h"]), "P", "dim", style=Qt.PenStyle.DashLine, w=2 if ctx.on("P") else None)
    ctx.text(xp, gy0 + 16, "P", "P", "c", 10)
    ctx.circle(xp, Y(r["L10h"]), 6, "L10h", "ink", "ink")
    ctx.circle(xp, Y(r["Lnah"]), 5, "Lnah", "ink", "bg")
    ctx.text(xp + 10, Y(r["L10h"]) - 12, "L₁₀h", "L10h", "l", 9.5)
    if abs(Y(r["Lnah"]) - Y(r["L10h"])) > 4:
        ctx.text(xp + 10, Y(r["Lnah"]) + 12, "L_nh", "Lnah", "l", 9.5)
    ctx.text((gx0 + gx1) / 2, gy0 + 62, ctx.val("state"), "Lnah", "c", 10, "ink", True)

    ctx.part("Fr", cx, cy - Do / 2 - 60, cx - 70, cy - Do / 2 - 80)
    if v["Fa"] > 0:
        ctx.part("Fa", cx - B / 2 - 70, cy + 30, cx - B / 2 - 100, cy + 90)
    else:
        ctx.part("Fa", cx - B / 2, cy + 30, cx - B / 2 - 100, cy + 90)
    ctx.part("s0", cx + dw / 2, cy - Dpw / 2, cx + B / 2 + 70, cy - Dpw / 2 - 40)
    ctx.part("P", xp, gy0 - 30, xp - 50, gy0 - 50)
    ctx.part("L10h", xp, Y(r["L10h"]), xp + 60, Y(r["L10h"]) - 50)
    ctx.part("Lnah", xp, Y(r["Lnah"]), xp + 70, Y(r["Lnah"]) + 40)
    ctx.part("Creq", X(Pmax * 0.6), Y(Lh(Pmax * 0.6, r["Creq"])), X(Pmax * 0.6) + 40, Y(Lh(Pmax * 0.6, r["Creq"])) - 50)


SHAFT_DIAGRAMS = {
    "shaft_fatigue": (shaft, ["F", "RA", "RB", "M", "T", "sa", "tm", "dmin"]),
    "shaft_critical": (critical, ["m", "delta", "nkr", "ratio", "nd", "ns"]),
    "bearing_life": (bearing, ["Fr", "Fa", "P", "L10h", "Lnah", "Creq", "s0"]),
}
