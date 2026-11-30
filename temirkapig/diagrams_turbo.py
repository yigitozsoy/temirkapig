"""Pompa ve türbinlerin 2B çizimleri: hız üçgenleri, çalışma noktası, NPSH, Pelton (diagrams.py ile aynı Ctx)."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc.base import fmt
from .calc.turbo import pump_eta, pump_head, sys_head
from .diagrams_elem import nice


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def vec(ctx, p0, p1, key, label, side=1, kind="ink", w=2.0, gap=13, size=11):
    """Hız vektörü: p0 → p1 ok, ortada (side tarafında) etiket. Ekran koordinatı."""
    ctx.arrow(p0[0], p0[1], p1[0], p1[1], key, kind, size, w=w)
    if label:
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        nx, ny = -math.sin(a) * side, math.cos(a) * side
        ctx.text((p0[0] + p1[0]) / 2 + nx * gap, (p0[1] + p1[1]) / 2 + ny * gap, label, key, size=10)


def angle_arc(ctx, c, R, a0, a1, key, label):
    """Açı yayı (derece, matematik yönü: saat yönü tersine, ekranda y aşağı)."""
    path = QPainterPath()
    rect = QRectF(c[0] - R, c[1] - R, 2 * R, 2 * R)
    path.arcMoveTo(rect, a0)
    path.arcTo(rect, a0, a1 - a0)
    ctx.path(path, key, None, "dim")
    am = math.radians((a0 + a1) / 2)
    ctx.text(c[0] + (R + 13) * math.cos(am), c[1] - (R + 13) * math.sin(am), label, key, size=10)


def triangle(ctx, O, s, u, cu, cm, keys, labels, cu_inf=None, beta_key=None, beta_label=None):
    """Hız üçgeni: O'dan u (sağa), c = (c_u, c_m) (yukarı), w = c − u (u'nun ucundan). s: px / (m/s).
    keys / labels: u, c, w, cu, cm, alpha sırasıyla."""
    ku, kc, kw, kcu, kcm, ka = keys
    lu, lc, lw, lcu, lcm, la = labels
    U = (O[0] + u * s, O[1])
    Cp = (O[0] + cu * s, O[1] - cm * s)
    if cu_inf is not None:                       # sonsuz kanatlı (kaymasız) üçgen: kanat yönünde w
        Ci = (O[0] + cu_inf * s, O[1] - cm * s)
        ctx.line(O[0], O[1], *Ci, None, "faint", style=Qt.PenStyle.DashLine)
        vec(ctx, U, Ci, kw, lw, side=1)
        ctx.line(Cp[0], Cp[1], Ci[0], Ci[1], None, "faint", style=Qt.PenStyle.DotLine)
        ctx.text(Ci[0] + 4, Ci[1] - 14, "c_∞", None, "c", 9)
    else:
        vec(ctx, U, Cp, kw, lw, side=1)
    vec(ctx, O, U, ku, lu, side=-1 if cm >= 0 else 1)
    vec(ctx, O, Cp, kc, lc, side=-1)
    # bileşenler
    if kcu and (ctx.dims or ctx.on(kcu)):
        yb = O[1] + 26
        ctx.ext(O[0], O[1] + 6, O[0], yb + 6, kcu)
        ctx.ext(Cp[0], Cp[1] + 6, Cp[0], yb + 6, kcu)
        ctx.dim(O[0], yb, Cp[0], yb, lcu, kcu, side=1)
    if kcm:
        ctx.line(Cp[0], Cp[1], Cp[0], O[1], kcm, "dim", style=Qt.PenStyle.DashLine,
                 w=2.0 if ctx.on(kcm) else None)
        ctx.text(Cp[0] + 8, (Cp[1] + O[1]) / 2, lcm, kcm, "l", 9.5)
    a = math.degrees(math.atan2(cm, cu))
    angle_arc(ctx, O, 46, 0, a, ka, la)
    if beta_label:
        wx, wy = (Cp if cu_inf is None else (O[0] + cu_inf * s, O[1] - cm * s))
        b = math.degrees(math.atan2(-(wy - U[1]), wx - U[0]))
        angle_arc(ctx, U, 40, b, 180, beta_key, beta_label)
    return U, Cp


# ---------------------------------------------------------------- santrifüj çark
def _blade(r1, r2, b1, b2, th0, n=24):
    """Geriye eğik kanat (dönüş saat yönü tersine): dθ/dr = −1 / (r·tan β), β doğrusal."""
    pts, th = [], th0
    for i in range(n + 1):
        t = i / n
        r = r1 + (r2 - r1) * t
        pts.append((r, th))
        b = b1 + (b2 - b1) * (t + 0.5 / n)
        th -= (r2 - r1) / n / (r * math.tan(b))
    return pts


def euler(ctx):
    v, r = ctx.v, ctx.r
    z = max(2, round(v["z"]))
    cx, cy, R2 = 250, 330, 200
    R1 = R2 * v["D1"] / v["D2"]
    b1, b2 = math.radians(max(r["beta1"], 8)), math.radians(v["beta2"])
    ctx.circle(cx, cy, R2, "u2", "line", "fill")
    ctx.circle(cx, cy, R1, "u1", "faint", "bg2")
    ctx.circle(cx, cy, 0.32 * R1, None, "line", "bg")
    ctx.circle(cx, cy, 0.14 * R1, None, "line", "fill")
    if ctx.axes:
        ctx.line(cx - R2 - 25, cy, cx + R2 + 25, cy, kind="center")
        ctx.line(cx, cy - R2 - 25, cx, cy + R2 + 25, kind="center")
    tip = None
    for k in range(z):
        th0 = math.radians(90 + 360 * k / z) + 0.9
        pts = _blade(R1, R2, b1, b2, th0)
        ctx.poly([(cx + rr * math.cos(t), cy - rr * math.sin(t)) for rr, t in pts], None, "ink")
        if k == 0:
            tip = pts[-1][1]
            inlet = pts[0][1]
    # dönüş yönü
    arc = QPainterPath()
    Rr = R2 + 18
    arc.arcMoveTo(QRectF(cx - Rr, cy - Rr, 2 * Rr, 2 * Rr), 200)
    arc.arcTo(QRectF(cx - Rr, cy - Rr, 2 * Rr, 2 * Rr), 200, 40)
    ctx.path(arc, None, None, "dim")
    ea = math.radians(240)
    ctx.head(cx + Rr * math.cos(ea - 0.08), cy - Rr * math.sin(ea - 0.08), cx + Rr * math.cos(ea), cy - Rr * math.sin(ea),
             None, "dim", 9)
    ctx.text(cx + (Rr + 14) * math.cos(math.radians(222)), cy - (Rr + 14) * math.sin(math.radians(222)), "n", None, size=10)

    # çark üstünde küçük üçgenler (yerel eksen: t = dönüş yönü, r = dışa)
    def local(th, rad, s, vt, vr):
        tx, ty = -math.sin(th), math.cos(th)
        rx, ry = math.cos(th), math.sin(th)
        px, py = cx + rad * rx, cy - rad * ry
        return (px, py), (px + s * (vt * tx + vr * rx), py - s * (vt * ty + vr * ry))
    s2 = 70 / r["u2"]
    O2, U2 = local(tip, R2, s2, r["u2"], 0)
    _, C2 = local(tip, R2, s2, r["cu2"], r["cm2"])
    ctx.arrow(*O2, *U2, "u2", "ink", 8, w=1.6)
    ctx.arrow(*O2, *C2, "c2", "ink", 8, w=1.6)
    ctx.arrow(*U2, *C2, "w2", "dim", 8, w=1.6)
    s1 = 45 / r["u2"]
    O1, U1 = local(inlet, R1, s1, r["u1"], 0)
    _, C1 = local(inlet, R1, s1, 0, r["c1"])
    ctx.arrow(*O1, *U1, "u1", "ink", 7, w=1.4)
    ctx.arrow(*O1, *C1, "c1", "ink", 7, w=1.4)
    ctx.arrow(*U1, *C1, "w1", "dim", 7, w=1.4)
    ctx.text(cx, cy + R2 + 44, f"z = {z}  ·  D₂ = {ctx.val('D2')}", None, "c", 10)

    # büyük üçgenler (sağda)
    x0 = 545
    sO = 380 / max(r["u2"], r["cu2i"])
    ctx.text(x0, 92, _tr(ctx, "Çıkış hız üçgeni", "Outlet velocity triangle"), None, "l", 10.5, "ink", True)
    O = (x0 + 10, 250)
    triangle(ctx, O, sO, r["u2"], r["cu2"], r["cm2"], ("u2", "c2", "w2", "cu2", "cm2", "alpha2"),
             ("u₂", "c₂", "w₂", "c_u2", "c_m2", "α₂"), cu_inf=r["cu2i"], beta_label="β₂")
    sI = min(380 / r["u1"], 160 / max(r["c1"], 1e-6))
    ctx.text(x0, 340, _tr(ctx, "Giriş hız üçgeni", "Inlet velocity triangle"), None, "l", 10.5, "ink", True)
    Oi = (x0 + 10, 330 + 60 + min(r["c1"] * sI, 160))
    triangle(ctx, Oi, sI, r["u1"], 0.0, r["c1"], ("u1", "c1", "w1", None, None, None), ("u₁", "c₁", "w₁", "", "", "90°"),
             beta_key="beta1", beta_label="β₁")
    ctx.text(x0, 600, f"H = {ctx.val('H')}   ·   P = {ctx.val('P')}", "H", "l", 10.5, "ink")

    Ub, Cb = (O[0] + r["u2"] * sO, O[1]), (O[0] + r["cu2"] * sO, O[1] - r["cm2"] * sO)
    ctx.part("u2", O[0] + r["u2"] * sO * 0.75, O[1], O[0] + r["u2"] * sO * 0.75, O[1] + 60)
    ctx.part("c2", (O[0] + Cb[0]) / 2, (O[1] + Cb[1]) / 2, (O[0] + Cb[0]) / 2 - 30, O[1] - 75)
    ci = (O[0] + r["cu2i"] * sO, O[1] - r["cm2"] * sO)
    ctx.part("w2", (Ub[0] + ci[0]) / 2, (Ub[1] + ci[1]) / 2, (Ub[0] + ci[0]) / 2 + 50, O[1] - 85)
    ctx.part("cu2", (O[0] + Cb[0]) / 2, O[1] + 26, (O[0] + Cb[0]) / 2 - 60, O[1] + 70)
    ctx.part("cm2", Cb[0], (Cb[1] + O[1]) / 2, Cb[0] + 40, O[1] - 110)
    ctx.part("alpha2", O[0] + 46, O[1] - 6, O[0] - 20, O[1] - 60)
    Ui = (Oi[0] + r["u1"] * sI, Oi[1])
    Ci_ = (Oi[0], Oi[1] - r["c1"] * sI)
    ctx.part("u1", Oi[0] + r["u1"] * sI * 0.6, Oi[1], Oi[0] + r["u1"] * sI * 0.6, Oi[1] + 40)
    ctx.part("c1", Oi[0], (Oi[1] + Ci_[1]) / 2, Oi[0] - 45, (Oi[1] + Ci_[1]) / 2)
    ctx.part("w1", (Ui[0] + Ci_[0]) / 2, (Ui[1] + Ci_[1]) / 2, (Ui[0] + Ci_[0]) / 2 + 40, Ci_[1] - 30)
    ctx.part("beta1", Ui[0] - 40, Ui[1] - 8, Ui[0] + 30, Ui[1] - 50)
    ctx.part("H", x0 + 4, 600, x0 - 40, 560)


# ---------------------------------------------------------------- çalışma noktası
def point(ctx):
    v, r = ctx.v, ctx.r
    mode = round(v["mode"])
    ox, oy, W, Hh = 120, 540, 720, 430
    qmax = 1.5 * max(r["Qop"], v["Qn"] * (2 if mode == 2 else 1))
    h0 = pump_head(0, v, mode)
    hmax = 1.15 * max(h0, sys_head(qmax, v) if sys_head(qmax, v) < 2 * h0 else h0)
    X = lambda q: ox + W * q / qmax
    Y = lambda h: oy - Hh * h / hmax
    if ctx.axes:
        for h in nice(0, hmax, 5)[1:]:
            ctx.line(ox, Y(h), ox + W, Y(h), kind="faint", style=Qt.PenStyle.DotLine)
    ctx.arrow(ox, oy, ox + W + 30, oy, None, "dim", 9)
    ctx.arrow(ox, oy, ox, oy - Hh - 30, None, "dim", 9)
    ctx.text(ox + W + 36, oy, "Q", None, "l", 10)
    ctx.text(ox, oy - Hh - 42, "H", None, "c", 10)
    for q in nice(0, qmax, 6):
        ctx.text(X(q), oy + 16, fmt(q, ctx.is_tr), None, "c", 8.5)
    for h in nice(0, hmax, 5):
        ctx.text(ox - 10, Y(h), fmt(h, ctx.is_tr), None, "r", 8.5)
    ctx.text(ox + W / 2, oy + 38, "m³/h", None, "c", 9)
    ctx.text(ox - 46, oy - Hh / 2, "m", None, "c", 9)
    N = 80
    pts = []
    for i in range(N + 1):
        q = qmax * i / N
        h = pump_head(q, v, mode)
        if h < 0:
            break
        pts.append((X(q), Y(h)))
    ctx.poly(pts, "H0", "ink")
    if mode != 1:                                  # tek pompa eğrisi (kıyas)
        p1 = []
        for i in range(N + 1):
            q = qmax * i / N
            h = pump_head(q, v, 1)
            if h < 0:
                break
            p1.append((X(q), Y(h)))
        ctx.poly(p1, None, "faint", style=Qt.PenStyle.DashLine)
        ctx.text(p1[-1][0] + 6, p1[-1][1] - 10, _tr(ctx, "tek pompa", "single pump"), None, "l", 9)
    sp = [(X(qmax * i / N), Y(min(sys_head(qmax * i / N, v), hmax * 1.05))) for i in range(N + 1)]
    ctx.poly(sp, "hv", "ink")
    ctx.text(sp[-1][0] - 6, sp[-1][1] - 12, _tr(ctx, "sistem", "system"), "hv", "r", 9.5)
    ctx.text(pts[len(pts) // 3][0], pts[len(pts) // 3][1] - 14, _tr(ctx, "pompa", "pump"), "H0", "c", 9.5)
    # verim eğrisi (sağ eksen 0..1)
    ep = [(X(qmax * i / N), oy - Hh * 0.9 * pump_eta(qmax * i / N, v, mode)) for i in range(N + 1)]
    ep = [p for p in ep if p[1] < oy - 0.5]
    if ep:
        ctx.poly(ep, "eta_op", "faint", style=Qt.PenStyle.DashDotLine)
        ctx.text(ep[len(ep) // 2][0], ep[len(ep) // 2][1] - 12, "η", "eta_op", "c", 10)
    # H_st, h_v
    ctx.line(ox, Y(v["Hst"]), ox + W, Y(v["Hst"]), "Hst", "faint", style=Qt.PenStyle.DashLine)
    ctx.text(ox + W - 4, Y(v["Hst"]) + 12, "H_st", "Hst", "r", 9.5)
    qn = v["Qn"]
    ctx.line(X(qn), Y(v["Hst"]), X(qn), Y(sys_head(qn, v)), "hv", "line", w=2.4 if ctx.on("hv") else 1.0)
    ctx.text(X(qn) + 6, (Y(v["Hst"]) + Y(sys_head(qn, v))) / 2, "h_v", "hv", "l", 9.5)
    ctx.text(ox + 6, Y(h0) - 10, "H₀", "H0", "l", 9.5)
    # çalışma noktası
    q, h = r["Qop"], r["Hop"]
    ctx.line(X(q), Y(h), X(q), oy, "Qop", "dim", style=Qt.PenStyle.DashLine, w=2 if ctx.on("Qop") else None)
    ctx.line(X(q), Y(h), ox, Y(h), "Hop", "dim", style=Qt.PenStyle.DashLine, w=2 if ctx.on("Hop") else None)
    ctx.circle(X(q), Y(h), 7, None, "ink", "ink")
    ctx.text(X(q) + 12, Y(h) - 16, _tr(ctx, "çalışma noktası", "duty point"), None, "l", 10, "ink", True)
    ctx.text(X(q), oy - 12, "Q", "Qop", "l", 9.5)
    ctx.text(ox + 6, Y(h) - 10, "H", "Hop", "l", 9.5)
    yeta = oy - Hh * 0.9 * r["eta_op"]
    ctx.circle(X(q), yeta, 4.5, "eta_op", "dim", "bg")
    ctx.text(ox + W, oy - Hh - 20, f"{ctx.val('mode')}  ·  P = {ctx.val('P')}", None, "r", 10)

    ctx.part("H0", ox, Y(h0), ox + 60, Y(h0) - 40)
    ctx.part("Hst", ox + W * 0.82, Y(v["Hst"]), ox + W * 0.82, Y(v["Hst"]) + 50)
    ctx.part("hv", X(qn), (Y(v["Hst"]) + Y(sys_head(qn, v))) / 2, X(qn) - 60, Y(v["Hst"]) + 60)
    ctx.part("Qop", X(q), oy, X(q) + 40, oy - 50)
    ctx.part("Hop", ox + 40, Y(h), ox + 70, Y(h) + 45)
    ctx.part("eta_op", X(q), yeta, X(q) + 60, yeta + 40)


# ---------------------------------------------------------------- özgül hız ve NPSH
def nq(ctx):
    v, r = ctx.v, ctx.r
    # şema: emme deposu, pompa, emme borusu
    scale = 34.0                                     # px / m
    yl = 470                                         # su yüzeyi
    yp = yl - v["zs"] * scale                        # pompa ekseni
    yp = min(max(yp, 150), 560)
    tx0, tx1 = 70, 330
    ctx.rect(tx0, yl, tx1 - tx0, 590 - yl, "zs", "faint", "bg2")
    ctx.poly([(tx0, min(yl, yp) - 50), (tx0, 590), (tx1, 590), (tx1, min(yl, yp) - 50)], None, "line")
    for i in range(3):
        ctx.line(tx0 + 90 + 30 * i, yl, tx0 + 104 + 30 * i, yl, None, "line")
    ctx.text(tx0 + 50, yl - 34, "p₀", None, "c", 10)
    for k in range(3):
        x = tx0 + 30 + 18 * k
        ctx.arrow(x, yl - 26, x, yl - 3, None, "dim", 7)
    xp = 470
    # emme borusu: depo içinden pompaya
    xs = 250
    ctx.poly([(xs, 560), (xs, yp), (xp - 40, yp)], "hs", "ink")
    ctx.circle(xp, yp, 40, "nq", "line", "fill")
    ctx.circle(xp, yp, 13, "nq", "line", "bg")
    ctx.poly([(xp + 32, yp - 24), (xp + 32, 100)], None, "ink")
    ctx.arrow(xs, 545, xs, 520, None, "dim", 8)
    # z_s ölçüsü
    xd = 410
    ctx.line(xp - 44, yp, xd - 8, yp, None, "faint")
    ctx.ext(tx1, yl, xd + 8, yl, "zs")
    if abs(yl - yp) > 2:
        ctx.dim(xd, yl, xd, yp, "z_s", "zs", side=1)
    ctx.text(xp + 52, yp + 4, _tr(ctx, "pompa", "pump"), None, "l", 9.5)

    # NPSH sütunu
    bx, bw, base = 640, 70, 560
    s = 380 / max(r["hp"], 1e-6)
    top = base - r["hp"] * s
    ctx.text(bx + bw / 2, top - 22, "(p₀ − p_v)/ρg", None, "c", 9.5)
    ctx.rect(bx, top, bw, r["hp"] * s, None, "faint", "bg2")
    y = top
    for key, hgt, lab in (("zs", v["zs"], "z_s"), ("hs", v["hs"], "h_s")):
        hh = hgt * s
        if abs(hh) > 0.5:
            ctx.rect(bx, y, bw, hh, key, "line", "fill")
            ctx.text(bx + bw / 2, y + hh / 2, lab, key, "c", 9.5)
            y += hh
    ya = base - r["NPSHa"] * s
    ctx.rect(bx, ya, bw, max(r["NPSHa"], 0) * s, "NPSHa", "ink", "fill")
    ctx.text(bx + bw / 2, (ya + base) / 2, "NPSH_m", "NPSHa", "c", 9.5)
    yr = base - v["NPSHr"] * s
    ctx.line(bx - 30, yr, bx + bw + 120, yr, "NPSHr", "ink", style=Qt.PenStyle.DashLine, w=2.4 if ctx.on("NPSHr") else 1.4)
    ctx.text(bx + bw + 124, yr, "NPSH_g", "NPSHr", "l", 9.5)
    ctx.line(bx - 30, base, bx + bw + 30, base, None, "line")
    if ctx.dims or ctx.on("margin"):
        xm = bx + bw + 40
        if abs(ya - yr) > 4:
            ctx.dim(xm, yr, xm, ya, "Δ", "margin", side=-1)
    ctx.text(bx + bw / 2, base + 40, ctx.val("state"), "margin", "c", 10, "ink", True)
    # n_q ölçeği
    qx0, qx1, qy = 540, 960, 70
    nmax = 200.0
    Xq = lambda q: qx0 + (qx1 - qx0) * min(q, nmax) / nmax
    for a, b, lab in ((0, 35, _tr(ctx, "radyal", "radial")), (35, 80, _tr(ctx, "karışık", "mixed")),
                      (80, nmax, _tr(ctx, "eksenel", "axial"))):
        ctx.rect(Xq(a), qy - 8, Xq(b) - Xq(a), 16, None, "faint", "bg2" if a == 35 else "fill")
        ctx.text((Xq(a) + Xq(b)) / 2, qy + 22, lab, None, "c", 9)
    ctx.poly([(Xq(r["nq"]), qy - 9), (Xq(r["nq"]) - 7, qy - 23), (Xq(r["nq"]) + 7, qy - 23)], "nq", "ink", True, fill="fill")
    ctx.text(Xq(r["nq"]), qy - 32, ctx.lab("nq"), "nq", "c", 9.5)

    ctx.part("zs", xd, (yl + yp) / 2, xd + 40, (yl + yp) / 2 + 60)
    ctx.part("hs", xs, (yp + 560) / 2, xs - 60, (yp + 560) / 2 + 40)
    ctx.part("nq", xp + 28, yp + 28, xp + 80, yp + 80)
    ctx.part("NPSHa", bx + bw, (ya + base) / 2, bx + bw + 70, base - 20)
    ctx.part("NPSHr", bx + bw + 100, yr, bx + bw + 150, yr - 50)
    ctx.part("margin", bx + bw + 40, (ya + yr) / 2, bx + bw + 100, (ya + yr) / 2 + 20)


# ---------------------------------------------------------------- Pelton
def pelton(ctx):
    v, r = ctx.v, ctx.r
    zb = int(max(12, min(30, r["zb"])))
    cx, cy, R = 250, 290, 190
    ctx.circle(cx, cy, R * 0.62, "D", "line", "fill")
    ctx.circle(cx, cy, 0.1 * R, None, "line", "bg")
    ctx.circle(cx, cy, R, "D", "center")
    for k in range(zb):
        a = math.radians(-90 + 360 * k / zb)
        # kepçe: dış yarıya taşan yuvarlak uçlu dil (çatallı)
        tx, ty = -math.sin(a), math.cos(a)
        rx, ry = math.cos(a), math.sin(a)
        pts = []
        for j in range(13):
            t = math.pi * j / 12
            px = (R + 0.02 * R) * rx + 0.11 * R * math.cos(t) * tx + 0.16 * R * math.sin(t) * rx
            py = (R + 0.02 * R) * ry + 0.11 * R * math.cos(t) * ty + 0.16 * R * math.sin(t) * ry
            pts.append((cx + px, cy - py))
        root = [(cx + 0.6 * R * rx + 0.06 * R * tx, cy - (0.6 * R * ry + 0.06 * R * ty)),
                (cx + 0.6 * R * rx - 0.06 * R * tx, cy - (0.6 * R * ry - 0.06 * R * ty))]
        ctx.poly([root[0]] + pts + [root[1]], "w2" if k == 0 else None, "line", True, fill="fill")
    if ctx.axes:
        ctx.line(cx - R - 40, cy, cx + R + 40, cy, kind="center")
        ctx.line(cx, cy - R - 40, cx, cy + R + 40, kind="center")
    # nozul ve jet: çarkın altında, sağa doğru, kepçe dairesine teğet
    yj = cy + R
    dj = max(6, min(26, 2 * R / max(r["Ddj"], 1)))
    ctx.poly([(20, yj - dj * 1.6), (95, yj - dj * 0.6), (95, yj + dj * 0.6), (20, yj + dj * 1.6)], "dj", "line", True,
             fill="fill")
    jet = QPainterPath()
    jet.addRect(QRectF(95, yj - dj / 2, cx - 95, dj))
    ctx.path(jet, "c1", "bg2", "dim")
    ctx.arrow(110, yj + dj / 2 + 14, 180, yj + dj / 2 + 14, "c1", "ink", 9)
    ctx.text(145, yj + dj / 2 + 28, "c₁", "c1", "c", 10)
    # çevresel hız
    ctx.arrow(cx, yj + 34, cx + 70, yj + 34, "u", "ink", 9)
    ctx.text(cx + 35, yj + 48, "u", "u", "c", 10)
    arc = QPainterPath()
    Rr = R + 30
    arc.arcMoveTo(QRectF(cx - Rr, cy - Rr, 2 * Rr, 2 * Rr), 20)
    arc.arcTo(QRectF(cx - Rr, cy - Rr, 2 * Rr, 2 * Rr), 20, 40)
    ctx.path(arc, None, None, "dim")
    a0 = math.radians(20)
    ctx.head(cx + Rr * math.cos(a0 + 0.1), cy - Rr * math.sin(a0 + 0.1), cx + Rr * math.cos(a0), cy - Rr * math.sin(a0),
             None, "dim", 9)
    # çap ölçüsü
    ctx.dim(cx - R, cy - R - 26, cx + R, cy - R - 26, ctx.lab("D"), "D", side=-1)
    ctx.ext(cx - R, cy, cx - R, cy - R - 32, "D")
    ctx.ext(cx + R, cy, cx + R, cy - R - 32, "D")

    # hız üçgenleri (sağda)
    x0 = 520
    s = 380 / r["c1"]
    ctx.text(x0, 92, _tr(ctx, "Giriş: c₁ = u + w₁ (aynı doğrultuda)", "Inlet: c₁ = u + w₁ (collinear)"), None, "l", 10.5,
             "ink", True)
    y1 = 150
    O = (x0 + 10, y1)
    vec(ctx, O, (O[0] + r["c1"] * s, y1), "c1", "c₁", side=-1)
    vec(ctx, (O[0], y1 + 26), (O[0] + r["u"] * s, y1 + 26), "u", "u", side=1)
    vec(ctx, (O[0] + r["u"] * s, y1 + 26), (O[0] + r["c1"] * s, y1 + 26), "w1", "w₁", side=1)
    ctx.text(x0, 280, _tr(ctx, "Çıkış: c₂ = u + w₂", "Outlet: c₂ = u + w₂"), None, "l", 10.5, "ink", True)
    th = math.radians(180 - v["beta2"])
    O2 = (x0 + 30 + r["w2"] * s * math.cos(th), 470)
    U2 = (O2[0] + r["u"] * s, O2[1])
    W2 = (U2[0] - r["w2"] * s * math.cos(th), U2[1] - r["w2"] * s * math.sin(th))
    vec(ctx, O2, U2, "u", "u", side=1)
    vec(ctx, U2, W2, "w2", "w₂", side=1)
    vec(ctx, O2, W2, "c2", "c₂", side=-1, kind="dim")
    b = math.degrees(math.atan2(-(W2[1] - U2[1]), W2[0] - U2[0]))
    angle_arc(ctx, U2, 44, b, 180, None, f"{180 - v['beta2']:.0f}°")
    ctx.text(x0, 560, f"P = {ctx.val('P')}   ·   η_h = {ctx.val('eta')}", "P", "l", 10.5, "ink")

    ctx.part("D", cx + R * 0.7, cy - R * 0.7, cx + R + 30, cy - R - 10)
    ctx.part("c1", O[0] + r["c1"] * s * 0.8, y1, O[0] + r["c1"] * s * 0.8 + 20, y1 - 45)
    ctx.part("u", O[0] + r["u"] * s * 0.5, y1 + 26, O[0] + r["u"] * s * 0.5 - 30, y1 + 75)
    ctx.part("w1", O[0] + (r["u"] + r["c1"]) * s * 0.5, y1 + 26, O[0] + (r["u"] + r["c1"]) * s * 0.5 + 30, y1 + 75)
    ctx.part("w2", (U2[0] + W2[0]) / 2, (U2[1] + W2[1]) / 2, (U2[0] + W2[0]) / 2 + 60, W2[1] - 30)
    ctx.part("c2", (O2[0] + W2[0]) / 2, (O2[1] + W2[1]) / 2, (O2[0] + W2[0]) / 2 - 50, W2[1] - 40)
    ctx.part("dj", 60, yj + dj * 1.2, 40, yj + 70)
    ctx.part("P", x0 + 4, 560, x0 - 40, 520)


TURBO_DIAGRAMS = {
    "pump_euler": (euler, ["u2", "w2", "c2", "cu2", "cm2", "alpha2", "u1", "w1", "c1", "beta1", "H"]),
    "pump_point": (point, ["H0", "Hst", "hv", "Qop", "Hop", "eta_op"]),
    "pump_nq": (nq, ["zs", "hs", "nq", "NPSHa", "NPSHr", "margin"]),
    "pelton": (pelton, ["D", "c1", "u", "w1", "w2", "c2", "dj", "P"]),
}
