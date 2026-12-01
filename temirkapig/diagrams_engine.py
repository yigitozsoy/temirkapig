"""Motor çizimleri: pistonlu motorda silindir kesiti + ısı bilançosu + p_me – c_m haritası (piston alanı başına güç
eğrileri); çevrim benzetiminde p–θ (yanmasız eğri, yanmış oran), T–θ ve log p – log V; turbojet / turbofan şeması
(istasyon numaraları) + T–s diyagramı + özet.

Kurallar diagrams.py'deki gibi: 1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar."""
import math

from PyQt6.QtCore import Qt

from .calc.base import fmt
from .diagrams_elem import chart, linmap, logmap, nice

DASH = Qt.PenStyle.DashLine
DOT = Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _pct(ctx, x, d=3):
    return f"%{_f(ctx, x, d)}" if ctx.is_tr else f"{_f(ctx, x, d)} %"


def _title(ctx, x, y, s, align="l"):
    ctx.text(x, y, s, None, align, 10, "ink", True)


# ================================================================ pistonlu motor: performans
def _cylinder(ctx, cx, yh, B, S, eps, key_v, key_p, th=55.0, Lr=3.3):
    """Silindir kesiti: kafa, gömlek, piston (θ krank açısında), biyel, krank dairesi. B, S mm."""
    sc = min(150 / B, 115 / S)
    bw, sl = B * sc, S * sc
    a = sl / 2
    L = Lr * a
    clear = max(8.0, sl / (eps - 1))
    ph = 0.55 * bw
    y_tdc = yh + clear
    yc = y_tdc + ph / 2 + a + L
    t = math.radians(th)
    pin = yc - (a * math.cos(t) + math.sqrt(L * L - (a * math.sin(t)) ** 2))
    yp = pin - ph / 2
    xl, xr = cx - bw / 2, cx + bw / 2
    ybot = y_tdc + sl + ph + 6
    ctx.rect(xl - 16, yh - 18, bw + 32, 18, None, "ink", "bg2")                     # silindir kapağı
    ctx.line(xl, yh, xl, ybot, key_v, "ink")
    ctx.line(xr, yh, xr, ybot, key_v, "ink")
    ctx.rect(xl + 2, y_tdc, bw - 4, sl + clear - clear, key_v, "faint", None)       # strok hacmi
    ctx.rect(xl + 2, yp, bw - 4, ph, key_p, "ink", "bg2")                            # piston
    for k in (1, 2):
        ctx.line(xl + 2, yp + 7 * k, xr - 2, yp + 7 * k, None, "faint", w=0.8)        # segmanlar
    cp = (cx + a * math.sin(t), yc - a * math.cos(t))
    ctx.line(cx, pin, cp[0], cp[1], None, "ink", w=3.0)                             # biyel
    ctx.circle(cx, pin, 4, None, "ink", "fill")
    ctx.circle(cx, yc, a, None, "faint", None, style=DASH)
    ctx.line(cx, yc, cp[0], cp[1], None, "ink", w=4.0)                              # krank kolu
    ctx.circle(cx, yc, 6, None, "ink", "bg2")
    ctx.circle(cp[0], cp[1], 4, None, "ink", "fill")
    for y, lab in ((y_tdc, _tr(ctx, "ÜÖN", "TDC")), (y_tdc + sl, _tr(ctx, "AÖN", "BDC"))):
        ctx.line(xl - 30, y, xl, y, None, "faint", style=DASH)
        ctx.text(xl - 34, y, lab, None, "r", 8.5)
    return xl, xr, y_tdc, sl, yp, ph, yc


