"""3B sahneler (imalat, makine dinamiği): tornalama (ayna + iş parçası + kalem), frezeleme (alın frezesi + blok),
delme (matkap + kesik iş parçası), sac büküm (abkant: zımba + V kalıp + bükülmüş sac), tolerans zinciri (gövde içinde
halka dizisi + boşluk dağılımı levhası), tahrik seçimi (motor + redüktör + konveyör / vinç / döner tabla, hız rampası
levhası), titreşim yalıtımı (yaylı takozlar üstünde makine + T–r levhası).

Kurallar scene3d.py'deki gibi: S.add / S.anchor / S.dim / S.text; Y yukarı, birim mm. Anahtarlar diagrams_manuf ile aynı.
Oynat: iş mili / takım / tambur döner, yalıtılmış makine titrer."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as P
from .calc.dynamics import transmissibility
from .scene3d_turbo import sphere, spin, strip

CUT = (math.pi, 2.5 * math.pi)          # x eksenli boruda ön-üst çeyrek kesik


# ---------------------------------------------------------------- yardımcılar
def _ccw(poly):
    a = 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return list(poly) if a > 0 else list(poly)[::-1]


def _xy_prism(poly, z0, z1):
    """XY düzleminde dışbükey çokgen, z0..z1 boyunca."""
    return M.prism(_ccw(list(poly)), z0, z1)


def _xz_prism(poly, y0, y1):
    """XZ düzleminde dışbükey çokgen, y0..y1 boyunca."""
    m = M.prism(_ccw([(x, -z) for x, z in poly]), y0, y1)        # (x, −z, d) → rot_x(−90) → (x, d, z)
    return m.rotated(M.rot_x(-90))


def _arc(c, R, a0, a1, u, v, n=48):
    u, v = np.asarray(u, float), np.asarray(v, float)
    t = np.linspace(a0, a1, n)
    return np.asarray(c, float) + R * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v)


def _arc_arrow(c, R, a0, a1, u, v, r):
    """Dönme / moment oku: yay boyunca tel + uçta koni."""
    pts = _arc(c, R, a0, a1, u, v)
    d = pts[-1] - pts[-2]
    d /= np.linalg.norm(d)
    return M.sweep(pts[:-3], r, 12) + M.cone(pts[-3], pts[-3] + d * 6 * r, 2.4 * r, 24)


def _val(S, key, x):
    return S.calc.show(key, x, S.is_tr)


def _lab(S, key, x=None):
    s = S.syms.get(key, "")
    t = S.val(key) if x is None else _val(S, key, x)
    return f"{s} = {t}" if s else t


def _board(S, x0, y0, x1, y1, z):
    S.add("board", M.box(x0, y0, z - 4, x1, y1, z), "light")
    return z + 0.6


def _axes(S, x0, y0, x1, y1, z, xl, yl):
    S.line([(x0, y0, z), (x1, y0, z)], None, "thin")
    S.line([(x0, y0, z), (x0, y1, z)], None, "thin")
    if xl:
        S.text((x1 + 0.03 * (x1 - x0), y0, z), xl)
    if yl:
        S.text((x0, y1 + 0.06 * (y1 - y0), z), yl)


# ---------------------------------------------------------------- tornalama
def turning(S):
    v, r = S.v, S.r
    D, L, ap, f = v["D"], v["L"], v["ap"], v["f"]
    R = D / 2
    R2 = max(r.get("d2", D - 2 * ap) / 2, 0.1 * R)
    xt = 0.45 * L                                     # kalemin konumu: sağı işlenmiş, solu ham
    xg = -0.3 * R                                     # aynanın ön yüzü
    rate = 1.4
    work_m = spin((0, 0, 0), (1, 0, 0), rate)
    # iş parçası: aynadan puntaya, kalem önünde basamak
    prof = [(0, xg - 0.5 * R), (R, xg - 0.5 * R), (R, xt), (R2, xt + 0.3 * (R - R2) + 0.01 * D), (R2, L),
            (0, L)]
    S.add("work", P.place(P.lathe(prof, 72), (0, 0, 0), (1, 0, 0)), "metal", keys=("D", "L"), rel=("n", "vc"),
          motion=work_m)
    # ayna: gövde + 3 ayak (dönerler) ve fener mili kutusu
    Rc = max(1.7 * R, R + 30)
    Lc = 0.55 * Rc
    chuck = [M.cylinder((xg - Lc, 0, 0), (xg, 0, 0), Rc, 72), M.cylinder((xg - 1.25 * Lc, 0, 0), (xg - Lc, 0, 0),
                                                                       0.7 * Rc, 48)]
    jw = 0.28 * R + 6
    for k in range(3):
        a = 90 + 120 * k
        jaw = (M.box(xg, R, -jw / 2, xg + 0.5 * R + 8, R + 0.45 * Rc - 0.45 * R, jw / 2)
               + M.box(xg, R + 0.3 * (Rc - R), -jw / 2, xg + 0.25 * R + 4, Rc * 0.95, jw / 2))
        chuck.append(jaw.rotated(M.rot_x(a - 90)))
    S.add("chuck", M.join(chuck), "dark", rel=("n",), explode=(-0.8 * Rc, 0, 0), motion=work_m)
    hx1 = xg - 1.25 * Lc
    head = M.box(hx1 - 1.3 * Rc, -1.25 * Rc, -0.85 * Rc, hx1, 0.95 * Rc, 0.85 * Rc)
    head = head + M.box(hx1 - 1.45 * Rc, -1.45 * Rc, -1.05 * Rc, hx1 + 0.2 * Rc, -1.25 * Rc, 1.05 * Rc)
    S.add("headstock", head, "dark", keys=("Pc",), explode=(-1.4 * Rc, 0, 0))
    # punta: konik uç + kovan + gövde
    rq = max(0.32 * R, 8)
    tail = (M.cone((L + 0.9 * rq, 0, 0), (L - 0.15 * rq, 0, 0), 0.75 * rq, 32)
            + M.cylinder((L + 0.9 * rq, 0, 0), (L + 3.5 * rq, 0, 0), rq, 40)
            + M.box(L + 3.5 * rq, -1.25 * Rc, -0.55 * Rc, L + 3.5 * rq + 0.9 * Rc, 1.4 * rq, 0.55 * Rc))
    S.add("tailstock", tail, "dark", explode=(1.2 * Rc, 0, 0))
    # kalem: 80° eşkenar dörtgen uç, sap, kalemlik (ön tarafta, punta yüksekliğinde)
    s = max(0.2 * D, 8.0)
    e1 = np.array([math.cos(math.radians(8)), math.sin(math.radians(8))])
    e2 = np.array([math.cos(math.radians(88)), math.sin(math.radians(88))])
    tip = np.array([xt, R2])
    ins = [tuple(tip), tuple(tip + s * e1), tuple(tip + s * e1 + s * e2), tuple(tip + s * e2)]
    th = 0.3 * s
    S.add("insert", _xz_prism(ins, -th, 0.0), "accent", keys=("re",), rel=("ap", "f"), explode=(0, 0, 0.6 * Rc))
    sh = max(0.38 * D, 14.0)
    z0 = R2 + 0.35 * s
    shank = M.box(xt + 0.1 * s, -th - sh, z0, xt + 0.1 * s + sh, -th, z0 + 3.2 * sh)
    post = M.box(xt - 0.4 * sh, -th - 1.6 * sh, z0 + 1.8 * sh, xt + 1.8 * sh, -th - sh, z0 + 4.6 * sh)
    post = post + M.box(xt - 0.4 * sh, -th, z0 + 1.8 * sh, xt + 1.8 * sh, -th + 0.35 * sh, z0 + 4.6 * sh)
    S.add("tool", shank + post, "dark", rel=("Fc",), explode=(0, 0, 0.6 * Rc))
    # talaş: uçtan kıvrılan helis
    t = np.linspace(0, 3.2 * math.pi, 90)
    rho = 0.12 * s * (1 + t / 4)
    chip = np.c_[xt - 0.15 * s + rho * np.cos(t), 0.25 * s + rho * np.sin(t), R2 + 0.15 * s + 0.08 * s * t]
    S.add("chip", M.sweep(chip, max(0.03 * s, 0.4), 8), "dark", rel=("ap",))
    # oklar: ilerleme, kesme kuvveti, kesme hızı, devir
    a = max(0.09 * s, 0.9)
    S.add("arr_f", M.arrow((xt + 0.5 * s, 0.55 * s, R2 + 0.5 * s), (xt - 1.4 * s, 0.55 * s, R2 + 0.5 * s), a),
          "dark", keys=("f",))
    S.add("arr_Fc", M.arrow((xt + 0.2 * s, 1.9 * s + 0.4 * R, R2 + 0.25 * s), (xt + 0.2 * s, 0.15 * s,
                                                                                R2 + 0.25 * s), a), "dark",
          keys=("Fc",))
    xv = 0.2 * xt
    S.add("arr_vc", M.arrow((xv, 0.9 * R, R + 0.12 * R), (xv, -0.2 * R, R + 0.12 * R), a), "dark", keys=("vc",))
    S.add("arr_n", _arc_arrow((0.08 * L, 0, 0), 1.3 * R, -0.5 * math.pi, 0.85 * math.pi, (0, 1, 0), (0, 0, 1), a),
          "dark", keys=("n",))
    # işlenmiş yüzeyde ilerleme izleri (büyütülmüş)
    p = max(f, (L - xt) / 36)
    xs = np.arange(xt + 0.02 * L, L - 0.02 * L, p)
    zig = [(x + p * k, R2 + (0.012 * D if k else 0.0) + 0.3, 0) for x in xs for k in (0, 0.5)]
    S.line(zig, "Rt", "thin")
    S.line([(xg - 1.6 * Lc, 0, 0), (L + 4 * rq, 0, 0)], None, "center")
    # ölçüler
    xd = 0.18 * xt
    S.dim((xd, -R, -R - 0.2 * D), (xd, R, -R - 0.2 * D), _lab(S, "D"), "D")
    yL = -Rc - 0.25 * D
    S.dim((0, yL, 0), (L, yL, 0), _lab(S, "L"), "L")
    xa = xt + 0.55 * (L - xt)
    S.dim((xa, R2, 0), (xa, R, 0), _lab(S, "ap"), "ap")
    S.text((xt + 0.4 * s, 2.1 * s + 0.4 * R, R2 + 0.25 * s), "F_c", "Fc", None, 11)
    S.text((xt - 1.6 * s, 0.85 * s, R2 + 0.5 * s), "f", "f", None, 11)
    S.view = (-38.0, 20.0)
    S.anchor("D", (xd, R, 0))
    S.anchor("L", (0.75 * L, R2, 0))
    S.anchor("ap", (xa, R, 0))
    S.anchor("f", (xt - 1.2 * s, 0.55 * s, R2 + 0.5 * s))
    S.anchor("n", (0.08 * L, 1.3 * R, 0))
    S.anchor("vc", (xv, 0.4 * R, R + 0.12 * R))
    S.anchor("Fc", (xt + 0.2 * s, 1.2 * s + 0.2 * R, R2 + 0.25 * s))
    S.anchor("re", (xt, 0, R2), "insert")
    S.anchor("Rt", (xt + 0.3 * (L - xt), R2, 0))
    S.anchor("Pc", (hx1 - 0.65 * Rc, 0.95 * Rc, 0), "headstock")


# ---------------------------------------------------------------- frezeleme
def milling(S):
    v, r = S.v, S.r
    D, ap, ae = v["D"], v["ap"], min(v["ae"], v["D"])
    z = max(1, min(24, round(v["z"])))
    R = D / 2
    Lw = max(3.2 * D, 120.0)
    xc = 0.55 * Lw                                    # freze merkezi; solu (x < xc) işlenmiş
    zin = R - ae                                      # kavrama: z = zin..R (freze merkezine göre)
    zmax = R + max(0.35 * D, 15)
    H = max(0.6 * D, 25.0)
    blk = [M.box(0, -H, zin, Lw, -ap, zmax),                           # alt gövde
           M.box(0, -ap, R, Lw, 0, zmax),                                # kesilmeyen omuz
           M.box(xc, -ap, zin, Lw, 0, R)]                                # önündeki kesilecek kısım
    S.add("work", M.join(blk), "light", keys=("ae", "ap"), rel=("vf",), explode=(0, -0.6 * D, 0))
    # mengene çeneleri
    vise = (M.box(0.1 * Lw, -H - 0.3 * D, zin - 0.3 * D, 0.9 * Lw, -0.55 * H, zin)
            + M.box(0.1 * Lw, -H - 0.3 * D, zmax, 0.9 * Lw, -0.55 * H, zmax + 0.3 * D)
            + M.box(0.05 * Lw, -H - 0.5 * D, zin - 0.6 * D, 0.95 * Lw, -H - 0.3 * D, zmax + 0.35 * D))
    S.add("vise", vise, "dark", explode=(0, -1.2 * D, 0))
    # freze: gövde + uçlar (dönerler), mil ve fener
    rate = 1.2
    cut_m = spin((xc, 0, 0), (0, 1, 0), -rate)
    yb = -ap
    body = M.cylinder((xc, yb + 0.12 * D, 0), (xc, yb + 0.55 * D, 0), 0.9 * R, 72)
    body = body + M.cylinder((xc, yb + 0.55 * D, 0), (xc, yb + 0.85 * D, 0), 0.45 * R, 48)
    S.add("cutter", body, "metal", keys=("D",), rel=("n",), explode=(0, 0.8 * D, 0), motion=cut_m)
    teeth = []
    w = max(0.12 * D, 4.0)
    for k in range(z):
        a = 2 * math.pi * k / z
        tooth = M.box(R - 0.22 * D, yb, -w / 2, R, yb + 0.22 * D, w / 2).rotated(M.rot_y(-math.degrees(a)))
        teeth.append(tooth.moved((xc, 0, 0)))
    S.add("teeth", M.join(teeth), "accent", keys=("z",), rel=("hm",), explode=(0, 0.8 * D, 0), motion=cut_m)
    S.add("spindle", M.cylinder((xc, yb + 0.85 * D, 0), (xc, yb + 1.8 * D, 0), 0.35 * R, 40)
          + M.cylinder((xc, yb + 1.8 * D, 0), (xc, yb + 2.6 * D, 0), 0.75 * R + 10, 56), "dark", keys=("Pc",),
          explode=(0, 1.4 * D, 0))
    # kavrama açısı: freze merkezinden kavrama sınırlarına
    yk = 0.4
    a_in = math.asin(max(-1.0, min(1.0, zin / R)))
    pts = [(xc + R * math.cos(t), yk, R * math.sin(t)) for t in np.linspace(a_in, math.pi / 2, 40)]
    S.line(pts, "phi", "solid")
    S.line([(xc, yk, 0), (xc + R * math.cos(a_in), yk, zin)], "phi", "thin")
    S.line([(xc, yk, 0), (xc, yk, R)], "phi", "thin")
    pts2 = [(xc + 0.42 * R * math.cos(t), yk, 0.42 * R * math.sin(t)) for t in np.linspace(a_in, math.pi / 2, 24)]
    S.line(pts2, "phi", "thin")
    # oklar
    a = max(0.012 * D, 0.8)
    S.add("arr_vf", M.arrow((xc - 0.2 * D, -ap - 0.25 * H, zmax + 0.1 * D), (xc + 0.9 * D, -ap - 0.25 * H,
                                                                                zmax + 0.1 * D), a), "dark",
          keys=("vf",))
    S.add("arr_n", _arc_arrow((xc, yb + 1.15 * D, 0), 0.75 * R + 6, 0.3 * math.pi, -1.1 * math.pi, (1, 0, 0),
                              (0, 0, 1), a), "dark", keys=("n",))
    S.line([(xc, yb - 0.3 * D, 0), (xc, yb + 2.8 * D, 0)], None, "center")
    # ölçüler
    S.dim((xc - R, yb + 0.6 * D, -R - 0.15 * D), (xc + R, yb + 0.6 * D, -R - 0.15 * D), _lab(S, "D"), "D")
    S.dim((Lw + 0.08 * D, 0, zin), (Lw + 0.08 * D, 0, R), _lab(S, "ae"), "ae")
    S.dim((0.08 * Lw, -ap, zin - 0.05 * D), (0.08 * Lw, 0, zin - 0.05 * D), _lab(S, "ap"), "ap")
    yL = -H - 0.8 * D
    S.dim((0, yL, zmax), (Lw, yL, zmax), f"L = {_val(S, 'L', v['L'])}", "tc")
    S.view = (-30.0, 30.0)
    S.anchor("D", (xc - 0.6 * R, yb + 0.4 * D, -0.6 * R), "cutter")
    S.anchor("z", (xc - R, yb + 0.1 * D, 0), "teeth")
    S.anchor("n", (xc, yb + 1.15 * D, 0.75 * R + 6))
    S.anchor("vf", (xc + 0.5 * D, -ap - 0.25 * H, zmax + 0.1 * D))
    S.anchor("ae", (Lw, 0, 0.5 * (zin + R)), "work")
    S.anchor("ap", (0.2 * Lw, -0.5 * ap, zin), "work")
    S.anchor("phi", (xc + 0.42 * R * math.cos(0.5 * (a_in + math.pi / 2)), yk,
                     0.42 * R * math.sin(0.5 * (a_in + math.pi / 2))))
    S.anchor("hm", (xc + R * math.cos(a_in), yb + 0.1 * D, zin), "teeth")
    S.anchor("Pc", (xc + 0.75 * R + 10, yb + 2.2 * D, 0), "spindle")
    S.anchor("tc", (0.5 * Lw, yL, zmax))


# ---------------------------------------------------------------- delme
def drilling(S):
    v, r = S.v, S.r
    D, L, sig = v["D"], v["L"], v["sig"]
    R = D / 2
    la = r.get("la", R / math.tan(math.radians(sig / 2)))
    dep = 0.62 * L                                    # matkabın şu anki derinliği (uç tepesi)
    T = L + 0.6 * D + 6                               # iş parçası kalınlığı (kör delik)
    W = max(3.5 * D, 40.0)
    # iş parçası: delik ekseninden geçen yarım kesik (z ≥ 0 tarafı açık), deliğin yarısı
    half = [M.box(-W, -T, -W, W, 0, -R),
            M.box(-W, -T, -R, -R, 0, 0), M.box(R, -T, -R, W, 0, 0),
            M.box(-R, -T, -R, R, -dep - la - 0.02, 0)]
    wall = M.cylinder((0, -dep, 0), (0, 0, 0), R, 48, False, 0.5 * math.pi, 1.5 * math.pi)       # z ≤ 0 yarısı
    wall = M.Mesh(wall.pos, -wall.nrm)                                   # iç yüzey içe baksın
    S.add("work", M.join(half) + wall, "light", keys=("L",), rel=("tc",), explode=(0, -0.8 * D, 0))
    # tabandaki koni yuvası
    S.add("seat", M.cone((0, -dep, 0), (0, -dep - la, 0), R, 48), "light", rel=("sig", "la"))
    # matkap: koni uç + oluklu gövde + sap (döner), mandren
    rate = 1.6
    m_d = spin((0, 0, 0), (0, 1, 0), -rate)
    yt = -dep - la
    tip = M.cone((0, -dep, 0), (0, yt, 0), R, 48)
    Lf = dep + max(3 * D, 25)
    body = M.cylinder((0, -dep, 0), (0, -dep + Lf, 0), 0.97 * R, 48)
    flutes = []
    for k in (0, 1):
        pts = [(1.0 * R * math.cos(t + k * math.pi), -dep + Lf * (t / (5 * math.pi)), 1.0 * R * math.sin(t + k * math.pi))
               for t in np.linspace(0, 5 * math.pi, 140)]
        flutes.append(M.sweep(pts, 0.1 * R, 8))
    shank = M.cylinder((0, -dep + Lf, 0), (0, -dep + Lf + max(2 * D, 20), 0), R, 40)
    S.add("drill", tip + body + shank, "metal", keys=("D", "sig"), rel=("n",), explode=(0, 0.9 * D, 0), motion=m_d)
    S.add("flutes", M.join(flutes), "accent", rel=("D",), explode=(0, 0.9 * D, 0), motion=m_d)
    yc = -dep + Lf + max(2 * D, 20) - 0.6 * D
    rc = 1.15 * R + 7
    chuck = (M.cone((0, yc - 0.1 * D, 0), (0, yc + 1.2 * D, 0), 0.8 * rc, 48)
             + M.cylinder((0, yc + 1.2 * D, 0), (0, yc + 1.2 * D + 2.2 * R + 18, 0), rc, 56))
    S.add("chuck", chuck, "dark", keys=("Pc",), explode=(0, 1.6 * D, 0))
    ytop = yc + 1.2 * D + 2.2 * R + 18
    # oklar: ilerleme, eksenel kuvvet, moment, devir
    a = max(0.05 * D, 0.5)
    xo = R + max(1.2 * D, 12)
    S.add("arr_vf", M.arrow((xo, 0.6 * D + 10, 0), (xo, -0.6 * D, 0), a), "dark", keys=("vf",))
    S.add("arr_Ff", M.arrow((-xo, -0.3 * D, 0), (-xo, 0.9 * D + 10, 0), a), "dark", keys=("Ff",))
    S.add("arr_Mc", _arc_arrow((0, yc - 0.6 * D, 0), R + 0.6 * D, 0.2 * math.pi, 1.5 * math.pi, (1, 0, 0),
                               (0, 0, 1), a), "dark", keys=("Mc",))
    S.add("arr_n", _arc_arrow((0, ytop + 0.4 * D, 0), rc, 0.1 * math.pi, 1.4 * math.pi, (1, 0, 0),
                              (0, 0, 1), a), "dark", keys=("n",))
    S.text((xo + 0.25 * D, 0.2 * D, 0), "v_f", "vf", None, 11)
    S.text((-xo - 0.25 * D, 0.9 * D + 12, 0), "F_f", "Ff", None, 11)
    S.line([(0, -T - 0.3 * D, 0), (0, ytop + D, 0)], None, "center")
    S.line([(-1.5 * R, -L, 0.2), (1.5 * R, -L, 0.2)], "L", "dash")          # hedef derinlik
    # ölçüler
    zd = 0.5
    S.dim((-R, 0.35 * D + 6, zd), (R, 0.35 * D + 6, zd), _lab(S, "D"), "D")
    xL = -W - 0.3 * D
    S.dim((xL, -L, 0), (xL, 0, 0), _lab(S, "L"), "L")
    xl = 1.6 * R + 4
    S.dim((xl, yt, zd), (xl, -dep, zd), _lab(S, "la"), "la")
    S.line([(R, -dep, zd), (xl + 2, -dep, zd)], None, "thin")
    S.line([(0, yt, zd), (xl + 2, yt, zd)], None, "thin")
    S.view = (-28.0, 16.0)
    S.anchor("D", (R, -0.3 * dep, 0), "drill")
    S.anchor("sig", (0.5 * R, -dep - 0.5 * la, 0), "drill")
    S.anchor("L", (-R, -0.85 * L, 0), "work")
    S.anchor("la", (xl, -dep - 0.5 * la, zd))
    S.anchor("n", (0, ytop + 0.4 * D, rc))
    S.anchor("vf", (xo, 0, 0))
    S.anchor("Ff", (-xo, 0.3 * D, 0))
    S.anchor("Mc", (0, yc - 0.6 * D, R + 0.6 * D))
    S.anchor("Pc", (rc, ytop - 0.3 * D, 0), "chuck")
    S.anchor("tc", (0.6 * W, 0, -0.5 * W), "work")


# ---------------------------------------------------------------- sac büküm
def sheet_bending(S):
    v, r = S.v, S.r
    t, Ri, ang = v["t"], v["Ri"], v["ang"]
    a, b = v["a"], v["b"]
    K = r.get("K", v.get("K", 0.33))
    V = r.get("V", 8 * t)
    beta = math.radians(max(5.0, min(ang, 150.0)))
    h = beta / 2                                      # her kanat yataydan β/2 yükselir
    Lz = min(max(1.6 * max(a, b), 60.0), 0.5 * v.get("Lb", 1000))
    Rm = Ri + t / 2
    cy = Ri + t                                       # büküm merkezi (dış yüzün en altı y = 0)
    la = max(a - (Ri + t), 0.25 * a)
    lb = max(b - (Ri + t), 0.25 * b)
    # orta çizgi: sol kanat (a) → yay → sağ kanat (b)
    th0, th1 = -math.pi / 2 - h, -math.pi / 2 + h
    arc = [(Rm * math.cos(q), cy + Rm * math.sin(q)) for q in np.linspace(th0, th1, 25)]
    dl = np.array([-math.cos(h), math.sin(h)])
    dr = np.array([math.cos(h), math.sin(h)])
    left = [tuple(np.array(arc[0]) + dl * la * k) for k in (1.0, 0.5)]
    right = [tuple(np.array(arc[-1]) + dr * lb * k) for k in (0.5, 1.0)]
    path = left + arc + right
    sheet = strip(path, t, -Lz / 2, Lz / 2).rotated(M.rot_x(-90))       # profil XY'de, boy z boyunca
    S.add("sheet", sheet, "metal", keys=("t",), rel=("a", "b", "ang"))
    # V kalıp: iki omuz (kanatlarla aynı eğimde), taban
    hv = min(h, math.radians(70))
    yt = 0.5 * V * math.tan(hv) - 0.25 * t
    g = 0.15 * V
    Wd = 0.5 * V + max(1.2 * V, 20)
    Hd = max(1.2 * V, 25)
    lsh = [(-Wd, -Hd), (0, -Hd), (0, -g), (-0.5 * V, yt), (-Wd, yt)]
    rsh = [(-x, y) for x, y in lsh]
    die = _xy_prism(lsh, -Lz / 2 - 5, Lz / 2 + 5) + _xy_prism(rsh, -Lz / 2 - 5, Lz / 2 + 5)
    die = die + M.box(-Wd - 10, -Hd - 15, -Lz / 2 - 10, Wd + 10, -Hd, Lz / 2 + 10)
    S.add("die", die, "dark", keys=("V",), explode=(0, -1.2 * Hd, 0))
    # zımba: uç yarıçaplı kama
    h1 = max(0.9 * V, 3 * t)
    w1 = h1 / math.tan(max(h, math.radians(20))) * 0.85
    Hp = t + h1 + max(1.5 * V, 40)
    wt = min(0.35 * w1 + 6, 0.9 * w1)
    punch = _xy_prism([(-0.25 * Ri, t), (0.25 * Ri, t), (w1, t + h1), (wt, Hp), (-wt, Hp),
                       (-w1, t + h1)], -Lz / 2, Lz / 2)
    punch = punch + M.box(-wt - 12, Hp, -Lz / 2 - 10, wt + 12, Hp + 30, Lz / 2 + 10)
    S.add("punch", punch, "dark", keys=("Ri",), rel=("F",), explode=(0, 1.2 * Hp, 0))
    # tarafsız eksen (K): yay boyunca kesikli
    zf = Lz / 2 + 0.3
    rn = Ri + K * t
    S.line([(rn * math.cos(q), cy + rn * math.sin(q), zf) for q in np.linspace(th0, th1, 30)], "K", "dash")
    S.line([(Rm * math.cos(q), cy + Rm * math.sin(q), zf) for q in np.linspace(th0, th1, 30)], "BA", "thin")
    # açı yayı ve geri yaylanma (dış yüzden)
    ra = 0.55 * min(la, lb)
    S.line([(ra * math.cos(q), cy + ra * math.sin(q), zf) for q in np.linspace(h, math.pi - h, 40)], "ang", "thin")
    tipr = np.array(right[-1])
    dsp = math.radians(r.get("dang", 0.0)) * 8                          # geri yaylanma, 8× büyütülmüş
    drs = np.array([math.cos(h - dsp), math.sin(h - dsp)])
    S.line([(arc[-1][0], arc[-1][1], zf), tuple(np.r_[np.array(arc[-1]) + drs * lb * 1.05, zf])], "dang", "dash")
    # F oku
    aa = max(0.05 * t, 0.6)
    S.add("arr_F", M.arrow((0, Hp + 30 + 0.8 * V + 15, 0), (0, Hp + 32, 0), 2.5 * aa), "dark", keys=("F",))
    # düz açınım levhası (arkada)
    Lf = r.get("Lf", a + b)
    yb = Hp + 60
    zb = -Lz / 2 - 30
    S.add("blank", M.box(-Lf / 2, yb, zb - t, Lf / 2, yb + 0.25 * Lz, zb), "light", keys=("Lf",),
          explode=(0, 0.5 * Hp, 0))
    xb0 = -Lf / 2 + (a - 0.5 * r.get("BA", 0))
    S.line([(xb0, yb, zb + 0.4), (xb0, yb + 0.25 * Lz, zb + 0.4)], "BA", "dash")
    S.line([(xb0 + r.get("BA", 0), yb, zb + 0.4), (xb0 + r.get("BA", 0), yb + 0.25 * Lz, zb + 0.4)], "BA", "dash")
    # ölçüler
    S.dim((-0.5 * V, yt + 2, zf), (0.5 * V, yt + 2, zf), _lab(S, "V"), "V")
    pa0 = np.array(arc[0]) + dl * la
    nl = np.array([-math.sin(h), -math.cos(h)])
    S.dim(tuple(np.r_[pa0 - dl * a + nl * 0.6 * t * 4, zf]), tuple(np.r_[pa0 + nl * 0.6 * t * 4, zf]),
          _lab(S, "a"), "a")
    pb1 = np.array(arc[-1]) + dr * lb
    nr = np.array([math.sin(h), -math.cos(h)])
    S.dim(tuple(np.r_[pb1 - dr * b + nr * 2.4 * t, zf]), tuple(np.r_[pb1 + nr * 2.4 * t, zf]), _lab(S, "b"), "b")
    S.dim((-Lf / 2, yb + 0.25 * Lz + 4, zb), (Lf / 2, yb + 0.25 * Lz + 4, zb), _lab(S, "Lf"), "Lf")
    S.view = (-18.0, 12.0)
    mid = arc[len(arc) // 2]
    S.anchor("t", (pa0[0] * 0.5, pa0[1] * 0.5 + 0.5 * cy, zf), "sheet")
    S.anchor("Ri", (0, t, zf), "punch")
    S.anchor("ang", (0, cy + ra, zf))
    S.anchor("a", tuple(np.r_[0.5 * (np.array(arc[0]) + pa0), zf]))
    S.anchor("b", tuple(np.r_[0.5 * (np.array(arc[-1]) + pb1), zf]))
    S.anchor("K", (rn * math.cos(th0 + 0.3 * beta), cy + rn * math.sin(th0 + 0.3 * beta), zf))
    S.anchor("BA", (mid[0], mid[1], zf))
    S.anchor("Lf", (0, yb + 0.12 * Lz, zb), "blank")
    S.anchor("V", (0.35 * V, yt, zf), "die")
    S.anchor("F", (0, Hp + 30 + 0.5 * V + 10, 0))
    S.anchor("bmin", tuple(np.r_[np.array(arc[-1]) + dr * 0.5 * lb, -Lz / 2]), "sheet")
    S.anchor("dang", tuple(np.r_[tipr, zf]))


# ---------------------------------------------------------------- tolerans zinciri
def tolerance_stack(S):
    v, r = S.v, S.r
    n = max(2, min(6, round(v["n"])))
    links = [(k, v[f"L{k}"], 1 if round(v.get(f"s{k}", 2)) == 1 else -1) for k in range(1, n + 1)]
    plus = [(k, L) for k, L, s in links if s > 0]
    minus = [(k, L) for k, L, s in links if s < 0]
    tot = max(sum(L for _, L in plus), sum(L for _, L in minus), 1.0)
    Rh, rh = 0.55 * tot, 0.42 * tot                   # gövde dış / iç yarıçapı
    rs = 0.12 * tot                                   # mil
    # artan halkalar: gövde parçaları (x = 0'dan), çeyrek kesik
    x = 0.0
    xs = {}
    wall = 0.08 * tot
    S.add("wall", M.cylinder((-wall, 0, 0), (0, 0, 0), Rh, 72), "dark", explode=(-0.3 * tot, 0, 0))
    for i, (k, L) in enumerate(plus):
        m = M.tube((x, 0, 0), (x + L, 0, 0), Rh, rh, 72, *CUT)
        S.add(f"plus{k}", m, "dark" if i % 2 == 0 else "metal", keys=(f"L{k}",), explode=(0.1 * tot * i, 0, 0))
        xs[k] = (x, x + L)
        x += L
    xend = x
    S.add("cover", M.tube((xend, 0, 0), (xend + wall, 0, 0), Rh, rs * 1.15, 72, *CUT), "dark",
          explode=(0.4 * tot, 0, 0))
    # azalan halkalar: milin üstünde sıralı burçlar / rulman halkaları
    S.add("shaft", M.cylinder((-wall - 0.15 * tot, 0, 0), (xend + wall + 0.3 * tot, 0, 0), rs, 40), "metal")
    x = 0.0
    for i, (k, L) in enumerate(minus):
        ro = rh * (0.92 if i % 2 == 0 else 0.78)
        m = M.tube((x, 0, 0), (x + L, 0, 0), ro, rs * 1.02, 64, *CUT)
        S.add(f"minus{k}", m, "metal" if i % 2 == 0 else "light", keys=(f"L{k}",),
              explode=(0, 0.25 * tot * (1 + i % 2), 0))
        xs[k] = (x, x + L)
        x += L
    xg0, xg1 = x, xend                                # boşluk (kapanan halka)
    # ölçüler: artanlar üstte, azalanlar altta, boşluk ayrıca
    zf = 0.0
    yp = Rh + 0.12 * tot
    for k, _L in plus:
        a0, a1 = xs[k]
        S.dim((a0, yp, zf), (a1, yp, zf), _lab(S, f"L{k}"), f"L{k}")
    ym = -Rh - 0.12 * tot
    for k, _L in minus:
        a0, a1 = xs[k]
        S.dim((a0, ym, zf), (a1, ym, zf), _lab(S, f"L{k}"), f"L{k}")
    yg = 0.5 * (rs + rh)
    S.dim((xg0, yg, Rh * 0.2), (xg1, yg, Rh * 0.2), _lab(S, "L0"), "L0")
    # boşluk dağılımı levhası (arkada): normal dağılım (RSS), en kötü durum ve istenen sınırlar
    mu, Trss = r.get("mu", r.get("L0", 0)), max(r.get("Trss", 0), 1e-9)
    lmin, lmax = r.get("Lmin", mu - Trss), r.get("Lmax", mu + Trss)
    gmin, gmax = v.get("Gmin", lmin), v.get("Gmax", lmax)
    sd = Trss / 6
    lo = min(lmin, gmin, mu - 3.4 * sd)
    hi = max(lmax, gmax, mu + 3.4 * sd)
    span = max(hi - lo, 1e-9)
    lo, hi = lo - 0.08 * span, hi + 0.08 * span
    bx0, bx1 = -wall, xend + wall
    by0, by1 = Rh + 0.45 * tot, Rh + 1.25 * tot
    zb = _board(S, bx0 - 0.05 * tot, by0 - 0.1 * tot, bx1 + 0.05 * tot, by1 + 0.12 * tot, -Rh - 0.1 * tot)
    X = lambda q: bx0 + (bx1 - bx0) * (q - lo) / (hi - lo)
    Hc = by1 - by0
    gauss = lambda q: math.exp(-0.5 * ((q - mu) / sd) ** 2)
    qs = np.linspace(lo, hi, 160)
    S.line([(X(q), by0 + 0.85 * Hc * gauss(q), zb) for q in qs], "Trss", "curve")
    _axes(S, bx0, by0, bx1, by1, zb, "L₀", "")
    for q, key in ((lmin, "Twc"), (lmax, "Twc")):
        S.line([(X(q), by0, zb), (X(q), by1, zb)], key, "dash")
    for q in (gmin, gmax):
        S.line([(X(q), by0, zb), (X(q), by1 - 0.1 * Hc, zb)], "rej", "thin")
    for q0, q1 in ((lo, gmin), (gmax, hi)):                                 # ret bölgeleri (tarama)
        if q1 > q0:
            for q in np.linspace(q0, q1, 8):
                yq = by0 + 0.85 * Hc * gauss(q)
                if yq > by0 + 0.5:
                    S.line([(X(q), by0, zb), (X(q), yq, zb)], "rej", "thin")
    S.dim((X(lmin), by1 + 0.05 * tot, zb), (X(lmax), by1 + 0.05 * tot, zb), _lab(S, "Twc"), "Twc")
    S.view = (-26.0, 18.0)
    for k in range(1, 7):
        if k in xs:
            a0, a1 = xs[k]
            yy = (Rh if any(k == q for q, _ in plus) else rh * 0.85)
            S.anchor(f"L{k}", (0.5 * (a0 + a1), yy, 0))
        else:                                         # zincirde olmayan halka: boşluğa bağlanır
            S.anchor(f"L{k}", (0.5 * (xg0 + xg1), yg, 0))
    S.anchor("L0", (0.5 * (xg0 + xg1), yg, Rh * 0.2))
    S.anchor("Twc", (X(lmax), by1, zb))
    S.anchor("Trss", (X(mu + sd), by0 + 0.85 * Hc * gauss(mu + sd), zb))
    S.anchor("rej", (X(gmax + 0.3 * (hi - gmax)), by0 + 0.03 * Hc, zb))


# ---------------------------------------------------------------- tahrik seçimi
def drive_sizing(S):
    v, r = S.v, S.r
    app = min((1, 2, 3), key=lambda k: abs(k - v["app"]))
    i = max(r.get("i", 10.0), 1.0)
    # motor (x < 0) → redüktör → çıkış mili (+x) → yük
    Dm = 200.0
    Lm = 1.25 * Dm
    S.add("motor", P.motor(Dm, Lm, (-Lm - 0.75 * Dm, 0, 0), (1, 0, 0), fins=22), "metal", keys=("PN",),
          rel=("Ma",), explode=(-0.6 * Dm, 0, 0))
    m_rate = 2.2
    o_rate = m_rate / min(i, 12.0) if i > 1 else m_rate
    S.add("coupling", M.cylinder((-0.68 * Dm, 0, 0), (-0.48 * Dm, 0, 0), 0.22 * Dm, 40), "dark", rel=("Ma",),
          explode=(-0.3 * Dm, 0, 0), motion=spin((0, 0, 0), (1, 0, 0), m_rate))
    gb = (M.box(-0.48 * Dm, -0.62 * Dm, -0.5 * Dm, 0.48 * Dm, 0.62 * Dm, 0.5 * Dm)
          + M.box(-0.6 * Dm, -0.75 * Dm, -0.62 * Dm, 0.6 * Dm, -0.62 * Dm, 0.62 * Dm)
          + M.cylinder((0.48 * Dm, 0, 0), (0.58 * Dm, 0, 0), 0.3 * Dm, 40))
    for zz in (-0.5 * Dm, 0.5 * Dm):                                    # nervürler
        for xx in (-0.25 * Dm, 0.25 * Dm):
            gb = gb + M.box(xx - 0.02 * Dm, -0.62 * Dm, zz - 0.04 * Dm, xx + 0.02 * Dm, 0.5 * Dm, zz + 0.04 * Dm)
    S.add("gearbox", gb, "dark", keys=("i",), rel=("M2",))
    yb = -0.75 * Dm
    S.add("base", M.box(-Lm - 1.0 * Dm, yb - 0.12 * Dm, -0.8 * Dm, 0.7 * Dm, yb, 0.8 * Dm)
          + M.box(-Lm - 0.8 * Dm, yb, -0.4 * Dm, -0.7 * Dm, -0.59 * Dm, 0.4 * Dm), "dark")
    out = spin((0, 0, 0), (1, 0, 0), o_rate)
    S.add("shaft", M.cylinder((0.58 * Dm, 0, 0), (1.3 * Dm, 0, 0), 0.12 * Dm, 32), "metal", keys=("M2",),
          motion=out)
    a = 0.02 * Dm
    if app == 3:                                      # döner tabla: konik dişli yerine dik tabla, tabla dönüyor
        Dt = 2.6 * Dm
        tbl_m = spin((1.3 * Dm + 0.5 * Dt, 0, 0), (0, 1, 0), o_rate)
        xt = 1.3 * Dm + 0.5 * Dt
        S.add("drum", M.cylinder((xt, 0.25 * Dm, 0), (xt, 0.4 * Dm, 0), 0.5 * Dt, 96)
              + M.cylinder((xt, -0.75 * Dm, 0), (xt, 0.25 * Dm, 0), 0.12 * Dt, 48), "metal", keys=("nL", "Jred"),
              rel=("ML",), motion=tbl_m)
        load = M.box(xt - 0.25 * Dt, 0.4 * Dm, -0.2 * Dt, xt + 0.15 * Dt, 0.4 * Dm + 0.35 * Dt, 0.2 * Dt)
        S.add("load", load, "light", keys=("m",), motion=tbl_m)
        S.add("arr_nL", _arc_arrow((xt, 0.55 * Dm + 0.35 * Dt, 0), 0.3 * Dt, 0.2 * math.pi, 1.4 * math.pi,
                                   (1, 0, 0), (0, 0, 1), a), "dark", keys=("nL",))
        p_nL = (xt, 0.55 * Dm + 0.35 * Dt, 0.3 * Dt)
        p_m = (xt - 0.05 * Dt, 0.4 * Dm + 0.35 * Dt, 0)
        p_J = (xt + 0.45 * Dt, 0.4 * Dm, 0)
        xR = xt + 0.6 * Dt
    else:
        Dd = 0.9 * Dm
        xd0, xd1 = 1.3 * Dm, 2.3 * Dm
        xc = 0.5 * (xd0 + xd1)
        drum = (M.cylinder((xd0, 0, 0), (xd1, 0, 0), 0.5 * Dd, 64)
                + M.cylinder((xd0 - 0.05 * Dm, 0, 0), (xd0, 0, 0), 0.6 * Dd, 64)
                + M.cylinder((xd1, 0, 0), (xd1 + 0.05 * Dm, 0, 0), 0.6 * Dd, 64))
        S.add("drum", drum, "metal", keys=("nL", "Jred"), rel=("ML",), motion=out)
        S.add("stand", M.box(xd1 + 0.05 * Dm, yb, -0.2 * Dm, xd1 + 0.25 * Dm, 0.15 * Dm, 0.2 * Dm), "dark")
        S.add("arr_nL", _arc_arrow((xd1 + 0.4 * Dm, 0, 0), 0.62 * Dd, -0.3 * math.pi, 0.9 * math.pi, (0, 1, 0),
                                   (0, 0, 1), a), "dark", keys=("nL",))
        p_nL = (xd1 + 0.4 * Dm, 0, 0.62 * Dd)
        p_J = (xc, 0.5 * Dd, 0)
        if app == 2:                                  # vinç: halat + kanca + yük
            yl = -2.6 * Dm
            S.add("rope", M.cylinder((xc, 0, 0.5 * Dd), (xc, yl + 0.5 * Dm, 0.5 * Dd), 0.015 * Dm, 12), "dark",
                  rel=("m",))
            load = M.box(xc - 0.4 * Dm, yl - 0.4 * Dm, 0.5 * Dd - 0.4 * Dm, xc + 0.4 * Dm, yl + 0.35 * Dm,
                         0.5 * Dd + 0.4 * Dm)
            load = load + M.cylinder((xc, yl + 0.35 * Dm, 0.5 * Dd), (xc, yl + 0.5 * Dm, 0.5 * Dd), 0.06 * Dm, 16)
            S.add("load", load, "light", keys=("m",))
            S.add("arr_v", M.arrow((xc + 0.6 * Dm, yl - 0.2 * Dm, 0.5 * Dd), (xc + 0.6 * Dm, yl + 0.5 * Dm,
                                                                                0.5 * Dd), a), "dark", rel=("m",))
            p_m = (xc - 0.4 * Dm, yl, 0.5 * Dd)
            xR = xd1 + 0.6 * Dm
        else:                                         # konveyör: bant + yük kutusu (eğim α)
            alpha = math.radians(max(-30.0, min(30.0, v.get("alpha", 0.0))))
            Lb = 4.0 * Dm
            p0 = np.array([xc, 0.5 * Dd, 0.0])
            ex = np.array([0.0, 0.0, 1.0])                              # bant z boyunca, tamburdan dışarı
            up = np.array([0.0, math.sin(alpha), 0.0])
            d = ex * math.cos(alpha) + up
            belt_w = 0.9 * (xd1 - xd0)
            p1 = p0 + d * Lb
            belt = M.box(xd0 - xc + 0.05 * Dm, -0.015 * Dm, 0, xd1 - xc - 0.05 * Dm, 0.015 * Dm, Lb).rotated(
                M.rot_x(-math.degrees(alpha))).moved(tuple(p0))
            S.add("belt", belt, "dark", rel=("m",))
            pc = p0 + d * 0.55 * Lb
            box = M.box(-0.35 * belt_w, 0.015 * Dm, -0.3 * Dm, 0.35 * belt_w, 0.015 * Dm + 0.5 * Dm, 0.3 * Dm)
            S.add("load", box.rotated(M.rot_x(-math.degrees(alpha))).moved(tuple(pc)), "light", keys=("m",))
            S.add("arr_v", M.arrow(tuple(pc + d * 0.45 * Dm + np.array([0.5 * belt_w, 0.35 * Dm, 0])),
                                   tuple(pc + d * 1.15 * Dm + np.array([0.5 * belt_w, 0.35 * Dm, 0])), a), "dark",
                  rel=("m",))
            S.add("idler", M.cylinder((xd0, p1[1] - 0.5 * Dd * 0.6, p1[2]), (xd1, p1[1] - 0.5 * Dd * 0.6, p1[2]),
                                      0.3 * Dd, 48), "metal")
            p_m = tuple(pc + np.array([0.0, 0.5 * Dm, 0.0]))
            xR = xd1 + 0.6 * Dm
    # moment okları: yük momenti (çıkış mili), ivmelenme momenti (motor mili)
    S.add("arr_ML", _arc_arrow((1.0 * Dm, 0, 0), 0.25 * Dm, 0.1 * math.pi, 1.4 * math.pi, (0, 1, 0), (0, 0, 1),
                               a), "dark", keys=("ML",))
    S.add("arr_Ma", _arc_arrow((-0.58 * Dm, 0, 0), 0.34 * Dm, -0.3 * math.pi, 1.0 * math.pi, (0, 1, 0), (0, 0, 1),
                               a), "dark", keys=("Ma",))
    # hız rampası levhası (arkada): v–t, ivmelenme süresi t_a
    zb0 = -1.4 * Dm
    bx0, bx1 = -Lm - 0.8 * Dm, -0.2 * Dm
    by0, by1 = 0.9 * Dm, 1.9 * Dm
    zb = _board(S, bx0 - 0.1 * Dm, by0 - 0.15 * Dm, bx1 + 0.15 * Dm, by1 + 0.25 * Dm, zb0)
    _axes(S, bx0, by0, bx1, by1, zb, "t", "n")
    xa = bx0 + 0.3 * (bx1 - bx0)
    S.line([(bx0, by0, zb), (xa, by1 - 0.1 * Dm, zb), (bx1 - 0.25 * (bx1 - bx0), by1 - 0.1 * Dm, zb),
            (bx1 - 0.05 * (bx1 - bx0), by0, zb)], "ta", "curve")
    S.dim((bx0, by0 - 0.08 * Dm, zb), (xa, by0 - 0.08 * Dm, zb), _lab(S, "ta"), "ta")
    S.text((xa + 0.15 * (bx1 - bx0), by1 - 0.02 * Dm, zb), f"n_mot = {_val(S, 'nm', r.get('nm', 0))}", None, None,
           9)
    S.line([(-Lm - 0.9 * Dm, 0, 0), (xR, 0, 0)], None, "center")
    S.view = (-34.0, 22.0)
    S.anchor("m", p_m, "load")
    S.anchor("nL", p_nL)
    S.anchor("ML", (1.0 * Dm, 0.25 * Dm, 0))
    S.anchor("i", (0, 0.62 * Dm, 0.2 * Dm), "gearbox")
    S.anchor("PN", (-0.75 * Dm - 0.5 * Lm, 0.6 * Dm, 0), "motor")
    S.anchor("Jred", p_J, "drum")
    S.anchor("Ma", (-0.58 * Dm, 0.34 * Dm, 0))
    S.anchor("ta", (bx0 + 0.15 * (bx1 - bx0), by0 + 0.4 * (by1 - by0), zb))
    S.anchor("M2", (0.9 * Dm, 0.12 * Dm, 0), "shaft")


# ---------------------------------------------------------------- titreşim yalıtımı
def vib_isolation(S):
    v, r = S.v, S.r
    N = max(1, min(12, round(v["N"])))
    dd = r.get("dd", 5.0)
    fn, f = r.get("fn", 5.0), r.get("f", 25.0)
    rr, zeta = r.get("r", f / max(fn, 1e-9)), v.get("zeta", 0.05)
    # takoz yerleşimi: iki sıra (N tekse ortada biri fazla)
    Lx, Lz = 900.0, 560.0
    per = math.ceil(N / 2)
    spots = []
    for k in range(N):
        row = k % 2
        j = k // 2
        cnt = per if row == 0 else N - per
        x = -0.4 * Lx + 0.8 * Lx * (j / (cnt - 1) if cnt > 1 else 0.5)
        spots.append((x, -0.38 * Lz if row == 0 else 0.38 * Lz))
    if N == 1:
        spots = [(0.0, 0.0)]
    hs = 110.0                                        # yay boyu (çizim)
    amp = 6.0
    om = 2.5
    mov = lambda ph: (np.eye(3), np.array([0.0, amp * math.sin(om * ph), 0.0]))

    def spring_m(ph):
        s = 1 + amp * math.sin(om * ph) / (hs - 30)                 # alt uç y = 30 sabit, üst uç tablayla
        return np.diag([1.0, s, 1.0]), np.array([0.0, 30 * (1 - s), 0.0])
    # zemin + takozlar (alt ve üst tabla, yay, ortada sönüm lastiği)
    S.add("floor", M.box(-0.75 * Lx, -40, -0.7 * Lz, 0.75 * Lx, 0, 0.7 * Lz), "light")
    lows, coils, rubs = [], [], []
    for x, z in spots:
        lows.append(M.box(x - 55, 0, z - 55, x + 55, 30, z + 55))
        coils.append(P.coil(70, hs - 30, 4, 11).moved((x, 30, z)))
        rubs.append(M.cylinder((x, 30, z), (x, 30 + 0.55 * hs, z), 18, 24))
    S.add("mount_lo", M.join(lows), "dark", keys=("N",))
    S.add("springs", M.join(coils), "metal", keys=("kk",), rel=("dd", "fn"), motion=spring_m)
    S.add("rubber", M.join(rubs), "dark", keys=("zeta",))
    # makine: şase + motor + fan / pompa gövdesi, birlikte titrer
    ys = 30 + hs
    tops = M.join([M.box(x - 55, ys - 30, z - 55, x + 55, ys, z + 55) for x, z in spots])
    S.add("mount_hi", tops, "dark", rel=("N",), motion=mov)
    frame = (M.box(-0.5 * Lx, ys, -0.5 * Lz, 0.5 * Lx, ys + 60, -0.38 * Lz + 50)
             + M.box(-0.5 * Lx, ys, 0.38 * Lz - 50, 0.5 * Lx, ys + 60, 0.5 * Lz)
             + M.box(-0.5 * Lx, ys + 60, -0.5 * Lz, 0.5 * Lx, ys + 80, 0.5 * Lz))
    S.add("frame", frame, "dark", rel=("m",), motion=mov)
    Dm = 300.0
    mot = P.motor(Dm, 1.3 * Dm, (-0.42 * Lx, ys + 80 + 1.15 * Dm / 2, 0), (1, 0, 0), fins=22)
    S.add("machine", mot, "metal", keys=("m",), explode=(0, 160, 0), motion=mov)
    yax = ys + 80 + 1.15 * Dm / 2
    rot_m = lambda ph: (M.axis_rot(np.array([1.0, 0, 0]), 3.0 * ph),
                        np.array([0.0, yax, 0.0]) - M.axis_rot(np.array([1.0, 0, 0]), 3.0 * ph) @ np.array(
                            [0.0, yax, 0.0]) + np.array([0.0, amp * math.sin(om * ph), 0.0]))
    xr = -0.42 * Lx + 1.3 * Dm + 0.3 * Dm
    rotor = M.cylinder((xr, yax, 0), (xr + 0.12 * Dm, yax, 0), 0.55 * Dm, 64)
    rotor = rotor + M.box(xr, yax + 0.4 * Dm, -0.06 * Dm, xr + 0.12 * Dm, yax + 0.55 * Dm, 0.06 * Dm)  # dengesizlik
    S.add("rotor", rotor, "accent", keys=("n",), explode=(0, 160, 0), motion=rot_m)
    hous = M.box(xr + 0.15 * Dm, ys + 80, -0.45 * Dm, xr + 0.75 * Dm, yax + 0.7 * Dm, 0.45 * Dm)
    S.add("housing", hous, "metal", rel=("m",), explode=(0, 160, 0), motion=mov)
    # zemine iletilen kuvvet okları
    a = 4.0
    for x, z in spots[:min(N, 4)]:
        S.add(f"arr_FT{x:.0f}_{z:.0f}", M.arrow((x + 85, 70, z), (x + 85, 4, z), a, 18), "dark", keys=("FT",))
    # T–r levhası (arkada): iletim oranı, çalışma noktası
    bx0, bx1 = -0.45 * Lx, 0.55 * Lx
    by0, by1 = ys + 80 + 1.35 * Dm, ys + 80 + 1.35 * Dm + 420
    zb = _board(S, bx0 - 60, by0 - 50, bx1 + 60, by1 + 70, -0.75 * Lz)
    rmax = max(4.0, rr * 1.25)
    Tmax = 5.0
    X = lambda q: bx0 + (bx1 - bx0) * q / rmax
    Y = lambda T: by0 + (by1 - by0) * min(T, Tmax) / Tmax
    qs = np.linspace(0.0, rmax, 300)
    S.line([(X(q), Y(transmissibility(q, zeta)), zb) for q in qs], "TR", "curve")
    _axes(S, bx0, by0, bx1, by1, zb, "r", "T")
    S.line([(X(0), Y(1), zb), (X(rmax), Y(1), zb)], None, "dash")
    S.line([(X(math.sqrt(2)), by0, zb), (X(math.sqrt(2)), by1, zb)], None, "dash")
    S.line([(X(1), by0, zb), (X(1), by1, zb)], "fn", "thin")
    S.text((X(1), by0 - 25, zb), "f_n", "fn", None, 9)
    S.text((X(math.sqrt(2)), by0 - 25, zb), "√2", None, None, 9)
    Tw = transmissibility(rr, zeta)
    S.line([(X(rr), by0, zb), (X(rr), Y(Tw), zb)], "r", "dash")
    S.add("pen", sphere((X(min(rr, rmax)), Y(Tw), zb + 6), 9, 10), "dark", keys=("TR", "eta"))
    # ölçüler
    x0, z0 = spots[0]
    S.dim((x0 - 75, 30, z0 - 70), (x0 - 75, 30 + dd, z0 - 70), _lab(S, "dd"), "dd")
    S.view = (-30.0, 18.0)
    S.anchor("m", (-0.42 * Lx + 0.5 * 1.3 * Dm, yax + 0.5 * Dm, 0), "machine")
    S.anchor("n", (xr + 0.06 * Dm, yax + 0.55 * Dm, 0), "rotor")
    S.anchor("N", (x0 + 55, 15, z0), "mount_lo")
    S.anchor("kk", (x0 + 35, 30 + 0.5 * hs, z0), "springs")
    S.anchor("zeta", (x0, 30 + 0.4 * hs, z0 + 18), "rubber")
    S.anchor("dd", (x0 - 75, 30 + dd / 2, z0 - 70))
    S.anchor("fn", (X(1), Y(min(transmissibility(1, zeta), Tmax)), zb))
    S.anchor("r", (X(rr), by0, zb))
    S.anchor("TR", (X(0.6 * rmax), Y(transmissibility(0.6 * rmax, zeta)), zb))
    S.anchor("eta", (X(min(rr, rmax)), Y(Tw), zb + 6), "pen")
    S.anchor("FT", (x0 + 85, 40, z0))


MANUF_SCENES = {
    "turning": turning,
    "milling": milling,
    "drilling": drilling,
    "sheet_bending": sheet_bending,
    "tolerance_stack": tolerance_stack,
    "drive_sizing": drive_sizing,
    "vib_isolation": vib_isolation,
}
