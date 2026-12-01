"""3B sahneler (heat). Kurallar scene3d.py'deki gibi: S.add / S.anchor / S.dim / S.text; Y yukarı, birim mm.

Çok katmanlı duvar (basamaklı kesit + sıcaklık çizgisi), yalıtımlı boru (çeyrek kesik), kanatlı soğutucu (yonga
üstünde), ısı değiştirici (gövde-boru / çift borulu / çapraz akış çekirdeği + sıcaklık levhası), taşınım durumları,
ışınım (levhalar ve kalkanlar, eş merkezli silindir / küre, odadaki cisim), toplu kapasite (cisim + T–t levhası).
Oynat: akış okları akar, ısı okları dışarı doğru kayar."""
import math

import numpy as np

from . import mesh as M
from .calc import heat as HT
from .calc.base import fmt
from .scene3d_turbo import revolve, sphere

CUT = (math.pi, 2.5 * math.pi)            # X eksenli boruda ön-üst çeyrek açık


def _t(S, x):
    return f"{fmt(x, S.is_tr, 3)} °C"


def _tr(S, a, b):
    return a if S.is_tr else b


def _wave(p0, p1, amp, n=4, perp=(0, 1, 0), k=80):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    e = np.asarray(perp, float)
    return [tuple(p0 + d * (i / k) + e * amp * math.sin(2 * math.pi * n * i / k)) for i in range(k + 1)]


def _flow(d, run):
    """Oynat: d yönünde run boyunca akan okların hareketi."""
    d = np.asarray(d, float)
    return lambda ph: (np.eye(3), d * ((ph * 0.3 * run) % run))


def _arrows(pairs, r, head=None):
    ms = [M.arrow(a, b, r, head) for a, b in pairs]
    return M.join([m for m in ms if m is not None])


def _board(S, x0, y0, x1, y1, z):
    S.add("board", M.box(x0, y0, z - 4, x1, y1, z), "light")
    return z + 0.6


def _chart(S, x0, y0, x1, y1, z, xl, yl):
    S.line([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], None, "thin", closed=True)
    S.text(((x0 + x1) / 2, y0 - 0.08 * (y1 - y0), z), xl, size=8.5)
    S.text((x0, y1 + 0.07 * (y1 - y0), z), yl, size=8.5)


# ================================================================ çok katmanlı duvar
def composite(S):
    v, r = S.v, S.r
    n, layers, Ts = r["n"], r["layers"], r["Tlist"]
    S.view = (-28.0, 14.0)
    H, Dz = 900.0, 640.0
    xs = [0.0]
    for d, _k, _R in layers:
        xs.append(xs[-1] + max(d * 1000, 12.0))
    T = xs[-1]
    zf = Dz / 2
    kinds = []
    for i in range(n):
        top = H / 2 - 70 * i
        kind = "light" if i == r["ins_i"] else ("dark" if layers[i][0] < 0.04 else "metal")
        kinds.append(kind)
        S.add(f"layer{i + 1}", M.box(xs[i], -H / 2, -Dz / 2, xs[i + 1], top, Dz / 2), kind, keys=(f"d{i + 1}",),
              rel=("U",) + (("dreq",) if i == r["ins_i"] else ()), explode=(0, 0, 90 * i))
    # döşeme ve tavan izleri
    S.add("floor", M.box(-420, -H / 2 - 40, -Dz / 2 - 20, T + 420, -H / 2, Dz / 2 + 20), "dark",
          explode=(0, -120, 0))
    lo = min(v["To"], r["Tdew"], min(Ts)) - 2
    hi = max(v["Ti"], max(Ts)) + 2
    Y = lambda t: -H / 2 + 120 + (t - lo) / (hi - lo) * (H - 120 - 70 * (n - 1) - 160)
    zl = zf + 1.0
    xa, xb = -380.0, T + 380.0
    pts = [(xa, Y(v["Ti"]), zl), (-60, Y(v["Ti"]), zl), (0, Y(Ts[0]), zl)]
    pts += [(xs[i + 1], Y(Ts[i + 1]), zl) for i in range(n)]
    pts += [(T + 60, Y(v["To"]), zl), (xb, Y(v["To"]), zl)]
    S.line(pts, None, "thick")
    S.line([(xa, Y(r["Tdew"]), zl), (xs[1] + 80, Y(r["Tdew"]), zl)], "Tdew", "dash")
    S.text((xa - 40, Y(v["Ti"]) + 40, zl), S.lab("Ti"), "Ti")
    S.text((xb + 40, Y(v["To"]) - 40, zl), S.lab("To"), "To")
    S.text((xa + 40, Y(r["Tdew"]) - 34, zl), f"T_d = {_t(S, r['Tdew'])}", "Tdew", size=8.5)
    S.text((-160, Y(Ts[0]) - 40, zl), f"T_si = {_t(S, Ts[0])}", "Tsi", size=8.5)
    S.text((T + 170, Y(Ts[-1]) + 40, zl), f"T_se = {_t(S, Ts[-1])}", "Tse", size=8.5)
    for i in range(n):
        S.text(((xs[i] + xs[i + 1]) / 2, H / 2 - 70 * i + 30, 0), str(i + 1), f"d{i + 1}", f"layer{i + 1}", 10)
    # ısı akışı: içeriden dışarı akan oklar
    run = T + 520
    sgn = 1 if v["Ti"] >= v["To"] else -1
    arr = []
    for yy in (-H / 2 + 60,):
        for zz in (-0.25 * Dz, 0.25 * Dz):
            a = -400 if sgn > 0 else T + 400
            arr.append(((a, yy, zz), (a + sgn * 160, yy, zz)))
    S.add("flux", _arrows(arr, 7, 40), "dark", keys=("q",), motion=_flow((sgn, 0, 0), run))
    S.text((T / 2, H / 2 + 150, 0), f"U = {S.val('U')}", "U", size=10.5)
    S.text((T / 2, H / 2 + 100, 0), f"U_max = {S.val('Umax')}", "Umax", size=9)
    S.text((xs[r["ins_i"]] + 0.5 * (xs[r["ins_i"] + 1] - xs[r["ins_i"]]), -H / 2 - 120, zf),
           f"d_gerek = {S.val('dreq')} → {S.val('dstd')}", "dreq", size=9)
    S.dim((0, H / 2 + 40, zf), (T, H / 2 + 40, zf), f"Σd = {fmt(T, S.is_tr)} mm")
    S.text((-260, H / 2 - 20, 0), _tr(S, "iç", "inside"), size=11)
    S.text((T + 260, H / 2 - 20, 0), _tr(S, "dış", "outside"), size=11)

    for i in range(n):
        S.anchor(f"d{i + 1}", ((xs[i] + xs[i + 1]) / 2, H / 2 - 70 * i, 0.3 * Dz), f"layer{i + 1}")
    for i in range(n, 4):
        S.anchor(f"d{i + 1}", (T, 0, 0))
    S.anchor("Ti", (xa + 80, Y(v["Ti"]), zl))
    S.anchor("To", (xb - 80, Y(v["To"]), zl))
    S.anchor("Tsi", (0, Y(Ts[0]), zl))
    S.anchor("Tse", (T, Y(Ts[-1]), zl))
    S.anchor("Tdew", (xa + 150, Y(r["Tdew"]), zl))
    S.anchor("q", (-400 + 120 if sgn > 0 else T + 280, -H / 2 + 60, 0.25 * Dz), "flux")
    S.anchor("U", (T / 2, H / 2 + 150, 0))
    S.anchor("Umax", (T / 2, H / 2 + 100, 0))
    S.anchor("dreq", ((xs[r["ins_i"]] + xs[r["ins_i"] + 1]) / 2, -H / 2 + 80, zf), f"layer{r['ins_i'] + 1}")


