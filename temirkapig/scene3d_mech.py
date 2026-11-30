"""Mekanizma 3B sahneleri: dört çubuk. Oynat'ta krank döner (tam dönmüyorsa kurulabilen aralıkta salınır); biyel ve sarkaç
gerçek konum çözümüyle izler, bağlama noktası eğrisi çizilir."""
import math

import numpy as np

from . import mesh as M
from .calc.mechanisms import coupler_point, fourbar_pos, fourbar_scan
from .scene3d_turbo import board_box

Z = np.array([0.0, 0, 1])


def bar(p, q, w, z0, z1, hole=0.0):
    """XY düzleminde p–q arası yuvarlak uçlu çubuk (z0..z1)."""
    p, q = np.asarray(p, float)[:2], np.asarray(q, float)[:2]
    u = q - p
    L = np.linalg.norm(u) or 1.0
    n = np.array([-u[1], u[0]]) / L * w / 2
    body = M.prism([tuple(p - n), tuple(q - n), tuple(q + n), tuple(p + n)], z0, z1)
    ends = [M.cylinder((x[0], x[1], z0), (x[0], x[1], z1), w / 2, 28) for x in (p, q)]
    return M.join([body] + ends)


def plate(pts, z0, z1):
    """Dışbükey üçgen plaka (köşeler saat tersine sıralanır)."""
    P = np.asarray(pts, float)
    c = P.mean(axis=0)
    order = np.argsort(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]))
    return M.prism([tuple(P[i]) for i in order], z0, z1)


def _rigid(ang0, p0, ang, p):
    """p0 noktası ang0 açısındayken kurulmuş parçayı p'ye ve ang açısına taşıyan (R, t)."""
    R = M.axis_rot(Z, ang - ang0)
    p0 = np.array([p0[0], p0[1], 0.0])
    return R, np.array([p[0], p[1], 0.0]) - R @ p0


