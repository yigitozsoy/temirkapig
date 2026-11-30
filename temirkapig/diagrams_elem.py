"""Makine elemanlarının 2B çizimleri: basma yayı (L₀ / L₁ / L₂, F–s ve burkulma), kama / kamalı mil kesiti,
sıkı geçme (tolerans alanları + Lamé gerilmeleri), kaymalı yatak (eksantrik muylu, basınç dağılımı, Stribeck),
volan (moment ve devir – krank açısı, jant kesiti), ISO 286 tolerans alanı şeması."""
import math

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath

from .calc import elements as E
from .calc.base import fmt

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _pl(ctx, pts, key=None, kind="line", closed=False, style=None, fill=None):
    if len(pts) >= 2:
        ctx.poly(pts, key, kind, closed, style, fill)


def linmap(v0, v1, p0, p1):
    return lambda v: p0 + (p1 - p0) * (v - v0) / ((v1 - v0) or 1)


def logmap(v0, v1, p0, p1):
    a, b = math.log10(v0), math.log10(v1)
    return lambda v: p0 + (p1 - p0) * (math.log10(max(v, 1e-30)) - a) / ((b - a) or 1)


def nice(lo, hi, n=5):
    """Okunur eksen bölmeleri."""
    span = max(hi - lo, 1e-12)
    raw = span / n
    m = 10 ** math.floor(math.log10(raw))
    step = next(s * m for s in (1, 2, 2.5, 5, 10) if s * m >= raw)
    k0 = math.ceil(lo / step - 1e-9)
    return [k * step for k in range(k0, int(math.floor(hi / step + 1e-9)) + 1)]


def chart(ctx, x0, y0, x1, y1, X, Y, xt, yt, xl, yl, xd=4, yd=4):
    """Çerçeve, ızgara, bölme yazıları. (x0, y0) sol alt, (x1, y1) sağ üst (ekran)."""
    for t in xt:
        x = X(t)
        if x0 - 0.5 <= x <= x1 + 0.5:
            ctx.line(x, y0, x, y1, None, "faint", w=0.5)
            ctx.text(x, y0 + 14, _f(ctx, t, xd), None, "c", 8.5)
    for t in yt:
        y = Y(t)
        if y1 - 0.5 <= y <= y0 + 0.5:
            ctx.line(x0, y, x1, y, None, "faint", w=0.5)
            ctx.text(x0 - 6, y, _f(ctx, t, yd), None, "r", 8.5)
    ctx.rect(x0, y1, x1 - x0, y0 - y1, None, "faint", None)
    ctx.text((x0 + x1) / 2, y0 + 32, xl, None, "c", 9.5)
    ctx.text(x0, y1 - 14, yl, None, "l", 9.5)


def _clip(pts, y_top, y_bot):
    return [(x, min(max(y, y_top), y_bot)) for x, y in pts]


# ================================================================ basma yayı
def _coil(ctx, cx, yb, L, D, d, nt, sc, key=None):
    """Yan görünüş: helis izdüşümü (ön yarı koyu, arka yarı soluk) ve tel kalınlığı."""
    w = max(1.2, min(7.0, d * sc))
    N = max(40, int(nt * 36))
    pts = []
    for k in range(N + 1):
        t = 2 * math.pi * nt * k / N
        y = d / 2 + (L - d) * k / N
        pts.append((cx + D / 2 * sc * math.cos(t), yb - y * sc, math.sin(t) >= 0))
    for back in (True, False):                                      # önce arka yarı, üstüne ön yarı
        for (xa, ya, fa), (xb, yb_, fb) in zip(pts, pts[1:]):
            if fa == (not back):
                ctx.line(xa, ya, xb, yb_, key, "faint" if back else "ink", w=max(1.0, w * 0.6) if back else w)


