"""Hesapların 3B sahneleri: katı parçalar (mesh.py) ve üstlerine çizilen işaretler (daireler, ölçüler, etiketler).

Her sahne diagrams.DIAGRAMS ile aynı anahtarları kullanır; numaralar ağaçtaki ve 2B çizimdeki numaralarla aynıdır.
Parça `keys`: o anahtar seçilince parça vurgu rengine boyanır; `rel`: hafif boyanır (ilgili parça).
`explode`: patlatma tam açıkken parçanın kayacağı yol (mm). İşaretler `follow` ile bir parçaya bağlanır ve onunla kayar.
Y yukarı, birim mm."""
import math

import numpy as np

from . import mesh as M
from .calc.base import fmt


class Part3:
    __slots__ = ("name", "mesh", "kind", "keys", "rel", "explode")

    def __init__(self, name, mesh, kind="metal", keys=(), rel=(), explode=(0, 0, 0)):
        self.name, self.mesh, self.kind = name, mesh, kind
        self.keys, self.rel = set(keys), set(rel)
        self.explode = np.asarray(explode, dtype=np.float32)


class Scene:
    def __init__(self, calc, v, r, is_tr=True):
        self.calc, self.v, self.r, self.is_tr = calc, v, r, is_tr
        self.parts, self.lines, self.dims, self.texts, self.anchors = [], [], [], [], {}
        self.view = (-32.0, 20.0)                # varsayılan bakış (yaw, pitch)
        self.units = {i.key: i.unit for i in calc.inputs}
        self.units.update({o.key: o.unit for o in calc.outputs})
        self.syms = {i.key: i.sym for i in calc.inputs}
        self.syms.update({o.key: o.sym for o in calc.outputs})

    # -- tanım
    def add(self, name, mesh, kind="metal", keys=(), rel=(), explode=(0, 0, 0)):
        if mesh is not None and len(mesh.pos):
            self.parts.append(Part3(name, mesh, kind, keys, rel, explode))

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
        x = self.r.get(key, self.v.get(key))
        return f"{fmt(x, self.is_tr)} {self.units.get(key, '')}".strip()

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


