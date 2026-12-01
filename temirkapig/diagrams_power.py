"""Elektrik tesisatı, güç ve elektrik makineleri: tek hat şemaları (IEC 60617 sembolleri: trafo iki daire, kesici,
sigorta, kablo, motor, toprak), güç üçgeni, fazör diyagramı, eğriler. Kurallar diagrams.py'deki gibi (1000 × 620
mantıksal alan, ctx.part ile numaralı parçalar); grafikler diagrams_elem.chart / nice / linmap ile."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import emach as EM
from .calc import power as PW
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


# ================================================================ semboller
def _bus(ctx, x0, x1, y, key=None, label=None):
    ctx.line(x0, y, x1, y, key, "ink", w=4.0)
    if label:
        ctx.text(x0 - 8, y, label, key, "r", 9)


def _brk(ctx, x, y0, y1, key=None, vertical=True):
    """Kesici (IEC 60617 07-13-05): açık bıçak + sabit kontakta ×. y0 → y1 boyunca."""
    if vertical:
        m = (y0 + y1) / 2
        ctx.line(x, y0, x, m - 14, key, "ink")
        ctx.line(x, m + 14, x - 13, m - 12, key, "ink", w=1.8)
        ctx.line(x, m + 14, x, y1, key, "ink")
        ctx.line(x - 5, m - 19, x + 5, m - 9, key, "ink")
        ctx.line(x - 5, m - 9, x + 5, m - 19, key, "ink")
    else:
        m = (y0 + y1) / 2                       # burada y0, y1 → x0, x1; x → y
        ctx.line(y0, x, m - 14, x, key, "ink")
        ctx.line(m - 14, x, m + 12, x - 13, key, "ink", w=1.8)
        ctx.line(m + 14, x, y1, x, key, "ink")
        ctx.line(m + 9, x - 5, m + 19, x + 5, key, "ink")
        ctx.line(m + 9, x + 5, m + 19, x - 5, key, "ink")


def _fuse(ctx, x, y, key=None, h=34):
    ctx.rect(x - 7, y - h / 2, 14, h, key, "ink", "bg")
    ctx.line(x, y - h / 2 - 8, x, y + h / 2 + 8, key, "ink")


def _trafo(ctx, x, y, r=24, key=None, horizontal=False):
    d = r * 0.62
    for s in (-1, 1):
        cx, cy = (x + s * d, y) if horizontal else (x, y + s * d)
        ctx.circle(cx, cy, r, key, "ink", None)


def _motor(ctx, x, y, r=26, key=None, letter="M"):
    ctx.circle(x, y, r, key, "ink", "bg")
    ctx.text(x, y - 5, letter, key, "c", 12, "ink", True)
    ctx.text(x, y + 11, "3~", key, "c", 8.5, "ink")


def _earth(ctx, x, y, key=None):
    ctx.line(x, y, x, y + 12, key, "ink")
    for k, w in enumerate((26, 17, 8)):
        ctx.line(x - w / 2, y + 12 + 6 * k, x + w / 2, y + 12 + 6 * k, key, "ink", w=1.6)


def _grid(ctx, x, y, key=None, w=64, h=28):
    """Şebeke beslemesi: taralı kutu."""
    p = QPainterPath()
    p.addRect(QRectF(x - w / 2, y - h / 2, w, h))
    ctx.path(p, key, "bg", "ink")
    ctx.hatch(p, key, 8, "line")


def _ticks(ctx, x, y, n, key=None, vertical=True):
    """Kablo damar sayısı: iletken üstünde eğik çizgiler."""
    for k in range(n):
        o = (k - (n - 1) / 2) * 7
        if vertical:
            ctx.line(x - 7, y + o + 4, x + 7, y + o - 4, key, "ink")
        else:
            ctx.line(x + o - 4, y + 7, x + o + 4, y - 7, key, "ink")


def _cap(ctx, x, y, key=None, w=22):
    ctx.line(x, y - 20, x, y - 4, key, "ink")
    ctx.line(x - w / 2, y - 4, x + w / 2, y - 4, key, "ink", w=2.4)
    ctx.line(x - w / 2, y + 4, x + w / 2, y + 4, key, "ink", w=2.4)
    ctx.line(x, y + 4, x, y + 20, key, "ink")


def _res(ctx, x0, y, x1, key=None, h=14):
    """Yatay direnç kutusu x0–x1 arasında (uçlarda bağlantı yok)."""
    ctx.rect(x0, y - h / 2, x1 - x0, h, key, "ink", "bg")


def _coil(ctx, x0, y, x1, key=None, n=4):
    """Yatay bobin (yarım daireler)."""
    w = (x1 - x0) / n
    p = QPainterPath()
    p.moveTo(x0, y)
    for k in range(n):
        p.arcTo(QRectF(x0 + k * w, y - w / 2, w, w), 180, -180)
    ctx.path(p, key, None, "ink")


def _box(ctx, x, y, w, h, label, key=None, size=9.5):
    ctx.rect(x - w / 2, y - h / 2, w, h, key, "ink", "bg")
    for i, s in enumerate(label.split("\n")):
        n = len(label.split("\n"))
        ctx.text(x, y + (i - (n - 1) / 2) * 15, s, key, "c", size, "ink")


def _bolt(ctx, x, y, key=None):
    """Kısa devre işareti (şimşek)."""
    ctx.poly([(x - 8, y - 22), (x + 4, y - 4), (x - 4, y - 2), (x + 8, y + 20)], key, "ink")
    ctx.head(x - 4, y - 2, x + 8, y + 20, key, "ink", 9)


def _heading(ctx, x, y, s, align="l"):
    ctx.text(x, y, s, None, align, 10, "ink", True)


# ================================================================ kablo kesiti
def cable(ctx):
    v, r = ctx.v, ctx.r
    three = round(v["sys"]) == 3
    # tek hat şeması
    y = 120
    _bus(ctx, 60, 200, 80)
    ctx.text(130, 60, _tr(ctx, "dağıtım panosu", "distribution board"), None, "c", 9)
    _brk(ctx, 130, 80, 150, "In")
    ctx.text(150, 115, f"I_n = {_f(ctx, r['In'])} A", "In", "l", 9.5)
    xc0, xc1, yc = 130, 760, 190
    ctx.line(130, 150, 130, yc, "In", "ink")
    ctx.line(130, yc, xc1, yc, "S", "ink", w=2.4)
    _ticks(ctx, 300, yc, 5 if three else 3, "S", vertical=False)
    ctx.text(300, yc - 22, r["desig"][0] if ctx.is_tr else r["desig"][1], "S", "l", 9.5, "ink")
    ctx.text(300, yc + 22, f"{_tr(ctx, 'yöntem', 'method')} {PW.METHOD_SHORT[int(round(v['meth']))]} · "
                           f"k_T = {_f(ctx, r['kT'], 3)} · k_G = {_f(ctx, r['kG'], 3)}", None, "l", 9)
    ctx.ext(xc0, yc + 10, xc0, yc + 62, "L")
    ctx.ext(xc1, yc + 10, xc1, yc + 62, "L")
    ctx.dim(xc0, yc + 55, xc1, yc + 55, ctx.lab("L"), "L", side=1)
    # yük
    ctx.line(xc1, yc, xc1, yc + 20, "Ib", "ink")
    _box(ctx, xc1, yc + 48, 84, 56, _tr(ctx, "yük", "load"), "Ib")
    ctx.arrow(xc1 - 130, yc - 12, xc1 - 40, yc - 12, "Ib", "ink", 10)
    ctx.text(xc1 - 85, yc - 30, ctx.lab("Ib"), "Ib", "c", 9.5)
    ctx.text(xc1, yc + 100, f"ΔU = {_f(ctx, r['du'], 3)} V ({_f(ctx, r['dup'], 3)} %)", "dup", "c", 9.5, "ink")

    # akım taşıma ve gerilim düşümü – kesit
    al, xlpe, m = round(v["mat"]) == 1, round(v["ins"]) == 1, int(round(v["meth"]))
    npar = max(1, int(round(v["np"])))
    secs = [s for s in PW.SECTIONS if s >= (16 if al else 1.5)]
    loaded = 3 if three else 2
    iz = [PW.iz_table(xlpe, loaded, m, s, al) * r["kT"] * r["kG"] * npar for s in secs]
    cos = v["cos"]
    sin = math.sqrt(max(0.0, 1 - cos * cos))
    U = v["U3"] if three else v["U1"]
    U0 = U / math.sqrt(3) if three else U
    b = 1 if three else 2
    rho = PW.RHO_RUN[1 if al else 0]
    du = [100 * b * (rho * v["L"] / (s * npar) * cos + PW.X_CABLE * v["L"] / npar * sin) * r["Ib"] / U0 for s in secs]
    n = len(secs)
    sel_xy = {"Iz": (90, 560), "dup": (580, 560)}
    for (x0, x1, title, ys, ylab, lim, key, sel_key) in (
            (90, 470, _tr(ctx, "akım taşıma kapasitesi", "current capacity"), iz, "I_z [A]", r["In"], "Iz", "In"),
            (580, 960, _tr(ctx, "gerilim düşümü", "voltage drop"), du, "ΔU [%]", v["dumax"], "dup", None)):
        y0, y1 = 560, 350
        top = max(max(ys) if key == "Iz" else min(max(ys), lim * 4), lim) * 1.08
        X = linmap(-0.6, n - 0.4, x0, x1)
        Y = linmap(0, top, y0, y1)
        chart(ctx, x0, y0, x1, y1, X, Y, [], nice(0, top, 4), "S [mm²]", ylab)
        for i, s in enumerate(secs):
            ctx.text(X(i), y0 + 14, _f(ctx, s), None, "c", 7.5)
            hi = s == r["S"]
            yv = Y(min(ys[i], top))
            if key == "Iz":
                ctx.rect(X(i) - 9, yv, 18, y0 - yv, key if hi else None, "ink" if hi else "line", "fill")
                if hi:
                    bar = QPainterPath()
                    bar.addRect(QRectF(X(i) - 9, yv, 18, y0 - yv))
                    ctx.hatch(bar, key, 6, "line")
                    sel_xy[key] = (X(i), yv)
            else:
                if i:
                    ctx.line(X(i - 1), Y(min(ys[i - 1], top)), X(i), yv, None, "line")
            if key != "Iz":
                ctx.circle(X(i), yv, 5 if hi else 3, key if hi else None, "ink", "ink" if hi else "bg")
                if hi:
                    sel_xy[key] = (X(i), yv)
        ctx.line(x0, Y(lim), x1, Y(lim), sel_key, "dim", style=DASH)
        ctx.text(x0 + 6, Y(lim) - 10, (f"I_n = {_f(ctx, lim)} A" if key == "Iz" else
                                       f"ΔU_max = {_f(ctx, lim)} %"), sel_key, "l", 9)
        ctx.text((x0 + x1) / 2, y1 - 30, title, None, "c", 10, "ink", True)
    ctx.part("In", 117, 107, 70, 140)
    ctx.part("S", 560, yc, 560, yc - 40)
    ctx.part("L", 650, yc + 55, 690, yc + 85)
    ctx.part("Ib", xc1 + 42, yc + 30, xc1 + 110, yc + 50)
    xz, yz = sel_xy["Iz"]
    ctx.part("Iz", xz + 9, yz + 6, xz + 40, yz - 40)
    xd, yd = sel_xy["dup"]
    ctx.part("dup", xd + 4, yd - 4, xd + 30, yd - 50)


# ================================================================ kompanzasyon
def pf(ctx):
    v, r = ctx.v, ctx.r
    P, Q1, Q2 = v["P"], r["Q1"], r["Q2"]
    ox, oy = 90, 520
    sc = min(440 / P, 400 / max(Q1, 1e-9))
    xP = ox + P * sc
    y1, y2 = oy - Q1 * sc, oy - Q2 * sc
    _heading(ctx, ox, 70, _tr(ctx, "güç üçgeni", "power triangle"))
    ctx.arrow(ox, oy, xP, oy, "P", "ink", 12, 2.2)
    ctx.arrow(xP, oy, xP, y1, "Q1", "ink", 12, 1.6)
    ctx.arrow(ox, oy, xP, y1, "S1", "ink", 12, 1.6)
    ctx.arrow(ox, oy, xP, y2, "S2", "ink", 12, 2.0)
    ctx.line(xP + 26, y1, xP + 26, y2, "Qc", "dim", w=2.6)
    ctx.head(xP + 26, y1, xP + 26, y2, "Qc", "dim", 10)
    ctx.ext(xP + 4, y1, xP + 32, y1, "Qc")
    ctx.ext(xP + 4, y2, xP + 32, y2, "Qc")
    ctx.text(xP + 36, (y1 + y2) / 2, ctx.lab("Qc"), "Qc", "l", 10, "ink")
    ctx.text((ox + xP) / 2, oy + 20, ctx.lab("P"), "P", "c", 10)
    ctx.text(xP + 12, y2 + (oy - y2) / 2, ctx.lab("Q2"), "Q2", "l", 9.5)
    ctx.text(xP - 10, y1 + 60, ctx.lab("Q1"), "Q1", "r", 9.5)
    ang1, ang2 = math.atan2(oy - y1, xP - ox), math.atan2(oy - y2, xP - ox)
    mx, my = ox + (xP - ox) * 0.45, oy - (oy - y1) * 0.45
    ctx.text(mx - 16, my - 14, ctx.lab("S1"), "S1", "r", 9.5)
    mx2, my2 = ox + (xP - ox) * 0.62, oy - (oy - y2) * 0.62
    ctx.text(mx2 + 6, my2 + 16, ctx.lab("S2"), "S2", "l", 9.5)
    for a, rr, lab in ((ang1, 70, "φ₁"), (ang2, 110, "φ₂")):
        path = QPainterPath()
        path.arcMoveTo(QRectF(ox - rr, oy - rr, 2 * rr, 2 * rr), 0)
        path.arcTo(QRectF(ox - rr, oy - rr, 2 * rr, 2 * rr), 0, math.degrees(a))
        ctx.path(path, None, None, "faint")
        ctx.text(ox + (rr + 14) * math.cos(a / 2), oy - (rr + 14) * math.sin(a / 2), lab, None, "c", 9.5)
    ctx.text(ox, oy + 50, f"cos φ₁ = {_f(ctx, v['c1'], 3)} → cos φ₂ = {_f(ctx, v['c2'], 3)}", None, "l", 9.5)

    # tek hat: bara, yük, kademeli kondansatör grubu
    bx0, bx1, by = 640, 960, 110
    _bus(ctx, bx0, bx1, by)
    ctx.text(bx1, by - 16, f"U = {_f(ctx, v['U'])} V · {_f(ctx, v['f'])} Hz", None, "r", 9)
    ctx.line(bx0 + 40, by, bx0 + 40, by + 70, "P", "ink")
    _motor(ctx, bx0 + 40, by + 100, 28, "P")
    ctx.text(bx0 + 40, by + 146, _tr(ctx, "yük", "load"), "P", "c", 9)
    ctx.line(bx0 + 40, by - 40, bx0 + 40, by, None, "ink")
    ctx.text(bx0 + 52, by - 44, _tr(ctx, "şebeke", "supply"), None, "l", 9)
    xs = [bx0 + 120 + 34 * k for k in range(6)]
    yb = by + 30
    ctx.line(xs[0], yb, xs[-1], yb, "steps", "ink", w=2)
    ctx.line((xs[0] + xs[-1]) / 2, by, (xs[0] + xs[-1]) / 2, yb, "steps", "ink")
    sch = PW.bank_steps(r["Qc"])[0]
    for k, x in enumerate(xs):
        ctx.line(x, yb, x, yb + 20, "steps", "ink")
        ctx.line(x, yb + 20, x - 9, yb + 38, "steps", "ink")          # kontaktör
        ctx.line(x, yb + 42, x, yb + 60, "steps", "ink")
        _cap(ctx, x, yb + 80, "C")
        ctx.text(x, yb + 116, _f(ctx, r["q0"] * sch[k]), "steps", "c", 8.5)
    ctx.text((xs[0] + xs[-1]) / 2, yb + 136, "kVAr", None, "c", 8.5)
    _box(ctx, (xs[0] + xs[-1]) / 2, yb + 190, 150, 40, _tr(ctx, "reaktif güç rölesi", "PF relay"), None, 9)
    ctx.line((xs[0] + xs[-1]) / 2, yb + 170, (xs[0] + xs[-1]) / 2, yb + 146, None, "faint", style=DASH)
    ctx.text(800, 440, f"{_tr(ctx, 'kurulu', 'installed')}: {r['steps'][0] if ctx.is_tr else r['steps'][1]}",
             "steps", "c", 9.5, "ink")
    ctx.text(800, 462, f"C = {_f(ctx, r['C'])} µF / {_tr(ctx, 'faz', 'phase')} "
                       f"({_tr(ctx, 'üçgen', 'delta') if round(v['conn']) == 0 else _tr(ctx, 'yıldız', 'star')})",
             "C", "c", 9.5)
    ctx.text(800, 500, f"I: {_f(ctx, r['I1'])} → {_f(ctx, r['I2'])} A  (−{_f(ctx, r['dI'], 3)} %)", "I2", "c", 9.5)

    ctx.part("P", ox + (xP - ox) * 0.75, oy, ox + (xP - ox) * 0.75, oy + 34)
    ctx.part("Q1", xP, (oy + y1) / 2 + 40, xP - 40, (oy + y1) / 2 + 70)
    ctx.part("S1", ox + (xP - ox) * 0.3, oy - (oy - y1) * 0.3, ox + (xP - ox) * 0.2 - 10, oy - (oy - y1) * 0.3 - 50)
    ctx.part("Qc", xP + 26, (y1 + y2) / 2 + 30, xP + 70, (y1 + y2) / 2 + 60)
    ctx.part("Q2", xP, oy - (oy - y2) * 0.25, xP + 40, oy - 10)
    ctx.part("S2", ox + (xP - ox) * 0.85, oy - (oy - y2) * 0.85, ox + (xP - ox) * 0.85, oy - (oy - y2) * 0.85 + 50)
    ctx.part("C", xs[-1] + 11, yb + 80, xs[-1] + 40, yb + 60)
    ctx.part("steps", xs[0], yb + 30, xs[0] - 34, yb + 60)
    ctx.part("I2", 726, 500, 690, 540)


# ================================================================ kısa devre
def short_circuit(ctx):
    v, r = ctx.v, ctx.r
    y = 210
    # şebeke
    _grid(ctx, 80, y, "Sk")
    ctx.text(80, y - 36, f"S_k\" = {_f(ctx, v['Sk'])} MVA", "Sk", "c", 9.5)
    ctx.line(112, y, 170, y, None, "ink")
    _trafo(ctx, 200, y, 24, "Sn", horizontal=True)
    ctx.text(200, y - 44, f"{_f(ctx, v['Sn'])} kVA · u_k = {_f(ctx, v['uk'])} %", "Sn", "c", 9.5)
    ctx.text(200, y + 44, "Dyn", None, "c", 8.5)
    ctx.line(230, y, 290, y, None, "ink")
    # bara
    ctx.line(290, y - 70, 290, y + 70, "Ik3b", "ink", w=4.0)
    ctx.text(290, y + 86, _tr(ctx, "AG ana bara", "LV main busbar"), "Ik3b", "c", 9)
    _bolt(ctx, 312, y + 46, "Ik3b")
    ctx.text(330, y + 46, f"I_k3 = {_f(ctx, r['Ik3b'])} kA", "Ik3b", "l", 9.5, "ink")
    ctx.text(330, y + 66, f"i_p = {_f(ctx, r['ipb'])} kA", "ipb", "l", 9.5)
    # kesici
    _brk(ctx, y, 290, 400, "Inb", vertical=False)
    ctx.text(345, y - 34, f"I_n = {_f(ctx, v['Inb'])} A · I_cu = {_f(ctx, v['Icu'])} kA", "Inb", "c", 9)
    # kablo
    ctx.line(400, y, 820, y, "L", "ink", w=2.4)
    _ticks(ctx, 560, y, 4, "L", vertical=False)
    ctx.text(610, y - 20, f"{_f(ctx, v['S'])} mm² {'Al' if round(v['mat']) == 1 else 'Cu'}", "L", "c", 9.5, "ink")
    ctx.ext(400, y + 8, 400, y + 58, "L")
    ctx.ext(820, y + 8, 820, y + 58, "L")
    ctx.dim(400, y + 50, 820, y + 50, ctx.lab("L"), "L", side=1)
    # kablo sonu
    ctx.line(820, y - 50, 820, y + 50, "Ik3e", "ink", w=3.0)
    ctx.text(820, y - 66, _tr(ctx, "tali pano", "sub-board"), None, "c", 9)
    _bolt(ctx, 850, y - 20, "Ik3e")
    ctx.text(866, y - 28, f"I_k3 = {_f(ctx, r['Ik3e'])} kA", "Ik3e", "l", 9.5, "ink")
    ctx.text(866, y - 8, f"I_k1min = {_f(ctx, r['Ik1min'])} kA", "Ik1min", "l", 9.5, "ink")
    ctx.text(866, y + 12, f"I_a = {_f(ctx, r['Ia'])} A", None, "l", 9.5)
    _earth(ctx, 200, y + 60, None)
    ctx.line(200, y + 36, 200, y + 60, None, "faint", style=DASH)

    # eşdeğer devre: empedans zinciri
    ey = 470
    _heading(ctx, 60, 380, _tr(ctx, "eşdeğer empedans (AG tarafı)", "equivalent impedance (LV side)"))
    ctx.circle(90, ey, 20, None, "ink", "bg")
    ctx.text(90, ey, "c·U", None, "c", 8.5, "ink")
    xs = [(140, 300, "ZQ", "Z_Q"), (340, 560, "ZT", "Z_TK"), (600, 840, "ZL", "Z_L")]
    ctx.line(110, ey, 140, ey, None, "ink")
    for x0, x1, key, lab in xs:
        val = r[key]
        _res(ctx, x0, ey, (x0 + x1) / 2 - 4, key)
        _coil(ctx, (x0 + x1) / 2 + 4, ey, x1, key)
        ctx.line((x0 + x1) / 2 - 4, ey, (x0 + x1) / 2 + 4, ey, key, "ink")
        ctx.text((x0 + x1) / 2, ey - 34, f"{lab} = {_f(ctx, val)} mΩ", key, "c", 9.5, "ink")
    for a, b in ((300, 340), (560, 600)):
        ctx.line(a, ey, b, ey, None, "ink")
    ctx.line(840, ey, 900, ey, None, "ink")
    _bolt(ctx, 920, ey, "Ik3e")
    ctx.text(600, ey + 50, f"Z_s = {_f(ctx, r['Zs'])} mΩ ({_tr(ctx, 'faz–PE çevrimi, 80 °C', 'line–PE loop, 80 °C')})",
             "Ik1min", "c", 9.5)
    ctx.text(600, ey + 74, f"K_T = {_f(ctx, r['KT'])} · S_min = {_f(ctx, r['Smin'], 3)} mm²", None, "c", 9)

    ctx.part("Sk", 60, y + 10, 50, y + 60)
    ctx.part("Sn", 215, y + 18, 250, y + 60)
    ctx.part("Ik3b", 290, y - 50, 250, y - 110)
    ctx.part("Inb", 352, y - 8, 380, y - 70)
    ctx.part("L", 700, y, 720, y - 46)
    ctx.part("Ik3e", 820, y + 30, 790, y + 80)
    ctx.part("Ik1min", 930, y + 2, 950, y + 60)
    ctx.part("ZQ", 220, ey + 7, 220, ey + 46)
    ctx.part("ZT", 450, ey + 7, 450, ey + 46)
    ctx.part("ZL", 720, ey + 7, 720, ey + 46)


# ================================================================ üç fazlı güç
def three_phase(ctx):
    v, r = ctx.v, ctx.r
    star = round(v["conn"]) == 0
    keysP = ("Pa", "Pb", "Pc")
    # bağlantı şeması
    _heading(ctx, 50, 50, _tr(ctx, "yıldız, nötrlü" if star else "üçgen", "star with neutral" if star else "delta"))
    ys = [100, 140, 180, 220]
    names = ["L1", "L2", "L3", "N"]
    for k, (yy, nm) in enumerate(zip(ys, names)):
        if nm == "N" and not star:
            continue
        ctx.line(60, yy, 420, yy, ("Ia", "Ib", "Ic", "IN")[k], "ink", w=1.8)
        ctx.text(50, yy, nm, ("Ia", "Ib", "Ic", "IN")[k], "r", 9.5, "ink")
    for k, x in enumerate((130, 230, 330)):
        if star:
            ctx.line(x, ys[k], x, 280, keysP[k], "ink")
            ctx.circle(x, ys[k], 3, None, "ink", "ink")
            ctx.rect(x - 9, 280, 18, 50, keysP[k], "ink", "bg")
            ctx.line(x, 330, x, 360, keysP[k], "ink")
            ctx.line(x, 360, 440, 360, None, "ink")
            ctx.text(x + 14, 305, f"P_{k + 1}", keysP[k], "l", 9)
        else:
            a, b = k, (k + 1) % 3
            ctx.line(x, ys[a], x, 260, keysP[k], "ink")
            ctx.circle(x, ys[a], 3, None, "ink", "ink")
            ctx.rect(x - 9, 260, 18, 50, keysP[k], "ink", "bg")
            ctx.line(x, 310, x, 340, keysP[k], "ink")
            ctx.line(x, 340, x + 40, 340, keysP[k], "ink")
            ctx.line(x + 40, 340, x + 40, ys[b], keysP[k], "ink")
            ctx.circle(x + 40, ys[b], 3, None, "ink", "ink")
            ctx.text(x + 14, 285, f"P_{k + 1}", keysP[k], "l", 9)
    if star:
        ctx.line(440, 360, 440, ys[3], "IN", "ink")
        ctx.circle(440, ys[3], 3, None, "ink", "ink")
        ctx.line(420, ys[3], 440, ys[3], "IN", "ink", w=1.8)
    for k in range(3):
        ctx.arrow(80, ys[k] - 10, 112, ys[k] - 10, ("Ia", "Ib", "Ic")[k], "dim", 8)
    # tablo
    ty = 420
    rows = [("", "P [kW]", "cos φ", "I [A]")]
    for k in range(3):
        rows.append((f"{k + 1}", _f(ctx, v[keysP[k]]), _f(ctx, v[('ca', 'cb', 'cc')[k]], 3),
                     _f(ctx, r[('I1p', 'I2p', 'I3p')[k]])))
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            ctx.text(70 + j * 95, ty + i * 22, c, keysP[i - 1] if i else None, "c", 9, "ink" if i == 0 else "dim",
                     i == 0)
    ctx.text(60, ty + 4 * 22 + 8, f"P = {_f(ctx, r['P'])} kW · Q = {_f(ctx, r['Q'])} kVAr · cos φ = {_f(ctx, r['cos'], 3)}",
             "P", "l", 9.5)

    # fazör diyagramı
    cx, cy, R = 730, 300, 190
    _heading(ctx, 560, 50, _tr(ctx, "fazör diyagramı", "phasor diagram"))
    if ctx.axes:
        ctx.line(cx - R - 20, cy, cx + R + 20, cy, None, "center")
        ctx.line(cx, cy - R - 20, cx, cy + R + 20, None, "center")
    Us = r["_U"]
    Umax = max(abs(u) for u in Us)
    for k, u in enumerate(Us):
        ex, ey = cx + R * u.real / Umax, cy - R * u.imag / Umax
        ctx.arrow(cx, cy, ex, ey, "U0", "faint", 10, 1.2)
        lab = ("U_1", "U_2", "U_3")[k] if star else ("U_12", "U_23", "U_31")[k]
        ctx.text(ex + (ex - cx) * 0.08, ey + (ey - cy) * 0.08, lab, "U0", "c", 9)
    Is = r["_I"]
    Imax = max(max(abs(i) for i in Is), abs(r["_IN"]), 1e-9)
    RI = R * 0.78
    keysI = ("Ia", "Ib", "Ic")
    tips = []
    for k, i in enumerate(Is):
        ex, ey = cx + RI * i.real / Imax, cy - RI * i.imag / Imax
        tips.append((ex, ey))
        ctx.arrow(cx, cy, ex, ey, keysI[k], "ink", 12, 2.2)
        ctx.text(ex + (ex - cx) * 0.12 + 8, ey + (ey - cy) * 0.12, f"I_L{k + 1}", keysI[k], "c", 9.5, "ink")
    IN = r["_IN"]
    if star and abs(IN) > 1e-6:
        # fazör toplamı: uç uca ekleme (soluk) + I_N
        p0 = (cx, cy)
        for k, i in enumerate(Is):
            p1 = (p0[0] + RI * i.real / Imax, p0[1] - RI * i.imag / Imax)
            if k:
                ctx.line(p0[0], p0[1], p1[0], p1[1], "IN", "faint", style=DASH)
            p0 = p1
        ctx.arrow(cx, cy, p0[0], p0[1], "IN", "ink", 12, 2.6)
        sx = 1 if p0[0] >= cx else -1
        ctx.text(cx - 14 * sx, cy - 16, f"I_N = {_f(ctx, r['IN'])} A", "IN", "r" if sx > 0 else "l", 9.5, "ink")
        ctx.part("IN", p0[0], p0[1], p0[0] + 26 * sx, p0[1] - 52)
    else:
        ctx.text(cx + 12, cy + 18, "I_N = 0", "IN", "l", 9.5)
        ctx.part("IN", cx, cy, cx - 40, cy + 50)

    for k, x in enumerate((130, 230, 330)):
        ctx.part(keysP[k], x + 9, 290 if star else 270, x + 40, 250 if star else 230)
    for k, (ex, ey) in enumerate(tips):
        ctx.part(keysI[k], cx + (ex - cx) * 0.6, cy + (ey - cy) * 0.6,
                 cx + (ex - cx) * 0.6 + 30 * (1 if ex >= cx else -1), cy + (ey - cy) * 0.6 - 30)
    u = Us[0]
    ctx.part("U0", cx + R * 0.9 * u.real / Umax, cy - R * 0.9 * u.imag / Umax, cx + R * 0.9 * u.real / Umax - 20,
             cy - R * 0.9 * u.imag / Umax - 40)


# ================================================================ topraklama
def earthing(ctx):
    v, r = ctx.v, ctx.r
    typ = int(round(v["typ"]))
    nn = max(1, int(round(v["n"])))
    gy = 300
    # zemin
    soil = QPainterPath()
    soil.addRect(QRectF(40, gy, 920, 290))
    ctx.path(soil, "rho", "bg2", "faint")
    ctx.line(40, gy, 960, gy, None, "ink", w=1.8)
    for k in range(46):
        ctx.line(46 + 20 * k, gy, 38 + 20 * k, gy + 9, None, "faint")
    ctx.text(940, 565, ctx.lab("rho"), "rho", "r", 10, "ink")
    ctx.text(940, 540, f"n = {nn} · R_1 = {_f(ctx, r['R1'])} Ω · η = {_f(ctx, r['eta'], 3)}", "R1", "r", 9.5)
    # elektrotlar (ölçekli)
    Lm = (v["L"], v["Ls"], v["a"])[typ]
    sep = v["s"] if nn > 1 else 0.0
    span = (nn - 1) * sep + (Lm if typ == 1 else 0)
    depth = (0.5 + Lm) if typ == 0 else v["h"] + (Lm / 2 if typ == 2 else 0) + 0.3
    sc = min(700 / span if span > 0 else 1e9, 210 / max(depth, 1e-9), 120)
    x0 = 520 - span * sc / 2
    xs = [x0 + k * sep * sc for k in range(nn)]
    ytop = gy + (0.5 * sc if typ == 0 else v["h"] * sc)
    yc = gy - 30
    if typ == 0:
        bottom = ytop + Lm * sc
    elif typ == 1:
        bottom = ytop + 4
    else:
        bottom = ytop + Lm * sc / 2
    for k, x in enumerate(xs):
        key = "R1" if k == 0 else None
        if typ == 0:
            ctx.rect(x - 4, ytop, 8, Lm * sc, key, "ink", "fill")
            ctx.line(x, yc, x, ytop, None, "ink")
        elif typ == 1:
            ctx.rect(x, ytop - 3, Lm * sc, 6, key, "ink", "fill")
            ctx.line(x, yc, x, ytop - 3, None, "ink")
        else:
            hp = Lm * sc
            ctx.rect(x - 4, ytop - hp / 2, 8, hp, key, "ink", "fill")
            ctx.line(x, yc, x, ytop - hp / 2, None, "ink")
    # bağlantı iletkeni, ana topraklama barası
    ex = max(70, xs[0] - 70)
    ctx.line(ex, yc, xs[-1], yc, "n", "ink", w=1.8)
    _earth(ctx, ex, yc, "Rn")
    ctx.text(ex, yc - 20, ctx.lab("Rn"), "Rn", "l" if ex < 120 else "c", 10, "ink")
    # ölçüler
    if typ == 0:
        xd = xs[-1] + 28
        ctx.dim(xd, ytop, xd, bottom, f"L = {_f(ctx, Lm)} m", None, side=-1, gap=34)
    elif typ == 1:
        ctx.dim(xs[-1], ytop + 26, xs[-1] + Lm * sc, ytop + 26, f"L = {_f(ctx, Lm)} m", None, side=1)
    else:
        ctx.dim(xs[-1] + 26, ytop - Lm * sc / 2, xs[-1] + 26, ytop + Lm * sc / 2, f"a = {_f(ctx, Lm)} m", None,
                side=-1, gap=34)
    if typ != 0:
        ctx.dim(xs[0] - 26, gy, xs[0] - 26, ytop, f"h = {_f(ctx, v['h'])} m", None, side=1, gap=36)
    ys_ = bottom + (60 if typ == 1 else 30)
    if nn > 1:
        for x in xs[:2]:
            ctx.ext(x, bottom + 6, x, ys_ + 6, "s")
        ctx.dim(xs[0], ys_, xs[1], ys_, ctx.lab("s"), "s", side=1)
    # yüzey potansiyeli (gerilim hunisi), nokta kaynak yaklaşımı φ ∝ 1/√(x² + c²)
    py0, A_ = 110, 110
    off = Lm * sc / 2 if typ == 1 else 0
    c = max(sc * (0.25 * Lm if typ != 1 else 0.6), 16)
    phis = []
    for k in range(181):
        x = 60 + 880 * k / 180
        phis.append((x, sum(c / math.sqrt((x - xe - off) ** 2 + c * c) for xe in xs)))
    pmax = max(p for _x, p in phis)
    pts = [(x, py0 + A_ * (1 - p / pmax)) for x, p in phis]
    ctx.line(60, py0 + A_, 940, py0 + A_, None, "faint", w=0.6)
    ctx.poly(pts, "UB", "line", style=DASH)
    ctx.text(60, py0 - 40, _tr(ctx, "yüzey potansiyeli (gerilim hunisi)", "surface potential (voltage funnel)"), None,
             "l", 9)
    ctx.text(940, py0 - 40, f"U_B = R_A·I_Δn = {_f(ctx, r['UB'])} V · R_A,max = {_f(ctx, r['RAmax'])} Ω", "UB", "r", 9.5)

    ctx.part("rho", 760, 530, 720, 566)
    mid = (xs[0] + xs[-1]) / 2 + (8 if nn % 2 else 0) if nn > 1 else xs[0] + 30
    ctx.part("n", mid + 20, yc, mid + 46, yc - 40)
    if nn > 1:
        ctx.part("s", (xs[0] + xs[1]) / 2 - 30, ys_, (xs[0] + xs[1]) / 2 - 50, ys_ + 36)
    else:
        ctx.part("s", xs[0], gy, xs[0] + 20, gy + 40)
    if typ == 1:
        ctx.part("R1", xs[0] + Lm * sc * 0.3, ytop + 3, xs[0] + Lm * sc * 0.3 + 20, ytop + 50)
    else:
        ctx.part("R1", xs[0] + 4, (ytop + bottom) / 2, xs[0] + 40, (ytop + bottom) / 2 + 30)
    ctx.part("Rn", ex - 13, yc + 24, ex - 36, yc + 56)
    j = 30
    ctx.part("UB", pts[j][0], pts[j][1], pts[j][0] + 10, pts[j][1] - 40)


# ================================================================ aydınlatma
def lighting(ctx):
    v, r = ctx.v, ctx.r
    a, b = v["a"], v["b"]
    nx, ny = int(r["nx"]), int(r["ny"])
    # plan
    _heading(ctx, 60, 44, _tr(ctx, "plan", "plan"))
    sc = min(520 / a, 420 / b)
    x0, y0 = 80, 90
    W, H = a * sc, b * sc
    ctx.rect(x0, y0, W, H, "N", "line", "bg2")
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (i + 0.5) * W / nx, y0 + (j + 0.5) * H / ny
            s = min(22, W / nx * 0.35, H / ny * 0.35)
            ctx.rect(cx - s, cy - s, 2 * s, 2 * s, "N", "ink", "bg")
            ctx.line(cx - s, cy - s, cx + s, cy + s, "N", "faint")
            ctx.line(cx - s, cy + s, cx + s, cy - s, "N", "faint")
    ctx.dim(x0, y0 + H + 30, x0 + W, y0 + H + 30, ctx.lab("a"), "a", side=1)
    ctx.dim(x0 - 30, y0, x0 - 30, y0 + H, "", "b")
    ctx.text(x0 - 40, y0 + H / 2, ctx.lab("b"), "b", "r", 9.5)
    if nx > 1:
        cy = y0 + 0.5 * H / ny
        ctx.dim(x0 + 0.5 * W / nx, cy - 30, x0 + 1.5 * W / nx, cy - 30, f"x = {_f(ctx, r['dx'], 3)} m", "dx", side=-1,
                gap=10)
    if ny > 1:
        cx = x0 + W / nx if nx > 1 else x0 + W * 0.75
        ctx.dim(cx, y0 + 0.5 * H / ny, cx, y0 + 1.5 * H / ny, "", "dy")
        ctx.text(cx + 8, y0 + H / ny, f"y = {_f(ctx, r['dy'], 3)} m", "dy", "l", 9.5)
    # kesit
    sx0 = 700
    _heading(ctx, sx0, 44, _tr(ctx, "kesit", "section"))
    hs = 380 / max(v["H"], 1e-9)
    fy = 520
    ctx.line(sx0, fy, sx0 + 240, fy, None, "ink", w=2)
    ctx.line(sx0, fy - v["H"] * hs, sx0 + 240, fy - v["H"] * hs, None, "ink", w=2)
    yw = fy - v["hw"] * hs
    ctx.line(sx0, yw, sx0 + 240, yw, "hm", "dim", style=DASH)
    ctx.text(sx0 + 240, yw - 10, _tr(ctx, "çalışma düzlemi", "working plane"), "hm", "r", 8.5)
    yl = fy - (v["H"] - v["hs"]) * hs
    for x in (sx0 + 60, sx0 + 180):
        if v["hs"] > 0:
            ctx.line(x, fy - v["H"] * hs, x, yl, None, "faint")
        ctx.rect(x - 24, yl, 48, 8, "N", "ink", "bg")
        for dx in (-40, 0, 40):
            ctx.line(x, yl + 10, x + dx * 0.9, yw - 4, "Em", "faint", style=DOT)
    ctx.dim(sx0 - 26, fy, sx0 - 26, fy - v["H"] * hs, "", "H")
    ctx.text(sx0 - 36, fy - v["H"] * hs / 2, ctx.lab("H"), "H", "r", 9.5)
    ctx.dim(sx0 + 120, yw, sx0 + 120, yl + 8, "", "hm")
    ctx.text(sx0 + 128, (yw + yl) / 2, ctx.lab("hm"), "hm", "l", 9.5)
    ctx.text(sx0 + 120, fy + 28, f"E_m = {_f(ctx, r['Em'])} lx  (E = {_f(ctx, v['E'])} lx)", "Em", "c", 10, "ink")
    ctx.text(sx0 + 120, fy + 50, f"{r['lay'][0] if ctx.is_tr else r['lay'][1]} · k = {_f(ctx, r['k'], 3)}", "N", "c", 9)
    ctx.text(sx0 + 120, fy + 70, f"{_f(ctx, r['Ptot'])} W · {_f(ctx, r['pd'], 3)} W/m²", None, "c", 9)

    ctx.part("a", x0 + W * 0.75, y0 + H + 30, x0 + W * 0.75 + 20, y0 + H + 62)
    ctx.part("b", x0 - 30, y0 + H * 0.75, x0 - 60, y0 + H * 0.75 + 30)
    ctx.part("dx", x0 + 0.7 * W / nx, y0 + 0.5 * H / ny - 30, x0 + 0.35 * W / nx, y0 - 26)
    cxd = x0 + W / nx if nx > 1 else x0 + W * 0.75
    ctx.part("dy", cxd, y0 + 1.3 * H / ny, cxd + 30, y0 + 1.3 * H / ny + 26)
    ctx.part("N", x0 + 0.5 * W / nx + 10, y0 + H - 0.5 * H / ny + 10, x0 + 0.5 * W / nx + 40, y0 + H - 10)
    ctx.part("H", sx0 - 26, fy - v["H"] * hs * 0.15, sx0 - 56, fy + 24)
    ctx.part("hm", sx0 + 120, (yw + yl) / 2 + 30, sx0 + 160, (yw + yl) / 2 + 60)
    ctx.part("Em", sx0 + 60, yw - 20, sx0 + 20, yw - 60)


# ================================================================ UPS
def ups(ctx):
    v, r = ctx.v, ctx.r
    y = 200
    ctx.text(60, y - 26, _tr(ctx, "şebeke", "mains"), None, "c", 9)
    ctx.line(60, y, 150, y, None, "ink")
    _box(ctx, 200, y, 100, 60, _tr(ctx, "doğrultucu\n~ / =", "rectifier\n~ / ="), "Udc", 9)
    ctx.line(250, y, 470, y, "Udc", "ink", w=2.2)
    ctx.text(360, y - 18, ctx.lab("Udc"), "Udc", "c", 9.5, "ink")
    _box(ctx, 520, y, 100, 60, _tr(ctx, "invertör\n= / ~", "inverter\n= / ~"), "Sstd", 9)
    ctx.line(570, y, 820, y, "P", "ink")
    _box(ctx, 870, y, 100, 60, _tr(ctx, "yük", "load"), "P", 10)
    ctx.text(870, y + 46, ctx.lab("P"), "P", "c", 9.5)
    # statik baypas
    ctx.poly([(110, y), (110, y - 90), (820, y - 90), (820, y)], None, "faint", style=DASH)
    ctx.text(465, y - 104, _tr(ctx, "statik baypas", "static bypass"), None, "c", 9)
    ctx.text(520, y - 56, f"S_UPS = {_f(ctx, r['Sstd'])} kVA", "Sstd", "c", 9.5, "ink")
    # akü grubu
    ctx.line(360, y, 360, y + 60, "Idc", "ink")
    ctx.arrow(372, y + 54, 372, y + 14, "Idc", "dim", 9)
    ctx.text(384, y + 34, ctx.lab("Idc"), "Idc", "l", 9.5)
    ns, npar = int(r["ns"]), int(r["np"])
    show_s = min(ns, 8)
    bx0, bw = 120, 480 / max(show_s, 1)
    rows = min(npar, 3)
    by0 = y + 100
    ctx.line(bx0 - 20, y + 60, bx0 + bw * show_s + 20, y + 60, "np", "ink")
    for j in range(rows):
        yy = by0 + j * 70
        ctx.line(bx0 - 20, y + 60, bx0 - 20, yy, "np", "ink")
        ctx.line(bx0 - 20, yy, bx0, yy, "np", "ink")
        for i in range(show_s):
            x = bx0 + i * bw
            k = "ns" if j == 0 else None
            ctx.line(x, yy, x + bw * 0.4, yy, k, "ink")
            ctx.line(x + bw * 0.4, yy - 16, x + bw * 0.4, yy + 16, k, "ink", w=1.6)
            ctx.line(x + bw * 0.55, yy - 8, x + bw * 0.55, yy + 8, k, "ink", w=3.2)
            ctx.line(x + bw * 0.55, yy, x + bw, yy, k, "ink")
            if ns > show_s and i == show_s // 2:
                ctx.text(x + bw * 0.5, yy - 26, "…", k, "c", 12)
        ctx.line(bx0 + bw * show_s, yy, bx0 + bw * show_s + 20, yy, "np", "ink")
        ctx.line(bx0 + bw * show_s + 20, yy, bx0 + bw * show_s + 20, y + 60, "np", "ink")
    if npar > rows:
        ctx.text(bx0 + bw * show_s / 2, by0 + rows * 70 - 20, "⋮", "np", "c", 12)
    ctx.text(bx0 + bw * show_s + 40, by0, f"n_s = {ns} × {_f(ctx, v['Ub'])} V · {_f(ctx, v['Cb'])} Ah", "ns", "l", 9.5,
             "ink")
    ctx.text(bx0 + bw * show_s + 40, by0 + 22, f"n_p = {npar} ({_tr(ctx, 'dizi', 'strings')})", "np", "l", 9.5)
    ctx.text(bx0 + bw * show_s + 40, by0 + 44, f"C_gerek = {_f(ctx, r['C'])} Ah · E = {_f(ctx, r['E'])} kWh", None,
             "l", 9.5)
    # süre çubuğu
    yb = 560
    tmax = max(r["tact"], v["t"]) * 1.15
    X = linmap(0, tmax, 120, 900)
    ctx.rect(120, yb - 10, X(r["tact"]) - 120, 20, "tact", "line", "bg2")
    ctx.line(X(v["t"]), yb - 22, X(v["t"]), yb + 22, None, "ink", w=2)
    ctx.text(X(v["t"]), yb - 34, f"t = {_f(ctx, v['t'])} dk" if ctx.is_tr else f"t = {_f(ctx, v['t'])} min", None, "c", 9)
    ctx.text(X(r["tact"]) + 8, yb, f"t_ger = {_f(ctx, r['tact'], 3)}", "tact", "l", 9.5)
    ctx.text(110, yb, _tr(ctx, "köprüleme", "autonomy"), None, "r", 9)

    ctx.part("Sstd", 545, y + 22, 600, y + 60)
    ctx.part("Udc", 300, y, 290, y - 46)
    ctx.part("P", 900, y + 22, 940, y + 70)
    ctx.part("Idc", 360, y + 40, 330, y + 76)
    ctx.part("ns", bx0 + bw * 1.5, by0 + 10, bx0 + bw * 1.5, by0 + 44)
    ctx.part("np", bx0 - 20, by0 - 20, bx0 - 50, by0 - 50)
    ctx.part("tact", (120 + X(r["tact"])) / 2, yb + 10, (120 + X(r["tact"])) / 2, yb + 44)


# ================================================================ asenkron motor
def motor_torque(s, sk, Mk, sn, Ma):
    """Kloss eğrisi; s_k'nın ötesinde kalkış momentine (s = 1) yumuşakça uydurulur."""
    m = EM.kloss(s, sk, Mk)
    if s > sk and sk < 1:
        w = ((s - sk) / (1 - sk)) ** 2
        m += (Ma - EM.kloss(1.0, sk, Mk)) * w
    return m


