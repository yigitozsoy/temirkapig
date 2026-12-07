"""Kimya ve yanma çizimleri: yanma denklemi + kütle dengesi + baca gazı bileşimi + λ'ya göre kuru CO₂ / O₂ (analizör
eğrisi); adyabatik alev sıcaklığı – λ eğrisi (denge ve tam yanma) + denge bileşimi (logaritmik); kazan enerji dengesi
+ verim – baca gazı sıcaklığı eğrisi (çiğ noktasında yoğuşma sıçraması).

Kurallar diagrams.py'deki gibi: 1000 × 620 mantıksal alan, ctx.part ile numaralı parçalar."""
import math

from PyQt6.QtCore import Qt

from .calc import combustion as C
from .calc import thermochem as tc
from .calc.base import CalcError, fmt
from .diagrams_elem import chart, linmap, logmap, nice

DASH = Qt.PenStyle.DashLine


def _tr(ctx, a, b):
    return a if ctx.is_tr else b


def _f(ctx, x, d=4):
    return fmt(x, ctx.is_tr, d)


def _title(ctx, x, y, s, align="l"):
    ctx.text(x, y, s, None, align, 10, "ink", True)


def _eqlines(s):
    """Denklemi → işaretinden ikiye böler."""
    if "→" in s:
        a, b = s.split("→", 1)
        return a.strip() + " →", b.strip()
    return s, ""


