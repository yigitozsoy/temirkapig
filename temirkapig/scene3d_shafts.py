"""Mil ve rulman 3B sahneleri: kademeli mil + dişli + rulmanlar ve moment diyagramı, kritik devirde eğilen dönen mil,
sabit bilyalı / silindirik makaralı rulman (patlatma ve dönme)."""
import math

import numpy as np

from . import mesh as M
from .scene3d_turbo import board_box, revolve, sphere, spin

X = np.array([1.0, 0, 0])


def _x_axis(m):
    """Z ekseni çevresinde kurulmuş modeli X eksenine çevirir."""
    return m.rotated(M.rot_y(90))


def ball_bearing(x, d, D, B, n_balls=9, roller=False, seg=56):
    """X eksenli rulman: (dış bilezik, iç bilezik, yuvarlanma elemanları, kafes). d delik, D dış çap, B genişlik."""
    rp = (D + d) / 4
    dw = (D - d) / 2 * 0.5
    ro_i, ri_o = rp + dw * 0.38, rp - dw * 0.38                 # bileziklerin yuvarlanma yüzü yarıçapları
    if roller:
        outer = revolve([(ro_i, -B / 2), (D / 2, -B / 2), (D / 2, B / 2), (ro_i, B / 2), (ro_i, -B / 2)], seg)
        inner = revolve([(d / 2, -B / 2), (ri_o, -B / 2), (ri_o, B / 2), (d / 2, B / 2), (d / 2, -B / 2)], seg)
    else:
        rho = dw / 2 * 1.04                                       # oluk yarıçapı
        to = math.acos(min(1.0, (ro_i - rp) / rho))
        ti = math.acos(min(1.0, (rp - ri_o) / rho))
        go = [(rp + rho * math.cos(t), rho * math.sin(t)) for t in np.linspace(to, -to, 14)]
        gi = [(rp - rho * math.cos(t), rho * math.sin(t)) for t in np.linspace(-ti, ti, 14)]
        outer = revolve([(ro_i, -B / 2), (D / 2, -B / 2), (D / 2, B / 2), (ro_i, B / 2)] + go + [(ro_i, -B / 2)], seg)
        inner = revolve([(d / 2, -B / 2), (ri_o, -B / 2)] + gi + [(ri_o, B / 2), (d / 2, B / 2), (d / 2, -B / 2)], seg)
    elems = []
    for k in range(n_balls):
        a = 2 * math.pi * k / n_balls
        c = (rp * math.cos(a), rp * math.sin(a), 0.0)
        if roller:
            e = M.cylinder((c[0], c[1], -dw * 0.55), (c[0], c[1], dw * 0.55), dw / 2, 20)
        else:
            e = sphere(c, dw / 2, 10)
        elems.append(e)
    cage = (M.tube((0, 0, -dw * 0.62), (0, 0, -dw * 0.5), rp + dw * 0.25, rp - dw * 0.25, seg)
            + M.tube((0, 0, dw * 0.5), (0, 0, dw * 0.62), rp + dw * 0.25, rp - dw * 0.25, seg))
    f = lambda m: _x_axis(m).moved((x, 0, 0))
    return f(outer), f(inner), f(M.join(elems)), f(cage), rp, dw


