"""Termodinamik çevrimlerin 2B çizimleri: Rankine (tesis şeması + T–s, doyma eğrisi IF97), Otto / Diesel (p–v),
Brayton (gaz türbini şeması + T–s)."""
import math

from PyQt6.QtCore import Qt

from .calc import steam
from .calc.base import fmt
from .diagrams_elem import nice

K0 = 273.15
DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def dome():
    """Doyma eğrisi (s kJ/kgK, T °C): sıvı kolu, kritik nokta, buhar kolu."""
    liq, vap = [], []
    for k in range(0, 63):
        T = 273.16 + k * (623.15 - 273.16) / 62
        p = steam.psat(T)
        liq.append((steam.region1(p, T)[1], T - K0))
        vap.append((steam.region2(p, T)[1], T - K0))
    crit = (4.412, steam.TC - K0)
    return liq + [crit] + vap[::-1]


def _axes(ctx, x0, y0, x1, y1, xl, yl, X=None, Y=None, xr=None, yr=None):
    """Oklu eksenler; X / Y eşlemesi ve (alt, üst) aralığı verilirse bölme çizgileri ve sayıları."""
    ctx.arrow(x0, y0, x1 + 18, y0, None, "dim", 9)
    ctx.arrow(x0, y0, x0, y1 - 18, None, "dim", 9)
    ctx.text(x1 + 22, y0, xl, None, "l", 10)
    ctx.text(x0, y1 - 30, yl, None, "c", 10)
    if X is not None and xr:
        for t in nice(*xr, 5):
            x = X(t)
            if x0 + 1 <= x <= x1:
                ctx.line(x, y0, x, y0 + 5, None, "dim")
                ctx.text(x, y0 + 15, fmt(t, ctx.is_tr, 4), None, "c", 8)
    if Y is not None and yr:
        for t in nice(*yr, 5):
            y = Y(t)
            if y1 <= y <= y0 - 1:
                ctx.line(x0 - 5, y, x0, y, None, "dim")
                ctx.text(x0 - 8, y, fmt(t, ctx.is_tr, 4), None, "r", 8)


def _num(ctx, x, y, n, key=None):
    ctx.circle(x, y, 9, key, "line", "bg")
    ctx.text(x, y, str(n), key, "c", 9, "ink", True)


