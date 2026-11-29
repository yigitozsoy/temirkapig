"""Pompa ve türbin 3B sahneleri: kanatlı santrifüj çark ve hız üçgenleri, pompa tesisatı ve eğriler, emme düzeni ve
NPSH sütunu, Pelton çarkı. Ortak katı yardımcıları (revolve, sphere, strip, pipe_path) mil / rulman sahneleri de kullanır."""
import math

import numpy as np

from . import mesh as M
from .calc.turbo import pump_eta, pump_head, sys_head


# ---------------------------------------------------------------- katı yardımcıları
def revolve(profile, seg=64, a0=0.0, a1=2 * math.pi):
    """(r, z) profilini Z ekseni çevresinde döndürür. Profil kapalı değilse uçlar açık kalır."""
    P = np.asarray(profile, float)
    t = np.linspace(a0, a1, seg + 1)
    c, s = np.cos(t), np.sin(t)
    tri = []
    for (r0, z0), (r1, z1) in zip(P[:-1], P[1:]):
        p00 = np.c_[r0 * c[:-1], r0 * s[:-1], np.full(seg, z0)]
        p01 = np.c_[r0 * c[1:], r0 * s[1:], np.full(seg, z0)]
        p10 = np.c_[r1 * c[:-1], r1 * s[:-1], np.full(seg, z1)]
        p11 = np.c_[r1 * c[1:], r1 * s[1:], np.full(seg, z1)]
        tri.append(np.stack([p00, p01, p11, p00, p11, p10], axis=1).reshape(-1, 3))
    return M.Mesh(np.concatenate(tri))


def sphere(c, r, seg=14):
    prof = [(r * math.sin(math.pi * k / seg), -r * math.cos(math.pi * k / seg)) for k in range(seg + 1)]
    return revolve(prof, 2 * seg).moved(c)


def ellipsoid(c, rx, ry, rz, seg=12):
    m = sphere((0, 0, 0), 1.0, seg)
    return M.Mesh(m.pos * np.array([rx, ry, rz], np.float32)).moved(c)


def z_to(axis):
    """Z ekseni çevresinde kurulmuş modeli verilen eksene çeviren dönme."""
    return M.frame(axis)


def strip(path, t, h0, h1):
    """XZ düzlemindeki yol boyunca t kalınlıkta, her noktada h0[i]..h1[i] (Y) yüksekliğinde kanat."""
    P = np.asarray(path, float)
    n = len(P)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.c_[-T[:, 1], T[:, 0]] * (t / 2)
    A, B = P + N, P - N
    y0, y1 = np.broadcast_to(np.asarray(h0, float), (n,)), np.broadcast_to(np.asarray(h1, float), (n,))
    v = lambda Q, y: np.c_[Q[:, 0], y, Q[:, 1]]
    a0, a1, b0, b1 = v(A, y0), v(A, y1), v(B, y0), v(B, y1)
    q = M._quads
    pos = [q(a0[:-1], a0[1:], a1[1:], a1[:-1]), q(b0[1:], b0[:-1], b1[:-1], b1[1:]),
           q(a1[:-1], a1[1:], b1[1:], b1[:-1]), q(b0[:-1], b0[1:], a0[1:], a0[:-1])]
    for i, sg in ((0, -1), (-1, 1)):
        cap = [a0[i], b0[i], b1[i], a1[i]]
        if sg < 0:
            cap = cap[::-1]
        pos.append(q(*[np.array([x]) for x in cap]))
    return M.Mesh(np.concatenate(pos))


def pipe_path(pts, r, seg=24):
    """Köşeli boru hattı: düz parçalar + köşelerde küre."""
    parts = []
    for p0, p1 in zip(pts[:-1], pts[1:]):
        parts.append(M.cylinder(p0, p1, r, seg, caps=False))
    for p in pts[1:-1]:
        parts.append(sphere(p, r, 10))
    return M.join(parts)


