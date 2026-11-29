"""Cıvata bağlantılarının 3B sahneleri (scene3d.py ile aynı Scene). Y yukarı, cıvata ekseni Y, birim mm.

Patlatma: üst parça ve cıvatalar yukarı, pullar / somunlar aşağı ayrılır (montaj sırası görünür)."""
import math

import numpy as np

from . import mesh as M
from .calc.bolts import Thread


def _circle_y(c, r, y, n=64, a0=0.0, a1=2 * math.pi):
    """Y eksenine dik daire (XZ düzleminde), c = (x, z)."""
    t = np.linspace(a0, a1, n)
    return np.c_[c[0] + r * np.cos(t), np.full(n, y), c[1] - r * np.sin(t)]


def _bolt_set(T, pos, y_top, y_bot, thread=False):
    """Cıvata takımları: (baş + gövde, üst pullar, alt pullar, somunlar), uzunluk. pos: (x, z) listesi."""
    hw, k, m = T.hw, T.k, T.m
    prot = max(2.5 * T.P, 0.35 * T.d)
    y_end = y_bot - hw - m - prot
    bolts, wt, wb, nuts = [], [], [], []
    for x, z in pos:
        b = (M.hex_prism((x, z), T.s, y_top + hw, y_top + hw + k)
             + M.cylinder((x, y_end, z), (x, y_top + hw, z), T.d / 2, 32))
        if thread:
            L = (2 * T.d + 6)
            y0 = y_end + 0.3 * T.P
            y1 = min(y_end + L, y_top)
            turns = max(1.0, (y1 - y0) / T.P)
            hx = M.helix(T.d / 2 * 0.97, y0, y1, turns, int(turns * 24))
            b = b + M.sweep(hx, 0.16 * T.P, 6).moved((x, 0, z))
        bolts.append(b)
        wt.append(M.tube((x, y_top, z), (x, y_top + hw, z), T.dwo / 2, T.dh / 2 * 0.98, 40))
        wb.append(M.tube((x, y_bot - hw, z), (x, y_bot, z), T.dwo / 2, T.dh / 2 * 0.98, 40))
        nuts.append(M.hex_nut((x, z), T.s, T.d / 2 * 0.98, y_bot - hw - m, y_bot - hw))
    length = (y_top + hw + k) - y_end
    return M.join(bolts), M.join(wt), M.join(wb), M.join(nuts), length, y_end


