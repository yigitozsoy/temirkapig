"""Pistonlu içten yanmalı motorlar (module="engine"): test verisinden performans ve ısı bilançosu, tek bölgeli
kapalı çevrim benzetimi (Wiebe yanma yasası, Woschni ısı geçişi).

Gaz özellikleri ve yakıtlar thermochem.py'den (NASA polinomları, oluşum entalpisi dahil): yanma ısısı ayrıca
verilmez, yanmamış karışımdan yanmış ürünlere geçişte iç enerji farkından çıkar. Yanmış gaz tam yanma ürünü
(ayrışma yok); λ < 1'de su gazı dengesi. Kaynaklar: Heywood, Internal Combustion Engine Fundamentals (1988)
bölüm 2, 9, 12, 13; Ferguson & Kirkpatrick, Internal Combustion Engines (3. bas.) bölüm 2–4; Woschni (1967)."""
import dataclasses
import math

from . import thermochem as tc
from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN
from .combustion import F_ULT, fuel_inputs, fuel_of

T = lambda a, b: (a, b)  # noqa: E731
K0 = 273.15
R_AIR = 0.28705287                   # kJ/(kg·K), ICAO (doldurma verimi referans yoğunluğu)
LHV_CO = 282980.0                    # kJ/kmol, CO + ½O₂ → CO₂
LHV_H2 = 241826.0                    # kJ/kmol, H₂ + ½O₂ → H₂O (buhar)
PS = 0.73549875                      # kW / PS (metrik beygir gücü)
CYCLES = ((4, T("4 zamanlı", "four-stroke")), (2, T("2 zamanlı", "two-stroke")))
# sıvı yakıt buharının mol kütlesi ve c_p'si için temsilî tür (Heywood Ek D: benzin ≈ 110, motorin ≈ 200 kg/kmol)
VAPOR = {"gasoline": ("C8H18", 110.0), "diesel": ("C8H18", 200.0), "kerosene": ("C8H18", 170.0),
         "fueloil": ("C8H18", 300.0), "octane": ("C8H18", None), "ethanol": ("C2H5OH", None),
         "methanol": ("CH3OH", None)}


def geom_inputs(B=86.0, S=86.0, z=4, eps=10.5, n=5500):
    return [
        In("zt", "", T("Çevrim", "Cycle"), "", 4, choices=CYCLES),
        In("z", "z", T("Silindir sayısı", "Number of cylinders"), "", z, 1, 24, 0, 1),
        In("B", "D", T("Silindir çapı", "Bore"), "mm", B, 10, 1000, 2, 1),
        In("S", "s", T("Strok", "Stroke"), "mm", S, 10, 2000, 2, 1),
        In("eps", "ε", T("Sıkıştırma oranı", "Compression ratio"), "", eps, 2, 30, 2, 0.5),
        In("n", "n", T("Devir", "Engine speed"), "1/min", n, 100, 25000, 0, 100),
    ]


def geometry(v):
    """(D m, s m, A_p m², V_h m³ / silindir, V_c m³, n_R devir / çevrim)."""
    B, S = v["B"] / 1000, v["S"] / 1000
    if v["eps"] <= 1:
        raise CalcError("Sıkıştırma oranı 1'den büyük olmalı", "Compression ratio must exceed 1")
    Ap = math.pi * B * B / 4
    Vd = Ap * S
    return B, S, Ap, Vd, Vd / (v["eps"] - 1), (2 if round(v["zt"]) == 4 else 1)


def fmep_barnes_moss(n):
    """Toplam sürtünme ortalama basıncı (pompalama dahil, tam yük), bar. Barnes-Moss; Heywood (1988) bölüm 13.6:
    tfmep (kPa) = 97 + 15·(N/1000) + 5·(N/1000)², 4 zamanlı benzinli, 845–2000 cm³."""
    N = n / 1000
    return (97 + 15 * N + 5 * N * N) / 100


def engine_fuel(v):
    """Motor yakıtı: elementel analiz sıvı yakıt sayılır (biyodizel gibi); kütüphanedeki katı yakıtlar reddedilir."""
    fu = fuel_of(v)
    if round(v["fuel"]) == F_ULT:
        return dataclasses.replace(fu, kind="liquid")
    if fu.kind == "solid":
        raise CalcError("Katı yakıt pistonlu motorda kullanılmaz; sıvı ya da gaz yakıt seç",
                        "Solid fuels are not used in piston engines; pick a liquid or gaseous fuel")
    return fu


def otto_eta(eps, k=1.4):
    return 1 - eps ** (1 - k)


# ================================================================ performans ve ısı bilançosu
LOADS = ((0, T("Döndürme momenti", "Torque")), (1, T("Efektif güç", "Brake power")),
         (2, T("Ortalama efektif basınç", "Brake mean effective pressure")))
AIRS = ((0, T("Ölçülen hava debisi", "Measured air flow")), (1, T("λ (lambda sondası)", "λ (lambda sensor)")))


