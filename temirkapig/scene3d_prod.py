"""3B sahneler (prod): köşe kaynaklı T birleşimi / boru ucu, alın kaynaklı levhalar, kolona kaynaklı konsol levha,
hidrolik silindir (çeyrek kesik), pnömatik silindir + valf + hortumlar, hidrolik boru hattı, keseli akümülatör.
Kurallar scene3d.py'deki gibi: S.add / S.anchor / S.dim / S.text; Y yukarı, birim mm. Anahtarlar diagrams_prod ile aynı."""
import math

import numpy as np

from . import mesh as M
from . import parts3d as P
from .scene3d_turbo import pipe_path, sphere

CUT = (math.pi, 2.5 * math.pi)          # çeyrek kesik (önden üst çeyrek açık): eksen x iken içi görünür


def _area(poly):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))


def _ccw(poly):
    poly = list(poly)
    return poly if _area(poly) > 0 else poly[::-1]


def _prism(poly, z0, z1):
    """XY çokgeni (dışbükey) z0..z1 boyunca."""
    return M.prism(_ccw(poly), z0, z1)


def _xprism(poly_zy, x0, x1):
    """(z, y) kesitini x0..x1 boyunca uzatır."""
    m = M.prism(_ccw([(-z, y) for z, y in poly_zy]), x0, x1)       # (u, v, w) → (x = w, y = v, z = −u)
    return m.rotated(M.rot_y(90))


def _lathe(prof, seg=64, a0=0.0, a1=2 * math.pi):
    """(r, z) profilini dışa bakan yüzlerle döndürür (Z ekseni)."""
    pr = [tuple(p) for p in prof]
    if pr[0] != pr[-1]:
        pr.append(pr[0])
    if _area(pr[:-1]) < 0:
        pr = pr[::-1]
    return P.lathe(pr, seg, a0, a1)


def _arc(c, R, a0, a1, u, v, n=40):
    u, v = np.asarray(u, float), np.asarray(v, float)
    t = np.linspace(a0, a1, n)
    return np.asarray(c, float) + R * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v)


def _arc_arrow(c, R, a0, a1, u, v, r):
    """Eğri moment oku: yay boyunca tel + uçta koni."""
    pts = _arc(c, R, a0, a1, u, v)
    d = pts[-1] - pts[-2]
    d /= np.linalg.norm(d)
    h = 6 * r
    body = M.sweep(pts[:-3], r, 12)
    return body + M.cone(pts[-3], pts[-3] + d * h, 2.4 * r, 24)