# ---------------------------------------------------------------- dişli çifti
def spur(S):
    v, r = S.v, S.r
    m, z1, z2, al = v["m"], max(3, round(v["z1"])), max(3, round(v["z2"])), v["alpha"]
    d1, d2, a = m * z1, m * z2, r["a"]
    ra1, ra2 = d1 / 2 + m, d2 / 2 + m
    b = 8 * m
    S.view = (-24.0, 16.0)
    c1, c2 = (0.0, 0.0), (a, 0.0)
    bore1, bore2 = max(0.2 * d1 / 2, 0.9 * m), max(0.16 * d2 / 2, 1.2 * m)
    ex = 1.6 * b
    pin = M.ring_extrude(M.gear_profile(z1, m, al), bore1, -b / 2, b / 2).moved((c1[0], c1[1], 0))
    prof2 = M.gear_profile(z2, m, al)
    ph = math.pi + math.pi / z2
    cs, sn = math.cos(ph), math.sin(ph)
    prof2 = [(x * cs - y * sn, x * sn + y * cs) for x, y in prof2]
    gear = M.ring_extrude(prof2, bore2, -b / 2, b / 2).moved((c2[0], c2[1], 0))
    S.add("pinion", pin, "metal", rel=("d1", "da1", "df1", "db1", "p"), explode=(-0.12 * a, 0, ex))
    S.add("gear", gear, "metal", rel=("d2", "da2", "df2", "db2"), explode=(0.12 * a, 0, ex))
    # mil ve göbek
    S.add("shaft1", M.cylinder((c1[0], c1[1], -b * 2.2), (c1[0], c1[1], b * 1.2), bore1 * 0.98, 40), "dark",
          explode=(-0.12 * a, 0, -0.6 * b))
    S.add("shaft2", M.cylinder((c2[0], c2[1], -b * 2.2), (c2[0], c2[1], b * 1.2), bore2 * 0.98, 48), "dark",
          explode=(0.12 * a, 0, -0.6 * b))
    hub = max(bore2 * 1.9, bore2 + 2 * m)
    if hub < d2 / 2 - 2.5 * m:
        S.add("hub2", M.tube((c2[0], c2[1], b / 2), (c2[0], c2[1], b * 0.95), hub, bore2 * 0.99, 64), "metal",
              rel=("d2",), explode=(0.12 * a, 0, ex))

    zf = b / 2 + 0.02 * b                     # ön yüz: işaretler burada
    S.line([(c1[0] - ra1 - 3 * m, 0, zf), (c2[0] + ra2 + 3 * m, 0, zf)], None, "center")
    for c, ra, fol in ((c1, ra1, "pinion"), (c2, ra2, "gear")):
        S.line([(c[0], -ra - 3 * m, zf), (c[0], ra + 3 * m, zf)], None, "center", follow=fol)
    S.line(_circle(c1, d1 / 2, zf), "d1", "center", "pinion")
    S.line(_circle(c2, d2 / 2, zf), "d2", "center", "gear")
    for key, c, rr, fol in (("da1", c1, ra1, "pinion"), ("da2", c2, ra2, "gear"),
                            ("df1", c1, d1 / 2 - 1.25 * m, "pinion"), ("df2", c2, d2 / 2 - 1.25 * m, "gear"),
                            ("db1", c1, r["db1"] / 2, "pinion"), ("db2", c2, r["db2"] / 2, "gear")):
        S.line(_circle(c, rr, zf), key, "hidden", fol)
    S.line(_circle(c1, d1 / 2, zf, 24, math.pi / 2 - math.pi / z1, math.pi / 2 + math.pi / z1), "p", "hidden", "pinion")
    yd = max(ra1, ra2) + 4 * m
    S.dim((c1[0], yd, zf), (c2[0], yd, zf), S.lab("a"), "a")
    for c, ra in ((c1, ra1), (c2, ra2)):
        S.line([(c[0], ra + m, zf), (c[0], yd + m, zf)], "a", "ext")

    S.anchor("d1", _pol(c1, d1 / 2, 128, zf), "pinion")
    S.anchor("da1", _pol(c1, ra1, 165, zf), "pinion")
    S.anchor("df1", _pol(c1, d1 / 2 - 1.25 * m, 205, zf), "pinion")
    S.anchor("db1", _pol(c1, r["db1"] / 2, 240, zf), "pinion")
    S.anchor("p", _pol(c1, d1 / 2, 90, zf), "pinion")
    S.anchor("d2", _pol(c2, d2 / 2, 52, zf), "gear")
    S.anchor("da2", _pol(c2, ra2, 15, zf), "gear")
    S.anchor("df2", _pol(c2, d2 / 2 - 1.25 * m, -22, zf), "gear")
    S.anchor("db2", _pol(c2, r["db2"] / 2, -58, zf), "gear")
    S.anchor("a", (c1[0] + a * 0.3, yd, zf))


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
    for x, sg in ((x0, -1), (x1, 1)):
        fl = M.tube((x - (0.18 * D if sg > 0 else 0), 0, 0), (x + (0.18 * D if sg < 0 else 0), 0, 0), ro * 1.55, ri,
                    96, *cut)
        S.add(f"flange{sg}", fl, "dark", explode=(sg * 1.2 * D, 0, 0))
    # hız profili (laminer: parabol, türbülanslı: 1/7 kuvvet yasası)
    lam = r.get("re", 1e5) < 2300
    U = 1.0 * D
    prof = lambda y: (1 - y * y) if lam else max(0.0, 1 - abs(y)) ** (1 / 7)
    arrows = [M.arrow((0, y * ri, 0), (prof(y) * U, y * ri, 0), 0.022 * D, 0.13 * D)
              for y in np.linspace(-0.82, 0.82, 9) if prof(y) * U > 0.12 * D]
    S.add("profile", M.join(arrows), "dark", keys=("v",))
    S.line([(prof(y) * U, y * ri, 0) for y in np.linspace(-1, 1, 61)], "v", "solid")
    S.line([(0, -ri, 0), (0, ri, 0)], "v", "solid")
    # basınç göstergeleri
    gy = ro + 1.3 * D
    for i, x in enumerate((-2.5 * D, 2.5 * D)):
        name = f"gauge{i + 1}"
        g = (M.cylinder((x, ro - 0.05 * D, 0), (x, gy - 0.4 * D, 0), 0.08 * D, 24)
             + M.cylinder((x, gy, -0.14 * D), (x, gy, 0.14 * D), 0.46 * D, 64))
        S.add(name, g, "metal", keys=("dp",), explode=(0, 1.1 * D, 0))
        ang = math.radians(35 if i == 0 else 120)
        zf = 0.15 * D
        S.line(_circle((x, gy), 0.4 * D, zf, 64), "dp", "thin", name)
        S.line([(x, gy, zf), (x + 0.32 * D * math.cos(ang), gy + 0.32 * D * math.sin(ang), zf)], "dp", "needle", name)
        S.text((x + 0.62 * D, gy + 0.3 * D, 0), f"p_{i + 1}", "dp", name)
    S.dim((-2.5 * D, gy + 0.75 * D, 0), (2.5 * D, gy + 0.75 * D, 0), S.lab("dp"), "dp", follow="gauge1")
    # debi oku
    S.add("flow", M.arrow((x1 + 1.4 * D, 0, 0), (x1 + 3.2 * D, 0, 0), 0.09 * D, 0.5 * D), "dark", keys=("q",),
          explode=(1.4 * D, 0, 0))
    S.text((x1 + 2.3 * D, 0.35 * D, 0), "Q", "q", "flow", 11)
    # ölçüler
    yl = -ro - 0.9 * D
    S.dim((-2.5 * D, yl, 0), (2.5 * D, yl, 0), S.lab("L"), "L")
    for x in (-2.5 * D, 2.5 * D):
        S.line([(x, -ro - 0.1 * D, 0), (x, yl - 0.15 * D, 0)], "L", "ext")
    S.dim((x0 + 0.6 * D, -ri, 0), (x0 + 0.6 * D, ri, 0), S.lab("d"), "d")
    S.line([(x0 - 0.6 * D, 0, 0), (x1 + 0.6 * D, 0, 0)], None, "center")

    S.anchor("d", (x0 + 0.6 * D, 0.35 * ri, 0))
    S.anchor("L", (-1.2 * D, yl, 0))
    S.anchor("v", (prof(0.3) * U, 0.3 * ri, 0))
    S.anchor("dp", (2.5 * D + 0.3 * D, gy + 0.2 * D, 0.14 * D), "gauge2")
    S.anchor("eps", (1.6 * D, -ri, 0.0))
    S.anchor("q", (x1 + 2.6 * D, 0, 0), "flow")