def _perf(v):
    B, S, Ap, Vd, Vc, nR = geometry(v)
    z, n = round(v["z"]), v["n"]
    VD = z * Vd
    ns = n / 60                                                  # 1/s
    cyc = ns / nR                                                # çevrim / s (silindir başına)
    how = round(v["load"])
    if how == 0:
        P = 2 * math.pi * ns * v["Tq"] / 1000
    elif how == 1:
        P = v["Pb"]
    else:
        P = v["bmep"] * 100 * VD * cyc                            # bar → kPa; kPa·m³/s = kW
    if P <= 0:
        raise CalcError("Güç pozitif olmalı", "Power must be positive")
    Tq = P * 1000 / (2 * math.pi * ns)
    bmep = P / (VD * cyc) / 100                                   # bar
    fm = v["fmep"] if v["fmep"] > 0 else fmep_barnes_moss(n)
    imep = bmep + fm
    Pi = imep * 100 * VD * cyc
    fu = engine_fuel(v)
    lhv = fu.lhv()
    mf = v["mf"]                                                 # kg/h
    if mf <= 0:
        raise CalcError("Yakıt debisi pozitif olmalı", "Fuel flow must be positive")
    AFst = tc.burn(fu, 1.0).m_air_st
    if round(v["air"]) == 0:
        ma = v["ma"]
        if ma <= 0:
            raise CalcError("Hava debisi pozitif olmalı", "Air flow must be positive")
        lam = ma / mf / AFst
    else:
        lam = v["lam"]
        ma = lam * AFst * mf
    rho = v["pin"] / (R_AIR * (v["Tin"] + K0))
    eta_v = ma / 3600 / (rho * VD * cyc)
    Qf = mf / 3600 * lhv * 1000                                  # kW
    eta_b = P / Qf
    # ısı bilançosu: egzoz duyulur ısısı emme sıcaklığına göre, eksik yanma (CO, H₂) kimyasal enerjisi
    Bx = tc.burn(fu, lam)
    Ti, Tx = v["Tin"] + K0, v["Tex"] + K0
    if Tx <= Ti:
        raise CalcError("Egzoz sıcaklığı emme sıcaklığından büyük olmalı", "Exhaust must be hotter than intake")
    qex = tc.mix_h(Bx.prod, Tx) - tc.mix_h(Bx.prod, Ti)            # kJ / kg yakıt
    qch = Bx.prod.get("CO", 0.0) * LHV_CO + Bx.prod.get("H2", 0.0) * LHV_H2
    Qex, Qch = qex * mf / 3600, qch * mf / 3600
    Qc = Qf - P - Qex - Qch
    return {
        "Vd": VD * 1000, "Vc": Vc * 1e6, "Sp": 2 * S * ns, "SB": S / B,
        "Pb": P, "PS": P / PS, "Tq": Tq, "bmep": bmep, "fmep": fm, "imep": imep, "Pi": Pi, "eta_m": 100 * bmep / imep,
        "bsfc": mf * 1000 / P, "eta_b": 100 * eta_b, "eta_i": 100 * eta_b * imep / bmep,
        "eta_o": 100 * otto_eta(v["eps"]),
        "AFst": AFst, "AF": ma / mf, "lam": lam, "ma_o": ma, "eta_v": 100 * eta_v,
        "mcyl": ma / 3600 / (cyc * z) * 1e6,
        "PL": P / (VD * 1000), "PA": P / (z * Ap) / 1000, "TL": Tq / (VD * 1000),
        "Qf": Qf, "Qex": Qex, "Qch": Qch, "Qc": Qc,
        "xex": 100 * Qex / Qf, "xch": 100 * Qch / Qf, "xc": 100 * Qc / Qf,
        "CO2": mf * Bx.b.get("C", 0.0) * tc.MW["CO2"] * 1000 / P,
        "_fuel": fu,
    }