# ================================================================ yalıtımlı boru
def pipe_ins(S):
    v, r = S.v, S.r
    S.view = (-30.0, 18.0)
    Do, D2 = r["Do"], r["D2"]
    sc = 120.0 / D2 if D2 > 0 else 1.0                       # görünüş ölçeği: yalıtım dış çapı 120 birim
    ro, R2 = Do / 2 * sc, D2 / 2 * sc
    ri = max(ro - max(v["tp"] * sc, 1.5), 2.0)
    Lx = 640.0
    x0, x1 = -Lx / 2, Lx / 2
    S.add("pipe", M.tube((x0 - 120, 0, 0), (x1 + 120, 0, 0), ro, ri, 96, *CUT), "dark", keys=("Do",), rel=("Tf",))
    if R2 - ro > 0.5:
        S.add("insulation", M.tube((x0, 0, 0), (x1, 0, 0), R2 - 1.2, ro, 96, *CUT), "light", keys=("tins",),
              rel=("rcr", "eff"), explode=(0, 70, 0))
    S.add("jacket", M.tube((x0 + 60, 0, 0), (x1 - 60, 0, 0), R2, R2 - 1.2, 96, *CUT), "metal", keys=("Ts",),
          explode=(0, 140, 0))
    # akışkan okları
    run = Lx + 160
    S.add("fluid", _arrows([((x0 - 120, y, 0), (x0 + 20, y, 0)) for y in (-0.45 * ri, 0, 0.45 * ri)], 0.06 * ri + 0.6,
                           0.3 * ri), "dark", keys=("Tf",), motion=_flow((1, 0, 0), run))
    # ısı kaybı okları (radyal)
    sgn = 1 if v["Tf"] >= v["Ta"] else -1
    arr = []
    for x in (x0 + 140, 0.0, x1 - 140):
        for ang in (200, 260, 320):
            a = math.radians(ang)
            u = np.array([0, math.sin(a), math.cos(a)])
            p0 = np.array([x, 0, 0]) + u * (R2 + 8)
            p1 = p0 + u * 60
            arr.append((tuple(p0), tuple(p1)) if sgn > 0 else (tuple(p1), tuple(p0)))
    S.add("loss", _arrows(arr, 2.2, 14), "dark", keys=("q",), rel=("q0",), explode=(0, -60, 0))
    zf = R2 + 2
    S.dim((x1 + 70, -R2, 0), (x1 + 70, R2, 0), S.lab("D2"), "D2", follow="jacket")
    S.dim((x1 + 150, -ro, 0), (x1 + 150, ro, 0), f"D_d = {fmt(Do, S.is_tr)} mm", "Do")
    S.line([(x0 - 200, 0, 0), (x1 + 200, 0, 0)], None, "center")
    S.text((x0 - 60, R2 + 60, 0), f"T_f = {_t(S, v['Tf'])}", "Tf", size=9.5)
    S.text((0, R2 + 70, 0), f"T_s = {S.val('Ts')}", "Ts", "jacket", 9.5)
    S.text((x1 + 60, R2 + 110, 0), f"T_a = {_t(S, v['Ta'])}", "Ta", size=9.5)
    S.text((0, -R2 - 120, zf), f"q′ = {S.val('q')}  ·  q′₀ = {S.val('q0')}", "q", size=9.5)
    S.text((0, -R2 - 160, zf), f"η_y = {S.val('eff')}  ·  r_kr = {S.val('rcr')}", "eff", size=9)

    S.anchor("Do", (x1 + 100, ro * 0.7, ro * 0.7), "pipe")
    S.anchor("tins", (x0 + 60, (ro + R2) / 2 * 0.0, -(ro + R2) / 2), "insulation" if R2 - ro > 0.5 else None)
    S.anchor("D2", (x1 + 70, R2 * 0.5, 0), "jacket")
    S.anchor("Tf", (-60, 0, 0))
    S.anchor("Ts", (-150, -R2 * 0.7, -R2 * 0.7), "jacket")
    S.anchor("Ta", (x1 + 60, R2 + 110, 0))
    S.anchor("q", (0, -R2 - 40, -R2 * 0.5), "loss")
    S.anchor("q0", (0, -R2 - 120, zf))
    S.anchor("rcr", (100, -R2 - 160, zf))
    S.anchor("eff", (-100, -R2 - 160, zf))


