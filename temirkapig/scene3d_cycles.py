"""Termodinamik çevrimlerin 3B sahneleri: buharlı güç santrali (kazan, türbin + jeneratör, yoğuşturucu, pompa) ve T–s levhası;
tek silindirli motor (Oynat'ta çalışır) ve p–v levhası; gaz türbini (kompresör, yanma odası, türbin dönen rotor) ve T–s levhası."""
import math

import numpy as np

from . import mesh as M
from .calc import steam
from .diagrams_cycles import dome
from .scene3d_drives import engine
from .scene3d_turbo import board_box, pipe_path, revolve, spin

K0 = 273.15
X = np.array([1.0, 0, 0])


def _x(m):
    """Z ekseni çevresinde kurulmuş modeli X eksenine çevirir."""
    return m.rotated(M.rot_y(90))


def _frustum(x0, x1, r0, r1, seg=48):
    return _x(revolve([(0, 0), (r0, 0), (r1, x1 - x0), (0, x1 - x0)], seg)).moved((x0, 0, 0))


def _board(S, x0, y0, w, h, z=0.0):
    S.add("board", board_box(x0, y0, x0 + w, y0 + h, z), "light")
    return z + 0.5


# ---------------------------------------------------------------- Rankine
def rankine(S):
    v, r = S.v, S.r
    S.view = (-24.0, 16.0)
    # kazan
    S.add("boiler", M.box(0, 0, -160, 320, 620, 160), "light", keys=("qin", "Tb"), explode=(0, 0, -260))
    S.add("drum", M.cylinder((160, 660, -190), (160, 660, 190), 70, 40), "metal", keys=("Tb",), explode=(0, 120, -260))
    for k in range(5):
        S.line([(30, 120 + 90 * k, 162), (290, 120 + 90 * k, 162)], "Tb", "thin")
    S.add("burner", M.arrow((160, -180, 0), (160, -10, 0), 14, 50), "dark", keys=("qin",))
    S.text((200, -120, 0), "q_g", "qin", "burner", 11)
    # türbin + jeneratör (ortak mil X ekseni)
    rot = spin((0, 520, 0), X, 1.0)
    tur = _frustum(560, 860, 80, 170).moved((0, 520, 0))
    S.add("turbine", tur, "metal", keys=("wt",), rel=("h3", "h4"), motion=rot, explode=(0, 0, 220))
    S.add("rotor", M.cylinder((500, 520, 0), (1040, 520, 0), 22, 24), "dark", keys=("wt",), motion=rot, explode=(0, 0, 220))
    S.add("generator", M.cylinder((920, 520, 0), (1120, 520, 0), 120, 48), "light", rel=("wt",), explode=(0, 0, 220))
    # yoğuşturucu
    S.add("condenser", M.box(560, 0, -150, 900, 240, 150), "light", keys=("Qout",), explode=(0, -160, 0))
    for k in range(4):
        S.add(f"tube{k}", M.cylinder((540, 50 + 45 * k, 60), (920, 50 + 45 * k, 60), 9, 12), "dark", keys=("Qout",),
              explode=(0, -160, 0))
    # pompa
    S.add("pump", M.cylinder((380, 70, -70), (380, 70, 70), 60, 40) + M.cylinder((380, 70, 70), (380, 70, 170), 40, 32),
          "metal", keys=("wp",), explode=(0, 0, 160))
    # borular (buhar / su)
    rp = 18
    S.add("pipe3", pipe_path([(320, 560, 0), (420, 560, 0), (420, 640, 0), (600, 640, 0), (600, 600, 0)], rp), "dark",
          keys=("h3",))
    S.add("pipe4", pipe_path([(800, 400, 0), (800, 240, 0)], rp * 1.6), "dark", keys=("h4", "x4"))
    S.add("pipe1", pipe_path([(560, 60, 0), (440, 60, 0)], rp * 0.8), "dark", keys=("h1",))
    S.add("pipe2", pipe_path([(320, 70, 0), (240, 70, 0), (240, 0, 0)], rp * 0.8), "dark", keys=("h2",))
    for n, pt, key in ((3, (420, 680, 0), "h3"), (4, (850, 320, 0), "h4"), (1, (500, 100, 0), "h1"), (2, (280, 110, 0), "h2")):
        S.text(pt, str(n), key, size=12)
    # T–s levhası (yukarıda arkada)
    bx0, by0, bw, bh = 0.0, 820.0, 1120.0, 560.0
    zl = _board(S, bx0, by0, bw, bh, -200)
    Tmax = max(v["T3"] * 1.12, 420)
    ox, oy, W, H = bx0 + 0.08 * bw, by0 + 0.1 * bh, 0.84 * bw, 0.8 * bh
    P = lambda s, T: (ox + W * s / 9.5, oy + H * T / Tmax, zl)
    S.line([P(0, 0), P(9.5, 0)], None, "thin")
    S.line([P(0, 0), P(0, Tmax)], None, "thin")
    S.text(P(9.9, 0), "s")
    S.text(P(0, Tmax * 1.05), "T")
    S.line([P(s, T) for s, T in dome()], None, "dash")
    pb = v["pb"] / 10
    T2k, Tbk = r["T2"] + K0, r["Tb"] + K0
    hot = [(r["s2"], r["T2"])]
    hot += [(steam.region1(pb, T)[1], T - K0) for T in np.linspace(T2k, Tbk - 0.05, 16)[1:]]
    hot += [(steam.region2(pb, T)[1], T - K0) for T in np.linspace(Tbk + 0.05, v["T3"] + K0, 16)]
    S.line([P(s, T) for s, T in hot], "qin", "thick")
    S.line([P(r["s3"], v["T3"]), P(r["s4"], r["T4"])], "wt", "thick")
    S.line([P(r["s4"], r["T4"]), P(r["s1"], r["T1"])], "Qout", "thick")
    S.line([P(r["s1"], r["T1"]), P(r["s2"], r["T2"])], "wp", "thick")
    for n, s, T in ((1, r["s1"], r["T1"]), (2, r["s2"], r["T2"] + 18), (3, r["s3"], v["T3"]), (4, r["s4"], r["T4"])):
        S.text(P(s + 0.25, T + 12), str(n), size=10)
    S.text((bx0 + bw / 2, by0 - 40, zl), f"η = {S.val('eta')}  ·  x₄ = {S.val('x4')}", "eta", size=10)

    S.anchor("h3", (420, 640, 0), "pipe3")
    S.anchor("h4", (800, 320, 0), "pipe4")
    S.anchor("x4", P(r["s4"], r["T4"]))
    S.anchor("h1", (500, 60, 0), "pipe1")
    S.anchor("h2", (240, 40, 0), "pipe2")
    S.anchor("Tb", (160, 660, 190), "drum")
    S.anchor("wp", (380, 70, 70), "pump")
    S.anchor("wt", (710, 650, 0), "turbine")
    S.anchor("qin", (160, -90, 0), "burner")
    S.anchor("Qout", (730, 240, 0), "condenser")
    S.anchor("eta", (bx0 + bw * 0.3, by0 - 40, zl))