PERF = Calc(
    "ice_perf", "engine", T("Motor performansı ve ısı bilançosu", "Engine performance and heat balance"),
    T("Dinamometre ölçümlerinden (moment ya da güç, yakıt ve hava debisi, egzoz sıcaklığı): efektif güç, ortalama "
      "efektif basınç, özgül yakıt tüketimi, verimler, doldurma verimi, hava / yakıt oranı ve λ, özgül güçler, "
      "CO₂ salımı. Isı bilançosu: yakıt enerjisi = efektif güç + egzoz (ürünlerin gerçek entalpisi) + eksik yanma "
      "+ soğutma ve diğer. Sürtünme ortalama basıncı girilmezse Barnes-Moss bağıntısı (benzinli, tam yük).",
      "From dynamometer data (torque or power, fuel and air flow, exhaust temperature): brake power, brake mean "
      "effective pressure, specific fuel consumption, efficiencies, volumetric efficiency, air–fuel ratio and λ, "
      "specific outputs, CO₂ emission. Heat balance: fuel energy = brake power + exhaust (true product enthalpy) + "
      "incomplete combustion + coolant and other. Friction mean effective pressure defaults to Barnes-Moss "
      "(spark ignition, full load)."),
    geom_inputs() + [
        In("load", "", T("Yük verisi", "Load data"), "", 0, choices=LOADS),
        In("Tq", "M_d", T("Döndürme momenti", "Torque"), "N·m", 180, 0, 1e6, 2, 5, show=lambda v: round(v["load"]) == 0),
        In("Pb", "P_e", T("Efektif güç", "Brake power"), "kW", 100, 0, 1e5, 2, 5, show=lambda v: round(v["load"]) == 1),
        In("bmep", "p_me", T("Ortalama efektif basınç", "Brake mean effective pressure"), "bar", 12, 0, 50, 2, 0.5,
           show=lambda v: round(v["load"]) == 2),
        In("fmep", "p_mr", T("Sürtünme ortalama basıncı (0: Barnes-Moss)", "Friction mean effective pressure "
                             "(0: Barnes-Moss)"), "bar", 0, 0, 10, 2, 0.1),
    ] + fuel_inputs(9, solid=False) + [
        In("mf", "ṁ_y", T("Yakıt debisi", "Fuel flow"), "kg/h", 27, 0, 1e5, 3, 0.5),
        In("air", "", T("Hava verisi", "Air data"), "", 0, choices=AIRS),
        In("ma", "ṁ_h", T("Hava debisi", "Air flow"), "kg/h", 370, 0, 1e6, 2, 5, show=lambda v: round(v["air"]) == 0),
        In("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", 1.0, 0.5, 10, 3, 0.02,
           show=lambda v: round(v["air"]) == 1),
        In("pin", "p_e", T("Emme basıncı (doldurma referansı)", "Intake pressure (reference)"), "kPa", 100, 1, 1000, 2, 1),
        In("Tin", "T_e", T("Emme sıcaklığı", "Intake temperature"), "°C", 25, -40, 200, 1, 5),
        In("Tex", "T_eg", T("Egzoz gazı sıcaklığı", "Exhaust gas temperature"), "°C", 700, 50, 1300, 0, 10),
    ],
    [
        Out("Vd", "V_H", T("Toplam silindir hacmi", "Total displacement"), "L", "z·π·D²/4·s"),
        Out("Vc", "V_c", T("Yanma odası hacmi (silindir başına)", "Clearance volume (per cylinder)"), "cm³",
            "V_h / (ε − 1)"),
        Out("Sp", "c_m", T("Ortalama piston hızı", "Mean piston speed"), "m/s", "2·s·n"),
        Out("SB", "s/D", T("Strok / çap", "Stroke / bore"), ""),
        Out("Pb", "P_e", T("Efektif güç", "Brake power"), "kW", "2π·n·M_d"),
        Out("PS", "P_e", T("Efektif güç (metrik beygir)", "Brake power (metric hp)"), "PS", "P_e / 0,7355"),
        Out("Tq", "M_d", T("Döndürme momenti", "Torque"), "N·m", "P_e / (2π·n)"),
        Out("bmep", "p_me", T("Ortalama efektif basınç", "Brake mean effective pressure"), "bar",
            "P_e·n_R / (V_H·n)"),
        Out("fmep", "p_mr", T("Sürtünme ortalama basıncı", "Friction mean effective pressure"), "bar",
            "97 + 15·(n/1000) + 5·(n/1000)² kPa"),
        Out("imep", "p_mi", T("Ortalama indike basınç", "Indicated mean effective pressure"), "bar", "p_me + p_mr"),
        Out("Pi", "P_i", T("İndike güç", "Indicated power"), "kW", "p_mi·V_H·n / n_R"),
        Out("eta_m", "η_m", T("Mekanik verim", "Mechanical efficiency"), "%", "p_me / p_mi"),
        Out("bsfc", "b_e", T("Özgül yakıt tüketimi", "Brake specific fuel consumption"), "g/kWh", "ṁ_y / P_e"),
        Out("eta_b", "η_e", T("Efektif verim", "Brake fuel conversion efficiency"), "%", "P_e / (ṁ_y·H_u)"),
        Out("eta_i", "η_i", T("İndike verim", "Indicated efficiency"), "%", "η_e / η_m"),
        Out("eta_o", "η_Otto", T("Hava standardı Otto verimi (karşılaştırma)", "Air-standard Otto efficiency "
                                 "(reference)"), "%", "1 − ε^(1 − k), k = 1,4"),
        Out("AFst", "(H/Y)_st", T("Stokiyometrik hava / yakıt", "Stoichiometric air–fuel ratio"), "kg/kg"),
        Out("AF", "H/Y", T("Hava / yakıt oranı", "Air–fuel ratio"), "kg/kg", "ṁ_h / ṁ_y"),
        Out("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", "(H/Y) / (H/Y)_st"),
        Out("ma_o", "ṁ_h", T("Hava debisi", "Air flow"), "kg/h"),
        Out("eta_v", "λ_d", T("Doldurma verimi (2 zamanlıda teslim oranı)", "Volumetric efficiency (delivery ratio "
                              "for two-stroke)"), "%", "n_R·ṁ_h / (ρ_e·V_H·n), ρ_e = p_e / (R·T_e)"),
        Out("mcyl", "m_h", T("Silindir başına çevrim havası", "Air per cylinder per cycle"), "mg"),
        Out("PL", "P_L", T("Litre gücü", "Specific power"), "kW/L", "P_e / V_H"),
        Out("PA", "P_A", T("Piston alanı başına güç", "Power per piston area"), "MW/m²", "P_e / (z·A_p)"),
        Out("TL", "M_L", T("Litre momenti", "Specific torque"), "N·m/L", "M_d / V_H"),
        Out("Qf", "Q̇_y", T("Yakıt enerjisi", "Fuel energy"), "kW", "ṁ_y·H_u"),
        Out("Qex", "Q̇_eg", T("Egzoz kaybı (duyulur)", "Exhaust loss (sensible)"), "kW",
            "ṁ_y·Σn_i·(h_i(T_eg) − h_i(T_e))"),
        Out("Qch", "Q̇_ey", T("Eksik yanma kaybı (CO, H₂)", "Incomplete combustion loss (CO, H₂)"), "kW",
            "ṁ_y·(n_CO·282,98 + n_H2·241,83) MJ/kmol"),
        Out("Qc", "Q̇_s", T("Soğutma ve diğer (fark)", "Coolant and other (balance)"), "kW",
            "Q̇_y − P_e − Q̇_eg − Q̇_ey"),
        Out("xex", "q_eg", T("Egzoz payı", "Exhaust share"), "%"),
        Out("xch", "q_ey", T("Eksik yanma payı", "Incomplete combustion share"), "%"),
        Out("xc", "q_s", T("Soğutma ve diğer payı", "Coolant and other share"), "%"),
        Out("CO2", "e_CO2", T("CO₂ salımı", "CO₂ emission"), "g/kWh", "ṁ_y·n_C·44,01 / P_e"),
    ],
    _perf,
    refs=("J. B. Heywood, Internal Combustion Engine Fundamentals, McGraw-Hill (1988), bölüm 2 ve 13",
          "DIN 70020 / ISO 1585 (motor gücü tanımları)", "McBride, Gordon, Reno, NASA TM-4513 (1993)"),
)