def induction_motor(ctx):
    v, r = ctx.v, ctx.r
    ns, n = r["ns"], v["n"]
    sn, sk = r["s"] / 100, r["sk"] / 100
    Mk, Mn, Ma = r["Mk"], r["Mn"], r["Ma"]
    x0, y0, x1, y1 = 330, 540, 950, 70
    Mtop = max(Mk, Ma) * 1.15
    X = linmap(0, ns * 1.02, x0, x1)
    Y = linmap(0, Mtop, y0, y1)
    chart(ctx, x0, y0, x1, y1, X, Y, nice(0, ns, 6), nice(0, Mtop, 5), "n [d/dk]" if ctx.is_tr else "n [rpm]", "M [N·m]")
    pts, ptsY = [], []
    N = 240
    for k in range(N + 1):
        nn = ns * k / N
        s = max(1 - nn / ns, 1e-6)
        M = motor_torque(s, sk, Mk, sn, Ma)
        pts.append((X(nn), Y(M)))
        ptsY.append((X(nn), Y(M / 3)))
    ctx.poly(pts, "Mk", "ink")
    ctx.poly(ptsY, "MaY", "line", style=DASH)
    # yük momenti: kalkışta M_L, anma devrinde M_n'e karesel yükselen (pompa / fan benzeri) yerine sabit + karesel
    ML = r["ML"]
    lp = [(X(ns * k / 60), Y(ML + (Mn - ML) * (k / 60 * ns / n) ** 2)) for k in range(61) if ns * k / 60 <= ns]
    lp = [(x, y) for x, y in lp if y >= y1]
    ctx.poly(lp, "ML", "dim", style=DOT)
    # işaretler
    for key, nn_, M, lab, dx, dy, al in (("Mn", n, Mn, "M_n", -10, -14, "r"), ("Mk", ns * (1 - sk), Mk, "M_k", 0, -16, "c"),
                                         ("Ma", 0, Ma, "M_a", 10, -12, "l"), ("MaY", 0, Ma / 3, "M_aY", 10, -12, "l")):
        ctx.circle(X(nn_), Y(M), 5, key, "ink", "ink")
        ctx.text(X(nn_) + dx, Y(M) + dy, f"{lab} = {_f(ctx, M)} N·m", key, al, 9.5, "ink")
    ctx.line(X(ns), y0, X(ns), y1, "ns", "faint", style=DASH)
    ctx.text(X(ns) - 4, y1 + 14, f"n_s = {_f(ctx, ns)}", "ns", "r", 9)
    ctx.line(X(n), Y(Mn), X(n), y0, "Mn", "faint", style=DOT)
    ctx.text(X(0) + 12, Y(ML) + 14, f"M_L = {_f(ctx, ML)} N·m", "ML", "l", 9)
    ctx.text((x0 + x1) / 2, y1 - 26, _tr(ctx, "moment – devir (Kloss)  ·  kesikli: yıldız (1/3)",
                                         "torque – speed (Kloss)  ·  dashed: star (1/3)"), None, "c", 9.5, "ink", True)
    # motor ve yolverme sembolleri
    _bus(ctx, 60, 240, 90)
    ctx.text(150, 70, f"{_f(ctx, v['U'])} V · {_f(ctx, v['f'])} Hz", None, "c", 9)
    _brk(ctx, 150, 90, 170, "In")
    ctx.line(150, 170, 150, 200, "In", "ink")
    _box(ctx, 150, 225, 110, 46, _tr(ctx, "Y / Δ yolverici", "Y / Δ starter"), "MaY", 9)
    for dx in (-20, 0, 20):
        ctx.line(150 + dx, 248, 150 + dx, 290, None, "ink")
    _ticks(ctx, 150, 270, 3, None)
    _motor(ctx, 150, 330, 40, "Mn")
    ctx.text(150, 392, f"{_f(ctx, v['P'])} kW · {int(round(v['p']))}p", "Mn", "c", 9.5, "ink")
    ctx.text(150, 414, f"I_n = {_f(ctx, r['In'])} A", "In", "c", 9.5)
    ctx.text(150, 436, f"I_k = {_f(ctx, r['Ik'])} A · I_kY = {_f(ctx, r['IkY'])} A", "In", "c", 9)
    ie = r["ie"][0] if ctx.is_tr else r["ie"][1]
    ctx.text(150, 458, f"η = {_f(ctx, v['eta'])} % · {ie}", None, "c", 9)

    ctx.part("Mn", X(n) - 4, Y(Mn) + 4, X(n) - 40, Y(Mn) + 50)
    ctx.part("Mk", X(ns * (1 - sk)) + 4, Y(Mk) + 4, X(ns * (1 - sk)) + 40, Y(Mk) + 40)
    ctx.part("Ma", X(0) + 4, Y(Ma) + 4, X(0) + 40, Y(Ma) + 40)
    ctx.part("MaY", X(0) + 4, Y(Ma / 3) + 4, X(0) + 40, Y(Ma / 3) + 40)
    ctx.part("ns", X(ns), y1 + 60, X(ns) - 30, y1 + 90)
    ctx.part("ML", X(ns * 0.3), Y(ML + (Mn - ML) * (0.3 * ns / n) ** 2), X(ns * 0.3) + 20, Y(ML) + 50)
    ctx.part("In", 138, 130, 90, 140)