def spin(center, axis, rate):
    c = np.asarray(center, float)
    ax = np.asarray(axis, float) / np.linalg.norm(axis)

    def f(ph):
        R = M.axis_rot(ax, rate * ph)
        return R, c - R @ c
    return f


def board_box(x0, y0, x1, y1, z):
    return M.box(x0, y0, z - 2, x1, y1, z)


# ---------------------------------------------------------------- santrifüj çark
THETA_SHOW = 0.8

def euler(S):
    v, r = S.v, S.r
    R1, R2 = v["D1"] / 2, v["D2"] / 2
    b1, b2 = v["b1"], v["b2"]
    z = max(2, round(v["z"]))
    S.view = (-20.0, 55.0)
    tb = max(0.02 * R2, 1.5)                                  # kanat ve göbek kalınlığı
    be1, be2 = math.radians(max(r["beta1"], 8)), math.radians(v["beta2"])
    h = lambda rr: b1 + (b2 - b1) * (rr - R1) / (R2 - R1)       # kanal genişliği (yarıçapa göre)
    rot = spin((0, 0, 0), (0, 1, 0), -1.0)                      # θ artan yönde döner (yukarıdan saat yönü tersi)
    S.add("back", revolve([(R2, 0), (R2, -tb), (0.18 * R1, -tb - 0.1 * R1), (0.18 * R1, 0), (R2, 0)], 96).rotated(M.rot_x(-90)),
          "metal", rel=("u2", "u1"), motion=rot)
    S.add("hub", M.cylinder((0, -tb, 0), (0, 0.35 * b1, 0), 0.32 * R1, 48), "metal", motion=rot)
    S.add("shaft", M.cylinder((0, -0.9 * R2, 0), (0, 0.4 * b1, 0), 0.14 * R1, 32), "dark", explode=(0, -0.6 * R2, 0),
          motion=rot)
    blades = []
    paths = []
    N = 28
    sweep_ = sum((R2 - R1) / N / ((R1 + (R2 - R1) * i / N) * math.tan(be1 + (be2 - be1) * (i + 0.5) / N))
                 for i in range(N))
    th_show = THETA_SHOW                                        # 0. kanadın çıkışı bakana dönük
    for k in range(z):
        th0 = 2 * math.pi * k / z + th_show + sweep_
        pts, th = [], th0
        for i in range(N + 1):
            rr = R1 + (R2 - R1) * i / N
            pts.append((rr * math.cos(th), rr * math.sin(th)))
            be = be1 + (be2 - be1) * (i + 0.5) / N
            th -= (R2 - R1) / N / (rr * math.tan(be))     # geriye eğik: dönüşün tersine
        paths.append((th0, th))
        hh = [h(math.hypot(x, y)) for x, y in pts]
        blades.append(strip(pts, tb, 0.0, hh))
    S.add("blades", M.join(blades), "metal", keys=("w2", "w1"), rel=("beta1",), motion=rot)
    # ön kapak: kesik (içi görünsün)
    prof = [(R1, b1 + tb), (R2, b2 + tb), (R2, b2), (R1, b1), (R1, b1 + tb)]
    S.add("shroud", revolve(prof, 72, 0.0, 1.35 * math.pi).rotated(M.rot_x(-90)), "light", explode=(0, 0.8 * R2, 0),
          motion=rot)
    S.add("eye", M.tube((0, b1 + tb, 0), (0, b1 + tb + 0.35 * R1, 0), R1 * 1.04, R1, 64), "light",
          explode=(0, 0.8 * R2, 0), motion=rot)

    # hız üçgenleri: 0. kanadın ucunda (sabit çerçeve)
    th_out = paths[0][1]
    yv = b2 / 2
    s = 0.6 * R2 / max(r["u2"], 1e-6)
    er = np.array([math.cos(th_out), 0, math.sin(th_out)])
    et = np.array([-math.sin(th_out), 0, math.cos(th_out)])      # θ artan yön = dönüş yönü (çevresel)
    O = R2 * er + np.array([0, yv, 0])
    U = O + s * r["u2"] * et
    C = O + s * (r["cu2"] * et + r["cm2"] * er)
    Ci = O + s * (r["cu2i"] * et + r["cm2"] * er)
    ar = 0.012 * R2
    S.add("v_u2", M.arrow(O, U, ar, 0.06 * R2), "dark", keys=("u2",))
    S.add("v_c2", M.arrow(O, C, ar, 0.06 * R2), "dark", keys=("c2", "alpha2"))
    S.add("v_w2", M.arrow(U, Ci, ar, 0.06 * R2), "dark", keys=("w2",))
    S.line([O, Ci], None, "dash")
    S.line([O, O + s * r["cu2"] * et], "cu2", "dash")
    S.line([O + s * r["cu2"] * et, C], "cm2", "dash")
    S.line([O + 0.12 * R2 * (math.cos(a) * et + math.sin(a) * er) for a in np.linspace(0, math.radians(r["alpha2"]), 12)],
           "alpha2", "solid")
    S.text(U + 0.04 * R2 * er, "u₂", "u2", size=10)
    S.text(C + 0.05 * R2 * er, "c₂", "c2", size=10)
    S.text((U + Ci) / 2 + 0.05 * R2 * er, "w₂", "w2", size=10)
    # giriş üçgeni: 0. kanadın giriş ucunda (c₁ meridyen, burada radyal)
    th_in = paths[0][0]
    er1 = np.array([math.cos(th_in), 0, math.sin(th_in)])
    et1 = np.array([-math.sin(th_in), 0, math.cos(th_in)])
    O1 = R1 * er1 + np.array([0, b1 / 2, 0])
    s1 = 0.45 * R2 / max(r["u2"], 1e-6)
    U1 = O1 + s1 * r["u1"] * et1
    C1 = O1 + s1 * r["c1"] * er1
    S.add("v_u1", M.arrow(O1, U1, ar * 0.8, 0.045 * R2), "dark", keys=("u1",))
    S.add("v_c1", M.arrow(O1, C1, ar * 0.8, 0.045 * R2), "dark", keys=("c1",))
    S.add("v_w1", M.arrow(U1, C1, ar * 0.8, 0.045 * R2), "dark", keys=("w1", "beta1"))
    S.text(U1 + 0.04 * R2 * er1, "u₁", "u1", size=10)
    S.text(C1 + 0.04 * R2 * et1, "c₁", "c1", size=10)
    # giriş akışı ve dönüş yönü
    S.add("inflow", M.arrow((0, 1.3 * R2, 0), (0, b1 + 0.5 * R1, 0), 0.05 * R1, 0.18 * R1), "dark", keys=("c1",),
          explode=(0, 0.8 * R2, 0))
    S.line([(1.12 * R2 * math.cos(a), 0, 1.12 * R2 * math.sin(a)) for a in np.linspace(-0.4, 0.4, 20)], None, "thin")
    S.text((1.2 * R2, 0, 0), "n", None)
    S.line([(0, -0.95 * R2, 0), (0, 1.4 * R2, 0)], None, "center")

    S.anchor("u2", (O + U) / 2)
    S.anchor("w2", (U + Ci) / 2)
    S.anchor("c2", (O + C) / 2)
    S.anchor("cu2", O + s * r["cu2"] * et * 0.5)
    S.anchor("cm2", (O + s * r["cu2"] * et + C) / 2)
    S.anchor("alpha2", O + 0.12 * R2 * et)
    S.anchor("u1", (O1 + U1) / 2)
    S.anchor("w1", (U1 + C1) / 2)
    S.anchor("c1", (O1 + C1) / 2)
    S.anchor("beta1", U1)
    S.anchor("H", (R2 * math.cos(th_out + 2.2), b2 + tb, R2 * math.sin(th_out + 2.2)), "shroud")


