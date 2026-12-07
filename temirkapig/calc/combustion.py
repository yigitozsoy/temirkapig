"""Kimya ve yanma (module="chem"): yanma denklemi ve baca gazı, adyabatik alev sıcaklığı (kimyasal denge), kazan
verimi (baca gazı analizinden dolaylı yöntem). Çekirdek thermochem.py'de (NASA polinomları, CEA dengesi, yakıtlar).

Ortak yakıt girdileri: kütüphaneden yakıt, CₓHᵧO_zN_wS_v formülü ya da elementel analiz (kütle %). Hesaplar 1 kg
yakıt üzerinden; kuru hava O₂ + 3,76 N₂, normal metreküp 0 °C ve 101,325 kPa."""
from . import thermochem as tc
from .base import Calc, CalcError, Case, In, Out, fmt
from .charts import p_ws, t_dew
from .checks import BAD, OK, WARN

T = lambda a, b: (a, b)  # noqa: E731
K0 = 273.15
NF = len(tc.FUELS)
F_FORM, F_ULT = NF, NF + 1
FUEL_CHOICES = tuple((i, f.name) for i, f in enumerate(tc.FUELS)) + (
    (F_FORM, T("Özel: CₓHᵧO_zN_wS_v formülü", "Custom: CₓHᵧO_zN_wS_v formula")),
    (F_ULT, T("Özel: elementel analiz (kütle %)", "Custom: ultimate analysis (mass %)")))
LHV_CO = 282980.0               # kJ/kmol, CO + ½O₂ → CO₂ (h_f farkı)


def _is(k):
    return lambda v: round(v["fuel"]) == k


def _custom(v):
    return round(v["fuel"]) >= NF


def fuel_of(v):
    k = int(round(v["fuel"]))
    if 0 <= k < NF:
        return tc.FUELS[k]
    if k == F_FORM:
        return tc.custom_formula(v["cx"], v["hy"], v["oz"], v["nw"], v["sv"], v["q"])
    return tc.custom_ult({e: v["m" + e] for e in ("C", "H", "O", "N", "S", "W", "A")}, v["q"])


def _has_s(v):
    try:
        return fuel_of(v).b().get("S", 0) > 0
    except CalcError:
        return True


FUEL_CHOICES_FLUID = tuple(c for c in FUEL_CHOICES if c[0] >= NF or tc.FUELS[c[0]].kind != "solid")


def fuel_inputs(default=0, solid=True):
    """Yakıt seçimi ve özel yakıt girdileri. solid=False: katı yakıtlar listede yok (motorlar)."""
    f = _is(F_FORM)
    u = _is(F_ULT)
    return [
        In("fuel", "", T("Yakıt", "Fuel"), "", default, choices=FUEL_CHOICES if solid else FUEL_CHOICES_FLUID),
        In("cx", "x", T("C atom sayısı", "C atoms"), "", 8, 0, 100, 3, 1, show=f),
        In("hy", "y", T("H atom sayısı", "H atoms"), "", 18, 0, 200, 3, 1, show=f),
        In("oz", "z", T("O atom sayısı", "O atoms"), "", 0, 0, 100, 3, 1, show=f),
        In("nw", "w", T("N atom sayısı", "N atoms"), "", 0, 0, 100, 3, 1, show=f),
        In("sv", "v", T("S atom sayısı", "S atoms"), "", 0, 0, 100, 3, 1, show=f),
        In("mC", "C", T("Karbon", "Carbon"), "%", 60, 0, 100, 2, 1, show=u),
        In("mH", "H", T("Hidrojen", "Hydrogen"), "%", 4, 0, 100, 2, 0.1, show=u),
        In("mO", "O", T("Oksijen", "Oxygen"), "%", 10, 0, 100, 2, 1, show=u),
        In("mN", "N", T("Azot", "Nitrogen"), "%", 1, 0, 100, 2, 0.1, show=u),
        In("mS", "S", T("Kükürt", "Sulphur"), "%", 1, 0, 100, 2, 0.1, show=u),
        In("mW", "W", T("Nem", "Moisture"), "%", 10, 0, 100, 2, 1, show=u),
        In("mA", "A", T("Kül", "Ash"), "%", 14, 0, 100, 2, 1, show=u),
        In("q", "H_u", T("Alt ısıl değer (0: tahmin)", "Lower heating value (0: estimate)"), "MJ/kg", 0, 0, 200, 3,
           0.5, show=_custom),
    ]


def _air_inputs(rh=50.0):
    return [
        In("Ta", "T_hava", T("Yakma havası sıcaklığı", "Combustion air temperature"), "°C", 20, -40, 1000, 1, 5),
        In("RH", "φ", T("Hava bağıl nemi", "Air relative humidity"), "%", rh, 0, 100, 0, 5),
        In("P", "P", T("Basınç", "Pressure"), "kPa", 101.325, 1, 10000, 3, 1),
    ]


def _w_air(v):
    if v["Ta"] > 150 and v["RH"] > 0:
        raise CalcError("150 °C üstü havada nem 0 alınmalı (bağıl nem anlamsız)",
                        "Set humidity to 0 above 150 °C (relative humidity is meaningless)")
    return tc.humidity(v["Ta"], v["RH"], v["P"]) if v["RH"] > 0 else 0.0