# ================================================================ kanatçık ve soğutucu
def fin(S):
    v, r = S.v, S.r
    S.view = (-34.0, 24.0)
    pin = round(v["shape"]) == 2
    W, B, L, N = v["W"], v["B"], v["L"], max(1, round(v["N"]))
    k = 300.0 / max(W, B, L)                                   # sahne ölçeği
    W_, B_, L_ = W * k, B * k, L * k
    bt = max(0.08 * L_, 6.0)
    x0, z0 = -W_ / 2, -B_ / 2
    S.add("base", M.box(x0, -bt, z0, x0 + W_, 0, z0 + B_), "metal", keys=("Tb", "W"), rel=("Q",))
    fins, tips = [], []
    if pin:
        Dp = v["D"] * k
        pitch = math.sqrt(W_ * B_ / N)
        nx = max(1, int(round(W_ / pitch)))
        nz = max(1, int(math.ceil(N / nx)))
        px, pz = W_ / nx, B_ / nz
        cnt = 0
        for i in range(nx):
            for j in range(nz):
                if cnt >= N:
                    break
                cx, cz = x0 + px * (i + 0.5), z0 + pz * (j + 0.5)
                fins.append(M.cylinder((cx, 0, cz), (cx, L_, cz), Dp / 2, 20))
                cnt += 1
        first = (x0 + px * 0.5, z0 + pz * 0.5)
        gap = (x0 + px * 0.5 + Dp / 2, x0 + px * 1.5 - Dp / 2)
        tw = Dp
    else:
        tw = max(v["t"] * k, 0.8)
        g = (W_ - N * tw) / max(N - 1, 1) if N > 1 else 0
        xs = [x0 + (W_ - tw) / 2] if N == 1 else [x0 + i * (tw + g) for i in range(N)]
        for xa in xs:
            fins.append(M.box(xa, 0, z0, xa + tw, L_, z0 + B_))
        first = (xs[0] + tw / 2, 0.0)
        gap = (xs[0] + tw, xs[1] if N > 1 else xs[0] + tw)
    S.add("fins", M.join(fins), "metal", keys=("N", "eta", "Ttip"), rel=("L", "t", "Rth"))
    # ısı kaynağı (yonga) ve ısıl macun
    S.add("chip", M.box(-0.2 * W_, -bt - 0.12 * L_, -0.2 * B_, 0.2 * W_, -bt, 0.2 * B_), "dark", keys=("Q",),
          explode=(0, -0.4 * L_, 0))
    S.add("pcb", M.box(-0.6 * W_, -bt - 0.17 * L_, -0.6 * B_, 0.6 * W_, -bt - 0.12 * L_, 0.6 * B_), "light",
          explode=(0, -0.6 * L_, 0))
    # hava akışı (z yönünde, kanatlar arasından)
    run = 1.2 * B_
    air = []
    cols = np.linspace(x0 + 0.1 * W_, x0 + 0.9 * W_, 4)
    for cx in cols:
        air.append(((cx, 0.6 * L_, z0 - 0.7 * B_), (cx, 0.6 * L_, z0 - 0.25 * B_)))
    S.add("air", _arrows(air, 0.012 * W_ + 0.5, 0.06 * W_), "dark", keys=("h",), rel=("Tinf",),
          motion=_flow((0, 0, 1), run))
    S.dim((x0, -bt - 0.3 * L_, z0 + B_ + 10), (x0 + W_, -bt - 0.3 * L_, z0 + B_ + 10), S.lab("W"), "W")
    S.dim((x0 + W_ + 30, 0, z0 + B_), (x0 + W_ + 30, L_, z0 + B_), S.lab("L"), "L")
    if not pin and N > 1:
        S.dim((gap[0], L_ + 25, z0 + B_), (gap[1], L_ + 25, z0 + B_), f"s = {S.val('s')}", "s")
    S.text((x0 - 60, L_ + 60, 0), f"N = {fmt(N, S.is_tr)} · {S.lab('t') if not pin else S.lab('D')}", "N", size=9.5)
    S.text((cols[0], 0.6 * L_ + 40, z0 - 0.7 * B_), f"h = {S.val('h')} · T_∞ = {_t(S, v['Tinf'])}", "h", size=9)
    S.text((0, -bt - 0.45 * L_, z0 + B_ + 30), f"Q̇ = {S.val('Q')} · R_th = {S.val('Rth')}", "Q", size=9.5)
    S.text((x0 + W_ + 90, L_ + 40, z0 + B_), f"T_uç = {S.val('Ttip')}", "Ttip", size=9)
    S.text((x0 + W_ + 90, -bt, z0 + B_), f"T_b = {_t(S, v['Tb'])}", "Tb", size=9)
    S.text((x0 + W_ + 90, -bt - 40, z0 + B_), f"η_k = {S.val('eta')}", "eta", size=9)

    S.anchor("L", (x0 + W_ + 30, L_ * 0.4, z0 + B_))
    S.anchor("t", (first[0], L_ * 0.7, z0 + B_), "fins")
    S.anchor("D", (first[0], L_ * 0.7, first[1]), "fins")
    S.anchor("W", (x0 + W_ * 0.3, -bt - 0.3 * L_, z0 + B_ + 10))
    S.anchor("N", (0, L_ * 0.5, z0 + B_), "fins")
    S.anchor("s", ((gap[0] + gap[1]) / 2, L_ + 25, z0 + B_))
    S.anchor("h", (cols[1], 0.6 * L_, z0 - 0.4 * B_), "air")
    S.anchor("Tb", (x0 + W_, -bt / 2, z0 + B_ * 0.5), "base")
    S.anchor("Tinf", (cols[2], 0.6 * L_, z0 - 0.5 * B_), "air")
    S.anchor("Ttip", (x0 + W_ - tw / 2, L_, z0 + B_ * 0.5), "fins")
    S.anchor("Q", (0.2 * W_, -bt - 0.06 * L_, 0.2 * B_), "chip")
    S.anchor("eta", (x0 + W_ * 0.75, L_ * 0.6, z0 + B_), "fins")
    S.anchor("Rth", (0, -bt - 0.45 * L_, z0 + B_ + 30))


# ================================================================ ısı değiştirici
def _seg_disc(R, up, x, t=6.0, cut=0.25):
    """Segmental şaşırtma levhası: dairenin y < cut·R (up=False) ya da y > −cut·R kısmı; x'te, t kalınlığında."""
    ys = np.linspace(-1, 1, 41)
    pts = []
    lim = cut if not up else -cut
    if not up:
        a0, a1 = -math.pi / 2 - math.acos(cut), -math.pi / 2 + math.acos(cut)
        a0, a1 = math.asin(-1), math.asin(cut)
        th = np.linspace(-math.pi / 2 - math.acos(cut) + math.pi / 2, 0, 1)
    poly = []
    if not up:
        b = math.asin(cut)
        for a in np.linspace(math.pi - b, 2 * math.pi + b, 48):
            poly.append((R * math.cos(a), R * math.sin(a)))
    else:
        b = math.asin(cut)
        for a in np.linspace(-b, math.pi + b, 48):
            poly.append((R * math.cos(a), R * math.sin(a)))
    del ys, pts, lim
    # poly XY düzleminde (y yukarı, x → z); X ekseni boyunca uzat
    m = M.prism([(px, py) for px, py in poly], x, x + t)
    return M.Mesh(m.pos[:, [2, 1, 0]] * np.array([1, 1, -1], np.float32))


