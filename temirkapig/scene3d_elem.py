"""Makine elemanlarının 3B sahneleri. Eksenler X boyunca (yay Y boyunca); arkada ilgili diyagramın levhası.
Oynat: yay sıkışır, kamalı / sıkı geçmeli mil döner ya da göbek takılıp çıkar, kaymalı yatakta muylu döner,
volan döner, ISO 286'da mil delikte ileri geri kayar."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as PT
from .calc import elements as E
from .calc.base import fmt
from .scene3d_turbo import board_box, spin

XA = np.array([1.0, 0, 0])


def _board(S, x0, y0, w, h, z):
    S.add("board", board_box(x0, y0, x0 + w, y0 + h, z), "light")
    zl = z + 0.5
    return lambda u, v: (x0 + w * (0.08 + 0.84 * u), y0 + h * (0.12 + 0.78 * v), zl)


def _frame(S, P, xl, yl):
    S.line([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], None, "thin", closed=True)
    S.text(P(0.5, -0.12), xl, size=9)
    S.text(P(-0.04, 1.08), yl, size=9)


CUT = (math.pi, 2.5 * math.pi)                                         # göbekte açık çeyrek: π/2 … π


def _arcs(a0, a1, lo=CUT[0], hi=CUT[1]):
    """[a0, a1] açı aralığının [lo, hi] içindeki parçaları (2π periyodik)."""
    out = []
    for sh in (-2 * math.pi, 0.0, 2 * math.pi):
        i0, i1 = max(a0 + sh, lo), min(a1 + sh, hi)
        if i1 - i0 > 1e-3:
            out.append((i0, i1))
    return out


def _tube(p0, p1, ro, ri, a0, a1, seg=96):
    return [M.tube(p0, p1, ro, ri, max(6, int(seg * (b - a) / (2 * math.pi))), a, b) for a, b in _arcs(a0, a1)]


def _cl(u, v):
    return min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)


# ================================================================ basma yayı
def spring(S):
    v, r = S.v, S.r
    d, D, n, L0 = v["d"], v["D"], v["n"], v["L0"]
    nt = r["nt"]
    S.view = (-24.0, 12.0)
    ue = (nt - n) / 2
    pa = (L0 - d - (nt - n) * d) / max(n, 1e-9)
    N = max(120, int(nt * 48))
    path = []
    for k in range(N + 1):
        u = nt * k / N
        if u < ue:
            y = d / 2 + u * d
        elif u > nt - ue:
            y = L0 - d / 2 - (nt - u) * d
        else:
            y = d / 2 + ue * d + (u - ue) * pa
        t = 2 * math.pi * u
        path.append((D / 2 * math.cos(t), y, D / 2 * math.sin(t)))
    s2 = r["s2"]
    squash = lambda ph: (np.diag([1.0, (L0 - s2 * (1 - math.cos(ph)) / 2) / L0, 1.0]), np.zeros(3))
    lift = lambda ph: (np.eye(3), np.array([0.0, -s2 * (1 - math.cos(ph)) / 2, 0.0]))
    S.add("spring", M.sweep(path, d / 2, 12), "metal", keys=("c", "tk2", "w", "fe", "SD"), rel=("tzul",), motion=squash)
    pw = D / 2 + d + 0.25 * D
    tp = max(2.0, 0.12 * D)
    up = lambda m: m.rotated(M.rot_x(-90))                       # Z ekseninde kurulanı Y'ye çevir
    rs = D / 2 + d + 0.12 * D                                    # yay oturağı
    rboss = max(D / 2 - d / 2 - 0.06 * D, 0.2 * D)
    hb = min(0.12 * L0, 1.2 * d)
    base = (M.box(-pw, -2 * tp, -pw, pw, -tp, pw)
            + up(PT.lathe([(0, -tp), (rs, -tp), (rs, -0.25 * tp), (rs - 0.25 * tp, 0), (rboss, 0),
                           (rboss, hb - 0.2 * hb), (rboss - 0.2 * hb, hb), (0, hb)], 64)))
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = (sx * (pw - 0.12 * D), sz * (pw - 0.12 * D))
            base = base + M.hex_prism(c, 0.14 * D, -tp, -tp + 0.07 * D)
    S.add("base", base, "light", explode=(0, -0.3 * L0, 0))
    top = up(PT.lathe([(0, L0 - hb), (rboss - 0.2 * hb, L0 - hb), (rboss, L0 - 0.8 * hb), (rboss, L0),
                       (rs - 0.25 * tp, L0), (rs, L0 + 0.25 * tp), (rs, L0 + tp), (0, L0 + tp)], 64))
    S.add("plate", top, "dark", keys=("s1", "s2", "Fc"), motion=lift, explode=(0, 0.4 * L0, 0))
    rr = max(1.0, 0.08 * D)
    S.add("rod", M.cylinder((0, L0 + tp, 0), (0, L0 + tp + 0.5 * L0, 0), rr, 24)
          + M.hex_prism((0, 0), 3.2 * rr, L0 + tp, L0 + tp + 1.6 * rr), "dark", motion=lift,
          explode=(0, 0.4 * L0, 0))
    if r["sKn"] == r["sKn"] and r["sKn"] < s2:
        S.add("guide", M.cylinder((0, -tp, 0), (0, L0 * 0.8, 0), max(0.5, D / 2 - d / 2 - 0.08 * D), 32), "light",
              keys=("sK", "buck"))
    x = pw + 0.15 * D
    for key, y in (("L1", L0 - r["s1"]), ("L2", L0 - s2), ("Lc", r["Lc"]), ("Ln", r["Ln"])):
        S.line([(x - 0.1 * D, y, 0), (x + 0.4 * D, y, 0)], key, "dash")
        S.text((x + 0.55 * D, y, 0), {"L1": "L₁", "L2": "L₂", "Lc": "L_c", "Ln": "L_n"}[key], key, size=9)
    S.dim((-pw - 0.2 * D, 0, 0), (-pw - 0.2 * D, L0, 0), f"L₀ = {S.val('L0')}")
    S.dim((-D / 2, -2 * tp - 0.2 * D, pw), (D / 2, -2 * tp - 0.2 * D, pw), f"D = {S.val('D')}")
    # F – s levhası
    P = _board(S, pw + 1.1 * D, 0, max(1.6 * L0, 3 * D), 1.1 * L0, -pw - 0.2 * D)
    smax, Fz = r["sc"] * 1.05, r["tzul"] * math.pi * d ** 3 / (8 * D * r["k"])
    Fmax = max(r["Fc"], Fz) * 1.1
    Q = lambda s, F: P(*_cl(s / smax, F / Fmax))
    _frame(S, P, "s [mm]", "F [N]")
    S.line([Q(0, 0), Q(r["sc"], r["Fc"])], "c", "thick")
    S.line([Q(0, Fz), Q(smax, Fz)], "tzul", "dash")
    S.line([Q(L0 - r["Ln"], 0), Q(L0 - r["Ln"], Fmax)], "Ln", "dash")
    for key, s, F in (("s1", r["s1"], v["F1"]), ("s2", s2, v["F2"])):
        S.line([Q(s, 0), Q(s, F)], key, "thin")
    S.text(Q(smax * 0.62, Fmax * 0.12), f"c = {S.val('c')}  ·  τ_k2 = {S.val('tk2')}", "c", size=9)
    S.anchor("c", (D / 2, L0 * 0.5, 0), "spring")
    S.anchor("w", (-D / 2, L0 * 0.4, 0), "spring")
    S.anchor("tk2", (D / 2, L0 * 0.3, 0), "spring")
    S.anchor("fe", (-D / 2, L0 * 0.6, 0), "spring")
    S.anchor("SD", (0, L0 * 0.2, D / 2), "spring")
    S.anchor("s1", (0, L0 + tp, pw), "plate")
    S.anchor("s2", (pw, L0 + tp, 0), "plate")
    S.anchor("Fc", (-pw, L0 + tp, 0), "plate")
    S.anchor("tzul", Q(smax * 0.8, Fz))
    S.anchor("L1", (x + 0.4 * D, L0 - r["s1"], 0))
    S.anchor("L2", (x + 0.4 * D, L0 - s2, 0))
    S.anchor("Lc", (x + 0.4 * D, r["Lc"], 0))
    S.anchor("Ln", (x + 0.4 * D, r["Ln"], 0))
    S.anchor("sK", (0, L0 * 0.7, 0))
    S.anchor("buck", (0, L0 * 0.8, 0))


# ================================================================ kama / kamalı mil
_YZ = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])          # prizma (y, z, x) → dünya (x, y, z)


def _keyed_shaft(d, b, t1, xa, xb, k0, k1, angles, ch=None):
    """X boyunca kama yuvalı mil: xa..xb, yuva k0..k1 (angles: yuvaların açıları, tüp açı kuralı). Uçlar pahlı."""
    r = d / 2
    f = r - t1                                                       # yuva tabanı
    hc = math.sqrt(max(r * r - b * b / 4, 0.0))
    th = math.atan2(b / 2, f)                                         # yuva köşesinin açısı
    ch = 0.04 * d if ch is None else ch
    ends = PT.place(PT.lathe(PT.stepped([(0, k0 - xa, r)], ch)[:3] + [(r, k0 - xa), (0, k0 - xa)], 96), (xa, 0, 0),
                    (1, 0, 0))
    ends = ends + PT.place(PT.lathe([(0, 0), (r, 0)] + PT.stepped([(0, xb - k1, r)], ch)[3:], 96), (k1, 0, 0),
                           (1, 0, 0))
    parts = [ends]
    angs = sorted(angles)
    for i, a in enumerate(angs):                                     # dilimler: yuvalar arası dolu silindir
        nxt = angs[(i + 1) % len(angs)] + (2 * math.pi if i + 1 == len(angs) else 0)
        parts.append(M.cylinder((k0, 0, 0), (k1, 0, 0), r, 96, True, a + th, nxt - th))
    for a in angs:
        u = np.array([math.sin(a), -math.cos(a)])                    # yuva yönü (y, z)
        sv = np.array([math.cos(a), math.sin(a)])                    # yan yön
        q = lambda s_, u_: tuple(s_ * sv + u_ * u)
        polys = [[q(0, 0), q(b / 2, f), q(-b / 2, f)]]
        for sg in (1, -1):
            arc = [q(r * math.sin(sg * t_), r * math.cos(t_)) for t_ in np.linspace(th, math.asin(b / 2 / r), 6)]
            poly = [q(sg * b / 2, f)] + arc + [q(sg * b / 2, hc)]
            polys.append(poly)
        for poly in polys:
            P2 = np.asarray(poly, float)
            area = np.sum(P2[:, 0] * np.roll(P2[:, 1], -1) - np.roll(P2[:, 0], -1) * P2[:, 1])
            if area < 0:
                P2 = P2[::-1]
            parts.append(M.prism([tuple(x) for x in P2], k0, k1).rotated(_YZ))
    return M.join(parts)


# ----------------------------------------------------------------
def shaft_key(S):
    v, r = S.v, S.r
    L = v["L"]
    S.view = (-34.0, 22.0)
    rot = spin((0, 0, 0), XA, 0.8)
    if v["kind"] >= 2.5:
        n, di, Do, b = r["nk"], r["di"], r["Do"], r["b"]
        Rh = 0.8 * Do
        teeth = [M.box(-0.6 * L, di / 2 - 1, -b / 2, 1.6 * L, Do / 2, b / 2).rotated(M.rot_x(360 * k / n)) for k in range(n)]
        S.add("shaft", M.join([M.cylinder((-0.6 * L, 0, 0), (1.6 * L, 0, 0), di / 2, 64)] + teeth), "metal",
              keys=("p", "Fu"), rel=("b", "h"), motion=rot)
        ga = 2 * math.asin(min(1.0, (b / 2 + 0.3) / (Do / 2)))
        segs = []
        for k in range(n):
            a = math.pi / 2 + 2 * math.pi * k / n
            segs += _tube((0, 0, 0), (L, 0, 0), Do / 2 + 0.3, di / 2 + 0.3, a + ga / 2, a + 2 * math.pi / n - ga / 2)
        hub = M.join(_tube((0, 0, 0), (L, 0, 0), Rh, Do / 2 + 0.3, 0, 2 * math.pi) + segs)
        S.add("hub", hub, "light", keys=("pz", "S"), rel=("lreq", "lt"), motion=rot, explode=(1.4 * L, 0, 0))
        top = Do / 2
    else:
        d, b, h, t1 = v["d"], r["b"], r["h"], r["t1"]
        Rh = 0.875 * d
        hk = h - t1 + 0.3
        ga = 2 * math.asin(min(1.0, (b / 2 + 0.2) / (d / 2)))
        keys_at = [math.pi / 2] if r["nk"] == 1 else [math.pi / 2, 3 * math.pi / 2]
        x0 = 0.04 * L
        S.add("shaft", _keyed_shaft(d, b, t1, -0.6 * L, 1.6 * L, x0 - 0.02 * L, L - x0 + 0.02 * L, keys_at), "metal",
              keys=("Fu",), motion=rot)
        for a in keys_at:
            R = M.rot_x(math.degrees(a - math.pi / 2))
            kb = M.box(x0, d / 2 - t1, -b / 2, L - x0, d / 2 - t1 + h, b / 2)
            if v["kind"] < 1.5:                                     # A formu: yuvarlak uçlar
                kb = M.join([M.box(x0 + b / 2, d / 2 - t1, -b / 2, L - x0 - b / 2, d / 2 - t1 + h, b / 2),
                             M.cylinder((x0 + b / 2, d / 2 - t1, 0), (x0 + b / 2, d / 2 - t1 + h, 0), b / 2, 24),
                             M.cylinder((L - x0 - b / 2, d / 2 - t1, 0), (L - x0 - b / 2, d / 2 - t1 + h, 0), b / 2, 24)])
            S.add("key", kb.rotated(R), "dark", keys=("tau", "b", "h", "t1", "des"), rel=("p",), motion=rot,
                  explode=(0, 0.9 * d * math.sin(a), -0.0))
        # göbek: iç halka kanal boşluklu, dış kısım dolu
        if r["nk"] == 1:
            inner = _tube((0, 0, 0), (L, 0, 0), d / 2 + hk, d / 2, math.pi / 2 + ga / 2, 5 * math.pi / 2 - ga / 2)
        else:
            inner = (_tube((0, 0, 0), (L, 0, 0), d / 2 + hk, d / 2, math.pi / 2 + ga / 2, 3 * math.pi / 2 - ga / 2)
                     + _tube((0, 0, 0), (L, 0, 0), d / 2 + hk, d / 2, 3 * math.pi / 2 + ga / 2, 5 * math.pi / 2 - ga / 2))
        outer = _tube((0, 0, 0), (L, 0, 0), Rh, d / 2 + hk, math.pi, 2.5 * math.pi - ga / 2)
        S.add("hub", M.join(outer + inner), "light", keys=("pz", "S"),
              rel=("lreq", "lt", "p"), motion=rot, explode=(1.4 * L, 0, 0))
        top = d / 2 - t1 + h
    S.line([(-0.8 * L, 0, 0), (1.8 * L, 0, 0)], None, "center")
    S.dim((0, -Rh - 0.15 * Rh, Rh), (L, -Rh - 0.15 * Rh, Rh), f"l = {S.val('L')}", "lt")
    S.text((L / 2, -1.9 * Rh, Rh), S.val("des"), "des", size=10)
    # p – l levhası (üstte)
    P = _board(S, -0.6 * L, 1.3 * Rh, 2.2 * L, 1.6 * Rh, -1.2 * Rh)
    lt_off = r["lt"] - L
    Lmax = max(L, r["lreq"]) * 2.2
    pmax = max(r["pz"], r["p"]) * 1.8
    K = r["p"] * r["lt"]
    Q = lambda l_, p_: P(*_cl(l_ / Lmax, p_ / pmax))
    _frame(S, P, "l [mm]", "p [MPa]")
    S.line([Q(l_, K / (l_ + lt_off)) for l_ in [Lmax * k / 80 for k in range(1, 81)] if l_ + lt_off > 0], "p", "curve")
    S.line([Q(0, r["pz"]), Q(Lmax, r["pz"])], "pz", "dash")
    S.line([Q(r["lreq"], 0), Q(r["lreq"], r["pz"])], "lreq", "thin")
    S.anchor("des", (L / 2, -1.9 * Rh, Rh))
    S.anchor("b", (L * 0.7, top, 0), "key" if v["kind"] < 2.5 else "shaft")
    S.anchor("h", (L * 0.8, top, 0), "key" if v["kind"] < 2.5 else "shaft")
    S.anchor("t1", (L * 0.9, top, 0), "key" if v["kind"] < 2.5 else "shaft")
    S.anchor("tau", (L * 0.5, top, 0), "key" if v["kind"] < 2.5 else "shaft")
    S.anchor("p", (L * 0.3, top, 0), "key" if v["kind"] < 2.5 else "shaft")
    S.anchor("pz", (L * 0.5, Rh, 0), "hub")
    S.anchor("S", (L * 0.2, -Rh, 0), "hub")
    S.anchor("lt", (L / 2, -Rh - 0.15 * Rh, Rh))
    S.anchor("lreq", Q(r["lreq"], r["pz"] * 0.5))
    S.anchor("Fu", (1.4 * L, 0, 0), "shaft")


# ================================================================ sıkı geçme
def _stepped_x(d, xa, xb, dI=0.0):
    """X boyunca omuzlu mil: xa'da omuz (1.25 d), sağ uçta giriş pahı; dI > 0 ise delikli."""
    r, L = d / 2, xb - xa
    ro = 1.25 * r
    c = 0.05 * d
    ri = dI / 2
    prof = [(ri, 0), (ro - c, 0), (ro, c), (ro, 0.08 * L - c), (ro - c, 0.08 * L), (r + 0.02 * d, 0.08 * L),
            (r, 0.08 * L + 0.02 * d), (r, L - 1.6 * c), (r - c, L), (ri, L)]
    if ri > 0:
        prof.append((ri, 0))
    return PT.place(PT.lathe(prof, 96), (xa, 0, 0), (1, 0, 0))


