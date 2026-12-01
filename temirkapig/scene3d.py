"""Hesapların 3B sahneleri: katı parçalar (mesh.py) ve üstlerine çizilen işaretler (daireler, ölçüler, etiketler).

Her sahne diagrams.DIAGRAMS ile aynı anahtarları kullanır; numaralar ağaçtaki ve 2B çizimdeki numaralarla aynıdır.
Parça `keys`: o anahtar seçilince parça vurgu rengine boyanır; `rel`: hafif boyanır (ilgili parça).
`explode`: patlatma tam açıkken parçanın kayacağı yol (mm). İşaretler `follow` ile bir parçaya bağlanır ve onunla kayar.
Y yukarı, birim mm."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as P
from .scene3d_turbo import sphere, spin
from .calc.base import fmt


class Part3:
    __slots__ = ("name", "mesh", "kind", "keys", "rel", "explode", "motion")

    def __init__(self, name, mesh, kind="metal", keys=(), rel=(), explode=(0, 0, 0), motion=None):
        self.name, self.mesh, self.kind, self.motion = name, mesh, kind, motion   # motion(faz) -> (R 3×3, t)
        self.keys, self.rel = set(keys), set(rel)
        self.explode = np.asarray(explode, dtype=np.float32)


class Scene:
    def __init__(self, calc, v, r, is_tr=True):
        self.calc, self.v, self.r, self.is_tr = calc, v, r, is_tr
        self.parts, self.lines, self.dims, self.texts, self.anchors = [], [], [], [], {}
        self.view = (-32.0, 20.0)                # varsayılan bakış (yaw, pitch)
        self.info = {}                           # anahtar -> seçili parçanın büyük etiketi (yoksa S.lab)
        self.units = {i.key: i.unit for i in calc.inputs}
        self.units.update({o.key: o.unit for o in calc.outputs})
        self.syms = {i.key: i.sym for i in calc.inputs}
        self.syms.update({o.key: o.sym for o in calc.outputs})

    # -- tanım
    def add(self, name, mesh, kind="metal", keys=(), rel=(), explode=(0, 0, 0), motion=None):
        if mesh is not None and len(mesh.pos):
            self.parts.append(Part3(name, mesh, kind, keys, rel, explode, motion))

    def line(self, pts, key=None, style="solid", follow=None, closed=False):
        self.lines.append((np.asarray(pts, float), key, style, follow, closed))

    def dim(self, p1, p2, text, key=None, follow=None):
        self.dims.append((np.asarray(p1, float), np.asarray(p2, float), text, key, follow))

    def text(self, pt, s, key=None, follow=None, size=9.5):
        self.texts.append((np.asarray(pt, float), s, key, follow, size))

    def anchor(self, key, pt, follow=None):
        self.anchors[key] = (np.asarray(pt, float), follow)

    # -- metin
    def val(self, key):
        return self.calc.show(key, self.r.get(key, self.v.get(key)), self.is_tr)

    def lab(self, key):
        s = self.syms.get(key, "")
        return f"{s} = {self.val(key)}" if s else self.val(key)

    # -- sınırlar
    def bounds(self, overlays=True):
        """Sığdırma sınırları: parçalar ve (istenirse) çizgi / ölçü / yazı noktaları."""
        pts = [p.mesh.pos for p in self.parts]
        if overlays:
            pts += [ln[0] for ln in self.lines] + [np.array([d[0], d[1]]) for d in self.dims]
            pts += [np.array([tx[0]]) for tx in self.texts]
        allp = np.concatenate([np.asarray(x, np.float32).reshape(-1, 3) for x in pts])
        return allp.min(axis=0), allp.max(axis=0)

    def floor(self):
        """Izgara yüksekliği: patlatma tam açıkken bile parçaların altında."""
        return min(float(p.mesh.pos[:, 1].min() + min(0.0, float(p.explode[1]))) for p in self.parts)


def _circle(c, r, z, n=144, a0=0.0, a1=2 * math.pi):
    t = np.linspace(a0, a1, n)
    return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t), np.full(n, z)]


def _pol(c, r, deg, z):
    a = math.radians(deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)


# ---------------------------------------------------------------- boru
def pipe(S):
    v, r = S.v, S.r
    D = v["d"]
    ri, t = D / 2, max(0.09 * D, 0.5)
    ro = ri + t
    Lx = 8 * D
    x0, x1 = -Lx / 2, Lx / 2
    cut = (math.pi, 2.5 * math.pi)            # ön-üst çeyrek kesik: içi görünsün
    S.add("pipe", M.tube((x0, 0, 0), (x1, 0, 0), ro, ri, 96, *cut), "metal", rel=("eps", "d"))
    # uçlarda flanş çifti (boru flanşı + karşı flanş ve kısa boru), 8 cıvata
    rf, tf, nb = ro + 0.72 * D, 0.16 * D, 8
    rb, rh = ro + 0.44 * D, 0.065 * D
    db = 1.5 * rh
    for x, sg in ((x0, -1), (x1, 1)):
        xa = x - tf if sg > 0 else x                     # boru flanşı x..x ± tf (boru içinde)
        xm = x if sg > 0 else x - tf                     # karşı flanş dışarıda
        own = P.flange(ri, rf, tf, nb, rh, (xa, 0, 0), (1, 0, 0), rb=rb) \
            + P.ring(ro, ro + 0.16 * D, 0, 0.22 * D, 0.03 * D).rotated(M.rot_y(90 if sg < 0 else -90)).moved(
                ((xa + tf) if sg < 0 else xa, 0, 0))
        mate = P.flange(ri, rf, tf, nb, rh, (xm, 0, 0), (1, 0, 0), rb=rb)
        xs0, xs1 = (xm + tf, xm + tf + 0.7 * D) if sg > 0 else (xm - 0.7 * D, xm)
        mate = mate + M.tube((xs0, 0, 0), (xs1, 0, 0), ro, ri, 96, *cut)
        bolts = []
        for bx, by in P.bolt_circle(nb, rb):
            w = P.to_world((bx, by), (0, 0, 0), (1, 0, 0))
            head = min(xa, xm)
            bolts.append(P.bolt_set(db, 2 * tf, (head, w[1], w[2]), (1, 0, 0)))
        S.add(f"flange{sg}", own, "dark", explode=(sg * 0.6 * D, 0, 0))
        S.add(f"mate{sg}", mate, "dark", explode=(sg * 1.6 * D, 0, 0))
        S.add(f"bolts{sg}", M.join(bolts), "metal", explode=(sg * 1.1 * D, 0, 0))
    # boru destekleri: semer + ayak + taban levhası + ankraj
    yf = -ro - 1.05 * D
    sup = []
    for xs in (-3.35 * D, 3.35 * D):
        sup.append(M.tube((xs - 0.17 * D, 0, 0), (xs + 0.17 * D, 0, 0), ro + 0.06 * D, ro, 48, math.pi, 2 * math.pi))
        sup.append(M.box(xs - 0.17 * D, yf + 0.06 * D, -0.05 * D, xs + 0.17 * D, -ro * 0.7, 0.05 * D))
        sup.append(M.box(xs - 0.04 * D, yf + 0.06 * D, -ro - 0.06 * D, xs + 0.04 * D, -ro * 0.9, ro + 0.06 * D))
        sup.append(M.box(xs - 0.32 * D, yf, -0.55 * D, xs + 0.32 * D, yf + 0.06 * D, 0.55 * D))
        for zz in (-0.4 * D, 0.4 * D):
            sup.append(M.hex_prism((xs, zz), 0.12 * D, yf + 0.06 * D, yf + 0.12 * D))
    S.add("supports", M.join(sup), "dark", explode=(0, -0.8 * D, 0))
    # hız profili (laminer: parabol, türbülanslı: 1/7 kuvvet yasası)
    lam = r.get("re", 1e5) < 2300
    U = 1.0 * D
    prof = lambda y: (1 - y * y) if lam else max(0.0, 1 - abs(y)) ** (1 / 7)
    arrows = [M.arrow((0, y * ri, 0), (prof(y) * U, y * ri, 0), 0.022 * D, 0.13 * D)
              for y in np.linspace(-0.82, 0.82, 9) if prof(y) * U > 0.12 * D]
    S.add("profile", M.join(arrows), "dark", keys=("v",))
    S.line([(prof(y) * U, y * ri, 0) for y in np.linspace(-1, 1, 61)], "v", "solid")
    S.line([(0, -ri, 0), (0, ri, 0)], "v", "solid")
    # basınç göstergeleri: kaynak manşon, altıgen bağlantı, gövde, çerçeve, kadran
    gy = ro + 1.3 * D
    for i, x in enumerate((-2.5 * D, 2.5 * D)):
        name = f"gauge{i + 1}"
        g = (P.lathe([(0, 0), (0.13 * D, 0), (0.13 * D, 0.12 * D), (0, 0.12 * D)], 24).rotated(M.rot_x(-90))
             .moved((x, ro - 0.03 * D, 0))
             + M.cylinder((x, ro + 0.08 * D, 0), (x, gy - 0.62 * D, 0), 0.045 * D, 20)
             + M.hex_prism((x, 0), 0.2 * D, gy - 0.66 * D, gy - 0.52 * D)
             + M.cylinder((x, gy - 0.52 * D, 0), (x, gy - 0.44 * D, 0), 0.06 * D, 20)
             + P.lathe([(0, -0.14 * D), (0.44 * D, -0.14 * D), (0.46 * D, -0.12 * D), (0.46 * D, 0.1 * D),
                        (0, 0.1 * D)], 64).moved((x, gy, 0))
             + P.ring(0.4 * D, 0.48 * D, 0.1 * D, 0.17 * D, 0.015 * D, 64).moved((x, gy, 0)))
        S.add(name, g, "metal", keys=("dp",), explode=(0, 1.1 * D, 0))
        S.add(name + "_face", M.cylinder((x, gy, 0.1 * D), (x, gy, 0.12 * D), 0.405 * D, 64), "light",
              keys=("dp",), explode=(0, 1.1 * D, 0))
        ang = math.radians(35 if i == 0 else 120)
        zf = 0.13 * D
        S.line(_circle((x, gy), 0.36 * D, zf, 64, math.radians(-45), math.radians(225)), "dp", "thin", name)
        for k in range(11):                                  # kadran çizgileri
            a = math.radians(225 - 27 * k)
            S.line([(x + 0.3 * D * math.cos(a), gy + 0.3 * D * math.sin(a), zf),
                    (x + 0.36 * D * math.cos(a), gy + 0.36 * D * math.sin(a), zf)], "dp", "thin", name)
        S.line([(x, gy, zf), (x + 0.32 * D * math.cos(ang), gy + 0.32 * D * math.sin(ang), zf)], "dp", "needle", name)
        S.text((x + 0.66 * D, gy + 0.3 * D, 0), f"p_{i + 1}", "dp", name)
    S.dim((-2.5 * D, gy + 0.75 * D, 0), (2.5 * D, gy + 0.75 * D, 0), S.lab("dp"), "dp", follow="gauge1")
    # debi oku
    S.add("flow", M.arrow((x1 + 1.4 * D, 0, 0), (x1 + 3.2 * D, 0, 0), 0.09 * D, 0.5 * D), "dark", keys=("q",),
          explode=(1.4 * D, 0, 0))
    S.text((x1 + 2.3 * D, 0.35 * D, 0), "Q", "q", "flow", 11)
    # ölçüler
    yl = -ro - 0.75 * D
    S.dim((-2.5 * D, yl, 0), (2.5 * D, yl, 0), S.lab("L"), "L")
    for x in (-2.5 * D, 2.5 * D):
        S.line([(x, -ro - 0.1 * D, 0), (x, yl - 0.15 * D, 0)], "L", "ext")
    S.dim((x0 + 0.9 * D, -ri, 0), (x0 + 0.9 * D, ri, 0), S.lab("d"), "d")
    S.line([(x0 - 1.4 * D, 0, 0), (x1 + 1.2 * D, 0, 0)], None, "center")

    S.anchor("d", (x0 + 0.9 * D, 0.35 * ri, 0))
    S.anchor("L", (-1.2 * D, yl, 0))
    S.anchor("v", (prof(0.3) * U, 0.3 * ri, 0))
    S.anchor("dp", (2.5 * D + 0.3 * D, gy + 0.2 * D, 0.14 * D), "gauge2")
    S.anchor("eps", (1.6 * D, -ri, 0.0))
    S.anchor("q", (x1 + 2.6 * D, 0, 0), "flow")


# ---------------------------------------------------------------- tek serbestlik dereceli titreşim
def sdof(S):
    r = S.r
    zeta = r.get("zeta", 0.1)
    under = zeta < 1
    wd = math.sqrt(max(1e-9, 1 - zeta * zeta))
    tmax = min((6 * 2 * math.pi / wd) if under else 12, 60 if under else 40)

    def x_of(tau):
        if under:
            return math.exp(-zeta * tau) * (math.cos(wd * tau) + zeta / wd * math.sin(wd * tau))
        if abs(zeta - 1) < 1e-6:
            return (1 + tau) * math.exp(-tau)
        q = math.sqrt(zeta * zeta - 1)
        s1, s2 = -zeta + q, -zeta - q
        return (s2 * math.exp(s1 * tau) - s1 * math.exp(s2 * tau)) / (s2 - s1)

    # Oynat: kütle serbest titreşim yapar (her 8 sn'de yeniden bırakılır)
    amp, per = 45.0, 12.8
    tau_of = lambda ph: (ph % per) / per * tmax
    dy = lambda ph: amp * x_of(tau_of(ph))
    mass_m = lambda ph: (np.eye(3), np.array([0.0, dy(ph), 0.0]))
    ytop, ybot = 398.0, 62.0

    def spring_m(ph):
        s = (ytop - ybot - dy(ph)) / (ytop - ybot)
        return np.diag([1.0, s, 1.0]), np.array([0.0, ytop * (1 - s), 0.0])

    # tavan: I profil kiriş + bağlantı levhası + cıvatalar
    ceil = (M.box(-150, 398, -70, 150, 408, 70) + M.box(-210, 408, -55, 210, 418, 55)
            + M.box(-210, 418, -5, 210, 470, 5) + M.box(-210, 470, -55, 210, 480, 55))
    for xx in (-200, -100, 100, 200):
        ceil = ceil + M.box(xx - 4, 418, 5, xx + 4, 470, 50) + M.box(xx - 4, 418, -50, xx + 4, 470, -5)
    for xx in (-130, 130):
        for zz in (-52, 52):
            ceil = ceil + M.hex_prism((xx, zz), 14, 391, 398)
    S.add("ceiling", ceil, "dark", explode=(0, 90, 0))
    # kütle: gövde + yay oturağı + sönümleyici kulağı + kaldırma mapası
    mass = (M.box(-130, -60, -80, 130, 52, 80) + M.box(-124, 52, -74, 124, 60, 74)
            + M.cylinder((-75, 60, 0), (-75, 64, 0), 40, 40) + M.cylinder((-75, 64, 0), (-75, 70, 0), 26, 32))
    dx = 105
    mass = mass + M.box(dx - 12, 60, -12, dx + 12, 76, 12) + M.cylinder((dx, 76, -12), (dx, 76, 12), 12, 24)
    S.add("mass", mass, "metal", keys=("m",), explode=(0, -90, 0), motion=mass_m)
    S.add("spring", (P.coil(64, ytop - ybot, 7, 8.4) .moved((-75, ybot, 0))
                     + M.cylinder((-75, ytop - 4, 0), (-75, ytop, 0), 40, 40)), "metal", keys=("k",),
          motion=spring_m)
    # sönümleyici: gövde tavana, piston kolu kütleye bağlı
    body = (M.box(dx - 10, 384, -12, dx + 10, 398, 12) + M.cylinder((dx, 384, -12), (dx, 384, 12), 10, 24)
            + M.cylinder((dx, 360, 0), (dx, 384, 0), 6, 20) + P.lathe(
                [(0, 228), (24, 228), (26, 232), (26, 356), (24, 360), (0, 360)], 48).rotated(M.rot_x(-90)).moved(
                (dx, 0, 0)))
    S.add("damper", body, "dark", keys=("c",))
    rod = M.cylinder((dx, 76, 0), (dx, 300, 0), 5, 20) + M.tube((dx, 210, 0), (dx, 228, 0), 9, 5, 24)
    S.add("rod", rod, "metal", keys=("c",), motion=mass_m)
    S.line([(-75, -110, 0), (-75, 500, 0)], None, "center")
    S.text((0, 0, 82), "m", "m", "mass", 14)

    # serbest titreşim yanıtı, arka levhada
    px0, px1, py, A, zb = 260, 760, 170, 150, -60
    S.add("board", M.box(px0 - 40, py - A - 70, zb - 6, px1 + 40, py + A + 70, zb), "light")
    zl = zb + 0.5
    S.line([(px0, py, zl), (px1 + 20, py, zl)], None, "thin")
    S.line([(px0, py - A - 20, zl), (px0, py + A + 20, zl)], None, "thin")
    S.text((px1 + 34, py, zl), "t")
    S.text((px0 - 16, py + A + 26, zl), "x")
    X = lambda tau: px0 + (px1 - px0) * tau / tmax
    N = 400
    S.line([(X(tmax * k / N), py + A * x_of(tmax * k / N), zl) for k in range(N + 1)], None, "curve")
    pen0 = np.array([X(0), py + A, zl + 4])
    S.add("pen", sphere(tuple(pen0), 7, 10), "dark",
          motion=lambda ph: (np.eye(3), np.array([X(tau_of(ph)), py + A * x_of(tau_of(ph)), zl + 4]) - pen0))
    if under:
        env = [(X(tmax * k / N), A * math.exp(-zeta * tmax * k / N)) for k in range(N + 1)]
        S.line([(x, py + e, zl) for x, e in env], "zeta", "dash")
        S.line([(x, py - e, zl) for x, e in env], "zeta", "dash")
        T = 2 * math.pi / wd
        yt = py - A - 34
        S.dim((X(0), yt, zl), (X(T), yt, zl), "T_d", "wd")
        S.anchor("wd", (X(T * 0.6), yt, zl))
        S.anchor("zeta", (X(T * 2.5), py + A * math.exp(-zeta * T * 2.5), zl))
    else:
        S.text(((px0 + px1) / 2, py - 40, zl), "ζ ≥ 1", "zeta")
        S.anchor("zeta", (X(tmax * 0.2), py + A * x_of(tmax * 0.2), zl))
    S.anchor("m", (-130, -40, 80), "mass")
    S.anchor("k", (-75 - 32, 230, 0), "spring")
    S.anchor("c", (dx + 26, 300, 0), "damper")


# ---------------------------------------------------------------- kiriş
def beam(S):
    v = S.v
    L = max(v["L"] * 1000, 1.0)
    h = max(2 * v["c"], L / 60)
    bf, tf, tw = 0.6 * h, 0.12 * h, 0.08 * h
    x0, x1 = -L / 2, L / 2
    amp = 0.035 * L

    def defl(x):
        xi = min(max((x - x0) / L, 0.0), 1.0)
        e = xi if xi <= 0.5 else 1 - xi
        return -amp * (3 * e - 4 * e ** 3)

    wave = lambda ph: 0.5 - 0.5 * math.cos(ph)           # Oynat: yük artar, kiriş eğilir, geri gelir

    def seg_m(xc):
        v0 = defl(xc)
        th = (defl(xc + 1e-3 * L) - defl(xc - 1e-3 * L)) / (2e-3 * L)

        def f(ph):
            s = wave(ph)
            R = M.axis_rot((0, 0, 1), math.atan(th) * s)
            return R, np.array([xc, s * v0, 0.0]) - R @ np.array([xc, 0.0, 0.0])
        return f

    # I profil: parçalar halinde (Oynat'ta sehim eğrisini izler); mesnet ve yük noktasında berkitme levhaları
    nseg = 24
    for k in range(nseg):
        xa, xb = x0 + L * k / nseg, x0 + L * (k + 1) / nseg
        m = (M.box(xa, h / 2 - tf, -bf / 2, xb, h / 2, bf / 2) + M.box(xa, -h / 2 + tf, -tw / 2, xb, h / 2 - tf, tw / 2)
             + M.box(xa, -h / 2, -bf / 2, xb, -h / 2 + tf, bf / 2))
        for xs in (x0 + 0.02 * L, 0.0, x1 - 0.02 * L):
            if xa <= xs < xb or (xs == 0.0 and abs(xa) < 1e-9):
                for sg in (-1, 1):
                    z0, z1 = sorted((sg * tw / 2, sg * (bf / 2 - 0.04 * h)))
                    m = m + M.box(xs - 0.035 * h, -h / 2 + tf, z0, xs + 0.035 * h, h / 2 - tf, z1)
        S.add(f"beam{k}", m, "metal", keys=("sigma",), motion=seg_m((xa + xb) / 2))
    s = 0.55 * h
    yb = -h / 2
    for i, x in enumerate((x0, x1)):
        name = f"support{i + 1}"
        yp = yb - 0.75 * s                                  # mafsal pimi
        sup = (M.box(x - 0.8 * s, yb - 0.12 * s, -0.6 * bf, x + 0.8 * s, yb, 0.6 * bf)       # kiriş altı levhası
               + M.box(x - 0.3 * s, yp, -0.12 * bf, x + 0.3 * s, yb - 0.12 * s, 0.12 * bf)
               + M.cylinder((x, yp, -0.12 * bf), (x, yp, 0.12 * bf), 0.3 * s, 28)
               + M.cylinder((x, yp, -0.62 * bf), (x, yp, 0.62 * bf), 0.12 * s, 20))
        lug_bot = yb - 1.3 * s
        for sg in (-1, 1):
            z0, z1 = sorted((sg * 0.16 * bf, sg * 0.42 * bf))
            sup = sup + M.box(x - 0.36 * s, lug_bot, z0, x + 0.36 * s, yp, z1) + M.cylinder((x, yp, z0), (x, yp, z1),
                                                                                          0.36 * s, 28)
        if i == 1:                                          # kayar mesnet: makaralar
            sup = sup + M.box(x - 0.9 * s, lug_bot - 0.08 * s, -0.7 * bf, x + 0.9 * s, lug_bot, 0.7 * bf)
            for xr in (-0.55 * s, 0.0, 0.55 * s):
                sup = sup + M.cylinder((x + xr, yb - 1.63 * s, -0.68 * bf), (x + xr, yb - 1.63 * s, 0.68 * bf),
                                       0.25 * s, 24)
            base = yb - 1.88 * s
        else:
            base = lug_bot
        sup = sup + M.box(x - 1.5 * s, base - 0.25 * s, -bf, x + 1.5 * s, base, bf)
        for xx in (-1.15 * s, 1.15 * s):
            for zz in (-0.72 * bf, 0.72 * bf):
                sup = sup + M.hex_prism((x + xx, zz), 0.3 * s, base, base + 0.14 * s) \
                    + M.cylinder((x + xx, base + 0.14 * s, zz), (x + xx, base + 0.26 * s, zz), 0.08 * s, 12)
        S.add(name, sup, "dark", explode=(0, -1.2 * h, 0))
        S.add(f"R{i + 1}", M.arrow((x, base - 3.3 * h, 0), (x, base - 0.35 * s, 0), 0.07 * h, 0.5 * h), "dark",
              keys=("R",), explode=(0, -2.0 * h, 0))
        S.text((x + 0.5 * h, base - 2.2 * h, 0), "R", "R", f"R{i + 1}")
    load_m = lambda ph: (np.eye(3), np.array([0.0, wave(ph) * defl(0.0), 0.0]))
    S.add("load", M.arrow((0, h / 2 + 4 * h, 0), (0, h / 2 + 0.2 * h, 0), 0.09 * h, 0.6 * h)
          + M.box(-0.35 * h, h / 2, -0.35 * bf, 0.35 * h, h / 2 + 0.12 * h, 0.35 * bf)
          + M.cylinder((0, h / 2 + 0.12 * h, -0.3 * bf), (0, h / 2 + 0.12 * h, 0.3 * bf), 0.1 * h, 20), "dark",
          keys=("F",), explode=(0, 1.8 * h, 0), motion=load_m)
    S.text((0.5 * h, h / 2 + 3.2 * h, 0), "F", "F", "load", 11)
    # sehim (abartılı), ön yüzde
    zf = bf / 2 + 0.02 * h
    pts = [(x0 + L * k / 80, defl(x0 + L * k / 80), zf) for k in range(81)]
    S.line(pts, "delta", "dash")
    S.line([(x0 - 0.04 * L, 0, zf), (x1 + 0.04 * L, 0, zf)], None, "center")
    S.dim((0.06 * L, 0, zf), (0.06 * L, -amp, zf), "δ", "delta")
    th = math.atan(3 * amp / L)
    S.line([(x0 + 0.12 * L * math.cos(-th * t), 0.12 * L * math.sin(-th * t), zf) for t in np.linspace(0, 1, 20)],
           "theta", "solid")
    S.text((x0 + 0.15 * L, -0.03 * L, zf), "θ", "theta")
    # moment diyagramı: kirişin altında ince levha
    ym, mh = yb - 1.88 * s - 3.8 * h, 0.16 * L
    S.add("moment", M.prism([(x0, ym), (0, ym - mh), (x1, ym)][::-1], -1, 1), "light", keys=("M",),
          explode=(0, -3.0 * h, 0))
    for k in range(1, 24):
        x = x0 + L * k / 24
        e = min(x - x0, x1 - x) / (L / 2)
        S.line([(x, ym, 1.2), (x, ym - mh * e, 1.2)], "M", "thin", "moment")
    S.text((0.06 * L, ym - mh - 0.03 * L, 1.2), "M_max", "M", "moment")
    yl = ym - mh - 0.09 * L
    S.dim((x0, yl, 0), (x1, yl, 0), S.lab("L"), "L")

    S.anchor("F", (0, h / 2 + 2.2 * h, 0), "load")
    S.anchor("R", (x1, yb - 1.88 * s - 1.8 * h, 0), "R2")
    S.anchor("M", (0.25 * L, ym - mh * 0.5, 1), "moment")
    S.anchor("delta", (0.25 * L, defl(0.25 * L), zf))
    S.anchor("theta", (x0 + 0.12 * L, -0.12 * L * math.sin(th), zf))
    k_s = min(int((0.8) * nseg), nseg - 1)
    S.anchor("sigma", (0.3 * L, h / 2, bf / 2), f"beam{k_s}")
    S.anchor("L", (x0 + 0.15 * L, yl, 0))


# ---------------------------------------------------------------- düzlem duvar
def wall(S):
    v = S.v
    Lw = max(v["L"], 0.01)
    Sd = min(max(math.sqrt(max(v["A"], 1e-6)) * 1000, 4 * Lw), 9 * Lw)
    x0, x1 = -Lw / 2, Lw / 2
    S.view = (-16.0, 12.0)
    dz = 0.32 * Sd                             # derinlik: kesit yüzü (önde) okunabilsin
    S.add("slab", M.box(x0, -Sd / 2, -dz, x1, Sd / 2, dz), "metal", keys=("k",), rel=("L", "R"))
    # alt ve üst yalıtım bantları (ısı yalnız x yönünde akar)
    cap = 0.03 * Sd
    S.add("caps", M.box(x0 - 0.06 * Lw, Sd / 2, -dz - 0.01 * Sd, x1 + 0.06 * Lw, Sd / 2 + cap, dz + 0.01 * Sd)
          + M.box(x0 - 0.06 * Lw, -Sd / 2 - cap, -dz - 0.01 * Sd, x1 + 0.06 * Lw, -Sd / 2, dz + 0.01 * Sd), "dark",
          explode=(0, 0.08 * Sd, 0))
    t1, t2 = v["t1"], v["t2"]
    lo, hi = min(t1, t2), max(t1, t2)
    span = (hi - lo) or 1
    Y = lambda tt: -0.15 * Sd + (tt - lo) / span * 0.42 * Sd
    y1, y2 = Y(t1), Y(t2)
    zf = dz + 0.01 * Sd
    # kesit yüzü taraması (45°)
    hs = max(Lw / 3, 0.04 * Sd)
    k0 = int((-Sd / 2 - Lw) / hs) - 1
    for k in range(k0, int(Sd / 2 / hs) + 2):
        c0 = k * hs                                       # y = x − x0 + c0 çizgisi, levha içinde kırp
        ya, yb_ = c0, c0 + Lw
        xa, xb = x0, x1
        if ya < -Sd / 2:
            xa, ya = x0 + (-Sd / 2 - ya), -Sd / 2
        if yb_ > Sd / 2:
            xb, yb_ = x1 - (yb_ - Sd / 2), Sd / 2
        if xb - xa > 1e-6 and ya < Sd / 2 and yb_ > -Sd / 2:
            S.line([(xa, ya, zf - 0.005 * Sd), (xb, yb_, zf - 0.005 * Sd)], "k", "thin", "slab")
    ext = 2.2 * Lw + 0.15 * Sd
    S.line([(x0 - ext, y1, zf), (x0, y1, zf)], "t1", "thick")
    S.line([(x0, y1, zf), (x1, y2, zf)], None, "thick")
    S.line([(x1, y2, zf), (x1 + ext, y2, zf)], "t2", "thick")
    S.text((x0 - ext - 0.02 * Sd, y1, zf), S.lab("t1"), "t1", size=9.5)
    S.text((x1 + ext + 0.02 * Sd, y2, zf), S.lab("t2"), "t2", size=9.5)
    # yüzey sıcaklık algılayıcıları (ısıl çift): yüzde pul + kablo
    for xs, sg, key in ((x0, -1, "t1"), (x1, 1, "t2")):
        yy = Y(t1 if key == "t1" else t2)
        tc = (M.cylinder((xs, yy, 0.55 * dz), (xs + sg * 0.012 * Sd, yy, 0.55 * dz), 0.025 * Sd, 20)
              + M.cylinder((xs + sg * 0.012 * Sd, yy, 0.55 * dz), (xs + sg * 0.3 * ext, yy - 0.05 * Sd, 0.55 * dz),
                           0.006 * Sd, 8))
        S.add(f"tc_{key}", tc, "dark", keys=(key,))
    fwd = 1 if t1 >= t2 else -1
    ya = -0.34 * Sd
    rr = 0.035 * Sd
    a0, a1 = (x0 - ext * 0.9, x1 + ext * 0.9) if fwd > 0 else (x1 + ext * 0.9, x0 - ext * 0.9)
    S.add("heat", M.arrow((a0, ya, 0), (a1, ya, 0), rr, 4 * rr), "dark", keys=("q",))
    S.text((x0 - ext * 0.55, ya + 0.07 * Sd, 0), "Q̇", "q", size=11)
    # ısı akısı okları: Oynat'ta sıcak yüzden duvara, soğuk yüzden dışarı akar
    run = 0.8 * Lw + 0.08 * Sd
    flow_m = lambda ph: (np.eye(3), np.array([fwd * ((ph * 0.35 * run) % run), 0.0, 0.0]))
    for side, name in ((-1, "flux"), (1, "flux_out")):
        small = []
        for yy in (0.05 * Sd, 0.25 * Sd):
            for zz in (-0.6 * dz, 0.0, 0.6 * dz):
                if (side < 0) == (fwd > 0):              # duvara giren taraf
                    xa_ = x0 - 0.04 * Lw - run if fwd > 0 else x1 + 0.04 * Lw + run
                else:
                    xa_ = x1 + 0.04 * Lw if fwd > 0 else x0 - 0.04 * Lw
                xb_ = xa_ + fwd * (0.55 * run)
                small.append(M.arrow((xa_, yy + 0.2 * Sd, zz), (xb_, yy + 0.2 * Sd, zz), 0.012 * Sd, 0.05 * Sd))
        S.add(name, M.join(small), "dark", keys=("qf",), explode=(side * 0.12 * Sd, 0, 0), motion=flow_m)
    yd = Sd / 2 + cap + 0.06 * Sd
    S.dim((x0, yd, zf), (x1, yd, zf), S.lab("L"), "L")
    for x in (x0, x1):
        S.line([(x, Sd / 2 + cap, zf), (x, yd + 0.02 * Sd, zf)], "L", "ext")
    # ısıl devre
    yc = -Sd / 2 - 0.13 * Sd
    w = 1.6 * Lw + 0.15 * Sd
    zig = [(-w / 2 + w * k / 10, yc + (0.025 * Sd if k % 2 else -0.025 * Sd), zf) for k in range(1, 10)]
    S.line([(x0 - ext * 0.8, yc, zf), (-w / 2, yc, zf)] + zig + [(w / 2, yc, zf), (x1 + ext * 0.8, yc, zf)], "R", "thick")
    S.text((0, yc + 0.06 * Sd, zf), "R", "R")
    S.text((x0 - ext * 0.8 - 0.03 * Sd, yc, zf), "T_1", "t1")
    S.text((x1 + ext * 0.8 + 0.03 * Sd, yc, zf), "T_2", "t2")

    S.anchor("k", (x1, -0.05 * Sd, dz), "slab")
    S.anchor("L", (x0 + Lw * 0.3, yd, zf))
    S.anchor("t1", (x0 - ext * 0.6, y1, zf))
    S.anchor("t2", (x1 + ext * 0.6, y2, zf))
    S.anchor("q", (x1 + ext * 0.5, ya, 0))
    S.anchor("qf", (x0 - 0.5 * Lw - 0.05 * Sd, 0.45 * Sd, 0.6 * dz), "flux")
    S.anchor("R", (w * 0.25, yc, zf))


# ---------------------------------------------------------------- Carnot: ısı makinesi
def carnot(S):
    r = S.r
    eta = min(max(r.get("eta", 0.5), 0.0), 1.0)
    # kaynaklar: kanatçıklı ısıtıcı / soğutucu blokları
    fins_h = M.join([M.box(x - 3, 390, -100, x + 3, 418, 100) for x in np.linspace(-150, 150, 13)])
    fins_c = M.join([M.box(x - 3, -418, -100, x + 3, -390, 100) for x in np.linspace(-150, 150, 13)])
    S.add("hot", M.box(-170, 300, -110, 170, 390, 110) + fins_h, "metal", keys=("thk",), explode=(0, 120, 0))
    S.add("cold", M.box(-170, -390, -110, 170, -300, 110) + fins_c, "metal", keys=("tlk",), explode=(0, -120, 0))
    # motor: kanatçıklı silindir, kafa, piston, biyel, krank, volan (Oynat'ta döner)
    yc, rc, lr = -35.0, 22.0, 75.0
    ypin = lambda th: yc + rc * math.cos(th) + math.sqrt(lr * lr - (rc * math.sin(th)) ** 2)
    cyl = M.tube((0, 20, 0), (0, 105, 0), 48, 38, 64)
    for y in np.arange(28, 100, 10):
        cyl = cyl + P.ring(47, 66, y, y + 4, 0.8, 64).rotated(M.rot_x(-90))
    cyl = cyl + P.lathe([(0, 105), (54, 105), (56, 107), (56, 121), (52, 125), (0, 125)], 64).rotated(M.rot_x(-90))
    for xv in (-18, 18):                                  # supap / buji gövdeleri
        cyl = cyl + M.cylinder((xv, 125, 0), (xv, 138, 0), 7, 16)
    frame_ = (M.box(-55, -82, -58, 55, -76, 58) + M.box(-46, -76, -50, 46, 20, -42)          # taban, arka levha
              + M.box(-46, -76, 42, -36, 20, 50) + M.box(36, -76, 42, 46, 20, 50)              # ön dikmeler (açık)
              + M.box(-46, yc - 7, 42, 46, yc + 7, 50) + M.box(-46, 12, 42, 46, 20, 50)
              + M.cylinder((0, yc, 50), (0, yc, 56), 16, 32) + M.cylinder((0, yc, -56), (0, yc, -50), 16, 32))
    S.add("engine", cyl + frame_, "dark", keys=("eta",))
    th0 = 0.0
    p0 = ypin(th0)
    pis = (M.cylinder((0, p0 - 15, 0), (0, p0 + 25, 0), 37.6, 48)
           + M.cylinder((0, p0, -30), (0, p0, 30), 6, 16))
    for k in range(2):
        yr = p0 + 14 + 5 * k
        pis = pis + M.tube((0, yr, 0), (0, yr + 2, 0), 38, 36, 48)
    S.add("piston", pis, "metal", keys=("eta",),
          motion=lambda ph: (np.eye(3), np.array([0.0, ypin(ph) - p0, 0.0])))
    P0, Q0 = np.array([0.0, yc + rc, 0.0]), np.array([0.0, p0, 0.0])
    rod = (M.box(-4, yc + rc + 8, -4, 4, p0 - 8, 4) + M.tube((0, yc + rc, -5), (0, yc + rc, 5), 13, 7, 28)
           + M.tube((0, p0, -5), (0, p0, 5), 10, 6, 24))

    def rod_m(ph):
        Pp = np.array([rc * math.sin(ph), yc + rc * math.cos(ph), 0.0])
        Qq = np.array([0.0, ypin(ph), 0.0])
        d0, d1 = Q0 - P0, Qq - Pp
        a = math.atan2(d1[1], d1[0]) - math.atan2(d0[1], d0[0])
        R = M.axis_rot((0, 0, 1), a)
        return R, Pp - R @ P0

    S.add("rod", rod, "metal", motion=rod_m)
    crank = (M.cylinder((0, yc, -14), (0, yc, -6), 30, 40) + M.cylinder((0, yc, 6), (0, yc, 14), 30, 40)
             + M.cylinder((0, yc + rc, -6), (0, yc + rc, 6), 7, 20) + M.cylinder((0, yc, -84), (0, yc, 60), 8, 24))
    rot = spin((0, yc, 0), (0, 0, 1), -1.0)
    S.add("crank", crank, "metal", motion=rot)
    fw = P.lathe([(0, -82), (12, -82), (12, -78), (60, -78), (60, -84), (72, -84), (72, -66), (60, -66), (60, -72),
                  (12, -72), (12, -66), (0, -66)], 64).moved((0, yc, 0))
    for k in range(5):
        a = 2 * math.pi * k / 5
        fw = fw + M.box(12, -6, -77, 61, 6, -73).rotated(M.rot_z(math.degrees(a))).moved((0, yc, 0))
    S.add("flywheel", fw, "dark", keys=("eta",), motion=rot)
    rq = 24.0
    S.add("qh", M.arrow((0, 296, 0), (0, 145, 0), rq, 46), "metal", keys=("cophp",), explode=(0, 50, 0))
    rw = max(rq * math.sqrt(eta), 3)
    S.add("work", M.arrow((80, 0, 0), (80 + 90 + 200 * eta, 0, 0), rw, 40), "metal", keys=("eta",), explode=(60, 0, 0))
    rl = max(rq * math.sqrt(1 - eta), 3)
    S.add("ql", M.arrow((0, -90, 0), (0, -296, 0), rl, 46), "metal", keys=("copr",), explode=(0, -50, 0))
    S.text((185, 345, 0), S.lab("thk"), "thk", "hot")
    S.text((185, -345, 0), S.lab("tlk"), "tlk", "cold")
    S.text((-55, 225, 0), "Q_H", "cophp", "qh", 11)
    S.text((-55, -200, 0), "Q_L", "copr", "ql", 11)
    S.text((130 + 100 * eta, 40, 0), "W_net", "eta", "work", 11)
    S.line([(0, -430, 0), (0, 430, 0)], None, "center")
    S.anchor("thk", (-170, 345, 110), "hot")
    S.anchor("tlk", (-170, -345, 110), "cold")
    S.anchor("eta", (80 + 90 + 200 * eta * 0.6, 0, rw), "work")
    S.anchor("copr", (0, -230, rl), "ql")
    S.anchor("cophp", (0, 230, rq), "qh")


SCENES = {"pipe_loss": pipe, "sdof": sdof, "beam_center": beam, "plane_wall": wall,
          "carnot": carnot}


from .scene3d_bolts import BOLT_SCENES  # noqa: E402

SCENES.update(BOLT_SCENES)
from .scene3d_turbo import TURBO_SCENES  # noqa: E402
from .scene3d_shafts import SHAFT_SCENES  # noqa: E402
SCENES.update(TURBO_SCENES)
SCENES.update(SHAFT_SCENES)
from .scene3d_cycles import CYCLE_SCENES  # noqa: E402
from .scene3d_drives import DRIVE_SCENES  # noqa: E402
SCENES.update(CYCLE_SCENES)
SCENES.update(DRIVE_SCENES)
from .scene3d_mech import MECH_SCENES  # noqa: E402
SCENES.update(MECH_SCENES)
from .scene3d_charts import CHART_SCENES  # noqa: E402
SCENES.update(CHART_SCENES)
from .scene3d_elem import ELEM_SCENES  # noqa: E402
SCENES.update(ELEM_SCENES)
from .scene3d_strength import STRENGTH_SCENES  # noqa: E402
SCENES.update(STRENGTH_SCENES)
from .scene3d_heat import HEAT_SCENES  # noqa: E402
from .scene3d_prod import PROD_SCENES  # noqa: E402
SCENES.update(HEAT_SCENES)
SCENES.update(PROD_SCENES)
from .scene3d_manuf import MANUF_SCENES  # noqa: E402
SCENES.update(MANUF_SCENES)
from .scene3d_hvac import HVAC_SCENES  # noqa: E402
from .scene3d_aero import AERO_SCENES  # noqa: E402
from .scene3d_fracture import FRACTURE_SCENES  # noqa: E402
from .scene3d_civil import CIVIL_SCENES  # noqa: E402
for _s in (HVAC_SCENES, AERO_SCENES, FRACTURE_SCENES, CIVIL_SCENES):
    SCENES.update(_s)


def has(cid):
    """Hesabın 3B sahnesi var mı (elektrik / elektronik hesapları yalnız 2B çizimlidir)."""
    if "planetary" not in SCENES:
        from . import scene_gears
        SCENES.update(scene_gears.SCENES)
    return cid in SCENES


def build(calc, v, r, is_tr=True):
    """Sahneyi kurar; hesaplanamayan girdide None."""
    if "planetary" not in SCENES:                 # dişli sahneleri ayrı dosyada (scene_gears.py)
        from . import scene_gears
        SCENES.update(scene_gears.SCENES)
    fn = SCENES.get(calc.id)
    if fn is None or not r:
        return None
    S = Scene(calc, v, r, is_tr)
    try:
        fn(S)
    except (ValueError, ZeroDivisionError, OverflowError, KeyError, IndexError):
        return None
    return S if S.parts else None