def hx(S):
    v, r = S.v, S.r
    kind = round(v["kind"])
    S.view = (-26.0, 18.0)
    Ls = 1100.0
    x0, x1 = -Ls / 2, Ls / 2
    hot, cold = [], []
    if kind == 3:
        Rs = 170.0
        S.add("shell", M.tube((x0, 0, 0), (x1, 0, 0), Rs, Rs - 6, 96, *CUT), "metal", keys=("Ar", "Q"))
        S.add("heads", M.tube((x0 - 160, 0, 0), (x0, 0, 0), Rs, Rs - 6, 96, *CUT)
              + M.cylinder((x0 - 172, 0, 0), (x0 - 160, 0, 0), Rs, 64) + M.cylinder((x0 - 6, 0, 0), (x0, 0, 0), Rs, 64),
              "dark", explode=(-200, 0, 0))
        S.add("partition", M.box(x0 - 160, -3, -Rs + 6, x0 - 6, 3, Rs - 6), "dark", explode=(-200, 0, 0))
        tubes = []
        for yy in (-100, -50, 50, 100):
            for zz in (-90, -30, 30, 90):
                if yy * yy + zz * zz < (Rs - 30) ** 2:
                    tubes.append(M.tube((x0, yy, zz), (x1 - 60, yy, zz), 11, 8, 20))
        for zz in (-90, -30, 30, 90):                          # U dönüşleri
            for ya, yb in ((50, -50), (100, -100)):
                tubes.append(M.tube((x1 - 60, ya, zz), (x1 - 60 + 0.4 * abs(ya), 0, zz), 11, 8, 16))
                tubes.append(M.tube((x1 - 60 + 0.4 * abs(ya), 0, zz), (x1 - 60, yb, zz), 11, 8, 16))
        S.add("tubes", M.join(tubes), "dark", keys=("Ar", "Tco"), rel=("Tci",), explode=(0, 0, 0))
        baffles = [_seg_disc(Rs - 8, k % 2 == 1, x0 + 200 * (k + 1)) for k in range(4)]
        S.add("baffles", M.join(baffles), "light", explode=(0, 0, 0))
        noz = lambda x, up: M.cylinder((x, (Rs - 10) * (1 if up else -1), 0), (x, (Rs + 70) * (1 if up else -1), 0), 40, 32)
        S.add("nozzles", noz(x0 + 90, True) + noz(x1 - 120, False) + noz(x0 - 80, True) + noz(x0 - 80, False), "metal")
        hot = [((x0 + 90, Rs + 200, 0), (x0 + 90, Rs + 90, 0)), ((x1 - 120, -Rs - 90, 0), (x1 - 120, -Rs - 200, 0))]
        cold = [((x0 - 80, Rs + 200, 0), (x0 - 80, Rs + 90, 0)), ((x0 - 80, -Rs - 90, 0), (x0 - 80, -Rs - 200, 0))]
        P = {"Thi": hot[0][0], "Tho": hot[1][1], "Tci": cold[0][0], "Tco": cold[1][1]}
        top = Rs + 220
    elif kind in (1, 2):
        Ro, Ri = 110.0, 50.0
        S.add("shell", M.tube((x0, 0, 0), (x1, 0, 0), Ro, Ro - 6, 96, *CUT), "metal", keys=("Ar",), rel=("Tco",))
        S.add("inner", M.tube((x0 - 160, 0, 0), (x1 + 160, 0, 0), Ri, Ri - 5, 64), "dark", keys=("Ar", "Q"))
        S.add("ends", M.tube((x0 - 6, 0, 0), (x0, 0, 0), Ro, Ri, 64) + M.tube((x1, 0, 0), (x1 + 6, 0, 0), Ro, Ri, 64), "dark")
        noz = lambda x: M.cylinder((x, Ro - 6, 0), (x, Ro + 70, 0), 30, 32)
        S.add("nozzles", noz(x0 + 70) + noz(x1 - 70), "metal")
        hot = [((x0 - 300, 0, 0), (x0 - 180, 0, 0)), ((x1 + 180, 0, 0), (x1 + 300, 0, 0))]
        ca, cb = (x0 + 70, x1 - 70) if kind == 1 else (x1 - 70, x0 + 70)
        cold = [((ca, Ro + 200, 0), (ca, Ro + 90, 0)), ((cb, Ro + 90, 0), (cb, Ro + 200, 0))]
        P = {"Thi": hot[0][0], "Tho": hot[1][1], "Tci": cold[0][0], "Tco": cold[1][1]}
        top = Ro + 220
    else:
        a = 300.0
        S.add("core", M.box(-a, -a, -a / 2, a, a, a / 2), "light", keys=("Ar", "Q"))
        plates = [M.box(-a - 4, y - 2, -a / 2 - 4, a + 4, y + 2, a / 2 + 4) for y in np.linspace(-a, a, 9)]
        S.add("plates", M.join(plates), "metal", keys=("Ar",))
        S.add("frame", M.box(-a - 20, -a - 20, -a / 2 - 20, -a, a + 20, a / 2 + 20)
              + M.box(a, -a - 20, -a / 2 - 20, a + 20, a + 20, a / 2 + 20), "dark")
        hot = [((-a - 260, 0, 0), (-a - 60, 0, 0)), ((a + 60, 0, 0), (a + 260, 0, 0))]
        cold = [((0, a + 260, 0), (0, a + 60, 0)), ((0, -a - 60, 0), (0, -a - 260, 0))]
        P = {"Thi": hot[0][0], "Tho": hot[1][1], "Tci": cold[0][0], "Tco": cold[1][1]}
        top = a + 280
    S.add("hot", _arrows(hot, 9, 50), "dark", keys=("Thi", "Tho"))
    S.add("cold", _arrows(cold, 9, 50), "light", keys=("Tci", "Tco"))
    lab = lambda k: f"{S.syms[k]} = {_t(S, S.r.get(k, S.v.get(k)))}"
    for k, p in P.items():
        off = np.array([0, 40, 0]) if p[1] >= 0 else np.array([0, -40, 0])
        S.text(tuple(np.asarray(p) + off + np.array([0, 0, 0])), lab(k), k, size=9)
    S.text((0, top + 40, 0), f"Q̇ = {S.val('Q')}  ·  A = {S.val('Ar')}", "Q", size=10.5)
    # sıcaklık profili levhası (arkada)
    zb = -420.0
    bx0, bx1, by0, by1 = -560.0, 560.0, -260.0, 300.0
    zl = _board(S, bx0, by0 - 80, bx1, by1 + 70, zb)
    gx0, gx1, gy0, gy1 = bx0 + 80, bx1 - 60, by0, by1
    _chart(S, gx0, gy0, gx1, gy1, zl, _tr(S, "boy", "length"), "T, °C")
    prof = HT.hx_profile(v, r, 60)
    lo, hi = v["Tci"], v["Thi"]
    X = lambda x: gx0 + (gx1 - gx0) * x
    Yt = lambda T: gy0 + (gy1 - gy0) * (T - lo) / ((hi - lo) or 1)
    S.line([(X(x), Yt(th), zl) for x, th, _c in prof], "Thi", "thick")
    S.line([(X(x), Yt(tc), zl) for x, _h, tc in prof], "Tco", "dash")
    S.dim((X(0.03), Yt(prof[0][1]), zl), (X(0.03), Yt(prof[0][2]), zl), "ΔT₁", "dTlm")
    S.dim((X(0.97), Yt(prof[-1][1]), zl), (X(0.97), Yt(prof[-1][2]), zl), "ΔT₂", "dTlm")
    S.text(((gx0 + gx1) / 2, gy1 + 40, zl), f"ε = {S.val('eps')} · NTU = {S.val('NTU')} · F = {S.val('F')}", "eps",
           size=9)

    for k, p in P.items():
        S.anchor(k, p)
    S.anchor("Q", (0, top + 40, 0))
    S.anchor("Ar", (x0 * 0.3, 0, 0) if kind != 4 and kind != 5 else (-150, 150, 150))
    S.anchor("dTlm", (X(0.03), (Yt(prof[0][1]) + Yt(prof[0][2])) / 2, zl))
    S.anchor("eps", ((gx0 + gx1) / 2 - 150, gy1 + 40, zl))
    S.anchor("F", ((gx0 + gx1) / 2 + 200, gy1 + 40, zl))


