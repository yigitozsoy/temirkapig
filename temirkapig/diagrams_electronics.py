"""Elektronik devre şemaları (IEC 60617 sembolleri: dikdörtgen direnç, kondansatör, yarım halkalı bobin, LED, toprak,
op-amp üçgeni) ve grafikler: LED I–V yük doğrusu, bölücü tolerans aralığı, Bode, op-amp frekans yanıtı, 555 dalga
biçimleri, ısıl direnç zinciri, bobin akımı, PCB kesiti, pil akım profili, MOSFET anahtarlama kayıpları.

Kurallar diagrams.py'deki gibi: 1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar."""
import math

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath

from .calc import electronics as E
from .calc.base import fmt
from .diagrams_elem import chart, linmap, logmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _lab(ctx, key):
    """Ölçüler açıksa "sembol = değer", kapalıysa yalnız sembol."""
    if ctx.dims or ctx.on(key):
        return ctx.lab(key)
    return ctx.syms.get(key) or ctx.val(key)


def _title(ctx, x, y, s, align="l"):
    ctx.text(x, y, s, None, align, 10, "ink", True)


# ================================================================ IEC sembolleri
def _loc(x1, y1, x2, y2):
    L = math.hypot(x2 - x1, y2 - y1) or 1.0
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    return L, (lambda a, b: (cx + a * ux - b * uy, cy + a * uy + b * ux))


def _leads(ctx, P, L, half, key):
    if L / 2 > half:
        ctx.line(*P(-L / 2, 0), *P(-half, 0), key)
        ctx.line(*P(half, 0), *P(L / 2, 0), key)


def wire(ctx, pts, key=None):
    ctx.poly(pts, key, "line")


def res(ctx, x1, y1, x2, y2, key=None, body=50, style=None):
    """Direnç (IEC: dikdörtgen)."""
    L, P = _loc(x1, y1, x2, y2)
    _leads(ctx, P, L, body / 2, key)
    path = QPainterPath()
    pts = [P(-body / 2, -9), P(body / 2, -9), P(body / 2, 9), P(-body / 2, 9)]
    path.moveTo(*pts[0])
    for q in pts[1:]:
        path.lineTo(*q)
    path.closeSubpath()
    ctx.path(path, key, "bg", "ink", style)


def cap(ctx, x1, y1, x2, y2, key=None):
    L, P = _loc(x1, y1, x2, y2)
    _leads(ctx, P, L, 5, key)
    for a in (-5, 5):
        ctx.line(*P(a, -17), *P(a, 17), key, "ink", w=2.4)


def ind(ctx, x1, y1, x2, y2, key=None, n=4, r=7.0):
    """Bobin (IEC: yarım halkalar)."""
    L, P = _loc(x1, y1, x2, y2)
    half = n * r
    _leads(ctx, P, L, half, key)
    pts = []
    for k in range(n):
        ac = -half + r + 2 * r * k
        for j in range(13):
            t = math.pi - math.pi * j / 12
            pts.append(P(ac + r * math.cos(t), -r * math.sin(t)))
    ctx.poly(pts, key, "ink")


def diode(ctx, x1, y1, x2, y2, key=None, led=False):
    """Diyot / LED: anot (x1, y1) → katot (x2, y2)."""
    L, P = _loc(x1, y1, x2, y2)
    _leads(ctx, P, L, 10, key)
    ctx.poly([P(-10, -11), P(-10, 11), P(10, 0)], key, "ink", closed=True, fill="bg")
    ctx.line(*P(10, -11), *P(10, 11), key, "ink", w=2.0)
    if led:
        for a in (-4, 4):
            ctx.arrow(*P(a, -14), *P(a + 9, -27), key, "ink", 7, 1.1)


def gnd(ctx, x, y, key=None):
    """Toprak (IEC 60617)."""
    ctx.line(x, y, x, y + 10, key)
    for k, w in enumerate((13, 8.5, 4)):
        ctx.line(x - w, y + 10 + 5 * k, x + w, y + 10 + 5 * k, key, "ink")


def vsrc(ctx, x, y1, y2, key=None):
    """Gerilim kaynağı: + üstte."""
    cy = (y1 + y2) / 2
    ctx.line(x, y1, x, cy - 20, key)
    ctx.line(x, cy + 20, x, y2, key)
    ctx.circle(x, cy, 20, key, "ink", "bg")
    ctx.text(x, cy - 8, "+", key, "c", 10, "ink")
    ctx.text(x, cy + 8, "−", key, "c", 10, "ink")


def batt(ctx, x, y1, y2, key=None):
    cy = (y1 + y2) / 2
    ctx.line(x, y1, x, cy - 10, key)
    ctx.line(x, cy + 10, x, y2, key)
    for dy, w, t in ((-10, 18, 1.6), (-3, 9, 3.2), (4, 18, 1.6), (11, 9, 3.2)):
        ctx.line(x - w, cy + dy, x + w, cy + dy, key, "ink", w=t)
    ctx.text(x + 24, cy - 12, "+", key, "l", 9.5)


def term(ctx, x, y, key=None):
    ctx.circle(x, y, 4, key, "ink", "bg")


def dot(ctx, x, y, key=None):
    ctx.circle(x, y, 3, key, "ink", "ink")


def opamp(ctx, x, y, w=110, key=None, plus_top=False):
    """Op-amp üçgeni; uçlar: top, bot (girişler), out."""
    h = w
    ctx.poly([(x, y - h / 2), (x, y + h / 2), (x + w, y)], key, "ink", closed=True, fill="bg")
    top, bot = (x, y - h / 4), (x, y + h / 4)
    ctx.text(x + 13, top[1], "+" if plus_top else "−", key, "c", 11, "ink")
    ctx.text(x + 13, bot[1], "−" if plus_top else "+", key, "c", 11, "ink")
    return {"top": top, "bot": bot, "out": (x + w, y)}


def mosfet(ctx, x, y, key=None):
    """n kanallı MOSFET (artırmalı); uçlar: d (üst), s (alt), g (sol)."""
    ctx.line(x - 8, y - 18, x - 8, y + 18, key, "ink", w=1.8)
    ctx.line(x - 30, y, x - 8, y, key)
    for a, b in ((-18, -8), (-5, 5), (8, 18)):
        ctx.line(x, y + a, x, y + b, key, "ink", w=2.2)
    ctx.poly([(x, y - 13), (x + 16, y - 13), (x + 16, y - 34)], key, "line")
    ctx.poly([(x, y + 13), (x + 16, y + 13), (x + 16, y + 34)], key, "line")
    ctx.line(x + 16, y, x + 16, y + 13, key)
    ctx.arrow(x + 16, y, x + 1, y, key, "ink", 7, 1.2)
    return {"d": (x + 16, y - 34), "s": (x + 16, y + 34), "g": (x - 30, y)}