# ---------------------------------------------------------------- pompa tesisatı
def _pump_unit(x, y, z, R, axis_x=True):
    """Salyangoz gövde + motor (eksen X yönünde). Merkez (x, y, z)."""
    body = (M.cylinder((x - 0.35 * R, y, z), (x + 0.35 * R, y, z), R, 48)
            + M.cylinder((x + 0.35 * R, y, z), (x + 0.55 * R, y, z), 0.35 * R, 24)
            + M.cylinder((x + 0.55 * R, y, z), (x + 1.9 * R, y, z), 0.75 * R, 40)
            + M.box(x - 0.6 * R, y - 1.35 * R, z - 0.7 * R, x + 2.0 * R, y - 1.0 * R, z + 0.7 * R))
    return body


def point(S):
    v, r = S.v, S.r
    mode = round(v["mode"])
    k = 30.0                                                  # mm / m (yükseklik ölçeği)
    Hst = v["Hst"] * k
    S.view = (-24.0, 16.0)
    T = 260.0
    S.add("tank_lo", M.box(-T, -0.55 * T, -T / 2, 0, 0, T / 2) + M.box(-T, -0.6 * T, -T / 2 - 4, 0, -0.55 * T, T / 2 + 4),
          "light", keys=("Hst",))
    S.add("tank_hi", M.box(500, Hst - 0.5 * T, -T / 2, 500 + T, Hst, T / 2), "light", keys=("Hst",))
    R = 48.0
    pr = 14.0
    yp = -0.3 * T
    if mode == 1:
        units = [(150.0, 0.0)]
    elif mode == 2:
        units = [(150.0, -90.0), (150.0, 90.0)]
    else:
        units = [(110.0, 0.0), (300.0, 0.0)]
    pumps = M.join([_pump_unit(x, yp, zz, R) for x, zz in units])
    S.add("pumps", pumps, "dark", keys=("Qop", "H0"), rel=("eta_op",))
    # boru hattı
    pipes = [pipe_path([(-0.3 * T, yp, 0), (units[0][0] - 0.35 * R - 30, yp, 0)], pr)]
    xr = units[-1][0] + 0.2 * R
    for x, zz in units:
        if mode == 2:
            pipes.append(pipe_path([(x - 0.35 * R - 30, yp, 0), (x - 0.35 * R - 30, yp, zz), (x - 0.35 * R, yp, zz)], pr))
            pipes.append(pipe_path([(x, yp + R, zz), (x, yp + R + 60, zz), (x, yp + R + 60, 0)], pr))
    if mode == 3:
        pipes.append(pipe_path([(units[0][0], yp + R, 0), (units[0][0], yp + R + 40, 0),
                                (units[1][0] - 0.35 * R - 30, yp + R + 40, 0), (units[1][0] - 0.35 * R - 30, yp, 0),
                                (units[1][0] - 0.35 * R, yp, 0)], pr))
    xo = units[-1][0]
    pipes.append(pipe_path([(xo, yp + R + (60 if mode == 2 else 0), 0), (xo, Hst + 60, 0), (560, Hst + 60, 0),
                            (560, Hst - 0.1 * T, 0)], pr))
    S.add("pipes", M.join(pipes), "metal", keys=("hv",))
    # yükseklik ölçüsü
    xd = 820
    S.dim((xd, 0, 0), (xd, Hst, 0), S.lab("Hst"), "Hst")
    S.line([(0, 0, T / 2), (xd + 10, 0, T / 2)], "Hst", "ext")
    S.line([(500 + T, Hst, 0), (xd + 10, Hst, 0)], "Hst", "ext")
    S.add("flow", M.arrow((220, Hst + 60 + 0, 0), (420, Hst + 60, 0), 6, 30), "dark", keys=("Qop",))
    S.text((320, Hst + 100, 0), S.lab("Qop"), "Qop", size=10)

    # eğri levhası (arkada)
    bx0, by0, bw, bh, bz = -T, Hst + 0.35 * T, 760, 420, -T / 2 - 60
    S.add("board", board_box(bx0, by0, bx0 + bw, by0 + bh, bz), "light")
    zl = bz + 0.5
    ox, oy = bx0 + 60, by0 + 40
    W, Hh = bw - 100, bh - 80
    qmax = 1.5 * max(r["Qop"], v["Qn"] * (2 if mode == 2 else 1))
    hmax = 1.15 * max(pump_head(0, v, mode), r["Hop"])
    P = lambda q, hh: (ox + W * q / qmax, oy + Hh * min(hh, hmax * 1.05) / hmax, zl)
    S.line([P(0, 0), P(qmax, 0)], None, "thin")
    S.line([P(0, 0), P(0, hmax)], None, "thin")
    S.text(P(qmax * 1.04, 0), "Q")
    S.text(P(0, hmax * 1.06), "H")
    pc = [P(qmax * i / 60, pump_head(qmax * i / 60, v, mode)) for i in range(61) if pump_head(qmax * i / 60, v, mode) >= 0]
    S.line(pc, "H0", "thick")
    S.line([P(qmax * i / 60, sys_head(qmax * i / 60, v)) for i in range(61)], "hv", "thick")
    S.line([P(qmax * i / 60, hmax * 0.9 * pump_eta(qmax * i / 60, v, mode)) for i in range(61)], "eta_op", "dash")
    S.line([P(0, v["Hst"]), P(qmax, v["Hst"])], "Hst", "dash")
    q, hh = r["Qop"], r["Hop"]
    S.line([P(q, hh), P(q, 0)], "Qop", "dash")
    S.line([P(q, hh), P(0, hh)], "Hop", "dash")
    S.text(P(q, hh * 1.12), "●", None, size=11)

    S.anchor("Hst", (xd, Hst / 2, 0))
    S.anchor("hv", (xo, Hst * 0.5, 0), "pipes")
    S.anchor("H0", P(0, pump_head(0, v, mode)))
    S.anchor("Qop", P(q, 0))
    S.anchor("Hop", P(0, hh))
    S.anchor("eta_op", P(q, hmax * 0.9 * r["eta_op"]))


