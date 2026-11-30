"""Mukavemet ve akışkanlar (yeni hesaplar) 3B sahneleri: kiriş, burkulma, burulma, gerilme elemanı (Mohr),
basınçlı kap, pompalı boru hattı, debi ölçer. Anahtarlar diagrams_strength.STRENGTH_DIAGRAMS ile aynı."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as P
from .calc import strength as ST


def _section_x(sec, shape, x0, x1, y=0.0):
    """Kesiti x0..x1 boyunca uzatır (eksen x, gövde yönü y)."""
    H, B = sec["H"], sec["B"]
    if shape == 1:
        return M.box(x0, y - H / 2, -B / 2, x1, y + H / 2, B / 2)
    if shape == 2:
        return M.cylinder((x0, y, 0), (x1, y, 0), H / 2, 48)
    if shape == 3:
        return M.tube((x0, y, 0), (x1, y, 0), H / 2, sec["di"] / 2, 48)
    tw, tf = sec["tw"], sec["tf"]
    return (M.box(x0, y + H / 2 - tf, -B / 2, x1, y + H / 2, B / 2) + M.box(x0, y - H / 2, -B / 2, x1, y - H / 2 + tf, B / 2)
            + M.box(x0, y - H / 2 + tf, -tw / 2, x1, y + H / 2 - tf, tw / 2))


def _section_y(sec, shape, y0, y1):
    """Kesiti y0..y1 boyunca (dikey eksen) uzatır."""
    H, B = sec["H"], sec["B"]
    if shape == 1:
        return M.box(-B / 2, y0, -H / 2, B / 2, y1, H / 2)
    if shape == 2:
        return M.cylinder((0, y0, 0), (0, y1, 0), H / 2, 48)
    if shape == 3:
        return M.tube((0, y0, 0), (0, y1, 0), H / 2, sec["di"] / 2, 48)
    tw, tf = sec["tw"], sec["tf"]
    return (M.box(-B / 2, y0, H / 2 - tf, B / 2, y1, H / 2) + M.box(-B / 2, y0, -H / 2, B / 2, y1, -H / 2 + tf)
            + M.box(-tw / 2, y0, -H / 2 + tf, tw / 2, y1, H / 2 - tf))


def _torus(c, R, r, plane=((1, 0, 0), (0, 1, 0)), a0=0.0, a1=2 * math.pi, n=48):
    return P.elbow(c, R, r, a0, a1, plane, 14, n)


# ================================================================ kiriş
def beam(S):
    v, r = S.v, S.r
    cv = r["curves"]
    sec = cv["sec"]
    shape, sup = round(v["shape"]), round(v["support"])
    L = v["L"] * 1000
    H, B = sec["H"], sec["B"]
    S.view = (-28.0, 16.0)
    ymax = max(abs(y) for y in cv["y"]) or 1.0
    amp = 0.04 * L / ymax                         # sehim abartılı (m → çizim)
    S.add("beam", _section_x(sec, shape, 0, L), "metal", keys=("sec", "sigma"), rel=("Vmax", "Mmax"))
    s = max(H, 0.06 * L)
    yb = -H / 2

    def pin(x, roller, name, key):
        m = M.box(x - 0.5 * s, yb - 0.1 * s, -0.6 * B - 10, x + 0.5 * s, yb, 0.6 * B + 10)
        m = m + M.prism([(x, yb - 0.1 * s), (x - 0.45 * s, yb - 0.75 * s), (x + 0.45 * s, yb - 0.75 * s)][::-1],
                        -0.5 * B - 8, 0.5 * B + 8)
        base = yb - 0.75 * s
        if roller:
            for dx in (-0.25 * s, 0.25 * s):
                m = m + M.cylinder((x + dx, base - 0.12 * s, -0.5 * B - 8), (x + dx, base - 0.12 * s, 0.5 * B + 8),
                                   0.12 * s, 20)
            base -= 0.24 * s
        m = m + M.box(x - 0.8 * s, base - 0.15 * s, -0.8 * B - 20, x + 0.8 * s, base, 0.8 * B + 20)
        S.add(name, m, "dark", keys=(key,), explode=(0, -1.2 * s, 0))
        return base - 0.15 * s

    def wall(x, side, name, key):
        t = 0.25 * s
        xa, xb = (x - t, x) if side < 0 else (x, x + t)
        S.add(name, M.box(xa, -2.2 * H - 0.6 * s, -1.6 * B - 40, xb, 2.2 * H + 0.6 * s, 1.6 * B + 40), "dark", keys=(key,),
              explode=(side * 1.2 * s, 0, 0))
        return -2.2 * H - 0.6 * s

    if sup == 1:
        ga = pin(0, False, "supA", "RA")
        gb = pin(L, True, "supB", "RB")
    elif sup == 2:
        ga = wall(0, -1, "supA", "RA")
        gb = None
    else:
        ga = wall(0, -1, "supA", "RA")
        gb = wall(L, 1, "supB", "RB")
    rad = max(0.012 * L, 6)
    for x, g, key, nm in ((0, ga, "RA", "RA"), (L, gb, "RB", "RB")):
        if g is None:
            continue
        S.add(f"arr{key}", M.arrow((x, g - 1.6 * s, 0), (x, g - 0.1 * s, 0), rad * 0.5, rad * 2.5), "dark", keys=(key,),
              explode=(0, -1.6 * s, 0))
        S.text((x + 0.2 * s, g - 1.2 * s, 0), S.lab(key), key, f"arr{key}")
    # yükler
    top = H / 2
    xa = v["a"] * 1000
    if v["F"] > 0:
        S.add("F", M.arrow((xa, top + 2.6 * s, 0), (xa, top + 0.02 * s, 0), rad * 0.6, rad * 3), "dark", keys=("F",),
              explode=(0, 1.4 * s, 0))
        S.text((xa + 0.15 * s, top + 2.3 * s, 0), S.lab("F"), "F", "F")
    if v["q"] > 0:
        arrs = [M.arrow((x, top + 1.2 * s, 0), (x, top + 0.02 * s, 0), rad * 0.3, rad * 1.6) for x in np.linspace(0, L, 13)]
        S.add("q", M.join(arrs) + M.box(0, top + 1.2 * s, -rad * 0.3, L, top + 1.2 * s + rad * 0.6, rad * 0.3), "light",
              keys=("q",), explode=(0, 0.8 * s, 0))
        S.text((0.1 * L, top + 1.5 * s, 0), S.lab("q"), "q", "q")
    # sehim eğrisi, ön yüzde
    zf = B / 2 + 4
    pts = [(x * 1000, -y * amp, zf) for x, y in zip(cv["x"], cv["y"])]
    S.line(pts, "delta", "dash")
    S.line([(-0.04 * L, 0, zf), (1.04 * L, 0, zf)], None, "center")
    i = max(range(len(cv["y"])), key=lambda j: abs(cv["y"][j]))
    xd = cv["x"][i] * 1000
    S.dim((xd, 0, zf), (xd, -cv["y"][i] * amp, zf), "δ", "delta")
    S.dim((0, top + 3.4 * s, zf), (L, top + 3.4 * s, zf), S.lab("L"))
    # V ve M diyagramları 2B çizimde; burada en büyük değerlerin kesitleri işaretlenir
    iv = max(range(len(cv["V"])), key=lambda j: abs(cv["V"][j]))
    im = max(range(len(cv["M"])), key=lambda j: abs(cv["M"][j]))
    xv, xm = cv["x"][iv] * 1000, cv["x"][im] * 1000
    S.line([(xv, -H / 2 - 0.3 * s, zf), (xv, H / 2 + 0.3 * s, zf)], "Vmax", "dash")
    S.line([(xm, -H / 2 - 1.1 * s, zf), (xm, H / 2, zf)], "Mmax", "dash")
    S.anchor("F", (xa, top + 1.6 * s, 0) if v["F"] > 0 else (xa, top, 0), "F" if v["F"] > 0 else "beam")
    S.anchor("q", (0.8 * L, top + 1.2 * s, 0) if v["q"] > 0 else (0.8 * L, top, 0), "q" if v["q"] > 0 else "beam")
    S.anchor("RA", (0, (ga or 0) - 0.9 * s, 0), "arrRA")
    S.anchor("RB", (L, gb - 0.9 * s if gb is not None else 0, 0), "arrRB" if gb is not None else None)
    S.anchor("Vmax", (xv, H / 2 + 0.3 * s, zf))
    S.anchor("Mmax", (xm, -H / 2 - 1.1 * s, zf))
    S.anchor("delta", (xd, -cv["y"][i] * amp, zf))
    S.anchor("sec", (0.35 * L, H / 2, B / 2), "beam")
    S.anchor("sigma", (xm, H / 2, -B / 4), "beam")


# ================================================================ burkulma
def column(S):
    v, r = S.v, S.r
    sec = ST.section(v)
    shape, ends = round(v["shape"]), round(v["ends"])
    L = v["L"] * 1000
    H, B = sec["H"], sec["B"]
    S.view = (-30.0, 12.0)
    S.add("col", _section_y(sec, shape, 0, L), "metal", keys=("sec", "sigma"), rel=("lam", "sk"))
    pw, pt = 2.6 * max(H, B), 0.05 * max(H, B) + 8
    fixed_b, fixed_t = ends in (2, 3, 4), ends == 4
    base = M.box(-pw / 2, -pt, -pw / 2, pw / 2, 0, pw / 2)
    if not fixed_b:
        base = base + M.cylinder((0, -pt - 0.3 * pw, -pw / 2), (0, -pt - 0.3 * pw, pw / 2), 0.18 * pw, 28) \
            + M.box(-pw / 2, -pt - 0.6 * pw, -pw / 2, pw / 2, -pt - 0.45 * pw, pw / 2)
    S.add("base", base, "dark", explode=(0, -0.6 * pw, 0))
    top = M.box(-pw / 2, L, -pw / 2, pw / 2, L + pt, pw / 2)
    if ends in (1, 3):
        top = top + M.cylinder((0, L + pt + 0.3 * pw, -pw / 2), (0, L + pt + 0.3 * pw, pw / 2), 0.18 * pw, 28)
    if fixed_t:
        top = top + M.box(-pw, L + pt, -pw, pw, L + pt + 0.25 * pw, pw)
    S.add("cap", top, "dark", explode=(0, 0.6 * pw, 0))
    ya = L + pt + (0.6 * pw if ends in (1, 3) else 0.3 * pw)
    S.add("F", M.arrow((0, ya + 0.25 * L, 0), (0, ya, 0), 0.02 * pw + 3, 0.15 * pw), "dark", keys=("F",),
          explode=(0, 0.9 * pw, 0))
    S.text((0.3 * pw, ya + 0.2 * L, 0), S.lab("F"), "F", "F")
    # burkulma biçimi (abartılı)
    amp = 0.08 * L
    pts = []
    for k in range(61):
        s = k / 60
        if ends == 1:
            w = math.sin(math.pi * s)
        elif ends == 2:
            w = 1 - math.cos(math.pi * s / 2)
        elif ends == 3:
            b = 4.4934
            w = (math.sin(b * s) + b * (1 - math.cos(b * s)) - b * s) / 1.0
        else:
            w = 1 - math.cos(2 * math.pi * s)
        pts.append((w, s))
    wm = max(abs(w) for w, _ in pts) or 1
    curve = [(amp * w / wm, L * s, B / 2 + 6) for w, s in pts]
    S.line(curve, "Le", "dash")
    S.line([(0, -0.05 * L, B / 2 + 6), (0, 1.05 * L, B / 2 + 6)], None, "center")
    xd = -1.6 * pw
    S.dim((xd, 0, 0), (xd, L, 0), S.lab("L"), "L")
    mid = curve[30]
    S.anchor("F", (0, ya + 0.12 * L, 0), "F")
    S.anchor("L", (xd, 0.3 * L, 0))
    S.anchor("Le", mid)
    S.anchor("sec", (B / 2, 0.85 * L, H / 2), "col")
    S.anchor("lam", (-B / 2, 0.6 * L, 0), "col")
    S.anchor("sk", (B / 2, 0.45 * L, 0), "col")
    S.anchor("sigma", (-B / 2, 0.25 * L, 0), "col")


# ================================================================ burulma
def torsion(S):
    v, r = S.v, S.r
    D, d = v["D"], v["d"]
    L = v["L"] * 1000
    S.view = (-30.0, 18.0)
    cut = (math.pi, 2.5 * math.pi) if d > 0 else (0.0, 2 * math.pi)
    shaft = M.tube((0, 0, 0), (L, 0, 0), D / 2, d / 2, 64, *cut) if d > 0 else M.cylinder((0, 0, 0), (L, 0, 0), D / 2, 64)
    S.add("shaft", shaft, "metal", keys=("D", "tau"), rel=("phi",))
    if d > 0:
        S.add("bore", M.cylinder((-1, 0, 0), (L + 1, 0, 0), d / 2 * 0.995, 48, False), "light", keys=("d",))
    w = 2.4 * D
    S.add("wall", M.box(-0.3 * D, -w, -w, 0, w, w), "dark", explode=(-1.0 * D, 0, 0))
    # uçta kol + moment oku (yay)
    S.add("hub", M.cylinder((L, 0, 0), (L + 0.4 * D, 0, 0), 0.7 * D, 48) + M.box(L + 0.05 * D, -0.15 * D, -1.8 * D,
          L + 0.35 * D, 0.15 * D, 1.8 * D), "dark", keys=("T",), explode=(0.8 * D, 0, 0))
    R = 1.2 * D
    xa = L + 0.6 * D
    arc = _torus((xa, 0, 0), R, 0.05 * D, ((0, 1, 0), (0, 0, 1)), 0.3, 1.5 * math.pi, 40)
    tip = np.array([xa, R * math.cos(1.5 * math.pi), R * math.sin(1.5 * math.pi)])
    tan = np.array([0, -math.sin(1.5 * math.pi), math.cos(1.5 * math.pi)])
    S.add("T", arc + M.cone(tip, tip + tan * 0.35 * D, 0.13 * D, 24), "dark", keys=("T",), explode=(1.2 * D, 0, 0))
    S.text((xa, R + 0.3 * D, 0), S.lab("T"), "T", "T")
    # burulma çizgisi: yüzeyde başta düz, uçta φ dönmüş (abartılı)
    phi = math.radians(min(abs(r["phi"]) * 8, 90))
    line = [(x, D / 2 * 1.005 * math.sin(math.pi / 2 - phi * x / L), D / 2 * 1.005 * math.cos(math.pi / 2 - phi * x / L))
            for x in np.linspace(0, L, 60)]
    S.line(line, "phi", "solid")
    S.line([(0, D / 2 * 1.005, 0), (L, D / 2 * 1.005, 0)], None, "dash")
    S.line([(-0.1 * L, 0, 0), (1.15 * L, 0, 0)], None, "center")
    S.dim((0, -D / 2 - 0.8 * D, 0), (L, -D / 2 - 0.8 * D, 0), S.lab("L"), "L")
    S.dim((0.15 * L, -D / 2, 0), (0.15 * L, D / 2, 0), "D", "D")
    S.anchor("T", (xa, 0, R), "T")
    S.anchor("D", (0.15 * L, 0.2 * D, 0))
    S.anchor("d", (0.6 * L, 0, d / 2) if d > 0 else (0.6 * L, 0, 0), "bore" if d > 0 else "shaft")
    S.anchor("L", (0.5 * L, -1.3 * D, 0))
    S.anchor("phi", line[-6])
    S.anchor("tau", (0.35 * L, 0, D / 2), "shaft")


# ================================================================ gerilme elemanı
def mohr(S):
    v, r = S.v, S.r
    a = 100.0
    S.view = (-22.0, 18.0)
    S.add("elem", M.box(-a / 2, -a / 2, -a / 2, a / 2, a / 2, a / 2), "metal", rel=("sx", "sy", "txy"))
    smax = max(abs(v["sx"]), abs(v["sy"]), abs(v["txy"]), 1e-9)
    rad = 3.0

    def push(name, key, p_face, n, val):
        if abs(val) < 1e-9:
            return None
        ln = 25 + 55 * abs(val) / smax
        n = np.asarray(n, float)
        p0 = np.asarray(p_face, float)
        a0, a1 = (p0, p0 + n * ln) if val > 0 else (p0 + n * ln, p0)
        return M.arrow(a0, a1, rad, 14)

    for key, n in (("sx", (1, 0, 0)), ("sy", (0, 1, 0))):
        ms = [push(key, key, np.asarray(n) * sg * a / 2 * 1.02, np.asarray(n) * sg, v[key]) for sg in (-1, 1)]
        ms = [m for m in ms if m is not None]
        if ms:
            S.add(key, M.join(ms), "dark", keys=(key,), explode=tuple(np.asarray(n, float) * 40))
    t = v["txy"]
    if abs(t) > 1e-9:
        s = 1 if t > 0 else -1
        lt = 30 + 30 * abs(t) / smax
        o = a / 2 + 8
        ms = [M.arrow((o, -s * lt / 2, 0), (o, s * lt / 2, 0), rad * 0.8, 12),
              M.arrow((-o, s * lt / 2, 0), (-o, -s * lt / 2, 0), rad * 0.8, 12),
              M.arrow((-s * lt / 2, o, 0), (s * lt / 2, o, 0), rad * 0.8, 12),
              M.arrow((s * lt / 2, -o, 0), (-s * lt / 2, -o, 0), rad * 0.8, 12)]
        S.add("txy", M.join(ms), "light", keys=("txy",))
    # asal eleman: yanında, θ_p kadar dönmüş
    cx = 2.3 * a
    th = r["tp"]
    Rz = M.rot_z(th)
    box2 = M.box(-a / 2.4, -a / 2.4, -a / 2.4, a / 2.4, a / 2.4, a / 2.4).rotated(Rz).moved((cx, 0, 0))
    S.add("princ", box2, "metal", keys=("tp",), rel=("s1", "s2"), explode=(60, 0, 0))
    e1 = Rz @ np.array([1.0, 0, 0])
    e2 = Rz @ np.array([0, 1.0, 0])
    c = np.array([cx, 0, 0])
    for key, e, val in (("s1", e1, r["s1"]), ("s2", e2, r["s2"])):
        ms = [push(key, key, c + e * sg * a / 2.4 * 1.03, e * sg, val) for sg in (-1, 1)]
        ms = [m for m in ms if m is not None]
        if ms:
            S.add(key, M.join(ms), "dark", keys=(key,), explode=(60, 0, 0))
    # Mohr dairesi: elemanın arkasında, XY düzleminde (ölçekli)
    k = 80 / max(r["R"], 1e-9)
    mc = np.array([cx / 2 + (r["c"] - r["c"]) * k, -2.4 * a, 0])
    circ = [(mc[0] + r["R"] * k * math.cos(q), mc[1] + r["R"] * k * math.sin(q), 0) for q in np.linspace(0, 2 * math.pi, 97)]
    S.line(circ, "R", "solid")
    S.line([(mc[0] - (r["R"] + abs(r["c"])) * k - 20, mc[1], 0), (mc[0] + (r["R"] + abs(r["c"])) * k + 20, mc[1], 0)], None, "center")
    S.line([(mc[0], mc[1], 0), (mc[0], mc[1] + r["R"] * k, 0)], "tmax", "dash")
    S.text((mc[0] + (r["s1"] - r["c"]) * k + 6, mc[1] + 12, 0), "σ₁", "s1")
    S.text((mc[0] + (r["s2"] - r["c"]) * k - 6, mc[1] + 12, 0), "σ₂", "s2")
    S.text((cx, a, 0), f"θ_p = {r['tp']:.1f}°", "tp", "princ")
    S.anchor("sx", (a / 2 + 40, 0, 0), "sx" if abs(v["sx"]) > 1e-9 else None)
    S.anchor("sy", (0, a / 2 + 40, 0), "sy" if abs(v["sy"]) > 1e-9 else None)
    S.anchor("txy", (a / 2 + 8, 0, 0), "txy" if abs(t) > 1e-9 else None)
    S.anchor("s1", tuple(c + e1 * (a / 2.4 + 40)), "s1" if abs(r["s1"]) > 1e-9 else None)
    S.anchor("s2", tuple(c + e2 * (a / 2.4 + 40)), "s2" if abs(r["s2"]) > 1e-9 else None)
    S.anchor("tp", (cx, a / 2.4, a / 2.4), "princ")
    S.anchor("R", circ[12])
    S.anchor("tmax", (mc[0], mc[1] + r["R"] * k * 0.6, 0))


# ================================================================ basınçlı kap
def vessel(S):
    v, r = S.v, S.r
    Di, t = v["Di"], v["t"]
    ri, ro = Di / 2, Di / 2 + t
    Lc = 2.2 * Di
    S.view = (-30.0, 20.0)

    def head(rr, z0, sg):                             # 2:1 elipsoidal başlık, z0'dan sg yönünde
        return [(rr * math.cos(q), z0 + sg * rr / 2 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 16)]

    # profil: alt tepe (eksen) → dış gövde → üst tepe → iç gövde geri → başa; çeyrek kesik (içi görünsün)
    outer_p = head(ro, 0, -1)[::-1] + head(ro, Lc, 1)
    inner_p = head(ri, Lc, 1)[::-1] + head(ri, 0, -1)
    prof = outer_p + inner_p + [outer_p[0]]
    shell = P.lathe(prof, 72, math.pi, 2.5 * math.pi)
    shell = P.place(shell, (0, 0, 0), (1, 0, 0))
    S.add("shell", shell, "metal", keys=("t", "st", "sa"), rel=("stl", "sr"))
    # sıvı (iç hacim) açık renk, basınç
    fill = P.lathe([(0, -ri / 2 + 2)] + [(rr * 0.99, z) for rr, z in head(ri, 0, -1)[::-1]][1:]
                   + [(rr * 0.99, z) for rr, z in head(ri, Lc, 1)][:-1] + [(0, Lc + ri / 2 - 2)], 48, math.pi, 2.5 * math.pi)
    S.add("fluid", P.place(fill, (0, 0, 0), (1, 0, 0)), "light", keys=("p",))
    # semerler
    for x in (0.2 * Lc, 0.8 * Lc):
        sd = M.box(x - 0.06 * Di, -ro - 0.35 * Di, -0.45 * Di, x + 0.06 * Di, -0.55 * ro, 0.45 * Di) \
            + M.box(x - 0.15 * Di, -ro - 0.4 * Di, -0.55 * Di, x + 0.15 * Di, -ro - 0.35 * Di, 0.55 * Di)
        S.add(f"saddle{x:.0f}", sd, "dark", explode=(0, -0.4 * Di, 0))
    # nozul
    S.add("nozzle", M.tube((Lc * 0.5, ro * 0.9, 0), (Lc * 0.5, ro + 0.25 * Di, 0), 0.08 * Di, 0.065 * Di, 32)
          + M.tube((Lc * 0.5, ro + 0.25 * Di, 0), (Lc * 0.5, ro + 0.29 * Di, 0), 0.14 * Di, 0.065 * Di, 32), "dark",
          explode=(0, 0.3 * Di, 0))
    S.line([(-0.5 * Di, 0, 0), (Lc + 0.5 * Di, 0, 0)], None, "center")
    S.dim((Lc * 0.65, -ri, 0), (Lc * 0.65, ri, 0), S.lab("Di"), "Di")
    # gerilme okları kabuk üstünde küçük eleman
    xe = 0.35 * Lc
    S.add("sa", M.arrow((xe + 0.1 * Di, ro + 4, 0), (xe + 0.3 * Di, ro + 4, 0), 4, 18)
          + M.arrow((xe - 0.1 * Di, ro + 4, 0), (xe - 0.3 * Di, ro + 4, 0), 4, 18), "dark", keys=("sa",),
          explode=(0, 0.2 * Di, 0))
    S.add("st", M.arrow((xe, ro + 4, 0.1 * Di), (xe, ro + 4, 0.3 * Di), 4, 18)
          + M.arrow((xe, ro + 4, -0.1 * Di), (xe, ro + 4, -0.3 * Di), 4, 18), "dark", keys=("st", "stl"),
          explode=(0, 0.2 * Di, 0))
    S.text((xe + 0.32 * Di, ro + 20, 0), "σ_a", "sa", "sa")
    S.text((xe, ro + 20, 0.34 * Di), "σ_t", "st", "st")
    S.anchor("p", (0.7 * Lc, -0.3 * ri, 0), "fluid")
    S.anchor("Di", (Lc * 0.65, 0.4 * ri, 0))
    S.anchor("t", (0.55 * Lc, ro * math.cos(math.radians(30)), ro * math.sin(math.radians(30))), "shell")
    S.anchor("st", (xe, ro + 4, 0.25 * Di), "st")
    S.anchor("sa", (xe + 0.25 * Di, ro + 4, 0), "sa")
    S.anchor("stl", (0.9 * Lc, ri, 0), "shell")
    S.anchor("sr", (0.9 * Lc, 0, -ri), "shell")


# ================================================================ boru hattı
def pipe_system(S):
    v, r = S.v, S.r
    dz = v["dz"]
    rp = 30.0
    S.view = (-34.0, 22.0)
    h = max(-600, min(1600, dz * 80))
    T = 500.0
    # depolar
    S.add("tank1", M.box(-T, -T * 0.8, -T / 2, 0, 0, T / 2) + M.box(-T, 0, -T / 2, -T + 10, 60, T / 2), "dark",
          explode=(-300, 0, 0))
    S.add("water1", M.box(-T + 10, -T * 0.8 + 10, -T / 2 + 10, -10, -60, T / 2 - 10), "light", keys=("Q",))
    xu = 2600
    S.add("tank2", M.box(xu, h - T * 0.4, -T / 2, xu + T, h + T * 0.4, T / 2), "dark", explode=(300, 0, 0))
    S.add("water2", M.box(xu + 10, h - T * 0.4 + 10, -T / 2 + 10, xu + T - 10, h + T * 0.2, T / 2 - 10), "light")
    yp = -T * 0.8 + 120
    # pompa
    xp = 400
    pump = M.cylinder((xp, yp, -90), (xp, yp, 60), 140, 48) + P.motor(220, 420, (xp, yp, -110), (0, 0, -1), feet=False)
    S.add("pump", pump, "metal", keys=("H",), explode=(0, 0, -300))
    S.text((xp, yp + 200, 0), S.lab("H"), "H", "pump")
    # hat: depo → pompa → x1 → dirsek → yukarı → dirsek → üst depo
    x1 = 1600
    yt = h - T * 0.2
    r_e = 2.5 * rp
    segs = [M.cylinder((0, yp, 0), (xp - 140, yp, 0), rp, 32), M.cylinder((xp + 140, yp, 0), (x1 - r_e, yp, 0), rp, 32),
            M.cylinder((x1, yp + r_e, 0), (x1, yt - r_e, 0), rp, 32), M.cylinder((x1 + r_e, yt, 0), (xu, yt, 0), rp, 32)]
    S.add("pipe", M.join(segs), "metal", keys=("d", "L"))
    elb = _torus((x1 - r_e, yp + r_e, 0), r_e, rp, ((1, 0, 0), (0, 1, 0)), -math.pi / 2, 0, 16) \
        + _torus((x1 + r_e, yt - r_e, 0), r_e, rp, ((1, 0, 0), (0, 1, 0)), math.pi / 2, math.pi, 16)
    S.add("elbows", elb, "dark", keys=("n_elb",))
    valves = []
    for (x, y, vert) in ((900, yp, False), (2100, yt, False)):
        body = M.cylinder((x - 70, y, 0), (x + 70, y, 0), rp * 1.5, 32) + M.cylinder((x, y, 0), (x, y + 140, 0), 10, 16)
        body = body + _torus((x, y + 150, 0), 50, 6, ((1, 0, 0), (0, 0, 1)), 0, 2 * math.pi, 32)
        valves.append(body)
    S.add("valves", M.join(valves), "dark", keys=("n_valve",), explode=(0, 120, 0))
    S.add("check", M.cylinder((1250, yp, 0), (1350, yp, 0), rp * 1.6, 6), "dark", keys=("n_valve",))
    S.add("flow", M.arrow((650, yp + 90, 0), (820, yp + 90, 0), 6, 30), "light", keys=("Q",))
    if abs(dz) > 1e-6:
        S.dim((xu + T + 120, -60, 0), (xu + T + 120, h + T * 0.2, 0), S.lab("dz"), "dz")
    S.anchor("Q", (735, yp + 90, 0), "flow")
    S.anchor("d", (1100, yp + rp, 0), "pipe")
    S.anchor("L", (1900, yt + rp, 0), "pipe")
    S.anchor("dz", (xu + T + 120, (h + T * 0.2 - 60) / 2, 0))
    S.anchor("n_elb", (x1, yp + r_e, rp), "elbows")
    S.anchor("n_valve", (900, yp + 150, 0), "valves")
    S.anchor("H", (xp, yp + 140, 0), "pump")
    S.anchor("hf", (x1, (yp + yt) / 2, rp), "pipe")
    S.text((x1 + 60, (yp + yt) / 2, 0), S.lab("hf"), "hf", "pipe")


# ================================================================ debi ölçer
def orifice(S):
    v, r = S.v, S.r
    D, dd, kind = v["D"], v["dd"], round(v["kind"])
    R, rd = D / 2, dd / 2
    t = max(0.06 * D, 3)
    S.view = (-32.0, 18.0)
    Lp = 4 * D
    cut = (math.pi, 2.5 * math.pi)
    S.add("pipe_in", M.tube((-Lp, 0, 0), (-0.25 * D, 0, 0), R + t, R, 64, *cut), "metal", keys=("D",))
    if kind == 3:                                     # venturi: 21° yakınsak, boğaz, 7° ıraksak (Z ekseninde, sonra x'e)
        lc = (R - rd) / math.tan(math.radians(10.5))
        ld = (R - rd) / math.tan(math.radians(3.5))
        zc0 = -0.25 * D
        prof_o = [(R + t, zc0), (rd + t, zc0 + lc), (rd + t, zc0 + lc + D), (R + t, zc0 + lc + D + ld)]
        z_end = zc0 + lc + D + ld
        prof = prof_o + [(R, z_end), (rd, zc0 + lc + D), (rd, zc0 + lc), (R, zc0), prof_o[0]]
        body = P.place(P.lathe(prof[::-1], 64, *cut), (0, 0, 0), (1, 0, 0))
        S.add("meter", body, "dark", keys=("dd", "beta"))
        S.add("pipe_out", M.tube((z_end, 0, 0), (z_end + Lp, 0, 0), R + t, R, 64, *cut), "metal", keys=("D",))
        xt = zc0 + lc + D / 2
    else:
        fl = R + t + 0.45 * D
        plate = P.lathe([(rd, -0.02 * D), (fl * 0.95, -0.02 * D), (fl * 0.95, 0.02 * D), (rd + 0.02 * D, 0.02 * D),
                         (rd, -0.02 * D)][::-1], 64, *cut)
        if kind == 2:                                 # ISA 1932 lüle: yuvarlak giriş
            nz = [(R, -0.24 * D)] + [(R - (R - rd) * math.sin(math.pi / 2 * k / 10), -0.24 * D + 0.18 * D * k / 10)
                                       for k in range(1, 11)] + [(rd, 0.2 * D), (rd + 0.02 * D, 0.2 * D), (R, -0.24 * D)]
            plate = plate + P.lathe(nz[::-1], 64, *cut)
        S.add("meter", P.place(plate, (0, 0, 0), (1, 0, 0)), "dark", keys=("dd", "beta"))
        S.add("pipe_out", M.tube((0.25 * D, 0, 0), (Lp, 0, 0), R + t, R, 64, *cut), "metal", keys=("D",))
        flanges = P.flange(R + t, fl, 0.22 * D, 8, 0.05 * D, (-0.25 * D, 0, 0), (1, 0, 0), rb=fl - 0.15 * D) \
            + P.flange(R + t, fl, 0.22 * D, 8, 0.05 * D, (0.03 * D, 0, 0), (1, 0, 0), rb=fl - 0.15 * D)
        S.add("flanges", flanges, "metal", explode=(0, 0, 0))
        xt = 0.0
    # basınç alma uçları ve fark basınç ölçer
    xa, xb = (-0.6 * D, xt) if kind == 3 else (-0.18 * D, 0.18 * D)
    ya = R + t + 0.6 * D + (0.0 if kind == 3 else 0.2 * D)
    taps = M.cylinder((xa, R, 0), (xa, ya, 0), 0.03 * D + 1, 16) + M.cylinder((xb, R if kind != 3 else rd, 0), (xb, ya, 0), 0.03 * D + 1, 16)
    dp = M.box(xa - 0.1 * D, ya, -0.12 * D, xb + 0.1 * D, ya + 0.3 * D, 0.12 * D)
    S.add("dp", taps + dp, "dark", keys=("dp",), explode=(0, 0.5 * D, 0))
    S.text(((xa + xb) / 2, ya + 0.45 * D, 0), S.lab("dp"), "dp", "dp")
    S.add("flow", M.arrow((-Lp + 0.3 * D, 0, 0), (-Lp + 1.5 * D, 0, 0), 0.03 * D + 1, 0.2 * D), "light", keys=("Q",))
    S.line([(-Lp - 0.2 * D, 0, 0), (Lp + (3 * D if kind == 3 else 0) + 0.2 * D, 0, 0)], None, "center")
    S.dim((-2 * D, -R, 0), (-2 * D, R, 0), S.lab("D"), "D")
    S.anchor("Q", (-Lp + 0.9 * D, 0, 0), "flow")
    S.anchor("D", (-2 * D, 0.5 * R, 0))
    S.anchor("dd", (xt, rd, 0), "meter")
    S.anchor("dp", ((xa + xb) / 2, ya + 0.3 * D, 0), "dp")
    S.anchor("beta", (xt, -rd, 0), "meter")
    S.anchor("loss", (2.5 * D + (3 * D if kind == 3 else 0), R + t, 0), "pipe_out")


STRENGTH_SCENES = {"beam": beam, "column": column, "torsion": torsion, "combined": mohr, "vessel": vessel,
                   "pipe_system": pipe_system, "orifice": orifice}