# ================================================================ yanma denklemi
def combustion(ctx):
    v, r = ctx.v, ctx.r
    fu, B = r["_fuel"], r["_B"]
    eq = r["eq"][0 if ctx.is_tr else 1]
    l1, l2 = _eqlines(eq)
    _title(ctx, 40, 34, _tr(ctx, "Yanma denklemi", "Combustion equation")
           + (_tr(ctx, "  (1 kmol yakıt)", "  (1 kmol fuel)") if fu.mix else _tr(ctx, "  (100 kg yakıt)", "  (100 kg fuel)")))
    ctx.text(40, 62, l1, "eq", "l", 10.5, "ink")
    ctx.text(70, 86, l2, "eq", "l", 10.5, "ink")
    ctx.part("eq", 36, 62, 18, 80)

    # kütle dengesi
    bx, by, bw, bh = 220, 150, 150, 90
    ctx.rect(bx, by, bw, bh, None, "ink", "bg2")
    ctx.text(bx + bw / 2, by + bh / 2, _tr(ctx, "yanma", "combustion"), None, "c", 11, "ink", True)
    ctx.arrow(60, by + bh / 2, bx, by + bh / 2, "fuel", "ink")
    ctx.text(60, by + bh / 2 - 16, _tr(ctx, "yakıt 1 kg", "fuel 1 kg"), "fuel", "l", 10, "ink")
    ctx.text(60, by + bh / 2 + 16, fu.name[0 if ctx.is_tr else 1], "fuel", "l", 9)
    ctx.part("fuel", 180, by + bh / 2, 180, by + bh / 2 - 42)
    ctx.arrow(bx + bw / 2, by + bh + 80, bx + bw / 2, by + bh, "AF", "ink")
    ctx.text(bx + bw / 2 + 10, by + bh + 50, f"{_tr(ctx, 'hava', 'air')} {_f(ctx, r['AF'])} kg  (λ = {_f(ctx, r['lam'])})",
             "AF", "l", 10, "ink")
    ctx.part("AF", bx + bw / 2, by + bh + 40, bx + bw / 2 - 40, by + bh + 60)
    ctx.arrow(bx + bw, by + bh / 2, 540, by + bh / 2, "mfg", "ink")
    ctx.text(bx + bw + 12, by + bh / 2 - 16, f"{_tr(ctx, 'baca gazı', 'flue gas')} {_f(ctx, r['mfg'])} kg", "mfg", "l", 10,
             "ink")
    ctx.text(bx + bw + 12, by + bh / 2 + 16, f"{_f(ctx, r['Vfw'])} Nm³", "mfg", "l", 9)
    ctx.part("mfg", 500, by + bh / 2, 520, by + bh / 2 + 36)
    ash = fu.ult.get("A", 0.0)
    if ash > 0:
        ctx.arrow(bx + 25, by + bh, bx + 25, by + bh + 45, None, "dim")
        ctx.text(bx + 15, by + bh + 32, f"{_tr(ctx, 'kül', 'ash')} {_f(ctx, ash, 3)} kg", None, "r", 9)

    # bileşim çubukları (ıslak / kuru)
    x0, x1 = 60, 540
    rows = [(_tr(ctx, "ıslak", "wet"), 395, [("CO2", r["xCO2"], "xCO2"), ("H2O", r["xH2O"], "xH2O"),
                                            ("SO2", r["xSO2"] / 1e4, None), ("O2", r["xO2"], None),
                                            ("N2", r["xN2"], None)]),
            (_tr(ctx, "kuru", "dry"), 470, [("CO2", r["dCO2"], "dCO2"), ("O2", r["dO2"], "dO2"),
                                           ("N2+", 100 - r["dCO2"] - r["dO2"], None)])]
    _title(ctx, x0, 360, _tr(ctx, "Baca gazı bileşimi (hacimce %)", "Flue gas composition (vol %)"))
    for lab, y, segs in rows:
        ctx.text(x0 - 6, y + 14, lab, None, "r", 9)
        X = linmap(0, 100, x0, x1)
        acc = 0.0
        for name, q, key in segs:
            if q <= 0.05:
                continue
            ctx.rect(X(acc), y, X(acc + q) - X(acc), 28, key, "line", "bg2" if name in ("CO2", "H2O") else "fill")
            if X(acc + q) - X(acc) > 34:
                nm = "N₂" if name == "N2+" else tc.pretty(name)
                ctx.text((X(acc) + X(acc + q)) / 2, y + 14, f"{nm} {_f(ctx, q, 3)}", key, "c", 8.5, "ink")
            acc += q
    ctx.part("xCO2", linmap(0, 100, x0, x1)(r["xCO2"] / 2), 395, linmap(0, 100, x0, x1)(r["xCO2"] / 2) + 10, 378)
    ctx.part("xH2O", linmap(0, 100, x0, x1)(r["xCO2"] + r["xH2O"] / 2), 423,
             linmap(0, 100, x0, x1)(r["xCO2"] + r["xH2O"] / 2) + 10, 445)
    ctx.text(x0, 530, f"{_tr(ctx, 'su çiğ noktası', 'water dew point')}  T = {_f(ctx, r['Tdew'], 3)} °C", "Tdew", "l",
             10, "ink")
    ctx.part("Tdew", x0 - 4, 530, x0 - 22, 556)
    ta = r["Tacid"]
    if isinstance(ta, float):
        ctx.text(x0 + 260, 530, f"{_tr(ctx, 'asit çiğ noktası', 'acid dew point')} {_f(ctx, ta, 3)} °C", None, "l", 10)
    ctx.text(x0, 562, f"H_u = {_f(ctx, r['LHV'])} MJ/kg · H_o = {_f(ctx, r['HHV'])} MJ/kg · "
             f"CO₂ {_f(ctx, r['fCO2'], 3)} kg/kWh", None, "l", 9.5)

    # analizör eğrisi: kuru CO₂ ve O₂ – λ
    gx0, gy0, gx1, gy1 = 640, 520, 960, 150
    lmax = max(2.5, r["lam"] * 1.15)
    lams = [1 + (lmax - 1) * i / 60 for i in range(61)]
    co2, o2 = [], []
    for q in lams:
        b = tc.burn(fu, q)
        dry = sum(n for k, n in b.prod.items() if k != "H2O")
        co2.append(100 * b.prod.get("CO2", 0.0) / dry)
        o2.append(100 * b.prod.get("O2", 0.0) / dry)
    top = max(21.0, max(co2) * 1.1)
    X = linmap(1, lmax, gx0, gx1)
    Y = linmap(0, top, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(1, lmax, 5), nice(0, top, 6), "λ", "%", 2, 0)
    _title(ctx, gx0, gy1 - 30, _tr(ctx, "Kuru baca gazı: CO₂ ve O₂", "Dry flue gas: CO₂ and O₂"))
    ctx.poly([(X(a), Y(b)) for a, b in zip(lams, co2)], "dCO2", "ink")
    ctx.poly([(X(a), Y(b)) for a, b in zip(lams, o2)], "dO2", "ink", style=DASH)
    ctx.text(X(lams[50]), Y(co2[50]) - 14, "CO₂", "dCO2", "c", 9.5, "ink")
    ctx.text(X(lams[50]), Y(o2[50]) - 14, "O₂", "dO2", "c", 9.5, "ink")
    lx = X(r["lam"])
    ctx.line(lx, gy0, lx, gy1, "lam", "dim", style=DASH)
    ctx.circle(lx, Y(r["dCO2"]), 4, "dCO2", "ink", "ink")
    ctx.circle(lx, Y(r["dO2"]), 4, "dO2", "ink", "ink")
    ctx.text(lx - 8, Y(r["dCO2"]) - 12, _f(ctx, r["dCO2"], 3), "dCO2", "r", 9)
    ctx.text(lx + 6, Y(r["dO2"]) + 12, _f(ctx, r["dO2"], 3), "dO2", "l", 9)
    ctx.part("lam", lx, gy1 + 10, lx + 24, gy1 + 30)
    ctx.part("dCO2", X(lams[20]), Y(co2[20]), X(lams[20]) + 20, Y(co2[20]) - 30)
    ctx.part("dO2", X(lams[35]), Y(o2[35]), X(lams[35]) + 20, Y(o2[35]) + 30)


