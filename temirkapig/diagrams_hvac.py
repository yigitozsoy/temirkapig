"""2B çizimler (hvac). Kurallar diagrams.py'deki gibi (1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar);
grafikler diagrams_elem.chart / nice / linmap ile.

Bina ısı kaybı (bina kesiti + kayıp dağılımı), soğutma yükü (oda kesiti + duyulur / gizli dağılım), panel radyatör
(ön görünüş + güç düzeltme eğrisi), yerden ısıtma (döşeme kesiti, devre planı, q–Δθ_H), sirkülasyon pompası (tesisat
şeması + H–V̇), ısı pompası (çevrim şeması, kapasite / yük ve COP – dış sıcaklık, yıllık gider), güneşli su ısıtıcı
(kolektör + depo, verim eğrisi, aylık katkı)."""
import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainterPath

from .calc import hvac as HV
from .calc.base import fmt
from .diagrams_elem import chart, linmap, nice

DASH, DOT = Qt.PenStyle.DashLine, Qt.PenStyle.DotLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _rectp(x, y, w, h):
    p = QPainterPath()
    p.addRect(QRectF(x, y, w, h))
    return p


def _wall(ctx, x, y, w, h, key, step=9):
    p = _rectp(x, y, w, h)
    ctx.path(p, key, "fill", "line")
    ctx.hatch(p, key if ctx.on(key) else None, step)


def _bars(ctx, rows, x0, xl, x1, y0, dy, total, unit="W"):
    """Yatay çubuklar: rows [(anahtar, etiket, değer, dolu mu)]. Etiket x0'da, çubuk xl → x1."""
    vmax = max([r[2] for r in rows] + [1e-9])
    for i, (key, lab, val, solid) in enumerate(rows):
        y = y0 + i * dy
        ctx.text(x0, y, lab, key, "l", 8.8)
        w = max(1.5, (x1 - xl - 70) * val / vmax)
        ctx.rect(xl, y - 8, w, 16, key, "line", "fill" if solid else "bg2")
        share = val / total * 100 if total > 0 else 0
        ctx.text(xl + w + 6, y, f"{_f(ctx, val)} {unit} · %{_f(ctx, share, 3)}" if ctx.is_tr else
                 f"{_f(ctx, val)} {unit} · {_f(ctx, share, 3)} %", key, "l", 8.3)
    return [(xl + max(1.5, (x1 - xl - 70) * r[2] / vmax), y0 + i * dy) for i, r in enumerate(rows)]


def _house_arrow(ctx, x1, y1, x2, y2, key):
    ctx.arrow(x1, y1, x2, y2, key, "dim", 10, 1.6)


# ================================================================ bina ısı kaybı
def heat_load(ctx):
    v, r = ctx.v, ctx.r
    G = 450
    xl, xr, yt = 70, 450, 260
    roof = round(v["roof"])
    # çatı
    if roof == 2:
        ctx.poly([(50, yt), (260, 140), (470, yt)], "Ar", "line", True, fill="bg2")
        ctx.text(260, 200, _tr(ctx, "çatı arası (ısıtılmayan)", "attic (unheated)"), None, "c", 8.5)
        ctx.rect(xl, yt - 10, xr - xl, 10, "Ar", "line", "fill")
    else:
        _wall(ctx, xl - 10, yt - 22, xr - xl + 20, 22, "Ar", 7)
    # duvarlar ve pencere (sağ duvarda)
    _wall(ctx, xl, yt, 20, G - yt, "Aw")
    _wall(ctx, xr - 20, yt, 20, 50, "Aw")
    _wall(ctx, xr - 20, 400, 20, G - 400, "Aw")
    ctx.rect(xr - 20, 310, 20, 90, "Ag", "line", "bg")
    for x in (xr - 14, xr - 6):
        ctx.line(x, 310, x, 400, "Ag", "line")
    # döşeme ve zemin
    _wall(ctx, xl, G, xr - xl, 14, "Afl", 7)
    if round(v["floor"]) == 2:
        ground = _rectp(20, G + 14, 500, 46)
        ctx.hatch(ground, None, 14)
        ctx.line(20, G + 14, 520, G + 14, None, "faint")
        ctx.text(500, G + 36, _tr(ctx, "toprak / bodrum", "ground / basement"), None, "r", 8.5)
    else:
        for x in (xl + 20, 260, xr - 30):
            ctx.rect(x, G + 14, 12, 66, None, "line", "fill")
        ctx.line(20, G + 80, 520, G + 80, None, "line")
        ctx.text(500, G + 66, _tr(ctx, "pilotiler (dış hava)", "pilotis (outside air)"), None, "r", 8.5)
    # ısı akışı okları
    _house_arrow(ctx, 120, 360, 22, 360, "Pw")
    ctx.text(34, 346, "Φ_D", "Pw", "l", 9)
    _house_arrow(ctx, 400, 352, 512, 352, "Pg")
    ctx.text(500, 338, "Φ_P", "Pg", "r", 9)
    _house_arrow(ctx, 330, yt + 40, 330, yt - 70 if roof == 2 else yt - 60, "Pr")
    ctx.text(338, yt - 46, "Φ_T", "Pr", "l", 9)
    _house_arrow(ctx, 190, G - 30, 190, G + 44, "Pf")
    ctx.text(198, G + 36, "Φ_t", "Pf", "l", 9)
    _house_arrow(ctx, xl + 26, yt + 6, xl - 26, yt - 40, "Ptb")
    ctx.text(xl - 30, yt - 50, "Φ_KB", "Ptb", "c", 8.5)
    # havalandırma: dışarıdan taze hava, içeriden egzoz (kesik çizgi)
    ctx.line(10, 425, 64, 425, "PV", "dim", DASH)
    ctx.head(10, 425, 120, 425, "PV", "dim", 10)
    ctx.line(120, 425, 80, 425, "PV", "dim", DASH)
    ctx.arrow(xr - 30, 285, 520, 285, "PV", "dim", 10)
    ctx.text(150, 425, f"V̇ = {_f(ctx, max(r['Vinf'], r['Vmin']))} m³/h", "PV", "l", 8.5)
    ctx.text(500, 272, "Φ_H", "PV", "r", 9)
    # sıcaklıklar
    ctx.text(260, 330, f"T_i = {ctx.val('Ti')}", "Ti", "c", 10.5, "ink", True)
    ctx.text(260, 352, f"A_f = {ctx.val('Af')} · V = {ctx.val('V')}", None, "c", 8.5)
    To = r["To_"]
    ctx.text(30, 100, f"T_e = {_f(ctx, To)} °C", "DT", "l", 10.5, "ink", True)
    ctx.text(30, 120, f"ΔT = {ctx.val('DT')}", "DT", "l", 9)

    # sağ: kayıp dağılımı
    PW = r["PHL"] * 1000
    ctx.text(580, 72, _tr(ctx, "Isı kaybı dağılımı", "Heat loss breakdown"), None, "l", 10, "ink", True)
    rows = [("Pw", _tr(ctx, "dış duvar", "external wall"), r["Pw"], True),
            ("Pg", _tr(ctx, "pencere", "window"), r["Pg"], True),
            ("Pr", _tr(ctx, "çatı / tavan", "roof / ceiling"), r["Pr"], True),
            ("Pf", _tr(ctx, "döşeme", "floor"), r["Pf"], True),
            ("Ptb", _tr(ctx, "ısıl köprü", "thermal bridges"), r["Ptb"], True),
            ("PV", _tr(ctx, "havalandırma", "ventilation"), r["PV"], False)]
    _bars(ctx, rows, 580, 700, 985, 105, 38, PW)
    ctx.line(580, 105 + 6 * 38 - 12, 985, 105 + 6 * 38 - 12, None, "faint")
    ctx.text(580, 352, f"Φ_HL = {ctx.val('PHL')}", "PHL", "l", 12, "ink", True)
    ctx.text(580, 378, f"q_A = {ctx.val('qA')}  ·  q_V = {ctx.val('qV')}", "qA", "l", 9.5)
    # kazan / kombi
    bx, by = 590, 430
    ctx.rect(bx, by, 80, 130, "Qstd", "ink", "fill")
    ctx.rect(bx + 14, by + 16, 52, 30, "Qstd", "line", "bg")
    ctx.circle(bx + 40, by + 90, 16, "Qstd", "line", "bg")
    for k in range(5):
        ctx.line(bx + 30 + 5 * k, by + 100, bx + 30 + 5 * k, by + 82 - 4 * (k % 2), "Qstd", "faint")
    for x in (bx + 20, bx + 60):
        ctx.line(x, by + 130, x, by + 160, "Qstd", "line")
    ctx.text(bx + 100, by + 20, f"Q_K = Φ_HL·(1 + {_f(ctx, v['z'])} %) = {ctx.val('Qk')}" if ctx.is_tr else
             f"Q_K = Φ_HL·(1 + {_f(ctx, v['z'])} %) = {ctx.val('Qk')}", "Qstd", "l", 9)
    ctx.text(bx + 100, by + 50, f"Q_seç = {ctx.val('Qstd')}" if ctx.is_tr else f"Q_sel = {ctx.val('Qstd')}", "Qstd",
             "l", 11.5, "ink", True)
    ctx.text(bx + 100, by + 76, ctx.val("kind"), "Qstd", "l", 8.5)
    if round(v["dhw"]) == 1:
        ctx.text(bx + 100, by + 96, _tr(ctx, "anlık sıcak su için en az 24 kW", "at least 24 kW for instant hot water"),
                 None, "l", 8.3)

    P = {"Aw": (xl + 10, 300, 28, 300),
         "Ag": (xr - 10, 330, 520, 400), "Ar": (150, yt - 5 if roof == 1 else 190, 120, 150 if roof == 2 else 205),
         "Afl": (380, G + 7, 400, G + 50), "Ti": (220, 330, 200, 290), "DT": (60, 112, 170, 90),
         "Pw": (60, 360, 40, 395), "Pg": (470, 352, 530, 320), "Pr": (330, yt - 30, 380, yt - 80),
         "Pf": (190, G + 20, 150, G + 60), "Ptb": (xl - 10, yt - 22, xl - 50, yt - 80),
         "PV": (40, 425, 30, 455), "PHL": (585, 352, 560, 320), "qA": (585, 378, 560, 405),
         "Qstd": (bx + 80, by + 60, bx + 110, by + 130)}
    for k, pt in P.items():
        ctx.part(k, *pt)