def spring(ctx):
    v, r = ctx.v, ctx.r
    L0, D, d = v["L0"], v["D"], v["d"]
    nt = r["nt"]
    yb, top = 540, 110
    sc = min((yb - top) / L0, 92 / D)
    cols = [(110, L0, "L₀", None, None), (250, r["L1"], "L₁", "s1", v["F1"]), (390, r["L2"], "L₂", "s2", v["F2"])]
    ctx.line(40, yb, 470, yb, None, "line")
    for k in range(9):
        ctx.line(50 + 48 * k, yb, 42 + 48 * k, yb + 10, None, "faint")
    yL0 = yb - L0 * sc
    ctx.line(50, yL0, 470, yL0, None, "faint", style=DASH)
    for cx, L, lab, key, F in cols:
        hw = D / 2 * sc + d * sc / 2 + 8
        ctx.rect(cx - hw, yb - L * sc - 8, 2 * hw, 8, key, "line", "bg2")
        _coil(ctx, cx, yb, L, D, d, nt, sc, key)
        ctx.text(cx, yb + 24, lab, key, "c", 10.5, "ink", True)
        if F is not None:
            ctx.arrow(cx, yb - L * sc - 46, cx, yb - L * sc - 12, key, "ink", 10)
            ctx.text(cx, yb - L * sc - 56, f"F = {_f(ctx, F)} N", key, "c", 9)
            if L0 - L > 1e-6:
                ctx.dim(cx - hw - 10, yL0, cx - hw - 10, yb - L * sc, ctx.syms.get(key), key, 1, 12)
    yLc, yLn = yb - r["Lc"] * sc, yb - r["Ln"] * sc
    ctx.line(330, yLc, 470, yLc, "Lc", "dim", style=DASH)
    ctx.text(472, yLc, "L_c", "Lc", "l", 9)
    ctx.line(330, yLn, 470, yLn, "Ln", "dim", style=DOT)
    ctx.text(472, yLn - 2, "L_n", "Ln", "l", 9)
    ctx.dim(60, yb, 60, yL0, f"L₀ = {_f(ctx, L0)} mm", None, -1, 14)
    ctx.text(250, 590, f"D = {_f(ctx, D)} mm · d = {_f(ctx, d)} mm · n = {_f(ctx, v['n'])} · w = {ctx.val('w')}", "w", "c", 9.5)

    # F – s
    x0, y0, x1, y1 = 580, 290, 960, 70
    smax = r["sc"] * 1.05
    Fmax = max(r["Fc"], r["tzul"] * math.pi * d ** 3 / (8 * D * r["k"])) * 1.1
    X, Y = linmap(0, smax, x0, x1), linmap(0, Fmax, y0, y1)
    ctx.rect(X(L0 - r["Ln"]), y1, X(r["sc"]) - X(L0 - r["Ln"]), y0 - y1, "Ln", "faint", "bg2")
    ctx.rect(X(r["s1"]), y1, X(r["s2"]) - X(r["s1"]), y0 - y1, None, "faint", None)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, smax), nice(0, Fmax, 4), "s [mm]", "F [N]")
    ctx.line(X(0), Y(0), X(r["sc"]), Y(r["Fc"]), "c", "ink", w=2)
    Fz = r["tzul"] * math.pi * d ** 3 / (8 * D * r["k"])
    ctx.line(x0, Y(Fz), x1, Y(Fz), "tzul", "dim", style=DASH)
    ctx.text(x1 - 4, Y(Fz) - 10, f"τ_em → {_f(ctx, Fz)} N", "tzul", "r", 8.5)
    for key, s, F in (("s1", r["s1"], v["F1"]), ("s2", r["s2"], v["F2"])):
        ctx.line(X(s), y0, X(s), Y(F), key, "faint", style=DOT)
        ctx.circle(X(s), Y(F), 4.5, key, "ink", "ink")
    ctx.circle(X(r["sc"]), Y(r["Fc"]), 4, "Fc", "ink", "bg")
    ctx.text(X(r["sc"]) - 6, Y(r["Fc"]) - 12, "F_c", "Fc", "r", 9)
    ctx.text(X((r["s1"] + r["s2"]) / 2), y1 + 12, _tr(ctx, "strok", "stroke"), None, "c", 8.5)
    ctx.text(X(r["sc"]) - 4, y0 - 12, _tr(ctx, "yasak", "no-go"), "Ln", "r", 8.5)
    ctx.text(X(smax * 0.3), Y(r["c"] * smax * 0.3) - 14, f"c = {ctx.val('c')}", "c", "r", 9.5)

    # burkulma
    x0, y0, x1, y1 = 580, 540, 960, 370
    X, Y = linmap(0, 12, x0, x1), linmap(0, 0.8, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, range(0, 13, 2), [0, 0.2, 0.4, 0.6, 0.8], "λ = ν·L₀ / D", "s / L₀")
    pts = []
    for k in range(5, 121):
        q = E.buckle_ratio(k / 10, r["Gr"])
        if q == q and q <= 0.8:
            pts.append((X(k / 10), Y(q)))
    _pl(ctx, pts, "sK", "ink")
    ctx.text(X(11.5), Y(0.08) - 10, _tr(ctx, "burkulur", "buckles"), "sK", "r", 9)
    ctx.text(X(0.3), Y(0.04), _tr(ctx, "güvenli", "stable"), None, "l", 9)
    lam = min(r["lam"], 12)
    for key, s in (("s1", r["s1"]), ("s2", r["s2"])):
        ctx.circle(X(lam), Y(min(s / L0, 0.8)), 4.5 if key == "s2" else 3.5, key if key == "s1" else "buck", "ink",
                   "ink" if key == "s2" else "bg")
    ctx.text(X(lam) + 8, Y(min(r["s2"] / L0, 0.8)) - 10, ctx.val("buck"), "buck", "l", 9)
    ctx.text(580, 584, f"τ_k2 = {ctx.val('tk2')}  ·  τ_em = {ctx.val('tzul')}  ·  k = {ctx.val('k')}", "tk2", "l", 9.5)
    ctx.text(580, 604, f"f_e = {ctx.val('fe')}  ·  S_D = {ctx.val('SD')}", "fe", "l", 9.5)

    ctx.part("c", 690, Y(0) - 400, 650, 60)
    ctx.part("s1", 250, yL0 + 4, 200, 80)
    ctx.part("s2", 390, yL0 + 4, 340, 80)
    ctx.part("L1", 250, yb - r["L1"] * sc / 2, 180, 300)
    ctx.part("L2", 390, yb - r["L2"] * sc / 2, 450, 330)
    ctx.part("Lc", 470, yLc, 500, yLc + 30)
    ctx.part("Ln", 470, yLn, 500, yLn - 30)
    ctx.part("Fc", 960 - 20, 120, 990, 100)
    ctx.part("tzul", 900, 100, 960, 60)
    ctx.part("tk2", 580, 584, 556, 566)
    ctx.part("sK", X(8), Y(E.buckle_ratio(8, r["Gr"]) if E.buckle_ratio(8, r["Gr"]) == E.buckle_ratio(8, r["Gr"]) else 0.5),
             X(9), 400)
    ctx.part("buck", X(lam), Y(min(r["s2"] / L0, 0.8)), X(lam) + 60, 400)
    ctx.part("fe", 580, 604, 556, 612)
    ctx.part("SD", 720, 604, 760, 590)
    ctx.part("w", 330, 590, 470, 600)


# ================================================================ kama / kamalı mil
def _spline_pts(cx, cy, n, Ri, Ro, b, phase=math.pi / 2):
    pts = []
    hb = b / 2
    for k in range(n):
        a = phase + 2 * math.pi * k / n
        u, w = (math.cos(a), -math.sin(a)), (-math.sin(a), -math.cos(a))
        for r_, s in ((Ri, -1), (Ro, -1), (Ro, 1), (Ri, 1)):
            ra = math.sqrt(max(r_ * r_ - hb * hb, 0))
            pts.append((cx + ra * u[0] + s * hb * w[0], cy + ra * u[1] + s * hb * w[1]))
        a2 = a + math.pi / n
        pts.append((cx + Ri * math.cos(a2), cy - Ri * math.sin(a2)))
    return pts


