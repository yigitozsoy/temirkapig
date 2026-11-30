"""Ayrıntılı ortak 3B parçalar: pahlı / kademeli mil, rulman, cıvata–somun–rondela, delikli flanş, boru dirseği,
kanatçıklı elektrik motoru, taban şasesi, uçları kapalı basma yayı. Hepsi Z ekseninde kurulur, sonra `place` ile
istenen eksene ve noktaya taşınır. Birim mm."""
import math

import numpy as np

from . import mesh as M


def _R(axis):
    ax = np.asarray(axis, float)
    if abs(ax[0]) < 1e-12 and abs(ax[1]) < 1e-12:
        return np.eye(3) if ax[2] > 0 else M.rot_x(180)
    return M.frame(ax)


def place(m, c=(0, 0, 0), axis=(0, 0, 1)):
    """Z ekseninde kurulmuş modeli axis yönüne çevirip c'ye taşır."""
    return m.rotated(_R(axis)).moved(c)


def to_world(p, c=(0, 0, 0), axis=(0, 0, 1)):
    """place ile aynı dönüşümle yerel noktayı (x, y[, z]) dünyaya taşır."""
    q = np.zeros(3)
    q[:len(p)] = p
    return _R(axis) @ q + np.asarray(c, float)


def lathe(prof, seg=64, a0=0.0, a1=2 * math.pi):
    """(r, z) profilini Z çevresinde döndürür; yüzeyler çevre yönünde yumuşak gölgeli. Kapalı katı için profil
    eksenden başlayıp (r, z düzleminde saat yönü tersine) eksende biter; dışa bakan yüzler böyle olur."""
    P = np.asarray(prof, float)
    t = np.linspace(a0, a1, seg + 1)
    c, s = np.cos(t), np.sin(t)
    pos, nrm = [], []
    for (r0, z0), (r1, z1) in zip(P[:-1], P[1:]):
        dr, dz = r1 - r0, z1 - z0
        ln = math.hypot(dr, dz)
        if ln < 1e-12:
            continue
        nr, nz = dz / ln, -dr / ln
        p00 = np.c_[r0 * c[:-1], r0 * s[:-1], np.full(seg, z0)]
        p01 = np.c_[r0 * c[1:], r0 * s[1:], np.full(seg, z0)]
        p10 = np.c_[r1 * c[:-1], r1 * s[:-1], np.full(seg, z1)]
        p11 = np.c_[r1 * c[1:], r1 * s[1:], np.full(seg, z1)]
        n0 = np.c_[nr * c[:-1], nr * s[:-1], np.full(seg, nz)]
        n1 = np.c_[nr * c[1:], nr * s[1:], np.full(seg, nz)]
        pos.append(np.stack([p00, p01, p11, p00, p11, p10], axis=1).reshape(-1, 3))
        nrm.append(np.stack([n0, n1, n1, n0, n1, n0], axis=1).reshape(-1, 3))
    m = M.Mesh(np.concatenate(pos), np.concatenate(nrm))
    if abs(a1 - a0 - 2 * math.pi) > 1e-9:                  # kesik dönel: iki kesit yüzü
        poly = [(r, z) for r, z in P]
        m = m + _section(poly, a0, True) + _section(poly, a1, False)
    return m


def _section(poly, a, first):
    """Profil çokgenini a açısındaki yarım düzlemde üçgenler (yelpaze, kabaca dışbükey profiller için)."""
    P = np.asarray(poly, float)
    if len(P) < 3:
        return M.Mesh(np.zeros((0, 3)))
    c, s = math.cos(a), math.sin(a)
    V = np.c_[P[:, 0] * c, P[:, 0] * s, P[:, 1]]
    cen = V.mean(axis=0)
    tri = []
    for i in range(len(V) - 1):
        tri += [cen, V[i], V[i + 1]] if first else [cen, V[i + 1], V[i]]
    return M.Mesh(np.array(tri))


def stepped(steps, ch=0.0):
    """Kademeli mil profili: steps = [(z0, z1, r), ...] (ardışık). Her kademenin dış köşesi ch kadar pahlı
    (komşusundan büyükse). Döndürülecek (r, z) profilini verir."""
    out = [(0.0, steps[0][0])]
    for i, (z0, z1, r) in enumerate(steps):
        rl = steps[i - 1][2] if i > 0 else 0.0
        rr = steps[i + 1][2] if i + 1 < len(steps) else 0.0
        L = z1 - z0
        cl = min(ch, max(r - rl, 0.0) * 0.6, 0.3 * L) if r > rl else 0.0
        cr = min(ch, max(r - rr, 0.0) * 0.6, 0.3 * L) if r > rr else 0.0
        out += [(r - cl, z0), (r, z0 + cl), (r, z1 - cr), (r - cr, z1)]
    out.append((0.0, steps[-1][1]))
    return out


