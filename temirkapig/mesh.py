"""Basit katı modeller (numpy): kutu, silindir, boru, koni, ok, prizma, dişli, yay. Y yukarı, birim mm.

Her işlev Mesh döndürür: pos (n, 3) ve nrm (n, 3), üçgen listesi (her üç köşe bir üçgen)."""
import functools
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
    """d yönünü z ekseni yapan dönme matrisi (sütunlar u, v, d). Küçük vektörde numpy yavaş: düz aritmetik."""
    dx, dy, dz = (float(t) for t in d)
    n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / n, dy / n, dz / n
    ux, uy, uz = (0.0, 1.0, 0.0) if abs(dy) < 0.9 else (1.0, 0.0, 0.0)
    ux, uy, uz = uy * dz - uz * dy, uz * dx - ux * dz, ux * dy - uy * dx          # up × d
    n = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / n, uy / n, uz / n
    vx, vy, vz = dy * uz - dz * uy, dz * ux - dx * uz, dx * uy - dy * ux          # d × u
    return np.array([[ux, vx, dx], [uy, vy, dy], [uz, vz, dz]])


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


@functools.lru_cache(maxsize=128)
def _unit_cylinder(seg, caps, a0, a1):
    """r = 1, L = 1 silindir (z ekseni boyunca): (pos, nrm). cylinder bunu ölçekleyip döndürür (zincirde yüzlerce)."""
    c, full = _ring(1.0, seg, a0, a1)
    c = _close(c, full)
    b = np.c_[c, np.zeros(len(c))]
    tp = np.c_[c, np.ones(len(c))]
    nn = np.c_[c, np.zeros(len(c))]
    pos = [_quads(b[:-1], b[1:], tp[1:], tp[:-1])]
    nrm = [_quads(nn[:-1], nn[1:], nn[1:], nn[:-1])]
    if caps:
        k = len(b) - 1
        pos.append(np.stack([np.tile((0.0, 0.0, 0.0), (k, 1)), b[1:], b[:-1]], axis=1).reshape(-1, 3))
        pos.append(np.stack([np.tile((0.0, 0.0, 1.0), (k, 1)), tp[:-1], tp[1:]], axis=1).reshape(-1, 3))
        nrm += [np.tile((0.0, 0.0, -1.0), (3 * k, 1)), np.tile((0.0, 0.0, 1.0), (3 * k, 1))]
    pos, nrm = np.concatenate(pos), np.concatenate(nrm)
    pos.flags.writeable = nrm.flags.writeable = False
    return pos, nrm


def cylinder(p0, p1, r, seg=48, caps=True, a0=0.0, a1=2 * math.pi):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    R = _frame(p1 - p0)
    pos, nrm = _unit_cylinder(int(seg), bool(caps), float(a0), float(a1))
    return Mesh((pos * (r, r, L)) @ R.T + p0, nrm @ R.T)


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


# ---------------------------------------------------------------- evolvent dişliler
def _inv(a):
    return math.tan(a) - a


def gear_outline(z, mt, alpha_t, mn=None, internal=False, steps=7):
    """Evolvent dişli konturu (alın düzlemi, merkez orijin), açısı artan noktalar; 0. diş +x yönünde.
    İç dişlide (halka) kontur iç yüzeydir: dişler içe bakar, 0. diş boşluğu +x yönündedir."""
    mn = mn or mt
    rp = mt * z / 2
    rb = rp * math.cos(alpha_t)
    if internal:
        r_root, r_tip = rp + 1.25 * mn, rp - mn
    else:
        r_root, r_tip = max(rp - 1.25 * mn, 0.35 * rp), rp + mn
    step = 2 * math.pi / z
    psi_p = math.pi / (2 * z)
    inv_t = _inv(alpha_t)

    def psi(r):
        r = max(r, rb)
        return psi_p + inv_t - _inv(math.acos(min(1.0, rb / r)))

    rs = [r_root + (r_tip - r_root) * k / steps for k in range(steps + 1)]
    if internal:
        hs = [min(max(step / 2 - psi(r), 0.05 * step), 0.47 * step) for r in rs]
        c0 = step / 2
    else:
        hs = [min(max(psi(r), 0.05 * step), 0.47 * step) for r in rs]
        c0 = 0.0
    pts = []
    for k in range(z):
        c = c0 + k * step
        for r, h in zip(rs, hs):
            pts.append((r * math.cos(c - h), r * math.sin(c - h)))
        pts.append((r_tip * math.cos(c), r_tip * math.sin(c)))
        for r, h in zip(reversed(rs), reversed(hs)):
            pts.append((r * math.cos(c + h), r * math.sin(c + h)))
        a0, a1 = c + hs[0], c + step - hs[0]
        for j in (1, 2):
            a = a0 + (a1 - a0) * j / 3
            pts.append((r_root * math.cos(a), r_root * math.sin(a)))
    return np.array(pts)


def _rot2(P, a):
    c, s = math.cos(a), math.sin(a)
    return P @ np.array([[c, s], [-s, c]])