# ================================================================ tek bölgeli çevrim benzetimi
class _Gas:
    """Sabit bileşimli karışım, 1 kg: u(T) (oluşum dahil) ve c_v(T) 10 K aralıklı tablodan, R sabit."""
    T0, DT, N = 200.0, 10.0, 481                              # 200 … 5000 K

    def __init__(self, n, mass, extra=None, extra_n=0.0):
        self.R = tc.RU * (sum(n.values()) + extra_n) / mass
        self.u, self.cv = [], []
        for i in range(self.N):
            Tk = self.T0 + self.DT * i
            h = tc.mix_h(n, Tk) + (extra[0](Tk) if extra else 0.0)
            c = tc.mix_cp(n, Tk) + (extra[1](Tk) if extra else 0.0)
            self.u.append(h / mass - self.R * Tk)
            self.cv.append(c / mass - self.R)

    def at(self, Tk):
        x = (Tk - self.T0) / self.DT
        i = min(max(int(x), 0), self.N - 2)
        w = x - i
        return (self.u[i] + w * (self.u[i + 1] - self.u[i]), self.cv[i] + w * (self.cv[i + 1] - self.cv[i]))


def charge(fu, lam, xr):
    """1 kg yakıt için yanmamış ve yanmış gaz (_Gas) ve dolgu kütlesi. xr: artık gaz kütle oranı."""
    Bx = tc.burn(fu, lam)
    m_fresh = 1.0 + Bx.m_air
    r = xr / (1 - xr)                                           # artık gaz / taze dolgu
    mass = m_fresh * (1 + r)
    nu = {k: q for k, q in Bx.air.items() if q}
    for k, q in Bx.prod.items():
        nu[k] = nu.get(k, 0.0) + r * q
    extra, extra_n = None, 0.0
    if fu.mix:                                                  # gaz yakıt: gerçek türler
        tot, M = sum(fu.mix.values()), fu.M()
        for k, q in fu.mix.items():
            nu[k] = nu.get(k, 0.0) + q / tot / M
    else:                                                       # sıvı yakıt buharı: temsilî türün c_p'si
        sp, Mv = VAPOR.get(fu.key, ("C8H18", None))
        Ms = tc.MW[sp]
        h0, hs0 = fu.h(tc.T_REF), tc.h(sp, tc.T_REF)
        extra = (lambda Tk: h0 + (tc.h(sp, Tk) - hs0) / Ms, lambda Tk: tc.cp(sp, Tk) / Ms)
        extra_n = 1.0 / (Mv or Ms)
    nb = {k: q * (1 + r) for k, q in Bx.prod.items()}
    return _Gas(nu, mass, extra, extra_n), _Gas(nb, mass), mass, Bx


def wiebe(th, ths, dth, a, m):
    """(x_b, dx_b/dθ) normalize (0 … 1); θ derece."""
    if th <= ths:
        return 0.0, 0.0
    y = (th - ths) / dth
    e = math.exp(-a * y ** (m + 1))
    return 1 - e, a * (m + 1) * y ** m * e / dth


def wiebe_at(x, ths, dth, a, m):
    """x yanmış oranın krank açısı."""
    return ths + dth * (-math.log(1 - x) / a) ** (1 / (m + 1))