def shaft(steps, ch=0.0, seg=56, c=(0, 0, 0), axis=(0, 0, 1)):
    return place(lathe(stepped(steps, ch), seg), c, axis)


def ring(ri, ro, z0, z1, ch=0.0, seg=64):
    """Pahlı halka (rondela, burç): Z boyunca z0..z1."""
    c = min(ch, 0.3 * (ro - ri), 0.3 * (z1 - z0))
    prof = [(ri + c, z0), (ro - c, z0), (ro, z0 + c), (ro, z1 - c), (ro - c, z1), (ri + c, z1), (ri, z1 - c),
            (ri, z0 + c), (ri + c, z0)]
    return lathe(prof, seg)


# ---------------------------------------------------------------- rulman
def bearing(d, D, B, c=(0, 0, 0), axis=(0, 0, 1), n=None, seg=64, a0=0.0, a1=2 * math.pi):
    """Sabit bilyeli rulman: (bilezikler, bilyeler + kafes). Delik d, dış çap D, genişlik B.
    a0..a1 ile bilezikler kesik çizilebilir (içi görünsün)."""
    ri, ro = d / 2, D / 2
    t = ro - ri
    rp = (ro + ri) / 2
    db = 0.58 * t
    rg = 0.53 * db
    ch = 0.06 * t
    oi, io = rp + 0.3 * db, rp - 0.3 * db          # dış bileziğin iç, iç bileziğin dış yarıçapı
    zg = math.sqrt(max(rg * rg - (oi - rp) ** 2, 0.0))
    gz = np.linspace(zg, -zg, 13)
    outer = [(oi + ch, -B / 2), (ro - ch, -B / 2), (ro, -B / 2 + ch), (ro, B / 2 - ch), (ro - ch, B / 2),
             (oi + ch, B / 2), (oi, B / 2 - ch)] + [(rp + math.sqrt(max(rg * rg - z * z, 0)), z) for z in gz] \
        + [(oi, -B / 2 + ch), (oi + ch, -B / 2)]
    inner = [(ri + ch, -B / 2), (io, -B / 2), (io, -zg)] + [(rp - math.sqrt(max(rg * rg - z * z, 0)), z)
                                                            for z in gz[::-1]] \
        + [(io, B / 2), (ri + ch, B / 2), (ri, B / 2 - ch), (ri, -B / 2 + ch), (ri + ch, -B / 2)]
    rings = lathe(outer, seg, a0, a1) + lathe(inner, seg, a0, a1)
    n = n or max(7, int(2 * math.pi * rp / (1.45 * db)))
    from .scene3d_turbo import sphere
    balls = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        balls.append(sphere((rp * math.cos(a), rp * math.sin(a), 0), db / 2 * 0.98, 8))
    cage = ring(rp - 0.16 * db, rp + 0.16 * db, 0.42 * db, 0.56 * db, 0, seg) \
        + ring(rp - 0.16 * db, rp + 0.16 * db, -0.56 * db, -0.42 * db, 0, seg)
    return place(rings, c, axis), place(M.join(balls) + cage, c, axis)


# ---------------------------------------------------------------- cıvata, somun, rondela
def _hex(s, z0, z1):
    return M.prism(M.hex_points(s), z0, z1)


def _hex_nut(s, r_in, z0, z1):
    return M.ring_extrude(M.hex_points(s, 6), r_in, z0, z1)


def bolt(d, L, c=(0, 0, 0), axis=(0, 0, 1), thread=None, seg=24):
    """Altıgen başlı cıvata. Baş z < 0 tarafında (yüzü z = 0'da), gövde +axis boyunca L. thread: dişli boy."""
    s, k = 1.6 * d, 0.65 * d
    head = _hex(s, -k, -0.08 * k) + lathe([(0, -0.08 * k), (0.47 * s, -0.08 * k), (0.47 * s, 0), (0, 0)], seg) \
        + lathe([(0, -k - 0.06 * k), (0.42 * s, -k - 0.06 * k), (0.5 * s, -k), (0, -k)], seg)
    r = d / 2
    tl = min(thread or 0.6 * L, L)
    body = lathe([(0, 0), (r, 0), (r, L - tl), (0.92 * r, L - tl + 0.1 * d), (0.92 * r, L - 0.1 * d),
                  (0.7 * r, L), (0, L)], seg)
    pitch = 0.2 * d
    turns = max(1.0, (tl - 0.2 * d) / pitch)
    hx = M.helix(0.93 * r, L - tl + 0.1 * d, L - 0.12 * d, turns, int(12 * turns) + 2)
    thr = M.sweep(np.c_[hx[:, 0], hx[:, 2], hx[:, 1]], 0.085 * d, 4)
    return place(head + body + thr, c, axis)