def shaft_key(ctx):
    v, r = ctx.v, ctx.r
    cx, cy = 250, 320
    hatch_ring = QPainterPath()
    if v["kind"] >= 2.5:
        n, di, Do, b = r["nk"], r["di"], r["Do"], r["b"]
        sc = 150 / (Do / 2)
        Rh = Do / 2 * sc * 1.6
        hatch_ring.addEllipse(cx - Rh, cy - Rh, 2 * Rh, 2 * Rh)
        ctx.circle(cx, cy, Rh, "pz", "line", "bg2")
        ctx.hatch(hatch_ring, None, 12)
        prof = _spline_pts(cx, cy, n, di / 2 * sc, Do / 2 * sc, b * sc)
        ctx.poly(prof, "p", "ink", True, fill="fill")
        ctx.circle(cx, cy, di / 2 * sc, None, "center")
        a = math.pi / 2
        ctx.dim(cx - b / 2 * sc, cy - Do / 2 * sc - 26, cx + b / 2 * sc, cy - Do / 2 * sc - 26, f"b = {_f(ctx, b)}", "b", -1)
        ctx.dim(cx + Do / 2 * sc + 30, cy - Do / 2 * sc, cx + Do / 2 * sc + 30, cy + Do / 2 * sc, f"D = {_f(ctx, Do)}", None, 1, 18)
        ctx.dim(cx - di / 2 * sc, cy + 6, cx + di / 2 * sc, cy + 6, f"d = {_f(ctx, di)}", None, -1)
        ctx.text(cx, cy + Rh + 26, f"{n} × {_f(ctx, di)} × {_f(ctx, Do)}", "des", "c", 11, "ink", True)
        tx, ty = cx, cy - (di + Do) / 4 * sc
        ctx.part("b", cx, cy - Do / 2 * sc - 26, cx - 90, cy - Do / 2 * sc - 60)
        ctx.part("h", cx + Do / 2 * sc, cy, cx + Do / 2 * sc + 60, cy + 60)
        ctx.part("t1", cx, cy, cx - 40, cy + 40)
        ctx.part("tau", cx, cy, cx + 40, cy + 40)
        ctx.part("p", tx + b / 2 * sc, ty, tx + 80, ty - 70)
    else:
        d = v["d"]
        b, h, t1 = r["b"], r["h"], r["t1"]
        sc = 140 / (d / 2)
        R = d / 2 * sc
        Rh = R * 1.75
        ring = QPainterPath()
        ring.addEllipse(cx - Rh, cy - Rh, 2 * Rh, 2 * Rh)
        inner = QPainterPath()
        inner.addEllipse(cx - R, cy - R, 2 * R, 2 * R)
        ctx.circle(cx, cy, Rh, "pz", "line", "bg2")
        ctx.hatch(ring.subtracted(inner), None, 12)
        keys = [0] if r["nk"] == 1 else [0, 1]
        for kk in keys:
            sgn = 1 if kk == 0 else -1
            yb = cy - sgn * (R - t1 * sc)
            yt = yb - sgn * h * sc
            ctx.rect(cx - b / 2 * sc, min(yb, yt) - (2 if sgn > 0 else -2) * 0, b * sc, abs(yt - yb), None, "line", "bg")
        ctx.circle(cx, cy, R, "Fu", "ink", "fill")
        for kk in keys:
            sgn = 1 if kk == 0 else -1
            yb = cy - sgn * (R - t1 * sc)
            yt = yb - sgn * h * sc
            ctx.rect(cx - b / 2 * sc, min(yb, yt), b * sc, abs(yt - yb), "tau", "ink", "bg2")
            # göbek tarafı basıncı (kama yan yüzü, mil yüzeyinin dışı)
            ys = cy - sgn * R
            for j in range(4):
                yy = ys + (yt - ys) * (j + 0.5) / 4
                ctx.arrow(cx - b / 2 * sc - 34, yy, cx - b / 2 * sc - 2, yy, "p", "dim", 7)
        ctx.circle(cx, cy, 3, None, "ink", "ink")
        ytop = cy - (R - t1 * sc) - h * sc
        ctx.dim(cx - b / 2 * sc, ytop - 24, cx + b / 2 * sc, ytop - 24, f"b = {_f(ctx, b)}", "b", -1)
        ctx.dim(cx + b / 2 * sc + 26, cy - (R - t1 * sc), cx + b / 2 * sc + 26, ytop, f"h = {_f(ctx, h)}", "h", 1, 22)
        ctx.dim(cx - b / 2 * sc - 60, cy - R, cx - b / 2 * sc - 60, cy - (R - t1 * sc), f"t₁ = {_f(ctx, t1)}", "t1", -1, 24)
        ctx.dim(cx - R, cy + R + 30, cx + R, cy + R + 30, f"d = {_f(ctx, d)}", None, 1)
        ctx.arrow(cx + R * 0.55, cy + R * 0.55, cx + R * 0.2, cy + R * 0.85, "Fu", "dim", 10)
        ctx.text(cx + R * 0.6, cy + R * 0.62, "F_t", "Fu", "l", 9.5)
        ctx.part("b", cx, ytop - 24, cx - 90, ytop - 60)
        ctx.part("h", cx + b / 2 * sc + 26, (ytop + cy - R) / 2, cx + 150, ytop - 20)
        ctx.part("t1", cx - b / 2 * sc - 60, cy - R + t1 * sc / 2, cx - 170, cy - R + 20)
        ctx.part("tau", cx, ytop + h * sc / 2, cx + 120, ytop - 40)
        ctx.part("p", cx - b / 2 * sc - 20, (cy - R + ytop) / 2, cx - 150, ytop - 30)
        ctx.text(cx, 600, ctx.val("des"), "des", "c", 10.5, "ink", True)
    ctx.text(cx - 175, cy + 190, _tr(ctx, "göbek", "hub"), "pz", "c", 9.5)

    # p – l
    x0, y0, x1, y1 = 580, 470, 960, 90
    lr = r["lreq"]
    lt_off = r["lt"] - v["L"]                                       # A formunda l_t = l − b
    Lmin, Lmax = max(1.0, -lt_off + 2), max(v["L"], lr) * 2.2
    pmax = max(r["pz"], r["p"]) * 1.8
    X, Y = linmap(0, Lmax, x0, x1), linmap(0, pmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, Lmax), nice(0, pmax, 5), _tr(ctx, "kama / göbek boyu l [mm]", "key / hub length l [mm]"),
          "p [MPa]")
    K = r["p"] * r["lt"]
    pts = [(X(L), Y(K / (L + lt_off))) for L in [Lmin + (Lmax - Lmin) * k / 120 for k in range(121)] if L + lt_off > 0]
    _pl(ctx, _clip(pts, y1, y0), "p", "ink")
    ctx.line(x0, Y(r["pz"]), x1, Y(r["pz"]), "pz", "dim", style=DASH)
    ctx.text(x1 - 4, Y(r["pz"]) - 10, f"p_em = {ctx.val('pz')}", "pz", "r", 9)
    ctx.line(X(lr), y0, X(lr), Y(r["pz"]), "lreq", "dim", style=DOT)
    ctx.text(X(lr) + 4, y0 - 12, f"l_ger = {ctx.val('lreq')}", "lreq", "l", 9)
    ctx.circle(X(v["L"]), Y(r["p"]), 5, "p", "ink", "ink")
    ctx.text(X(v["L"]) + 10, Y(r["p"]) - 12, f"p = {ctx.val('p')}", "p", "l", 9.5)
    rows = [("S", f"S = p_em / p = {ctx.val('S')}"), ("Fu", f"F_t = {ctx.val('Fu')}"), ("lt", f"l_t = {ctx.val('lt')}")]
    if r["tau"] == r["tau"]:
        rows.append(("tau", f"τ = {ctx.val('tau')}"))
    for k, (key, s) in enumerate(rows):
        ctx.text(600, 530 + 20 * k, s, key, "l", 9.5)
        if key in ("S", "Fu", "lt"):
            ctx.part(key, 600, 530 + 20 * k, 560, 530 + 20 * k)
    ctx.part("pz", X(Lmax * 0.6), Y(r["pz"]), X(Lmax * 0.6) + 20, Y(r["pz"]) - 40)
    ctx.part("lreq", X(lr), y0 - 40, X(lr) + 40, y0 - 70)
    ctx.part("des", cx, 600, cx - 60, 575)