def _flange_geom(S, T, Dc, Db, n, lk, keys):
    """Kör flanş + conta + boru flanşı + cıvatalar. keys: parça adı → (keys, rel). Ölçüleri döndürür."""
    Ro = Db / 2 + 0.9 * T.s + 0.2 * T.d
    ri = 0.42 * Dc
    tp = max(0.05 * Dc, 3)
    g = max(0.04 * lk, 1.0)                          # conta kalınlığı
    yt, yb = lk / 2, -lk / 2
    rh = T.dh / 2
    g1 = min(Dc - ri, Db / 2 - rh - 0.5)
    pos = [(Db / 2 * math.cos(2 * math.pi * i / n), -Db / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    bolts, wt, wb, nuts, Lb, y_end = _bolt_set(T, pos, yt, yb)
    E = Lb
    kk = lambda name: keys.get(name, ((), ()))
    S.add("cover", M.holed_disc(0, Ro, Db / 2, n, rh, g, yt), "metal", *kk("cover"), explode=(0, 0.9 * E, 0))
    S.add("gasket", M.tube((0, 0, 0), (0, g, 0), g1, ri, 96), "dark", *kk("gasket"), explode=(0, 0.45 * E, 0))
    S.add("flange", M.holed_disc(ri, Ro, Db / 2, n, rh, yb, 0) + M.tube((0, yb - 0.55 * Dc, 0), (0, yb, 0), ri + tp, ri, 96),
          "metal", *kk("flange"))
    S.add("bolts", bolts, "dark", *kk("bolts"), explode=(0, 2.3 * E, 0))
    S.add("washers_top", wt, "light", *kk("washers_top"), explode=(0, 1.65 * E, 0))
    S.add("washers_bot", wb, "light", *kk("washers_bot"), explode=(0, -0.55 * E, 0))
    S.add("nuts", nuts, "dark", *kk("nuts"), explode=(0, -1.1 * E, 0))
    return {"Ro": Ro, "ri": ri, "g": g, "g1": g1, "yt": yt, "yb": yb, "Lb": Lb, "y_end": y_end, "pos": pos, "E": E}


# ---------------------------------------------------------------- öngerilmeli flanş
def flange(S):
    v, r = S.v, S.r
    T = Thread(v["d"])
    Dc, Db, lk = v["Dc"], v["Db"], v["lk"]
    n = max(3, min(64, round(v["n"])))
    S.view = (-28.0, 22.0)
    G = _flange_geom(S, T, Dc, Db, n, lk, {
        "cover": ((), ("F", "lk")), "flange": ((), ("lk",)), "gasket": (("Fk",), ()),
        "bolts": (("Fon", "Fmax", "sig"), ("Phi",)), "nuts": (("MA",), ()), "washers_top": ((), ("MA",)),
    })
    Ro, ri, E, yt, yb = G["Ro"], G["ri"], G["E"], G["yt"], G["yb"]
    x0, z0 = G["pos"][0]
    # iç basınç okları kapağın altına
    ars = [M.arrow((ri * f * math.cos(a), yb - 0.32 * Dc, -ri * f * math.sin(a)),
                   (ri * f * math.cos(a), -1.0, -ri * f * math.sin(a)), 0.012 * Dc, 0.05 * Dc)
           for f, a in [(0, 0)] + [(0.55, math.radians(45 + 90 * j)) for j in range(4)]]
    S.add("pressure", M.join(ars), "dark", keys=("F",))
    S.text((0, yb - 0.4 * Dc, 0), "p", "F", "pressure", 12)
    # işletme kuvveti, 0. cıvatada
    top = yt + T.hw + T.k
    S.add("fi_up", M.arrow((x0, top + 0.08 * E, z0), (x0, top + 0.55 * E, z0), 0.05 * T.d + 0.4, 0.2 * E), "metal",
          keys=("Fi",), explode=(0, 2.3 * E, 0))
    S.add("fi_dn", M.arrow((x0, G["y_end"] - 0.08 * E, z0), (x0, G["y_end"] - 0.55 * E, z0), 0.05 * T.d + 0.4, 0.2 * E),
          "metal", keys=("Fi",), explode=(0, -1.1 * E, 0))
    S.text((x0 + T.s, top + 0.45 * E, z0), "F_i", "Fi", "fi_up", 10.5)
    S.line(_circle_y((x0, z0), T.s * 0.85, top + 0.02 * E, 48, 0.3, 2 * math.pi - 0.3), "MA", "thick", "bolts")
    S.text((x0 - T.s * 1.3, top + 0.1 * E, z0), "M_A", "MA", "bolts", 10)
    # sıkıştırma boyu
    xd = Ro + 0.12 * Ro
    S.dim((xd, yb, 0), (xd, yt, 0), S.lab("lk"), "lk")
    for y in (yb, yt):
        S.line([(Ro + 0.02 * Ro, y, 0), (xd + 0.03 * Ro, y, 0)], "lk", "ext")
    S.line([(0, yb - 0.6 * Dc, 0), (0, yt + 0.4 * Dc, 0)], None, "center")

    # kuvvet-uzama diyagramı: arkada levha
    cc, cp, Fon, Fi, Fk, Fmax = r["cc"], r["cp"], r["Fon"], r["Fi"], r["Fk"], r["Fmax"]
    lc, lp, dl = Fon / cc, Fon / cp, Fi / (cc + cp)
    W, H = 1.5 * Ro, 1.25 * Ro
    bx0, by0, bz = Ro * 1.35, -0.55 * H, -0.35 * Ro
    S.add("board", M.box(bx0, by0, bz - 0.02 * Ro, bx0 + W, by0 + H, bz), "light", rel=("Phi", "Fon", "Fmax"))
    zl = bz + 0.004 * Ro
    ox, oy = bx0 + 0.16 * W, by0 + 0.13 * H
    sx, sy = 0.72 * W / (lc + lp), 0.72 * H / Fmax
    P = lambda lam, f: (ox + lam * sx, oy + f * sy, zl)
    S.line([(ox, oy, zl), (ox + 0.8 * W, oy, zl)], None, "thin")
    S.line([(ox, oy, zl), (ox, oy + 0.8 * H, zl)], None, "thin")
    S.text((ox + 0.8 * W + 0.03 * W, oy, zl), "λ")
    S.text((ox, oy + 0.84 * H, zl), "F")
    A, B, C, D = P(lc, Fon), P(lc + lp, 0), P(lc + dl, Fmax), P(lc + dl, Fk)
    S.line([P(0, 0), A, C], None, "thick")
    S.line([A, B], None, "thick")
    S.line([A, (A[0], oy, zl)], "Fon", "dash")
    S.line([(C[0], oy, zl), D], "Fk", "solid")
    S.line([D, (C[0], A[1], zl)], "Fi", "solid")
    S.line([(C[0], A[1], zl), C], "Phi", "thick")
    S.line([C, (ox, C[1], zl)], "Fmax", "dash")
    S.line([A, (ox, A[1], zl)], "Fon", "dash")
    S.text((ox - 0.07 * W, A[1], zl), "F_ön", "Fon")
    S.text((ox - 0.08 * W, C[1], zl), "F_max", "Fmax")
    S.text((C[0] + 0.07 * W, (D[1] + oy) / 2, zl), "F_k", "Fk")
    S.text((C[0] - 0.08 * W, (C[1] + A[1]) / 2, zl), "Φ·F_i", "Phi")
    S.text(((ox + A[0]) / 2 - 0.08 * W, (oy + A[1]) / 2, zl), "c_c")
    S.text(((A[0] + B[0]) / 2 + 0.06 * W, (A[1] + oy) / 2, zl), "c_p")

    S.anchor("F", (0.55 * ri, yb - 0.2 * Dc, 0), "pressure")
    S.anchor("Fi", (x0, top + 0.35 * E, z0), "fi_up")
    S.anchor("Fon", A)
    S.anchor("Fk", (0.0, G["g"] / 2, G["g1"]), "gasket")
    S.anchor("Fmax", C)
    S.anchor("Phi", (C[0], (A[1] + C[1]) / 2, zl))
    S.anchor("sig", (x0 + T.d / 2, G["y_end"] + 0.3 * T.d, z0), "bolts")
    S.anchor("MA", (x0 - T.s * 0.85, top + 0.02 * E, z0), "bolts")
    S.anchor("lk", (xd, 0, 0))


# ---------------------------------------------------------------- gerekli cıvata sayısı
def count(S):
    v, r = S.v, S.r
    T = Thread(v["d"])
    Dc, Db = v["Dc"], v["Db"]
    n = max(3, min(96, int(r["n"])))
    lk = 3.0 * T.d
    S.view = (-22.0, 48.0)
    G = _flange_geom(S, T, Dc, Db, n, lk, {
        "cover": ((), ("F",)), "bolts": (("n",), ("Fb", "Fem")), "nuts": ((), ("n",)), "washers_top": ((), ("n",)),
    })
    Ro, ri, E, yt = G["Ro"], G["ri"], G["E"], G["yt"]
    x0, z0 = G["pos"][0]
    top = yt + T.hw + T.k
    # 0. cıvatayı ayrıca vurgula (kuvvet oku)
    S.add("fb", M.arrow((x0, top + 0.1 * E, z0), (x0, top + 0.9 * E, z0), 0.06 * T.d + 0.4, 0.3 * E), "metal",
          keys=("Fb", "Fem"), explode=(0, 2.3 * E, 0))
    S.text((x0 + T.s * 1.2, top + 0.7 * E, z0), "F_max", "Fb", "fb", 10)
    ars = [M.arrow((ri * f * math.cos(a), G["yb"] - 0.32 * Dc, -ri * f * math.sin(a)),
                   (ri * f * math.cos(a), -1.0, -ri * f * math.sin(a)), 0.012 * Dc, 0.05 * Dc)
           for f, a in [(0, 0)] + [(0.55, math.radians(45 + 90 * j)) for j in range(4)]]
    S.add("pressure", M.join(ars), "dark", keys=("F",))
    # kapak üstünde sızdırmazlık ve cıvata daireleri, adım yayı
    yl = yt + 0.3
    S.line(_circle_y((0, 0), Dc / 2, yl, 120), "F", "dash", "cover")
    S.line(_circle_y((0, 0), Db / 2, yl, 160), None, "center", "cover")
    a1 = 2 * math.pi / n
    Rt = Ro + 0.08 * Ro
    S.line(_circle_y((0, 0), Rt, yl, 40, 0, a1), "t", "solid", "cover")
    for a in (0, a1):
        S.line([(Db / 2 * math.cos(a) + T.s * 0.6 * math.cos(a), yl, -(Db / 2 + T.s * 0.6) * math.sin(a)),
                ((Rt + 0.03 * Ro) * math.cos(a), yl, -(Rt + 0.03 * Ro) * math.sin(a))], "t", "ext", "cover")
    am = a1 / 2
    S.text(((Rt + 0.12 * Ro) * math.cos(am), yl, -(Rt + 0.12 * Ro) * math.sin(am)), S.lab("t"), "t", "cover")
    S.text((0, yl, 0), f"n = {n} × M{T.d}", "n", "cover", 11)
    x1, z1 = G["pos"][1 if n > 1 else 0]

    S.anchor("F", (0.5 * ri, G["yb"] - 0.2 * Dc, 0), "pressure")
    S.anchor("n", (x1, top, z1), "bolts")
    S.anchor("t", (Rt * math.cos(am), yl, -Rt * math.sin(am)), "cover")
    S.anchor("Fb", (x0, top + 0.6 * E, z0), "fb")
    S.anchor("Fem", (x0 + T.d / 2, G["y_end"] + 0.3 * T.d, z0), "bolts")


# ---------------------------------------------------------------- enine yüklü
def shear(S):
    v = S.v
    T = Thread(v["d"])
    n, m = max(1, min(36, round(v["n"]))), max(1, min(4, round(v["m"])))
    rows = 1 if n <= 5 else 2
    cols = math.ceil(n / rows)
    e = 3 * T.d
    tpl = max(1.1 * T.d, 6)
    stack = (m + 1) * tpl
    S.view = (-30.0, 24.0)
    xs = [(i - (cols - 1) / 2) * e for i in range(cols)]
    zs = [(j - (rows - 1) / 2) * e for j in range(rows)]
    pos = [(xs[i], zs[j]) for j in range(rows) for i in range(cols)][:n]
    gx0, gx1 = xs[0] - e / 2, xs[-1] + e / 2
    z0, z1 = zs[0] - e / 2, zs[-1] + e / 2
    ext = max(2.5 * e, 0.6 * (gx1 - gx0))
    y0 = -stack / 2
    ys = [y0 + i * tpl for i in range(m + 2)]
    bolts, wt, wb, nuts, Lb, y_end = _bolt_set(T, pos, ys[-1], ys[0])
    E = Lb
    for i in range(m + 1):
        right = i % 2 == (m % 2)                      # en üst levha sağa çekilir
        xa, xb = (gx0, gx1 + ext) if right else (gx0 - ext, gx1)
        name = f"plate{i}"
        S.add(name, M.holed_plate(xa, xb, z0, z1, pos, e, T.dh / 2, ys[i], ys[i + 1]), "metal" if i % 2 else "light",
              rel=("FQ", "Fr"), explode=(0, (i - m / 2) * 0.55 * E, 0))
        ym = (ys[i] + ys[i + 1]) / 2
        if right:
            a = M.arrow((xb + 0.15 * e, ym, 0), (xb + 1.4 * e, ym, 0), 0.08 * tpl + 0.3, 0.45 * e)
        else:
            a = M.arrow((xa - 0.15 * e, ym, 0), (xa - 1.4 * e, ym, 0), 0.08 * tpl + 0.3, 0.45 * e)
        S.add(f"fq{i}", a, "dark", keys=("FQ",), explode=(0, (i - m / 2) * 0.55 * E, 0))
        S.text(((xb + 1.0 * e) if right else (xa - 1.0 * e), ym + 0.7 * tpl, 0), "F_Q", "FQ", f"fq{i}", 10)
    S.add("bolts", bolts, "dark", keys=("Fon", "sigv"), explode=(0, 1.4 * E, 0))
    S.add("washers_top", wt, "light", rel=("MA",), explode=(0, 1.0 * E, 0))
    S.add("washers_bot", wb, "light", explode=(0, -0.8 * E, 0))
    S.add("nuts", nuts, "dark", keys=("MA",), explode=(0, -1.15 * E, 0))
    # ara yüzlerde sürtünme okları, ön yüzde
    zf = z1 + 0.02 * e
    fr = []
    for j in range(1, m + 1):
        y = ys[j]
        sg = 1 if (j % 2 == (m % 2)) else -1
        xm = xs[0]
        fr.append(M.arrow((xm - sg * 0.4 * e, y + 0.18 * tpl, zf), (xm + sg * 0.4 * e, y + 0.18 * tpl, zf), 0.05 * tpl, 0.18 * e))
        fr.append(M.arrow((xm + sg * 0.4 * e, y - 0.18 * tpl, zf), (xm - sg * 0.4 * e, y - 0.18 * tpl, zf), 0.05 * tpl, 0.18 * e))
    S.add("friction", M.join(fr), "dark", keys=("Fr",))
    # kesme düzlemi (0. cıvata, ilk ara yüz)
    xq, zq = pos[0]
    S.line(_circle_y((xq, zq), T.d / 2 * 1.5, ys[1], 48), "tq", "dash")
    top = ys[-1] + T.hw + T.k
    xl, zl_ = pos[-1]
    S.line(_circle_y((xl, zl_), T.s * 0.85, top + 0.5, 48, 0.3, 2 * math.pi - 0.3), "MA", "thick", "bolts")
    S.text((xl + T.s * 1.4, top + 0.6 * T.k, zl_), "M_A", "MA", "bolts", 10)

    S.anchor("FQ", (gx1 + ext + 0.8 * e, (ys[-2] + ys[-1]) / 2, 0), f"fq{m}")
    S.anchor("Fon", (xq - T.s / 2, top - T.k / 2, zq), "bolts")
    S.anchor("Fr", (xs[0], ys[1], zf), "friction")
    S.anchor("sigv", (xq + T.d / 2, y_end + 0.3 * T.d, zq), "bolts")
    S.anchor("MA", (xl - T.s * 0.85, top + 0.5, zl_), "bolts")
    S.anchor("tq", (xq + T.d * 0.75, ys[1], zq))


# ---------------------------------------------------------------- vida mekaniği
def torque(S):
    v, r = S.v, S.r
    T = Thread(v["d"])
    lk = 2.2 * T.d
    S.view = (-26.0, 18.0)
    w = 3.0 * T.s
    yt, yb = lk / 2, -lk / 2
    bolts, wt, wb, nuts, Lb, y_end = _bolt_set(T, [(0.0, 0.0)], yt, yb, thread=True)
    E = Lb
    S.add("plate_top", M.holed_plate(-w / 2, w / 2, -w / 2, w / 2, [(0.0, 0.0)], w, T.dh / 2, 0, yt), "light",
          explode=(0, 0.45 * E, 0))
    S.add("plate_bot", M.holed_plate(-w / 2, w / 2, -w / 2, w / 2, [(0.0, 0.0)], w, T.dh / 2, yb, 0), "metal")
    S.add("bolt", bolts, "dark", keys=("sigv", "Fon"), explode=(0, 1.5 * E, 0))
    S.add("washer_top", wt, "light", keys=("MK", "pk"), explode=(0, 0.95 * E, 0))
    S.add("washer_bot", wb, "light", explode=(0, -0.55 * E, 0))
    S.add("nut", nuts, "dark", keys=("pn", "MG"), explode=(0, -1.1 * E, 0))
    top = yt + T.hw + T.k
    S.add("f_up", M.arrow((0, top + 0.1 * E, 0), (0, top + 0.6 * E, 0), 0.05 * T.d + 0.3, 0.2 * E), "metal",
          keys=("Fon",), explode=(0, 1.5 * E, 0))
    S.line(_circle_y((0, 0), T.s * 0.85, top + 0.5, 48, 0.3, 2 * math.pi - 0.3), "MA", "thick", "bolt")
    S.text((-T.s * 1.4, top + 0.5 * T.k, 0), "M_A", "MA", "bolt", 10)
    S.text((T.s * 0.9, top + 0.45 * E, 0), "F_ön", "Fon", "f_up", 10)

    # vida açılımı: kama (açılar abartılı) ve üstünde yük bloğu
    phi, rho = math.radians(r["phi"]), math.radians(r["rho"])
    f = min(4.0, math.radians(58) / max(rho, 1e-3))
    ph, rh = math.atan(math.tan(phi) * f), math.atan(math.tan(rho) * f)
    Lw = 1.6 * Lb
    wx0 = w / 2 + 0.5 * Lb
    wy0 = yb - 0.2 * Lb
    hgt = Lw * math.tan(ph)
    dz = 0.35 * w
    S.add("wedge", M.prism([(wx0, wy0), (wx0 + Lw, wy0), (wx0 + Lw, wy0 + hgt)], -dz, dz), "light", keys=("phi",))
    t = 0.5
    px, py = wx0 + Lw * t, wy0 + hgt * t
    ca, sa = math.cos(ph), math.sin(ph)
    bw, bh = 0.22 * Lw, 0.12 * Lw
    blk = [(px - ca * bw / 2, py - sa * bw / 2), (px + ca * bw / 2, py + sa * bw / 2),
           (px + ca * bw / 2 - sa * bh, py + sa * bw / 2 + ca * bh), (px - ca * bw / 2 - sa * bh, py - sa * bw / 2 + ca * bh)]
    S.add("block", M.prism(blk, -0.6 * dz, 0.6 * dz), "metal", rel=("Fon", "MG", "rho"))
    cx, cy = px - sa * bh / 2, py + ca * bh / 2
    zf = 0.6 * dz + 0.01 * Lw
    S.add("f_block", M.arrow((cx, cy + 0.55 * Lw, 0), (cx, cy + bh * 0.55, 0), 0.012 * Lw, 0.06 * Lw), "dark", keys=("Fon",))
    S.add("h_block", M.arrow((cx - 0.6 * Lw, cy, 0), (cx - bw * 0.55, cy, 0), 0.012 * Lw, 0.06 * Lw), "dark", keys=("MG",))
    S.text((cx + 0.06 * Lw, cy + 0.45 * Lw, 0), "F_ön", "Fon", size=10)
    S.text((cx - 0.45 * Lw, cy + 0.06 * Lw, 0), "H", "MG", size=10)
    L = 0.5 * Lw
    nrm = math.atan2(ca, -sa)                         # eğik düzleme dik (yukarı)
    ra = nrm + rh                                     # bileşke, normale göre ρ' kadar geride
    S.line([(px, py, zf), (px + math.cos(nrm) * L * 0.85, py + math.sin(nrm) * L * 0.85, zf)], None, "dash")
    S.line([(px, py, zf), (px + math.cos(ra) * L, py + math.sin(ra) * L, zf)], "rho", "thick")
    S.line([(px + 0.3 * L * math.cos(a), py + 0.3 * L * math.sin(a), zf) for a in np.linspace(nrm, ra, 16)], "rho", "solid")
    S.text((px + math.cos(ra) * (L + 0.05 * Lw), py + math.sin(ra) * (L + 0.05 * Lw), zf), "R", "rho")
    S.text((px + 0.38 * L * math.cos((nrm + ra) / 2), py + 0.38 * L * math.sin((nrm + ra) / 2), zf), "ρ'", "rho")
    S.line([(wx0 + 0.3 * Lw * math.cos(a), wy0 + 0.3 * Lw * math.sin(a), dz + 0.01 * Lw) for a in np.linspace(0, ph, 16)],
           "phi", "solid")
    S.text((wx0 + 0.36 * Lw, wy0 + 0.04 * Lw, dz), "φ", "phi")
    S.text((wx0 + Lw / 2, wy0 - 0.06 * Lw, dz), "π·d₂")
    S.text((wx0 + Lw + 0.05 * Lw, wy0 + hgt / 2, dz), "P")

    S.anchor("Fon", (cx, cy + 0.35 * Lw, 0), "f_block")
    S.anchor("MA", (-T.s * 0.85, top + 0.5, 0), "bolt")
    S.anchor("MG", (cx - 0.35 * Lw, cy, 0), "h_block")
    S.anchor("MK", (-T.dwo / 2, yt + T.hw / 2, 0), "washer_top")
    S.anchor("phi", (wx0 + 0.3 * Lw * math.cos(ph / 2), wy0 + 0.3 * Lw * math.sin(ph / 2), dz))
    S.anchor("rho", (px + math.cos(ra) * L * 0.7, py + math.sin(ra) * L * 0.7, zf))
    S.anchor("pk", (T.dwo / 2, yt + T.hw, 0), "washer_top")
    S.anchor("pn", (T.s / 2, yb - T.hw - T.m / 2, 0), "nut")
    S.anchor("sigv", (T.d / 2, y_end + 0.3 * T.d, 0), "bolt")


BOLT_SCENES = {"bolt_flange": flange, "bolt_count": count, "bolt_shear": shear, "bolt_torque": torque}