def nut(d, c=(0, 0, 0), axis=(0, 0, 1), seg=24):
    """Altıgen somun, z = 0 yüzünden +axis yönünde 0.8 d."""
    s, m = 1.6 * d, 0.8 * d
    body = _hex_nut(s, 0.5 * d, 0.06 * m, m - 0.06 * m) + ring(0.5 * d, 0.47 * s, 0, 0.06 * m, 0, seg) \
        + ring(0.5 * d, 0.47 * s, m - 0.06 * m, m, 0, seg)
    return place(body, c, axis)


def washer(d, c=(0, 0, 0), axis=(0, 0, 1), seg=32):
    return place(ring(0.54 * d, 1.0 * d, 0, 0.18 * d, 0.03 * d, seg), c, axis)


def bolt_set(d, grip, c=(0, 0, 0), axis=(0, 0, 1)):
    """Rondelalı cıvata + somun: baş z = 0'da, sıkıştırılan kalınlık grip."""
    L = grip + 0.18 * d + 0.8 * d + 0.45 * d
    ax = np.asarray(axis, float) / np.linalg.norm(axis)
    c = np.asarray(c, float)
    return (bolt(d, L + 0.18 * d, c - 0.18 * d * ax, axis, thread=1.6 * d) + washer(d, c - 0.18 * d * ax, axis)
            + washer(d, c + grip * ax, axis) + nut(d, c + (grip + 0.18 * d) * ax, axis))


# ---------------------------------------------------------------- flanş, dirsek
def flange(ri, ro, t, n, rh, c=(0, 0, 0), axis=(0, 0, 1), hub=None, rb=None):
    """Cıvata delikli flanş, Z boyunca 0..t (hub: (r, boy) göbek). 0. delik +x'te; rb delik dairesi yarıçapı."""
    rb = rb or (ro + max(ri, (hub or (ri, 0))[0])) / 2
    m = M.holed_disc(ri, ro, rb, n, rh, 0, t).rotated(M.rot_x(90))
    if hub:
        m = m + ring(ri, hub[0], t, t + hub[1], 0.15 * (hub[0] - ri))
    return place(m, c, axis)


