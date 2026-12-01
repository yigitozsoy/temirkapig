"""2B çizimler (aero). Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar);
grafikler diagrams_elem.chart / nice / linmap / logmap ile.

Kontrol hacmi hesaplarında sınır kesikli çizgi (KH), giriş / çıkış kesitleri numaralı, hız okları ince, kuvvet okları
kalın. Jet: plaka / kanat + P(u) eğrisi; dirsek: boru + kuvvet çokgeni; tank: kesit + h(t); roket: gövde + Δv–MR ve
itki terimleri; enerji dengesi: cihaz simgesi + T–s + enerji terimleri çubukları. Uçuş: ISA profilleri, kanat planı +
NACA profili + kutupsal + P_R–V, performans: pist, güç eğrileri, dönüş."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import cvol as CV
from .calc import flight as FL
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT, DASHDOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine, Qt.PenStyle.DashDotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _cv(ctx, pts, label=True, at=None):
    """Kontrol hacmi sınırı: kesikli kapalı çizgi ve 'KH' yazısı."""
    ctx.poly(pts, None, "dim", True, DASH, None)
    if label:
        x, y = at or (min(p[0] for p in pts) + 8, min(p[1] for p in pts) + 12)
        ctx.text(x, y, _tr(ctx, "KH", "CV"), None, "l", 9, "dim", True)


def _sec(ctx, x, y, n):
    """Kesit numarası (daire içinde)."""
    ctx.circle(x, y, 9, None, "dim", "bg")
    ctx.text(x, y, str(n), None, "c", 8.5, "dim")


def _rot(pts, cx, cy, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c + (y - cy) * s, cy - (x - cx) * s + (y - cy) * c) for x, y in pts]


def naca4(code="2412", n=40):
    """NACA 4 haneli profil: [(x, y)] veter 1, hücum kenarından üst yüzey → firar kenarı → alt yüzey (kapalı)."""
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    up, lo = [], []
    for i in range(n + 1):
        x = 0.5 * (1 - math.cos(math.pi * i / n))
        yt = 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4)
        if m and x < p:
            yc, dy = m / p ** 2 * (2 * p * x - x * x), 2 * m / p ** 2 * (p - x)
        elif m:
            yc, dy = m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x), 2 * m / (1 - p) ** 2 * (p - x)
        else:
            yc = dy = 0.0
        th = math.atan(dy)
        up.append((x - yt * math.sin(th), yc + yt * math.cos(th)))
        lo.append((x + yt * math.sin(th), yc - yt * math.cos(th)))
    return up + lo[::-1][1:]


def _plane_side(ctx, x, y, L, key=None, nose_up=0.0):
    """Uçak yan görünüşü (sağa uçar), (x, y) tekerlek teması, L boy."""
    s = L / 100
    body = [(0, -14), (12, -20), (70, -22), (92, -18), (100, -14), (96, -9), (70, -6), (10, -6), (0, -10)]
    tail = [(8, -20), (0, -42), (8, -42), (26, -21)]
    wing = [(56, -14), (78, -14), (74, -11), (56, -11)]
    tr = lambda pts: _rot([(x + (100 - px) * s * -1 + L, y + py * s) for px, py in pts], x + 0.6 * L, y, nose_up)
    ctx.poly(tr(body), key, "ink", True, fill="fill")
    ctx.poly(tr(tail), key, "ink", True, fill="fill")
    ctx.poly(tr(wing), key, "line", True, fill="bg2")
    for wx in (30, 82):
        cx, cy = tr([(wx, -2)])[0]
        ctx.circle(cx, cy, 3.2 * s * 1.4, key, "ink", "bg")


# ================================================================ 1. jet çarpması
def jet(ctx):
    v, r = ctx.v, ctx.r
    shape = round(v["shape"])
    yc, xn0, xn1 = 300, 50, 140
    hj = max(6.0, min(22.0, 0.35 * v["d"] ** 0.5 * 4))
    # lüle
    ctx.poly([(xn0, yc - 2.2 * hj), (xn1, yc - hj), (xn1, yc + hj), (xn0, yc + 2.2 * hj)], "d", "line", True, fill="fill")
    ctx.line(xn0 - 26, yc - 2.2 * hj, xn0, yc - 2.2 * hj, None, "line")
    ctx.line(xn0 - 26, yc + 2.2 * hj, xn0, yc + 2.2 * hj, None, "line")
    xp = 400
    jet_end = xp if shape != 3 else 360
    ctx.rect(xn1, yc - hj, jet_end - xn1, 2 * hj, "V", "faint", "bg2")
    if ctx.axes:
        ctx.line(xn0 - 30, yc, jet_end + 20, yc, None, "center")
    ctx.arrow(xn1 + 20, yc, xn1 + 95, yc, "V", "ink", 11, 1.8)
    ctx.text(xn1 + 58, yc - hj - 14, ctx.lab("V"), "V", "c", 9.5)
    ctx.dim(xn1 + 12, yc - hj, xn1 + 12, yc + hj, "", "d")
    ctx.text(xn1 + 4, yc + hj + 16, ctx.lab("d"), "d", "c", 9)
    arms_pts = []                                            # (çıkış noktası, yön) çizim koordinatında
    if shape == 1:
        ctx.rect(xp, yc - 150, 14, 300, "Fx", "line", "fill")
        ctx.hatch(_rectp(xp, yc - 150, 14, 300), None, 8)
        for sg in (-1, 1):
            path = QPainterPath()
            path.moveTo(xp - hj * 1.4, yc + sg * hj)
            path.quadTo(xp - 2, yc + sg * hj, xp - 2, yc + sg * (hj + 40))
            path.lineTo(xp - 2, yc + sg * 140)
            path.lineTo(xp - 2 - hj * 0.55, yc + sg * 140)
            path.lineTo(xp - 2 - hj * 0.55, yc + sg * (hj + 40))
            path.quadTo(xp - 2 - hj * 0.55, yc + sg * hj * 1.1, xp - hj * 1.4, yc + sg * hj)
            ctx.path(path, "mr", "bg2", "faint")
            arms_pts.append(((xp - 2 - hj * 0.3, yc + sg * 120), (0, sg)))
        fx_at = (xp + 14, yc)
    elif shape == 2:
        th = v["th"]
        t = (math.cos(math.radians(th)), -math.sin(math.radians(th)))
        nrm = (t[1], -t[0])                                # plakaya dik, jetten uzak (aşağı-sağ)
        nrm = (-nrm[0], -nrm[1]) if nrm[0] < 0 else nrm
        Lp = 160
        a = (xp - t[0] * Lp, yc - t[1] * Lp)
        b = (xp + t[0] * Lp, yc + t[1] * Lp)
        plate = [a, b, (b[0] + nrm[0] * 14, b[1] + nrm[1] * 14), (a[0] + nrm[0] * 14, a[1] + nrm[1] * 14)]
        ctx.poly(plate, "Fx", "line", True, fill="fill")
        for sg, frac in ((1, r["m1"] / r["mr"]), (-1, r["m2"] / r["mr"])):
            w = max(2.5, 2 * hj * frac)
            p0 = (xp - nrm[0] * w / 2, yc - nrm[1] * w / 2)
            p1 = (p0[0] + sg * t[0] * 140, p0[1] + sg * t[1] * 140)
            ctx.line(p0[0], p0[1], p1[0], p1[1], "mr", "faint", w=max(1.0, w * 0.9))
            arms_pts.append(((p1[0] - nrm[0] * 8, p1[1] - nrm[1] * 8), (sg * t[0], sg * t[1])))
        fx_at = (xp + nrm[0] * 14, yc + nrm[1] * 14)
    else:
        dev = math.radians(v["bv"])
        Rv = 80
        x0 = jet_end
        pts = [(x0 + Rv * math.sin(s), yc - Rv * (1 - math.cos(s))) for s in [dev * i / 40 for i in range(41)]]
        outer = [(x0 + (Rv + 12) * math.sin(s), (yc - Rv) + (Rv + 12) * math.cos(s)) for s in [dev * i / 40 for i in range(41)]]
        ctx.poly(pts + outer[::-1], "Fx", "line", True, fill="fill")
        inner = [(x0 + (Rv - hj) * math.sin(s), (yc - Rv) + (Rv - hj) * math.cos(s)) for s in [dev * i / 40 for i in range(41)]]
        ctx.poly(pts + inner[::-1], "mr", "faint", True, fill="bg2")
        e = (math.cos(dev), -math.sin(dev))
        tip = inner[-1]
        mid = ((pts[-1][0] + tip[0]) / 2, (pts[-1][1] + tip[1]) / 2)
        p1 = (mid[0] + e[0] * 90, mid[1] + e[1] * 90)
        ctx.line(mid[0], mid[1], p1[0], p1[1], "mr", "faint", w=hj)
        arms_pts.append((p1, e))
        fx_at = (x0 + Rv + 12, yc - Rv)
    # u: hedefin hızı
    ux = (xp + 30) if shape != 3 else (jet_end + 40)
    if v["u"] > 0:
        ctx.arrow(ux - 30, yc + 175, ux + 40, yc + 175, "u", "ink", 10, 1.6)
        ctx.text(ux + 46, yc + 175, ctx.lab("u"), "u", "l", 9.5)
    else:
        ctx.text(ux - 30, yc + 175, _tr(ctx, "u = 0 (sabit)", "u = 0 (fixed)"), "u", "l", 9.5)
    # kontrol hacmi: girişte jet kesiti (1), çıkış kesitleri (2, 3)
    xin = (jet_end - 70)
    xr = max(p[0] for p, _e in arms_pts) + 26
    xr = max(xr, fx_at[0] + 20)
    ytop = min(min(p[1] for p, _e in arms_pts) - 6, yc - 60)
    ybot = max(max(p[1] for p, _e in arms_pts) + 6, yc + 60)
    _cv(ctx, [(xin, ytop), (xr, ytop), (xr, ybot), (xin, ybot)], at=(xin + 6, ybot - 12))
    ctx.line(xin, yc - hj - 6, xin, yc + hj + 6, None, "ink", w=1.8)
    _sec(ctx, xin - 14, yc + hj + 18, 1)
    for i, (p, e) in enumerate(arms_pts):
        ctx.arrow(p[0] - e[0] * 40, p[1] - e[1] * 40, p[0], p[1], "mr", "dim", 9)
        _sec(ctx, p[0] + e[0] * 16 + (14 if e[0] >= 0 else -14), p[1] + e[1] * 16, i + 2)
    # kuvvetler (akışkanın hedefe uyguladığı)
    Fx, Fy = r["Fx"], r["Fy"]
    Fm = max(Fx, Fy, 1e-9)
    Lx, Ly = 110 * Fx / Fm, 110 * Fy / Fm
    fx0, fy0 = fx_at[0] + 8, fx_at[1]
    if Lx > 4:
        ctx.arrow(fx0, fy0, fx0 + Lx, fy0, "Fx", "ink", 13, 3.0)
        ctx.text(fx0 + Lx + 8, fy0 - 2, ctx.lab("Fx"), "Fx", "l", 9.5, "ink")
    if Ly > 4:
        ctx.arrow(fx0, fy0, fx0, fy0 + Ly, "Fy", "ink", 13, 3.0)
        ctx.text(fx0 + 8, fy0 + Ly + 12, ctx.lab("Fy"), "Fy", "l", 9.5, "ink")
    # sağda: P / P_max – u/V eğrisi
    gx0, gy0, gx1, gy1 = 640, 330, 960, 90
    ser = round(v["series"]) == 2
    X, Y = linmap(0, 1, gx0, gx1), linmap(0, 1.1, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, 1, 5), nice(0, 1, 5), "u / V", "P / P_max", 2, 2)
    f = (lambda x: 4 * (1 - x) * x) if ser else (lambda x: 27 / 4 * (1 - x) ** 2 * x)
    ctx.poly([(X(i / 80), Y(f(i / 80))) for i in range(81)], "P", "ink")
    xo = 0.5 if ser else 1 / 3
    ctx.line(X(xo), gy0, X(xo), Y(1), None, "faint", DASH)
    ctx.text(X(xo) + 4, gy0 - 10, "u_opt", None, "l", 8.5)
    xu = v["u"] / v["V"]
    ctx.circle(X(xu), Y(f(xu)), 5, "P", "ink", "ink")
    ctx.text(X(xu) + 8, Y(f(xu)) - 12, f"P = {_f(ctx, r['P'])} kW", "P", "l", 9)
    ctx.text(gx1, gy1 - 14, _tr(ctx, "kanat dizisi" if ser else "tek hedef", "vane series" if ser else "single target"),
             None, "r", 8.5, "faint")
    # denge özeti
    yb = 400
    rows = [(_tr(ctx, "Kütle", "Mass"), f"ṁ_r = {_f(ctx, r['mr'])} kg/s = ṁ_1 + ṁ_2"),
            (_tr(ctx, "Momentum (x)", "Momentum (x)"),
             f"F_x = ṁ_r·W − Σṁ_i·W_ix = {_f(ctx, r['mom_in'])} − {_f(ctx, r['mom_out'])} N"),
            (_tr(ctx, "Enerji", "Energy"), f"P_j = P + E_ç + E_k: {_f(ctx, r['Pjet'])} → {_f(ctx, r['P'])} + "
                                          f"{_f(ctx, r['Eout'])} + {_f(ctx, r['loss'])} kW")]
    for i, (a, b) in enumerate(rows):
        ctx.text(600, yb + 30 * i, a, None, "l", 9.5, "ink", True)
        ctx.text(600, yb + 30 * i + 15, b, None, "l", 9)
    ctx.text(600, yb + 100, f"η = {_f(ctx, r['eta'], 3)} %", "P", "l", 9.5)

    ctx.part("d", xn1 - 20, yc - hj - 4, xn1 - 40, yc - 90)
    ctx.part("V", xn1 + 80, yc, xn1 + 110, yc + 70)
    ctx.part("u", ux, yc + 175, ux - 10, yc + 215)
    p, e = arms_pts[0]
    ctx.part("mr", p[0] - e[0] * 30, p[1] - e[1] * 30, p[0] - e[0] * 30 - 50, p[1] - e[1] * 30 + (30 if e[1] >= 0 else -30))
    ctx.part("Fx", fx0 + max(Lx, 20) * 0.6, fy0, fx0 + max(Lx, 20) * 0.6 + 20, fy0 - 50)
    ctx.part("Fy", fx0, fy0 + max(Ly, 20) * 0.6, fx0 + 45, fy0 + max(Ly, 20) * 0.6 + 10)
    ctx.part("P", X(xu), Y(f(xu)), X(xu) + 30, Y(f(xu)) + 45)


def _rectp(x, y, w, h):
    p = QPainterPath()
    p.addRect(x, y, w, h)
    return p


# ================================================================ 2. boru dirseği
def bend(ctx):
    v, r = ctx.v, ctx.r
    th = math.radians(v["th"])
    vert = round(v["plane"]) == 2
    r1 = 34.0
    r2 = max(9.0, min(60.0, r1 * v["D2"] / v["D1"]))
    Rb = 80.0
    cx, cy = 300, 400 if v["th"] < 100 else 330
    # merkez çizgisi: giriş düz → yay → çıkış düz
    cl = []
    L1, L2 = 190, 170
    for i in range(21):
        cl.append((cx - L1 + L1 * i / 20, cy, 0.0))
    narc = max(2, int(v["th"] / 4))
    for i in range(1, narc + 1):
        a = th * i / narc
        cl.append((cx + Rb * math.sin(a), cy - Rb * (1 - math.cos(a)), i / narc))
    ex, ey = cl[-1][0], cl[-1][1]
    d2 = (math.cos(th), -math.sin(th))
    for i in range(1, 21):
        s = L2 * i / 20
        frac = 1.0 if th > math.radians(8) else min(1.0, s / 80)
        cl.append((ex + d2[0] * s, ey + d2[1] * s, frac if th <= math.radians(8) else 1.0))
    if th <= math.radians(8):
        cl = [(x, y, (0.0 if j <= 20 else f)) for j, (x, y, f) in enumerate(cl)]

    def wall(sg):
        out = []
        for j, (x, y, f) in enumerate(cl):
            a = (cl[min(j + 1, len(cl) - 1)][0] - cl[max(j - 1, 0)][0], cl[min(j + 1, len(cl) - 1)][1] - cl[max(j - 1, 0)][1])
            n = math.hypot(*a) or 1
            nx, ny = -a[1] / n, a[0] / n
            rr = r1 + (r2 - r1) * f
            out.append((x + sg * nx * rr, y + sg * ny * rr))
        return out
    wl, wr = wall(1), wall(-1)
    ctx.poly(wl + wr[::-1], "D1", "line", True, fill="bg2")
    ctx.poly(wl, "D1", "ink")
    ctx.poly(wr, "D2", "ink")
    if ctx.axes:
        ctx.poly([(x, y) for x, y, _f in cl], None, "center")
    # flanşlar = KH kesitleri 1 ve 2
    i1, i2 = 6, len(cl) - 7
    s1a, s1b = wl[i1], wr[i1]
    s2a, s2b = wl[i2], wr[i2]
    for (a, b), key in (((s1a, s1b), "p1"), ((s2a, s2b), "p2")):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        ctx.line(a[0] - dx / n * 12, a[1] - dy / n * 12, b[0] + dx / n * 12, b[1] + dy / n * 12, key, "ink", w=3.2)
    # KH sınırı: iki kesit + duvarların dışı
    off = 16

    def push(sg):
        res = []
        for j in range(i1, i2 + 1):
            x, y, f = cl[j]
            a = (cl[min(j + 1, len(cl) - 1)][0] - cl[max(j - 1, 0)][0], cl[min(j + 1, len(cl) - 1)][1] - cl[max(j - 1, 0)][1])
            n = math.hypot(*a) or 1
            nx, ny = -a[1] / n, a[0] / n
            rr = r1 + (r2 - r1) * f + off
            res.append((x + sg * nx * rr, y + sg * ny * rr))
        return res
    _cv(ctx, push(1) + push(-1)[::-1], at=(cx - L1 + 50, cy - r1 - off - 12))
    _sec(ctx, cl[i1][0] + 16, cl[i1][1] - r1 - off - 14, 1)
    e2 = cl[i2]
    _sec(ctx, e2[0] + d2[1] * (r2 + off + 14), e2[1] - d2[0] * (r2 + off + 14), 2)
    # hız ve basınç okları
    x1s, y1s = cl[i1][0], cl[i1][1]
    ctx.arrow(x1s - 110, y1s, x1s - 30, y1s, "V1", "dim", 10, 1.4)
    ctx.text(x1s - 70, y1s - 12, ctx.lab("V1"), "V1", "c", 9)
    ctx.arrow(x1s - 80, y1s + r1 + 40, x1s - 4, y1s + r1 + 40, "p1", "ink", 12, 2.4)
    ctx.text(x1s - 84, y1s + r1 + 40, "p_1·A_1", "p1", "r", 9.5)
    x2s, y2s = cl[i2][0], cl[i2][1]
    ctx.arrow(x2s + d2[0] * 40, y2s + d2[1] * 40, x2s + d2[0] * 120, y2s + d2[1] * 120, "V2", "dim", 10, 1.4)
    ctx.text(x2s + d2[0] * 130 + 6, y2s + d2[1] * 130, ctx.lab("V2"), "V2", "l", 9)
    pp = (x2s - d2[1] * (r2 + 30), y2s + d2[0] * (r2 + 30))
    ctx.arrow(pp[0] + d2[0] * 80, pp[1] + d2[1] * 80, pp[0] + d2[0] * 4, pp[1] + d2[1] * 4, "p2", "ink", 12, 2.4)
    ctx.text(pp[0] + d2[0] * 84 + 6, pp[1] + d2[1] * 84 + 8, "p_2·A_2", "p2", "l", 9.5)
    # açı
    if v["th"] > 2:
        ra = 120
        ctx.poly([(cx + ra * math.cos(-a), cy + ra * math.sin(-a)) for a in [th * i / 30 for i in range(31)]], "th", "dim")
        ctx.line(cx, cy, cx + ra + 14, cy, None, "faint", DASH)
        ctx.line(ex - d2[0] * 30, ey - d2[1] * 30, ex + d2[0] * 60, ey + d2[1] * 60, None, "faint", DASH)
        ctx.text(cx + (ra + 16) * math.cos(-th / 2), cy + (ra + 16) * math.sin(-th / 2), ctx.lab("th"), "th", "l", 9)
    # ankraj kuvveti (dirseğe etkiyen): bükümün ortasından
    mid = cl[20 + narc // 2]
    FRx, FRy = r["FRx"], r["FRy"]
    Fm = math.hypot(FRx, FRy) or 1
    ux, uy = FRx / Fm, -FRy / Fm
    L = 120
    ax, ay = mid[0], mid[1]
    ctx.arrow(ax, ay, ax + ux * L, ay + uy * L, "FR", "ink", 14, 3.4)
    ctx.text(ax + ux * (L + 18), ay + uy * (L + 18), ctx.lab("FR") if ctx.dims or ctx.on("FR") else "F_R", "FR", "c", 9.5,
             "ink")
    ctx.line(ax, ay, ax + ux * L, ay, "FRx", "faint", DOT)
    ctx.line(ax + ux * L, ay, ax + ux * L, ay + uy * L, "FRy", "faint", DOT)
    ctx.text(ax + ux * L / 2, ay + (14 if uy < 0 else -12), "F_Rx", "FRx", "c", 8.5)
    ctx.text(ax + ux * L + (8 if ux > 0 else -8), ay + uy * L / 2, "F_Ry", "FRy", "l" if ux > 0 else "r", 8.5)
    # beton blok: dirseğin akışkanca itildiği tarafta (−F_R yönünde)
    bx, by = mid[0] - ux * (max(r1, r2) + 52), mid[1] - uy * (max(r1, r2) + 52)
    blk = _rot([(bx - 34, by - 22), (bx + 34, by - 22), (bx + 34, by + 22), (bx - 34, by + 22)], bx, by,
               -math.degrees(math.atan2(uy, ux)) + 90)
    path = QPainterPath()
    path.moveTo(*blk[0])
    for p in blk[1:]:
        path.lineTo(*p)
    path.closeSubpath()
    ctx.path(path, "FR", "fill", "line")
    ctx.hatch(path, None, 7)
    if vert:
        ctx.arrow(cx + 20, cy + 60, cx + 20, cy + 120, None, "dim", 10)
        ctx.text(cx + 28, cy + 110, "W", None, "l", 9.5)
        ctx.text(60, 590, _tr(ctx, "düşey düzlem (y yukarı)", "vertical plane (y up)"), None, "l", 8.5, "faint")
    else:
        ctx.text(60, 590, _tr(ctx, f"yatay düzlem, F_Rz = W = {_f(ctx, r['FRz'])} N (düşey)",
                              f"horizontal plane, F_Rz = W = {_f(ctx, r['FRz'])} N (vertical)"), None, "l", 8.5, "faint")
    ctx.dim(x1s - 150, y1s - r1, x1s - 150, y1s + r1, "", "D1")
    ctx.text(x1s - 158, y1s, "D_1", "D1", "r", 9)
    # sağda: kuvvet çokgeni F_R = βṁV_2 − βṁV_1 − p_1A_1 + p_2A_2 (+W)
    c, s = math.cos(th), math.sin(th)
    vecs = [("βṁV_2", r["M2"] * c, r["M2"] * s, "V2"), ("−βṁV_1", -r["M1"], 0.0, "V1"),
            ("−p_1·A_1", -r["F1"], 0.0, "p1"), ("p_2·A_2", r["F2"] * c, r["F2"] * s, "p2")]
    if vert and r["Fw"] > 0:
        vecs.append(("W", 0.0, r["Fw"], None))
    pts = [(0.0, 0.0)]
    for _l, dx, dy, _k in vecs:
        pts.append((pts[-1][0] + dx, pts[-1][1] + dy))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    bx0, bx1, by0, by1 = 640, 960, 110, 520
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    sc = min((bx1 - bx0) / max(max(xs) - min(xs), 1e-9), (by1 - by0) / max(max(ys) - min(ys), 1e-9), 1e9) * 0.85
    sc = min(sc, 300 / span * 3)
    ox = (bx0 + bx1) / 2 - (max(xs) + min(xs)) / 2 * sc
    oy = (by0 + by1) / 2 + (max(ys) + min(ys)) / 2 * sc
    P = lambda p: (ox + p[0] * sc, oy - p[1] * sc)
    ctx.text(bx0, 80, _tr(ctx, "Kuvvet çokgeni (momentum dengesi)", "Force polygon (momentum balance)"), None, "l", 9.5,
             "ink", True)
    for i, (lab, dx, dy, key) in enumerate(vecs):
        a, b = P(pts[i]), P(pts[i + 1])
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 3:
            ctx.arrow(a[0], a[1], b[0], b[1], key, "dim", 10, 1.6)
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            L_ = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = -(b[1] - a[1]) / L_, (b[0] - a[0]) / L_
            ctx.text(mx + nx * 14, my + ny * 14, lab, key, "c", 8.5)
    a, b = P(pts[0]), P(pts[-1])
    if math.hypot(b[0] - a[0], b[1] - a[1]) > 3:
        ctx.arrow(a[0], a[1], b[0], b[1], "FR", "ink", 13, 3.0)
        ctx.text((a[0] + b[0]) / 2 + 10, (a[1] + b[1]) / 2 + 14, "F_R", "FR", "l", 9.5, "ink")
    ctx.circle(*a, 3, None, "ink", "ink")

    ctx.part("D1", x1s - 150, y1s + 10, x1s - 175, y1s + 60)
    ctx.part("D2", wr[i2 - 3][0], wr[i2 - 3][1], wr[i2 - 3][0] + 40, wr[i2 - 3][1] + 30)
    ctx.part("th", cx + 120 * math.cos(-th * 0.3), cy + 120 * math.sin(-th * 0.3), cx + 175, cy - 20)
    ctx.part("V1", x1s - 50, y1s, x1s - 90, y1s - 50)
    ctx.part("V2", x2s + d2[0] * 100, y2s + d2[1] * 100, x2s + d2[0] * 100 + 40, y2s + d2[1] * 100 + 10)
    ctx.part("p1", x1s - 30, y1s + r1 + 40, x1s - 50, y1s + r1 + 80)
    ctx.part("p2", pp[0] + d2[0] * 40, pp[1] + d2[1] * 40, pp[0] + d2[0] * 40 - 50, pp[1] + d2[1] * 40 + 20)
    ctx.part("FRx", ax + ux * L * 0.3, ay, ax + ux * L * 0.3, ay + (40 if uy < 0 else -40))
    ctx.part("FRy", ax + ux * L, ay + uy * L * 0.4, ax + ux * L + (40 if ux > 0 else -40), ay + uy * L * 0.4)
    ctx.part("FR", ax + ux * L * 0.7, ay + uy * L * 0.7, ax + ux * L * 0.7 - uy * 40, ay + uy * L * 0.7 + ux * 40)


# ================================================================ 3. tank
def tank(ctx):
    v, r = ctx.v, ctx.r
    Dt, Ht, H0, h2 = v["Dt"], v["Ht"], v["H0"], v["h2"]
    sc = min(400 / Ht, 260 / Dt)
    w, h = Dt * sc, Ht * sc
    cx, yb = 250, 520
    x0, x1, yt = cx - w / 2, cx + w / 2, yb - h
    t = 10
    shell = QPainterPath()
    shell.moveTo(x0 - t, yt)
    shell.lineTo(x0 - t, yb + t)
    shell.lineTo(x1 + t, yb + t)
    shell.lineTo(x1 + t, yt)
    shell.lineTo(x1, yt)
    shell.lineTo(x1, yb)
    shell.lineTo(x0, yb)
    shell.lineTo(x0, yt)
    shell.closeSubpath()
    ctx.path(shell, "Dt", "fill", "line")
    ctx.hatch(shell, None, 8)
    yl = yb - H0 * sc
    ctx.rect(x0, yl, w, yb - yl, "H0", "faint", "bg2")
    ctx.line(x0, yl, x1, yl, "H0", "ink", w=1.6)
    ctx.poly([(cx - 8, yl - 12), (cx + 8, yl - 12), (cx, yl - 2)], "H0", "ink", True, fill="bg")
    y2 = yb - h2 * sc
    ctx.line(x0, y2, x1, y2, "h2", "dim", DASH)
    ctx.poly([(cx + 40, y2 - 12), (cx + 56, y2 - 12), (cx + 48, y2 - 2)], "h2", "dim", True, fill=None)
    if v["Qin"] > 0 and r["heq"] <= Ht * 1.3:
        ye = yb - r["heq"] * sc
        ctx.line(x0 - 30, ye, x1 + 30, ye, "heq", "dim", DASHDOT)
        ctx.text(x1 + 34, ye, "h_d", "heq", "l", 9)
    # çıkış deliği ve jet (Torricelli)
    yo = yb - 12
    ctx.rect(x1 + t, yo - 7, 18, 14, "d", "line", "fill")
    Vj = r["V0"]
    pts = []
    for i in range(41):
        tt = i / 40 * 0.9
        pts.append((x1 + t + 18 + Vj * tt * 22, yo + 0.5 * 9.81 * tt * tt * 22 / max(1.0, Vj / 6)))
    pts = [(x, y) for x, y in pts if y < 600]
    ctx.poly(pts, "Q0", "ink")
    ctx.poly([(x, y + 6) for x, y in pts], "Q0", "faint")
    ctx.arrow(pts[3][0], pts[3][1] - 14, pts[9][0], pts[9][1] - 14, "Q0", "dim", 9)
    ctx.text(pts[9][0] + 8, pts[9][1] - 24, ctx.lab("Q0"), "Q0", "l", 9)
    # giriş
    xi = x0 + 0.25 * w
    ctx.rect(xi - 7, yt - 70, 14, 60, "Qin", "line", "fill")
    ctx.line(xi - 7, yt - 70, xi - 120, yt - 70, "Qin", "line")
    ctx.line(xi + 7, yt - 84, xi - 120, yt - 84, "Qin", "line")
    ctx.line(xi + 7, yt - 84, xi + 7, yt - 70, "Qin", "line")
    if v["Qin"] > 0:
        ctx.arrow(xi, yt - 6, xi, min(yl - 10, yt + 40), "Qin", "dim", 9)
    ctx.text(xi - 116, yt - 98, ctx.lab("Qin"), "Qin", "l", 9)
    # kontrol hacmi (su; serbest yüzey hareketli)
    _cv(ctx, [(x0 + 4, yl - 4), (x1 - 4, yl - 4), (x1 - 4, yb - 4), (x0 + 4, yb - 4)], at=(x0 + 10, yb - 18))
    ctx.text(x1 - 8, yl + 14, "dh/dt", "H0", "r", 8.5, "faint")
    # ölçüler
    ctx.dim(x0, yb + 36, x1, yb + 36, ctx.lab("Dt"), "Dt", side=1)
    ctx.dim(x0 - 34, yb, x0 - 34, yl, "", "H0")
    ctx.text(x0 - 40, (yb + yl) / 2, ctx.lab("H0"), "H0", "r", 9)
    ctx.dim(x0 - 90, yb, x0 - 90, y2, "", "h2")
    ctx.text(x0 - 96, (yb + y2) / 2, ctx.lab("h2"), "h2", "r", 9)
    ctx.text(x1 + t + 24, yo + 20, ctx.lab("d"), "d", "l", 9)
    # h(t)
    gx0, gy0, gx1, gy1 = 600, 500, 960, 90
    curve = r["curve"]
    tmax = curve[-1][0] / 60
    hmax = max(max(hh for _t, hh in curve), Ht * 0 + max(H0, h2), r["heq"] if v["Qin"] > 0 else 0) * 1.1 or 1
    X, Y = linmap(0, tmax, gx0, gx1), linmap(0, hmax, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, tmax, 5), nice(0, hmax, 5), _tr(ctx, "t, dk", "t, min"), "h, m", 3, 3)
    ctx.poly([(X(tt / 60), Y(hh)) for tt, hh in curve], "t", "ink")
    ctx.line(gx0, Y(h2), gx1, Y(h2), "h2", "faint", DASH)
    if v["Qin"] > 0 and r["heq"] < hmax:
        ctx.line(gx0, Y(r["heq"]), gx1, Y(r["heq"]), "heq", "faint", DASHDOT)
    if isinstance(r["t"], float):
        ctx.line(X(r["t"]), gy0, X(r["t"]), Y(h2), "t", "dim", DASH)
        ctx.circle(X(r["t"]), Y(h2), 4.5, "t", "ink", "ink")
        ctx.text(X(r["t"]) + 6, Y(h2) - 14, ctx.lab("t"), "t", "l", 9)
        tp = (X(r["t"]), Y(h2))
    else:
        tp = (gx1 - 40, Y(curve[-1][1]))
        ctx.text(gx1, gy1 + 10, ctx.val("t"), "t", "r", 8.5)
    ctx.text(gx0 + 6, gy1 + 12, "d(ρ·A_t·h)/dt = ṁ_g − ṁ_ç", None, "l", 9, "dim")

    ctx.part("Dt", cx + w * 0.3, yb + t, cx + w * 0.3 + 30, yb + 70)
    ctx.part("H0", x0 + w * 0.15, yl, x0 + w * 0.15 - 20, yl - 50)
    ctx.part("h2", cx + 48, y2, cx + 80, y2 - 40)
    ctx.part("d", x1 + t + 9, yo - 7, x1 + t + 40, yo - 60)
    ctx.part("Qin", xi - 60, yt - 77, xi - 80, yt - 130)
    ctx.part("Q0", pts[min(20, len(pts) - 1)][0], pts[min(20, len(pts) - 1)][1], pts[min(20, len(pts) - 1)][0] + 30,
             pts[min(20, len(pts) - 1)][1] + 40)
    if v["Qin"] > 0 and r["heq"] <= Ht * 1.3:
        ctx.part("heq", x1 + 20, yb - r["heq"] * sc, x1 + 60, yb - r["heq"] * sc + 30)
    else:
        ctx.part("heq", gx0 + 20, gy0, gx0 + 20, gy0 + 30)
    ctx.part("t", tp[0], tp[1], tp[0] + 30, tp[1] + 50)


# ================================================================ 4. roket
def rocket(ctx):
    v, r = ctx.v, ctx.r
    cx, ytop, yb = 230, 40, 360
    R = 44
    body = [(cx - R, ytop + 90), (cx - R, yb), (cx + R, yb), (cx + R, ytop + 90)]
    ctx.poly(body, "m0", "line", True, fill="fill")
    nose = QPainterPath()
    nose.moveTo(cx - R, ytop + 90)
    nose.quadTo(cx - R, ytop + 20, cx, ytop)
    nose.quadTo(cx + R, ytop + 20, cx + R, ytop + 90)
    nose.closeSubpath()
    ctx.path(nose, "m0", "fill", "line")
    # itici tankı (dolu oran ζ)
    tk0, tk1 = ytop + 120, yb - 30
    ctx.rect(cx - R + 8, tk0, 2 * R - 16, tk1 - tk0, "m0", "faint", None)
    yf = tk1 - (tk1 - tk0) * r["zeta"]
    pth = _rectp(cx - R + 8, yf, 2 * R - 16, tk1 - yf)
    ctx.path(pth, "MR", "bg2", "faint")
    ctx.hatch(pth, "MR" if ctx.on("MR") else None, 9)
    ctx.text(cx, (yf + tk1) / 2, "m_p", "MR", "c", 9, "ink")
    # kanatçıklar
    for sg in (-1, 1):
        ctx.poly([(cx + sg * R, yb - 70), (cx + sg * (R + 34), yb + 6), (cx + sg * R, yb)], None, "line", True, fill="fill")
    # lüle (çan)
    re = max(18.0, min(70.0, 44 * (v["De"] / 400) ** 0.5))
    ye = yb + 60
    ctx.poly([(cx - 16, yb), (cx - 12, yb + 14), (cx - re, ye), (cx + re, ye), (cx + 12, yb + 14), (cx + 16, yb)],
             "De", "line", True, fill="fill")
    # egzoz
    pl = [(cx - re, ye), (cx - re * 1.5, ye + 90), (cx + re * 1.5, ye + 90), (cx + re, ye)]
    ctx.poly(pl, "ve", "faint", True, fill="bg2")
    ctx.arrow(cx, ye + 10, cx, ye + 80, "ve", "ink", 11, 1.8)
    ctx.text(cx + 12, ye + 60, ctx.lab("ve"), "ve", "l", 9)
    # kontrol hacmi ve çıkış kesiti
    cvx0, cvx1 = cx - R - 60, cx + R + 60
    _cv(ctx, [(cvx0, ytop - 20), (cvx1, ytop - 20), (cvx1, ye), (cvx0, ye)], at=(cvx0 + 6, ytop - 6))
    ctx.line(cx - re - 10, ye, cx + re + 10, ye, "pe", "ink", w=2.4)
    _sec(ctx, cx + re + 22, ye + 12, "e")
    ctx.text(cx - re - 14, ye + 14, "pₑ, Aₑ", "pe", "r", 9)
    for y in (ytop + 40, ytop + 180, ytop + 320):          # ortam basıncı pₐ
        ctx.arrow(cvx0 - 30, y, cvx0 - 4, y, None, "faint", 8)
        ctx.arrow(cvx1 + 30, y, cvx1 + 4, y, None, "faint", 8)
    ctx.text(cvx1 + 34, ytop + 180, "pₐ", None, "l", 9)
    ctx.dim(cx - re, ye + 110, cx + re, ye + 110, "", "De")
    ctx.text(cx + re + 8, ye + 110, ctx.lab("De"), "De", "l", 9)
    # itki
    Fs = 60
    ctx.arrow(cx + R + 18, ytop + 160, cx + R + 18, ytop + 160 - Fs, "F", "ink", 13, 3.2)
    ctx.text(cx + R + 26, ytop + 110, ctx.lab("F"), "F", "l", 9.5, "ink")
    ctx.text(cx - R - 70, yb - 10, ctx.lab("mdot"), "mdot", "r", 9)
    ctx.line(cx - R - 66, yb - 10, cx - 14, yb + 10, "mdot", "faint")
    ctx.text(cx - R - 8, ytop + 100, "m_0", "m0", "r", 9)
    # sağ üst: Tsiolkovsky
    gx0, gy0, gx1, gy1 = 600, 300, 960, 80
    MRm = max(10.0, r["MR"] * 1.3)
    dvm = r["c"] * math.log(MRm)
    X, Y = linmap(1, MRm, gx0, gx1), linmap(0, dvm * 1.05, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(1, MRm, 5), nice(0, dvm, 4), "MR = m_0 / m_f", "Δv, m/s", 3, 4)
    ctx.poly([(X(1 + (MRm - 1) * i / 80), Y(r["c"] * math.log(1 + (MRm - 1) * i / 80))) for i in range(81)], "dv", "ink")
    px, py = X(r["MR"]), Y(r["dv"])
    ctx.line(px, gy0, px, py, "MR", "faint", DASH)
    ctx.line(gx0, py, px, py, "dv", "faint", DASH)
    ctx.circle(px, py, 5, "dv", "ink", "ink")
    ctx.text(px + 8, py + 14, ctx.lab("dv"), "dv", "l", 9)
    ctx.text(gx1, gy1 - 14, f"c = {_f(ctx, r['c'])} m/s", None, "r", 8.5)
    # sağ alt: itki terimleri
    bx0, bx1, by = 640, 960, 400
    Fmax = max(abs(r["Fm"]), abs(r["Fp"]), abs(r["F"]), 1e-9)
    zero = bx0 + (bx1 - bx0) * (0.25 if r["Fp"] < 0 else 0.05)
    S_ = (bx1 - zero - 20) / Fmax
    ctx.line(zero, by - 20, zero, by + 110, None, "faint")
    for i, (lab, val, key) in enumerate((("ṁvₑ", r["Fm"], "Fm"), ("(pₑ − pₐ)Aₑ", r["Fp"], "Fp"), ("F", r["F"], "F"))):
        y = by + 30 * i
        x_a, x_b = sorted((zero, zero + val * S_))
        ctx.rect(x_a, y - 9, max(1.0, x_b - x_a), 18, key, "line", "bg2" if key != "F" else "fill")
        ctx.text(zero - 8 if val >= 0 else x_a - 8, y, lab, key, "r", 8.5)
        ctx.text((x_b + 6) if val >= 0 else (zero + 6), y, f"{_f(ctx, val)} kN", key, "l", 8.5)
    ctx.text(bx0 - 40, by - 50, _tr(ctx, "Momentum dengesi: F = ṁvₑ + (pₑ − pₐ)Aₑ", "Momentum balance: F = ṁvₑ + (pₑ − pₐ)Aₑ"),
             None, "l", 9.5, "ink", True)

    ctx.part("De", cx - re * 0.5, ye + 110, cx - re - 60, ye + 100)
    ctx.part("mdot", cx - R - 40, yb - 4, cx - R - 90, yb + 30)
    ctx.part("ve", cx, ye + 50, cx - 70, ye + 80)
    ctx.part("pe", cx - re * 0.6, ye, cx - re - 60, ye - 30)
    ctx.part("Fm", zero + 60, by + 9, zero + 90, by + 20)
    ctx.part("Fp", zero + r["Fp"] * S_ / 2, by + 30, zero + r["Fp"] * S_ / 2 + 10, by + 30 + 26)
    ctx.part("F", cx + R + 18, ytop + 120, cx + R + 70, ytop + 70)
    ctx.part("m0", cx - R, ytop + 140, cx - R - 50, ytop + 170)
    ctx.part("MR", cx + R - 8, (yf + tk1) / 2, cx + R + 60, (yf + tk1) / 2 + 30)
    ctx.part("dv", px, py, px - 40, py - 40)


# ================================================================ 5. açık sistem enerji dengesi
def _device(ctx, dev, cx, cy):
    """Cihaz simgesi; (giriş noktası, çıkış noktası, mil ucu ya da None) döndürür."""
    if dev == 1:                                            # türbin: girişte dar, çıkışta geniş
        pts = [(cx - 70, cy - 30), (cx + 70, cy - 80), (cx + 70, cy + 80), (cx - 70, cy + 30)]
        ctx.poly(pts, "W", "line", True, fill="fill")
        return (cx - 70, cy), (cx + 70, cy), (cx, cy)
    if dev == 2:                                            # kompresör / pompa
        pts = [(cx - 70, cy - 80), (cx + 70, cy - 30), (cx + 70, cy + 30), (cx - 70, cy + 80)]
        ctx.poly(pts, "W", "line", True, fill="fill")
        return (cx - 70, cy), (cx + 70, cy), (cx, cy)
    if dev == 3:                                            # lüle
        up = [(cx - 90, cy - 60), (cx - 10, cy - 50), (cx + 40, cy - 22), (cx + 90, cy - 18)]
        ctx.poly(up, "V2", "ink")
        ctx.poly([(x, 2 * cy - y) for x, y in up], "V2", "ink")
        ctx.rect(cx - 90, cy - 62, 6, 124, None, "line", "fill")
        return (cx - 90, cy), (cx + 90, cy), None
    if dev == 4:                                            # kısılma vanası
        ctx.line(cx - 110, cy - 16, cx - 30, cy - 16, None, "ink")
        ctx.line(cx - 110, cy + 16, cx - 30, cy + 16, None, "ink")
        ctx.line(cx + 30, cy - 16, cx + 110, cy - 16, None, "ink")
        ctx.line(cx + 30, cy + 16, cx + 110, cy + 16, None, "ink")
        ctx.poly([(cx - 30, cy - 32), (cx + 30, cy + 32), (cx + 30, cy - 32), (cx - 30, cy + 32)], "p2", "ink", True,
                 fill="fill")
        ctx.line(cx, cy, cx, cy - 70, None, "line")
        ctx.line(cx - 26, cy - 70, cx + 26, cy - 70, None, "ink", w=2.4)
        return (cx - 110, cy), (cx + 110, cy), None
    ctx.rect(cx - 70, cy - 60, 140, 120, "T2", "line", "fill")       # karışma odası
    return (cx - 70, cy), (cx + 70, cy), None


def energy(ctx):
    v, r = ctx.v, ctx.r
    dev = round(v["dev"])
    cx, cy = 280, 260
    pin, pout, shaft = _device(ctx, dev, cx, cy)
    _cv(ctx, [(cx - 135, cy - 125), (cx + 135, cy - 125), (cx + 135, cy + 125), (cx - 135, cy + 125)],
        at=(cx - 128, cy - 112))
    # giriş / çıkış akışları
    ctx.arrow(pin[0] - 120, pin[1], pin[0] - 4, pin[1], "m", "ink", 11, 2.0)
    _sec(ctx, cx - 135, pin[1] + 22, 1)
    ctx.text(pin[0] - 120, pin[1] - 40, f"p_1 = {_f(ctx, v['p1'])} kPa", "p1", "l", 9)
    ctx.text(pin[0] - 120, pin[1] - 24, f"T_1 = {_f(ctx, v['T1'])} °C", "T1", "l", 9)
    ctx.text(pin[0] - 120, pin[1] + 22, ctx.lab("m"), "m", "l", 9)
    ctx.arrow(pout[0] + 4, pout[1], pout[0] + 120, pout[1], "V2", "ink", 11, 2.0)
    _sec(ctx, cx + 135, pout[1] + 22, 2)
    p2 = v["p1"] if dev == 5 else v["p2"]
    ctx.text(pout[0] + 16, pout[1] - 40, f"p_2 = {_f(ctx, p2)} kPa", "p2", "l", 9)
    ctx.text(pout[0] + 16, pout[1] - 24, f"T_2 = {_f(ctx, r['T2'])} °C", "T2", "l", 9)
    ctx.text(pout[0] + 16, pout[1] + 22, f"V_2 = {_f(ctx, r['V2'])} m/s", "V2", "l", 9)
    if dev == 5:
        ctx.arrow(cx, cy + 200, cx, cy + 64, "m", "ink", 11, 2.0)
        _sec(ctx, cx + 22, cy + 125, 3)
        ctx.text(cx + 12, cy + 185, f"ṁ_2 = {_f(ctx, v['m2'])} kg/s, T_3 = {_f(ctx, v['T3'])} °C", None, "l", 9)
    wpt = (cx, cy - 125)
    if shaft is not None:
        ctx.line(shaft[0], shaft[1], shaft[0], cy - 165, "W", "ink", w=3.2)
        up = r["W"] >= 0
        ya, yb_ = (cy - 145, cy - 195) if up else (cy - 195, cy - 145)
        ctx.arrow(cx + 24, ya, cx + 24, yb_, "W", "ink", 12, 2.2)
        ctx.text(cx + 34, cy - 185, ctx.lab("W"), "W", "l", 9.5, "ink")
        wpt = (cx + 24, cy - 170)
    else:
        ctx.text(cx + 140, cy - 140, "Ẇ = 0", "W", "l", 9)
        wpt = (cx + 140, cy - 140)
    qpt = (cx - 60, cy + 160)
    if dev in (1, 2, 5):
        q = r["Q"]
        y0, y1 = (cy + 190, cy + 128) if q >= 0 else (cy + 128, cy + 190)
        pts = [(cx - 60 + 6 * math.sin((y - y0) / 8), y) for y in
               [y0 + (y1 - y0) * i / 30 for i in range(31)]]
        ctx.poly(pts[:-3], "Q", "ink")
        ctx.head(pts[-4][0], pts[-4][1], cx - 60, y1, "Q", "ink", 10)
        ctx.text(cx - 72, cy + 175, ctx.lab("Q"), "Q", "r", 9)
    else:
        ctx.text(cx - 72, cy + 160, _tr(ctx, "Q̇ = 0 (adyabatik)", "Q̇ = 0 (adiabatic)"), "Q", "r", 9)
    ctx.text(cx - 135, cy + 230, _tr(ctx, "Q̇ − Ẇ = ΣṁΔ(h + V²/2 + gz)", "Q̇ − Ẇ = ΣṁΔ(h + V²/2 + gz)"), None, "l", 9.5,
             "ink", True)
    ctx.text(cx - 135, cy + 250, f"Ṡ_üre = {_f(ctx, r['Sgen'])} kW/K, Ẋ_y = {_f(ctx, r['Xd'])} kW", "Sgen", "l", 9)
    # sağ üst: T–s
    fl = CV._Fluid(v)
    gx0, gy0, gx1, gy1 = 620, 320, 960, 70
    s1, s2, T1, T2 = r["s1"], r["s2"], v["T1"] + 273.15, r["T2"] + 273.15
    pts_s = [s1, s2]
    pts_T = [T1, T2]
    p1 = v["p1"]
    st = []
    if dev in (1, 2, 3):
        T2s = fl.T_ps(p2, s1)
        st.append(("2s", s1, T2s))
        pts_T.append(T2s)
    if dev == 5:
        T3 = v["T3"] + 273.15
        s3 = fl.hs(p1, T3)[1]
        st.append(("3", s3, T3))
        pts_s.append(s3)
        pts_T.append(T3)
    smin, smax = min(pts_s), max(pts_s)
    Tmin, Tmax = min(pts_T), max(pts_T)
    ds = max(smax - smin, 0.2)
    dT = max(Tmax - Tmin, 20)
    s_lo, s_hi = smin - 0.25 * ds, smax + 0.25 * ds
    T_lo, T_hi = Tmin - 0.15 * dT, Tmax + 0.15 * dT
    if fl.kind == 3:
        T_lo = max(T_lo, 273.16)
    X, Y = linmap(s_lo, s_hi, gx0, gx1), linmap(T_lo - 273.15, T_hi - 273.15, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(s_lo, s_hi, 4), nice(T_lo - 273.15, T_hi - 273.15, 4), "s, kJ/(kg·K)",
          "T, °C", 3, 3)

    def conv(pts):
        return [(X(s), Y(T - 273.15)) for s, T in pts]

    inside = lambda q: gx0 <= q[0] <= gx1 and gy1 <= q[1] <= gy0
    ctx.p.save()
    ctx.p.setClipRect(QRectF(gx0, gy1, gx1 - gx0, gy0 - gy1), Qt.ClipOperation.IntersectClip)
    labels = []
    if fl.kind == 3:                                        # doyma eğrisi
        from .calc import steam as ST
        dome_l, dome_r = [], []
        for i in range(60):
            T = 273.16 + (min(max(T_hi, 300), 646) - 273.16) * i / 59
            pm = ST.psat(T)
            dome_l.append((ST.region1(pm, T)[1], T))
            dome_r.append((ST.region2(pm, T)[1], T))
        ctx.poly(conv(dome_l + dome_r[::-1]), None, "faint")
    for p in sorted({p1, p2}):                              # izobarlar
        iso = []
        if fl.kind == 3:
            from .calc import steam as ST
            Ts = ST.tsat(p / 1000)
            for i in range(50):
                T = T_lo + (Ts - 0.01 - T_lo) * i / 49
                if 273.16 <= T < Ts:
                    iso.append((fl.hs(p, T)[1], T))
            iso.sort()
            sat = ST.sat(p / 1000)
            iso += [(sat[3], Ts), (sat[4], Ts)]
            for i in range(1, 50):
                T = Ts + 0.01 + (max(T_hi, Ts + 1) - Ts) * i / 49
                if T <= 1073.15:
                    iso.append((fl.hs(p, T)[1], T))
        else:
            for i in range(60):
                T = T_lo + (T_hi - T_lo) * i / 59
                iso.append((fl.hs(p, T)[1], T))
        c = conv(iso)
        if len(c) > 1:
            ctx.poly(c, "p1" if p == p1 else "p2", "faint", style=DOT)
            ins = [q for q in c if inside(q)]
            if ins:
                labels.append((ins[-1], p))
    ctx.p.restore()
    for q, p in labels:
        ctx.text(min(q[0], gx1 - 50) + 4, q[1] + 10, f"{_f(ctx, p)} kPa", None, "l", 8, "faint")
    P1 = (X(s1), Y(T1 - 273.15))
    P2 = (X(s2), Y(T2 - 273.15))
    for lab, s, T in st:
        Pq = (X(s), Y(T - 273.15))
        ctx.line(*(P1 if lab == "2s" else Pq), *(Pq if lab == "2s" else P2), None, "dim", DASH)
        ctx.circle(*Pq, 3.5, None, "ink", "bg")
        ctx.text(Pq[0] + 7, Pq[1] + 10, lab, None, "l", 8.5)
    ctx.line(*P1, *P2, "T2", "ink", w=2.0)
    ctx.circle(*P1, 4, "T1", "ink", "ink")
    ctx.circle(*P2, 4, "T2", "ink", "ink")
    ctx.text(P1[0] - 8, P1[1] - 10, "1", "T1", "r", 9)
    ctx.text(P2[0] + 8, P2[1] - 10, "2", "T2", "l", 9)
    # sağ alt: enerji terimleri
    terms = [("Q̇", r["Q"], "Q"), ("−Ẇ", -r["W"], "W"), ("ΔḢ", r["dH"], "dH"), ("ΔĖ_k", r["dKE"], None),
             ("ΔĖ_p", r["dPE"], None)]
    mx = max(abs(t[1]) for t in terms) or 1
    bx0, bx1, by = 720, 950, 400
    zero = (bx0 + bx1) / 2
    S_ = (bx1 - zero) / mx
    ctx.line(zero, by - 14, zero, by + 30 * len(terms) - 14, None, "faint")
    ctx.text(620, by - 34, _tr(ctx, "Enerji terimleri, kW", "Energy terms, kW"), None, "l", 9.5, "ink", True)
    for i, (lab, val, key) in enumerate(terms):
        y = by + 30 * i
        xa, xb = sorted((zero, zero + val * S_))
        ctx.rect(xa, y - 8, max(1.0, xb - xa), 16, key, "line", "bg2")
        ctx.text(bx0 - 50, y, lab, key, "r", 9)
        ctx.text(bx0 - 44, y, _f(ctx, val), key, "l", 8.5)

    ctx.part("m", pin[0] - 90, pin[1], pin[0] - 110, pin[1] + 50)
    ctx.part("p1", pin[0] - 60, pin[1] - 44, pin[0] - 60, pin[1] - 80)
    ctx.part("T1", P1[0], P1[1], P1[0] - 40, P1[1] - 30)
    ctx.part("p2", pout[0] + 70, pout[1] - 44, pout[0] + 90, pout[1] - 80)
    ctx.part("T2", P2[0], P2[1], P2[0] + 30, P2[1] + 40)
    ctx.part("V2", pout[0] + 90, pout[1], pout[0] + 110, pout[1] + 50)
    ctx.part("W", wpt[0], wpt[1], wpt[0] + 60, wpt[1] - 10)
    ctx.part("Q", qpt[0], qpt[1], qpt[0] - 50, qpt[1] + 40)
    ctx.part("dH", zero + r["dH"] * S_ / 2, by + 60 + 8, zero + r["dH"] * S_ / 2 + 20, by + 60 + 40)
    ctx.part("Sgen", cx - 60, cy + 250, cx - 100, cy + 290 - 10)


# ================================================================ 6. ISA
def isa(ctx):
    v, r = ctx.v, ctx.r
    H, dT = r["H"], v["dT"]
    y0, y1 = 560, 80
    Yh = linmap(0, 20000, y0, y1)
    # katman sütunu
    cx0, cx1 = 60, 170
    ctx.rect(cx0, Yh(11000), cx1 - cx0, y0 - Yh(11000), None, "faint", "bg2")
    ctx.rect(cx0, y1, cx1 - cx0, Yh(11000) - y1, None, "faint", "fill")
    ctx.text((cx0 + cx1) / 2, (y0 + Yh(11000)) / 2, _tr(ctx, "troposfer", "troposphere"), None, "c", 9)
    ctx.text((cx0 + cx1) / 2, (Yh(11000) + y1) / 2, _tr(ctx, "stratosfer", "stratosphere"), None, "c", 9)
    ctx.line(cx0, Yh(11000), 940, Yh(11000), None, "faint", DASH)
    ctx.text(cx0 + 4, Yh(11000) - 9, _tr(ctx, "tropopoz 11 km", "tropopause 11 km"), None, "l", 8, "dim")
    for k in range(0, 21, 2):
        ctx.line(cx0 - 6, Yh(k * 1000), cx0, Yh(k * 1000), None, "faint")
        ctx.text(cx0 - 9, Yh(k * 1000), f"{k}", None, "r", 8.5)
    ctx.text(cx0 - 9, y1 - 18, "H, km", None, "r", 9)
    yh = Yh(max(-1000, min(20000, H)))
    ctx.line(cx0, yh, 960, yh, "h", "dim", DASHDOT)
    ctx.poly([(cx1 - 30, yh), (cx1 - 50, yh - 7), (cx1 - 46, yh), (cx1 - 50, yh + 7)], "h", "ink", True, fill="ink")
    ctx.text(cx1 - 56, yh - 12, ctx.lab("h"), "h", "r", 9)
    Hs = [i * 250 for i in range(81)]
    panels = [("T, K", 190, 310, lambda h, d: FL.isa(h, d)[0], "T", 3),
              ("p, kPa", 0, 110, lambda h, d: FL.isa(h, d)[1] / 1000, "p", 3),
              ("ρ, kg/m³", 0, 1.4, lambda h, d: FL.isa(h, d)[2], "rho", 3)]
    xs = [(230, 450), (490, 710), (750, 960)]
    pts_at = {}
    for (lab, lo, hi, f, key, dd), (a, b) in zip(panels, xs):
        if key == "T":
            lo, hi = min(lo, 216.65 + dT - 10), max(hi, 288.15 + dT + 10)
        X = linmap(lo, hi, a, b)
        chart(ctx, a, y0, b, y1, X, Yh, nice(lo, hi, 4), [], lab, "", dd, 1)
        ctx.poly([(X(f(h, 0)), Yh(h)) for h in Hs], key, "ink")
        if abs(dT) > 1e-9 and key in ("T", "rho"):
            ctx.poly([(X(f(h, dT)), Yh(h)) for h in Hs], key, "dim", style=DASH)
        val = r[key]
        px = X(val)
        ctx.circle(px, yh, 4.5, key, "ink", "ink")
        ctx.text(px + 8, yh - 12, f"{_f(ctx, val)}", key, "l", 9)
        pts_at[key] = (px, yh)
        if key == "rho":
            yd = Yh(max(-1000, min(20000, r["Hd"])))
            if abs(r["Hd"] - H) > 50:
                ctx.line(px, yh, px, yd, "Hd", "dim", DOT)
                ctx.circle(px, yd, 3.5, "Hd", "ink", "bg")
                ctx.text(px + 8, yd + (10 if yd > yh else -10), "H_ρ", "Hd", "l", 9)
            pts_at["Hd"] = (px, yd)
    ctx.text(230, 40, f"a = {_f(ctx, r['a'])} m/s · μ = {_f(ctx, r['mu'])} Pa·s", "a", "l", 9)
    ctx.text(620, 40, f"M = {_f(ctx, r['M'], 3)} · Re = {_f(ctx, r['Re'])} · V_C = {ctx.val('cas')}", "M", "l", 9)
    if abs(dT) > 1e-9:
        ctx.text(960, y1 - 18, _tr(ctx, f"kesikli: ISA {dT:+g} °C", f"dashed: ISA {dT:+g} °C"), None, "r", 8.5, "faint")

    ctx.part("h", cx1 - 40, yh, cx1 - 30, yh + 40)
    ctx.part("T", *pts_at["T"], pts_at["T"][0] + 30, pts_at["T"][1] + 40)
    ctx.part("p", *pts_at["p"], pts_at["p"][0] + 30, pts_at["p"][1] + 40)
    ctx.part("rho", *pts_at["rho"], pts_at["rho"][0] - 40, pts_at["rho"][1] + 40)
    ctx.part("a", 280, 40, 250, 14)
    ctx.part("Hd", *pts_at["Hd"], pts_at["Hd"][0] + 40, pts_at["Hd"][1] - 30)
    ctx.part("M", 660, 40, 640, 14)


# ================================================================ 7. kanat
def wing(ctx):
    v, r = ctx.v, ctx.r
    b, S = v["b"], v["S"]
    c = S / b
    # plan görünüşü (dikdörtgen kanat, gövde)
    sc = min(400 / b, 90 / c)
    cx, cy = 270, 150
    hw, hc = b * sc / 2, c * sc
    ctx.rect(cx - hw, cy - hc / 2, 2 * hw, hc, "S", "line", "fill")
    ctx.poly([(cx - 14, cy - 90), (cx + 14, cy - 90), (cx + 16, cy + 60), (cx + 8, cy + 120), (cx - 8, cy + 120),
              (cx - 16, cy + 60)], None, "line", True, fill="bg2")
    ctx.rect(cx - 60, cy + 104, 120, 18, None, "line", "fill")
    ctx.text(cx + 20, cy - 80, _tr(ctx, "uçuş yönü ↑", "flight direction ↑"), None, "l", 8.5, "faint")
    ctx.dim(cx - hw, cy - 104, cx + hw, cy - 104, ctx.lab("b"), "b", side=-1)
    ctx.ext(cx - hw, cy - hc / 2 - 4, cx - hw, cy - 110, "b")
    ctx.ext(cx + hw, cy - hc / 2 - 4, cx + hw, cy - 110, "b")
    ctx.dim(cx + hw + 18, cy - hc / 2, cx + hw + 18, cy + hc / 2, "", "S")
    ctx.text(cx + hw + 26, cy, f"c = {_f(ctx, c, 3)} m", "S", "l", 9)
    ctx.text(cx - hw + 6, cy + hc / 2 + 16, f"{ctx.lab('S')} · {ctx.lab('AR')}", "AR", "l", 9)
    # profil ve kuvvetler
    al = r["aoa"]
    pc, ch = (250, 440), 280
    prof = [(pc[0] - ch * 0.35 + x * ch, pc[1] - y * ch) for x, y in naca4("2412", 36)]
    prof = _rot(prof, pc[0], pc[1], -al)
    ctx.poly(prof, "aoa", "line", True, fill="fill")
    le = _rot([(pc[0] - ch * 0.35, pc[1])], pc[0], pc[1], -al)[0]
    te = _rot([(pc[0] + ch * 0.65, pc[1])], pc[0], pc[1], -al)[0]
    ctx.line(le[0] - 30 * math.cos(math.radians(al)), le[1] - 30 * math.sin(math.radians(al)), te[0] + 20, te[1] + 20 *
             math.tan(math.radians(al)), None, "center")
    ctx.arrow(pc[0] - 230, pc[1] + 0, pc[0] - 140, pc[1], None, "dim", 11, 1.6)
    ctx.text(pc[0] - 228, pc[1] - 14, "V∞", None, "l", 9.5)
    ctx.line(le[0] - 40, pc[1], te[0] + 40, pc[1], None, "faint", DASH)
    ra = 120
    a0 = 0
    ctx.poly([(pc[0] + ra * math.cos(math.radians(-t)), pc[1] - ra * math.sin(math.radians(-t))) for t in
              [a0 + (al) * i / 16 for i in range(17)]], "aoa", "dim")
    ctx.text(pc[0] + ra + 10, pc[1] + ra * math.sin(math.radians(al / 2)) - 2, ctx.lab("aoa"), "aoa", "l", 9)
    ac = (pc[0] - ch * 0.10, pc[1] - 2)
    Lp = 120
    Dp = max(10.0, Lp * r["CD"] / r["CL"] * 2.5) if r["CL"] > 0 else 10.0
    ctx.arrow(ac[0], ac[1], ac[0], ac[1] - Lp, "CL", "ink", 13, 3.0)
    ctx.text(ac[0] + 8, ac[1] - Lp + 6, f"L = W, {ctx.lab('CL')}", "CL", "l", 9, "ink")
    ctx.arrow(ac[0], ac[1], ac[0] + Dp, ac[1], "D", "ink", 12, 2.6)
    ctx.text(ac[0] + Dp + 6, ac[1] + 14, f"D = {_f(ctx, r['D'])} N", "D", "l", 9, "ink")
    ctx.text(pc[0] - 230, 590, f"NACA 2412 · ρ = {_f(ctx, r['rho'])} kg/m³ · q = {_f(ctx, r['q'])} Pa", None, "l", 8.5,
             "faint")
    # kutupsal
    gx0, gy0, gx1, gy1 = 620, 290, 960, 60
    CLmax = v["CLmax"]
    pol = FL.polar_points(v["CD0"], r["K"], CLmax)
    cdm = max(p[0] for p in pol) * 1.05
    X, Y = linmap(0, cdm, gx0, gx1), linmap(-0.3 * CLmax, CLmax * 1.1, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, cdm, 4), nice(-0.3 * CLmax, CLmax, 4), "C_D", "C_L", 3, 3)
    ctx.poly([(X(a), Y(bb)) for a, bb in pol], "CD", "ink")
    cds = v["CD0"] + r["K"] * r["CLs"] ** 2
    k_ = r["CLs"] / cds
    xe = min(cdm, (CLmax * 1.1) / k_)
    ctx.line(X(0), Y(0), X(xe), Y(xe * k_), "LD", "dim", DASH)
    ctx.circle(X(cds), Y(r["CLs"]), 4, "LD", "ink", "bg")
    ctx.text(X(cds) - 8, Y(r["CLs"]) - 12, "(L/D)_max", "LD", "r", 8.5)
    ctx.line(gx0, Y(CLmax), gx1, Y(CLmax), "Vs", "faint", DASH)
    ctx.text(gx1 - 4, Y(CLmax) - 9, "C_Lmax", "Vs", "r", 8.5)
    ctx.circle(X(r["CD"]), Y(r["CL"]), 5, "CL", "ink", "ink")
    ctx.text(X(r["CD"]) + 8, Y(r["CL"]) + 12, f"L/D = {_f(ctx, r['LD'], 3)}", "LD", "l", 8.5)
    # gereken güç
    hx0, hy0, hx1, hy1 = 620, 560, 960, 360
    W, rho, Ss, K, CD0 = r["W"], r["rho"], S, r["K"], v["CD0"]
    Vs = r["Vs"]
    Vm = max(2.6 * r["Vmd"], v["V"] * 1.15)
    PR = lambda V: 0.5 * rho * V ** 3 * Ss * CD0 + 2 * K * W * W / (rho * Ss * V) if V > 0 else 0
    Vg = [Vs + (Vm - Vs) * i / 80 for i in range(81)]
    Pm = max(PR(x) for x in Vg) / 1000 * 1.08
    X2, Y2 = linmap(0, Vm, hx0, hx1), linmap(0, Pm, hy0, hy1)
    chart(ctx, hx0, hy0, hx1, hy1, X2, Y2, nice(0, Vm, 5), nice(0, Pm, 4), "V, m/s", "P_R, kW", 3, 3)
    ctx.poly([(X2(x), Y2(PR(x) / 1000)) for x in Vg], "PR", "ink")
    ctx.line(X2(Vs), hy0, X2(Vs), hy1, "Vs", "dim", DASH)
    ctx.text(X2(Vs) + 4, hy1 + 10, "V_s", "Vs", "l", 8.5)
    for Vk, lab in ((r["Vmp"], "V_mp"), (r["Vmd"], "V_md")):
        if Vk > Vs:
            ctx.circle(X2(Vk), Y2(PR(Vk) / 1000), 3.5, None, "ink", "bg")
            ctx.text(X2(Vk), Y2(PR(Vk) / 1000) + 16, lab, None, "c", 8)
    ctx.circle(X2(v["V"]), Y2(r["PR"]), 5, "PR", "ink", "ink")
    ctx.text(X2(v["V"]) + 8, Y2(r["PR"]) - 12, ctx.lab("PR"), "PR", "l", 8.5)

    ctx.part("b", cx - hw * 0.5, cy - 104, cx - hw * 0.5 - 20, cy - 70)
    ctx.part("S", cx + hw * 0.6, cy, cx + hw * 0.6 + 10, cy + hc / 2 + 40)
    ctx.part("AR", cx - hw + 60, cy + hc / 2 + 16, cx - hw + 30, cy + hc / 2 + 50)
    ctx.part("CL", ac[0], ac[1] - Lp * 0.6, ac[0] - 50, ac[1] - Lp * 0.6 - 10)
    ctx.part("aoa", te[0], te[1], te[0] + 40, te[1] + 40)
    ctx.part("CD", X(pol[45][0]), Y(pol[45][1]), X(pol[45][0]) + 40, Y(pol[45][1]) + 10)
    ctx.part("LD", X(xe * 0.6), Y(xe * 0.6 * k_), X(xe * 0.6) - 40, Y(xe * 0.6 * k_) - 10)
    ctx.part("D", ac[0] + Dp * 0.6, ac[1], ac[0] + Dp * 0.6 + 20, ac[1] + 50)
    ctx.part("Vs", X2(Vs), hy0 - 40, X2(Vs) - 30, hy0 - 10)
    ctx.part("PR", X2(v["V"]), Y2(r["PR"]), X2(v["V"]) + 30, Y2(r["PR"]) + 40)


# ================================================================ 8. uçak performansı
def perf(ctx):
    v, r = ctx.v, ctx.r
    Lr = v["Lr"]
    sto = r["sto"] if isinstance(r["sto"], float) else Lr
    span = max(Lr, 1.25 * sto, r["sl"] / 0.6) * 1.08
    x0, x1, yg = 60, 940, 170
    X = linmap(0, span, x0, x1)
    ctx.rect(X(0), yg, X(Lr) - X(0), 12, "m", "line", "fill")
    for k in range(1, 12):
        xx = X(Lr * k / 12)
        ctx.line(xx - 10, yg + 6, xx + 4, yg + 6, None, "faint")
    ctx.line(x0 - 20, yg + 12, x1, yg + 12, None, "faint")
    ctx.text(X(Lr) - 4, yg + 26, f"{_tr(ctx, 'pist', 'runway')} L_p = {_f(ctx, Lr)} m", None, "r", 8.5)
    # kalkış: yer koşusu + tırmanma
    _plane_side(ctx, X(0), yg, 46)
    xs = X(sto)
    gam = r["gam"]
    ang = max(4.0, min(25.0, gam))
    L_climb = 220
    ctx.line(xs, yg, xs + L_climb * math.cos(math.radians(ang)), yg - L_climb * math.sin(math.radians(ang)), "rc", "ink",
             DASH)
    _plane_side(ctx, xs + L_climb * math.cos(math.radians(ang)) - 30, yg - L_climb * math.sin(math.radians(ang)), 40,
                "rc", ang)
    if isinstance(r["sto"], float):
        ctx.dim(X(0), yg - 60, xs, yg - 60, f"s_K = {_f(ctx, r['sto'])} m", "sto", side=-1)
        ctx.ext(xs, yg - 4, xs, yg - 66, "sto")
    else:
        ctx.text(X(0) + 60, yg - 60, ctx.val("sto"), "sto", "l", 9)
    ctx.text(xs + 100, yg - 70, f"R/C = {_f(ctx, r['rc'])} m/s · γ_max = {_f(ctx, gam, 3)}°", "rc", "l", 9)
    # iniş: pistin sonundan geriye
    xl0 = X(Lr * 0.15)
    xl1 = X(Lr * 0.15 + r["sl"])
    ctx.dim(xl0, yg + 52, xl1, yg + 52, f"s_İ = {_f(ctx, r['sl'])} m", "sl", side=1)
    ctx.ext(xl0, yg + 14, xl0, yg + 58, "sl")
    ctx.ext(xl1, yg + 14, xl1, yg + 58, "sl")
    ctx.text(xl0 - 6, yg + 52, _tr(ctx, "iniş", "landing"), "sl", "r", 8.5, "faint")
    ctx.text(x1, 70, _tr(ctx, f"pist irtifası {_f(ctx, v['hf'])} m · kütle {_f(ctx, v['m'])} kg",
                          f"field elevation {_f(ctx, v['hf'])} m · mass {_f(ctx, v['m'])} kg"), "m", "r", 9)
    # güç eğrileri (seyir irtifası)
    pl = FL.Plane(v)
    rho = r["rhoc"]
    Vs = r["Vsc"]
    vmax = r["vmax"] if isinstance(r["vmax"], float) else v["V"] * 1.3
    Vm = max(vmax, v["V"]) * 1.15
    gx0, gy0, gx1, gy1 = 90, 530, 520, 300
    Vg = [Vs + (Vm - Vs) * i / 80 for i in range(81)]
    PRs = [pl.drag(rho, x) * x / 1000 for x in Vg]
    PAs = [pl.p_avail(rho, x) / 1000 for x in Vg]
    Pm = max(max(PRs), max(PAs)) * 1.08
    Xg, Yg = linmap(0, Vm, gx0, gx1), linmap(0, Pm, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, Xg, Yg, nice(0, Vm, 5), nice(0, Pm, 4), "V, m/s", "P, kW", 3, 3)
    ctx.poly([(Xg(x), Yg(p)) for x, p in zip(Vg, PRs)], "vmax", "ink")
    ctx.poly([(Xg(x), Yg(p)) for x, p in zip(Vg, PAs)], "vmax", "dim", style=DASH)
    ctx.text(Xg(Vg[-1]) - 4, Yg(PAs[-1]) - 10, "P_A", None, "r", 8.5)
    ctx.text(Xg(Vg[-1]) - 4, Yg(PRs[-1]) + 14, "P_R", None, "r", 8.5)
    ctx.line(Xg(Vs), gy0, Xg(Vs), gy1, None, "faint", DASH)
    ctx.text(Xg(Vs) + 4, gy1 + 10, "V_s", None, "l", 8.5)
    if isinstance(r["vmax"], float):
        pv = pl.p_avail(rho, vmax) / 1000
        ctx.circle(Xg(vmax), Yg(pv), 5, "vmax", "ink", "ink")
        ctx.text(Xg(vmax) - 8, Yg(pv) - 14, "V_max", "vmax", "r", 8.5)
        vp = (Xg(vmax), Yg(pv))
    else:
        vp = (gx1 - 30, gy1 + 30)
    ctx.circle(Xg(v["V"]), Yg(r["Preq"]), 4, None, "ink", "bg")
    ctx.text(gx0 + 6, gy1 + 12, _tr(ctx, f"seyir irtifası {_f(ctx, v['h'])} m", f"cruise altitude {_f(ctx, v['h'])} m"),
             None, "l", 8.5, "faint")
    ctx.text(gx0, 604, f"R = {_f(ctx, r['Rc'])} km · R_max = {_f(ctx, r['Rmax'])} km · E_max = {_f(ctx, r['Emax'], 3)} h",
             "Rmax", "l", 9)
    ctx.text(gx1 + 60, 604, f"h_s = {ctx.val('ceil')}", "ceil", "l", 9)
    # dönüş (üstten) ve yatış (önden)
    tx, ty, R_ = 720, 470, 95
    ctx.circle(tx, ty, R_, "Rt", "dim", None, DASH)
    ctx.line(tx, ty, tx + R_ * math.cos(math.radians(-40)), ty + R_ * math.sin(math.radians(-40)), "Rt", "dim")
    ctx.text(tx + 10, ty - 30, ctx.lab("Rt") if isinstance(r["Rt"], float) else ctx.val("Rt"), "Rt", "l", 9)
    ctx.circle(tx, ty, 2.5, None, "ink", "ink")
    # uçak simgesi (üstten) çember üzerinde
    px, py = tx - R_, ty
    ctx.poly([(px, py - 16), (px + 3, py - 4), (px + 16, py), (px + 3, py + 3), (px + 2, py + 12), (px + 6, py + 15),
              (px - 6, py + 15), (px - 2, py + 12), (px - 3, py + 3), (px - 16, py), (px - 3, py - 4)], "n", "ink",
             True, fill="fill")
    ctx.arrow(px, py - 22, px + 22, py - 60, None, "faint", 9)
    # önden görünüş: yatış açısı ve nW
    fx, fy = 900, 470
    ph = v["phi"]
    wing_ = _rot([(fx - 60, fy), (fx + 60, fy)], fx, fy, ph)
    ctx.line(*wing_[0], *wing_[1], "n", "ink", w=3.0)
    ctx.circle(fx, fy, 8, "n", "ink", "fill")
    up = _rot([(fx, fy - 70)], fx, fy, ph)[0]
    ctx.arrow(fx, fy, up[0], up[1], "n", "ink", 11, 2.0)
    ctx.text(up[0] + 6, up[1] - 6, "nW", "n", "l", 9)
    ctx.line(fx, fy, fx, fy - 70, None, "faint", DASH)
    ctx.text(fx - 8, fy + 30, f"φ = {_f(ctx, ph, 3)}° · {ctx.lab('n')}", "n", "c", 9)

    ctx.part("m", X(Lr) * 0.5 + 30, yg + 6, X(Lr) * 0.5 + 50, yg + 100)
    if isinstance(r["sto"], float):
        ctx.part("sto", (X(0) + xs) / 2, yg - 60, (X(0) + xs) / 2 - 20, yg - 100)
    else:
        ctx.part("sto", X(0) + 60, yg - 60, X(0) + 40, yg - 100)
    ctx.part("sl", (xl0 + xl1) / 2, yg + 52, (xl0 + xl1) / 2 + 30, yg + 92)
    ctx.part("rc", xs + 80, yg - 80 * math.tan(math.radians(ang)), xs + 60, yg - 110)
    ctx.part("ceil", gx1 + 90, 604, gx1 + 110, 575)
    ctx.part("vmax", vp[0], vp[1], vp[0] - 40, vp[1] - 40)
    ctx.part("Rmax", gx0 + 120, 604, gx0 + 100, 580)
    ctx.part("Emax", gx0 + 280, 604, gx0 + 300, 580)
    ctx.part("n", fx + 30, fy + 10, fx + 60, fy + 50)
    ctx.part("Rt", tx + R_ * 0.6, ty - R_ * 0.5, tx + R_ + 30, ty - R_ - 10)


AERO_DIAGRAMS = {
    "jet_impact": (jet, ["d", "V", "u", "mr", "Fx", "Fy", "P"]),
    "pipe_bend": (bend, ["D1", "D2", "th", "V1", "V2", "p1", "p2", "FRx", "FRy", "FR"]),
    "tank_drain": (tank, ["Dt", "H0", "h2", "d", "Qin", "Q0", "heq", "t"]),
    "rocket_thrust": (rocket, ["De", "mdot", "ve", "pe", "Fm", "Fp", "F", "m0", "MR", "dv"]),
    "cv_energy": (energy, ["m", "p1", "T1", "p2", "T2", "V2", "W", "Q", "dH", "Sgen"]),
    "isa_atm": (isa, ["h", "T", "p", "rho", "a", "Hd", "M"]),
    "wing_polar": (wing, ["b", "S", "AR", "CL", "aoa", "CD", "LD", "D", "Vs", "PR"]),
    "aircraft_perf": (perf, ["m", "sto", "sl", "rc", "ceil", "vmax", "Rmax", "Emax", "n", "Rt"]),
}