# ---------------------------------------------------------------- emme düzeni ve NPSH
def nq(S):
    v, r = S.v, S.r
    k = 40.0                                                  # mm / m
    zs = v["zs"] * k
    S.view = (-22.0, 14.0)
    T = 300.0
    S.add("tank", M.box(-T, -0.6 * T, -T / 2, 0, 0, T / 2), "light", keys=("zs",))
    S.add("tank_floor", M.box(-T - 6, -0.6 * T - 8, -T / 2 - 6, 6, -0.6 * T, T / 2 + 6), "dark")
    xp, R = 220.0, 50.0
    S.add("pump", _pump_unit(xp, zs, 0, R), "dark", keys=("nq",))
    S.add("suction", pipe_path([(-0.5 * T, -0.45 * T, 0), (-0.5 * T, zs, 0), (xp - 0.35 * R, zs, 0)], 16), "metal",
          keys=("hs",))
    S.add("discharge", pipe_path([(xp, zs + R, 0), (xp, zs + R + 260, 0)], 14), "metal")
    ars = [M.arrow((-T * f, 140, 0), (-T * f, 6, 0), 4, 20) for f in (0.2, 0.45, 0.7, 0.9)]
    S.add("patm", M.join(ars), "dark", keys=("NPSHa",))
    S.text((-T * 0.55, 165, 0), "p₀", None, size=11)
    xd = xp + 130
    if abs(zs) > 1:
        S.dim((xd, 0, 0), (xd, zs, 0), S.lab("zs"), "zs")
    S.line([(0, 0, T / 2), (xd + 10, 0, T / 2)], "zs", "ext")
    S.line([(xp + R, zs, 0), (xd + 10, zs, 0)], "zs", "ext")
    # NPSH sütunu (sağda, kutular)
    s = 380 / max(r["hp"], 1e-6)
    bx, bw = 560.0, 70.0
    top = -0.6 * T + r["hp"] * s
    base = -0.6 * T
    S.add("col_all", M.box(bx, base, -bw / 2, bx + bw, top, -bw / 2 + 4), "light")
    y = top
    for key, hgt in (("zs", v["zs"]), ("hs", v["hs"])):
        hh = hgt * s
        if hh > 0.5:
            S.add(f"col_{key}", M.box(bx, y - hh, -bw / 2, bx + bw, y, bw / 2), "metal", keys=(key,))
            y -= hh
    na = max(r["NPSHa"], 0) * s
    S.add("col_npsha", M.box(bx, base, -bw / 2, bx + bw, base + na, bw / 2), "dark", keys=("NPSHa",))
    yr = base + v["NPSHr"] * s
    S.line([(bx - 40, yr, bw / 2), (bx + bw + 60, yr, bw / 2)], "NPSHr", "thick")
    S.text((bx + bw + 100, yr, bw / 2), "NPSH_g", "NPSHr")
    S.text((bx + bw / 2, top + 30, 0), "(p₀ − p_v)/ρg")
    if abs(base + na - yr) > 2:
        S.dim((bx + bw + 30, yr, bw / 2), (bx + bw + 30, base + na, bw / 2), "Δ", "margin")
    S.text((bx + bw / 2, base - 40, bw / 2), S.val("state"), "margin", size=10)

    S.anchor("zs", (xd, zs / 2, 0))
    S.anchor("hs", (-0.5 * T, zs * 0.4 - 0.2 * T, 0), "suction")
    S.anchor("nq", (xp, zs + 0.6 * R, R * 0.4), "pump")
    S.anchor("NPSHa", (bx + bw, base + na * 0.5, bw / 2), "col_npsha")
    S.anchor("NPSHr", (bx + bw + 50, yr, bw / 2))
    S.anchor("margin", (bx + bw + 30, (yr + base + na) / 2, bw / 2))