# ================================================================ sıkı geçme
def press_fit(ctx):
    v, r = ctx.v, ctx.r
    # tolerans alanları
    x0, x1, yt, yb = 70, 360, 90, 520
    vals = [r["ES"], r["EI"], r["es"], r["ei"], 0]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.15 + 2
    Y = linmap(lo - pad, hi + pad, yb, yt)
    ctx.line(x0, Y(0), x1, Y(0), None, "ink")
    ctx.text(x1, Y(0) + 12, f"Ø{_f(ctx, v['d'])}", None, "r", 9)
    for t in nice(lo - pad, hi + pad, 6):
        ctx.text(x0 - 6, Y(t), _f(ctx, t), None, "r", 8.5)
        ctx.line(x0 - 3, Y(t), x0, Y(t), None, "faint")
    ctx.text(x0 - 6, yt - 14, "µm", None, "r", 9)
    ctx.rect(110, Y(r["ES"]), 80, Y(r["EI"]) - Y(r["ES"]), None, "line", "bg2")
    ctx.rect(230, Y(r["es"]), 80, Y(r["ei"]) - Y(r["es"]), "pmax", "ink", "fill")
    code = r["code"].split()[-1]
    hcode, scode = code.split("/")
    ctx.text(150, Y(r["ES"]) - 12, f"{hcode}  {_f(ctx, r['ES'])}/{_f(ctx, r['EI'])}", None, "c", 9)
    ctx.text(270, Y(r["es"]) - 12, f"{scode}  +{_f(ctx, r['es'])}/+{_f(ctx, r['ei'])}", None, "c", 9)
    ctx.dim(330, Y(r["ES"]), 330, Y(r["ei"]), f"U_min {ctx.val('Umin')}", "Umin", 1, 12)
    ctx.dim(210, Y(r["EI"]), 210, Y(r["es"]), "U_maks", "Umax", 1, 22)
    ctx.text(215, yb + 30, f"{r['code']} · {ctx.val('kind')}", "Umin", "c", 10.5, "ink", True)
    ctx.text(215, yb + 52, f"ΔU = {ctx.val('dU')} ({_tr(ctx, 'düzleşme', 'smoothing')})", "dU", "c", 9)

    # Lamé gerilmeleri (p_maks)
    gx0, gx1, gy0, gy1 = 470, 960, 470, 80
    p = r["pmax"]
    ri, rj, ro = v["dI"] / 2, v["d"] / 2, v["DA"] / 2
    X = linmap(0, ro, gx0, gx1)
    smax = max(r["sA"], p) * 1.15
    Yp = linmap(-p * 1.25, smax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yp, nice(0, ro, 6), nice(-p * 1.25, smax, 6), "r [mm]", "σ [MPa]")
    ctx.line(gx0, Yp(0), gx1, Yp(0), None, "dim")
    ctx.line(X(rj), gy0, X(rj), gy1, None, "faint", style=DASH)
    # mil
    if ri > 0:
        qa = rj * rj / (rj * rj - ri * ri)
        rs = [ri + (rj - ri) * k / 40 for k in range(41)]
        st = [(X(x), Yp(-p * qa * (1 + ri * ri / (x * x)))) for x in rs]
        sr = [(X(x), Yp(-p * qa * (1 - ri * ri / (x * x)))) for x in rs]
    else:
        st = [(X(0), Yp(-p)), (X(rj), Yp(-p))]
        sr = st
    _pl(ctx, st, "SI", "ink")
    _pl(ctx, sr, "SI", "line", style=DASH)
    # göbek
    rs = [rj + (ro - rj) * k / 60 for k in range(61)]
    _pl(ctx, [(X(x), Yp(E.lame(p, rj, ro, x)[1])) for x in rs], "sA", "ink")
    _pl(ctx, [(X(x), Yp(E.lame(p, rj, ro, x)[0])) for x in rs], "pmax", "line", style=DASH)
    ctx.circle(X(rj), Yp(r["sA"]), 4.5, "sA", "ink", "ink")
    ctx.text(X(rj) + 10, Yp(r["sA"]) - 10, f"σ_t = {ctx.val('sA')}", "sA", "l", 9.5)
    ctx.circle(X(rj), Yp(-p), 4, "pmax", "ink", "bg")
    ctx.text(X(rj) + 10, Yp(-p) + 12, f"−p_maks = −{_f(ctx, p)} MPa", "pmax", "l", 9.5)
    ctx.text(X(rj / 2), gy1 + 14, _tr(ctx, "mil", "shaft"), None, "c", 9.5, "ink", True)
    ctx.text(X((rj + ro) / 2), gy1 + 14, _tr(ctx, "göbek", "hub"), None, "c", 9.5, "ink", True)
    ctx.text(gx1 - 4, gy1 + 34, _tr(ctx, "— σ_t   - - σ_r", "— σ_t   - - σ_r"), None, "r", 9)
    if r["pzA"] < smax:
        ctx.line(X(rj), Yp(r["pzA"] * (1 + r["QA"] ** 2) / (1 - r["QA"] ** 2)), gx1, Yp(r["pzA"] * (1 + r["QA"] ** 2) / (1 - r["QA"] ** 2)),
                 "pzA", "faint", style=DOT)
    rows = [("Tmin", f"T_min = {ctx.val('Tmin')}  ·  T·K_A = {_f(ctx, v['T'] * v['KA'])} N·m  ·  S_R = {ctx.val('S')}"),
            ("SA", f"S_D = {ctx.val('SA')}  ·  S_M = {ctx.val('SI')}  ·  p_min = {ctx.val('pmin')}"),
            ("tm", f"F_p = {ctx.val('Fp')}  ·  t_m = {ctx.val('tm')}")]
    for k, (key, s) in enumerate(rows):
        ctx.text(gx0, 530 + 22 * k, s, key, "l", 9.5)
    ctx.part("Umin", 330, (Y(r["ES"]) + Y(r["ei"])) / 2, 380, (Y(r["ES"]) + Y(r["ei"])) / 2 - 50)
    ctx.part("Umax", 205, (Y(r["EI"]) + Y(r["es"])) / 2, 180, yt - 10)
    ctx.part("dU", 215, yb + 52, 140, yb + 75)
    ctx.part("pmax", X(rj), Yp(-p), X(rj) + 60, Yp(-p) + 40)
    ctx.part("sA", X(rj), Yp(r["sA"]), X(rj) + 70, Yp(r["sA"]) - 40)
    ctx.part("Tmin", gx0, 530, gx0 - 20, 500)
    ctx.part("S", gx0 + 330, 530, gx0 + 360, 505)
    ctx.part("SA", gx0, 552, gx0 - 30, 575)
    ctx.part("tm", gx0 + 150, 574, gx0 + 200, 600)
    ctx.part("Fp", gx0, 574, gx0 - 30, 600)
    ctx.part("pzA", gx1 - 40, gy1 + 40, gx1, gy1)