# ---------------------------------------------------------------- mil yorulması
def shaft(S):
    v, r = S.v, S.r
    L, a, d = v["L"], v["a"], v["d"]
    S.view = (-30.0, 18.0)
    xa, xb, xl = 0.0, L, a
    db = 0.8 * d
    rot = spin((0, 0, 0), X, 1.0)
    body = (M.cylinder((xa - 0.18 * L, 0, 0), (xa + 0.12 * L, 0, 0), db / 2, 40)
            + M.cylinder((xa + 0.12 * L, 0, 0), (xb - 0.12 * L, 0, 0), d / 2, 48)
            + M.cylinder((xb - 0.12 * L, 0, 0), (xb + 0.1 * L, 0, 0), db / 2, 40))
    S.add("shaft", body, "metal", keys=("sa", "tm"), rel=("T", "M", "dmin"), motion=rot)
    # dişli (yük kesitinde)
    m_ = max(1.0, round(d / 10))
    zt = max(18, int(2.6 * d / m_))
    gear = _x_axis(M.ring_extrude(M.gear_profile(zt, m_, 20), d / 2, -0.12 * L / 2, 0.12 * L / 2)).moved((xl, 0, 0))
    S.add("gear", gear, "dark", keys=("F",), explode=(0, 0, 0.9 * d * 0 + 0), motion=rot)
    rg = m_ * zt / 2 + m_
    for x, key, nm in ((xa, "RA", "brgA"), (xb, "RB", "brgB")):
        o, i_, e, c, rp, dw = ball_bearing(x, db, 2.2 * db, 0.6 * db, 9)
        S.add(nm + "_o", o, "metal", keys=(key,), explode=(0, 0, 0))
        S.add(nm + "_e", e + c, "dark", keys=(key,), explode=(0, -1.5 * d, 0))
        S.add(nm + "_i", i_, "light", keys=(key,), motion=rot, explode=(0, -3.0 * d, 0))
        S.add(nm + "_R", M.arrow((x, -2.2 * db - 2.6 * d, 0), (x, -1.15 * db, 0), 0.06 * d + 0.5, 0.5 * d), "dark",
              keys=(key,), explode=(0, -3.5 * d, 0))
        S.text((x + 0.06 * L, -2.2 * db - 1.6 * d, 0), "R_A" if key == "RA" else "R_B", key, nm + "_R", 10)
    S.add("force", M.arrow((xl, rg + 3.2 * d, 0), (xl, rg + 0.1 * d, 0), 0.07 * d + 0.5, 0.6 * d), "dark", keys=("F",),
          explode=(0, 1.5 * d, 0))
    S.text((xl + 0.05 * L, rg + 2.2 * d, 0), "F", "F", "force", 11)
    # burulma (sol uçta yay)
    xt = xa - 0.15 * L
    S.line([(xt, 0.9 * d * math.cos(t), 0.9 * d * math.sin(t)) for t in np.linspace(0.3, 2 * math.pi - 0.3, 40)], "T", "thick")
    S.text((xt - 0.04 * L, 1.1 * d, 0), "T", "T", size=11)
    # en küçük çap halkası
    S.line([(xl + 0.09 * L, r["dmin"] / 2 * math.cos(t), r["dmin"] / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64)],
           "dmin", "dash")
    # moment diyagramı (altta levha)
    ym, mh = -2.2 * db - 4.5 * d, 0.22 * L
    S.add("moment", M.prism([(xa, ym), (xb, ym), (xl, ym - mh)][::-1][::-1], -1, 1), "light", keys=("M",),
          explode=(0, -4.0 * d, 0))
    for k in range(1, 30):
        x = xa + L * k / 30
        e = (x - xa) / a if x <= xl else (xb - x) / (L - a)
        S.line([(x, ym, 1.2), (x, ym - mh * e, 1.2)], "M", "thin", "moment")
    S.text((xl + 0.04 * L, ym - mh - 0.05 * L, 1.2), S.lab("M"), "M", "moment", 10)
    S.dim((xa, ym + 0.05 * L, 0), (xl, ym + 0.05 * L, 0), f"a = {S.val('a')}", None, "moment")
    S.line([(xa - 0.22 * L, 0, 0), (xb + 0.14 * L, 0, 0)], None, "center")

    S.anchor("F", (xl, rg + 1.6 * d, 0), "force")
    S.anchor("RA", (xa, -1.15 * db - 1.3 * d, 0), "brgA_R")
    S.anchor("RB", (xb, -1.15 * db - 1.3 * d, 0), "brgB_R")
    S.anchor("M", ((xa + xl) / 2, ym - mh * 0.4, 1.2), "moment")
    S.anchor("T", (xt, 0, 0.9 * d))
    S.anchor("sa", ((xa + xl) / 2 + 0.05 * L, -d / 2, 0), "shaft")
    S.anchor("tm", ((xl + xb) / 2, d / 2, 0), "shaft")
    S.anchor("dmin", (xl + 0.09 * L, r["dmin"] / 2, 0))