# ================================================================ köşe kaynağı
def fillet(S):
    v, r = S.v, S.r
    arr = int(round(v["arr"]))
    a, t1, t2 = v["a"], v["t1"], v["t2"]
    Z = a * math.sqrt(2)
    S.view = (-34.0, 22.0)
    if arr == 3:
        D = v["D"]
        R = D / 2
        U = 1.6 * D
        H = 1.4 * D
        bw = R + Z + 0.45 * D
        S.add("base", M.box(-bw, -t2, -bw, bw, 0, bw), "dark", keys=("t2",), explode=(0, -0.4 * D, 0))
        tube = M.tube((0, 0, 0), (0, H, 0), R, max(R - t1, 0.2 * R), 72, *CUT)
        S.add("tube", tube.rotated(M.rot_x(-90)).rotated(M.rot_x(90)), "metal", keys=("t1",), explode=(0, 0.4 * D, 0))
        ring = P.place(_lathe([(R, 0), (R + Z, 0), (R, Z)], 96), (0, 0, 0), (0, 1, 0))
        S.add("weld", ring, "accent", keys=("a", "ltot", "sp", "tp", "tl", "seq", "util"), explode=(0, 0.2 * D, 0))
        top = H
        S.add("N", M.arrow((0, top + 0.05 * D, 0), (0, top + 0.6 * D, 0), 0.025 * D + 1, 0.15 * D), "dark", keys=("N",),
              explode=(0, 0.6 * D, 0))
        S.add("V", M.arrow((-0.3 * D, top + 0.1 * D, R + 0.2 * D), (0.4 * D, top + 0.1 * D, R + 0.2 * D), 0.02 * D + 1,
                           0.12 * D), "dark", keys=("V",), explode=(0, 0.6 * D, 0))
        S.add("M", _arc_arrow((0, 0.6 * H, R + 0.25 * D), 0.35 * D, math.radians(200), math.radians(-20), (1, 0, 0),
                              (0, 1, 0), 0.015 * D + 1), "dark", keys=("M",), explode=(0, 0.4 * D, 0.3 * D))
        S.add("T", _arc_arrow((0, top + 0.35 * D, 0), 0.45 * D, math.radians(30), math.radians(300), (1, 0, 0),
                              (0, 0, 1), 0.015 * D + 1), "dark", explode=(0, 0.6 * D, 0))
        S.text((0.5 * D, top + 0.4 * D, 0), "T", None, "T", 10)
        S.text((0.15 * D, top + 0.6 * D, 0), "N", "N", "N", 11)
        S.text((0.5 * D, top + 0.1 * D, R + 0.2 * D), "V", "V", "V", 11)
        S.text((0.45 * D, 0.6 * H + 0.3 * D, R + 0.25 * D), "M", "M", "M", 11)
        S.dim((-R, top + 0.02 * D, -R - 0.2 * D), (R, top + 0.02 * D, -R - 0.2 * D), f"D = {S.calc.show('D', D, S.is_tr)}")
        S.line([(0, -t2 - 0.2 * D, 0), (0, H + 0.2 * D, 0)], None, "center")
        cw = (-R * 0.7071 - Z * 0.25, Z * 0.3, R * 0.7071 + Z * 0.25)
        S.anchor("a", cw, "weld")
        S.anchor("ltot", (R + Z * 0.3, Z * 0.3, 0), "weld")
        S.anchor("t1", (-R + t1 / 2, H * 0.8, 0), "tube")
        S.anchor("t2", (bw, -t2 / 2, 0), "base")
        S.anchor("N", (0, top + 0.35 * D, 0), "N")
        S.anchor("V", (0.1 * D, top + 0.1 * D, R + 0.2 * D), "V")
        S.anchor("M", (-0.33 * D, 0.6 * H - 0.12 * D, R + 0.25 * D), "M")
        for k, ang in zip(("sp", "tp", "tl", "seq", "util"), (110, 140, 170, 200, 230)):
            q = math.radians(ang)
            S.anchor(k, ((R + Z * 0.3) * math.cos(q), Z * 0.3, (R + Z * 0.3) * math.sin(q)), "weld")
        return
    L = v["L"]
    H = 0.75 * L
    bw = t1 / 2 + Z + max(0.25 * L, 3 * t2)
    lb = L / 2 + 0.2 * L
    S.add("base", M.box(-lb, -t2, -bw, lb, 0, bw), "dark", keys=("t2",), explode=(0, -0.3 * L, 0))
    S.add("plate", M.box(-L / 2, 0, -t1 / 2, L / 2, H, t1 / 2), "metal", keys=("t1",), explode=(0, 0.35 * L, 0))
    sides = (1, -1) if arr == 1 else (1,)
    welds = [_xprism([(sg * t1 / 2, 0), (sg * (t1 / 2 + Z), 0), (sg * t1 / 2, Z)], -L / 2, L / 2) for sg in sides]
    S.add("weld", M.join(welds), "accent", keys=("a", "ltot", "sp", "tp", "tl", "seq", "util"), explode=(0, 0.15 * L, 0))
    rr = 0.012 * L + 1
    S.add("N", M.arrow((0, H + 0.03 * L, 0), (0, H + 0.4 * L, 0), rr, 0.08 * L), "dark", keys=("N",), explode=(0, 0.5 * L, 0))
    S.add("V", M.arrow((-0.15 * L, H + 0.08 * L, t1 / 2 + 0.06 * L), (0.35 * L, H + 0.08 * L, t1 / 2 + 0.06 * L), rr,
                       0.08 * L), "dark", keys=("V",), explode=(0, 0.5 * L, 0))
    S.add("M", _arc_arrow((0, 0.5 * H, t1 / 2 + 0.03 * L), 0.18 * L, math.radians(210), math.radians(-30), (1, 0, 0),
                          (0, 1, 0), 0.8 * rr), "dark", keys=("M",), explode=(0, 0.35 * L, 0.1 * L))
    S.text((0.06 * L, H + 0.38 * L, 0), "N", "N", "N", 11)
    S.text((0.4 * L, H + 0.08 * L, t1 / 2 + 0.06 * L), "V", "V", "V", 11)
    S.text((0.22 * L, 0.5 * H + 0.12 * L, t1 / 2 + 0.03 * L), "M", "M", "M", 11)
    zf = t1 / 2 + Z + 0.06 * L
    S.dim((-L / 2, 0, zf), (L / 2, 0, zf), f"l = {S.calc.show('L', L, S.is_tr)}", "ltot")
    for x in (-L / 2, L / 2):
        S.line([(x, 0, t1 / 2 + Z), (x, 0, zf + 0.02 * L)], "ltot", "ext")
    S.dim((L / 2 + 0.06 * L, H, -t1 / 2), (L / 2 + 0.06 * L, H, t1 / 2), S.lab("t1"), "t1")
    S.dim((lb + 0.04 * L, -t2, bw), (lb + 0.04 * L, 0, bw), S.lab("t2"), "t2")
    zc = t1 / 2 + Z * 0.3
    S.anchor("a", (-0.38 * L, Z * 0.3, zc), "weld")
    S.anchor("ltot", (0.38 * L, Z * 0.3, zc), "weld")
    S.anchor("t1", (-0.3 * L, 0.8 * H, t1 / 2), "plate")
    S.anchor("t2", (-lb, -t2 / 2, 0.6 * bw), "base")
    S.anchor("N", (0, H + 0.22 * L, 0), "N")
    S.anchor("V", (0.1 * L, H + 0.08 * L, t1 / 2 + 0.06 * L), "V")
    S.anchor("M", (-0.16 * L, 0.5 * H - 0.08 * L, t1 / 2 + 0.03 * L), "M")
    for k, x in zip(("sp", "tp", "tl", "seq", "util"), (-0.22, -0.08, 0.06, 0.18, 0.28)):
        S.anchor(k, (x * L, Z * 0.3, zc), "weld")


