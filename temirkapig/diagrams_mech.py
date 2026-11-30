"""Mekanizma 2B çizimleri: dört çubuk (mekanizma, bağlama eğrisi, sarkaç uç konumları, iletim açısı; θ₄ ve μ grafiği)."""
import math

from PyQt6.QtCore import Qt

from .calc.mechanisms import coupler_point, fourbar_pos, fourbar_scan

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def ground(ctx, x, y, key=None):
    """Sabit mafsal simgesi: üçgen + taralı zemin."""
    ctx.poly([(x, y), (x - 16, y + 24), (x + 16, y + 24)], key, "line", True, fill="bg2")
    ctx.line(x - 24, y + 24, x + 24, y + 24, key, "line")
    for k in range(5):
        ctx.line(x - 20 + 10 * k, y + 24, x - 28 + 10 * k, y + 32, None, "faint")
    ctx.circle(x, y, 5, key, "line", "bg")


def _arc(ctx, cx, cy, r, a0, a1, key=None, n=24):
    """Ekranda (y aşağı) matematik açılarıyla yay: a0 → a1 (rad, saat tersi artı)."""
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy - r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    ctx.poly(pts, key, "dim")
    return pts


def fourbar(ctx):
    v, r = ctx.v, ctx.r
    a, b, c, d = v["a"], v["b"], v["c"], v["d"]
    p, dl = v["p"], math.radians(v["dl"])
    t2 = math.radians(v["th2"])
    A, B, t3, t4 = fourbar_pos(a, b, c, d, t2)
    P = coupler_point(A, t3, p, dl)
    scan = fourbar_scan(a, b, c, d, 720)
    curve = [coupler_point(s[1], s[3], p, dl) for s in scan]
    xs = [0, d] + [q[0] for q in curve] + [s[2][0] for s in scan] + [s[1][0] for s in scan]
    ys = [0, 0] + [q[1] for q in curve] + [s[2][1] for s in scan] + [s[1][1] for s in scan]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sc = min(470 / max(x1 - x0, 1e-9), 400 / max(y1 - y0, 1e-9))
    ox = 50 + (480 - sc * (x1 - x0)) / 2 - sc * x0
    oy = 500 - (420 - sc * (y1 - y0)) / 2 + sc * y0
    T = lambda q: (ox + sc * q[0], oy - sc * q[1])
    O2, O4, As, Bs, Ps = T((0, 0)), T((d, 0)), T(A), T(B), T(P)
    # bağlama eğrisi ve sarkaç uç konumları
    if len(curve) > 2:
        ctx.poly([T(q) for q in curve], "xP" if ctx.on("xP", "yP", "vP") else None, "faint", len(scan) == 720, DOT)
    if scan:
        th4s = [s[4] for s in scan]
        for k in (th4s.index(min(th4s)), th4s.index(max(th4s))):
            s = scan[k]
            ctx.line(*O4, *T(s[2]), "swing", "faint", style=DASH)
            ctx.line(*T(s[1]), *T(s[2]), None, "faint", style=DOT)
    # sabit uzuv
    ctx.line(*O2, *O4, None, "faint", style=DASH)
    ctx.dim(O2[0], O2[1] + 50, O4[0], O4[1] + 50, f"d = {ctx.val('d')}", None, 1)
    # uzuvlar
    ctx.poly([As, Bs, Ps], "t3" if ctx.on("t3", "w3", "al3") else None, "line", True, fill="bg2")
    ctx.line(*As, *Bs, "t3" if ctx.on("t3", "w3", "al3") else None, "ink", w=6)
    ctx.line(*O2, *As, None, "ink", w=7)
    ctx.line(*O4, *Bs, "t4" if ctx.on("t4", "w4", "al4", "vB", "swing") else None, "ink", w=6)
    ground(ctx, *O2)
    ground(ctx, *O4)
    for q in (As, Bs):
        ctx.circle(*q, 5, None, "line", "bg")
    ctx.circle(*Ps, 6, "xP" if ctx.on("xP", "yP", "vP") else None, "ink", "ink")
    ctx.text(O2[0] - 14, O2[1] - 12, "O₂", None, "r", 10)
    ctx.text(O4[0] + 14, O4[1] - 12, "O₄", None, "l", 10)
    ctx.text(As[0] - 10, As[1] - 14, "A", None, "r", 10.5, "ink", True)
    ctx.text(Bs[0] + 10, Bs[1] - 14, "B", None, "l", 10.5, "ink", True)
    ctx.text(Ps[0] + 10, Ps[1] - 12, "P", "xP", "l", 10.5, "ink", True)
    lab = lambda q0, q1, s, key, side=1: ctx.text((q0[0] + q1[0]) / 2 + side * 14, (q0[1] + q1[1]) / 2 - 12, s, key, "c", 10)
    lab(O2, As, "a", None, -1)
    lab(As, Bs, "b", None)
    lab(O4, Bs, "c", None)
    # açılar: θ₂, θ₄ (yataydan), μ (B'de)
    _arc(ctx, *O2, 30, 0, t2, None)
    ctx.text(O2[0] + 44 * math.cos(t2 / 2), O2[1] - 44 * math.sin(t2 / 2), "θ₂", None, "c", 9.5)
    _arc(ctx, *O4, 34, 0, t4, "t4")
    ctx.text(O4[0] + 50 * math.cos(t4 / 2), O4[1] - 50 * math.sin(t4 / 2), "θ₄", "t4", "c", 9.5)
    aBA = math.atan2(A[1] - B[1], A[0] - B[0])
    aBO = math.atan2(-B[1], d - B[0])
    da = (aBO - aBA + math.pi) % (2 * math.pi) - math.pi
    _arc(ctx, *Bs, 26, aBA, aBA + da, "mu")
    am = aBA + da / 2
    ctx.text(Bs[0] + 40 * math.cos(am), Bs[1] - 40 * math.sin(am), "μ", "mu", "c", 10)
    # dönme yönü
    _arc(ctx, *O2, 16, 0.3, 1.9, None, 12)
    ctx.text(500, 590, f"{ctx.val('kind')}  ·  μ_min = {ctx.val('mumin')}", "kind", "c", 10, "ink", True)

    # θ₄ ve μ – θ₂ grafiği (sağ)
    gx0, gx1, gy0, gy1 = 620, 950, 470, 110
    if scan:
        th4d = [math.degrees(s[4]) for s in scan]
        mud = [math.degrees(math.acos(min(1.0, abs(math.cos(s[3] - s[4]))))) for s in scan]
        lo, hi = min(0.0, min(th4d)), max(180.0, max(th4d))
        X = lambda deg: gx0 + (gx1 - gx0) * deg / 360
        Y = lambda deg: gy0 - (gy0 - gy1) * (deg - lo) / (hi - lo)
        ctx.arrow(gx0, Y(max(lo, 0)), gx1 + 16, Y(max(lo, 0)), None, "dim", 9)
        ctx.arrow(gx0, gy0, gx0, gy1 - 16, None, "dim", 9)
        ctx.text(gx1 + 20, Y(max(lo, 0)), "θ₂", None, "l", 10)
        for deg in (0, 90, 180):
            if lo <= deg <= hi:
                ctx.text(gx0 - 6, Y(deg), f"{deg}°", None, "r", 8.5)
        for deg in (90, 180, 270, 360):
            ctx.text(X(deg), Y(max(lo, 0)) + 14, f"{deg}°", None, "c", 8.5)

        def runs(vals):
            out, cur = [], []
            for s, y in zip(scan, vals):
                x = X(math.degrees(s[0]))
                if cur and x - cur[-1][0] > (gx1 - gx0) / 700 * 2.5:
                    out.append(cur)
                    cur = []
                cur.append((x, Y(y)))
            if cur:
                out.append(cur)
            return out
        for seg in runs(th4d):
            if len(seg) > 1:
                ctx.poly(seg, "t4", "ink")
        for seg in runs(mud):
            if len(seg) > 1:
                ctx.poly(seg, "mu", "line", style=DASH)
        ctx.line(gx0, Y(40), gx1, Y(40), "mumin", "faint", style=DOT)
        ctx.text(gx1, Y(40) + 12, "40°", "mumin", "r", 8.5)
        k = mud.index(min(mud))
        ctx.circle(X(math.degrees(scan[k][0])), Y(mud[k]), 4.5, "mumin", "ink", "ink")
        k2 = mud.index(max(mud))
        ctx.circle(X(math.degrees(scan[k2][0])), Y(mud[k2]), 4, "mumax", "ink", "bg")
        xd = X(v["th2"] % 360)
        ctx.line(xd, gy0, xd, gy1, None, "faint", style=DASH)
        ctx.circle(xd, Y(math.degrees(t4)), 4.5, "t4", "ink", "ink")
        ctx.text(X(math.degrees(scan[len(scan) // 6][0])) + 6, Y(th4d[len(scan) // 6]) - 14, "θ₄", "t4", "l", 10)
        ctx.text(X(math.degrees(scan[len(scan) // 2][0])) + 6, Y(mud[len(scan) // 2]) + 14, "μ", "mu", "l", 10)
        ctx.part("mumin", X(math.degrees(scan[k][0])), Y(mud[k]), X(math.degrees(scan[k][0])) + 40, Y(mud[k]) + 40)
        ctx.part("mumax", X(math.degrees(scan[k2][0])), Y(mud[k2]), X(math.degrees(scan[k2][0])) + 30, Y(mud[k2]) - 40)
    ctx.text((gx0 + gx1) / 2, gy0 + 40, f"ψ = {ctx.val('swing')}   ·   Q = {ctx.val('Q')}", "swing", "c", 10)

    mid = lambda q0, q1, f=0.5: (q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f)
    ctx.part("kind", 380, 590, 300, 560)
    ctx.part("t3", *mid(As, Bs, 0.35), mid(As, Bs, 0.35)[0] - 30, mid(As, Bs, 0.35)[1] - 50)
    ctx.part("t4", *mid(O4, Bs, 0.6), mid(O4, Bs, 0.6)[0] + 50, mid(O4, Bs, 0.6)[1])
    ctx.part("mu", Bs[0] + 20 * math.cos(am), Bs[1] - 20 * math.sin(am), Bs[0] + 60, Bs[1] - 50)
    ctx.part("w3", *mid(As, Bs, 0.6), mid(As, Bs, 0.6)[0] + 10, mid(As, Bs, 0.6)[1] - 60)
    ctx.part("w4", *mid(O4, Bs, 0.4), mid(O4, Bs, 0.4)[0] + 60, mid(O4, Bs, 0.4)[1] + 20)
    ctx.part("al3", *mid(As, Bs, 0.8), mid(As, Bs, 0.8)[0] + 30, mid(As, Bs, 0.8)[1] - 70)
    ctx.part("al4", *mid(O4, Bs, 0.25), mid(O4, Bs, 0.25)[0] + 60, mid(O4, Bs, 0.25)[1] + 40)
    ctx.part("vB", *Bs, Bs[0] + 50, Bs[1] - 50)
    ctx.part("swing", (gx0 + gx1) / 2 - 80, gy0 + 40, (gx0 + gx1) / 2 - 140, gy0 + 70)
    ctx.part("Q", (gx0 + gx1) / 2 + 70, gy0 + 40, (gx0 + gx1) / 2 + 120, gy0 + 70)
    ctx.part("xP", *Ps, Ps[0] - 40, Ps[1] - 50)
    ctx.part("yP", *Ps, Ps[0] + 40, Ps[1] - 60)
    ctx.part("vP", *Ps, Ps[0] + 60, Ps[1] - 20)


MECH_DIAGRAMS = {
    "fourbar": (fourbar, ["kind", "t3", "t4", "mu", "mumin", "mumax", "w3", "w4", "al3", "al4", "vB", "swing", "Q",
                          "xP", "yP", "vP"]),
}
