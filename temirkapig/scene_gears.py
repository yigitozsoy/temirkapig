"""Dişli sahneleri (3B): düz / helisel / konik çift, planet takımı, diferansiyel, konik–helisel redüktör, şanzıman.

Dişliler gerçek evolvent profilli (mesh.gear_outline / gear_solid); birbirine geçecek fazda kurulur ve
`motion` ile çevrim oranlarına göre döner (görüntüleyicide Oynat). Yazı az: numaralı balonlar, eksen çizgileri,
kuvvet okları; seçilen parçanın değerleri büyük etikette (S.info)."""
import math

import numpy as np

from . import mesh as M
from .calc import gears as G
from .calc.base import fmt

TAU = 2 * math.pi
EX, EY, EZ = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])


# ---------------------------------------------------------------- yardımcılar
def _v(x):
    return np.asarray(x, float)


def _unit(x):
    x = _v(x)
    return x / (np.linalg.norm(x) or 1)


def local_angle(axis, d):
    """d yönünün, axis eksenli dişlinin yerel düzlemindeki açısı (mesh.frame ile aynı çerçeve)."""
    F = M.frame(axis)
    q = F.T @ _v(d)
    return math.atan2(q[1], q[0])


def spin(center, axis, rate):
    c, ax = _v(center), _unit(axis)

    def f(ph):
        R = M.axis_rot(ax, rate * ph)
        return R, c - R @ c
    return f


def place(mesh, center, axis):
    return mesh.rotated(M.frame(axis)).moved(_v(center))


def roll_rate(a1, a2, P, rate1):
    """P noktasında yuvarlanan iki dişli: a1 ekseninde rate1 dönen → a2 eksenindekinin hızı."""
    v1, v2 = np.cross(a1, P), np.cross(a2, P)
    return rate1 * float(v1 @ v2) / float(v2 @ v2)