# ================================================================ alın kaynağı
def butt(S):
    v, r = S.v, S.r
    pen = int(round(v["pen"]))
    t, L = v["t"], v["L"]
    s = min(v["s"], t * (0.98 if pen == 2 else 0.48))
    W = 0.75 * L
    T = t / 2
    g = 0.08 * t
    tg = math.tan(math.radians(30))
    S.view = (-30.0, 30.0)
    z0, z1 = -L / 2, L / 2
    if pen == 1:
        o = t * tg
        lp = [(-W, -T), (-g, -T), (-g - o, T), (-W, T)]
        wd = [[(-g - o, T), (-g, -T), (g, -T), (g + o, T)]]
        caps = [[(-g - o - 1, T), (g + o + 1, T), (0, T + 0.15 * t)], [(-g - 1, -T), (g + 1, -T), (0, -T - 0.1 * t)]]
    elif pen == 2:
        o = s * tg
        lp = [(-W, -T), (0, -T), (0, T - s), (-o, T), (-W, T)]
        wd = [[(-o, T), (0, T - s), (o, T)]]
        caps = [[(-o - 1, T), (o + 1, T), (0, T + 0.12 * t)]]
    else:
        o = s * tg
        lp = [(-W, -T), (-o, -T), (0, -T + s), (0, T - s), (-o, T), (-W, T)]
        wd = [[(-o, T), (0, T - s), (o, T)], [(-o, -T), (0, -T + s), (o, -T)]]
        caps = [[(-o - 1, T), (o + 1, T), (0, T + 0.12 * t)], [(-o - 1, -T), (o + 1, -T), (0, -T - 0.12 * t)]]
    rp = [(-x, y) for x, y in lp]
    S.add("left", _prism(lp, z0, z1), "metal", keys=("t",), explode=(-0.3 * L, 0, 0))
    S.add("right", _prism(rp, z0, z1), "metal", keys=("t",), explode=(0.3 * L, 0, 0))
    S.add("weld", M.join([_prism(p, z0, z1) for p in wd + caps]), "accent", keys=("a", "L", "seq", "ds", "dsc", "N"))
    rr = 0.01 * L + 1
    for sg in (-1, 1):
        S.add(f"F{sg}", M.arrow((sg * (W + 0.03 * L), 0, 0), (sg * (W + 0.35 * L), 0, 0), rr, 0.07 * L), "dark",
              keys=("F",), explode=(sg * 0.5 * L, 0, 0))
        S.add(f"V{sg}", M.arrow((sg * 0.12 * L, T + 0.03 * L, -sg * 0.25 * L), (sg * 0.12 * L, T + 0.03 * L, sg * 0.25 * L),
                                rr, 0.06 * L), "dark", keys=("V",), explode=(sg * 0.3 * L, 0.1 * L, 0))
        S.add(f"M{sg}", _arc_arrow((sg * 0.55 * L, T + 0.03 * L, 0), 0.16 * L,
                                   math.radians(110 if sg < 0 else -70), math.radians(250 if sg < 0 else 70),
                                   (1, 0, 0), (0, 0, 1), 0.8 * rr), "dark", keys=("M",), explode=(sg * 0.4 * L, 0.1 * L, 0))
    S.text((-W - 0.25 * L, 0.06 * L, 0), "F", "F", "F-1", 11)
    S.text((W + 0.25 * L, 0.06 * L, 0), "F", "F", "F1", 11)
    S.text((0.16 * L, T + 0.05 * L, 0.28 * L), "V", "V", "V1", 11)
    S.text((0.55 * L, T + 0.06 * L, -0.2 * L), "M", "M", "M1", 11)
    S.dim((0.1 * L + o, T, z0), (0.1 * L + o, T, z1), S.lab("L"), "L")
    S.dim((-W - 0.04 * L, -T, z1), (-W - 0.04 * L, T, z1), S.lab("t"), "t")
    S.line([(0, 0, z0 - 0.1 * L), (0, 0, z1 + 0.1 * L)], None, "center")
    S.anchor("t", (-0.7 * W, T, 0.3 * L), "left")
    S.anchor("a", (0, T + 0.05 * t, -0.35 * L), "weld")
    S.anchor("L", (0.1 * L + o, T, -0.2 * L))
    S.anchor("F", (W + 0.2 * L, 0, 0), "F1")
    S.anchor("V", (0.12 * L, T + 0.03 * L, 0.1 * L), "V1")
    S.anchor("M", (0.55 * L - 0.16 * L, T + 0.03 * L, 0), "M1")
    for k, zz in zip(("seq", "ds", "dsc", "N"), (-0.15, 0.0, 0.15, 0.3)):
        S.anchor(k, (0, T + 0.05 * t, zz * L), "weld")


# ================================================================ kaynak grubu
def group(S):
    v, r = S.v, S.r
    kind = int(round(v["kind"]))
    b, h, e, a = v["b"], v["h"], max(v["e"], 0.0), v["a"]
    xb = r["xb"]
    tp = 12.0                                     # konsol levha kalınlığı (gösterim)
    tf, tw = 18.0, 12.0                           # kolon başlığı / gövdesi
    S.view = (-28.0, 14.0)
    Hc = 2.2 * h
    fx0, fx1 = -0.35 * b - 40, b                  # kolon başlığı x aralığı (levha başlığın ucundan taşar)
    zc = -(fx1 - fx0) * 0.9                       # kolon derinliği (gövde arkada)
    col = (M.box(fx0, -Hc / 2, -tf, fx1, Hc / 2, 0) + M.box(fx0, -Hc / 2, zc, fx1, Hc / 2, zc + tf)
           + M.box((fx0 + fx1) / 2 - tw / 2, -Hc / 2, zc + tf, (fx0 + fx1) / 2 + tw / 2, Hc / 2, -tf))
    S.add("column", col, "dark", explode=(0, 0, -0.5 * h))
    xe = b + e
    plate = M.box(0, -h / 2, 0, xe + 0.15 * b + 30, h / 2, tp)
    S.add("plate", plate, "metal", keys=("b", "h"), explode=(0, 0, 0.5 * h))
    z = max(a * math.sqrt(2), 0.025 * h)
    beads = []
    edges = {"top": ((0, h / 2), (b, h / 2)), "bot": ((0, -h / 2), (b, -h / 2)),
             "left": ((0, -h / 2), (0, h / 2)), "right": ((b, -h / 2), (b, h / 2))}
    use = {1: ("top", "bot"), 2: ("left", "right"), 3: ("top", "bot", "left"), 4: ("top", "bot", "left", "right")}[kind]
    for name in use:
        (x0, y0), (x1, y1) = edges[name]
        if name in ("top", "bot"):
            sg = 1 if name == "top" else -1
            prof = [(0, sg * h / 2), (z, sg * h / 2), (0, sg * (h / 2 + z))]            # (z, y)
            beads.append(_xprism(prof, x0, x1))
        else:
            # düşey dikiş: levha ucunda (sol) ya da başlık ucunda (sağ, levhanın üstünde değil yanında değil: levha yüzü)
            sg = -1 if name == "left" else 1
            poly = [(x0, 0), (x0 + sg * z, 0), (x0, z)] if name == "left" else [(x0, tp), (x0 + z, tp), (x0, tp + z)]
            if name == "right":
                poly = [(x0, 0), (x0, z), (x0 - 0.0, 0)]
                poly = [(x0 + 0.0, 0.0), (x0 + z, 0.0), (x0, z)]
            m = M.prism(_ccw([(p[0], p[1]) for p in poly]), y0, y1)     # XZ? prizma XY'de; aşağıda çevrilir
            beads.append(_vbead(x0, sg, z, y0, y1, tp if name == "right" else 0.0, m))
    S.add("weld", M.join(beads), "accent", keys=("a", "tv", "tt", "tr", "util"), rel=("Ip", "xb"), explode=(0, 0, 0.5 * h))
    rr = 0.012 * h + 1
    S.add("P", M.arrow((xe, h / 2 + 0.45 * h, tp / 2), (xe, h / 2 + 0.02 * h, tp / 2), 2 * rr, 0.1 * h), "dark",
          keys=("P",), explode=(0, 0.4 * h, 0.5 * h))
    S.text((xe + 0.06 * h, h / 2 + 0.35 * h, tp / 2), "P", "P", "P", 12)
    zf = tp + 2
    S.add("G", sphere((xb, 0, zf), 0.02 * h + 2, 12), "dark", keys=("xb",), explode=(0, 0, 0.5 * h))
    S.add("T", _arc_arrow((xb, 0, zf), 0.18 * h, math.radians(150), math.radians(20), (1, 0, 0), (0, 1, 0), rr),
          "dark", keys=("Ip",), explode=(0, 0, 0.5 * h))
    # en zorlanan köşe: gerilme okları (levha önünde)
    px, py = xb + r["rx"], r["ry"]
    T = r["T"] * 1e6
    Ip = r["Ip"]
    tx, ty = T * r["ry"] / Ip, -T * r["rx"] / Ip - r["tv"]
    k = 0.35 * h / max(r["tr"], 1e-9)
    c0 = np.array([px, py, zf + 4])
    S.add("tr", M.arrow(c0, c0 + k * np.array([tx, ty, 0]), rr, 0.06 * h), "dark", keys=("tr",), explode=(0, 0, 0.5 * h))
    S.add("tv", M.arrow(c0, c0 + k * np.array([0, -r["tv"], 0]), 0.7 * rr, 0.04 * h), "dark", keys=("tv",),
          explode=(0, 0, 0.5 * h))
    S.add("tt", M.arrow(c0, c0 + k * np.array([tx, ty + r["tv"], 0]), 0.7 * rr, 0.04 * h), "dark", keys=("tt",),
          explode=(0, 0, 0.5 * h))
    tip = c0 + k * np.array([tx, ty, 0])
    S.text(tip + np.array([0.06 * h, 0, 0]), "τ_R", "tr", "tr", 10)
    S.line([(xb, -h / 2 - 0.1 * h, zf), (xb, h / 2 + 0.1 * h, zf)], None, "center")
    S.line([(-0.1 * h, 0, zf), (xe + 0.1 * h, 0, zf)], None, "center")
    yd = h / 2 + 0.12 * h
    S.dim((0, yd, tp), (b, yd, tp), S.lab("b"), "b")
    if e > 1:
        S.dim((b, yd, tp), (xe, yd, tp), S.lab("e"), "e")
    S.dim((-0.12 * h, -h / 2, tp), (-0.12 * h, h / 2, tp), S.lab("h"), "h")
    S.anchor("b", (0.3 * b, yd, tp))
    S.anchor("h", (-0.12 * h, -0.25 * h, tp))
    S.anchor("e", (b + 0.7 * max(e, 1), yd, tp))
    S.anchor("P", (xe, h / 2 + 0.25 * h, tp / 2), "P")
    S.anchor("a", (0.5 * b, -h / 2 - z * 0.3, z * 0.3), "weld")
    S.anchor("xb", (xb, 0, zf), "G")
    S.anchor("Ip", (xb - 0.18 * h * 0.87, 0.09 * h, zf), "T")
    S.anchor("tv", c0 + k * np.array([0, -r["tv"], 0]) * 0.6, "tv")
    S.anchor("tt", c0 + k * np.array([tx, ty + r["tv"], 0]) * 0.6, "tt")
    S.anchor("tr", c0 + k * np.array([tx, ty, 0]) * 0.5, "tr")
    S.anchor("util", (px, py, zf), "weld")