# ---------------------------------------------------------------- Rankine
def rankine(ctx):
    v, r = ctx.v, ctx.r
    # tesis şeması (sol)
    bx, by = 70, 110                                           # kazan
    ctx.rect(bx, by, 110, 170, "qin" if ctx.on("qin", "Tb") else None, "line", "bg2")
    for k in range(5):
        y = by + 30 + 26 * k
        ctx.poly([(bx + 15, y), (bx + 95, y), (bx + 95, y + 13), (bx + 15, y + 13)], "Tb", "faint")
    ctx.text(bx + 55, by - 14, _tr(ctx, "kazan", "boiler"), "qin", "c", 9.5)
    ctx.arrow(bx + 55, by + 210, bx + 55, by + 176, "qin", "ink", 10, w=2)
    ctx.text(bx + 55, by + 222, "q_g", "qin", "c", 10)
    tx0, tx1, ty = 270, 370, 150                               # türbin (genişleyen yamuk)
    ctx.poly([(tx0, ty - 25), (tx1, ty - 60), (tx1, ty + 60), (tx0, ty + 25)], "wt", "line", True, fill="bg2")
    ctx.line(tx1, ty, tx1 + 40, ty, "wt", "line", w=3)
    ctx.circle(tx1 + 62, ty, 22, "wt", "line", "bg2")
    ctx.text(tx1 + 62, ty, "G", "wt", "c", 10, "ink", True)
    ctx.text((tx0 + tx1) / 2, ty - 76, _tr(ctx, "türbin", "turbine"), "wt", "c", 9.5)
    cx0, cy0 = 290, 300                                        # yoğuşturucu
    ctx.rect(cx0, cy0, 120, 90, "Qout" if ctx.on("Qout") else None, "line", "bg2")
    for k in range(3):
        ctx.line(cx0 + 12, cy0 + 25 + 22 * k, cx0 + 108, cy0 + 25 + 22 * k, "Qout", "faint")
    ctx.text(cx0 + 60, cy0 + 106, _tr(ctx, "yoğuşturucu", "condenser"), "Qout", "c", 9.5)
    ctx.arrow(cx0 + 120, cy0 + 45, cx0 + 160, cy0 + 45, "Qout", "ink", 10, w=2)
    ctx.text(cx0 + 166, cy0 + 45, "Q̇_ç", "Qout", "l", 10)
    px, py = 160, 400                                          # pompa
    ctx.circle(px, py, 24, "wp", "line", "bg2")
    ctx.poly([(px - 18, py + 14), (px, py - 22), (px + 18, py + 14)], "wp", "line")
    ctx.text(px, py + 40, _tr(ctx, "pompa", "pump"), "wp", "c", 9.5)
    # borular ve durum numaraları
    ctx.poly([(bx + 110, by + 40), (tx0 - 20, by + 40), (tx0 - 20, ty), (tx0, ty)], "h3", "line")
    ctx.poly([(tx1 - 20, ty + 56), (tx1 - 20, cy0)], "h4", "line")
    ctx.poly([(cx0, cy0 + 75), (cx0 - 40, cy0 + 75), (cx0 - 40, py), (px + 24, py)], "h1", "line")
    ctx.poly([(px - 24, py), (bx + 55, py), (bx + 55, by + 170)], "h2", "line")
    _num(ctx, tx0 - 40, by + 40, 3, "h3")
    _num(ctx, tx1 - 20, cy0 - 30, 4, "h4")
    _num(ctx, cx0 - 40, cy0 + 110, 1, "h1")
    _num(ctx, bx + 55, py - 40, 2, "h2")

    # T–s diyagramı (sağ)
    gx0, gx1, gy0, gy1 = 560, 880, 520, 90
    Tmax = max(r["T1"] + 50, v["T3"] * 1.12, 420)
    X = lambda s: gx0 + (gx1 - gx0) * s / 9.5
    Y = lambda T: gy0 - (gy0 - gy1) * T / Tmax
    _axes(ctx, gx0, gy0, gx1, gy1, "s, kJ/(kg·K)", "T, °C", X, Y, (0, 9.5), (0, Tmax))
    ctx.poly([(X(s), Y(T)) for s, T in dome()], None, "faint")
    ctx.text(X(4.412), Y(374) - 12, _tr(ctx, "kritik nokta", "critical point"), None, "c", 8.5)
    pb, pc = v["pb"] / 10, v["pc"] / 1000
    # 2 → 3: kazan basıncında
    T2k, Tbk = r["T2"] + K0, r["Tb"] + K0
    hot = [(r["s2"], r["T2"])]
    for k in range(1, 21):
        T = T2k + (Tbk - 0.05 - T2k) * k / 20
        hot.append((steam.region1(pb, T)[1], T - K0))
    hot.append((steam.region2(pb, Tbk + 0.05)[1], r["Tb"]))
    for k in range(1, 21):
        T = Tbk + (v["T3"] + K0 - Tbk) * k / 20
        hot.append((steam.region2(pb, T)[1], T - K0))
    ctx.poly([(X(s), Y(T)) for s, T in hot], "qin", "ink")
    # 3 → 4 genişleme, 4 → 1 yoğuşma, 1 → 2 pompa
    ctx.line(X(r["s3"]), Y(v["T3"]), X(r["s4"]), Y(r["T4"]), "wt", "ink")
    ctx.line(X(r["s3"]), Y(v["T3"]), X(r["s3"]), Y(r["T1"]), "wt", "faint", style=DOT)
    cold = [(r["s4"], r["T4"]), (r["s1"], r["T1"])]
    ctx.poly([(X(s), Y(T)) for s, T in cold], "Qout", "ink")
    ctx.line(X(r["s1"]), Y(r["T1"]), X(r["s2"]), Y(r["T2"]), "wp", "ink")
    ctx.line(gx0, Y(r["Tb"]), X(steam.region1(pb, Tbk - 0.05)[1]), Y(r["Tb"]), "Tb", "faint", style=DASH)
    ctx.text(gx0 - 6, Y(r["Tb"]), "T_d", "Tb", "r", 9)
    for n, s, T, key, dx, dy in ((1, r["s1"], r["T1"], "h1", -14, 12), (2, r["s2"], r["T2"], "h2", -14, -12),
                                 (3, r["s3"], v["T3"], "h3", 14, -10), (4, r["s4"], r["T4"], "h4", 14, 12)):
        ctx.circle(X(s), Y(T), 4, key, "ink", "ink")
        ctx.text(X(s) + dx, Y(T) + dy, str(n), key, "c", 10, "ink", True)
    ctx.text(X(r["s3"]) - 8, Y(r["T1"]) + 14, "4s", "wt", "r", 8.5)
    ctx.text((gx0 + gx1) / 2, gy0 + 40, f"η = {ctx.val('eta')}   ·   x₄ = {ctx.val('x4')}", "eta", "c", 10, "ink", True)

    ctx.part("h3", tx0 - 40, by + 40, tx0 - 80, by - 10)
    ctx.part("h4", tx1 - 20, cy0 - 14, tx1 + 40, cy0 - 50)
    ctx.part("h1", cx0 - 40, cy0 + 120, cx0 - 90, cy0 + 150)
    ctx.part("h2", bx + 55, py - 30, bx + 10, py - 70)
    ctx.part("Tb", bx + 55, by + 120, bx - 20, by + 60)
    ctx.part("wt", (tx0 + tx1) / 2, ty, (tx0 + tx1) / 2 + 20, ty - 110)
    ctx.part("wp", px, py, px + 60, py + 60)
    ctx.part("qin", bx + 55, by + 195, bx + 10, by + 250)
    ctx.part("Qout", cx0 + 140, cy0 + 45, cx0 + 180, cy0 + 100)
    ctx.part("x4", X(r["s4"]), Y(r["T4"]), X(r["s4"]) + 40, Y(r["T4"]) + 60)
    ctx.part("eta", (gx0 + gx1) / 2 - 120, gy0 + 40, (gx0 + gx1) / 2 - 180, gy0 + 70)