# ================================================================ transformatör
def transformer(ctx):
    v, r = ctx.v, ctx.r
    # eşdeğer devre (AG'ye indirgenmiş, faz başına)
    _heading(ctx, 40, 44, _tr(ctx, "faz başına eşdeğer devre", "per-phase equivalent circuit"))
    y0, y1 = 120, 280
    ctx.circle(60, y0, 4, None, "ink", "ink")
    ctx.circle(60, y1, 4, None, "ink", "ink")
    ctx.line(60, y0, 90, y0, None, "ink")
    _res(ctx, 90, y0, 150, "Pk")
    ctx.text(120, y0 - 22, "R_k", "Pk", "c", 9.5)
    ctx.line(150, y0, 170, y0, None, "ink")
    _coil(ctx, 170, y0, 250, "uk")
    ctx.text(210, y0 - 26, "X_k", "uk", "c", 9.5)
    ctx.line(250, y0, 300, y0, None, "ink")
    for x, lab, key in ((300, "R_Fe", "P0"), (360, "X_m", "P0")):
        ctx.line(x, y0, x, y0 + 40, key, "ink")
        if lab == "R_Fe":
            ctx.rect(x - 7, y0 + 40, 14, 60, key, "ink", "bg")
        else:
            p = QPainterPath()
            p.moveTo(x, y0 + 40)
            for k in range(4):
                p.arcTo(QRectF(x - 8, y0 + 40 + k * 15, 16, 15), 90, -180)
            ctx.path(p, key, None, "ink")
        ctx.line(x, y0 + 100, x, y1, key, "ink")
        ctx.text(x + 12, y0 + 70, lab, key, "l", 9)
    ctx.line(60, y1, 440, y1, None, "ink")
    ctx.line(300, y0, 440, y0, None, "ink")
    ctx.circle(440, y0, 4, None, "ink", "ink")
    ctx.circle(440, y1, 4, None, "ink", "ink")
    ctx.text(440, (y0 + y1) / 2, "U_2", None, "c", 9.5)
    ctx.text(60, (y0 + y1) / 2, "U_1'", None, "c", 9.5)
    _trafo(ctx, 240, 380, 30, "Sn", horizontal=True)
    ctx.text(240, 430, f"{_f(ctx, v['Sn'])} kVA · {_f(ctx, v['U1'])} kV / {_f(ctx, v['U2'])} V", "Sn", "c", 9.5, "ink")
    ctx.text(240, 452, f"u_k = {_f(ctx, v['uk'])} % (u_r = {_f(ctx, r['ur'], 3)}, u_x = {_f(ctx, r['ux'], 3)})", "uk",
             "c", 9)
    ctx.text(240, 474, f"P_0 = {_f(ctx, v['P0'])} W · P_k = {_f(ctx, v['Pk'])} W", "P0", "c", 9)
    ctx.text(240, 510, f"ε = {_f(ctx, r['eps'], 3)} % → U_2 = {_f(ctx, r['U2L'])} V", "eps", "c", 9.5)
    ctx.text(240, 532, f"I_k2 = {_f(ctx, r['Ik2'])} kA", None, "c", 9)

    # verim – yük ve kayıp – yük
    cos = v["cos"]
    bmax = max(1.25, v["beta"] * 1.1)
    X = linmap(0, bmax, 560, 960)
    etas = [EM.efficiency(bmax * k / 100, v["Sn"], cos, v["P0"], v["Pk"]) * 100 for k in range(1, 101)]
    elo = min(etas[4:]) if len(etas) > 5 else 95
    elo = max(math.floor(elo * 2) / 2 - 0.5, 90)
    ehi = math.ceil(max(etas) * 5) / 5 + 0.2
    Y = linmap(elo, ehi, 290, 70)
    chart(ctx, 560, 290, 960, 70, X, Y, nice(0, bmax, 5), nice(elo, ehi, 4), "β = S / S_n", "η [%]", 3, 4)
    pts = [(X(bmax * k / 100), Y(e)) for k, e in zip(range(1, 101), etas) if e >= elo]
    ctx.poly(pts, "eta", "ink")
    for key, b in (("beta", v["beta"]), ("bopt", r["bopt"])):
        e = EM.efficiency(b, v["Sn"], cos, v["P0"], v["Pk"]) * 100
        if e >= elo:
            ctx.line(X(b), 290, X(b), Y(e), key, "faint", style=DOT)
            ctx.circle(X(b), Y(e), 5, key, "ink", "ink" if key == "beta" else "bg")
    ctx.text(X(r["bopt"]), Y(r["etamax"]) - 16, f"η_max = {_f(ctx, r['etamax'])} %", "bopt", "c", 9)
    ctx.text(X(v["beta"]) + 8, Y(r["eta"]) + 16, f"η = {_f(ctx, r['eta'])} %", "beta", "l", 9)
    Pmax = v["P0"] + bmax * bmax * v["Pk"]
    Y2 = linmap(0, Pmax * 1.05, 560, 360)
    chart(ctx, 560, 560, 960, 360, X, Y2, nice(0, bmax, 5), nice(0, Pmax * 1.05, 4), "β = S / S_n", "P_v [W]", 3, 4)
    ctx.line(X(0), Y2(v["P0"]), X(bmax), Y2(v["P0"]), "P0", "dim", style=DASH)
    ctx.poly([(X(bmax * k / 60), Y2(v["Pk"] * (bmax * k / 60) ** 2)) for k in range(61)], "Pk", "line", style=DOT)
    ctx.poly([(X(bmax * k / 60), Y2(v["P0"] + v["Pk"] * (bmax * k / 60) ** 2)) for k in range(61)], "eta", "ink")
    ctx.text(X(bmax) - 4, Y2(v["P0"]) - 10, "P_0", "P0", "r", 9)
    ctx.text(X(bmax * 0.9) - 6, Y2(v["Pk"] * 0.81 * bmax * bmax) + 14, "β²·P_k", "Pk", "r", 9)
    ctx.circle(X(v["beta"]), Y2(r["PL"]), 5, "beta", "ink", "ink")

    ctx.part("Sn", 258, 395, 300, 400)
    ctx.part("uk", 210, y0 - 8, 230, y0 - 50)
    ctx.part("Pk", 140, y0 + 7, 120, y0 + 40)
    ctx.part("P0", 307, y0 + 90, 330, y0 + 130)
    eb = EM.efficiency(v["beta"], v["Sn"], cos, v["P0"], v["Pk"]) * 100
    ctx.part("eta", X(bmax * 0.15), Y(EM.efficiency(bmax * 0.15, v["Sn"], cos, v["P0"], v["Pk"]) * 100),
             X(bmax * 0.15) + 10, 270)
    ctx.part("bopt", X(r["bopt"]), Y(r["etamax"]), X(r["bopt"]) - 30, Y(r["etamax"]) - 40)
    ctx.part("beta", X(v["beta"]), Y(eb) if eb >= elo else 290, X(v["beta"]) + 30, 250)
    ctx.part("eps", 150, 510, 100, 560)