# ================================================================ alev sıcaklığı
SPECIES_BAR = (("CO2", None), ("H2O", None), ("N2", None), ("O2", None), ("CO", "xCO"), ("H2", None), ("OH", "xOH"),
               ("NO", "xNO"), ("H", None), ("O", None), ("SO2", None))


def flame_temp(ctx):
    v, r = ctx.v, ctx.r
    curve = r["_curve"]
    gx0, gy0, gx1, gy1 = 90, 520, 560, 100
    lams = [c[0] for c in curve]
    T_all = [c[1] for c in curve] + [c[2] for c in curve]
    lo, hi = min(lams), max(lams)
    tlo, thi = min(T_all), max(T_all)
    pad = (thi - tlo) * 0.08 or 50
    X = linmap(lo, hi, gx0, gx1)
    Y = linmap(tlo - pad, thi + pad, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X, Y, nice(lo, hi, 6), nice(tlo - pad, thi + pad, 6), "λ", "T, °C", 2, 0)
    _title(ctx, gx0, 50, _tr(ctx, "Adyabatik alev sıcaklığı – λ", "Adiabatic flame temperature – λ"))
    ctx.poly([(X(c[0]), Y(c[2])) for c in curve], "Tc", "dim", style=DASH)
    ctx.poly([(X(c[0]), Y(c[1])) for c in curve], "Tad", "ink")
    k = len(curve) * 3 // 4
    ctx.text(X(curve[k][0]) + 6, Y(curve[k][2]) - 14, _tr(ctx, "tam yanma", "complete"), "Tc", "l", 9)
    ctx.text(X(curve[k][0]) - 6, Y(curve[k][1]) + 16, _tr(ctx, "denge", "equilibrium"), "Tad", "r", 9, "ink")
    # balonlar yazının ters yanında (tam yanma sağda yazılı → balon sol üstte; denge solda → balon sağ altta)
    ctx.part("Tc", X(curve[k][0]), Y(curve[k][2]), X(curve[k][0]) - 12, Y(curve[k][2]) - 44)
    ctx.part("Tad", X(curve[k][0]), Y(curve[k][1]), X(curve[k][0]) + 30, Y(curve[k][1]) + 58)
    lam = v["lam"]
    lx = X(lam)
    ctx.line(lx, gy0, lx, gy1, "lam", "dim", style=DASH)
    ctx.part("lam", lx, gy0 - 10, lx + 22, gy0 - 34)
    ya, yc = Y(r["Tad"]), Y(r["Tc"])
    ctx.circle(lx, ya, 4, "Tad", "ink", "ink")
    ctx.circle(lx, yc, 3, "Tc", "dim", None)
    ctx.line(lx + 14, yc, lx + 14, ya, "dT", "ink", w=1.4)
    ctx.text(lx + 20, (ya + yc) / 2, f"ΔT = {_f(ctx, r['dT'], 3)} K", "dT", "l", 9.5, "ink")
    ctx.part("dT", lx + 14, (ya + yc) / 2, lx + 50, (ya + yc) / 2 - 34)
    ctx.text(lx + 8, ya + 16, f"{_f(ctx, r['Tad'])} °C", "Tad", "l", 10, "ink", True)
    pk = max(curve, key=lambda c: c[1])
    ctx.circle(X(pk[0]), Y(pk[1]), 3, "peak", "ink", None)
    ctx.part("peak", X(pk[0]), Y(pk[1]), X(pk[0]) - 30, Y(pk[1]) - 28)

    # denge bileşimi (logaritmik)
    n = r["_n"]
    tot = sum(n.values())
    bx0, bx1, by0 = 700, 960, 110
    Xl = logmap(1e-6, 1.0, bx0, bx1)
    _title(ctx, 620, 50, _tr(ctx, "Denge bileşimi (mol kesri)", "Equilibrium composition (mole fraction)"))
    ticks = [1e-6, 1e-4, 1e-2, 1.0]
    rowh = 34
    rows = [(s, key) for s, key in SPECIES_BAR if s in n or key]          # numaralı türler yakıtta yoksa da satır
    yb = by0 + rowh * len(rows)
    for t in ticks:
        ctx.line(Xl(t), by0 - 6, Xl(t), yb, None, "faint", w=0.5)
        ctx.text(Xl(t), yb + 14, {1e-6: "10⁻⁶", 1e-4: "10⁻⁴", 1e-2: "10⁻²", 1.0: "1"}[t], None, "c", 8.5)
    for i, (s, key) in enumerate(rows):
        y = by0 + rowh * i
        x = n.get(s, 0.0) / tot
        ctx.text(bx0 - 10, y + 12, tc.pretty(s), key, "r", 9.5, "ink")
        if x > 1e-6:
            ctx.rect(bx0, y + 2, Xl(x) - bx0, 20, key, "line", "bg2")
        txt = _tr(ctx, "yok", "none") if x <= 0 else f"{_f(ctx, 1e6 * x, 3)} ppm" if x < 1e-3 else f"%{_f(ctx, 100 * x, 3)}" if ctx.is_tr else \
            f"{_f(ctx, 100 * x, 3)} %"
        xe = max(Xl(max(x, 1e-6)), bx0)
        if xe + 6 > bx1 - 70:       # uzun çubuk: değer çubuğun içinde, sağa yaslı (kenar çizgisi yazıyı kesmesin)
            ctx.text(xe - 6, y + 12, txt, key, "r", 8.5)
        else:
            ctx.text(xe + 6, y + 12, txt, key, "l", 8.5)
        if key:                     # balon tür adının solunda: çizgi adın üstünden geçmesin
            ax = bx0 - 18 - 9 * len(tc.pretty(s))
            ctx.part(key, ax, y + 12, ax - 22, y + 12 - 0.01)
    ctx.text(620, 590, f"P = {_f(ctx, v['P'])} kPa · T_yakıt = {_f(ctx, v['Tf'])} °C · T_hava = {_f(ctx, v['Ta'])} °C"
             if ctx.is_tr else f"P = {_f(ctx, v['P'], 4)} kPa · T_fuel = {_f(ctx, v['Tf'])} °C · T_air = "
                               f"{_f(ctx, v['Ta'])} °C", None, "l", 9)


