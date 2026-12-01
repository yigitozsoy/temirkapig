"""Matematik ve Bilgisayar bölümünün 2B çizimleri: ölçüm serisi (sıra grafiği + histogram), belirsizlik payları,
sayısal integral (alan + yöntem parçaları), kök bulma (yinelemeler), doğrusal denklem takımı (genişletilmiş matris,
2×2'de doğruların kesişimi), özdeğerler (karmaşık düzlem + Gershgorin daireleri).

Kurallar diagrams.py'deki gibi: 1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar."""
import math

import numpy as np
from PyQt6.QtCore import Qt

from .calc import numeric as N
from .calc.base import fmt
from .calc.expr import compile_expr
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _title(ctx, x, y, s, align="l"):
    ctx.text(x, y, s, None, align, 10, "ink", True)


def _lab(ctx, key):
    if ctx.dims or ctx.on(key):
        return ctx.lab(key)
    return ctx.syms.get(key) or ctx.val(key)


def _range(lo, hi, pad=0.08):
    if hi - lo < 1e-12 * max(1.0, abs(hi)):
        d = max(abs(hi), 1.0) * 0.1
        return lo - d, hi + d
    d = (hi - lo) * pad
    return lo - d, hi + d


def _sample(f, a, b, n=400):
    x = np.linspace(a, b, n)
    try:
        with np.errstate(all="ignore"):
            y = np.broadcast_to(np.asarray(f(x=x), dtype=float), x.shape).astype(float)
    except Exception:                                   # noqa: BLE001
        y = np.full_like(x, np.nan)
    return x, y


def _curve(ctx, X, Y, xs, ys, key=None, kind="ink", ylo=None, yhi=None):
    """Sonlu parçaları ayrı ayrı çizer (tanımsız noktada kopar); ekranda y sınırına kırpar."""
    seg = []
    for x, y in list(zip(xs, ys)) + [(0.0, float("nan"))]:
        if math.isfinite(y):
            py = Y(y)
            if ylo is not None:
                py = min(max(py, yhi), ylo)
            seg.append((X(x), py))
            continue
        if len(seg) > 1:
            ctx.poly(seg, key, kind)
        seg = []


def _cross(ctx, x, y, s, key=None):
    ctx.line(x - s, y - s, x + s, y + s, key, "ink", w=2)
    ctx.line(x - s, y + s, x + s, y - s, key, "ink", w=2)