def _hub_x(d, DA, x0, x1):
    """Pahlı göbek (X boyunca x0..x1); dış yüzde çevresel bir kademe."""
    r, R = d / 2, DA / 2
    L = x1 - x0
    c, ci = 0.06 * (R - r), 0.03 * d
    prof = [(r + ci, 0), (R - c, 0), (R, c), (R, 0.3 * L), (0.92 * R, 0.34 * L), (0.92 * R, L - c), (0.92 * R - c, L),
            (r + ci, L), (r, L - ci), (r, ci), (r + ci, 0)]
    return PT.place(PT.lathe(prof, 128), (x0, 0, 0), (1, 0, 0))


def press_fit(S):
    v, r = S.v, S.r
    d, DA, l, dI = v["d"], v["DA"], v["l"], v["dI"]
    S.view = (-30.0, 18.0)
    slide = lambda ph: (np.eye(3), np.array([-1.5 * l * (1 - math.cos(ph)) / 2, 0.0, 0.0]))
    S.add("shaft", _stepped_x(d, -1.8 * l, 1.5 * l, dI), "metal", keys=("SI",), rel=("pmax",))
    S.add("hub", _hub_x(d, DA, 0, l), "light", keys=("sA", "SA", "pzA"),
          rel=("Tmin", "S", "Fp", "tm"), motion=slide, explode=(-1.5 * l, 0, 0))
    S.line([(-2.0 * l, 0, 0), (1.7 * l, 0, 0)], None, "center")
    # göbek alın yüzünde σ_t dağılımı (iğneler), ara yüzde basınç halkası
    p = r["pmax"]
    k = 0.6 * l / max(r["sA"], 1e-9)
    xs = l + 1.0
    rs = [d / 2 + (DA / 2 - d / 2) * j / 30 for j in range(31)]
    S.line([(xs + k * E.lame(p, d / 2, DA / 2, rr)[1], rr, 0) for rr in rs], "sA", "curve", follow="hub")
    for j in range(0, 31, 5):
        rr = rs[j]
        S.line([(xs, rr, 0), (xs + k * E.lame(p, d / 2, DA / 2, rr)[1], rr, 0)], "sA", "needle", follow="hub")
    t = np.linspace(0, 2 * math.pi, 97)
    S.line(np.c_[np.full(97, xs), d / 2 * np.sin(t), d / 2 * np.cos(t)], "pmax", "thick", follow="hub")
    S.dim((0, -DA / 2 - 0.15 * DA, DA / 2), (l, -DA / 2 - 0.15 * DA, DA / 2), f"l = {S.val('l')}")
    S.dim((-0.3 * l, -d / 2, 0), (-0.3 * l, d / 2, 0), f"d = {S.val('d')}")
    S.text((l / 2, -DA / 2 - 0.4 * DA, DA / 2), f"{S.val('code')}  ·  p = {S.val('pmin')} … {S.val('pmax')}", "pmax", size=10)
    # tolerans levhası
    P = _board(S, -1.8 * l, 0.8 * DA, 1.8 * l, 0.9 * DA, -0.8 * DA)
    vals = [r["ES"], r["EI"], r["es"], r["ei"], 0]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.15 + 2
    Q = lambda u, um: P(u, (um - lo + pad) / (hi - lo + 2 * pad))
    S.line([Q(0, 0), Q(1, 0)], None, "thick")
    S.line([Q(0.15, r["ES"]), Q(0.4, r["ES"]), Q(0.4, r["EI"]), Q(0.15, r["EI"])], None, "solid", closed=True)
    S.line([Q(0.55, r["es"]), Q(0.8, r["es"]), Q(0.8, r["ei"]), Q(0.55, r["ei"])], "Umax", "thick", closed=True)
    S.line([Q(0.9, r["ES"]), Q(0.9, r["ei"])], "Umin", "thin")
    S.text(Q(0.27, hi + pad * 0.6), "H", size=9)
    S.text(Q(0.67, hi + pad * 0.6), S.val("code").split("/")[-1], size=9)
    S.anchor("Umin", Q(0.9, (r["ES"] + r["ei"]) / 2))
    S.anchor("Umax", Q(0.8, r["es"]))
    S.anchor("dU", (0, d / 2, 0))
    S.anchor("pmax", (xs, d / 2, 0), "hub")
    S.anchor("sA", (xs + k * r["sA"], d / 2, 0), "hub")
    S.anchor("pzA", (l, DA / 2, 0), "hub")
    S.anchor("SA", (l * 0.5, DA / 2, 0), "hub")
    S.anchor("Tmin", (l * 0.3, -DA / 2, 0), "hub")
    S.anchor("S", (l * 0.7, -DA / 2, 0), "hub")
    S.anchor("Fp", (0, DA / 3, 0), "hub")
    S.anchor("tm", (l * 0.5, 0, DA / 2), "hub")