# ---------------------------------------------------------------- tek serbestlik dereceli titreşim
def sdof(S):
    r = S.r
    S.add("ceiling", M.box(-190, 400, -110, 190, 425, 110), "dark", explode=(0, 90, 0))
    S.add("mass", M.box(-130, -60, -80, 130, 60, 80), "metal", keys=("m",), explode=(0, -90, 0))
    S.add("spring", (M.sweep(M.helix(32, 62, 398, 8, 600), 4.2, 12)
                      + M.cylinder((0, 60, 0), (0, 64, 0), 34, 32)).moved((-75, 0, 0)), "metal", keys=("k",))
    # sönümleyici yayın yanında
    dx = 105
    S.add("damper", M.cylinder((dx, 330, 0), (dx, 398, 0), 5, 20) + M.cylinder((dx, 230, 0), (dx, 330, 0), 26, 48)
          + M.cylinder((dx, 62, 0), (dx, 240, 0), 5, 20), "dark", keys=("c",))
    S.line([(-75, -110, 0), (-75, 470, 0)], None, "center")
    S.text((0, 0, 82), "m", "m", "mass", 14)

    # serbest titreşim yanıtı, arka levhada
    zeta = r.get("zeta", 0.1)
    px0, px1, py, A, zb = 260, 760, 170, 150, -60
    S.add("board", M.box(px0 - 40, py - A - 70, zb - 6, px1 + 40, py + A + 70, zb), "light")
    zl = zb + 0.5
    S.line([(px0, py, zl), (px1 + 20, py, zl)], None, "thin")
    S.line([(px0, py - A - 20, zl), (px0, py + A + 20, zl)], None, "thin")
    S.text((px1 + 34, py, zl), "t")
    S.text((px0 - 16, py + A + 26, zl), "x")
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

    X = lambda tau: px0 + (px1 - px0) * tau / tmax
    N = 400
    S.line([(X(tmax * k / N), py + A * x_of(tmax * k / N), zl) for k in range(N + 1)], None, "curve")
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
    S.anchor("c", (dx + 26, 280, 0), "damper")


