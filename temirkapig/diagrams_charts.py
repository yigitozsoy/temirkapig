"""Diyagram ve malzeme hesaplarının 2B çizimleri: Moody (log–log), demir–sementit faz diyagramı, TTT / CCT,
psikrometrik diyagram, çelik kütüphanesi (R_m – A dağılımı + gerilme–uzama eğrisi), demir dışı / plastik kütüphanesi
(R_m – ρ, Ashby tipi)."""
import math

from PyQt6.QtCore import Qt

from .calc import charts as C
from .calc.alloy_data import ALLOYS, CATS as ALLOY_CATS
from .calc.materials import CAT_EN, steel
from .calc.steel_data import CATS, STEELS

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _n(x, d=0):
    return f"{x:.{d}f}"


def logmap(v0, v1, p0, p1):
    a, b = math.log10(v0), math.log10(v1)
    return lambda v: p0 + (p1 - p0) * (math.log10(max(v, 1e-30)) - a) / (b - a)


def linmap(v0, v1, p0, p1):
    return lambda v: p0 + (p1 - p0) * (v - v0) / (v1 - v0)


def _pl(ctx, pts, key=None, kind="line", closed=False, style=None, fill=None, w=None):
    """ctx.poly; iki noktadan azsa çizmez (kalınlık Ctx'te sabit, w yok sayılır)."""
    if len(pts) >= 2:
        ctx.poly(pts, key, kind, closed, style, fill)


def _frame(ctx, x0, y0, x1, y1):
    ctx.rect(x0, y1, x1 - x0, y0 - y1, None, "faint", None)


def _sup(e):
    return "10" + str(e).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))


# ---------------------------------------------------------------- Moody
def moody(ctx):
    v, r = ctx.v, ctx.r
    Re, eD = v["Re"], v["eD"]
    x0, x1, y0, y1 = 90, 830, 560, 60
    X = logmap(6e2, 1e8, x0, x1)
    Y = logmap(0.008, 0.1, y0, y1)
    clip = lambda p: (min(max(p[0], x0), x1), min(max(p[1], y1), y0))
    # ızgara
    for e in range(3, 9):
        for m in range(1, 10):
            x = X(m * 10 ** e)
            if x0 <= x <= x1:
                ctx.line(x, y0, x, y1, None, "faint", w=0.9 if m == 1 else 0.4)
        if X(10 ** e) >= x0:
            ctx.text(X(10 ** e), y0 + 16, _sup(e), None, "c", 9)
    for f in (0.008, 0.009, 0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.1):
        ctx.line(x0, Y(f), x1, Y(f), None, "faint", w=0.4)
        if f in (0.008, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.1):
            ctx.text(x0 - 6, Y(f), _n(f, 3).rstrip("0").replace(".", "," if ctx.is_tr else "."), None, "r", 8.5)
    _frame(ctx, x0, y0, x1, y1)
    ctx.text((x0 + x1) / 2, y0 + 32, _tr(ctx, "Reynolds sayısı  Re = V·D/ν", "Reynolds number  Re = V·D/ν"), None, "c", 10)
    ctx.text(x0 - 50, (y0 + y1) / 2 - 10, "f", None, "c", 12, "ink", True)
    ctx.text(x1 + 74, y1 - 22, "ε/D", None, "c", 10, "ink", True)
    # geçiş bölgesi
    ctx.rect(X(2300), y1, X(4000) - X(2300), y0 - y1, None, "faint", "bg2")
    ctx.text((X(2300) + X(4000)) / 2, y1 + 14, _tr(ctx, "geçiş", "transition"), None, "c", 8.5)
    # laminer
    lam = [clip((X(re), Y(64 / re))) for re in [6e2 * (2300 / 6e2) ** (k / 30) for k in range(31)]]
    _pl(ctx, lam, "flam", "ink")
    ctx.text(X(1100) + 8, Y(64 / 1100) - 4, "f = 64/Re", "flam", "l", 9)
    # Colebrook eğrileri
    res = [4000 * (1e8 / 4000) ** (k / 80) for k in range(81)]
    for ed in C.MOODY_ED:
        pts = [clip((X(re), Y(C.colebrook(re, ed)))) for re in res]
        _pl(ctx, pts, None, "line", w=1.0)
        if ed == 0:
            lab = _tr(ctx, "pürüzsüz", "smooth")
        elif ed < 1e-3:
            mm, ee = f"{ed:.0e}".split("e")
            lab = f"{mm}·{_sup(int(ee))}"
        else:
            lab = f"{ed:g}".replace(".", ",") if ctx.is_tr else f"{ed:g}"
        ctx.text(x1 + 8, pts[-1][1] + (6 if ed == 0 else 0), lab, None, "l", 8)
    # seçili ε/D eğrisi ve tam pürüzlü sınır
    if Re >= 2300:
        pts = [clip((X(re), Y(C.colebrook(re, eD)))) for re in [max(Re / 30, 2300) * (min(Re * 30, 1e8) / max(Re / 30, 2300)) ** (k / 40) for k in range(41)]]
        _pl(ctx, pts, "f", "ink", w=2.2)
    bnd = [(X(200 / (ed * math.sqrt(C.f_rough(ed)))), Y(C.f_rough(ed))) for ed in
           [1e-5 * (0.05 / 1e-5) ** (k / 40) for k in range(41)]]
    _pl(ctx, [clip(p) for p in bnd if p[0] <= x1], "Rer", "line", style=DASH)
    ctx.text(X(2e6), Y(0.05), _tr(ctx, "tam pürüzlü", "fully rough"), "Rer", "c", 9.5)
    if eD > 0:
        fr = C.f_rough(eD)
        ctx.line(x0, Y(fr), x1, Y(fr), "fr", "faint", style=DOT)
        if r["Rer"] < 1e8:
            ctx.circle(X(r["Rer"]), Y(fr), 4, "Rer", "ink", "bg")
    # nokta
    px, py = clip((X(Re), Y(r["f"])))
    ctx.line(px, y0, px, py, "f", "dim", style=DASH)
    ctx.line(x0, py, px, py, "f", "dim", style=DASH)
    ctx.circle(px, py, 6, "f", "ink", "ink")
    ctx.text(px + 10, py - 14, ctx.lab("f"), "f", "l", 10, "ink", True)
    if Re >= 2300:
        ctx.circle(px, Y(r["fSJ"]), 3, "fSJ", "line", "bg")
    ctx.text(460, 614, ctx.val("reg"), "reg", "c", 10, "ink", True)
    ctx.part("f", px, py, px + 50, py - 50)
    ctx.part("flam", X(1300), Y(64 / 1300), X(1300) + 40, Y(64 / 1300) + 50)
    ctx.part("fr", x1 - 120, Y(fr) if eD > 0 else y1 + 40, x1 - 80, (Y(fr) if eD > 0 else y1 + 40) - 30)
    ctx.part("Rer", X(2e6), Y(0.05), X(2e6) + 50, Y(0.05) - 40)
    ctx.part("fSJ", px, Y(r["fSJ"]) if Re >= 2300 else py, px - 40, py + 50)
    ctx.part("reg", 340, 614, 280, 600)