# ================================================================ kazan verimi
def boiler_eff(ctx):
    v, r = ctx.v, ctx.r
    _title(ctx, 40, 40, _tr(ctx, "Enerji dengesi (alt ısıl değere göre %)", "Energy balance (% of LHV)"))
    x0, x1 = 60, 520
    gain = r["qc"]
    span = 100 + gain
    X = linmap(0, span, x0, x1)
    # giren
    y = 80
    ctx.rect(X(0), y, X(100) - X(0), 30, None, "ink", "bg2")
    ctx.text((X(0) + X(100)) / 2, y + 15, _tr(ctx, "yakıt 100", "fuel 100"), None, "c", 9.5, "ink")
    if gain > 0.05:
        ctx.rect(X(100), y, X(span) - X(100), 30, "qc", "ink", "fill")
        ctx.text((X(100) + X(span)) / 2, y + 15, f"+{_f(ctx, gain, 3)}", "qc", "c", 9, "ink")
    ctx.text(x1 + 8, y + 15, _tr(ctx, "giren", "in"), None, "l", 9)
    # çıkan
    y2 = 180
    segs = [("eta", r["eta"], _tr(ctx, "yararlı", "useful")), ("qA", r["qA"], _tr(ctx, "baca", "flue")),
            ("qCO", r["qCO"], "CO"), ("qr", r["qr"], _tr(ctx, "yüzey", "surface")),
            ("qu", r["qu"], _tr(ctx, "yanmamış", "unburnt"))]
    acc = 0.0
    for key, q, lab in segs:
        if q > 0:
            ctx.rect(X(acc), y2, X(acc + q) - X(acc), 30, key, "line", "bg2" if key == "eta" else "fill")
            if X(acc + q) - X(acc) > 60:
                ctx.text((X(acc) + X(acc + q)) / 2, y2 + 15, f"{lab} {_f(ctx, q, 3)}", key, "c", 9, "ink")
        acc += max(q, 0.0)
    ctx.text(x1 + 8, y2 + 15, _tr(ctx, "çıkan", "out"), None, "l", 9)
    for a, b in ((X(0), X(0)), (X(span), X(acc))):
        ctx.line(a, y + 30, b, y2, None, "faint", style=DASH)
    rows = [("qA", _tr(ctx, "baca gazı kaybı", "flue gas loss")), ("qCO", _tr(ctx, "CO kaybı", "CO loss")),
            ("qr", _tr(ctx, "yüzey kaybı", "surface loss")), ("qu", _tr(ctx, "yanmamış yakıt", "unburnt fuel")),
            ("qc", _tr(ctx, "yoğuşma kazancı", "condensation gain"))]
    for i, (key, lab) in enumerate(rows):
        yy = 250 + 24 * i
        ctx.text(x0 + 40, yy, lab, key, "l", 9.5)
        ctx.text(x0 + 300, yy, f"{'+' if key == 'qc' else '−'} {_f(ctx, r[key], 3)} %", key, "r", 9.5, "ink")
        ctx.part(key, x0 + 36, yy, x0 + 10, yy)
    ctx.part("eta", X(r["eta"] / 2), y2 + 30, X(r["eta"] / 2) + 20, y2 + 52)
    ctx.text(x0, 400, f"η_Hu = %{_f(ctx, r['eta'], 4)}   η_Ho = %{_f(ctx, r['etaH'], 4)}" if ctx.is_tr else
             f"η_Hu = {_f(ctx, r['eta'], 4)} %   η_Ho = {_f(ctx, r['etaH'], 4)} %", "eta", "l", 13, "ink", True)
    ctx.text(x0, 440, f"λ = {_f(ctx, r['lam'])} · O₂ = {_f(ctx, r['dO2'], 3)} % · CO₂ = {_f(ctx, r['dCO2'], 3)} %",
             "lam", "l", 10, "ink")
    ctx.part("lam", x0 - 4, 440, x0 - 22, 466)
    ctx.text(x0, 472, f"{_tr(ctx, 'yakıt', 'fuel')}: {_f(ctx, r['mf'])} kg/h" +
             (f" · {r['vf'][0 if ctx.is_tr else 1]}" if isinstance(r["vf"], tuple) and "/h" in r["vf"][0] else ""),
             None, "l", 10)
    qs = r["qS"]
    if isinstance(qs, float):
        ctx.text(x0, 504, f"Siegert: q_A ≈ {_f(ctx, qs, 3)} %", None, "l", 9.5)

    # verim – baca gazı sıcaklığı
    gx0, gy0, gx1, gy1 = 620, 520, 960, 110
    Tg = v["Tg"]
    tmax = max(260.0, Tg * 1.25)
    tmin = max(v["Ta"] + 5, 20.0)
    ts = [tmin + (tmax - tmin) * i / 80 for i in range(81)]
    etas = []
    for t in ts:
        vv = dict(v)
        vv["Tg"] = t
        try:
            etas.append(C._boiler(vv)["eta"])
        except CalcError:
            etas.append(float("nan"))
    good = [e for e in etas if math.isfinite(e)]
    elo, ehi = min(good), max(good)
    pad = (ehi - elo) * 0.1 or 1
    X2 = linmap(tmin, tmax, gx0, gx1)
    Y2 = linmap(elo - pad, ehi + pad, gy0, gy1)
    chart(ctx, gx0, gy0, gx1, gy1, X2, Y2, nice(tmin, tmax, 5), nice(elo - pad, ehi + pad, 6),
          _tr(ctx, "baca gazı sıcaklığı, °C", "flue gas temperature, °C"), "η_Hu, %", 0, 0)
    _title(ctx, gx0, 70, _tr(ctx, "Verim – baca gazı sıcaklığı", "Efficiency – flue gas temperature"))
    ctx.poly([(X2(t), Y2(e)) for t, e in zip(ts, etas) if math.isfinite(e)], "eta", "ink")
    td = r["Tdew"]
    if tmin < td < tmax:
        ctx.line(X2(td), gy0, X2(td), gy1, "Tdew", "dim", style=DASH)
        ctx.text(X2(td) + 6, gy1 + 12, f"T_çiğ {_f(ctx, td, 3)} °C" if ctx.is_tr else f"T_dew {_f(ctx, td, 3)} °C",
                 "Tdew", "l", 9)
        ctx.part("Tdew", X2(td), gy1 + 40, X2(td) + 24, gy1 + 64)
    else:
        ctx.part("Tdew", gx1 - 10, gy1 + 10, gx1 - 30, gy1 + 34)
    ctx.circle(X2(Tg), Y2(r["eta"]), 5, "eta", "ink", "ink")
    ctx.text(X2(Tg) + 10, Y2(r["eta"]) - 14, f"{_f(ctx, Tg, 3)} °C · {_f(ctx, r['eta'], 4)}", "eta", "l", 9)


CHEM_DIAGRAMS = {
    "combustion": (combustion, ["fuel", "eq", "AF", "mfg", "lam", "dCO2", "dO2", "xCO2", "xH2O", "Tdew"]),
    "flame_temp": (flame_temp, ["lam", "Tad", "Tc", "dT", "peak", "xCO", "xOH", "xNO"]),
    "boiler_eff": (boiler_eff, ["eta", "qA", "qCO", "qr", "qu", "qc", "Tdew", "lam"]),
}