# ---------------------------------------------------------------- kiriş
def beam(S):
    v = S.v
    L = max(v["L"] * 1000, 1.0)
    h = max(2 * v["c"], L / 60)
    bf, tf, tw = 0.6 * h, 0.12 * h, 0.08 * h
    x0, x1 = -L / 2, L / 2
    S.add("flange_top", M.box(x0, h / 2 - tf, -bf / 2, x1, h / 2, bf / 2), "metal", keys=("sigma",))
    S.add("web", M.box(x0, -h / 2 + tf, -tw / 2, x1, h / 2 - tf, tw / 2), "metal")
    S.add("flange_bot", M.box(x0, -h / 2, -bf / 2, x1, -h / 2 + tf, bf / 2), "metal", keys=("sigma",))
    s = 0.55 * h
    yb = -h / 2
    for i, x in enumerate((x0, x1)):
        name = f"support{i + 1}"
        tri = M.prism([(x - s, yb - 1.3 * s), (x + s, yb - 1.3 * s), (x, yb)], -bf * 0.7, bf * 0.7)
        if i == 1:
            tri = tri + M.cylinder((x - 0.45 * s, yb - 1.55 * s, -bf * 0.7), (x - 0.45 * s, yb - 1.55 * s, bf * 0.7),
                                   0.25 * s, 24) + M.cylinder((x + 0.45 * s, yb - 1.55 * s, -bf * 0.7),
                                                              (x + 0.45 * s, yb - 1.55 * s, bf * 0.7), 0.25 * s, 24)
            base = yb - 1.8 * s
        else:
            base = yb - 1.3 * s
        tri = tri + M.box(x - 1.5 * s, base - 0.25 * s, -bf, x + 1.5 * s, base, bf)
        S.add(name, tri, "dark", explode=(0, -1.2 * h, 0))
        S.add(f"R{i + 1}", M.arrow((x, base - 3.3 * h, 0), (x, base - 0.35 * s, 0), 0.07 * h, 0.5 * h), "dark",
              keys=("R",), explode=(0, -2.0 * h, 0))
        S.text((x + 0.5 * h, base - 2.2 * h, 0), "R", "R", f"R{i + 1}")
    S.add("load", M.arrow((0, h / 2 + 4 * h, 0), (0, h / 2 + 0.05 * h, 0), 0.09 * h, 0.6 * h), "dark", keys=("F",),
          explode=(0, 1.8 * h, 0))
    S.text((0.5 * h, h / 2 + 3.2 * h, 0), "F", "F", "load", 11)
    # sehim (abartılı), ön yüzde
    zf = bf / 2 + 0.02 * h
    amp = 0.035 * L
    pts = []
    for k in range(81):
        xi = k / 80
        e = xi if xi <= 0.5 else 1 - xi
        pts.append((x0 + L * xi, -amp * (3 * e - 4 * e ** 3), zf))
    S.line(pts, "delta", "dash")
    S.line([(x0 - 0.04 * L, 0, zf), (x1 + 0.04 * L, 0, zf)], None, "center")
    S.dim((0.06 * L, 0, zf), (0.06 * L, -amp, zf), "δ", "delta")
    th = math.atan(3 * amp / L)
    S.line([(x0 + 0.12 * L * math.cos(-th * t), 0.12 * L * math.sin(-th * t), zf) for t in np.linspace(0, 1, 20)],
           "theta", "solid")
    S.text((x0 + 0.15 * L, -0.03 * L, zf), "θ", "theta")
    # moment diyagramı: kirişin altında ince levha
    ym, mh = yb - 1.8 * s - 3.8 * h, 0.16 * L
    S.add("moment", M.prism([(x0, ym), (0, ym - mh), (x1, ym)][::-1], -1, 1), "light", keys=("M",),
          explode=(0, -3.0 * h, 0))
    for k in range(1, 24):
        x = x0 + L * k / 24
        e = min(x - x0, x1 - x) / (L / 2)
        S.line([(x, ym, 1.2), (x, ym - mh * e, 1.2)], "M", "thin", "moment")
    S.text((0.06 * L, ym - mh - 0.03 * L, 1.2), "M_max", "M", "moment")
    # açıklık
    yl = ym - mh - 0.09 * L
    S.dim((x0, yl, 0), (x1, yl, 0), S.lab("L"), "L")

    S.anchor("F", (0, h / 2 + 2.2 * h, 0), "load")
    S.anchor("R", (x1, yb - 1.8 * s - 1.8 * h, 0), "R2")
    S.anchor("M", (0.25 * L, ym - mh * 0.5, 1), "moment")
    S.anchor("delta", (0.25 * L, -amp * (3 * 0.25 - 4 * 0.25 ** 3), zf))
    S.anchor("theta", (x0 + 0.12 * L, -0.12 * L * math.sin(th), zf))
    S.anchor("sigma", (0.3 * L, h / 2, bf / 2), "flange_top")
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
    t1, t2 = v["t1"], v["t2"]
    lo, hi = min(t1, t2), max(t1, t2)
    span = (hi - lo) or 1
    Y = lambda tt: -0.15 * Sd + (tt - lo) / span * 0.42 * Sd
    y1, y2 = Y(t1), Y(t2)
    zf = dz + 0.01 * Sd
    ext = 2.2 * Lw + 0.15 * Sd
    S.line([(x0 - ext, y1, zf), (x0, y1, zf)], "t1", "thick")
    S.line([(x0, y1, zf), (x1, y2, zf)], None, "thick")
    S.line([(x1, y2, zf), (x1 + ext, y2, zf)], "t2", "thick")
    S.text((x0 - ext - 0.02 * Sd, y1, zf), S.lab("t1"), "t1", size=9.5)
    S.text((x1 + ext + 0.02 * Sd, y2, zf), S.lab("t2"), "t2", size=9.5)
    fwd = 1 if t1 >= t2 else -1
    ya = -0.34 * Sd
    rr = 0.035 * Sd
    a0, a1 = (x0 - ext * 0.9, x1 + ext * 0.9) if fwd > 0 else (x1 + ext * 0.9, x0 - ext * 0.9)
    S.add("heat", M.arrow((a0, ya, 0), (a1, ya, 0), rr, 4 * rr), "dark", keys=("q",))
    S.text((x0 - ext * 0.55, ya + 0.07 * Sd, 0), "Q̇", "q", size=11)
    small = []
    for yy in (0.05 * Sd, 0.25 * Sd):
        for zz in (-0.6 * dz, 0.0, 0.6 * dz):
            xa = x0 - 0.9 * Lw - 0.08 * Sd if fwd > 0 else x1 + 0.9 * Lw + 0.08 * Sd
            xb = x0 - 0.04 * Lw if fwd > 0 else x1 + 0.04 * Lw
            small.append(M.arrow((xa, yy + 0.2 * Sd, zz), (xb, yy + 0.2 * Sd, zz), 0.012 * Sd, 0.05 * Sd))
    S.add("flux", M.join(small), "dark", keys=("qf",), explode=(-fwd * 0.12 * Sd, 0, 0))
    yd = Sd / 2 + 0.06 * Sd
    S.dim((x0, yd, zf), (x1, yd, zf), S.lab("L"), "L")
    for x in (x0, x1):
        S.line([(x, Sd / 2, zf), (x, yd + 0.02 * Sd, zf)], "L", "ext")
    # ısıl devre
    yc = -Sd / 2 - 0.1 * Sd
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
    S.add("hot", M.box(-170, 300, -110, 170, 390, 110), "metal", keys=("thk",), explode=(0, 120, 0))
    S.add("cold", M.box(-170, -390, -110, 170, -300, 110), "metal", keys=("tlk",), explode=(0, -120, 0))
    eng = (M.tube((0, -70, 0), (0, 80, 0), 62, 50, 64) + M.cylinder((0, -78, 0), (0, -70, 0), 62, 64)
           + M.cylinder((0, 10, 0), (0, 40, 0), 49, 48) + M.cylinder((0, 40, 0), (0, 130, 0), 8, 20)
           + M.cylinder((0, 130, -40), (0, 130, 40), 16, 32))
    S.add("engine", eng, "dark", keys=("eta",))
    rq = 24.0
    S.add("qh", M.arrow((0, 296, 0), (0, 150, 0), rq, 46), "metal", keys=("cophp",), explode=(0, 50, 0))
    rw = max(rq * math.sqrt(eta), 3)
    S.add("work", M.arrow((70, 0, 0), (70 + 90 + 200 * eta, 0, 0), rw, 40), "metal", keys=("eta",), explode=(60, 0, 0))
    rl = max(rq * math.sqrt(1 - eta), 3)
    S.add("ql", M.arrow((0, -84, 0), (0, -296, 0), rl, 46), "metal", keys=("copr",), explode=(0, -50, 0))
    S.text((185, 345, 0), S.lab("thk"), "thk", "hot")
    S.text((185, -345, 0), S.lab("tlk"), "tlk", "cold")
    S.text((-55, 225, 0), "Q_H", "cophp", "qh", 11)
    S.text((-55, -200, 0), "Q_L", "copr", "ql", 11)
    S.text((120 + 100 * eta, 40, 0), "W_net", "eta", "work", 11)
    S.line([(0, -420, 0), (0, 420, 0)], None, "center")
    S.anchor("thk", (-170, 345, 110), "hot")
    S.anchor("tlk", (-170, -345, 110), "cold")
    S.anchor("eta", (70 + 90 + 200 * eta * 0.6, 0, rw), "work")
    S.anchor("copr", (0, -230, rl), "ql")
    S.anchor("cophp", (0, 230, rq), "qh")


SCENES = {"spur_pair": spur, "pipe_loss": pipe, "sdof": sdof, "beam_center": beam, "plane_wall": wall,
          "carnot": carnot}


def build(calc, v, r, is_tr=True):
    """Sahneyi kurar; hesaplanamayan girdide None."""
    fn = SCENES.get(calc.id)
    if fn is None or not r:
        return None
    S = Scene(calc, v, r, is_tr)
    try:
        fn(S)
    except (ValueError, ZeroDivisionError, OverflowError, KeyError, IndexError):
        return None
    return S if S.parts else None