# ================================================================ kaymalı yatak
def journal_bearing(S):
    v, r = S.v, S.r
    D, B = v["D"], v["D"] * v["BD"]
    Rb, Ro = D / 2, 0.75 * D
    S.view = (-38.0, 16.0)
    cv = 0.08 * Rb                                                     # boşluk büyütülmüş
    e, beta = r["e"], math.radians(r["beta"])
    phi = -math.pi / 2 + beta                                          # (z, y) düzleminde
    jz, jy = e * cv * math.cos(phi), e * cv * math.sin(phi)
    Rj = Rb - cv
    # alt yarı yatak burcu + gövde
    S.add("bush", M.tube((0, 0, 0), (B, 0, 0), Rb + 0.06 * D, Rb, 96, math.pi, 2 * math.pi)
          + M.tube((-0.04 * D, 0, 0), (0, 0, 0), Rb + 0.12 * D, Rb, 96, math.pi, 2 * math.pi)
          + M.tube((B, 0, 0), (B + 0.04 * D, 0, 0), Rb + 0.12 * D, Rb, 96, math.pi, 2 * math.pi), "dark",
          keys=("c", "hlim"), rel=("Tout",))
    # gövde (alt yarı): yatak yuvası, bölünme flanşları, taban ve ankraj cıvataları
    fz0, fz1, fh = Ro - 0.05 * D, Ro + 0.32 * D, 0.24 * D       # bölünme flanşı (y = −fh … 0)
    yb0, yb1 = -Ro - 0.25 * D, -0.85 * Ro
    zb = Ro + 0.62 * D
    low = [M.tube((0, 0, 0), (B, 0, 0), Ro, Rb + 0.06 * D, 96, math.pi, 2 * math.pi),
           M.box(0, -fh, -fz1, B, 0, -fz0), M.box(0, -fh, fz0, B, 0, fz1),
           M.box(0.15 * B, yb1, -0.9 * Ro, 0.85 * B, -0.4 * Ro, 0.9 * Ro),
           M.box(-0.1 * B, yb0, -zb, 1.1 * B, yb1, zb)]
    for sz in (-1, 1):
        zz = sz * (zb - 0.16 * D)
        low.append(M.hex_prism((B / 2, zz), 0.2 * D, yb1, yb1 + 0.1 * D))
        low.append(M.cylinder((B / 2, yb1 + 0.1 * D, zz), (B / 2, yb1 + 0.2 * D, zz), 0.055 * D, 16))
    S.add("housing", M.join(low), "light", explode=(0, -0.6 * D, 0))
    # kapak (üst yarı): içi görünsün diye ön çeyreği yok; yağ deliği ve yağdanlık
    cap = [M.tube((0, 0, 0), (B, 0, 0), Ro, Rb + 0.06 * D, 64, 0, math.pi / 2),
           M.box(0, 0, -fz1, B, fh, -fz0), M.box(0, 0, fz0, B, fh, fz1),
           M.tube((B / 2, Ro - 0.02 * D, -0.25 * Ro), (B / 2, Ro + 0.1 * D, -0.25 * Ro), 0.1 * D, 0.035 * D, 24),
           M.cylinder((B / 2, Ro + 0.1 * D, -0.25 * Ro), (B / 2, Ro + 0.18 * D, -0.25 * Ro), 0.13 * D, 24),
           M.cylinder((B / 2, Ro + 0.18 * D, -0.25 * Ro), (B / 2, Ro + 0.22 * D, -0.25 * Ro), 0.07 * D, 16)]
    S.add("cap", M.join(cap), "light", explode=(0, 1.1 * D, 0))
    S.add("bush_top", M.tube((0, 0, 0), (B, 0, 0), Rb + 0.06 * D, Rb, 64, 0, math.pi / 2), "dark",
          explode=(0, 0.95 * D, 0))
    bd = 0.12 * D
    bolts = [PT.bolt_set(bd, 2 * fh, (B / 2, fh, sz * (fz0 + fz1) / 2), (0, -1, 0)) for sz in (-1, 1)]
    S.add("cap_bolts", M.join(bolts), "metal", explode=(0, 1.4 * D, 0))
    S.add("journal", PT.place(PT.lathe(PT.stepped([(0, 0.55 * B, 0.9 * Rj), (0.55 * B, 1.85 * B, Rj),
                                                   (1.85 * B, 2.4 * B, 0.9 * Rj)], 0.04 * D), 96),
                              (-0.7 * B, jy, -jz), (1, 0, 0)), "metal", keys=("e", "mu", "Pf", "So"),
          rel=("beta",), motion=spin((0, jy, -jz), XA, 1.2), explode=(0, 0.5 * D, 0))
    # basınç iğneleri (yatak alın yüzü önünde)
    phm = phi + math.pi
    xs = B + 1.0
    ks = 0.45 * D / max(r["pmax"], 1e-9)
    K0, Bm = r["K0"], r["Bm"]
    pts = []
    for k in range(0, 181, 3):
        th = math.pi * k / 180
        pv = K0 * Bm * Bm / 4 * e * math.sin(th) / (1 + e * math.cos(th)) ** 3 / 1e6
        a = phm + th
        q0 = (xs, Rb * math.sin(a), -Rb * math.cos(a))
        rr = Rb + pv * ks
        q1 = (xs, rr * math.sin(a), -rr * math.cos(a))
        pts.append(q1)
        if k % 15 == 0:
            S.line([q0, q1], "pmax", "needle")
    S.line(pts, "pmax", "curve")
    hz, hy = Rb * math.cos(phi), Rb * math.sin(phi)
    S.line([(xs, 0, 0), (xs, hy * 1.25, -hz * 1.25)], "e", "dash")
    S.line([(B / 2, Rj + 0.9 * D, 0), (B / 2, Rj + 0.15 * D, 0)], None, "force")
    S.text((B / 2, Rj + 1.0 * D, 0), f"F = {S.val('F')}", None, size=10)
    S.text((B / 2, -Ro - 0.45 * D, Ro + 0.5 * D), f"ε = {S.val('e')} · h₀ = {S.val('hmin')} · {S.val('state')}", "state", size=9.5)
    # Stribeck levhası
    cur = r["curve"]
    ns, mus = [c[0] for c in cur], [c[1] for c in cur]
    P = _board(S, 1.9 * B, -0.4 * D, 1.6 * D, 1.4 * D, -Ro - 0.3 * D)
    lx = lambda nn: (math.log10(nn) - math.log10(ns[0])) / (math.log10(ns[-1]) - math.log10(ns[0]))
    ly = lambda m: (math.log10(m) - math.log10(min(mus) * 0.8)) / (math.log10(max(mus) * 1.25) - math.log10(min(mus) * 0.8))
    _frame(S, P, "n", "μ")
    S.line([P(*_cl(lx(c[0]), ly(c[1]))) for c in cur], "mu", "curve")
    S.line([P(*_cl(lx(r["ntr"]), 0)), P(*_cl(lx(r["ntr"]), 1))], "ntr", "dash")
    S.line([P(*_cl(lx(v["n"]), 0)), P(*_cl(lx(v["n"]), ly(r["mu"])))], "mu", "thin")
    S.anchor("e", (xs, jy, -jz))
    S.anchor("beta", (xs, hy, -hz))
    S.anchor("hmin", (xs, hy, -hz))
    S.anchor("pmax", pts[len(pts) // 2])
    S.anchor("So", (1.5 * B, jy + Rj, -jz), "journal")
    S.anchor("c", (B * 0.2, -Rb, 0), "bush")
    S.anchor("mu", P(*_cl(lx(v["n"]), ly(r["mu"]))))
    S.anchor("ntr", P(*_cl(lx(r["ntr"]), 0.9)))
    S.anchor("hlim", (B * 0.8, -Rb, 0), "bush")
    S.anchor("Pf", (-0.5 * B, jy + Rj, -jz), "journal")
    S.anchor("Tout", (B, -Rb - 0.06 * D, Rb * 0.5), "bush")
    S.anchor("state", (B / 2, -Ro - 0.45 * D, Ro + 0.5 * D))


# ================================================================ volan
def flywheel(S):
    v, r = S.v, S.r
    Rm, b, t = v["Dm"] / 2, v["b"], r["t"]
    S.view = (-40.0, 14.0)
    ro = Rm + t / 2
    hub_r = max(0.12 * Rm, 6.0)
    ri = max(Rm - t / 2, 1.8 * hub_r)
    web = max(0.25 * b, 2.0)
    rot = spin((0, 0, 0), XA, 1.0)
    ch = 0.08 * min(ro - ri, b)
    S.add("rim", PT.place(PT.lathe([(ri + ch, -b / 2), (ro - ch, -b / 2), (ro, -b / 2 + ch), (ro, b / 2 - ch),
                                    (ro - ch, b / 2), (ri + ch, b / 2), (ri, b / 2 - ch), (ri, -b / 2 + ch),
                                    (ri + ch, -b / 2)], 144), (0, 0, 0), (1, 0, 0)), "metal",
          keys=("t", "m", "v", "sig", "I", "E"), motion=rot)
    r0w, r1w = 1.5 * hub_r, ri + 0.5
    rhw = 0.3 * (r1w - r0w)
    if rhw > 0.06 * r1w:                                       # gövde: hafifletme delikli
        webm = M.holed_disc(r0w, r1w, (r0w + r1w) / 2, 6, rhw, -web / 2, web / 2, 48).rotated(M.rot_z(-90))
    else:
        webm = M.tube((-web / 2, 0, 0), (web / 2, 0, 0), r1w, r0w, 128)
    S.add("web", webm, "light", keys=("I",), motion=rot)
    hr = 1.6 * hub_r
    S.add("hub", PT.place(PT.lathe([(0.6 * hub_r, 0), (hr - 0.08 * hr, 0), (hr, 0.08 * hr), (hr, 1.2 * b - 0.08 * hr),
                                    (hr - 0.08 * hr, 1.2 * b), (0.6 * hub_r, 1.2 * b), (0.6 * hub_r, 0)], 64),
                          (-0.6 * b, 0, 0), (1, 0, 0)), "light", motion=rot)
    rs = 0.6 * hub_r
    xs0, xs1 = -1.2 * b - 0.4 * Rm, 1.2 * b + 0.2 * Rm
    Ls = xs1 - xs0
    shaft = PT.shaft([(0, 0.1 * Ls, 0.8 * rs), (0.1 * Ls, 0.9 * Ls, rs), (0.9 * Ls, Ls, 0.8 * rs)], 0.1 * rs, 48,
                     (xs0, 0, 0), (1, 0, 0))
    shaft = shaft + M.box(-0.62 * b, rs * 0.7, -0.25 * rs, 0.62 * b, rs * 1.25, 0.25 * rs)   # kama
    S.add("shaft", shaft, "dark", keys=("Tm", "Tpk"), motion=rot, explode=(-0.6 * Rm, 0, 0))
    # iki rulmanlı yatak sehpası
    for i, xb in enumerate((xs0 + 0.18 * Ls, xs1 - 0.18 * Ls)):
        wb = 0.7 * rs + 2
        rings, balls = PT.bearing(2 * rs, 3.6 * rs, wb, (xb, 0, 0), (1, 0, 0), seg=48)
        yf = -ro - 0.06 * Rm
        ped = (PT.place(PT.ring(1.8 * rs, 2.6 * rs + 2, -wb / 2 - 1, wb / 2 + 1, 0.2 * rs, 48), (xb, 0, 0), (1, 0, 0))
               + M.box(xb - wb / 2 - 1, yf + 0.05 * Rm, -0.9 * rs, xb + wb / 2 + 1, -2.2 * rs, 0.9 * rs)
               + M.box(xb - wb, yf, -2.4 * rs - 0.1 * Rm, xb + wb, yf + 0.05 * Rm, 2.4 * rs + 0.1 * Rm))
        for sz in (-1, 1):
            ped = ped + M.hex_prism((xb, sz * (1.9 * rs + 0.07 * Rm)), 0.7 * rs, yf + 0.05 * Rm,
                                    yf + 0.05 * Rm + 0.3 * rs)
        S.add(f"pedestal{i}", ped, "light", explode=(0, -0.3 * Rm, 0))
        S.add(f"bearing{i}", rings + balls, "metal", explode=(0, -0.3 * Rm, 0))
    # jantta iz (dönüşü görmek için)
    S.add("mark", M.box(b / 2, ro - 0.12 * max(t, 4), -0.02 * Rm, b / 2 + 1.0, ro, 0.02 * Rm), "dark", motion=rot)
    S.line([(-1.4 * b - 0.4 * Rm, 0, 0), (1.4 * b + 0.2 * Rm, 0, 0)], None, "center")
    S.dim((b / 2 + 0.1 * Rm, 0, 0), (b / 2 + 0.1 * Rm, Rm, 0), f"D_m/2 = {fmt(Rm, S.is_tr)} mm")
    S.text((0, -ro - 0.2 * Rm, 0), f"v = {S.val('v')}  ·  σ_t = {S.val('sig')}", "v", size=10)
    # moment levhası
    shape, cum = r["shape"], r["cum"]
    N = len(shape)
    P = _board(S, b + 0.5 * ro, -0.8 * ro, 2.2 * ro, 1.6 * ro, -0.6 * ro)
    lo, hi = min(min(shape), 0.0), max(shape)
    Q = lambda k, y: P(k / N, (y - lo) / (hi - lo))
    _frame(S, P, "θ (0 … 720°)", "T")
    S.line([Q(k, shape[k]) for k in range(0, N, 4)] + [Q(N, shape[0])], "Tpk", "curve")
    S.line([Q(0, 1.0), Q(N, 1.0)], "Tm", "dash")
    S.line([Q(0, 0.0), Q(N, 0.0)], None, "thin")
    kmin, kmax = cum.index(min(cum)), cum.index(max(cum))
    S.line([Q(kmin, lo), Q(kmin, hi)], "dE", "thin")
    S.line([Q(kmax, lo), Q(kmax, hi)], "dE", "thin")
    S.text(P((kmin + kmax) / 2 / N, 1.06), f"ΔE = {S.val('dE')}", "dE", size=9.5)
    S.anchor("Tm", Q(N * 0.9, 1.0))
    S.anchor("Tpk", Q(shape.index(max(shape)), max(shape)))
    S.anchor("dE", P((kmin + kmax) / 2 / N, 1.0))
    S.anchor("Ce", P(0.1, 0.95))
    S.anchor("I", (0, (ri + 1.5 * hub_r) / 2, 0), "web")
    S.anchor("nmax", (0, ro, 0), "rim")
    S.anchor("nmin", (0, -ro, 0), "rim")
    S.anchor("t", (b / 2, Rm, 0), "rim")
    S.anchor("m", (0, -Rm, ro * 0.0), "rim")
    S.anchor("v", (0, -ro - 0.2 * Rm, 0))
    S.anchor("sig", (-b / 2, Rm, 0), "rim")
    S.anchor("E", (0, 0, ro), "rim")


# ================================================================ ISO 286
def iso286(S):
    v, r = S.v, S.r
    D = v["D"]
    L = 1.2 * D
    S.view = (-30.0, 20.0)
    slide = lambda ph: (np.eye(3), np.array([-0.9 * L * (1 - math.cos(ph)) / 2, 0.0, 0.0]))
    S.add("hub", _hub_x(D, 1.8 * D, 0, L), "light", keys=("ES", "EI", "ITH"))
    S.add("shaft", _stepped_x(D * 0.992, -1.4 * L, 0.9 * L), "metal", keys=("es", "ei", "ITS"),
          motion=slide, explode=(-1.2 * L, 0, 0))
    S.line([(-1.6 * L, 0, 0), (1.2 * L, 0, 0)], None, "center")
    S.dim((L + 0.1 * D, -D / 2, 0), (L + 0.1 * D, D / 2, 0), f"Ø{S.val('D')}")
    S.text((L / 2, -0.9 * D - 0.3 * D, 0.9 * D), f"{S.val('code')}  ·  {S.val('kind')}", "kind", size=10.5)
    # tolerans alanı levhası
    P = _board(S, -1.4 * L, 1.15 * D, 2.6 * L, 1.6 * D, -0.9 * D)
    vals = [r["ES"], r["EI"], r["es"], r["ei"], 0]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.18 + 2
    Q = lambda u, um: P(u, (um - lo + pad) / (hi - lo + 2 * pad))
    S.line([Q(0, 0), Q(1, 0)], None, "thick")
    S.text(Q(-0.03, 0), "0", size=9)
    S.line([Q(0.15, r["ES"]), Q(0.4, r["ES"]), Q(0.4, r["EI"]), Q(0.15, r["EI"])], "ITH", "solid", closed=True)
    S.line([Q(0.5, r["es"]), Q(0.75, r["es"]), Q(0.75, r["ei"]), Q(0.5, r["ei"])], "ITS", "thick", closed=True)
    S.line([Q(0.15, r["ES"]), Q(0.4, r["ES"])], "ES", "thick")
    S.line([Q(0.15, r["EI"]), Q(0.4, r["EI"])], "EI", "thick")
    S.line([Q(0.5, r["es"]), Q(0.75, r["es"])], "es", "thick")
    S.line([Q(0.5, r["ei"]), Q(0.75, r["ei"])], "ei", "thick")
    S.line([Q(0.88, r["ES"]), Q(0.88, r["ei"])], "Smax", "thin")
    S.line([Q(0.94, r["EI"]), Q(0.94, r["es"])], "Smin", "thin")
    S.text(Q(0.275, hi + pad * 0.6), f"{r['hL']}{int(round(v['hg']))}", "ITH", size=9.5)
    S.text(Q(0.625, hi + pad * 0.6), f"{r['sL']}{int(round(v['sg']))}", "ITS", size=9.5)
    S.text(Q(0.91, lo - pad * 0.6), "S", size=9)
    for key, u, um in (("ES", 0.15, r["ES"]), ("EI", 0.15, r["EI"]), ("es", 0.75, r["es"]), ("ei", 0.75, r["ei"]),
                       ("ITH", 0.275, (r["ES"] + r["EI"]) / 2), ("ITS", 0.625, (r["es"] + r["ei"]) / 2),
                       ("Smax", 0.88, (r["ES"] + r["ei"]) / 2), ("Smin", 0.94, (r["EI"] + r["es"]) / 2)):
        S.anchor(key, Q(u, um))
    S.anchor("kind", (L / 2, -0.9 * D - 0.3 * D, 0.9 * D))
    S.anchor("code", (L * 0.2, 0.9 * D, 0))
    S.anchor("Sm", (0, D / 2, 0))
    S.anchor("Sth", (L, D / 2, 0))
    S.anchor("dTm", (L / 2, 0.9 * D, 0), "hub")


ELEM_SCENES = {"spring": spring, "shaft_key": shaft_key, "press_fit": press_fit, "journal_bearing": journal_bearing,
               "flywheel": flywheel, "iso286": iso286}