# ---------------------------------------------------------------- demir – sementit
def iron_carbon(ctx):
    v, r = ctx.v, ctx.r
    c, T = v["c"], v["T"]
    x0, x1, y0, y1 = 90, 880, 540, 50
    xm = x0 + 0.55 * (x1 - x0)
    X = lambda cc: x0 + (xm - x0) * cc / 2.11 if cc <= 2.11 else xm + (x1 - xm) * (cc - 2.11) / (6.67 - 2.11)
    Y = linmap(300, 1600, y0, y1)
    P = lambda cc, tt: (X(cc), Y(tt))
    for t in range(300, 1601, 100):
        ctx.line(x0, Y(t), x1, Y(t), None, "faint", w=0.4)
        ctx.text(x0 - 6, Y(t), str(t), None, "r", 8.5)
    for cc in (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 6.67):
        ctx.line(X(cc), y0, X(cc), y1, None, "faint", w=0.4)
        ctx.text(X(cc), y0 + 14, (f"{cc:g}".replace(".", ",") if ctx.is_tr else f"{cc:g}"), None, "c", 8.5)
    ctx.line(xm, y0, xm, y1, None, "faint", style=DOT)
    ctx.text(xm - 6, y1 + 12, _tr(ctx, "çelik", "steel"), None, "r", 8.5, "faint")
    ctx.text(xm + 6, y1 + 12, _tr(ctx, "dökme demir", "cast iron"), None, "l", 8.5, "faint")
    _frame(ctx, x0, y0, x1, y1)
    ctx.text(x0 + 120, y0 + 30, _tr(ctx, "karbon oranı  C, % (kütle)", "carbon content  C, wt %"), None, "c", 10)
    ctx.text(x0 - 46, y1 - 18, "T, °C", None, "c", 10)
    # sınır çizgileri
    L = lambda pts, key=None, kind="ink", style=None: _pl(ctx, [P(*q) for q in pts], key, kind, style=style)
    L([(0, 1538), (.53, 1495), (4.3, 1148), (6.67, 1227)])                        # likidüs
    L([(0, 1538), (.09, 1495), (.53, 1495)])                                     # δ solidüs + peritektik
    L([(.17, 1495), (2.11, 1148), (6.67, 1148)])                                  # γ solidüs + ötektik
    L([(0, 1394), (.09, 1495)], kind="line")
    L([(0, 1394), (.17, 1495)], kind="line")
    L(C.A3T, "Acrit")                                                              # A₃
    L(C.ACM, "Acrit")                                                              # A_cm
    L([(.022, 727), (6.67, 727)], "A1")                                            # ötektoid
    L([(0, 912), (.022, 727)] + [(cc, tt) for cc, tt in sorted(C.ALS, reverse=True)], None, "line")
    L([(6.67, 300), (6.67, 1227)], None, "line")
    # bölge adları
    names = [(3.5, 1420, _tr(ctx, "sıvı (L)", "liquid (L)"), 0), (1.0, 1100, _tr(ctx, "östenit γ", "austenite γ"), 0),
             (1.55, 1380, "L + γ", 0), (6.0, 1172, "L + Fe₃C", 0), (3.3, 980, "γ + Fe₃C", 0),
             (3.3, 520, "α + Fe₃C", 0), (0.3, 1000, "γ", 0)]
    for cc, tt, s, _ in names:
        ctx.text(X(cc), Y(tt), s, None, "c", 10)
    ctx.text(X(0.06), Y(1450), "δ", None, "l", 9)
    ctx.text(X(0.1), Y(760), "α+γ", None, "l", 8.5)
    ctx.text(X(0.012), Y(560), "α", None, "l", 8.5)
    for cc, tt, s in ((0.76, 727, "0,76" if ctx.is_tr else "0.76"), (4.3, 1148, "4,3" if ctx.is_tr else "4.3"),
                      (2.11, 1148, "2,11" if ctx.is_tr else "2.11")):
        ctx.circle(X(cc), Y(tt), 3, None, "ink", "ink")
        ctx.text(X(cc), Y(tt) + 13, s, None, "c", 8)
    ctx.text(X(5.9), Y(727) - 10, "727 °C", "A1", "c", 8.5)
    ctx.text(X(5.0), Y(1148) + 12, "1148 °C", None, "c", 8.5)
    ctx.text(X(0.62), Y(560), _tr(ctx, "perlit", "pearlite"), None, "c", 8.5, "faint")
    ctx.text(X(4.3), Y(1060), _tr(ctx, "ledeburit", "ledeburite"), None, "c", 8.5, "faint")
    # üst kritik sıcaklık çizgisi
    if c <= 2.11:
        ctx.line(x0, Y(r["Acrit"]), X(c), Y(r["Acrit"]), "Acrit", "faint", style=DOT)
    # bağ çizgisi ve kaldıraç
    px, py = P(c, T)
    tie = r["tie"]
    if tie:
        a, b = X(tie[0]), X(tie[1])
        ctx.line(a, py, px, py, "w2", "ink", w=2.2)
        ctx.line(px, py, b, py, "w1", "ink", w=2.2)
        for x, k in ((a, "c1"), (b, "c2")):
            ctx.circle(x, py, 4.5, k, "ink", "bg")
            ctx.line(x, py, x, y0, k, "faint", style=DOT)
    ctx.line(px, y0, px, py, None, "dim", style=DASH)
    ctx.circle(px, py, 6, "region", "ink", "ink")
    ctx.text(px + 12, py - 16, ctx.val("region"), "region", "l", 10, "ink", True)
    # oda sıcaklığı mikroyapısı (alt şerit)
    bx0, bx1, by = 90, 880, 600
    acc = bx0
    for (nm, frac), k in zip(r["rs"], range(9)):
        w = (bx1 - bx0) * frac
        ctx.rect(acc, by - 2, w, 18, "room", "line", "bg2" if k % 2 else "fill")
        if w > 70:
            ctx.text(acc + w / 2, by + 7, f"{nm[0] if ctx.is_tr else nm[1]} {frac * 100:.0f} %", "room", "c", 8.5, "ink")
        acc += w
    ctx.text(bx1, by - 10, _tr(ctx, "oda sıcaklığı (yavaş soğuma): ", "room temperature (slow cooling): ") + ctx.val("cls"),
             "cls", "r", 9)
    ctx.part("region", px, py, px + 50, py - 50)
    if tie:
        ctx.part("c1", X(tie[0]), py, X(tie[0]) - 20, py - 40)
        ctx.part("c2", X(tie[1]), py, X(tie[1]) + 20, py - 40)
        ctx.part("w1", (px + X(tie[1])) / 2, py, (px + X(tie[1])) / 2, py + 40)
        ctx.part("w2", (px + X(tie[0])) / 2, py, (px + X(tie[0])) / 2, py + 40)
    else:
        for k, dx in (("c1", -30), ("c2", 30), ("w1", 40), ("w2", -40)):
            ctx.part(k, px, py, px + dx, py + 40)
    ya = Y(r["Acrit"])
    ctx.part("Acrit", x0 + 40, ya, x0 + 80, ya - 30)
    ctx.part("A1", X(5.0), Y(727), X(5.0) + 30, Y(727) + 30)
    ctx.part("room", (bx0 + bx1) / 2, by, (bx0 + bx1) / 2 + 40, by - 30)
    ctx.part("cls", bx1 - 150, by - 10, bx1 - 110, by - 40)