# ================================================================ taşınım
def convection(S):
    v, r = S.v, S.r
    case = round(v["case"])
    hot = v["Ts"] >= v["Tinf"]
    S.view = (-28.0, 18.0)
    A = {}
    if case == 1:
        Ro, Ri, Lx = 90.0, 76.0, 700.0
        S.add("wall", M.tube((-Lx / 2, 0, 0), (Lx / 2, 0, 0), Ro, Ri, 96, *CUT), "metal", keys=("Ts", "D"), rel=("L",))
        lam = r["Re"] < 2300
        prof = lambda y: (1 - y * y) if lam else max(0.0, 1 - abs(y)) ** (1 / 7)
        U = 150.0
        xa = -Lx / 2 + 60
        arr = [((xa, y * Ri, 0), (xa + prof(y) * U, y * Ri, 0)) for y in np.linspace(-0.8, 0.8, 7) if prof(y) * U > 20]
        S.add("profile", _arrows(arr, 2.2, 16), "dark", keys=("V",), motion=_flow((1, 0, 0), 420))
        S.line([(xa + prof(y) * U, y * Ri, 0) for y in np.linspace(-1, 1, 41)], "V", "solid")
        rad = []
        for x in (-60, 80, 220):
            for ang in (200, 260, 320):
                a = math.radians(ang)
                u = np.array([0, math.sin(a), math.cos(a)])
                p0, p1 = u * (Ri - 4) + np.array([x, 0, 0]), u * (Ri - 40) + np.array([x, 0, 0])
                rad.append((tuple(p0), tuple(p1)) if hot else (tuple(p1), tuple(p0)))
        S.add("heat", _arrows(rad, 2.0, 12), "dark", keys=("Q", "h"))
        S.dim((Lx / 2 + 60, -Ro, 0), (Lx / 2 + 60, Ro, 0), S.lab("D"), "D")
        S.dim((-Lx / 2, -Ro - 60, 0), (Lx / 2, -Ro - 60, 0), S.lab("L"), "L")
        S.text((0, Ro + 60, 0), f"T_s = {_t(S, v['Ts'])}", "Ts")
        S.text((-Lx / 2 - 80, 0, 0), f"T_m = {_t(S, v['Tinf'])}", "Tinf")
        A = {"V": (xa + 100, 0.2 * Ri, 0), "D": (Lx / 2 + 60, Ro * 0.4, 0), "L": (-Lx / 4, -Ro - 60, 0),
             "Tinf": (-Lx / 2 - 20, 0, 0), "Ts": (100, Ro * 0.7, -Ro * 0.7), "Q": (80, -(Ri - 20) * 0.94, -(Ri - 20) * 0.34),
             "h": (220, -(Ri - 20) * 0.34, -(Ri - 20) * 0.94)}
    elif case == 2:
        Lp, Wp = 700.0, 360.0
        S.add("plate", M.box(-Lp / 2, -14, -Wp / 2, Lp / 2, 0, Wp / 2), "metal", keys=("Ts",), rel=("L",))
        Re = r["Re"]
        xcr = min(1.0, 5e5 / Re) if Re > 0 else 1.0
        d = lambda xi: 60 * math.sqrt(xi) if xi <= xcr else 60 * math.sqrt(xcr) + 110 * (xi - xcr) ** 0.8
        S.line([(-Lp / 2 + Lp * k / 60, d(k / 60), Wp / 2) for k in range(61)], "h", "dash")
        arr = [((-Lp / 2 - 200, y, z), (-Lp / 2 - 60, y, z)) for y in (40, 110, 180) for z in (-Wp / 4, Wp / 4)]
        S.add("flow", _arrows(arr, 3, 22), "dark", keys=("V",), rel=("Tinf",), motion=_flow((1, 0, 0), 300))
        up = [((x, 4 if hot else 50, z), (x, 50 if hot else 4, z)) for x in (-200, 0, 200) for z in (-Wp / 4, Wp / 4)]
        S.add("heat", _arrows(up, 2.4, 14), "dark", keys=("Q", "h"))
        S.dim((-Lp / 2, -60, Wp / 2), (Lp / 2, -60, Wp / 2), S.lab("L"), "L")
        S.text((-Lp / 2 - 130, 260, 0), f"V = {S.val('V')} · T_∞ = {_t(S, v['Tinf'])}", "V")
        S.text((Lp / 2, -50, -Wp / 2), f"T_s = {_t(S, v['Ts'])}", "Ts")
        A = {"V": (-Lp / 2 - 100, 110, Wp / 4), "D": (0, 0, 0), "L": (-Lp / 4, -60, Wp / 2),
             "Tinf": (-Lp / 2 - 160, 180, -Wp / 4), "Ts": (Lp / 4, -7, Wp / 2), "Q": (200, 30, Wp / 4),
             "h": (Lp * 0.3, d(0.8), Wp / 2)}
    elif case in (3, 5):
        R, Lz = 90.0, 500.0
        S.add("cyl", M.cylinder((0, 0, -Lz / 2), (0, 0, Lz / 2), R, 64), "metal", keys=("Ts", "D"), rel=("L",))
        if case == 3:
            for zz in (Lz / 2 + 10,):
                for k in (-3, -2, -1, 1, 2, 3):
                    y0 = 55 * k
                    S.line([(x, y0 + math.copysign(R * R / max(abs(y0) * 2.5, 1), y0) * math.exp(-(x / (1.6 * R)) ** 2) * 1.4,
                             zz) for x in np.linspace(-380, 380, 61)], "V", "thin")
            arr = [((-460, y, z), (-330, y, z)) for y in (-110, 0, 110) for z in (-Lz / 4, Lz / 4)]
            S.add("flow", _arrows(arr, 3, 22), "dark", keys=("V",), rel=("Tinf",), motion=_flow((1, 0, 0), 200))
            S.text((-420, 200, 0), f"V = {S.val('V')} · T_∞ = {_t(S, v['Tinf'])}", "V")
        else:
            plume = [((x, R + 40 + 140 * k, 0), (x, R + 150 + 140 * k, 0)) if hot else
                     ((x, -R - 150 - 140 * k, 0), (x, -R - 40 - 140 * k, 0)) for k in range(2) for x in (-40, 40)]
            S.add("flow", _arrows(plume, 3, 22), "dark", keys=("h",), rel=("Tinf",), motion=_flow((0, 1 if hot else -1, 0), 140))
            S.line([(math.copysign(R * (1.1 - 0.5 * k / 30), s), (R + 360 * k / 30) * (1 if hot else -1), Lz / 2)
                    for k in range(31) for s in (1,)], "h", "dash")
            S.line([(-R * (1.1 - 0.5 * k / 30), (R + 360 * k / 30) * (1 if hot else -1), Lz / 2) for k in range(31)],
                   "h", "dash")
            S.text((260, 300, 0), f"T_∞ = {_t(S, v['Tinf'])}", "Tinf")
        rad = []
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            u = np.array([math.cos(a), math.sin(a), 0])
            p0, p1 = u * (R + 6), u * (R + 50)
            rad.append(((p0[0], p0[1], Lz / 2 - 30), (p1[0], p1[1], Lz / 2 - 30)) if hot else
                       ((p1[0], p1[1], Lz / 2 - 30), (p0[0], p0[1], Lz / 2 - 30)))
        S.add("heat", _arrows(rad, 2.2, 14), "dark", keys=("Q",))
        S.dim((-R, -R - 80, Lz / 2), (R, -R - 80, Lz / 2), S.lab("D"), "D")
        S.dim((R + 40, -R - 30, -Lz / 2), (R + 40, -R - 30, Lz / 2), S.lab("L"), "L")
        S.text((0, 0, Lz / 2 + 4), f"T_s = {_t(S, v['Ts'])}", "Ts")
        A = {"V": (-400, 0, Lz / 4), "D": (R * 0.4, -R - 80, Lz / 2), "L": (R + 40, -R - 30, 0),
             "Tinf": (-400, 110, -Lz / 4) if case == 3 else (40, R + 260 if hot else -R - 260, 0),
             "Ts": (0, R, 0), "Q": (R + 30, 0, Lz / 2 - 30), "h": (-R * 0.7, R * 0.7, Lz / 2)}
    else:
        Hp, Wp = 700.0, 360.0
        S.add("plate", M.box(-20, -Hp / 2, -Wp / 2, 0, Hp / 2, Wp / 2), "metal", keys=("Ts",), rel=("L",))
        dl = lambda s: 110 * max(s, 0) ** 0.25
        sgn = 1 if hot else -1
        S.line([(dl((y + Hp / 2) / Hp if hot else (Hp / 2 - y) / Hp), y, Wp / 2) for y in np.linspace(-Hp / 2, Hp / 2, 61)],
               "h", "dash")
        arr = [((40, y, z), (40, y + sgn * 120, z)) for y in (-200, 0, 200) for z in (-Wp / 4, Wp / 4)]
        S.add("flow", _arrows(arr, 3, 20), "dark", keys=("Q", "h"), motion=_flow((0, sgn, 0), 200))
        S.dim((-60, -Hp / 2, Wp / 2), (-60, Hp / 2, Wp / 2), S.lab("L"), "L")
        S.text((-100, Hp / 2 + 40, 0), f"T_s = {_t(S, v['Ts'])}", "Ts")
        S.text((300, 0, 0), f"T_∞ = {_t(S, v['Tinf'])}", "Tinf")
        A = {"V": (0, 0, 0), "D": (0, 0, 0), "L": (-60, Hp / 4, Wp / 2), "Tinf": (300, 0, 0), "Ts": (-10, Hp / 4, Wp / 2),
             "Q": (40, 60, Wp / 4), "h": (dl(0.8), 0.3 * Hp, Wp / 2)}
    S.text((0, 420, 0), f"Nu = {S.val('Nu')} · h = {S.val('h')} · Q̇ = {S.val('Q')}", "Nu", size=10.5)
    A["Nu"] = (-140, 420, 0)
    for k, p in A.items():
        S.anchor(k, p)