def _vbead(x0, sg, z, y0, y1, zt, _m):
    """Düşey kenar dikişi: x0 kenarında, levha yüzüne (sol: kolon yüzü z = 0 ile levha ucu; sağ: başlık ucu ile levha
    arka yüzü) üçgen kesitli, y0..y1 boyunca."""
    if sg < 0:                                         # levha ucu (x0 = 0): kolon yüzünde, −x yönüne
        tri = [(x0, 0), (x0 - z, 0), (x0, z)]          # (x, z)
    else:                                              # başlık ucu (x0 = b): levha arka yüzü ile başlık ucu köşesi
        tri = [(x0, 0), (x0 + z, 0), (x0, -z)]
    m = M.prism(_ccw([(x, -zz) for x, zz in tri]), y0, y1)           # (x, −z) düzleminde, y boyunca uzat
    return m.rotated(M.rot_x(-90))


# ================================================================ silindir (ortak)
def _cylinder(S, D, d, s, frac, pneu=False, keys=None):
    """Eksen x, arka kapak x = 0. Dönen: (xr uç, xp piston, yarıçaplar, port x'leri)."""
    keys = keys or {}
    R = D / 2
    Ro = R * (1.12 if not pneu else 1.08)
    c = 0.45 * D + 10
    pw = 0.45 * D + 6
    hl = 0.55 * D + 12
    xb0, xb1 = c, c + s + pw                      # gövde iç boyu
    xp = c + frac * s                             # piston sol yüzü
    xh1 = xb1 + hl
    xr = xh1 + frac * s + 0.6 * D + 20            # mil ucu (göz merkezi)
    S.add("barrel", M.tube((xb0, 0, 0), (xb1, 0, 0), Ro, R, 72, *CUT), "metal", keys=(keys.get("D", "D"),))
    if pneu:
        sq = Ro * 1.25
        capm = M.box(0, -sq, -sq, c, sq, sq)
        headm = M.box(xb1, -sq, -sq, xh1, sq, sq)
        rods = [M.cylinder((c, y, z), (xb1, y, z), 0.05 * D + 1.5, 12) for y in (-sq * 0.8, sq * 0.8)
                for z in (-sq * 0.8, sq * 0.8) if not (y > 0 and z > 0)]
        S.add("tierods", M.join(rods), "dark")
    else:
        capm = _lathe([(0, 0), (Ro * 1.08, 0), (Ro * 1.08, c), (0, c)], 72, *CUT).rotated(M.rot_y(90))
        headm = _lathe([(d / 2 + 0.5, 0), (Ro * 1.08, 0), (Ro * 1.08, hl), (d / 2 + 0.5, hl)], 72, *CUT)
        headm = headm.rotated(M.rot_y(90)).moved((xb1, 0, 0))
    S.add("cap", capm, "dark", explode=(-0.4 * D, 0, 0))
    S.add("head", headm, "dark", explode=(0.3 * D, 0, 0))
    S.add("piston", _lathe([(0, 0), (R, 0), (R, pw), (0, pw)], 72, *CUT).rotated(M.rot_y(90)).moved((xp, 0, 0)), "dark",
          keys=(keys.get("D", "D"),))
    S.add("rod", M.cylinder((xp + pw, 0, 0), (xr - 0.35 * D, 0, 0), d / 2, 48), "metal", keys=(keys.get("d", "d"),))
    if xp > c + 1:
        oil = _lathe([(0, 0), (R * 0.995, 0), (R * 0.995, xp - c), (0, xp - c)], 72, *CUT).rotated(M.rot_y(90)).moved((c, 0, 0))
        S.add("fluid", oil, "light", keys=(keys.get("p", "p"),))
    # bağlantı gözleri (z ekseninde pim)
    re = 0.35 * D + 6
    eye_c = M.tube((-re, 0, -0.3 * D), (-re, 0, 0.3 * D), re, 0.4 * re, 36) + M.box(-re * 0.6, -0.25 * D, -0.3 * D, 0, 0.25 * D, 0.3 * D)
    S.add("eye_cap", eye_c, "dark", explode=(-0.6 * D, 0, 0))
    eye_r = M.tube((xr, 0, -0.3 * D), (xr, 0, 0.3 * D), re, 0.4 * re, 36) + M.cylinder((xr - 0.4 * D, 0, 0), (xr - re * 0.6, 0, 0), d / 2 * 1.1, 32)
    S.add("eye_rod", eye_r, "dark", explode=(0.6 * D, 0, 0))
    return {"R": R, "Ro": Ro, "c": c, "xp": xp, "pw": pw, "xb1": xb1, "xh1": xh1, "xr": xr, "re": re,
            "pa": c + 0.25 * D, "pb": xb1 - 0.25 * D, "xe0": -re}


