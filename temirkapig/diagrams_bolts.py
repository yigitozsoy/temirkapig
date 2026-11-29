"""Cıvata bağlantılarının 2B teknik çizimleri (diagrams.py ile aynı Ctx, 1000 × 620 alan).

Kesitte cıvata, somun ve pul taranmaz (TS / ISO 128); sıkıştırılan parçalar taranır."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc.bolts import Thread


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _sel(ctx, *keys):
    """Seçili anahtar keys içindeyse onu döndürür (bir şekil birden çok anahtarla vurgulansın)."""
    return ctx.sel if ctx.sel in keys else None


def _plate(ctx, x0, y0, x1, y1, holes=(), key=None, hatch=12):
    """Taranmış levha kesiti; holes: (x, genişlik) delikler."""
    path = QPainterPath()
    path.addRect(QRectF(x0, y0, x1 - x0, y1 - y0))
    for hx, hw in holes:
        cut = QPainterPath()
        cut.addRect(QRectF(hx - hw / 2, y0 - 1, hw, y1 - y0 + 2))
        path = path.subtracted(cut)
    ctx.path(path, key, "fill", "line")
    ctx.hatch(path, key, hatch)
    return path


def _hex_side(ctx, x, y0, y1, w, key=None, chamfer_top=True):
    """Altıgen başın / somunun yandan görünüşü: pahlı dikdörtgen ve iki yüz çizgisi."""
    c = 0.12 * w
    top, bot = min(y0, y1), max(y0, y1)
    if chamfer_top:
        pts = [(x - w / 2, bot), (x - w / 2, top + c * 0.6), (x - w / 2 + c, top), (x + w / 2 - c, top),
               (x + w / 2, top + c * 0.6), (x + w / 2, bot)]
    else:
        pts = [(x - w / 2, top), (x - w / 2, bot - c * 0.6), (x - w / 2 + c, bot), (x + w / 2 - c, bot),
               (x + w / 2, bot - c * 0.6), (x + w / 2, top)]
    ctx.poly(pts, key, "line", closed=True, fill="fill")
    for fx in (-w / 4, w / 4):
        ctx.line(x + fx, top + 1.5, x + fx, bot - 1.5, key, "faint")


def _bolt(ctx, x, y_top, y_bot, T, sc, shank=None, head=None, nut=None, washer=None):
    """Düşey cıvata: baş üstte, somun altta. y_top / y_bot sıkıştırılan paketin yüzleri. Konumları döndürür."""
    d, s, k, m, hw, dw = T.d * sc, T.s * sc, T.k * sc, T.m * sc, T.hw * sc, T.dwo * sc
    yh = y_top - hw - k
    yn = y_bot + hw
    ye = yn + m + max(2.5 * T.P * sc, 0.35 * d)
    ctx.rect(x - d / 2, y_top - hw - 0.5, d, ye - y_top + hw, shank, "line", "fill")
    # diş: dişli bölüm somun tarafında (b ≈ 2d + 6)
    yb = max(y_top, ye - (2 * T.d + 6) * sc)
    for sx in (-1, 1):
        ctx.line(x + sx * T.d3 / 2 * sc, yb, x + sx * T.d3 / 2 * sc, ye, shank, "faint")
    ctx.line(x - d / 2, yb, x + d / 2, yb, shank, "faint")
    ctx.poly([(x - d / 2, ye - 0.12 * d), (x - d / 2 + 0.12 * d, ye), (x + d / 2 - 0.12 * d, ye), (x + d / 2, ye - 0.12 * d)],
             shank, "line")
    ctx.rect(x - dw / 2, y_top - hw, dw, hw, washer, "line", "fill")
    ctx.rect(x - dw / 2, y_bot, dw, hw, washer, "line", "fill")
    _hex_side(ctx, x, yh, y_top - hw, s, head, True)
    _hex_side(ctx, x, yn, yn + m, s, nut, False)
    return {"yh": yh, "yn": yn, "yne": yn + m, "ye": ye, "d": d, "s": s}


def _torque_arc(ctx, x, y, rx, key, ry=9.0):
    """Başın üstünde dönme oku (sıkma momenti)."""
    path = QPainterPath()
    rect = QRectF(x - rx, y - ry, 2 * rx, 2 * ry)
    path.arcMoveTo(rect, 200)
    path.arcTo(rect, 200, 250)
    ctx.path(path, key, None, "ink")
    a = math.radians(200 + 250)
    ex, ey = x + rx * math.cos(a), y - ry * math.sin(a)
    ctx.head(ex - 8, ey - 3, ex, ey, key, "ink", 9)
    return x - rx, y


def _arc_dim(ctx, cx, cy, R, a0, a1, label, key):
    """Yay ölçüsü (derece, matematik yönü)."""
    if not (ctx.dims or ctx.on(key)):
        return
    path = QPainterPath()
    rect = QRectF(cx - R, cy - R, 2 * R, 2 * R)
    path.arcMoveTo(rect, a0)
    path.arcTo(rect, a0, a1 - a0)
    ctx.path(path, key, None, "dim")
    for a, sg in ((a0, 1), (a1, -1)):
        r = math.radians(a)
        px, py = cx + R * math.cos(r), cy - R * math.sin(r)
        tx, ty = -math.sin(r) * sg, -math.cos(r) * sg            # yay boyunca içe doğru
        ctx.head(px + tx * 10, py + ty * 10, px, py, key, "dim", 9)
    am = math.radians((a0 + a1) / 2)
    ctx.text(cx + (R + 22) * math.cos(am), cy - (R + 22) * math.sin(am), label, key, size=9.5)


# ---------------------------------------------------------------- öngerilmeli flanş
def flange(ctx):
    v, r = ctx.v, ctx.r
    T = Thread(v["d"])
    Dc, Db, lk = v["Dc"], v["Db"], v["lk"]
    Ro = Db / 2 + 0.9 * T.s + 0.2 * T.d
    ri = 0.42 * Dc
    sc = min(420 / Ro, 340 / (lk + T.k + T.m + 2 * T.hw + 3 * T.P + 0.1 * Dc))
    x0, yj = 60, 320
    h2 = lk / 2 * sc
    yt, yb = yj - h2, yj + h2
    xb = x0 + Db / 2 * sc
    xo = x0 + Ro * sc
    dh = T.dh * sc
    tp = max(0.05 * Dc, 3) * sc
    # basınçlı akışkan, boru
    fluid = QPainterPath()
    fluid.addRect(QRectF(x0, yj, ri * sc, 590 - yj))
    ctx.path(fluid, "F", "bg2", "faint")
    _plate(ctx, x0 + ri * sc, yb - 0.5, x0 + ri * sc + tp, 590, key=None, hatch=9)
    # kapak (kör flanş) ve alt flanş
    _plate(ctx, x0, yt, xo, yj, [(xb, dh)])
    _plate(ctx, x0 + ri * sc, yj, xo, yb, [(xb, dh)])
    # conta
    g1 = min(Dc - ri, Db / 2 - T.dh / 2 - 0.5)
    ctx.rect(x0 + ri * sc, yj - 2.5, (g1 - ri) * sc, 5, "Fk", "ink", "line")
    if ctx.axes:
        ctx.line(x0, yt - 50, x0, 600, kind="center")
        ctx.line(xb, yt - (T.k + T.hw) * sc - 22, xb, yb + (T.m + T.hw + 3 * T.P) * sc + 22, kind="center")
    # basınç okları
    n_ar = 5
    for i in range(n_ar):
        x = x0 + ri * sc * (i + 0.5) / n_ar
        ctx.arrow(x, yj + 78, x, yj + 4, "F", "dim", 9)
    ctx.text(x0 + ri * sc * 0.5, yj + 100, "p", "F", size=12, color="ink")
    B = _bolt(ctx, xb, yt, yb, T, sc, shank=_sel(ctx, "Fon", "Fmax", "sig"), head=_sel(ctx, "Fmax", "MA"),
              nut=_sel(ctx, "MA"))
    # işletme kuvveti: cıvatayı iki uçtan çeker
    ctx.arrow(xb, B["yh"] - 8, xb, B["yh"] - 58, "Fi", "ink", 11)
    ctx.arrow(xb, B["ye"] + 8, xb, B["ye"] + 58, "Fi", "ink", 11)
    ctx.text(xb + 12, B["yh"] - 44, "F_i", "Fi", "l", 10)
    tx, ty = _torque_arc(ctx, xb, B["yh"] - 2, B["s"] * 0.75, "MA")
    ctx.text(tx - 8, ty - 14, "M_A", "MA", "r", 10)
    # sıkıştırma boyu
    xd = xo + 26
    ctx.ext(xo + 4, yt, xd + 6, yt, "lk")
    ctx.ext(xo + 4, yb, xd + 6, yb, "lk")
    ctx.dim(xd, yt, xd, yb, "l_k", "lk", side=-1)

    # kuvvet-uzama diyagramı
    ox, oy, Wd, Hd = 650, 560, 300, 370
    cc, cp, Fon, Fi, Fk, Fmax = r["cc"], r["cp"], r["Fon"], r["Fi"], r["Fk"], r["Fmax"]
    lc, lp, dl = Fon / cc, Fon / cp, Fi / (cc + cp)
    sx, sy = Wd / (lc + lp), Hd / Fmax
    P = lambda lam, f: (ox + lam * sx, oy - f * sy)
    ctx.text(ox, oy - Hd - 50, _tr(ctx, "Kuvvet-uzama diyagramı", "Force–elongation diagram"), None, "l", 10.5,
             "ink", True)
    ctx.arrow(ox, oy, ox + Wd + 30, oy, None, "dim", 9)
    ctx.arrow(ox, oy, ox, oy - Hd - 26, None, "dim", 9)
    ctx.text(ox + Wd + 36, oy, "λ", None, "l", 10)
    ctx.text(ox - 8, oy - Hd - 30, "F", None, "r", 10)
    A, Bp, C, D = P(lc, Fon), P(lc + lp, 0), P(lc + dl, Fmax), P(lc + dl, Fk)
    ctx.line(ox, oy, *A, None, "ink", w=2.0)
    ctx.line(*A, *C, None, "ink", w=2.0)
    ctx.line(*A, *Bp, None, "ink", w=2.0)
    ctx.line(*C, *P(lc + 2.2 * dl, Fon + 2.2 * dl * cc), None, "faint", style=Qt.PenStyle.DashLine)
    ctx.line(A[0], A[1], A[0], oy, "Fon", "faint", style=Qt.PenStyle.DashLine)
    ctx.line(A[0] - 6, A[1], ox, A[1], "Fon", "faint", style=Qt.PenStyle.DotLine)
    ctx.text(ox - 8, A[1], "F_ön", "Fon", "r", 9.5)
    ctx.line(C[0] + 0.5, oy, D[0] + 0.5, D[1], "Fk", "line", w=2.2)
    ctx.text(D[0] + 8, (oy + D[1]) / 2, "F_k", "Fk", "l", 9.5)
    ctx.line(*D, *C, "Fi", "line", w=2.2)
    ctx.text(D[0] + 8, (D[1] + C[1]) / 2 + 14, "F_i", "Fi", "l", 9.5)
    ctx.line(C[0], A[1], *C, "Phi", "ink", w=3.0 if ctx.on("Phi") else 1.2)
    ctx.text(C[0] - 8, (A[1] + C[1]) / 2, "Φ·F_i", "Phi", "r", 9.5)
    ctx.line(C[0] - 4, C[1], ox, C[1], "Fmax", "faint", style=Qt.PenStyle.DotLine)
    ctx.text(ox - 8, C[1], "F_max", "Fmax", "r", 9.5)
    ctx.text((ox + A[0]) / 2 - 12, (oy + A[1]) / 2 - 10, _tr(ctx, "cıvata c_c", "bolt c_c"), None, "r", 9.5)
    ctx.text((A[0] + Bp[0]) / 2 + 12, (A[1] + oy) / 2 - 6, _tr(ctx, "flanş c_p", "flange c_p"), None, "l", 9.5)
    ctx.text(A[0], oy + 16, "λ_c", None, "c", 9)
    ctx.text(Bp[0], oy + 16, "λ_c + λ_p", None, "c", 9)

    gx = x0 + (ri + g1) / 2 * sc
    ctx.part("F", x0 + ri * sc * 0.3, yj + 50, x0 + ri * sc * 0.3, yj + 175)
    ctx.part("Fi", xb, B["yh"] - 40, xb + 70, B["yh"] - 70)
    ctx.part("Fon", xb + B["d"] / 2, yj - h2 * 0.4, xo + 95, yt - 34)
    ctx.part("Fk", gx, yj + 2, gx + 18, yb + 90)
    ctx.part("Fmax", C[0], C[1], C[0] + 70, C[1] - 40)
    ctx.part("Phi", C[0], (A[1] + C[1]) / 2, C[0] + 90, (A[1] + C[1]) / 2 + 10)
    ctx.part("sig", xb + B["d"] / 2, (B["yne"] + B["ye"]) / 2, xb + 80, B["ye"] + 40)
    ctx.part("MA", tx, ty, tx - 60, ty - 50)
    ctx.part("lk", xd, yj + h2 * 0.5, xd + 50, yb + 45)


# ---------------------------------------------------------------- gerekli cıvata sayısı
def count(ctx):
    v, r = ctx.v, ctx.r
    T = Thread(v["d"])
    Dc, Db = v["Dc"], v["Db"]
    n = int(r["n"])
    Ro = Db / 2 + 0.9 * T.s + 0.2 * T.d
    ri = 0.42 * Dc
    cx, cy = 300, 320
    sc = 240 / Ro
    ctx.circle(cx, cy, Ro * sc, None, "line", "fill")
    ctx.circle(cx, cy, Dc / 2 * sc, "F", "center", "bg2")
    ctx.circle(cx, cy, ri * sc, "F", "line")
    if ctx.axes:
        ctx.line(cx - Ro * sc - 25, cy, cx + Ro * sc + 25, cy, kind="center")
        ctx.line(cx, cy - Ro * sc - 25, cx, cy + Ro * sc + 25, kind="center")
    ctx.circle(cx, cy, Db / 2 * sc, None, "center")
    ctx.text(cx, cy, "p", "F", size=13, color="ink")
    # cıvatalar (üstten: altıgen baş, pul)
    s = T.s * sc
    for k in range(n):
        a = 90 - 360 * k / n
        bx, by = cx + Db / 2 * sc * math.cos(math.radians(a)), cy - Db / 2 * sc * math.sin(math.radians(a))
        key = "Fb" if k == 0 and ctx.on("Fb") else "n"
        ctx.circle(bx, by, T.dwo / 2 * sc, key, "faint", "bg")
        hexp = [(bx + s / math.sqrt(3) * math.cos(math.radians(a + 60 * j)),
                 by - s / math.sqrt(3) * math.sin(math.radians(a + 60 * j))) for j in range(6)]
        ctx.poly(hexp, key, "line", closed=True, fill="fill")
        ctx.circle(bx, by, T.d / 2 * 0.8 * sc, key, "faint")
    # adım yayı
    Rt = Ro * sc + 22
    _arc_dim(ctx, cx, cy, Rt, 90 - 360 / n, 90, ctx.lab("t"), "t")
    ctx.ext(*_p(cx, cy, Db / 2 * sc + s * 0.6, 90), *_p(cx, cy, Rt + 6, 90), "t")
    ctx.ext(*_p(cx, cy, Db / 2 * sc + s * 0.6, 90 - 360 / n), *_p(cx, cy, Rt + 6, 90 - 360 / n), "t")
    ctx.text(cx, cy + Ro * sc + 44, f"n = {n} × M{T.d}", "n", size=11, color="ink")

    # sağ: kuvvet çubukları ve aralık ölçeği
    x0, x1 = 660, 940
    Fm = max(r["Fb"], r["Fem"]) * 1.1
    for i, (key, sym) in enumerate((("Fb", "F_max"), ("Fem", "F_em"))):
        y = 140 + i * 50
        ctx.text(x0, y - 22, ctx.lab(key), key, "l", 9.5)
        ctx.rect(x0, y - 7, (x1 - x0) * r[key] / Fm, 14, key, "line", "bg2" if key == "Fem" else "fill")
    ctx.text(x0, 250, f"{_tr(ctx, 'kullanma', 'utilisation')} {ctx.val('u')}", None, "l", 9.5)

    tm = max(r["tmax"], r["t"]) * 1.2
    X = lambda t: x0 + (x1 - x0) * t / tm
    y = 360
    ctx.text(x0, y - 50, _tr(ctx, "cıvata aralığı t", "bolt pitch t"), None, "l", 10, "ink", True)
    band = QPainterPath()
    band.addRect(QRectF(X(r["tmin"]), y - 10, X(r["tmax"]) - X(r["tmin"]), 20))
    ctx.path(band, None, "bg2", "faint")
    ctx.line(x0, y, x1, y, None, "line")
    for key, lab in (("tmin", "3d"), ("tmax", "6d")):
        ctx.line(X(r[key]), y - 14, X(r[key]), y + 14, None, "line")
        ctx.text(X(r[key]), y + 26, lab, None, "c", 9)
    ctx.poly([(X(r["t"]), y - 2), (X(r["t"]) - 7, y - 16), (X(r["t"]) + 7, y - 16)], "t", "ink", True, fill="fill")
    ctx.text(X(r["t"]), y - 26, "t", "t", "c", 9.5)

    nm = max(r["nmax"], r["n"], r["nc"], r["ns"]) * 1.15
    N = lambda q: x0 + (x1 - x0) * q / nm
    y = 470
    ctx.text(x0, y - 50, _tr(ctx, "cıvata sayısı n", "number of bolts n"), None, "l", 10, "ink", True)
    ctx.line(x0, y, x1, y, None, "line")
    for key, lab, up in (("nc", "n_σ", True), ("ns", "n_s", False), ("nmax", "n_max", True)):
        ctx.line(N(r[key]), y - 8, N(r[key]), y + 8, None, "line")
        ctx.text(N(r[key]), y - 18 if up else y + 22, lab, None, "c", 9)
    ctx.poly([(N(n), y + 2), (N(n) - 7, y + 16), (N(n) + 7, y + 16)], "n", "ink", True, fill="fill")
    ctx.text(N(n), y + 30, "n", "n", "c", 9.5)

    a1 = 90 - 360 / n
    ctx.part("F", *_p(cx, cy, (ri + (Dc / 2 - ri) * 0.5) * sc, 215), *_p(cx, cy, Ro * sc + 70, 215))
    ctx.part("n", *_p(cx, cy, Db / 2 * sc + s * 0.5, a1 - 360 / n if n > 2 else a1), *_p(cx, cy, Ro * sc + 60,
                                                                                         a1 - 360 / n if n > 2 else a1))
    ctx.part("t", *_p(cx, cy, Rt, 90 - 180 / n), *_p(cx, cy, Rt + 50, 90 - 180 / n))
    ctx.part("Fb", *_p(cx, cy, Db / 2 * sc, 90), cx - 70, cy - Ro * sc - 50)
    ctx.part("Fem", x0 + (x1 - x0) * r["Fem"] / Fm, 190, x0 + (x1 - x0) * r["Fem"] / Fm + 30, 230)


def _p(cx, cy, R, deg):
    a = math.radians(deg)
    return cx + R * math.cos(a), cy - R * math.sin(a)


# ---------------------------------------------------------------- enine yüklü
def shear(ctx):
    v, r = ctx.v, ctx.r
    T = Thread(v["d"])
    n, m = max(1, round(v["n"])), max(1, round(v["m"]))
    nv = min(n, 4)
    tpl = max(1.1 * T.d, 6)
    e = 3 * T.d
    stack = (m + 1) * tpl
    sc = min(580 / ((nv - 1) * e + 6 * T.d), 330 / (stack + T.k + T.m + 2 * T.hw + 3 * T.P))
    xc = 470
    xs = [xc + (i - (nv - 1) / 2) * e * sc for i in range(nv)]
    gx0, gx1 = xs[0] - 2 * T.d * sc, xs[-1] + 2 * T.d * sc
    y0 = 300 - stack * sc / 2 + 10
    ys = [y0 + i * tpl * sc for i in range(m + 2)]
    dh = T.dh * sc
    for i in range(m + 1):
        right = i % 2 == 0
        xa, xb_ = (gx0, 880) if right else (90, gx1)
        _plate(ctx, xa, ys[i], xb_, ys[i + 1], [(x, dh) for x in xs], hatch=10 + 3 * (i % 2))
        ym = (ys[i] + ys[i + 1]) / 2
        if right:
            ctx.arrow(886, ym, 950, ym, "FQ", "ink", 11)
        else:
            ctx.arrow(84, ym, 20, ym, "FQ", "ink", 11)
    ctx.text(918, ys[0] - 10, "F_Q", "FQ", "c", 10)
    ctx.text(52, ys[1] + (ys[2] - ys[1]) / 2 - 18 if m >= 1 else ys[0], "F_Q", "FQ", "c", 10)
    # sürtünme okları, ara yüzlerde
    for j in range(1, m + 1):
        y = ys[j]
        upper_right = (j - 1) % 2 == 0
        sg = -1 if upper_right else 1
        xm = (xs[0] + (xs[1] if nv > 1 else gx1)) / 2
        ctx.arrow(xm - sg * 18, y - 5, xm + sg * 18, y - 5, "Fr", "dim", 8)
        ctx.arrow(xm + sg * 18, y + 5, xm - sg * 18, y + 5, "Fr", "dim", 8)
    Bs = []
    for i, x in enumerate(xs):
        Bs.append(_bolt(ctx, x, ys[0], ys[-1], T, sc, shank=_sel(ctx, "Fon", "sigv") if i == 0 else None,
                        head=_sel(ctx, "MA") if i == nv - 1 else None, nut=None))
        if ctx.axes:
            ctx.line(x, Bs[-1]["yh"] - 16, x, Bs[-1]["ye"] + 16, kind="center")
    # kesme düzlemi (geçme cıvata kıyası)
    B0 = Bs[0]
    ctx.line(xs[0] - B0["d"] / 2 - 8, ys[1], xs[0] + B0["d"] / 2 + 8, ys[1], "tq", "ink",
             style=Qt.PenStyle.DashLine, w=2.4 if ctx.on("tq") else 1.2)
    # öngerilme okları: baş ve somun parçayı sıkar
    for x in (xs[0],):
        ctx.arrow(x - B0["s"] / 2 - 20, B0["yh"] - 30, x - B0["s"] / 2 - 20, ys[0] - 4, "Fon", "dim", 9)
        ctx.arrow(x - B0["s"] / 2 - 20, B0["yne"] + 30, x - B0["s"] / 2 - 20, ys[-1] + 4, "Fon", "dim", 9)
    ctx.text(xs[0] - B0["s"] / 2 - 26, B0["yh"] - 36, "F_ön", "Fon", "r", 9.5)
    Bl = Bs[-1]
    tx, ty = _torque_arc(ctx, xs[-1], Bl["yh"] - 2, Bl["s"] * 0.75, "MA")
    ctx.text(tx - 8, ty - 14, "M_A", "MA", "r", 10)
    if n > nv:
        ctx.text(xc, 560, _tr(ctx, f"n = {n} (ilk {nv} çizildi)", f"n = {n} (first {nv} drawn)"), None, "c", 10)
    else:
        ctx.text(xc, 560, f"n = {n},  m = {m}", None, "c", 10)

    ctx.part("FQ", 930, (ys[0] + ys[1]) / 2, 930, ys[0] - 60)
    ctx.part("Fon", xs[0] - B0["s"] / 2 - 20, (B0["yh"] + ys[0]) / 2 - 6, xs[0] - B0["s"] / 2 - 90, B0["yh"] - 60)
    xm = (xs[0] + (xs[1] if nv > 1 else gx1)) / 2
    ctx.part("Fr", xm, ys[1] + 5, xm + 110, ys[-1] + 85)
    ctx.part("sigv", xs[0] + B0["d"] / 2, (B0["yne"] + B0["ye"]) / 2, xs[0] + 60, B0["ye"] + 60)
    ctx.part("MA", tx, ty, tx - 40, ty - 50)
    ctx.part("tq", xs[0] + B0["d"] / 2 + 8, ys[1], xs[0] - 90, ys[-1] + 90)


# ---------------------------------------------------------------- vida mekaniği
def torque(ctx):
    v, r = ctx.v, ctx.r
    T = Thread(v["d"])
    lk = 2.2 * T.d
    sc = min(330 / (lk + T.k + T.m + 2 * T.hw + 3 * T.P), 300 / (3 * T.s))
    xb, yj = 260, 300
    yt, yb = yj - lk / 2 * sc, yj + lk / 2 * sc
    dh = T.dh * sc
    w = 1.5 * T.s * sc
    _plate(ctx, xb - w, yt, xb + w, yj, [(xb, dh)])
    _plate(ctx, xb - w, yj, xb + w, yb, [(xb, dh)], hatch=15)
    B = _bolt(ctx, xb, yt, yb, T, sc, shank=_sel(ctx, "sigv", "Fon"), head=None, nut=_sel(ctx, "pn", "MG"))
    if ctx.axes:
        ctx.line(xb, B["yh"] - 30, xb, B["ye"] + 30, kind="center")
    # baş altı temas yüzü
    s, d = B["s"], B["d"]
    ctx.line(xb - s / 2, yt - T.hw * sc, xb + s / 2, yt - T.hw * sc, _sel(ctx, "MK", "pk"), "ink",
             w=3.0 if ctx.on("MK") or ctx.on("pk") else 1.4)
    for i in range(5):
        x = xb + s * (0.12 + 0.09 * i)
        ctx.arrow(x, yt - T.hw * sc - 16, x, yt - T.hw * sc - 2, "pk", "dim", 6)
    # somunda taşıyan dişler
    ym0, ym1 = B["yn"], B["yne"]
    z = max(2, int(round(T.m / T.P)))
    zig = []
    for i in range(z * 2 + 1):
        y = ym0 + (ym1 - ym0) * i / (2 * z)
        zig.append((xb - d / 2 + (0 if i % 2 == 0 else 0.6 * 0.541 * T.P * sc + 2), y))
    ctx.poly(zig, "pn", "line")
    ctx.poly([(2 * xb - x, y) for x, y in zig], "MG", "line")
    # öngerilme: cıvata çekmede
    ctx.arrow(xb, B["yh"] - 6, xb, B["yh"] - 48, "Fon", "ink", 10)
    ctx.arrow(xb, B["ye"] + 6, xb, B["ye"] + 48, "Fon", "ink", 10)
    ctx.text(xb + 12, B["ye"] + 36, "F_ön", "Fon", "l", 10)
    tx, ty = _torque_arc(ctx, xb, B["yh"] - 2, s * 0.75, "MA")
    ctx.text(tx - 8, ty - 14, "M_A", "MA", "r", 10)

    # vida açılımı (eğik düzlem), açılar abartılı
    phi, rho = math.radians(r["phi"]), math.radians(r["rho"])
    f = min(4.0, math.radians(58) / max(rho, 1e-3))
    ph, rh = math.atan(math.tan(phi) * f), math.atan(math.tan(rho) * f)
    ox, oy, Lb = 560, 520, 360
    hgt = Lb * math.tan(ph)
    ctx.text(ox, 130, _tr(ctx, "Vida açılımı (açılar abartılı)", "Unrolled thread (angles exaggerated)"), None, "l",
             10.5, "ink", True)
    ctx.poly([(ox, oy), (ox + Lb, oy), (ox + Lb, oy - hgt)], None, "line", closed=True, fill="fill")
    ctx.line(ox, oy, ox + Lb, oy - hgt, "phi", "ink", w=2.6 if ctx.on("phi") else 1.6)
    ctx.text(ox + Lb / 2, oy + 18, "π·d₂", None, "c", 10)
    ctx.text(ox + Lb + 12, oy - hgt / 2, "P", None, "l", 10)
    arc = QPainterPath()
    R = 70
    arc.arcMoveTo(QRectF(ox - R, oy - R, 2 * R, 2 * R), 0)
    arc.arcTo(QRectF(ox - R, oy - R, 2 * R, 2 * R), 0, math.degrees(ph))
    ctx.path(arc, "phi", None, "dim")
    ctx.text(ox + R + 12, oy - R * math.sin(ph / 2) - 2, "φ", "phi", "l", 10.5)
    # yük bloğu ve kuvvetler
    t = 0.55
    px, py = ox + Lb * t, oy - hgt * t
    ca, sa = math.cos(ph), math.sin(ph)
    bw, bh = 46, 30
    blk = [(px - ca * bw / 2, py + sa * bw / 2), (px + ca * bw / 2, py - sa * bw / 2),
           (px + ca * bw / 2 - sa * bh, py - sa * bw / 2 - ca * bh), (px - ca * bw / 2 - sa * bh, py + sa * bw / 2 - ca * bh)]
    ctx.poly(blk, None, "line", closed=True, fill="bg2")
    cxb, cyb = px - sa * bh / 2, py - ca * bh / 2
    ctx.arrow(cxb, cyb - 110, cxb, cyb - 4, "Fon", "ink", 11)
    ctx.text(cxb + 10, cyb - 100, "F_ön", "Fon", "l", 10)
    ctx.arrow(cxb - 150, cyb, cxb - sa * 0 - 26, cyb, "MG", "ink", 11)
    ctx.text(cxb - 140, cyb - 14, "H = F·tan(φ + ρ')", "MG", "l", 9.5)
    # normal ve bileşke (ρ' kadar dönük)
    L = 150
    nx, ny = sa, ca                                        # eğik düzleme dik (yukarı), ekranda y aşağı
    ctx.line(px, py, px + nx * L * 0.9, py - ny * L * 0.9, None, "faint", style=Qt.PenStyle.DashLine)
    ra = math.atan2(ny, nx) + rh                           # bileşke normale göre ρ' kadar geride
    ctx.line(px, py, px + math.cos(ra) * L, py - math.sin(ra) * L, "rho", "ink", w=2.4 if ctx.on("rho") else 1.4)
    ctx.text(px + math.cos(ra) * (L + 12), py - math.sin(ra) * (L + 12), "R", "rho", "c", 10)
    arc2 = QPainterPath()
    R2 = 60
    a0 = math.degrees(math.atan2(ny, nx))
    arc2.arcMoveTo(QRectF(px - R2, py - R2, 2 * R2, 2 * R2), a0)
    arc2.arcTo(QRectF(px - R2, py - R2, 2 * R2, 2 * R2), a0, math.degrees(rh))
    ctx.path(arc2, "rho", None, "dim")
    am = math.radians(a0 + math.degrees(rh) / 2)
    ctx.text(px + (R2 + 12) * math.cos(am), py - (R2 + 12) * math.sin(am), "ρ'", "rho", "c", 10.5)
    ctx.text(ox, oy + 50, _tr(ctx, "kendiliğinden çözülmez: ", "self-locking: ") + ctx.val("lock"), "phi", "l", 9.5)

    ctx.part("Fon", xb, B["ye"] + 30, xb - 60, B["ye"] + 70)
    ctx.part("MA", tx, ty, tx - 50, ty - 50)
    ctx.part("MG", cxb - 90, cyb, cxb - 120, cyb + 60)
    ctx.part("MK", xb - s / 2, yt - T.hw * sc, xb - s / 2 - 70, yt - T.hw * sc - 30)
    ctx.part("phi", ox + R * math.cos(ph / 2), oy - R * math.sin(ph / 2), ox + 40, oy + 90)
    ctx.part("rho", px + math.cos(ra) * L * 0.7, py - math.sin(ra) * L * 0.7,
             px + math.cos(ra) * L * 0.7 - 70, py - math.sin(ra) * L * 0.7 - 30)
    ctx.part("pk", xb + s * 0.35, yt - T.hw * sc - 10, xb + s / 2 + 80, yt - T.hw * sc - 60)
    ctx.part("pn", xb - d / 2, (ym0 + ym1) / 2, xb - s / 2 - 70, (ym0 + ym1) / 2 + 40)
    ctx.part("sigv", xb + d / 2, yj - lk / 4 * sc, xb + w + 60, yj - 20)


BOLT_DIAGRAMS = {
    "bolt_flange": (flange, ["F", "Fi", "Fon", "Fk", "Fmax", "Phi", "sig", "MA", "lk"]),
    "bolt_count": (count, ["F", "n", "t", "Fb", "Fem"]),
    "bolt_shear": (shear, ["FQ", "Fon", "Fr", "sigv", "MA", "tq"]),
    "bolt_torque": (torque, ["Fon", "MA", "MG", "MK", "phi", "rho", "pk", "pn", "sigv"]),
}
