"""Kayış, zincir ve krank-biyel 3B sahneleri. engine(): krank / biyel / piston, Oynat'ta gerçek kinematikle hareket eder
(Otto / Diesel sahnesi de kullanır)."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as PT
from .calc.mechanisms import kinematics
from .scene3d_turbo import board_box, revolve, spin

Z = np.array([0.0, 0, 1])


def _z_rot(ang):
    return M.axis_rot(Z, ang)


# ---------------------------------------------------------------- pistonlu mekanizma
def engine(S, R, L, D, th0, cyl_keys=(), piston_keys=(), rod_keys=(), crank_keys=(), head_h=None, cyl_kind="light"):
    """Krank merkezi başlangıçta, silindir ekseni +Y. θ ÜÖN'den saat yönünde (önden bakınca). Döndürür: noktalar sözlüğü."""
    yp = lambda th: R * math.cos(th) + math.sqrt(L * L - (R * math.sin(th)) ** 2)
    pin = lambda th: np.array([R * math.sin(th), R * math.cos(th), 0.0])
    pp = lambda th: np.array([0.0, yp(th), 0.0])
    ph = lambda th: math.atan2(yp(th) - R * math.cos(th), -R * math.sin(th))      # biyel doğrultusu (pim → piston)
    w = max(0.32 * D, 0.5 * R)                                 # krank kolu kalınlığı / genişliği
    # krank: iki kol + pim + muylu
    P0 = pin(th0)
    arm = []
    for zc in (-0.28 * D, 0.28 * D):
        arm.append(M.cylinder((0, 0, zc - 0.08 * D), (0, 0, zc + 0.08 * D), 0.62 * R + 0.2 * w, 40))
        arm.append(M.cylinder((P0[0], P0[1], zc - 0.08 * D), (P0[0], P0[1], zc + 0.08 * D), 0.35 * w + 2, 28))
        u = P0 / (np.linalg.norm(P0) or 1)
        n = np.array([-u[1], u[0], 0])
        q = [(-0.5 * R * u + 0.32 * w * n), (P0 + 0.32 * w * n), (P0 - 0.32 * w * n), (-0.5 * R * u - 0.32 * w * n)]
        arm.append(M.prism([(p[0], p[1]) for p in q], zc - 0.08 * D, zc + 0.08 * D))
    arm.append(M.cylinder((P0[0], P0[1], -0.36 * D), (P0[0], P0[1], 0.36 * D), 0.2 * w + 1.5, 24))
    arm.append(M.cylinder((0, 0, -0.75 * D), (0, 0, 0.75 * D), 0.24 * w + 2, 32))
    rot = spin((0, 0, 0), Z, -1.0)
    S.add("crank", M.join(arm), "metal", keys=crank_keys, motion=rot)
    # biyel
    Q0 = pp(th0)
    d = Q0 - P0
    rod = (M.cylinder(P0 + 0.1 * d, Q0 - 0.06 * d, 0.26 * w + 1.5, 20)
           + M.tube((P0[0], P0[1], -0.18 * D), (P0[0], P0[1], 0.18 * D), 0.38 * w + 3, 0.2 * w + 1.5, 32)
           + M.tube((Q0[0], Q0[1], -0.15 * D), (Q0[0], Q0[1], 0.15 * D), 0.2 * w + 3, 0.1 * D, 28))
    a0 = ph(th0)

    def rod_motion(phase):
        th = th0 + phase
        Rm = _z_rot(ph(th) - a0)
        return Rm, pin(th) - Rm @ P0

    S.add("rod", rod, "dark", keys=rod_keys, motion=rod_motion)
    # piston
    hp = 0.8 * D
    pis = (M.cylinder((0, Q0[1] - 0.3 * hp, 0), (0, Q0[1] + 0.7 * hp, 0), D / 2 * 0.985, 48)
           + M.cylinder((0, Q0[1] - 0.12 * D, 0.1 * D), (0, Q0[1] - 0.12 * D, -0.1 * D), 0.1 * D, 16))
    for k in range(3):
        y = Q0[1] + 0.5 * hp + 0.06 * hp * k
        pis = pis + M.tube((0, y, 0), (0, y + 0.025 * hp, 0), D / 2 * 0.995, D / 2 * 0.9, 48)

    def pis_motion(phase):
        return np.eye(3), np.array([0.0, yp(th0 + phase) - yp(th0), 0.0])

    S.add("piston", pis, "metal", keys=piston_keys, motion=pis_motion)
    # silindir (gömlek + kafa)
    ytop = R + L + 0.7 * hp + (head_h or 0.12 * D)
    ybot = L - R - 0.3 * hp - 0.1 * D
    S.add("cylinder", M.tube((0, ybot, 0), (0, ytop, 0), D / 2 + 0.12 * D, D / 2, 64), cyl_kind, keys=cyl_keys,
          explode=(1.4 * D, 0, 0))
    hh = 0.3 * D
    head = M.box(-D / 2 - 0.16 * D, ytop, -D / 2 - 0.16 * D, D / 2 + 0.16 * D, ytop + hh, D / 2 + 0.16 * D)
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = (sx * (D / 2 + 0.04 * D), sz * (D / 2 + 0.04 * D))
            head = head + M.hex_prism(c, 0.14 * D, ytop + hh, ytop + hh + 0.09 * D) \
                + M.cylinder((c[0], ytop + hh + 0.09 * D, c[1]), (c[0], ytop + hh + 0.14 * D, c[1]), 0.04 * D, 12)
    for xx in (-0.2 * D, 0.2 * D):                                          # supap yayı kapakları
        head = head + M.cylinder((xx, ytop + hh, 0), (xx, ytop + hh + 0.06 * D, 0), 0.11 * D, 24)
    head = head + M.hex_prism((0, 0.25 * D), 0.12 * D, ytop + hh, ytop + hh + 0.07 * D) \
        + M.cylinder((0, ytop + hh + 0.07 * D, 0.25 * D), (0, ytop + hh + 0.2 * D, 0.25 * D), 0.045 * D, 16)
    S.add("head", head, cyl_kind, keys=cyl_keys, explode=(0, 1.0 * D, 0))
    # silindir soğutma kanatçıkları
    fins = [PT.ring(D / 2 + 0.11 * D, D / 2 + 0.26 * D, y, y + 0.035 * D, 0.006 * D, 64).rotated(M.rot_x(-90))
            for y in np.arange(ybot + 0.25 * D, ytop - 0.08 * D, 0.13 * D)]
    if fins:
        S.add("fins", M.join(fins), cyl_kind, keys=cyl_keys, explode=(1.4 * D, 0, 0))
    # ana yataklar: krank muylusunu taşıyan iki ayak ve taban
    jr = 0.24 * w + 2
    yb = -R - 0.7 * D
    mb = []
    for zc in (-0.58 * D, 0.58 * D):
        mb += [PT.ring(jr, 2.0 * jr, zc - 0.07 * D, zc + 0.07 * D, 0.2 * jr, 40),
               M.box(-1.5 * jr, yb + 0.08 * D, zc - 0.07 * D, 1.5 * jr, -1.2 * jr, zc + 0.07 * D)]
    mb.append(M.box(-1.2 * R - 0.3 * D, yb, -0.75 * D, 1.2 * R + 0.3 * D, yb + 0.08 * D, 0.75 * D))
    S.add("mains", M.join(mb), cyl_kind, explode=(0, -0.8 * D, 0))
    return {"pin": P0, "pp": Q0, "ytdc": R + L + 0.7 * hp, "ybdc": L - R + 0.7 * hp, "ytop": ytop, "w": w, "hp": hp}