def _lam(fu, v):
    how = round(v["how"])
    if how == 0:
        lam = v["lam"]
    elif how == 1:
        lam = tc.lam_from_o2(fu, v["o2"] / 100)
    else:
        lam = tc.lam_from_co2(fu, v["co2"] / 100)
    if lam < 1:
        raise CalcError("Bu hesap fazla hava içindir (λ ≥ 1); zengin karışım için alev sıcaklığı hesabını kullan",
                        "This calc is for excess air (λ ≥ 1); use the flame temperature calc for rich mixtures")
    return lam


def _how_inputs(o2=3.0, lam=1.2, first=0):
    hows = ((0, T("λ (hava fazlalık katsayısı)", "λ (excess air ratio)")),
            (1, T("Ölçülen O₂ (kuru)", "Measured O₂ (dry)")),
            (2, T("Ölçülen CO₂ (kuru)", "Measured CO₂ (dry)")))
    return [
        In("how", "", T("Hava miktarı", "Air quantity"), "", first, choices=hows),
        In("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", lam, 1, 10, 3, 0.05,
           show=lambda v: round(v["how"]) == 0),
        In("o2", "O₂", T("Baca gazında O₂ (kuru)", "O₂ in flue gas (dry)"), "%", o2, 0, 20.9, 2, 0.5,
           show=lambda v: round(v["how"]) == 1),
        In("co2", "CO₂", T("Baca gazında CO₂ (kuru)", "CO₂ in flue gas (dry)"), "%", 10, 0.1, 25, 2, 0.5,
           show=lambda v: round(v["how"]) == 2),
    ]


def _num(x, d=4):
    s = f"{x:.{d}g}"
    return s


def equation(fu, B):
    """Dengelenmiş yanma denklemi: gaz yakıtta 1 kmol yakıt için, yoğuşkanda 100 kg için. (TR, EN)."""
    if fu.mix:
        scale = fu.M()                     # kg/kmol: 1 kg başına değerler × M = 1 kmol başına
        tot = sum(fu.mix.values())
        left = " + ".join(f"{_num(q / tot)} {tc.pretty(k)}" if len(fu.mix) > 1 else tc.pretty(k)
                          for k, q in fu.mix.items())
        if len(fu.mix) > 1:
            left = f"({left})"
    else:
        scale = 100.0
        left = "100 kg [" + fu.formula() + "]"
    a = B.air["O2"] * scale
    s = f"{left} + {_num(a)} (O₂ + 3,76 N₂)"
    if B.air["H2O"] > 0:
        s += f" + {_num(B.air['H2O'] * scale)} H₂O"
    order = ("CO2", "CO", "H2O", "H2", "SO2", "O2", "N2")
    right = " + ".join(f"{_num(B.prod[k] * scale)} {tc.pretty(k)}" for k in order if B.prod.get(k, 0) > 1e-12)
    if fu.ult.get("A", 0) > 0:
        right += f" + {_num(fu.ult['A'] * scale)} kg kül"
    tr = f"{s} → {right}"
    tr_ = tr.replace(".", ",").replace("3,76", "3,76")
    return tr_, tr.replace("3,76", "3.76").replace("kg kül", "kg ash")


def flue(B, P):
    """Islak / kuru baca gazı mol kesirleri, çiğ noktası."""
    n = B.prod
    tot = sum(n.values())
    dry = tot - n.get("H2O", 0.0)
    x = {k: q / tot for k, q in n.items()}
    xd = {k: q / dry for k, q in n.items() if k != "H2O"}
    pw = x.get("H2O", 0.0) * P
    return tot, dry, x, xd, (t_dew(pw) if pw > 0 else -100.0)


# ================================================================ yanma denklemi ve baca gazı
def _combustion(v):
    fu = fuel_of(v)
    lam = _lam(fu, v)
    w = _w_air(v)
    B = tc.burn(fu, lam, w)
    tot, dry, x, xd, Td = flue(B, v["P"])
    mfg = sum(q * tc.MW[k] for k, q in B.prod.items())
    b = B.b
    lhv, hhv = fu.lhv(), fu.hhv()
    eco2 = b.get("C", 0) * tc.MW["CO2"]
    gas = bool(fu.mix)
    vfu = tc.V_N / fu.M() if gas else 0.0          # Nm³ / kg yakıt
    r = {
        "eq": equation(fu, B),
        "lam": lam, "ea": 100 * (lam - 1),
        "AFst": B.m_air_st, "AF": B.m_dry_air,
        "Vair": 4.76 * B.air["O2"] * tc.V_N,
        "Vairn": (4.76 * B.air["O2"] * tc.V_N / vfu) if gas else T("yalnız gaz yakıtta", "gas fuels only"),
        "Vfw": tot * tc.V_N, "Vfd": dry * tc.V_N, "mfg": mfg, "Mfg": mfg / tot, "rhon": mfg / (tot * tc.V_N),
        "xCO2": 100 * x.get("CO2", 0), "xH2O": 100 * x.get("H2O", 0), "xO2": 100 * x.get("O2", 0),
        "xN2": 100 * x.get("N2", 0), "xSO2": 1e6 * x.get("SO2", 0),
        "dCO2": 100 * xd.get("CO2", 0), "dO2": 100 * xd.get("O2", 0), "CO2max": 100 * tc.co2_max(fu),
        "Tdew": Td, "LHV": lhv, "HHV": hhv,
        "LHVv": fu.lhv_vol() if gas else T("yalnız gaz yakıtta", "gas fuels only"),
        "eCO2": eco2, "fCO2": eco2 / (lhv / 3.6) if lhv > 0 else 0.0,
        "cond": 100 * (hhv - lhv) / lhv,
    }
    if b.get("S", 0) > 0:
        pso3 = x["SO2"] * v["conv"] / 100 * v["P"]
        r["Tacid"] = tc.acid_dew(max(x.get("H2O", 0) * v["P"], 1e-6), pso3) if pso3 > 0 else Td
    else:
        r["Tacid"] = T("kükürt yok", "no sulphur")
    r["_B"] = B
    r["_fuel"] = fu
    return r