def ice_perf(ctx):
    v, r = ctx.v, ctx.r
    _title(ctx, 40, 30, _tr(ctx, "Silindir", "Cylinder"))
    xl, xr, y_tdc, sl, yp, ph, yc = _cylinder(ctx, 180, 80, v["B"], v["S"], v["eps"], "Vd", "Sp")
    ctx.dim(xl, 50, xr, 50, f"D = {_f(ctx, v['B'])} mm", side=-1, gap=10)
    ctx.dim(xr + 30, y_tdc, xr + 30, y_tdc + sl, f"s = {_f(ctx, v['S'])} mm", side=-1, gap=34)
    ctx.text(xr + 76, yp + ph + 40, f"c_m = {_f(ctx, r['Sp'], 3)} m/s", "Sp", "l", 9.5, "ink")
    ctx.part("Sp", xr - 12, yp + ph - 10, xr + 58, yp + ph + 40)
    ctx.part("Vd", xl + 8, y_tdc + sl * 0.12, xl - 44, y_tdc + sl * 0.5)
    zt = round(v["zt"])
    ctx.text(40, 440, f"{round(v['z'])} × {_f(ctx, r['Vd'] / round(v['z']) * 1000, 4)} cm³ = "
             f"{_f(ctx, r['Vd'], 4)} L · ε = {_f(ctx, v['eps'], 3)} · {zt} {_tr(ctx, 'zamanlı', 'stroke')}",
             "Vd", "l", 9.5, "ink")
    rows = [("Tq", f"M_d = {_f(ctx, r['Tq'])} N·m · {_f(ctx, r['TL'], 3)} N·m/L"),
            ("bsfc", f"b_e = {_f(ctx, r['bsfc'])} g/kWh · η_e = {_pct(ctx, r['eta_b'])} · η_m = {_pct(ctx, r['eta_m'])}"),
            ("eta_v", f"λ_d = {_pct(ctx, r['eta_v'])} · {_f(ctx, r['mcyl'], 3)} mg/{_tr(ctx, 'çevrim', 'cycle')}"),
            ("lam", f"λ = {_f(ctx, r['lam'], 3)} · H/Y = {_f(ctx, r['AF'], 3)} ({_tr(ctx, 'st.', 'st.')} "
                    f"{_f(ctx, r['AFst'], 4)})")]
    for i, (key, s) in enumerate(rows):
        y = 476 + 28 * i
        ctx.text(64, y, s, key, "l", 9.5, "ink")
        ctx.part(key, 60, y, 40, y)

    # ısı bilançosu
    _title(ctx, 420, 30, _tr(ctx, "Isı bilançosu (yakıt enerjisi = %100)", "Heat balance (fuel energy = 100 %)"))
    x0, x1, y = 420, 960, 56
    segs = [("Pb", r["eta_b"], _tr(ctx, "efektif güç", "brake power"), r["Pb"]),
            ("Qex", r["xex"], _tr(ctx, "egzoz", "exhaust"), r["Qex"]),
            ("Qch", r["xch"], _tr(ctx, "eksik yanma", "incomplete comb."), r["Qch"]),
            ("Qc", r["xc"], _tr(ctx, "soğutma ve diğer", "coolant and other"), r["Qc"])]
    tot = sum(max(q, 0.0) for _k, q, _l, _w in segs) or 1.0
    X = linmap(0, max(100.0, tot), x0, x1)
    acc = 0.0
    for key, q, lab, kw in segs:
        if q > 0:
            ctx.rect(X(acc), y, X(acc + q) - X(acc), 34, key if key != "Qch" else None, "line",
                     "bg2" if key == "Pb" else "fill")
            if X(acc + q) - X(acc) > 46:
                ctx.text((X(acc) + X(acc + q)) / 2, y + 17, _pct(ctx, q, 3), key if key != "Qch" else None, "c", 9,
                         "ink")
        acc += max(q, 0.0)
    for i, (key, q, lab, kw) in enumerate(segs):
        yy = 116 + 22 * i
        k2 = key if key != "Qch" else None
        ctx.text(x0 + 24, yy, lab, k2, "l", 9.5)
        ctx.text(x0 + 290, yy, f"{_f(ctx, kw)} kW", k2, "r", 9.5, "ink")
        ctx.text(x0 + 300, yy, _pct(ctx, q), k2, "l", 9.5)
        if k2:
            ctx.part(key, x0 + 20, yy, x0 + 4, yy)
    if r["Qc"] < 0:
        ctx.text(x0 + 390, 182, _tr(ctx, "bilanço tutarsız", "inconsistent balance"), None, "l", 9, "ink", True)
    ctx.text(x0 + 390, 116, f"P_e = {_f(ctx, r['Pb'])} kW", "Pb", "l", 11, "ink", True)
    ctx.text(x0 + 390, 138, f"{_f(ctx, r['PS'])} PS", None, "l", 9.5)
    ctx.text(x0 + 390, 160, f"{_f(ctx, r['PL'], 3)} kW/L", None, "l", 9.5)

    # p_me – c_m haritası: piston alanı başına sabit güç eğrileri
    gx0, gy0, gx1, gy1 = 470, 560, 950, 270
    nR = 2 if zt == 4 else 1
    cmax = max(25.0, r["Sp"] * 1.2)
    pmax = max(25.0, r["bmep"] * 1.25)
    Xc = linmap(0, cmax, gx0, gx1)
    Yp = linmap(0, pmax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, Xc, Yp, nice(0, cmax, 5), nice(0, pmax, 5),
          _tr(ctx, "ortalama piston hızı c_m, m/s", "mean piston speed c_m, m/s"), "p_me, bar", 0, 0)
    _title(ctx, gx0, 236, _tr(ctx, "Yük haritası: P_A = p_me·c_m / (2·n_R)", "Load map: P_A = bmep·c_m / (2·n_R)"))
    for pa in nice(0.5, r["PA"] * 2.2 if r["PA"] > 0 else 8, 5):
        if pa <= 0:
            continue
        pts = []
        for i in range(60):
            c = cmax * (0.04 + 0.96 * i / 59)
            pm = pa * 1000 * 2 * nR / (100 * c)
            if pm <= pmax:
                pts.append((Xc(c), Yp(pm)))
        if len(pts) > 1:
            ctx.poly(pts, None, "faint", style=DOT)
            ctx.text(pts[-1][0] - 4, pts[-1][1] - 9, f"{_f(ctx, pa, 3)} MW/m²", None, "r", 8)
    px, py = Xc(r["Sp"]), Yp(r["bmep"])
    ctx.circle(px, py, 5, "bmep", "ink", "ink")
    ctx.text(px + 10, py - 14, f"p_me = {_f(ctx, r['bmep'])} bar · P_A = {_f(ctx, r['PA'], 3)} MW/m²", "bmep", "l",
             9.5, "ink")
    ctx.part("bmep", px, py, px - 30, py + 30)


