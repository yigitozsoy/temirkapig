"""Kayış, zincir ve krank-biyel 2B çizimleri."""
import math

from PyQt6.QtCore import Qt

from .calc.mechanisms import kinematics

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def tangents(c1, r1, c2, r2):
    """Açık kayışın üst ve alt teğet noktaları (ekran: y aşağı). c2 sağda."""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    a = math.hypot(dx, dy)
    g = math.asin((r2 - r1) / a)
    ux, uy = dx / a, dy / a
    out = []
    for sgn in (-1, 1):                                       # -1: üst, +1: alt
        # normal: eksenden (π/2 + γ) döndürülmüş birim vektör
        ang = math.atan2(uy, ux) + sgn * (math.pi / 2 + g)
        nx, ny = math.cos(ang), math.sin(ang)
        out.append(((c1[0] + r1 * nx, c1[1] + r1 * ny), (c2[0] + r2 * nx, c2[1] + r2 * ny), ang))
    return out, g


def _arc(c, r, a0, a1, n=48):
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _rot_arrow(ctx, c, r, a0, a1, key=None):
    pts = _arc(c, r, a0, a1, 24)
    ctx.poly(pts, key, "dim")
    ctx.head(pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], key, "dim", 9)


# ---------------------------------------------------------------- kayış
def belt(ctx):
    v, r = ctx.v, ctx.r
    d1, d2, a = v["d1"], r["d2"], v["a"]
    s = min(560 / (a + (d1 + d2) / 2), 330 / d2)
    R1, R2 = d1 / 2 * s, d2 / 2 * s
    yc = 300
    x1 = 130 + R1 + max(0, (560 - (a * s + R1 + R2)) / 2)
    x2 = x1 + a * s
    (top, bot), g = tangents((x1, yc), R1, (x2, yc), R2)
    ctx.circle(x1, yc, R1, None, "line", "bg2")
    ctx.circle(x2, yc, R2, "d2", "line", "bg2")
    ctx.circle(x1, yc, R1 * 0.25, None, "line", "fill")
    ctx.circle(x2, yc, R2 * 0.18, None, "line", "fill")
    # kayış: üst (gergin) – büyük kasnakta sarılma – alt (gevşek) – küçük kasnakta sarılma
    wkey = "beta1" if ctx.on("beta1") else ("L" if ctx.on("L") else None)
    ctx.line(*top[0], *top[1], "F1", "ink", w=3)
    ctx.line(*bot[0], *bot[1], "F2", "ink", w=2.2)
    ctx.poly(_arc((x2, yc), R2, top[2], bot[2] + 2 * math.pi if bot[2] < top[2] else bot[2]), wkey if wkey == "L" else None,
             "ink")
    a_top, a_bot = top[2], bot[2]
    ctx.poly(_arc((x1, yc), R1, a_bot, a_top + (2 * math.pi if a_top < a_bot else 0)), wkey, "ink")
    # sarılma açısı
    ctx.poly(_arc((x1, yc), R1 + 22, a_bot, a_top + (2 * math.pi if a_top < a_bot else 0)), "beta1", "dim")
    ctx.text(x1 - R1 - 34, yc, "β₁", "beta1", "r", 10)
    if ctx.axes:
        ctx.line(x1 - R1 - 20, yc, x2 + R2 + 20, yc, kind="center")
        ctx.line(x1, yc - R1 - 20, x1, yc + R1 + 20, kind="center")
        ctx.line(x2, yc - R2 - 20, x2, yc + R2 + 20, kind="center")
    # dönme yönü: küçük kasnak (sürücü) saat tersine → üst kol gergin
    _rot_arrow(ctx, (x1, yc), R1 * 0.6, 0.6, -1.4, None)
    _rot_arrow(ctx, (x2, yc), R2 * 0.5, 0.6, -1.0, None)
    ctx.text(x1, yc + R1 * 0.6 + 16, "n₁", None, "c", 9.5)
    ctx.text(x2, yc + R2 * 0.5 + 16, "n₂", "n2", "c", 9.5)
    # kol kuvvetleri
    mx, my = (top[0][0] + top[1][0]) / 2, (top[0][1] + top[1][1]) / 2
    ux, uy = (top[0][0] - top[1][0]), (top[0][1] - top[1][1])
    L_ = math.hypot(ux, uy)
    ux, uy = ux / L_, uy / L_
    ctx.arrow(mx - 30 * ux, my - 30 * uy - 22, mx + 40 * ux, my + 40 * uy - 22, "F1", "ink", 11, w=2)
    ctx.text(mx, my - 40, "F₁", "F1", "c", 10.5)
    mx2, my2 = (bot[0][0] + bot[1][0]) / 2, (bot[0][1] + bot[1][1]) / 2
    ctx.arrow(mx2 + 30 * ux, my2 + 30 * uy + 22, mx2 - 25 * ux, my2 - 25 * uy + 22, "F2", "ink", 9, w=1.5)
    ctx.text(mx2, my2 + 40, "F₂", "F2", "c", 10)
    # mil yükü: küçük kasnak merkezinden büyük kasnağa doğru
    ctx.arrow(x1, yc, x1 + min(90, a * s * 0.35), yc, "Fw", "ink", 12, w=2.4)
    ctx.text(x1 + min(90, a * s * 0.35) / 2, yc + 16, "F_m", "Fw", "c", 10)
    # ölçüler
    ctx.dim(x1, yc + R2 + 50, x2, yc + R2 + 50, f"a = {ctx.val('a')}", None, 1)
    ctx.ext(x1, yc + R1 + 8, x1, yc + R2 + 58)
    ctx.ext(x2, yc + R2 + 8, x2, yc + R2 + 58)
    ctx.dim(x2 + R2 + 30, yc - R2, x2 + R2 + 30, yc + R2, f"d₂ = {ctx.val('d2')}", "d2", 1)
    ctx.dim(x1 - R1 - 70, yc - R1, x1 - R1 - 70, yc + R1, f"d₁ = {ctx.val('d1')}", None, -1)
    ctx.text(500, 560, f"L = {ctx.val('L')}   ·   v = {ctx.val('v')}", "L", "c", 10, "ink", True)
    # V kayış kesiti (sağ üst)
    V = round(v["type"]) == 2
    qx, qy = 880, 90
    if V:
        al = math.radians(v["alpha"] / 2)
        bw, h = 64, 44
        ctx.poly([(qx - bw / 2 - 24, qy - 6), (qx - bw / 2 + h * math.tan(al) - 2, qy + h + 14),
                  (qx + bw / 2 - h * math.tan(al) + 2, qy + h + 14), (qx + bw / 2 + 24, qy - 6)], None, "line")
        ctx.poly([(qx - bw / 2, qy), (qx + bw / 2, qy), (qx + bw / 2 - h * math.tan(al), qy + h),
                  (qx - bw / 2 + h * math.tan(al), qy + h)], "mu_", "line", True, fill="fill")
        ctx.text(qx, qy + h + 34, f"α = {ctx.val('alpha')}", "mu_", "c", 9.5)
        ctx.text(qx, qy - 22, _tr(ctx, "V kayış kesiti", "V-belt section"), None, "c", 9)
        ctx.text(qx, qy + h + 54, f"z = {ctx.val('z')}", "z", "c", 10.5, "ink", True)
    else:
        ctx.rect(qx - 40, qy + 10, 80, 12, "mu_", "line", "fill")
        ctx.text(qx, qy - 10, _tr(ctx, "düz kayış kesiti", "flat belt section"), None, "c", 9)
    ctx.text(500, 590, ctx.val("state"), "fb", "c", 10)

    ctx.part("d2", x2 + R2 * 0.7, yc - R2 * 0.7, x2 + R2 + 40, yc - R2 - 20)
    ctx.part("beta1", x1 - R1 - 22, yc, x1 - R1 - 60, yc - R1 - 40)
    ctx.part("L", (x1 + x2) / 2, my2, (x1 + x2) / 2 + 30, my2 + 90)
    ctx.part("F1", mx, my - 22, mx - 30, my - 80)
    ctx.part("F2", mx2, my2 + 22, mx2 + 40, my2 + 60)
    ctx.part("Fw", x1 + 30, yc, x1 + 50, yc + R1 + 30)
    ctx.part("Ft", top[1][0], top[1][1], top[1][0] - 20, top[1][1] - 60)
    ctx.part("v", top[0][0] + 20, top[0][1] - 2, top[0][0] - 20, top[0][1] - 60)
    ctx.part("z", qx, qy + 30, qx - 70, qy + 70)
    ctx.part("mu_", qx + 20, qy + 10, qx + 70, qy + 50)
    ctx.part("fb", 600, 590, 680, 570)