# ---------------------------------------------------------------- krank-biyel
def crank(S):
    v, r = S.v, S.r
    R, L, D = v["r"], v["l"], v["D"]
    th = math.radians(v["th"])
    S.view = (-28.0, 14.0)
    P = engine(S, R, L, D, th, cyl_keys=("H",), piston_keys=("s", "F", "Fi"), rod_keys=("Fr", "beta"), crank_keys=("T",))
    pin, pp, hp = P["pin"], P["pp"], P["hp"]
    yt = pp[1] + 0.7 * hp
    a = 0.05 * D + 1
    S.add("Fg", M.arrow((0, yt + 1.6 * D + 0.3 * D, 0), (0, yt + 0.32 * D, 0), a, 0.3 * D), "dark", keys=("Fg",),
          explode=(0, 1.0 * D, 0))
    S.text((0.12 * D, yt + 1.4 * D, 0), "F_g", "Fg", "Fg", 11)
    if abs(r["N"]) > 1e-6:
        sg = 1 if math.sin(th) >= 0 else -1
        S.add("N", M.arrow((sg * (D / 2 + 1.1 * D), pp[1], 0), (sg * (D / 2 + 0.2 * D), pp[1], 0), a, 0.25 * D), "dark",
              keys=("N",), explode=(sg * 1.4 * D, 0, 0))
        S.text((sg * (D / 2 + 0.9 * D), pp[1] + 0.2 * D, 0), "N", "N", "N", 11)
    d = (pin - pp) / np.linalg.norm(pin - pp)
    S.add("Fr_", M.arrow(pp + 0.25 * (pin - pp) + np.array([0, 0, 0.45 * D]), pp + 0.7 * (pin - pp) + np.array([0, 0, 0.45 * D]),
                         a * 0.8, 0.22 * D), "dark", keys=("Fr",))
    S.line([(0.85 * R * math.sin(t), 0.85 * R * math.cos(t), 0.8 * D) for t in np.linspace(th - 0.9, th + 0.5, 24)], "T", "thick")
    S.text((1.15 * R * math.sin(th + 0.6), 1.15 * R * math.cos(th + 0.6), 0.8 * D), "M_d", "T", size=10)
    S.line([(0, -R - 0.4 * D, 0), (0, P["ytop"] + 0.6 * D, 0)], None, "center")
    xd = -D / 2 - 0.5 * D
    S.dim((xd, P["ytdc"], 0), (xd, P["ybdc"], 0), f"H = {S.val('H')}", "H")
    # s / v / a – θ levhası
    w = r["w"]
    bx0, by0, bw, bh, bz = D * 1.6, -R, 2.2 * (L + R), (L + 2 * R) * 1.1, -D
    S.add("board", board_box(bx0, by0, bx0 + bw, by0 + bh, bz), "light")
    zl = bz + 0.5
    ks = [kinematics(math.radians(k * 3), R, L, w) for k in range(121)]
    mx = [2 * R, max(abs(k[1]) for k in ks) or 1, max(abs(k[2]) for k in ks) or 1]
    ox, oy, W, Hh = bx0 + 0.08 * bw, by0 + bh / 2, 0.84 * bw, 0.4 * bh
    Pt = lambda deg, y: (ox + W * deg / 360, oy + Hh * y, zl)
    S.line([Pt(0, 0), Pt(360, 0)], None, "thin")
    S.line([Pt(0, -1.05), Pt(0, 1.05)], None, "thin")
    S.text(Pt(372, 0), "θ")
    for idx, key, st, lab in ((0, "s", "thick", "s"), (1, "vp", "dash", "v"), (2, "ap", "curve", "a")):
        S.line([Pt(k * 3, ks[k][idx] / mx[idx]) for k in range(121)], key, st)
        S.text(Pt(18 + 30 * idx, ks[6 + 10 * idx][idx] / mx[idx] + 0.15), lab, key)
    sv, vv, av = kinematics(th, R, L, w)
    deg = v["th"] % 360
    S.line([Pt(deg, -1.05), Pt(deg, 1.05)], "beta", "dash")
    S.text((bx0 + bw / 2, by0 - 0.06 * bh, zl), f"λ = {S.val('lam')}  ·  v_m = {S.val('vm')}", "lam", size=10)

    S.anchor("s", (0, (P["ytdc"] + pp[1] + 0.7 * hp) / 2, D / 2), "piston")
    S.anchor("H", (xd, (P["ytdc"] + P["ybdc"]) / 2, 0))
    S.anchor("vp", Pt(deg, vv / mx[1]))
    S.anchor("ap", Pt(deg, av / mx[2]))
    S.anchor("beta", tuple(pp + 0.15 * (pin - pp)), "rod")
    S.anchor("Fg", (0, yt + 0.9 * D, 0), "Fg")
    S.anchor("Fi", (D / 2, pp[1] + 0.3 * hp, 0), "piston")
    S.anchor("F", (-D / 2, pp[1] + 0.3 * hp, 0), "piston")
    S.anchor("Fr", tuple(pp + 0.5 * (pin - pp) + np.array([0, 0, 0.45 * D])))
    S.anchor("N", ((1 if math.sin(th) >= 0 else -1) * (D / 2 + 0.6 * D), pp[1], 0), "N" if abs(r["N"]) > 1e-6 else "piston")
    S.anchor("T", (0.85 * R * math.sin(th - 0.4), 0.85 * R * math.cos(th - 0.4), 0.8 * D))
    S.anchor("lam", (bx0 + bw * 0.3, by0 - 0.06 * bh, zl))