# ================================================================ eksen yardımcıları
def _si(x):
    for e, p in ((1e9, "G"), (1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n")):
        if abs(x) >= e * 0.999:
            return f"{x / e:g}{p}"
    return f"{x:g}"


def _decades(lo, hi):
    return math.floor(math.log10(lo) + 1e-9), math.ceil(math.log10(hi) - 1e-9)


def logx(ctx, x0, y0, x1, y1, lo, hi, unit=""):
    """Logaritmik x ekseni ızgarası (onluklar etiketli); X eşlemini döndürür."""
    X = logmap(lo, hi, x0, x1)
    d0, d1 = _decades(lo, hi)
    for d in range(d0, d1 + 1):
        for m in range(1, 10):
            f = m * 10.0 ** d
            if f < lo * 0.999 or f > hi * 1.001:
                continue
            ctx.line(X(f), y0, X(f), y1, None, "faint", w=0.5 if m == 1 else 0.25)
            if m == 1:
                ctx.text(X(f), y0 + 14, _si(f) + unit, None, "c", 8.5)
    return X


def _clipy(pts, ytop, ybot):
    return [(x, min(max(y, ytop), ybot)) for x, y in pts]


# ================================================================ LED ön direnci
def led(ctx):
    v, r = ctx.v, ctx.r
    n, ns = r["_n"], r["_ns"]
    xs, xl, yt, yb = 100, 430, 140, 480
    vsrc(ctx, xs, yt, yb, "Vs")
    ctx.text(xs - 28, (yt + yb) / 2, _lab(ctx, "Vs"), "Vs", "r", 10)
    wire(ctx, [(xs, yt), (170, yt)])
    res(ctx, 170, yt, 310, yt, "R")
    wire(ctx, [(310, yt), (xl, yt), (xl, 175)])
    ctx.text(240, yt - 26, _lab(ctx, "R"), "R", "c", 10, "ink")
    ctx.text(240, yt + 26, f"P_R = {ctx.val('P')} → {ctx.val('Prat')}", "P", "c", 9)
    ctx.arrow(335, yt - 12, 400, yt - 12, "I", "ink", 9)
    ctx.text(368, yt - 26, _lab(ctx, "I"), "I", "c", 9.5)
    # LED dizisi
    shown = n if n <= 3 else 3
    span = (yb - 40 - 175) / shown
    ys = [175 + span * k for k in range(shown + 1)]
    for k in range(shown):
        a, b = ys[k], ys[k + 1]
        if n > 3 and k == 1:
            ctx.line(xl, a, xl, a + 18, "Vf")
            ctx.text(xl, (a + b) / 2, "⋮", "Vf", "c", 14, "ink")
            ctx.line(xl, b - 18, xl, b, "Vf")
            continue
        diode(ctx, xl, a, xl, b, "Vf", led=True)
    wire(ctx, [(xl, ys[-1]), (xl, yb), (xs, yb)])
    gnd(ctx, 265, yb)
    ctx.text(xl + 50, (175 + ys[-1]) / 2 - 10, f"n = {n}", "Vf", "l", 10, "ink")
    ctx.text(xl + 50, (175 + ys[-1]) / 2 + 10, _lab(ctx, "Vf"), "Vf", "l", 9.5)
    if ns > 1:
        ctx.text(xl + 50, (175 + ys[-1]) / 2 + 32, _tr(ctx, f"× {ns} paralel dizi", f"× {ns} parallel strings"), None, "l", 9.5)
    ctx.text(110, 560, f"η = {ctx.val('eta')} · I_top = {ctx.val('Itot')} · P_top = {ctx.val('Ptot')}", "eta", "l", 10)

    # I–V: yük doğrusu ve LED eğrisi
    x0, y0, x1, y1 = 590, 500, 960, 90
    Vs, R, I = v["Vs"], r["R"], r["I"]
    Vled = n * v["Vf"]
    Imax = max(Vs / R * 1e3, I) * 1.15
    X, Y = linmap(0, Vs, x0, x1), linmap(0, Imax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, Vs), nice(0, Imax, 4), _tr(ctx, "dizi gerilimi V [V]", "string voltage V [V]"),
          "I [mA]")
    ctx.line(X(0), Y(Vs / R * 1e3), X(Vs), Y(0), "R", "ink", w=1.8)
    ctx.text(X(0) + 8, Y(Vs / R * 1e3) - 10, "V_S / R", "R", "l", 8.5)
    vt = 0.05 * n

    def curve(V0, I0, key, style=None):
        pts = []
        lo = max(0.0, V0 - 0.5 * n)
        for k in range(121):
            V = lo + (min(Vs, V0 + 0.3 * n) - lo) * k / 120
            i = I0 * math.exp((V - V0) / vt)
            if i > Imax:
                break
            pts.append((X(V), Y(i)))
        if len(pts) >= 2:
            ctx.poly(pts, key, "ink" if style is None else "dim", style=style)
    curve(Vled, I, "Vf")
    I2 = I - r["dI"]
    if I2 > 0:
        curve(Vled + 0.1 * n, I2, "dI", DASH)
        ctx.circle(X(Vled + 0.1 * n), Y(I2), 3.5, "dI", "ink", "bg")
        ctx.text(X(Vled + 0.1 * n) + 10, Y(I2) - 16, f"V_F + 0,1 V: −{ctx.val('dI')}" if ctx.is_tr else
                 f"V_F + 0.1 V: −{ctx.val('dI')}", "dI", "l", 8.5)
    ctx.line(X(Vled), y0, X(Vled), Y(I), "Vf", "faint", style=DOT)
    ctx.line(x0, Y(I), X(Vled), Y(I), "I", "faint", style=DOT)
    ctx.circle(X(Vled), Y(I), 5, "I", "ink", "ink")
    ctx.text(X(Vled) - 10, Y(I) + 16, _tr(ctx, "çalışma noktası", "operating point"), "I", "r", 8.5)

    ctx.part("Vs", xs - 14, (yt + yb) / 2 + 14, xs - 50, (yt + yb) / 2 + 60)
    ctx.part("R", 270, yt - 9, 300, yt - 56)
    ctx.part("Vf", xl + 10, ys[0] + span / 2, xl + 70, ys[0] + span / 2 - 50)
    ctx.part("I", X(Vled), Y(I), X(Vled) + 40, Y(I) - 50)
    ctx.part("P", 200, yt + 26, 160, yt + 66)
    ctx.part("eta", 104, 560, 80, 595)
    ctx.part("dI", X(Vled + 0.1 * n), Y(max(I2, 0)), X(Vled + 0.1 * n) + 70, Y(max(I2, 0)) + 40)


# ================================================================ gerilim bölücü
def divider(ctx):
    v, r = ctx.v, ctx.r
    xs, xr, xl, xo, yt, ym, yb = 90, 260, 405, 495, 110, 290, 480       # R₂ yazısı R_L ile çakışmasın
    vsrc(ctx, xs, yt, yb, "Vin")
    ctx.text(xs - 28, (yt + yb) / 2, _lab(ctx, "Vin"), "Vin", "r", 10)
    wire(ctx, [(xs, yt), (xr, yt)])
    ctx.arrow(130, yt - 12, 200, yt - 12, "I", "ink", 9)
    ctx.text(165, yt - 26, _lab(ctx, "I"), "I", "c", 9.5)
    res(ctx, xr, yt, xr, ym, "R1")
    res(ctx, xr, ym, xr, yb, "R2")
    ctx.text(xr + 20, (yt + ym) / 2, _lab(ctx, "R1"), "R1", "l", 10, "ink")
    ctx.text(xr + 20, (ym + yb) / 2 - 22, _lab(ctx, "R2"), "R2", "l", 10, "ink")
    dot(ctx, xr, ym)
    wire(ctx, [(xr, ym), (xo, ym)])
    wire(ctx, [(xs, yb), (xo, yb)])
    dot(ctx, xr, yb)
    loaded = v["RL"] > 0
    res(ctx, xl, ym, xl, yb, "RL", style=None if loaded else DASH)
    dot(ctx, xl, ym)
    dot(ctx, xl, yb)
    ctx.text(xl + 20, (ym + yb) / 2 + 30, _lab(ctx, "RL") if loaded else _tr(ctx, "R_L: yüksüz", "R_L: unloaded"), "RL", "l", 9.5)
    term(ctx, xo, ym, "Vout")
    term(ctx, xo, yb)
    ctx.arrow(xo + 18, yb - 8, xo + 18, ym + 8, "Vout", "dim", 9)
    ctx.text(xo + 4, ym - 22, _lab(ctx, "Vout"), "Vout", "r", 10, "ink")
    gnd(ctx, 175, yb)

    # Thevenin eşdeğeri
    _title(ctx, 590, 60, _tr(ctx, "Thevenin eşdeğeri (yükün gördüğü)", "Thevenin equivalent (seen by the load)"))
    Vth = E.vdiv(v["Vin"], r["R1"], r["R2"])
    xa, ya, yb2 = 630, 110, 250
    vsrc(ctx, xa, ya, yb2)
    ctx.text(xa - 28, (ya + yb2) / 2, f"V_th = {_f(ctx, Vth)} V", None, "r", 9.5)
    wire(ctx, [(xa, ya), (680, ya)])
    res(ctx, 680, ya, 820, ya, "Rth")
    wire(ctx, [(820, ya), (900, ya)])
    wire(ctx, [(xa, yb2), (900, yb2)])
    term(ctx, 900, ya)
    term(ctx, 900, yb2)
    ctx.text(750, ya - 26, _lab(ctx, "Rth"), "Rth", "c", 10, "ink")

    # tolerans aralığı
    _title(ctx, 590, 340, _tr(ctx, "Toleranslı çıkış aralığı (en kötü durum)", "Output range with tolerances (worst case)"))
    Vo, lo, hi, act = v["Vo"], r["Vmin"], r["Vmax"], r["Vout"]
    span = max(hi - Vo, Vo - lo, abs(act - Vo), 1e-9) * 1.6
    X = linmap(Vo - span, Vo + span, 600, 950)
    yx = 470
    ctx.line(600, yx, 950, yx, None, "line")
    for t in nice(Vo - span, Vo + span, 5):
        ctx.line(X(t), yx, X(t), yx + 6, None, "line")
        ctx.text(X(t), yx + 18, _f(ctx, t), None, "c", 8.5)
    ctx.text(950, yx + 38, "V [V]", None, "r", 9)
    ctx.rect(X(lo), yx - 44, X(hi) - X(lo), 30, "Vmin", "faint", "bg2")
    ctx.text(X(lo), yx - 58, _lab(ctx, "Vmin"), "Vmin", "c", 9)
    ctx.text(X(hi), yx - 58, _lab(ctx, "Vmax"), "Vmax", "c", 9)
    ctx.line(X(Vo), yx - 76, X(Vo), yx, None, "dim", style=DASH)
    ctx.text(X(Vo), yx - 88, _tr(ctx, "hedef", "target"), None, "c", 8.5)
    ctx.poly([(X(act), yx - 2), (X(act) - 7, yx - 14), (X(act) + 7, yx - 14)], "Vout", "ink", closed=True, fill="ink")

    ctx.part("Vin", xs - 14, (yt + yb) / 2 + 14, xs - 50, (yt + yb) / 2 + 60)
    ctx.part("R1", xr + 9, (yt + ym) / 2 + 15, xr + 60, (yt + ym) / 2 + 40)
    ctx.part("R2", xr + 9, (ym + yb) / 2 + 15, xr + 60, (ym + yb) / 2 + 20)
    ctx.part("RL", xl + 9, (ym + yb) / 2 - 15, xl + 60, (ym + yb) / 2 - 45)
    ctx.part("Vout", xo, ym, xo + 30, ym - 50)
    ctx.part("Vmin", (X(lo) + X(hi)) / 2, yx - 14, (X(lo) + X(hi)) / 2 + 60, yx + 60)
    ctx.part("Rth", 800, ya + 9, 830, ya + 50)
    ctx.part("I", 200, yt - 12, 230, yt - 50)


# ================================================================ pasif filtre
_SERIES = {1: ["R"], 2: ["C"], 3: ["L"], 4: ["R"], 5: ["R", "L"], 6: ["R", "C"], 7: ["L", "C"]}
_SHUNT = {1: "C", 2: "R", 3: "R", 4: "L", 5: "C", 6: "L", 7: "R"}


def _elem(ctx, kind, x1, y1, x2, y2):
    {"R": res, "C": cap, "L": ind}[kind](ctx, x1, y1, x2, y2, kind)


def rc_filter(ctx):
    v, r = ctx.v, ctx.r
    k = round(v["kind"])
    xi, xsh, xo, yt, yb = 60, 380, 450, 140, 310
    term(ctx, xi, yt)
    term(ctx, xi, yb)
    ser = _SERIES[k]
    seg = (xsh - 30 - (xi + 20)) / len(ser)
    xa = xi + 4
    wire(ctx, [(xa, yt), (xi + 20, yt)])
    for j, e in enumerate(ser):
        a = xi + 20 + seg * j
        _elem(ctx, e, a, yt, a + seg, yt)
        ctx.text(a + seg / 2, yt - 30, _lab(ctx, e), e, "c", 9.5, "ink")
    wire(ctx, [(xsh - 30, yt), (xo - 4, yt)])
    dot(ctx, xsh, yt)
    sh = _SHUNT[k]
    _elem(ctx, sh, xsh, yt, xsh, yb)
    ctx.text(xsh - 26, (yt + yb) / 2, _lab(ctx, sh), sh, "r", 9.5, "ink")
    dot(ctx, xsh, yb)
    wire(ctx, [(xi + 4, yb), (xo - 4, yb)])
    term(ctx, xo, yt)
    term(ctx, xo, yb)
    ctx.text(xi, (yt + yb) / 2, "V_i", None, "c", 10, "ink")
    ctx.text(xo, (yt + yb) / 2, "V_o", None, "c", 10, "ink")
    gnd(ctx, 220, yb)
    _title(ctx, 60, 70, fmt(dict(E.FILTERS)[k], ctx.is_tr))
    used = set(ser) | {sh}
    yy = 400
    items = [("fc", _lab(ctx, "fc")), ("tau", _lab(ctx, "tau")), ("slope", ctx.val("slope"))]
    q = r["Q"]
    items.append(("Q", _lab(ctx, "Q") if isinstance(q, float) else _tr(ctx, "Q: 1. derece", "Q: 1st order")))
    if k == 7 or isinstance(r["BW"], float):
        items.append(("BW", _lab(ctx, "BW")))
    for e in ("R", "L", "C"):
        if e not in used:
            items.append((e, _tr(ctx, f"{e}: kullanılmıyor", f"{e}: not used")))
    pos = {}
    for j, (key, s) in enumerate(items):
        x, y = 60 + (j % 2) * 220, yy + (j // 2) * 32
        ctx.text(x, y, s, key, "l", 9.5)
        pos[key] = (x, y)

    # Bode
    fc, f = r["fc"], v["f"]
    lo = 10.0 ** math.floor(math.log10(min(fc, f)) - 1.5)
    hi = 10.0 ** math.ceil(math.log10(max(fc, f)) + 1.5)
    R, L, C = v["R"], v["L"] / 1e3, v["C"] / 1e9
    N = 240
    fs = [lo * (hi / lo) ** (j / N) for j in range(N + 1)]
    hs = [E.filter_h(k, R, L, C, x) for x in fs]
    gs = [20 * math.log10(max(abs(h), 1e-12)) for h in hs]
    ps = [math.degrees(math.atan2(h.imag, h.real)) for h in hs]
    gmax = max(10.0, math.ceil((max(gs) + 5) / 10) * 10)
    gmin = -60.0
    x0, x1 = 570, 960
    y0, y1 = 290, 70
    X = logx(ctx, x0, y0, x1, y1, lo, hi)
    Y = linmap(gmin, gmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, [], list(range(int(gmin), int(gmax) + 1, 20)), "", "|H| [dB]")
    ctx.line(x0, Y(-3), x1, Y(-3), None, "faint", style=DASH)
    ctx.text(x1 - 4, Y(-3) - 9, "−3 dB", None, "r", 8)
    ctx.poly(_clipy([(X(a), Y(g)) for a, g in zip(fs, gs)], y1, y0), "G", "ink")
    ctx.line(X(fc), y0, X(fc), y1, "fc", "dim", style=DASH)
    ctx.text(X(fc) + 5, y1 + 12, "f_c" if q is None or not isinstance(q, float) else "f_0", "fc", "l", 9)
    if k == 7:
        ctx.dim(X(r["fL"]), Y(-3) + 18, X(r["fH"]), Y(-3) + 18, "B", "BW", side=1)
    pa, pb = 350, 560
    pmin, pmax = (-90, 90) if k in (1, 2, 3, 4, 7) else (-180, 180)
    P = linmap(pmin, pmax, pb, pa)
    logx(ctx, x0, pb, x1, pa, lo, hi, "")
    chart(ctx, x0, pb, x1, pa, X, P, [], list(range(pmin, pmax + 1, 45 if pmax == 90 else 90)), "f [Hz]", "φ [°]")
    ctx.poly([(X(a), P(p)) for a, p in zip(fs, ps)], "phi", "ink")
    ctx.line(X(fc), pb, X(fc), pa, "fc", "dim", style=DASH)
    g, ph = r["G"], r["phi"]
    ctx.line(X(f), y0, X(f), y1, None, "faint", style=DOT)
    ctx.line(X(f), pb, X(f), pa, None, "faint", style=DOT)
    yg = min(max(Y(g), y1), y0)
    ctx.circle(X(f), yg, 4.5, "G", "ink", "ink")
    ctx.text(X(f) + 8, yg + 14, f"{_f(ctx, g)} dB", "G", "l", 8.5)
    ctx.circle(X(f), P(ph), 4.5, "phi", "ink", "ink")
    ctx.text(X(f) + 8, P(ph) - 12, f"{_f(ctx, ph)}°", "phi", "l", 8.5)

    anch = {"R": None, "L": None, "C": None}
    for j, e in enumerate(ser):
        a = xi + 20 + seg * j + seg / 2
        anch[e] = (a + 14, yt - 9, a + 30, yt - 60)
    anch[sh] = (xsh + 9, (yt + yb) / 2 + 20, xsh + 50, (yt + yb) / 2 + 50)
    for e in ("R", "L", "C"):
        if anch[e] is None:
            x, y = pos[e]
            anch[e] = (x + 4, y + 8, x - 20, y + 30)
        ctx.part(e, *anch[e])
    ctx.part("fc", X(fc), y1 + 40, X(fc) + 40, y1 + 20)
    if isinstance(q, float) and k == 7:
        ctx.part("Q", X(fc), Y(max(gs)), X(fc) - 40, y1 + 10)
    else:
        x, y = pos["Q"]
        ctx.part("Q", x + 4, y + 8, x - 20, y + 30)
    ctx.part("G", X(f), yg, X(f) - 40, yg + 40)
    ctx.part("phi", X(f), P(ph), X(f) - 40, P(ph) + 40)


# ================================================================ op-amp
def opamp_d(ctx):
    v, r = ctx.v, ctx.r
    cfg = round(v["cfg"])
    ox, oy = 250, 220
    pins = opamp(ctx, ox, oy, 110, "Ga", plus_top=(cfg == 2))
    (tx, ty), (bx, by), (qx, qy) = pins["top"], pins["bot"], pins["out"]
    xo = 450
    wire(ctx, [(qx, qy), (xo - 4, qy)])
    term(ctx, xo, qy)
    dot(ctx, 410, qy)
    ctx.text(xo + 10, qy, "v_o", None, "l", 10, "ink")
    nx = 210
    if cfg == 1 or cfg == 3:
        term(ctx, 50, ty)
        ctx.text(42, ty, "v_1" if cfg == 3 else "v_i", None, "r", 10, "ink")
        res(ctx, 54, ty, nx, ty, "R1")
        ctx.text(132, ty - 24, _lab(ctx, "R1"), "R1", "c", 9.5, "ink")
        wire(ctx, [(nx, ty), (tx, ty)])
        dot(ctx, nx, ty)
        wire(ctx, [(nx, ty), (nx, 100)])
        res(ctx, nx, 100, 410, 100, "Rf")
        wire(ctx, [(410, 100), (410, qy)])
        ctx.text(310, 76, _lab(ctx, "Rf"), "Rf", "c", 9.5, "ink")
        if cfg == 1:
            wire(ctx, [(bx, by), (nx, by)])
            res(ctx, nx, by, nx, 380, "R3")
            gnd(ctx, nx, 380)
            ctx.text(nx - 18, (by + 380) / 2, _lab(ctx, "R3"), "R3", "r", 9.5)
            r3 = (nx - 9, (by + 380) / 2 + 10, nx - 60, (by + 380) / 2 + 40)
            ctx.text(132, 400, f"{_lab(ctx, 'Rin')}", "Rin", "c", 9)
        else:
            term(ctx, 50, by)
            ctx.text(42, by, "v_2", None, "r", 10, "ink")
            res(ctx, 54, by, 180, by, "R1")
            wire(ctx, [(180, by), (bx, by)])
            dot(ctx, 190, by)
            res(ctx, 190, by, 190, 390, "Rf")
            gnd(ctx, 190, 390)
            ctx.text(178, (by + 390) / 2, "R_f", "Rf", "r", 9.5)
            ctx.text(70, 428, f"{_lab(ctx, 'Rin')} · {_lab(ctx, 'cmrr')}", "Rin", "l", 9)
            ctx.text(70, 450, _tr(ctx, "R₃: gerekmez (dengeli)", "R₃: not needed (balanced)"), "R3", "l", 9)
            r3 = (64, 450, 40, 440)
    else:
        term(ctx, 50, ty)
        ctx.text(42, ty, "v_i", None, "r", 10, "ink")
        res(ctx, 54, ty, tx - 20, ty, "R3")
        wire(ctx, [(tx - 20, ty), (tx, ty)])
        ctx.text(120, ty - 24, _lab(ctx, "R3"), "R3", "c", 9.5)
        r3 = (130, ty - 9, 150, ty - 50)
        wire(ctx, [(bx, by), (nx, by), (nx, 330)])
        dot(ctx, nx, 330)
        res(ctx, nx, 330, 410, 330, "Rf")
        wire(ctx, [(410, 330), (410, qy)])
        ctx.text(310, 354, _lab(ctx, "Rf"), "Rf", "c", 9.5, "ink")
        res(ctx, nx, 330, nx, 430, "R1")
        gnd(ctx, nx, 430)
        ctx.text(nx - 18, 380, _lab(ctx, "R1"), "R1", "r", 9.5, "ink")
        ctx.text(120, 300, _tr(ctx, "R_g ≈ op-amp girişi", "R_in ≈ op-amp input"), "Rin", "c", 9)
    ctx.text(ox + 58, oy + 66, _lab(ctx, "Ga"), "Ga", "c", 10, "ink")

    # çıkış dalga biçimi ve raylar
    _title(ctx, 40, 470, _tr(ctx, "Çıkış ve salınım sınırı", "Output and swing limit"))
    wx0, wx1, wy = 60, 470, 545
    Vsw, Vo = r["Vsw"], r["Vo"]
    A = max(Vsw, Vo) * 1.15
    S = 50 / A
    ctx.line(wx0, wy, wx1, wy, None, "faint")
    for sgn in (1, -1):
        ctx.line(wx0, wy - sgn * Vsw * S, wx1, wy - sgn * Vsw * S, "Vsw", "dim", style=DASH)
    ctx.text(wx1 + 4, wy - Vsw * S, f"+{ctx.val('Vsw')}", "Vsw", "l", 8.5)
    pts = []
    for j in range(161):
        t = j / 160 * 2.5 * 2 * math.pi
        y = Vo * math.sin(t)
        pts.append((wx0 + (wx1 - wx0) * j / 160, wy - max(-Vsw, min(Vsw, y)) * S))
    ctx.poly(pts, "Vo", "ink")
    ctx.text(wx0 + 4, wy + 60 * 1.0, _lab(ctx, "Vo"), "Vo", "l", 9)

    # frekans yanıtı
    GBW, f = v["GBW"] * 1e6, v["f"] * 1e3
    BW, fp = r["BW"] * 1e3, r["fp"] * 1e3
    G = abs(r["Ga"])
    lo = 10.0 ** math.floor(math.log10(min(BW, f, fp)) - 2)
    hi = 10.0 ** math.ceil(math.log10(GBW) + 0.5)
    if hi / lo > 1e9:
        lo = hi / 1e9
    x0, y0, x1, y1 = 590, 520, 960, 80
    _title(ctx, 590, 40, _tr(ctx, "Kazanç – frekans", "Gain – frequency"))
    X = logx(ctx, x0, y0, x1, y1, lo, hi)
    gtop = max(20 * math.log10(GBW / lo), 20 * math.log10(G) + 20)
    gtop = min(gtop, 140)
    Y = linmap(-20, gtop, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, [], nice(-20, gtop, 6), "f [Hz]", _tr(ctx, "kazanç [dB]", "gain [dB]"))
    pts = [(X(a), Y(min(20 * math.log10(GBW / a), gtop))) for a in (lo * (hi / lo) ** (j / 100) for j in range(101))]
    ctx.poly(_clipy(pts, y1, y0), None, "dim", style=DASH)
    ctx.text(X(GBW / 1e3) + 10, Y(60) - 6, "A_ol", None, "l", 8.5)
    pts = [(X(a), Y(20 * math.log10(G / math.sqrt(1 + (a / BW) ** 2)))) for a in (lo * (hi / lo) ** (j / 120) for j in range(121))]
    ctx.poly(_clipy(pts, y1, y0), "Ga", "ink")
    ctx.line(X(BW), y0, X(BW), Y(20 * math.log10(G) - 3), "BW", "dim", style=DOT)
    ctx.circle(X(BW), Y(20 * math.log10(G) - 3), 4, "BW", "ink", "bg")
    ctx.text(X(BW) + 6, Y(20 * math.log10(G) - 3) - 14, "f_−3dB", "BW", "l", 9)
    if lo < fp < hi:
        ctx.line(X(fp), y0, X(fp), y1, "fp", "dim", style=DASH)
        ctx.text(X(fp) - 4, y1 + 14, "f_p", "fp", "r", 9)
        fpx = X(fp)
    else:
        fpx = x1 - 20
        ctx.text(fpx, y1 + 14, "f_p", "fp", "r", 9)
    ctx.line(X(f), y0, X(f), y1, None, "faint", style=DOT)
    ctx.text(X(f) + 4, y0 - 12, "f", None, "l", 9)

    ctx.part("R1", *({1: (132, ty + 9, 100, ty + 50), 3: (160, ty - 9, 190, ty - 46)}.get(cfg, (nx + 9, 395, nx + 50, 420))))
    ctx.part("Rf", *((360, 91, 380, 50) if cfg != 2 else (360, 339, 380, 390)))
    ctx.part("R3", *r3)
    ctx.part("Ga", ox + 30, oy + 20, ox + 30, oy + 90)
    ctx.part("BW", X(BW), Y(20 * math.log10(G) - 3), X(BW) + 30, Y(20 * math.log10(G) - 3) + 40)
    ctx.part("fp", fpx, (y0 + y1) / 2, fpx + 30, (y0 + y1) / 2 + 30)
    ctx.part("Vo", wx0 + (wx1 - wx0) * 0.5, wy + min(Vo, Vsw) * S, wx0 + (wx1 - wx0) * 0.5 + 30, wy + 66)
    ctx.part("Vsw", wx1 - 40, wy + Vsw * S, wx1 - 10, wy + 70)


# ================================================================ 555
def timer(ctx):
    v, r = ctx.v, ctx.r
    m = round(v["mode"])
    mono = m == 3
    bx0, by0, bx1, by1 = 230, 150, 360, 380
    ctx.rect(bx0, by0, bx1 - bx0, by1 - by0, None, "ink", "fill")
    ctx.text((bx0 + bx1) / 2, (by0 + by1) / 2, "555", None, "c", 13, "ink", True)
    pin = {7: (bx0, 190), 6: (bx0, 270), 2: (bx0, 330), 3: (bx1, 250), 8: (260, by0), 4: (330, by0), 1: (260, by1),
           5: (330, by1)}
    names = {7: "DIS", 6: "THR", 2: "TRIG", 3: "OUT", 8: "VCC", 4: "RST", 1: "GND", 5: "CV"}
    for k, (x, y) in pin.items():
        if x == bx0:
            ctx.text(x + 6, y, f"{names[k]}", None, "l", 8)
            ctx.text(x - 4, y - 9, str(k), None, "r", 7.5, "faint")
        elif x == bx1:
            ctx.text(x - 6, y, names[k], None, "r", 8)
            ctx.text(x + 4, y - 9, str(k), None, "l", 7.5, "faint")
        elif y == by0:
            ctx.text(x, y + 12, names[k], None, "c", 8)
            ctx.text(x + 8, y - 8, str(k), None, "l", 7.5, "faint")
        else:
            ctx.text(x, y - 12, names[k], None, "c", 8)
            ctx.text(x + 8, y + 8, str(k), None, "l", 7.5, "faint")
    yv, yg, xr = 80, 500, 130
    wire(ctx, [(60, yv), (420, yv)])
    ctx.text(60, yv - 14, _lab(ctx, "Vcc"), None, "l", 9.5, "ink")
    wire(ctx, [(60, yg), (420, yg)])
    gnd(ctx, 400, yg)
    wire(ctx, [(260, yv), (260, by0)])
    wire(ctx, [(330, yv), (330, by0)])
    dot(ctx, 260, yv)
    dot(ctx, 330, yv)
    cap(ctx, 330, by1, 330, yg, None)
    wire(ctx, [(260, by1), (260, yg)])
    dot(ctx, 260, yg)
    dot(ctx, 330, yg)
    ctx.text(352, 450, "10 nF", None, "l", 8.5)
    # çıkış
    wire(ctx, [(bx1, 250), (440, 250)])
    term(ctx, 444, 250)
    ctx.text(444, 230, "OUT", None, "c", 9, "ink")
    if not mono:
        dio = round(v["dio"]) == 1
        res(ctx, xr, yv, xr, 190, "R1")
        dot(ctx, xr, yv)
        wire(ctx, [(xr, 190), (bx0, 190)])
        dot(ctx, xr, 190)
        res(ctx, xr, 190, xr, 300, "R2")
        wire(ctx, [(xr, 300), (xr, 330)])
        dot(ctx, xr, 300)
        wire(ctx, [(xr, 300), (180, 300), (180, 270), (bx0, 270)])
        wire(ctx, [(180, 300), (180, 330), (bx0, 330)])
        dot(ctx, 180, 300)
        cap(ctx, xr, 330, xr, yg, "C")
        dot(ctx, xr, yg)
        if dio:
            wire(ctx, [(xr, 190), (80, 190)])
            diode(ctx, 80, 190, 80, 300, None)
            wire(ctx, [(80, 300), (xr, 300)])
        ctx.text(xr - 18, 140, _lab(ctx, "R1"), "R1", "r", 9.5, "ink")
        ctx.text(xr + 16, 268, _lab(ctx, "R2"), "R2", "l", 9.5, "ink")
        r2 = (xr + 9, 225, xr + 50, 210)
    else:
        res(ctx, xr, yv, xr, 230, "R1")
        dot(ctx, xr, yv)
        wire(ctx, [(xr, 230), (xr, 270)])
        wire(ctx, [(xr, 250), (200, 250), (200, 190), (bx0, 190)])
        wire(ctx, [(200, 250), (200, 270), (bx0, 270)])
        dot(ctx, xr, 250)
        dot(ctx, 200, 250)
        cap(ctx, xr, 270, xr, yg, "C")
        dot(ctx, xr, yg)
        term(ctx, 60, 330)
        wire(ctx, [(64, 330), (bx0, 330)])
        ctx.text(60, 350, _tr(ctx, "tetik", "trigger"), None, "l", 9)
        ctx.text(xr - 18, 150, _lab(ctx, "R1"), "R1", "r", 9.5, "ink")
        ctx.text(60, 560, _tr(ctx, "R₂: kullanılmaz", "R₂: not used"), "R2", "l", 9)
        r2 = (70, 556, 40, 590)
    ctx.text(xr - 26, 420, _lab(ctx, "C"), "C", "r", 9.5, "ink")

    # dalga biçimleri
    x0, x1 = 560, 960
    Vcc = v["Vcc"]
    _title(ctx, 560, 50, _tr(ctx, "Kondansatör gerilimi ve çıkış", "Capacitor voltage and output"))
    ya, yb = 100, 290
    Y = linmap(0, Vcc, yb, ya)
    for frac, s in ((1 / 3, "⅓ V_CC"), (2 / 3, "⅔ V_CC")):
        ctx.line(x0, Y(frac * Vcc), x1, Y(frac * Vcc), None, "faint", style=DASH)
        ctx.text(x0 - 6, Y(frac * Vcc), s, None, "r", 8.5)
    ctx.line(x0, yb, x1, yb, None, "faint")
    ctx.text(x0 - 6, yb, "0", None, "r", 8.5)
    ctx.text(x0 - 6, ya - 18, "v_C", None, "l", 9)
    yo0, yo1 = 460, 360
    ctx.line(x0, yo0, x1, yo0, None, "faint")
    ctx.text(x0 - 6, yo1 - 18, "v_out", None, "l", 9)
    if not mono:
        th, tl = r["th"], r["tl"]
        T = th + tl
        tt = 2.4 * T
        X = linmap(0, tt, x0, x1)
        pc, po = [], []
        t, high = 0.0, True
        while t < tt - 1e-12:
            dur = th if high else tl
            for j in range(31):
                s = dur * j / 30
                if t + s > tt:
                    break
                if high:
                    vc = Vcc - (Vcc - Vcc / 3) * math.exp(-s / (th / math.log(2)))
                else:
                    vc = 2 / 3 * Vcc * math.exp(-s / (tl / math.log(2)))
                pc.append((X(t + s), Y(vc)))
            y = yo1 if high else yo0
            po += [(X(t), y), (X(min(t + dur, tt)), y)]
            t += dur
            high = not high
        ctx.poly(pc, "C", "ink")
        ctx.poly(po, None, "ink")
        yd = yo0 + 30
        ctx.ext(X(0), yo1, X(0), yd + 6)
        ctx.ext(X(th), yo1, X(th), yd + 6)
        ctx.ext(X(T), yo0, X(T), yd + 6)
        ctx.dim(X(0), yd, X(th), yd, "t_H", "th", side=1)
        ctx.dim(X(th), yd, X(T), yd, "t_L", "tl", side=1)
        ctx.dim(X(0), yd + 64, X(T), yd + 64, "T", "f", side=1)
        ctx.ext(X(0), yd, X(0), yd + 70)
        ctx.ext(X(T), yd, X(T), yd + 70)
        ctx.text(x0, 604, f"{_lab(ctx, 'th')} · {_lab(ctx, 'tl')} · {_lab(ctx, 'f')} · {_lab(ctx, 'D')}", "D", "l", 9.5)
        ctx.part("th", X(th / 2), yd, X(th / 2) - 24, yd + 36)
        ctx.part("tl", X(th + tl / 2), yd, X(th + tl / 2) + 24, yd + 36)
        ctx.part("f", X(T * 0.8), yd + 64, X(T * 0.8) + 50, yd + 44)
        ctx.part("D", x0 - 4, 604, x0 - 30, 580)
    else:
        T = r["th"]
        tt = 2.0 * T
        X = linmap(-0.25 * T, tt, x0, x1)
        tau = T / math.log(3)
        pc = [(X(-0.25 * T), Y(0)), (X(0), Y(0))]
        pc += [(X(T * j / 40), Y(Vcc * (1 - math.exp(-T * j / 40 / tau)))) for j in range(41)]
        pc += [(X(T), Y(0)), (X(tt), Y(0))]
        ctx.poly(pc, "C", "ink")
        ctx.poly([(X(-0.25 * T), yo0), (X(0), yo0), (X(0), yo1), (X(T), yo1), (X(T), yo0), (X(tt), yo0)], None, "ink")
        ctx.poly([(X(-0.25 * T), yo0 + 40), (X(-0.02 * T), yo0 + 40), (X(-0.02 * T), yo0 + 60), (X(0.04 * T), yo0 + 60),
                  (X(0.04 * T), yo0 + 40), (X(tt), yo0 + 40)], None, "dim")
        ctx.text(X(0.1 * T), yo0 + 52, _tr(ctx, "tetik (⅓ V_CC altı)", "trigger (below ⅓ V_CC)"), None, "l", 8.5)
        yd = yo1 - 20
        ctx.dim(X(0), yd, X(T), yd, f"T = {ctx.val('T')}", "th", side=-1)
        ctx.text(x0, 590, f"{_lab(ctx, 'th')} · f, D: {ctx.val('f')}", "D", "l", 9.5)
        ctx.part("th", X(T / 2), yd, X(T / 2) + 20, yd - 40)
        ctx.part("tl", X(1.5 * T), yo0, X(1.5 * T) + 20, yo0 - 40)
        ctx.part("f", x0 + 120, 590, x0 + 150, 560)
        ctx.part("D", x0 - 4, 590, x0 - 30, 560)

    ctx.part("R1", xr + 9, 120, xr + 50, 105)
    ctx.part("R2", *r2)
    ctx.part("C", xr + 17, 415, xr + 60, 430)


# ================================================================ doğrusal regülatör
def linreg(ctx):
    v, r = ctx.v, ctx.r
    yt, yb = 120, 260
    term(ctx, 50, yt, "Vin")
    term(ctx, 50, yb)
    ctx.text(50, yt - 22, _lab(ctx, "Vin"), "Vin", "l", 9.5, "ink")
    wire(ctx, [(54, yt), (200, yt)])
    wire(ctx, [(54, yb), (470, yb)])
    for x in (120, 380):
        dot(ctx, x, yt)
        cap(ctx, x, yt, x, yb)
        dot(ctx, x, yb)
    ctx.text(132, 200, "C_i", None, "l", 8.5)
    ctx.text(392, 200, "C_o", None, "l", 8.5)
    ctx.rect(200, yt - 30, 120, 70, "P", "ink", "fill")
    ctx.text(260, yt - 6, "78xx / LDO", "P", "c", 9.5, "ink", True)
    ctx.text(212, yt + 26, "IN", None, "l", 7.5)
    ctx.text(308, yt + 26, "OUT", None, "r", 7.5)
    wire(ctx, [(260, yt + 40), (260, yb)])
    dot(ctx, 260, yb)
    ctx.text(268, yt + 60, "GND", None, "l", 7.5)
    wire(ctx, [(320, yt), (440, yt)])
    dot(ctx, 440, yt)
    res(ctx, 440, yt, 440, yb, "IL")
    dot(ctx, 440, yb)
    ctx.text(470, yt - 22, _lab(ctx, "Vo"), "Vo", "r", 9.5, "ink")
    ctx.arrow(455, yt + 20, 455, yt + 60, "IL", "ink", 8)
    ctx.text(462, yt + 40, _lab(ctx, "IL"), "IL", "l", 9)
    gnd(ctx, 170, yb)
    ctx.text(260, yt - 48, _lab(ctx, "P"), "P", "c", 10, "ink")

    # ısıl direnç zinciri
    _title(ctx, 40, 330, _tr(ctx, "Isıl devre (soğutuculu)", "Thermal circuit (with heat sink)"))
    yc = 420
    xs = [90, 230, 370, 510]
    nodes = [("Tj", "T_j"), ("Tc", "T_c"), ("Ts", "T_s"), ("Ta", "T_a")]
    # güç kaynağı (akım kaynağı simgesi)
    ctx.circle(50, yc + 50, 16, "P", "ink", "bg")
    ctx.arrow(50, yc + 62, 50, yc + 38, "P", "ink", 8)
    wire(ctx, [(50, yc + 34), (50, yc), (xs[0], yc)])
    wire(ctx, [(50, yc + 66), (50, 540), (xs[3], 540)])
    ctx.text(30, yc + 50, "P_D", "P", "r", 9)
    for (k, lab), a, b in zip((("Rjc", 0), ("Rcs", 1), ("Rsa", 2)), xs, xs[1:]):
        res(ctx, a, yc, b, yc, lab[0] if isinstance(lab, tuple) else k)
        ctx.text((a + b) / 2, yc + 26, _lab(ctx, k), k, "c", 9)
    wire(ctx, [(xs[3], yc), (xs[3], 540)])
    for x, (k, s) in zip(xs, nodes):
        dot(ctx, x, yc)
        val = v["Ta"] if k == "Ta" else r[k]
        ctx.text(x, yc - 24, f"{s} = {_f(ctx, val, 3)} °C", k if k in ("Tj", "Ta") else None, "c", 9, "ink")
    ctx.text(280, 575, f"{_tr(ctx, 'soğutucusuz', 'without sink')}: {_lab(ctx, 'Tj0')} · {_lab(ctx, 'Rsareq')}", "Tj0", "c", 9)

    # sıcaklık çubukları
    x0, y0, x1, y1 = 640, 520, 960, 90
    Tjm = v["Tjmax"]
    vals = [(_tr(ctx, "ortam", "ambient"), v["Ta"], "Ta"), (_tr(ctx, "soğutucu", "sink"), r["Ts"], None),
            (_tr(ctx, "kılıf", "case"), r["Tc"], None), (_tr(ctx, "eklem", "junction"), r["Tj"], "Tj"),
            (_tr(ctx, "soğutucusuz", "no sink"), r["Tj0"], "Tj0")]
    tmax = max(Tjm, max(x for _, x, _ in vals)) * 1.1
    tmin = min(0.0, v["Ta"])
    Y = linmap(tmin, tmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, linmap(0, 1, x0, x1), Y, [], nice(tmin, tmax, 5), "", "T [°C]")
    bw = (x1 - x0) / len(vals)
    for j, (name, T, key) in enumerate(vals):
        xa = x0 + bw * j + bw * 0.2
        ctx.rect(xa, Y(T), bw * 0.6, Y(tmin) - Y(T), key, "line", "bg2" if j < 4 else None)
        ctx.text(xa + bw * 0.3, y0 + 14, name, key, "c", 8)
        ctx.text(xa + bw * 0.3, Y(T) - 10, _f(ctx, T, 3), key, "c", 8.5)
    ctx.line(x0, Y(Tjm), x1, Y(Tjm), "Tj", "dim", style=DASH)
    ctx.text(x0 + 6, Y(Tjm) - 10, f"T_j,maks = {_f(ctx, Tjm)} °C", None, "l", 8.5)

    ctx.part("Vin", 50, yt, 30, yt + 50)
    ctx.part("Vo", 440, yt, 480, yt - 50)
    ctx.part("IL", 449, yb - 40, 490, yb - 10)
    ctx.part("P", 300, yt - 30, 340, yt - 70)
    ctx.part("Tj", xs[0], yc - 36, xs[0] - 30, yc - 70)
    ctx.part("Rjc", (xs[0] + xs[1]) / 2, yc - 9, (xs[0] + xs[1]) / 2 + 20, yc - 60)
    ctx.part("Rcs", (xs[1] + xs[2]) / 2, yc - 9, (xs[1] + xs[2]) / 2 + 20, yc - 60)
    ctx.part("Rsa", (xs[2] + xs[3]) / 2, yc - 9, (xs[2] + xs[3]) / 2 + 20, yc - 60)
    ctx.part("Ta", xs[3], yc - 36, xs[3] + 40, yc - 70)
    xj = x0 + bw * 4 + bw * 0.5
    ctx.part("Tj0", xj, Y(r["Tj0"]) + 20, xj + 10, Y(r["Tj0"]) + 60)


# ================================================================ DC-DC
def dcdc(ctx):
    v, r = ctx.v, ctx.r
    t = round(v["topo"])
    cv, f = r["_cv"], r["_f"]
    yt, yb = 150, 380
    xs = 60
    vsrc(ctx, xs, yt, yb, "Vmin")
    ctx.text(xs + 26, yb - 40, _lab(ctx, "Vmin"), "Vmin", "l", 9)
    wire(ctx, [(xs, yb), (470, yb)])
    gnd(ctx, 200, yb)
    xc, xl = 380, 440
    if t == 1:                                    # buck: anahtar üstte, diyot aşağı, L seri
        ms = mosfet(ctx, 140, yt, None)
        ctx.text(140, yt + 54, "Q", None, "c", 9)
        sw = (ms["s"][0], ms["s"][1])
        wire(ctx, [(xs, yt), (xs, ms["d"][1]), (ms["d"][0], ms["d"][1])])
        wire(ctx, [sw, (sw[0], 230), (230, 230)])
        dot(ctx, 230, 230)
        diode(ctx, 230, yb, 230, 230, None)
        ind(ctx, 230, 230, 340, 230, "L")
        wire(ctx, [(340, 230), (xc, 230), (xc, 250)])
        Lpos = (285, 230)
    elif t == 2:                                  # boost: L seri, anahtar aşağı, diyot seri
        wire(ctx, [(xs, yt), (100, yt)])
        ind(ctx, 100, yt, 210, yt, "L")
        dot(ctx, 230, yt)
        wire(ctx, [(210, yt), (230, yt)])
        ms = mosfet(ctx, 214, 290, None)
        wire(ctx, [(230, yt), ms["d"]])
        wire(ctx, [ms["s"], (230, yb)])
        diode(ctx, 230, yt, 330, yt, None)
        wire(ctx, [(330, yt), (xc, yt), (xc, 250)])
        Lpos = (155, yt)
    else:                                         # eviren buck-boost: anahtar seri, L aşağı, diyot ters
        ms = mosfet(ctx, 124, yt + 4, None)
        wire(ctx, [(xs, yt), (xs, ms["d"][1]), ms["d"]])
        wire(ctx, [ms["s"], (ms["s"][0], 230), (230, 230)])
        dot(ctx, 230, 230)
        ind(ctx, 230, 230, 230, yb, "L")
        diode(ctx, 340, 230, 230, 230, None)
        wire(ctx, [(340, 230), (xc, 230), (xc, 250)])
        Lpos = (230, 305)
    dot(ctx, xc, yb)
    cap(ctx, xc, 250, xc, yb, "C")
    ctx.text(xc - 22, 330, _lab(ctx, "C"), "C", "r", 9)
    ytop = yt if t == 2 else 230
    dot(ctx, xc, ytop)
    wire(ctx, [(xc, ytop), (xl, ytop)])
    res(ctx, xl, ytop, xl, yb, "Io")
    dot(ctx, xl, yb)
    ctx.text(xl + 20, (ytop + yb) / 2 - 10, _tr(ctx, "yük", "load"), "Io", "l", 9)
    if t == 3:
        ctx.text(xl - 14, ytop + 18, "−", None, "c", 12, "ink")
        ctx.text(xl - 14, yb - 18, "+", None, "c", 11, "ink")
    ctx.text(xl + 20, (ytop + yb) / 2 + 10, _lab(ctx, "Io"), "Io", "l", 9)
    gx, gy = ms["g"]
    ctx.text(gx - 4, gy, "PWM", None, "r", 8.5)
    lx, ly = Lpos
    if t == 3:
        ctx.text(lx - 22, ly, _lab(ctx, "L"), "L", "r", 9.5, "ink")
    else:
        ctx.text(lx, ly - 26, _lab(ctx, "L"), "L", "c", 9.5, "ink")
    _title(ctx, 40, 60, fmt(dict(E.DCDC_TOPO)[t], ctx.is_tr))

    # dalga biçimi: tepe akımın en büyük olduğu girişte
    pts = [v["Vmin"], v["Vmax"]]
    Vw = max(pts, key=lambda x: cv.IL(x) + cv.ripple(x, r["L"] / 1e6, f) / 2)
    D = cv.D(Vw)
    IL = cv.IL(Vw)
    dI = cv.ripple(Vw, r["L"] / 1e6, f)
    x0, x1 = 580, 960
    _title(ctx, 580, 60, _tr(ctx, f"Bobin akımı (V_in = {_f(ctx, Vw)} V)", f"Inductor current (V_in = {_f(ctx, Vw)} V)"))
    ya, yb2 = 100, 360
    imax = (IL + dI / 2) * 1.25
    imin = min(0.0, IL - dI / 2)
    Y = linmap(imin, imax, yb2, ya)
    X = linmap(0, 3, x0, x1)
    chart(ctx, x0, yb2, x1, ya, X, Y, [], nice(imin, imax, 4), "", "i_L [A]")
    wav = []
    for c in range(3):
        wav += [(X(c), Y(max(IL - dI / 2, 0))), (X(c + D), Y(IL + dI / 2))]
    wav.append((X(3), Y(max(IL - dI / 2, 0))))
    ctx.poly(wav, "dI", "ink")
    ctx.line(x0, Y(IL), x1, Y(IL), "ILav", "dim", style=DASH)
    ctx.text(x1 - 4, Y(IL) + 12, "I_L", "ILav", "r", 9)
    ctx.line(x0, Y(IL + dI / 2), x1, Y(IL + dI / 2), "Ipk", "faint", style=DOT)
    ctx.text(x1 - 4, Y(IL + dI / 2) - 10, _lab(ctx, "Ipk"), "Ipk", "r", 8.5)
    xd = X(1 + D) + 14
    ctx.dim(xd, Y(IL - dI / 2), xd, Y(IL + dI / 2), "", "dI")
    ctx.text(xd + 8, Y(IL) - 18, "ΔI_L", "dI", "l", 9)
    # anahtar kapı sinyali
    ga, gb = 420, 470
    gw = []
    for c in range(3):
        gw += [(X(c), gb), (X(c), ga), (X(c + D), ga), (X(c + D), gb)]
    gw.append((X(3), gb))
    ctx.poly(gw, None, "ink")
    ctx.text(x0 - 6, (ga + gb) / 2, "PWM", None, "r", 8.5)
    ctx.dim(X(0), gb + 22, X(D), gb + 22, f"D·T = {_f(ctx, D * 100, 3)} %", None, side=1)
    ctx.dim(X(0), gb + 62, X(1), gb + 62, f"T = 1/f_sw = {_f(ctx, 1e6 / f, 3)} µs", None, side=1)
    ctx.text(70, 470, f"{_lab(ctx, 'Dmin')} … {ctx.val('Dmax')}", None, "l", 9.5)
    ctx.text(70, 500, f"{_lab(ctx, 'Icrit')} → {ctx.val('mode')}", "Icrit", "l", 9.5)
    ctx.text(70, 530, f"{_lab(ctx, 'Vsw')} · {_lab(ctx, 'Ploss')}", None, "l", 9.5)

    ctx.part("Vmin", xs + 14, (yt + yb) / 2 + 14, xs + 60, (yt + yb) / 2 + 50)
    ctx.part("L", lx + 10, ly - 7 if t != 3 else ly, lx + 40, ly - 50 if t != 3 else ly + 20)
    ctx.part("C", xc + 17, 300, xc + 30, 290)
    ctx.part("Io", xl + 9, yb - 40, xl + 50, yb - 10)
    ctx.part("dI", xd, Y(IL - dI / 4), xd + 40, Y(IL - dI / 2) + 60)
    ctx.part("Ipk", X(D), Y(IL + dI / 2), X(D) - 30, Y(IL + dI / 2) - 40)
    ctx.part("ILav", X(2.5), Y(IL), X(2.5) + 10, Y(IL) + 50)
    ctx.part("Icrit", 64, 500, 40, 470)


# ================================================================ PCB iz
def pcb(ctx):
    v, r = ctx.v, ctx.r
    ext = round(v["layer"]) == 1
    _title(ctx, 40, 50, _tr(ctx, "Kesit (ölçeksiz)", "Cross-section (not to scale)"))
    bx0, bx1, by0, by1 = 60, 470, 150, 300
    board = QPainterPath()
    board.addRect(bx0, by0, bx1 - bx0, by1 - by0)
    ctx.path(board, "layer", "fill", "line")
    ctx.hatch(board, None, 14)
    ctx.text(bx0 + 8, by1 - 14, "FR-4", None, "l", 9)
    w = 150
    th = 10 + 6 * v["oz"]
    xc = (bx0 + bx1) / 2
    yy = by0 - th if ext else (by0 + by1) / 2 - th / 2
    ctx.rect(xc - w / 2, yy, w, th, "w", "ink", "bg2")
    if not ext:
        ctx.line(bx0, (by0 + by1) / 2, xc - w / 2, (by0 + by1) / 2, None, "faint", style=DASH)
        ctx.line(xc + w / 2, (by0 + by1) / 2, bx1, (by0 + by1) / 2, None, "faint", style=DASH)
    ctx.dim(xc - w / 2, by0 - 44, xc + w / 2, by0 - 44, f"w = {ctx.val('w')} ({_f(ctx, r['wmil'], 3)} mil)", "w")
    ctx.ext(xc - w / 2, yy - 2, xc - w / 2, by0 - 50, "w")
    ctx.ext(xc + w / 2, yy - 2, xc + w / 2, by0 - 50, "w")
    ctx.dim(xc + w / 2 + 30, yy, xc + w / 2 + 30, yy + th, "", "oz")
    ctx.ext(xc + w / 2 + 2, yy, xc + w / 2 + 36, yy, "oz")
    ctx.ext(xc + w / 2 + 2, yy + th, xc + w / 2 + 36, yy + th, "oz")
    ctx.text(xc + w / 2 + 44, yy + th / 2, f"t = {ctx.val('oz')}", "oz", "l", 9)
    ctx.text(xc, by1 + 22, ctx.val("layer") + f" · A = {_f(ctx, r['A'])} mil²", "layer", "c", 9.5)

    # üstten görünüş
    _title(ctx, 40, 370, _tr(ctx, "Üstten görünüş", "Top view"))
    ty, tw = 450, 22
    tx0, tx1 = 90, 400
    ctx.rect(tx0, ty - tw / 2, tx1 - tx0, tw, "L", "ink", "bg2")
    ctx.circle(tx0, ty, 18, None, "ink", "bg2")
    ctx.circle(tx0, ty, 7, None, "ink", "bg")
    nv = int(min(r["nv"], 6))
    for j in range(nv):
        cx = tx1 + 30 + (j % 3) * 30
        cy = ty - 15 + (j // 3) * 30
        ctx.circle(cx, cy, 11, "nv", "ink", "bg2")
        ctx.circle(cx, cy, 4.5, "nv", "ink", "bg")
    ctx.rect(tx1, ty - 30, 100, 60 if nv > 3 else 30, None, "faint", None)
    ctx.arrow(150, ty + 34, 260, ty + 34, "I", "ink", 10)
    ctx.text(205, ty + 50, _lab(ctx, "I"), "I", "c", 9.5)
    ctx.dim(tx0, ty - 40, tx1, ty - 40, f"ℓ = {ctx.val('L')}", "L")
    ctx.text(tx1 + 50, ty + 56, f"{ctx.val('nv')} via · {_lab(ctx, 'Iv')}", "Iv", "c", 9)
    ctx.text(70, 560, f"{_lab(ctx, 'R')} · {_lab(ctx, 'dV')} · {_lab(ctx, 'P')}", "R", "l", 9.5)

    # akım – genişlik
    x0, y0, x1, y1 = 600, 520, 960, 90
    I = v["I"]
    Imax = max(I * 1.6, 1.0)
    t = v["oz"] * E.OZ_MIL
    wmax = E.ipc_area(Imax, v["dT"], E.K_INT) / t * E.MIL * 1e3
    X, Y = linmap(0, Imax, x0, x1), linmap(0, wmax, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, Imax), nice(0, wmax, 5), "I [A]", "w [mm]")
    _title(ctx, 600, 40, _tr(ctx, f"IPC-2221, ΔT = {_f(ctx, v['dT'])} °C", f"IPC-2221, ΔT = {_f(ctx, v['dT'])} °C"))
    for k, key, s in ((E.K_EXT, "layer" if ext else None, _tr(ctx, "dış", "ext.")),
                      (E.K_INT, "layer" if not ext else None, _tr(ctx, "iç", "int."))):
        pts = [(X(Imax * j / 60), Y(E.ipc_area(max(Imax * j / 60, 1e-6), v["dT"], k) / t * E.MIL * 1e3)) for j in range(61)]
        ctx.poly(_clipy(pts, y1, y0), key, "ink" if key else "dim", style=None if key else DASH)
        xe, ye = pts[-1]
        ctx.text(min(xe, x1) - 4, max(ye, y1) + 12, s, key, "r", 9)
    ctx.circle(X(I), Y(r["w"]), 5, "w", "ink", "ink")
    ctx.line(X(I), y0, X(I), Y(r["w"]), None, "faint", style=DOT)
    ctx.line(x0, Y(r["w"]), X(I), Y(r["w"]), None, "faint", style=DOT)

    ctx.part("I", 240, ty + 34, 280, ty + 60)
    ctx.part("w", xc - w / 4, yy, xc - w / 4 - 30, yy - 70)
    ctx.part("oz", xc + w / 2 + 30, yy + th / 2, xc + w / 2 + 70, yy - 30)
    ctx.part("layer", bx1 - 60, by1 - 30, bx1 - 20, by1 + 30)
    ctx.part("L", (tx0 + tx1) / 2 + 60, ty - 40, (tx0 + tx1) / 2 + 90, ty - 75)
    ctx.part("R", 64, 560, 40, 590)
    ctx.part("Iv", tx1 + 30, ty - 15, tx1 + 70, ty - 70)
    ctx.part("nv", tx1 + 60, ty - 15 + (30 if nv > 3 else 0), tx1 + 120, ty + 20)


# ================================================================ pil ömrü
def battery(ctx):
    v, r = ctx.v, ctx.r
    _title(ctx, 40, 40, _tr(ctx, "Bir çevrimde akım (zaman ölçeksiz, akım logaritmik)",
                            "Current over one cycle (time not to scale, current logarithmic)"))
    x0, y0, x1, y1 = 120, 300, 960, 80
    vals = [v["Ia"], v["Itx"], max(v["Is"] / 1e3, 1e-6), r["Iavg"]]
    lo = 10.0 ** math.floor(math.log10(min(x for x in vals if x > 0)) - 0.3)
    hi = 10.0 ** math.ceil(math.log10(max(vals)) + 0.2)
    Y = logmap(lo / 1e3, hi / 1e3, y0, y1)
    d0, d1 = _decades(lo / 1e3, hi / 1e3)
    for d in range(d0, d1 + 1):
        a = 10.0 ** d
        if lo / 1e3 * 0.999 <= a <= hi / 1e3 * 1.001:
            ctx.line(x0, Y(a), x1, Y(a), None, "faint", w=0.5)
            ctx.text(x0 - 6, Y(a), _si(a) + "A", None, "r", 8.5)
    ctx.rect(x0, y1, x1 - x0, y0 - y1, None, "faint", None)
    Ia, It, Is = v["Ia"] / 1e3, v["Itx"] / 1e3, max(v["Is"] / 1e6, lo / 1e3)
    xa, xb, xc_ = x0 + 60, x0 + 200, x0 + 280
    xs_ = x1 - 60
    prof = [(x0, Y(Is)), (xa, Y(Is)), (xa, Y(max(Ia, lo / 1e3))), (xb, Y(max(Ia, lo / 1e3))), (xb, Y(max(It, lo / 1e3))),
            (xc_, Y(max(It, lo / 1e3))), (xc_, Y(Is)), (xs_, Y(Is)), (xs_, Y(max(Ia, lo / 1e3))), (x1, Y(max(Ia, lo / 1e3)))]
    ctx.poly(prof, None, "ink")
    ctx.line(xa, Y(max(Ia, lo / 1e3)), xb, Y(max(Ia, lo / 1e3)), "Ia", "ink", w=2.2)
    ctx.line(xb, Y(max(It, lo / 1e3)), xc_, Y(max(It, lo / 1e3)), "Itx", "ink", w=2.2)
    ctx.line(xc_, Y(Is), xs_, Y(Is), "Is", "ink", w=2.2)
    xm = (xc_ + xs_) / 2
    ctx.text(xm, Y(Is) + 2, "≈", None, "c", 14, "ink")
    ctx.text((xa + xb) / 2, Y(max(Ia, lo / 1e3)) - 14, _lab(ctx, "Ia"), "Ia", "c", 9)
    ctx.text((xb + xc_) / 2, Y(max(It, lo / 1e3)) - 14, _lab(ctx, "Itx"), "Itx", "c", 9)
    ctx.text(xm + 80, Y(Is) - 14, _lab(ctx, "Is"), "Is", "c", 9)
    ctx.line(x0, Y(r["Iavg"] / 1e3), x1, Y(r["Iavg"] / 1e3), "Iavg", "dim", style=DASH)
    ctx.text(x1 - 4, Y(r["Iavg"] / 1e3) - 10, _lab(ctx, "Iavg"), "Iavg", "r", 9)
    yT = y0 + 24
    ctx.dim(xa, yT, xs_, yT, _lab(ctx, "T"), "T", side=1)
    ctx.ext(xa, Y(Is), xa, y0 + 30, "T")
    ctx.ext(xs_, Y(Is), xs_, y0 + 30, "T")

    # pay çubuğu
    _title(ctx, 40, 380, _tr(ctx, "Tüketim payları", "Consumption shares"))
    Qa, Qt, Qs = r["_Q"]
    T = v["T"]
    Qsd = r["Isd"] / 1e3 * T
    tot = Qa + Qt + Qs + Qsd
    bx, bw, by, bh = 60, 400, 410, 34
    names = [(_tr(ctx, "etkin", "active"), Qa, "Ia"), (_tr(ctx, "gönderim", "transmit"), Qt, "Itx"),
             (_tr(ctx, "uyku", "sleep"), Qs, "Is"), (_tr(ctx, "kendiliğinden", "self-disch."), Qsd, None)]
    x = bx
    for j, (n, q, key) in enumerate(names):
        wq = bw * q / tot
        if wq > 0.2:
            ctx.rect(x, by, wq, bh, key, "line", "bg2" if j % 2 == 0 else "fill")
        ctx.text(bx + j * 100, by + bh + 18, f"{n} {_f(ctx, q / tot * 100, 3)} %", key, "l", 8.5)
        x += wq
    batt(ctx, 90, 500, 590, "C")
    ctx.text(130, 530, _lab(ctx, "C"), "C", "l", 9.5, "ink")
    ctx.text(130, 552, _lab(ctx, "Cuse"), None, "l", 9)

    # kalan kapasite
    x0, y0, x1, y1 = 600, 560, 960, 400
    life = r["life_d"]
    C0 = r["Cuse"]
    X, Yc = linmap(0, life * 1.1, x0, x1), linmap(0, C0 * 1.1, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Yc, nice(0, life * 1.1, 4), nice(0, C0 * 1.1, 3), _tr(ctx, "gün", "days"), "mAh")
    ctx.line(X(0), Yc(C0), X(life), Yc(0), "life_d", "ink", w=2)
    ctx.circle(X(life), Yc(0), 4.5, "life_d", "ink", "ink")
    ctx.text(X(life), Yc(0) - 16, _lab(ctx, "life_d"), "life_d", "c", 9)

    ctx.part("C", 99, 530, 60, 600)
    ctx.part("Ia", (xa + xb) / 2, Y(max(Ia, lo / 1e3)), (xa + xb) / 2 - 30, Y(max(Ia, lo / 1e3)) + 40)
    ctx.part("Itx", (xb + xc_) / 2, Y(max(It, lo / 1e3)), (xb + xc_) / 2 + 20, Y(max(It, lo / 1e3)) + 40)
    ctx.part("Is", xm + 40, Y(Is), xm + 40, Y(Is) - 40)
    ctx.part("T", (xa + xs_) / 2 + 100, yT, (xa + xs_) / 2 + 130, yT + 34)
    ctx.part("Iavg", x1 - 150, Y(r["Iavg"] / 1e3), x1 - 180, Y(r["Iavg"] / 1e3) - 40)
    ctx.part("life_d", X(life * 0.5), Yc(C0 * 0.5), X(life * 0.5) + 40, Yc(C0 * 0.5) - 40)


# ================================================================ MOSFET
def mosfet_d(ctx):
    v, r = ctx.v, ctx.r
    xm, ym = 300, 330
    ms = mosfet(ctx, xm, ym, "Rds")
    dx, dy = ms["d"]
    sx, sy = ms["s"]
    yv = 90
    wire(ctx, [(120, yv), (dx, yv)])
    term(ctx, 120, yv)
    ctx.text(110, yv, f"V_DD = {ctx.val('Vds')}", "Vds", "r", 9.5)
    ind(ctx, dx, yv, dx, 230, None)
    ctx.text(dx + 16, 160, _tr(ctx, "endüktif yük", "inductive load"), None, "l", 9)
    wire(ctx, [(dx, 230), (dx, dy)])
    dot(ctx, dx, 250)
    wire(ctx, [(dx, 250), (420, 250)])
    diode(ctx, 420, 250, 420, yv, None)
    wire(ctx, [(420, yv), (dx, yv)])
    dot(ctx, dx, yv)
    ctx.arrow(dx + 14, 265, dx + 14, 290, "Id", "ink", 8)
    ctx.text(dx + 22, 278, _lab(ctx, "Id"), "Id", "l", 9)
    wire(ctx, [(sx, sy), (sx, 440)])
    gnd(ctx, sx, 440)
    gx, gy = ms["g"]
    res(ctx, 170, gy, gx, gy, None, body=36)
    ctx.text((170 + gx) / 2, gy - 22, "R_g", None, "c", 8.5)
    ctx.poly([(110, gy - 26), (110, gy + 26), (160, gy)], "Qg", "ink", closed=True, fill="bg")
    wire(ctx, [(160, gy), (170, gy)])
    ctx.text(100, gy, _tr(ctx, "sürücü", "driver"), "Qg", "r", 9)
    ctx.text(135, gy + 44, _lab(ctx, "Qg"), "Qg", "c", 9)
    ctx.text(xm + 30, ym + 24, _lab(ctx, "Rds"), "Rds", "l", 9)

    # kayıp çubukları
    x0, x1, y1 = 70, 470, 490
    items = [("Pc", "P_ilt"), ("Psw", "P_sw"), ("Pq", "P_oss"), ("Pg", "P_g")]
    pm = max(r[k] for k, _ in items) or 1
    for j, (k, s) in enumerate(items):
        yy = y1 + j * 26
        ctx.text(x0 + 46, yy, s, k, "r", 8.5)
        ctx.rect(x0 + 52, yy - 8, (x1 - x0 - 140) * r[k] / pm, 16, k, "line", "bg2")
        ctx.text(x0 + 58 + (x1 - x0 - 140) * r[k] / pm, yy, f"{_f(ctx, r[k], 3)} W", k, "l", 8.5)
    _title(ctx, 70, 455, f"{_lab(ctx, 'P')} · {_lab(ctx, 'Tj')}")

    # anahtarlama dalga biçimleri (açma, kapama)
    tr_, tf_ = max(v["tr"], 1e-3), max(v["tf"], 1e-3)
    tp = (tr_ + tf_) * 2.5
    X = linmap(0, 2 * tp, 580, 960)
    _title(ctx, 560, 50, _tr(ctx, "Anahtarlama geçişleri (doğrusal yaklaşım)", "Switching transitions (linear approximation)"))
    ya, yb = 90, 150
    ctx.poly([(X(0), yb), (X(tp * 0.3), yb), (X(tp * 0.3 + tr_ * 0.5), ya), (X(tp + tp * 0.3), ya),
              (X(tp + tp * 0.3 + tf_ * 0.5), yb), (X(2 * tp), yb)], None, "dim")
    ctx.text(570, (ya + yb) / 2, "v_GS", None, "r", 9)
    va, vb = 200, 330
    ton = tp * 0.3 + tr_ * 0.5
    toff = tp + tp * 0.3 + tf_ * 0.5
    vds = [(X(0), va), (X(ton), va), (X(ton + tr_), vb), (X(toff), vb), (X(toff + tf_), va), (X(2 * tp), va)]
    idd = [(X(0), vb), (X(ton), vb), (X(ton + tr_), va), (X(toff), va), (X(toff + tf_), vb), (X(2 * tp), vb)]
    ctx.poly(vds, "Vds", "ink")
    ctx.poly(idd, "Id", "dim", style=DASH)
    ctx.text(570, va, "v_DS", "Vds", "r", 9)
    ctx.text(570, vb, "i_D", "Id", "r", 9)
    pa, pb = 400, 480
    pw = [(X(0), pb), (X(ton), pb), (X(ton + tr_ / 2), pa), (X(ton + tr_), pb), (X(toff), pb),
          (X(toff + tf_ / 2), pa), (X(toff + tf_), pb), (X(2 * tp), pb)]
    ctx.poly(pw, "Psw", "ink", closed=False)
    ctx.line(X(ton + tr_), pb - 6, X(toff), pb - 6, "Pc", "ink", w=2.2)
    ctx.text(570, (pa + pb) / 2, "p(t)", None, "r", 9)
    ctx.dim(X(ton), pb + 26, X(ton + tr_), pb + 26, "t_r", "tr", side=1)
    ctx.dim(X(toff), pb + 26, X(toff + tf_), pb + 26, "t_f", "tf", side=1)
    ctx.ext(X(ton), va, X(ton), pb + 32, "tr")
    ctx.ext(X(ton + tr_), vb, X(ton + tr_), pb + 32, "tr")
    ctx.ext(X(toff), vb, X(toff), pb + 32, "tf")
    ctx.ext(X(toff + tf_), va, X(toff + tf_), pb + 32, "tf")
    ctx.text((X(ton + tr_) + X(toff)) / 2, pb - 20, "I_D²·R_DS(on)", "Pc", "c", 8.5)

    ctx.part("Vds", 120, yv, 80, yv + 40)
    ctx.part("Id", dx + 14, 280, dx + 60, 300)
    ctx.part("Rds", xm, ym + 15, xm - 40, ym + 70)
    ctx.part("Qg", 130, gy, 130, gy - 60)
    ctx.part("tr", X(ton + tr_ / 2), pb + 26, X(ton + tr_ / 2) - 30, pb + 60)
    ctx.part("tf", X(toff + tf_ / 2), pb + 26, X(toff + tf_ / 2) + 30, pb + 60)
    xp = x0 + 58 + (x1 - x0 - 140) * r["Pc"] / pm
    ctx.part("Pc", xp + 50, y1, xp + 90, y1 - 24)
    ctx.part("Psw", X(ton + tr_ / 2), pa, X(ton + tr_ / 2) + 40, pa - 30)
    ctx.part("Tj", 64, 455, 40, 425)


# hesap kimliği -> (çizim işlevi, [anahtar, ...]); anahtar sırası numara sırasıdır
ELECTRONICS_DIAGRAMS = {
    "led_resistor": (led, ["Vs", "R", "Vf", "I", "P", "eta", "dI"]),
    "divider": (divider, ["Vin", "R1", "R2", "RL", "Vout", "Vmin", "Rth", "I"]),
    "rc_filter": (rc_filter, ["R", "C", "L", "fc", "Q", "G", "phi"]),
    "opamp": (opamp_d, ["R1", "Rf", "R3", "Ga", "BW", "fp", "Vo", "Vsw"]),
    "timer555": (timer, ["R1", "R2", "C", "th", "tl", "f", "D"]),
    "linear_reg": (linreg, ["Vin", "Vo", "IL", "P", "Tj", "Rjc", "Rcs", "Rsa", "Ta", "Tj0"]),
    "dcdc": (dcdc, ["Vmin", "L", "C", "Io", "dI", "Ipk", "ILav", "Icrit"]),
    "pcb_trace": (pcb, ["I", "w", "oz", "layer", "L", "R", "Iv", "nv"]),
    "battery_life": (battery, ["C", "Ia", "Itx", "Is", "T", "Iavg", "life_d"]),
    "mosfet_loss": (mosfet_d, ["Vds", "Id", "Rds", "Qg", "tr", "tf", "Pc", "Psw", "Tj"]),
}
