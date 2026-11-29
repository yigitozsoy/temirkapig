"""Basit katı modeller (numpy): kutu, silindir, boru, koni, ok, prizma, dişli, yay. Y yukarı, birim mm.

Her işlev Mesh döndürür: pos (n, 3) ve nrm (n, 3), üçgen listesi (her üç köşe bir üçgen)."""
import math

import numpy as np


class Mesh:
    __slots__ = ("pos", "nrm")

    def __init__(self, pos, nrm=None):
        self.pos = np.ascontiguousarray(pos, dtype=np.float32).reshape(-1, 3)
        self.nrm = flat_normals(self.pos) if nrm is None else np.ascontiguousarray(nrm, dtype=np.float32).reshape(-1, 3)

    def __add__(self, o):
        return Mesh(np.concatenate([self.pos, o.pos]), np.concatenate([self.nrm, o.nrm]))

    def moved(self, d):
        return Mesh(self.pos + np.asarray(d, dtype=np.float32), self.nrm)

    def rotated(self, R):
        R = np.asarray(R, dtype=np.float32)
        return Mesh(self.pos @ R.T, self.nrm @ R.T)


def join(meshes):
    meshes = [m for m in meshes if m is not None and len(m.pos)]
    return Mesh(np.concatenate([m.pos for m in meshes]), np.concatenate([m.nrm for m in meshes]))


def flat_normals(pos):
    if not len(pos):
        return np.zeros((0, 3), np.float32)
    t = pos.reshape(-1, 3, 3)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.where(ln < 1e-12, 1, ln)
    return np.repeat(n, 3, axis=0).astype(np.float32)


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _frame(d):
    """d yönünü z ekseni yapan dönme matrisi (sütunlar u, v, d)."""
    d = np.asarray(d, float)
    d = d / (np.linalg.norm(d) or 1)
    up = np.array([0, 1, 0]) if abs(d[1]) < 0.9 else np.array([1, 0, 0])
    u = np.cross(up, d)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return np.stack([u, v, d], axis=1)


def _quads(a, b, c, d):
    """a-b-c-d (saat yönü tersine, dışa bakan) dörtgenler → üçgen köşe dizisi. Hepsi (n, 3)."""
    return np.stack([a, b, c, a, c, d], axis=1).reshape(-1, 3)


def box(x0, y0, z0, x1, y1, z1):
    p = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    tri = []
    for a, b, c, d in f:
        tri += [p[a], p[b], p[c], p[a], p[c], p[d]]
    return Mesh(np.array(tri))


def _ring(r, seg, a0=0.0, a1=2 * math.pi):
    full = abs(a1 - a0 - 2 * math.pi) < 1e-9
    n = seg if full else seg + 1
    t = np.linspace(a0, a1, n, endpoint=not full)
    return np.stack([r * np.cos(t), r * np.sin(t)], axis=1), full


def _close(arr, full):
    return np.concatenate([arr, arr[:1]]) if full else arr


def cylinder(p0, p1, r, seg=48, caps=True, a0=0.0, a1=2 * math.pi):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = _frame(p1 - p0)
    c, full = _ring(1.0, seg, a0, a1)
    c = _close(c, full)
    b = np.c_[c * r, np.zeros(len(c))]
    tp = np.c_[c * r, np.full(len(c), L)]
    nn = np.c_[c, np.zeros(len(c))]
    pos = _quads(b[:-1], b[1:], tp[1:], tp[:-1])
    nrm = _quads(nn[:-1], nn[1:], nn[1:], nn[:-1])
    m = Mesh(pos, nrm)
    if caps:
        z0 = np.zeros(3)
        z1 = np.array([0, 0, L])
        bot = np.stack([np.tile(z0, (len(b) - 1, 1)), b[1:], b[:-1]], axis=1).reshape(-1, 3)
        top = np.stack([np.tile(z1, (len(b) - 1, 1)), tp[:-1], tp[1:]], axis=1).reshape(-1, 3)
        m = m + Mesh(bot) + Mesh(top)
    return m.rotated(R).moved(p0)