# ---------------------------------------------------------------- Otto / Diesel
def otto(ctx):
    v, r = ctx.v, ctx.r
    k = v["k"]
    otto_ = round(v["mode"]) == 1
    v1, v2, v3 = r["v1"], r["v2"], r["v3"]
    p1, p2, p3, p4 = v["p1"], r["p2"], r["p3"], r["p4"]
    gx0, gx1, gy0, gy1 = 380, 870, 540, 70
    X = lambda vv: gx0 + (gx1 - gx0) * vv / (v1 * 1.08)
    Y = lambda p: gy0 - (gy0 - gy1) * p / (p3 * 1.08)
    _axes(ctx, gx0, gy0, gx1, gy1, "v, m³/kg", "p, bar", X, Y, (0, v1 * 1.08), (0, p3 * 1.08))
    comp = [(X(vv), Y(p1 * (v1 / vv) ** k)) for vv in [v1 - (v1 - v2) * t / 60 for t in range(61)]]
    exp_ = [(X(vv), Y(p3 * (v3 / vv) ** k)) for vv in [v3 + (v1 - v3) * t / 60 for t in range(61)]]
    ctx.poly(comp, "T2" if ctx.on("T2") else "p2", "ink")
    ctx.line(X(v2), Y(p2), X(v3), Y(p3), "T3" if ctx.on("T3") else ("rc" if ctx.on("rc") else "p3"), "ink",
             w=2.6 if ctx.on("p3", "T3", "rc") else 2)
    ctx.poly(exp_, "T4" if ctx.on("T4") else "p4", "ink")
    ctx.line(X(v1), Y(p4), X(v1), Y(p1), "p4", "ink")
    if ctx.on("wnet"):
        ctx.poly(comp + exp_, "wnet", "ink", True, fill="hl_fill")
    # ortalama efektif basınç dikdörtgeni
    ctx.line(X(v2), Y(r["mep"]), X(v1), Y(r["mep"]), "mep", "faint", style=DASH)
    ctx.text(X(v1) + 6, Y(r["mep"]), "p_e", "mep", "l", 9)
    for n, vv, p, dx, dy in ((1, v1, p1, 14, 10), (2, v2, p2, -14, 4), (3, v3, p3, 12 if not otto_ else -14, -10),
                             (4, v1, p4, 14, -6)):
        ctx.circle(X(vv), Y(p), 4, None, "ink", "ink")
        ctx.text(X(vv) + dx, Y(p) + dy, str(n), None, "c", 10, "ink", True)
    ctx.text(X(v2), gy0 + 30, "v₂", None, "c", 9)
    ctx.text(X(v1), gy0 + 30, "v₁", None, "c", 9)
    ctx.arrow(X(v2) - 40, (Y(p2) + Y(p3)) / 2, X(v2) - 6, (Y(p2) + Y(p3)) / 2, "T3", "ink", 9)
    ctx.text(X(v2) - 46, (Y(p2) + Y(p3)) / 2, "q_g", "T3", "r", 10)
    ctx.text((gx0 + gx1) / 2 + 60, gy1 + 10, f"{ctx.val('mode')}   ·   η = {ctx.val('eta')}", "eta", "c", 10.5, "ink", True)
    # silindir kesiti (sol): ÜÖN ve AÖN
    cx, top, W = 170, 120, 120
    hs = 300                                                   # strok (px) = v₁ − v₂
    hc = hs * v2 / (v1 - v2)
    ctx.rect(cx - W / 2 - 14, top - 14, W + 28, hc + hs + 70, None, "line", "bg2")
    ctx.rect(cx - W / 2, top, W, hc + hs + 70, None, "line", "bg")
    ctx.rect(cx - W / 2, top + hc, W, 46, "p2", "ink", "fill")
    ctx.rect(cx - W / 2, top + hc + hs, W, 46, None, "faint", None)
    ctx.line(cx + W / 2 + 18, top + hc, cx + W / 2 + 40, top + hc, None, "faint")
    ctx.line(cx + W / 2 + 18, top + hc + hs, cx + W / 2 + 40, top + hc + hs, None, "faint")
    ctx.text(cx + W / 2 + 46, top + hc, _tr(ctx, "ÜÖN", "TDC"), None, "l", 9)
    ctx.text(cx + W / 2 + 46, top + hc + hs, _tr(ctx, "AÖN", "BDC"), None, "l", 9)
    ctx.dim(cx - W / 2 - 34, top, cx - W / 2 - 34, top + hc, "v₂", None, -1)
    ctx.dim(cx - W / 2 - 34, top, cx - W / 2 - 34, top + hc + hs, "v₁", None, -1, 34)
    ctx.text(cx, top + hc + hs + 100, f"ε = {ctx.val('r')}", "p2", "c", 10)
    ctx.circle(cx, top - 26, 7, "T3", "ink", "bg")
    ctx.text(cx + 14, top - 26, _tr(ctx, "buji" if otto_ else "enjektör", "spark plug" if otto_ else "injector"), "T3",
             "l", 9)

    ctx.part("p2", X(v2), Y(p2), X(v2) + 50, Y(p2) + 30)
    ctx.part("T2", X((v1 + v2) / 2), Y(p1 * (v1 / ((v1 + v2) / 2)) ** k), X((v1 + v2) / 2) + 20, Y(p1 * 2) + 40)
    ctx.part("p3", X(v3), Y(p3), X(v3) + 60, Y(p3) - 10)
    ctx.part("T3", X(v2), (Y(p2) + Y(p3)) / 2, X(v2) + 50, (Y(p2) + Y(p3)) / 2)
    ctx.part("rc", X((v2 + v3) / 2), Y(p3), X((v2 + v3) / 2) + 30, Y(p3) + 40)
    ctx.part("p4", X(v1), Y(p4), X(v1) - 30, Y(p4) - 50)
    vm = v3 + (v1 - v3) * 0.4
    ctx.part("T4", X(vm), Y(p3 * (v3 / vm) ** k), X(vm) + 30, Y(p3 * (v3 / vm) ** k) - 40)
    ctx.part("wnet", X((v1 + v2) / 2), (Y(p1) + Y(p4)) / 2 - 30, X((v1 + v2) / 2) - 40, Y(p1) - 120)
    ctx.part("mep", X(v1 * 0.8), Y(r["mep"]), X(v1 * 0.8) + 20, Y(r["mep"]) - 40)
    ctx.part("eta", (gx0 + gx1) / 2 - 40, gy1 + 10, (gx0 + gx1) / 2 - 140, gy1 + 30)


