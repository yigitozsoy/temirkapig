"""Diyagram ve malzeme hesaplarının 3B sahneleri: diyagram arkadaki levhada, önünde ilgili düzenek — pürüzlü boru
(Moody), ısıtılan numune (demir–karbon), su verme teknesi + mikroyapı sütunu (TTT/CCT), fanlı hava kanalı
(psikrometri), çekme deneyi numunesi (çelik kütüphanesi)."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as PT
from .calc import charts as C
from .calc.steel_data import STEELS
from .scene3d_turbo import board_box, revolve, sphere, spin

XA = np.array([1.0, 0, 0])


def _x(m):
    return m.rotated(M.rot_y(90))


def _board(S, x0, y0, w, h, z=-120.0):
    """Arka levha; (u, v) ∈ [0, 1]² → levha yüzeyi."""
    S.add("board", board_box(x0, y0, x0 + w, y0 + h, z), "light")
    zl = z + 0.5
    return lambda u, v: (x0 + w * (0.08 + 0.84 * u), y0 + h * (0.1 + 0.8 * v), zl)


def _axes(S, P, xl, yl):
    S.line([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], None, "thin", closed=True)
    S.text(P(0.5, -0.09), xl, size=9)
    S.text(P(-0.06, 1.05), yl, size=9)


def _cl(u, v):
    return min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)


# ---------------------------------------------------------------- Moody
def moody(S):
    v, r = S.v, S.r
    Re, eD = v["Re"], v["eD"]
    S.view = (-26.0, 14.0)
    D, L = 160.0, 900.0
    # boru (yarısı kesik: iç yüzey görünür) + flanşlar
    # arka yarı kabuk (z < 0): iç yüzey izleyiciye dönük
    S.add("pipe", _x(M.cylinder((0, 0, 0), (0, 0, L), D / 2 + 12, 64, a0=-math.pi / 2, a1=math.pi / 2)), "metal",
          rel=("f",))
    for x in (0.0, L):
        S.add("flange", _x(M.cylinder((0, 0, x - 14), (0, 0, x + 14), D / 2 + 40, 64)), "light")
    # pürüzlülük tümsekleri (ε/D'ye göre, iç yüzeyin alt kısmında)
    hb = max(2.0, min(eD, 0.05) * D * 3)
    ang = lambda k: 1.2 * math.sin(k * 2.3)
    bumps = [sphere((40 + k * 22, (D / 2) * math.sin(ang(k)), -(D / 2) * math.cos(ang(k))), hb, 6)
             for k in range(38)] if eD > 0 else []
    if bumps:
        S.add("rough", M.join(bumps), "dark", keys=("fr", "Rer"))
    # akış okları (Oynat'ta ilerler)
    flow = lambda ph: (np.eye(3), np.array([(ph * 60) % 220, 0.0, 0.0]))
    for k in range(3):
        S.add("flow", M.arrow((60 + 260 * k, 0, 0), (200 + 260 * k, 0, 0), 9), "dark", keys=("flam",), motion=flow)
    S.text((L / 2, D / 2 + 70, 0), f"Re = {S.val('Re')}  ·  ε/D = {S.val('eD')}", None, size=10)
    # levha: Moody eğrileri
    P = _board(S, -60, 260, L + 120, 560)
    lx = lambda re: (math.log10(re) - math.log10(6e2)) / (8 - math.log10(6e2))
    ly = lambda f: (math.log10(f) - math.log10(0.008)) / (math.log10(0.1) - math.log10(0.008))
    Q = lambda re, f: P(*_cl(lx(re), ly(f)))
    _axes(S, P, "Re", "f")
    S.line([Q(6e2 * (2300 / 6e2) ** (k / 10), 64 / (6e2 * (2300 / 6e2) ** (k / 10))) for k in range(11)], "flam", "thick")
    res = [4000 * (1e8 / 4000) ** (k / 40) for k in range(41)]
    for ed in C.MOODY_ED:
        S.line([Q(re, C.colebrook(re, ed)) for re in res], None, "thin")
    bnd = [1e-5 * (0.05 / 1e-5) ** (k / 20) for k in range(21)]
    S.line([Q(200 / (ed * math.sqrt(C.f_rough(ed))), C.f_rough(ed)) for ed in bnd
            if 200 / (ed * math.sqrt(C.f_rough(ed))) < 1e8], "Rer", "dash")
    if Re >= 2300:
        S.line([Q(re, C.colebrook(re, eD)) for re in res], "f", "thick")
    if eD > 0:
        S.line([Q(4000, r["fr"]), Q(1e8, r["fr"])], "fr", "dash")
    pt = Q(Re, r["f"])
    S.add("point", sphere(pt, 9, 8), "dark", keys=("f",))
    S.anchor("f", pt)
    S.anchor("fSJ", Q(Re, r["fSJ"]) if Re >= 2300 else pt)
    S.anchor("flam", Q(1200, 64 / 1200))
    S.anchor("fr", Q(3e7, r["fr"]) if eD > 0 else P(0.9, 0.2))
    S.anchor("Rer", Q(r["Rer"], r["fr"]) if eD > 0 and r["Rer"] < 1e8 else P(0.7, 0.6))
    S.anchor("reg", (L / 2, D / 2 + 70, 0))


# ---------------------------------------------------------------- demir – karbon
def _heat_spec(S, c, T, key):
    """Ocak içinde ısıtılan numune; sıcaklığı yazılı."""
    # hazne fırını: yalıtımlı gövde (önü açık), ön çerçeve, sol yanda kumanda kutusu
    fur = [M.box(-190, -140, -130, 190, -96, 110), M.box(-190, 96, -130, 190, 140, 110), M.box(-190, -96, -130, 190, 96, -96),
           M.box(-190, -96, -96, -150, 96, 110), M.box(150, -96, -96, 190, 96, 110),
           M.box(-196, -146, 110, 196, -96, 120), M.box(-196, 96, 110, 196, 146, 120),
           M.box(-196, -96, 110, -150, 96, 120), M.box(150, -96, 110, 196, 96, 120),
           M.box(-150, -100, -96, 150, -96, 96)]
    for x in (-170, 170):                                       # menteşeler
        fur.append(M.cylinder((x, -146, 122), (x, -120, 122), 6, 12))
    fur += [M.box(-240, -60, -40, -190, 110, 70), M.box(-243, 60, -10, -240, 95, 40)]
    for k, y in enumerate((20, -10, -40)):
        fur.append(M.cylinder((-240, y, 15), (-250, y, 15), 7 if k else 9, 16))
    S.add("furnace", M.join(fur), "light", explode=(0, 0, -120))
    # ısıtıcı teller: yan duvarlarda derinlik boyunca sarmal
    coils = []
    for x in (-138, 138):
        for y in (-55, 55):
            t = np.linspace(0, 2 * math.pi * 18, 18 * 14)
            path = np.c_[x + 7 * np.cos(t), y + 7 * np.sin(t), np.linspace(-88, 98, len(t))]
            coils.append(M.sweep(path, 1.6, 5))
    S.add("heater", M.join(coils), "metal", explode=(0, 0, -120))
    S.add("specimen", _x(M.cylinder((0, 0, -120), (0, 0, 120), 34, 40)), "dark", keys=(key,), explode=(0, 0, 160))
    S.text((0, 150, 0), f"{T:.0f} °C  ·  %C {c:g}".replace(".", ","), key, "specimen", 10)


def iron_carbon(S):
    v, r = S.v, S.r
    c, T = v["c"], v["T"]
    S.view = (-20.0, 12.0)
    _heat_spec(S, c, T, "region")
    P = _board(S, 220, -160, 900, 640)
    xm = 0.55
    U = lambda cc: xm * cc / 2.11 if cc <= 2.11 else xm + (1 - xm) * (cc - 2.11) / (6.67 - 2.11)
    V = lambda tt: (tt - 300) / 1300
    Q = lambda cc, tt: P(U(cc), V(tt))
    _axes(S, P, "C, %", "T, °C")
    L = lambda pts, key=None, st="thin": S.line([Q(*p) for p in pts], key, st)
    L([(0, 1538), (.53, 1495), (4.3, 1148), (6.67, 1227)], None, "solid")
    L([(0, 1538), (.09, 1495), (.53, 1495)])
    L([(.17, 1495), (2.11, 1148), (6.67, 1148)], None, "solid")
    L([(0, 1394), (.09, 1495)])
    L([(0, 1394), (.17, 1495)])
    L(C.A3T, "Acrit", "solid")
    L(C.ACM, "Acrit", "solid")
    L([(.022, 727), (6.67, 727)], "A1", "solid")
    L([(0, 912), (.022, 727)] + sorted(C.ALS, reverse=True))
    for cc, tt, s in ((3.5, 1420, "L"), (1.0, 1100, "γ"), (3.3, 980, "γ + Fe₃C"), (3.3, 520, "α + Fe₃C")):
        S.text(Q(cc, tt), s, size=10)
    tie = r["tie"]
    pt = Q(c, T)
    if tie:
        S.line([Q(tie[0], T), Q(c, T)], "w2", "thick")
        S.line([Q(c, T), Q(tie[1], T)], "w1", "thick")
    S.add("point", sphere(pt, 9, 8), "dark", keys=("region",))
    S.anchor("region", pt)
    S.anchor("c1", Q(tie[0], T) if tie else pt)
    S.anchor("c2", Q(tie[1], T) if tie else pt)
    S.anchor("w1", Q((c + tie[1]) / 2, T) if tie else pt)
    S.anchor("w2", Q((c + tie[0]) / 2, T) if tie else pt)
    S.anchor("Acrit", Q(min(c, 2.11), r["Acrit"]))
    S.anchor("A1", Q(5.0, 727))
    # oda sıcaklığı mikroyapısı: soğumuş numune dilimleri (oranlarla)
    x = -150.0
    for k, (nm, frac) in enumerate(r["rs"]):
        w = 300 * frac
        if w > 0.5:
            S.add(f"room{k}", M.box(x, -230, -40, x + w, -200, 40), "metal" if k % 2 else "light", keys=("room",))
        x += w
    S.text((0, -260, 0), S.val("cls"), "cls", size=10)
    S.anchor("room", (0, -200, 40))
    S.anchor("cls", (0, -260, 0))


# ---------------------------------------------------------------- TTT / CCT
PH = ("F", "P", "B", "M", "RA")


def ttt_cct(S):
    v, r = S.v, S.r
    s = r["s"]
    S.view = (-24.0, 14.0)
    # su verme teknesi (açık kutu) ve sıvı yüzeyi; numune Oynat'ta iner
    W_, H_, D_ = 360.0, 220.0, 220.0
    tank = M.join([M.box(-W_ / 2, -H_, -D_ / 2, W_ / 2, -H_ + 12, D_ / 2),
                   M.box(-W_ / 2, -H_, -D_ / 2, -W_ / 2 + 12, 0, D_ / 2), M.box(W_ / 2 - 12, -H_, -D_ / 2, W_ / 2, 0, D_ / 2),
                   M.box(-W_ / 2, -H_, -D_ / 2, W_ / 2, 0, -D_ / 2 + 12)])
    tank = tank + M.join([M.box(-W_ / 2 - 8, -10, -D_ / 2 - 8, W_ / 2 + 8, 0, -D_ / 2 + 12),
                          M.box(-W_ / 2 - 8, -10, D_ / 2 - 12, W_ / 2 + 8, 0, D_ / 2 + 8),
                          M.box(-W_ / 2 - 8, -10, -D_ / 2, -W_ / 2 + 12, 0, D_ / 2),
                          M.box(W_ / 2 - 12, -10, -D_ / 2, W_ / 2 + 8, 0, D_ / 2)])
    for sx in (-1, 1):
        for sz in (-1, 1):
            tank = tank + M.box(sx * W_ / 2 - 14 * (sx > 0), -H_ - 30, sz * D_ / 2 - 14 * (sz > 0),
                                sx * W_ / 2 + 14 * (sx < 0), -H_, sz * D_ / 2 + 14 * (sz < 0))
    tank = tank + M.cylinder((W_ / 2, -H_ + 30, 40), (W_ / 2 + 30, -H_ + 30, 40), 8, 16) \
        + M.cylinder((W_ / 2 + 22, -H_ + 30, 40), (W_ / 2 + 22, -H_ + 52, 40), 3, 8) \
        + M.box(W_ / 2 + 12, -H_ + 50, 30, W_ / 2 + 32, -H_ + 54, 50)
    S.add("tank", tank, "light", keys=("rate",), explode=(0, -120, 0))
    # vinç: dikme + kol + makara kutusu (sabit)
    S.add("hoist", M.box(-W_ / 2 - 60, -H_ - 30, -20, -W_ / 2 - 30, 470, 20) + M.box(-W_ / 2 - 60, 440, -16, 40, 470, 16)
          + M.box(-30, 400, -30, 30, 440, 30) + M.box(-W_ / 2 - 90, -H_ - 30, -60, -W_ / 2, -H_ - 20, 60)
          + M.prism([(-W_ / 2 - 30, 440), (-W_ / 2 - 30, 380), (-W_ / 2 + 30, 440)], -10, 10), "dark")
    S.add("bath", M.box(-W_ / 2 + 12, -H_ + 12, -D_ / 2 + 12, W_ / 2 - 12, -40, D_ / 2 - 12), "metal", keys=("rate",),
          explode=(0, -120, 0))
    dip = lambda ph: (np.eye(3), np.array([0.0, -130 * (0.5 - 0.5 * math.cos(ph * 0.5)), 0.0]))
    S.add("specimen", M.cylinder((0, 20, 0), (0, 200, 0), 28, 32), "dark", keys=("HV",), motion=dip)
    tong = sphere((0, 268, 0), 7, 8)                                                  # kanca gözü
    dd = lambda ph: 130 * (0.5 - 0.5 * math.cos(ph * 0.5))
    S.add("rope", M.cylinder((0, 268, 0), (0, 400, 0), 2.5, 8), "light",
          motion=lambda ph: (np.diag([1.0, (132 + dd(ph)) / 132, 1.0]),
                             np.array([0.0, 400 * (1 - (132 + dd(ph)) / 132), 0.0])))
    for sx in (-1, 1):                                          # maşa kolları numuneyi kavrar
        tong = tong + M.prism([(sx * 4, 262), (sx * 34, 175), (sx * 26, 172), (sx * 2, 250)][::sx], -4, 4) \
            + M.box(sx * 34 - 4 * (sx > 0), 150, -10, sx * 34 + 4 * (sx < 0), 178, 10)
    tong = tong + M.cylinder((0, 252, -6), (0, 252, 6), 6, 12)
    S.add("tong", tong, "light", motion=dip)
    nm = next(n for k, n, t in C.MEDIA if abs(t - r["tau"]) < 1e-9)
    S.text((0, -H_ - 40, 0), (nm[0] if S.is_tr else nm[1]) if round(v["mode"]) == 1 else f"{v['Th']:.0f} °C", "rate", size=10)
    S.anchor("rate", (W_ / 2, -40, 0))
    S.anchor("HV", (0, 120, 28), "specimen")
    # mikroyapı sütunu (yığılmış kutular)
    y = -H_
    for k in PH:
        h = 420 * r[k] / 100
        if h > 0.5:
            S.add(f"ph{k}", M.box(260, y, -40, 340, y + h, 40), "metal" if k in ("P", "M") else "light", keys=(k,))
        S.anchor(k, (260, y + h / 2, 40))
        y += h
    S.text((300, -H_ - 40, 0), f"{S.val('HV')} HV", "HV", size=10)
    # levha: TTT eğrileri + soğuma eğrisi
    P = _board(S, 420, -260, 760, 620)
    lu = lambda t: (math.log10(max(t, 1e-3)) + 1) / 6
    Q = lambda t, T: P(*_cl(lu(t), T / 900))
    _axes(S, P, "log t", "T, °C")
    kf = C.K_fin(s["n"])
    for k in ("F", "P", "B"):
        if not s[k]:
            continue
        Ts = [s[k]["Tl"] + (C.t_up(s, k) - s[k]["Tl"]) * j / 40 for j in range(1, 40)]
        if k == "B":
            Ts = [t for t in Ts if t > s["Ms"] - 40]
        st = [Q(C.t_start(s, k, t), t) for t in Ts if C.t_start(s, k, t) < 1e6]
        if len(st) > 1:
            S.line(st, k, "solid" if k != "F" else "dash")
        fi = [Q(C.t_start(s, k, t) * kf, t) for t in Ts if C.t_start(s, k, t) * kf < 1e6]
        if k != "F" and len(fi) > 1:
            S.line(fi, k, "dash")
    S.line([Q(0.1, s["Ms"]), Q(1e5, s["Ms"])], "Ms", "dash")
    S.line([Q(0.1, s["A3"]), Q(1e5, s["A3"])], "A3", "dash")
    T0 = max(s["A3"] + 50, 850)
    cool = lambda tau: [Q(t, 25 + (T0 - 25) * math.exp(-t / tau)) for t in [0.1 * 10 ** (j / 10) for j in range(61)]]
    if round(v["mode"]) == 1:
        S.line(cool(r["tau"]), "rate", "thick")
    else:
        S.line([Q(0.1, T0), Q(0.1, v["Th"]), Q(v["th"], v["Th"]), Q(v["th"], 25)], "rate", "thick")
    if r["vcr"] == r["vcr"]:
        S.line(cool(675 / r["vcr"]), "vcr", "dash")
    S.anchor("Ms", Q(3, s["Ms"]))
    S.anchor("A3", Q(1e3, s["A3"]))
    S.anchor("vcr", Q(1, 25 + (T0 - 25) * math.exp(-1 / (675 / r["vcr"]))) if r["vcr"] == r["vcr"] else P(0.2, 0.5))
    S.text(P(0.5, 1.06), s["name"], None, size=10)


# ---------------------------------------------------------------- psikrometri
def psychro(S):
    v, r = S.v, S.r
    t, p = v["t"], v["p"]
    S.view = (-26.0, 16.0)
    # hava kanalı (kare kesit, ön yüz açık) ve dönen fan
    a, L = 200.0, 700.0
    S.add("duct", M.join([M.box(0, -a / 2, -a / 2, L, -a / 2 + 8, a / 2), M.box(0, a / 2 - 8, -a / 2, L, a / 2, a / 2),
                          M.box(0, -a / 2, -a / 2, L, a / 2, -a / 2 + 8)]), "light", keys=("v",), explode=(0, 0, -150))
    rot = spin((120, 0, 0), XA, 2.0)
    blades = [M.box(116, -6, 0, 124, 6, 80).rotated(M.axis_rot(XA, 2 * math.pi * k / 5)) for k in range(5)]
    S.add("fan", M.join(blades + [_x(M.cylinder((0, 0, 100), (0, 0, 140), 22, 24))]), "dark", keys=("h",), motion=rot)
    flow = lambda ph: (np.eye(3), np.array([(ph * 70) % 240, 0.0, 0.0]))
    for k in range(2):
        S.add("air", M.arrow((260 + 220 * k, 0, 0), (380 + 220 * k, 0, 0), 8), "dark", keys=("W",), motion=flow)
    # termometreler: kuru ve yaş (fitilli)
    for x, key, lab in ((560, None, f"t = {t:g} °C"), (640, "twb", S.val("twb"))):
        S.add("thermo", M.cylinder((x, a / 2, 0), (x, a / 2 + 160, 0), 7, 16), "metal", keys=(key,) if key else ())
        S.add("bulb", sphere((x, a / 2 - 10, 0), 13, 8), "dark" if key else "light", keys=(key,) if key else ())
        S.text((x, a / 2 + 185, 0), lab, key, size=9.5)
    S.anchor("twb", (640, a / 2 + 80, 7))
    S.anchor("v", (L / 2, -a / 2, a / 2))
    # levha
    ta, tb = min(-10.0, t - 5), max(50.0, t + 5)
    Wmax = max(30.0, r["W"] * 1.15)
    P = _board(S, -40, 260, L + 120, 560)
    Wg = lambda tt, phi: 1000 * C.W_of(phi * C.p_ws(tt), p) if phi * C.p_ws(tt) < p * 0.9 else 1e9
    Q = lambda tt, W: P((tt - ta) / (tb - ta), min(W, Wmax) / Wmax)
    _axes(S, P, "t, °C", "x, g/kg")
    ts = [ta + (tb - ta) * k / 50 for k in range(51)]
    for phi in (0.2, 0.4, 0.6, 0.8, 1.0):
        pts = [Q(tt, Wg(tt, phi)) for tt in ts if Wg(tt, phi) <= Wmax]
        if len(pts) > 1:
            S.line(pts, None, "solid" if phi == 1 else "thin")
    hx = lambda tt: (r["h"] - 1.006 * tt) / (2501 + 1.86 * tt) * 1000
    hl = [Q(tt, hx(tt)) for tt in ts if 0 <= hx(tt) <= min(Wg(tt, 1), Wmax)]
    if len(hl) > 1:
        S.line(hl, "h", "dash")
    pt = Q(t, r["W"])
    S.add("point", sphere(pt, 9, 8), "dark", keys=("W",))
    if r["tdp"] == r["tdp"]:
        S.line([Q(r["tdp"], r["W"]), pt], "tdp", "thick")
    S.anchor("W", pt)
    S.anchor("h", hl[len(hl) // 2] if hl else pt)
    S.anchor("tdp", Q(r["tdp"], r["W"]) if r["tdp"] == r["tdp"] else pt)


# ---------------------------------------------------------------- çelik kütüphanesi
def steel_lib(S):
    v, r = S.v, S.r
    m = r["m"]
    S.view = (-22.0, 12.0)
    # çekme numunesi (DIN 50125 biçimi) ve çeneler; Oynat'ta üst çene yukarı çeker
    d0, L0 = 20.0, 200.0
    prof = [(0, -L0 / 2 - 120), (d0 * 0.8, -L0 / 2 - 120), (d0 * 0.8, -L0 / 2 - 30), (d0 / 2, -L0 / 2), (d0 / 2, L0 / 2),
            (d0 * 0.8, L0 / 2 + 30), (d0 * 0.8, L0 / 2 + 120), (0, L0 / 2 + 120)]
    spec = revolve([(rr, z) for rr, z in prof], 48).rotated(M.rot_x(-90)) if hasattr(M, "rot_x") else \
        revolve(prof, 48).rotated(M.axis_rot(XA, -math.pi / 2))
    pull = lambda ph: (np.eye(3), np.array([0.0, 12 * (0.5 - 0.5 * math.cos(ph)), 0.0]))
    S.add("specimen", spec, "metal", keys=("rm", "rp", "A"))
    def grip(y0, y1, sg):
        """Kama çeneli tutucu: gövde + iki kama çene (dişli yüz) + kapak cıvataları."""
        g = M.box(-50, y0, -40, 50, y1, 40)
        ym = (y0 + y1) / 2
        for sx in (-1, 1):
            g = g + M.prism([(sx * 18, ym - 45), (sx * 40, ym - 45), (sx * 30, ym + 45), (sx * 18, ym + 45)][::sx],
                            41, 47)
            for k in range(7):
                yy = ym - 40 + 13 * k
                g = g + M.box(sx * 17 - 1, yy, 41, sx * 17 + 1, yy + 5, 47)
        for sx in (-1, 1):
            for sz in (-1, 1):
                g = g + M.cylinder((sx * 38, y1 if sg > 0 else y0, sz * 28),
                                   (sx * 38, (y1 + 6) if sg > 0 else (y0 - 6), sz * 28), 6, 12)
        return g

    yb, yt = -L0 / 2 - 190, L0 / 2 + 300
    S.add("grip_low", grip(-L0 / 2 - 140, -L0 / 2 - 40, -1) + M.cylinder((0, yb, 0), (0, -L0 / 2 - 146, 0), 32, 32),
          "dark", explode=(0, -80, 0))
    S.add("grip_up", grip(L0 / 2 + 40, L0 / 2 + 140, 1) + M.cylinder((0, L0 / 2 + 146, 0), (0, L0 / 2 + 170, 0), 30, 32)
          + M.box(-190, L0 / 2 + 170, -45, 190, L0 / 2 + 205, 45)
          + M.tube((-150, L0 / 2 + 165, 0), (-150, L0 / 2 + 210, 0), 30, 18, 28)
          + M.tube((150, L0 / 2 + 165, 0), (150, L0 / 2 + 210, 0), 30, 18, 28), "dark", motion=pull,
          explode=(0, 80, 0))
    frame = [M.box(-230, yb - 70, -90, 230, yb, 90), M.box(-190, yt, -45, 190, yt + 45, 45)]
    for x in (-150, 150):                                       # vidalı sütunlar
        frame.append(M.cylinder((x, yb, 0), (x, yt, 0), 17, 24))
        frame.append(M.cylinder((x, yb, 0), (x, yb + 16, 0), 28, 24))
        for y in np.arange(yb + 30, yt - 10, 14):
            frame.append(M.cylinder((x, y, 0), (x, y + 4, 0), 18.5, 24))
    frame.append(M.box(230, yb - 70, -60, 300, yb + 140, 60))   # kumanda kutusu
    frame.append(M.box(300, yb + 60, -40, 304, yb + 120, 20))
    S.add("frame", M.join(frame), "light", explode=(0, 0, -100))
    # ekstansometre: ölçü boyu uçlarında bıçaklar, gövde yanda
    ext = (M.box(d0 / 2 + 2, -L0 / 4 - 4, -6, d0 / 2 + 40, -L0 / 4 + 4, 6) + M.box(d0 / 2 + 2, L0 / 4 - 4, -6, d0 / 2 + 40,
                                                                                    L0 / 4 + 4, 6)
           + M.box(d0 / 2 + 34, -L0 / 4, -10, d0 / 2 + 54, L0 / 4, 10))
    S.add("extenso", ext, "dark", explode=(80, 0, 0))
    S.add("arrow", M.arrow((0, L0 / 2 + 215, 0), (0, L0 / 2 + 290, 0), 6), "dark", keys=("sall",), motion=pull)
    S.text((0, yt + 80, 0), f"{m['product']} · {m['state']}", None, size=10)
    S.anchor("rm", (d0 / 2, 0, 0))
    S.anchor("rp", (d0 / 2, L0 / 4, 0))
    S.anchor("A", (d0 / 2, -L0 / 4, 0))
    S.anchor("sall", (0, L0 / 2 + 190, 0), "grip_up")
    S.anchor("E", (-d0 / 2, 0, 0))
    # levha: σ–ε eğrisi (sol) ve R_m–A dağılımı (sağ)
    P = _board(S, 220, -260, 900, 600)
    G = lambda u, w: P(0.45 * u, w)
    smax = max(m["rm"] * 1.15, 300)
    ey = m["rp"] / (m["E"] * 1000) * 100
    eu = max(ey * 2, min(m["A"] * 0.55, m["A"] - 0.2)) if m["A"] > 0.5 else ey * 1.3
    ef = max(m["A"], eu * 1.02)
    emax = ef * 1.15
    pts = [(0, 0), (ey, m["rp"])] + [(ey + (eu - ey) * k / 12, m["rp"] + (m["rm"] - m["rp"]) * (1 - (1 - k / 12) ** 2.2))
                                     for k in range(1, 13)] + [(eu + (ef - eu) * k / 6, m["rm"] * (1 - 0.12 * (k / 6) ** 1.6))
                                                               for k in range(1, 7)]
    S.line([G(e / emax, s / smax) for e, s in pts], "rm", "thick")
    S.line([G(0, 0), G(1, 0)], None, "thin")
    S.line([G(0, 0), G(0, 1)], None, "thin")
    S.line([G(0, r["sall"] / smax), G(1, r["sall"] / smax)], "sall", "dash")
    S.line([G(0, m["rp"] / smax), G(ey / emax, m["rp"] / smax)], "rp", "dash")
    S.text(G(0.5, -0.12), "ε, %", size=9)
    S.text(G(-0.1, 1.04), "σ, MPa", size=9)
    H = lambda rm, A: P(0.55 + 0.45 * rm / 2800, A / 60)
    S.line([H(0, 0), H(2800, 0)], None, "thin")
    S.line([H(0, 0), H(0, 60)], None, "thin")
    for st in STEELS:
        q = H(st["rm"], st["A"])
        S.line([(q[0] - 4, q[1], q[2]), (q[0] + 4, q[1], q[2])], "cat" if st["cat"] == m["cat"] else None, "thick")
    q = H(m["rm"], m["A"])
    S.add("point", sphere(q, 9, 8), "dark", keys=("rm",))
    S.text(H(1400, -9), "R_m, MPa", size=9)
    S.text(H(-150, 63), "A, %", size=9)
    S.anchor("cat", H(m["rm"], m["A"]))
    S.anchor("weld", (0, -L0 / 2 - 190, 40))


CHART_SCENES = {"moody": moody, "iron_carbon": iron_carbon, "ttt_cct": ttt_cct, "psychro": psychro, "steel_lib": steel_lib}