def bolt_circle(n, rb, a0=0.0):
    return [(rb * math.cos(a0 + 2 * math.pi * k / n), rb * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def elbow(c, R, r, a0, a1, plane=((1, 0, 0), (0, 1, 0)), seg=20, n=24):
    """c merkezli R yarıçaplı yay boyunca r boru (plane: yayın iki birim ekseni)."""
    u, v = (np.asarray(x, float) for x in plane)
    t = np.linspace(a0, a1, n)
    P = np.asarray(c, float) + R * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v)
    return M.sweep(P, r, seg)


# ---------------------------------------------------------------- motor, şase
def motor(D, L, c=(0, 0, 0), axis=(0, 0, 1), shaft_d=None, feet=True, fins=None):
    """Kanatçıklı (TEFC) asenkron motor: gövde z = 0..L, mil +axis ucunda (z > L). Ayaklar −Y'de.
    Döndürmeden sonra ayaklar aşağıda kalsın diye axis yatay olmalı."""
    R = D / 2
    sd = shaft_d or 0.18 * D
    parts = [lathe([(0, 0), (0.9 * R, 0), (R * 0.97, 0.04 * L), (R * 0.97, L * 0.96), (0.88 * R, L), (0, L)], 48)]
    nf = fins or 20
    for k in range(nf):
        a = 2 * math.pi * k / nf
        if feet and abs(math.sin(a) + 1) < 0.25:
            continue                                     # ayakların üstünde kanatçık yok
        w = 0.025 * D
        pr = M.box(R * 0.9, -w / 2, 0.08 * L, R * 1.1, w / 2, 0.92 * L).rotated(M.rot_z(math.degrees(a)))
        parts.append(pr)
    parts.append(lathe([(0, -0.22 * L), (0.86 * R, -0.22 * L), (0.95 * R, -0.1 * L), (0.95 * R, 0.005 * L),
                        (0, 0.005 * L)], 48))                                                # fan kapağı
    for k in range(10):                                  # fan kapağı ızgarası
        a = 2 * math.pi * k / 10
        parts.append(M.box(0.18 * R, -0.03 * R, -0.225 * L, 0.7 * R, 0.03 * R, -0.21 * L)
                     .rotated(M.rot_z(math.degrees(a))))
    parts.append(lathe([(0, L), (0.45 * R, L), (0.45 * R, L + 0.05 * L), (0, L + 0.05 * L)], 32))  # yatak kapağı
    parts.append(lathe(stepped([(L + 0.05 * L, L + 0.06 * L, 0.3 * R), (L + 0.06 * L, L + 0.22 * L, sd / 2)],
                               0.08 * sd), 32))
    parts.append(M.box(-0.22 * D, R * 0.9, 0.35 * L, 0.22 * D, R * 1.22, 0.65 * L))          # klemens kutusu
    parts.append(M.box(-0.18 * D, R * 1.22, 0.38 * L, 0.18 * D, R * 1.27, 0.62 * L))
    if feet:
        for z in (0.12 * L, 0.72 * L):
            parts.append(M.box(-0.62 * R, -R * 1.18, z, 0.62 * R, -R * 1.08, z + 0.16 * L))
            parts.append(M.box(-0.42 * R, -R * 1.08, z, 0.42 * R, -R * 0.8, z + 0.16 * L))
    m = M.join(parts)
    ax = np.asarray(axis, float) / np.linalg.norm(axis)
    # Z → axis, Y yukarıda kalsın
    up = np.array([0.0, 1.0, 0.0])
    x = np.cross(up, ax)
    x = x / (np.linalg.norm(x) or 1)
    Rm = np.stack([x, np.cross(ax, x), ax], axis=1)
    return m.rotated(Rm).moved(c)


def channel(x0, x1, y0, h, w, z, t=None, open_dir=1):
    """X boyunca U profil (C): alt y0, yükseklik h, flanş genişliği w, gövde z'de; açık taraf open_dir (±z)."""
    t = t or 0.12 * h
    zw0, zw1 = (z, z + t) if open_dir > 0 else (z - t, z)
    zf1 = z + w if open_dir > 0 else z - w
    lo, hi = min(z, zf1), max(z, zf1)
    return (M.box(x0, y0, zw0, x1, y0 + h, zw1) + M.box(x0, y0, lo, x1, y0 + t, hi)
            + M.box(x0, y0 + h - t, lo, x1, y0 + h, hi))


def skid(x0, x1, z0, z1, y0, h):
    """İki boyuna U profil + enine lamalar: üstü y0 + h."""
    w = 0.45 * h
    parts = [channel(x0, x1, y0, h, w, z0, open_dir=1), channel(x0, x1, y0, h, w, z1, open_dir=-1)]
    n = max(2, int((x1 - x0) / (6 * h)) + 1)
    for k in range(n):
        x = x0 + (x1 - x0) * (k / (n - 1)) * 0.92 + 0.04 * (x1 - x0) - 0.25 * h
        parts.append(M.box(x, y0 + 0.55 * h, z0 + 0.1 * h, x + 0.5 * h, y0 + h, z1 - 0.1 * h))
    return M.join(parts)


# ---------------------------------------------------------------- yay
def coil_path(Dm, L, n_act, d, closed=1.0, pts=24):
    """Uçları kapalı (closed tur, adım = d) basma yayı ekseni: Y boyunca 0..L, (x, y, z)."""
    R = Dm / 2
    nt = n_act + 2 * closed
    end = closed * d                                  # kapalı turların kapladığı boy (her uç)
    mid = max(L - 2 * end - d, 0.1 * L)
    tot = 2 * math.pi * nt
    N = int(pts * nt) + 2
    th = np.linspace(0, tot, N)
    a = 2 * math.pi * closed
    y = np.where(th < a, th / a * end,
                 np.where(th > tot - a, end + mid + (th - (tot - a)) / a * end,
                          end + (th - a) / max(tot - 2 * a, 1e-9) * mid)) + d / 2
    return np.c_[R * np.cos(th), y, R * np.sin(th)]


def coil(Dm, L, n_act, d, closed=1.0, seg=10):
    return M.sweep(coil_path(Dm, L, n_act, d, closed), d / 2, seg)