# ================================================================ hidrolik silindir
def hyd_cyl(S):
    v, r = S.v, S.r
    D, d, s = v["D"], v["d"], v["s"]
    S.view = (-26.0, 18.0)
    g = _cylinder(S, D, d, s, 0.6)
    Ro = g["Ro"]
    yp = Ro * 1.08
    rr = 0.04 * D + 1
    for name, x, key, up in (("portA", g["pa"], "Q", False), ("portB", g["pb"], "Qret", True)):
        port = M.cylinder((x, Ro * 0.9, 0), (x, yp + 0.25 * D, 0), 0.12 * D + 2, 24) \
            + M.hex_prism((x, 0), 0.16 * D + 3, yp + 0.25 * D, yp + 0.38 * D)
        S.add(name, port, "dark", keys=(key,), explode=(0, 0.3 * D, 0))
        a0, a1 = (yp + 1.3 * D, yp + 0.45 * D) if not up else (yp + 0.45 * D, yp + 1.3 * D)
        S.add(name + "_q", M.arrow((x, a0, 0), (x, a1, 0), rr, 0.25 * D), "dark", keys=(key,), explode=(0, 0.5 * D, 0))
    S.text((g["pa"] + 0.3 * D, yp + 1.2 * D, 0), f"Q = {S.val('Q')}", "Q", "portA_q")
    S.text((g["pb"] + 0.3 * D, yp + 1.2 * D, 0), S.lab("Qret"), "Qret", "portB_q")
    xr = g["xr"]
    S.add("F1", M.arrow((xr + g["re"] + 0.1 * D, 0, 0), (xr + g["re"] + 1.4 * D, 0, 0), 1.3 * rr, 0.3 * D), "dark",
          keys=("F1",), explode=(0.9 * D, 0, 0))
    S.add("F2", M.arrow((xr + g["re"] + 1.4 * D, -0.7 * D, 0), (xr + g["re"] + 0.2 * D, -0.7 * D, 0), rr, 0.25 * D), "dark",
          keys=("F2",), explode=(0.9 * D, 0, 0))
    S.text((xr + g["re"] + 0.8 * D, 0.3 * D, 0), "F₁", "F1", "F1", 11)
    S.text((xr + g["re"] + 0.8 * D, -1.0 * D, 0), "F₂", "F2", "F2", 10)
    S.line([(g["xe0"] - 0.3 * D, 0, 0), (xr + g["re"] + 0.2 * D, 0, 0)], None, "center")
    S.dim((g["c"], -Ro - 0.35 * D, 0), (g["c"] + s, -Ro - 0.35 * D, 0), S.lab("s"), "s")
    yl = -Ro - 1.0 * D
    S.dim((0 - g["re"], yl, 0), (xr, yl, 0), S.lab("Lk") if abs(v["K"] - 1) < 1e-6 else f"L = {S.v['Lc'] + s:g} mm · {S.lab('Lk')}", "Lk")
    for x in (-g["re"], xr):
        S.line([(x, -g["re"], 0), (x, yl - 0.1 * D, 0)], "Lk", "ext")
    S.dim((g["c"] + 0.3 * D, -g["R"], 0), (g["c"] + 0.3 * D, g["R"], 0), S.lab("D"), "D")
    xd = g["xh1"] + 0.3 * (xr - g["xh1"])
    S.dim((xd, -d / 2, d / 2 + 2), (xd, d / 2, d / 2 + 2), S.lab("d"), "d")
    S.text((xr, yl - 0.5 * D, 0), f"S_k = {S.val('Sk')}", "Sk", None, 10)
    S.anchor("D", (g["xb1"] - 0.6 * D, Ro * 0.7, -Ro * 0.7), "barrel")
    S.anchor("d", (xd + 0.2 * D, d / 2 * 0.7, d / 2 * 0.7), "rod")
    S.anchor("s", (g["c"] + 0.25 * s, -Ro - 0.35 * D, 0))
    S.anchor("p", (g["c"] + 0.5 * (g["xp"] - g["c"]), -0.3 * g["R"], 0), "fluid" if g["xp"] > g["c"] + 1 else "barrel")
    S.anchor("Q", (g["pa"], yp + 0.9 * D, 0), "portA_q")
    S.anchor("Qret", (g["pb"], yp + 0.9 * D, 0), "portB_q")
    S.anchor("F1", (xr + g["re"] + 0.8 * D, 0, 0), "F1")
    S.anchor("F2", (xr + g["re"] + 0.8 * D, -0.7 * D, 0), "F2")
    S.anchor("Lk", ((xr - g["re"]) * 0.35, yl, 0))
    S.anchor("Sk", (xr - 0.5 * D, yl - 0.5 * D, 0))