def gear_solid(outline, z0, z1, r_other, internal=False, twist=0.0, scale1=1.0, layers=1, twist0=0.0):
    """Konturu z0..z1 arasında uzatır. Dış dişlide r_other mil deliği, iç dişlide halkanın dış yarıçapı.
    twist: z0'dan z1'e dönme (helis, rad); scale1: z1'deki kontur ölçeği (konik dişli, tepeye doğru)."""
    O = np.asarray(outline, float)
    ang = np.arctan2(O[:, 1], O[:, 0])
    C = np.c_[r_other * np.cos(ang), r_other * np.sin(ang)]
    L = max(1, int(layers))
    ro, rc = [], []
    for k in range(L + 1):
        f = k / L
        zz = z0 + (z1 - z0) * f
        a = twist0 + twist * f
        s = 1 + (scale1 - 1) * f
        o, c = _rot2(O * s, a), _rot2(C, a)
        o, c = np.concatenate([o, o[:1]]), np.concatenate([c, c[:1]])
        ro.append(np.c_[o, np.full(len(o), zz)])
        rc.append(np.c_[c, np.full(len(c), zz)])
    parts = []
    for k in range(L):
        b, t = ro[k], ro[k + 1]
        q = _quads(b[1:], b[:-1], t[:-1], t[1:]) if internal else _quads(b[:-1], b[1:], t[1:], t[:-1])
        parts.append(Mesh(q))
        b, t = rc[k], rc[k + 1]
        q = _quads(b[:-1], b[1:], t[1:], t[:-1]) if internal else _quads(b[1:], b[:-1], t[:-1], t[1:])
        n = q.copy()
        n[:, 2] = 0
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        parts.append(Mesh(q, n if internal else -n))
    for k, top in ((0, False), (L, True)):
        inn, out = (ro[k], rc[k]) if internal else (rc[k], ro[k])
        q = _quads(inn[:-1], out[:-1], out[1:], inn[1:])
        if not top:
            q = q.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        parts.append(Mesh(q))
    return join(parts)


def axis_rot(axis, ang):
    """axis etrafında ang (rad) dönme matrisi (Rodrigues)."""
    k = np.asarray(axis, float)
    k = k / (np.linalg.norm(k) or 1)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * (K @ K)


def frame(d):
    return _frame(d)


# ---------------------------------------------------------------- cıvata bağlantıları
def _y_up(m):
    """XY'de kurulup z boyunca uzatılmış modeli Y eksenine çevirir: (x, y, z) → (x, z, −y)."""
    return m.rotated(rot_x(-90))