# ================================================================ soğutma yükü
def _person(ctx, x, yf, key, key2):
    ctx.circle(x, yf - 96, 9, key, "ink", "bg")
    ctx.line(x, yf - 86, x, yf - 44, key, "ink")
    ctx.line(x, yf - 76, x - 16, yf - 56, key, "ink")
    ctx.line(x, yf - 76, x + 16, yf - 56, key, "ink")
    ctx.line(x, yf - 44, x - 12, yf, key, "ink")
    ctx.line(x, yf - 44, x + 12, yf, key, "ink")
    for k in range(3):                                         # nem buharı (gizli ısı)
        ctx.line(x + 14 + 6 * k, yf - 112 - 8 * k, x + 18 + 6 * k, yf - 120 - 8 * k, key2, "faint")


def cooling(ctx):
    v, r = ctx.v, ctx.r
    F, C = 470, 220
    xw, xr = 110, 470
    roof = round(v["roof"])
    # tavan / çatı
    if roof:
        _wall(ctx, xw - 20, C - 22, xr - xw + 40, 22, "Qr", 7)
    else:
        ctx.rect(xw - 20, C - 14, xr - xw + 40, 14, "Qr", "line", "bg2")
        ctx.text(xw + 60, C - 26, _tr(ctx, "ara kat (çatı yok)", "intermediate floor (no roof)"), None, "c", 8)
    _wall(ctx, xw - 20, F, xr - xw + 40, 14, None, 7)
    # cephe duvarı (solda) ve pencere
    _wall(ctx, xw - 20, C, 20, 70, "Aw")
    _wall(ctx, xw - 20, 390, 20, F - 390, "Aw")
    ctx.rect(xw - 20, C + 70, 20, 100, "Ag", "line", "bg")
    for x in (xw - 14, xw - 6):
        ctx.line(x, C + 70, x, C + 170, "Ag", "line")
    ctx.line(xr, C, xr, F, None, "line")
    # güneş ve ışınlar
    sx, sy = 40, 110
    ctx.circle(sx, sy, 16, "Qsun", "ink", "bg")
    for k in range(8):
        a = k * math.pi / 4
        ctx.line(sx + 21 * math.cos(a), sy + 21 * math.sin(a), sx + 29 * math.cos(a), sy + 29 * math.sin(a), "Qsun", "dim")
    for dy in (0, 40, 80):
        ctx.arrow(sx + 18, sy + 24 + dy * 0.3, xw + 40, C + 100 + dy, "Qsun", "dim", 9)
    ctx.text(sx - 20, sy - 36, f"{ctx.val('orient')} · SHGF {_f(ctx, HV.SHGF[round(v['orient'])])} W/m²", "Qsun", "l", 8.3)
    # iletim okları (dıştan içe)
    ctx.arrow(xw - 70, 430, xw + 30, 430, "Qw", "dim", 9)
    ctx.text(xw - 72, 446, "Q_D", "Qw", "l", 9)
    ctx.arrow(xw - 70, C + 150, xw + 26, C + 150, "Qgc", "dim", 9)
    ctx.text(xw - 72, C + 166, "Q_P", "Qgc", "l", 9)
    ctx.arrow(400, C - 64, 400, C + 8, "Qr", "dim", 9)
    ctx.text(408, C - 54, "Q_T", "Qr", "l", 9)
    # insanlar
    _person(ctx, 210, F, "Qps", "Qpl")
    _person(ctx, 262, F, "Qps", "Qpl")
    ctx.text(236, F - 140, f"n = {_f(ctx, v['np'])}", "Qps", "c", 8.5)
    # masa + bilgisayar
    ctx.rect(330, F - 56, 120, 8, "Qe", "line", "fill")
    ctx.line(340, F - 48, 340, F, "Qe", "line")
    ctx.line(440, F - 48, 440, F, "Qe", "line")
    ctx.rect(370, F - 96, 50, 34, "Qe", "line", "bg")
    ctx.line(395, F - 62, 395, F - 56, "Qe", "line")
    ctx.text(395, F - 110, f"{ctx.val('equip')}", "Qe", "c", 8)
    # lamba
    ctx.line(200, C, 200, C + 24, "Ql", "line")
    ctx.poly([(184, C + 38), (200, C + 24), (216, C + 38)], "Ql", "line", True, fill="fill")
    for dx in (-18, 0, 18):
        ctx.line(200 + dx * 0.4, C + 44, 200 + dx * 1.6, C + 72, "Ql", "faint", DASH)
    # taze hava kanalı ve iç ünite
    ctx.rect(260, C - 58 if roof else C - 46, 40, 58 if roof else 46, "Qfs", "line", "bg2")
    ctx.rect(248, C, 64, 8, "Qfs", "line", "fill")
    ctx.arrow(280, C + 10, 280, C + 50, "Qfs", "dim", 9)
    ctx.text(280, C + 64, f"V̇ = {_f(ctx, v['np'] * v['vfa'])} m³/h", "Qfs", "c", 8.3)
    ctx.text(280, C + 80, "x_e − x_i", "Qfl", "c", 8.3)
    ctx.rect(xr - 92, C + 14, 86, 26, "std", "ink", "fill")
    ctx.line(xr - 86, C + 34, xr - 12, C + 34, "std", "line")
    ctx.text(xr - 49, C + 54, _tr(ctx, "iç ünite", "indoor unit"), "std", "c", 8)
    ctx.text(290, F + 34, f"T_i = {ctx.val('Ti')} · φ_i = {ctx.val('RHi')}", None, "c", 9)
    ctx.text(30, F + 34, f"T_e = {ctx.val('To')} · φ_e = {ctx.val('RHo')}", None, "l", 9)

    # sağ: dağılım
    Qw_ = r["Q"] * 1000
    ctx.text(560, 64, _tr(ctx, "Yük dağılımı (dolu: duyulur, açık: gizli)", "Load breakdown (solid: sensible, open: latent)"),
             None, "l", 9.5, "ink", True)
    rows = [("Qw", _tr(ctx, "dış duvar", "wall"), r["Qw"], True), ("Qr", _tr(ctx, "çatı", "roof"), r["Qr"], True),
            ("Qgc", _tr(ctx, "camda iletim", "glass conduction"), r["Qgc"], True),
            ("Qsun", _tr(ctx, "güneş", "solar"), r["Qsun"], True), ("Qps", _tr(ctx, "insan (duyulur)", "people (sens.)"), r["Qps"], True),
            ("Ql", _tr(ctx, "aydınlatma", "lighting"), r["Ql"], True), ("Qe", _tr(ctx, "cihazlar", "equipment"), r["Qe"], True),
            ("Qfs", _tr(ctx, "taze hava (duyulur)", "fresh air (sens.)"), r["Qfs"], True),
            ("Qpl", _tr(ctx, "insan (gizli)", "people (latent)"), r["Qpl"], False),
            ("Qfl", _tr(ctx, "taze hava (gizli)", "fresh air (latent)"), r["Qfl"], False)]
    sf = 1 + v["sf"] / 100
    _bars(ctx, rows, 560, 690, 985, 94, 28, Qw_ / sf)
    y = 94 + 10 * 28 + 6
    ctx.line(560, y - 14, 985, y - 14, None, "faint")
    ctx.text(560, y + 8, f"Q_top = {ctx.val('Q')} = {ctx.val('btu')}", "Q", "l", 11, "ink", True)
    ctx.text(560, y + 30, _tr(ctx, f"emniyet payı %{_f(ctx, v['sf'])} dahil · q_A = {ctx.val('qA')}",
                              f"incl. {_f(ctx, v['sf'])} % allowance · q_A = {ctx.val('qA')}"), "Q", "l", 8.5)
    # SHR çubuğu
    sy0 = y + 60
    ctx.rect(560, sy0, 300, 18, "SHR", "line", "bg2")
    ctx.rect(560, sy0, 300 * r["SHR"], 18, "SHR", "line", "fill")
    ctx.text(870, sy0 + 9, f"SHR = {ctx.val('SHR')}", "SHR", "l", 9)
    ctx.text(560 + 150 * r["SHR"], sy0 + 30, f"Q_d = {ctx.val('Qs')}", "SHR", "c", 8.3)
    ctx.text(560 + 300 * r["SHR"] + (300 - 300 * r["SHR"]) / 2, sy0 + 30, f"Q_g = {ctx.val('Qlat')}", "SHR", "c", 8.3)
    # seçim
    ctx.text(560, sy0 + 68, f"{_tr(ctx, 'Seçim', 'Selection')}: {_f(ctx, r['nu'])} × {ctx.val('std')}", "std", "l", 11,
             "ink", True)
    ctx.text(560, sy0 + 90, ctx.val("unit"), "std", "l", 8.5)
    sizes = HV.AC_SIZES
    X = linmap(0, len(sizes) - 1, 600, 960)
    yy = sy0 + 118
    ctx.line(600, yy, 960, yy, None, "faint")
    for i, s in enumerate(sizes):
        on = s == r["std"]
        ctx.circle(X(i), yy, 5 if on else 3, "std" if on else None, "ink", "ink" if on else "bg")
        ctx.text(X(i), yy + 14, f"{s // 1000}k", "std" if on else None, "c", 7.8)

    P = {"Ag": (xw - 10, C + 120, xw - 60, C + 210), "Aw": (xw - 10, C + 30, xw - 70, C + 20),
         "Qsun": (sx + 60, sy + 50, sx + 90, sy - 10), "Qgc": (xw - 40, C + 150, xw - 80, C + 190),
         "Qw": (xw - 40, 430, xw - 80, 470), "Qr": (400, C - 30, 440, C - 70), "Qps": (210, F - 70, 160, F - 150),
         "Qpl": (282, F - 118, 300, F - 170), "Ql": (200, C + 34, 150, C + 70), "Qe": (395, F - 80, 500, F - 90),
         "Qfs": (280, C - 20, 330, C - 70), "Qfl": (300, C + 80, 340, C + 110), "Q": (562, y - 2, 540, y - 26),
         "SHR": (560 + 300 * r["SHR"], sy0 + 9, 560 + 300 * r["SHR"] + 20, sy0 - 20),
         "std": (xr - 50, C + 27, xr - 20, C + 84)}
    for k, pt in P.items():
        ctx.part(k, *pt)