# ================================================================ pnömatik silindir
def pneu_cyl(S):
    v, r = S.v, S.r
    D, d, s = v["D"], r["d"], v["s"]
    S.view = (-30.0, 20.0)
    g = _cylinder(S, D, d, s, 0.55, pneu=True)
    Ro = g["Ro"]
    sq = Ro * 1.25
    xr = g["xr"]
    # yük kütlesi kızakta
    mb = max(0.9 * D, 40)
    S.add("mass", M.box(xr + g["re"], -sq, -0.6 * mb, xr + g["re"] + 1.2 * mb, -sq + 1.1 * mb, 0.6 * mb), "metal",
          keys=("m",), explode=(0.5 * D, 0, 0))
    S.add("rail", M.box(xr - 0.5 * mb, -sq - 0.12 * mb, -0.7 * mb, xr + g["re"] + 2.4 * mb, -sq, 0.7 * mb), "dark")
    rr = 0.03 * D + 1
    yv = -sq + 1.3 * mb
    S.add("v", M.arrow((xr + g["re"], yv, 0), (xr + g["re"] + 1.2 * mb, yv, 0), rr, 0.18 * mb), "dark", keys=("v",),
          explode=(0.5 * D, 0.3 * D, 0))
    S.add("F1", M.arrow((xr + g["re"] + 1.25 * mb, -sq + 0.5 * mb, 0), (xr + g["re"] + 2.1 * mb, -sq + 0.5 * mb, 0), rr,
                        0.18 * mb), "dark", keys=("F1",), explode=(0.6 * D, 0, 0))
    S.text((xr + g["re"] + 1.4 * mb, yv + 0.12 * mb, 0), S.lab("v"), "v", "v")
    S.text((xr + g["re"] + 1.7 * mb, -sq + 0.65 * mb, 0), "F₁", "F1", "F1", 11)
    # portlar alttan, valf ve hortumlar
    yv0 = -sq - 2.2 * D
    vx0, vx1 = g["pa"] - 0.2 * D, g["pb"] + 0.2 * D
    valve = M.box(vx0, yv0 - 0.5 * D, -0.45 * D, vx1, yv0, 0.45 * D) \
        + M.box(vx0 - 0.35 * D, yv0 - 0.4 * D, -0.25 * D, vx0, yv0 - 0.1 * D, 0.25 * D)
    S.add("valve", valve, "dark", keys=("Qv",), explode=(0, -0.6 * D, 0))
    rh = max(0.04 * D, v["dh"] / 2 + 1.5)
    hoses = []
    for x, xv in ((g["pa"], vx0 + 0.3 * (vx1 - vx0)), (g["pb"], vx0 + 0.7 * (vx1 - vx0))):
        hoses.append(M.cylinder((x, -sq, 0), (x, -sq - 0.25 * D, 0), rh * 1.6, 16))
        pts = [(x, -sq - 0.25 * D, 0), (x, -sq - 0.25 * D - 0.4 * D, 0.5 * D), (xv, yv0 + 0.5 * D, 0.5 * D), (xv, yv0, 0)]
        hoses.append(pipe_path(pts, rh, 14))
    S.add("hoses", M.join(hoses), "dark", keys=("Lh",), explode=(0, -0.3 * D, 0))
    xs = (vx0 + vx1) / 2
    S.add("supply", pipe_path([(xs, yv0 - 0.5 * D, 0), (xs, yv0 - 1.4 * D, 0), (xs - 2.2 * D, yv0 - 1.4 * D, 0)], rh, 14),
          "dark", keys=("Q",), explode=(0, -0.6 * D, 0))
    S.add("flow", M.arrow((xs - 2.0 * D, yv0 - 1.4 * D, 0.5 * D), (xs - 0.8 * D, yv0 - 1.4 * D, 0.5 * D), rr, 0.25 * D),
          "light", keys=("Q",), explode=(0, -0.6 * D, 0))
    S.text((xs - 2.2 * D, yv0 - 1.85 * D, 0), f"Q = {S.val('Q')}", "Q", "flow")
    S.text((vx1 + 0.4 * D, yv0 - 0.3 * D, 0), f"Q_v = {S.val('Qv')}", "Qv", "valve")
    S.line([(g["xe0"] - 0.3 * D, 0, 0), (xr + 0.3 * D, 0, 0)], None, "center")
    S.dim((g["c"], sq + 0.3 * D, 0), (g["c"] + s, sq + 0.3 * D, 0), S.lab("s"), "s")
    S.dim((g["c"] + 0.3 * D, -g["R"], 0), (g["c"] + 0.3 * D, g["R"], 0), S.lab("D"), "D")
    xd = g["xh1"] + 0.3 * (xr - g["xh1"])
    S.dim((xd, -d / 2, d / 2 + 2), (xd, d / 2, d / 2 + 2), S.lab("d"), "d")
    S.text((g["c"] + 0.5 * s, sq + 0.9 * D, 0), f"V_ç = {S.val('Vc')}", "Vc", None)
    S.anchor("D", (g["xb1"] - 0.6 * D, Ro * 0.7, -Ro * 0.7), "barrel")
    S.anchor("d", (xd + 0.2 * D, d / 2 * 0.7, d / 2 * 0.7), "rod")
    S.anchor("s", (g["c"] + 0.25 * s, sq + 0.3 * D, 0))
    S.anchor("p", (g["c"] + 0.5 * (g["xp"] - g["c"]), -0.3 * g["R"], 0), "fluid" if g["xp"] > g["c"] + 1 else "barrel")
    S.anchor("F1", (xr + g["re"] + 1.7 * mb, -sq + 0.5 * mb, 0), "F1")
    S.anchor("m", (xr + g["re"] + 0.6 * mb, -sq + 0.8 * mb, 0.6 * mb), "mass")
    S.anchor("v", (xr + g["re"] + 0.6 * mb, yv, 0), "v")
    S.anchor("Lh", (g["pb"], -sq - 0.45 * D, 0.25 * D), "hoses")
    S.anchor("Qv", (vx1, yv0 - 0.25 * D, 0.45 * D), "valve")
    S.anchor("Q", (xs - 1.4 * D, yv0 - 1.4 * D, 0), "supply")
    S.anchor("Vc", (g["c"] + 0.5 * s, sq + 0.9 * D, 0))