# ================================================================ kaymalı yatak
def journal_bearing(ctx):
    v, r = ctx.v, ctx.r
    cx, cy, Rb, Ro = 260, 310, 170, 225
    cv = 30.0                                                        # boşluk büyütülmüş
    e, beta = r["e"], math.radians(r["beta"])
    phi_e = -math.pi / 2 + beta                                      # yük aşağı, ω saat tersi
    jx, jy = cx + e * cv * math.cos(phi_e), cy - e * cv * math.sin(phi_e)
    Rj = Rb - cv
    ring = QPainterPath()
    ring.addEllipse(cx - Ro, cy - Ro, 2 * Ro, 2 * Ro)
    hole = QPainterPath()
    hole.addEllipse(cx - Rb, cy - Rb, 2 * Rb, 2 * Rb)
    ctx.circle(cx, cy, Ro, None, "line", "bg2")
    ctx.hatch(ring.subtracted(hole), None, 12)
    ctx.circle(cx, cy, Rb, "c", "line", "bg")
    # basınç (kutupsal, yatak çeperinden dışa değil içe: film bölgesinde)
    phm = phi_e + math.pi
    ks = 70 / max(1e-9, r["pmax"] * 1e6)
    K0, B = r["K0"], r["Bm"]
    pts = []
    for k in range(0, 181):
        th = math.pi * k / 180
        pv = K0 * B * B / 4 * e * math.sin(th) / (1 + e * math.cos(th)) ** 3
        a = phm + th
        rr = Rb + pv * ks
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    base = [(cx + Rb * math.cos(phm + math.pi * k / 180), cy - Rb * math.sin(phm + math.pi * k / 180)) for k in range(180, -1, -1)]
    ctx.poly(pts + base, "pmax", "ink", True, fill="hl_fill" if ctx.on("pmax") else "bg2")
    for k in range(0, 181, 12):
        a = phm + math.pi * k / 180
        ctx.line(cx + Rb * math.cos(a), cy - Rb * math.sin(a), *pts[k], "pmax", "faint")
    ctx.circle(jx, jy, Rj, "e", "ink", "fill")
    ctx.circle(cx, cy, 3, None, "ink", "ink")
    ctx.circle(jx, jy, 3, "e", "ink", "ink")
    ctx.line(cx - Ro - 10, cy, cx + Ro + 10, cy, None, "center")
    ctx.line(cx, cy - Ro - 10, cx, cy + Ro + 10, None, "center")
    ctx.line(cx - (Rb + 8) * math.cos(phi_e), cy + (Rb + 8) * math.sin(phi_e), cx + (Rb + 8) * math.cos(phi_e),
             cy - (Rb + 8) * math.sin(phi_e), "e", "dim", style=DASH)
    # yük
    ctx.arrow(jx, jy - 70, jx, jy + 60, None, "ink", 12, w=2.2)
    ctx.text(jx + 8, jy + 46, "F", None, "l", 11, "ink", True)
    # β yayı
    a0, a1 = -math.pi / 2, phi_e
    arc = [(cx + 80 * math.cos(a0 + (a1 - a0) * k / 20), cy - 80 * math.sin(a0 + (a1 - a0) * k / 20)) for k in range(21)]
    _pl(ctx, arc, "beta", "dim")
    am = (a0 + a1) / 2
    ctx.text(cx + 98 * math.cos(am), cy - 98 * math.sin(am), "β", "beta", "c", 11)
    # h0
    hx, hy = cx + Rb * math.cos(phi_e), cy - Rb * math.sin(phi_e)
    ctx.circle(hx, hy, 4, "hmin", "ink", "ink")
    ctx.text(hx + 14 * math.cos(phi_e) + 6, hy - 14 * math.sin(phi_e) + 8, f"h₀ = {ctx.val('hmin')}", "hmin", "l", 9.5)
    # ω
    w_arc = [(jx + 46 * math.cos(0.3 + 1.5 * k / 12), jy - 46 * math.sin(0.3 + 1.5 * k / 12)) for k in range(13)]
    _pl(ctx, w_arc, None, "ink")
    ctx.head(*w_arc[-2], *w_arc[-1], None, "ink", 9)
    ctx.text(jx + 50, jy - 50, "ω", None, "l", 11)
    ctx.text(cx, cy + Ro + 26, f"ε = {ctx.val('e')} · β = {ctx.val('beta')} · So = {ctx.val('So')}", "So", "c", 9.5)
    ctx.text(cx, cy + Ro + 46, _tr(ctx, "boşluk büyütülerek çizildi", "clearance exaggerated"), None, "c", 8.5)
    # Stribeck ve film – devir
    cur = r["curve"]
    ns = [c[0] for c in cur]
    X = logmap(min(ns), max(ns), 600, 960)
    xt = [10 ** k for k in range(-1, 6) if min(ns) <= 10 ** k <= max(ns)]
    mus = [c[1] for c in cur]
    y0, y1 = 280, 70
    Ym = logmap(min(mus) * 0.8, max(mus) * 1.25, y0, y1)
    chart(ctx, 600, y0, 960, y1, X, Ym, xt, [], "", _tr(ctx, "μ (Stribeck, hidrodinamik kol)", "μ (Stribeck, hydrodynamic branch)"))
    for t in nice(min(mus) * 0.8, max(mus) * 1.25, 4):
        if t > 0:
            ctx.text(594, Ym(t), _f(ctx, t, 2), None, "r", 8.5)
    _pl(ctx, [(X(c[0]), Ym(c[1])) for c in cur], "mu", "ink")
    y0b, y1b = 530, 330
    hs = [c[2] for c in cur]
    Yh = linmap(0, max(hs) * 1.1, y0b, y1b)
    chart(ctx, 600, y0b, 960, y1b, X, Yh, xt, nice(0, max(hs) * 1.1, 4), "n [d/dk]" if ctx.is_tr else "n [rpm]", "h₀ [µm]")
    _pl(ctx, [(X(c[0]), Yh(c[2])) for c in cur], "hmin", "ink")
    ctx.line(600, Yh(r["hlim"]), 960, Yh(r["hlim"]), "hlim", "dim", style=DASH)
    ctx.text(958, Yh(r["hlim"]) - 10, f"h_sın = {ctx.val('hlim')}", "hlim", "r", 8.5)
    ctx.rect(600, y1b, X(r["ntr"]) - 600, y0b - y1b, "ntr", "faint", "bg2")
    ctx.rect(600, y1, X(r["ntr"]) - 600, y0 - y1, "ntr", "faint", "bg2")
    ctx.text(X(r["ntr"]) + 4, y1b + 14, f"n_g = {ctx.val('ntr')}", "ntr", "l", 9)
    n = v["n"]
    ctx.line(X(n), y0, X(n), y1, None, "faint", style=DOT)
    ctx.line(X(n), y0b, X(n), y1b, None, "faint", style=DOT)
    ctx.circle(X(n), Ym(r["mu"]), 4.5, "mu", "ink", "ink")
    ctx.circle(X(n), Yh(r["hmin"]), 4.5, "hmin", "ink", "ink")
    ctx.text(X(n) + 8, Ym(r["mu"]) - 12, f"μ = {ctx.val('mu')}", "mu", "l", 9)
    ctx.text(600, 584, f"P_f = {ctx.val('Pf')} · Q = {ctx.val('Q')} · t_ç = {ctx.val('Tout')}", "Pf", "l", 9.5)
    ctx.text(600, 604, f"{ctx.val('state')} · n / n_g = {ctx.val('Sn')}", "state", "l", 9.5)
    ctx.part("e", jx, jy, jx - 90, jy - 120)
    ctx.part("beta", cx + 98 * math.cos(am), cy - 98 * math.sin(am), cx + 60, cy + 200)
    ctx.part("hmin", hx, hy, hx + 50, hy + 40)
    ctx.part("pmax", *pts[90], pts[90][0] - 40, pts[90][1] - 40)
    ctx.part("So", cx + 120, cy + Ro + 26, cx + 160, cy + Ro + 50)
    ctx.part("c", cx - Rb * 0.7, cy - Rb * 0.7, cx - Rb, cy - Rb - 30)
    ctx.part("mu", X(n), Ym(r["mu"]), X(n) - 50, y1 + 20)
    ctx.part("ntr", X(r["ntr"]), y1b + 14, X(r["ntr"]) + 50, y1b - 20)
    ctx.part("hlim", 900, Yh(r["hlim"]), 940, Yh(r["hlim"]) - 40)
    ctx.part("Pf", 600, 584, 576, 566)
    ctx.part("Tout", 900, 584, 960, 566)
    ctx.part("state", 600, 604, 576, 612)