# ================================================================ panel radyatör
def radiator(ctx):
    v, r = ctx.v, ctx.r
    kind = round(v["kind"])
    pitch = r["pitch"]
    Lmm = r["Lstd"]
    Hmm = v["H"] if kind in HV.PANELS else 600
    s = min(380 / Lmm, 220 / Hmm)
    x0, yb = 80, 380
    W, Hh = Lmm * s, Hmm * s
    y0 = yb - Hh
    ctx.line(30, yb + 70, 560, yb + 70, None, "line")                  # döşeme
    ctx.text(545, yb + 86, _tr(ctx, "döşeme", "floor"), None, "r", 8)
    if pitch:
        n_show = min(r["N"], 60)
        w = W / n_show
        for k in range(n_show):
            ctx.rect(x0 + k * w + 1, y0, w - 2, Hh, "N", "line", "fill")
            ctx.line(x0 + k * w + w / 2, y0 + 10, x0 + k * w + w / 2, yb - 10, "N", "faint")
        ctx.rect(x0, y0 + 8, W, 10, None, "faint", None)
        ctx.rect(x0, yb - 18, W, 10, None, "faint", None)
    else:
        ctx.rect(x0, y0, W, Hh, "Lstd", "ink", "fill")
        k = 0
        while 14 + 16 * k < W - 10:
            ctx.line(x0 + 14 + 16 * k, y0 + 12, x0 + 14 + 16 * k, yb - 12, None, "faint")
            k += 1
        ctx.rect(x0 + 6, y0 - 6, W - 12, 6, None, "line", "bg2")
    # ayaklar / konsollar
    for x in (x0 + 0.12 * W, x0 + 0.88 * W):
        ctx.line(x, yb, x, yb + 70, None, "line")
    # gidiş (üst sol, termostatik vana), dönüş (alt sağ, ayar vanası)
    ctx.line(x0 - 40, y0 + 14, x0, y0 + 14, "Tf", "ink", w=3)
    ctx.line(x0 - 40, y0 + 14, x0 - 40, yb + 70, "Tf", "ink", w=3)
    ctx.poly([(x0 - 30, y0 + 6), (x0 - 18, y0 + 14), (x0 - 30, y0 + 22)], "Tf", "line", True, fill="fill")
    ctx.poly([(x0 - 6, y0 + 6), (x0 - 18, y0 + 14), (x0 - 6, y0 + 22)], "Tf", "line", True, fill="fill")
    ctx.rect(x0 - 26, y0 - 22, 16, 22, "Tf", "line", "bg2")
    ctx.text(x0 - 18, y0 - 34, f"T_g = {ctx.val('Tf')}", "Tf", "c", 9)
    ctx.line(x0 + W, yb - 14, x0 + W + 40, yb - 14, "Tr", "ink", w=3)
    ctx.line(x0 + W + 40, yb - 14, x0 + W + 40, yb + 70, "Tr", "ink", w=3)
    ctx.poly([(x0 + W + 10, yb - 22), (x0 + W + 22, yb - 14), (x0 + W + 10, yb - 6)], "Tr", "line", True, fill="fill")
    ctx.poly([(x0 + W + 34, yb - 22), (x0 + W + 22, yb - 14), (x0 + W + 34, yb - 6)], "Tr", "line", True, fill="fill")
    ctx.text(x0 + W + 46, yb + 30, f"T_d = {ctx.val('Tr')}", "Tr", "l", 9)
    ctx.text(x0 + W / 2, y0 - 44, (f"{ctx.val('kind')} · H = {_f(ctx, Hmm)} mm" if kind in HV.PANELS else ctx.val("kind")),
             None, "c", 9, "ink", True)
    ctx.text(x0 + W / 2, y0 - 26, (f"N = {_f(ctx, r['N'])} " + (_tr(ctx, "dilim", "sections") if pitch else
                                                                 _tr(ctx, "adet", "pcs"))), "N", "c", 9)
    ctx.dim(x0, yb + 28, x0 + W, yb + 28, f"L_seç = {ctx.val('Lstd')}" if ctx.is_tr else f"L_sel = {ctx.val('Lstd')}",
            "Lstd", side=1)
    # oda sıcaklığı (termometre)
    tx = 520
    ctx.rect(tx - 4, 150, 8, 70, "Ti", "line", "bg")
    ctx.circle(tx, 228, 9, "Ti", "ink", "fill")
    ctx.text(tx, 132, f"T_i = {ctx.val('Ti')}", "Ti", "c", 9)
    # su debisi oku
    ctx.arrow(x0 - 40, yb + 60, x0 - 40, y0 + 40, "m", "dim", 9, 1.2)
    ctx.text(x0 - 40, yb + 92, f"ṁ = {ctx.val('m')}", "m", "l", 8.5)
    ctx.text(90, 540, f"q = q_50·(ΔT_ln/50)ⁿ·f_m = {_f(ctx, r['q50'])} × {ctx.val('f')} = {ctx.val('q')}"
             + ("" if pitch else " / m"), "q", "l", 9.5)
    ctx.text(90, 566, f"Φ = {ctx.val('Q')} → L_gerek = {ctx.val('Lreq')} · Φ_seç = {ctx.val('Qact')} (+{ctx.val('exc')})"
             if ctx.is_tr else f"Φ = {ctx.val('Q')} → L_req = {ctx.val('Lreq')} · Φ_sel = {ctx.val('Qact')} (+{ctx.val('exc')})",
             "Qact", "l", 9.5)

    # sağ: güç düzeltme eğrisi f = (ΔT/50)^n
    gx0, gy0, gx1, gy1 = 640, 360, 960, 100
    n = r["nn"]
    fm = v["mount"]
    X = linmap(0, 80, gx0, gx1)
    fmax = (80 / 50) ** n
    Y = linmap(0, fmax * 1.05, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, 80, 8), nice(0, fmax, 5), "ΔT_ln (K)",
          _tr(ctx, "Φ / Φ_50", "Φ / Φ_50"), 3, 3)
    pts = [(X(t), Y((t / 50) ** n)) for t in [k * 0.8 for k in range(1, 101)]]
    ctx.poly(pts, None, "ink")
    if fm < 1:
        ctx.poly([(x, Y(((t / 50) ** n) * fm)) for (x, _), t in zip(pts, [k * 0.8 for k in range(1, 101)])], None, "dim",
                 style=DASH)
    ctx.circle(X(50), Y(1), 4, None, "ink", "bg")
    ctx.text(X(50) + 8, Y(1) - 10, "EN 442: 75/65/20", None, "l", 8)
    dT = r["dT"]
    ctx.line(X(dT), gy0, X(dT), Y(r["f"]), "dT", "dim", DASH)
    ctx.line(gx0, Y(r["f"]), X(dT), Y(r["f"]), "f", "dim", DASH)
    ctx.circle(X(dT), Y(r["f"]), 5.5, "f", "ink", "ink")
    ctx.text(X(dT) + 4, gy0 - 12, f"ΔT_ln = {ctx.val('dT')}", "dT", "l", 8.5)
    ctx.text(gx0 + 8, Y(r["f"]) - 10, f"f = {ctx.val('f')}", "f", "l", 8.5)
    ctx.text(gx0, 400, f"n = {_f(ctx, n, 3)} · f_m = {_f(ctx, fm, 3)} ({ctx.val('mount')})", None, "l", 8.5)
    ctx.text(gx0, 422, "ΔT_ln = (T_g − T_d) / ln((T_g − T_i)/(T_d − T_i))", None, "l", 8.5)

    P = {"Lstd": (x0 + W * 0.6, yb + 28, x0 + W * 0.6 + 20, yb + 56),
         "N": (x0 + W * 0.3, y0 + Hh * 0.4, x0 + W * 0.3 - 30, y0 - 60),
         "Tf": (x0 - 18, y0 + 14, x0 - 60, y0 + 50), "Tr": (x0 + W + 22, yb - 14, x0 + W + 60, yb - 50),
         "Ti": (tx, 190, tx + 30, 170), "dT": (X(dT), gy0 - 30, X(dT) - 30, gy0 - 50),
         "f": (X(dT), Y(r["f"]), X(dT) - 30, Y(r["f"]) - 40), "q": (94, 540, 62, 516),
         "m": (x0 - 40, (yb + y0) / 2 + 30, x0 - 64, (yb + y0) / 2 + 80), "Qact": (94, 566, 62, 592)}
    for k, pt in P.items():
        ctx.part(k, *pt)