# ================================================================ hidrolik boru / hortum
def hyd_line(S):
    v, r = S.v, S.r
    hose = round(v["hose"]) == 2
    di = r["di"]
    OD = r["OD"] if not hose else di * 1.9 + 4
    Ro, Ri = OD / 2, di / 2
    U = OD
    S.view = (-28.0, 22.0)
    L1, L2 = 18 * U, 12 * U
    Rb = 3 * U
    # pompa bloğu (başlangıç) ve tüketici bloğu
    S.add("pump", M.box(-3 * U, -2 * U, -2 * U, 0, 2 * U, 2 * U) + M.cylinder((-3 * U, 0, 0), (-5 * U, 0, 0), 1.4 * U, 36),
          "dark", explode=(-2 * U, 0, 0))
    # ilk düz parça kesik (iç çap görünsün), dirsek, ikinci düz parça
    straight1 = M.tube((0, 0, 0), (L1, 0, 0), Ro, Ri, 64, *CUT)
    S.add("line1", straight1, "metal", keys=("pperm", "di", "L"), rel=("dp",))
    if hose:
        bend = P.elbow((L1, 0, -Rb), Rb, Ro, math.pi / 2, 0, ((0, 0, 1), (1, 0, 0)), 28, 24)
    else:
        bend = P.elbow((L1, 0, -Rb), Rb, Ro, math.pi / 2, 0, ((0, 0, 1), (1, 0, 0)), 28, 24)
    S.add("bend", bend, "metal", keys=("L",), rel=("dp",))
    x2 = L1 + Rb
    S.add("line2", M.tube((x2, 0, -Rb), (x2, 0, -Rb - L2), Ro, Ri, 64), "metal", keys=("L",), rel=("dp",))
    S.add("load", M.box(x2 - 2 * U, -2 * U, -Rb - L2 - 3 * U, x2 + 2 * U, 2 * U, -Rb - L2), "dark",
          explode=(0, 0, -2 * U))
    # bağlantı somunları (24° kesme halkalı rakor)
    nuts = [M.hex_prism((0, 0), 0.95 * U, -0.6 * U, 0.6 * U).rotated(M.rot_z(90)).moved((x, 0, 0)) for x in (0.6 * U,)]
    nuts.append(M.hex_prism((0, 0), 0.95 * U, -0.6 * U, 0.6 * U).rotated(M.rot_x(90)).moved((x2, 0, -Rb - L2 + 0.6 * U)))
    S.add("fittings", M.join(nuts), "dark")
    # akış okları ve hız
    rr = 0.06 * U + 0.3
    S.add("flow", M.arrow((0.25 * L1, 0, 0), (0.55 * L1, 0, 0), 0.18 * Ri + 0.3, 0.12 * L1), "light", keys=("v", "Q"))
    S.add("q_out", M.arrow((x2 + 2 * Ro, 0, -Rb - 0.3 * L2), (x2 + 2 * Ro, 0, -Rb - 0.8 * L2), rr, 1.2 * U), "dark",
          keys=("Q",), explode=(2 * U, 0, 0))
    S.text((x2 + 3 * Ro, 0.6 * U, -Rb - 0.55 * L2), S.lab("Q"), "Q", "q_out")
    # manometreler: pompa çıkışı (p) ve tüketici girişi (p − Δp)
    for name, (x, z), key in (("g1", (0.9 * L1, 0), "p"), ("g2", (x2, -Rb - 0.75 * L2), "dp")):
        gy = Ro + 2.6 * U
        gm = M.cylinder((x, Ro * 0.8, z), (x, gy - 0.8 * U, z), 0.25 * U, 16) \
            + M.cylinder((x, gy, z - 0.25 * U), (x, gy, z + 0.25 * U), 1.0 * U, 36)
        S.add(name, gm, "dark", keys=(key,), explode=(0, 1.5 * U, 0))
        S.add(name + "_face", M.cylinder((x, gy, z + 0.25 * U), (x, gy, z + 0.3 * U), 0.85 * U, 36), "light", keys=(key,),
              explode=(0, 1.5 * U, 0))
    S.text((0.9 * L1 + 1.4 * U, Ro + 3.6 * U, 0), f"p = {S.val('p')}", "p", "g1")
    S.text((x2 + 1.4 * U, Ro + 3.6 * U, -Rb - 0.75 * L2), S.lab("dp"), "dp", "g2")
    S.line([(-1 * U, 0, 0), (L1, 0, 0)], None, "center")
    S.dim((0.08 * L1, -Ri, 0), (0.08 * L1, Ri, 0), S.lab("di"), "di")
    S.dim((0, -Ro - 1.6 * U, 0), (L1, -Ro - 1.6 * U, 0), f"L = {S.val('L')}", "L")
    S.text((0.5 * L1, -Ro - 3.4 * U, 0), f"{S.val('name')} · P_k = {S.val('Pl')}", "Pl", None)
    S.anchor("Q", (x2 + 2 * Ro, 0, -Rb - 0.55 * L2), "q_out")
    S.anchor("p", (0.9 * L1, Ro + 2.6 * U, 0.3 * U), "g1")
    S.anchor("L", (0.3 * L1, -Ro - 1.6 * U, 0))
    S.anchor("di", (0.08 * L1, 0.4 * Ri, 0))
    S.anchor("dreq", (0.16 * L1, -0.7 * Ri, 0), "line1")
    S.anchor("v", (0.5 * L1, 0, 0), "flow")
    S.anchor("dp", (x2, Ro + 2.6 * U, -Rb - 0.75 * L2 + 0.3 * U), "g2")
    S.anchor("pperm", (0.7 * L1, -Ro * 0.7, -Ro * 0.7), "line1")
    S.anchor("Pl", (0.5 * L1, -Ro - 3.4 * U, 0))