# ================================================================ çevrim benzetimi
def ice_sim(ctx):
    r = ctx.r
    cur, mot = r["_curve"], r["_mot"]
    th0, th1 = -90.0, 135.0
    gx0, gx1 = 80, 560
    py0, py1 = 300, 60
    X = linmap(th0, th1, gx0, gx1)
    pk = max(p for _t, p, *_ in cur) / 100
    ptop = pk * 1.12
    Y = linmap(0, ptop, py0, py1)
    chart(ctx, gx0, py0, gx1, py1, X, Y, nice(th0, th1, 8), nice(0, ptop, 5), "", "p, bar", 0, 0)
    _title(ctx, gx0, 24, _tr(ctx, "Silindir basıncı ve yanmış oran", "Cylinder pressure and mass fraction burned"))
    sel = [c for c in cur if th0 <= c[0] <= th1]
    selm = [c for c in mot if th0 <= c[0] <= th1]
    ctx.poly([(X(c[0]), Y(c[1] / 100)) for c in selm], "pmot", "dim", style=DASH)
    ctx.poly([(X(c[0]), Y(c[1] / 100)) for c in sel], "pmax", "ink")
    Yx = linmap(0, 1, py0, py1)
    ctx.poly([(X(c[0]), Yx(c[4])) for c in sel], None, "faint")
    for q in (0.5, 1.0):
        ctx.text(gx1 + 6, Yx(q), f"x_b {_f(ctx, q, 2)}", None, "l", 8)
    ctx.line(X(0), py0, X(0), py1, None, "faint", style=DASH)
    ctx.text(X(0), py1 - 8, _tr(ctx, "ÜÖN", "TDC"), None, "c", 8.5)
    # en yüksek basınç
    ppk, tpk = r["pmax"], r["thpk"]
    ctx.circle(X(tpk), Y(ppk), 4, "pmax", "ink", "ink")
    ctx.text(X(tpk) + 8, Y(ppk) - 6, f"{_f(ctx, ppk)} bar · {_f(ctx, tpk, 3)}°", "pmax", "l", 9.5, "ink")
    ctx.part("pmax", X(tpk) - 3, Y(ppk) + 2, X(tpk) - 60, Y(ppk) + 16)
    mk = next((c for c in selm if c[0] >= 30), selm[-1])
    ctx.text(X(mk[0]) + 6, Y(mk[1] / 100) - 10, _tr(ctx, "yanmasız", "motored"), "pmot", "l", 8.5)
    ctx.part("pmot", X(mk[0]), Y(mk[1] / 100), X(mk[0]) + 20, Y(mk[1] / 100) + 26)
    # CA50 ve basınç artış hızı
    c50 = r["CA50"]
    if th0 < c50 < th1:
        ctx.line(X(c50), py0, X(c50), Yx(0.5), "CA50", "dim", style=DOT)
        ctx.circle(X(c50), Yx(0.5), 3, "CA50", "dim", None)
    ctx.text(X(min(max(c50, th0), th1)) + 6, Yx(0.5) + 12, f"CA50 {_f(ctx, c50, 3)}°", "CA50", "l", 8.5)
    ctx.part("CA50", X(min(max(c50, th0), th1)), py0 - 14, X(min(max(c50, th0), th1)) + 22, py0 - 36)
    tdp = r["thdp"]
    xdp = X(min(max(tdp, th0), th1))
    ctx.line(xdp, py0, xdp, py0 - 10, "dpmax", "ink", w=2)
    ctx.text(gx0 + 8, py1 + 14, f"(dp/dθ)_maks = {_f(ctx, r['dpmax'], 3)} bar/° · {_f(ctx, tdp, 3)}°" if ctx.is_tr
             else f"(dp/dθ)_max = {_f(ctx, r['dpmax'], 3)} bar/° · {_f(ctx, tdp, 3)}°", "dpmax", "l", 8.5)
    ctx.part("dpmax", xdp, py0 - 10, xdp - 20, py0 - 30)

    # sıcaklık
    ty0, ty1 = 560, 360
    tmax = max(c[3] for c in cur)
    Yt = linmap(0, tmax * 1.1, ty0, ty1)
    chart(ctx, gx0, ty0, gx1, ty1, X, Yt, nice(th0, th1, 8), nice(0, tmax * 1.1, 4),
          _tr(ctx, "krank açısı θ, °KA", "crank angle θ, °CA"), "T, K", 0, 0)
    ctx.poly([(X(c[0]), Yt(c[3])) for c in sel], "Tmax", "ink")
    ct = max(cur, key=lambda c: c[3])
    ctx.circle(X(ct[0]), Yt(ct[3]), 4, "Tmax", "ink", "ink")
    ctx.text(X(ct[0]) + 8, Yt(ct[3]) - 8, f"{_f(ctx, r['Tmax'])} K", "Tmax", "l", 9.5, "ink")
    ctx.part("Tmax", X(ct[0]), Yt(ct[3]), X(ct[0]) - 26, Yt(ct[3]) - 22)
    ctx.text(gx1 - 6, ty1 + 14, f"{_tr(ctx, 'duvara ısı', 'wall heat')} {_pct(ctx, r['Qw'])}", "Qw", "r", 9, "ink")
    ctx.part("Qw", gx1 - 66, ty1 + 14, gx1 - 90, ty1 + 40)

    # log p – log V
    Vc, V1 = r["_V"]
    lx0, lx1, ly0, ly1 = 650, 960, 560, 60
    pmin = min(c[1] for c in cur) / 100
    Xv = logmap(Vc * 0.9, V1 * 1.1, lx0, lx1)
    Yl = logmap(pmin * 0.7, pk * 1.4, ly0, ly1)
    for t in [1, 2, 5, 10, 20, 50, 100, 200]:
        if pmin * 0.7 <= t <= pk * 1.4:
            ctx.line(lx0, Yl(t), lx1, Yl(t), None, "faint", w=0.5)
            ctx.text(lx0 - 6, Yl(t), _f(ctx, t, 3), None, "r", 8.5)
    vt = [m * 10 ** k for k in range(-7, -1) for m in (1, 2, 5) if Vc * 0.9 <= m * 10 ** k <= V1 * 1.1]
    for t in vt:
        ctx.line(Xv(t), ly0, Xv(t), ly1, None, "faint", w=0.5)
        ctx.text(Xv(t), ly0 + 14, _f(ctx, round(t * 1e6, 6), 3), None, "c", 8.5)
    ctx.rect(lx0, ly1, lx1 - lx0, ly0 - ly1, None, "faint", None)
    ctx.text((lx0 + lx1) / 2, ly0 + 32, "V, cm³ (log)", None, "c", 9.5)
    ctx.text(lx0, ly1 - 14, "p, bar (log)", None, "l", 9.5)
    _title(ctx, lx0, 24, _tr(ctx, "Indikatör diyagramı", "Indicator diagram"))
    ctx.poly([(Xv(c[2]), Yl(c[1] / 100)) for c in mot], None, "dim", style=DASH)
    ctx.poly([(Xv(c[2]), Yl(c[1] / 100)) for c in cur], "imep", "ink")
    xm = Xv((Vc * V1) ** 0.5) + 30
    ctx.text(xm, Yl((pk * pmin) ** 0.5) - 10, f"p_mi = {_f(ctx, r['imep'])} bar", "imep", "c", 10,
             "ink", True)
    ctx.text(xm, Yl((pk * pmin) ** 0.5) + 10, f"W_i = {_f(ctx, r['W'])} J · η_i = "
             f"{_pct(ctx, r['eta_i'])}", "imep", "c", 9)
    mid = cur[len(cur) * 2 // 3]
    ctx.part("imep", Xv(mid[2]), Yl(mid[1] / 100), Xv(mid[2]) + 20, Yl(mid[1] / 100) - 30)
    e = cur[-1]
    ctx.circle(Xv(e[2]), Yl(e[1] / 100), 4, "pend", "ink", None)
    ctx.text(Xv(e[2]) - 8, Yl(e[1] / 100) - 14, f"{_f(ctx, r['pend'], 3)} bar", "pend", "r", 9)
    ctx.part("pend", Xv(e[2]), Yl(e[1] / 100), Xv(e[2]) - 10, Yl(e[1] / 100) + 30)


# ================================================================ jet motorları
def _blades(ctx, x0, x1, top0, top1, bot0, bot1, n, key):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        w = (x - x0) / (x1 - x0)
        ctx.line(x, top0 + (top1 - top0) * w + 3, x, bot0 + (bot1 - bot0) * w - 3, key, "line", w=1.2)


def _duct(ctx, xs, hs, cy, key=None, kind="ink"):
    """Eksene simetrik kanal: xs, hs yarı yükseklikler; üst ve alt çizgi."""
    ctx.poly([(x, cy - h) for x, h in zip(xs, hs)], key, kind)
    ctx.poly([(x, cy + h) for x, h in zip(xs, hs)], key, kind)


def _flame(ctx, x, cy, h, key):
    for k in (-1, 1):
        y = cy + k * h * 0.45
        ctx.poly([(x, y - 9), (x + 14, y), (x, y + 9)], key, "line")


def _stn(ctx, x, y, s):
    ctx.text(x, y, s, None, "c", 9, "ink", True)


def _ts(ctx, r, x0, y0, x1, y1, key):
    core, fan = r["_core"], r["_fan"]
    pts = core + fan
    smin, smax = min(p[1] for p in pts), max(p[1] for p in pts)
    tmin, tmax = min(p[0] for p in pts), max(p[0] for p in pts)
    ps, pt = (smax - smin) * 0.08 or 0.1, (tmax - tmin) * 0.08 or 50
    X = linmap(smin - ps, smax + ps, x0, x1)
    Y = linmap(max(0.0, tmin - pt), tmax + pt, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(smin - ps, smax + ps, 5), nice(max(0.0, tmin - pt), tmax + pt, 5),
          _tr(ctx, "s − s_0, kJ/(kg·K)", "s − s_0, kJ/(kg·K)"), "T, K", 2, 0)
    ctx.poly([(X(s), Y(t)) for t, s in core], key, "ink")
    if fan:
        ctx.poly([(X(s), Y(t)) for t, s in fan], None, "dim", style=DASH)
    for lab, t, s in r["_st"]:
        ctx.circle(X(s), Y(t), 3, None, "ink", "ink")
        dx = -10 if lab in ("0", "2", "13") else 8
        ctx.text(X(s) + dx, Y(t) - 9, lab, None, "r" if dx < 0 else "l", 9, "ink", True)
    k = len(core) * 2 // 5
    ctx.part(key, X(core[k][1]), Y(core[k][0]), X(core[k][1]) - 30, Y(core[k][0]) - 10)


def _summary(ctx, r, x, y, fan=False):
    rows = [("S", f"TSFC = {_f(ctx, r['S'])} g/(kN·s) = {_f(ctx, r['Sh'], 3)} lb/(lbf·h)"),
            (None, f"F/ṁ_0 = {_f(ctx, r['Fs'])} N·s/kg · ṁ_y = {_f(ctx, r['mf'])} kg/h"),
            ("eta_o", f"η_ı = {_pct(ctx, r['eta_th'])} · η_p = {_pct(ctx, r['eta_p'])} · η_0 = {_pct(ctx, r['eta_o'])}"
             if ctx.is_tr else f"η_th = {_pct(ctx, r['eta_th'])} · η_p = {_pct(ctx, r['eta_p'])} · η_0 = "
                               f"{_pct(ctx, r['eta_o'])}"),
            (None, f"T_t4 = {_f(ctx, r['_Tt4'])} K · f = {_f(ctx, r['ft'], 4)} · π_T = {_f(ctx, r['pit'], 3)}"),
            (None, f"P_9 = {_f(ctx, r['P9'])} kPa · M_9 = {_f(ctx, r['M9'], 3)}"
                   + (_tr(ctx, " (tıkalı)", " (choked)") if r["P9"] > r["P0"] * 1.0001 else ""))]
    if fan:
        rows.append((None, f"F_ç = {_f(ctx, r['Fc'])} kN · F_F = {_f(ctx, r['Ff'])} kN ({_pct(ctx, r['Ffr'])})"
                     if ctx.is_tr else f"F_core = {_f(ctx, r['Fc'])} kN · F_fan = {_f(ctx, r['Ff'])} kN "
                                       f"({_pct(ctx, r['Ffr'])})"))
    for i, (key, s) in enumerate(rows):
        yy = y + 26 * i
        ctx.text(x + 4, yy, s, key, "l", 9.5, "ink" if key else "dim")
        if key:
            ctx.part(key, x, yy, x - 18, yy)


def _flight(ctx, r, x, cy):
    ctx.arrow(x, cy, x + 50, cy, "V0", "dim")
    ctx.text(x, cy - 52, f"M_0 = {_f(ctx, ctx.v['M0'], 3)}", "V0", "l", 9.5, "ink")
    ctx.text(x, cy - 34, f"V_0 = {_f(ctx, r['V0'], 3)} m/s", "V0", "l", 9)
    ctx.text(x, cy + 34, f"H = {_f(ctx, ctx.v['H'])} m", None, "l", 9)
    ctx.text(x, cy + 52, f"T_0 {_f(ctx, r['T0'], 4)} K · P_0 {_f(ctx, r['P0'], 4)} kPa", None, "l", 8.5)
    ctx.part("V0", x + 20, cy, x + 20, cy + 18)


def turbojet(ctx):
    v, r = ctx.v, ctx.r
    r = dict(r, _Tt4=v["Tt4"])
    cy = 160
    _title(ctx, 40, 24, _tr(ctx, "Turbojet", "Turbojet"))
    _flight(ctx, r, 30, cy)
    xi, xc0, xc1, xb1, xt1, xa1, xn1 = 110, 170, 360, 470, 560, 760, 850
    _duct(ctx, [xi, xc0], [62, 70], cy)                                   # giriş
    _duct(ctx, [xc0, xc1], [70, 46], cy, "Tt3")                           # kompresör
    ctx.poly([(xc0, cy - 22), (xc1, cy - 30), (xc1, cy + 30), (xc0, cy + 22)], None, "faint", closed=True)
    _blades(ctx, xc0, xc1, cy - 70, cy - 46, cy - 22, cy - 30, 8, "Tt3")
    _blades(ctx, xc0, xc1, cy + 22, cy + 30, cy + 70, cy + 46, 8, "Tt3")
    ctx.rect(xc1, cy - 46, xb1 - xc1, 92, "f", "ink", "fill")             # yanma odası
    _flame(ctx, xc1 + 40, cy, 46, "f")
    _duct(ctx, [xb1, xt1], [46, 60], cy, "Tt5")                            # türbin
    _blades(ctx, xb1, xt1, cy - 46, cy - 60, cy - 30, cy - 34, 3, "Tt5")
    _blades(ctx, xb1, xt1, cy + 30, cy + 34, cy + 46, cy + 60, 3, "Tt5")
    ctx.line(xc0 - 10, cy, xt1, cy, None, "ink", w=4)                     # mil
    ab = r["_ab"]
    _duct(ctx, [xt1, xa1], [60, 60], cy, "fab")                            # art yakıcı / jet borusu
    if ab:
        _flame(ctx, xt1 + 40, cy, 60, "fab")
        _flame(ctx, xt1 + 90, cy, 60, "fab")
    ctx.text((xt1 + xa1) / 2, cy, _tr(ctx, "art yakıcı" if ab else "jet borusu", "afterburner" if ab else "jet pipe"),
             "fab", "c", 9)
    ctx.part("fab", (xt1 + xa1) / 2, cy - 60, (xt1 + xa1) / 2 + 20, cy - 86)
    if round(v["noz"]) == 0:
        _duct(ctx, [xa1, xn1], [60, 40], cy, "V9")
    else:
        _duct(ctx, [xa1, xa1 + 50, xn1], [60, 36, 50], cy, "V9")
    ctx.arrow(xn1 + 6, cy, 975, cy, "V9", "ink", w=2)
    ctx.text(xn1 + 10, cy - 18, f"V_9 = {_f(ctx, r['V9'], 4)} m/s", "V9", "l", 9.5, "ink")
    ctx.part("V9", 950, cy, 950, cy + 22)
    ctx.text((xc0 + xc1) / 2, cy - 84, f"π_K = {_f(ctx, v['pic'], 3)} · T_t3 = {_f(ctx, r['Tt3'], 4)} K", "Tt3", "c",
             9)
    ctx.part("Tt3", (xc0 + xc1) / 2, cy - 58, (xc0 + xc1) / 2 - 20, cy - 100)
    ctx.text((xc1 + xb1) / 2, cy + 64, f"f = {_f(ctx, r['f'], 4)}", "f", "c", 9)
    ctx.part("f", (xc1 + xb1) / 2, cy + 46, (xc1 + xb1) / 2 + 20, cy + 84)
    ctx.text((xb1 + xt1) / 2, cy - 84, f"T_t5 = {_f(ctx, r['Tt5'], 4)} K", "Tt5", "c", 9)
    ctx.part("Tt5", (xb1 + xt1) / 2, cy - 52, (xb1 + xt1) / 2 + 26, cy - 100)
    for x, s in ((xi - 6, "0"), (xc0, "2"), (xc1, "3"), (xb1, "4"), (xt1, "5"), (xa1, "7"), (xn1, "9")):
        _stn(ctx, x, cy + 90, s)
    # itki
    ctx.arrow(xa1 - 20, cy + 112, xt1 - 40, cy + 112, "F", "ink", w=2.4)
    ctx.text(xa1 - 10, cy + 112, f"F = {_f(ctx, r['F'])} kN", "F", "l", 11, "ink", True)
    ctx.part("F", (xa1 + xt1) / 2 - 30, cy + 112, (xa1 + xt1) / 2 - 50, cy + 136)
    _title(ctx, 80, 316, _tr(ctx, "T–s diyagramı (istasyonlar)", "T–s diagram (stations)"))
    _ts(ctx, r, 80, 570, 560, 340, "eta_th")
    _title(ctx, 620, 340, _tr(ctx, "Sonuç", "Result"))
    _summary(ctx, r, 620, 372)


def turbofan(ctx):
    v, r = ctx.v, ctx.r
    r = dict(r, _Tt4=v["Tt4"])
    cy = 150
    _title(ctx, 40, 24, _tr(ctx, "Turbofan (ayrık lüleler)", "Turbofan (separate exhausts)"))
    _flight(ctx, r, 30, cy)
    xi, xf0, xf1, xc1, xb1, xt1, xn1, xfn = 120, 150, 190, 380, 470, 580, 700, 520
    # kaporta (by-pass kanalının dışı) ve çekirdek kaportası (içi)
    ctx.poly([(xi, cy - 112), (xf1, cy - 116), (xfn - 60, cy - 112), (xfn, cy - 96)], None, "ink")
    ctx.poly([(xi, cy + 112), (xf1, cy + 116), (xfn - 60, cy + 112), (xfn, cy + 96)], None, "ink")
    ctx.rect(xf0, cy - 112, xf1 - xf0, 224, "Tt13", "line", None)                  # fan
    _blades(ctx, xf0, xf1, cy - 110, cy - 110, cy + 110, cy + 110, 2, "Tt13")
    cowl = [(xf1, 60), (xf1 + 70, 68), (xt1, 68), (xn1, 38)]
    _duct(ctx, [x for x, _h in cowl], [h for _x, h in cowl], cy, None, "line")
    _duct(ctx, [xf1, xc1], [56, 34], cy, "Tt3")
    _blades(ctx, xf1, xc1, cy - 56, cy - 34, cy - 18, cy - 22, 8, "Tt3")
    _blades(ctx, xf1, xc1, cy + 18, cy + 22, cy + 56, cy + 34, 8, "Tt3")
    ctx.rect(xc1, cy - 34, xb1 - xc1, 68, "f", "ink", "fill")
    _flame(ctx, xc1 + 34, cy, 34, "f")
    _duct(ctx, [xb1, xt1], [34, 50], cy, "Tt5")
    _blades(ctx, xb1, xt1, cy - 34, cy - 50, cy - 20, cy - 24, 4, "Tt5")
    _blades(ctx, xb1, xt1, cy + 20, cy + 24, cy + 34, cy + 50, 4, "Tt5")
    ctx.line(xf0 - 10, cy, xt1, cy, None, "ink", w=4)
    if round(v["noz"]) == 0:
        _duct(ctx, [xt1, xn1], [50, 30], cy, "V9")
    else:
        _duct(ctx, [xt1, xt1 + 60, xn1], [50, 26, 36], cy, "V9")
    ctx.arrow(xn1 + 6, cy, 975, cy, "V9", "ink", w=2)
    ctx.text(xn1 + 10, cy - 16, f"V_9 = {_f(ctx, r['V9'], 4)} m/s", "V9", "l", 9.5, "ink")
    ctx.part("V9", 950, cy, 950, cy + 22)
    for k in (-1, 1):
        ctx.arrow(xfn + 6, cy + k * 82, 800, cy + k * 82, "V19", "dim", w=1.6)
    ctx.text(xfn + 110, cy - 100, f"V_19 = {_f(ctx, r['V19'], 4)} m/s", "V19", "l", 9.5, "ink")
    ctx.part("V19", 780, cy - 82, 780, cy - 104)
    ctx.text(xf0 + 30, cy - 128, f"α = {_f(ctx, v['bpr'], 3)} · π_F = {_f(ctx, v['pif'], 3)} · π_K = "
             f"{_f(ctx, v['pic'], 3)}", "Tt13", "l", 9)
    ctx.part("Tt13", xf0 + 20, cy - 90, xf0 - 10, cy - 128)
    ctx.part("Tt3", (xf1 + xc1) / 2, cy - 44, (xf1 + xc1) / 2 + 10, cy - 92)
    ctx.text((xc1 + xb1) / 2, cy + 48, f"f = {_f(ctx, r['f'], 4)}", "f", "c", 9)
    ctx.part("f", (xc1 + xb1) / 2 + 30, cy + 34, (xc1 + xb1) / 2 + 50, cy + 56)
    ctx.part("Tt5", (xb1 + xt1) / 2, cy - 44, (xb1 + xt1) / 2 - 10, cy - 92)
    for x, s in ((xi - 6, "0"), (xf0, "2"), (xf1 + 10, "13"), (xfn, "19"), (xc1, "3"), (xb1, "4"), (xt1, "5"),
                 (xn1, "9")):
        _stn(ctx, x, cy + 134, s)
    ctx.arrow(975, cy + 120, 880, cy + 120, "F", "ink", w=2.4)
    ctx.text(975, cy + 100, f"F = {_f(ctx, r['F'])} kN", "F", "r", 11, "ink", True)
    ctx.part("F", 920, cy + 120, 900, cy + 142)
    _title(ctx, 80, 316, _tr(ctx, "T–s diyagramı (kesik: fan akışı)", "T–s diagram (dashed: fan stream)"))
    _ts(ctx, r, 80, 570, 560, 340, "eta_th")
    _title(ctx, 620, 340, _tr(ctx, "Sonuç", "Result"))
    _summary(ctx, r, 620, 372, fan=True)


ENGINE_DIAGRAMS = {
    "ice_perf": (ice_perf, ["Vd", "Sp", "Pb", "Qex", "Qc", "bmep", "Tq", "bsfc", "eta_v", "lam"]),
    "ice_sim": (ice_sim, ["pmax", "pmot", "CA50", "dpmax", "Tmax", "Qw", "imep", "pend"]),
    "turbojet": (turbojet, ["V0", "Tt3", "f", "Tt5", "fab", "V9", "F", "eta_th", "S", "eta_o"]),
    "turbofan": (turbofan, ["V0", "Tt13", "Tt3", "f", "Tt5", "V19", "V9", "F", "eta_th", "S", "eta_o"]),
}
