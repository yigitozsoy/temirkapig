"""2B çizimler (civil). Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar);
grafikler diagrams_elem.chart / nice / linmap ile.

Betonarme kiriş (kesit + gerinim + gerilme bloğu), kesme (görünüş: sarılma ve orta bölge etriyeleri, kesit, kesme
dayanımları çubuk grafiği), kolon (kesit + N–M diyagramı), tek doğrultuda döşeme (plan, moment diyagramı, kesit),
beton karışımı (1 m³ hacim sütunu, çökme konisi, s/ç – dayanım ve f_cm(t) grafikleri)."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import civil as CV
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _pl(ctx, pts, key=None, kind="line", closed=False, style=None, fill=None):
    if len(pts) >= 2:
        ctx.poly(pts, key, kind, closed, style, fill)


def _stirrup_path(x0, y0, w, h, t, r):
    """Etriye: dış kenarı (x0, y0, w, h), kalınlık t, köşe yarıçapı r (halka yol)."""
    outer = QPainterPath()
    outer.addRoundedRect(QRectF(x0, y0, w, h), r + t, r + t)
    inner = QPainterPath()
    inner.addRoundedRect(QRectF(x0 + t, y0 + t, w - 2 * t, h - 2 * t), r, r)
    return outer.subtracted(inner)


def _section(ctx, x0, y0, b, h, cc, dst, sc, bars, key=None, st_key=None):
    """Betonarme kesit: beton (soluk dolgu), etriye, donatı daireleri. bars = [(x mm, y mm, Ø, anahtar), ...]
    (sol üst köşeden)."""
    body = QPainterPath()
    body.addRect(QRectF(x0, y0, b * sc, h * sc))
    ctx.path(body, key, "bg2", "line")
    t = max(dst * sc, 1.2)
    ctx.path(_stirrup_path(x0 + cc * sc, y0 + cc * sc, (b - 2 * cc) * sc, (h - 2 * cc) * sc, t, 1.5 * dst * sc),
             st_key, "dim", "dim")
    for x, y, d, k in bars:
        ctx.circle(x0 + x * sc, y0 + y * sc, max(d / 2 * sc, 2.2), k, "ink", "ink")


# ================================================================ 1. kirişte eğilme
def rc_beam(ctx):
    v, r = ctx.v, ctx.r
    b, h, cc = v["b"], v["h"], v["cc"]
    dst, dl = CV.bar_of(v["dst"]), CV.bar_of(v["dl"])
    sc = min(230 / b, 400 / h)
    cx, Yt = 190, 110
    x0, Yb = cx - b * sc / 2, Yt + h * sc
    x1 = x0 + b * sc
    n, n1 = r["n"], r["n1"]
    yb1 = h - cc - dst - dl / 2
    avail = b - 2 * (cc + dst)
    step = (avail - dl) / max(n1 - 1, 1)
    bars = [(cc + dst + dl / 2 + step * k, yb1, dl, "sel") for k in range(n1)]
    smin = max(dl, 25)
    bars += [(cc + dst + dl / 2 + step * k, yb1 - dl - smin, dl, "sel") for k in range(n - n1)]
    if r["As2"] > 0:
        n2 = int(str(r["sel2"]).split("Ø")[0])
        d2, k2 = dl, "sel2"
    else:
        n2, d2, k2 = 2, 12, "sel2"
    st2 = (avail - d2) / max(n2 - 1, 1)
    yt2 = cc + dst + d2 / 2
    bars += [(cc + dst + d2 / 2 + st2 * k, yt2, d2, k2) for k in range(n2)]
    _section(ctx, x0, Yt, b, h, cc, dst, sc, bars, None, "dst")
    # ölçüler
    ctx.dim(x0, Yb + 34, x1, Yb + 34, f"b_w = {_f(ctx, b)}", "b", 1, 14)
    ctx.ext(x0, Yb + 4, x0, Yb + 40, "b")
    ctx.ext(x1, Yb + 4, x1, Yb + 40, "b")
    ctx.dim(x0 - 34, Yt, x0 - 34, Yb, f"h = {_f(ctx, h)}", "h", 1, 30)
    ctx.ext(x0 - 4, Yt, x0 - 40, Yt, "h")
    ctx.ext(x0 - 4, Yb, x0 - 40, Yb, "h")
    yd = Yt + yb1 * sc
    ctx.dim(x1 + 26, Yt, x1 + 26, yd, f"d = {_f(ctx, r['d'])}", "d", -1, 30)
    ctx.ext(x1 + 4, Yt, x1 + 32, Yt, "d")
    ctx.ext(x0 + bars[n1 - 1][0] * sc, yd, x1 + 32, yd, "d")
    ctx.dim(x1 + 62, Yb - cc * sc, x1 + 62, Yb, f"c_c = {_f(ctx, cc)}", "cc", -1, 34)
    ctx.ext(x1 + 4, Yb - cc * sc, x1 + 68, Yb - cc * sc, "cc")
    ctx.ext(x1 + 4, Yb, x1 + 68, Yb, "cc")
    if n1 >= 2:
        xa = x0 + (bars[0][0] + dl / 2) * sc
        xb = x0 + (bars[1][0] - dl / 2) * sc
        ys = yd + dl * sc / 2 + 12
        ctx.dim(xa, ys, xb, ys, "s", "s_cl", 1, 10)
    # tarafsız eksen
    yc = Yt + r["c"] * sc
    ctx.line(x0 - 14, yc, 880, yc, "c", "dim", style=DASH)
    ctx.text(884, yc, _tr(ctx, "t.e.", "N.A."), "c", "l", 9)

    # gerinim diyagramı
    xs = 470
    emax = max(CV.ECU * 1000, r["eps_s"])
    k = 100 / emax
    ecu = CV.ECU * 1000
    ctx.line(xs, Yt - 10, xs, Yb + 10, None, "faint")
    _pl(ctx, [(xs, Yt), (xs - ecu * k, Yt), (xs, yc)], "c", "ink", True, fill="bg2")
    _pl(ctx, [(xs, yc), (xs + r["eps_s"] * k, yd), (xs, yd)], "eps_s", "ink", True, fill="bg2")
    ctx.line(xs - ecu * k, Yt, xs + r["eps_s"] * k, yd, None, "ink")
    ctx.text(xs - ecu * k - 4, Yt - 14, f"ε_cu = {_f(ctx, ecu)}‰", None, "r", 9)
    ctx.text(xs + r["eps_s"] * k + 6, yd + 2, f"ε_s = {_f(ctx, r['eps_s'])}‰", "eps_s", "l", 9)
    xe = xs + r["eyd"] * k
    ctx.line(xe, yd - 8, xe, yd + 8, None, "dim")
    ctx.text(xe, yd + 20, "ε_yd", None, "c", 8.5)
    ctx.dim(xs + 18, Yt, xs + 18, yc, f"c = {_f(ctx, r['c'])}", "c", -1, 32)
    ctx.text(xs, Yb + 34, _tr(ctx, "birim şekil değiştirme", "strain"), None, "c", 9.5)

    # gerilme bloğu ve kuvvetler
    xq = 700
    wq = 64
    ya = Yt + r["a"] * sc
    ctx.line(xq, Yt - 10, xq, Yb + 10, None, "faint")
    ctx.rect(xq - wq, Yt, wq, ya - Yt, "a", "ink", "bg2")
    ctx.text(xq - wq / 2, Yt - 14, "0,85·f_cd" if ctx.is_tr else "0.85·f_cd", "a", "c", 9)
    ctx.dim(xq - wq - 16, Yt, xq - wq - 16, ya, f"a = {_f(ctx, r['a'])}", "a", 1, 34)
    ymid = (Yt + ya) / 2
    ctx.arrow(xq + 70, ymid, xq + 4, ymid, "Mr", "ink", 11)
    Fs = r["As_p"] * r["fyd"] / 1000
    ctx.text(xq + 74, ymid, "F_c", "Mr", "l", 9.5)
    ctx.arrow(xq, yd, xq + 80, yd, "As", "ink", 11)
    ctx.text(xq + 84, yd, f"F_s = {_f(ctx, Fs)} kN", "As", "l", 9.5)
    if r["As2"] > 0:
        y2 = Yt + r["dd"] * sc
        ctx.arrow(xq + 60, y2, xq + 4, y2, "sel2", "ink", 9)
        ctx.text(xq + 64, y2 + 12, "F_s'", "sel2", "l", 9)
    ctx.dim(xq + 46, ymid, xq + 46, yd, "z", "Mr", 1, 12)
    ctx.text(xq - wq / 2, Yb + 34, _tr(ctx, "gerilme ve kuvvetler", "stress and forces"), None, "c", 9.5)
    ctx.text(xq + 84, yd + 20, f"A_s,ger = {ctx.val('As')}", "As", "l", 9)

    # alt satırlar
    ys0 = 576
    top = ctx.val("sel2")
    ctx.text(40, ys0, f"{_tr(ctx, 'Alt', 'Bottom')}: {r['sel']} (A_s = {ctx.val('As_p')})  ·  "
                      f"{_tr(ctx, 'üst', 'top')}: {top}", "sel", "l", 10, "ink", True)
    ctx.text(40, ys0 + 22, f"ρ = {_f(ctx, r['rho'])}   (ρ_min = {_f(ctx, r['rho_min'])}, ρ_maks = "
                           f"{_f(ctx, r['rho_max'])})  ·  {ctx.val('kind')}", "rho", "l", 9.5)
    ctx.text(600, ys0, f"M_r = {ctx.val('Mr')}  {'≥' if r['util'] <= 1 else '<'}  M_d = {ctx.val('Md')}",
             "Mr", "l", 10, "ink", True)
    ctx.text(600, ys0 + 22, f"M_d / M_r = {_f(ctx, r['util'], 3)}  ·  k₁ = {_f(ctx, r['k1'])}  ·  "
                            f"f_cd = {ctx.val('fcd')}", "Mr", "l", 9.5)

    xb0 = x0 + bars[0][0] * sc
    ctx.part("b", x0 + 0.2 * b * sc, Yb + 34, x0 - 50, Yb + 40)
    ctx.part("h", x0 - 34, Yt + 0.3 * h * sc, x0 - 70, Yt + 0.2 * h * sc)
    ctx.part("cc", x1 + 62, Yb - cc * sc / 2, x1 + 100, Yb + 30)
    ctx.part("dst", x0 + cc * sc + dst * sc / 2, Yt + 0.5 * h * sc, x0 + 30, Yt + 0.45 * h * sc)
    ctx.part("d", x1 + 26, Yt + 0.35 * r["d"] * sc, x1 + 70, Yt + 0.25 * r["d"] * sc)
    ctx.part("sel", xb0, yd, x0 - 70, Yb - 30)
    ctx.part("sel2", x0 + (cc + dst + d2 / 2) * sc, Yt + yt2 * sc, x0 - 20, Yt - 30)
    ctx.part("s_cl", (x0 + (bars[0][0] + bars[min(1, n1 - 1)][0]) / 2 * sc), yd + dl * sc / 2 + 12, cx + 10, Yb - 70)
    ctx.part("c", xs - 6, yc, xs - 70, yc + 50)
    ctx.part("eps_s", xs + r["eps_s"] * k * 0.6, yd - 4, xs + 60, yd + 50)
    ctx.part("a", xq - wq / 2, ya - 6, xq - wq - 40, ya + 40)
    ctx.part("As", xq + 60, yd, xq + 120, yd + 50)
    ctx.part("Mr", xq + 40, ymid, xq + 100, Yt - 30)
    ctx.part("rho", 40, ys0 + 22, 18, ys0 + 22)


# ================================================================ 2. kirişte kesme
def rc_shear(ctx):
    v, r = ctx.v, ctx.r
    b, h, cc = v["b"], v["h"], v["cc"]
    dst, dl = CV.bar_of(v["dst"]), CV.bar_of(v["dl"])
    Lb = 8 * h
    cw = max(b, 0.8 * h)
    ex = 860 / (Lb + 2 * cw)
    xL = 70 + cw * ex
    xR = xL + Lb * ex
    Yt = 110
    Yb = Yt + h * ex
    # kolonlar ve kiriş
    for xa in (70, xR):
        body = QPainterPath()
        body.addRect(QRectF(xa, 52, cw * ex, 230))
        ctx.path(body, None, "fill", "line")
        ctx.hatch(body, None, 10)
    ctx.rect(xL, Yt, xR - xL, Yb - Yt, None, "line", "bg2")
    yi0, yi1 = Yt + (cc + dst / 2) * ex, Yb - (cc + dst / 2) * ex
    ctx.line(xL - 0.6 * cw * ex, yi0 + 3, xR + 0.6 * cw * ex, yi0 + 3, None, "ink", w=1.6)
    ctx.line(xL - 0.6 * cw * ex, yi1 - 3, xR + 0.6 * cw * ex, yi1 - 3, None, "ink", w=1.6)
    lc, sc_, sm = r["l_conf"], r["s_conf"], r["s_mid"]
    pos = []
    x = 50.0
    while x <= lc + 1e-6:
        pos.append((x, "st_conf"))
        x += sc_
    x = pos[-1][0] + sm
    while x <= Lb / 2:
        pos.append((x, "st_mid"))
        x += sm
    for x, key in pos:
        for xx in (xL + x * ex, xR - x * ex):
            ctx.line(xx, yi0, xx, yi1, key, "line" if key == "st_mid" else "ink", w=1.3)
    # yayılı yük
    for k in range(13):
        xa = xL + (xR - xL) * (k + 0.5) / 13
        ctx.arrow(xa, Yt - 34, xa, Yt - 3, None, "dim", 7)
    ctx.line(xL, Yt - 34, xR, Yt - 34, None, "dim")
    # ölçüler
    ctx.dim(xL, Yb + 24, xL + lc * ex, Yb + 24, f"l_sar = 2h = {_f(ctx, lc)}", "l_conf", 1, 13)
    ctx.dim(xR - lc * ex, Yb + 24, xR, Yb + 24, "2h", "l_conf", 1, 13)
    ctx.ext(xL + lc * ex, Yb, xL + lc * ex, Yb + 30, "l_conf")
    ctx.ext(xR - lc * ex, Yb, xR - lc * ex, Yb + 30, "l_conf")
    if len(pos) > 2:
        xa, xb = xL + pos[1][0] * ex, xL + pos[2][0] * ex
        ctx.dim(xa, Yt - 48, xb, Yt - 48, f"s = {_f(ctx, sc_)}", "s_conf", -1, 12)
    mids = [p for p, k in pos if k == "st_mid"]
    if len(mids) >= 2:
        xa, xb = xL + mids[0] * ex, xL + mids[1] * ex
        ctx.dim(xa, Yt - 48, xb, Yt - 48, f"s = {_f(ctx, sm)}", "s_mid", -1, 12)
    ctx.text(xL + lc * ex / 2, Yb + 56, r["st_conf"], "st_conf", "c", 10.5, "ink", True)
    ctx.text((xL + xR) / 2, Yb + 56, r["st_mid"], "st_mid", "c", 10.5, "ink", True)
    ctx.text(xR - lc * ex / 2, Yb + 56, r["st_conf"], "st_conf", "c", 10.5, "ink", True)
    ctx.text((xL + xR) / 2, Yb + 76, _tr(ctx, "ilk etriye kolon yüzünden 50 mm  ·  çizim boyu 8h",
                                         "first stirrup 50 mm from face  ·  drawn length 8h"), None, "c", 8.5)

    # kesit
    ss = min(200 / b, 200 / h)
    sx0, sy0 = 190 - b * ss / 2, 360
    yb1 = h - cc - dst - dl / 2
    avail = b - 2 * (cc + dst)
    nb = 3 if avail > 3 * dl + 2 * 25 else 2
    step = (avail - dl) / (nb - 1)
    bars = [(cc + dst + dl / 2 + step * k, yb1, dl, None) for k in range(nb)]
    bars += [(cc + dst + dl / 2, cc + dst + dl / 2, dl, None), (b - cc - dst - dl / 2, cc + dst + dl / 2, dl, None)]
    _section(ctx, sx0, sy0, b, h, cc, dst, ss, bars, None, "st_mid")
    legs = r["legs"]
    if legs > 2:
        for kk in range(1, legs - 1):
            xx = sx0 + (cc + (b - 2 * cc) * kk / (legs - 1)) * ss
            ctx.line(xx, sy0 + cc * ss, xx, sy0 + (h - cc) * ss, "st_mid", "dim", w=max(dst * ss, 1.2))
    yd = sy0 + yb1 * ss
    sx1 = sx0 + b * ss
    ctx.dim(sx1 + 24, sy0, sx1 + 24, yd, f"d = {_f(ctx, r['d'])}", "d", -1, 30)
    ctx.ext(sx1 + 4, sy0, sx1 + 30, sy0, "d")
    ctx.ext(sx1 - (cc + dst + dl / 2) * ss, yd, sx1 + 30, yd, "d")
    ctx.text(190, sy0 + h * ss + 22, f"b_w × h = {_f(ctx, b)} × {_f(ctx, h)}  ·  n_w = {legs}", None, "c", 9.5)
    ctx.text(190, sy0 + h * ss + 44, f"A_sw/s = {ctx.val('Asw_req')}  (min {ctx.val('Asw_min')})", "Asw_req", "c", 9.5)

    # kesme dayanımları
    gx0, gx1 = 520, 940
    vmax = max(r["Vmax"], r["Ve"], v["Vd"]) * 1.05
    X = linmap(0, vmax, gx0, gx1)
    rows = [("Vc", "V_c", r["Vc"]), ("Vcr", "V_cr", r["Vcr"]), ("Vr", "V_r", r["Vr"]),
            (None, _tr(ctx, "V_r (sarılma)", "V_r (confined)"), r["Vr_c"]), ("Vmax", "V_maks", r["Vmax"]),
            (None, "V_e (TBDY)", r["Ve"])]
    y0 = 372
    for t in nice(0, vmax, 5):
        ctx.line(X(t), y0 - 12, X(t), y0 + 6 * 30 - 6, None, "faint", w=0.5)
        ctx.text(X(t), y0 + 6 * 30 + 6, _f(ctx, t), None, "c", 8.5)
    ctx.text((gx0 + gx1) / 2, y0 + 6 * 30 + 28, "V [kN]", None, "c", 9.5)
    ycen = {}
    for kk, (key, lab, val) in enumerate(rows):
        yy = y0 + 30 * kk
        ycen[key] = yy + 9
        ctx.rect(gx0, yy, X(val) - gx0, 18, key, "line", "fill" if key else "bg2")
        ctx.text(gx0 - 8, yy + 9, lab, key, "r", 9.5)
        ctx.text(X(val) + 6, yy + 9, _f(ctx, val), key, "l", 8.5)
    xd = X(v["Vd"])
    ctx.line(xd, y0 - 16, xd, y0 + 6 * 30 - 6, "Vd", "ink", style=DASH, w=1.6)
    ctx.text(xd, y0 - 26, f"V_d = {ctx.val('Vd')}", "Vd", "c", 10, "ink", True)

    ctx.part("l_conf", xL + lc * ex / 2, Yb + 24, xL + lc * ex / 2 - 40, Yb + 90)
    ctx.part("s_conf", xL + (pos[1][0] + pos[min(2, len(pos) - 1)][0]) / 2 * ex, Yt - 48, xL + 30, Yt - 80)
    xm = xL + (mids[0] + mids[min(1, len(mids) - 1)]) / 2 * ex if mids else (xL + xR) / 2
    ctx.part("s_mid", xm, Yt - 48, xm + 40, Yt - 80)
    ctx.part("st_conf", xL + pos[0][0] * ex, (Yt + Yb) / 2, xL + 20, Yb + 90)
    xs_ = xL + (mids[0] if mids else Lb / 2) * ex
    ctx.part("st_mid", xs_, (Yt + Yb) / 2, xs_ + 40, Yb + 90)
    ctx.part("d", sx1 + 24, (sy0 + yd) / 2, sx1 + 70, sy0 + 20)
    ctx.part("Asw_req", 330, sy0 + h * ss + 44, 370, sy0 + h * ss + 64)
    for key in ("Vc", "Vcr", "Vr", "Vmax"):
        ctx.part(key, gx0 + 10, ycen[key], gx0 - 130, ycen[key])
    ctx.part("Vd", xd, y0 - 16, xd + 50, y0 - 40)


# ================================================================ 3. kolon
def rc_column(ctx):
    v, r = ctx.v, ctx.r
    b, h, cc = v["b"], v["h"], v["cc"]
    dst = CV.bar_of(v["dst"])
    layers, dd, nx, ny, dl = CV.column_layers(v)
    sc = min(270 / h, 280 / b)
    cx, cy = 210, 270
    x0, y0 = cx - h * sc / 2, cy - b * sc / 2           # yatay: h (eğilme doğrultusu), düşey: b
    body = QPainterPath()
    body.addRect(QRectF(x0, y0, h * sc, b * sc))
    ctx.path(body, None, "bg2", "line")
    t = max(dst * sc, 1.2)
    ctx.path(_stirrup_path(x0 + cc * sc, y0 + cc * sc, (h - 2 * cc) * sc, (b - 2 * cc) * sc, t, 1.5 * dst * sc),
             None, "dim", "dim")
    for kk, (y, _A) in enumerate(layers):
        cnt = nx if kk in (0, ny - 1) else 2
        for j in range(cnt):
            z = dd + (b - 2 * dd) * j / (cnt - 1)
            ctx.circle(x0 + y * sc, y0 + z * sc, max(dl / 2 * sc, 2.2), "sel", "ink", "ink")
    ctx.dim(x0, y0 + b * sc + 30, x0 + h * sc, y0 + b * sc + 30, f"h = {_f(ctx, h)}", "h", 1, 14)
    ctx.ext(x0, y0 + b * sc + 4, x0, y0 + b * sc + 36, "h")
    ctx.ext(x0 + h * sc, y0 + b * sc + 4, x0 + h * sc, y0 + b * sc + 36, "h")
    ctx.dim(x0 - 30, y0, x0 - 30, y0 + b * sc, f"b = {_f(ctx, b)}", "b", 1, 30)
    ctx.ext(x0 - 4, y0, x0 - 36, y0, "b")
    ctx.ext(x0 - 4, y0 + b * sc, x0 - 36, y0 + b * sc, "b")
    # moment yönü: eğilme ekseni b'ye paralel
    ctx.line(cx, y0 - 24, cx, y0 + b * sc + 14, None, "center")
    a0, R = math.radians(200), 0.3 * min(h, b) * sc
    pts = [(cx + R * math.cos(a0 + 2.6 * k / 30), cy - b * sc / 2 - 50 + 0.35 * R * math.sin(a0 + 2.6 * k / 30))
           for k in range(31)]
    _pl(ctx, pts, "Md", "ink")
    ctx.head(*pts[-3], *pts[-1], "Md", "ink", 10)
    ctx.text(cx + R + 10, cy - b * sc / 2 - 56, "M_d", "Md", "l", 10)
    ys = 470
    ctx.text(cx, ys, f"{r['sel']}  ·  ρ_t = %{_f(ctx, r['rho'])}" if ctx.is_tr else
             f"{r['sel']}  ·  ρ_t = {_f(ctx, r['rho'], 4)} %", "sel", "c", 10.5, "ink", True)
    ctx.text(cx, ys + 26, f"λ = {_f(ctx, r['lam'])}  ({'≤' if r['lam'] <= r['lam_lim'] else '>'} λ_sınır = "
                          f"{_f(ctx, r['lam_lim'])})  ·  l_k = {ctx.val('lk')}", "lam", "c", 9.5)
    ctx.text(cx, ys + 48, f"β = {_f(ctx, r['mag'])}  ·  M_min = {ctx.val('Mmin')}  ·  M_tas = {ctx.val('Mdes')}",
             "mag", "c", 9.5)
    ctx.text(cx, ys + 70, f"N_d = {ctx.val('Nd')}  ·  N_d / (f_ck·A_c) = {_f(ctx, r['nu'], 3)}", "Nd", "c", 9.5)

    # N–M diyagramı
    cm, st = CV.concrete(v["conc"]), CV.rebar(v["steel"])
    pts = CV.nm_curve(v, cm, st["fyd"])
    Mmax = max(max(p[0] for p in pts), r["Mdes"], v["Md"]) * 1.12
    Nlo, Nhi = min(r["T0"], 0) * 1.12, max(r["N0"], v["Nd"]) * 1.08
    gx0, gy0, gx1, gy1 = 520, 560, 950, 70
    X, Y = linmap(0, Mmax, gx0, gx1), linmap(Nlo, Nhi, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, Mmax, 5), nice(Nlo, Nhi, 6), "M [kN·m]", "N [kN]")
    ctx.line(gx0, Y(0), gx1, Y(0), None, "dim")
    _pl(ctx, [(X(m), Y(nn)) for m, nn in pts], "sel", "ink", w=None) if False else _pl(
        ctx, [(X(m), Y(nn)) for m, nn in pts], None, "ink")
    ctx.line(gx0, Y(r["Nlim"]), gx1, Y(r["Nlim"]), "Nlim", "dim", style=DASH)
    ctx.text(gx1 - 4, Y(r["Nlim"]) - 10, "0,5·f_ck·A_c" if ctx.is_tr else "0.5·f_ck·A_c", "Nlim", "r", 8.5)
    n04 = 0.4 * cm["fck"] * b * h / 1000
    ctx.line(gx0, Y(n04), gx1, Y(n04), None, "faint", style=DOT)
    ctx.text(gx1 - 4, Y(n04) + 10, "TBDY 0,40·f_ck·A_c" if ctx.is_tr else "TBDY 0.40·f_ck·A_c", None, "r", 8)
    ctx.circle(X(0), Y(r["N0"]), 4.5, "N0", "ink", "ink")
    ctx.text(X(0) + 8, Y(r["N0"]) - 2, f"N_0 = {ctx.val('N0')}", "N0", "l", 9)
    ctx.circle(X(0), Y(r["T0"]), 3.5, None, "ink", "bg")
    ctx.text(X(0) + 8, Y(r["T0"]) + 4, f"N_t = {ctx.val('T0')}", None, "l", 8.5)
    ctx.circle(X(r["Mb"]), Y(r["Nb"]), 4.5, "Nb", "ink", "bg")
    ctx.text(X(r["Mb"]) + 8, Y(r["Nb"]) + 16, _tr(ctx, "dengeli", "balanced"), "Nb", "l", 9)
    yN = Y(v["Nd"])
    ctx.line(gx0, yN, X(r["Mr"]), yN, "Mr", "dim", style=DOT)
    ctx.circle(X(r["Mr"]), yN, 4.5, "Mr", "ink", "fill")
    ctx.text(X(r["Mr"]) + 8, yN - 14, f"M_r = {ctx.val('Mr')}", "Mr", "l", 9)
    ctx.circle(X(v["Md"]), yN, 3.5, "Md", "ink", "bg")
    ctx.circle(X(r["Mdes"]), yN, 5.5, "Mdes", "ink", "ink")
    ctx.text(X(r["Mdes"]) - 6, yN - 14, _tr(ctx, "tasarım", "design"), "Mdes", "r", 9)
    ctx.text(gx1 - 6, gy1 + 16, f"M_tas / M_r = {_f(ctx, r['util'], 3)}", "util", "r", 10, "ink", True)
    ctx.text(gx1 - 6, gy1 + 36, ctx.val("status"), "util", "r", 9)

    ctx.part("b", x0 - 30, cy, x0 - 70, cy - 60)
    ctx.part("h", cx + 0.25 * h * sc, y0 + b * sc + 30, cx + 0.25 * h * sc + 30, y0 + b * sc + 60)
    ctx.part("sel", x0 + layers[0][0] * sc, y0 + dd * sc, x0 - 10, y0 - 40)
    ctx.part("rho", cx + 60, ys, cx + 120, ys - 26)
    ctx.part("N0", X(0), Y(r["N0"]), X(0) + 60, Y(r["N0"]) + 30)
    ctx.part("Nb", X(r["Mb"]), Y(r["Nb"]), X(r["Mb"]) + 40, Y(r["Nb"]) + 40)
    ctx.part("Nlim", X(Mmax * 0.6), Y(r["Nlim"]), X(Mmax * 0.6) + 20, Y(r["Nlim"]) - 30)
    ctx.part("Nd", cx - 80, ys + 70, cx - 160, ys + 86)
    ctx.part("Md", cx + R * math.cos(a0 + 1.3), cy - b * sc / 2 - 50 + 0.35 * R * math.sin(a0 + 1.3), cx - R - 20,
             cy - b * sc / 2 - 70)
    ctx.part("Mdes", X(r["Mdes"]), yN, X(r["Mdes"]) - 30, yN - 40)
    ctx.part("Mr", X(r["Mr"]), yN, X(r["Mr"]) - 40, yN - 50)
    ctx.part("util", gx1 - 140, gy1 + 16, gx1 - 180, gy1 + 50)
    ctx.part("lam", cx - 120, ys + 26, cx - 170, ys + 10)
    ctx.part("mag", cx - 120, ys + 48, cx - 170, ys + 60)


# ================================================================ 4. döşeme
def _support(ctx, x, y, fixed=False, key=None):
    if fixed:
        ctx.line(x, y - 30, x, y + 30, key, "ink", w=2)
        w = QPainterPath()
        w.addRect(QRectF(x - 12, y - 30, 12, 60))
        ctx.hatch(w, key, 7)
    else:
        ctx.poly([(x, y), (x - 12, y + 20), (x + 12, y + 20)], key, "line", closed=True, fill="fill")


def rc_slab(ctx):
    v, r = ctx.v, ctx.r
    ls, ll, h, cc = v["ls"], v["ll"], v["h"], v["cc"]
    dl = CV.bar_of(v["dl"])
    sup = round(v["sup"])
    # plan: uzun kenar yatay, ana donatı kısa açıklık boyunca (düşey)
    sp = min(380 / max(ll, ls), 250 / ls)
    px0, py0 = 60, 110
    W, Hh = ll * sp, ls * sp
    beam = 9
    ctx.rect(px0 - beam, py0 - beam, W + 2 * beam, Hh + 2 * beam, None, "line", "fill")
    ctx.rect(px0, py0, W, Hh, "ls" if ctx.on("ls") else None, "line", "bg2")
    if sup == 4:                                             # konsol: alt kenar serbest
        ctx.rect(px0 - beam, py0 + Hh, W + 2 * beam, beam + 1, None, "faint", "bg")
        ctx.line(px0, py0 + Hh, px0 + W, py0 + Hh, None, "line", style=DASH)
    s_pos = r["s_pos"] or r["s_neg"]
    nbars = int(W / max(s_pos / 1000 * sp, 4))
    for k in range(nbars + 1):
        x = px0 + W * k / max(nbars, 1)
        if r["s_pos"]:
            ctx.line(x, py0 + 3, x, py0 + Hh - 3, "sel_pos", "line", w=0.9)
    nd = int(Hh / max(r["s_dist"] / 1000 * sp, 4))
    for k in range(1, nd):
        y = py0 + Hh * k / nd
        ctx.line(px0 + 3, y, px0 + W - 3, y, "sel_dist", "faint", style=DASH)
    edges = {1: (), 2: ("top",), 3: ("top", "bot"), 4: ("top",)}[sup]
    lt = (0.25 if sup != 4 else 1.0) * Hh
    for e in edges:
        for k in range(0, nbars + 1, 2):
            x = px0 + W * k / max(nbars, 1) + 2
            if e == "top":
                ctx.line(x, py0 - beam - 4, x, py0 + lt, "sel_neg", "ink", w=1.4)
            else:
                ctx.line(x, py0 + Hh + beam + 4, x, py0 + Hh - lt, "sel_neg", "ink", w=1.4)
        yy = py0 - beam - 8 if e == "top" else py0 + Hh + beam + 8
        ctx.text(px0 + W + 14, yy, _tr(ctx, "sürekli", "continuous"), None, "l", 8.5)
    ctx.dim(px0, py0 + Hh + 36, px0 + W, py0 + Hh + 36, f"l_u = {_f(ctx, ll)} m", "ll", 1, 14)
    ctx.dim(px0 - 30, py0, px0 - 30, py0 + Hh, f"l_k = {_f(ctx, ls)} m", "ls", 1, 34)
    ctx.text(px0 + W / 2, py0 + Hh / 2 - 10, r["sel_pos"] if r["s_pos"] else "", "sel_pos", "c", 10, "ink", True)
    ctx.text(px0 + W / 2, py0 + Hh / 2 + 12, f"{_tr(ctx, 'dağıtma', 'distribution')} {r['sel_dist']}", "sel_dist",
             "c", 9.5)
    ctx.text(px0, 60, f"l_u / l_k = {_f(ctx, r['ratio'])}  →  {ctx.val('kind')}", "ratio", "l", 10, "ink", True)

    # moment diyagramı (kısa açıklık şeridi, 1 m)
    xa, xb, yax = 560, 920, 190
    ctx.line(xa, yax, xb, yax, None, "ink", w=2)
    if sup == 4:
        _support(ctx, xa, yax, True)
    else:
        _support(ctx, xa, yax, False)
        _support(ctx, xb, yax, False)
        if sup >= 2:
            ctx.line(xb, yax, xb + 30, yax, None, "ink", style=DASH, w=2)
        if sup == 3:
            ctx.line(xa - 30, yax, xa, yax, None, "ink", style=DASH, w=2)
    for k in range(10):
        x = xa + (xb - xa) * (k + 0.5) / 10
        ctx.arrow(x, yax - 48, x, yax - 4, "pd", "dim", 7)
    ctx.line(xa, yax - 48, xb, yax - 48, "pd", "dim")
    ctx.text((xa + xb) / 2, yax - 62, f"p_d = 1,4G + 1,6Q = {ctx.val('pd')}" if ctx.is_tr else
             f"p_d = 1.4G + 1.6Q = {ctx.val('pd')}", "pd", "c", 9.5)
    Mp, Mn = r["Mpos"], r["Mneg"]
    km = 80 / max(Mp, Mn)
    if sup == 1:
        ML, MR, mid = 0.0, 0.0, Mp
    elif sup == 2:
        ML, MR, mid = 0.0, -Mn, Mp + Mn / 2
    elif sup == 3:
        ML, MR, mid = -Mn, -Mn, Mp + Mn
    else:
        ML, MR, mid = -Mn, 0.0, None
    pts = []
    for k in range(61):
        s = k / 60
        if sup == 4:
            M = -Mn * (1 - s) ** 2
        else:
            M = ML * (1 - s) + MR * s + 4 * (mid - (ML + MR) / 2) * s * (1 - s)
        pts.append((xa + (xb - xa) * s, yax + 75 + M * km * 0.55))
    base = yax + 75
    _pl(ctx, [(xa, base)] + pts + [(xb, base)], None, "ink", True, fill="bg2")
    ctx.line(xa, base, xb, base, None, "faint")
    if Mp > 0:
        ip = max(range(len(pts)), key=lambda i: pts[i][1])
        ctx.text(pts[ip][0], pts[ip][1] + 14, f"+{_f(ctx, Mp)}", "Mpos", "c", 9.5, "ink", True)
    if Mn > 0:
        xn = xa if sup == 4 else xb
        ctx.text(xn + (14 if sup == 4 else -8), base - Mn * km * 0.55 - 10, f"−{_f(ctx, Mn)}", "Mneg",
                 "l" if sup == 4 else "r", 9.5, "ink", True)
    ctx.text(xb, base + 60 if Mp > 0 else base + 20, "kN·m/m", None, "r", 8.5)

    # kesit (kısa açıklık boyunca, sağ mesnet çevresi)
    sh = min(1.0, 90 / h)
    qx0, qx1, qy = 540, 940, 400
    ty, by = qy, qy + h * sh
    ctx.rect(qx0, ty, qx1 - qx0, by - ty, None, "line", "bg2")
    bw = 60
    if sup != 4:
        ctx.rect(qx1 - bw, by, bw, 70, None, "line", "fill")
    ctx.rect(qx0, by, bw if sup in (3, 4) else bw, 70, None, "line", "fill")
    yb_ = by - (cc + dl / 2) * sh
    if r["s_pos"]:
        ctx.line(qx0 + 6, yb_, qx1 - 6, yb_, "sel_pos", "ink", w=2)
    for k in range(1, 16):
        x = qx0 + (qx1 - qx0) * k / 16
        yd_ = (ty + (cc + dl + CV.DIST_BAR / 2) * sh + 1) if sup == 4 else (yb_ - (dl / 2 + CV.DIST_BAR / 2) * sh - 1)
        ctx.circle(x, yd_, max(CV.DIST_BAR / 2 * sh, 2.0), "sel_dist", "ink", "bg")
    yt_ = ty + (cc + dl / 2) * sh
    if Mn > 0:
        if sup == 4:
            ctx.line(qx0 + 6, yt_, qx1 - 6, yt_, "sel_neg", "ink", w=2)
        else:
            ctx.line(qx1 - 6, yt_, qx1 - 0.4 * (qx1 - qx0), yt_, "sel_neg", "ink", w=2)
            if sup == 3:
                ctx.line(qx0 + 6, yt_, qx0 + 0.4 * (qx1 - qx0), yt_, "sel_neg", "ink", w=2)
    ctx.dim(qx0 - 18, ty, qx0 - 18, by, f"h = {_f(ctx, h)}", "h", 1, 32)
    ctx.dim(qx0 + 30, ty, qx0 + 30, yb_, f"d = {_f(ctx, r['d'])}", "d", -1, 30)
    ctx.text(qx0 + 160, by + 22, f"{_tr(ctx, 'alt', 'bottom')}: {ctx.val('sel_pos')}", "sel_pos", "l", 9.5)
    ctx.text(qx0 + 160, ty - 14, f"{_tr(ctx, 'üst (mesnet)', 'top (support)')}: {ctx.val('sel_neg')}", "sel_neg",
             "l", 9.5)
    ctx.text(qx0 + 160, by + 44, f"{_tr(ctx, 'dağıtma', 'distribution')}: {r['sel_dist']}", "sel_dist", "l", 9.5)
    ctx.text(qx0 + 160, by + 78, f"h = {_f(ctx, h)} mm  {'≥' if h >= r['hmin'] else '<'}  h_min = "
                                 f"{ctx.val('hmin')}", "hmin", "l", 9.5)
    ctx.text(60, 590, f"G = {ctx.val('gk')} · Q = {ctx.val('q')} · M_r = {ctx.val('Mr')} · M/M_r = "
                      f"{_f(ctx, r['util'], 3)}", None, "l", 9.5)

    ctx.part("ls", px0 - 30, py0 + Hh * 0.75, px0 - 50, py0 + Hh + 30)
    ctx.part("ll", px0 + W * 0.7, py0 + Hh + 36, px0 + W * 0.7 + 30, py0 + Hh + 64)
    ctx.part("ratio", px0 - 4, 60, px0 - 34, 60)
    ctx.part("h", qx0 - 18, ty + 0.3 * (by - ty), qx0 - 60, ty - 20)
    ctx.part("hmin", qx0 + 150, by + 78, qx0 + 110, by + 78)
    ctx.part("d", qx0 + 30, (ty + yb_) / 2, qx0 + 70, ty - 30)
    ctx.part("pd", xa + 20, yax - 48, xa - 10, yax - 80)
    ip = max(range(len(pts)), key=lambda i: pts[i][1])
    ctx.part("Mpos", pts[ip][0], pts[ip][1], pts[ip][0] + 80, pts[ip][1] - 6)
    xn = xa if sup == 4 else xb
    ctx.part("Mneg", xn, base - Mn * km * 0.55, xn + (60 if sup == 4 else 40), base - Mn * km * 0.55 - 10)
    ctx.part("sel_pos", px0 + W * 0.3, py0 + Hh * 0.7, px0 + W * 0.3 - 30, py0 + Hh + 64)
    ctx.part("sel_neg", px0 + W * 0.85, py0 + 0.1 * Hh if edges else py0, px0 + W + 40, py0 - 40)
    ctx.part("sel_dist", px0 + W * 0.1, py0 + Hh / max(nd, 1), px0 + W * 0.1 + 20, py0 - 40)


# ================================================================ 5. beton karışımı
def concrete_mix(ctx):
    v, r = ctx.v, ctx.r
    rc, ra = v["rhoc"], v["rhoa"]
    vols = [("A_coarse", _tr(ctx, "iri agrega", "coarse agg."), r["A_coarse"] / ra, r["A_coarse"]),
            ("A_fine", _tr(ctx, "ince agrega", "fine agg."), r["A_fine"] / ra, r["A_fine"]),
            ("C", _tr(ctx, "çimento", "cement"), r["C"] / rc, r["C"]),
            ("W", _tr(ctx, "su", "water"), r["W"], r["W"]),
            ("air", _tr(ctx, "hava", "air"), r["air"] * 10, None)]
    bx0, bx1, by0, by1 = 80, 170, 470, 70
    Y = linmap(0, 1000, by0, by1)
    acc = 0.0
    cent = {}
    for key, lab, L, kg in vols:
        ya, yb = Y(acc), Y(acc + L)
        ctx.rect(bx0, yb, bx1 - bx0, ya - yb, key, "line", "bg2" if key in ("W", "air") else "fill")
        if key in ("A_coarse",):
            clip = QPainterPath()
            clip.addRect(QRectF(bx0, yb, bx1 - bx0, ya - yb))
            ctx.hatch(clip, key, 9)
        cent[key] = (ya + yb) / 2
        acc += L
    # yazılar: üst üste binmesin
    ys = []
    for key, lab, L, kg in vols:
        y = cent[key]
        if ys and ys[-1] - y < 34:
            y = ys[-1] - 34
        ys.append(y)
        txt = f"{lab}: {_f(ctx, kg)} kg" if kg is not None else f"{lab}: %{_f(ctx, r['air'])}" if ctx.is_tr else \
            f"{lab}: {_f(ctx, r['air'])} %"
        ctx.line(bx1 + 2, cent[key], bx1 + 22, y, key, "faint")
        ctx.text(bx1 + 26, y - 7, txt, key, "l", 9.5, "ink", True)
        ctx.text(bx1 + 26, y + 9, f"{_f(ctx, L)} L", key, "l", 8.5)
    ctx.text((bx0 + bx1) / 2, by0 + 18, "1 m³ = 1000 L", None, "c", 9.5)
    ctx.text((bx0 + bx1) / 2, by1 - 16, f"ρ_taze = {ctx.val('dens')}" if ctx.is_tr else
             f"ρ_fresh = {ctx.val('dens')}", None, "c", 9)
    # çökme konisi (Abrams: alt Ø200, üst Ø100, yükseklik 300 mm; 0,3 px/mm)
    cx, cy = 150, 600
    ctx.poly([(cx - 125, cy), (cx - 65, cy), (cx - 80, cy - 90), (cx - 110, cy - 90)], None, "faint", True, style=DASH)
    sl = {1: 25, 2: 70, 3: 125, 4: 185}[round(v["slump"])]
    hs = 90 - 0.3 * sl
    spread = 0.25 * sl
    ctx.poly([(cx - 30 - spread / 2, cy), (cx + 30 + spread / 2, cy), (cx + 15 + spread / 4, cy - hs),
              (cx - 15 - spread / 4, cy - hs)], "slump", "ink", True, fill="fill")
    ctx.line(cx - 112, cy - 90, cx + 70, cy - 90, None, "faint", style=DOT)
    ctx.dim(cx + 60, cy - 90, cx + 60, cy - hs, _tr(ctx, "çökme", "slump"), "slump", -1, 26)
    ctx.text(cx + 100, cy - 30, ctx.val("slump"), "slump", "l", 9.5, "ink", True)

    # s/ç – f_cm (ACI 211.1)
    gx0, gx1, gy0, gy1 = 520, 950, 280, 80
    fmax = max(70, r["fcm"] * 1.1)
    X, Yw = linmap(10, fmax, gx0, gx1), linmap(0.25, 0.9, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Yw, nice(10, fmax, 6), [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
          "f_cm [MPa]", _tr(ctx, "s/ç", "w/c"))
    fs = [12 + (fmax - 12) * k / 80 for k in range(81)]
    pts = [(X(f), Yw(CV.wc_of_strength(f))) for f in fs if 0.25 <= CV.wc_of_strength(f) <= 0.9]
    _pl(ctx, pts, None, "ink")
    for f, w in CV.WC_TABLE:
        ctx.circle(X(f), Yw(w), 2.5, None, "ink", "bg")
    ctx.line(gx0, Yw(r["wc_max"]), gx1, Yw(r["wc_max"]), None, "dim", style=DASH)
    ctx.text(gx1 - 4, Yw(r["wc_max"]) - 10, f"(s/ç)_maks {r['expo_name']}" if ctx.is_tr else
             f"(w/c)_max {r['expo_name']}", None, "r", 8.5)
    ctx.line(X(r["fcm"]), gy0, X(r["fcm"]), Yw(r["wc_s"]), "fcm", "dim", style=DOT)
    ctx.circle(X(r["fcm"]), Yw(r["wc_s"]), 4, "fcm", "ink", "bg")
    ctx.text(X(r["fcm"]) + 6, gy0 - 12, f"f_cm = {ctx.val('fcm')}", "fcm", "l", 9)
    ctx.circle(X(r["fcm"]), Yw(r["wc"]), 5, "wc", "ink", "ink")
    ctx.text(X(r["fcm"]) + 10, Yw(r["wc"]) - 12, f"{_tr(ctx, 's/ç', 'w/c')} = {_f(ctx, r['wc'], 3)}", "wc", "l", 9.5,
             "ink", True)
    ctx.text(gx0 + 8, gy1 + 14, "ACI 211.1", None, "l", 8.5)

    # f_cm(t)
    hx0, hx1, hy0, hy1 = 520, 950, 560, 360
    tmax = max(90.0, v["t"] * 1.15, r["t_fck"] * 1.15)
    fm = r["fcm"] * 1.15
    X2, Y2 = linmap(0, tmax, hx0, hx1), linmap(0, fm, hy0, hy1)
    chart(ctx, hx0, hy0, hx1, hy1, X2, Y2, nice(0, tmax, 6), nice(0, fm, 5), _tr(ctx, "t [gün]", "t [days]"),
          "f_cm(t) [MPa]")
    s = r["s"]
    curve = []
    for k in range(1, 121):
        tt = tmax * k / 120
        curve.append((X2(tt), Y2(CV.strength_gain(tt, v["T"], s)[1] * r["fcm"])))
    _pl(ctx, curve, "fcm_t", "ink")
    fck = CV.concrete(v["conc"])["fck"]
    ctx.line(hx0, Y2(fck), hx1, Y2(fck), "t_fck", "dim", style=DASH)
    ctx.text(hx1 - 4, Y2(fck) + 10, f"f_ck = {_f(ctx, fck)}", "t_fck", "r", 8.5)
    ctx.line(hx0, Y2(r["fcm"]), hx1, Y2(r["fcm"]), None, "faint", style=DOT)
    ctx.line(X2(28), hy0, X2(28), hy1, None, "faint", style=DOT)
    ctx.text(X2(28) + 3, hy1 + 12, "28", None, "l", 8)
    ctx.circle(X2(r["t_fck"]), Y2(fck), 4, "t_fck", "ink", "bg")
    ctx.text(X2(max(v["t"], r["t_fck"])) + 12, Y2(fck) + 18, f"t_fck = {ctx.val('t_fck')}", "t_fck", "l", 9)
    ctx.circle(X2(v["t"]), Y2(r["fcm_t"]), 5, "fcm_t", "ink", "ink")
    ctx.text(X2(max(v["t"], r["t_fck"])) + 12, Y2(fck) + 40, f"f_cm({_f(ctx, v['t'])}) = {ctx.val('fcm_t')}", "fcm_t", "l",
             9.5, "ink", True)
    ctx.text(hx1 - 8, hy0 - 14, f"T = {_f(ctx, v['T'])} °C · s = {_f(ctx, s)}", None, "r", 8.5)

    for key, lab, L, kg in vols:
        ctx.part(key, (bx0 + bx1) / 2 - 20, cent[key], bx0 - 40, cent[key])
    ctx.part("slump", cx, cy - hs / 2, cx + 45, cy - 112)
    ctx.part("fcm", X(r["fcm"]), gy0 - 6, X(r["fcm"]) - 50, gy0 - 30)
    ctx.part("wc", X(r["fcm"]), Yw(r["wc"]), X(r["fcm"]) + 40, Yw(r["wc"]) + 40)
    ctx.part("fcm_t", X2(v["t"]), Y2(r["fcm_t"]), X2(v["t"]) + 40, Y2(r["fcm_t"]) - 50)
    ctx.part("t_fck", X2(r["t_fck"]), Y2(fck), X2(r["t_fck"]) - 30, Y2(fck) + 50)


CIVIL_DIAGRAMS = {
    "rc_beam": (rc_beam, ["b", "h", "cc", "dst", "d", "sel", "sel2", "s_cl", "c", "eps_s", "a", "As", "Mr", "rho"]),
    "rc_shear": (rc_shear, ["l_conf", "s_conf", "st_conf", "s_mid", "st_mid", "d", "Asw_req", "Vc", "Vcr", "Vr",
                            "Vmax", "Vd"]),
    "rc_column": (rc_column, ["b", "h", "sel", "rho", "N0", "Nb", "Nlim", "Nd", "Md", "Mdes", "Mr", "util", "lam",
                              "mag"]),
    "rc_slab": (rc_slab, ["ls", "ll", "ratio", "h", "hmin", "d", "pd", "Mpos", "Mneg", "sel_pos", "sel_neg",
                          "sel_dist"]),
    "concrete_mix": (concrete_mix, ["W", "C", "air", "A_fine", "A_coarse", "slump", "fcm", "wc", "fcm_t", "t_fck"]),
}