def simulate(v, burn=True, step=None):
    """BDC'den BDC'ye kapalı çevrim (θ = 0 üst ölü nokta). Döndürür: sözlük (eğriler ve integraller). Adım 0,25°;
    kısa yanmada yanma süresinin 1/40'ı (en az 0,02°)."""
    B, S, Ap, Vd, Vc, nR = geometry(v)
    a = S / 2
    l = v["l"] / 1000
    if l <= 1.2 * a:
        raise CalcError("Biyel boyu krank yarıçapının (s/2) en az 1,2 katı olmalı",
                        "Connecting rod must be at least 1.2 × crank radius (s/2)")
    if not 0 <= v["xr"] < 50:
        raise CalcError("Artık gaz oranı %0–50 olmalı", "Residual fraction must be 0–50 %")
    if v["dth"] <= 0:
        raise CalcError("Yanma süresi pozitif olmalı", "Combustion duration must be positive")
    if step is None:
        step = 360 / round(360 / min(0.25, max(v["dth"] / 40, 0.02)))
    fu = engine_fuel(v)
    lam = v["lam"]
    gu, gb, mass_pf, Bx = charge(fu, lam, v["xr"] / 100)
    T1, p1 = v["T1"] + K0, v["p1"]
    V1 = Vc + Vd
    m = p1 * V1 / (gu.R * T1)                                  # kg dolgu
    mfuel = m / mass_pf                                        # kg yakıt (taze)
    etac = v["etac"] / 100 if burn else 0.0
    ths, dth, wa, wm = v["ths"], v["dth"], v["wa"], v["wm"]
    Rl = l / a
    n = v["n"]
    Sp = 2 * S * n / 60
    Tw = v["Tw"] + K0
    Cw = v["Cw"]
    k_deg = math.pi / 180

    def vol(th):
        t = th * k_deg
        sn, cs = math.sin(t), math.cos(t)
        root = math.sqrt(Rl * Rl - sn * sn)
        V = Vc + Ap * a * (1 + Rl - cs - root)
        dV = Ap * a * sn * (1 + cs / root) * k_deg               # m³ / derece
        return V, dV

    def rhs(th, y):
        Tk = y[0]
        V, dV = vol(th)
        xb, dxb = wiebe(th, ths, dth, wa, wm)
        xb, dxb = etac * xb, etac * dxb
        uu, cvu = gu.at(Tk)
        ub, cvb = gb.at(Tk)
        R = (1 - xb) * gu.R + xb * gb.R
        p = m * R * Tk / V
        qw = 0.0
        if Cw > 0:
            if th >= ths and burn:
                pm = p1 * (V1 / V) ** 1.32
                w = 2.28 * Sp + 3.24e-3 * Vd * T1 / (p1 * V1) * max(p - pm, 0.0)
            else:
                w = 2.28 * Sp
            hc = Cw * 3.26 * B ** -0.2 * p ** 0.8 * Tk ** -0.55 * w ** 0.8          # W/(m²·K), p kPa
            A = 2 * Ap + 4 * V / B
            qw = hc * A * (Tk - Tw) / 1000 / (6 * n)                               # kJ / derece
        dT = (-p * dV - qw - m * (ub - uu) * dxb) / (m * ((1 - xb) * cvu + xb * cvb))
        return (dT, p * dV, qw), p, xb, V

    th, y = -180.0, [T1, 0.0, 0.0]
    N = int(round(360 / step))
    curve = []
    pmax = (0.0, 0.0)
    Tmax = 0.0
    dpmax, thdp = 0.0, 0.0
    p_prev = None
    for i in range(N + 1):
        k1, p, xb, V = rhs(th, y)
        if i % max(1, int(round(1 / step))) == 0:
            xbn, dxn = wiebe(th, ths, dth, wa, wm)
            curve.append((th, p, V, y[0], etac * xbn, etac * dxn * mfuel * fu.lhv() * 1000))   # kJ/derece
        if p > pmax[0]:
            pmax = (p, th)
        Tmax = max(Tmax, y[0])
        if p_prev is not None and (p - p_prev) / step > dpmax:
            dpmax, thdp = (p - p_prev) / step, th - step / 2
        p_prev = p
        if i == N:
            break
        h = step
        y2 = [y[j] + h / 2 * k1[j] for j in range(3)]
        k2 = rhs(th + h / 2, y2)[0]
        y3 = [y[j] + h / 2 * k2[j] for j in range(3)]
        k3 = rhs(th + h / 2, y3)[0]
        y4 = [y[j] + h * k3[j] for j in range(3)]
        k4 = rhs(th + h, y4)[0]
        y = [y[j] + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) for j in range(3)]
        th += h
        if not 150 < y[0] < 6000:
            raise CalcError("Benzetim ıraksadı (sıcaklık sınır dışı): girdileri denetle",
                            "Simulation diverged (temperature out of range): check the inputs")
    return {"m": m, "mf": mfuel, "W": y[1], "Qw": y[2], "pmax": pmax, "Tmax": Tmax, "dpmax": dpmax, "thdp": thdp,
            "T_end": y[0], "p_end": p, "curve": curve, "fuel": fu, "Vd": Vd, "nR": nR, "gu": gu, "gb": gb,
            "etac": etac, "V1": V1, "Vc": Vc}


def _sim(v):
    s = simulate(v)
    mot = simulate(v, burn=False, step=1.0)
    fu = s["fuel"]
    z, n = round(v["z"]), v["n"]
    Vd, nR = s["Vd"], s["nR"]
    cyc = n / 60 / nR
    Qfuel = s["mf"] * fu.lhv() * 1000                          # kJ / silindir / çevrim
    W = s["W"]
    imep = W / Vd / 100                                        # bar
    Pi = W * z * cyc
    fm = v["fmep"] if v["fmep"] > 0 else fmep_barnes_moss(n)
    bmep = imep - fm
    Pb = bmep * 100 * Vd * z * cyc
    mf_h = s["mf"] * z * cyc * 3600                            # kg/h
    ths, dth, a, m = v["ths"], v["dth"], v["wa"], v["wm"]
    r = {
        "pmax": s["pmax"][0] / 100, "thpk": s["pmax"][1], "Tmax": s["Tmax"], "dpmax": s["dpmax"] / 100,
        "thdp": s["thdp"],
        "CA10": wiebe_at(0.1, ths, dth, a, m), "CA50": wiebe_at(0.5, ths, dth, a, m),
        "CA90": wiebe_at(0.9, ths, dth, a, m),
        "pmot": mot["pmax"][0] / 100,
        "W": W * 1000, "imep": imep, "Pi": Pi, "eta_i": 100 * W / Qfuel, "Qw": 100 * s["Qw"] / Qfuel,
        "Tend": s["T_end"], "pend": s["p_end"] / 100,
        "mch": s["m"] * 1e6, "mfc": s["mf"] * 1e6,
        "fmep": fm, "bmep": bmep, "Pb": Pb, "Tq": Pb * 1000 / (2 * math.pi * n / 60) if Pb > 0 else 0.0,
        "bsfc": mf_h * 1000 / Pb if Pb > 0 else T("güç yok (p_me ≤ 0)", "no power (bmep ≤ 0)"),
        "eta_b": 100 * Pb / (mf_h / 3600 * fu.lhv() * 1000),
        "eta_o": 100 * otto_eta(v["eps"]),
        "_curve": s["curve"], "_mot": mot["curve"], "_V": (s["Vc"], s["V1"]),
    }
    return r