# ---------------------------------------------------------------- kritik devir
def critical(S):
    v, r = S.v, S.r
    L, a, d = v["L"], v["a"], v["d"]
    b = L - a
    S.view = (-26.0, 16.0)
    amp = 0.06 * L                                            # abartılı çökme

    def defl(x):
        if x <= a:
            y = x * (L * L - b * b - x * x)
        else:
            xx = L - x
            y = xx * (L * L - a * a - xx * xx)
        y0 = a * (L * L - b * b - a * a)
        return y / y0 if y0 else 0.0
    path = [(L * k / 80, -amp * defl(L * k / 80), 0.0) for k in range(81)]
    whirl = spin((0, 0, 0), X, 1.0)
    S.add("shaft", M.sweep(path, d / 2, 20), "metal", keys=("delta",), rel=("nkr", "ns"), motion=whirl)
    Dd = max(4 * d, (v["m"] / 7.85e-6 / (math.pi / 4) / (0.25 * 4 * d)) ** 0.5) if v["m"] > 0 else 4 * d
    Dd = min(Dd, 0.6 * L)
    td = max(v["m"] / 7.85e-6 / (math.pi / 4 * Dd * Dd), 0.1 * d)
    yd = -amp
    S.add("disc", M.cylinder((a - td / 2, yd, 0), (a + td / 2, yd, 0), Dd / 2, 64)
          + M.cylinder((a - td / 2 - 0.4 * d, yd, 0), (a + td / 2 + 0.4 * d, yd, 0), 0.9 * d, 32), "dark",
          keys=("m",), rel=("nd",), motion=whirl)
    for x, nm in ((0.0, "brgA"), (L, "brgB")):
        o, i_, e, c, rp, dw = ball_bearing(x, d * 1.02, 2.4 * d, 0.7 * d, 9)
        S.add(nm, o + i_ + e + c, "light", explode=(0, -2.5 * d, 0))
    S.line([(-0.1 * L, 0, 0), (1.1 * L, 0, 0)], None, "center")
    zf = Dd / 2 + 0.02 * L
    S.dim((a + td + 0.04 * L, 0, zf), (a + td + 0.04 * L, yd, zf), "δ", "delta")
    S.text((L / 2, Dd / 2 + 0.12 * L, 0), "δ ×", None)
    # rezonans eğrisi levhası (arkada)
    bx0, by0, bw, bh, bz = 0.0, Dd / 2 + 0.2 * L, L, 0.55 * L, -Dd / 2 - 0.15 * L
    S.add("board", board_box(bx0, by0, bx0 + bw, by0 + bh, bz), "light")
    zl = bz + 0.5
    nk = r["nkr"]
    nmax = max(2.2 * nk, 1.3 * v["n"])
    ox, oy, W, Hh = bx0 + 0.08 * bw, by0 + 0.1 * bh, 0.84 * bw, 0.78 * bh
    P = lambda n, A: (ox + W * n / nmax, oy + Hh * min(A / 6, 1.0), zl)
    S.line([P(0, 0), P(nmax, 0)], None, "thin")
    S.line([P(0, 0), P(0, 6.3)], None, "thin")
    S.text(P(nmax * 1.04, 0), "n")
    S.line([P(nmax * k / 300, 1 / max(abs(1 - (nmax * k / 300 / nk) ** 2), 1e-3)) for k in range(301)], None, "curve")
    S.line([P(nk, 0), P(nk, 6)], "nkr", "dash")
    S.line([P(0.7 * nk, 0), P(0.7 * nk, 6)], "nkr", "thin")
    S.line([P(1.3 * nk, 0), P(1.3 * nk, 6)], "nkr", "thin")
    S.text(P(nk, 6.6), "n_kr", "nkr")
    An = 1 / max(abs(1 - (v["n"] / nk) ** 2), 1e-3)
    S.line([P(v["n"], 0), P(v["n"], An)], "ratio", "thick")
    for key, nn, lab in (("nd", r["nd"], "n_d"), ("ns", r["ns"], "n_m")):
        if nn <= nmax:
            S.line([P(nn, -0.15), P(nn, 0.15)], key, "thick")
            S.text(P(nn, -0.6), lab, key)
        else:
            S.text(P(nmax, -0.6), f"{lab} →", key)
    S.text((L / 2, by0 - 0.06 * L, zl), S.val("state"), "ratio", size=10)

    S.anchor("m", (a, yd + Dd / 2, 0), "disc")
    S.anchor("delta", (a + td + 0.04 * L, yd / 2, zf))
    S.anchor("nkr", P(nk, 4))
    S.anchor("ratio", P(v["n"], min(An, 6) * 0.7))
    S.anchor("nd", P(min(r["nd"], nmax), 0))
    S.anchor("ns", P(min(r["ns"], nmax), 0))