# ---------------------------------------------------------------- Brayton
def brayton(ctx):
    v, r = ctx.v, ctx.r
    regen = r["regen"]
    # şema (sol): kompresör – yanma odası – türbin, ortak mil
    yc = 330
    k0, k1 = 60, 170
    ctx.poly([(k0, yc - 70), (k1, yc - 35), (k1, yc + 35), (k0, yc + 70)], "wc", "line", True, fill="bg2")
    t0, t1 = 300, 410
    ctx.poly([(t0, yc - 35), (t1, yc - 70), (t1, yc + 70), (t0, yc + 35)], "wt", "line", True, fill="bg2")
    ctx.line(k1, yc, t0, yc, "wnet", "line", w=3)
    ctx.line(t1, yc, t1 + 50, yc, "wnet", "line", w=3)
    ctx.circle(t1 + 72, yc, 22, "wnet", "line", "bg2")
    ctx.text(t1 + 72, yc, "G", "wnet", "c", 10, "ink", True)
    ctx.text((k0 + k1) / 2, yc + 90, _tr(ctx, "kompresör", "compressor"), "wc", "c", 9.5)
    ctx.text((t0 + t1) / 2, yc + 90, _tr(ctx, "türbin", "turbine"), "wt", "c", 9.5)
    bx, by = 185, 150
    ctx.rect(bx, by, 100, 60, "qin", "line", "bg2")
    ctx.text(bx + 50, by + 30, _tr(ctx, "yanma", "combustor"), "qin", "c", 9)
    ctx.arrow(bx + 50, by - 40, bx + 50, by - 4, "qin", "ink", 10, w=2)
    ctx.text(bx + 58, by - 34, "q_g", "qin", "l", 10)
    ctx.poly([(k1 - 20, yc - 40), (k1 - 20, by + 30), (bx, by + 30)], "T2", "line")
    ctx.poly([(bx + 100, by + 30), (t0 + 20, by + 30), (t0 + 20, yc - 40)], "T3", "line")
    ctx.arrow(k0 - 50, yc, k0, yc, None, "ink", 10)
    ctx.arrow(t1 - 20, yc + 72, t1 - 20, yc + 130, "T4", "ink", 10)
    _num(ctx, k0 - 30, yc - 20, 1)
    _num(ctx, k1 - 20, by + 70, 2, "T2")
    _num(ctx, t0 + 20, by + 70, 3)
    _num(ctx, t1 + 2, yc + 112, 4, "T4")
    if regen:
        ctx.rect(bx, yc + 110, 100, 40, "T5", "line", "bg2")
        ctx.text(bx + 50, yc + 130, _tr(ctx, "rejeneratör", "regenerator"), "T5", "c", 8.5)
        ctx.line(t1 - 20, yc + 130, bx + 100, yc + 130, "T5", "faint", style=DASH)
    # T–s (sağ)
    cp, k = v["cp"], v["k"]
    Rg = cp - cp / k
    T1 = v["T1"] + K0
    gx0, gx1, gy0, gy1 = 560, 880, 520, 90
    Tmax = (v["T3"] + K0) * 1.1
    smin, smax = -0.1, r["s4"] * 1.15 + 0.1
    X = lambda s: gx0 + (gx1 - gx0) * (s - smin) / (smax - smin)
    Y = lambda T: gy0 - (gy0 - gy1) * T / Tmax
    _axes(ctx, gx0, gy0, gx1, gy1, "s − s₁, kJ/(kg·K)", "T, K", X, Y, (smin, smax), (0, Tmax))
    s_ = lambda T, p: cp * math.log(T / T1) - Rg * math.log(p)
    hi = [(X(s_(T, v["rp"])), Y(T)) for T in [T1 * 0.9 + (Tmax / 1.05 - T1 * 0.9) * t / 50 for t in range(51)]]
    lo = [(X(s_(T, 1.0)), Y(T)) for T in [T1 * 0.9 + (Tmax / 1.2 - T1 * 0.9) * t / 50 for t in range(51)]]
    hi = [q for q in hi if gx0 <= q[0] <= gx1]
    lo = [q for q in lo if gx0 <= q[0] <= gx1]
    ctx.poly(hi, None, "faint", style=DOT)
    ctx.poly(lo, None, "faint", style=DOT)
    ctx.text(hi[-1][0] - 10, hi[-1][1] - 8, "p₂", None, "r", 9)
    ctx.text(lo[-1][0] + 10, lo[-1][1] - 8, "p₁", None, "l", 9)
    T2, T3, T4 = r["T2"] + K0, v["T3"] + K0, r["T4"] + K0
    pts = {1: (0.0, T1), 2: (r["s2"], T2), 3: (r["s3"], T3), 4: (r["s4"], T4)}
    ctx.line(X(0), Y(T1), X(r["s2"]), Y(T2), "wc", "ink")
    ctx.poly([(X(s_(T, v["rp"])), Y(T)) for T in [T2 + (T3 - T2) * t / 30 for t in range(31)]], "qin", "ink")
    ctx.line(X(r["s3"]), Y(T3), X(r["s4"]), Y(T4), "wt", "ink")
    ctx.poly([(X(s_(T, 1.0)), Y(T)) for T in [T4 + (T1 - T4) * t / 30 for t in range(31)]], None, "ink")
    ctx.line(X(0), Y(T1), X(0), Y(T1 * v["rp"] ** ((k - 1) / k)), "wc", "faint", style=DOT)
    if regen:
        T5 = r["T5"] + K0
        ctx.circle(X(s_(T5, v["rp"])), Y(T5), 4, "T5", "ink", "bg")
        ctx.text(X(s_(T5, v["rp"])) - 10, Y(T5), "5", "T5", "r", 10, "ink", True)
    for n, (s, T) in pts.items():
        key = {2: "T2", 4: "T4"}.get(n)
        ctx.circle(X(s), Y(T), 4, key, "ink", "ink")
        ctx.text(X(s) + (14 if n in (3, 4) else -14), Y(T) + (-10 if n in (2, 3) else 10), str(n), key, "c", 10, "ink", True)
    ctx.text((gx0 + gx1) / 2, gy0 + 40, f"η = {ctx.val('eta')}   ·   r_gi = {ctx.val('bwr')}", "eta", "c", 10, "ink", True)

    ctx.part("T2", X(r["s2"]), Y(T2), X(r["s2"]) - 50, Y(T2) - 40)
    ctx.part("T4", X(r["s4"]), Y(T4), X(r["s4"]) + 40, Y(T4) + 40)
    ctx.part("T5", bx + 50, yc + 130, bx - 20, yc + 180) if regen else ctx.part("T5", bx, by + 30, bx - 30, by + 100)
    ctx.part("wc", (k0 + k1) / 2, yc, (k0 + k1) / 2 - 20, yc + 130)
    ctx.part("wt", (t0 + t1) / 2, yc, (t0 + t1) / 2 + 30, yc + 140)
    ctx.part("wnet", t1 + 72, yc, t1 + 100, yc - 60)
    ctx.part("qin", bx + 50, by - 20, bx - 10, by - 50)
    ctx.part("eta", (gx0 + gx1) / 2 - 110, gy0 + 40, (gx0 + gx1) / 2 - 170, gy0 + 70)
    ctx.part("bwr", (gx0 + gx1) / 2 + 80, gy0 + 40, (gx0 + gx1) / 2 + 140, gy0 + 70)


CYCLE_DIAGRAMS = {
    "rankine": (rankine, ["h1", "h2", "h3", "h4", "x4", "Tb", "wp", "wt", "qin", "Qout", "eta"]),
    "otto_diesel": (otto, ["p2", "T2", "p3", "T3", "rc", "p4", "T4", "wnet", "mep", "eta"]),
    "brayton": (brayton, ["T2", "T4", "T5", "wc", "wt", "wnet", "qin", "eta", "bwr"]),
}