COMBUSTION = Calc(
    "combustion", "chem", T("Yanma denklemi ve baca gazı", "Combustion equation and flue gas"),
    T("Yakıt + hava → ürünler: dengelenmiş yanma denklemi, stokiyometrik ve gerçek hava / yakıt oranı, hava ve baca gazı "
      "hacmi, ıslak ve kuru baca gazı bileşimi, CO₂,maks, su ve asit çiğ noktası, alt / üst ısıl değer, CO₂ salımı. "
      "Hava miktarı λ ile ya da baca gazı analizörünün O₂ / CO₂ okumasıyla verilir. Tam yanma (λ ≥ 1).",
      "Fuel + air → products: balanced combustion equation, stoichiometric and actual air–fuel ratio, air and flue gas "
      "volume, wet and dry flue gas composition, CO₂,max, water and acid dew points, lower / higher heating value, CO₂ "
      "emission. Air from λ or from a flue gas analyser O₂ / CO₂ reading. Complete combustion (λ ≥ 1)."),
    fuel_inputs() + _how_inputs(lam=1.2) + _air_inputs() + [
        In("conv", "k_SO₃", T("SO₂ → SO₃ dönüşümü", "SO₂ → SO₃ conversion"), "%", 2, 0, 20, 2, 0.5, show=_has_s)],
    [
        Out("eq", "", T("Yanma denklemi", "Combustion equation"), "", "C + O₂ → CO₂, 2H + ½O₂ → H₂O, S + O₂ → SO₂"),
        Out("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", "O₂,gerçek / O₂,st"),
        Out("ea", "e", T("Hava fazlası", "Excess air"), "%", "100·(λ − 1)"),
        Out("AFst", "(H/Y)_st", T("Stokiyometrik hava / yakıt", "Stoichiometric air–fuel ratio"), "kg/kg",
            "O₂,st·(M_O2 + 3,76·M_N2)"),
        Out("AF", "H/Y", T("Gerçek hava / yakıt (kuru hava)", "Actual air–fuel ratio (dry air)"), "kg/kg", "λ·(H/Y)_st"),
        Out("Vair", "V_hava", T("Hava hacmi (1 kg yakıt)", "Air volume (per kg fuel)"), "Nm³/kg", "4,76·λ·O₂,st·22,414"),
        Out("Vairn", "V_hava,n", T("Hava hacmi (1 Nm³ gaz yakıt)", "Air volume (per Nm³ gas fuel)"), "Nm³/Nm³",
            "V_hava·M_y / 22,414"),
        Out("Vfw", "V_bg", T("Islak baca gazı hacmi", "Wet flue gas volume"), "Nm³/kg", "Σn_i·22,414"),
        Out("Vfd", "V_bg,k", T("Kuru baca gazı hacmi", "Dry flue gas volume"), "Nm³/kg", "(Σn_i − n_H2O)·22,414"),
        Out("mfg", "m_bg", T("Baca gazı kütlesi", "Flue gas mass"), "kg/kg", "Σn_i·M_i"),
        Out("Mfg", "M_bg", T("Baca gazı mol kütlesi", "Flue gas molar mass"), "kg/kmol", "m_bg / Σn_i"),
        Out("rhon", "ρ_n", T("Baca gazı normal yoğunluğu", "Flue gas normal density"), "kg/Nm³", "M_bg / 22,414"),
        Out("xCO2", "x_CO2", T("CO₂ (ıslak)", "CO₂ (wet)"), "%", "n_CO2 / Σn_i"),
        Out("xH2O", "x_H2O", T("H₂O (ıslak)", "H₂O (wet)"), "%", "n_H2O / Σn_i"),
        Out("xO2", "x_O2", T("O₂ (ıslak)", "O₂ (wet)"), "%", "n_O2 / Σn_i"),
        Out("xN2", "x_N2", T("N₂ (ıslak)", "N₂ (wet)"), "%", "n_N2 / Σn_i"),
        Out("xSO2", "x_SO2", T("SO₂ (ıslak)", "SO₂ (wet)"), "ppm", "n_SO2 / Σn_i"),
        Out("dCO2", "CO₂,k", T("CO₂ (kuru)", "CO₂ (dry)"), "%", "n_CO2 / n_kuru"),
        Out("dO2", "O₂,k", T("O₂ (kuru)", "O₂ (dry)"), "%", "n_O2 / n_kuru"),
        Out("CO2max", "CO₂,maks", T("En büyük CO₂ (λ = 1, kuru)", "Maximum CO₂ (λ = 1, dry)"), "%", "λ = 1'de CO₂,k"),
        Out("Tdew", "T_çiğ", T("Su buharı çiğ noktası", "Water dew point"), "°C", "p_s(T_çiğ) = x_H2O·P"),
        Out("Tacid", "T_çiğ,asit", T("Asit çiğ noktası (H₂SO₄)", "Acid dew point (H₂SO₄)"), "°C",
            "Verhoff–Banchero: 1000/T = 2,276 − 0,0294 ln p_H2O − 0,0858 ln p_SO3 + 0,0062 ln p_H2O·ln p_SO3"),
        Out("LHV", "H_u", T("Alt ısıl değer", "Lower heating value"), "MJ/kg", "h_yakıt − Σh_ürün (H₂O buhar, 25 °C)"),
        Out("HHV", "H_o", T("Üst ısıl değer", "Higher heating value"), "MJ/kg", "H_u + m_H2O·h_fg"),
        Out("LHVv", "H_u,n", T("Alt ısıl değer (hacimce)", "Lower heating value (by volume)"), "MJ/Nm³",
            "H_u·M_y / 22,414"),
        Out("cond", "", T("Yoğuşmayla kazanılabilecek", "Recoverable by condensing"), "%", "(H_o − H_u) / H_u"),
        Out("eCO2", "m_CO2", T("CO₂ salımı (1 kg yakıt)", "CO₂ emission (per kg fuel)"), "kg/kg", "n_C·44,01"),
        Out("fCO2", "e_CO2", T("CO₂ salım katsayısı", "CO₂ emission factor"), "kg/kWh", "m_CO2 / (H_u / 3,6)"),
    ],
    _combustion,
    refs=("S. R. Turns, An Introduction to Combustion, 2. bölüm", "Çengel & Boles, Termodinamik, 15. bölüm",
          "McBride, Gordon, Reno, NASA TM-4513 (1993)", "Verhoff & Banchero, Chem. Eng. Prog. 70 (1974)",
          "IPCC 2006 Kılavuzu, Cilt 2, Tablo 1.2"),
)