# ================================================================ volan
def flywheel(ctx):
    v, r = ctx.v, ctx.r
    shape, cum = r["shape"], r["cum"]
    N = len(shape)
    Tm = r["Tm"]
    x0, x1 = 90, 640
    X = linmap(0, 720, x0, x1)
    T = [s * Tm for s in shape]
    lo, hi = min(min(T), 0), max(T)
    y0, y1 = 290, 70
    Y = linmap(lo - 0.05 * (hi - lo), hi * 1.08, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, range(0, 721, 90), nice(lo, hi, 5), "", "T [N·m]")
    pts = [(X(720 * k / N), Y(t)) for k, t in enumerate(T)] + [(x1, Y(T[0]))]
    # ortalamanın üstü
    up = [(x, min(y, Y(Tm))) for x, y in pts]
    ctx.poly(up + [(x1, Y(Tm)), (x0, Y(Tm))], "dE", "faint", True, fill="bg2")
    _pl(ctx, pts, None, "ink")
    ctx.line(x0, Y(Tm), x1, Y(Tm), "Tm", "dim", style=DASH, w=1.6)
    ctx.text(x1 + 6, Y(Tm), "T_m", "Tm", "l", 9.5)
    ctx.line(x0, Y(0), x1, Y(0), None, "dim")
    kp = T.index(max(T))
    ctx.circle(X(720 * kp / N), Y(T[kp]), 4, "Tpk", "ink", "ink")
    ctx.text(X(720 * kp / N) + 30, Y(T[kp]) + 14, f"T_maks = {ctx.val('Tpk')}", "Tpk", "l", 9)
    # devir
    om = 2 * math.pi * v["n"] / 60
    mid = (max(cum) + min(cum)) / 2
    nn = [v["n"] * (1 + (c - mid) / (r["I"] * om * om)) for c in cum]
    y0b, y1b = 540, 350
    pad = (r["nmax"] - r["nmin"]) * 0.25 + 1e-9
    Yn = linmap(r["nmin"] - pad, r["nmax"] + pad, y0b, y1b)
    chart(ctx, x0, y0b, x1, y1b, X, Yn, range(0, 721, 90), [r["nmin"], v["n"], r["nmax"]],
          _tr(ctx, "krank açısı θ [°] (4 zamanlı çevrim)", "crank angle θ [°] (four-stroke cycle)"), "n [d/dk]" if ctx.is_tr else "n [rpm]",
          yd=5)
    _pl(ctx, [(X(720 * k / N), Yn(x)) for k, x in enumerate(nn)], "I", "ink")
    for key, val in (("nmax", r["nmax"]), ("nmin", r["nmin"])):
        ctx.line(x0, Yn(val), x1, Yn(val), key, "dim", style=DASH)
        ctx.text(x1 + 6, Yn(val), "n_maks" if key == "nmax" else "n_min", key, "l", 9)
    kmin, kmax = cum.index(min(cum)), cum.index(max(cum))
    xa, xb = X(720 * kmin / N), X(720 * kmax / N)
    ctx.line(xa, Yn(r["nmin"]), xa, y1, "dE", "faint", style=DOT)
    ctx.line(xb, Yn(r["nmax"]), xb, y1, "dE", "faint", style=DOT)
    ctx.text((xa + xb) / 2, 326, f"ΔE = {ctx.val('dE')}", "dE", "c", 9.5, "ink", True)
    ctx.text(x0, 590, f"C_E = {ctx.val('Ce')} · W_ç = {ctx.val('Wc')} · J = {ctx.val('I')} · E = {ctx.val('E')}", "Ce", "l", 9.5)

    # jant kesiti (eksenel kesit)
    Rm, b, t = v["Dm"] / 2, v["b"], r["t"]
    ext = Rm + t / 2
    sc = min(230 / ext, 200 / max(b, 1e-9))
    ax = 820
    cyc = 320
    hub_r, hub_w = max(0.12 * Rm, 6), b * 1.2
    web = max(0.25 * b, 2)
    for sgn in (1, -1):
        yr0, yr1 = cyc - sgn * (Rm - t / 2) * sc, cyc - sgn * (Rm + t / 2) * sc
        ctx.rect(ax - b / 2 * sc, min(yr0, yr1), b * sc, abs(yr1 - yr0), "t", "ink", "bg2")
        yw0, yw1 = cyc - sgn * hub_r * 1.6 * sc, cyc - sgn * (Rm - t / 2) * sc
        ctx.rect(ax - web / 2 * sc, min(yw0, yw1), web * sc, abs(yw1 - yw0), "m", "line", "bg2")
        yh0, yh1 = cyc - sgn * hub_r * 0.6 * sc, cyc - sgn * hub_r * 1.6 * sc
        ctx.rect(ax - hub_w / 2 * sc, min(yh0, yh1), hub_w * sc, abs(yh1 - yh0), None, "line", "bg2")
    ctx.line(ax - 120, cyc, ax + 120, cyc, None, "center")
    ctx.dim(ax - b / 2 * sc - 30, cyc, ax - b / 2 * sc - 30, cyc - Rm * sc, f"D_m/2", None, -1, 24)
    ctx.dim(ax - b / 2 * sc, cyc - ext * sc - 18, ax + b / 2 * sc, cyc - ext * sc - 18, f"b = {_f(ctx, b)}", None, -1)
    ctx.dim(ax + b / 2 * sc + 20, cyc - (Rm - t / 2) * sc, ax + b / 2 * sc + 20, cyc - (Rm + t / 2) * sc,
            f"t = {ctx.val('t')}", "t", 1, 40)
    ctx.text(ax, cyc + ext * sc + 22, f"m_j = {ctx.val('m')} · v = {ctx.val('v')}", "v", "c", 9.5)
    ctx.text(ax, cyc + ext * sc + 42, f"σ_t = {ctx.val('sig')} · v_em = {ctx.val('vmax')}", "sig", "c", 9)
    ctx.part("Tm", x1 + 6, Y(Tm), x1 + 40, Y(Tm) + 30)
    ctx.part("Tpk", X(720 * kp / N), Y(T[kp]), X(720 * kp / N) + 60, y1 - 10)
    ctx.part("dE", (xa + xb) / 2, 326, (xa + xb) / 2 + 120, 326)
    ctx.part("I", x0 + 200, 590, x0 + 220, 565)
    ctx.part("Ce", x0 + 10, 590, x0 - 10, 565)
    ctx.part("nmax", x1, Yn(r["nmax"]), x1 + 40, Yn(r["nmax"]) - 30)
    ctx.part("nmin", x1, Yn(r["nmin"]), x1 + 40, Yn(r["nmin"]) + 30)
    ctx.part("t", ax + b / 2 * sc + 20, cyc - Rm * sc, ax + b / 2 * sc + 70, cyc - Rm * sc - 30)
    ctx.part("m", ax, cyc - Rm * sc / 2, ax + 60, cyc - Rm * sc / 2)
    ctx.part("v", ax, cyc + ext * sc + 22, ax - 60, cyc + ext * sc + 50)
    ctx.part("sig", ax, cyc + ext * sc + 42, ax + 60, cyc + ext * sc + 60)
    ctx.part("E", x0 + 330, 590, x0 + 350, 565)


