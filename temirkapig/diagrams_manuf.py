"""İmalat (tornalama, frezeleme, delme, sac büküm, tolerans zinciri) ve makine dinamiği (tahrik seçimi, titreşim
yalıtımı) çizimleri. Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar);
grafikler diagrams_elem.chart / nice / linmap / logmap ile. Ölçüler okunsun diye çizimler ölçeksizdir (şematik)."""
import math

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import manuf as MF
from .calc.dynamics import transmissibility
from .diagrams_elem import chart, linmap, logmap, nice
from .calc.base import fmt

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _pol(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy - r * math.sin(a)


def _arc_pts(cx, cy, r, a0, a1, n=40):
    """Ekran yayı; açılar derece, matematik yönünde (y yukarı)."""
    return [_pol(cx, cy, r, a0 + (a1 - a0) * k / n) for k in range(n + 1)]


def _rot(ctx, cx, cy, r, a0, a1, key=None, kind="dim"):
    pts = _arc_pts(cx, cy, r, a0, a1, 30)
    ctx.poly(pts, key, kind)
    ctx.head(*pts[-3], *pts[-1], key, kind, 10)


def _poly_path(pts, closed=True):
    path = QPainterPath(QPointF(*pts[0]))
    for x, y in pts[1:]:
        path.lineTo(x, y)
    if closed:
        path.closeSubpath()
    return path


def _rows(ctx, x, y, rows, dy=22, size=9.5):
    for k, (key, s) in enumerate(rows):
        ctx.text(x, y + dy * k, s, key, "l", size)


def _zig(x, y0, y1, n=6, w=14):
    pts = [(x, y0), (x, y0 + 8)]
    h = (y1 - y0 - 16) / (2 * n)
    for k in range(2 * n):
        pts.append((x + (w if k % 2 == 0 else -w), y0 + 8 + h * (k + 0.5)))
    return pts + [(x, y1 - 8), (x, y1)]


# ================================================================ tornalama
def turning(ctx):
    v, r = ctx.v, ctx.r
    D, d2 = v["D"], r["d2"]
    yc, R = 215, 82
    R2 = min(R * d2 / D, R - 10)
    xA, xB, xc = 150, 640, 420
    # ayna ve ayaklar
    ctx.rect(70, yc - 125, 80, 250, None, "line", "bg2")
    for s in (-1, 1):
        ctx.rect(150, (yc - R - 26) if s < 0 else (yc + R), 24, 26, None, "line", "fill")
    ctx.text(110, yc - 140, _tr(ctx, "ayna", "chuck"), None, "c", 9)
    # iş parçası: işlenmemiş (ayna tarafı) + işlenmiş (sağ)
    ctx.path(_poly_path([(xA, yc - R), (xc, yc - R), (xc, yc - R2), (xB, yc - R2), (xB, yc + R2), (xc, yc + R2),
                         (xc, yc + R), (xA, yc + R)]), "D", "fill", "line")
    ctx.path(_poly_path([(xc, yc + R2), (xc, yc + R), (xB, yc + R), (xB, yc + R2)]), "ap", "bg", "faint",
             style=DASH)
    ctx.path(_poly_path([(xc, yc - R2), (xc, yc - R), (xB, yc - R), (xB, yc - R2)]), None, None, "faint", style=DASH)
    # gezer punta
    ctx.poly([(xB, yc - 14), (xB + 34, yc), (xB, yc + 14)], None, "line", True, fill="bg2")
    ctx.rect(xB + 34, yc - 22, 40, 44, None, "line", "bg2")
    if ctx.axes:
        ctx.line(50, yc, xB + 90, yc, kind="center")
    # kalem: κ_r ile kesici ağız, 80° eşkenar dörtgen kesici uç, sap
    kr = math.radians(v["kr"])
    P0 = (xc, yc + R2)
    e1 = (-math.cos(kr), math.sin(kr))
    e2 = (-math.cos(kr + math.radians(80)), math.sin(kr + math.radians(80)))
    s = 46
    P1 = (P0[0] + s * e1[0], P0[1] + s * e1[1])
    P3 = (P0[0] + s * e2[0], P0[1] + s * e2[1])
    P2 = (P1[0] + s * e2[0], P1[1] + s * e2[1])
    ctx.rect(xc + 8, yc + R2 + 26, 52, 150, None, "line", "bg2")
    ctx.poly([P0, P1, P2, P3], "re", "ink", True, fill="fill")
    ctx.circle(*((P0[0] + P2[0]) / 2, (P0[1] + P2[1]) / 2), 5, None, "line", "bg")
    ctx.text(xc + 72, yc + R2 + 150, _tr(ctx, "kalem", "tool"), None, "l", 9)
    # ilerleme
    ya = yc + R + 120
    ctx.arrow(xc - 20, ya, xc - 110, ya, "f", "ink", 12, 2)
    ctx.text(xc - 65, ya + 18, f"f = {ctx.val('f')}", "f", "c", 9.5)
    ctx.text(xc - 65, ya + 38, f"v_f = {ctx.val('vf')}", "f", "c", 9)
    # ölçüler
    xd = 230
    ctx.dim(xd, yc - R, xd, yc + R, "", "D")
    ctx.text(xd + 10, yc - 30, ctx.lab("D"), "D", "l", 9.5)
    yl = yc - R - 42
    xL = max(xA + 20, xB - (xB - xA) * 0.86)
    ctx.ext(xB, yc - R2 - 4, xB, yl - 6, "L")
    ctx.ext(xL, yc - R - 4, xL, yl - 6, "L")
    ctx.dim(xL, yl, xB, yl, ctx.lab("L"), "L")
    ctx.dim(xc + 96, yc + R2, xc + 96, yc + R, "", "ap")
    ctx.text(xc + 104, yc + R + 14, ctx.lab("ap"), "ap", "l", 9.5)

    # uç görünüş: döndürme, v_c, F_c, a_p
    cx, cy, Re = 800, 205, 95
    R2e = min(Re * d2 / D, Re - 10)
    ring = QPainterPath()
    ring.addEllipse(QPointF(cx, cy), Re, Re)
    ring.addEllipse(QPointF(cx, cy), R2e, R2e)
    ctx.path(ring, "ap", "bg", "faint", style=DASH)
    ctx.circle(cx, cy, R2e, "D", "line", "fill")
    if ctx.axes:
        ctx.line(cx - Re - 15, cy, cx + Re + 15, cy, kind="center")
        ctx.line(cx, cy - Re - 15, cx, cy + Re + 15, kind="center")
    tip = (cx + R2e, cy)
    ctx.poly([tip, (tip[0] + 26, cy - 16), (cx + Re + 75, cy - 16), (cx + Re + 75, cy + 14), (tip[0] + 26, cy + 14)],
             "re", "line", True, fill="bg2")
    _rot(ctx, cx, cy, Re + 22, 150, 40, "n")
    ctx.text(*_pol(cx, cy, Re + 42, 100), ctx.lab("n"), "n", "c", 9.5)
    xv = cx + Re + 12
    ctx.arrow(xv, cy - 85, xv, cy - 24, "vc", "ink", 11, 1.8)
    ctx.text(xv + 10, cy - 62, f"v_c = {ctx.val('vc')}", "vc", "l", 9.5)
    ctx.arrow(tip[0] + 44, cy + 20, tip[0] + 44, cy + 92, "Fc", "ink", 12, 2.2)
    ctx.text(tip[0] + 54, cy + 70, f"F_c = {ctx.val('Fc')}", "Fc", "l", 9.5)
    ctx.text(cx, cy + Re + 30, _tr(ctx, "uç görünüş", "end view"), None, "c", 9)

    # yüzey profili (abartılı)
    x0, x1, yb = 620, 960, 545
    fpx, Rpx = 92, 26
    rpx = fpx * fpx / (8 * Rpx)
    xs = [x0 + 30 + fpx * k for k in range(4)]
    prof = []
    for k in range(121):
        x = x0 + (x1 - x0) * k / 120
        xk = min(xs, key=lambda q: abs(q - x))
        dx = min(abs(x - xk), fpx / 2)
        prof.append((x, yb - (rpx - math.sqrt(max(rpx * rpx - dx * dx, 0)))))
    body = _poly_path(prof + [(x1, 600), (x0, 600)])
    ctx.path(body, "Rt", "fill", "line")
    ctx.hatch(body, None, 10)
    ccx, ccy = xs[-1], yb - rpx
    ctx.circle(ccx, ccy, rpx, "re", "ink", None)
    ctx.line(ccx, ccy, *_pol(ccx, ccy, rpx, 135), "re", "dim")
    ctx.text(ccx - rpx - 6, ccy - 0.75 * rpx, "r_ε", "re", "r", 9.5)
    ytop = yb - Rpx
    ctx.dim(xs[1], ytop - 26, xs[2], ytop - 26, "f", "f")
    ctx.ext(xs[1], yb - 4, xs[1], ytop - 32, "f")
    ctx.ext(xs[2], yb - 4, xs[2], ytop - 32, "f")
    xr = x0 + 6
    ctx.line(xr, ytop, xs[0] + fpx / 2 + 4, ytop, None, "faint", style=DOT)
    ctx.dim(xr, ytop, xr, yb, "", "Rt")
    ctx.text(x0 + 2, 470, f"R_t = {ctx.val('Rt')}   R_a = {ctx.val('Ra')}  ·  {ctx.val('N')}", "Rt", "l", 9.5)
    ctx.text(x0 + 2, 448, _tr(ctx, "teorik yüzey profili (abartılı)", "theoretical surface profile (exaggerated)"),
             None, "l", 9)

    _rows(ctx, 40, 452, [
        ("n", f"n = {ctx.val('n')}  ·  Q = {ctx.val('Q')}  ·  {_tr(ctx, 'önerilen', 'recommended')} v_c: {ctx.val('vrec')}"),
        ("Fc", f"h = {ctx.val('h')}  ·  k_c = {ctx.val('kc')}  ·  M_c = {ctx.val('Mc')}"),
        ("Pc", f"P_c = {ctx.val('Pc')}  ·  P_mot = {ctx.val('Pmot')}  ·  t_c = {ctx.val('tc')}"),
    ])
    ctx.part("D", xd, yc + 40, xd - 60, yc + R + 40)
    ctx.part("L", (xL + xB) / 2 - 80, yl, (xL + xB) / 2 - 110, yl - 30)
    ctx.part("ap", xc + 96, yc + R - 4, xc + 150, yc + R + 40)
    ctx.part("f", xc - 90, ya, xc - 150, ya - 30)
    ctx.part("n", *_pol(cx, cy, Re + 22, 130), *_pol(cx, cy, Re + 60, 150))
    ctx.part("vc", xv, cy - 40, xv + 40, cy - 110)
    ctx.part("Fc", tip[0] + 44, cy + 50, tip[0] + 100, cy + 40)
    ctx.part("re", P1[0], P1[1], P1[0] - 50, P1[1] + 30)
    ctx.part("Rt", xr, (ytop + yb) / 2, xr - 30, (ytop + yb) / 2 + 40)
    ctx.part("Pc", 40, 496, 22, 520)


# ================================================================ frezeleme
def milling(ctx):
    v, r = ctx.v, ctx.r
    D, ae = v["D"], v["ae"]
    z = max(1, round(v["z"]))
    Rp, xc, ys = 120, 360, 330
    yc = ys - Rp
    aep = max(12.0, 2 * Rp * ae / D)
    yt = ys - aep
    # iş parçası (üstten): işlenmiş (sol) / işlenmemiş (sağ) şerit
    left = _poly_path([(60, yt), (xc, yt), (xc, ys), (60, ys)])
    ctx.path(left, None, "bg2", "faint")
    ctx.hatch(left, None, 14)
    ctx.path(_poly_path([(xc, yt), (640, yt), (640, ys), (xc, ys)]), "ae", "fill", "line")
    ctx.text(70, ys + 16, _tr(ctx, "işlenmiş yüzey", "machined"), None, "l", 9)
    ctx.text(600, ys + 16, _tr(ctx, "iş parçası", "workpiece"), None, "r", 9)
    # takım: daire, dişler, kavrama yayı
    ctx.circle(xc, yc, Rp, "D", "line", None)
    ctx.circle(xc, yc, 0.32 * Rp, None, "line", "bg2")
    if ctx.axes:
        ctx.line(xc - Rp - 20, yc, xc + Rp + 20, yc, kind="center")
        ctx.line(xc, yc - Rp - 20, xc, ys + 20, kind="center")
    th_e = math.degrees(math.asin(max(-1.0, min(1.0, 2 * ae / D - 1))))
    for k in range(z):
        a = 90 + 360 * k / z
        ctx.poly([_pol(xc, yc, Rp + 2, a - 4), _pol(xc, yc, Rp + 2, a + 4), _pol(xc, yc, Rp - 14, a + 4),
                  _pol(xc, yc, Rp - 14, a - 4)], "z", "ink", True, fill="bg2")
    ctx.poly(_arc_pts(xc, yc, Rp, -90, th_e, 40), "phi", "ink")
    ctx.poly(_arc_pts(xc, yc, Rp + 3, -90, th_e, 40), "phi", "ink")
    for a in (-90, th_e):
        ctx.line(xc, yc, *_pol(xc, yc, Rp, a), "phi", "faint", style=DASH)
    am = (-90 + th_e) / 2
    ctx.poly(_arc_pts(xc, yc, 0.5 * Rp, -90, th_e, 20), "phi", "dim")
    ctx.text(*_pol(xc, yc, 0.5 * Rp + 18, am), "φ", "phi", "c", 10.5)
    _rot(ctx, xc, yc, Rp + 18, 150, 100, "n")
    ctx.text(*_pol(xc, yc, Rp + 30, 160), ctx.lab("n"), "n", "r", 9.5)
    ctx.arrow(xc + Rp + 30, yc - 40, xc + Rp + 120, yc - 40, "vf", "ink", 12, 2)
    ctx.text(xc + Rp + 75, yc - 58, f"v_f = {ctx.val('vf')}", "vf", "c", 9.5)
    ctx.dim(xc - Rp, yc - Rp - 24, xc + Rp, yc - Rp - 24, ctx.lab("D"), "D")
    ctx.dim(665, yt, 665, ys, "", "ae")
    ctx.text(673, (yt + ys) / 2, ctx.lab("ae"), "ae", "l", 9.5)
    ctx.text(xc + 0.5 * Rp, yc - 0.55 * Rp, f"z = {int(z)}", "z", "c", 9.5)

    # yan görünüş: takım gövdesi ve a_p
    sx, wy, Rs = 850, 280, 70
    app = max(12.0, min(60.0, 2 * Rs * v["ap"] / D))
    sy = wy - 12
    wp = _poly_path([(sx - Rs - 50, wy), (990, wy), (990, wy + 110), (sx - Rs - 50, wy + 110)])
    ctx.path(wp, None, "fill", "line")
    ctx.hatch(wp, None, 14)
    ctx.path(_poly_path([(sx + Rs + 4, wy - app), (990, wy - app), (990, wy), (sx + Rs + 4, wy)]), "ap", "bg2", "line")
    ctx.rect(sx - 28, 40, 56, 50, None, "line", "bg2")
    ctx.rect(sx - Rs, 90, 2 * Rs, sy - 90, "D", "line", "fill")
    for k in range(5):
        xx = sx - Rs + 10 + k * (2 * Rs - 20) / 4
        ctx.rect(xx - 6, sy, 12, 12, "z", "ink", "bg2")
    ctx.dim(975, wy - app, 975, wy, "", "ap")
    ctx.text(985, wy - app - 14, ctx.lab("ap"), "ap", "r", 9.5)
    ctx.text(sx, wy + 128, _tr(ctx, "yan görünüş", "side view"), None, "c", 9)

    # talaş kalınlığı h(θ)
    x0, y0, x1, y1 = 100, 575, 540, 420
    phi = math.radians(r["phi"])
    kr = math.sin(math.radians(v["kr"]))
    hmx = v["fz"] * kr * 1.2
    X, Y = linmap(0, 180, x0, x1), linmap(0, hmx, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, range(0, 181, 30), nice(0, hmx, 4), _tr(ctx, "kavrama açısı θ [°]", "angle θ [°]"),
          "h [mm]")
    ctx.poly([(X(t), Y(v["fz"] * kr * math.sin(math.radians(t)))) for t in range(0, 181, 3)], None, "faint", style=DASH)
    ctx.poly([(X(math.degrees(phi) * k / 40), Y(v["fz"] * kr * math.sin(phi * k / 40))) for k in range(41)], "hmax", "ink")
    ctx.line(X(0), Y(r["hm"]), X(r["phi"]), Y(r["hm"]), "hm", "dim", style=DASH)
    ctx.text(X(r["phi"]) + 6, Y(r["hm"]), f"h_m = {ctx.val('hm')}", "hm", "l", 9)
    _rows(ctx, 600, 470, [
        ("Q", f"Q = {ctx.val('Q')}  ·  z_c = {ctx.val('zc')}"),
        ("Pc", f"k_c = {ctx.val('kc')}  ·  P_c = {ctx.val('Pc')}"),
        ("Pc", f"M_c = {ctx.val('Mc')}  ·  P_mot = {ctx.val('Pmot')}"),
        ("tc", f"t_c = {ctx.val('tc')}  ·  v_c: {ctx.val('vrec')}"),
    ])
    ctx.part("D", xc + Rp * 0.6, yc - Rp - 24, xc + Rp * 0.6 + 30, yc - Rp - 56)
    ctx.part("z", *_pol(xc, yc, Rp - 6, 90 + 360 / z * (z // 2 if z > 1 else 0)),
             *_pol(xc, yc, Rp + 40, 90 + 360 / z * (z // 2 if z > 1 else 0)))
    ctx.part("n", *_pol(xc, yc, Rp + 18, 120), *_pol(xc, yc, Rp + 60, 135))
    ctx.part("vf", xc + Rp + 90, yc - 40, xc + Rp + 130, yc - 80)
    ctx.part("ae", 665, (yt + ys) / 2 + 20, 690, ys + 30)
    ctx.part("ap", 975, wy - app / 2, 950, wy + 60)
    ctx.part("phi", *_pol(xc, yc, Rp, am), *_pol(xc, yc, Rp + 50, am - 10))
    ctx.part("hm", X(r["phi"] * 0.3), Y(r["hm"]), X(r["phi"] * 0.3) - 20, Y(r["hm"]) - 40)
    ctx.part("Pc", 600, 492, 580, 515)
    ctx.part("tc", 600, 536, 580, 560)


# ================================================================ delme
def drilling(ctx):
    v, r = ctx.v, ctx.r
    cx, Dp = 330, 110
    hw = Dp / 2
    ytop, ybot, xl, xr = 230, 530, 140, 520
    sg = math.radians(v["sig"] / 2)
    la = hw / math.tan(sg)
    yb = min(ytop + 150, ybot - la - 30)
    block = _poly_path([(xl, ytop), (cx - hw, ytop), (cx - hw, yb), (cx, yb + la), (cx + hw, yb), (cx + hw, ytop),
                        (xr, ytop), (xr, ybot), (xl, ybot)])
    ctx.path(block, None, "fill", "line")
    ctx.hatch(block, None, 12)
    ctx.text(xr - 6, ybot + 16, _tr(ctx, "iş parçası (kesit)", "workpiece (section)"), None, "r", 9)
    # matkap: gövde, helis kanalları, uç konisi, sap
    drill = _poly_path([(cx - hw, 60), (cx + hw, 60), (cx + hw, yb), (cx, yb + la), (cx - hw, yb)])
    ctx.path(drill, "D", "bg2", "ink")
    p = ctx.p
    p.save()
    p.setClipPath(drill, Qt.ClipOperation.IntersectClip)
    for k in range(-2, 9):
        y0 = 60 + 42 * k
        ctx.poly([(cx - hw, y0), (cx + hw, y0 + 46)], None, "line")
        ctx.poly([(cx - hw, y0 + 14), (cx + hw, y0 + 60)], None, "faint")
    p.restore()
    ctx.line(cx - hw, yb, cx + hw, yb, None, "faint", style=DASH)
    ctx.rect(cx - 0.42 * hw, 20, 0.84 * hw, 40, None, "line", "bg2")
    if ctx.axes:
        ctx.line(cx, 10, cx, ybot + 20, kind="center")
    # uç açısı
    ext = 60
    for s in (-1, 1):
        ctx.line(cx, yb + la, cx + s * (hw + ext * math.sin(sg)), yb + la - (hw + ext * math.sin(sg)) / math.tan(sg),
                 "sig", "faint", style=DOT)
    rr = la + 34
    ctx.poly(_arc_pts(cx, yb + la, rr, 90 + math.degrees(sg), 90 - math.degrees(sg), 20), "sig", "dim")
    ctx.text(cx - hw - 14, yb - 22, f"σ = {ctx.val('sig')}", "sig", "r", 9.5)
    # ilerleme, itme, devir, moment
    ctx.arrow(cx - hw - 50, 80, cx - hw - 50, 170, "vf", "ink", 12, 2)
    ctx.text(cx - hw - 58, 110, f"f = {ctx.val('f') if 'f' in ctx.v else ''}", "vf", "r", 9.5)
    ctx.text(cx - hw - 58, 132, f"v_f = {ctx.val('vf')}", "vf", "r", 9.5)
    ctx.arrow(cx + hw + 50, 80, cx + hw + 50, 170, "Ff", "ink", 12, 2.4)
    ctx.text(cx + hw + 60, 120, f"F_f = {ctx.val('Ff')}", "Ff", "l", 9.5)
    for yy, key, lab in ((40, "n", ctx.lab("n")), (196, "Mc", f"M_c = {ctx.val('Mc')}")):
        pts = [(cx + (hw + 16) * math.cos(t), yy + 12 * math.sin(t)) for t in [math.radians(200 + 280 * k / 30)
                                                                                for k in range(31)]]
        ctx.poly(pts, key, "dim")
        ctx.head(*pts[-3], *pts[-1], key, "dim", 9)
    ctx.text(cx - hw - 26, 40, ctx.lab("n"), "n", "r", 9.5)
    ctx.text(cx - hw - 26, 200, f"M_c = {ctx.val('Mc')}", "Mc", "r", 9.5)
    # ölçüler
    xd = xr + 30
    ctx.ext(cx + hw + 4, ytop, xd + 6, ytop, "L")
    ctx.ext(cx + hw + 4, yb, xd + 6, yb, "L")
    ctx.ext(cx + 4, yb + la, xd + 6, yb + la, "la")
    ctx.dim(xd, ytop, xd, yb, "", "L")
    ctx.text(xd + 8, (ytop + yb) / 2, ctx.lab("L"), "L", "l", 9.5)
    ctx.dim(xd, yb, xd, yb + la, "", "la")
    ctx.text(xd + 8, yb + la / 2 + 6, ctx.lab("la"), "la", "l", 9)
    yd = ybot + 40
    ctx.ext(cx - hw, yb + 2, cx - hw, yd + 6, "D")
    ctx.ext(cx + hw, yb + 2, cx + hw, yd + 6, "D")
    ctx.dim(cx - hw, yd, cx + hw, yd, ctx.lab("D"), "D", side=1)

    # M_c – f grafiği (Kienzle)
    x0, y0, x1, y1 = 680, 330, 960, 80
    fmax = v["f"] * 2
    fs = [fmax * k / 40 for k in range(1, 41)]
    kc1 = r["kc"] / (r["hm"] ** -MF.MATS[MF._mat(v)[0]][2])
    mc = MF.MATS[MF._mat(v)[0]][2]
    Mf = lambda f: kc1 * (f / 2 * math.sin(sg)) ** (-mc) * v["D"] ** 2 * f / 8000
    Mmax = Mf(fmax) * 1.1
    X, Y = linmap(0, fmax, x0, x1), linmap(0, Mmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, fmax, 4), nice(0, Mmax, 4), "f [mm/dev]" if ctx.is_tr else "f [mm/rev]",
          "M_c [N·m]")
    ctx.poly([(X(f), Y(Mf(f))) for f in fs], None, "ink")
    ctx.line(X(v["f"]), y0, X(v["f"]), Y(r["Mc"]), "Mc", "faint", style=DOT)
    ctx.circle(X(v["f"]), Y(r["Mc"]), 4.5, "Mc", "ink", "ink")
    _rows(ctx, 640, 420, [
        ("n", f"n = {ctx.val('n')}  ·  Q = {ctx.val('Q')}"),
        ("Pc", f"h_m = {ctx.val('hm')}  ·  k_c = {ctx.val('kc')}"),
        ("Pc", f"P_c = {ctx.val('Pc')}  ·  P_mot = {ctx.val('Pmot')}"),
        ("tc", f"t_c = {ctx.val('tc')}  ·  L/D = {ctx.val('LD')}"),
        (None, f"{_tr(ctx, 'önerilen', 'recommended')} v_c: {ctx.val('vrec')}"),
    ])
    ctx.part("D", cx - hw / 2, yd, cx - hw - 30, yd + 30)
    ctx.part("sig", *_pol(cx, yb + la, rr, 90 + math.degrees(sg) * 0.6), cx - hw - 70, yb + 40)
    ctx.part("L", xd, (ytop + yb) / 2 - 30, xd + 60, ytop - 20)
    ctx.part("la", xd, yb + la / 2, xd + 50, yb + la + 30)
    ctx.part("n", cx + hw + 14, 44, cx + hw + 70, 30)
    ctx.part("vf", cx - hw - 50, 150, cx - hw - 100, 175)
    ctx.part("Ff", cx + hw + 50, 150, cx + hw + 100, 175)
    ctx.part("Mc", X(v["f"]), Y(r["Mc"]), X(v["f"]) - 40, Y(r["Mc"]) - 40)
    ctx.part("Pc", 640, 462, 620, 486)
    ctx.part("tc", 640, 486, 620, 510)


# ================================================================ sac büküm
def _bent(ri, t, beta, l1, l2, n=24):
    """L parça kesiti (matematik koordinatı, büküm merkezi orijinde): dış, iç ve r yarıçaplı yaylar."""
    phi2 = -math.pi / 2 + beta
    tg = (-math.sin(phi2), math.cos(phi2))

    def side(rho, l_a, l_b):
        pts = [(-l_a, -rho), (0, -rho)]
        pts += [(rho * math.cos(-math.pi / 2 + beta * k / n), rho * math.sin(-math.pi / 2 + beta * k / n))
                for k in range(1, n + 1)]
        e = pts[-1]
        return pts + [(e[0] + l_b * tg[0], e[1] + l_b * tg[1])]
    return side, tg


def sheet_bending(ctx):
    v, r = ctx.v, ctx.r
    t, ri, beta = v["t"], v["Ri"], math.radians(v["ang"])
    a, b = v["a"], v["b"]
    # ölçek: kanatlar ~ 300 px; büküm bölgesi okunsun diye kalınlık ve yarıçap birlikte büyütülür
    sc = 300 / max(a, b)
    k = max(1.0, 9 / (t * sc), min(36 / max(ri * sc, 1e-9), 26 / (t * sc)))
    tv, rv = t * sc * k, ri * sc * k
    ossb = (rv + tv) * math.tan(beta / 2)
    l1, l2 = max(a * sc - ossb, 10), max(b * sc - ossb, 10)
    side, tg = _bent(rv, tv, beta, l1, l2)
    outer, inner = side(rv + tv, l1, l2), side(rv, l1, l2)
    neut = side(rv + r["K"] * tv, l1, l2)
    O = (ossb, -(rv + tv))                                     # dış kalıp çizgilerinin kesişimi
    allp = outer + inner + [O]
    xs, ys = [q[0] for q in allp], [q[1] for q in allp]
    ox = 60 + (400 - (max(xs) - min(xs))) / 2 - min(xs)
    oy = 120 + (330 - (max(ys) - min(ys))) / 2 + max(ys)
    S = lambda q: (ox + q[0], oy - q[1])
    part = _poly_path([S(q) for q in outer] + [S(q) for q in inner[::-1]])
    ctx.path(part, "t", "fill", "ink")
    ctx.poly([S(q) for q in neut], "K", "dim", style=DASH)
    nb = len(neut)
    ctx.poly([S(q) for q in neut[1:nb - 1]], "BA", "ink" if ctx.on("BA") else "dim")
    # dış kalıp çizgileri ve ölçüler
    e2 = outer[-1]
    ctx.line(*S(outer[1]), *S(O), None, "faint", style=DOT)
    ctx.line(*S(O), *S((e2[0] - l2 * tg[0], e2[1] - l2 * tg[1])), None, "faint", style=DOT)
    ctx.line(*S(O), *S((O[0] + 70, O[1])), "ang", "faint", style=DOT)
    ya = oy + rv + tv + 34
    ctx.ext(*S(outer[0]), S(outer[0])[0], ya + 6, "a")
    ctx.ext(*S(O), S(O)[0], ya + 6, "a")
    ctx.dim(S(outer[0])[0], ya, S(O)[0], ya, ctx.lab("a"), "a", side=1)
    nx, ny = tg[1], -tg[0]                                      # kanat 2'ye dik, dışa doğru
    off = 34
    pA = (O[0] + nx * off, O[1] + ny * off)
    pB = (e2[0] + nx * off, e2[1] + ny * off)
    ctx.ext(*S(O), *S((O[0] + nx * (off + 6), O[1] + ny * (off + 6))), "b")
    ctx.ext(*S(e2), *S((e2[0] + nx * (off + 6), e2[1] + ny * (off + 6))), "b")
    ctx.dim(*S(pA), *S(pB), ctx.lab("b"), "b", side=1, gap=18)
    # r_i, t, β
    am = -math.pi / 2 + beta / 2
    ctx.line(*S((0, 0)), *S((rv * math.cos(am), rv * math.sin(am))), "Ri", "dim")
    ctx.circle(*S((0, 0)), 2.5, "Ri", "dim", "dim")
    ctx.text(*S((-16, 14)), f"r_i = {ctx.val('Ri')}", "Ri", "r", 9.5)
    xt = S(outer[0])[0] + 0.5 * l1
    ctx.dim(xt, S((0, -rv))[1], xt, S((0, -rv - tv))[1], "", "t")
    ctx.text(xt + 8, S((0, -rv))[1] - 14, f"t = {ctx.val('t')}", "t", "l", 9.5)
    ctx.text(S(outer[0])[0] + 0.15 * l1, S((0, -rv))[1] - 14, f"K = {ctx.val('K')}", "K", "l", 9)
    rb = 52
    pO = S(O)
    a_end = math.degrees(math.atan2(tg[1], tg[0]))
    ctx.poly(_arc_pts(pO[0], pO[1], rb, 0, a_end, 24), "ang", "dim")
    ctx.text(*_pol(pO[0], pO[1], rb + 14, a_end / 2), f"β = {ctx.val('ang')}", "ang", "l", 9.5)
    ctx.text(60, 90, _tr(ctx, "parça kesiti (ölçeksiz)", "part section (not to scale)"), None, "l", 9)
    # açınım
    yf, hf = 560, 22
    L = r["Lf"]
    fx0 = 60
    fsc = 400 / L
    xb0 = fx0 + (a - r["OSSB"]) * fsc
    xb1 = xb0 + r["BA"] * fsc
    ctx.rect(fx0, yf - hf, 400, hf, "Lf", "line", "fill")
    ctx.rect(xb0, yf - hf, max(xb1 - xb0, 3), hf, "BA", "faint", "bg2")
    ctx.line((xb0 + xb1) / 2, yf - hf - 6, (xb0 + xb1) / 2, yf + 6, None, "center")
    ctx.dim(fx0, yf + 18, fx0 + 400, yf + 18, f"L_a = {ctx.val('Lf')}", "Lf", side=1)
    ctx.text(fx0, yf - hf - 14, f"{_tr(ctx, 'açınım', 'flat pattern')}  ·  BA = {ctx.val('BA')}  ·  BD = {ctx.val('BD')}",
             "BA", "l", 9)

    # hava bükümü düzeneği
    dcx, dys, Vp = 760, 400, 170
    gd = Vp / 2
    die = _poly_path([(dcx - 180, dys), (dcx - Vp / 2, dys), (dcx, dys + gd), (dcx + Vp / 2, dys), (dcx + 180, dys),
                      (dcx + 180, dys + 130), (dcx - 180, dys + 130)])
    ctx.path(die, "V", "bg2", "line")
    ctx.hatch(die, None, 16)
    half = math.radians(min(v["ang"], 170) / 2)
    slope = math.tan(math.radians(90) - half) if v["ang"] < 179 else 0
    depth = min(Vp / 2 * slope, gd * 0.92)
    tip = (dcx, dys + depth)
    ang_side = math.atan2(depth, Vp / 2)
    ux, uy = math.cos(ang_side), -math.sin(ang_side)
    fl = 150
    tvs = 8
    lpts = [(tip[0] - fl * ux, tip[1] + fl * uy), tip, (tip[0] + fl * ux, tip[1] + fl * uy)]
    sheet = _poly_path([(lpts[0][0], lpts[0][1] - tvs), (tip[0], tip[1] - tvs / math.cos(ang_side)),
                        (lpts[2][0], lpts[2][1] - tvs), lpts[2], tip, lpts[0]])
    ctx.path(sheet, "t", "fill", "ink")
    d = math.radians(min(r["dang"] * 3, 20)) / 2                # geri esneme (abartılı)
    for s in (-1, 1):
        a2 = ang_side - d
        ctx.line(*tip, tip[0] + s * fl * math.cos(a2), tip[1] - fl * math.sin(a2), "dang", "faint", style=DASH)
    # zımba
    pt = tip[1] - tvs / math.cos(ang_side)
    ctx.poly([(dcx, pt), (dcx - 40, pt - 70), (dcx - 40, 150), (dcx + 40, 150), (dcx + 40, pt - 70)], None, "line", True,
             fill="bg2")
    ctx.arrow(dcx, 70, dcx, 145, "F", "ink", 13, 2.6)
    ctx.text(dcx + 14, 92, f"F = {ctx.val('F')} ({ctx.val('Fton')})", "F", "l", 9.5)
    ctx.text(dcx - 46, 170, _tr(ctx, "zımba", "punch"), None, "r", 9)
    ctx.text(dcx + 176, dys + 145, _tr(ctx, "V kalıp", "V-die"), None, "r", 9)
    yv = dys + 160
    ctx.ext(dcx - Vp / 2, dys + 4, dcx - Vp / 2, yv + 6, "V")
    ctx.ext(dcx + Vp / 2, dys + 4, dcx + Vp / 2, yv + 6, "V")
    ctx.dim(dcx - Vp / 2, yv, dcx + Vp / 2, yv, ctx.lab("V"), "V", side=1)
    # en küçük kanat boyu: uçtan b_min mesafesinde işaret
    bm = 0.7 * Vp
    q1 = (tip[0] + bm * ux, tip[1] + bm * uy)
    nn = (uy, -ux)                                              # sacın üst (zımba) tarafına dik
    ctx.line(*tip, *q1, "bmin", "ink" if ctx.on("bmin") else "line")
    ctx.line(q1[0] - nn[0] * 6, q1[1] - nn[1] * 6, q1[0] + nn[0] * 22, q1[1] + nn[1] * 22, "bmin", "dim")
    ctx.text(q1[0] + nn[0] * 30 + 10, q1[1] + nn[1] * 30 - 6, f"b_min = {ctx.val('bmin')}", "bmin", "l", 9.5)
    ctx.text(dcx + 22, tip[1] + 34, f"r_h ≈ {ctx.val('ri_air')}", "V", "l", 9)
    _rows(ctx, 520, 40, [("dang", f"K_s = {ctx.val('Ks')}  ·  Δβ = {ctx.val('dang')}  ·  β_b = {ctx.val('aover')}")])
    ctx.text(dcx + 14, 114, f"F/L = {ctx.val('Fm')}", "F", "l", 9)

    ctx.part("t", xt, S((0, -rv - tv / 2))[1], xt + 30, S((0, -rv))[1] - 50)
    ctx.part("Ri", *S((rv * 0.6 * math.cos(am), rv * 0.6 * math.sin(am))), *S((-70, 50)))
    ctx.part("ang", *_pol(pO[0], pO[1], rb, a_end * 0.25), *_pol(pO[0], pO[1], rb + 50, -10))
    ctx.part("a", S(outer[0])[0] + 30, ya, S(outer[0])[0] + 10, ya + 34)
    mid2 = ((pA[0] + pB[0]) / 2, (pA[1] + pB[1]) / 2)
    ctx.part("b", *S(((pA[0] * 0.25 + pB[0] * 0.75), (pA[1] * 0.25 + pB[1] * 0.75))),
             *S((pB[0] + nx * 50, pB[1] + ny * 50)))
    ctx.part("K", *S((-l1 * 0.75, -rv - tv * r["K"])), S((-l1 * 0.75, 0))[0] - 30, S((0, -rv))[1] - 50)
    mq = neut[nb // 2]
    rq = math.hypot(*mq) + 70
    ctx.part("BA", *S(mq), *S((rq * math.cos(am) - 20, rq * math.sin(am))))
    ctx.part("Lf", fx0 + 300, yf + 18, fx0 + 330, yf + 48)
    ctx.part("V", dcx - Vp / 4, yv, dcx - Vp / 4 - 30, yv + 30)
    ctx.part("F", dcx, 110, dcx - 50, 90)
    ctx.part("bmin", q1[0] + nn[0] * 14, q1[1] + nn[1] * 14, q1[0] + nn[0] * 60, q1[1] + nn[1] * 60 - 30)
    ctx.part("dang", tip[0] - fl * 0.8 * math.cos(ang_side - d), tip[1] - fl * 0.8 * math.sin(ang_side - d),
             dcx - 200, dys - 110)


# ================================================================ tolerans zinciri
def tolerance_stack(ctx):
    v, r = ctx.v, ctx.r
    rs = MF.rings(v)
    inc = [q for q in rs if q[1] > 0]
    dec = [q for q in rs if q[1] < 0]
    A, X1 = 120, 760
    S_inc = sum(q[2] for q in inc) or 1
    S_dec = sum(q[2] for q in dec)
    k = (X1 - A) / max(S_inc, S_dec, 1e-9)
    end_inc = A + S_inc * k
    gap = max(abs(r["L0"]) * k, 46)
    end_dec = end_inc - gap if r["L0"] >= 0 else end_inc + gap
    if end_dec > X1 + 120:
        end_dec = X1 + 120
    kd = (end_dec - A) / S_dec if S_dec > 0 else 0
    yi, yd, y0 = 120, 250, 185
    ctx.text(40, yi, _tr(ctx, "artıran", "increasing"), None, "l", 9)
    ctx.text(40, yd, _tr(ctx, "azaltan", "decreasing"), None, "l", 9)
    anchors = {}
    x = A
    for i, s, L, es, ei in inc:
        x2 = x + L * k
        ctx.ext(x, yi - 16, x, yi + 16, f"L{i}")
        ctx.ext(x2, yi - 16, x2, y0 + 16, f"L{i}")
        ctx.dim(x, yi, x2, yi, f"L_{i} = {_f(ctx, L)} {_dev(ctx, es, ei)}", f"L{i}")
        anchors[f"L{i}"] = ((x + x2) / 2 + 30, yi, (x + x2) / 2 + 60, yi + 36)
        x = x2
    x = A
    for i, s, L, es, ei in dec:
        x2 = x + L * kd
        ctx.ext(x, yd - 16, x, yd + 16, f"L{i}")
        ctx.ext(x2, y0 - 16, x2, yd + 16, f"L{i}")
        ctx.dim(x, yd, x2, yd, f"L_{i} = {_f(ctx, L)} {_dev(ctx, es, ei)}", f"L{i}", side=1)
        anchors[f"L{i}"] = ((x + x2) / 2 + 30, yd, (x + x2) / 2 + 60, yd - 36)
        x = x2
    ctx.ext(A, yi - 16, A, yd + 16)
    xa, xb = sorted((end_inc, end_dec))
    ctx.rect(xa, y0 - 10, xb - xa, 20, "L0", "ink", "hl_fill" if ctx.on("L0") else "bg2")
    ctx.dim(xa, y0, xb, y0, "", "L0")
    ctx.text(xb + 10, y0 - 9, f"L_0 = {ctx.val('L0')}  ({_f(ctx, r['EI'])} … +{_f(ctx, r['ES'])})", "L0", "l", 9.5,
             "ink", True)
    ctx.text(xb + 10, y0 + 11, _tr(ctx, "kapanış halkası", "closing link"), None, "l", 9)
    ctx.text(A, 300, _tr(ctx, "boyut zinciri (ölçeksiz)", "dimension chain (not to scale)"), None, "l", 9)

    # halka tablosu
    tx, ty, rh = 40, 360, 26
    cols = [(tx, "#"), (tx + 40, _tr(ctx, "yön", "dir.")), (tx + 110, "L [mm]"), (tx + 190, "es"), (tx + 250, "ei"),
            (tx + 310, "T"), (tx + 370, _tr(ctx, "pay", "share"))]
    for cx_, h in cols:
        ctx.text(cx_, ty, h, None, "l", 9, "faint")
    ctx.line(tx, ty + 12, tx + 430, ty + 12, None, "faint")
    s2 = sum((q[3] - q[4]) ** 2 for q in rs) or 1
    act = {q[0]: q for q in rs}
    for i in range(1, MF.NMAX_RING + 1):
        yy = ty + rh * i
        key = f"L{i}"
        if i in act:
            _i, s, L, es, ei = act[i]
            T = es - ei
            vals = [str(i), "+" if s > 0 else "−", _f(ctx, L), _f(ctx, es), _f(ctx, ei), _f(ctx, T),
                    f"%{_f(ctx, 100 * T * T / s2, 3)}" if ctx.is_tr else f"{_f(ctx, 100 * T * T / s2, 3)} %"]
            for (cx_, _h), s_ in zip(cols, vals):
                ctx.text(cx_, yy, s_, key, "l", 9.5, "ink" if cx_ == tx else "dim")
            bw = 50 * T * T / s2
            ctx.rect(tx + 420, yy - 6, max(bw, 1), 12, key, "faint", "bg2")
        else:
            ctx.text(tx, yy, str(i), key, "l", 9.5, "faint")
            ctx.text(tx + 40, yy, _tr(ctx, "kullanılmıyor", "not used"), key, "l", 9, "faint")
            anchors[key] = (tx + 20, yy, tx - 14, yy + 10)
        if key not in anchors:
            anchors[key] = (tx + 20, yy, tx - 14, yy + 10)

    # dağılım
    x0, y0c, x1, y1 = 560, 560, 960, 360
    mu, sg = r["mu"], max(r["Trss"] / 6, 1e-9)
    lo = min(r["Lmin"], v["Gmin"], mu - 3.5 * sg)
    hi = max(r["Lmax"], v["Gmax"], mu + 3.5 * sg)
    pad = (hi - lo) * 0.06
    X = linmap(lo - pad, hi + pad, x0, x1)
    pk = 1 / (sg * math.sqrt(2 * math.pi))
    Y = linmap(0, pk * 1.25, y0c, y1)
    chart(ctx, x0, y0c, x1, y1, X, Y, nice(lo - pad, hi + pad, 5), [], "L_0 [mm]", "")
    ctx.rect(X(v["Gmin"]), y1, X(v["Gmax"]) - X(v["Gmin"]), y0c - y1, "rej", "faint", "bg2")
    ctx.text((X(v["Gmin"]) + X(v["Gmax"])) / 2, y1 + 12, _tr(ctx, "kapanış şartı", "requirement"), "rej", "c", 8.5)
    pts = []
    for j in range(121):
        xx = lo - pad + (hi - lo + 2 * pad) * j / 120
        pts.append((X(xx), Y(pk * math.exp(-0.5 * ((xx - mu) / sg) ** 2))))
    ctx.poly(pts, "Trss", "ink")
    for xx, key in ((r["Lmin"], "Twc"), (r["Lmax"], "Twc")):
        ctx.line(X(xx), y0c, X(xx), y1 + 24, key, "line", style=DASH)
    for xx in (r["Lmin_s"], r["Lmax_s"]):
        ctx.line(X(xx), y0c, X(xx), Y(pk * math.exp(-0.5 * ((xx - mu) / sg) ** 2)), "Trss", "dim", style=DOT)
    ctx.dim(X(r["Lmin"]), y1 + 30, X(r["Lmax"]), y1 + 30, "", "Twc")
    ctx.text(X(r["Lmin"]) - 6, y1 + 30, f"T_0 = {ctx.val('Twc')}", "Twc", "r", 9)
    ctx.text(X(mu) - 12, Y(pk) + 4, f"T_RSS = {ctx.val('Trss')}", "Trss", "r", 9)
    ctx.text(x0, y0c + 58, f"{_tr(ctx, 'ıskarta', 'rejects')} ≈ {ctx.val('rej')}  ·  {ctx.val('verdict')}", "rej", "l", 9.5)

    for key, q in anchors.items():
        ctx.part(key, *q)
    ctx.part("L0", (xa + xb) / 2, y0 + 10, (xa + xb) / 2 - 30, y0 + 40)
    ctx.part("Twc", X(r["Lmin"]), y1 + 60, X(r["Lmin"]) - 30, y1 + 40)
    ctx.part("Trss", X(mu - 1.2 * sg), Y(pk * math.exp(-0.72)), X(mu - 1.2 * sg) - 40, Y(pk * math.exp(-0.72)) - 30)
    ctx.part("rej", X(v["Gmax"]) - 6, y0c - 20, X(v["Gmax"]) + 24, y0c - 50)


def _dev(ctx, es, ei):
    sgn = lambda x: ("+" if x > 0 else "") + _f(ctx, x) if x != 0 else "0"
    if abs(es + ei) < 1e-12 and es > 0:
        return f"±{_f(ctx, es)}"
    return f"{sgn(es)}/{sgn(ei)}"


# ================================================================ tahrik ve motor seçimi
def drive_sizing(ctx):
    v, r = ctx.v, ctx.r
    app = round(v["app"])
    yc = 210
    # motor
    ctx.rect(50, yc - 42, 120, 84, "PN", "line", "fill")
    for k in range(6):
        ctx.line(62 + 18 * k, yc - 42, 62 + 18 * k, yc + 42, "PN", "faint")
    ctx.rect(40, yc - 34, 10, 68, None, "line", "bg2")
    ctx.rect(90, yc - 60, 40, 18, None, "line", "bg2")
    ctx.rect(60, yc + 42, 100, 10, None, "line", "bg2")
    ctx.text(110, yc + 70, "M", "PN", "c", 12, "ink", True)
    ctx.line(170, yc, 200, yc, "Jred", "ink", w=4)
    ctx.rect(196, yc - 14, 10, 28, None, "line", "bg2")
    # redüktör
    ctx.rect(210, yc - 60, 100, 120, "i", "line", "bg2")
    ctx.circle(240, yc - 20, 18, "i", "faint", None)
    ctx.circle(275, yc + 15, 28, "i", "faint", None)
    ctx.text(260, yc + 80, f"i = {ctx.val('i')}", "i", "c", 9.5)
    ctx.line(310, yc + 15, 350, yc + 15, "M2", "ink", w=4)
    ctx.text(330, yc + 48, f"M_2 = {ctx.val('M2')}", "M2", "c", 9)
    dc = (380, yc + 15)
    if app == 1:
        Rd = 30
        alpha = math.radians(max(-20, min(20, v.get("alpha", 0))))
        idl = (dc[0] + 205 * math.cos(alpha), dc[1] - 205 * math.sin(alpha))
        ux, uy = math.cos(alpha), -math.sin(alpha)
        nx, ny = uy, -ux
        for s in (1, -1):
            ctx.line(dc[0] + s * nx * Rd, dc[1] + s * ny * Rd, idl[0] + s * nx * Rd, idl[1] + s * ny * Rd, None, "ink", w=2)
        ctx.circle(*dc, Rd, "ML", "line", "bg2")
        ctx.circle(*idl, Rd, None, "line", "bg2")
        bx = dc[0] + 70 * ux + nx * Rd
        by = dc[1] + 100 * uy + ny * Rd
        box = [(bx, by), (bx + 70 * ux, by + 70 * uy), (bx + 70 * ux + 50 * nx, by + 70 * uy + 50 * ny),
               (bx + 50 * nx, by + 50 * ny)]
        ctx.poly(box, "m", "line", True, fill="fill")
        cm = (bx + 35 * ux + 25 * nx, by + 35 * uy + 25 * ny)
        ctx.text(*cm, "m", "m", "c", 11, "ink")
        ctx.arrow(bx + 10 * ux + 70 * nx, by + 10 * uy + 70 * ny, bx + 90 * ux + 70 * nx, by + 90 * uy + 70 * ny, "nL", "ink", 11)
        ctx.text(bx + 50 * ux + 86 * nx, by + 50 * uy + 86 * ny, f"v = {_f(ctx, v['v'])} m/s", "nL", "c", 9)
        mpt = (cm[0], cm[1])
    elif app == 2:
        Rd = 34
        ctx.circle(*dc, Rd, "ML", "line", "bg2")
        ctx.line(dc[0] + Rd, dc[1], dc[0] + Rd, dc[1] + 150, None, "ink", w=2)
        hy = dc[1] + 150
        ctx.poly([(dc[0] + Rd, hy), (dc[0] + Rd - 10, hy + 14), (dc[0] + Rd, hy + 24)], None, "ink")
        ctx.rect(dc[0] + Rd - 40, hy + 24, 80, 60, "m", "line", "fill")
        ctx.text(dc[0] + Rd, hy + 54, "m", "m", "c", 11, "ink")
        ctx.arrow(dc[0] + Rd + 60, hy + 70, dc[0] + Rd + 60, hy, "nL", "ink", 11)
        ctx.text(dc[0] + Rd + 70, hy + 36, f"v = {_f(ctx, v['v'])} m/s", "nL", "l", 9)
        mpt = (dc[0] + Rd, hy + 54)
    else:
        Rd = 24
        ctx.circle(*dc, Rd, "ML", "line", "bg2")
        tcx, tcy = 540, yc - 40
        ctx.line(dc[0], dc[1], tcx, dc[1], None, "line", w=3)
        ctx.line(tcx, dc[1], tcx, tcy + 20, None, "line", w=3)
        top = QPainterPath()
        top.addEllipse(QPointF(tcx, tcy), 150, 42)
        ctx.path(_poly_path([(tcx - 150, tcy), (tcx - 150, tcy + 22), (tcx + 150, tcy + 22), (tcx + 150, tcy)]), "m", "bg2",
                 "line")
        bot = QPainterPath()
        bot.addEllipse(QPointF(tcx, tcy + 22), 150, 42)
        ctx.path(bot, "m", "bg2", "line")
        ctx.path(top, "m", "fill", "line")
        ctx.text(tcx, tcy, "m", "m", "c", 11, "ink")
        pts = [(tcx + 165 * math.cos(t), tcy - 4 + 50 * math.sin(t)) for t in [math.radians(20 + 120 * k / 30)
                                                                           for k in range(31)]]
        ctx.poly(pts, "nL", "dim")
        ctx.head(*pts[-3], *pts[-1], "nL", "dim", 10)
        ctx.text(tcx + 150, tcy + 70, f"n_t = {_f(ctx, v['nt'])} 1/dk" if ctx.is_tr else f"n_t = {_f(ctx, v['nt'])} rpm",
                 "nL", "c", 9)
        mpt = (tcx - 40, tcy)
    _rot(ctx, dc[0], dc[1], Rd + 14, 120, 30, "nL")
    ctx.text(dc[0] - 4, dc[1] - Rd - 34, f"M_L = {ctx.val('ML')}", "ML", "c", 9)
    ctx.text(110, yc - 80, f"{ctx.val('mot')}", "PN", "c", 9.5, "ink", True)

    # n(t), M(t)
    ta = v["ta"]
    T = 5 * ta
    nm, Mst, Mreq, MN = r["nm"], r["Mst"], r["Mreq"], r["MN"]
    x0, x1 = 660, 960
    X = linmap(0, T, x0, x1)
    y0, y1 = 250, 70
    Yn = linmap(0, nm * 1.2, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Yn, nice(0, T, 5), nice(0, nm * 1.2, 4), "t [s]", "n_mot [1/dk]" if ctx.is_tr else "n_mot [rpm]")
    ctx.poly([(X(0), Yn(0)), (X(ta), Yn(nm)), (X(4 * ta), Yn(nm)), (X(5 * ta), Yn(0))], "nL", "ink")
    ctx.dim(X(0), Yn(0) - 22, X(ta), Yn(0) - 22, "", "ta")
    ctx.ext(X(ta), Yn(nm), X(ta), Yn(0) - 16, "ta")
    ctx.text(X(ta) + 6, Yn(0) - 22, f"t_a = {ctx.val('ta')}", "ta", "l", 9)
    y0, y1 = 540, 330
    Mtop = max(Mreq, v["kM"] * MN) * 1.15
    Mbot = min(0.0, Mst - (Mreq - Mst)) * 1.15
    Ym = linmap(Mbot, Mtop, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Ym, nice(0, T, 5), nice(Mbot, Mtop, 5), "t [s]", "M_mot [N·m]")
    ctx.line(x0, Ym(0), x1, Ym(0), None, "dim")
    Mdec = Mst - (Mreq - Mst)
    ctx.poly([(X(0), Ym(Mreq)), (X(ta), Ym(Mreq)), (X(ta), Ym(Mst)), (X(4 * ta), Ym(Mst)), (X(4 * ta), Ym(Mdec)),
              (X(5 * ta), Ym(Mdec)), (X(5 * ta), Ym(0))], "Ma", "ink")
    ctx.line(x0, Ym(MN), x1, Ym(MN), "PN", "faint", style=DASH)
    ctx.text(x1 - 4, Ym(MN) - 9, f"M_N = {ctx.val('MN')}", "PN", "r", 8.5)
    ctx.line(x0, Ym(v["kM"] * MN), x1, Ym(v["kM"] * MN), "PN", "faint", style=DOT)
    ctx.text(x1 - 4, Ym(v["kM"] * MN) - 9, f"{_f(ctx, v['kM'], 3)}·M_N", "PN", "r", 8.5)
    ctx.text(X(ta) + 6, Ym(Mreq) - 4, "M_H", "Ma", "l", 9)
    ctx.text(X(2.5 * ta), Ym(Mst) - 10, "M_st", None, "c", 9)

    _rows(ctx, 40, 410, [
        ("ML", f"F = {ctx.val('F')}  ·  M_L = {ctx.val('ML')}  ·  P_L = {ctx.val('PL')}"),
        ("i", f"n_L = {ctx.val('nL')}  ·  i = {ctx.val('i')}  ·  P_st = {ctx.val('Pst')}"),
        ("Jred", f"J_L' = {ctx.val('Jred')}  ·  J_mot = {ctx.val('Jm')}  ·  λ_J = {ctx.val('lam')}"),
        ("Ma", f"M_a = {ctx.val('Ma')}  ·  M_H = {ctx.val('Mreq')}  ·  P_H = {ctx.val('Preq')}"),
        ("PN", f"P_N = {ctx.val('PN')}  ·  {_tr(ctx, 'yük', 'load')} {ctx.val('load')}  ·  M_H/M_N = {ctx.val('kreq')}"),
        ("M2", f"M_2 = {ctx.val('M2')}  ·  M_2·f_B = {ctx.val('M2B')}"),
    ])
    ctx.part("m", *mpt, mpt[0] + 50, mpt[1] - 60 if app != 2 else mpt[1] + 10)
    ctx.part("nL", *_pol(dc[0], dc[1], Rd + 14, 75), *_pol(dc[0], dc[1], Rd + 60, 60))
    ctx.part("ML", dc[0] - Rd * 0.7, dc[1] + Rd * 0.7, dc[0] - 60, dc[1] + 70)
    ctx.part("i", 210, yc + 40, 190, yc + 90)
    ctx.part("PN", 80, yc - 20, 40, yc - 110)
    ctx.part("Jred", 185, yc, 185, yc - 70)
    ctx.part("Ma", X(ta * 0.5), Ym(Mreq), X(ta * 0.5) - 10, Ym(Mreq) - 36)
    ctx.part("ta", X(ta * 0.3), Yn(0) - 22, X(ta * 0.3) - 10, Yn(0) - 60)
    ctx.part("M2", 325, yc + 15, 300, yc + 90)


# ================================================================ titreşim yalıtımı
def vib_isolation(ctx):
    v, r = ctx.v, ctx.r
    yf, yb0, yb1 = 470, 380, 400
    fl = _poly_path([(50, yf), (460, yf), (460, yf + 22), (50, yf + 22)])
    ctx.line(50, yf, 460, yf, None, "line")
    ctx.hatch(fl, None, 10)
    # taban ve makine
    ctx.rect(80, yb0, 350, yb1 - yb0, "m", "line", "bg2")
    ctx.rect(110, 230, 160, 150, "m", "line", "fill")
    ctx.rect(290, 270, 120, 110, "m", "line", "fill")
    for k in range(7):
        ctx.line(122 + 22 * k, 230, 122 + 22 * k, 380, "m", "faint")
    ctx.line(270, 300, 290, 300, None, "ink", w=4)
    ctx.text(350, 322, "m", "m", "c", 13, "ink")
    rc = (190, 305)
    ctx.circle(*rc, 30, "n", "line", "bg")
    ctx.circle(rc[0] + 18, rc[1] - 10, 5, "n", "ink", "ink")
    _rot(ctx, rc[0], rc[1], 44, 160, 30, "n")
    ctx.text(rc[0], 196, ctx.lab("n"), "n", "c", 9.5)
    ctx.arrow(rc[0] - 70, 300, rc[0] - 70, 230, "n", "ink", 11)
    ctx.arrow(rc[0] - 70, 300, rc[0] - 70, 368, "n", "ink", 11)
    ctx.text(rc[0] - 80, 300, "F₀ sin ωt", "n", "r", 9)
    # takozlar: yay + sönüm
    yfree = yb1 - 14
    for xs in (130, 370):
        ctx.rect(xs - 30, yf - 8, 60, 8, "N", "line", "bg2")
        ctx.poly(_zig(xs - 10, yb1, yf - 8, 5, 12), "kk", "ink")
        dx = xs + 18
        ctx.line(dx, yb1, dx, yb1 + 26, "zeta", "line")
        ctx.poly([(dx - 9, yb1 + 18), (dx - 9, yf - 16), (dx + 9, yf - 16), (dx + 9, yb1 + 18)], "zeta", "line")
        ctx.line(dx - 6, yb1 + 34, dx + 6, yb1 + 34, "zeta", "ink", w=2.4)
        ctx.line(dx, yf - 16, dx, yf - 8, "zeta", "line")
        ctx.arrow(xs, yf + 30, xs, yf + 70, "FT", "ink", 11)
    ctx.text(130, yf + 86, f"F_T = {ctx.val('FT')}", "FT", "c", 9.5)
    ctx.text(370, yf + 86, f"N = {ctx.val('N')}", "N", "c", 9.5)
    ctx.line(400, yfree, 470, yfree, "dd", "faint", style=DASH)
    ctx.ext(430, yb1, 470, yb1, "dd")
    ctx.dim(462, yfree, 462, yb1, "", "dd")
    ctx.text(470, yfree - 14, f"δ_st = {ctx.val('dd')}", "dd", "r", 9)
    ctx.text(100, yf - 40, f"k = {ctx.val('kk')}", "kk", "r", 9)
    ctx.text(420, yf - 34, f"ζ = {ctx.val('zeta')}", "zeta", "l", 9)

    # iletkenlik eğrisi
    x0, y0, x1, y1 = 590, 450, 960, 70
    rmax = max(5.0, r["r"] * 1.3)
    tmax = max(10.0, r["Qres"] * 1.6)
    X, Y = linmap(0, rmax, x0, x1), logmap(0.01, tmax, y0, y1)
    yt = [x for x in (0.01, 0.1, 1, 10, 100) if x <= tmax]
    ctx.rect(X(math.sqrt(2)), y1, x1 - X(math.sqrt(2)), y0 - y1, "r", "faint", "bg2")
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, rmax, 5), yt, "r = f / f_n", "T")
    ctx.line(x0, Y(1), x1, Y(1), None, "dim")
    ctx.line(X(math.sqrt(2)), y0, X(math.sqrt(2)), y1, None, "dim", style=DASH)
    ctx.text(X(math.sqrt(2)) + 4, y0 - 12, "√2", None, "l", 9)
    ctx.text(x1 - 6, y1 + 14, _tr(ctx, "yalıtım bölgesi", "isolation region"), None, "r", 9)
    z = v["zeta"]
    for zz, kind, key in ((0.2, "faint", None), (z, "ink", "zeta")):
        pts = []
        for j in range(1, 301):
            rr = rmax * j / 300
            pts.append((X(rr), Y(min(max(transmissibility(rr, zz), 0.01), tmax))))
        ctx.poly(pts, key, kind)
    tt = 1 - v["etat"] / 100
    ctx.line(x0, Y(tt), x1, Y(tt), "eta", "line", style=DOT)
    ctx.text(x0 + 6, Y(tt) - 9, f"{_tr(ctx, 'hedef', 'target')} T = {_f(ctx, tt)}", "eta", "l", 8.5)
    ctx.line(X(r["rreq"]), Y(tt), X(r["rreq"]), y0, "eta", "faint", style=DOT)
    TR = min(max(r["TR"], 0.01), tmax)
    ctx.line(X(r["r"]), y0, X(r["r"]), Y(TR), "r", "faint", style=DOT)
    ctx.circle(X(r["r"]), Y(TR), 5, "TR", "ink", "ink")
    ctx.text(X(r["r"]) + 8, Y(TR) - 12, f"T = {ctx.val('TR')}", "TR", "l", 9.5)
    ctx.text(X(1) + 8, Y(min(r["Qres"], tmax)), f"T_r = {ctx.val('Qres')}", "zeta", "l", 9)
    ctx.text(x1 - 4, Y(transmissibility(rmax, 0.2)) - 12, "ζ = 0,2" if ctx.is_tr else "ζ = 0.2", None, "r", 8.5)
    _rows(ctx, 560, 510, [
        ("fn", f"f_n = {ctx.val('fn')}  ·  f = {ctx.val('f')}  ·  r = {ctx.val('r')}"),
        ("eta", f"η_y = {ctx.val('eta')} %  ·  {ctx.val('zone')}"),
        ("dd", f"{_tr(ctx, 'hedef için', 'for target')}: δ_st ≥ {ctx.val('dreq')}  ·  k ≤ {ctx.val('kreq')}"),
    ])
    ctx.part("m", 290, 300, 250, 160)
    ctx.part("n", rc[0] + 18, rc[1] - 10, rc[0] + 60, 210)
    ctx.part("N", 370, yf - 4, 410, yf + 40)
    ctx.part("kk", 120, yf - 50, 70, yf - 70)
    ctx.part("zeta", 157, yf - 40, 180, yf - 80 + 140)
    ctx.part("dd", 462, (yfree + yb1) / 2, 490, yfree - 40)
    ctx.part("fn", 560, 510, 540, 490)
    ctx.part("r", X(r["r"]), y0, X(r["r"]) + 30, y0 + 30)
    ctx.part("TR", X(r["r"]), Y(TR), X(r["r"]) + 40, Y(TR) - 40)
    ctx.part("eta", X(r["rreq"]), Y(tt), X(r["rreq"]) - 30, Y(tt) + 40)
    ctx.part("FT", 130, yf + 60, 80, yf + 80)


MANUF_DIAGRAMS = {
    "turning": (turning, ["D", "L", "ap", "f", "n", "vc", "Fc", "re", "Rt", "Pc"]),
    "milling": (milling, ["D", "z", "n", "vf", "ae", "ap", "phi", "hm", "Pc", "tc"]),
    "drilling": (drilling, ["D", "sig", "L", "la", "n", "vf", "Ff", "Mc", "Pc", "tc"]),
    "sheet_bending": (sheet_bending, ["t", "Ri", "ang", "a", "b", "K", "BA", "Lf", "V", "F", "bmin", "dang"]),
    "tolerance_stack": (tolerance_stack, ["L1", "L2", "L3", "L4", "L5", "L6", "L0", "Twc", "Trss", "rej"]),
    "drive_sizing": (drive_sizing, ["m", "nL", "ML", "i", "PN", "Jred", "Ma", "ta", "M2"]),
    "vib_isolation": (vib_isolation, ["m", "n", "N", "kk", "zeta", "dd", "fn", "r", "TR", "eta", "FT"]),
}