# ---------------------------------------------------------------- kayış
def belt_path(c1, r1, c2, r2, n_arc=48):
    a = c2[0] - c1[0]
    g = math.asin((r2 - r1) / a)
    t_top, t_bot = math.pi / 2 + g, -math.pi / 2 - g          # teğet noktalarının normal açıları (iki kasnakta aynı)
    u_top, u_bot = t_top, t_bot + 2 * math.pi
    pts = []
    # büyük kasnak: üst teğetten saat yönünde (sağdan) alta: açı u_top → u_bot − 2π
    for k in range(n_arc + 1):
        t = u_top + ((u_bot - 2 * math.pi) - u_top) * k / n_arc
        pts.append((c2[0] + r2 * math.cos(t), c2[1] + r2 * math.sin(t), 0.0))
    # küçük kasnak: alt teğetten soldan dolanarak üste
    tb = t_bot + 2 * math.pi
    for k in range(n_arc + 1):
        t = tb + (t_top - tb) * k / n_arc
        pts.append((c1[0] + r1 * math.cos(t), c1[1] + r1 * math.sin(t), 0.0))
    pts.append(pts[0])
    return pts, g


def _resample(path, n):
    P = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    t = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T, s[-1]


def _pulley(r, width, grooves, V, alpha, seg=72):
    """Z eksenli kasnak (revolve profili): V kanallı ya da düz bombeli."""
    hw = width / 2
    if V:
        depth = min(0.12 * r, 0.6 * width / max(grooves, 1))
        pitch = width / grooves
        prof = [(0.25 * r, -hw), (r, -hw)]
        for k in range(grooves):
            z0 = -hw + pitch * k
            zc = z0 + pitch / 2
            tw = depth * math.tan(math.radians(alpha / 2))
            prof += [(r, zc - tw - 0.1 * pitch), (r - depth, zc - 0.15 * pitch), (r - depth, zc + 0.15 * pitch),
                     (r, zc + tw + 0.1 * pitch)]
        prof += [(r, hw), (0.25 * r, hw), (0.25 * r, -hw)]
    else:
        prof = [(0.25 * r, -hw), (r * 0.99, -hw), (r, 0), (r * 0.99, hw), (0.25 * r, hw), (0.25 * r, -hw)]
    rim = revolve(prof, seg)
    hub = M.tube((0, 0, -hw * 1.3), (0, 0, hw * 1.3), 0.32 * r, 0.12 * r, 40)
    return rim + hub