# ---------------------------------------------------------------- Pelton
def pelton(S):
    v, r = S.v, S.r
    D = r["D"]
    R = D / 2
    dj = r["dj"]
    zb = int(max(12, min(30, r["zb"])))
    S.view = (-28.0, 14.0)
    rot = spin((0, 0, 0), (0, 0, 1), 1.0)                     # +Z çevresinde: altta +X yönünde (jet yönü)
    S.add("disc", M.cylinder((0, 0, -0.07 * R), (0, 0, 0.07 * R), 0.66 * R, 72), "metal", keys=("D",), motion=rot)
    S.add("shaft", M.cylinder((0, 0, -0.9 * R), (0, 0, 0.9 * R), 0.09 * R, 32), "dark", keys=("P",),
          explode=(0, 0, -0.6 * R), motion=rot)
    cups = []
    for k in range(zb):
        a = -math.pi / 2 + 2 * math.pi * k / zb
        er = np.array([math.cos(a), math.sin(a), 0.0])
        et = np.array([-math.sin(a), math.cos(a), 0.0])
        cpos = R * er
        for sz in (-1, 1):
            e = ellipsoid((0, 0, 0), 0.6 * dj, 0.9 * dj, 0.55 * dj, 10)
            Rm = np.stack([et, er, np.array([0, 0, 1.0])], axis=1)
            cups.append(M.Mesh(e.pos @ Rm.T.astype(np.float32)).moved(cpos + np.array([0, 0, sz * 0.5 * dj])))
        arm0 = 0.6 * R * er
        cups.append(M.cylinder(arm0, cpos - 0.5 * dj * er, 0.22 * dj, 12))
    S.add("buckets", M.join(cups), "metal", keys=("w2",), rel=("w1",), motion=rot)
    # nozul ve jet: altta, +X yönünde, kepçe dairesine teğet
    yj = -R
    xn = -1.2 * R
    S.add("nozzle", M.cone((xn - 0.5 * R, yj, 0), (xn, yj, 0), 1.6 * dj) + M.cylinder((xn - 1.1 * R, yj, 0), (xn - 0.5 * R, yj, 0), 1.6 * dj, 32),
          "dark", keys=("dj",), explode=(-0.5 * R, 0, 0))
    S.add("jet", M.cylinder((xn, yj, 0), (0, yj, 0), dj / 2, 32), "light", keys=("c1",))
    # hız vektörleri (altta, jetin önünde)
    zf = 2.2 * dj
    s = 0.5 * R / r["c1"]
    O = np.array([-0.6 * R, yj - 1.6 * dj, zf])
    ex = np.array([1.0, 0, 0])
    S.add("v_c1", M.arrow(O, O + s * r["c1"] * ex, 0.012 * R, 0.05 * R), "dark", keys=("c1",))
    O2 = O + np.array([0, -0.12 * R, 0])
    S.add("v_u", M.arrow(O2, O2 + s * r["u"] * ex, 0.012 * R, 0.05 * R), "dark", keys=("u",))
    S.add("v_w1", M.arrow(O2 + s * r["u"] * ex, O2 + s * r["c1"] * ex, 0.012 * R, 0.05 * R), "dark", keys=("w1",))
    S.text(O + s * r["c1"] * ex * 0.5 + np.array([0, 0.05 * R, 0]), "c₁", "c1", size=10)
    S.text(O2 + s * r["u"] * ex * 0.5 - np.array([0, 0.05 * R, 0]), "u", "u", size=10)
    S.text(O2 + s * (r["u"] + r["c1"]) * ex * 0.5 - np.array([0, 0.05 * R, 0]), "w₁", "w1", size=10)
    # çıkış üçgeni: kepçenin yanında (z yönünde dışarı)
    th = math.radians(180 - v["beta2"])
    Q = np.array([0.15 * R, yj, 2.6 * dj])
    U = Q + s * r["u"] * ex
    W = U + s * r["w2"] * np.array([-math.cos(th), 0, math.sin(th)])
    S.add("v_w2", M.arrow(U, W, 0.01 * R, 0.045 * R), "dark", keys=("w2",))
    S.add("v_c2", M.arrow(Q, W, 0.01 * R, 0.045 * R), "dark", keys=("c2",))
    S.line([Q, U], "u", "thick")
    S.text(W + np.array([0, 0.05 * R, 0]), "w₂ / c₂", "w2", size=9.5)
    S.dim((-R, R + 0.15 * R, 0.1 * R), (R, R + 0.15 * R, 0.1 * R), S.lab("D"), "D")
    S.line([(-1.35 * R, 0, 0), (1.35 * R, 0, 0)], None, "center")
    S.line([(0, -1.35 * R, 0), (0, 1.35 * R, 0)], None, "center")

    S.anchor("D", (0.5 * R, R + 0.15 * R, 0.1 * R))
    S.anchor("c1", (xn * 0.5, yj + dj / 2, 0), "jet")
    S.anchor("u", O2 + s * r["u"] * ex * 0.5)
    S.anchor("w1", O2 + s * (r["u"] + r["c1"]) * ex * 0.5)
    S.anchor("w2", (U + W) / 2)
    S.anchor("c2", (Q + W) / 2)
    S.anchor("dj", (xn - 0.7 * R, yj + 1.6 * dj, 0), "nozzle")
    S.anchor("P", (0, 0, 0.9 * R), "shaft")


TURBO_SCENES = {"pump_euler": euler, "pump_point": point, "pump_nq": nq, "pelton": pelton}