# ================================================================ ışınım
def _shell(R, t, a0=0.0, a1=1.5 * math.pi, seg=48):
    """Küre kabuğu (Y ekseni çevresinde döndürülmüş, a0..a1 açı aralığı)."""
    out = [(R * math.sin(math.pi * k / 24), -R * math.cos(math.pi * k / 24)) for k in range(25)]
    inn = [((R - t) * math.sin(math.pi * k / 24), -(R - t) * math.cos(math.pi * k / 24)) for k in range(25)][::-1]
    m = revolve(out + inn, seg, a0, a1)
    return M.Mesh(m.pos[:, [0, 2, 1]])


def radiation(S):
    v, r = S.v, S.r
    geo, n = round(v["geo"]), r["n_sh"]
    nd = min(n, 5)
    S.view = (-30.0, 16.0)
    A = {}
    if geo == 1:
        G = 520.0
        S.add("plate1", M.box(-G / 2 - 50, -260, -260, -G / 2, 260, 260), "metal", keys=("T1", "e1"))
        S.add("plate2", M.box(G / 2, -260, -260, G / 2 + 50, 260, 260), "metal", keys=("T2", "e2"),
              explode=(150, 0, 0))
        xs = [-G / 2 + G * (k + 1) / (nd + 1) for k in range(nd)]
        if nd:
            S.add("shields", M.join([M.box(x - 2, -230, -230, x + 2, 230, 230) for x in xs]), "light", keys=("n", "es"),
                  explode=(0, 300, 0))
        stops = [-G / 2] + xs + [G / 2]
        for a, b in zip(stops, stops[1:]):
            for yy, zz in ((120, 270), (-120, 270)):
                S.line(_wave((a + 6, yy, zz), (b - 6, yy, zz), 10, 3), "Q", "solid")
        S.text((-G / 2 - 25, 330, 0), f"T₁ = {_t(S, v['T1'])} · ε₁ = {S.val('e1')}", "T1")
        S.text((G / 2 + 25, 330, 0), f"T₂ = {_t(S, v['T2'])} · ε₂ = {S.val('e2')}", "T2")
        if nd:
            S.text((0, -320, 0), f"n = {n} · ε_k = {S.val('es')} · T_k: {S.val('Tsh')}", "es")
        A = {"T1": (-G / 2, 0, 200), "T2": (G / 2, 0, 200), "e1": (-G / 2, 200, 0), "e2": (G / 2, -200, 0),
             "n": (xs[0] if nd else 0, 230, 0), "es": (xs[-1] if nd else 0, -150, 230), "Q": (-G / 2 + 40, 120, 270)}
    elif geo in (2, 3):
        R2 = 220.0
        R1 = max(40.0, R2 * v["D1"] / v["D2"])
        rs = [R1 + (R2 - R1) * (k + 1) / (nd + 1) for k in range(nd)]
        if geo == 2:
            Lz = 600.0
            S.add("inner", M.cylinder((0, 0, -Lz / 2 - 60), (0, 0, Lz / 2 + 60), R1, 64), "metal", keys=("T1", "e1"))
            cut = (0.5 * math.pi, 2.0 * math.pi)
            S.add("outer", M.tube((0, 0, -Lz / 2), (0, 0, Lz / 2), R2 + 12, R2, 96, *cut), "metal", keys=("T2", "e2"),
                  explode=(0, 0, 200))
            if nd:
                S.add("shields", M.join([M.tube((0, 0, -Lz / 2 + 30), (0, 0, Lz / 2 - 30), rr + 1.5, rr - 1.5, 96, *cut)
                                         for rr in rs]), "light", keys=("n", "es"), explode=(0, 0, 100))
            zt = Lz / 2
        else:
            S.add("inner", sphere((0, 0, 0), R1, 24), "metal", keys=("T1", "e1"))
            S.add("outer", _shell(R2 + 12, 12), "metal", keys=("T2", "e2"), explode=(0, 0, 0))
            if nd:
                S.add("shields", M.join([_shell(rr + 1.5, 3) for rr in rs]), "light", keys=("n", "es"))
            zt = 0.0
        for ang in (20, 50, 80):
            a = math.radians(ang)
            u = np.array([math.cos(a), math.sin(a), 0])
            S.line(_wave(tuple(u * (R1 + 6) + [0, 0, zt]), tuple(u * (R2 - 6) + [0, 0, zt]), 6, 3,
                         perp=(-u[1], u[0], 0)), "Q", "solid")
        S.text((0, R2 + 80, 0), f"T₁ = {_t(S, v['T1'])} · T₂ = {_t(S, v['T2'])}", "T1")
        if nd:
            S.text((0, -R2 - 80, 0), f"n = {n} · ε_k = {S.val('es')} · T_k: {S.val('Tsh')}", "es")
        A = {"T1": (-R1 * 0.7, -R1 * 0.7, zt), "T2": (-R2 * 0.7, -R2 * 0.7, zt * 0.5), "e1": (0, R1, zt * 0.3),
             "e2": (-R2 - 12, 0, 0), "n": (-(rs[0] if nd else R1) * 0.7, (rs[0] if nd else R1) * 0.7, zt * 0.6),
             "es": (-(rs[-1] if nd else R1), 0, 0), "Q": tuple(np.array([math.cos(0.87), math.sin(0.87), 0]) * (R1 + R2) / 2
                                                             + [0, 0, zt])}
    else:
        room = (M.box(-500, -320, -400, 500, -300, 300) + M.box(-500, -300, -420, 500, 360, -400)
                + M.box(-520, -300, -400, -500, 360, 300))
        S.add("room", room, "light", keys=("T2",))
        S.add("body", sphere((0, 20, 0), 90, 24), "metal", keys=("T1", "e1"))
        S.add("stand", M.cylinder((0, -300, 0), (0, -70, 0), 10, 16) + M.cylinder((0, -300, 0), (0, -290, 0), 80, 32),
              "dark")
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            u = np.array([math.cos(a), math.sin(a), 0])
            S.line(_wave(tuple(u * 100 + [0, 20, 0]), tuple(u * 230 + [0, 20, 0]), 6, 2, perp=(-u[1], u[0], 0)), "Q", "solid")
        plume = [((x, 140, 0), (x, 260, 0)) for x in (-40, 40)]
        S.add("plume", _arrows(plume, 3, 20), "dark", keys=("Q",), motion=_flow((0, 1, 0), 120))
        S.text((0, 330, 0), f"T₁ = {_t(S, v['T1'])} · ε₁ = {S.val('e1')} · h_c = {fmt(v['hc'], S.is_tr)} W/m²K", "T1")
        S.text((-300, 300, -390), f"T₂ = {_t(S, v['T2'])}", "T2")
        A = {"T1": (-64, -44, 64), "T2": (-300, 200, -400), "e1": (64, 84, 30), "e2": (300, 0, -400), "n": (0, 0, 0),
             "es": (0, 0, 0), "Q": (160, 20, 0)}
    S.text((0, -470, 0), f"Q̇ = {S.val('Q')} · h_r = {S.val('hr')} · Q̇₀ = {S.val('Q0')}", "Q", size=10)
    A["hr"] = (60, -470, 0)
    A["Q0"] = (260, -470, 0)
    for k, p in A.items():
        S.anchor(k, p)