def _supports(S, x2, rs1, rs2, zs, w, yF, Dm):
    """Tahrik düzeni: 1. mil arkadaki ayaklı motordan (z < zs), 2. mil iki yataklı sehpadan; zemin yF."""
    Lm = 1.15 * Dm
    mot = PT.motor(Dm, Lm, (0, 0, zs - 1.22 * Lm + 0.04 * Lm), (0, 0, 1), shaft_d=2 * rs1)
    mot = mot + M.box(-0.7 * Dm / 2, yF, zs - 1.12 * Lm, 0.7 * Dm / 2, -1.18 * Dm / 2, zs - 0.2 * Lm)
    S.add("motor", mot, "dark", explode=(0, 0, -0.6 * Lm))
    ped = []
    for zc in (zs - 0.1 * w, zs - 0.9 * w):
        rings, balls = PT.bearing(2 * rs2, 3.4 * rs2, 0.6 * rs2 + 2, (x2, 0, zc), (0, 0, 1), seg=40)
        ped += [rings, balls,
                PT.ring(1.7 * rs2, 2.4 * rs2 + 2, zc - 0.3 * rs2 - 1, zc + 0.3 * rs2 + 1, 0.2 * rs2, 40).moved((x2, 0, 0)),
                M.box(x2 - 0.9 * rs2 - 1, yF + 0.04 * Dm, zc - 0.3 * rs2 - 1, x2 + 0.9 * rs2 + 1, -2.1 * rs2,
                      zc + 0.3 * rs2 + 1)]
    ped.append(M.box(x2 - 2.4 * rs2 - 4, yF, zs - 0.9 * w - 0.8 * rs2, x2 + 2.4 * rs2 + 4, yF + 0.04 * Dm,
                     zs - 0.1 * w + 0.8 * rs2))
    S.add("pedestal", M.join(ped), "light", explode=(0, 0, -0.6 * w))