# ---------------------------------------------------------------- Otto / Diesel
def otto(S):
    v, r = S.v, S.r
    k = v["k"]
    otto_ = round(v["mode"]) == 1
    D, R = 90.0, 45.0
    L = 3.2 * R
    S.view = (-30.0, 14.0)
    hc = 2 * R / (v["r"] - 1)                                  # yanma odası yüksekliği (ε'dan)
    P = engine(S, R, L, D, 0.0, cyl_keys=("p2",), piston_keys=("T2", "wnet"), rod_keys=("mep",), crank_keys=("wnet",),
               head_h=hc)
    yt = P["ytop"]
    S.add("plug", M.cylinder((0, yt + 0.3 * D, 0), (0, yt + 0.55 * D, 0), 0.07 * D, 16)
          + M.cylinder((0, yt + 0.55 * D, 0), (0, yt + 0.75 * D, 0), 0.11 * D, 6), "dark", keys=("T3", "rc"),
          explode=(0, 1.5 * D, 0))
    S.text((0.2 * D, yt + 0.85 * D, 0), "buji" if otto_ else "enjektör", None, "plug", 9)
    S.line([(0, -R - 0.5 * D, 0), (0, yt + 0.9 * D, 0)], None, "center")
    # p–v levhası
    bx0, by0, bw, bh = 1.3 * D, -R, 4.2 * D, 1.15 * (yt + 0.8 * D + R)
    zl = _board(S, bx0, by0, bw, bh, -D)
    v1, v2, v3 = r["v1"], r["v2"], r["v3"]
    p1, p2, p3, p4 = v["p1"], r["p2"], r["p3"], r["p4"]
    ox, oy, W, H = bx0 + 0.1 * bw, by0 + 0.08 * bh, 0.82 * bw, 0.82 * bh
    Q = lambda vv, p: (ox + W * vv / (v1 * 1.05), oy + H * p / (p3 * 1.05), zl)
    S.line([Q(0, 0), Q(v1 * 1.05, 0)], None, "thin")
    S.line([Q(0, 0), Q(0, p3 * 1.05)], None, "thin")
    S.text(Q(v1 * 1.1, 0), "v")
    S.text(Q(0, p3 * 1.1), "p")
    S.line([Q(vv, p1 * (v1 / vv) ** k) for vv in np.linspace(v1, v2, 50)], "p2", "thick")
    S.line([Q(v2, p2), Q(v3, p3)], "T3", "thick")
    S.line([Q(vv, p3 * (v3 / vv) ** k) for vv in np.linspace(v3, v1, 50)], "p4", "thick")
    S.line([Q(v1, p4), Q(v1, p1)], "T4", "thick")
    S.line([Q(v2, r["mep"]), Q(v1, r["mep"])], "mep", "dash")
    for n, vv, p in ((1, v1, p1), (2, v2, p2), (3, v3, p3), (4, v1, p4)):
        S.text(Q(vv + 0.04 * v1, p + 0.03 * p3), str(n), size=10)
    S.text((bx0 + bw / 2, by0 - 0.06 * bh, zl), f"{S.val('mode')}  ·  η = {S.val('eta')}", "eta", size=10)

    vm = v3 + 0.4 * (v1 - v3)
    S.anchor("p2", Q(v2, p2))
    S.anchor("T2", (0, P["pp"][1] + 0.5 * P["hp"], D / 2), "piston")
    S.anchor("p3", Q(v3, p3))
    S.anchor("T3", (0, yt + 0.6 * D, 0), "plug")
    S.anchor("rc", Q((v2 + v3) / 2, p3))
    S.anchor("p4", Q(v1, p4))
    S.anchor("T4", Q(vm, p3 * (v3 / vm) ** k))
    S.anchor("wnet", Q((v1 + v2) / 2, p1 * 2.5))
    S.anchor("mep", Q(0.8 * v1, r["mep"]))
    S.anchor("eta", (bx0 + bw * 0.25, by0 - 0.06 * bh, zl))