# ---------------------------------------------------------------- rulman ömrü
def bearing(S):
    v, r = S.v, S.r
    roller = round(v["type"]) == 2
    d, D, B = 50.0, 110.0, 27.0                              # 6310 ölçüleri (görsel)
    S.view = (-34.0, 20.0)
    o, i_, e, c, rp, dw = ball_bearing(0.0, d, D, B, 8 if not roller else 13, roller, 72)
    inner_rot = spin((0, 0, 0), X, 1.0)
    cage_rot = spin((0, 0, 0), X, 0.5 * (1 - dw / (2 * rp)))
    S.add("outer", o, "metal", rel=("L10h", "Lnah"), explode=(1.6 * B, 0, 0))
    S.add("elements", e, "dark", keys=("s0",), rel=("P",), motion=cage_rot)
    S.add("cage", c, "light", motion=cage_rot, explode=(-0.0, 0, 0))
    S.add("inner", i_, "metal", keys=("Fr",), rel=("Fa",), motion=inner_rot, explode=(-1.6 * B, 0, 0))
    S.add("shaft", M.cylinder((-2.6 * B, 0, 0), (2.0 * B, 0, 0), d / 2 * 0.985, 48), "dark", motion=inner_rot,
          explode=(-3.2 * B, 0, 0))
    S.add("Fr", M.arrow((0, D / 2 + 70, 0), (0, d / 2 + 2, 0) if False else (0, D / 2 + 4, 0), 2.2, 16), "dark",
          keys=("Fr",), explode=(0, 40, 0))
    S.text((8, D / 2 + 55, 0), "F_r", "Fr", "Fr", 11)
    if v["Fa"] > 0:
        S.add("Fa", M.arrow((-2.6 * B - 70, 0, 0), (-2.6 * B - 4, 0, 0), 2.2, 16), "dark", keys=("Fa",),
              explode=(-3.2 * B, 0, 0))
        S.text((-2.6 * B - 40, 14, 0), "F_a", "Fa", "Fa", 11)
    S.line([(-3.0 * B, 0, 0), (2.4 * B, 0, 0)], None, "center")
    S.text((0, -D / 2 - 26, 0), f"{S.val('type')}  ·  C = {S.val('C')}", None, size=10)
    # ömür eğrisi levhası
    bx0, by0, bw, bh, bz = 3.2 * B, -D / 2, 2.6 * D, 1.2 * D, -0.3 * D
    S.add("board", board_box(bx0, by0, bx0 + bw, by0 + bh, bz), "light")
    zl = bz + 0.5
    p = 10 / 3 if roller else 3.0
    Pmax = 2.5 * r["P"]
    Lmax = max(v["Lreq"], r["L10h"]) * 4
    lo = math.log10(Lmax / 1000)
    ox, oy, W, Hh = bx0 + 0.1 * bw, by0 + 0.1 * bh, 0.82 * bw, 0.8 * bh
    Lh = lambda P_, C: (C / P_) ** p * 1e6 / (60 * v["n"])
    Y = lambda L_: oy + Hh * (math.log10(max(L_, 10 ** lo)) - lo) / (math.log10(Lmax) - lo)
    Q = lambda P_, L_: (ox + W * P_ / Pmax, Y(L_), zl)
    S.line([Q(0, 10 ** lo), Q(Pmax, 10 ** lo)], None, "thin")
    S.line([Q(0, 10 ** lo), Q(0, Lmax)], None, "thin")
    S.text(Q(Pmax * 1.05, 10 ** lo), "P")
    S.text((ox, oy + Hh + 0.08 * bh, zl), "L_h (log)")
    for key, C, st in (("L10h", v["C"], "thick"), ("Creq", r["Creq"], "dash")):
        S.line([Q(Pmax * k / 100, Lh(Pmax * k / 100, C)) for k in range(2, 101) if Lh(Pmax * k / 100, C) <= Lmax], key, st)
    S.line([Q(0, v["Lreq"]), Q(Pmax, v["Lreq"])], None, "thin")
    S.line([Q(r["P"], 10 ** lo), Q(r["P"], r["L10h"])], "P", "dash")
    S.text(Q(r["P"], r["L10h"] * 1.6), "●", None, size=11)
    S.text((bx0 + bw / 2, by0 - 0.08 * bh, zl), S.val("state"), "Lnah", size=10)

    S.anchor("Fr", (0, D / 2 + 40, 0), "Fr")
    S.anchor("Fa", (-2.6 * B - 40, 0, 0) if v["Fa"] > 0 else (-1.5 * B, d / 2, 0), "Fa" if v["Fa"] > 0 else "shaft")
    S.anchor("s0", (0, rp, dw / 2), "elements")
    S.anchor("P", Q(r["P"], 10 ** lo))
    S.anchor("L10h", Q(r["P"], r["L10h"]))
    S.anchor("Lnah", Q(r["P"], r["Lnah"]))
    S.anchor("Creq", Q(Pmax * 0.6, Lh(Pmax * 0.6, r["Creq"])))


SHAFT_SCENES = {"shaft_fatigue": shaft, "shaft_critical": critical, "bearing_life": bearing}