# ================================================================ yerden ısıtma
def floor_heating(ctx):
    v, r = ctx.v, ctx.r
    s = 1.5
    xa, xb = 40, 560
    y_cov = 110
    D = round(v["D"])
    tcov = 10
    hs = (v["su"] + D) * s
    hi = max(v["dins"] * s, 6)
    y_scr = y_cov + tcov
    y_ins = y_scr + hs
    y_sl = y_ins + hi
    hsl = 46
    # katmanlar
    ctx.rect(xa, y_cov, xb - xa, tcov, "R", "line", "bg2")
    scr = _rectp(xa, y_scr, xb - xa, hs)
    ctx.path(scr, "su", "fill", "line")
    ctx.hatch(scr, "su" if ctx.on("su") else None, 16, "faint")
    ins = _rectp(xa, y_ins, xb - xa, hi)
    ctx.path(ins, "dins", "bg2", "line")
    k = 0
    while xa + 10 + 18 * k < xb:
        x = xa + 10 + 18 * k
        ctx.poly([(x, y_ins + 2), (x + 9, y_ins + hi - 2), (x + 18, y_ins + 2)], "dins" if ctx.on("dins") else None, "faint")
        k += 1
    sl = _rectp(xa, y_sl, xb - xa, hsl)
    ctx.path(sl, None, "fill", "line")
    ctx.hatch(sl, None, 8)
    # borular
    T = v["T"]
    rp = D / 2 * s
    yc = y_ins - rp - 1
    xs = []
    x = xa + T * s / 2
    while x < xb - rp:
        xs.append(x)
        x += T * s
    for i, x in enumerate(xs):
        hot = i % 2 == 0
        ctx.circle(x, yc, rp, "D", "ink", "bg")
        ctx.circle(x, yc, rp - 2 * s, "D", "line", "bg2" if hot else "bg")
    if len(xs) >= 2:
        ctx.dim(xs[0] + rp + 2, yc, xs[1] - rp - 2, yc, f"T = {ctx.val('T')}", "T", side=-1)
    else:
        ctx.text(xs[0] + 60 if xs else (xa + xb) / 2, yc, f"T = {ctx.val('T')}", "T", "l", 9.5)
    ctx.dim(xb + 14, y_scr, xb + 14, yc - rp, f"s_u = {ctx.val('su')}", "su", side=-1)
    ctx.dim(xb + 14, y_ins, xb + 14, y_ins + hi, f"d_y = {ctx.val('dins')}", "dins", side=-1)
    ctx.text(xa + 6, y_cov - 10, f"R_λ,B = {ctx.val('R')}", "R", "l", 8.5)
    ctx.text(xs[0] + rp + 6 if xs else xa, yc - rp - 8, f"Ø{D}", "D", "l", 8.5)
    ctx.text(xa + 6, y_sl + hsl / 2, _tr(ctx, "döşeme betonu", "structural slab"), None, "l", 8)
    # ısı akışı
    for x in (120, 300, 480):
        ctx.arrow(x, y_cov - 22, x, y_cov - 64, "q", "dim", 9)
    ctx.text(330, y_cov - 50, f"q = {ctx.val('q')}", "q", "l", 9)
    ctx.text(xa + 6, 30, f"θ_i = {ctx.val('Ti')}", None, "l", 9)
    ctx.text(xa + 6, 52, f"θ_F,m = {ctx.val('tF')} (≤ {_f(ctx, r['tFm'])} °C)", "tF", "l", 9.5, "ink", True)
    yb = y_sl + hsl
    ctx.arrow(200, yb + 6, 200, yb + 40, "qu", "dim", 9)
    ctx.text(210, yb + 30, f"q_u = {ctx.val('qu')} · θ_u = {ctx.val('tu')}", "qu", "l", 8.5)

    # devre planı
    py0, py1 = 410, 600
    mx = 60
    ctx.rect(mx - 14, py0, 28, py1 - py0, "nc", "ink", "fill")
    ctx.text(mx, py0 - 12, _tr(ctx, "kollektör", "manifold"), "nc", "c", 8)
    nc = max(1, int(r["nc"]))
    nd = min(nc, 4)
    band = (py1 - py0 - 10) / nd
    for i in range(nd):
        top = py0 + 5 + i * band
        bot = top + band - 8
        xL, xR = mx + 40, 540
        nloops = 5
        pts = [(mx + 14, top + 4), (xL, top + 4)]
        for j in range(nloops):
            xx = xL + (xR - xL) * (j + 0.5) / nloops
            pts += [(xx, top + 4), (xx, bot)] if j % 2 == 0 else [(xx, bot), (xx, top + 4)]
        pts += [(xR, pts[-1][1]), (xR, bot + 2) if nloops % 2 == 0 else (xR, top + 4)]
        ctx.poly(pts, "Lc", "line")
        ctx.poly([(xR, pts[-1][1]), (xR + 8, pts[-1][1]), (xR + 8, top - 2), (mx + 14, top - 2)], "Lc", "faint")
    if nc > nd:
        ctx.text(300, py1 + 12, f"… {nc} {_tr(ctx, 'devre', 'circuits')}", "nc", "c", 8)
    ctx.text(mx + 24, py0 - 12, f"n_d = {ctx.val('nc')} · L_d = {ctx.val('Lc')}", "Lc", "l", 9)

    # sağ: q – Δθ_H
    gx0, gy0, gx1, gy1 = 650, 330, 965, 90
    KH = r["KH"]
    xm = max(r["dH"], r["qG"] / KH) * 1.35
    ym = max(r["q"], r["qG"]) * 1.3
    X = linmap(0, xm, gx0, gx1)
    Y = linmap(0, ym, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, xm, 5), nice(0, ym, 5), "Δθ_H (K)", "q (W/m²)", 3, 3)
    ctx.line(X(0), Y(0), X(xm), Y(KH * xm), "dH", "ink")
    ctx.text(X(xm * 0.62), Y(KH * xm * 0.62) - 14, f"K_H = {ctx.val('KH')}", "dH", "r", 8.5)
    ctx.line(gx0, Y(r["qG"]), gx1, Y(r["qG"]), "qG", "ink", DASH)
    ctx.text(gx1 - 4, Y(r["qG"]) - 10, f"q_G = {ctx.val('qG')}", "qG", "r", 8.5)
    ctx.line(X(r["dH"]), gy0, X(r["dH"]), Y(r["q"]), "dH", "dim", DOT)
    ctx.line(gx0, Y(r["q"]), X(r["dH"]), Y(r["q"]), "q", "dim", DOT)
    ctx.circle(X(r["dH"]), Y(r["q"]), 5.5, "q", "ink", "ink")
    ctx.text(X(r["dH"]) + 6, gy0 - 12, f"Δθ_H = {ctx.val('dH')}", "dH", "l", 8.5)
    yy = 390
    ctx.text(gx0, yy, f"θ_V = {ctx.val('tV')}", "tV", "l", 10, "ink", True)
    ctx.text(gx0 + 160, yy, f"θ_R = {ctx.val('tR')}", "tR", "l", 10, "ink", True)
    ctx.text(gx0, yy + 24, f"σ = {ctx.val('sig')} · ṁ = {ctx.val('m')}", None, "l", 8.8)
    ctx.text(gx0, yy + 46, f"Φ_top = {ctx.val('Qt')} · L = {ctx.val('L')}", None, "l", 8.8)
    ctx.text(gx0, yy + 68, f"w = {ctx.val('vel')} · R_u = {ctx.val('Ru')}", None, "l", 8.8)
    ctx.text(gx0, yy + 96, "θ_R = θ_i + σ / (e^(σ/Δθ_H) − 1)", None, "l", 8.3)
    # kollektörde gidiş / dönüş
    ctx.arrow(mx - 44, py0 + 20, mx - 14, py0 + 20, "tV", "ink", 8)
    ctx.arrow(mx - 14, py1 - 20, mx - 44, py1 - 20, "tR", "ink", 8)

    P = {"R": (xa + 200, y_cov + 5, xa + 230, y_cov - 26), "su": (xb - 60, y_scr + hs * 0.3, xb - 30, y_scr - 30),
         "T": ((xs[0] + xs[1]) / 2 + 40 if len(xs) > 1 else xa + 100, yc,
               (xs[0] + xs[1]) / 2 + 70 if len(xs) > 1 else xa + 130, yc - 50),
         "D": (xs[0] if xs else xa + 50, yc, (xs[0] if xs else xa + 50) - 20, yc + 50),
         "dins": (xb - 120, y_ins + hi / 2, xb - 150, y_ins + hi + 40), "tF": (xa + 250, y_cov, xa + 270, 70),
         "q": (X(r["dH"]), Y(r["q"]), X(r["dH"]) - 30, Y(r["q"]) - 40), "qu": (200, yb + 24, 170, yb + 50),
         "tV": (mx - 30, py0 + 20, mx - 46, py0 - 14), "tR": (mx - 30, py1 - 20, mx - 46, py1 + 10),
         "dH": (X(xm * 0.4), Y(KH * xm * 0.4), X(xm * 0.4) - 30, Y(KH * xm * 0.4) - 30),
         "qG": (gx0 + 40, Y(r["qG"]), gx0 + 20, Y(r["qG"]) - 26), "nc": (mx, (py0 + py1) / 2, mx - 30, (py0 + py1) / 2),
         "Lc": (300, py0 + 5 + band / 2, 330, py0 - 20)}
    for k, pt in P.items():
        ctx.part(k, *pt)