def belt(S):
    v, r = S.v, S.r
    V = round(v["type"]) == 2
    d1, d2, a = v["d1"], r["d2"], v["a"]
    r1, r2 = d1 / 2, d2 / 2
    z = int(r["z"]) if V else 1
    S.view = (-22.0, 18.0)
    pitch = 0.11 * d1 if V else 0
    width = max(z * max(pitch, 14), 0.3 * d1) if V else 0.35 * d1
    c1, c2 = (0.0, 0.0), (a, 0.0)
    rot1 = spin((0, 0, 0), Z, 1.0)
    rot2 = spin((a, 0, 0), Z, 1.0 / v["i"])
    S.add("pulley1", _pulley(r1, width, z, V, v["alpha"]), "metal", rel=("v",), motion=rot1)
    S.add("pulley2", _pulley(r2, width, z, V, v["alpha"]).moved((a, 0, 0)), "metal", keys=("d2",), motion=rot2)
    for c, rr in ((c1, r1), (c2, r2)):
        zz0 = -width if c is c1 else -2.2 * width
        S.add("shaft", M.cylinder((c[0], 0, zz0), (c[0], 0, width * 1.6), 0.1 * rr + 3, 24)
              + M.box(c[0] - 0.035 * rr - 1, 0.1 * rr + 2, -width / 2, c[0] + 0.035 * rr + 1, 0.13 * rr + 4, width / 2),
              "dark", motion=rot1 if c is c1 else rot2)
    _supports(S, a, 0.1 * r1 + 3, 0.1 * r2 + 3, -width, 1.2 * width, -max(r1, r2) - 0.25 * d1,
              min(1.0 * d1, 0.4 * a))
    path, g = belt_path(c1, r1 + (0.0 if V else 0.02 * d1), c2, r2 + (0.0 if V else 0.02 * d1), 60)
    loop, Ltot = _resample(path, 400)
    rb = 0.045 * d1 if V else 0.02 * d1
    if V:
        body = M.join([M.sweep(loop + np.array([0, 0, -width / 2 + width * (k + 0.5) / z]), rb, 10) for k in range(z)])
    else:
        body = _flat_belt(loop, width * 0.8, rb)
    S.add("belt", body, "dark", keys=("L", "z"), rel=("v",),
          explode=(0, 0, 0.9 * width + 20))
    # kuvvetler ve mil yükü
    tA = np.array([r1 * math.cos(math.pi / 2 + g), r1 * math.sin(math.pi / 2 + g), width])
    tB = np.array([a + r2 * math.cos(math.pi / 2 + g), r2 * math.sin(math.pi / 2 + g), width])
    m = (tA + tB) / 2
    u = (tA - tB) / np.linalg.norm(tA - tB)
    ar = 0.02 * d1 + 1
    S.add("F1", M.arrow(m - 0.12 * a * u + np.array([0, 0.12 * d1, 0]), m + 0.16 * a * u + np.array([0, 0.12 * d1, 0]), ar,
                        0.1 * d1), "dark", keys=("F1",))
    S.text(m + np.array([0, 0.3 * d1, 0]), "F₁", "F1", "F1", 11)
    bA, bB = tA * np.array([1, -1, 1]), tB * np.array([1, -1, 1])
    mb = (bA + bB) / 2
    S.add("F2", M.arrow(mb + 0.1 * a * u - np.array([0, 0.12 * d1, 0]), mb - 0.06 * a * u - np.array([0, 0.12 * d1, 0]),
                        ar * 0.8, 0.08 * d1), "dark", keys=("F2",))
    S.text(mb - np.array([0, 0.3 * d1, 0]), "F₂", "F2", "F2", 11)
    S.add("Fw", M.arrow((0, 0, 1.75 * width), (min(0.4 * a, 1.2 * d1), 0, 1.75 * width), ar * 1.2, 0.12 * d1), "dark",
          keys=("Fw",))
    S.text((min(0.2 * a, 0.6 * d1), 0.12 * d1, 1.75 * width), "F_m", "Fw", "Fw", 11)
    S.line([(r1 + 0.18 * d1) * np.array([math.cos(t), math.sin(t), 0]) + np.array([0, 0, width * 0.6])
            for t in np.linspace(math.pi / 2 + g, 3 * math.pi / 2 - g, 40)], "beta1", "thick")
    S.text((-r1 - 0.32 * d1, 0, width * 0.6), "β₁", "beta1", size=11)
    S.dim((0, -r2 - 0.25 * d1, 0), (a, -r2 - 0.25 * d1, 0), f"a = {S.val('a')}")
    S.line([(-r1 - 0.2 * d1, 0, 0), (a + r2 + 0.2 * d1, 0, 0)], None, "center")
    S.text((a / 2, -r2 - 0.5 * d1, 0), S.val("state"), "fb", size=10)

    S.anchor("d2", (a + 0.7 * r2, 0.7 * r2, width / 2), "pulley2")
    S.anchor("beta1", (-r1 - 0.18 * d1, 0, width * 0.6))
    S.anchor("L", tuple(mb), "belt")
    S.anchor("F1", tuple(m + np.array([0, 0.12 * d1, 0])), "F1")
    S.anchor("F2", tuple(mb - np.array([0, 0.12 * d1, 0])), "F2")
    S.anchor("Fw", (min(0.2 * a, 0.6 * d1), 0, 1.75 * width), "Fw")
    S.anchor("Ft", tuple(tB), "belt")
    S.anchor("v", tuple(tA), "belt")
    S.anchor("z", (a + r2, 0, -width / 2), "belt")
    S.anchor("mu_", (0.0, r1, width / 2), "pulley1")
    S.anchor("fb", (a / 2, -r2 - 0.5 * d1, 0))