def hex_points(s, n_edge=1):
    """Anahtar ağzı s olan altıgen (saat yönü tersine); n_edge > 1 ise kenarlar sıklaştırılır."""
    R = s / math.sqrt(3)
    c = [(R * math.cos(math.radians(30 + 60 * k)), R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    out = []
    for k in range(6):
        (x0, y0), (x1, y1) = c[k], c[(k + 1) % 6]
        for j in range(n_edge):
            t = j / n_edge
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    if n_edge > 1:                        # açıya göre sırala (ring_extrude için)
        out.sort(key=lambda p: math.atan2(p[1], p[0]))
    return out


def hex_prism(c, s, y0, y1):
    """Altıgen cıvata başı: merkez c = (x, z), Y boyunca y0..y1."""
    return _y_up(prism(hex_points(s), y0, y1)).moved((c[0], 0, c[1]))


def hex_nut(c, s, r_in, y0, y1):
    return _y_up(ring_extrude(hex_points(s, 6), r_in, y0, y1)).moved((c[0], 0, c[1]))


def _ray_exit(o, u, cands):
    best = None
    for kind, a, b in cands:
        if kind == "circle_out":
            bb, cc = o @ u, o @ o - a * a
            t = -bb + math.sqrt(max(bb * bb - cc, 0.0))
        elif kind == "circle_in":
            bb, cc = o @ u, o @ o - a * a
            disc = bb * bb - cc
            if disc < 0:
                continue
            t = -bb - math.sqrt(disc)
        else:                              # yarım doğru (orijinden a açısıyla)
            nrm = np.array([-math.sin(a), math.cos(a)])
            den = nrm @ u
            if abs(den) < 1e-12:
                continue
            t = -(nrm @ o) / den
            if (o + t * u) @ np.array([math.cos(a), math.sin(a)]) <= 0:
                continue
        if t > 1e-9 and (best is None or t < best):
            best = t
    return best


def _holed_cell(outline_fn, rh, z0, z1, k=72, extra=()):
    """Delik merkezinden yıldız biçimli hücre (dış sınır outline_fn(ψ) → nokta) ile rh delik arasında katı."""
    ang = sorted(set([-math.pi + 2 * math.pi * j / k for j in range(k)] + list(extra)))
    pts = [outline_fn(a) for a in ang]
    return ring_extrude(pts, rh, z0, z1)


def holed_disc(r_in, r_out, rb, n, rh, y0, y1, k=64):
    """Y eksenli flanş halkası (r_in = 0: kör flanş), rb çaplı dairede n adet rh delik; 0. delik +x'te.
    Her delik için bir dilim kurulur (dilim delik merkezinden yıldız biçimli)."""
    al = math.pi / n
    o = np.array([rb, 0.0])
    cands = [("circle_out", r_out, 0), ("line", al, 0), ("line", -al, 0)]
    corners = [(r_out * math.cos(al), r_out * math.sin(al)), (r_out * math.cos(al), -r_out * math.sin(al))]
    if r_in > 0:
        cands.append(("circle_in", r_in, 0))
        corners += [(r_in * math.cos(al), r_in * math.sin(al)), (r_in * math.cos(al), -r_in * math.sin(al))]
    else:
        corners.append((0.0, 0.0))
    extra = [math.atan2(cy, cx - rb) for cx, cy in corners]

    def edge(a):
        u = np.array([math.cos(a), math.sin(a)])
        t = _ray_exit(o, u, cands) or rh * 1.5
        return (t * u[0], t * u[1])

    cell = _holed_cell(edge, rh, y0, y1, k, extra).moved((rb, 0, 0))
    return _y_up(join([cell.rotated(rot_z(math.degrees(2 * al * i))) for i in range(n)]))


def holed_plate(x0, x1, z0, z1, holes, pitch, rh, y0, y1, k=48):
    """Y yönünde y0..y1 kalınlıkta levha; holes: (x, z) merkezli, pitch kenarlı kare hücrelerde rh delikler.
    Hücre dışında kalan alan kutularla doldurulur (hücreler bir ızgarada, levhanın içinde olmalı)."""
    h = pitch / 2

    def edge(a):
        c, s = math.cos(a), math.sin(a)
        f = h / max(abs(c), abs(s))
        return (f * c, f * s)

    corners = [math.pi / 4 + j * math.pi / 2 - math.pi for j in range(4)]
    cell = _y_up(_holed_cell(edge, rh, y0, y1, k, corners))
    parts = [cell.moved((x, 0, z)) for x, z in holes]
    if holes:
        hx = sorted({round(x, 6) for x, _ in holes})
        hz = sorted({round(z, 6) for _, z in holes})
        gx0, gx1, gz0, gz1 = hx[0] - h, hx[-1] + h, hz[0] - h, hz[-1] + h
        have = {(round(x, 6), round(z, 6)) for x, z in holes}
        for x in hx:                       # ızgarada boş kalan hücreler
            for z in hz:
                if (x, z) not in have:
                    parts.append(box(x - h, y0, z - h, x + h, y1, z + h))
    else:
        gx0 = gx1 = x0
        gz0, gz1 = z0, z0
    for bx0, bz0, bx1, bz1 in ((x0, z0, gx0, z1), (gx1, z0, x1, z1), (gx0, z0, gx1, gz0), (gx0, gz1, gx1, z1)):
        if bx1 - bx0 > 1e-6 and bz1 - bz0 > 1e-6:
            parts.append(box(bx0, y0, bz0, bx1, y1, bz1))
    return join(parts)


def bevel_solid(outline, rp, delta, Re, b, bore):
    """Düz konik dişli (yerel eksen +z, tepe z = Re·cos δ). Diş profili arka konide (Tredgold): bölüm
    dairesinden h kadar dışarıdaki nokta koni normali (cos δ, sin δ) yönünde taşınır; iç uç tepeye doğru
    (Re − b) / Re ölçeğiyle küçülür. Delik r = bore, arka yüz z ≈ 0."""
    O = np.asarray(outline, float)
    r = np.hypot(O[:, 0], O[:, 1])
    th = np.arctan2(O[:, 1], O[:, 0])
    h = r - rp
    R2 = rp + h * math.cos(delta)
    th2 = th * 1.0
    zz = h * math.sin(delta)
    o_out = np.c_[R2 * np.cos(th2), R2 * np.sin(th2), zz]
    apex = np.array([0.0, 0.0, Re * math.cos(delta)])
    k = (Re - b) / Re
    o_in = apex + (o_out - apex) * k
    zb_in = (1 - k) * apex[2]
    c_out = np.c_[bore * np.cos(th), bore * np.sin(th), np.full(len(th), min(0.0, zz.min()))]
    c_in = np.c_[bore * np.cos(th), bore * np.sin(th), np.full(len(th), zb_in + min(0.0, zz.min()) * k)]
    ro = [np.concatenate([x, x[:1]]) for x in (o_out, o_in)]
    rc = [np.concatenate([x, x[:1]]) for x in (c_out, c_in)]
    parts = []
    b0, t0 = ro
    parts.append(Mesh(_quads(b0[:-1], b0[1:], t0[1:], t0[:-1])))
    b0, t0 = rc
    q = _quads(b0[1:], b0[:-1], t0[:-1], t0[1:])
    n = q.copy()
    n[:, 2] = 0
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    parts.append(Mesh(q, -n))
    for k_, top in ((0, False), (1, True)):
        inn, out = rc[k_], ro[k_]
        q = _quads(inn[:-1], out[:-1], out[1:], inn[1:])
        if not top:
            q = q.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        parts.append(Mesh(q))
    return join(parts)