# ================================================================ sirkülasyon pompası
def pump(ctx):
    r = ctx.r
    yS, yR = 130, 470
    # kazan
    bx0, bx1, by0, by1 = 60, 150, 250, 420
    ctx.rect(bx0, by0, bx1 - bx0, by1 - by0, None, "ink", "fill")
    ctx.text((bx0 + bx1) / 2, (by0 + by1) / 2, _tr(ctx, "kazan", "boiler"), None, "c", 9, "ink", True)
    ctx.text((bx0 + bx1) / 2, (by0 + by1) / 2 + 20, f"Δp_K = {ctx.val('dpb')}", None, "c", 8)
    # gidiş ve dönüş hatları
    xr0, xr1 = 260, 480
    ctx.poly([(120, by0), (120, yS), (xr1 + 30, yS)], "L", "ink")
    ctx.poly([(xr1 + 30, yR), (90, yR), (90, by1)], "L", "ink")
    for xr in (xr0, xr0 + 110, xr1):
        ctx.line(xr, yS, xr, 230, "L", "line")
        ctx.rect(xr - 32, 230, 64, 110, None, "line", "fill")
        for k in range(6):
            ctx.line(xr - 26 + 10 * k, 238, xr - 26 + 10 * k, 332, None, "faint")
        ctx.line(xr + 24, 340, xr + 24, yR, "L", "line")
        ctx.poly([(xr - 6, 214), (xr, 220), (xr - 6, 226)], None, "line", True, fill="fill")
    ctx.line(xr1 + 30, yS, xr1 + 30, yR, "L", "line", DASH)
    ctx.text(xr1 + 36, (yS + yR) / 2, _tr(ctx, "en uzun devre", "longest circuit"), "L", "l", 8.5)
    ctx.text(xr1 + 36, (yS + yR) / 2 + 18, f"L = {ctx.val('L')}", "L", "l", 8.5)
    ctx.arrow(170, yS - 14, 240, yS - 14, "w", "dim", 9)
    ctx.text(250, yS - 14, f"w = {ctx.val('w')}", "w", "l", 8.5)
    ctx.text(330, yS - 14, f"DN {_f(ctx, r['DN'])} · d_i = {ctx.val('di')}", "DN", "l", 8.5)
    ctx.text(330, yS - 34, f"V̇ = {ctx.val('Vh')} · ΔT = {ctx.val('dT')}", "Vh", "l", 8.5)
    ctx.text(300, yR + 22, f"Δp = {ctx.val('dp')} → H = {ctx.val('H')}", "dp", "l", 9)
    # pompa (dönüşte)
    px = 200
    ctx.circle(px, yR, 18, "pump", "ink", "bg")
    ctx.poly([(px + 12, yR), (px - 8, yR - 10), (px - 8, yR + 10)], "pump", "line", True, fill="fill")
    ctx.text(px, yR + 34, ctx.val("pump"), "pump", "c", 8.5)
    # emniyet ventili
    ctx.line(bx1 - 20, by0, bx1 - 20, by0 - 30, "psv", "line")
    ctx.poly([(bx1 - 30, by0 - 30), (bx1 - 10, by0 - 30), (bx1 - 20, by0 - 46)], "psv", "line", True, fill="fill")
    ctx.text(bx1 - 4, by0 - 40, f"p_SV = {ctx.val('psv')}", "psv", "l", 8.5)
    # genleşme tankı
    tx, ty = 60, 535
    ctx.line(90, yR, 90, ty - 30, None, "line")
    ctx.line(90, ty - 30, tx + 40, ty - 30, None, "line")
    path = QPainterPath()
    path.addRoundedRect(QRectF(tx + 20, ty - 30, 80, 70), 26, 26)
    ctx.path(path, "Vstd", "fill", "ink")
    ctx.line(tx + 24, ty + 4, tx + 96, ty + 4, "Vstd", "dim", DASH)
    ctx.text(tx + 110, ty - 10, f"V_n = {ctx.val('Vn')} → {ctx.val('Vstd')}", "Vstd", "l", 9)
    ctx.text(tx + 110, ty + 12, f"p_0 = {ctx.val('p0')} · p_e = {ctx.val('pe')}", "p0", "l", 8.5)
    ctx.dim(30, yS, 30, ty, f"H_st = {ctx.val('Hst')}", "p0", side=1)

    # sağ: H – V̇
    p = r["pdata"]
    gx0, gy0, gx1, gy1 = 640, 420, 965, 90
    xm = p[2] * 1.05
    ym = max(p[1], r["H"]) * 1.15
    X = linmap(0, xm, gx0, gx1)
    Y = linmap(0, ym, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, xm, 5), nice(0, ym, 5), "V̇ (m³/h)", "H (m)", 3, 3)
    pts = [(X(q), Y(HV.pump_head(p, q))) for q in [p[2] * k / 60 for k in range(61)]]
    ctx.poly(pts, "pump", "ink")
    ctx.text(X(p[2] * 0.15), Y(p[1]) - 12, ctx.val("pump"), "pump", "l", 8.5)
    k = r["H"] / r["Vh"] ** 2
    qs = [xm * j / 60 for j in range(61)]
    ctx.poly([(X(q), Y(k * q * q)) for q in qs if k * q * q <= ym], "H", "dim")
    ctx.text(X(xm * 0.86), Y(min(k * (xm * 0.86) ** 2, ym * 0.95)) + 4, _tr(ctx, "tesisat", "system"), "H", "r", 8.5)
    ctx.circle(X(r["Vh"]), Y(r["H"]), 4.5, "Vh", "ink", "bg")
    ctx.line(X(r["Vh"]), gy0, X(r["Vh"]), Y(r["H"]), "Vh", "faint", DOT)
    ctx.circle(X(r["Qop"]), Y(r["Hop"]), 5.5, "Qop", "ink", "ink")
    ctx.line(X(r["Qop"]), gy0, X(r["Qop"]), Y(r["Hop"]), "Qop", "dim", DASH)
    ctx.line(gx0, Y(r["Hop"]), X(r["Qop"]), Y(r["Hop"]), "Hop", "dim", DASH)
    ctx.text(X(r["Qop"]) + 8, Y(r["Hop"]) - 12, f"{ctx.val('Qop')} · {ctx.val('Hop')}", "Qop", "l", 8.5)
    ctx.text(gx0, 470, f"P_1 = {ctx.val('P1')} · η_p = {ctx.val('eta')}", "P1", "l", 9.5)
    ctx.text(gx0, 494, f"Δp_s = {ctx.val('dpf')} · Δp_y = {ctx.val('dpl')} · Δp_c = {ctx.val('dpc')}", "dp", "l", 8.5)
    ctx.text(gx0, 516, f"R = {ctx.val('R')} · Re = {ctx.val('Re')}", None, "l", 8.5)

    P = {"L": (xr1 + 30, (yS + yR) / 2 - 40, xr1 + 70, (yS + yR) / 2 - 70), "DN": (380, yS - 14, 410, yS + 30),
         "w": (205, yS - 14, 205, yS - 44), "Vh": (X(r["Vh"]), Y(r["H"]), X(r["Vh"]) - 30, Y(r["H"]) + 50),
         "H": (X(xm * 0.6), Y(min(k * (xm * 0.6) ** 2, ym)), X(xm * 0.6) + 30, Y(min(k * (xm * 0.6) ** 2, ym)) + 30),
         "dp": (310, yR + 22, 330, yR + 56), "pump": (px, yR, px - 30, yR - 40),
         "Qop": (X(r["Qop"]), Y(r["Hop"]), X(r["Qop"]) + 30, Y(r["Hop"]) - 40),
         "Hop": (gx0 + 30, Y(r["Hop"]), gx0 + 10, Y(r["Hop"]) - 30), "P1": (gx0 + 2, 470, gx0 - 24, 450),
         "Vstd": (tx + 60, ty + 20, tx + 30, ty + 70), "p0": (tx + 114, ty + 12, tx + 200, ty + 50),
         "psv": (bx1 - 20, by0 - 38, bx1 + 10, by0 - 70)}
    for kk, pt in P.items():
        ctx.part(kk, *pt)