# ---------------------------------------------------------------- TTT / CCT
PH_KEYS = (("F", ("ferrit", "ferrite")), ("P", ("perlit", "pearlite")), ("B", ("beynit", "bainite")),
           ("M", ("martensit", "martensite")), ("RA", ("kalıntı γ", "retained γ")))


def ttt_cct(ctx):
    v, r = ctx.v, ctx.r
    s = r["s"]
    x0, x1, y0, y1 = 90, 660, 560, 60
    X = logmap(0.1, 1e5, x0, x1)
    Y = linmap(0, 900, y0, y1)
    clip = lambda p: (min(max(p[0], x0), x1), min(max(p[1], y1), y0))
    for e in range(-1, 6):
        ctx.line(X(10 ** e), y0, X(10 ** e), y1, None, "faint", w=0.6)
        ctx.text(X(10 ** e), y0 + 15, _sup(e) if e not in (0, 1) else str(10 ** e), None, "c", 8.5)
    for t in range(0, 901, 100):
        ctx.line(x0, Y(t), x1, Y(t), None, "faint", w=0.4)
        ctx.text(x0 - 6, Y(t), str(t), None, "r", 8.5)
    _frame(ctx, x0, y0, x1, y1)
    ctx.text((x0 + x1) / 2, y0 + 34, _tr(ctx, "zaman  t, s (log)", "time  t, s (log)"), None, "c", 10)
    ctx.text(x0 - 46, y1 - 18, "T, °C", None, "c", 10)
    ctx.text((x0 + x1) / 2, y1 - 22, s["name"], None, "c", 10.5, "ink", True)
    # kritik çizgiler
    for key, t, lab in (("A3", s["A3"], "A₃"), (None, s["A1"], "A₁"), ("Ms", s["Ms"], "Mₛ")):
        ctx.line(x0, Y(t), x1, Y(t), key, "line", style=DASH)
        ctx.text(x1 + 6, Y(t), f"{lab} {t}", key, "l", 8.5)
    for f, lab in ((.5, "M₅₀"), (.9, "M₉₀")):
        t = s["Ms"] + math.log(1 - f) / 0.011
        if t > 0:
            ctx.line(x0, Y(t), x1, Y(t), "M", "faint", style=DOT)
            ctx.text(x1 + 6, Y(t), lab, "M", "l", 8)
    # C eğrileri (başlangıç %1, bitiş %99)
    kf = C.K_fin(s["n"])
    for k in ("F", "P", "B"):
        if not s[k]:
            continue
        top = C.t_up(s, k)
        Ts = [s[k]["Tl"] + (top - s[k]["Tl"]) * j / 80 for j in range(1, 80)]
        if k == "B":
            Ts = [t for t in Ts if t > s["Ms"] - 40]
        st = [clip((X(C.t_start(s, k, t)), Y(t))) for t in Ts if C.t_start(s, k, t) < 1e6]
        fin = [clip((X(C.t_start(s, k, t) * kf), Y(t))) for t in Ts if C.t_start(s, k, t) * kf < 1e6]
        if k != "F":
            _pl(ctx, st, k, "ink")
            _pl(ctx, fin, k, "line", style=DASH)
        else:
            _pl(ctx, st, k, "line", style=DOT)
        if st:
            j = min(range(len(st)), key=lambda i: st[i][0])
            ctx.text(st[j][0] - 8, st[j][1], k, k, "r", 9.5, "ink", True)
    # soğuma eğrileri
    T0 = max(s["A3"] + 50, 850)
    cool = lambda tau: [clip((X(t), Y(25 + (T0 - 25) * math.exp(-t / tau)))) for t in
                        [0.1 * 10 ** (j / 20) for j in range(121)] if 25 + (T0 - 25) * math.exp(-t / tau) > 30]
    if round(v["mode"]) == 1:
        for k_, nm, tau in C.MEDIA:
            if abs(tau - r["tau"]) > 1e-9:
                _pl(ctx, cool(tau), None, "faint")
        _pl(ctx, cool(r["tau"]), "rate", "ink", w=2.4)
        nm = next(n for k_, n, t in C.MEDIA if abs(t - r["tau"]) < 1e-9)
        tl = r["tau"] * math.log((T0 - 25) / (300 - 25))
        ctx.text(X(tl) + 8, Y(300) - 4, nm[0] if ctx.is_tr else nm[1], "rate", "l", 9.5, "ink", True)
    else:
        Th, th = v["Th"], v["th"]
        path = [clip((X(0.1), Y(T0))), clip((X(0.1), Y(Th))), clip((X(th), Y(Th))), clip((X(th), Y(25)))]
        _pl(ctx, path, "rate", "ink", w=2.4)
        ctx.text(clip((X(th), 0))[0] + 8, Y(Th) - 12, f"{Th:.0f} °C · {th:g} s", "rate", "l", 9.5, "ink", True)
    if r["vcr"] == r["vcr"]:
        _pl(ctx, cool(675 / r["vcr"]), "vcr", "line", style=DASH)
    # sonuç çubuğu
    bx, bw, by0, by1 = 780, 70, 540, 90
    ctx.text(bx + bw / 2, by1 - 24, _tr(ctx, "mikroyapı", "microstructure"), None, "c", 10, "ink", True)
    acc = by0
    for k, nm in PH_KEYS:
        f = r[k] / 100
        h = (by0 - by1) * f
        if h > 0.5:
            ctx.rect(bx, acc - h, bw, h, k, "line", "bg2" if k in ("P", "M") else "fill")
            if h > 16:
                ctx.text(bx + bw + 8, acc - h / 2, f"{nm[0] if ctx.is_tr else nm[1]} {r[k]:.0f} %", k, "l", 9)
        acc -= h
    ctx.rect(bx, by1, bw, by0 - by1, None, "line", None)
    ctx.text(bx + bw / 2, by0 + 22, ctx.lab("HV"), "HV", "c", 10.5, "ink", True)
    if r["HRC"] == r["HRC"]:
        ctx.text(bx + bw / 2, by0 + 40, f"≈ {r['HRC']:.0f} HRC", "HV", "c", 9)
    # parça noktaları
    ctx.part("rate", x0 + 40, Y(T0 - 60), x0 + 80, Y(T0 - 60) - 30)
    ctx.part("Ms", x0 + 200, Y(s["Ms"]), x0 + 240, Y(s["Ms"]) - 30)
    ctx.part("A3", x0 + 300, Y(s["A3"]), x0 + 340, Y(s["A3"]) - 25)
    ctx.part("vcr", X(1), Y(500), X(1) - 40, Y(500) + 40)
    acc = by0
    for k, _ in PH_KEYS:
        h = (by0 - by1) * r[k] / 100
        ctx.part(k, bx, acc - h / 2, bx - 40, acc - h / 2 - 20)
        acc -= h
    ctx.part("HV", bx + bw / 2, by0 + 22, bx - 20, by0 + 50)