SIM = Calc(
    "ice_sim", "engine", T("Motor çevrimi benzetimi (Wiebe, Woschni)", "Engine cycle simulation (Wiebe, Woschni)"),
    T("Tek bölgeli kapalı çevrim: alt ölü noktadan alt ölü noktaya krank açısına göre enerji denklemi (RK4). Yanma "
      "Wiebe yasasıyla (başlangıç, süre, a, m); yanmamış karışım (yakıt buharı + hava + artık gaz) ve yanmış gaz "
      "NASA polinomlarından, ayrışma yok. Duvara ısı geçişi Woschni bağıntısıyla. Sonuç: basınç ve sıcaklık eğrisi, "
      "en yüksek basınç ve yeri, basınç artış hızı, CA10 / 50 / 90, brüt indike iş ve verim, duvar ısı kaybı; "
      "sürtünmeyle efektif güç ve özgül tüketim. Gaz değişimi (pompalama) sürtünmeye katılır.",
      "Single-zone closed cycle from BDC to BDC: crank-angle energy equation (RK4). Combustion by the Wiebe law "
      "(start, duration, a, m); unburned mixture (fuel vapour + air + residual) and burned gas from NASA polynomials, "
      "no dissociation. Wall heat transfer by Woschni. Results: pressure and temperature traces, peak pressure and "
      "its location, rate of pressure rise, CA10 / 50 / 90, gross indicated work and efficiency, wall heat loss; with "
      "friction, brake power and specific consumption. Gas exchange (pumping) is lumped into friction."),
    geom_inputs(n=3000) + [
        In("l", "l", T("Biyel boyu", "Connecting rod length"), "mm", 143, 10, 5000, 2, 1),
    ] + fuel_inputs(9, solid=False) + [
        In("lam", "λ", T("Hava fazlalık katsayısı", "Excess air ratio"), "", 1.0, 0.6, 5, 3, 0.05),
        In("p1", "p₁", T("Alt ölü noktada basınç", "Pressure at BDC"), "kPa", 100, 10, 1000, 2, 5),
        In("T1", "T₁", T("Alt ölü noktada sıcaklık", "Temperature at BDC"), "°C", 50, -30, 300, 1, 5),
        In("xr", "x_r", T("Artık gaz oranı (kütle)", "Residual gas fraction (mass)"), "%", 4, 0, 40, 1, 1),
        In("ths", "θ_y", T("Yanma başlangıcı (− : ÜÖN'den önce)", "Start of combustion (− : before TDC)"), "°KA",
           -20, -90, 60, 1, 1),
        In("dth", "Δθ_y", T("Yanma süresi", "Combustion duration"), "°KA", 50, 2, 180, 1, 5),
        In("wa", "a", T("Wiebe verim katsayısı", "Wiebe efficiency parameter"), "", 5.0, 1, 10, 2, 0.5),
        In("wm", "m", T("Wiebe biçim katsayısı", "Wiebe form factor"), "", 2.0, 0, 5, 2, 0.5),
        In("etac", "η_y", T("Yanma verimi", "Combustion efficiency"), "%", 98, 50, 100, 1, 1),
        In("Tw", "T_d", T("Silindir duvar sıcaklığı", "Cylinder wall temperature"), "°C", 180, 20, 600, 0, 10),
        In("Cw", "C_W", T("Woschni çarpanı (0: adyabatik)", "Woschni multiplier (0: adiabatic)"), "", 1.0, 0, 5, 2, 0.1),
        In("fmep", "p_mr", T("Sürtünme + pompalama (0: Barnes-Moss)", "Friction + pumping (0: Barnes-Moss)"), "bar",
           0, 0, 10, 2, 0.1),
    ],
    [
        Out("pmax", "p_maks", T("En yüksek basınç", "Peak pressure"), "bar"),
        Out("thpk", "θ_pmaks", T("En yüksek basıncın yeri", "Location of peak pressure"), "°KA"),
        Out("Tmax", "T_maks", T("En yüksek ortalama gaz sıcaklığı", "Peak mean gas temperature"), "K"),
        Out("dpmax", "(dp/dθ)_maks", T("En büyük basınç artış hızı", "Maximum rate of pressure rise"), "bar/°KA"),
        Out("thdp", "θ_dp", T("En büyük basınç artışının yeri", "Location of maximum pressure rise"), "°KA"),
        Out("CA10", "θ₁₀", T("%10 yanma", "10 % burned"), "°KA", "θ_y + Δθ_y·(−ln 0,9 / a)^(1/(m+1))"),
        Out("CA50", "θ₅₀", T("%50 yanma", "50 % burned"), "°KA", "θ_y + Δθ_y·(ln 2 / a)^(1/(m+1))"),
        Out("CA90", "θ₉₀", T("%90 yanma", "90 % burned"), "°KA"),
        Out("pmot", "p_mot", T("Yanmasız (motorlu) en yüksek basınç", "Motored peak pressure"), "bar"),
        Out("W", "W_i", T("Brüt indike iş (silindir, çevrim)", "Gross indicated work (cylinder, cycle)"), "J", "∮p·dV"),
        Out("imep", "p_mi", T("Brüt ortalama indike basınç", "Gross indicated mean effective pressure"), "bar",
            "W_i / V_h"),
        Out("Pi", "P_i", T("İndike güç", "Indicated power"), "kW", "W_i·z·n / n_R"),
        Out("eta_i", "η_i", T("Brüt indike verim", "Gross indicated efficiency"), "%", "W_i / (m_y·H_u)"),
        Out("Qw", "Q_d", T("Duvara ısı kaybı (yakıt enerjisinin)", "Wall heat loss (of fuel energy)"), "%",
            "∫h·A·(T − T_d)dt, h Woschni"),
        Out("Tend", "T_AÖN", T("Genişleme sonu sıcaklığı (AÖN)", "End of expansion temperature (BDC)"), "K"),
        Out("pend", "p_AÖN", T("Genişleme sonu basıncı (AÖN)", "End of expansion pressure (BDC)"), "bar"),
        Out("mch", "m_d", T("Silindirdeki dolgu", "Trapped charge"), "mg", "p₁·V₁ / (R·T₁)"),
        Out("mfc", "m_y", T("Çevrim başına yakıt (silindir)", "Fuel per cycle (cylinder)"), "mg"),
        Out("fmep", "p_mr", T("Sürtünme + pompalama", "Friction + pumping"), "bar"),
        Out("bmep", "p_me", T("Ortalama efektif basınç", "Brake mean effective pressure"), "bar", "p_mi − p_mr"),
        Out("Pb", "P_e", T("Efektif güç", "Brake power"), "kW", "p_me·V_H·n / n_R"),
        Out("Tq", "M_d", T("Döndürme momenti", "Torque"), "N·m"),
        Out("bsfc", "b_e", T("Özgül yakıt tüketimi", "Brake specific fuel consumption"), "g/kWh"),
        Out("eta_b", "η_e", T("Efektif verim", "Brake efficiency"), "%"),
        Out("eta_o", "η_Otto", T("Hava standardı Otto verimi (karşılaştırma)", "Air-standard Otto efficiency "
                                 "(reference)"), "%", "1 − ε^(1 − k), k = 1,4"),
    ],
    _sim,
    refs=("J. B. Heywood, Internal Combustion Engine Fundamentals (1988), bölüm 9.2 (Wiebe), 12.4 (Woschni), 13",
          "C. R. Ferguson, A. T. Kirkpatrick, Internal Combustion Engines, 3. bas. (2016), bölüm 2–4",
          "G. Woschni, SAE 670931 (1967)", "McBride, Gordon, Reno, NASA TM-4513 (1993)"),
)