# ================================================================ akümülatör
def accum(S):
    v, r = S.v, S.r
    Vs = r["Vs"] * 1e6                                     # mm³
    R = (Vs / (math.pi * (4 + 4 / 3))) ** (1 / 3)          # silindirik boy = 4R, iki yarım küre
    Hc = 4 * R
    t = max(0.08 * R, 4)
    S.view = (-30.0, 16.0)

    def cap_pts(rr, z0, sg, n=18):
        return [(rr * math.cos(q), z0 + sg * rr * math.sin(q)) for q in np.linspace(0, math.pi / 2, n)]

    outer = cap_pts(R + t, 0, -1)[::-1] + cap_pts(R + t, Hc, 1)
    inner = cap_pts(R, Hc, 1)[::-1] + cap_pts(R, 0, -1)
    shell = P.lathe(outer + inner + [outer[0]], 72, *CUT)
    S.add("shell", P.place(shell, (0, 0, 0), (0, 1, 0)), "metal", keys=("Vs",), rel=("p2",))
    # kese: gaz hacmi V₁ (p₁ hali); yağ altta
    f1 = r["V1"] / r["Vs"]
    ztot = Hc + 2 * R
    zl = -R + (1 - f1) * ztot                              # yağ seviyesi (kese alt ucu)
    rb = 0.94 * R

    def bladder(zbot):
        top = cap_pts(rb, Hc, 1)
        zb = max(zbot, -R * 0.6)
        if zb < Hc - rb * 0.2:
            body = [(rb, zb + 0.25 * rb), (rb * 0.6, zb), (0.0, zb)]
            return [(0.0, Hc + rb)] + top[::-1][1:] + body
        return [(0.0, Hc + rb), (rb * 0.5, Hc + rb * 0.9), (rb * 0.6, Hc), (0.0, Hc - 0.2 * rb)]

    bl = _lathe(bladder(zl), 64, *CUT)
    S.add("bladder", P.place(bl, (0, 0, 0), (0, 1, 0)), "light", keys=("p1", "V1"), rel=("p0",))
    if zl > -R * 0.9:
        oil_pr = [(0.0, -R * 0.98)] + [(x, z) for x, z in cap_pts(R * 0.98, 0, -1)[::-1][1:] if z <= zl] \
            + [(R * 0.98, min(zl, Hc)), (0.0, min(zl, Hc))]
        S.add("oil", P.place(_lathe(oil_pr, 64, *CUT), (0, 0, 0), (0, 1, 0)), "dark", keys=("dVs",), rel=("p2",))
    # gaz valfi (üst), yağ bağlantısı (alt)
    top = Hc + R + t
    gv = M.cylinder((0, top - 2, 0), (0, top + 0.25 * R, 0), 0.22 * R, 32) \
        + M.hex_prism((0, 0), 0.2 * R, top + 0.25 * R, top + 0.38 * R) \
        + M.cylinder((0, top + 0.38 * R, 0), (0, top + 0.55 * R, 0), 0.08 * R, 20)
    S.add("gasvalve", gv, "dark", keys=("p0",), explode=(0, 0.4 * R, 0))
    bot = -R - t
    ov = M.cylinder((0, bot + 2, 0), (0, bot - 0.35 * R, 0), 0.32 * R, 36) \
        + M.hex_prism((0, 0), 0.3 * R, bot - 0.55 * R, bot - 0.35 * R) \
        + M.cylinder((0, bot - 0.55 * R, 0), (0, bot - 0.8 * R, 0), 0.18 * R, 24)
    S.add("oilport", ov, "dark", keys=("p2",), explode=(0, -0.4 * R, 0))
    # p₂ halinde yağ seviyesi (kesik çizgi) ve ΔV
    f2 = r["V2"] / r["Vs"]
    z2 = -R + (1 - f2) * ztot
    rz = lambda z: R if 0 <= z <= Hc else math.sqrt(max(R * R - (z - (Hc if z > Hc else 0)) ** 2, 0))
    ring2 = [(rz(z2) * math.cos(q), z2, rz(z2) * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 73)]
    S.line(ring2, "V2", "dash")
    zl_c = min(max(zl, -R), Hc + R)
    xd = R + t + 0.35 * R
    S.dim((xd, zl_c, 0), (xd, z2, 0), "ΔV = " + S.val("dVs"), "dVs")
    for z in (zl_c, z2):
        S.line([(rz(z), z, 0), (xd + 0.1 * R, z, 0)], "dVs", "ext")
    S.text((0.6 * R, top + 0.5 * R, 0), S.lab("p0"), "p0", "gasvalve")
    S.text((0.7 * R, bot - 0.6 * R, 0), S.lab("p2"), "p2", "oilport")
    S.text((-R - t - 0.2 * R, Hc * 0.6, 0), f"V_std = {S.val('Vs')}", "Vs", None)
    S.text((xd, Hc + 0.3 * R, 0), f"W = {S.val('W')}", "W", None)
    S.line([(0, bot - 1.0 * R, 0), (0, top + 0.8 * R, 0)], None, "center")
    S.anchor("p0", (0, top + 0.3 * R, 0.2 * R), "gasvalve")
    S.anchor("p1", (-0.5 * rb, Hc * 0.75, 0.5 * rb), "bladder")
    S.anchor("p2", (0.2 * R, bot - 0.45 * R, 0.25 * R), "oilport")
    S.anchor("Vs", (-(R + t) * 0.7071, Hc * 0.4, (R + t) * 0.7071), "shell")
    S.anchor("V1", (0.0, Hc * 0.5, -rb), "bladder")
    S.anchor("V2", (-rz(z2) * 0.7071, z2, rz(z2) * 0.7071))
    S.anchor("dVs", (xd, (zl_c + z2) / 2, 0))
    S.anchor("W", (xd, Hc + 0.3 * R, 0))


PROD_SCENES = {"fillet_weld": fillet, "butt_weld": butt, "weld_group": group, "hyd_cylinder": hyd_cyl,
               "pneu_cylinder": pneu_cyl, "hyd_line": hyd_line, "accumulator": accum}