# ---------------------------------------------------------------- zincir
def _sprocket(ctx, c, z, rp, p_px, key=None):
    """Zincir dişlisi: bölüm dairesi üzerinde makara oyukları olan dış çizgi."""
    rr = 0.32 * p_px
    ro = rp + 0.35 * p_px
    pts = []
    for k in range(z):
        a = 2 * math.pi * k / z
        da = math.pi / z
        for t in range(7):                                    # oyuk (makara yuvası)
            b = a - da * 0.55 + da * 1.1 * t / 6
            rad = rp - rr * math.sin(math.pi * t / 6) * 0.9
            pts.append((c[0] + rad * math.cos(b), c[1] + rad * math.sin(b)))
        b = a + da
        pts.append((c[0] + ro * math.cos(b), c[1] + ro * math.sin(b)))
    ctx.poly(pts, key, "line", True, fill="bg2")


def chain(ctx):
    v, r = ctx.v, ctx.r
    p, z1, z2 = r["p"], round(v["z1"]), r["z2"]
    d1, d2, a = r["d1"], r["d2"], r["a"]
    s = min(560 / (a + (d1 + d2) / 2), 330 / d2)
    R1, R2 = d1 / 2 * s, d2 / 2 * s
    yc = 290
    x1 = 120 + R1 + max(0, (560 - (a * s + R1 + R2)) / 2)
    x2 = x1 + a * s
    _sprocket(ctx, (x1, yc), z1, R1, p * s, "d1")
    _sprocket(ctx, (x2, yc), z2, R2, p * s, "d2")
    (top, bot), g = tangents((x1, yc), R1, (x2, yc), R2)
    # zincir: makaralar teğetler ve sarılma yayı üzerinde adım aralıklı
    path = [top[0], top[1]] + _arc((x2, yc), R2, top[2], bot[2] + (2 * math.pi if bot[2] < top[2] else 0), 60)[1:] + \
        [bot[1], bot[0]] + _arc((x1, yc), R1, bot[2], top[2] + (2 * math.pi if top[2] < bot[2] else 0), 40)[1:]
    seg = [math.hypot(b[0] - a_[0], b[1] - a_[1]) for a_, b in zip(path[:-1], path[1:])]
    tot = sum(seg)
    step = tot / r["X"]
    if step > 3.5:
        dist, k, acc = 0.0, 0, 0.0
        rollers = []
        target = 0.0
        for (a_, b), l_ in zip(zip(path[:-1], path[1:]), seg):
            while target <= acc + l_ and l_ > 0:
                t = (target - acc) / l_
                rollers.append((a_[0] + (b[0] - a_[0]) * t, a_[1] + (b[1] - a_[1]) * t))
                target += step
            acc += l_
        for k, (x, y) in enumerate(rollers):
            if k:
                px_, py_ = rollers[k - 1]
                ctx.line(px_, py_, x, y, "X" if ctx.on("X") else None, "ink", w=max(2.0, step * 0.5))
        for x, y in rollers:
            ctx.circle(x, y, max(1.4, step * 0.3), "X" if ctx.on("X") else None, "ink", "bg")
    else:
        ctx.poly(path, "X", "ink")
    if ctx.axes:
        ctx.line(x1 - R1 - 20, yc, x2 + R2 + 20, yc, kind="center")
        ctx.line(x1, yc - R1 - 20, x1, yc + R1 + 20, kind="center")
        ctx.line(x2, yc - R2 - 20, x2, yc + R2 + 20, kind="center")
    ctx.circle(x1, yc, R1, "d1", "faint", None, DASH)
    ctx.circle(x2, yc, R2, "d2", "faint", None, DASH)
    _rot_arrow(ctx, (x1, yc), R1 * 0.45, 0.6, -1.4, None)
    mx, my = (top[0][0] + top[1][0]) / 2, (top[0][1] + top[1][1]) / 2
    ctx.arrow(mx + 40, my - 26, mx - 40, my - 26, "Ft", "ink", 11, w=2)
    ctx.text(mx, my - 44, "F_t", "Ft", "c", 10.5)
    ctx.dim(x1, yc + R2 + 50, x2, yc + R2 + 50, f"a = {ctx.val('a')}", "a", 1)
    ctx.ext(x1, yc + R1 + 12, x1, yc + R2 + 58)
    ctx.ext(x2, yc + R2 + 12, x2, yc + R2 + 58)
    ctx.dim(x2 + R2 + 34, yc - R2, x2 + R2 + 34, yc + R2, f"d₂ = {ctx.val('d2')}", "d2", 1)
    ctx.dim(x1 - R1 - 50, yc - R1, x1 - R1 - 50, yc + R1, f"d₁ = {ctx.val('d1')}", "d1", -1)
    ctx.text(500, 560, f"{ctx.val('code')}  ·  z₁ = {round(v['z1'])}, z₂ = {z2}  ·  X = {ctx.val('X')}", "X", "c", 10, "ink",
             True)
    ctx.text(500, 588, f"S = {ctx.val('S')}  ·  {ctx.val('state')}", "S", "c", 10)
    # poligon etkisi (sağ üst): bölüm çokgeni ve kiriş yüksekliği
    qx, qy, qr = 870, 110, 70
    n = min(max(z1, 5), 8)                                    # görsel: az köşeyle abartılı
    poly = [(qx + qr * math.cos(-math.pi / 2 + 2 * math.pi * k / n), qy + 30 + qr * math.sin(-math.pi / 2 + 2 * math.pi * k / n))
            for k in range(n)]
    ctx.poly(poly, "dv", "line", True, fill=None)
    ctx.circle(qx, qy + 30, qr, "dv", "faint", None, DOT)
    ctx.line(*poly[0], *poly[1], "dv", "ink", w=2)
    ymid = qy + 30 - qr * math.cos(math.pi / n)
    ctx.line(qx - 40, qy + 30 - qr, qx + 40, qy + 30 - qr, "dv", "faint")
    ctx.text(qx, qy - 52, _tr(ctx, "poligon etkisi", "polygon effect"), "dv", "c", 9)
    ctx.text(qx + 50, ymid - 8, f"Δv = {ctx.val('dv')}", "dv", "l", 9)

    ctx.part("d1", x1 + R1 * 0.7, yc - R1 * 0.7, x1 - R1 - 10, yc - R1 - 50)
    ctx.part("d2", x2 + R2 * 0.7, yc - R2 * 0.7, x2 + R2 + 40, yc - R2 - 20)
    ctx.part("a", (x1 + x2) / 2, yc + R2 + 50, (x1 + x2) / 2 + 60, yc + R2 + 90)
    ctx.part("X", (bot[0][0] + bot[1][0]) / 2, (bot[0][1] + bot[1][1]) / 2, (bot[0][0] + bot[1][0]) / 2 - 40,
             (bot[0][1] + bot[1][1]) / 2 + 50)
    ctx.part("v", top[0][0] + 20, top[0][1], top[0][0] - 10, top[0][1] - 60)
    ctx.part("Ft", mx, my - 26, mx + 50, my - 70)
    ctx.part("S", top[1][0] - 30, top[1][1], top[1][0] - 10, top[1][1] - 60)
    ctx.part("dv", qx, ymid, qx - 90, ymid + 20)
    ctx.part("pr", top[0][0] + 60, my, top[0][0] + 80, my + 50)