def fourbar(S):
    v, r = S.v, S.r
    a, b, c, d = v["a"], v["b"], v["c"], v["d"]
    p, dl = v["p"], math.radians(v["dl"])
    t20 = math.radians(v["th2"])
    A0, B0, t30, t40 = fourbar_pos(a, b, c, d, t20)
    P0 = coupler_point(A0, t30, p, dl)
    L = max(a, b, c, d)
    w = 0.12 * L
    t = 0.06 * L
    S.view = (-18.0, 24.0)
    scan = fourbar_scan(a, b, c, d, 720)
    full = len(scan) == 720
    if not full:                                               # kurulabilen aralıkta salınım (θ₂0 içeren parça)
        lo = hi = t20
        step = 2 * math.pi / 720
        while fourbar_pos(a, b, c, d, lo - step):
            lo -= step
            if t20 - lo > 2 * math.pi:
                break
        while fourbar_pos(a, b, c, d, hi + step):
            hi += step
            if hi - t20 > 2 * math.pi:
                break
        lo, hi = lo + 0.02, hi - 0.02

    def theta(ph):
        if full:
            return t20 + ph
        mid, amp = (lo + hi) / 2, (hi - lo) / 2
        s0 = math.asin(max(-1.0, min(1.0, (t20 - mid) / amp))) if amp > 1e-9 else 0.0
        return mid + amp * math.sin(s0 + ph)

    cache = {}

    def pose(ph):
        key = round(ph, 6)
        if key not in cache:
            if len(cache) > 64:
                cache.clear()
            th = theta(ph)
            q = fourbar_pos(a, b, c, d, th) or fourbar_pos(a, b, c, d, t20)
            cache[key] = (th,) + q
        return cache[key]

    crank_m = lambda ph: _rigid(t20, (0, 0), pose(ph)[0], (0, 0))
    coup_m = lambda ph: _rigid(t30, A0, pose(ph)[3], pose(ph)[1])
    rock_m = lambda ph: _rigid(t40, (d, 0), pose(ph)[4], (d, 0))
    # zemin
    zb = -2.2 * t
    xs = [0, d] + [s[2][0] for s in scan] + [coupler_point(s[1], s[3], p, dl)[0] for s in scan]
    S.add("base", M.box(min(xs) - 0.25 * L, -0.55 * L, zb - 0.6 * t, max(xs) + 0.25 * L, -0.4 * L, zb), "light",
          explode=(0, -0.4 * L, 0))
    for x in (0.0, d):
        S.add("post", M.box(x - 0.6 * w, -0.4 * L, zb, x + 0.6 * w, 0.0, zb + 0.5 * t)
              + M.cylinder((x, 0, zb), (x, 0, 3.6 * t), 0.18 * w + 1, 20), "light", explode=(0, -0.4 * L, 0))
    # uzuvlar: krank z 0..t, sarkaç 0..t, biyel t..2t (üstte)
    S.add("crank", bar((0, 0), A0, w, 0, t), "dark", keys=("Q",), motion=crank_m)
    S.add("coupler", bar(A0, B0, 0.85 * w, 1.1 * t, 2.1 * t) + plate([A0, B0, P0], 1.2 * t, 1.9 * t)
          + M.cylinder((P0[0], P0[1], 1.1 * t), (P0[0], P0[1], 3.0 * t), 0.22 * w + 1, 20), "metal",
          keys=("t3", "w3", "al3"), rel=("mu",), motion=coup_m, explode=(0, 0, 3 * t))
    S.add("rocker", bar((d, 0), B0, w, 0, t), "dark", keys=("t4", "w4", "al4", "vB", "swing"), motion=rock_m)
    for q, m_ in ((A0, coup_m), (B0, coup_m)):
        S.add("pin", M.cylinder((q[0], q[1], -0.2 * t), (q[0], q[1], 2.4 * t), 0.18 * w + 0.5, 16), "light", motion=m_,
              explode=(0, 0, 5 * t))
    # bağlama eğrisi, sarkaç uçları, sabit uzuv çizgisi
    curve = [coupler_point(s[1], s[3], p, dl) + (3.0 * t,) for s in scan]
    if len(curve) > 2:
        S.line(curve, "xP", "curve", closed=full)
    th4s = [s[4] for s in scan]
    for k in (th4s.index(min(th4s)), th4s.index(max(th4s))):
        Bk = scan[k][2]
        S.line([(d, 0, 0.5 * t), (Bk[0], Bk[1], 0.5 * t)], "swing", "dash")
    S.line([(0, 0, 0), (d, 0, 0)], None, "center")
    S.text((0, -0.12 * L, 1.5 * t), "O₂", None, size=10)
    S.text((d, -0.12 * L, 1.5 * t), "O₄", None, size=10)
    S.text((A0[0], A0[1] + 0.1 * L, 2.5 * t), "A", None, "coupler", 10)
    S.text((B0[0], B0[1] + 0.1 * L, 2.5 * t), "B", None, "coupler", 10)
    S.text((P0[0] + 0.08 * L, P0[1] + 0.06 * L, 3.2 * t), "P", "xP", "coupler", 11)
    # θ₄ / μ levhası (arkada)
    ys = [s[2][1] for s in scan] + [c_[1] for c_ in curve] + [0]
    bx0, by0, bw, bh, bz = min(xs) - 0.1 * L, max(ys) + 0.25 * L, max(xs) - min(xs) + 0.2 * L, 0.7 * L, -0.5 * L
    S.add("board", board_box(bx0, by0, bx0 + bw, by0 + bh, bz), "light")
    zl = bz + 0.5
    lo_, hi_ = min(0.0, math.degrees(min(th4s))), max(180.0, math.degrees(max(th4s)))
    Q = lambda deg2, deg: (bx0 + 0.08 * bw + 0.84 * bw * deg2 / 360, by0 + 0.12 * bh + 0.76 * bh * (deg - lo_) / (hi_ - lo_), zl)
    S.line([Q(0, max(lo_, 0)), Q(360, max(lo_, 0))], None, "thin")
    S.line([Q(0, lo_), Q(0, hi_)], None, "thin")
    S.text(Q(375, max(lo_, 0)), "θ₂")
    S.line([Q(math.degrees(s[0]), math.degrees(s[4])) for s in scan], "t4", "thick")
    mus = [math.degrees(math.acos(min(1.0, abs(math.cos(s[3] - s[4]))))) for s in scan]
    S.line([Q(math.degrees(s[0]), m_) for s, m_ in zip(scan, mus)], "mu", "dash")
    S.line([Q(0, 40), Q(360, 40)], "mumin", "thin")
    S.text((bx0 + bw / 2, by0 - 0.06 * L, zl), f"{S.val('kind')}  ·  μ_min = {S.val('mumin')}", "kind", size=10)
    km, kM = mus.index(min(mus)), mus.index(max(mus))

    mid = lambda q0, q1, f=0.5: (q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f)
    S.anchor("kind", (bx0 + bw * 0.25, by0 - 0.06 * L, zl))
    S.anchor("t3", mid(A0, B0, 0.35) + (2.1 * t,), "coupler")
    S.anchor("w3", mid(A0, B0, 0.6) + (2.1 * t,), "coupler")
    S.anchor("al3", mid(A0, B0, 0.8) + (2.1 * t,), "coupler")
    S.anchor("t4", mid((d, 0), B0, 0.6) + (t,), "rocker")
    S.anchor("w4", mid((d, 0), B0, 0.4) + (t,), "rocker")
    S.anchor("al4", mid((d, 0), B0, 0.25) + (t,), "rocker")
    S.anchor("vB", (B0[0], B0[1], 2.4 * t), "rocker")
    S.anchor("mu", (B0[0], B0[1], 2.1 * t), "coupler")
    S.anchor("mumin", Q(math.degrees(scan[km][0]), mus[km]))
    S.anchor("mumax", Q(math.degrees(scan[kM][0]), mus[kM]))
    S.anchor("swing", (d, 0, 0.5 * t))
    S.anchor("Q", mid((0, 0), A0) + (t,), "crank")
    S.anchor("xP", (P0[0], P0[1], 3.0 * t), "coupler")
    S.anchor("yP", (P0[0], P0[1], 2.4 * t), "coupler")
    S.anchor("vP", (P0[0], P0[1], 1.8 * t), "coupler")


MECH_SCENES = {"fourbar": fourbar}