# ================================================================ ısı pompası
def heat_pump(ctx):
    v, r = ctx.v, ctx.r
    air = round(v["mode"]) == 1
    # çevrim şeması
    ex0, ex1, cx0, cx1, ya, yb = 90, 120, 360, 390, 130, 330
    ctx.rect(ex0, ya, ex1 - ex0, yb - ya, None, "ink", "fill")
    ctx.rect(cx0, ya, cx1 - cx0, yb - ya, "Tsd", "ink", "fill")
    for k in range(8):
        y = ya + 14 + k * 24
        ctx.poly([(ex0 + 4, y), (ex1 - 4, y + 12)], None, "faint")
        ctx.poly([(cx0 + 4, y), (cx1 - 4, y + 12)], "Tsd" if ctx.on("Tsd") else None, "faint")
    ctx.text((ex0 + ex1) / 2, yb + 18, _tr(ctx, "buharlaştırıcı", "evaporator"), None, "c", 8.5)
    ctx.text((cx0 + cx1) / 2, yb + 18, _tr(ctx, "yoğuşturucu", "condenser"), "Tsd", "c", 8.5)
    # kompresör
    kx, ky = 240, 92
    ctx.circle(kx, ky, 26, "copd", "ink", "bg")
    ctx.poly([(kx - 18, ky + 10), (kx + 18, ky + 4), (kx + 18, ky - 4), (kx - 18, ky - 10)], "copd", "line", True,
             fill="fill")
    ctx.text(kx, ky - 40, _tr(ctx, "kompresör", "compressor"), None, "c", 8.5)
    ctx.poly([((ex0 + ex1) / 2, ya), ((ex0 + ex1) / 2, ky), (kx - 26, ky)], None, "line")
    ctx.arrow(kx + 26, ky, (cx0 + cx1) / 2 - 4, ky, None, "line", 9)
    ctx.line((cx0 + cx1) / 2, ky, (cx0 + cx1) / 2, ya, None, "line")
    # genleşme vanası
    vy = 372
    ctx.poly([((cx0 + cx1) / 2, yb), ((cx0 + cx1) / 2, vy), (kx + 12, vy)], None, "line")
    ctx.poly([(kx - 12, vy - 9), (kx + 12, vy + 9), (kx + 12, vy - 9), (kx - 12, vy + 9)], None, "line", True, fill="fill")
    ctx.arrow(kx - 12, vy, (ex0 + ex1) / 2 + 2, vy, None, "line", 9)
    ctx.line((ex0 + ex1) / 2, vy, (ex0 + ex1) / 2, yb, None, "line")
    ctx.text(kx, vy + 22, _tr(ctx, "genleşme vanası", "expansion valve"), None, "c", 8.5)
    # kaynak ve ısıtma suyu
    if air:
        for k in range(3):
            ctx.arrow(20, ya + 40 + 60 * k, ex0 - 6, ya + 40 + 60 * k, None, "dim", 9)
        ctx.text(20, ya - 16, _tr(ctx, f"dış hava T_t = {_f(ctx, r['Td'])} °C", f"outdoor T_d = {_f(ctx, r['Td'])} °C"),
                 None, "l", 8.5)
    else:
        ctx.poly([(ex0 - 4, ya + 30), (40, ya + 30), (40, yb + 60)], None, "line")
        ctx.poly([(ex0 - 4, yb - 30), (60, yb - 30), (60, yb + 60)], None, "line")
        ctx.text(20, ya - 16, f"{_tr(ctx, 'salamura', 'brine')} T_k = {ctx.val('Ts')}", None, "l", 8.5)
    ctx.arrow(cx1 + 4, ya + 30, 470, ya + 30, "Tsd", "ink", 9)
    ctx.arrow(470, yb - 30, cx1 + 4, yb - 30, "Tsd", "ink", 9)
    ctx.text(476, ya + 30, f"{ctx.val('Tsd')}", "Tsd", "l", 8.5)
    ctx.text(476, ya + 48, _tr(ctx, "ısıtma suyu", "heating water"), "Tsd", "l", 8)
    ctx.text(240, 200, f"COP_t = {ctx.val('copd')}", "copd", "c", 10.5, "ink", True)
    ctx.text(240, 224, f"COP_C = {ctx.val('copc')}", "copd", "c", 8.5)
    ctx.text(240, 250, f"COP_A = {ctx.val('copr')}", "copr", "c", 9)
    ctx.text(240, 274, f"EER = {ctx.val('eer')} · Q_s = {ctx.val('Qc')}", "eer", "c", 8.5)

    # yıllık enerji ve gider
    by = 440
    ctx.text(40, by - 18, _tr(ctx, "Yıllık", "Annual"), None, "l", 9.5, "ink", True)
    rows = [("E", _tr(ctx, "ısı", "heat"), r["E"], "kWh"), ("Wel", _tr(ctx, "elektrik", "electricity"), r["Wel"], "kWh"),
            ("Chp", _tr(ctx, "ısı pompası", "heat pump"), r["Chp"], "TL"), ("Cgas", _tr(ctx, "doğalgaz kazanı", "gas boiler"),
                                                                             r["Cgas"], "TL")]
    for i, (key, lab, val, u) in enumerate(rows):
        y = by + 10 + i * 30 + (10 if i >= 2 else 0)
        ref = max(r["E"], r["Wel"]) if i < 2 else max(r["Chp"], r["Cgas"], 1e-9)
        w = 240 * val / ref
        ctx.text(40, y, lab, key, "l", 8.8)
        ctx.rect(150, y - 8, max(w, 1.5), 16, key, "line", "fill" if i % 2 == 0 else "bg2")
        ctx.text(150 + max(w, 1.5) + 6, y, f"{_f(ctx, val)} {u}", key, "l", 8.5)
    ctx.text(40, by + 150, f"SCOP = {ctx.val('scop')} · {_tr(ctx, 'tasarruf', 'saving')} {ctx.val('save')} · "
             f"t_g = {ctx.val('pb')}", "scop", "l", 9.5, "ink", True)

    # sağ üst: yük ve kapasite – dış sıcaklık
    Td = r["Td"]
    gx0, gy0, gx1, gy1 = 600, 290, 965, 70
    X = linmap(Td - 2, 18, gx0, gx1)
    caps = [HV.hp_point(v, t, 0)[1] for t in (Td - 2, 18)]
    ym = max(v["Qd"] * 1.05, max(caps)) * 1.15
    Y = linmap(0, ym, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(Td - 2, 18, 6), nice(0, ym, 5), _tr(ctx, "dış sıcaklık T (°C)",
                                                                                     "outdoor temperature T (°C)"), "Φ (kW)", 3, 3)
    ctx.line(X(Td), Y(v["Qd"]), X(16), Y(0), "Qd", "ink")
    ctx.text(X(Td) + 6, Y(v["Qd"]) - 10, f"Φ_HL = {ctx.val('Qd')}", "Qd", "l", 8.5)
    ts = [Td - 2 + (20 - Td) * j / 40 for j in range(41)]
    ctx.poly([(X(t), Y(HV.hp_point(v, t, 0)[1])) for t in ts], "Qr", "ink")
    ctx.text(X(14), Y(HV.hp_point(v, 14, 0)[1]) - 12, f"Q_IP (7 °C) = {ctx.val('Qr')}", "Qr", "r", 8.5)
    Tb = r["Tbn"]
    if Tb > Td:
        load_b = v["Qd"] * (16 - Tb) / (16 - Td)
        ctx.line(X(Tb), gy0, X(Tb), Y(load_b), "Tb", "dim", DASH)
        ctx.circle(X(Tb), Y(load_b), 5.5, "Tb", "ink", "ink")
        ctx.text(X(Tb) + 6, gy0 - 12, f"T_iv = {ctx.val('Tb')}", "Tb", "l", 8.5)
        tb_pt = (X(Tb), Y(load_b))
    else:
        ctx.text(gx0 + 8, gy0 - 12, ctx.val("Tb"), "Tb", "l", 8.3)
        tb_pt = (gx0 + 30, gy0 - 12)

    # sağ alt: COP – dış sıcaklık ve bin saatleri
    hy0, hy1 = 560, 370
    bins = HV.BINS[round(v["clim"])]
    hmax = max(h for _t, h in bins)
    cops = [(t, HV.hp_point(v, t, (16 - t) / (16 - Td))[0]) for t, _h in bins]
    cm = max(c for _t, c in cops) * 1.15
    Yc = linmap(0, cm, hy0, hy1)
    chart(ctx, gx0, hy0, gx1, hy1, X, Yc, nice(Td - 2, 18, 6), nice(0, cm, 4), "T_j (°C)",
          _tr(ctx, "COP (çubuk: bin saatleri)", "COP (bars: bin hours)"), 3, 3)
    for t, h in bins:
        hh = (hy0 - hy1) * 0.8 * h / hmax
        ctx.rect(X(t) - 4, hy0 - hh, 8, hh, None, "faint", "bg2")
    ctx.poly([(X(t), Yc(c)) for t, c in cops], "scop", "ink")
    ctx.line(gx0, Yc(r["scop"]), gx1, Yc(r["scop"]), "scop", "dim", DASH)
    ctx.text(gx1 - 4, Yc(r["scop"]) - 10, f"SCOP = {ctx.val('scop')}", "scop", "r", 8.5)

    P = {"Tsd": (cx1, ya + 30, cx1 + 40, ya - 10), "copd": (kx, ky, kx + 50, ky - 40), "copr": (200, 250, 170, 230),
         "Qd": (X((Td + 16) / 2), Y(v["Qd"] / 2), X((Td + 16) / 2) - 30, Y(v["Qd"] / 2) + 40),
         "Qr": (X(10), Y(HV.hp_point(v, 10, 0)[1]), X(10) + 20, Y(HV.hp_point(v, 10, 0)[1]) - 40),
         "Tb": (*tb_pt, tb_pt[0] - 30, tb_pt[1] - 40),
         "scop": (X(bins[len(bins) // 2][0]), Yc(cops[len(cops) // 2][1]), X(bins[len(bins) // 2][0]) - 20, hy1 - 6),
         "E": (152, by + 10, 140, by - 20), "Wel": (152, by + 40, 120, by + 60), "Chp": (152, by + 80, 120, by + 100),
         "Cgas": (152, by + 110, 120, by + 136), "eer": (180, 274, 150, 300)}
    for k, pt in P.items():
        ctx.part(k, *pt)


# ================================================================ güneşli su ısıtıcı
def solar(ctx):
    v, r = ctx.v, ctx.r
    tilt = v["tilt"]
    # çatı ve kolektör
    bx, by = 70, 300
    L = 230
    a = math.radians(tilt)
    tx, ty = bx + L * math.cos(a), by - L * math.sin(a)
    nx, ny = -math.sin(a) * 14, -math.cos(a) * 14
    ctx.line(20, by, 360, by, None, "line")
    ctx.poly([(bx, by), (tx, ty), (tx + nx, ty + ny), (bx + nx, by + ny)], "A", "ink", True, fill="fill")
    npan = max(1, int(r["npan"]))
    for k in range(1, min(npan, 12)):
        f = k / min(npan, 12)
        ctx.line(bx + (tx - bx) * f, by + (ty - by) * f, bx + (tx - bx) * f + nx, by + (ty - by) * f + ny, "npan", "line")
    ctx.line(tx, ty, tx, by, None, "faint")
    # eğim açısı
    path = QPainterPath()
    path.arcMoveTo(QRectF(bx - 60, by - 60, 120, 120), 0)
    path.arcTo(QRectF(bx - 60, by - 60, 120, 120), 0, tilt)
    ctx.path(path, "tilt", None, "dim")
    ctx.text(bx + 70, by - 20, f"β = {ctx.val('tilt')}", "tilt", "l", 9)
    ab = math.radians(r["bopt"])
    ctx.line(bx, by, bx + 150 * math.cos(ab), by - 150 * math.sin(ab), "bopt", "dim", DOT)
    ctx.text(bx + 156 * math.cos(ab), by - 156 * math.sin(ab) - 8, f"β_opt = {ctx.val('bopt')}", "bopt", "l", 8.3)
    ctx.text((bx + tx) / 2 - 20, (by + ty) / 2 - 30, f"{_f(ctx, npan)} × {ctx.val('Ap')} = {ctx.val('A')}", "A", "r", 8.8)
    # güneş
    sx, sy = 40, 60
    ctx.circle(sx, sy, 14, None, "ink", "bg")
    for k in range(8):
        aa = k * math.pi / 4
        ctx.line(sx + 18 * math.cos(aa), sy + 18 * math.sin(aa), sx + 25 * math.cos(aa), sy + 25 * math.sin(aa), None, "dim")
    ctx.arrow(sx + 26, sy + 20, bx + 0.8 * (tx - bx) + nx * 1.6, by + 0.8 * (ty - by) + ny * 1.6, None, "dim", 9)
    # depo
    dx0, dx1, dy0, dy1 = 400, 480, 250, 520
    path = QPainterPath()
    path.addRoundedRect(QRectF(dx0, dy0, dx1 - dx0, dy1 - dy0), 30, 30)
    ctx.path(path, "Vs", "fill", "ink")
    for k in range(5):                                           # güneş serpantini (alt)
        y = dy1 - 40 - 12 * k
        ctx.poly([(dx0 + 12, y), (dx1 - 12, y - 6)], "Vs" if ctx.on("Vs") else None, "line")
    ctx.rect(dx0 + 22, dy0 + 40, 36, 10, None, "line", "bg2")    # yardımcı ısıtıcı
    ctx.text(dx1 + 6, dy0 + 45, _tr(ctx, "yardımcı ısıtıcı", "auxiliary"), None, "l", 8)
    ctx.text((dx0 + dx1) / 2, dy0 - 14, f"V_d = {ctx.val('Vs')}", "Vs", "c", 9, "ink", True)
    # kolektör devresi
    ctx.poly([(tx + nx / 2, ty + ny / 2), (tx + 20, ty - 20), (370, ty - 20), (370, dy1 - 90), (dx0 + 12, dy1 - 90)], None,
             "line")
    ctx.poly([(bx + nx / 2, by + ny / 2), (bx - 10, by + 20), (bx - 10, 560), (370, 560), (370, dy1 - 40),
              (dx0 + 12, dy1 - 40)], None, "line", style=DASH)
    ctx.circle(250, 560, 10, None, "line", "bg")
    ctx.text(250, 580, _tr(ctx, "güneş devresi pompası", "solar pump"), None, "c", 8)
    # soğuk / sıcak su
    ctx.arrow(560, dy1 - 20, dx1, dy1 - 20, "Tcw", "ink", 9)
    ctx.text(566, dy1 - 20, f"T_ş = {ctx.val('Tcw')}", "Tcw", "l", 8.5)
    ctx.arrow(dx1, dy0 + 16, 560, dy0 + 16, "Tw", "ink", 9)
    ctx.text(566, dy0 + 16, f"T_sc = {ctx.val('Tw')}", "Tw", "l", 8.5)
    ctx.text(566, dy0 + 36, f"{ctx.val('Vd')}", "Tw", "l", 8.3)

    # sağ üst: verim eğrisi
    e0, a1, a2 = r["coef"]
    gx0, gy0, gx1, gy1 = 680, 250, 965, 70
    xm = 0.12
    X = linmap(0, xm, gx0, gx1)
    Y = linmap(0, 1.0, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(0, xm, 4), nice(0, 1, 5), "ΔT / G (m²K/W)", "η", 3, 2)
    pts = []
    for k in range(61):
        x = xm * k / 60
        e = e0 - a1 * x - a2 * 800 * x * x
        if e < 0:
            break
        pts.append((X(x), Y(e)))
    ctx.poly(pts, "etad", "ink")
    xd = r["xd"] / 800
    ctx.circle(X(xd), Y(r["etad"] / 100), 5.5, "etad", "ink", "ink")
    ctx.text(X(xd) + 8, Y(r["etad"] / 100) - 12, f"η = {ctx.val('etad')}", "etad", "l", 8.5)
    ctx.text(gx0 + 6, gy1 + 14, f"η_0 = {_f(ctx, e0, 3)} · a_1 = {_f(ctx, a1, 3)} · a_2 = {_f(ctx, a2, 3)}", None, "l", 8)

    # sağ alt: aylık yük ve güneş katkısı
    ms = r["months"]
    hx0, hy0, hx1, hy1 = 640, 520, 965, 330
    qm = max(m[0] for m in ms) * 1.15
    Yq = linmap(0, qm, hy0, hy1)
    w = (hx1 - hx0) / 12
    chart(ctx, hx0, hy0, hx1, hy1, lambda t: hx0 + w * (t - 0.5), Yq, [], nice(0, qm, 4), "",
          _tr(ctx, "kWh / ay", "kWh / month"), 3, 3)
    mn = ("O", "Ş", "M", "N", "M", "H", "T", "A", "E", "E", "K", "A") if ctx.is_tr else \
        ("J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D")
    for i, (Lm, Qs, _Ht, _Ta, fm) in enumerate(ms):
        x = hx0 + w * i + 4
        ctx.rect(x, Yq(Lm), w - 8, hy0 - Yq(Lm), "Qyr", "line", None)
        ctx.rect(x + 3, Yq(Qs), w - 14, hy0 - Yq(Qs), "Qsol", "line", "fill")
        ctx.text(x + (w - 8) / 2, hy0 + 12, mn[i], None, "c", 8)
        key = "fmin" if fm * 100 == r["fmin"] else ("fmax" if fm * 100 == r["fmax"] else None)
        ctx.text(x + (w - 8) / 2, Yq(Lm) - 9, f"{fm * 100:.0f}", key, "c", 7.6)
    ctx.text(hx0, 556, f"f = {ctx.val('f')} · Q_güneş = {ctx.val('Qsol')} / Q_yıl = {ctx.val('Qyr')}" if ctx.is_tr else
             f"f = {ctx.val('f')} · Q_solar = {ctx.val('Qsol')} / Q_year = {ctx.val('Qyr')}", "f", "l", 9.5, "ink", True)
    ctx.text(hx0, 580, f"H_T = {ctx.val('Ht')} (+{ctx.val('gain')}) · {ctx.val('city')}", None, "l", 8.5)
    imin = min(range(12), key=lambda i: ms[i][4])
    imax = max(range(12), key=lambda i: ms[i][4])

    P = {"tilt": (bx + 60 * math.cos(a / 2), by - 60 * math.sin(a / 2), bx + 130, by + 30),
         "A": ((bx + tx) / 2, (by + ty) / 2, (bx + tx) / 2 - 60, (by + ty) / 2 - 60),
         "npan": (bx + (tx - bx) * 0.8, by + (ty - by) * 0.8, bx + (tx - bx) * 0.8 + 30, by + (ty - by) * 0.8 - 30),
         "bopt": (bx + 120 * math.cos(ab), by - 120 * math.sin(ab), bx + 150 * math.cos(ab) + 40, by - 150 * math.sin(ab) - 40),
         "Vs": (dx0 + 40, dy0 + 150, dx0 - 30, dy0 + 120), "Tw": (530, dy0 + 16, 540, dy0 - 16),
         "Tcw": (530, dy1 - 20, 540, dy1 + 14), "etad": (X(xd), Y(r["etad"] / 100), X(xd) - 20, Y(r["etad"] / 100) + 40),
         "f": (hx0 + 2, 548, hx0 - 26, 530),
         "Qyr": (hx0 + 4, Yq(ms[0][0]) + 30, hx0 - 34, Yq(ms[0][0]) + 70),
         "Qsol": (hx0 + w * 6.5, Yq(ms[6][1]) + 10, hx0 + w * 6.5 + 10, hy1 - 20),
         "fmin": (hx0 + w * (imin + 0.5), Yq(ms[imin][0]) - 9, hx0 + w * (imin + 0.5) + 14, Yq(ms[imin][0]) - 34),
         "fmax": (hx0 + w * (imax + 0.5), Yq(ms[imax][0]) - 9, hx0 + w * (imax + 0.5) - 14, Yq(ms[imax][0]) - 34)}
    for k, pt in P.items():
        ctx.part(k, *pt)


HVAC_DIAGRAMS = {
    "heat_load": (heat_load, ["Aw", "Ag", "Ar", "Afl", "Ti", "DT", "Pw", "Pg", "Pr", "Pf", "Ptb", "PV", "PHL", "qA", "Qstd"]),
    "cooling_load": (cooling, ["Aw", "Ag", "Qsun", "Qgc", "Qw", "Qr", "Qps", "Qpl", "Ql", "Qe", "Qfs", "Qfl", "Q", "SHR",
                               "std"]),
    "panel_radiator": (radiator, ["Lstd", "N", "Tf", "Tr", "Ti", "m", "dT", "f", "q", "Qact"]),
    "floor_heating": (floor_heating, ["R", "su", "T", "D", "dins", "tF", "q", "qu", "dH", "qG", "tV", "tR", "nc", "Lc"]),
    "circ_pump": (pump, ["L", "DN", "w", "Vh", "dp", "H", "pump", "Qop", "Hop", "P1", "Vstd", "p0", "psv"]),
    "heat_pump": (heat_pump, ["Tsd", "copd", "copr", "eer", "Qd", "Qr", "Tb", "scop", "E", "Wel", "Chp", "Cgas"]),
    "solar_thermal": (solar, ["tilt", "bopt", "A", "npan", "Vs", "Tw", "Tcw", "etad", "Qyr", "Qsol", "f", "fmin", "fmax"]),
}