# ================================================================ adyabatik alev sıcaklığı
SHOW_SP = ("CO2", "H2O", "N2", "O2", "CO", "H2", "OH", "H", "O", "NO", "SO2")


def _flame(v):
    fu = fuel_of(v)
    lam = v["lam"]
    w = _w_air(v)
    Tf, Ta, P = v["Tf"] + K0, v["Ta"] + K0, v["P"]
    Te, n = tc.flame(fu, lam, Tf, Ta, P, w, equil=True)
    Tc, nc = tc.flame(fu, lam, Tf, Ta, P, w, equil=False)
    tot = sum(n.values())
    x = {k: n.get(k, 0.0) / tot for k in SHOW_SP}
    curve = []
    grid = [0.6 + 0.05 * i for i in range(11)] + [1.15 + 0.1 * i for i in range(9)] + [2.25, 2.5]
    lams = sorted({round(q, 3) for q in grid} | {round(lam, 3)})
    prev, ga, gb = None, None, None
    for q in lams:
        try:
            a, nn = tc.flame(fu, q, Tf, Ta, P, w, equil=True, init=prev, guess=ga)
            prev = nn
            b, _ = tc.flame(fu, q, Tf, Ta, P, w, equil=False, guess=gb)
            ga, gb = a, b
            curve.append((q, a - K0, b - K0))
        except CalcError:
            continue
    peak = max(curve, key=lambda c: c[1]) if curve else (lam, Te - K0, Tc - K0)
    r = {
        "Tad": Te - K0, "TadK": Te, "Tc": Tc - K0, "dT": Tc - Te, "peak": peak[0],
        "xCO2": 100 * x["CO2"], "xH2O": 100 * x["H2O"], "xN2": 100 * x["N2"], "xO2": 100 * x["O2"],
        "xCO": 100 * x["CO"], "xH2": 100 * x["H2"], "xOH": 100 * x["OH"], "xH": 1e6 * x["H"], "xO": 1e6 * x["O"],
        "xNO": 1e6 * x["NO"], "Mp": tc.mix_M(n),
        "cpm": (tc.mix_h(n, Te) - tc.mix_h(n, tc.T_REF)) / (tot * (Te - tc.T_REF)),
        "LHV": fu.lhv(),
        "_curve": curve, "_n": n,
    }
    return r