# ================================================================ toplu kapasite
def lumped(S):
    v, r = S.v, S.r
    shape = round(v["shape"])
    S.view = (-24.0, 14.0)
    heating = v["Tinf"] > v["Ti"]
    if shape == 1:
        R = 120.0
        S.add("body", sphere((0, 0, 0), R, 28), "metal", keys=("Ti", "D"), rel=("Lc", "Bi"))
        ext = (R, R, R)
    elif shape == 2:
        R, Lb = 90.0, 300.0
        S.add("body", M.cylinder((-Lb / 2, 0, 0), (Lb / 2, 0, 0), R, 64), "metal", keys=("Ti", "D"), rel=("Lc", "Bi"))
        ext = (Lb / 2, R, R)
    elif shape == 3:
        S.add("body", M.box(-25, -170, -170, 25, 170, 170), "metal", keys=("Ti",), rel=("Lc", "Bi"))
        ext = (25, 170, 170)
    else:
        S.add("body", sphere((0, 0, 0), 120, 20).rotated(M.rot_z(20)), "metal", keys=("Ti",), rel=("Lc", "Bi"))
        ext = (120, 120, 120)
    S.add("stand", M.box(-12, -ext[1] - 120, -12, 12, -ext[1] + 4, 12) + M.box(-90, -ext[1] - 130, -90, 90,
                                                                                -ext[1] - 120, 90), "dark")
    arr = []
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        u = np.array([math.cos(a), math.sin(a), 0.0])
        p0 = u * (np.array(ext) * 1.0 + 15)
        p0[2] = ext[2] * 0.4
        p1 = p0 + u * 70
        arr.append((tuple(p1), tuple(p0)) if heating else (tuple(p0), tuple(p1)))
    S.add("heat", _arrows(arr, 3, 18), "dark", keys=("h", "Q"), rel=("tau",))
    S.text((0, ext[1] + 70, 0), f"T_i = {_t(S, v['Ti'])}", "Ti")
    S.text((-ext[0] - 140, ext[1] + 120, 0), f"T_∞ = {_t(S, v['Tinf'])} · h = {S.val('h')}", "Tinf")
    S.text((0, -ext[1] - 180, 0), f"Bi = {S.val('Bi')} · L_c = {S.val('Lc')}", "Bi")
    if shape in (1, 2):
        S.dim((-R, -ext[1] - 60, ext[2] + 20), (R, -ext[1] - 60, ext[2] + 20), S.lab("D"), "D")
    # T – t levhası
    zb = -ext[2] - 160
    bx0, bx1, by0, by1 = 260.0, 1060.0, -230.0, 260.0
    zl = _board(S, bx0, by0 - 70, bx1, by1 + 70, zb)
    gx0, gx1 = bx0 + 70, bx1 - 40
    _chart(S, gx0, by0, gx1, by1, zl, "t", "T")
    tau, Ti, Tf = r["tau"], v["Ti"], v["Tinf"]
    tmax = max(4 * tau, 1.15 * r["tend"])
    X = lambda t: gx0 + (gx1 - gx0) * t / tmax
    lo, hi = min(Ti, Tf), max(Ti, Tf)
    Yt = lambda T: by0 + (by1 - by0) * (T - lo) / ((hi - lo) or 1)
    Tt = lambda t: Tf + (Ti - Tf) * math.exp(-t / tau)
    S.line([(X(tmax * k / 80), Yt(Tt(tmax * k / 80)), zl) for k in range(81)], "Tend", "curve")
    S.line([(gx0, Yt(Tf), zl), (gx1, Yt(Tf), zl)], "Tinf", "dash")
    S.line([(X(tau), by0, zl), (X(tau), Yt(Tt(tau)), zl)], "tau", "dash")
    S.line([(X(r["tend"]), by0, zl), (X(r["tend"]), Yt(r["Tend"]), zl)], "tend", "dash")
    S.add("point", sphere((X(r["tend"]), Yt(r["Tend"]), zl + 6), 9, 10), "dark", keys=("Tend", "tend"))
    S.text((X(tau) + 30, Yt(Tt(tau)) + 30, zl), f"τ = {S.val('tau')}", "tau", size=9)
    S.text((X(r["tend"]) + 40, Yt(r["Tend"]) + 40, zl), f"t = {S.val('tend')} → {S.val('Tend')}", "Tend", size=9)
    S.text(((gx0 + gx1) / 2, by1 + 40, zl), f"Q = {S.val('Q')}", "Q", size=9)

    S.anchor("D", (R * 0.3, -ext[1] - 60, ext[2] + 20) if shape in (1, 2) else (0, 0, ext[2]))
    S.anchor("Lc", (60, -ext[1] - 180, 0))
    S.anchor("Ti", (-ext[0] * 0.5, ext[1] * 0.5, ext[2] * 0.6), "body")
    S.anchor("Tinf", (gx1 - 60, Yt(Tf), zl))
    S.anchor("h", tuple(np.asarray(arr[1][0]) * 0.5 + np.asarray(arr[1][1]) * 0.5), "heat")
    S.anchor("tau", (X(tau), Yt(Tt(tau)), zl))
    S.anchor("Tend", (X(r["tend"]), Yt(r["Tend"]), zl), "point")
    S.anchor("tend", (X(r["tend"]), by0, zl))
    S.anchor("Bi", (-80, -ext[1] - 180, 0))
    S.anchor("Q", ((gx0 + gx1) / 2, by1 + 40, zl))


HEAT_SCENES = {"composite_wall": composite, "pipe_insulation": pipe_ins, "fin": fin, "heat_exchanger": hx,
               "convection": convection, "radiation": radiation, "lumped": lumped}