def gear_body(z, mn, alpha, b, beta=0.0, hand=1, bore=None, phase=0.0, herring=False, web=True):
    """Yerel dişli (eksen +z, z ∈ [−b/2, b/2]). Büyük dişlide jant + gövde + göbek (dolu disk değil)."""
    be = math.radians(beta)
    mt = mn / math.cos(be)
    at = math.atan(math.tan(math.radians(alpha)) / math.cos(be))
    O = M._rot2(M.gear_outline(z, mt, at, mn=mn), phase)
    rp = mt * z / 2
    rf = rp - 1.25 * mn
    bore = bore or max(0.2 * rp, 1.2 * mn)
    hub = max(1.75 * bore, bore + 2 * mn)
    rim = rf - max(1.6 * mn, 0.08 * rp)
    lighten = web and rim > hub + 3 * mn and rp > 40
    inner = rim if lighten else bore
    tw = hand * b * math.tan(be) / rp if be else 0.0
    layers = min(36, max(6, int(abs(tw) / 0.02))) if tw else 1
    if herring and tw:
        teeth = (M.gear_solid(O, -b / 2, 0, inner, twist=-tw / 2, twist0=tw / 2, layers=layers // 2 + 2)
                 + M.gear_solid(O, 0, b / 2, inner, twist=tw / 2, layers=layers // 2 + 2))
    else:
        teeth = M.gear_solid(O, -b / 2, b / 2, inner, twist=tw, twist0=-tw / 2, layers=layers)
    if not lighten:
        return teeth, bore
    t = max(0.22 * b, 1.5 * mn)
    body = (M.tube((0, 0, -t / 2), (0, 0, t / 2), rim + 0.01, hub - 0.01, 96)
            + M.tube((0, 0, -b / 2 - 0.12 * b), (0, 0, b / 2 + 0.12 * b), hub, bore, 64))
    return teeth + body, bore


def bevel_body(z, m, alpha, b, delta, Re, phase=0.0, bore=None):
    """Yerel konik dişli: arka yüz z = 0, dişler +z yönünde tepeye (z = Re·cos δ) doğru daralır."""
    O = M._rot2(M.gear_outline(z, m, math.radians(alpha)), phase)
    rp = m * z / 2
    bore = bore or max(0.2 * rp, 1.2 * m)
    teeth = M.bevel_solid(O, rp, delta, Re, b, bore)
    rf = rp - 1.25 * m
    hub_r = max(min(0.55 * rf, rf - 1.5 * m), bore + 1.5 * m)
    hub = M.tube((0, 0, -0.45 * b), (0, 0, 0.01), hub_r, bore, 64)
    return teeth + hub, bore


def bevel_gear(S, name, z, m, alpha, b, delta, Re, apex, axis_in, phase, **kw):
    """Tepe noktası `apex`, `axis_in` tepeye bakan eksen. Arka yüz merkezini döndürür."""
    ax = _unit(axis_in)
    back = _v(apex) - ax * Re * math.cos(delta)
    body, bore = bevel_body(z, m, alpha, b, delta, Re, phase)
    S.add(name, place(body, back, ax), **kw)
    return back, bore


def bevel_pair(S, z1, z2, m, alpha, b, Sig, apex, R0, rate1, p_kw, g_kw, names=("pinion", "gear")):
    """Kesişen eksenli konik çift. Kanonik çerçevede pinyon ekseni +x, çark (cos Σ, sin Σ, 0); R0 dünyaya taşır."""
    de1, de2, D1, D2, Re, dm1, dm2 = G._bevel_geo(m, z1, z2, b, Sig)
    R0 = _v(R0)
    S_ = math.radians(Sig)
    a1, a2 = R0 @ EX, R0 @ _v((math.cos(S_), math.sin(S_), 0))
    g = R0 @ _v((-math.cos(de1), -math.sin(de1), 0))
    apex = _v(apex)
    P = g * (Re - b / 2)
    ph1 = local_angle(a1, g - (g @ a1) * a1)
    ph2 = local_angle(a2, g - (g @ a2) * a2) + math.pi / z2
    rate2 = roll_rate(a1, a2, P, rate1)
    back1, bore1 = bevel_gear(S, names[0], z1, m, alpha, b, de1, Re, apex, a1, ph1,
                              motion=spin(apex, a1, rate1), **p_kw)
    back2, bore2 = bevel_gear(S, names[1], z2, m, alpha, b, de2, Re, apex, a2, ph2,
                              motion=spin(apex, a2, rate2), **g_kw)
    return {"a1": a1, "a2": a2, "g": g, "P": apex + P, "back1": back1, "back2": back2, "bore1": bore1,
            "bore2": bore2, "rate2": rate2, "Re": Re, "de1": de1, "de2": de2}


def _perp(d, ax):
    d, ax = _v(d), _unit(ax)
    return d - (d @ ax) * ax


def _angle_dir(axis, d):
    return local_angle(axis, _perp(d, axis))


def has_tooth(theta, phase, z):
    """Dış dişlinin `theta` yerel açısında diş mi (yoksa boşluk mu) var."""
    step = TAU / z
    f = ((theta - phase) / step) % 1.0
    return f < 0.25 or f > 0.75


def shaft(S, name, p0, p1, r, rate=0.0, axis=None, **kw):
    p0, p1 = _v(p0), _v(p1)
    ax = _unit(p1 - p0) if axis is None else _unit(axis)
    S.add(name, M.cylinder(p0, p1, r, 40), "dark", motion=spin(p0, ax, rate) if rate else None, **kw)


def bearing(S, name, c, axis, d, D, B, **kw):
    ax, c = _unit(axis), _v(c)
    p0, p1 = c - ax * B / 2, c + ax * B / 2
    t = (D - d) / 2
    S.add(name, M.tube(p0, p1, D / 2, D / 2 - 0.3 * t, 64) + M.tube(p0, p1, d / 2 + 0.3 * t, d / 2, 64)
          + M.tube(p0 + ax * 0.15 * B, p1 - ax * 0.15 * B, D / 2 - 0.3 * t, d / 2 + 0.3 * t, 64), "light", **kw)


def force(S, P, d, L, key, follow=None):
    P = _v(P)
    S.line([P, P + _unit(d) * L], key, "force", follow)


def center_line(S, p0, p1, follow=None):
    S.line([_v(p0), _v(p1)], None, "center", follow)


def _lab(S, *keys):
    return "  ·  ".join(S.lab(k) for k in keys)


# ---------------------------------------------------------------- düz / helisel çift
def _pair(S, helical):
    S.zoom = 1.2
    v, r = S.v, S.r
    z1, z2 = round(v["z1"]), round(v["z2"])
    mn = v["mn"] if helical else v["m"]
    beta = v["beta"] if helical else 0.0
    hand_i = round(v["hand"]) if helical else 0
    herring = hand_i == 2
    h1 = -1 if hand_i == 0 else 1
    b, al = v["b"], v["alpha"]
    d1, d2, a = r["d1"], r["d2"], r["a"]
    rp1, rp2 = d1 / 2, d2 / 2
    c1, c2 = _v((0, 0, 0)), _v((a, 0, 0))
    ax = EZ
    ph1 = local_angle(ax, c2 - c1)
    ph2 = local_angle(ax, c1 - c2) + math.pi / z2
    rate2 = -z1 / z2
    S.view = (-42.0, 20.0)
    ex = 0.35 * a
    pin, bore1 = gear_body(z1, mn, al, b, beta, h1, phase=ph1, herring=herring)
    gear, bore2 = gear_body(z2, mn, al, b, beta, -h1, phase=ph2, herring=herring)
    S.add("pinion", place(pin, c1, ax), "metal", keys=("d1",), rel=("z1", "da1", "df1", "db1", "zv1", "sF1"),
          explode=(-ex, 0, 0.9 * b), motion=spin(c1, ax, 1.0))
    S.add("gear", place(gear, c2, ax), "metal", keys=("d2",), rel=("z2", "da2", "df2", "db2", "zv2", "sF2"),
          explode=(ex, 0, 0.9 * b), motion=spin(c2, ax, rate2))
    L1, L2 = 2.4 * b + 0.6 * rp1, 1.6 * b + 0.3 * rp2
    shaft(S, "shaft1", c1 - ax * L1, c1 + ax * 0.75 * b, bore1 * 0.98, 1.0, ax, keys=("T1",), rel=("n1", "P"),
          explode=(-ex, 0, -0.9 * b))
    shaft(S, "shaft2", c2 - ax * L2, c2 + ax * 0.75 * b, bore2 * 0.98, rate2, ax, keys=("T2",), rel=("n2",),
          explode=(ex, 0, -0.9 * b))
    for nm, c, bo, L, sx in (("b1", c1, bore1, L1, -ex), ("b2", c2, bore2, L2, ex)):
        bw = max(0.5 * b, 2 * bo)
        bearing(S, nm + "a", c - ax * (b / 2 + 0.35 * b + bw / 2), ax, 2 * bo, 2 * bo * 1.9, bw * 0.6,
                explode=(sx, 0, -1.6 * b))
        bearing(S, nm + "b", c - ax * (L - 0.25 * b), ax, 2 * bo, 2 * bo * 1.9, bw * 0.6, explode=(sx, 0, -2.4 * b))
    # eksenler
    for c, rr, L, fol in ((c1, rp1, L1, "pinion"), (c2, rp2, L2, "gear")):
        center_line(S, c - ax * (L + 0.1 * b), c + ax * (0.9 * b))
    # kuvvetler (pinyona etkiyen), ön yüzün önünde
    zf = b / 2 + 0.8 * mn
    P = c1 + EX * rp1 + ax * zf
    Fs = [("Ft", r["Ft"], -EY), ("Fr", r["Fr"], -EX)]
    if helical and not herring:
        Fs.append(("Fa", r["Fa"], ax * (-h1)))
    Fmax = max(F for _k, F, _d in Fs) or 1
    Lmax = max(1.1 * rp1, 0.3 * a)
    for k, F, d in Fs:
        force(S, P, d, Lmax * max(F / Fmax, 0.12), k)
    S.anchor("Ft", P + (-EY) * Lmax * 0.7)
    S.anchor("Fr", P + (-EX) * Lmax * max(r["Fr"] / Fmax, 0.12) * 0.7)
    if helical and not herring:
        S.anchor("Fa", P + ax * (-h1) * Lmax * max(r["Fa"] / Fmax, 0.12) * 0.8)
    yd = max(rp1, rp2) + 4 * mn
    S.dim((0, yd, zf), (a, yd, zf), S.lab("a"), "a")
    for c, rr in ((c1, rp1 + mn), (c2, rp2 + mn)):
        S.line([(c[0], rr + mn, zf), (c[0], yd + mn, zf)], "a", "ext")
    S.anchor("a", (a * 0.5, yd, zf))
    S.anchor("d1", c1 + ax * (b / 2 + 0.75 * b * 0.0), "pinion")
    S.anchor("d2", c2 + ax * (b / 2), "gear")
    S.anchor("T1", c1 - ax * L1, "shaft1")
    S.anchor("T2", c2 - ax * L2, "shaft2")
    zk = "z1", "z2"
    S.info["d1"] = f"{S.lab(zk[0])}  ·  {S.lab('d1')}"
    S.info["d2"] = f"{S.lab(zk[1])}  ·  {S.lab('d2')}"
    S.info["T1"] = _lab(S, "n1", "T1")
    S.info["T2"] = _lab(S, "n2", "T2")
    if helical:
        hs = (("sol", "sağ"), ("sağ", "sol"), ("ok", "ok"))[hand_i]
        S.info["d1"] += f"  ·  β = {fmt(beta, S.is_tr)}° {hs[0] if S.is_tr else ''}".rstrip()
        S.info["d2"] += f"  ·  {hs[1] if S.is_tr else ''}".rstrip(" ·")


def spur(S):
    _pair(S, False)


def helical(S):
    _pair(S, True)


# ---------------------------------------------------------------- konik çift
def bevel(S):
    S.zoom = 1.2
    v, r = S.v, S.r
    z1, z2, m, b, Sig, al = round(v["z1"]), round(v["z2"]), v["m"], v["b"], v["sigma"], v["alpha"]
    S.view = (-34.0, 22.0)
    # kanonik: pinyon +x, çark (cos Σ, sin Σ): Σ = 90° → çark ekseni +y (yatay çark, dişler yukarı)
    info = bevel_pair(S, z1, z2, m, al, b, Sig, (0, 0, 0), np.eye(3), 1.0,
                      dict(kind="metal", keys=("dm1",), rel=("d1", "da1", "zv1", "delta1", "sF1")),
                      dict(kind="metal", keys=("dm2",), rel=("d2", "da2", "zv2", "delta2", "sF2")))
    a1, a2, Re = info["a1"], info["a2"], info["Re"]
    ex = 0.45 * Re
    S.parts[-2].explode = (-a1 * ex).astype(np.float32)
    S.parts[-1].explode = (-a2 * ex).astype(np.float32)
    L1 = 0.9 * Re
    shaft(S, "shaft1", info["back1"] - a1 * L1, info["back1"] + a1 * 0.3 * b, info["bore1"] * 0.98, 1.0, a1,
          keys=("T1",), rel=("n1",), explode=-a1 * ex * 1.8)
    shaft(S, "shaft2", info["back2"] - a2 * 0.7 * Re, info["back2"] + a2 * 0.3 * b, info["bore2"] * 0.98,
          info["rate2"], a2, keys=("T2",), rel=("n2",), explode=-a2 * ex * 1.8)
    for p0, ax, L in ((info["back1"], a1, L1), (info["back2"], a2, 0.7 * Re)):
        center_line(S, p0 - ax * L, p0 + ax * (Re * 1.05))
    # bölüm konileri (seçilince)
    g = info["g"]
    for ax, de in ((a1, info["de1"]), (a2, info["de2"])):
        S.line([(0, 0, 0), g * Re], "Re", "hidden")
    S.dim((0, 0, 0), g * Re, S.lab("Re"), "Re")
    S.anchor("Re", g * Re * 0.55)
    Pm = info["P"]
    Ft_d = -np.cross(a1, Pm)
    Fr_d = -(Pm - (Pm @ a1) * a1)
    Fa_d = -a1
    Fs = [("Ft", r["Ft"], Ft_d), ("Fr", r["Fr"], Fr_d), ("Fa", r["Fa"], Fa_d)]
    Fmax = max(F for _k, F, _d in Fs) or 1
    Lmax = 0.5 * Re
    for k, F, d in Fs:
        force(S, Pm, d, Lmax * max(F / Fmax, 0.12), k)
        S.anchor(k, Pm + _unit(d) * Lmax * max(F / Fmax, 0.12) * 0.75)
    S.anchor("dm1", info["back1"] - a1 * 0.45 * b, "pinion")
    S.anchor("dm2", info["back2"] - a2 * 0.45 * b, "gear")
    S.anchor("T1", info["back1"] - a1 * L1, "shaft1")
    S.anchor("T2", info["back2"] - a2 * 0.7 * Re, "shaft2")
    S.info["dm1"] = _lab(S, "z1", "delta1", "dm1")
    S.info["dm2"] = _lab(S, "z2", "delta2", "dm2")
    S.info["T1"] = _lab(S, "n1", "T1")
    S.info["T2"] = _lab(S, "n2", "T2")


# ---------------------------------------------------------------- planet takımı
def planetary(S):
    S.zoom = 1.2
    v, r = S.v, S.r
    zs, zp, N, m, b = round(v["zs"]), round(v["zp"]), max(1, round(v["N"])), v["m"], v["b"]
    zr = zs + 2 * zp
    mode = min(2, max(0, round(v["mode"])))
    al = 20.0
    a = r["a"]
    rpp, rr = m * zp / 2, m * zr / 2
    ns, nc, nr = r["ns"], r["nc"], r["nr"]
    nmax = max(abs(ns), abs(nc), abs(nr)) or 1
    ws, wc, wr = ns / nmax, nc / nmax, nr / nmax
    wp = wc + r["np"] / nmax
    S.view = (-48.0, 22.0)
    ax = EZ
    sun, sbore = gear_body(zs, m, al, b, phase=0.0, web=False)
    S.add("sun", sun, "metal", keys=("ds",), rel=("zs", "ns"), explode=(0, 0, 3.2 * b),
          motion=spin((0, 0, 0), ax, ws))
    shaft(S, "sun_shaft", (0, 0, -0.2 * b), (0, 0, 2.6 * b), sbore * 0.98, ws, ax, keys=("ds",),
          explode=(0, 0, 3.2 * b))
    step_s, step_p = TAU / zs, TAU / zp
    pins_r = max(0.32 * rpp, 0.9 * m)
    t_ring = max(2.5 * m, 0.08 * rr)
    rph = None
    for k in range(N):
        th = TAU * k / N
        sig = (th + step_s / 2) % step_s - step_s / 2          # güneşin θ'daki en yakın diş merkezine uzaklığı
        php = th + math.pi + sig * zs / zp - step_p / 2
        c0 = _v((a * math.cos(th), a * math.sin(th), 0))
        body, _ = gear_body(zp, m, al, b, phase=php, bore=pins_r * 1.02, web=False)
        R0c = c0.copy()

        def mot(ph, c0=R0c):
            Rc = M.axis_rot(ax, wc * ph)
            Rp = M.axis_rot(ax, wp * ph)
            return Rp, Rc @ c0 - Rp @ c0
        S.add(f"planet{k}", body.moved(c0), "metal", keys=("dp",), rel=("zp", "np"),
              explode=(0.25 * a * math.cos(th), 0.25 * a * math.sin(th), 1.7 * b), motion=mot)
        pin = M.cylinder(c0 + ax * (-b / 2 - 0.9 * t_ring), c0 + ax * (b / 2 + 0.15 * b), pins_r, 32)
        S.add(f"pin{k}", pin, "dark", keys=("nc",), explode=(0, 0, -1.4 * b),
              motion=spin((0, 0, 0), ax, wc))
        if k == 0:
            nearest = min((php + j * step_p for j in range(-zp, zp + 1)), key=lambda x: abs(x - th))
            rph = th + (nearest - th) * zp / zr
    O = M._rot2(M.gear_outline(zr, m, math.radians(al), internal=True), rph or 0.0)
    ring = M.gear_solid(O, -b / 2, b / 2, rr + 1.25 * m + t_ring, internal=True)
    ring += M.tube((0, 0, -b / 2 - 0.25 * b), (0, 0, -b / 2), rr + 1.25 * m + t_ring, rr + 0.3 * m, 128)
    S.add("ring", ring, "metal", keys=("dr",), rel=("zr", "nr"), explode=(0, 0, 0), motion=spin((0, 0, 0), ax, wr))
    # taşıyıcı: arkada üçgen / yıldız yerine disk + çıkış mili
    cz0, cz1 = -b / 2 - 0.25 * b - 0.6 * t_ring - 0.35 * b, -b / 2 - 0.25 * b - 0.6 * t_ring
    car = M.tube((0, 0, cz0), (0, 0, cz1), a + rpp * 0.55, sbore * 1.1, 128)
    S.add("carrier", car, "dark", keys=("nc",), rel=("n_out",) if mode != 1 else (), explode=(0, 0, -1.4 * b),
          motion=spin((0, 0, 0), ax, wc))
    out_r = max(sbore * 1.25, 0.25 * a)
    out_key = "n_out" if mode != 1 else "nc"
    S.add("out_shaft", M.cylinder((0, 0, cz0 - 2.4 * b), (0, 0, cz0 + 0.01), out_r, 48), "dark",
          keys=(out_key,), rel=("T_out",), explode=(0, 0, -2.6 * b), motion=spin((0, 0, 0), ax, wc))
    center_line(S, (0, 0, cz0 - 2.6 * b), (0, 0, 2.9 * b))
    S.anchor("ds", (0, 0, 2.6 * b), "sun_shaft")
    S.anchor("dp", (a, 0, b / 2), "planet0")
    S.anchor("dr", (0, rr + 1.25 * m + t_ring, b / 2), "ring")
    S.anchor("nc", (0, 0, cz0), "carrier")
    S.anchor("n_out", (0, 0, cz0 - 2.4 * b), "out_shaft")
    S.info["ds"] = _lab(S, "zs", "ns")
    S.info["dp"] = f"{S.lab('zp')}  ·  N = {N}  ·  {S.lab('np')}"
    S.info["dr"] = _lab(S, "zr", "nr")
    S.info["nc"] = _lab(S, "nc")
    S.info["n_out"] = _lab(S, "i", "n_out", "T_out")


# ---------------------------------------------------------------- diferansiyel
def differential(S):
    S.zoom = 1.2
    v, r = S.v, S.r
    zp, zr, zsat, zside = (round(v[k]) for k in ("zp", "zr", "zsat", "zside"))
    m = 5.0
    al = 20.0
    S.view = (-38.0, 24.0)
    nin = v["n_in"] or 1.0
    wc = r["nc"] / nin
    # halka (çember) + pinyon: pinyon ekseni −z (önden gelir), çember ekseni +x (aks yönü)
    R0 = np.stack([-EZ, EX, -EY], axis=1)
    b = 0.16 * m * zr
    de1, de2, D1, D2, Re, _dm1, _dm2 = G._bevel_geo(m, zp, zr, min(b, m * zr * 0.18), 90)
    b = min(b, Re / 3.2)
    info = bevel_pair(S, zp, zr, m, al, b, 90, (0, 0, 0), R0, 1.0,
                      dict(kind="metal", keys=("zp",), rel=("i0",), explode=(0, 0, 0.55 * Re)),
                      dict(kind="metal", keys=("zr",), rel=("i0", "nc"), explode=(-0.45 * Re, 0, 0)),
                      names=("pinion", "ring"))
    rc = info["rate2"]                                   # kutunun gerçek dönüş yönü ve oranı (pinyon = 1)
    xb = info["back2"][0]
    a1 = info["a1"]
    shaft(S, "prop", info["back1"] - a1 * 0.9 * Re, info["back1"] + a1 * 0.2 * b, info["bore1"] * 0.98, 1.0, a1,
          keys=("zp",), explode=(0, 0, 1.0 * Re))
    # kutu ve satelit takımı
    rr = m * zr / 2
    ms = 0.62 * rr / zside
    Rin = ms * zside / 2 / math.sin(math.atan(zside / zsat)) * 1.0
    C = _v((xb + 0.8 * rr, 0, 0))
    Rcase = 1.18 * Rin + 2 * ms
    bs = 0.3 * Rin
    ds_, dsat = math.atan(zside / zsat), math.atan(zsat / zside)
    Re_s = ms * zside / (2 * math.sin(ds_))
    bs = min(bs, Re_s / 3.2)
    nL, nR, nc = r["nL"], r["nR"], r["nc"] or 1e-9
    wL, wR = rc * nL / nc, rc * nR / nc
    # yan dişliler: sol (tepeye +x), sağ (tepeye −x)
    gL = _unit(_v((-math.cos(ds_), 0, math.sin(ds_))))     # sol yan dişli – ön satelit temas doğrusu (C'den)
    gR = gL * _v((-1, 1, 1))
    phL = local_angle(EX, EZ)                               # sol yan dişlinin dişi öne (ön satelite) bakar
    ph_s0 = local_angle(-EZ, _perp(gL, EZ)) + math.pi / zsat
    tR = _angle_dir(-EZ, gR)
    phR = local_angle(-EX, EZ) + (math.pi / zside if has_tooth(tR, ph_s0, zsat) else 0.0)
    tL1 = _angle_dir(EX, -EZ)
    ph_s1 = local_angle(EZ, _perp(gL * _v((1, 1, -1)), EZ)) + (0.0 if not has_tooth(tL1, phL, zside)
                                                               else math.pi / zsat)
    sides = []
    for nm, ax, w, key in (("sideL", EX, wL, "nL"), ("sideR", -EX, wR, "nR")):
        ph = phL if nm == "sideL" else phR
        back, bore = bevel_gear(S, nm, zside, ms, al, bs, ds_, Re_s, C, ax, ph, kind="metal", keys=(key,),
                                rel=("zside",), explode=-ax * 0.9 * Rcase, motion=spin(C, EX, w))
        sides.append((back, bore, ax, w, key))
    # satelitler: önde (tepeye −z) ve arkada (tepeye +z); kutuyla döner + kendi ekseninde döner
    for k, ax in enumerate((-EZ, EZ)):
        Pc = (gL * (Re_s - bs / 2)) * _v((1, 1, 1 if k == 0 else -1))
        ph = ph_s0 if k == 0 else ph_s1
        w_rel = roll_rate(EX, ax, Pc, wL - wc)

        def mot(t, ax=ax, w_rel=w_rel):
            Rc = M.axis_rot(EX, wc * t)
            Rs = M.axis_rot(ax, w_rel * t)
            R = Rc @ Rs
            return R, C - R @ C
        bevel_gear(S, f"sat{k}", zsat, ms, al, bs, dsat, Re_s, C, ax, ph, kind="metal", keys=("zsat",),
                   rel=("nsat",), explode=-ax * 0.9 * Rcase, motion=mot)
    # kutu: açık kafes (iki uç plakası, iki yan çubuk, çapraz pim) — satelitler ve yan dişliler görünsün
    L = 1.05 * Rcase
    tp = 0.12 * Rcase
    hub_r = sides[0][1] * 1.6
    shell = M.tube(C - EX * (L + tp), C - EX * L, Rcase, hub_r, 72) + M.tube(C + EX * L, C + EX * (L + tp), Rcase,
                                                                              hub_r, 72)
    shell += M.tube(C + EX * (L + tp), C + EX * (L + 2.2 * tp), hub_r * 1.25, sides[0][1] * 1.02, 48)
    shell += M.tube(_v((xb, 0, 0)), C - EX * (L + tp), 0.8 * Rcase, hub_r, 72)
    for sy in (1, -1):
        shell += M.cylinder(C - EX * L + EY * sy * 0.9 * Rcase, C + EX * L + EY * sy * 0.9 * Rcase, 0.09 * Rcase, 24)
    shell += M.cylinder(C - EZ * Rcase * 0.95, C + EZ * Rcase * 0.95, 0.35 * sides[0][1] + 0.6 * ms, 24)
    S.add("case", shell, "dark", keys=("nc",), rel=("Tc",), explode=(0, 0.0, 0), motion=spin(C, EX, wc))
    # akslar
    AL = 1.6 * rr
    for (back, bore, ax, w, key), nm in zip(sides, ("axleL", "axleR")):
        p1 = back - ax * AL
        S.add(nm, M.cylinder(back + ax * 0.2 * bs, p1, bore * 0.95, 32)
              + M.tube(p1, p1 - ax * 0.06 * rr, 0.34 * rr, bore * 0.9, 64), "dark", keys=(key,),
              rel=("TL" if key == "nL" else "TR",), explode=-ax * 1.5 * Rcase, motion=spin(C, EX, w))
        center_line(S, back - ax * (AL + 0.1 * rr), C)
    center_line(S, info["back1"] - a1 * Re, _v((0, 0, 0)))
    S.anchor("zp", info["back1"] - a1 * 0.3 * b, "pinion")
    S.anchor("zr", info["back2"] + EY * (0.72 * rr), None)
    S.anchor("nc", C + EY * Rcase, "case")
    S.anchor("zsat", C + EZ * (Re_s * math.cos(dsat) + 0.3 * bs), "sat0")
    S.anchor("nL", sides[0][0] - EX * AL, "axleL")
    S.anchor("nR", sides[1][0] + EX * AL, "axleR")
    S.info["zp"] = _lab(S, "zp", "i0")
    S.info["zr"] = _lab(S, "zr", "nc")
    S.info["nc"] = _lab(S, "nc", "Tc")
    S.info["zsat"] = _lab(S, "zsat", "nsat")
    S.info["nL"] = _lab(S, "nL", "TL")
    S.info["nR"] = _lab(S, "nR", "TR")


# ---------------------------------------------------------------- konik–helisel redüktör
def reducer(S):
    S.zoom = 1.2
    v, r = S.v, S.r
    z1, z2, z3, z4 = (round(v[k]) for k in ("z1", "z2", "z3", "z4"))
    m, b1, mn, beta, b2, al = v["m"], v["b1"], v["mn"], v["beta"], v["b2"], v["alpha"]
    S.view = (-40.0, 26.0)
    # kanonik pinyon +x → dünya +z (pinyon arkada), çark +y → dünya +x (ara mil)
    R0 = np.stack([EZ, EX, EY], axis=1)
    info = bevel_pair(S, z1, z2, m, al, b1, 90, (0, 0, 0), R0, 1.0,
                      dict(kind="metal", keys=("dm1",), rel=("d1", "Re", "delta1"), explode=(0, 0, -0.5 * b1 - 60)),
                      dict(kind="metal", keys=("d2",), rel=("Re",), explode=(60 + 0.5 * b1, 0, 0)))
    w2 = info["rate2"]
    w3 = -w2 * z3 / z4
    Re = info["Re"]
    back1, back2 = info["back1"], info["back2"]
    d4, a2 = r["d4"], r["a2"]
    sI, sII, sIII = 0.5 * max(info["bore1"] * 2, 12), 0.5 * max(info["bore2"] * 2, 18), 0.5 * max(0.13 * d4, 22)
    x_h = back2[0] - 0.55 * b1 - 0.5 * b2 - 25
    c3, c4 = _v((x_h, 0, 0)), _v((x_h, 0, -a2))
    ph3 = local_angle(EX, c4 - c3)
    ph4 = local_angle(EX, c3 - c4) + math.pi / z4
    hp, _ = gear_body(z3, mn, al, b2, beta, -1, bore=sII, phase=ph3)
    hg, _ = gear_body(z4, mn, al, b2, beta, 1, bore=sIII, phase=ph4)
    S.add("hpin", place(hp, c3, EX), "metal", keys=("d3",), explode=(-40, 0, 70), motion=spin(c3, EX, w2))
    S.add("hgear", place(hg, c4, EX), "metal", keys=("d4",), rel=("a2",), explode=(-40, 0, -90),
          motion=spin(c4, EX, w3))
    # miller
    zI0 = back1[2] - 1.6 * Re
    shaft(S, "shaftI", (0, 0, zI0), back1 + EZ * 0.3 * b1, sI, 1.0, EZ, keys=("Md1",), rel=("n1", "P"),
          explode=(0, 0, -140))
    xII0, xII1 = x_h - 0.5 * b2 - 60, back2[0] + 0.3 * b1
    shaft(S, "shaftII", (xII0, 0, 0), (xII1, 0, 0), sII, w2, EX, keys=("Md2",), rel=("n2",), explode=(0, 110, 0))
    xIII0, xIII1 = x_h - 0.5 * b2 - 60, back2[0] + 1.2 * Re
    shaft(S, "shaftIII", (xIII0, 0, -a2), (xIII1, 0, -a2), sIII, w3, EX, keys=("Md3",), rel=("n3",),
          explode=(40, 0, -160))
    # rulmanlar (A, B giriş · C, D ara · E, F çıkış)
    for nm, c, ax, d, ex in (("A", (0, 0, back1[2] - 0.55 * b1 - 25), EZ, 2 * sI, (0, 0, -200)),
                             ("B", (0, 0, zI0 + 0.35 * Re), EZ, 2 * sI, (0, 0, -260)),
                             ("C", (xII0 + 25, 0, 0), EX, 2 * sII, (-90, 110, 0)),
                             ("D", (back2[0] - 0.5 * b1 - 12, 0, 0), EX,
                              2 * sII, (0, 170, 0)),
                             ("E", (xIII0 + 25, 0, -a2), EX, 2 * sIII, (-90, 0, -160)),
                             ("F", (x_h + 0.5 * b2 + 40, 0, -a2), EX, 2 * sIII, (60, 0, -160))):
        bearing(S, "brg" + nm, c, ax, d, d * 1.9, 0.45 * d + 6, explode=ex)
    # motor (giriş milinin arkasında)
    mr = 0.42 * Re
    mz1 = zI0 - 8
    motor = M.cylinder((0, 0, mz1 - 1.5 * mr), (0, 0, mz1), mr, 64) + M.tube((0, 0, mz1 - 0.2 * mr), (0, 0, mz1),
                                                                              mr * 1.25, sI * 1.5, 64)
    for k in range(10):                                  # soğutma kanatları
        z = mz1 - 1.5 * mr + (k + 0.5) * 1.3 * mr / 10
        motor += M.tube((0, 0, z), (0, 0, z + 0.04 * mr), mr * 1.08, mr * 0.98, 64)
    S.add("motor", motor, "dark", keys=("Md1",), explode=(0, 0, -320))
    for p0, p1 in (((0, 0, mz1 - 1.6 * mr), back1 + EZ * Re), ((xII0 - 20, 0, 0), (xII1 + 30, 0, 0)),
                   ((xIII0 - 20, 0, -a2), (xIII1 + 30, 0, -a2))):
        center_line(S, p0, p1)
    S.dim((x_h - 0.5 * b2 - 30, 0, 0), (x_h - 0.5 * b2 - 30, 0, -a2), S.lab("a2"), "a2")
    S.anchor("Md1", (0, 0, zI0 + 0.15 * Re), "shaftI")
    S.anchor("dm1", back1 - EZ * 0.4 * b1, "pinion")
    S.anchor("d2", back2 - EX * 0.45 * b1, "gear")
    S.anchor("Md2", (xII0, 0, 0), "shaftII")
    S.anchor("d3", c3 + EX * b2 / 2, "hpin")
    S.anchor("d4", c4 + EX * b2 / 2, "hgear")
    S.anchor("Md3", (xIII1, 0, -a2), "shaftIII")
    S.info["Md1"] = _lab(S, "n1", "Md1")
    S.info["dm1"] = _lab(S, "z1", "dm1", "Ft1")
    S.info["d2"] = _lab(S, "z2", "d2", "i1")
    S.info["Md2"] = _lab(S, "n2", "Md2")
    S.info["d3"] = f"{S.lab('z3')}  ·  {S.lab('d3')}  ·  β {fmt(beta, S.is_tr)}° {'sol' if S.is_tr else 'LH'}"
    S.info["d4"] = f"{S.lab('z4')}  ·  {S.lab('d4')}  ·  {'sağ' if S.is_tr else 'RH'}"
    S.info["Md3"] = _lab(S, "n3", "Md3")


# ---------------------------------------------------------------- şanzıman
def gearbox(S):
    S.zoom = 1.2
    v, r = S.v, S.r
    m = v["m"]
    za, zb = round(v["za"]), round(v["zb"])
    a = r["a"]
    sel = min(4, max(0, round(v["gear"])))
    bw = 5.0 * m
    s = bw * 1.45
    S.view = (-30.0, 22.0)
    w_lay = -za / zb
    w_out = 1.0 / r["i"]
    lay_y = -a
    act = {0: "1", 1: "2", 2: "3", 3: "4", 4: "5"}[sel]
    # (vites, x, zₐ ara, zᵦ ana)
    pairs = [("3", 2.0 * s, round(v["z3a"]), round(v["z3b"])), ("2", 3.1 * s, round(v["z2a"]), round(v["z2b"])),
             ("1", 5.2 * s, round(v["z1a"]), round(v["z1b"])), ("5", 6.3 * s, round(v["z5a"]), round(v["z5b"]))]
    syncs = [("34", 1.0 * s, {"3": 1, "4": -1}), ("12", 4.15 * s, {"2": -1, "1": 1}), ("5", 7.35 * s, {"5": -1})]
    al = 20.0
    on = lambda g: g == act
    kind_act = "accent"

    def gear_at(name, z, mod, x, y, phase, rate, keys, kind, ex):
        body, bore = gear_body(z, mod, al, bw, bore=max(0.9 * m * 2.2, 0.17 * m * z), phase=phase, web=False)
        c = _v((x, y, 0))
        S.add(name, place(body, c, EX), kind, keys=keys, explode=ex, motion=spin(c, EX, rate))

    # sabit kavrama
    phA = local_angle(EX, -EY)
    phB = local_angle(EX, EY) + math.pi / zb
    gear_at("ga", za, m, 0, 0, phA, 1.0, ("n_in",), kind_act, (-2.2 * s, 0, 0))
    gear_at("gb", zb, m, 0, lay_y, phB, w_lay, ("nc",), kind_act, (-1.2 * s, -1.2 * a, 0))
    for g, x, zl, zm in pairs:
        mk = 2 * a / (zl + zm)
        php = local_angle(EX, -EY)
        phl = local_angle(EX, EY) + math.pi / zl
        wm = -w_lay * zl / zm
        k = ("i" + g,)
        i_ex = {"3": 0, "2": 1, "1": 2, "5": 3}[g]
        gear_at(f"m{g}", zm, mk, x, 0, php, wm, k, kind_act if on(g) else "metal",
                (0.25 * s * i_ex + 0.3 * s, 1.15 * a, 0))
        gear_at(f"l{g}", zl, mk, x, lay_y, phl, w_lay,
                k, kind_act if on(g) else "metal", (0.25 * s * i_ex + 0.3 * s, -1.2 * a, 0))
    # miller
    r_in, r_main, r_lay = 1.0 * m * 2.0, 1.1 * m * 2.0, 0.95 * m * 2.0
    S.add("in_shaft", M.cylinder((-3.2 * s, 0, 0), (0.55 * s, 0, 0), r_in, 40), kind_act, keys=("n_in",),
          explode=(-2.2 * s, 0, 0), motion=spin((0, 0, 0), EX, 1.0))
    S.add("main_shaft", M.cylinder((0.6 * s, 0, 0), (9.3 * s, 0, 0), r_main, 40), kind_act, keys=("n_out",),
          rel=("T_out", "V"), explode=(1.0 * s, 0.5 * a, 0), motion=spin((0, 0, 0), EX, w_out))
    S.add("lay_shaft", M.cylinder((-0.8 * s, lay_y, 0), (7.2 * s, lay_y, 0), r_lay, 40), "dark", keys=("nc",),
          explode=(0, -1.2 * a, 0), motion=spin((0, lay_y, 0), EX, w_lay))
    # senkromeçler: göbek + kovan; seçili vitese doğru kaymış kovan
    for nm, x, eng in syncs:
        d_sh = 0.0
        for g, sgn in eng.items():
            if on(g):
                d_sh = sgn * 0.3 * bw
        hub = M.tube((x - 0.42 * bw, 0, 0), (x + 0.42 * bw, 0, 0), r_main * 2.4, r_main, 48)
        ro = r_main * 3.3
        sleeve = (M.tube((x - 0.5 * bw + d_sh, 0, 0), (x - 0.15 * bw + d_sh, 0, 0), ro, r_main * 2.45, 72)
                  + M.tube((x - 0.15 * bw + d_sh, 0, 0), (x + 0.15 * bw + d_sh, 0, 0), ro * 0.86, r_main * 2.45, 72)
                  + M.tube((x + 0.15 * bw + d_sh, 0, 0), (x + 0.5 * bw + d_sh, 0, 0), ro, r_main * 2.45, 72))
        is_act = any(on(g) for g in eng)
        S.add(f"sync{nm}", hub + sleeve, kind_act if is_act else "dark", keys=("gear_txt",),
              explode=(0, 2.2 * a, 0), motion=spin((0, 0, 0), EX, w_out))
    for y, x0, x1 in ((0, -3.4 * s, 9.5 * s), (lay_y, -1.0 * s, 7.4 * s)):
        center_line(S, (x0, y, 0), (x1, y, 0))
    S.dim((-1.4 * s, 0, 0), (-1.4 * s, lay_y, 0), S.lab("a"), None)
    S.anchor("n_in", (-3.2 * s, 0, 0), "in_shaft")
    S.anchor("nc", (-0.8 * s, lay_y, 0), "lay_shaft")
    S.anchor("n_out", (9.3 * s, 0, 0), "main_shaft")
    for g, x, zl, zm in pairs:
        S.anchor("i" + g, (x, 0, 0), f"m{g}")
        S.info["i" + g] = f"{S.lab('i' + g)}  ·  z {zl} / {zm}"
    S.anchor("gear_txt", (4.15 * s, 0, 0), "sync12")
    S.info["n_in"] = _lab(S, "n_in", "T_in")
    S.info["nc"] = _lab(S, "nc")
    S.info["n_out"] = _lab(S, "i", "n_out", "T_out")
    S.info["gear_txt"] = f"{fmt(r['gear_txt'], S.is_tr)}  ·  {S.lab('V')}"


SCENES = {"spur_pair": spur, "helical_pair": helical, "bevel_pair": bevel, "planetary": planetary,
          "differential": differential, "reducer": reducer, "gearbox": gearbox}