FLAME = Calc(
    "flame_temp", "chem", T("Adyabatik alev sıcaklığı", "Adiabatic flame temperature"),
    T("Sabit basınçta adyabatik yanma: H_giren = H_ürün. Ürünler kimyasal dengede (CO₂, H₂O, CO, H₂, O₂, N₂, OH, H, O, "
      "NO, …; Gibbs enerjisi en küçük, NASA CEA yöntemi) ve karşılaştırma için ayrışmasız tam yanmada. Zengin "
      "karışımda (λ < 1) tam yanmada CO / H₂ su gazı dengesinden. λ'ya göre alev sıcaklığı eğrisi çizimde.",
      "Constant-pressure adiabatic combustion: H_reactants = H_products. Products in chemical equilibrium (CO₂, H₂O, "
      "CO, H₂, O₂, N₂, OH, H, O, NO, …; minimum Gibbs energy, NASA CEA method) and, for comparison, complete combustion "
      "without dissociation. For rich mixtures (λ < 1) complete combustion splits CO / H₂ by the water–gas shift. The "
      "drawing shows flame temperature against λ."),
    fuel_inputs(1) + [
        In("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", 1.0, 0.5, 5, 3, 0.05),
        In("Tf", "T_yakıt", T("Yakıt sıcaklığı", "Fuel temperature"), "°C", 25, -40, 800, 1, 5),
        In("Ta", "T_hava", T("Hava sıcaklığı (ön ısıtma)", "Air temperature (preheat)"), "°C", 25, -40, 1500, 1, 25),
        In("RH", "φ", T("Hava bağıl nemi", "Air relative humidity"), "%", 0, 0, 100, 0, 5),
        In("P", "P", T("Basınç", "Pressure"), "kPa", 101.325, 1, 20000, 3, 10),
    ],
    [
        Out("Tad", "T_ad", T("Adyabatik alev sıcaklığı (denge)", "Adiabatic flame temperature (equilibrium)"), "°C",
            "Σn_i·h_i(T_ad) = H_giren, n_i dengede"),
        Out("TadK", "T_ad", T("Adyabatik alev sıcaklığı (K)", "Adiabatic flame temperature (K)"), "K", "T_ad + 273,15"),
        Out("Tc", "T_ad,tam", T("Ayrışmasız (tam yanma)", "Without dissociation (complete)"), "°C",
            "ürünler CO₂, H₂O, O₂, N₂"),
        Out("dT", "ΔT_ayr", T("Ayrışmanın düşürdüğü", "Drop due to dissociation"), "K", "T_ad,tam − T_ad"),
        Out("peak", "λ_maks", T("En yüksek sıcaklığın λ'sı", "λ of the highest temperature"), "", "eğrinin tepesi"),
        Out("xCO2", "x_CO2", T("CO₂", "CO₂"), "%", "dengede mol kesri"),
        Out("xH2O", "x_H2O", T("H₂O", "H₂O"), "%", "dengede mol kesri"),
        Out("xN2", "x_N2", T("N₂", "N₂"), "%", "dengede mol kesri"),
        Out("xO2", "x_O2", T("O₂", "O₂"), "%", "dengede mol kesri"),
        Out("xCO", "x_CO", T("CO", "CO"), "%", "dengede mol kesri"),
        Out("xH2", "x_H2", T("H₂", "H₂"), "%", "dengede mol kesri"),
        Out("xOH", "x_OH", T("OH", "OH"), "%", "dengede mol kesri"),
        Out("xH", "x_H", T("H (atom)", "H (atom)"), "ppm", "dengede mol kesri"),
        Out("xO", "x_O", T("O (atom)", "O (atom)"), "ppm", "dengede mol kesri"),
        Out("xNO", "x_NO", T("NO (denge)", "NO (equilibrium)"), "ppm", "½N₂ + ½O₂ ⇌ NO"),
        Out("Mp", "M_ü", T("Ürün mol kütlesi", "Product molar mass"), "kg/kmol", "Σx_i·M_i"),
        Out("cpm", "c̄_p", T("Ürünlerin ortalama özgül ısısı", "Mean specific heat of products"), "kJ/(kmol·K)",
            "(H(T_ad) − H(25 °C)) / (n·ΔT)"),
        Out("LHV", "H_u", T("Alt ısıl değer", "Lower heating value"), "MJ/kg"),
    ],
    _flame,
    refs=("Gordon & McBride, NASA RP-1311 (CEA), 1994", "McBride, Gordon, Reno, NASA TM-4513 (1993)",
          "S. R. Turns, An Introduction to Combustion, 2. ve 2. ek (Tablo B.1)"),
)