def tube(p0, p1, ro, ri, seg=64, a0=0.0, a1=2 * math.pi):
    """İçi boş silindir; a0..a1 açı aralığı (kesik boru için)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = _frame(p1 - p0)
    c, full = _ring(1.0, seg, a0, a1)
    c = _close(c, full)
    z = np.zeros(len(c))
    ob, ot = np.c_[c * ro, z], np.c_[c * ro, z + L]
    ib, it = np.c_[c * ri, z], np.c_[c * ri, z + L]
    n = np.c_[c, z]
    parts = [Mesh(_quads(ob[:-1], ob[1:], ot[1:], ot[:-1]), _quads(n[:-1], n[1:], n[1:], n[:-1])),
             Mesh(_quads(ib[1:], ib[:-1], it[:-1], it[1:]), _quads(-n[1:], -n[:-1], -n[:-1], -n[1:])),
             Mesh(_quads(ib[:-1], ib[1:], ob[1:], ob[:-1])), Mesh(_quads(ot[:-1], ot[1:], it[1:], it[:-1]))]
    if not full:
        for k, sgn in ((0, 1), (-1, -1)):
            q = [ib[k], ob[k], ot[k], it[k]]
            if sgn < 0:
                q = q[::-1]
            parts.append(Mesh(_quads(*[np.array([x]) for x in q])))
    return join(parts).rotated(R).moved(p0)


def cone(p0, p1, r, seg=48):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = _frame(p1 - p0)
    c, _ = _ring(1.0, seg)
    c = np.concatenate([c, c[:1]])
    b = np.c_[c * r, np.zeros(len(c))]
    tip = np.array([0, 0, L])
    k = r / L
    nn = np.c_[c, np.full(len(c), k)]
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    side = np.stack([b[:-1], b[1:], np.tile(tip, (len(b) - 1, 1))], axis=1).reshape(-1, 3)
    sn = np.stack([nn[:-1], nn[1:], (nn[:-1] + nn[1:]) / 2], axis=1).reshape(-1, 3)
    base = np.stack([np.zeros((len(b) - 1, 3)), b[1:], b[:-1]], axis=1).reshape(-1, 3)
    return (Mesh(side, sn) + Mesh(base)).rotated(R).moved(p0)


def arrow(p0, p1, r, head=None):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    if L < 1e-9:
        return None
    d = (p1 - p0) / L
    h = min(head or r * 6, L * 0.45)
    m = p1 - d * h
    return cylinder(p0, m, r, 24) + cone(m, p1, r * 2.4, 32)


def prism(poly, z0, z1):
    """Dışbükey çokgeni (XY, saat yönü tersine) z0..z1 arasında uzatır."""
    P = np.asarray(poly, float)
    n = len(P)
    b = np.c_[P, np.full(n, z0)]
    t = np.c_[P, np.full(n, z1)]
    tri = []
    for i in range(1, n - 1):
        tri += [b[0], b[i + 1], b[i], t[0], t[i], t[i + 1]]
    for i in range(n):
        j = (i + 1) % n
        tri += [b[i], b[j], t[j], b[i], t[j], t[i]]
    return Mesh(np.array(tri))


def ring_extrude(outer, r_in, z0, z1, seg_in=None):
    """Merkez etrafında yıldız biçimli dış profil (açısı artan noktalar) ile r_in delik arasında halka, z0..z1.
    Dişli gövdesi için: her dış noktanın deliğe aynı açıda karşılığı alınır."""
    O = np.asarray(outer, float)
    ang = np.arctan2(O[:, 1], O[:, 0])
    I = np.c_[r_in * np.cos(ang), r_in * np.sin(ang)]
    O2, I2 = np.concatenate([O, O[:1]]), np.concatenate([I, I[:1]])
    n = len(O2)
    ob, ot = np.c_[O2, np.full(n, z0)], np.c_[O2, np.full(n, z1)]
    ib, it = np.c_[I2, np.full(n, z0)], np.c_[I2, np.full(n, z1)]
    a2 = np.concatenate([ang, ang[:1]])
    inn = np.c_[-np.cos(a2), -np.sin(a2), np.zeros(n)]
    parts = [Mesh(_quads(ob[:-1], ob[1:], ot[1:], ot[:-1])),                       # diş yüzleri
             Mesh(_quads(ib[1:], ib[:-1], it[:-1], it[1:]), _quads(inn[1:], inn[:-1], inn[:-1], inn[1:])),
             Mesh(_quads(ib[:-1], ib[1:], ob[1:], ob[:-1])[:, :] * 1),                # alt (z0) yüzü
             Mesh(_quads(it[:-1], ot[:-1], ot[1:], it[1:]))]                           # üst (z1) yüzü
    # alt yüz dışa (−z) baksın
    bot = parts[2].pos.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
    parts[2] = Mesh(bot)
    return join(parts)


def gear_profile(z, m, alpha_deg, steps=6):
    """Düz dişli dış profili (kremayer yaklaşımı), orijin merkezli, mm."""
    rp = m * z / 2
    ra, rf = rp + m, max(rp - 1.25 * m, 0.2 * rp)
    p = math.pi * m
    tg = math.tan(math.radians(alpha_deg))

    def half(r):
        t = p / 2 + 2 * (rp - r) * tg
        t = min(max(t, 0.12 * m), p - 0.12 * m)
        return t / (2 * r)

    radii = [rf + (ra - rf) * k / steps for k in range(steps + 1)]
    pts = []
    for k in range(z):
        th = 2 * math.pi * k / z
        for r in radii:
            a = th - half(r)
            pts.append((r * math.cos(a), r * math.sin(a)))
        for r in reversed(radii):
            a = th + half(r)
            pts.append((r * math.cos(a), r * math.sin(a)))
        for j in (1, 2):
            a = th + half(rf) + (2 * math.pi / z - 2 * half(rf)) * j / 3
            pts.append((rf * math.cos(a), rf * math.sin(a)))
    return pts


def sweep(path, r, seg=14):
    """Yol boyunca r yarıçaplı boru (yay teli). Paralel taşımalı çerçeve."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0, 1, 0]) if abs(T[0][1]) < 0.9 else np.array([1, 0, 0])
    N = [np.cross(up, T[0])]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        n = N[-1] - np.dot(N[-1], T[i]) * T[i]
        N.append(n / (np.linalg.norm(n) or 1))
    N = np.array(N)
    B = np.cross(T, N)
    t = np.linspace(0, 2 * math.pi, seg + 1)
    ring = np.cos(t)[None, :, None] * N[:, None, :] + np.sin(t)[None, :, None] * B[:, None, :]   # (n, seg+1, 3)
    V = P[:, None, :] + r * ring
    a, b = V[:-1, :-1].reshape(-1, 3), V[:-1, 1:].reshape(-1, 3)
    c, d = V[1:, 1:].reshape(-1, 3), V[1:, :-1].reshape(-1, 3)
    na, nb = ring[:-1, :-1].reshape(-1, 3), ring[:-1, 1:].reshape(-1, 3)
    nc, nd = ring[1:, 1:].reshape(-1, 3), ring[1:, :-1].reshape(-1, 3)
    return Mesh(_quads(a, d, c, b), _quads(na, nd, nc, nb))


def helix(R, y0, y1, turns, n=360):
    t = np.linspace(0, 2 * math.pi * turns, n)
    return np.c_[R * np.cos(t), y0 + (y1 - y0) * t / t[-1], R * np.sin(t)]