# ---------------------------------------------------------------- krank-biyel
def crank(ctx):
    v, r = ctx.v, ctx.r
    rr, l = v["r"], v["l"]
    th = math.radians(v["th"])
    s = min(400 / (2 * rr + l + 60), 2.2)
    R, Lr = rr * s, l * s
    ox, oy = 230, 470                                          # krank merkezi; silindir yukarıda
    cxp, cyp = ox + R * math.sin(th), oy - R * math.cos(th)    # krank pimi (θ saat yönünde, ÜÖN yukarıda)
    beta = math.asin(rr / l * math.sin(th))
    yp = cyp - Lr * math.cos(beta)                              # piston pimi
    D = max(50, min(130, v["D"] * s))
    # silindir
    ytdc = oy - R - Lr
    ctx.rect(ox - D / 2 - 12, ytdc - D * 0.55 - 30, 12, 2 * R + D * 0.55 + 70, None, "line", "fill")
    ctx.rect(ox + D / 2, ytdc - D * 0.55 - 30, 12, 2 * R + D * 0.55 + 70, None, "line", "fill")
    ctx.rect(ox - D / 2 - 12, ytdc - D * 0.55 - 42, D + 24, 12, None, "line", "fill")
    # piston
    ctx.rect(ox - D / 2, yp - D * 0.55, D, D * 0.8, "F" if ctx.on("F", "Fi") else ("s" if ctx.on("s") else None), "line", "bg2")
    ctx.circle(ox, yp, 6, None, "line", "bg")
    # biyel ve krank
    ctx.line(ox, yp, cxp, cyp, "Fr" if ctx.on("Fr") else ("beta" if ctx.on("beta") else None), "line", w=7)
    ctx.line(ox, oy, cxp, cyp, "T" if ctx.on("T") else None, "line", w=9)
    ctx.circle(ox, oy, 10, None, "line", "bg")
    ctx.circle(cxp, cyp, 7, None, "line", "bg")
    ctx.circle(ox, oy, R, None, "faint", None, DOT)
    if ctx.axes:
        ctx.line(ox, ytdc - D, ox, oy + R + 30, kind="center")
    # ÜÖN / AÖN, strok, piston yolu
    ctx.line(ox + D / 2 + 20, ytdc, ox + D / 2 + 110, ytdc, None, "faint")
    ctx.line(ox + D / 2 + 20, ytdc + 2 * R, ox + D / 2 + 110, ytdc + 2 * R, None, "faint")
    ctx.text(ox + D / 2 + 116, ytdc, _tr(ctx, "ÜÖN", "TDC"), None, "l", 9)
    ctx.text(ox + D / 2 + 116, ytdc + 2 * R, _tr(ctx, "AÖN", "BDC"), None, "l", 9)
    ctx.dim(ox - D / 2 - 40, ytdc, ox - D / 2 - 40, ytdc + 2 * R, f"H = {ctx.val('H')}", "H", -1)
    if r["s"] > 0.5:
        ctx.dim(ox - D / 2 - 90, ytdc, ox - D / 2 - 90, yp, "s", "s", -1)
    # açılar
    ctx.poly([(ox + 50 * math.sin(t * th / 20), oy - 50 * math.cos(t * th / 20)) for t in range(21)], None, "dim")
    ctx.text(ox + 62 * math.sin(th / 2), oy - 62 * math.cos(th / 2), "θ", None, "c", 10)
    # kuvvetler
    ctx.arrow(ox, yp - D * 0.55 - 70, ox, yp - D * 0.55 - 4, "Fg", "ink", 12, w=2.2)
    ctx.text(ox + 12, yp - D * 0.55 - 56, "F_g", "Fg", "l", 10)
    sgnN = 1 if math.sin(th) >= 0 else -1
    if abs(r["N"]) > 1e-6:
        ctx.arrow(ox + sgnN * (D / 2 + 70), yp - 10, ox + sgnN * (D / 2 + 14), yp - 10, "N", "ink", 10, w=1.8)
        ctx.text(ox + sgnN * (D / 2 + 76), yp - 26, "N", "N", "c", 10)
    ux, uy = (cxp - ox) / Lr, (cyp - yp) / Lr
    ctx.arrow(ox + ux * Lr * 0.35, yp + uy * Lr * 0.35, ox + ux * Lr * 0.7, yp + uy * Lr * 0.7, "Fr", "ink", 11, w=2)
    ctx.text(ox + ux * Lr * 0.55 + 18, yp + uy * Lr * 0.55, "F_b", "Fr", "l", 10)
    _rot_arrow(ctx, (ox, oy), R + 26, -math.pi / 2 + th - 0.5, -math.pi / 2 + th + 0.4, "T")
    ctx.text(ox + (R + 44) * math.sin(th + 0.55), oy - (R + 44) * math.cos(th + 0.55), "M_d", "T", "c", 10)

    # s, v, a – θ eğrileri (sağ)
    w = r["w"]
    gx0, gx1, gy0 = 520, 950, 330
    ks = [kinematics(math.radians(k * 2), rr, l, w) for k in range(181)]
    smax = 2 * rr
    vmx = max(abs(k[1]) for k in ks) or 1
    amx = max(abs(k[2]) for k in ks) or 1
    X = lambda deg: gx0 + (gx1 - gx0) * deg / 360
    hh = 200
    ctx.arrow(gx0, gy0, gx1 + 16, gy0, None, "dim", 9)
    ctx.arrow(gx0, gy0 + hh + 10, gx0, gy0 - hh - 16, None, "dim", 9)
    ctx.text(gx1 + 20, gy0, "θ", None, "l", 10)
    for deg in (90, 180, 270, 360):
        ctx.line(X(deg), gy0 - 4, X(deg), gy0 + 4, None, "dim")
        ctx.text(X(deg), gy0 + 16, f"{deg}°", None, "c", 8.5)
    for idx, key, mx, lab in ((0, "s", smax, "s"), (1, "vp", vmx, "v"), (2, "ap", amx, "a")):
        pts = [(X(k * 2), gy0 - hh * ks[k][idx] / mx) for k in range(181)]
        ctx.poly(pts, key, "ink" if ctx.on(key) else "line",
                 style=None if idx == 0 else (DASH if idx == 1 else DOT))
        kk = {0: 40, 1: 25, 2: 0}[idx]
        ctx.text(pts[kk][0] + 8, pts[kk][1] - 12, lab, key, "l", 10)
    xd = X(v["th"] % 360)
    ctx.line(xd, gy0 - hh, xd, gy0 + hh, "beta", "faint", style=DASH)
    sv, vv, av = kinematics(th, rr, l, w)
    for key, y in (("s", gy0 - hh * sv / smax), ("vp", gy0 - hh * vv / vmx), ("ap", gy0 - hh * av / amx)):
        ctx.circle(xd, y, 4.5, key, "ink", "ink")
    ctx.text((gx0 + gx1) / 2, gy0 + hh + 50, f"λ = {ctx.val('lam')}   ·   v_m = {ctx.val('vm')}", "lam", "c", 10, "ink", True)

    ctx.part("s", ox - D / 2 - 90, (ytdc + yp) / 2, ox - D / 2 - 140, (ytdc + yp) / 2 - 30)
    ctx.part("H", ox - D / 2 - 40, ytdc + R, ox - D / 2 - 140, ytdc + R + 60)
    ctx.part("vp", xd, gy0 - hh * vv / vmx, xd + 40, gy0 - hh * vv / vmx - 40)
    ctx.part("ap", xd, gy0 - hh * av / amx, xd + 50, gy0 - hh * av / amx + 40)
    ctx.part("beta", ox + ux * Lr * 0.15, yp + uy * Lr * 0.15, ox + ux * Lr * 0.15 + 90, yp + uy * Lr * 0.15 - 10)
    ctx.part("Fg", ox, yp - D * 0.55 - 40, ox - 70, yp - D * 0.55 - 80)
    ctx.part("Fi", ox + D * 0.3, yp - D * 0.2, ox + D / 2 + 100, yp - D * 0.6 - 40)
    ctx.part("F", ox - D * 0.3, yp, ox - D / 2 - 120, yp + 20)
    ctx.part("Fr", ox + ux * Lr * 0.55, yp + uy * Lr * 0.55, ox + ux * Lr * 0.55 + 80, yp + uy * Lr * 0.55 + 30)
    ctx.part("N", ox + sgnN * (D / 2 + 40), yp - 10, ox + sgnN * (D / 2 + 90), yp + 40)
    ctx.part("T", ox + (R + 26) * math.sin(th - 0.05), oy - (R + 26) * math.cos(th - 0.05), ox + R + 90, oy + 20)
    ctx.part("lam", (gx0 + gx1) / 2 - 90, gy0 + hh + 50, (gx0 + gx1) / 2 - 150, gy0 + hh + 80)


DRIVE_DIAGRAMS = {
    "belt": (belt, ["d2", "beta1", "L", "F1", "F2", "Fw", "Ft", "v", "z", "mu_", "fb"]),
    "chain": (chain, ["d1", "d2", "a", "X", "v", "Ft", "S", "dv", "pr"]),
    "crank_slider": (crank, ["s", "H", "vp", "ap", "beta", "Fg", "Fi", "F", "Fr", "N", "T", "lam"]),
}