# ================================================================ kazan verimi
def _boiler(v):
    fu = fuel_of(v)
    lam = _lam(fu, v)
    w = _w_air(v)
    B = tc.burn(fu, lam, w)
    tot, dry, x, xd, Td = flue(B, v["P"])
    lhv, hhv = fu.lhv(), fu.hhv()
    Tg, Ta = v["Tg"] + K0, v["Ta"] + K0
    if Tg <= Ta:
        raise CalcError("Baca gazı sıcaklığı hava sıcaklığından büyük olmalı",
                        "Flue gas temperature must exceed air temperature")
    qA_kJ = tc.mix_h(B.prod, Tg) - tc.mix_h(B.prod, Ta)               # tüm su buhar
    qA = 100 * qA_kJ / (1000 * lhv)
    # yoğuşma: baca gazı çiğ noktasının altındaysa doymuşluğa kadar su ayrılır
    nw = B.prod.get("H2O", 0.0)
    cond = 0.0
    if v["Tg"] < Td:
        ps = p_ws(v["Tg"])
        nv = ps / (v["P"] - ps) * dry
        cond = max(0.0, nw - nv)
    hfg = 2501.0 - 2.361 * v["Tg"]                                     # kJ/kg (yaklaşık)
    qc = 100 * cond * tc.MW["H2O"] * hfg / (1000 * lhv)
    qCO = 100 * v["co"] * 1e-6 * dry * LHV_CO / (1000 * lhv)
    qub = v["qub"] if fu.kind == "solid" else 0.0
    eta = 100 - qA - qCO - v["qrad"] - qub + qc
    etaH = eta * lhv / hhv
    a2b = fu.siegert
    o2d = 100 * xd.get("O2", 0.0)
    if a2b:
        qs = (v["Tg"] - v["Ta"]) * (a2b[0] / (21 - o2d) + a2b[1])
    else:
        qs = T("bu yakıt için katsayı yok", "no coefficients for this fuel")
    mf = v["Q"] / (eta / 100 * lhv * 1000) * 3600 if eta > 0 else float("inf")      # kg/h
    if fu.mix:
        q = mf * tc.V_N / fu.M()
        vtxt = (f"{fmt(q, True)} Nm³/h", f"{fmt(q, False)} Nm³/h")
    elif fu.kind == "liquid" and fu.rho:
        q = mf / fu.rho * 1000
        vtxt = (f"{fmt(q, True)} L/h", f"{fmt(q, False)} L/h")
    else:
        vtxt = T("yoğunluk yok", "no density")
    return {
        "lam": lam, "dO2": o2d, "dCO2": 100 * xd.get("CO2", 0.0),
        "qA": qA, "qS": qs, "qCO": qCO, "qr": v["qrad"], "qu": qub, "qc": qc, "mc": cond * tc.MW["H2O"],
        "eta": eta, "etaH": etaH, "Tdew": Td,
        "mf": mf, "vf": vtxt, "mfg": mf * sum(q * tc.MW[k] for k, q in B.prod.items()),
        "CO2h": mf * B.b.get("C", 0) * tc.MW["CO2"],
        "_B": B, "_fuel": fu,
    }