# ---------------------------------------------------------------- Brayton
def brayton(S):
    v, r = S.v, S.r
    S.view = (-28.0, 16.0)
    rot = spin((0, 0, 0), X, 1.0)
    # kompresör: daralan kanal, kademeli kanat diskleri
    comp = _frustum(0, 420, 170, 95)
    blades = []
    for k in range(7):
        x = 30 + 55 * k
        rr = 165 - (75 / 420) * x
        blades.append(_x(M.ring_extrude(M.gear_profile(24, 2 * rr / 24 * 0.92, 20), 30, -6, 6)).moved((x, 0, 0)))
    S.add("compressor", M.join(blades) + M.cylinder((0, 0, 0), (420, 0, 0), 50, 32), "metal", keys=("wc",), rel=("T2",),
          motion=rot)
    S.add("casing_c", _x(revolve([(170, 0), (180, 0), (105, 420), (95, 420), (170, 0)], 64)), "light", keys=("wc",),
          explode=(0, 300, 0))
    # yanma odası: eksen çevresinde 8 kutu
    cans = []
    for k in range(8):
        a = 2 * math.pi * k / 8
        cans.append(M.cylinder((440, 150 * math.cos(a), 150 * math.sin(a)), (640, 150 * math.cos(a), 150 * math.sin(a)), 42, 24))
    S.add("combustor", M.join(cans), "dark", keys=("qin",), rel=("T5",), explode=(0, 0, 0))
    # türbin: genişleyen kanal
    tblades = []
    for k in range(4):
        x = 690 + 60 * k
        rr = 110 + 0.35 * (x - 680)
        tblades.append(_x(M.ring_extrude(M.gear_profile(30, 2 * rr / 30 * 0.92, 20), 40, -8, 8)).moved((x, 0, 0)))
    S.add("turbine", M.join(tblades) + M.cylinder((660, 0, 0), (900, 0, 0), 60, 32), "metal", keys=("wt",), rel=("T4",),
          motion=rot)
    S.add("casing_t", _x(revolve([(115, 0), (125, 0), (205, 240), (195, 240), (115, 0)], 64)).moved((660, 0, 0)), "light",
          keys=("wt",), explode=(0, 300, 0))
    S.add("shaft", M.cylinder((-200, 0, 0), (1100, 0, 0), 26, 24), "dark", keys=("wnet",), motion=rot)
    S.add("generator", M.cylinder((-420, 0, 0), (-220, 0, 0), 140, 48), "light", keys=("wnet",), explode=(-200, 0, 0))
    S.add("inlet", M.arrow((-140, 260, 0), (40, 200, 0), 12, 50), "dark", explode=(0, 300, 0))
    S.add("exhaust", M.arrow((900, 0, 0), (1180, 0, 0), 30, 90), "dark", keys=("T4",))
    S.text((1060, 70, 0), "4", "T4", "exhaust", 12)
    S.text((-120, 300, 0), "1", None, "inlet", 12)
    S.text((420, 230, 0), "2", "T2", size=12)
    S.text((650, 260, 0), "3", None, size=12)
    S.line([(-460, 0, 0), (1220, 0, 0)], None, "center")
    # T–s levhası (üstte arkada)
    cp, k = v["cp"], v["k"]
    Rg = cp - cp / k
    T1, T2, T3, T4 = v["T1"] + K0, r["T2"] + K0, v["T3"] + K0, r["T4"] + K0
    bx0, by0, bw, bh = -200.0, 380.0, 1200.0, 620.0
    zl = _board(S, bx0, by0, bw, bh, -260)
    Tmax = T3 * 1.1
    smax = r["s4"] * 1.15 + 0.1
    ox, oy, W, H = bx0 + 0.08 * bw, by0 + 0.1 * bh, 0.84 * bw, 0.8 * bh
    P = lambda s, T: (ox + W * (s + 0.1) / (smax + 0.1), oy + H * T / Tmax, zl)
    s_ = lambda T, p: cp * math.log(T / T1) - Rg * math.log(p)
    S.line([P(-0.1, 0), P(smax, 0)], None, "thin")
    S.line([P(-0.1, 0), P(-0.1, Tmax)], None, "thin")
    S.text(P(smax * 1.05, 0), "s")
    S.text(P(-0.1, Tmax * 1.05), "T")
    S.line([P(0, T1), P(r["s2"], T2)], "wc", "thick")
    S.line([P(s_(T, v["rp"]), T) for T in np.linspace(T2, T3, 30)], "qin", "thick")
    S.line([P(r["s3"], T3), P(r["s4"], T4)], "wt", "thick")
    S.line([P(s_(T, 1.0), T) for T in np.linspace(T4, T1, 30)], None, "thick")
    for n, s, T in ((1, 0, T1), (2, r["s2"], T2), (3, r["s3"], T3), (4, r["s4"], T4)):
        S.text(P(s + 0.04 * smax, T + 0.03 * Tmax), str(n), size=10)
    if r["regen"]:
        T5 = r["T5"] + K0
        S.text(P(s_(T5, v["rp"]) - 0.06 * smax, T5), "5", "T5", size=10)
    S.text((bx0 + bw / 2, by0 - 40, zl), f"η = {S.val('eta')}  ·  r_gi = {S.val('bwr')}", "eta", size=10)

    S.anchor("T2", P(r["s2"], T2))
    S.anchor("T4", P(r["s4"], T4))
    S.anchor("T5", P(s_(r["T5"] + K0, v["rp"]), r["T5"] + K0) if r["regen"] else (540, 150, 0),
             None if r["regen"] else "combustor")
    S.anchor("wc", (200, 140, 0), "compressor")
    S.anchor("wt", (780, 150, 0), "turbine")
    S.anchor("wnet", (-320, 140, 0), "generator")
    S.anchor("qin", (540, 192, 0), "combustor")
    S.anchor("eta", (bx0 + bw * 0.3, by0 - 40, zl))
    S.anchor("bwr", (bx0 + bw * 0.7, by0 - 40, zl))


CYCLE_SCENES = {"rankine": rankine, "otto_diesel": otto, "brayton": brayton}