# ================================================================ jeneratör
def generator(ctx):
    v, r = ctx.v, ctx.r
    _motor(ctx, 120, 180, 40, "Sstd", "G")
    ctx.text(120, 242, f"S_G = {_f(ctx, r['Sstd'])} kVA", "Sstd", "c", 9.5, "ink")
    ctx.text(120, 262, f"x_d\" = {_f(ctx, v['xd'])} %", "xd", "c", 9)
    ctx.line(160, 180, 220, 180, None, "ink")
    _brk(ctx, 180, 220, 300, None, vertical=False)
    _bus(ctx, 330, 330, 180)
    ctx.line(300, 180, 330, 180, None, "ink")
    ctx.line(330, 90, 330, 300, None, "ink", w=4)
    # genel yük
    ctx.line(330, 120, 440, 120, "Prun", "ink")
    _box(ctx, 490, 120, 100, 50, _tr(ctx, "genel yük", "general load"), "Prun", 9)
    ctx.text(560, 120, f"{_f(ctx, v['P'])} kW · k_e = {_f(ctx, v['kd'])}", "Prun", "l", 9)
    # motor
    ctx.line(330, 260, 400, 260, "Pm", "ink")
    st = ((_tr(ctx, "doğrudan", "DOL")), _tr(ctx, "Y / Δ", "Y / Δ"), _tr(ctx, "yumuşak", "soft"),
          _tr(ctx, "sürücü", "VFD"))[int(round(v["start"]))]
    _box(ctx, 450, 260, 100, 40, st, "Sst", 9)
    ctx.line(500, 260, 560, 260, "Pm", "ink")
    _motor(ctx, 590, 260, 30, "Pm")
    ctx.text(630, 260, f"P_m = {_f(ctx, v['Pm'])} kW · S_k = {_f(ctx, r['Sst'])} kVA", "Pm", "l", 9)

    # karşılaştırma çubukları
    x0, y0, x1, y1 = 140, 560, 940, 350
    items = [("Srun", _tr(ctx, "S_s / 0,8", "S_s / 0.8"), r["Srun"] / 0.8), ("Sdip", "S_ΔU", r["Sdip"]),
             ("Sstd", "S_G", r["Sstd"])]
    top = max(x for _k, _l, x in items) * 1.15
    Y = linmap(0, top, y0, y1)
    X = linmap(0, 3, x0, x1)
    chart(ctx, x0, y0, x1, y1, X, Y, [], nice(0, top, 4), "", "S [kVA]")
    for i, (key, lab, val) in enumerate(items):
        xc = X(i + 0.5)
        ctx.rect(xc - 60, Y(val), 120, y0 - Y(val), key, "line", "bg2" if key == "Sstd" else "fill")
        ctx.text(xc, Y(val) - 12, _f(ctx, val), key, "c", 9.5, "ink")
        ctx.text(xc, y0 + 16, lab, key, "c", 9.5)
    ctx.text((x0 + x1) / 2, y1 - 22, f"ΔU = {_f(ctx, r['dip'], 3)} % (≤ {_f(ctx, v['dU'])} %) · "
                                      f"{_tr(ctx, 'yükleme', 'loading')} {_f(ctx, r['load'], 3)} %", "dip", "c", 9.5, "ink")

    ctx.part("Sstd", 92, 152, 60, 120)
    ctx.part("xd", 145, 205, 190, 300)
    ctx.part("Prun", 470, 140, 470, 170)
    ctx.part("Pm", 610, 280, 640, 310)
    ctx.part("Sst", 450, 280, 420, 320)
    ctx.part("dip", (x0 + x1) / 2 - 200, y1 - 22, (x0 + x1) / 2 - 250, y1 - 50)