CALCS = [PERF, SIM]


# ================================================================ doğrulama
CASES = [
    Case("ice_perf", T("4 silindirli benzinli, dinamometre noktası (elle)", "4-cylinder SI, dynamometer point (hand)"),
         {"zt": 4, "z": 4, "B": 86, "S": 86, "eps": 10.5, "n": 5500, "load": 0, "Tq": 180, "fmep": 0, "fuel": 9,
          "mf": 27, "air": 0, "ma": 370, "pin": 100, "Tin": 25},
         {"Vd": 1.99823, "Sp": 15.7667, "Pb": 103.673, "bmep": 11.3198, "fmep": 3.3075, "imep": 14.6273,
          "bsfc": 260.435, "eta_b": 31.2032, "AFst": 14.7146, "lam": 0.931301, "eta_v": 96.0438, "PL": 51.8822},
         tol=0.002,
         source="Elle (ayrı betik): V_H = 4·π·0,086²/4·0,086; P = 2π·(5500/60)·180; p_me = 2P/(V_H·n); "
                "Barnes-Moss p_mr = 97 + 15·5,5 + 5·5,5² kPa; b_e = 27/P; η_e = P/(ṁ_y·44,3 MJ/kg); "
                "(H/Y)_st = (0,855/12,011 + 0,145/(4·1,008))·(31,998 + 3,76·28,014) = 14,715; "
                "ρ = 100/(0,287 05·298,15), λ_d = 2·ṁ_h/(ρ·V_H·n)"),
    Case("ice_perf", T("Motorin, güçten ve λ'dan (elle)", "Diesel, from power and λ (hand)"),
         {"zt": 4, "z": 6, "B": 120, "S": 140, "eps": 17, "n": 1800, "load": 1, "Pb": 250, "fmep": 1.5, "fuel": 10,
          "mf": 52, "air": 1, "lam": 1.6, "pin": 250, "Tin": 45, "Tex": 450},
         {"Vd": 9.50018, "bmep": 17.5435, "imep": 19.0435, "bsfc": 208.0, "eta_b": 40.2504, "AFst": 14.5562,
          "AF": 23.2899, "Qf": 621.111},
         tol=0.002,
         source="Elle (ayrı betik): V_H = 6·π·0,12²/4·0,14; p_me = 2·250/(V_H·30) kPa; b_e = 52/250 kg/kWh; "
                "Q̇_y = 52/3600·43 MJ/kg; (H/Y)_st = (0,862/12,011 + 0,138/(4·1,008))·137,33, H/Y = 1,6·(H/Y)_st"),
    Case("ice_sim", T("Oktan, λ = 1: silindir dolgusu ve çevrim yakıtı (elle)",
                      "Octane, λ = 1: trapped charge and fuel per cycle (hand)"),
         {"fuel": 13, "lam": 1.0, "B": 86, "S": 86, "eps": 10.5, "p1": 100, "T1": 50, "xr": 4},
         {"mch": 620.454, "mfc": 37.1631},
         tol=0.001,
         source="Elle (ayrı betik): C₈H₁₈ + 12,5 (O₂ + 3,76 N₂); M_taze = 1830,9 / 60,5 = 30,264, M_ürün = 1830,9 / 64 "
                "= 28,608 g/mol; artık %4: M = 1 / (0,96/30,264 + 0,04/28,608) = 30,192, R = 275,38 J/(kg·K); "
                "V₁ = π/4·0,086²·0,086·10,5/9,5; m_d = 100 kPa·V₁ / (R·323,15 K) = 620,45 mg; "
                "m_y = 0,96·m_d·114,23/1830,9 = 37,163 mg"),
]


