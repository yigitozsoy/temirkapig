"""Isı transferi çizimleri (0.7 ile eklenenler; düzlem duvar diagrams.py'de). Kurallar diagrams.py'deki gibi (1000 × 620
mantıksal alan, ctx.part ile numaralı parçalar); grafik için diagrams_elem.chart / nice / linmap.

Çok katmanlı duvar (kesit + sıcaklık profili + ısıl devre), yalıtımlı boru (kesit + q′–δ eğrisi), kanatçık / soğutucu
(ön görünüş + kanat boyunca sıcaklık), ısı değiştirici (düzen şeması + sıcaklık profili), taşınım (durum şeması),
ışınım (geometri + direnç ağı), toplu kapasite (cisim + T–t eğrisi)."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import heat as HT
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _t(ctx, x):
    return f"{_f(ctx, x, 3)} °C"


def _zig(ctx, x0, x1, y, key=None, n=8, a=7):
    """Direnç simgesi (x0 → x1 arası zikzak)."""
    w = x1 - x0
    pts = [(x0, y), (x0 + 0.12 * w, y)]
    for k in range(n):
        pts.append((x0 + 0.12 * w + 0.76 * w * (k + 0.5) / n, y + (a if k % 2 == 0 else -a)))
    pts += [(x0 + 0.88 * w, y), (x1, y)]
    ctx.poly(pts, key, "ink")


def _wave(ctx, x0, y0, x1, y1, key=None, amp=5, n=5):
    """Işınım oku: dalgalı gövde + ok başı."""
    L = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    pts = []
    for k in range(61):
        s = k / 60 * (L - 12)
        a = amp * math.sin(s / (L - 12) * n * 2 * math.pi)
        pts.append((x0 + ux * s - uy * a, y0 + uy * s + ux * a))
    ctx.poly(pts, key, "ink")
    ctx.head(x1 - ux * 14, y1 - uy * 14, x1, y1, key, "ink", 10)


def _ring(cx, cy, ro, ri):
    p = QPainterPath()
    p.addEllipse(QPointF(cx, cy), ro, ro)
    if ri > 0:
        p.addEllipse(QPointF(cx, cy), ri, ri)
    p.setFillRule(Qt.FillRule.OddEvenFill)
    return p


def _rectp(x, y, w, h):
    p = QPainterPath()
    p.addRect(QRectF(x, y, w, h))
    return p


# ================================================================ çok katmanlı duvar
def composite(ctx):
    v, r = ctx.v, ctx.r
    n, layers, Ts = r["n"], r["layers"], r["Tlist"]
    Ti, To = v["Ti"], v["To"]
    xw0, xw1, wy0, wy1 = 170, 560, 80, 420
    tot = sum(d for d, _k, _R in layers)
    ws = [max(26.0, (xw1 - xw0) * d / tot) for d, _k, _R in layers]
    sc = (xw1 - xw0) / sum(ws)
    ws = [w * sc for w in ws]
    xs = [xw0]
    for w in ws:
        xs.append(xs[-1] + w)
    lo = min(To, r["Tdew"], min(Ts)) - 2
    hi = max(Ti, max(Ts)) + 2
    Y = linmap(lo, hi, wy1 - 20, wy0 + 30)
    for i in range(n):
        key = f"d{i + 1}"
        p = _rectp(xs[i], wy0, ws[i], wy1 - wy0)
        if i == r["ins_i"]:
            ctx.path(p, key, "bg2", "line")
            for k in range(int((wy1 - wy0) / 16)):                     # yalıtım: dalgalı lif deseni
                y = wy0 + 8 + 16 * k
                pts = [(xs[i] + 3 + (ws[i] - 6) * j / 12, y + (4 if j % 2 else -4)) for j in range(13)]
                ctx.poly(pts, key if ctx.on(key) else None, "faint")
        else:
            ctx.path(p, key, "fill", "line")
            ctx.hatch(p, key if ctx.on(key) else None, 7 + 5 * (i % 3))
        ctx.text((xs[i] + xs[i + 1]) / 2, wy1 + 16, str(i + 1), key, "c", 9.5, "ink", True)
    # sıcaklık profili
    xL, xR = 60, 670
    pts = [(xL, Y(Ti)), (xw0 - 34, Y(Ti)), (xw0, Y(Ts[0]))]
    for i in range(n):
        pts.append((xs[i + 1], Y(Ts[i + 1])))
    pts += [(xw1 + 34, Y(To)), (xR, Y(To))]
    ctx.poly(pts, None, "ink")
    for x, T in [(xw0, Ts[0])] + [(xs[i + 1], Ts[i + 1]) for i in range(n)]:
        ctx.circle(x, Y(T), 3.5, None, "ink", "ink")
    ctx.text(xL, Y(Ti) - 14, ctx.lab("Ti"), "Ti", "l", 9.5)
    ctx.text(xR, Y(To) + 16, ctx.lab("To"), "To", "r", 9.5)
    ctx.text(xw0 - 8, Y(Ts[0]) + 16, f"T_si = {_t(ctx, Ts[0])}", "Tsi", "r", 9)
    ctx.text(xw1 + 8, Y(Ts[-1]) - 14, f"T_se = {_t(ctx, Ts[-1])}", "Tse", "l", 9)
    ctx.line(xL, Y(r["Tdew"]), xw0 + 60, Y(r["Tdew"]), "Tdew", "dim", style=DASH)
    ctx.text(xL, Y(r["Tdew"]) + 13, f"T_d = {_t(ctx, r['Tdew'])}", "Tdew", "l", 8.5)
    ctx.text(110, wy0 - 10, _tr(ctx, "iç", "inside"), None, "c", 10, "ink", True)
    ctx.text(615, wy0 - 10, _tr(ctx, "dış", "outside"), None, "c", 10, "ink", True)
    ctx.arrow(80, wy1 - 6, 150, wy1 - 6, "q", "ink", 11, 2)
    ctx.text(115, wy1 + 12, f"q″ = {ctx.val('q')}", "q", "c", 9)
    # ısıl devre
    yc = 520
    names = ["R_si"] + [f"R_{i + 1}" for i in range(n)] + ["R_se"]
    m = len(names)
    x0, x1 = 80, 620
    step = (x1 - x0) / m
    for j, nm in enumerate(names):
        a, b = x0 + j * step, x0 + (j + 1) * step
        key = f"d{j}" if 1 <= j <= n else None
        _zig(ctx, a + 6, b - 6, yc, key, 6, 6)
        ctx.text((a + b) / 2, yc + 20, nm, key, "c", 9)
    for j in range(m + 1):
        ctx.circle(x0 + j * step, yc, 4, None, "ink", "bg")
    ctx.text(x0 - 8, yc, "T_i", "Ti", "r", 9)
    ctx.text(x1 + 8, yc, "T_e", "To", "l", 9)
    ctx.arrow(x0 + 10, yc - 30, x0 + 90, yc - 30, "q", "dim", 9)
    ctx.text(x0 + 100, yc - 30, "q″", "q", "l", 9)
    ctx.text((x0 + x1) / 2, 586, f"R_T = {ctx.val('Rt')}  ·  U = 1 / R_T = {ctx.val('U')}", "U", "c", 9.5, "ink")
    # sağ: katman çizelgesi, R payları, U göstergesi
    px0, px1 = 700, 985
    ctx.text(px0, 80, _tr(ctx, "Katmanlar (içten dışa)", "Layers (inside → out)"), None, "l", 9.5, "ink", True)
    for i, (d, k, R) in enumerate(layers):
        y = 108 + 26 * i
        key = f"d{i + 1}"
        ctx.text(px0, y, f"{i + 1}  {HT.layer_name(v, i + 1, ctx.is_tr)}", key, "l", 8.5)
        ctx.text(px0 + 14, y + 12, f"d = {_f(ctx, d * 1000)} mm · λ = {_f(ctx, k, 3)}", key, "l", 8)
        ctx.text(px1, y, f"R = {_f(ctx, R, 3)}", key, "r", 8.5)
    by = 108 + 26 * n + 26
    Rs = [r["Rsi"]] + [R for _d, _k, R in layers] + [r["Rse"]]
    keys = [None] + [f"d{i + 1}" for i in range(n)] + [None]
    x = px0
    W = px1 - px0
    for j, (R, key) in enumerate(zip(Rs, keys)):
        w = W * R / r["Rt"]
        ctx.rect(x, by, w, 18, key, "line", "bg2" if key is None else "fill")
        if w > 16:
            ctx.text(x + w / 2, by + 9, str(j) if key else "", key, "c", 8)
        x += w
    ctx.text(px0, by + 32, _tr(ctx, "toplam direncin payları", "share of total resistance"), None, "l", 8.5)
    gy = by + 110
    umax = max(r["U"], r["Umax"]) * 1.35
    X = linmap(0, umax, px0, px1)
    ctx.rect(px0, gy, W, 16, None, "faint", "bg2")
    ctx.rect(px0, gy, X(r["U"]) - px0, 16, "U", "line", "fill")
    ctx.line(X(r["Umax"]), gy - 8, X(r["Umax"]), gy + 24, "Umax", "ink", w=2)
    ctx.text(X(r["Umax"]), gy - 16, f"U_max = {_f(ctx, r['Umax'])}", "Umax", "c", 8.5)
    ctx.text(px0, gy + 32, f"U = {ctx.val('U')}", "U", "l", 9.5, "ink", True)
    ctx.text(px0, gy + 56, f"{_tr(ctx, 'gereken', 'required')} d = {ctx.val('dreq')} → {ctx.val('dstd')}", "dreq", "l", 9)
    ctx.text(px0, gy + 74, ctx.val("ins"), "dreq", "l", 8.5)

    for i in range(n):
        cx = (xs[i] + xs[i + 1]) / 2
        ctx.part(f"d{i + 1}", cx, wy0 + 40, cx, wy0 - 30 - 22 * (i % 2))
    ctx.part("Ti", 100, Y(Ti), 80, Y(Ti) - 44)
    ctx.part("To", 640, Y(To), 650, Y(To) + 46)
    ctx.part("Tsi", xw0, Y(Ts[0]), xw0 - 60, Y(Ts[0]) + 44)
    ctx.part("Tse", xw1, Y(Ts[-1]), xw1 + 40, Y(Ts[-1]) - 44)
    ctx.part("Tdew", xL + 130, Y(r["Tdew"]), xL + 150, Y(r["Tdew"]) + 30)
    ctx.part("q", 130, wy1 - 6, 160, wy1 + 30)
    ctx.part("U", X(r["U"]) - 6, gy + 8, X(r["U"]) - 30, gy + 46)
    ctx.part("Umax", X(r["Umax"]), gy + 24, X(r["Umax"]) + 30, gy + 50)
    ctx.part("dreq", px0 + 160, gy + 56, px0 + 190, gy + 96)


# ================================================================ yalıtımlı boru
def pipe_ins(ctx):
    v, r = ctx.v, ctx.r
    cx, cy = 245, 300
    Do, D2 = r["Do"], r["D2"]
    R2 = 165.0
    s = R2 / (D2 / 2)
    ro = Do / 2 * s
    ri = max(ro - max(v["tp"] * s, 3.0), 4.0)
    if r["D2"] - Do > 1e-6:
        ins = _ring(cx, cy, R2, ro)
        ctx.path(ins, "tins", "bg2", "line")
        for k in range(36):
            a = 2 * math.pi * k / 36
            ctx.line(cx + (ro + 4) * math.cos(a), cy + (ro + 4) * math.sin(a), cx + (R2 - 4) * math.cos(a),
                     cy + (R2 - 4) * math.sin(a), "tins" if ctx.on("tins") else None, "faint", style=DOT)
    ctx.circle(cx, cy, R2 + 3, "Ts", "ink", None)
    ctx.circle(cx, cy, ri, "Tf", "faint", "bg")
    wall = _ring(cx, cy, ro, ri)
    ctx.path(wall, "Do", "fill", "line")
    ctx.hatch(wall, "Do" if ctx.on("Do") else None, 5)
    if ctx.axes:
        ctx.line(cx - R2 - 20, cy, cx + R2 + 20, cy, kind="center")
        ctx.line(cx, cy - R2 - 20, cx, cy + R2 + 20, kind="center")
    ctx.text(cx, cy - min(ri * 0.55, 40), f"T_f = {_t(ctx, v['Tf'])}", "Tf", "c", 9.5, "ink", True)
    # kritik yarıçap
    rc = r["rcr"] * s
    if 3 < rc < R2 + 60:
        ctx.circle(cx, cy, rc, "rcr", "dim", None, DASH)
    # ölçüler
    yt = cy - R2 - 34
    ctx.ext(cx - ro, cy - ro * 0.3, cx - ro, yt - 6, "Do")
    ctx.ext(cx + ro, cy - ro * 0.3, cx + ro, yt - 6, "Do")
    ctx.dim(cx - ro, yt, cx + ro, yt, f"D_d = {_f(ctx, Do)} mm", "Do")
    yb = cy + R2 + 34
    ctx.ext(cx - R2, cy + 8, cx - R2, yb + 6, "D2")
    ctx.ext(cx + R2, cy + 8, cx + R2, yb + 6, "D2")
    ctx.dim(cx - R2, yb, cx + R2, yb, ctx.lab("D2"), "D2", side=1)
    a = math.radians(-35)
    ctx.dim(cx + ro * math.cos(a), cy + ro * math.sin(a), cx + R2 * math.cos(a), cy + R2 * math.sin(a), "", "tins")
    ctx.text(cx + (R2 + 14) * math.cos(a), cy + (R2 + 14) * math.sin(a) - 10, ctx.lab("tins"), "tins", "l", 9)
    for ang in (150, 180, 210):
        b = math.radians(ang)
        ctx.arrow(cx + (R2 + 8) * math.cos(b), cy + (R2 + 8) * math.sin(b), cx + (R2 + 44) * math.cos(b),
                  cy + (R2 + 44) * math.sin(b), "q", "ink", 9)
    ctx.text(cx - R2 - 50, cy + 30, "q′", "q", "r", 11, "ink")
    ctx.text(cx + R2 * 0.72, cy - R2 * 0.95, f"T_s = {ctx.val('Ts')}", "Ts", "l", 9)
    ctx.text(40, 50, f"T_a = {_t(ctx, v['Ta'])}", "Ta", "l", 9.5)
    # q′ – δ eğrisi
    gx0, gy0, gx1, gy1 = 560, 470, 960, 90
    cv = r["curve"]
    tmax = cv[-1][0]
    qmax = max(max(q for _t_, q in cv), r["q0"]) * 1.12
    X, Yq = linmap(0, tmax, gx0, gx1), linmap(0, qmax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yq, nice(0, tmax), nice(0, qmax, 5),
          _tr(ctx, "yalıtım kalınlığı δ, mm", "insulation thickness δ, mm"), "q′, W/m")
    ctx.poly([(X(t), Yq(q)) for t, q in cv], "q", "ink")
    ctx.line(gx0, Yq(r["q0"]), gx1, Yq(r["q0"]), "q0", "dim", style=DASH)
    ctx.text(gx1 - 6, Yq(r["q0"]) - 10, _tr(ctx, "çıplak boru q′₀", "bare pipe q′₀"), "q0", "r", 8.5)
    ctx.line(X(v["tins"]), gy0, X(v["tins"]), Yq(r["q"]), "tins", "faint", style=DOT)
    ctx.circle(X(v["tins"]), Yq(r["q"]), 5, "q", "ink", "ink")
    ctx.text(X(v["tins"]) + 10, Yq(r["q"]) - 14, f"q′ = {ctx.val('q')}", "q", "l", 9)
    ctx.text(gx0, 530, f"η_y = {ctx.val('eff')}  ·  Q̇ = {ctx.val('Q')}  ·  E = {ctx.val('E')}", "eff", "l", 9.5)
    ctx.text(gx0, 556, f"{_tr(ctx, 'yıllık maliyet', 'annual cost')} {ctx.val('cost')}  ·  "
             f"{_tr(ctx, 'kazanç', 'saving')} {ctx.val('save')}", "save", "l", 9.5)
    ctx.text(gx0, 582, f"r_kr = λ_y / h_o = {ctx.val('rcr')}", "rcr", "l", 9)

    ctx.part("Do", cx + ro * 0.7, cy - ro * 0.7, cx + 60, yt - 30)
    ctx.part("tins", cx + (ro + R2) / 2 * 0.7, cy + (ro + R2) / 2 * 0.7, cx + R2 + 40, cy + R2 * 0.6)
    ctx.part("D2", cx - R2 * 0.5, yb, cx - R2 * 0.5 - 30, yb + 30)
    ctx.part("Tf", cx - ri * 0.3, cy + ri * 0.4, cx - 30, cy + 60)
    ctx.part("Ts", cx + (R2 + 3) * 0.707, cy - (R2 + 3) * 0.707, cx + R2 + 30, cy - R2 - 10)
    ctx.part("Ta", 60, 58, 40, 90)
    ctx.part("q", X(tmax * 0.6), Yq(cv[24][1]), X(tmax * 0.6) + 20, Yq(cv[24][1]) - 40)
    ctx.part("q0", X(tmax * 0.3), Yq(r["q0"]), X(tmax * 0.3) + 20, Yq(r["q0"]) + 34)
    ctx.part("rcr", gx0 + 150, 582, gx0 + 180, 604)
    ctx.part("eff", gx0 - 4, 530, gx0 - 40, 560)


# ================================================================ kanatçık ve soğutucu
def fin(ctx):
    v, r = ctx.v, ctx.r
    pin = round(v["shape"]) == 2
    W, L, N = v["W"], v["L"], max(1, round(v["N"]))
    s = min(400 / W, 290 / L)
    x0, yb = 70, min(470, 320 + L * s / 2)
    bt = 16
    ctx.rect(x0, yb, W * s, bt, "Tb", "line", "fill")
    ctx.hatch(_rectp(x0, yb, W * s, bt), "Tb" if ctx.on("Tb") else None, 8)
    if pin:
        pitch = math.sqrt(W * v["B"] / N)
        nrow = max(1, int(round(W / pitch)))
        tw = max(v["D"] * s, 2.0)
        gap_px = (W * s - nrow * tw) / max(nrow - 1, 1) if nrow > 1 else 0
        cols = [x0 + (W * s - tw) / 2] if nrow == 1 else [x0 + k * (tw + gap_px) for k in range(nrow)]
        tkey = "D"
    else:
        tw = max(v["t"] * s, 1.5)
        gap_px = (W * s - N * tw) / max(N - 1, 1) if N > 1 else 0
        cols = [x0 + (W * s - tw) / 2] if N == 1 else [x0 + k * (tw + gap_px) for k in range(N)]
        tkey = "t"
    top = yb - L * s
    for k, x in enumerate(cols):
        ctx.rect(x, top, tw, L * s, "N", "line", "fill")
    # taşınım okları
    for k, x in enumerate(cols[:-1]):
        if k % max(1, len(cols) // 6) == 0:
            xm = x + tw + gap_px / 2
            ctx.arrow(xm, yb - 10, xm, top - 30, "h", "faint", 8)
    ctx.text(x0 + W * s + 56, top - 40, f"h = {ctx.val('h')}", "h", "l", 9)
    ctx.text(x0 + W * s + 56, top - 20, f"T_∞ = {_t(ctx, v['Tinf'])}", "Tinf", "l", 9)
    ctx.text(x0 + W * s / 2, yb + bt + 18, f"T_b = {_t(ctx, v['Tb'])}", "Tb", "c", 9)
    # ölçüler
    yW = yb + bt + 50
    ctx.ext(x0, yb + bt + 4, x0, yW + 6, "W")
    ctx.ext(x0 + W * s, yb + bt + 4, x0 + W * s, yW + 6, "W")
    ctx.dim(x0, yW, x0 + W * s, yW, ctx.lab("W"), "W", side=1)
    xL = x0 + W * s + 30
    ctx.ext(cols[-1] + tw + 4, top, xL + 6, top, "L")
    ctx.dim(xL, yb, xL, top, "", "L")
    ctx.text(xL + 10, (yb + top) / 2 + 30, ctx.lab("L"), "L", "l", 9.5)
    if len(cols) > 1:
        ys = top - 14
        ctx.dim(cols[0] + tw, ys, cols[1], ys, "", "s")
        ctx.text(cols[1] + tw + 8, ys, f"s = {ctx.val('s')}", "s", "l", 9)
    ctx.text(cols[0] - 8, top + 24, ctx.lab(tkey), tkey, "r", 9)
    ctx.text(x0, 60, f"N = {_f(ctx, N)} {_tr(ctx, 'kanat', 'fins')}" if not pin else
             f"N = {_f(ctx, N)} {_tr(ctx, 'iğne', 'pins')}", "N", "l", 9.5, "ink", True)
    # kanat boyunca sıcaklık
    gx0, gy0, gx1, gy1 = 600, 330, 960, 90
    Tb, Ti = v["Tb"], v["Tinf"]
    lo, hi = min(Tb, Ti), max(Tb, Ti)
    pad = (hi - lo) * 0.08 or 1
    X, Yt = linmap(0, 1, gx0, gx1), linmap(lo - pad, hi + pad, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yt, [0, 0.25, 0.5, 0.75, 1], nice(lo - pad, hi + pad, 4),
          "x / L", "T, °C", 3, 4)
    ctx.poly([(X(k / 40), Yt(HT.fin_temp(v, r, k / 40))) for k in range(41)], "Ttip", "ink")
    ctx.line(gx0, Yt(Ti), gx1, Yt(Ti), "Tinf", "dim", style=DASH)
    ctx.circle(X(0), Yt(Tb), 4.5, "Tb", "ink", "ink")
    ctx.circle(X(1), Yt(r["Ttip"]), 4.5, "Ttip", "ink", "ink")
    ctx.text(X(1) - 8, Yt(r["Ttip"]) - 14, f"T_uç = {ctx.val('Ttip')}", "Ttip", "r", 9)
    # kanatlı / kanatsız ısı
    by = 400
    qm = max(r["Q"], r["Q0"]) * 1.1
    Xq = linmap(0, qm, gx0, gx1)
    ctx.rect(gx0, by, Xq(r["Q"]) - gx0, 18, "Q", "line", "fill")
    ctx.rect(gx0, by + 30, Xq(r["Q0"]) - gx0, 18, None, "line", "bg2")
    ctx.text(gx0 - 6, by + 9, "Q̇", "Q", "r", 9)
    ctx.text(gx0 - 6, by + 39, "Q̇₀", None, "r", 9)
    ctx.text(Xq(r["Q"]) + 6, by + 9, ctx.val("Q"), "Q", "l", 9)
    ctx.text(Xq(r["Q0"]) + 6, by + 39, ctx.val("Q0"), None, "l", 9)
    ctx.text(gx0, 500, f"η_k = {ctx.val('eta')}  ·  ε_k = {ctx.val('eps')}  ·  Q̇_k = {ctx.val('qf')}", "eta", "l", 9.5)
    ctx.text(gx0, 526, f"η_o = {ctx.val('eta_o')}  ·  R_th = {ctx.val('Rth')}", "Rth", "l", 9.5)
    ctx.text(gx0, 552, f"m·L = {_f(ctx, r['mL'])}  ·  Bi = {_f(ctx, r['Bi'])}", None, "l", 9)

    ctx.part("L", xL, (yb + top) / 2, xL + 40, (yb + top) / 2 - 40)
    ctx.part(tkey, cols[0] + tw / 2, top + 40, cols[0] - 30, top + 70)
    ctx.part("W", x0 + W * s * 0.25, yW, x0 + W * s * 0.25 - 20, yW + 32)
    ctx.part("N", cols[len(cols) // 2] + tw / 2, (yb + top) / 2, cols[len(cols) // 2] + 30, top - 64)
    if len(cols) > 1:
        ctx.part("s", (cols[0] + tw + cols[1]) / 2, top - 14, (cols[0] + tw + cols[1]) / 2 + 10, top - 60)
    ctx.part("h", x0 + W * s + 150, top - 40, x0 + W * s + 180, top - 74)
    ctx.part("Tb", x0 + W * s * 0.8, yb + bt / 2, x0 + W * s * 0.8 + 30, yb + bt + 30)
    ctx.part("Tinf", gx1 - 60, Yt(Ti), gx1 - 40, Yt(Ti) + 30)
    ctx.part("Ttip", X(0.6), Yt(HT.fin_temp(v, r, 0.6)), X(0.6) - 20, Yt(HT.fin_temp(v, r, 0.6)) - 40)
    ctx.part("Q", Xq(r["Q"]) * 0.5 + gx0 * 0.5, by + 18, Xq(r["Q"]) * 0.5 + gx0 * 0.5 + 20, by + 64)
    ctx.part("eta", gx0 - 4, 500, gx0 - 40, 470)
    ctx.part("Rth", gx0 + 200, 526, gx0 + 230, 548)


# ================================================================ ısı değiştirici
def _hx_stream(ctx, pts, key, cold):
    ctx.poly(pts, key, "dim" if cold else "ink", style=DASH if cold else None)
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    ctx.head(xa, ya, xb, yb, key, "dim" if cold else "ink", 11)


def hx(ctx):
    v, r = ctx.v, ctx.r
    kind = round(v["kind"])
    lab = lambda k: f"{ctx.syms[k]} = {_t(ctx, ctx.r.get(k, ctx.v.get(k)))}"
    pts = {}
    if kind in (1, 2):
        x0, x1, yc = 90, 470, 240
        ctx.rect(x0, yc - 60, x1 - x0, 120, "Ar", "line", "bg2")
        ctx.rect(x0 - 20, yc - 18, x1 - x0 + 40, 36, "Ar", "line", "fill")
        ctx.line(x0 - 60, yc, x0 - 20, yc, "Thi", "ink", w=2)
        _hx_stream(ctx, [(x0 - 20, yc), (x1 + 50, yc)], "Q", False)
        if kind == 1:
            _hx_stream(ctx, [(x0 + 30, yc - 110), (x0 + 30, yc - 40), (x1 - 30, yc - 40), (x1 - 30, yc - 110)], "Tco", True)
            pts = {"Thi": (x0 - 60, yc), "Tho": (x1 + 50, yc), "Tci": (x0 + 30, yc - 110), "Tco": (x1 - 30, yc - 110)}
        else:
            _hx_stream(ctx, [(x1 - 30, yc - 110), (x1 - 30, yc - 40), (x0 + 30, yc - 40), (x0 + 30, yc - 110)], "Tco", True)
            pts = {"Thi": (x0 - 60, yc), "Tho": (x1 + 50, yc), "Tci": (x1 - 30, yc - 110), "Tco": (x0 + 30, yc - 110)}
        ctx.text((x0 + x1) / 2, yc + 82, _tr(ctx, "iç boru: sıcak · halka: soğuk", "inner: hot · annulus: cold"),
                 None, "c", 8.5)
        yd = yc + 100
    elif kind == 3:
        x0, x1, y0, y1 = 110, 460, 150, 330
        shell = QPainterPath()
        shell.addRoundedRect(QRectF(x0, y0, x1 - x0, y1 - y0), 40, 40)
        ctx.path(shell, "Ar", "bg2", "line")
        ctx.rect(x0 - 50, y0 + 10, 50, y1 - y0 - 20, None, "line", "fill")     # kanal başlığı
        ctx.line(x0 - 50, (y0 + y1) / 2, x0, (y0 + y1) / 2, None, "line")
        for k in range(4):
            y = y0 + 30 + 40 * k
            ctx.line(x0, y, x1 - 40, y, "Ar", "faint")
        for k in range(2):
            ctx.poly([(x1 - 40, y0 + 30 + 80 * k), (x1 - 15, y0 + 50 + 80 * k), (x1 - 40, y0 + 70 + 80 * k)], "Ar", "faint")
        for k, x in enumerate(range(x0 + 70, x1 - 40, 70)):                  # şaşırtma levhaları
            if k % 2 == 0:
                ctx.line(x, y0, x, y1 - 40, None, "line", w=2)
            else:
                ctx.line(x, y0 + 40, x, y1, None, "line", w=2)
        _hx_stream(ctx, [(x0 + 30, y0 - 60), (x0 + 30, y0 + 4)], "Q", False)
        _hx_stream(ctx, [(x1 - 70, y1 - 4), (x1 - 70, y1 + 60)], "Q", False)
        _hx_stream(ctx, [(x0 - 25, y0 - 50), (x0 - 25, y0 + 30)], "Tco", True)
        _hx_stream(ctx, [(x0 - 25, y1 - 30), (x0 - 25, y1 + 50)], "Tco", True)
        ctx.text((x0 + x1) / 2 + 30, y0 - 50, _tr(ctx, "gövde: sıcak · borular: soğuk", "shell: hot · tubes: cold"), None, "c", 8.5)
        pts = {"Thi": (x0 + 30, y0 - 60), "Tho": (x1 - 70, y1 + 60), "Tci": (x0 - 25, y0 - 50), "Tco": (x0 - 25, y1 + 50)}
        yd = y1 + 100
    else:
        x0, x1, y0, y1 = 160, 400, 130, 350
        ctx.rect(x0, y0, x1 - x0, y1 - y0, "Ar", "line", "bg2")
        for k in range(1, 12):
            ctx.line(x0 + (x1 - x0) * k / 12, y0, x0 + (x1 - x0) * k / 12, y1, "Ar", "faint", w=0.6)
        for k in range(1, 8):
            ctx.line(x0, y0 + (y1 - y0) * k / 8, x1, y0 + (y1 - y0) * k / 8, None, "faint", w=0.6)
        for k in range(3):
            y = y0 + 50 + 60 * k
            _hx_stream(ctx, [(x0 - 90, y), (x0 - 10, y)], "Q", False)
            _hx_stream(ctx, [(x1 + 10, y), (x1 + 90, y)], "Q", False)
            x = x0 + 60 + 60 * k
            _hx_stream(ctx, [(x, y0 - 80), (x, y0 - 10)], "Tco", True)
            _hx_stream(ctx, [(x, y1 + 10), (x, y1 + 70)], "Tco", True)
        mix = _tr(ctx, "sıcak karışık", "hot mixed") if kind == 5 else _tr(ctx, "iki akışkan karışmamış", "both unmixed")
        ctx.text((x0 + x1) / 2, y1 + 96, mix, None, "c", 8.5)
        pts = {"Thi": (x0 - 90, y0 + 50), "Tho": (x1 + 90, y0 + 170), "Tci": (x0 + 60, y0 - 80), "Tco": (x0 + 180, y1 + 70)}
        yd = y1 + 116
    for k, (x, y) in pts.items():
        hot = k.startswith("Th")
        dy = -16 if y < 240 else 18
        ctx.text(x, y + dy, lab(k), k, "c", 9, "ink" if hot else "dim", hot)
    ctx.text(280, yd, f"A = {ctx.val('Ar')}  ·  U_k = {ctx.val('Uf')}", "Ar", "c", 9.5)
    ctx.text(280, yd + 24, f"Q̇ = {ctx.val('Q')}", "Q", "c", 10.5, "ink", True)
    # sıcaklık profili
    gx0, gy0, gx1, gy1 = 610, 440, 960, 90
    prof = HT.hx_profile(v, r, 60)
    lo, hi = v["Tci"], v["Thi"]
    pad = (hi - lo) * 0.06
    X, Yt = linmap(0, 1, gx0, gx1), linmap(lo - pad, hi + pad, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yt, [0, 0.5, 1], nice(lo - pad, hi + pad, 5),
          _tr(ctx, "boy (sıcak giriş → çıkış)", "length (hot in → out)"), "T, °C", 3, 4)
    ctx.poly([(X(x), Yt(th)) for x, th, _tc in prof], "Thi", "ink")
    ctx.poly([(X(x), Yt(tc)) for x, _th, tc in prof], "Tco", "dim", style=DASH)
    th0, th1 = prof[0][1], prof[-1][1]
    tc0, tc1 = prof[0][2], prof[-1][2]
    for x, T, k in ((0, th0, "Thi"), (1, th1, "Tho")):
        ctx.circle(X(x), Yt(T), 4.5, k, "ink", "ink")
    c0, c1 = ("Tci", "Tco") if kind == 1 else ("Tco", "Tci")
    ctx.circle(X(0), Yt(tc0), 4.5, c0, "dim", "bg")
    ctx.circle(X(1), Yt(tc1), 4.5, c1, "dim", "bg")
    for x, a, b, nm in ((0.04, th0, tc0, "ΔT₁"), (0.96, th1, tc1, "ΔT₂")):
        if abs(Yt(a) - Yt(b)) > 24:
            ctx.dim(X(x), Yt(a), X(x), Yt(b), "", "dTlm")
            ctx.text(X(x) + (10 if x < 0.5 else -10), (Yt(a) + Yt(b)) / 2, nm, "dTlm", "l" if x < 0.5 else "r", 9)
    if kind > 2:
        ctx.text(gx1, gy1 - 14, _tr(ctx, "eğri biçimi temsili", "curve shape indicative"), None, "r", 8)
    ctx.text(gx0, 500, f"ε = {ctx.val('eps')}  ·  NTU = {ctx.val('NTU')}  ·  C_r = {ctx.val('Cr')}", "eps", "l", 9.5)
    ctx.text(gx0, 526, f"ΔT_lm = {ctx.val('dTlm')}  ·  F = {ctx.val('F')}", "F", "l", 9.5)

    ctx.part("Thi", *pts["Thi"], pts["Thi"][0] + 44, pts["Thi"][1] - 36)
    ctx.part("Tho", *pts["Tho"], pts["Tho"][0] + 40, pts["Tho"][1] + 40)
    ctx.part("Tci", *pts["Tci"], pts["Tci"][0] - 50, pts["Tci"][1] - 30)
    ctx.part("Tco", *pts["Tco"], pts["Tco"][0] - 40, pts["Tco"][1] + 40)
    ctx.part("Q", 236, yd + 24, 200, yd + 62)
    ctx.part("Ar", 196, yd, 140, yd + 10)
    ctx.part("dTlm", X(0.04), Yt(th0) * 0.3 + Yt(tc0) * 0.7, X(0.04) + 50, Yt(th0) * 0.3 + Yt(tc0) * 0.7 + 30)
    ctx.part("eps", gx0 - 4, 500, gx0 - 40, 476)
    ctx.part("F", gx0 + 190, 526, gx0 + 230, 550)


# ================================================================ taşınım
def _profile_arrows(ctx, x, y0, y1, L, key, lam):
    R = (y1 - y0) / 2
    yc = (y0 + y1) / 2
    prof = lambda e: (1 - e * e) if lam else max(0.0, 1 - abs(e)) ** (1 / 7)
    ctx.poly([(x + prof(-1 + k / 20) * L, yc + (-1 + k / 20) * R) for k in range(41)], key, "ink")
    ctx.line(x, y0, x, y1, key, "line")
    for k in range(-3, 4):
        e = k / 4
        if prof(e) * L > 14:
            ctx.arrow(x, yc + e * R, x + prof(e) * L, yc + e * R, key, "dim", 8)


def convection(ctx):
    v, r = ctx.v, ctx.r
    case = round(v["case"])
    hot = v["Ts"] >= v["Tinf"]
    sgn = 1 if hot else -1
    if case == 1:
        x0, x1, ya, yb = 80, 620, 200, 400
        for y in (ya - 16, yb):
            p = _rectp(x0, y, x1 - x0, 16)
            ctx.path(p, "Ts", "fill", "line")
            ctx.hatch(p, "Ts" if ctx.on("Ts") else None, 8)
        ctx.rect(x0, ya, x1 - x0, yb - ya, "Tinf", "faint", "bg2")
        _profile_arrows(ctx, 130, ya, yb, 110, "V", r["Re"] < 2300)
        ctx.poly([(260 + k * 9, ya + 6 + 60 * math.sqrt(k / 40)) for k in range(41)], "h", "dim", style=DASH)
        ctx.poly([(260 + k * 9, yb - 6 - 60 * math.sqrt(k / 40)) for k in range(41)], "h", "dim", style=DASH)
        ctx.text(470, ya + 80, _tr(ctx, "ısıl sınır tabaka", "thermal boundary layer"), "h", "c", 8.5)
        for x in range(300, 600, 60):
            if hot:
                ctx.arrow(x, ya + 2, x, ya + 26, "Q", "ink", 8)
                ctx.arrow(x, yb - 2, x, yb - 26, "Q", "ink", 8)
            else:
                ctx.arrow(x, ya + 26, x, ya + 2, "Q", "ink", 8)
                ctx.arrow(x, yb - 26, x, yb - 2, "Q", "ink", 8)
        ctx.text(x1, ya - 30, f"T_s = {_t(ctx, v['Ts'])}", "Ts", "r", 9)
        ctx.text(450, (ya + yb) / 2 + 10, f"T_m = {_t(ctx, v['Tinf'])}", "Tinf", "c", 9.5, "ink")
        ctx.dim(x1 + 24, ya, x1 + 24, yb, "", "D")
        ctx.text(x1 + 34, (ya + yb) / 2, ctx.lab("D"), "D", "l", 9.5)
        ctx.dim(x0, yb + 50, x1, yb + 50, ctx.lab("L"), "L", side=1)
        ctx.text(130, ya - 30, ctx.lab("V"), "V", "c", 9.5)
        P = {"V": (200, (ya + yb) / 2, 180, ya - 50), "D": (x1 + 24, ya + 40, x1 + 50, ya - 10),
             "L": (x0 + 100, yb + 50, x0 + 80, yb + 84), "Tinf": (400, (ya + yb) / 2 + 10, 370, (ya + yb) / 2 + 60),
             "Ts": (x1 - 40, ya - 8, x1 - 20, ya - 56), "Q": (480, yb - 14, 510, yb + 30), "h": (330, ya + 30, 320, ya + 70)}
    elif case == 2:
        x0, x1, yp = 120, 600, 400
        p = _rectp(x0, yp, x1 - x0, 18)
        ctx.path(p, "Ts", "fill", "line")
        ctx.hatch(p, "Ts" if ctx.on("Ts") else None, 8)
        Re = r["Re"]
        xcr = min(1.0, 5e5 / Re) if Re > 0 else 1.0
        dmax = 90
        lam = lambda xi: 0.55 * dmax * math.sqrt(xi)
        tur = lambda xi: dmax * xi ** 0.8
        pts = []
        for k in range(81):
            xi = k / 80
            d = lam(xi) if xi <= xcr else max(lam(xcr), tur(xi) * (1 if xcr < 1 else 0) + lam(xcr) * 0.2)
            pts.append((x0 + (x1 - x0) * xi, yp - d))
        ctx.poly(pts, "h", "dim", style=DASH)
        if xcr < 1:
            xc = x0 + (x1 - x0) * xcr
            ctx.line(xc, yp, xc, yp - 120, None, "faint", style=DOT)
            ctx.text(xc, yp - 130, "x_kr", None, "c", 9)
            ctx.text((x0 + xc) / 2, yp - 14, _tr(ctx, "laminer", "laminar"), None, "c", 8.5)
            ctx.text((xc + x1) / 2, yp - 14, _tr(ctx, "türbülanslı", "turbulent"), None, "c", 8.5)
        for k in range(4):
            y = yp - 40 - 50 * k
            ctx.arrow(40, y, 105, y, "V", "ink", 9)
        ctx.text(72, yp - 230, ctx.lab("V"), "V", "c", 9.5)
        ctx.text(72, yp - 254, f"T_∞ = {_t(ctx, v['Tinf'])}", "Tinf", "c", 9)
        for x in range(180, 600, 70):
            if hot:
                ctx.arrow(x, yp - 2, x, yp - 30, "Q", "ink", 8)
            else:
                ctx.arrow(x, yp - 30, x, yp - 2, "Q", "ink", 8)
        ctx.text(x1, yp + 36, f"T_s = {_t(ctx, v['Ts'])}", "Ts", "r", 9)
        ctx.dim(x0, yp + 70, x1, yp + 70, ctx.lab("L"), "L", side=1)
        ctx.text(x0, yp + 36, f"W = {_f(ctx, v['W'])} m", None, "l", 9)
        P = {"V": (90, yp - 140, 60, yp - 190), "L": (x0 + 80, yp + 70, x0 + 60, yp + 104),
             "Tinf": (40, yp - 254, 30, yp - 290), "Ts": (x1 - 30, yp + 9, x1 + 20, yp + 50),
             "Q": (390, yp - 20, 420, yp - 70), "h": (x0 + 200, yp - 60, x0 + 200, yp - 140)}
    elif case == 3:
        cx, cy, R = 360, 300, 80
        Re = r["Re"]
        for k in range(-4, 5):
            if k == 0:
                continue
            y0_ = 46 * k
            pts = []
            for j in range(81):
                x = -280 + 560 * j / 80
                ys = y0_ + math.copysign(R * R / max(abs(y0_) * 3, 1), y0_) * math.exp(-(x / (1.6 * R)) ** 2) * 1.6
                pts.append((cx + x, cy + ys))
            ctx.poly(pts, "V", "faint")
        for k in range(-2, 3):
            ctx.arrow(cx - 300, cy + 46 * k, cx - 230, cy + 46 * k, "V", "ink", 9)
        ctx.poly([(cx + R * 0.9, cy - R * 0.5), (cx + 2.6 * R, cy - R * 0.7), (cx + 3.2 * R, cy - R * 0.3)], None, "dim",
                 style=DASH)
        ctx.poly([(cx + R * 0.9, cy + R * 0.5), (cx + 2.6 * R, cy + R * 0.7), (cx + 3.2 * R, cy + R * 0.3)], None, "dim",
                 style=DASH)
        ctx.text(cx + 2.4 * R, cy, _tr(ctx, "iz bölgesi", "wake"), None, "c", 8.5)
        c = QPainterPath()
        c.addEllipse(QPointF(cx, cy), R, R)
        ctx.path(c, "Ts", "fill", "line")
        ctx.hatch(c, "Ts" if ctx.on("Ts") else None, 9)
        for a in range(0, 360, 45):
            b = math.radians(a)
            p0 = (cx + (R + 4) * math.cos(b), cy + (R + 4) * math.sin(b))
            p1 = (cx + (R + 28) * math.cos(b), cy + (R + 28) * math.sin(b))
            ctx.arrow(*(p0 + p1) if hot else (p1 + p0), "Q", "ink", 8)
        ctx.dim(cx - R, cy + R + 60, cx + R, cy + R + 60, ctx.lab("D"), "D", side=1)
        ctx.ext(cx - R, cy, cx - R, cy + R + 66, "D")
        ctx.ext(cx + R, cy, cx + R, cy + R + 66, "D")
        ctx.text(cx - 300, cy - 4 * 46 - 30, ctx.lab("V"), "V", "l", 9.5)
        ctx.text(cx - 300, cy + 4 * 46 + 30, f"T_∞ = {_t(ctx, v['Tinf'])}", "Tinf", "l", 9)
        ctx.text(cx, cy, f"T_s = {_t(ctx, v['Ts'])}", "Ts", "c", 9, "ink", True)
        ctx.text(cx, cy + R + 100, f"L = {_f(ctx, v['L'])} m", "L", "c", 9)
        P = {"V": (cx - 260, cy + 46, cx - 290, cy + 100), "D": (cx + 30, cy + R + 60, cx + 60, cy + R + 94),
             "L": (cx + 50, cy + R + 100, cx + 90, cy + R + 120), "Tinf": (cx - 200, cy + 150, cx - 230, cy + 220),
             "Ts": (cx - R * 0.5, cy - R * 0.5, cx - R - 40, cy - R - 40), "Q": (cx, cy - R - 20, cx + 40, cy - R - 60),
             "h": (cx + R * 0.7, cy + R * 0.7, cx + R + 30, cy + R + 20)}
    elif case == 4:
        x0, y0, y1 = 300, 90, 530
        p = _rectp(x0 - 22, y0, 22, y1 - y0)
        ctx.path(p, "Ts", "fill", "line")
        ctx.hatch(p, "Ts" if ctx.on("Ts") else None, 8)
        H = y1 - y0
        dl = lambda s: 90 * (s / H) ** 0.25
        up = hot
        ys = [y0 + H * k / 60 for k in range(61)]
        pts = [(x0 + dl((y1 - y) if up else (y - y0)), y) for y in ys]
        ctx.poly(pts, "h", "dim", style=DASH)
        for k in range(1, 6):
            y = y1 - H * k / 6 if up else y0 + H * k / 6
            d = dl((y1 - y) if up else (y - y0))
            ctx.arrow(x0 + d * 0.45, y + (20 if up else -20), x0 + d * 0.45, y - (20 if up else -20), "Q", "ink", 8)
        ctx.text(x0 + 150, (y0 + y1) / 2, f"T_∞ = {_t(ctx, v['Tinf'])}", "Tinf", "l", 9.5)
        ctx.text(x0 - 40, y0 - 14, f"T_s = {_t(ctx, v['Ts'])}", "Ts", "r", 9)
        ctx.dim(x0 - 70, y0, x0 - 70, y1, "", "L")
        ctx.text(x0 - 80, (y0 + y1) / 2, ctx.lab("L"), "L", "r", 9.5)
        ctx.text(x0 + 150, (y0 + y1) / 2 + 26, _tr(ctx, "sınır tabaka", "boundary layer"), "h", "l", 8.5)
        P = {"L": (x0 - 70, y0 + 60, x0 - 110, y0 + 20), "Tinf": (x0 + 150, (y0 + y1) / 2, x0 + 170, (y0 + y1) / 2 - 40),
             "Ts": (x0 - 11, y0 + 40, x0 - 60, y0 + 20), "Q": (x0 + 30, (y0 + y1) / 2, x0 + 80, (y0 + y1) / 2 - 60),
             "h": (x0 + dl(H * 0.8), y0 + H * 0.2, x0 + 140, y0 + 40)}
    else:
        cx, cy, R = 340, 420, 70
        for k in (-2, -1, 1, 2):
            pts = []
            for j in range(41):
                y = cy - R * 0.8 - 300 * j / 40 if hot else cy + R * 0.8 + 140 * j / 40
                w = R * (1.1 - 0.6 * j / 40) * (abs(k) / 2)
                pts.append((cx + math.copysign(w, k), y))
            ctx.poly(pts, "h", "dim", style=DASH)
        for k in range(3):
            y = cy - R - 40 - 80 * k if hot else cy + R + 30 + 40 * k
            ctx.arrow(cx, y + (30 if hot else -20), cx, y - (10 if hot else -30), "Q", "ink", 9)
        c = QPainterPath()
        c.addEllipse(QPointF(cx, cy), R, R)
        ctx.path(c, "Ts", "fill", "line")
        ctx.hatch(c, "Ts" if ctx.on("Ts") else None, 9)
        ctx.dim(cx - R, cy + R + 40, cx + R, cy + R + 40, ctx.lab("D"), "D", side=1)
        ctx.ext(cx - R, cy, cx - R, cy + R + 46, "D")
        ctx.ext(cx + R, cy, cx + R, cy + R + 46, "D")
        ctx.text(cx, cy, f"T_s = {_t(ctx, v['Ts'])}", "Ts", "c", 9, "ink", True)
        ctx.text(cx + 140, cy - 160, f"T_∞ = {_t(ctx, v['Tinf'])}", "Tinf", "l", 9.5)
        ctx.text(cx - 160, cy + R + 40, f"L = {_f(ctx, v['L'])} m", "L", "r", 9)
        ctx.text(cx + 60, cy - R - 200, _tr(ctx, "yükselen sıcak hava", "rising plume"), "h", "l", 8.5)
        P = {"D": (cx + 30, cy + R + 40, cx + 60, cy + R + 74), "L": (cx - 190, cy + R + 40, cx - 210, cy + R + 70),
             "Tinf": (cx + 140, cy - 160, cx + 170, cy - 200), "Ts": (cx - R * 0.6, cy + R * 0.6, cx - R - 50, cy + R),
             "Q": (cx, cy - R - 100, cx - 50, cy - R - 130), "h": (cx + 60, cy - R - 120, cx + 120, cy - R - 90)}
    # sağ bilgi
    px = 730
    ctx.text(px, 90, ctx.val("method"), None, "l", 9.5, "ink", True)
    ctx.text(px, 118, ctx.val("flow"), "Nu", "l", 9.5)
    ctx.text(px, 142, f"Pr = {ctx.val('Pr')}  ·  k = {ctx.val('k')}", None, "l", 9)
    ctx.text(px, 162, f"ν = {ctx.val('nu')}  ·  T_öz = {ctx.val('Tp')}", None, "l", 9)
    ctx.text(px, 200, f"Nu = {ctx.val('Nu')}", "Nu", "l", 12, "ink", True)
    ctx.text(px, 232, f"h = {ctx.val('h')}", "h", "l", 12, "ink", True)
    ctx.text(px, 266, f"Q̇ = {ctx.val('Q')}", "Q", "l", 10.5)
    ctx.text(px, 290, f"q″ = {ctx.val('qf')}  ·  A = {ctx.val('A')}", "Q", "l", 9)
    P["Nu"] = (px + 60, 200, px + 120, 180)
    for k, (ax, ay, bx, by) in P.items():
        ctx.part(k, ax, ay, bx, by)


# ================================================================ ışınım
def _network(ctx, r, geo, n, y, x0=70, x1=960):
    """Işınım direnç ağı: E_b1 – yüzey – uzay – [kalkan …] – yüzey – E_b2."""
    seq = []
    if geo == 4:
        seq = [("ε", "e1"), ("sp", None)]
    else:
        seq = [("s1", "e1"), ("sp", None)]
        for k in range(min(n, 3)):
            seq += [("sh", "es"), ("node", "n"), ("sh", "es"), ("sp", None)]
        seq += [("s2", "e2")]
    res = [s for s in seq if s[0] != "node"]
    step = (x1 - x0) / len(res)
    x = x0
    ctx.circle(x, y, 5, "T1", "ink", "ink")
    ctx.text(x, y - 18, "E_b1", "T1", "c", 9)
    for kind, key in seq:
        if kind == "node":
            ctx.circle(x, y, 5, "n", "ink", "ink")
            ctx.text(x, y + 22, "E_bk", "n", "c", 8.5)
            continue
        _zig(ctx, x + 4, x + step - 4, y, key, 6, 6)
        lab = {"s1": "(1−ε₁)/ε₁A₁", "s2": "(1−ε₂)/ε₂A₂", "sh": "(1−ε_k)/(ε_k·A_k)", "sp": "1/A·F", "ε": "1/ε₁A₁"}[kind]
        ctx.text(x + step / 2, y - 18, lab, key, "c", 8)
        x += step
        ctx.circle(x, y, 3.5, None, "ink", "bg")
    ctx.circle(x1, y, 5, "T2", "ink", "ink")
    ctx.text(x1, y + 20, "E_b2", "T2", "c", 9)
    if n > 3 and geo != 4:
        ctx.text((x0 + x1) / 2, y + 40, _tr(ctx, f"(çizimde 3 kalkan; hesapta {n})", f"(3 shields drawn; {n} computed)"),
                 None, "c", 8)
    ctx.arrow(x0 + 30, y + 30, x0 + 110, y + 30, "Q", "dim", 9)
    ctx.text(x0 + 120, y + 30, "Q̇", "Q", "l", 9.5)


def radiation(ctx):
    v, r = ctx.v, ctx.r
    geo, n = round(v["geo"]), r["n_sh"]
    nd = min(n, 3)
    P = {}
    if geo == 1:
        y0, y1 = 80, 400
        for x, key in ((120, "T1"), (510, "T2")):
            p = _rectp(x, y0, 34, y1 - y0)
            ctx.path(p, key, "fill", "line")
            ctx.hatch(p, key if ctx.on(key) else None, 8)
        for k in range(nd):
            x = 154 + (510 - 154) * (k + 1) / (nd + 1)
            ctx.rect(x - 2, y0 + 20, 4, y1 - y0 - 40, "es", "ink", "bg2")
        xs = [154] + [154 + (510 - 154) * (k + 1) / (nd + 1) for k in range(nd)] + [510]
        for a, b in zip(xs, xs[1:]):
            for yy in (170, 300):
                _wave(ctx, a + 8, yy, b - 8, yy, "Q", 4, 3)
        ctx.text(137, y1 + 22, f"T₁ = {_t(ctx, v['T1'])}", "T1", "c", 9)
        ctx.text(527, y1 + 22, f"T₂ = {_t(ctx, v['T2'])}", "T2", "c", 9)
        ctx.text(137, y0 - 14, ctx.lab("e1"), "e1", "c", 9)
        ctx.text(527, y0 - 14, ctx.lab("e2"), "e2", "c", 9)
        if nd:
            ctx.text(332, y0 + 4, f"n = {n} · {ctx.lab('es')}", "es", "c", 9)
        P = {"T1": (137, 360, 90, 430), "T2": (527, 360, 580, 430), "e1": (154, 110, 200, 60), "e2": (510, 110, 470, 60),
             "Q": (xs[0] + 40, 170, xs[0] + 50, 220)}
        if nd:
            sx = xs[1]
            P["es"] = (sx, 360, sx + 30, 420)
            P["n"] = (xs[-2], 120, xs[-2] + 30, 60)
    elif geo in (2, 3):
        cx, cy, R2 = 330, 240, 160
        R1 = max(30.0, R2 * v["D1"] / v["D2"])
        out = _ring(cx, cy, R2 + 18, R2)
        ctx.path(out, "T2", "fill", "line")
        ctx.hatch(out, "T2" if ctx.on("T2") else None, 7)
        rs = [R1 + (R2 - R1) * (k + 1) / (nd + 1) for k in range(nd)]
        for rr in rs:
            ctx.circle(cx, cy, rr, "es", "ink", None)
        inner = QPainterPath()
        inner.addEllipse(QPointF(cx, cy), R1, R1)
        ctx.path(inner, "T1", "fill", "line")
        ctx.hatch(inner, "T1" if ctx.on("T1") else None, 7)
        if geo == 3:
            for RR in (R1, R2):
                e = QPainterPath()
                e.addEllipse(QPointF(cx, cy), RR, RR * 0.28)
                ctx.path(e, None, None, "faint", DASH)
        for a in (20, 140, 260):
            b = math.radians(a)
            _wave(ctx, cx + (R1 + 6) * math.cos(b), cy - (R1 + 6) * math.sin(b), cx + (R2 - 6) * math.cos(b),
                  cy - (R2 - 6) * math.sin(b), "Q", 3, 3)
        ctx.text(cx, cy, f"T₁ = {_t(ctx, v['T1'])}", "T1", "c", 9, "ink", True)
        ctx.text(cx, cy + R2 + 40, f"T₂ = {_t(ctx, v['T2'])}  ·  D₁ = {_f(ctx, v['D1'])} · D₂ = {_f(ctx, v['D2'])} mm",
                 "T2", "c", 9)
        ctx.text(cx - R1 - 10, cy - R1 - 6, ctx.lab("e1"), "e1", "r", 9)
        ctx.text(cx + R2 + 26, cy - R2 + 30, ctx.lab("e2"), "e2", "l", 9)
        if nd:
            ctx.text(cx + R2 + 26, cy + 20, f"n = {n} · {ctx.lab('es')}", "es", "l", 9)
        P = {"T1": (cx - R1 * 0.5, cy + R1 * 0.5, cx - R1 - 30, cy + R1 + 30),
             "T2": (cx + (R2 + 9) * 0.7, cy + (R2 + 9) * 0.7, cx + R2 + 40, cy + R2 + 20),
             "e1": (cx - R1 * 0.7, cy - R1 * 0.7, cx - R1 - 60, cy - R1 - 40),
             "e2": (cx + R2 * 0.7, cy - R2 * 0.7, cx + R2 + 40, cy - R2 - 10),
             "Q": (cx + (R1 + R2) / 2 * 0.94, cy - (R1 + R2) / 2 * 0.34, cx + R2 - 10, cy - 40)}
        if nd:
            P["es"] = (cx - rs[0] * 0.707, cy + rs[0] * 0.707, cx - R2 - 10, cy + R2 * 0.7)
            P["n"] = (cx - rs[-1], cy, cx - R2 - 40, cy)
    else:
        x0, y0, x1, y1 = 90, 70, 570, 400
        outer = _rectp(x0 - 18, y0 - 18, x1 - x0 + 36, y1 - y0 + 36)
        outer.addRect(QRectF(x0, y0, x1 - x0, y1 - y0))
        outer.setFillRule(Qt.FillRule.OddEvenFill)
        ctx.path(outer, "T2", "fill", "line")
        ctx.hatch(outer, "T2" if ctx.on("T2") else None, 9)
        cx, cy, R = 330, 250, 55
        c = QPainterPath()
        c.addEllipse(QPointF(cx, cy), R, R)
        ctx.path(c, "T1", "fill", "line")
        for a in range(0, 360, 45):
            b = math.radians(a)
            _wave(ctx, cx + (R + 6) * math.cos(b), cy + (R + 6) * math.sin(b), cx + (R + 70) * math.cos(b),
                  cy + (R + 70) * math.sin(b), "Q", 3, 2)
        for k in range(3):                                         # taşınım kıvrımları
            xx = cx - 30 + 30 * k
            ctx.poly([(xx + 6 * math.sin(j / 4), cy - R - 20 - 4 * j) for j in range(20)], "Qt", "dim", style=DASH)
        ctx.text(cx, cy + R + 96, f"T₁ = {_t(ctx, v['T1'])} · {ctx.lab('e1')}", "T1", "c", 9)
        ctx.text(x1 - 10, y0 + 18, f"T₂ = {_t(ctx, v['T2'])}", "T2", "r", 9)
        ctx.text(x0 + 10, y0 + 18, f"h_c = {_f(ctx, v['hc'])} W/m²K", "Qt", "l", 9)
        P = {"T1": (cx - R * 0.6, cy + R * 0.6, cx - R - 60, cy + R + 50), "T2": (x1 + 9, y1 - 60, x1 + 50, y1 - 20),
             "e1": (cx + R * 0.7, cy + R * 0.7, cx + R + 40, cy + R + 70), "Q": (cx + R + 40, cy, cx + R + 100, cy - 40),
             "Qt": (cx + 30, cy - R - 60, cx + 70, cy - R - 100)}
    _network(ctx, r, geo, n, 500)
    px = 680
    ctx.text(px, 90, f"Q̇ = {ctx.val('Q')}", "Q", "l", 12, "ink", True)
    ctx.text(px, 120, f"q″ = {ctx.val('qf')}", "Q", "l", 9.5)
    ctx.text(px, 146, f"h_r = {ctx.val('hr')}", "hr", "l", 9.5)
    if geo != 4:
        ctx.text(px, 180, f"{_tr(ctx, 'kalkansız', 'no shield')} Q̇₀ = {ctx.val('Q0')}", "Q0", "l", 9.5)
        ctx.text(px, 204, f"{_tr(ctx, 'azalma', 'reduction')} {ctx.val('red')}", "Q0", "l", 9.5)
        ctx.text(px, 228, f"T_k: {ctx.val('Tsh')}", "n", "l", 9)
    else:
        ctx.text(px, 180, f"Q̇_t = {ctx.val('Qc')}", "Qt", "l", 9.5)
        ctx.text(px, 204, f"Q̇_top = {ctx.val('Qt')}", "Qt", "l", 10.5, "ink", True)
    P["hr"] = (px - 4, 146, px - 40, 176)
    if geo != 4:
        P["Q0"] = (px + 160, 180, px + 220, 160)
    else:                                       # küçük cisimde kalkan yok: Q̇₀ = Q̇, balon Q̇ satırını gösterir
        P["Q0"] = (px + 170, 90, px + 230, 64)
    for k, (ax, ay, bx, by) in P.items():
        ctx.part(k, ax, ay, bx, by)


# ================================================================ toplu kapasite
def lumped(ctx):
    v, r = ctx.v, ctx.r
    shape = round(v["shape"])
    cx, cy = 220, 270
    P = {}
    if shape == 1:
        R = 110
        c = QPainterPath()
        c.addEllipse(QPointF(cx, cy), R, R)
        ctx.path(c, "Ti", "fill", "line")
        e = QPainterPath()
        e.addEllipse(QPointF(cx, cy), R, R * 0.3)
        ctx.path(e, None, None, "faint", DASH)
        ctx.dim(cx - R, cy + R + 40, cx + R, cy + R + 40, ctx.lab("D"), "D", side=1)
        ctx.ext(cx - R, cy, cx - R, cy + R + 46, "D")
        ctx.ext(cx + R, cy, cx + R, cy + R + 46, "D")
        P["D"] = (cx + 40, cy + R + 40, cx + 70, cy + R + 74)
        rim = lambda a: (cx + (R + 6) * math.cos(a), cy + (R + 6) * math.sin(a))
    elif shape == 2:
        w, h = 260, 120
        ctx.rect(cx - w / 2, cy - h / 2, w, h, "Ti", "line", "fill")
        for x in (cx - w / 2, cx + w / 2):
            e = QPainterPath()
            e.addEllipse(QPointF(x, cy), 22, h / 2)
            ctx.path(e, "Ti", "fill" if x > cx else None, "line")
        ctx.dim(cx + w / 2 + 50, cy - h / 2, cx + w / 2 + 50, cy + h / 2, "", "D")
        ctx.text(cx + w / 2 + 60, cy + 30, ctx.lab("D"), "D", "l", 9)
        ctx.dim(cx - w / 2, cy + h / 2 + 50, cx + w / 2, cy + h / 2 + 50, ctx.lab("Lc_"), "Lc_", side=1)
        P["D"] = (cx + w / 2 + 50, cy - 20, cx + w / 2 + 80, cy - 60)
        P["Lc_"] = (cx - w / 4, cy + h / 2 + 50, cx - w / 4 - 30, cy + h / 2 + 80)
        rim = lambda a: (cx + (w / 2 + 26) * math.cos(a), cy + (h / 2 + 6) * math.sin(a))
    elif shape == 3:
        w, h = 60, 280
        p = _rectp(cx - w / 2, cy - h / 2, w, h)
        ctx.path(p, "Ti", "fill", "line")
        ctx.hatch(p, None, 10)
        ctx.dim(cx - w / 2, cy + h / 2 + 30, cx + w / 2, cy + h / 2 + 30, "", "b")
        ctx.text(cx + w / 2 + 10, cy + h / 2 + 30, ctx.lab("b"), "b", "l", 9)
        P["b"] = (cx, cy + h / 2 + 30, cx - 50, cy + h / 2 + 56)
        rim = lambda a: (cx + (w / 2 + 6) * (1 if math.cos(a) >= 0 else -1), cy + (h / 2 - 20) * math.sin(a))
    else:
        path = QPainterPath()
        for k in range(73):
            a = 2 * math.pi * k / 72
            rr = 100 + 18 * math.sin(3 * a) + 8 * math.cos(5 * a)
            pt = QPointF(cx + rr * math.cos(a), cy + rr * math.sin(a))
            path.moveTo(pt) if k == 0 else path.lineTo(pt)
        path.closeSubpath()
        ctx.path(path, "Ti", "fill", "line")
        ctx.text(cx, cy + 40, f"V = {_f(ctx, v['V'])} cm³ · A_s = {_f(ctx, v['As'])} cm²", None, "c", 9)
        rim = lambda a: (cx + 130 * math.cos(a), cy + 130 * math.sin(a))
    heating = v["Tinf"] > v["Ti"]
    for a in range(0, 360, 40):
        b = math.radians(a + 20)
        p0 = rim(b)
        p1 = (p0[0] + 40 * math.cos(b), p0[1] + 40 * math.sin(b))
        ctx.arrow(*(p1 + p0) if heating else (p0 + p1), "h", "dim", 8)
    ctx.text(cx, cy - 8, f"T_i = {_t(ctx, v['Ti'])}", "Ti", "c", 9.5, "ink", True)
    ctx.text(30, 60, f"T_∞ = {_t(ctx, v['Tinf'])} · h = {ctx.val('h')}", "Tinf", "l", 9.5)
    ctx.text(30, 84, f"{HT.LUMP_MATS[round(v['mat']) - 1][0][0 if ctx.is_tr else 1]}" if round(v["mat"]) > 0 else
             f"ρ = {_f(ctx, v['rho'])} · c = {_f(ctx, v['c'])} · λ = {_f(ctx, v['k'])}", None, "l", 9)
    ctx.text(30, 560, f"Bi = {ctx.val('Bi')}", "Bi", "l", 9.5)
    ctx.text(170, 560, f"L_c = V/A_s = {ctx.val('Lc')}", "Lc", "l", 9.5)
    ctx.text(360, 560, f"m = {ctx.val('mass')}", None, "l", 9.5)
    # T – t eğrisi
    gx0, gy0, gx1, gy1 = 500, 470, 960, 90
    tau, Ti, Tf = r["tau"], v["Ti"], v["Tinf"]
    tmax = max(4 * tau, 1.15 * r["tend"])
    unit, div = ("s", 1) if tmax < 600 else ("dk", 60) if tmax < 36000 else ("h", 3600)
    if not ctx.is_tr and unit == "dk":
        unit = "min"
    lo, hi = min(Ti, Tf), max(Ti, Tf)
    pad = (hi - lo) * 0.06
    X, Yt = linmap(0, tmax / div, gx0, gx1), linmap(lo - pad, hi + pad, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yt, nice(0, tmax / div), nice(lo - pad, hi + pad, 5),
          f"t, {unit}", "T, °C", 4, 4)
    T = lambda t: Tf + (Ti - Tf) * math.exp(-t / tau)
    ctx.poly([(X(tmax * k / 80 / div), Yt(T(tmax * k / 80))) for k in range(81)], "Tend", "ink")
    ctx.line(gx0, Yt(Tf), gx1, Yt(Tf), "Tinf", "dim", style=DASH)
    ctx.line(X(tau / div), gy0, X(tau / div), Yt(T(tau)), "tau", "faint", style=DOT)
    ctx.circle(X(tau / div), Yt(T(tau)), 4, "tau", "ink", "bg")
    ctx.text(X(tau / div) + 8, Yt(T(tau)) - 12, f"τ = {ctx.val('tau')} (%36,8)" if ctx.is_tr else
             f"τ = {ctx.val('tau')} (36.8 %)", "tau", "l", 9)
    te, Te = r["tend"], r["Tend"]
    ctx.line(X(te / div), gy0, X(te / div), Yt(Te), "tend", "faint", style=DASH)
    ctx.line(gx0, Yt(Te), X(te / div), Yt(Te), "Tend", "faint", style=DASH)
    ctx.circle(X(te / div), Yt(Te), 5.5, "Tend", "ink", "ink")
    lab = f"t = {ctx.val('tend')} → T = {ctx.val('Tend')}"
    right = X(te / div) > (gx0 + gx1) / 2
    ctx.text(X(te / div) + (-10 if right else 10), Yt(Te) + (-16 if Ti > Tf else 18), lab, "tend", "r" if right else "l", 9)
    ctx.text(gx0, 540, f"Q = {ctx.val('Q')}  ·  Q/Q_max = {ctx.val('frac')}", "Q", "l", 9.5)

    P.update({"Ti": (cx - 40, cy + 20, cx - 160, cy + 160), "Tinf": (gx1 - 80, Yt(Tf), gx1 - 60, Yt(Tf) + 30),
              "h": (rim(math.radians(340))[0] + 20 * math.cos(math.radians(340)),
                    rim(math.radians(340))[1] + 20 * math.sin(math.radians(340)), cx + 200, 110),
              "tau": (X(tau / div), Yt(T(tau)), X(tau / div) - 30, Yt(T(tau)) - 40),
              "Tend": (X(te / div), Yt(Te), X(te / div) + 30, Yt(Te) + 40),
              "tend": (X(te / div), gy0, X(te / div) + 30, gy0 - 30), "Bi": (28, 560, 12, 594),
              "Lc": (200, 560, 220, 594),
              "Q": (gx0 - 4, 540, gx0 - 40, 570)})
    for k, (ax, ay, bx, by) in P.items():
        ctx.part(k, ax, ay, bx, by)


HEAT_DIAGRAMS = {
    "composite_wall": (composite, ["d1", "d2", "d3", "d4", "Ti", "To", "Tsi", "Tse", "Tdew", "q", "U", "Umax", "dreq"]),
    "pipe_insulation": (pipe_ins, ["Do", "tins", "D2", "Tf", "Ts", "Ta", "q", "q0", "rcr", "eff"]),
    "fin": (fin, ["L", "t", "W", "N", "s", "h", "Tb", "Tinf", "Ttip", "Q", "eta", "Rth"]),
    "heat_exchanger": (hx, ["Thi", "Tho", "Tci", "Tco", "Q", "Ar", "dTlm", "eps", "F"]),
    "convection": (convection, ["V", "D", "L", "Tinf", "Ts", "h", "Nu", "Q"]),
    "radiation": (radiation, ["T1", "T2", "e1", "e2", "n", "es", "Q", "Q0", "hr"]),
    "lumped": (lumped, ["D", "Lc", "Ti", "Tinf", "h", "tau", "Tend", "tend", "Bi", "Q"]),
}