# ================================================================ ölçüm serisi
def meas_series(ctx):
    v, r = ctx.v, ctx.r
    x_all = [row[0] for row in v["data"]]
    mean, s, ci = r["mean"], r["s"], r["ci"]
    rej_set = []
    if r["nu"] < r["n"]:
        keep = [q for q in x_all]
        zc = r["zc"]
        m0, s0 = float(np.mean(keep)), float(np.std(keep, ddof=1))
        rej_set = [abs(q - m0) / s0 > zc if s0 > 0 else False for q in keep]
    else:
        rej_set = [False] * len(x_all)
    lo, hi = _range(min(min(x_all), mean - 3 * s), max(max(x_all), mean + 3 * s))

    # sıra grafiği
    x0, y0, x1, y1 = 90, 520, 560, 90
    n = len(x_all)
    X = linmap(0.5, n + 0.5, x0, x1)
    Y = linmap(lo, hi, y0, y1)
    xt = [k for k in range(1, n + 1) if n <= 20 or k % max(1, n // 10) == 0]
    chart(ctx, x0, y0, x1, y1, X, Y, xt, nice(lo, hi, 6), _tr(ctx, "ölçüm no", "reading no"), "x", 0, 5)
    ctx.rect(x0, Y(mean + s), x1 - x0, Y(mean - s) - Y(mean + s), "s", "faint", "bg2")
    ctx.rect(x0, Y(mean + ci), x1 - x0, Y(mean - ci) - Y(mean + ci), "ci", "dim", "hl_fill" if ctx.on("ci") else "fill")
    ctx.line(x0, Y(mean), x1, Y(mean), "mean", "ink", w=1.6)
    ctx.text(x1 + 6, Y(mean), "x̄", "mean", "l", 10, "ink", True)
    ctx.text(x1 + 6, Y(mean + s), "+s", "s", "l", 9)
    ctx.text(x1 + 6, Y(mean - s), "−s", "s", "l", 9)
    pts = []
    for k, (q, bad) in enumerate(zip(x_all, rej_set), 1):
        px, py = X(k), Y(q)
        pts.append((px, py))
        if bad:
            _cross(ctx, px, py, 6, "rej")
        else:
            ctx.circle(px, py, 4, "data", "ink", "ink")
    ctx.part("data", *pts[0], pts[0][0] + 10, pts[0][1] - 40)
    ctx.part("mean", x0 + 40, Y(mean), x0 + 70, Y(mean) + 40 if Y(mean) < 300 else Y(mean) - 40)
    ctx.part("s", x1 - 30, Y(mean + s), x1 - 60, Y(mean + s) - 30)
    ctx.part("ci", x0 + (x1 - x0) * 0.6, Y(mean - ci), x0 + (x1 - x0) * 0.6, Y(mean - ci) + 40)
    rp = next(((p, q) for p, q in zip(pts, rej_set) if q), None)
    if rp:
        ctx.part("rej", *rp[0], rp[0][0] - 30, rp[0][1] + (40 if rp[0][1] < 300 else -40))
    else:
        ctx.part("rej", x1 - 60, y1 + 20, x1 - 90, y1 + 50)
    _title(ctx, x0, 50, _tr(ctx, "Ölçümler (× atılan)", "Readings (× rejected)"))

    # histogram + normal dağılım
    hx0, hy0, hx1, hy1 = 650, 520, 960, 90
    kept = [q for q, b in zip(x_all, rej_set) if not b]
    nb = max(4, min(12, int(round(math.sqrt(len(kept)))) + 2))
    edges = np.linspace(lo, hi, nb + 1)
    cnt, _ = np.histogram(kept, edges)
    dens_max = 1 / (s * math.sqrt(2 * math.pi)) if s > 0 else 1.0
    bw = edges[1] - edges[0]
    top = max(cnt.max() / (len(kept) * bw), dens_max) * 1.15
    YX = linmap(lo, hi, hy0, hy1)                        # değer düşey (sıra grafiğiyle aynı eksen)
    XD = linmap(0, top, hx0, hx1)
    chart(ctx, hx0, hy0, hx1, hy1, XD, YX, nice(0, top, 3), nice(lo, hi, 6), _tr(ctx, "yoğunluk", "density"), "x", 3, 5)
    for c, a, b in zip(cnt, edges, edges[1:]):
        if c:
            d = c / (len(kept) * bw)
            ctx.rect(hx0, YX(b), XD(d) - hx0, YX(a) - YX(b), "data", "line", "bg2")
    if s > 0:
        ys = np.linspace(lo, hi, 200)
        ds = np.exp(-0.5 * ((ys - mean) / s) ** 2) / (s * math.sqrt(2 * math.pi))
        pts2 = [(XD(d), YX(y)) for y, d in zip(ys, ds)]
        ctx.poly(pts2, "s", "ink")
    ctx.line(hx0, YX(mean), hx1, YX(mean), "mean", "ink", style=DASH)
    _title(ctx, hx0, 50, _tr(ctx, "Dağılım ve normal eğri", "Distribution and normal curve"))
    U = r["U"]
    ctx.part("U", hx0 + 150, hy0 + 55, hx0 + 120, hy0 + 75)
    ctx.text(hx0 + 155, hy0 + 55, f"x = {_f(ctx, mean, 6)} ± {_f(ctx, U, 3)}  (k = {_f(ctx, v['k'])})", "U", "c", 10.5,
             "ink", True)
    ctx.text(x0 + (x1 - x0) / 2, hy0 + 55, f"n = {len(x_all)} · n' = {r['nu']:.0f} · {ctx.lab('ci')}", "ci", "c", 9.5)


# ================================================================ belirsizlik yayılımı
def uncertainty(ctx):
    v, r = ctx.v, ctx.r
    _title(ctx, 60, 60, _tr(ctx, "Dolaylı ölçüm", "Indirect measurement"))
    ctx.text(60, 105, f"y = {v['f']}", "f", "l", 15, "ink", True)
    ctx.part("f", 56, 105, 34, 105)
    ctx.text(60, 160, f"y = {_f(ctx, r['y'], 6)}", "y", "l", 12, "ink")
    ctx.part("y", 56, 160, 34, 160)
    ctx.text(330, 160, f"u_c = {_f(ctx, r['u'])}  ({_f(ctx, r['rel'], 3)} %)", "u", "l", 12, "ink")
    ctx.part("u", 326, 160, 304, 160)
    ctx.text(640, 160, f"U = {_f(ctx, r['U'])}  (k = {_f(ctx, v['k'])})", "U", "l", 12, "ink")
    ctx.part("U", 636, 160, 614, 160)

    used = [k for k in ("a", "b", "c", "d") if r["p" + k] > 0]
    try:
        used = sorted(compile_expr(v["f"], ("a", "b", "c", "d")).used)
    except Exception:                                   # noqa: BLE001
        pass
    x0, x1, ytop = 200, 900, 250
    bh = min(56, 300 / max(1, len(used)))
    X = linmap(0, 100, x0, x1)
    _title(ctx, 60, ytop - 20, _tr(ctx, "Belirsizlik bütçesi: varyans payları", "Uncertainty budget: variance shares"))
    for t in (0, 25, 50, 75, 100):
        ctx.line(X(t), ytop, X(t), ytop + bh * len(used) + 10, None, "faint", w=0.5)
        ctx.text(X(t), ytop + bh * len(used) + 24, f"{t} %", None, "c", 8.5)
    dom = max(used, key=lambda k: r["p" + k]) if used else None
    for i, k in enumerate(used):
        y = ytop + 8 + i * bh
        key = "dom" if k == dom else None
        ctx.rect(x0, y, max(1.0, X(r["p" + k]) - x0), bh - 14, key, "line", "bg2" if k != dom else "hl_fill")
        ctx.text(x0 - 12, y + (bh - 14) / 2, f"{k} = {_f(ctx, v[k], 5)} ± {_f(ctx, v['u' + k], 3)}", key, "r", 10)
        ctx.text(X(r["p" + k]) + 8, y + (bh - 14) / 2, f"{_f(ctx, r['p' + k], 3)} %", key, "l", 10, "ink")
        if k == dom:
            ctx.part("dom", X(r["p" + k]) - 20, y + (bh - 14) / 2, X(r["p" + k]) - 40, y - 20)
    if dom is None:
        ctx.part("dom", x0, ytop, x0, ytop - 20)
    ctx.text(500, 590, "u_c² = Σ (∂f/∂x_i · u_i)²", None, "c", 10)


# ================================================================ sayısal integral
def integral(ctx):
    v, r = ctx.v, ctx.r
    try:
        f = compile_expr(v["f"], ("x",))
    except Exception:                                   # noqa: BLE001
        return
    a, b = v["a"], v["b"]
    pad = 0.08 * (b - a)
    xs, ys = _sample(f, a - pad, b + pad)
    fin = ys[np.isfinite(ys)]
    lo, hi = (min(0.0, fin.min()), max(0.0, fin.max())) if fin.size else (-1.0, 1.0)
    lo, hi = _range(lo, hi)
    x0, y0, x1, y1 = 90, 520, 940, 90
    X, Y = linmap(a - pad, b + pad, x0, x1), linmap(lo, hi, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(a - pad, b + pad, 8), nice(lo, hi, 6), "x", "f(x)")
    z = Y(0)
    m = int(v["method"])
    n = int(round(v["n"]))
    # yaklaşım parçaları
    if m == 1 or (m == 2 and n % 2):
        xn = np.linspace(a, b, n + 1)
        yn = np.asarray(_sample(f, a, b, n + 1)[1])
        for xa, xb, ya, yb in zip(xn, xn[1:], yn, yn[1:]):
            ctx.poly([(X(xa), z), (X(xa), Y(ya)), (X(xb), Y(yb)), (X(xb), z)], "I", "line", True, fill="bg2")
    elif m == 2:
        xn = np.linspace(a, b, n + 1)
        for k in range(0, n, 2):
            xa, xm, xb = xn[k], xn[k + 1], xn[k + 2]
            ya, ym, yb = (f.scalar(x=q) for q in (xa, xm, xb))
            tt = np.linspace(xa, xb, 30)
            L = (ya * (tt - xm) * (tt - xb) / ((xa - xm) * (xa - xb)) + ym * (tt - xa) * (tt - xb) / ((xm - xa) * (xm - xb))
                 + yb * (tt - xa) * (tt - xm) / ((xb - xa) * (xb - xm)))
            pts = [(X(xa), z)] + [(X(p), Y(q)) for p, q in zip(tt, L)] + [(X(xb), z)]
            ctx.poly(pts, "I", "line", True, fill="bg2")
    else:
        t, w = np.polynomial.legendre.leggauss(int(round(v["ng"])))
        xg = 0.5 * (b - a) * t + 0.5 * (a + b)
        edges = np.concatenate(([a], np.cumsum(0.5 * (b - a) * w) + a))
        for k, xq in enumerate(xg):
            yq = f.scalar(x=xq)
            ctx.rect(X(edges[k]), min(Y(yq), z), X(edges[k + 1]) - X(edges[k]), abs(Y(yq) - z), "I", "line", "bg2")
            ctx.circle(X(xq), Y(yq), 4, "ng", "ink", "ink")
    _curve(ctx, X, Y, xs, ys, "f", "ink", y0, y1)
    ctx.line(x0, z, x1, z, None, "line")
    for key, xv, lab in (("a", a, "a"), ("b", b, "b")):
        ctx.line(X(xv), y1, X(xv), y0, key, "dim", style=DASH)
        ctx.text(X(xv), y1 - 12, f"{lab} = {_f(ctx, xv)}", key, "c", 9.5)
        ctx.part(key, X(xv), y1 + 30, X(xv) + (-30 if key == "a" else 30), y1 + 50)
    xm_ = 0.5 * (a + b)
    ym_ = f.scalar(x=xm_) if math.isfinite(f(x=xm_)) else 0
    ctx.part("I", X(xm_), (z + Y(ym_)) / 2, X(xm_) + 50, (z + Y(ym_)) / 2 + 30)
    k_ = int(np.argmax(np.isfinite(ys) & (xs > a + 0.75 * (b - a))))
    ctx.part("f", X(xs[k_]), Y(ys[k_]) if math.isfinite(ys[k_]) else y1, X(xs[k_]) + 30, (Y(ys[k_]) if math.isfinite(ys[k_]) else y1) - 30)
    if m == 3:
        ctx.part("ng", X(xg[0]), Y(f.scalar(x=xg[0])), X(xg[0]) - 30, Y(f.scalar(x=xg[0])) - 30)
        ctx.part("n", x1 - 80, y0 + 52, x1 - 100, y0 + 70)
    else:
        ctx.part("n", X(a + (b - a) / n / 2), z, X(a + (b - a) / n / 2) - 20, z + 30)
        ctx.part("ng", x1 - 80, y0 + 52, x1 - 100, y0 + 70)
    name = {1: _tr(ctx, "yamuk", "trapezoid"), 2: "Simpson 1/3", 3: "Gauss–Legendre"}[m]
    meth = f"{name}, n = {n}" if m != 3 else f"{name}, n_G = {int(round(v['ng']))}"
    _title(ctx, x0, 50, f"∫ f(x) dx  —  {meth}")
    ctx.text(500, 590, f"I = {_f(ctx, r['I'], 7)}   ·   I_ref = {_f(ctx, r['Iref'], 7)}   ·   E = {_f(ctx, r['err'], 3)}",
             "I", "c", 10.5, "ink", True)


# ================================================================ kök bulma
def root(ctx):
    v, r = ctx.v, ctx.r
    try:
        f = compile_expr(v["f"], ("x",))
    except Exception:                                   # noqa: BLE001
        return
    its = r.get("_its") or []
    m = int(v["method"])
    pts_x = [v["a"], r["x"]] + ([v["b"]] if m != 3 else []) + [p for p, _ in its[:8]]
    xa, xb = _range(min(pts_x), max(pts_x), 0.15)
    xs, ys = _sample(f, xa, xb)
    fin = ys[np.isfinite(ys)]
    lo, hi = _range(min(0.0, fin.min()), max(0.0, fin.max())) if fin.size else (-1.0, 1.0)
    x0, y0, x1, y1 = 90, 500, 940, 90
    X, Y = linmap(xa, xb, x0, x1), linmap(lo, hi, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(xa, xb, 8), nice(lo, hi, 6), "x", "f(x)")
    z = Y(0)
    ctx.line(x0, z, x1, z, None, "line")
    _curve(ctx, X, Y, xs, ys, "f", "ink", y0, y1)

    def clampY(q):
        return min(max(Y(q), y1), y0)
    prev = v["a"]
    for i, (p, fp) in enumerate(its[:6]):
        if m == 3:                                          # Newton: teğet önceki noktadan köke
            fprev = f.scalar(x=prev)
            ctx.line(X(prev), clampY(fprev), X(p), z, "it", "dim", style=DASH)
            ctx.line(X(prev), z, X(prev), clampY(fprev), None, "faint", style=DOT)
        ctx.circle(X(p), z, 3.5, "it", "ink", "bg")
        ctx.text(X(p), z + 16 + 13 * (i % 2), str(i + 1), "it", "c", 8.5)
        prev = p
    ctx.circle(X(r["x"]), z, 6, "x", "ink", "ink")
    ctx.part("x", X(r["x"]), z, X(r["x"]) + 30, z - 50 if z > 200 else z + 50)
    ctx.line(X(v["a"]), y1, X(v["a"]), y0, "a", "faint", style=DASH)
    ctx.text(X(v["a"]), y1 - 12, f"a = {_f(ctx, v['a'])}", "a", "c", 9.5)
    ctx.part("a", X(v["a"]), y1 + 20, X(v["a"]) - 30, y1 + 40)
    if m != 3:
        ctx.line(X(v["b"]), y1, X(v["b"]), y0, None, "faint", style=DASH)
        ctx.text(X(v["b"]), y1 - 12, f"b = {_f(ctx, v['b'])}", None, "c", 9.5)
    k_ = len(xs) // 5
    ctx.part("f", X(xs[k_]), clampY(ys[k_]) if math.isfinite(ys[k_]) else y1, X(xs[k_]) + 30, (clampY(ys[k_]) if math.isfinite(ys[k_]) else y1) + 30)
    if its:
        ctx.part("it", X(its[0][0]), z, X(its[0][0]) - 20, z + 50)
    else:
        ctx.part("it", x0 + 20, z, x0, z + 40)
    name = dict((k, n) for k, n in N.ROOTM)[m]
    _title(ctx, x0, 50, f"f(x) = {v['f']}  —  {name[0] if ctx.is_tr else name[1]}")
    tab = "   ".join(f"x{i + 1} = {_f(ctx, p, 8)}" for i, (p, _) in enumerate(its[:5]))
    ctx.text(500, 560, tab, "it", "c", 9.5)
    ctx.text(500, 590, f"x* = {_f(ctx, r['x'], 10)}   ·   f(x*) = {_f(ctx, r['fx'], 3)}   ·   {r['it']:.0f} "
             f"{_tr(ctx, 'yineleme', 'iterations')}", "x", "c", 10.5, "ink", True)


# ================================================================ matris gösterimi
def _matrix(ctx, x, y, M, key, cell=58, rowh=30, maxn=8, diag=False):
    """Köşeli parantezli matris; büyükse sol üst köşesi ve "…". Döner: (genişlik, yükseklik)."""
    M = np.atleast_2d(np.asarray(M, dtype=float))
    n, m = M.shape
    sn, sm = min(n, maxn), min(m, maxn)
    w, h = cell * sm + (cell * 0.6 if m > maxn else 0), rowh * sn + (rowh * 0.6 if n > maxn else 0)
    for sx, d in ((x, 1), (x + w, -1)):
        ctx.poly([(sx + 8 * d, y), (sx, y), (sx, y + h), (sx + 8 * d, y + h)], key, "ink")
    for i in range(sn):
        for j in range(sm):
            cx, cy = x + cell * (j + 0.5), y + rowh * (i + 0.5)
            on = diag and i == j
            if on:
                ctx.rect(cx - cell / 2 + 3, cy - rowh / 2 + 3, cell - 6, rowh - 6, None, "faint", "bg2")
            ctx.text(cx, cy, _f(ctx, M[i, j], 4), key, "c", 9.5, "ink" if on else "dim")
    if m > maxn:
        ctx.text(x + cell * sm + cell * 0.3, y + h / 2, "…", key, "c", 11)
    if n > maxn:
        ctx.text(x + w / 2, y + rowh * sn + rowh * 0.3, "⋮", key, "c", 11)
    return w, h


def linsolve(ctx):
    v, r = ctx.v, ctx.r
    A = np.array(v["A"], dtype=float)
    b = np.array(v["b"], dtype=float)[:, :1]
    x = r.get("_x")
    n = A.shape[0]
    cell = 58 if n <= 4 else 48
    _title(ctx, 50, 50, _tr(ctx, "A · x = b", "A · x = b"))
    w, h = _matrix(ctx, 50, 90, A, "A", cell, diag=True)
    ctx.part("A", 50 + w / 2, 90 + h, 50 + w / 2, 90 + h + 30)
    ctx.text(50 + w + 22, 90 + h / 2, "·", None, "c", 16, "ink")
    xs = [[q] for q in x] if x is not None else [[0.0]] * n
    wx, _ = _matrix(ctx, 50 + w + 40, 90, xs, "x", 70)
    ctx.part("x", 50 + w + 40 + wx / 2, 90 + h, 50 + w + 40 + wx / 2, 90 + h + 30)
    ctx.text(50 + w + 40 + wx + 22, 90 + h / 2, "=", None, "c", 14, "ink")
    wb, _ = _matrix(ctx, 50 + w + 40 + wx + 44, 90, b, "b", 64)
    ctx.part("b", 50 + w + 40 + wx + 44 + wb / 2, 90 + h, 50 + w + 40 + wx + 44 + wb / 2, 90 + h + 30)
    yb = 90 + h + 70
    ctx.text(50, yb, ctx.lab("det"), "det", "l", 10.5, "ink")
    ctx.part("det", 46, yb, 26, yb)
    ctx.text(50, yb + 26, f"{ctx.lab('cond')}  ·  {ctx.lab('res')}", "cond", "l", 10)
    ctx.part("cond", 46, yb + 26, 26, yb + 26)
    ctx.text(50, yb + 52, _tr(ctx, "gölgeli: köşegen (pivot konumları)", "shaded: diagonal (pivot positions)"), None, "l", 9)

    gx0, gy0, gx1, gy1 = 560, 540, 950, 90
    if n == 2 and x is not None:                          # iki doğrunun kesişimi
        cx, cy = x
        span = max(1.0, abs(cx), abs(cy)) * 1.6
        xa, xb, ya, yb_ = cx - span, cx + span, cy - span, cy + span
        X, Y = linmap(xa, xb, gx0, gx1), linmap(ya, yb_, gy0, gy1)
        chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(xa, xb, 5), nice(ya, yb_, 5), "x₁", "x₂")
        for i in range(2):
            a1, a2, bi = A[i, 0], A[i, 1], b[i, 0]
            if abs(a2) > 1e-12:
                p = [(t, (bi - a1 * t) / a2) for t in (xa, xb)]
            else:
                p = [(bi / a1, ya), (bi / a1, yb_)]
            seg = [(X(px), min(max(Y(py), gy1), gy0)) for px, py in p]
            ctx.line(*seg[0], *seg[1], "A", "ink" if i == 0 else "line", w=2)
        ctx.circle(X(cx), Y(cy), 6, "x", "ink", "ink")
        _title(ctx, gx0, 60, _tr(ctx, "Her denklem bir doğru; çözüm kesişim", "Each equation is a line; solution at the crossing"))
    elif x is not None:                                     # bileşenler çubuk grafiği
        k = min(n, 20)
        lo, hi = _range(min(0.0, x[:k].min()), max(0.0, x[:k].max()))
        X, Y = linmap(0.5, k + 0.5, gx0, gx1), linmap(lo, hi, gy0, gy1)
        chart(ctx, gx0, gy0, gx1, gy1, X, Y, list(range(1, k + 1)), nice(lo, hi, 6), "i", "x_i", 0)
        for i in range(k):
            ctx.rect(X(i + 1) - 12, min(Y(x[i]), Y(0)), 24, abs(Y(x[i]) - Y(0)), "x", "line", "bg2")
        ctx.line(gx0, Y(0), gx1, Y(0), None, "line")
        _title(ctx, gx0, 60, _tr(ctx, "Çözüm bileşenleri", "Solution components"))


def eigen(ctx):
    v, r = ctx.v, ctx.r
    A = np.array(v["A"], dtype=float)
    n = A.shape[0]
    lam = r.get("_lam")
    _title(ctx, 50, 50, "A")
    cell = 58 if n <= 4 else 46
    w, h = _matrix(ctx, 50, 80, A, "A", cell, diag=True)
    ctx.part("A", 50 + w / 2, 80 + h, 50 + w / 2, 80 + h + 30)
    y = 80 + h + 70
    ctx.text(50, y, ctx.lab("tr"), "tr", "l", 10.5, "ink")
    ctx.part("tr", 46, y, 26, y)
    ctx.text(50, y + 26, ctx.lab("det"), "det", "l", 10.5, "ink")
    ctx.part("det", 46, y + 26, 26, y + 26)
    ctx.text(50, y + 52, f"{ctx.lab('rho')}", "rho", "l", 10.5, "ink")
    ctx.text(50, y + 78, f"{_tr(ctx, 'Tanımlılık', 'Definiteness')}: {ctx.val('cls')}", None, "l", 10)

    cen = np.diag(A)
    rad = np.abs(A).sum(axis=1) - np.abs(cen)
    re = np.real(lam) if lam is not None else cen
    im = np.imag(lam) if lam is not None else np.zeros(n)
    rho = r["rho"]
    xlo = min((cen - rad).min(), re.min(), -rho)
    xhi = max((cen + rad).max(), re.max(), rho)
    ylim = max(rad.max(), np.abs(im).max(), rho, 0.25 * (xhi - xlo), 1e-9)
    xlo, xhi = _range(xlo, xhi, 0.1)
    span = max(xhi - xlo, 2 * ylim * 1.1)
    xc = 0.5 * (xlo + xhi)
    gx0, gy0, gx1, gy1 = 500, 560, 950, 110
    s = min((gx1 - gx0), (gy0 - gy1)) / span                # eşit ölçek: daire daire görünsün
    ox, oy = 0.5 * (gx0 + gx1), 0.5 * (gy0 + gy1)
    X = lambda q: ox + (q - xc) * s  # noqa: E731
    Y = lambda q: oy - q * s  # noqa: E731
    ctx.rect(gx0, gy1, gx1 - gx0, gy0 - gy1, None, "faint", None)
    if gx0 < X(0) < gx1:
        ctx.line(X(0), gy1, X(0), gy0, None, "faint")
    ctx.line(gx0, Y(0), gx1, Y(0), None, "faint")
    ctx.text(gx1 - 4, Y(0) - 10, "Re", None, "r", 9)
    ctx.text(X(0) + 6 if gx0 < X(0) < gx1 else gx0 + 6, gy1 + 12, "Im", None, "l", 9)
    for t in nice(xc - span / 2, xc + span / 2, 6):
        if gx0 <= X(t) <= gx1:
            ctx.text(X(t), Y(0) + 14, _f(ctx, t), None, "c", 8.5)
    for c, rr in zip(cen, rad):
        if rr > 0:
            ctx.circle(X(c), Y(0), rr * s, None, "faint", "bg2", DASH)
        ctx.circle(X(c), Y(0), 2.5, None, "faint", "faint")
    ctx.circle(X(0), Y(0), rho * s, "rho", "dim", None, DOT)
    ctx.part("rho", X(0) + rho * s * 0.7071, Y(0) - rho * s * 0.7071, X(0) + rho * s * 0.7071 + 30,
             Y(0) - rho * s * 0.7071 - 30)
    ctx.part("lam", X(re[0]), Y(im[0]), X(re[0]) - 30, Y(im[0]) - 40)
    for i, (a, b) in enumerate(zip(re, im)):
        ctx.circle(X(a), Y(b), 5, "lam", "ink", "ink")
        ctx.text(X(a) + 8, Y(b) - 12 - 12 * (i % 2), f"λ{i + 1}", "lam", "l", 9.5, "ink")
    _title(ctx, gx0, 70, _tr(ctx, "Özdeğerler ve Gershgorin daireleri", "Eigenvalues and Gershgorin discs"))
    ctx.text(500, 598, ctx.val("lam"), "lam", "l", 10)


MATH_DIAGRAMS = {
    "meas_series": (meas_series, ["data", "mean", "s", "ci", "rej", "U"]),
    "uncertainty": (uncertainty, ["f", "y", "u", "U", "dom"]),
    "integral": (integral, ["f", "a", "b", "I", "n", "ng"]),
    "root": (root, ["f", "a", "x", "it"]),
    "linsolve": (linsolve, ["A", "x", "b", "det", "cond"]),
    "eigen": (eigen, ["A", "lam", "rho", "tr", "det"]),
}