# ================================================================ ISO 286
def iso286(ctx):
    v, r = ctx.v, ctx.r
    yt, yb = 80, 470
    vals = [r["ES"], r["EI"], r["es"], r["ei"], 0]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.18 + 2
    Y = linmap(lo - pad, hi + pad, yb, yt)
    ax, x1 = 150, 650
    y0 = Y(0)
    ctx.line(ax, yb, ax, yt, None, "faint")
    for t in nice(lo - pad, hi + pad, 6):
        ctx.line(ax - 4, Y(t), ax, Y(t), None, "faint")
        if abs(t) > 1e-9:
            ctx.text(ax - 8, Y(t), _f(ctx, t), None, "r", 8.5)
    ctx.text(ax - 8, yt - 16, "µm", None, "r", 9)
    ctx.line(ax - 4, y0, x1, y0, None, "ink", w=1.8)
    ctx.text(ax - 8, y0, "0", None, "r", 9, "ink", True)
    ctx.text(ax - 26, y0 - 2, f"Ø{_f(ctx, v['D'])}", None, "r", 9.5, "ink", True)
    ctx.text(ax - 26, y0 + 14, _tr(ctx, "sıfır çizgisi", "zero line"), None, "r", 8)
    hx, sx, w = 220, 350, 90
    ctx.rect(hx, Y(r["ES"]), w, Y(r["EI"]) - Y(r["ES"]), "ITH", "line", "bg2")
    hc = QPainterPath()
    hc.addRect(hx, Y(r["ES"]), w, Y(r["EI"]) - Y(r["ES"]))
    ctx.hatch(hc, "ITH", 8)
    ctx.rect(sx, Y(r["es"]), w, Y(r["ei"]) - Y(r["es"]), "ITS", "ink", "fill")
    hcode = f"{r['hL']}{int(round(v['hg']))}"
    scode = f"{r['sL']}{int(round(v['sg']))}"
    ctx.text(hx + w / 2, (Y(r["ES"]) + Y(r["EI"])) / 2, hcode, "ITH", "c", 12, "ink", True)
    ctx.text(sx + w / 2, (Y(r["es"]) + Y(r["ei"])) / 2, scode, "ITS", "c", 12, "ink", True)
    ctx.text(hx + w / 2, yt - 16, _tr(ctx, "delik", "hole"), None, "c", 9)
    ctx.text(sx + w / 2, yt - 16, _tr(ctx, "mil", "shaft"), None, "c", 9)
    for key, x, yy, al in (("ES", hx - 6, Y(r["ES"]), "r"), ("EI", hx - 6, Y(r["EI"]), "r"),
                           ("es", sx + w + 6, Y(r["es"]), "l"), ("ei", sx + w + 6, Y(r["ei"]), "l")):
        bx = hx if key in ("ES", "EI") else sx
        ctx.line(bx, yy, bx + w, yy, key, "ink")
        ctx.text(x, yy + (-9 if key in ("ES", "es") else 9), f"{key} = {_f(ctx, r[key])}", key, al, 9)
    # S_maks / S_min
    for key, ya, yb_, xd in (("Smin", r["EI"], r["es"], 520), ("Smax", r["ES"], r["ei"], 600)):
        ctx.line(hx + w, Y(ya), xd + 8, Y(ya), None, "faint", w=0.7)
        ctx.line(sx + w, Y(yb_), xd + 8, Y(yb_), None, "faint", w=0.7)
        if abs(Y(ya) - Y(yb_)) > 2:
            ctx.dim(xd, Y(ya), xd, Y(yb_), "S_min" if key == "Smin" else "S_maks", key, -1, 28)
    ctx.text(390, yb + 70, f"{r['code']} · {ctx.val('kind')}", "kind", "c", 12, "ink", True)
    ctx.text(390, yb + 94, _tr(ctx, "boşluk +, sıkılık −  ·  ", "clearance +, interference −  ·  ") + ctx.val("use"), "kind", "c", 9)
    # tablo
    tx = 760
    dot = lambda x: f"{x:.3f}".replace(".", "," if ctx.is_tr else ".")
    rows = [("", _tr(ctx, "Delik", "Hole"), _tr(ctx, "Mil", "Shaft")),
            (_tr(ctx, "sınıf", "class"), hcode, scode),
            (_tr(ctx, "üst sapma", "upper dev."), f"{_f(ctx, r['ES'])} µm", f"{_f(ctx, r['es'])} µm"),
            (_tr(ctx, "alt sapma", "lower dev."), f"{_f(ctx, r['EI'])} µm", f"{_f(ctx, r['ei'])} µm"),
            ("IT", f"{_f(ctx, r['ITH'])} µm", f"{_f(ctx, r['ITS'])} µm"),
            (_tr(ctx, "en büyük", "max."), dot(r["Dmax"]), dot(r["dmax"])),
            (_tr(ctx, "en küçük", "min."), dot(r["Dmin"]), dot(r["dmin"]))]
    for k, (a, b, c) in enumerate(rows):
        y = 110 + 28 * k
        ctx.text(tx - 50, y, a, None, "l", 9)
        ctx.text(tx + 70, y, b, "ITH" if k == 4 else None, "c", 9.5, "ink" if k == 0 else "dim", k == 0)
        ctx.text(tx + 170, y, c, "ITS" if k == 4 else None, "c", 9.5, "ink" if k == 0 else "dim", k == 0)
        if k == 0:
            ctx.line(tx - 50, y + 12, tx + 220, y + 12, None, "faint")
    y = 110 + 28 * len(rows) + 16
    lines = [("Smax", f"S_maks = {ctx.val('Smax')}"), ("Smin", f"S_min = {ctx.val('Smin')}"), ("Sm", f"S_ort = {ctx.val('Sm')}"),
             ("Sth", f"S_t = {ctx.val('Sth')}"), ("dTm", f"Δt = {ctx.val('dTm')}")]
    for k, (key, s_) in enumerate(lines):
        ctx.text(tx - 50, y + 24 * k, s_, key, "l", 9.5)
    ctx.part("ES", hx, Y(r["ES"]), hx - 40, yt + 10)
    ctx.part("EI", hx, Y(r["EI"]), hx - 40, yb - 10)
    ctx.part("es", sx + w, Y(r["es"]), sx + w + 50, yt + 10)
    ctx.part("ei", sx + w, Y(r["ei"]), sx + w + 50, yb - 10)
    ctx.part("ITH", hx + w / 2, (Y(r["ES"]) + Y(r["EI"])) / 2, hx + 20, yb + 30)
    ctx.part("ITS", sx + w / 2, (Y(r["es"]) + Y(r["ei"])) / 2, sx + 70, yb + 30)
    ctx.part("Smax", 600, (Y(r["ES"]) + Y(r["ei"])) / 2, 680, yt)
    ctx.part("Smin", 520, (Y(r["EI"]) + Y(r["es"])) / 2, 540, yb + 20)
    ctx.part("kind", 390, yb + 70, 250, yb + 82)
    ctx.part("code", 330, yb + 70, 200, yb + 60)
    ctx.part("Sm", tx - 50, y + 48, tx - 80, y + 48)
    ctx.part("Sth", tx - 50, y + 72, tx - 80, y + 72)
    ctx.part("dTm", tx - 50, y + 96, tx - 80, y + 96)


ELEM_DIAGRAMS = {
    "spring": (spring, ["c", "s1", "s2", "L1", "L2", "Lc", "Ln", "Fc", "tzul", "tk2", "sK", "buck", "fe", "SD", "w"]),
    "shaft_key": (shaft_key, ["des", "b", "h", "t1", "p", "pz", "S", "lreq", "lt", "tau", "Fu"]),
    "press_fit": (press_fit, ["Umin", "Umax", "dU", "pmax", "sA", "pzA", "Tmin", "S", "SA", "Fp", "tm"]),
    "journal_bearing": (journal_bearing, ["e", "beta", "hmin", "pmax", "So", "c", "mu", "ntr", "hlim", "Pf", "Tout", "state"]),
    "flywheel": (flywheel, ["Tm", "Tpk", "dE", "Ce", "I", "nmax", "nmin", "t", "m", "v", "sig", "E"]),
    "iso286": (iso286, ["ES", "EI", "es", "ei", "ITH", "ITS", "Smax", "Smin", "kind", "code", "Sm", "Sth", "dTm"]),
}