# hesap kimliği -> (çizim işlevi, [anahtar, ...]); anahtar sırası numara sırasıdır
POWER_DIAGRAMS = {
    "cable": (cable, ["In", "S", "L", "Ib", "Iz", "dup"]),
    "pf_correction": (pf, ["P", "Q1", "S1", "Qc", "Q2", "S2", "C", "steps", "I2"]),
    "short_circuit": (short_circuit, ["Sk", "Sn", "Ik3b", "Inb", "L", "Ik3e", "Ik1min", "ZQ", "ZT", "ZL"]),
    "three_phase": (three_phase, ["Pa", "Pb", "Pc", "Ia", "Ib", "Ic", "IN", "U0"]),
    "earthing": (earthing, ["rho", "R1", "n", "s", "Rn", "UB"]),
    "lighting": (lighting, ["a", "b", "dx", "dy", "N", "H", "hm", "Em"]),
    "ups_battery": (ups, ["Sstd", "Udc", "P", "Idc", "ns", "np", "tact"]),
    "induction_motor": (induction_motor, ["In", "Mn", "Ma", "MaY", "Mk", "ns", "ML"]),
    "transformer": (transformer, ["Sn", "uk", "Pk", "P0", "eta", "bopt", "beta", "eps"]),
    "generator": (generator, ["Sstd", "xd", "Prun", "Pm", "Sst", "dip"]),
}