# ================================================================ denetimler
def _chk_perf(v, r):
    out = []
    sp = r["Sp"]
    if sp > 25:
        out.append((BAD, T(f"Ortalama piston hızı {sp:.3g} m/s > 25: yarış motoru sınırının üstü",
                           f"Mean piston speed {sp:.3g} m/s > 25: beyond racing-engine limits")))
    elif sp > 20:
        out.append((WARN, T(f"Ortalama piston hızı {sp:.3g} m/s: yüksek (binek motorlarında ≤ 20)",
                            f"Mean piston speed {sp:.3g} m/s: high (passenger engines ≤ 20)")))
    else:
        out.append((OK, T(f"Ortalama piston hızı {sp:.3g} m/s", f"Mean piston speed {sp:.3g} m/s")))
    if r["Qc"] < 0:
        out.append((BAD, T("Isı bilançosu kapanmıyor (soğutma payı negatif): yakıt debisi, güç ya da egzoz "
                           "sıcaklığı ölçümü tutarsız", "Heat balance does not close (negative coolant share): fuel "
                           "flow, power or exhaust temperature inconsistent")))
    if r["eta_i"] >= r["eta_o"]:
        out.append((BAD, T("İndike verim hava standardı Otto veriminden büyük: ölçüm hatası",
                           "Indicated efficiency exceeds air-standard Otto: measurement error")))
    if r["bmep"] > 30:
        out.append((WARN, T(f"p_me = {r['bmep']:.3g} bar: yalnız yüksek aşırı doldurmalı dizellerde",
                            f"bmep = {r['bmep']:.3g} bar: only highly boosted diesels")))
    if r["eta_v"] > 110 and v["pin"] <= 101.325:
        out.append((WARN, T("Doldurma verimi %110'un üstünde: emme basıncı olarak manifold basıncını gir",
                            "Volumetric efficiency above 110 %: enter manifold pressure as intake pressure")))
    if r["lam"] < 0.75 or r["lam"] > 8:
        out.append((WARN, T(f"λ = {r['lam']:.3g} olağan dışı", f"λ = {r['lam']:.3g} unusual")))
    return out


def _chk_sim(v, r):
    out = []
    if r["dpmax"] > 6:
        out.append((WARN, T(f"Basınç artış hızı {r['dpmax']:.3g} bar/°KA: sert yanma, gürültü (tipik ≤ 3–5)",
                            f"Rate of pressure rise {r['dpmax']:.3g} bar/°CA: harsh combustion, noise (typ. ≤ 3–5)")))
    ca = r["CA50"]
    if 5 <= ca <= 12:
        out.append((OK, T(f"CA50 = {ca:.3g}° ÜÖN sonrası: en iyi verim aralığında (≈ 8°)",
                          f"CA50 = {ca:.3g}° ATDC: near best efficiency (≈ 8°)")))
    else:
        out.append((WARN, T(f"CA50 = {ca:.3g}°: en iyi verim için 5–12° ÜÖN sonrası olmalı (ateşleme / püskürtme "
                            "zamanını değiştir)", f"CA50 = {ca:.3g}°: should be 5–12° ATDC for best efficiency "
                                                  "(adjust spark / injection timing)")))
    if r["thpk"] < 0:
        out.append((WARN, T("En yüksek basınç ÜÖN'den önce: piston sıkıştırmaya karşı çalışır",
                            "Peak pressure before TDC: piston works against compression")))
    if r["bmep"] <= 0:
        out.append((BAD, T("Sürtünme indike işten büyük: motor bu noktada güç vermez",
                           "Friction exceeds indicated work: no brake output at this point")))
    out.append((OK, T("Yanmış gazda ayrışma yok: en yüksek sıcaklık 100–200 K yüksek, verim birkaç puan iyimser",
                      "No dissociation in burned gas: peak temperature 100–200 K high, efficiency a few points "
                      "optimistic")))
    return out


CHECKS = {"ice_perf": _chk_perf, "ice_sim": _chk_sim}
_GEOM = (T("Motor", "Engine"), "zt")
_FUEL = (T("Yakıt", "Fuel"), "fuel")
GROUPS = {
    "ice_perf": {"in": [_GEOM, (T("Yük", "Load"), "load"), _FUEL, (T("Debi ve emme", "Flow and intake"), "mf")],
                 "out": [(T("Boyutlar", "Dimensions"), "Vd"), (T("Güç ve moment", "Power and torque"), "Pb"),
                         (T("Verimler", "Efficiencies"), "bsfc"), (T("Hava", "Air"), "AFst"),
                         (T("Özgül değerler", "Specific values"), "PL"),
                         (T("Isı bilançosu", "Heat balance"), "Qf")]},
    "ice_sim": {"in": [_GEOM, _FUEL, (T("Dolgu", "Charge"), "lam"), (T("Yanma", "Combustion"), "ths"),
                       (T("Isı geçişi ve sürtünme", "Heat transfer and friction"), "Tw")],
                "out": [(T("Basınç ve sıcaklık", "Pressure and temperature"), "pmax"),
                        (T("Yanma", "Combustion"), "CA10"), (T("İndike", "Indicated"), "pmot"),
                        (T("Efektif", "Brake"), "fmep")]},
}