# ---------------------------------------------------------------- psikrometri
def psychro(ctx):
    v, r = ctx.v, ctx.r
    t, p = v["t"], v["p"]
    ta, tb = min(-10.0, t - 5), max(50.0, t + 5)
    Wmax = max(30.0, r["W"] * 1.15)
    x0, x1, y0, y1 = 80, 840, 560, 60
    X = linmap(ta, tb, x0, x1)
    Y = linmap(0, Wmax, y0, y1)
    Wg = lambda tt, phi: min(1000 * C.W_of(phi * C.p_ws(tt), p), Wmax * 3) if C.p_ws(tt) * phi < p else Wmax * 3
    tsat_top = next((tt / 4 for tt in range(int(ta * 4), int(tb * 4) + 1) if Wg(tt / 4, 1) > Wmax), tb)
    # ızgara: kuru termometre
    for tt in range(int(math.ceil(ta / 5) * 5), int(tb) + 1, 5):
        yt = Y(min(Wg(tt, 1), Wmax))
        ctx.line(X(tt), y0, X(tt), yt, None, "faint", w=0.5)
        ctx.text(X(tt), y0 + 14, str(tt), None, "c", 8.5)
    step = 5 if Wmax <= 40 else 10
    for w in range(0, int(Wmax) + 1, step):
        tl = next((tt / 4 for tt in range(int(ta * 4), int(tb * 4) + 1) if Wg(tt / 4, 1) >= w), tb)
        ctx.line(X(max(tl, ta)), Y(w), x1, Y(w), None, "faint", w=0.5)
        ctx.text(x1 + 6, Y(w), str(w), None, "l", 8.5)
    ctx.line(x0, y0, x1, y0, None, "line")
    ctx.line(x1, y0, x1, y1, None, "line")
    ctx.text((x0 + x1) / 2, y0 + 34, _tr(ctx, "kuru termometre sıcaklığı  t, °C", "dry-bulb temperature  t, °C"), None, "c", 10)
    ctx.text(x1 + 40, y1 - 22, "x, g/kg", None, "c", 10)
    # bağıl nem eğrileri
    ts = [ta + (tb - ta) * k / 120 for k in range(121)]
    for phi in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        pts = [(X(tt), Y(Wg(tt, phi))) for tt in ts if Wg(tt, phi) <= Wmax]
        _pl(ctx, pts, None, "ink" if phi == 1 else "line", w=2.0 if phi == 1 else 0.8)
        if pts and phi < 1 and (phi <= 0.5 or phi in (0.6, 0.8)):
            ctx.text(pts[-1][0] - 4, pts[-1][1] - 8, f"{phi * 100:.0f} %", None, "r", 8)
    # entalpi çizgileri (kJ/kg)
    for h in range(-10, 200, 10):
        seg = []
        for tt in ts:
            w = (h - 1.006 * tt) / (2501 + 1.86 * tt) * 1000
            if 0 <= w <= min(Wg(tt, 1), Wmax):
                seg.append((X(tt), Y(w)))
        if len(seg) > 1:
            _pl(ctx, seg, None, "faint", style=DOT)
            ctx.text(seg[0][0] - 4, seg[0][1] - 6, str(h), None, "r", 7.5, "faint")
    ctx.text(X(ta + (tsat_top - ta) * 0.45) - 30, Y(Wmax * 0.55), _tr(ctx, "h, kJ/kg", "h, kJ/kg"), None, "r", 9)
    # nokta ve yardımcı çizgiler
    W = r["W"]
    px, py = X(t), Y(W)
    ctx.line(px, y0, px, py, None, "dim", style=DASH)
    ctx.line(px, py, x1, py, "W", "dim", style=DASH)
    if r["tdp"] == r["tdp"]:
        ctx.line(X(r["tdp"]), py, px, py, "tdp", "ink", w=2)
        ctx.circle(X(r["tdp"]), py, 4.5, "tdp", "ink", "bg")
        ctx.text(X(r["tdp"]) - 8, py, ctx.lab("tdp"), "tdp", "r", 9.5)
    twb = r["twb"]
    wb = 1000 * C.W_of(C.p_ws(twb), p)
    ctx.line(px, py, X(twb), Y(wb), "twb", "ink", w=2)
    ctx.circle(X(twb), Y(wb), 4.5, "twb", "ink", "bg")
    ctx.text(X(twb) - 8, Y(wb) - 12, ctx.lab("twb"), "twb", "r", 9.5)
    hx = lambda tt: (r["h"] - 1.006 * tt) / (2501 + 1.86 * tt) * 1000
    hl = [(X(tt), Y(hx(tt))) for tt in ts if 0 <= hx(tt) <= min(Wg(tt, 1), Wmax)]
    if len(hl) > 1:
        _pl(ctx, hl, "h", "line", style=DASH)
    ctx.circle(px, py, 6, "W", "ink", "ink")
    ctx.text(px + 10, py - 14, f"t = {t:g} °C · φ = {v['rh']:g} %", None, "l", 10, "ink", True)
    ctx.text(x1 - 4, py - 10, ctx.lab("W"), "W", "r", 9.5)
    ctx.text(x0 + 10, y1 + 10, f"{ctx.lab('h')}   ·   {ctx.lab('v')}   ·   p = {p:g} kPa", "h", "l", 9.5)
    ctx.part("W", x1 - 30, py, x1 - 60, py - 40)
    ctx.part("h", hl[len(hl) // 2][0] if hl else px, hl[len(hl) // 2][1] if hl else py, (hl[len(hl) // 2][0] if hl else px) + 40, (hl[len(hl) // 2][1] if hl else py) - 40)
    ctx.part("tdp", X(r["tdp"]) if r["tdp"] == r["tdp"] else px, py, (X(r["tdp"]) if r["tdp"] == r["tdp"] else px) - 30, py + 40)
    ctx.part("twb", X(twb), Y(wb), X(twb) - 40, Y(wb) - 30)
    ctx.part("v", px, py, px + 40, py + 40)


# ---------------------------------------------------------------- çelik kütüphanesi
MARK = {"yapi": 0, "karbon": 0, "islah": 0, "otomat": 0, "sementasyon": 1, "alasimli": 1, "rulman": 1, "takim": 2,
        "paslanmaz": 3, "dokme": 4, "zirh": 5}


def _mark(ctx, x, y, m, key=None, big=False):
    s = 6 if big else 3.6
    fill = "ink" if big else "bg"
    if m == 0:
        ctx.circle(x, y, s, key, "line", fill)
    elif m == 1:
        ctx.rect(x - s, y - s, 2 * s, 2 * s, key, "line", fill)
    elif m == 2:
        _pl(ctx, [(x, y - s * 1.3), (x + s * 1.2, y + s), (x - s * 1.2, y + s)], key, "line", True, fill=fill)
    elif m == 3:
        _pl(ctx, [(x, y - s * 1.3), (x + s * 1.3, y), (x, y + s * 1.3), (x - s * 1.3, y)], key, "line", True, fill=fill)
    elif m == 4:
        ctx.line(x - s, y - s, x + s, y + s, key, "line")
        ctx.line(x - s, y + s, x + s, y - s, key, "line")
    else:
        ctx.circle(x, y, s, key, "ink", "ink" if big else "bg2")


def steel_lib(ctx):
    v, r = ctx.v, ctx.r
    m = r["m"]
    # sol: R_m – A dağılımı
    x0, x1, y0, y1 = 80, 560, 520, 70
    X = linmap(0, 2800, x0, x1)
    Y = linmap(0, 60, y0, y1)
    for k in range(0, 2801, 400):
        ctx.line(X(k), y0, X(k), y1, None, "faint", w=0.4)
        ctx.text(X(k), y0 + 14, str(k), None, "c", 8.5)
    for k in range(0, 61, 10):
        ctx.line(x0, Y(k), x1, Y(k), None, "faint", w=0.4)
        ctx.text(x0 - 6, Y(k), str(k), None, "r", 8.5)
    _frame(ctx, x0, y0, x1, y1)
    ctx.text((x0 + x1) / 2, y0 + 34, _tr(ctx, "çekme dayanımı  R_m, MPa", "tensile strength  R_m, MPa"), None, "c", 10)
    ctx.text(x0 - 40, y1 - 18, "A, %", None, "c", 10)
    for s in STEELS:
        same = s["cat"] == m["cat"]
        _mark(ctx, X(s["rm"]), Y(s["A"]), MARK[s["cat"]], "cat" if same else None)
    px, py = X(m["rm"]), Y(m["A"])
    _mark(ctx, px, py, MARK[m["cat"]], "rm", True)
    ctx.text(px + 10, py - 14, m["product"], "rm", "l" if px < x1 - 120 else "r", 10.5, "ink", True)
    # gösterge
    seen, ly = [], y1 + 14
    for cat in CATS:
        mk = MARK[cat]
        if mk in seen:
            continue
        seen.append(mk)
        group = [c_ for c_ in CATS if MARK[c_] == mk]
        nm = " / ".join((CATS[c_] if ctx.is_tr else CAT_EN[c_]).split(" (")[0].split(" / ")[0] for c_ in group[:2])
        _mark(ctx, x1 - 200, ly, mk)
        ctx.text(x1 - 190, ly, nm, None, "l", 8)
        ly += 16
    _sigma_eps(ctx, m, r, f"{m['product']} · {m['state']}", "hb")
    ctx.text(500, 600, ctx.val("cat") + "  ·  " + _tr(ctx, "kaynak: ", "weld: ") + ctx.val("weld").split(" · ")[0]
             + "  ·  " + _tr(ctx, "korozyon: ", "corrosion: ") + ctx.val("corr").split(" · ")[0], "weld", "c", 9.5)
    ctx.part("rm", px, py, px + 40, py + 40)
    ctx.part("cat", x0 + 60, y1 + 40, x0 + 100, y1 + 70)
    ctx.part("weld", 500, 600, 460, 585)


def _sigma_eps(ctx, m, r, title, hard_key):
    """Sağda idealize gerilme–uzama eğrisi (R_p, R_m, A, σ_em); akma oranı 1'de doğrusal gevrek kopma."""
    gx0, gx1, gy0, gy1 = 650, 960, 520, 90
    smax = max(m["rm"] * 1.15, 30 if m["rm"] < 150 else 300)
    emax = max(m["A"] * 1.15, 3)
    GX = linmap(0, emax, gx0, gx1)
    GY = linmap(0, smax, gy0, gy1)
    ctx.arrow(gx0, gy0, gx1 + 16, gy0, None, "dim", 9)
    ctx.arrow(gx0, gy0, gx0, gy1 - 16, None, "dim", 9)
    ctx.text(gx1 + 18, gy0 + 16, "ε, %", None, "r", 9.5)
    ctx.text(gx0, gy1 - 30, "σ, MPa", None, "c", 9.5)
    ey = m["rp"] / (m["E"] * 1000) * 100
    if m["rp"] >= m["rm"]:                                          # akma yok: doğrusala yakın, kopmaya kadar
        ef = max(m["A"], ey)
        eu = ef
        pts = [(0, 0), (ey * 0.7, m["rm"] * 0.7)]
        pts += [(ey * 0.7 + (ef - ey * 0.7) * k / 10, m["rm"] * (0.7 + 0.3 * (k / 10) ** 0.8)) for k in range(1, 11)]
    else:
        eu = max(ey * 2, min(m["A"] * 0.55, m["A"] - 0.2)) if m["A"] > 0.5 else ey * 1.3
        ef = max(m["A"], eu * 1.02)
        pts = [(0, 0), (ey, m["rp"])]
        for k in range(1, 21):
            f = k / 20
            pts.append((ey + (eu - ey) * f, m["rp"] + (m["rm"] - m["rp"]) * (1 - (1 - f) ** 2.2)))
        for k in range(1, 11):
            f = k / 10
            pts.append((eu + (ef - eu) * f, m["rm"] * (1 - 0.12 * f ** 1.6)))
    _pl(ctx, [(GX(e), GY(s_)) for e, s_ in pts], "rm", "ink", w=2.2)
    ctx.line(gx0, GY(m["rp"]), GX(min(ey, ef)), GY(m["rp"]), "rp", "faint", style=DASH)
    if m["rp"] < m["rm"]:
        ctx.text(gx0 - 6, GY(m["rp"]), _n(m["rp"]), "rp", "r", 8.5)
    ctx.line(gx0, GY(m["rm"]), GX(eu), GY(m["rm"]), "rm", "faint", style=DASH)
    ctx.text(gx0 - 6, GY(m["rm"]), _n(m["rm"]), "rm", "r", 8.5)
    ctx.line(gx0, GY(r["sall"]), gx1, GY(r["sall"]), "sall", "line", style=DOT)
    ctx.text(gx1, GY(r["sall"]) - 10, ctx.lab("sall"), "sall", "r", 9)
    ctx.line(GX(ef), GY(pts[-1][1]), GX(ef), gy0, "A", "faint", style=DASH)
    ctx.text(GX(ef), gy0 + 14, f"A = {_n(m['A'])} %", "A", "c", 8.5)
    ctx.text((gx0 + gx1) / 2, gy1 - 50, title, None, "c", 11, "ink", True)
    ctx.text((gx0 + gx1) / 2, gy0 + 42, ctx.lab("E") + "  ·  " + ctx.lab(hard_key), "E", "c", 9)
    ctx.part("rp", GX(ey), GY(m["rp"]), GX(ey) + 40, GY(m["rp"]) + 40)
    ctx.part("sall", gx1 - 60, GY(r["sall"]), gx1 - 90, GY(r["sall"]) + 30)
    ctx.part("A", GX(ef), gy0, GX(ef) - 30, gy0 - 40)
    ctx.part("E", GX(ey / 2), GY(m["rp"] / 2), GX(ey / 2) + 40, GY(m["rp"] / 2) + 30)


ALLOY_MARK = {"al": 0, "cu": 1, "ti": 2, "pl": 3}


def alloy_lib(ctx):
    """Sol: R_m – ρ (log–log, Ashby tipi), çelikler gri arka plan, eş özgül dayanım çizgileri; sağ: σ–ε."""
    r = ctx.r
    m = r["m"]
    x0, x1, y0, y1 = 80, 560, 520, 70
    X = logmap(0.8, 10, x0, x1)
    Y = logmap(10, 3000, y0, y1)
    for k in (1, 2, 3, 5, 8, 10):
        ctx.line(X(k), y0, X(k), y1, None, "faint", w=0.4)
        ctx.text(X(k), y0 + 14, str(k), None, "c", 8.5)
    for k in (10, 20, 50, 100, 200, 500, 1000, 2000, 3000):
        ctx.line(x0, Y(k), x1, Y(k), None, "faint", w=0.4)
        ctx.text(x0 - 6, Y(k), str(k), None, "r", 8.5)
    for sp in (10, 30, 100, 300):                                   # R_m / ρ = sabit (kN·m/kg)
        a, b = max(0.8, 10 / sp), min(10, 3000 / sp)
        if a < b:
            ctx.line(X(a), Y(sp * a), X(b), Y(sp * b), None, "faint", style=DOT)
            ctx.text(X(b) - 4, Y(sp * b) + 10, f"{sp}", None, "r", 7.5)
    _frame(ctx, x0, y0, x1, y1)
    ctx.text((x0 + x1) / 2, y0 + 34, _tr(ctx, "yoğunluk  ρ, g/cm³", "density  ρ, g/cm³"), None, "c", 10)
    ctx.text(x0 - 40, y1 - 18, "R_m, MPa", None, "c", 10)
    for s_ in STEELS:
        ctx.circle(X(s_["density"]), Y(s_["rm"]), 2.2, None, "faint", "faint")
    for a_ in ALLOYS:
        _mark(ctx, X(a_["density"]), Y(a_["rm"]), ALLOY_MARK[a_["cat"]], "cat" if a_["cat"] == m["cat"] else None)
    px, py = X(m["density"]), Y(m["rm"])
    _mark(ctx, px, py, ALLOY_MARK[m["cat"]], "rm", True)
    ctx.text(px + 10, py - 14, m["product"], "rm", "l" if px < x1 - 120 else "r", 10.5, "ink", True)
    ly = y0 - 16 * 5
    for cat, mk in ALLOY_MARK.items():
        _mark(ctx, x1 - 170, ly, mk)
        ctx.text(x1 - 160, ly, ALLOY_CATS[cat][0 if ctx.is_tr else 1], None, "l", 8)
        ly += 16
    ctx.circle(x1 - 170, ly, 2.2, None, "faint", "faint")
    ctx.text(x1 - 160, ly, _tr(ctx, "çelikler (karşılaştırma)", "steels (reference)"), None, "l", 8)
    ctx.text(x0 + 8, y1 + 14, _tr(ctx, "noktalı: R_m/ρ, kN·m/kg", "dotted: R_m/ρ, kN·m/kg"), None, "l", 8)
    _sigma_eps(ctx, m, r, m["product"] + (f" · {m['state']}" if m["state"] != "—" else ""), "hard")
    ctx.text(500, 600, ctx.val("cat") + "  ·  " + _tr(ctx, "kaynak: ", "weld: ") + ctx.val("weld")
             + "  ·  " + _tr(ctx, "korozyon: ", "corrosion: ") + ctx.val("corr") + "  ·  T_maks " + ctx.val("tmax"),
             "weld", "c", 9.5)
    ctx.part("rm", px, py, px + 40, py + 40)
    cy = y0 - 80 + 16 * list(ALLOY_MARK).index(m["cat"])
    ctx.part("cat", x1 - 176, cy, x1 - 230, cy - 30)
    ctx.part("weld", 500, 600, 460, 585)
    ctx.part("tmax", 595, 600, 635, 570)
    ctx.part("hard", 805, 562, 845, 540)


CHART_DIAGRAMS = {
    "moody": (moody, ["f", "fSJ", "flam", "fr", "Rer", "reg"]),
    "iron_carbon": (iron_carbon, ["region", "c1", "w1", "c2", "w2", "Acrit", "A1", "room", "cls"]),
    "ttt_cct": (ttt_cct, ["rate", "F", "P", "B", "M", "RA", "HV", "Ms", "A3", "vcr"]),
    "psychro": (psychro, ["W", "h", "tdp", "twb", "v"]),
    "steel_lib": (steel_lib, ["rm", "rp", "A", "E", "sall", "cat", "weld"]),
    "alloy_lib": (alloy_lib, ["rm", "rp", "A", "E", "sall", "cat", "weld", "tmax", "hard"]),
}