def _flat_belt(loop, width, t):
    """Düz kayış: yol boyunca dikdörtgen kesitli şerit (Z genişliğinde)."""
    P = np.asarray(loop, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.cross(T, Z)                                         # dışa doğru (kasnak yüzeyine dik)
    hw = width / 2
    q = lambda off, zz: P + off * N + np.array([0, 0, zz])
    rings = [q(0, -hw), q(t, -hw), q(t, hw), q(0, hw)]
    tri = []
    for i in range(4):
        A, B = rings[i], rings[(i + 1) % 4]
        for k in range(len(P) - 1):
            tri += [A[k], B[k], B[k + 1], A[k], B[k + 1], A[k + 1]]
    return M.Mesh(np.array(tri))


# ---------------------------------------------------------------- zincir
def chain(S):
    v, r = S.v, S.r
    p, z1, z2 = r["p"], round(v["z1"]), r["z2"]
    d1, d2, a = r["d1"], r["d2"], r["a"]
    r1, r2 = d1 / 2, d2 / 2
    S.view = (-22.0, 18.0)
    b = 0.6 * p                                                # dişli genişliği
    m = p / math.pi
    rot1 = spin((0, 0, 0), Z, 1.0)
    rot2 = spin((a, 0, 0), Z, z1 / z2)
    g1 = M.ring_extrude(M.gear_profile(z1, m, 20), 0.12 * d1 + 4, -b / 2, b / 2)
    g2 = M.ring_extrude(M.gear_profile(z2, m, 20), 0.08 * d2 + 4, -b / 2, b / 2).moved((a, 0, 0))
    S.add("sprocket1", g1 + M.tube((0, 0, -b), (0, 0, b), 0.25 * d1 + 4, 0.12 * d1 + 4, 40), "metal", keys=("d1",),
          motion=rot1)
    S.add("sprocket2", g2 + M.tube((a, 0, -b), (a, 0, b), 0.18 * d2 + 4, 0.08 * d2 + 4, 48), "metal", keys=("d2",),
          motion=rot2)
    rs1, rs2 = 0.12 * d1 + 4, 0.08 * d2 + 4
    S.add("shafts", M.cylinder((0, 0, -2 * b), (0, 0, 1.6 * b), rs1, 24)
          + M.cylinder((a, 0, -5 * b - 1.6 * rs2), (a, 0, 1.6 * b), rs2, 24), "dark")
    _supports(S, a, rs1, rs2, -2 * b, 3 * b + 1.6 * rs2, -max(r1, r2) - 0.25 * max(d1, 6 * p),
              min(max(1.4 * d1, 8 * p), 0.45 * a))
    path, g = belt_path((0.0, 0.0), r1, (a, 0.0), r2, 80)
    X = int(r["X"])
    P = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    t = np.linspace(0, s[-1], X + 1)[:-1]
    C = np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T
    rollers, plates = [], []
    rr = 0.31 * p
    for k in range(X):
        c0, c1_ = C[k], C[(k + 1) % X]
        rollers.append(M.cylinder((c0[0], c0[1], -0.42 * p), (c0[0], c0[1], 0.42 * p), rr, 10))
        for zc in (-0.48 * p, 0.48 * p) if k % 2 == 0 else (-0.6 * p, 0.6 * p):
            plates.append(M.cylinder((c0[0], c0[1], zc), (c1_[0], c1_[1], zc), 0.3 * p, 8))
    S.add("rollers", M.join(rollers), "light", keys=("X",), rel=("pr",), explode=(0, 0, 1.4 * p))
    S.add("plates", M.join(plates), "dark", keys=("X",), rel=("S",), explode=(0, 0, 2.6 * p))
    tA = np.array([r1 * math.cos(math.pi / 2 + g), r1 * math.sin(math.pi / 2 + g), 0])
    tB = np.array([a + r2 * math.cos(math.pi / 2 + g), r2 * math.sin(math.pi / 2 + g), 0])
    mt = (tA + tB) / 2
    u = (tA - tB) / np.linalg.norm(tA - tB)
    S.add("Ft", M.arrow(mt - 0.12 * a * u + np.array([0, 2.2 * p, 0]), mt + 0.12 * a * u + np.array([0, 2.2 * p, 0]),
                        0.12 * p + 0.5, 0.9 * p), "dark", keys=("Ft",))
    S.text(mt + np.array([0, 3.6 * p, 0]), "F_t", "Ft", "Ft", 11)
    S.dim((0, -r2 - 3 * p, 0), (a, -r2 - 3 * p, 0), f"a = {S.val('a')}", "a")
    S.line([(-r1 - 2 * p, 0, 0), (a + r2 + 2 * p, 0, 0)], None, "center")
    S.line([(r1 * math.cos(q), r1 * math.sin(q), b / 2 + 1) for q in np.linspace(0, 2 * math.pi, 64)], "d1", "dash")
    S.line([(a + r2 * math.cos(q), r2 * math.sin(q), b / 2 + 1) for q in np.linspace(0, 2 * math.pi, 96)], "d2", "dash")
    S.text((a / 2, -r2 - 6 * p, 0), f"{S.val('code')}  ·  X = {S.val('X')}  ·  S = {S.val('S')}", "S", size=10)

    S.anchor("d1", (0.7 * r1, -0.7 * r1, b / 2), "sprocket1")
    S.anchor("d2", (a + 0.7 * r2, 0.7 * r2, b / 2), "sprocket2")
    S.anchor("a", (a / 2, -r2 - 3 * p, 0))
    S.anchor("X", tuple(C[X // 2 + X // 8]), "rollers")
    S.anchor("v", tuple(tA), "rollers")
    S.anchor("Ft", tuple(mt + np.array([0, 2.2 * p, 0])), "Ft")
    S.anchor("S", tuple(C[X // 8]), "plates")
    S.anchor("dv", (r1 * math.cos(math.pi / z1), r1 * math.sin(math.pi / z1), b / 2), "sprocket1")
    S.anchor("pr", tuple(C[X // 3]), "rollers")


DRIVE_SCENES = {"belt": belt, "chain": chain, "crank_slider": crank}