BOILER = Calc(
    "boiler_eff", "chem", T("Kazan verimi (baca gazı analizi)", "Boiler efficiency (flue gas analysis)"),
    T("Dolaylı yöntem: verim = 100 − baca gazı kaybı − CO kaybı − yüzey kaybı − yanmamış kayıp + yoğuşma kazancı. "
      "Baca gazı kaybı ürünlerin gerçek entalpisinden (NASA polinomları); karşılaştırma için Siegert formülü. Baca gazı "
      "çiğ noktasının altına soğutulursa ayrılan su ve gizli ısısı hesaba katılır (yoğuşmalı kazan, alt ısıl değere "
      "göre %100'ü geçebilir). Yararlı güçten yakıt tüketimi.",
      "Indirect method: efficiency = 100 − flue gas loss − CO loss − surface loss − unburnt loss + condensation gain. "
      "Flue gas loss from the true product enthalpy (NASA polynomials); Siegert formula for comparison. Below the flue "
      "gas dew point the condensed water and its latent heat are counted (condensing boiler, may exceed 100 % on LHV). "
      "Fuel consumption from the useful output."),
    fuel_inputs() + _how_inputs(o2=3.5, first=1) + [
        In("Tg", "T_bg", T("Baca gazı sıcaklığı", "Flue gas temperature"), "°C", 160, 0, 1500, 1, 5),
        In("co", "CO", T("CO (kuru, seyreltilmemiş)", "CO (dry, undiluted)"), "ppm", 50, 0, 100000, 0, 10),
        In("qrad", "q_y", T("Yüzey (ışınım + taşınım) kaybı", "Surface (radiation + convection) loss"), "%", 1.0,
           0, 20, 2, 0.1),
        In("qub", "q_yy", T("Yanmamış yakıt kaybı (kül / cüruf)", "Unburnt fuel loss (ash / slag)"), "%", 2.0, 0, 30, 2,
           0.5, show=lambda v: _solid(v)),
        In("Q", "Q", T("Yararlı ısı gücü", "Useful heat output"), "kW", 100, 0.001, 1e7, 3, 10),
    ] + _air_inputs(),
    [
        Out("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), ""),
        Out("dO2", "O₂,k", T("O₂ (kuru)", "O₂ (dry)"), "%"),
        Out("dCO2", "CO₂,k", T("CO₂ (kuru)", "CO₂ (dry)"), "%"),
        Out("qA", "q_A", T("Baca gazı kaybı", "Flue gas loss"), "%", "Σn_i·(h_i(T_bg) − h_i(T_hava)) / H_u"),
        Out("qS", "q_A,S", T("Baca gazı kaybı (Siegert)", "Flue gas loss (Siegert)"), "%",
            "(T_bg − T_hava)·(A₂/(21 − O₂) + B)"),
        Out("qCO", "q_CO", T("CO kaybı", "CO loss"), "%", "x_CO·V_bg,k·282,98 MJ/kmol / H_u"),
        Out("qr", "q_y", T("Yüzey kaybı", "Surface loss"), "%"),
        Out("qu", "q_yy", T("Yanmamış kayıp", "Unburnt loss"), "%"),
        Out("qc", "q_yoğ", T("Yoğuşma kazancı", "Condensation gain"), "%", "m_yoğ·h_fg / H_u"),
        Out("mc", "m_yoğ", T("Yoğuşan su (1 kg yakıt)", "Condensate (per kg fuel)"), "kg/kg",
            "n_H2O − p_s(T_bg)/(P − p_s)·n_kuru"),
        Out("eta", "η_Hu", T("Kazan verimi (alt ısıl değere göre)", "Boiler efficiency (on LHV)"), "%",
            "100 − q_A − q_CO − q_y − q_yy + q_yoğ"),
        Out("etaH", "η_Ho", T("Kazan verimi (üst ısıl değere göre)", "Boiler efficiency (on HHV)"), "%",
            "η_Hu·H_u / H_o"),
        Out("Tdew", "T_çiğ", T("Baca gazı çiğ noktası", "Flue gas dew point"), "°C"),
        Out("mf", "ṁ_y", T("Yakıt tüketimi", "Fuel consumption"), "kg/h", "Q / (η·H_u)"),
        Out("vf", "V̇_y", T("Yakıt tüketimi (hacimce: Nm³/h gaz, L/h sıvı)", "Fuel consumption (Nm³/h gas, L/h liquid)"),
            "", "ṁ_y / ρ"),
        Out("mfg", "ṁ_bg", T("Baca gazı debisi", "Flue gas flow"), "kg/h", "ṁ_y·m_bg"),
        Out("CO2h", "ṁ_CO2", T("CO₂ salımı", "CO₂ emission"), "kg/h", "ṁ_y·n_C·44,01"),
    ],
    _boiler,
    refs=("EN 12953-11 / DIN 1942 (dolaylı yöntem)", "1. BImSchV, Ek III (Siegert katsayıları)",
          "McBride, Gordon, Reno, NASA TM-4513 (1993)"),
)


def _solid(v):
    try:
        return fuel_of(v).kind == "solid"
    except CalcError:
        return True


CALCS = [COMBUSTION, FLAME, BOILER]


# ================================================================ doğrulama
CASES = [
    Case("combustion", T("Metan, stokiyometrik, kuru hava", "Methane, stoichiometric, dry air"),
         {"fuel": 1, "how": 0, "lam": 1.0, "RH": 0},
         {"AFst": 17.12, "CO2max": 11.737, "xH2O": 19.011, "LHV": 50.016, "HHV": 55.528, "Tdew": 59.26},
         tol=0.003, source="Turns, An Introduction to Combustion, Tablo B.1 (CH₄: H_u 50 016, H_o 55 528 kJ/kg, "
                           "(A/F)st 17,1); elle: CO₂,maks = 1/(1 + 7,52), x_H2O = 2/10,52, p_H2O = 19,26 kPa; "
                           "Çengel Tablo A-4 (55 °C 15,763, 60 °C 19,947 kPa) logaritmik aradeğer → 59,26 °C"),
    Case("combustion", T("Propan, %50 hava fazlası", "Propane, 50 % excess air"),
         {"fuel": 2, "how": 0, "lam": 1.5, "RH": 0},
         {"AFst": 15.571, "AF": 23.357, "dO2": 7.418, "LHV": 46.357},
         tol=0.003, source="Turns Tablo B.1 (C₃H₈ H_u 46 357 kJ/kg); elle: C₃H₈ + 7,5(O₂ + 3,76 N₂) → 3 CO₂ + 4 H₂O + "
                           "2,5 O₂ + 28,2 N₂; (H/Y)st = 5·4,76·28,851/44,097; O₂,k = 2,5/33,7"),
    Case("combustion", T("Hidrojen", "Hydrogen"), {"fuel": 5, "how": 0, "lam": 1.0, "RH": 0},
         {"AFst": 34.06, "LHV": 119.95, "HHV": 141.78},
         tol=0.003, source="Turns Tablo B.1 (H₂: H_u 119 950, H_o 141 780 kJ/kg); elle: (H/Y)st = 0,5·4,76·28,851/2,016"),
    Case("combustion", T("O₂ ölçümünden λ (metan, %3 O₂)", "λ from O₂ reading (methane, 3 % O₂)"),
         {"fuel": 1, "how": 1, "o2": 3.0, "RH": 0},
         {"lam": 1.14909, "dCO2": 10.061},
         tol=0.002, source="Elle: kuru gaz 1 + 7,52λ + 2(λ − 1) = 9,52λ − 1; 2(λ − 1)/(9,52λ − 1) = 0,03 → "
                           "λ = 1,97/1,7108; CO₂,k = 1/(9,52λ − 1)"),
    Case("flame_temp", T("Metan / hava, λ = 1, 298 K, 1 atm", "Methane / air, λ = 1, 298 K, 1 atm"),
         {"fuel": 1, "lam": 1.0, "Tf": 25, "Ta": 25, "RH": 0, "P": 101.325},
         {"TadK": 2226},
         tol=0.003, source="Turns, Tablo B.1: CH₄ adyabatik alev sıcaklığı 2226 K (denge)"),
    Case("flame_temp", T("Propan / hava, λ = 1", "Propane / air, λ = 1"),
         {"fuel": 2, "lam": 1.0, "Tf": 25, "Ta": 25, "RH": 0, "P": 101.325},
         {"TadK": 2267},
         tol=0.003, source="Turns, Tablo B.1: C₃H₈ 2267 K"),
    Case("flame_temp", T("Hidrojen / hava, λ = 1", "Hydrogen / air, λ = 1"),
         {"fuel": 5, "lam": 1.0, "Tf": 25, "Ta": 25, "RH": 0, "P": 101.325},
         {"TadK": 2383},
         tol=0.003, source="Turns, Tablo B.1: H₂ 2383 K"),
    Case("boiler_eff", T("Doğal gaz kazanı, Siegert", "Natural gas boiler, Siegert"),
         {"fuel": 0, "how": 1, "o2": 3.0, "Tg": 180, "Ta": 20, "co": 0, "qrad": 0, "RH": 0},
         {"qS": 7.3067}, tol=0.002,
         source="Elle, 1. BImSchV doğal gaz katsayıları A₂ = 0,66, B = 0,009: (180 − 20)·(0,66/18 + 0,009) = 7,307"),
]


# ================================================================ denetimler
def _chk_comb(v, r):
    out = []
    lam = r.get("lam", 1)
    if lam < 1.02:
        out.append((WARN, T("λ ≈ 1: gerçek kazanda CO oluşur; brülörler %10–30 hava fazlasıyla çalışır",
                            "λ ≈ 1: CO forms in real boilers; burners run with 10–30 % excess air")))
    elif lam > 2:
        out.append((WARN, T(f"Hava fazlası büyük (λ = {lam:.3g}): baca gazı kaybı artar",
                            f"Large excess air (λ = {lam:.3g}): flue gas loss rises")))
    else:
        out.append((OK, T(f"Hava fazlası olağan aralıkta (λ = {lam:.3g})", f"Excess air in normal range (λ = {lam:.3g})")))
    ta = r.get("Tacid")
    if isinstance(ta, float):
        out.append((WARN, T(f"Kükürtlü yakıt: baca gazı {ta:.0f} °C altına soğumamalı (asit yoğuşması, korozyon)",
                            f"Sulphur fuel: keep flue gas above {ta:.0f} °C (acid condensation, corrosion)")))
    return out


def _chk_flame(v, r):
    out = []
    if r.get("TadK", 0) > 2200:
        out.append((WARN, T("Alev 2200 K üstünde: ısıl NO (Zeldovich) hızla artar",
                            "Flame above 2200 K: thermal NO (Zeldovich) rises fast")))
    if v.get("lam", 1) < 1:
        out.append((WARN, T("Zengin karışım: CO ve H₂ yanmadan çıkar", "Rich mixture: CO and H₂ leave unburnt")))
    out.append((OK, T("Denge bileşimi: gerçek alevde NO, kalma süresi kısa olduğundan dengeden düşüktür",
                      "Equilibrium composition: real-flame NO is below equilibrium (short residence)")))
    return out


def _chk_boiler(v, r):
    out = []
    eta = r.get("eta", 0)
    if r.get("qA", 0) > 11:
        out.append((BAD, T(f"Baca gazı kaybı %{r['qA']:.3g}: kazan bakımı / ayarı gerekli (sınır tipik %9–11)",
                           f"Flue gas loss {r['qA']:.3g} %: service the boiler (typical limit 9–11 %)")))
    else:
        out.append((OK, T(f"Baca gazı kaybı %{r['qA']:.3g}", f"Flue gas loss {r['qA']:.3g} %")))
    if v.get("co", 0) > 1000:
        out.append((BAD, T("CO 1000 ppm üstünde: eksik yanma", "CO above 1000 ppm: incomplete combustion")))
    if v.get("Tg", 999) < r.get("Tdew", -100) and r.get("mc", 0) > 0:
        out.append((OK, T(f"Yoğuşma var ({r['mc']:.3g} kg su / kg yakıt): yoğuşmalı kazan, baca ve gider asite dayanıklı "
                          "olmalı", f"Condensing ({r['mc']:.3g} kg water / kg fuel): flue and drain must resist acid")))
    if eta > 100:
        out.append((OK, T("Alt ısıl değere göre %100'ün üstü: gizli ısı geri kazanılıyor",
                          "Above 100 % on LHV: latent heat is being recovered")))
    return out


CHECKS = {"combustion": _chk_comb, "flame_temp": _chk_flame, "boiler_eff": _chk_boiler}
_FUEL_GROUP = (T("Yakıt", "Fuel"), "fuel")
GROUPS = {
    "combustion": {"in": [_FUEL_GROUP, (T("Hava", "Air"), "how"), (T("Kükürt", "Sulphur"), "conv")],
                   "out": [(T("Denklem ve hava", "Equation and air"), "eq"), (T("Baca gazı", "Flue gas"), "Vfw"),
                           (T("Bileşim", "Composition"), "xCO2"), (T("Çiğ noktası", "Dew point"), "Tdew"),
                           (T("Isıl değer ve salım", "Heating value and emission"), "LHV")]},
    "flame_temp": {"in": [_FUEL_GROUP, (T("Koşullar", "Conditions"), "lam")],
                   "out": [(T("Sıcaklık", "Temperature"), "Tad"), (T("Denge bileşimi", "Equilibrium composition"), "xCO2"),
                           (T("Özellikler", "Properties"), "Mp")]},
    "boiler_eff": {"in": [_FUEL_GROUP, (T("Ölçüm", "Measurement"), "how"), (T("Kayıplar", "Losses"), "qrad"),
                          (T("Güç ve hava", "Output and air"), "Q")],
                   "out": [(T("Analiz", "Analysis"), "lam"), (T("Kayıplar", "Losses"), "qA"),
                           (T("Verim", "Efficiency"), "eta"), (T("Tüketim", "Consumption"), "mf")]},
}
