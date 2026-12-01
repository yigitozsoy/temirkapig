"""2B çizimler (fracture, ballistics). Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile
numaralı parçalar); grafikler diagrams_elem.chart / nice / linmap / logmap ile.

Kırılma: çatlaklı parça (levha önden ya da yüzey çatlağında kesit, SENB, CT) + K–a ve BS 7910 FAD grafikleri,
artık dayanım (σ–a), sızıntı-kırılma öncesi (kap + σ_θ–a), Paris (da/dN–ΔK ve a–N). Balistik: yörünge (eşit ölçek),
sürüklemeli / sürüklemesiz karşılaştırma ve hız–zaman."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import ballistics as BL
from .calc import fracture as FR
from .calc.base import fmt
from .diagrams_elem import chart, linmap, logmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _pl(ctx, pts, key=None, kind="line", style=None, w=None):
    pts = [p for p in pts if p[0] == p[0] and p[1] == p[1]]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        ctx.line(x1, y1, x2, y2, key, kind, style=style, w=w)


def _clipy(pts, ytop, ybot):
    return [(x, min(max(y, ytop), ybot)) for x, y in pts]


def _num(x):
    return isinstance(x, (int, float)) and x == x and abs(x) != float("inf")


# ================================================================ çatlaklı parça çizimi
def _arrows_v(ctx, x0, x1, y, up, key, n=6, L=34):
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n
        if up:
            ctx.arrow(x, y, x, y - L, key, "ink", 9)
        else:
            ctx.arrow(x, y, x, y + L, key, "ink", 9)


def _plate(ctx, g, W, a, B, c=None, cx=250, cy=290, a2=None, keys=None):
    """Levha önden (g: 'center', 'edge', 'wide') ya da yüzey çatlağında kesit ('surf'). a2: ikinci (kritik) çatlak,
    kesikli. keys: {'W', 'a', 'B', 'sig', 'rp', 'a2'} → anahtar. Bağlantı noktaları sözlüğü döner."""
    k = keys or {}
    pts = {}
    if g == "surf":
        wpx = 400
        sc = wpx / W
        bpx = max(40.0, min(B * sc, 230))
        sb = bpx / B
        x0, y0 = cx - wpx / 2, cy - bpx / 2
        sec = QPainterPath()
        sec.addRect(QRectF(x0, y0, wpx, bpx))
        cr = QPainterPath()
        cc = c if c else a
        cr.addEllipse(QPointF(cx, y0), cc * sc, a * sb)
        ctx.path(sec, k.get("B"), "bg2", "line")
        ctx.hatch(sec.subtracted(cr), None, 12)
        half = QPainterPath()
        half.addRect(QRectF(x0, y0, wpx, bpx))
        ctx.path(cr.intersected(half), k.get("a"), "fill", "ink")
        if a2:
            el = [(cx + a2 * sc * math.cos(t), y0 + a2 * sb * math.sin(t)) for t in
                  (math.pi * i / 40 for i in range(41))]
            _pl(ctx, _clipy(el, y0, y0 + bpx), k.get("a2"), "dim", DASH)
        ctx.text(cx, y0 + bpx + 46, _tr(ctx, "çatlak düzleminde kesit, σ düzleme dik", "section in the crack plane, "
                                    "σ normal to it"), None, "c", 9)
        ctx.circle(cx, y0 + a * sb, 3, k.get("rp"), "ink", "ink")
        ctx.text(cx + 8, y0 + a * sb + 12, "A", None, "l", 9)
        ctx.circle(cx + cc * sc, y0, 3, k.get("rp"), "ink", "ink")
        ctx.text(cx + cc * sc + 6, y0 - 10, "C", None, "l", 9)
        ctx.dim(x0, y0 + bpx + 20, x0 + wpx, y0 + bpx + 20, f"W = {_f(ctx, W)}", k.get("W"), 1)
        ctx.dim(x0 - 22, y0, x0 - 22, y0 + bpx, f"B = {_f(ctx, B)}", k.get("B"), 1, 30)
        ctx.ext(cx + cc * sc + 4, y0 + a * sb, cx + cc * sc + 46, y0 + a * sb)
        ctx.dim(cx + cc * sc + 40, y0, cx + cc * sc + 40, y0 + a * sb, f"a = {_f(ctx, a)}", k.get("a"), -1, 30)
        ctx.dim(cx - cc * sc, y0 - 22, cx + cc * sc, y0 - 22, f"2c = {_f(ctx, 2 * cc)}", None, -1)
        for key, u in (("sig", (x0 + wpx - 30, y0 + 24)),):
            ctx.circle(u[0], u[1], 9, k.get(key), "ink")
            ctx.circle(u[0], u[1], 2.5, k.get(key), "ink", "ink")
            ctx.text(u[0] - 16, u[1], "σ", k.get(key), "r", 11, "ink")
        pts.update(W=(cx + 120, y0 + bpx + 20), B=(x0 - 22, cy), a=(cx, y0 + a * sb * 0.6),
                   sig=(x0 + wpx - 30, y0 + 24), rp=(cx, y0 + a * sb), tip=(cx, y0 + a * sb))
        if a2:
            pts["a2"] = (cx - a2 * sc * 0.7, y0 + a2 * sb * 0.7)
        return pts
    wpx, hpx = 300, 330
    sc = wpx / W
    x0, y0 = cx - wpx / 2, cy - hpx / 2
    ctx.rect(x0, y0, wpx, hpx, k.get("W"), "line", "fill")
    gap = 3
    if g == "center":
        xa, xb = cx - a * sc, cx + a * sc
        tips = [xa, xb]
    else:
        xa, xb = x0, x0 + a * sc
        tips = [xb]
    ctx.rect(xa, cy - gap, xb - xa, 2 * gap, k.get("a"), "ink", "bg")
    if a2:
        if g == "center":
            ctx.line(cx - a2 * sc, cy + 9, cx + a2 * sc, cy + 9, k.get("a2"), "dim", style=DASH)
        else:
            ctx.line(x0, cy + 9, x0 + min(a2 * sc, wpx), cy + 9, k.get("a2"), "dim", style=DASH)
    for t in tips:
        ctx.circle(t, cy, 7, k.get("rp"), "line", None)
    _arrows_v(ctx, x0 + 6, x0 + wpx - 6, y0 - 4, True, k.get("sig"))
    _arrows_v(ctx, x0 + 6, x0 + wpx - 6, y0 + hpx + 4, False, k.get("sig"))
    ctx.text(x0 + wpx + 14, y0 - 30, "σ", k.get("sig"), "l", 12, "ink")
    ctx.text(x0 + wpx + 14, y0 + hpx + 30, "σ", k.get("sig"), "l", 12, "ink")
    if g == "wide":
        for yy in (y0 + 20, y0 + hpx - 20):
            ctx.line(x0 + wpx - 10, yy - 12, x0 + wpx + 10, yy + 12, None, "line")
        ctx.text(x0 + wpx - 6, cy + 70, _tr(ctx, "geniş levha", "wide plate"), None, "r", 9)
    else:
        ctx.dim(x0, y0 + hpx + 52, x0 + wpx, y0 + hpx + 52, f"W = {_f(ctx, W)}", k.get("W"), 1)
    if g == "center":
        ctx.dim(xa, cy - 28, xb, cy - 28, f"2a = {_f(ctx, 2 * a)}", k.get("a"), -1)
    else:
        ctx.dim(xa, cy - 28, xb, cy - 28, f"a = {_f(ctx, a)}", k.get("a"), -1)
    if B:
        sx = x0 + wpx + 50
        bp = max(10.0, min(B * sc, 60))
        ctx.rect(sx, y0, bp, hpx, k.get("B"), "line", "bg2")
        ctx.line(sx - 6, cy, sx + bp + 6, cy, None, "center")
        ctx.dim(sx, y0 - 16, sx + bp, y0 - 16, f"B = {_f(ctx, B)}", k.get("B"), -1)
        pts["B"] = (sx + bp / 2, y0 + 60)
    pts.update(W=(cx + 80, y0 + hpx + 52), a=((xa + xb) / 2, cy), sig=(x0 + wpx * 0.7, y0 - 24),
               rp=(tips[-1], cy), tip=(tips[-1], cy))
    if a2:
        pts["a2"] = (x0 + min(a2 * sc, wpx) * (0.9 if g != "center" else 0) + (cx + a2 * sc * 0.9 if g == "center" else 0)
                     - (0 if g != "center" else 0), cy + 9) if g != "center" else (cx + a2 * sc * 0.9, cy + 9)
    return pts


def _senb(ctx, W, a, B, cx=255, cy=330, keys=None):
    k = keys or {}
    L = 4.4 * W
    sc = 430 / L
    h = W * sc
    x0, x1 = cx - L / 2 * sc, cx + L / 2 * sc
    yt, yb = cy - h / 2, cy + h / 2
    ctx.rect(x0, yt, x1 - x0, h, k.get("W"), "line", "fill")
    ctx.rect(cx - 2.5, yb - a * sc, 5, a * sc, k.get("a"), "ink", "bg")
    ctx.circle(cx, yb - a * sc, 7, k.get("rp"), "line", None)
    for xs in (cx - 2 * W * sc, cx + 2 * W * sc):
        ctx.circle(xs, yb + 9, 9, None, "line", "bg2")
        ctx.poly([(xs, yb + 18), (xs - 16, yb + 42), (xs + 16, yb + 42)], None, "line", True, fill="fill")
    ctx.circle(cx, yt - 9, 9, k.get("F"), "line", "bg2")
    ctx.arrow(cx, yt - 80, cx, yt - 20, k.get("F"), "ink", 12, 2)
    ctx.text(cx + 12, yt - 70, f"P = {ctx.val('F')}", k.get("F"), "l", 10)
    ctx.dim(cx - 2 * W * sc, yb + 70, cx + 2 * W * sc, yb + 70, "S = 4W", None, 1)
    ctx.dim(x1 + 24, yt, x1 + 24, yb, f"W = {_f(ctx, W)}", k.get("W"), -1, 34)
    ctx.ext(cx + 4, yb - a * sc, cx + 50, yb - a * sc)
    ctx.dim(cx + 44, yb, cx + 44, yb - a * sc, f"a = {_f(ctx, a)}", k.get("a"), 1, 28)
    ctx.text(cx, yb + 108, f"B = {_f(ctx, B)}", k.get("B"), "c", 10)
    return {"W": (x1 + 24, cy), "a": (cx, yb - a * sc / 2), "B": (cx - 30, yb + 108), "F": (cx, yt - 50),
            "rp": (cx, yb - a * sc), "tip": (cx, yb - a * sc)}


def _ct(ctx, W, a, B, cx=255, cy=320, keys=None):
    k = keys or {}
    sc = 330 / (1.25 * W)
    xl = cx - 0.625 * W * sc                    # sol kenar (x = −0,25W)
    xL = xl + 0.25 * W * sc                     # yük çizgisi (x = 0)
    yt, yb = cy - 0.6 * W * sc, cy + 0.6 * W * sc
    ctx.rect(xl, yt, 1.25 * W * sc, 1.2 * W * sc, k.get("W"), "line", "fill")
    ctx.rect(xl, cy - 3, (0.25 * W + a) * sc, 6, k.get("a"), "ink", "bg")
    ctx.circle(xL + a * sc, cy, 7, k.get("rp"), "line", None)
    for s in (-1, 1):
        yh = cy + s * 0.275 * W * sc
        ctx.circle(xL, yh, 0.125 * W * sc, None, "line", "bg")
        ctx.circle(xL, yh, 0.1 * W * sc, k.get("F"), "ink", "bg2")
        ctx.arrow(xL, yh - s * 0.1 * W * sc, xL, yh + s * (0.1 * W * sc + 70) * -1 * -1 if False else
                  yt - 60 if s < 0 else yb + 60, k.get("F"), "ink", 12, 2)
    ctx.text(xL + 12, yt - 50, f"P = {ctx.val('F')}", k.get("F"), "l", 10)
    ctx.text(xL + 12, yb + 50, "P", k.get("F"), "l", 10)
    ctx.line(xL, yt - 8, xL, yb + 8, None, "center")
    xr = xl + 1.25 * W * sc
    ctx.ext(xL, yb, xL, yb + 40)
    ctx.ext(xr, yb, xr, yb + 40)
    ctx.dim(xL, yb + 32, xr, yb + 32, f"W = {_f(ctx, W)}", k.get("W"), 1)
    ctx.dim(xL, cy + 24, xL + a * sc, cy + 24, f"a = {_f(ctx, a)}", k.get("a"), 1)
    ctx.text(xr - 4, yt - 14, f"B = {_f(ctx, B)}", k.get("B"), "r", 10)
    return {"W": ((xL + xr) / 2, yb + 32), "a": (xL + a * sc / 2, cy), "B": (xr - 30, yt - 14), "F": (xL, yt - 30),
            "rp": (xL + a * sc, cy), "tip": (xL + a * sc, cy)}


# ================================================================ 1. K_I
def sif(ctx):
    v, r = ctx.v, ctx.r
    g = r["geom"]
    W, B, a = v["W"], v["B"], v["a"]
    keys = {"W": "W", "a": "a", "B": "B", "sig": "F", "rp": "rp", "F": "F"}
    if g == 3:
        p = _senb(ctx, W, a, B, keys=keys)
    elif g == 4:
        p = _ct(ctx, W, a, B, keys=keys)
    elif g == 5:
        p = _plate(ctx, "surf", W, a, B, v["c"], keys=keys)
        p["F"] = p["sig"]
    else:
        p = _plate(ctx, "center" if g == 1 else "edge", W, a, B, keys=keys)
        p["F"] = p["sig"]
    title = dict(FR.SIF_GEOMS)[g]
    ctx.text(255, 40, _tr(ctx, *title), None, "c", 10.5, "ink", True)
    tx, ty = p["tip"]
    if g == 3:
        ctx.text(tx - 14, ty - 16, f"2r_y = {ctx.val('rp')}", "rp", "r", 9)
    else:
        ctx.text(tx + 12, ty + 22, f"2r_y = {ctx.val('rp')}", "rp", "l", 9)
    ctx.part("W", *p["W"], p["W"][0] + 40, p["W"][1] + 30)
    ctx.part("B", *p["B"], p["B"][0] + 40, p["B"][1] - 30)
    ctx.part("a", *p["a"], p["a"][0] - 60, p["a"][1] - 60)
    ctx.part("F", *p["F"], p["F"][0] + 50, p["F"][1] - 20)
    ctx.part("rp", tx, ty, tx + 50, ty + 50)

    # K–a
    x0, y0, x1, y1 = 600, 260, 960, 70
    if g == 1:
        amax = 0.44 * W
    elif g == 4:
        amax = 0.85 * W
    elif g == 5:
        amax = min(0.78 * B, v["c"])
    else:
        amax = 0.85 * W
    a_lo = 0.2 * W if g == 4 else 0.0
    xs = [a_lo + (amax - a_lo) * i / 80 for i in range(1, 81)]
    pts = []
    for x in xs:
        try:
            pts.append((x, FR._sif(dict(v, a=x))["KI"]))
        except Exception:      # noqa: BLE001
            pass
    kic = r["KIC"]
    kmax = min(max([k for _x, k in pts] + [kic]) * 1.1, 2.4 * max(kic, r["KI"]))
    X, Y = linmap(0, amax, x0, x1), linmap(0, kmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, amax), nice(0, kmax, 4), "a [mm]", "K_I [MPa√m]")
    _pl(ctx, _clipy([(X(x), Y(k)) for x, k in pts], y1, y0), "KI", "ink")
    ctx.line(x0, Y(kic), x1, Y(kic), "KIC", "dim", style=DASH)
    ctx.text(x1 - 4, Y(kic) - 10, f"K_IC = {ctx.val('KIC')}", "KIC", "r", 9)
    ctx.circle(X(a), Y(r["KI"]), 5, "KI", "ink", "ink")
    right = X(a) > x1 - 130
    ctx.text(X(a) + (-10 if right else 10), Y(r["KI"]) + 14, f"K_I = {ctx.val('KI')}", "KI", "r" if right else "l", 9.5)
    ctx.part("KI", X(a), Y(r["KI"]), X(a) - 30, Y(r["KI"]) - 40)
    ctx.part("KIC", X(amax * 0.3), Y(kic), X(amax * 0.3) - 20, Y(kic) - 30)

    # FAD
    fx0, fy0, fx1, fy1 = 600, 540, 960, 340
    lrm = 1.2
    Xf, Yf = linmap(0, lrm, fx0, fx1), linmap(0, 1.2, fy0, fy1)
    chart(ctx, fx0, fy0, fx1, fy1, Xf, Yf, nice(0, lrm, 6), nice(0, 1.2, 4), "L_r", "K_r", 2, 2)
    curve = [(Xf(t), Yf(FR.fad(t))) for t in (i / 60 for i in range(61))]
    _pl(ctx, curve, "FL", "ink")
    ctx.line(Xf(1), fy0, Xf(1), Yf(FR.fad(1)), "FL", "ink")
    kr, lr = r["Kr"], r["Lr"]
    px, py = Xf(min(lr, lrm)), Yf(min(kr, 1.2))
    ctx.line(fx0, fy0, Xf(min(lr * r["FL"], lrm)), Yf(min(kr * r["FL"], 1.2)), "FL", "faint", style=DASH)
    ctx.circle(px, py, 5, "Kr", "ink", "ink")
    ctx.text(px + 10, py - 10, f"({_f(ctx, lr, 3)}; {_f(ctx, kr, 3)})", "Kr", "l", 9)
    ctx.text(fx0 + 8, fy1 + 14, _tr(ctx, "BS 7910 Seçenek 1", "BS 7910 Option 1"), None, "l", 9)
    ctx.line(px, fy0, px, py, "Lr", "faint", style=DOT)
    ctx.line(fx0, py, px, py, "Kr", "faint", style=DOT)
    ctx.part("Kr", fx0, py, fx0 - 30, py - 20)
    ctx.part("Lr", px, fy0, px + 20, fy0 + 30)
    ctx.part("FL", Xf(0.6), Yf(FR.fad(0.6)), Xf(0.6) + 40, Yf(FR.fad(0.6)) - 40)
    rows = [("Y", f"Y = {ctx.val('Y')}"), ("SF", f"S_K = K_IC / K_I = {ctx.val('SF')}"),
            ("Bmin", f"B_min = {ctx.val('Bmin')}"), ("FL", f"F_L = {ctx.val('FL')}")]
    for i, (key, s) in enumerate(rows):
        x = 60 + 230 * (i % 2)
        y = 568 + 22 * (i // 2)
        ctx.text(x, y, s, key, "l", 9.5)
        if key != "FL":
            ctx.part(key, x, y, x - 14, y - 14)


# ================================================================ 2. kritik çatlak
_CG = {1: "center", 2: "edge", 3: "wide", 4: "surf"}


def crit_crack(ctx):
    v, r = ctx.v, ctx.r
    g = r["geom"]
    W, B, a = v["W"], v["B"], v["a"]
    keys = {"W": "W", "a": "a", "sig": "sig", "rp": "KI", "a2": "ac"}
    Wd = W if g != 3 else max(6 * r["ac"], 3 * a)
    p = _plate(ctx, _CG[g], Wd, a, B if g == 4 else None, a, a2=min(r["ac"], 0.48 * Wd if g == 1 else 0.98 * Wd),
               keys=keys)
    ctx.text(255, 40, _tr(ctx, *dict(FR.CRIT_GEOMS)[g]), None, "c", 10.5, "ink", True)
    ctx.text(255, 62, _tr(ctx, "kesikli: kritik çatlak a_c", "dashed: critical crack a_c"), None, "c", 9)
    ctx.part("W", *p["W"], p["W"][0] + 40, p["W"][1] + 26)
    ctx.part("a", *p["a"], p["a"][0] - 50, p["a"][1] - 60)
    ctx.part("sig", *p["sig"], p["sig"][0] + 40, p["sig"][1] - 20)
    ctx.part("KI", *p["tip"], p["tip"][0] + 40, p["tip"][1] + 50)
    a2 = p.get("a2", p["tip"])
    ctx.part("ac", *a2, a2[0] + 30, a2[1] + 60)

    # artık dayanım
    x0, y0, x1, y1 = 590, 470, 960, 80
    amax = min(r["amax"], max(2.2 * r["ac"], 3 * a))
    xs = [amax * i / 120 for i in range(1, 121)]
    re = r["Re"]
    smax = 1.15 * re
    X, Y = linmap(0, amax, x0, x1), linmap(0, smax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, amax), nice(0, smax, 5), "a [mm]", "σ [MPa]")
    sk = v["SK"]
    lef, col, allow = [], [], []
    for x in xs:
        k1 = FR.crack_k(g, x, W, B)
        if k1:
            lef.append((X(x), Y(r["KIC"] / k1)))
            allow.append((X(x), Y(r["KIC"] / k1 / sk)))
        col.append((X(x), Y(FR.collapse_stress(g, x, W, B, re))))
    _pl(ctx, _clipy(lef, y1, y0), "scf", "ink")
    _pl(ctx, _clipy(allow, y1, y0), "aal", "dim", DASH)
    _pl(ctx, _clipy(col, y1, y0), "scol", "dim")
    ys = Y(v["sig"])
    ctx.line(x0, ys, x1, ys, "sig", "line", style=DASH)
    ctx.text(x1 - 4, ys - 10, f"σ = {_f(ctx, v['sig'])} MPa", "sig", "r", 9)
    ctx.line(X(a), y0, X(a), Y(min(r["sc"], smax)), "a", "faint", style=DOT)
    ctx.circle(X(a), Y(min(r["sc"], smax)), 5, "sc", "ink", "ink")
    ctx.text(X(a) + 8, Y(min(r["sc"], smax)) - 12, f"σ_R = {ctx.val('sc')}", "sc", "l", 9)
    for key, val, lab in (("ac", r["ac"], "a_c"), ("aal", r["aal"], "a_em")):
        if val <= amax:
            ctx.line(X(val), y0, X(val), ys, key, "dim", style=DOT)
            ctx.circle(X(val), ys, 4, key, "ink", "ink")
            right = X(val) > x1 - 90
            ctx.text(X(val) + (-4 if right else 4), y0 - 12 - (14 if key == "aal" else 0), f"{lab} = {_f(ctx, val)}", key,
                     "r" if right else "l", 9)
    lx = X(amax * 0.16)
    ctx.text(x1 - 6, Y(FR.collapse_stress(g, amax * 0.8, W, B, re)) - 10, _tr(ctx, "net kesit akması", "net-section "
             "yield"), "scol", "r", 9)
    k1 = FR.crack_k(g, amax * 0.16, W, B) or 1
    ctx.text(lx + 8, max(Y(min(r["KIC"] / k1, smax)), y1 + 10), "K_I = K_IC", "scf", "l", 9)
    ctx.part("scf", lx, Y(min(r["KIC"] / k1, smax)), lx + 40, Y(min(r["KIC"] / k1, smax)) - 30)
    ctx.part("scol", X(amax * 0.5), Y(FR.collapse_stress(g, amax * 0.5, W, B, re)), X(amax * 0.5) + 20,
             Y(FR.collapse_stress(g, amax * 0.5, W, B, re)) - 30)
    ctx.part("sc", X(a), Y(min(r["sc"], smax)), X(a) + 40, Y(min(r["sc"], smax)) - 40)
    xa = X(min(r["aal"], amax))
    ctx.part("aal", xa, ys, xa - 30, ys + 40)
    rows = [("Y", f"Y = {ctx.val('Y')}"), ("SF", f"S_K = {ctx.val('SF')}"), ("ratio", f"a_c / a = {ctx.val('ratio')}")]
    for i, (key, s) in enumerate(rows):
        ctx.text(600 + 125 * i, 540, s, key, "l", 9.5)
        ctx.part(key, 600 + 125 * i, 540, 590 + 125 * i, 520)
    ctx.text(600, 566, f"{_tr(ctx, 'kontrol eden', 'governing')}: {ctx.val('mode')}", None, "l", 9.5)


# ================================================================ 3. sızıntı-kırılma öncesi
def lbb(ctx):
    v, r = ctx.v, ctx.r
    D, t = v["D"], v["t"]
    # kap yan görünüşü
    cx, cy = 250, 250
    L, Hh = 380, 170
    tp = max(4.0, min(t / D * Hh, 24))
    x0, x1 = cx - L / 2, cx + L / 2
    body = QPainterPath()
    body.addRoundedRect(QRectF(x0 - 50, cy - Hh / 2, L + 100, Hh), 70, Hh / 2)
    ctx.path(body, "D", "fill", "line")
    ctx.line(x0 - 60, cy, x1 + 60, cy, None, "center")
    sc = Hh / D
    lc = min(2 * r["ac"] * sc, L)
    lt = max(2 * t * sc, 4)
    ctx.rect(cx - lc / 2, cy - 22, lc, 10, "Lc", "dim", None)
    ctx.rect(cx - lt / 2, cy - 21, lt, 8, "t", "ink", "ink")
    ctx.dim(cx - lc / 2, cy - 44, cx + lc / 2, cy - 44, f"2a_c = {ctx.val('Lc')}", "Lc", -1)
    ctx.text(cx, cy + 14, _tr(ctx, "eksenel boydan boya çatlak 2c = 2t", "axial through crack 2c = 2t"), "t", "c", 9)
    ctx.dim(x1 + 80, cy - Hh / 2, x1 + 80, cy + Hh / 2, f"D_i = {_f(ctx, D)}", "D", -1, 36)
    ctx.text(cx, cy + 50, f"p = {_f(ctx, v['p'])} bar", "p", "c", 10)
    ctx.part("D", x1 + 80, cy, x1 + 120, cy + 60)
    ctx.part("Lc", cx + lc / 2, cy - 17, cx + lc / 2 + 30, cy - 70)
    ctx.part("p", cx - 40, cy + 50, cx - 100, cy + 70)
    # kesit
    kx, ky, R = 250, 485, 80
    tr = max(5.0, min(t / D * 2 * R, 30))
    ring = QPainterPath()
    ring.addEllipse(QPointF(kx, ky), R + tr, R + tr)
    inner = QPainterPath()
    inner.addEllipse(QPointF(kx, ky), R, R)
    ctx.path(ring.subtracted(inner), "t", "bg2", "line")
    ctx.hatch(ring.subtracted(inner), None, 8)
    for k in range(8):
        ang = math.pi * 2 * k / 8 + 0.3
        ctx.arrow(kx + 0.35 * R * math.cos(ang), ky + 0.35 * R * math.sin(ang), kx + 0.85 * R * math.cos(ang),
                  ky + 0.85 * R * math.sin(ang), "p", "dim", 8)
    ctx.line(kx, ky - R - tr - 3, kx, ky - R + 3, "t", "ink", w=2.5)
    ctx.arrow(kx - R - tr - 20, ky - 20, kx - R - tr - 20, ky + 20, "sh", "ink", 9)
    ctx.arrow(kx + R + tr + 20, ky + 20, kx + R + tr + 20, ky - 20, "sh", "ink", 9)
    ctx.text(kx + R + tr + 32, ky, f"σ_θ = {ctx.val('sh')}", "sh", "l", 9.5)
    ctx.line(kx + 4, ky - R - tr / 2, kx + 60, ky - R - tr - 20, "t", "faint")
    ctx.text(kx + 64, ky - R - tr - 22, f"t = {_f(ctx, t)}", "t", "l", 9.5)
    ctx.part("t", kx, ky - R - tr / 2, kx - 70, ky - R - 40)
    ctx.part("sh", kx + R + tr + 20, ky, kx + R + tr + 60, ky + 40)

    # σ_θ – a
    gx0, gy0, gx1, gy1 = 600, 470, 960, 80
    Rm, sfl, kic = (D + t) / 2, r["sflow"], r["KIC"]
    amax = max(2.2 * r["ac"], 4 * t)
    smax = 1.1 * sfl
    X, Y = linmap(0, amax, gx0, gx1), linmap(0, smax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, amax), nice(0, smax, 5), "a [mm]", "σ_θ [MPa]")
    xs = [amax * i / 120 for i in range(1, 121)]
    fr = [(X(x), Y(kic / (FR.folias(x, Rm, t) * math.sqrt(math.pi * x / 1000)))) for x in xs]
    co = [(X(x), Y(sfl / FR.folias(x, Rm, t))) for x in xs]
    _pl(ctx, _clipy(fr, gy1, gy0), "Kt", "ink")
    _pl(ctx, _clipy(co, gy1, gy0), "sflow", "dim")
    ys = Y(r["sh"])
    ctx.line(gx0, ys, gx1, ys, "sh", "line", style=DASH)
    ctx.text(gx1 - 4, ys - 10, f"σ_θ = {ctx.val('sh')}", "sh", "r", 9)
    ctx.line(X(t), gy0, X(t), gy1, "n", "dim", style=DOT)
    ctx.text(X(t) + 4, gy1 + 12, "a = t", "n", "l", 9)
    ctx.line(X(r["ac"]), gy0, X(r["ac"]), ys, "ac", "dim", style=DOT)
    ctx.circle(X(r["ac"]), ys, 5, "ac", "ink", "ink")
    ctx.text(X(r["ac"]) + 6, gy0 - 12, f"a_c = {ctx.val('ac')}", "ac", "l", 9)
    xf = amax * 0.25
    yfr = Y(min(kic / (FR.folias(xf, Rm, t) * math.sqrt(math.pi * xf / 1000)), smax))
    ctx.text(X(xf) + 6, yfr - 10, _tr(ctx, "kırılma (K_IC)", "fracture (K_IC)"), "Kt", "l", 9)
    ctx.text(X(amax * 0.85), Y(sfl / FR.folias(amax * 0.85, Rm, t)) - 12, "σ_f / M", "sflow", "c", 9)
    ctx.part("Kt", X(xf), yfr, X(xf) + 40, yfr - 40)
    ctx.part("sflow", X(amax * 0.7), Y(sfl / FR.folias(amax * 0.7, Rm, t)), X(amax * 0.7) + 20,
             Y(sfl / FR.folias(amax * 0.7, Rm, t)) - 40)
    ctx.part("ac", X(r["ac"]), ys, X(r["ac"]) + 30, ys + 40)
    ctx.part("n", X(t), gy1 + 40, X(t) + 30, gy1 + 60)
    rows = [("Mt", f"M(a = t) = {ctx.val('Mt')}"), ("n", f"a_c / t = {ctx.val('n')}"),
            ("pc", f"p_c = {ctx.val('pc')}")]
    for i, (key, s) in enumerate(rows):
        ctx.text(600 + 125 * i, 538, s, key, "l", 9.5)
        if key != "n":
            ctx.part(key, 600 + 125 * i, 538, 590 + 125 * i, 518)
    ctx.text(600, 566, ctx.val("verdict"), "n", "l", 9.5)


# ================================================================ 4. Paris
def paris(ctx):
    v, r = ctx.v, ctx.r
    g = r["geom"]
    W, B, a0, ac = v["W"], v["B"], v["a0"], r["ac"]
    keys = {"W": None, "a": "a0", "sig": "smax", "rp": "dK0", "a2": "ac"}
    Wd = W if g != 3 else max(1.6 * ac, 4 * a0)
    # küçük levha (ölçekli çizim fonksiyonunu ölçekleyerek)
    p = ctx.p
    p.save()
    p.translate(150, 155)
    p.scale(0.42, 0.42)
    p.translate(-250, -290)
    pts = _plate(ctx, _CG[g], Wd, a0, B if g == 4 else None, a0, a2=min(ac, 0.48 * Wd if g == 1 else 0.98 * Wd), keys=keys)
    p.restore()

    def tp(q):
        return 150 + (q[0] - 250) * 0.42, 155 + (q[1] - 290) * 0.42
    ctx.part("a0", *tp(pts["a"]), tp(pts["a"])[0] - 40, tp(pts["a"])[1] - 40)
    ctx.part("smax", *tp(pts["sig"]), tp(pts["sig"])[0] + 40, tp(pts["sig"])[1] - 10)
    ctx.text(320, 70, _tr(ctx, *dict(FR.CRIT_GEOMS)[g]), None, "l", 9.5, "ink", True)
    ctx.text(320, 92, f"σ_max = {_f(ctx, v['smax'])} MPa,  R = {_f(ctx, v['R'], 3)}", "smax", "l", 9.5)
    ctx.text(320, 114, f"a₀ = {_f(ctx, a0)} mm → a_c = {ctx.val('ac')}", "ac", "l", 9.5)
    ctx.text(320, 136, f"C = {ctx.val('C')},  m = {ctx.val('m')}", "C", "l", 9.5)
    ctx.part("C", 320, 136, 300, 150)

    # da/dN – ΔK
    x0, y0, x1, y1 = 90, 560, 450, 300
    C, m, th = r["C"] * 1e-12, r["m"], r["dKth"]
    R = v["R"]
    kc = r["KIC"] * (1 - max(R, 0)) if R >= 0 else r["KIC"]
    k_lo, k_hi = max(min(th, r["dK0"]) * 0.5, 0.5), max(kc * 1.6, r["dK0"] * 3)
    dk = lambda K: K if R < 0 else K  # noqa: E731
    walker = FR.paris_law(v)[3]
    rate = lambda K: C * (K / (1 - R) ** (1 - v["wk"]) if (walker and R >= 0) else K) ** m * 1000  # noqa: E731
    r_lo, r_hi = rate(k_lo) / 3, rate(k_hi) * 3
    lx, ly = logmap(k_lo, k_hi, x0, x1), logmap(r_lo, r_hi, y0, y1)
    _logchart(ctx, x0, y0, x1, y1, lx, ly, k_lo, k_hi, r_lo, r_hi, "ΔK [MPa√m]", "da/dN [mm/" +
              _tr(ctx, "çevrim]", "cycle]"))
    ks = [k_lo * (k_hi / k_lo) ** (i / 60) for i in range(61)]
    _pl(ctx, [(lx(K), ly(rate(dk(K)))) for K in ks if K >= th], "C", "faint", DASH)
    seg = [K for K in ks if r["dK0"] <= K <= kc] or [r["dK0"]]
    _pl(ctx, [(lx(K), ly(rate(K))) for K in [r["dK0"]] + seg + [kc]], "dadN0", "ink", w=2.2)
    ctx.line(lx(th), y0, lx(th), y1, "dKth", "dim", style=DOT)
    ctx.text(lx(th) + 4, y1 + 12, f"ΔK_eş = {ctx.val('dKth')}", "dKth", "l", 9)
    ctx.line(lx(kc), y0, lx(kc), y1, "KIC", "dim", style=DASH)
    ctx.text(lx(kc) - 4, y1 + 28, "(1 − R)·K_IC", "KIC", "r", 9)
    ctx.circle(lx(r["dK0"]), ly(rate(r["dK0"])), 5, "dK0", "ink", "ink")
    ctx.text(lx(r["dK0"]) + 8, ly(rate(r["dK0"])) + 14, f"ΔK₀ = {ctx.val('dK0')}", "dK0", "l", 9)
    ctx.part("dKth", lx(th), (y0 + y1) / 2, lx(th) - 30, (y0 + y1) / 2 + 30)
    ctx.part("KIC", lx(kc), y1 + 40, lx(kc) + 30, y1 + 60)
    ctx.part("dK0", lx(r["dK0"]), ly(rate(r["dK0"])), lx(r["dK0"]) - 30, ly(rate(r["dK0"])) - 40)
    mid = seg[len(seg) // 2]
    ctx.part("dadN0", lx(mid), ly(rate(mid)), lx(mid) + 30, ly(rate(mid)) - 40)

    # a – N
    gx0, gy0, gx1, gy1 = 560, 520, 960, 80
    curve = r["curve"]
    N = r["N"]
    X, Y = linmap(0, N * 1.08, gx0, gx1), linmap(0, ac * 1.12, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, N * 1.08, 4), nice(0, ac * 1.12, 5), _tr(ctx, "N [çevrim]",
          "N [cycles]"), "a [mm]")
    _pl(ctx, [(X(n), Y(x)) for n, x in curve], "Nf", "ink", w=2.0)
    ctx.line(gx0, Y(ac), gx1, Y(ac), "ac", "dim", style=DASH)
    ctx.text(gx0 + 6, Y(ac) - 10, f"a_c = {ctx.val('ac')}", "ac", "l", 9)
    ctx.line(gx0, Y(a0), X(N * 0.15), Y(a0), "a0", "dim", style=DOT)
    ctx.line(X(N), gy0, X(N), Y(ac), "Nf", "dim", style=DOT)
    ctx.text(X(N) - 4, gy0 - 12, f"N_f = {ctx.val('Nf')}", "Nf", "r", 9)
    # muayene noktaları: her N_m'de
    Ni = N / 2
    k = 1
    while k * Ni < N * 0.999:
        nk = k * Ni
        ak = next((x for n, x in curve if n >= nk), ac)
        ctx.line(X(nk), gy0, X(nk), Y(ak), "Ni", "faint", style=DASH)
        ctx.circle(X(nk), Y(ak), 4, "Ni", "ink", "bg")
        k += 1
    ctx.text(X(Ni) + 6, gy0 - 28, f"N_m = {ctx.val('Ni')}", "Ni", "l", 9)
    ctx.text(X(Ni) + 6, gy0 - 44, f"t_m = {ctx.val('days')}", "days", "l", 9)
    if not r["grows"]:
        ctx.text((gx0 + gx1) / 2, (gy0 + gy1) / 2, _tr(ctx, "ΔK₀ < ΔK_eş: çatlak ilerlemez", "ΔK₀ < ΔK_th: no growth"),
                 "Nf", "c", 11, "ink", True)
    ac_n = next((n for n, x in curve if x >= ac * 0.6), N * 0.8)
    ctx.part("Nf", X(ac_n), Y(ac * 0.6), X(ac_n) - 50, Y(ac * 0.6) - 30)
    ctx.part("ac", X(N * 0.3), Y(ac), X(N * 0.3) + 20, Y(ac) - 30)
    a_ni = next((x for n, x in curve if n >= Ni), ac)
    ctx.part("Ni", X(Ni), Y(a_ni), X(Ni) - 50, Y(a_ni) - 50)
    ctx.part("days", X(Ni) + 6, gy0 - 44, X(Ni) + 60, gy0 - 80)


def _logchart(ctx, x0, y0, x1, y1, X, Y, xa, xb, ya, yb, xl, yl):
    for lo, hi, M, horiz in ((xa, xb, X, False), (ya, yb, Y, True)):
        e0, e1 = math.floor(math.log10(lo)), math.ceil(math.log10(hi))
        for e in range(e0, e1 + 1):
            for mlt in (1, 2, 5):
                val = mlt * 10 ** e
                if not lo <= val <= hi:
                    continue
                q = M(val)
                if horiz:
                    ctx.line(x0, q, x1, q, None, "faint", w=0.5 if mlt == 1 else 0.3)
                    if mlt == 1:
                        sup = str(e).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
                        ctx.text(x0 - 6, q, f"10{sup}" if not -2 <= e <= 3 else fmt(val, ctx.is_tr), None, "r", 8.5)
                else:
                    ctx.line(q, y0, q, y1, None, "faint", w=0.5 if mlt == 1 else 0.3)
                    ctx.text(q, y0 + 14, fmt(val, ctx.is_tr), None, "c", 8.5)
    ctx.rect(x0, y1, x1 - x0, y0 - y1, None, "faint", None)
    ctx.text((x0 + x1) / 2, y0 + 32, xl, None, "c", 9.5)
    ctx.text(x0, y1 - 14, yl, None, "l", 9.5)


# ================================================================ 5. atış (sürüklemesiz)
def projectile(ctx):
    v, r = ctx.v, ctx.r
    v0, th, h0, g = v["v0"], v["ang"], v["h0"], v["g"]
    xt, yt = v["xt"], v["yt"]
    xmax = max(r["R"], xt, r["Rmax"]) * 1.06
    ymax = max(r["H"], yt, h0 + v0 * v0 / (2 * g)) * 1.08 + 1e-9
    ymin = min(0.0, yt) * 1.1
    gx0, gx1, gy0, gy1 = 90, 950, 520, 90
    sc = min((gx1 - gx0) / xmax, (gy0 - gy1) / (ymax - ymin))
    X = lambda x: gx0 + x * sc  # noqa: E731
    Y = lambda y: gy0 + ymin * sc - y * sc  # noqa: E731
    yg = Y(0)
    # zemin + eksen bölmeleri
    ctx.line(gx0 - 20, yg, gx0 + xmax * sc, yg, None, "line")
    gp = QPainterPath()
    gp.addRect(QRectF(gx0 - 20, yg, xmax * sc + 20, 8))
    ctx.hatch(gp, None, 9)
    for t in nice(0, xmax, 8):
        ctx.line(X(t), yg, X(t), yg + 5, None, "faint")
        ctx.text(X(t), yg + 20, _f(ctx, t), None, "c", 8.5)
    ctx.text(gx0 + xmax * sc, yg + 38, "x [m]", None, "r", 9)
    for t in nice(ymin, ymax, 5):
        ctx.line(gx0 - 5, Y(t), gx0, Y(t), None, "faint")
        ctx.text(gx0 - 8, Y(t), _f(ctx, t), None, "r", 8.5)
    ctx.line(gx0, Y(ymin), gx0, Y(ymax), None, "faint")
    ctx.text(gx0 + 6, Y(ymax) - 8, "y [m]", None, "l", 9)
    # emniyet zarfı (bütün açılar için erişilebilir bölge)
    env = []
    for i in range(121):
        x = xmax * i / 120
        y = h0 + v0 * v0 / (2 * g) - g * x * x / (2 * v0 * v0)
        if y < ymin:
            break
        env.append((X(x), Y(y)))
    _pl(ctx, env, "Rmax", "faint", DOT)
    ctx.line(X(r["Rmax"]), yg - 6, X(r["Rmax"]), yg + 6, "Rmax", "dim")


    def path(ang, n=100, tmax=None):
        a = math.radians(ang)
        vx, vy = v0 * math.cos(a), v0 * math.sin(a)
        T = tmax if tmax is not None else (vy + math.sqrt(vy * vy + 2 * g * h0)) / g
        return [(X(vx * t), Y(h0 + vy * t - g * t * t / 2)) for t in (T * k / n for k in range(n + 1))]
    if r["reach"]:
        for key, style in (("th1", DASH), ("th2", DOT)):
            ang = r[key]
            T = xt / (v0 * math.cos(math.radians(ang)))
            _pl(ctx, path(ang, 100, T), key, "dim", style)
    _pl(ctx, path(th), "R", "ink", w=2.0)
    # zaman işaretleri (1 s ya da uygun adım)
    a = math.radians(th)
    vx, vy = v0 * math.cos(a), v0 * math.sin(a)
    T = r["T"]
    step = nice(0, T, 8)
    st = step[1] - step[0] if len(step) > 1 else T
    t = st
    while t < T - 1e-9:
        ctx.circle(X(vx * t), Y(h0 + vy * t - g * t * t / 2), 2.5, "T", "ink", "ink")
        t += st

    # atış noktası, kule
    if h0 > 0:
        ctx.rect(X(0) - 8, Y(h0), 16, yg - Y(h0), "h0", "line", "bg2")
        ctx.dim(X(0) - 26, yg, X(0) - 26, Y(h0), f"h₀ = {_f(ctx, h0)}", "h0", 1, 30)
    L = 90
    ctx.arrow(X(0), Y(h0), X(0) + L * math.cos(a), Y(h0) - L * math.sin(a), "v0", "ink", 12, 2)
    ctx.text(X(0) + L * math.cos(a) + 8, Y(h0) - L * math.sin(a) - 8, f"v₀ = {_f(ctx, v0)} m/s", "v0", "l", 9.5)
    arc = [(X(0) + 46 * math.cos(-a * k / 20), Y(h0) + 46 * math.sin(-a * k / 20) * -1 * -1) for k in range(21)]
    arc = [(X(0) + 46 * math.cos(a * k / 20), Y(h0) - 46 * math.sin(a * k / 20)) for k in range(21)]
    _pl(ctx, arc, "ang", "dim")
    ctx.line(X(0), Y(h0), X(0) + 60, Y(h0), None, "faint")
    ctx.text(X(0) + 52 * math.cos(a / 2) + 6, Y(h0) - 52 * math.sin(a / 2), f"θ = {_f(ctx, th)}°", "ang", "l", 9)
    # tepe
    if vy > 0:
        xH = X(r["xH"])
        ctx.line(xH, yg, xH, Y(r["H"]), "H", "faint", style=DASH)
        ctx.circle(xH, Y(r["H"]), 4, "H", "ink", "ink")
        ctx.text(xH + 8, Y(r["H"]) - 12, f"H = {ctx.val('H')}", "H", "l", 9.5)
        ctx.part("H", xH, Y(r["H"]), xH + 30, Y(r["H"]) - 40)
    else:
        ctx.part("H", X(0), Y(h0), X(0) + 30, Y(h0) - 40)
    # menzil, çarpma
    ctx.dim(X(0), yg + 52, X(r["R"]), yg + 52, f"R = {ctx.val('R')}", "R", 1)
    vyi = vy - g * T
    sp = math.hypot(vx, vyi) or 1
    xi, yi = X(r["R"]), yg
    ctx.arrow(xi - 60 * vx / sp, yi + 60 * vyi / sp * 1, xi, yi, "vi", "ink", 11, 1.8)
    rows = [("T", f"t_u = {ctx.val('T')}"), ("vi", f"v_ç = {ctx.val('vi')}"), ("thi", f"θ_ç = {ctx.val('thi')}"),
            ("Rmax", f"R_max = {ctx.val('Rmax')}  (θ_opt = {ctx.val('thopt')})")]
    for i, (key, s_) in enumerate(rows):
        ctx.text(700, 96 + 22 * i, s_, key, "l", 9.5)
        ctx.part(key, 700, 96 + 22 * i, 680, 84 + 22 * i)
    # hedef
    xT, yT = X(xt), Y(yt)
    ctx.line(xT, yT, xT, yT - 34, "xt", "ink", w=1.6)
    ctx.poly([(xT, yT - 34), (xT + 18, yT - 28), (xT, yT - 22)], "xt", "ink", True, fill="ink")
    ctx.circle(xT, yT, 5, "yt", "ink", "bg")
    if r["reach"]:
        ctx.text(xT + 10, yT - 46, f"θ₁ = {ctx.val('th1')}, θ₂ = {ctx.val('th2')}", "th1", "l", 9)
    else:
        ctx.text(xT + 10, yT - 46, _tr(ctx, "hedef erişilemez", "target out of reach"), "th1", "l", 9)
    ctx.part("v0", X(0) + L * 0.7 * math.cos(a), Y(h0) - L * 0.7 * math.sin(a), X(0) + 30, Y(h0) - 110)
    ctx.part("ang", X(0) + 46 * math.cos(a / 2), Y(h0) - 46 * math.sin(a / 2), X(0) + 90, Y(h0) + 20)
    ctx.part("h0", X(0), (yg + Y(h0)) / 2, X(0) + 40, (yg + Y(h0)) / 2 + 10)
    ctx.part("R", (X(0) + X(r["R"])) / 2, yg + 52, (X(0) + X(r["R"])) / 2 + 30, yg + 80)
    ctx.part("xt", xT, yT - 30, xT + 40, yT - 70)
    ctx.part("yt", xT, yT, xT + 40, yT + 30)
    T1 = path(r["th1"], 100, xt / (v0 * math.cos(math.radians(r["th1"]))))[50] if r["reach"] else (xT, yT)
    T2 = path(r["th2"], 100, xt / (v0 * math.cos(math.radians(r["th2"]))))[35] if r["reach"] else (xT, yT)
    ctx.part("th1", *T1, T1[0] + 20, T1[1] + 40)
    ctx.part("th2", *T2, T2[0] - 40, T2[1] - 20)


# ================================================================ 6. sürüklemeli yörünge
def drag_traj(ctx):
    v, r = ctx.v, ctx.r
    path, vac = r["path"], r["vac"]
    xs = [p[1] for p in path] + [p[0] for p in vac]
    ys = [p[2] for p in path] + [p[1] for p in vac]
    xmax = max(max(xs), 1e-6) * 1.05
    ymax = max(max(ys), 1e-6) * 1.12
    gx0, gy0, gx1, gy1 = 90, 340, 950, 70
    X, Y = linmap(0, xmax, gx0, gx1), linmap(0, ymax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, xmax, 8), nice(0, ymax, 4), "x [m]", "y [m]")
    _pl(ctx, [(X(x), Y(y)) for x, y in vac if y >= -1e-9], "Rv", "dim", DASH)
    step = max(1, len(path) // 300)
    pts = [(X(p[1]), Y(p[2])) for p in path[::step]] + [(X(path[-1][1]), Y(path[-1][2]))]
    _pl(ctx, pts, "R", "ink", w=2.2)
    # hız vektörleri
    vmax = max(math.hypot(p[3], p[4]) for p in path) or 1
    n = len(path)
    for k in range(1, 8):
        p = path[int((n - 1) * k / 8)]
        sp = math.hypot(p[3], p[4])
        L = 60 * sp / vmax
        if L > 4:
            ctx.arrow(X(p[1]), Y(p[2]), X(p[1]) + L * p[3] / sp, Y(p[2]) - L * p[4] / sp, "vi", "dim", 8)
    th = math.radians(v["ang"])
    xL, yL = X(0), Y(v["h0"])
    ctx.arrow(xL, yL, xL + 70 * math.cos(th), yL - 70 * math.sin(th), "v0", "ink", 11, 2)
    ctx.text(xL + 70 * math.cos(th) + 8, yL - 70 * math.sin(th) - 6, f"v₀ = {_f(ctx, v['v0'])} m/s, θ = {_f(ctx, v['ang'])}°",
             "v0", "l", 9.5)
    if v["h0"] > 0:
        ctx.line(xL, gy0, xL, yL, "h0", "ink", w=2.4)
        ctx.text(xL + 6, (gy0 + yL) / 2, f"h₀ = {_f(ctx, v['h0'])}", "h0", "l", 9)
    xa, ya = X(r["xH"]), Y(r["H"])
    ctx.circle(xa, ya, 4, "H", "ink", "ink")
    ctx.text(xa + 8, ya + (18 if r["xH"] < 0.08 * xmax else -12), f"H = {ctx.val('H')}", "H", "l", 9.5)
    xi = X(r["R"])
    ctx.circle(xi, gy0, 5, "R", "ink", "ink")
    ctx.text(xi, gy0 - 28, f"R = {ctx.val('R')}", "R", "c", 9.5)
    ctx.text(X(r["Rv"]), gy0 - 12, f"R₀ = {ctx.val('Rv')}", "Rv", "c", 9)
    if abs(v["wind"]) > 0:
        s = 1 if v["wind"] > 0 else -1
        ctx.arrow(gx1 - 80 - 30 * s, gy1 + 42, gx1 - 80 + 30 * s, gy1 + 42, "wind", "ink", 9)
    ctx.text(gx1 - 80, gy1 + 60, f"w = {_f(ctx, v['wind'])} m/s", "wind", "c", 9)
    ctx.text(gx1 - 10, gy1 + 14, _tr(ctx, "sürekli: sürüklemeli,  kesikli: sürüklemesiz", "solid: with drag,  dashed: "
             "no drag"), None, "r", 9)
    ctx.part("v0", xL + 50 * math.cos(th), yL - 50 * math.sin(th), xL + 40, yL - 90)
    ctx.part("ang", xL + 30 * math.cos(th / 2), yL - 30 * math.sin(th / 2), xL + 80, yL + 10)
    ctx.part("h0", xL, (gy0 + yL) / 2 if v["h0"] > 0 else yL, xL + 40, (gy0 + yL) / 2 + 20)
    ctx.part("H", xa, ya, xa + 30, ya - 30)
    ctx.part("R", xi, gy0, xi + 30, gy0 - 50)
    vq = vac[90]
    ctx.part("Rv", X(vq[0]), Y(vq[1]), X(vq[0]) + 30, Y(vq[1]) - 30)
    ctx.part("wind", gx1 - 80, gy1 + 42, gx1 - 130, gy1 + 70)
    pk = path[int((n - 1) * 6 / 8)]
    ctx.part("vi", X(pk[1]), Y(pk[2]), X(pk[1]) + 40, Y(pk[2]) + 20)

    # hız – zaman
    hx0, hy0, hx1, hy1 = 90, 560, 470, 420
    T, Tv = r["T"], r["Tv"]
    tmax = max(T, Tv) * 1.04
    vt = r["vt"] if _num(r["vt"]) else None
    sps = [math.hypot(p[3], p[4]) for p in path]
    g = v["g"]
    a = math.radians(v["ang"])
    vx0, vy0 = v["v0"] * math.cos(a), v["v0"] * math.sin(a)
    vv = [(t, math.hypot(vx0, vy0 - g * t)) for t in (Tv * k / 80 for k in range(81))]
    smax = max(max(sps), max(s for _t, s in vv), vt if vt and vt < 3 * max(sps) else 0) * 1.1
    Xt, Ys = linmap(0, tmax, hx0, hx1), linmap(0, smax, hy0, hy1)
    chart(ctx, hx0, hy0, hx1, hy1, Xt, Ys, nice(0, tmax, 5), nice(0, smax, 3), "t [s]", "v [m/s]")
    _pl(ctx, [(Xt(t), Ys(s)) for t, s in vv], "Rv", "dim", DASH)
    _pl(ctx, [(Xt(p[0]), Ys(s)) for p, s in list(zip(path, sps))[::step]] + [(Xt(T), Ys(sps[-1]))], "vi", "ink", w=2.0)
    near = vt is not None and abs(Ys(vt) - Ys(sps[-1])) < 16
    if not near:
        ctx.text(Xt(T) + 4, Ys(sps[-1]) - 10, f"v_ç = {ctx.val('vi')}", "vi", "l", 9)
    ctx.line(Xt(T), hy0, Xt(T), Ys(sps[-1]), "T", "faint", style=DOT)
    ctx.text(Xt(T) - 4, hy1 + 14, f"t_u = {ctx.val('T')}", "T", "r", 8.5)
    if vt and vt < smax:
        ctx.line(hx0, Ys(vt), hx1, Ys(vt), "vt", "dim", style=DOT)
        ctx.text(hx1 - 4, Ys(vt) - 10, (f"v_ç ≈ v_t = {ctx.val('vt')}" if near else f"v_t = {ctx.val('vt')}"), "vt",
                 "r", 9)
        ctx.part("vt", hx0 + 60, Ys(vt), hx0 + 40, Ys(vt) - 30)
    else:
        ctx.text(hx1 - 4, hy1 + 32, f"v_t = {ctx.val('vt')}", "vt", "r", 9)
        ctx.part("vt", hx1 - 60, hy1 + 32, hx1 - 90, hy1 + 56)
    ctx.part("T", Xt(T), hy1 + 14, Xt(T) - 40, hy1 - 10)

    # özet
    name = BL.BODIES.get(round(v["body"]), BL.BODIES[BL.CUSTOM])[0]
    rows = [(None, _tr(ctx, *name)), ("CdU", f"C_D = {ctx.val('CdU')},  Re = {ctx.val('Re0')}"),
            ("E0", f"E₀ = {ctx.val('E0')}"), ("Ei", f"E_ç = {ctx.val('Ei')}  (ΔE = %{_f(ctx, r['dE'], 3)})"),
            ("thopt", f"θ_opt = {ctx.val('thopt')} → R_max = {ctx.val('Ropt')}"),
            ("thi", f"θ_ç = {ctx.val('thi')},  R / R₀ = %{_f(ctx, r['rR'], 3)}")]
    for i, (key, s) in enumerate(rows):
        y = 430 + 24 * i
        ctx.text(560, y, s, key, "l", 10 if key is None else 9.5, "ink" if key is None else "dim", key is None)
        if key in ("CdU", "E0", "Ei", "thopt", "thi"):
            ctx.part(key, 560, y, 545, y - 12)


FRACTURE_DIAGRAMS = {
    "sif": (sif, ["W", "B", "a", "F", "rp", "KI", "KIC", "Kr", "Lr", "FL", "Y", "SF", "Bmin"]),
    "crit_crack": (crit_crack, ["W", "a", "sig", "KI", "ac", "scf", "scol", "sc", "aal", "Y", "SF", "ratio"]),
    "lbb": (lbb, ["D", "t", "p", "sh", "Lc", "Kt", "sflow", "ac", "n", "Mt", "pc"]),
    "paris": (paris, ["a0", "smax", "ac", "C", "dKth", "KIC", "dK0", "dadN0", "Nf", "Ni", "days"]),
    "projectile": (projectile, ["v0", "ang", "h0", "H", "R", "T", "vi", "thi", "xt", "yt", "th1", "th2", "Rmax"]),
    "drag_traj": (drag_traj, ["v0", "ang", "h0", "H", "R", "Rv", "thi", "wind", "vi", "vt", "T", "CdU", "E0", "Ei",
                              "thopt"]),
}
