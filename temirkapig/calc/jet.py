"""Gaz türbinli jet motorları (module="engine"): turbojet (isteğe bağlı art yakıcı) ve ayrık lüleli turbofan, tasarım
noktası çevrim analizi.

İki gaz modeli:
- değişken c_p: hava ve yanma ürünleri NASA polinomlarından (thermochem), gerçek yakıt (kütüphane ya da özel);
  yanma odası enerji dengesi oluşum entalpileriyle, ürünler tam yanma bileşiminde (donmuş), λ ≥ 1;
- sabit c_p, iki bölge (Mattingly): kompresör tarafı c_pc, γ_c, türbin tarafı c_pt, γ_t, yakıt ısıl değeri h_PR.
Bileşen kayıpları Mattingly'deki gibi: giriş toplam basınç oranı (ses üstünde MIL-E-5008B), politropik verimler,
yanma verimi ve basınç kaybı, mekanik verim, lüle toplam basınç oranı. Yakınsak lüle tıkanırsa çıkış basıncı kritik
basınçtır (basınç itkisi). Atmosfer ISA (flight.isa). Kaynaklar: Mattingly, Elements of Propulsion (2. bas. 2006)
bölüm 7–8; Saravanamuttoo vd., Gas Turbine Theory (7. bas.) bölüm 3."""
import math

from . import thermochem as tc
from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN
from .combustion import fuel_inputs
from .flight import G0, isa
from .ice import engine_fuel

T = lambda a, b: (a, b)  # noqa: E731
MODELS = ((0, T("Değişken c_p (NASA polinomları, gerçek yakıt)", "Variable c_p (NASA polynomials, real fuel)")),
          (1, T("Sabit c_p, iki bölge (Mattingly)", "Constant c_p, two sections (Mattingly)")))
NOZZLES = ((0, T("Yakınsak (tıkanabilir)", "Convergent (may choke)")),
           (1, T("Yakınsak-ıraksak (tam genişleme)", "Convergent-divergent (fully expanded)")))
ONOFF = ((0, T("Yok", "Off")), (1, T("Var", "On")))


# ---------------------------------------------------------------- gazlar (1 kg)
class ConstGas:
    def __init__(self, cp, g):
        if cp <= 0 or g <= 1:
            raise CalcError("c_p pozitif, γ 1'den büyük olmalı", "c_p must be positive and γ above 1")
        self.c, self.g = cp, g
        self.R = cp * (g - 1) / g

    def h(self, Tk):
        return self.c * Tk

    def cp(self, Tk):
        return self.c

    def phi(self, Tk):
        return self.c * math.log(Tk)

    def T_h(self, h, guess=None):
        return h / self.c

    def T_phi(self, ph, guess=None):
        return math.exp(ph / self.c)

    def gamma(self, Tk):
        return self.g


class NasaGas:
    """Donmuş bileşimli ideal gaz karışımı; n = {tür: kmol / kg}. h oluşum dahil (kJ/kg), φ = Σn·s°(T)."""

    def __init__(self, n):
        self.n = {k: q for k, q in n.items() if q > 0}
        self.R = tc.RU * sum(self.n.values())

    def h(self, Tk):
        return tc.mix_h(self.n, Tk)

    def cp(self, Tk):
        return tc.mix_cp(self.n, Tk)

    def phi(self, Tk):
        return sum(q * tc.s0(k, Tk) for k, q in self.n.items())

    def _newton(self, f, df, guess):
        Tk = guess or 1000.0
        for _ in range(60):
            d = f(Tk) / df(Tk)
            Tk = min(max(Tk - d, 30.0), 8000.0)
            if abs(d) < 1e-9 * Tk:
                return Tk
        return Tk

    def T_h(self, h, guess=None):
        return self._newton(lambda t: self.h(t) - h, self.cp, guess)

    def T_phi(self, ph, guess=None):
        return self._newton(lambda t: self.phi(t) - ph, lambda t: self.cp(t) / t, guess)

    def gamma(self, Tk):
        c = self.cp(Tk)
        return c / (c - self.R)


_O2 = 1.0 / (tc.MW["O2"] + tc.N2_AIR * tc.MW["N2"])
AIR = NasaGas({"O2": _O2, "N2": tc.N2_AIR * _O2})


def s_rel(g, Tk, P, T0, P0):
    """Gazın (T0, P0)'a göre entropisi, kJ/(kg·K)."""
    return g.phi(Tk) - g.phi(T0) - g.R * math.log(P / P0)


# ---------------------------------------------------------------- yanma odası
class _Nasa:
    def __init__(self, fu):
        self.fu = fu
        self.lhv = fu.lhv() * 1000                                # kJ/kg
        self.fst = 1.0 / tc.burn(fu, 1.0).m_air_st
        self.air = AIR

    def prod(self, ftot):
        """1 kg havaya ftot kg yakıt yanınca ürünler, kmol (1 kg hava başına)."""
        P = tc.burn(self.fu, 1.0 / (ftot / self.fst)).prod
        return {k: q * ftot for k, q in P.items()}

    def gas(self, ftot):
        return NasaGas({k: q / (1 + ftot) for k, q in self.prod(ftot).items()})

    def burner(self, H_in, f0, Tout, eta, Tin):
        """1 kg hava başına giren entalpi H_in (kJ), önceden yanmış yakıt f0; Tout'a çıkmak için eklenen yakıt ve
        çıkış gazı."""
        hfu = self.fu.h(tc.T_REF) - (1 - eta) * self.lhv

        def g(fa):
            return tc.mix_h(self.prod(f0 + fa), Tout) - H_in - fa * hfu
        if Tout <= Tin:
            raise CalcError("Yanma çıkış sıcaklığı girişten büyük olmalı", "Burner exit must be hotter than inlet")
        lo, hi = 1e-12, self.fst - f0
        if g(hi) > 0:
            raise CalcError(f"{Tout:.0f} K stokiyometrik karışımla da erişilemez", f"{Tout:.0f} K is not reachable "
                            "even with a stoichiometric mixture")
        for _ in range(70):
            m = (lo + hi) / 2
            if g(m) > 0:
                lo = m
            else:
                hi = m
        fa = (lo + hi) / 2
        return fa, self.gas(f0 + fa)


class _Const:
    def __init__(self, v):
        self.air = ConstGas(v["cpc"], v["gc"])
        self.gt = ConstGas(v["cpt"], v["gt"])
        self.lhv = v["hpr"] * 1000
        self.fst = None

    def burner(self, H_in, f0, Tout, eta, Tin):
        if Tout <= Tin:
            raise CalcError("Yanma çıkış sıcaklığı girişten büyük olmalı", "Burner exit must be hotter than inlet")
        h = self.gt.h(Tout)
        den = eta * self.lhv - h
        if den <= 0:
            raise CalcError("Isıl değer bu sıcaklık için yetersiz", "Heating value too low for this temperature")
        fa = (h * (1 + f0) - H_in) / den
        return fa, self.gt


def nozzle(g, Tt, Pt, P0, conv):
    """(T, P, V, M) lüle çıkışında. conv: yakınsak lüle (tıkanırsa P > P0)."""
    if Pt <= P0 * (1 + 1e-9):
        raise CalcError("Lüle toplam basıncı ortam basıncının altında: itki yok (sıkıştırma oranını ya da hızı artır)",
                        "Nozzle total pressure below ambient: no thrust (raise pressure ratio or speed)")
    ht, pt = g.h(Tt), g.phi(Tt)

    def st(p):
        Tk = g.T_phi(pt - g.R * math.log(Pt / p), Tt * (p / Pt) ** 0.25)
        V = math.sqrt(max(2000 * (ht - g.h(Tk)), 0.0))
        return Tk, V, math.sqrt(g.gamma(Tk) * g.R * 1000 * Tk)
    Tk, V, a = st(P0)
    p = P0
    if conv and V > a:
        lo, hi = P0, Pt
        for _ in range(70):
            p = (lo + hi) / 2
            Tk, V, a = st(p)
            if V > a:
                lo = p
            else:
                hi = p
    return Tk, p, V, V / a


def _path(g, pts, T0, P0):
    return [(t, s_rel(g, t, p, T0, P0)) for t, p in pts]


def _poly(g, Ta, Pa, Pb, e, comp=True, n=14):
    """Politropik sıkıştırma (comp) ya da genişleme noktaları [(T, P)]."""
    out = []
    for i in range(n + 1):
        p = Pa * (Pb / Pa) ** (i / n)
        k = g.R / e if comp else g.R * e
        out.append((g.T_phi(g.phi(Ta) + k * math.log(p / Pa), Ta), p))
    return out


def _heat(ga, gb, Ta, Pa, Tb, Pb, T0, P0, n=14):
    """Yanma: sabit basınca yakın ısıtma eğrisi (gb gazıyla), başta ga'nın entropisine kaydırılmış."""
    sa = s_rel(ga, Ta, Pa, T0, P0)
    c0 = s_rel(gb, Ta, Pa, T0, P0)
    out = []
    for i in range(n + 1):
        w = i / n
        t, p = Ta + (Tb - Ta) * w, Pa + (Pb - Pa) * w
        out.append((t, s_rel(gb, t, p, T0, P0) + (sa - c0) * (1 - w)))
    return out


# ---------------------------------------------------------------- çevrim
def cycle(v, fan=False):
    gm = round(v["gm"])
    H, M0 = v["H"], v["M0"]
    if not -500 <= H <= 20000:
        raise CalcError("İrtifa −500 … 20 000 m olmalı (ISA)", "Altitude must be −500 … 20 000 m (ISA)")
    T0, P0, _ = isa(H, v["dT"])
    P0 /= 1000
    md = _Nasa(engine_fuel(v)) if gm == 0 else _Const(v)
    air = md.air
    a0 = math.sqrt(air.gamma(T0) * air.R * 1000 * T0)
    V0 = M0 * a0
    Tt0 = air.T_h(air.h(T0) + V0 * V0 / 2000, T0)
    Pt0 = P0 * math.exp((air.phi(Tt0) - air.phi(T0)) / air.R)
    eta_r = 1.0 if M0 <= 1 else 1 - 0.075 * (M0 - 1) ** 1.35
    Tt2, Pt2 = Tt0, v["pid"] * eta_r * Pt0
    for k in ("ec", "et", "pib", "pin", "etab", "etam", "pid"):
        if not 0 < v[k] <= 1:
            raise CalcError("Verimler ve basınç oranları (kayıplar) 0 … 1 olmalı",
                            "Efficiencies and loss pressure ratios must be 0 … 1")
    pic = v["pic"]
    if pic < 1:
        raise CalcError("Kompresör basınç oranı ≥ 1 olmalı", "Compressor pressure ratio must be ≥ 1")
    Pt3 = pic * Pt2
    Tt3 = air.T_phi(air.phi(Tt2) + air.R / v["ec"] * math.log(pic), Tt2 * pic ** 0.3)
    wc = air.h(Tt3) - air.h(Tt2)                                   # kJ / kg çekirdek havası
    alpha, wf = 0.0, 0.0
    if fan:
        alpha, pif = v["bpr"], v["pif"]
        if alpha < 0 or pif < 1 or not 0 < v["ef"] <= 1:
            raise CalcError("By-pass oranı ≥ 0, fan basınç oranı ≥ 1, fan verimi 0 … 1",
                            "Bypass ratio ≥ 0, fan pressure ratio ≥ 1, fan efficiency 0 … 1")
        if pif > pic:
            raise CalcError("Fan basınç oranı toplam basınç oranından büyük olamaz",
                            "Fan pressure ratio cannot exceed the overall pressure ratio")
        Pt13 = pif * Pt2
        Tt13 = air.T_phi(air.phi(Tt2) + air.R / v["ef"] * math.log(pif), Tt2)
        wf = alpha * (air.h(Tt13) - air.h(Tt2))
    Tt4, Pt4 = v["Tt4"], v["pib"] * Pt3
    f, g4 = md.burner(air.h(Tt3), 0.0, Tt4, v["etab"], Tt3)
    need = (wc + wf) / (v["etam"] * (1 + f))
    ht5 = g4.h(Tt4) - need
    Tt5 = g4.T_h(ht5, Tt4 * 0.75)
    if Tt5 < 0.3 * Tt4 or Tt5 < 150:
        raise CalcError("Türbin, kompresör ve fanı döndürmeye yetmiyor: T_t4'ü artır ya da basınç oranını düşür",
                        "Turbine cannot drive compressor and fan: raise T_t4 or lower the pressure ratio")
    pit = math.exp(-(g4.phi(Tt4) - g4.phi(Tt5)) / (v["et"] * g4.R))
    Pt5 = pit * Pt4
    ab = (not fan) and round(v["ab"]) == 1
    fab = 0.0
    if ab:
        Tt7 = v["Tt7"]
        if not 0 < v["piab"] <= 1 or not 0 < v["etaab"] <= 1:
            raise CalcError("Art yakıcı verimi ve basınç oranı 0 … 1", "Afterburner efficiency and pressure ratio 0 … 1")
        fab, g7 = md.burner((1 + f) * g4.h(Tt5), f, Tt7, v["etaab"], Tt5)
        Pt7 = v["piab"] * Pt5
    else:
        Tt7, Pt7, g7 = Tt5, Pt5, g4
    ft = f + fab
    Pt9 = v["pin"] * Pt7
    conv = round(v["noz"]) == 0
    T9, P9, V9, M9 = nozzle(g7, Tt7, Pt9, P0, conv)
    Fc = (1 + ft) * V9 - V0 + (1 + ft) * g7.R * 1000 * T9 / V9 * (1 - P0 / P9)          # N / (kg/s çekirdek)
    r = {}
    Ff = 0.0
    if fan:
        Pt19 = v["pifn"] * Pt13
        T19, P19, V19, M19 = nozzle(air, Tt13, Pt19, P0, conv)
        Ff = alpha * (V19 - V0 + air.R * 1000 * T19 / V19 * (1 - P0 / P19))
        r.update(Tt13=Tt13, Pt13=Pt13, T19=T19, P19=P19, V19=V19, M19=M19)
    Fs = (Fc + Ff) / (1 + alpha)
    if Fs <= 0:
        raise CalcError("İtki sıfır ya da negatif: bu uçuş hızında motor sürükleme yapıyor",
                        "Thrust zero or negative: the engine produces drag at this flight speed")
    ma = v["ma"]
    if ma <= 0:
        raise CalcError("Hava debisi pozitif olmalı", "Air flow must be positive")
    mc = ma / (1 + alpha)
    F = Fs * ma                                                     # N
    mf = ft * mc                                                    # kg/s
    S = mf / F                                                      # kg/(N·s)
    Ve9 = (Fc + V0) / (1 + ft)                                      # etkin çıkış hızları
    dke = ((1 + ft) * Ve9 ** 2 - (1 + alpha) * V0 ** 2) / 2         # J / kg çekirdek
    if fan:
        Ve19 = Ff / alpha + V0 if alpha > 0 else V0
        dke += alpha * Ve19 ** 2 / 2
    q = ft * md.lhv * 1000
    r.update({
        "T0": T0, "P0": P0, "a0": a0, "V0": V0, "Tt2": Tt2, "Pt2": Pt2, "Tt3": Tt3, "Pt3": Pt3, "wc": wc,
        "f": f, "Tt5": Tt5, "Pt5": Pt5, "pit": pit, "fab": fab, "Tt7": Tt7, "ft": ft,
        "T9": T9, "P9": P9, "V9": V9, "M9": M9, "A9": mc * (1 + ft) / (P9 / (g7.R * T9) * V9),
        "Fs": Fs, "F": F / 1000, "mf": mf * 3600, "S": S * 1e6, "Sh": S * G0 * 3600,
        "eta_th": 100 * dke / q, "eta_p": 100 * Fs * (1 + alpha) * V0 / dke if dke > 0 else 0.0,
        "eta_o": 100 * Fs * (1 + alpha) * V0 / q,
        "Fc": Fc * mc / 1000, "Ff": Ff * mc / 1000, "mc": mc,
    })
    if fan:
        r["A19"] = mc * alpha / (r["P19"] / (air.R * r["T19"]) * r["V19"])
        r["Ffr"] = 100 * Ff / (Fc + Ff)
    # T–s yolu (diyagram)
    core = [(T0, 0.0), (Tt0, 0.0), (Tt2, s_rel(air, Tt2, Pt2, T0, P0))]
    core += _path(air, _poly(air, Tt2, Pt2, Pt3, v["ec"]), T0, P0)
    core += _heat(air, g4, Tt3, Pt3, Tt4, Pt4, T0, P0)
    core += _path(g4, _poly(g4, Tt4, Pt4, Pt5, v["et"], comp=False), T0, P0)
    if ab:
        core += _heat(g4, g7, Tt5, Pt5, Tt7, Pt7, T0, P0)
    s9 = s_rel(g7, Tt7, Pt9, T0, P0)
    core += [(Tt7, s9), (T9, s9)]
    st = [("0", T0, 0.0), ("2", Tt2, s_rel(air, Tt2, Pt2, T0, P0)), ("3", Tt3, s_rel(air, Tt3, Pt3, T0, P0)),
          ("4", Tt4, s_rel(g4, Tt4, Pt4, T0, P0)), ("5", Tt5, s_rel(g4, Tt5, Pt5, T0, P0))]
    if ab:
        st.append(("7", Tt7, s_rel(g7, Tt7, Pt7, T0, P0)))
    st.append(("9", T9, s9))
    fanp = []
    if fan:
        fanp = _path(air, _poly(air, Tt2, Pt2, Pt13, v["ef"]), T0, P0)
        s19 = s_rel(air, Tt13, Pt19, T0, P0)
        fanp += [(Tt13, s19), (r["T19"], s19)]
        st += [("13", Tt13, s_rel(air, Tt13, Pt13, T0, P0)), ("19", r["T19"], s19)]
    r.update(_core=core, _fan=fanp, _st=st, _ab=ab, _choked=conv and P9 > P0 * 1.0001)
    return r


# ---------------------------------------------------------------- girdiler
def _nasa(v):
    return round(v["gm"]) == 0


def _wrap(inputs):
    """Yakıt girdilerini yalnız değişken c_p modelinde göster."""
    for i in inputs:
        old = i.show
        i.show = (lambda v, o=old: _nasa(v) and (o is None or o(v)))
    return inputs


def _common(H, M0, ma, pic, Tt4, noz):
    const = lambda v: not _nasa(v)  # noqa: E731
    return [
        In("gm", "", T("Gaz modeli", "Gas model"), "", 0, choices=MODELS),
        In("H", "H", T("Uçuş irtifası (ISA)", "Flight altitude (ISA)"), "m", H, -500, 20000, 0, 500),
        In("dT", "ΔT", T("ISA sıcaklık sapması", "ISA temperature deviation"), "K", 0, -60, 60, 1, 5),
        In("M0", "M₀", T("Uçuş Mach sayısı", "Flight Mach number"), "", M0, 0, 4, 3, 0.05),
        In("ma", "ṁ₀", T("Toplam hava debisi", "Total air flow"), "kg/s", ma, 0.01, 5000, 2, 5),
        In("pic", "π_K", T("Toplam basınç oranı (kompresör)", "Overall pressure ratio (compressor)"), "", pic, 1, 80,
           2, 1),
        In("Tt4", "T_t4", T("Türbin giriş sıcaklığı", "Turbine inlet temperature"), "K", Tt4, 600, 2400, 0, 25),
    ] + _wrap(fuel_inputs(11, solid=False)) + [
        In("hpr", "h_PR", T("Yakıt ısıl değeri", "Fuel heating value"), "MJ/kg", 42.8, 1, 150, 2, 0.5, show=const),
        In("cpc", "c_pc", T("Kompresör tarafı c_p", "Compressor side c_p"), "kJ/(kg·K)", 1.004, 0.5, 20, 3, 0.01,
           show=const),
        In("gc", "γ_c", T("Kompresör tarafı γ", "Compressor side γ"), "", 1.4, 1.01, 1.7, 3, 0.01, show=const),
        In("cpt", "c_pt", T("Türbin tarafı c_p", "Turbine side c_p"), "kJ/(kg·K)", 1.239, 0.5, 20, 3, 0.01, show=const),
        In("gt", "γ_t", T("Türbin tarafı γ", "Turbine side γ"), "", 1.3, 1.01, 1.7, 3, 0.01, show=const),
        In("pid", "π_d", T("Giriş toplam basınç oranı (ses altı)", "Inlet total pressure ratio (subsonic)"), "", 0.98,
           0.5, 1, 3, 0.01),
        In("ec", "e_K", T("Kompresör politropik verimi", "Compressor polytropic efficiency"), "", 0.90, 0.5, 1, 3, 0.01),
        In("pib", "π_b", T("Yanma odası toplam basınç oranı", "Burner total pressure ratio"), "", 0.96, 0.5, 1, 3, 0.01),
        In("etab", "η_b", T("Yanma verimi", "Combustion efficiency"), "", 0.99, 0.5, 1, 3, 0.01),
        In("et", "e_T", T("Türbin politropik verimi", "Turbine polytropic efficiency"), "", 0.90, 0.5, 1, 3, 0.01),
        In("etam", "η_m", T("Mekanik verim", "Mechanical efficiency"), "", 0.99, 0.5, 1, 3, 0.01),
        In("pin", "π_n", T("Lüle toplam basınç oranı", "Nozzle total pressure ratio"), "", 0.98, 0.5, 1, 3, 0.01),
        In("noz", "", T("Lüle", "Nozzle"), "", noz, choices=NOZZLES),
    ]


_TS = T("Toplam sıcaklık", "Total temperature")
_TP = T("Toplam basınç", "Total pressure")


def _outs_head(fan=False):
    fanout = [
        Out("Tt13", "T_t13", T("Fan çıkışı toplam sıcaklık", "Fan exit total temperature"), "K",
            "φ(T_t13) = φ(T_t2) + R/e_F·ln π_F"),
        Out("Pt13", "P_t13", T("Fan çıkışı toplam basınç", "Fan exit total pressure"), "kPa", "π_F·P_t2"),
    ] if fan else []
    return [
        Out("T0", "T₀", T("Ortam sıcaklığı", "Ambient temperature"), "K", "ISA"),
        Out("P0", "P₀", T("Ortam basıncı", "Ambient pressure"), "kPa", "ISA"),
        Out("V0", "V₀", T("Uçuş hızı", "Flight speed"), "m/s", "M₀·√(γRT₀)"),
        Out("Tt2", "T_t2", T("Kompresör girişi toplam sıcaklık", "Compressor inlet total temperature"), "K",
            "h(T_t2) = h(T₀) + V₀²/2"),
        Out("Pt2", "P_t2", T("Kompresör girişi toplam basınç", "Compressor inlet total pressure"), "kPa",
            "π_d·η_r·P₀·exp((φ(T_t2) − φ(T₀))/R)"),
        Out("Tt3", "T_t3", T("Kompresör çıkışı toplam sıcaklık", "Compressor exit total temperature"), "K",
            "φ(T_t3) = φ(T_t2) + R/e_K·ln π_K"),
        Out("Pt3", "P_t3", T("Kompresör çıkışı toplam basınç", "Compressor exit total pressure"), "kPa", "π_K·P_t2"),
        Out("wc", "w_K", T("Kompresör işi (çekirdek havası)", "Compressor work (core air)"), "kJ/kg", "h_t3 − h_t2"),
    ] + fanout + [
        Out("f", "f", T("Yakıt / hava oranı (yanma odası)", "Fuel–air ratio (burner)"), "",
            "(1 + f)·h_ü(T_t4) = h_h(T_t3) + f·(h_y − (1 − η_b)·H_u)"),
    ]


def _outs_noz():
    return [
        Out("T9", "T₉", T("Lüle çıkışı statik sıcaklık", "Nozzle exit static temperature"), "K"),
        Out("P9", "P₉", T("Lüle çıkışı statik basınç", "Nozzle exit static pressure"), "kPa",
            "yakınsak lüle tıkanırsa kritik basınç"),
        Out("V9", "V₉", T("Lüle çıkış hızı", "Nozzle exit velocity"), "m/s", "√(2·(h_t9 − h₉))"),
        Out("M9", "M₉", T("Lüle çıkış Mach sayısı", "Nozzle exit Mach number"), ""),
        Out("A9", "A₉", T("Lüle çıkış alanı", "Nozzle exit area"), "m²", "ṁ₉ / (ρ₉·V₉)"),
    ]


def _outs_thrust(fan=False):
    extra = [
        Out("Fc", "F_ç", T("Çekirdek itkisi", "Core thrust"), "kN"),
        Out("Ff", "F_F", T("Fan itkisi", "Fan thrust"), "kN", "α·(V₁₉ − V₀ + R·T₁₉/V₁₉·(1 − P₀/P₁₉))"),
        Out("Ffr", "F_F/F", T("Fan itkisinin payı", "Fan share of thrust"), "%"),
    ] if fan else []
    return [
        Out("Fs", "F/ṁ₀", T("Özgül itki", "Specific thrust"), "N·s/kg",
            "(1 + f)·V₉ − V₀ + (1 + f)·R·T₉/V₉·(1 − P₀/P₉)"),
        Out("F", "F", T("İtki", "Thrust"), "kN", "ṁ₀·F/ṁ₀"),
    ] + extra + [
        Out("mf", "ṁ_y", T("Yakıt debisi", "Fuel flow"), "kg/h"),
        Out("S", "S", T("Özgül yakıt tüketimi (TSFC)", "Thrust specific fuel consumption"), "g/(kN·s)", "ṁ_y / F"),
        Out("Sh", "S", T("Özgül yakıt tüketimi", "Thrust specific fuel consumption"), "kg/(kgf·h)",
            "= lb/(lbf·h)"),
        Out("eta_th", "η_ı", T("Isıl verim", "Thermal efficiency"), "%", "Δ(ṁV_e²/2) / (ṁ_y·H_u), V_e etkin hız"),
        Out("eta_p", "η_p", T("İtki (sevk) verimi", "Propulsive efficiency"), "%", "F·V₀ / Δ(ṁV_e²/2)"),
        Out("eta_o", "η_0", T("Toplam verim", "Overall efficiency"), "%", "F·V₀ / (ṁ_y·H_u) = η_ı·η_p"),
    ]


def _turbine_outs():
    return [
        Out("Tt5", "T_t5", T("Türbin çıkışı toplam sıcaklık", "Turbine exit total temperature"), "K",
            "η_m·(1 + f)·(h_t4 − h_t5) = w_K (+ w_F)"),
        Out("Pt5", "P_t5", T("Türbin çıkışı toplam basınç", "Turbine exit total pressure"), "kPa", "π_T·π_b·P_t3"),
        Out("pit", "π_T", T("Türbin basınç oranı", "Turbine pressure ratio"), "",
            "exp(−(φ(T_t4) − φ(T_t5))/(e_T·R))"),
    ]


def _tj(v):
    return {k: x for k, x in cycle(v).items() if k not in ("Fc", "Ff", "mc")}


TURBOJET = Calc(
    "turbojet", "engine", T("Turbojet çevrimi", "Turbojet cycle"),
    T("Tek akışlı gaz türbinli jet motorunun tasarım noktası: ISA'da uçuş koşulu, giriş, kompresör, yanma odası, "
      "kompresörü döndüren türbin, isteğe bağlı art yakıcı, lüle. İtki, özgül itki, özgül yakıt tüketimi, ısıl / "
      "itki / toplam verim, istasyonlarda toplam sıcaklık ve basınç, T–s diyagramı.",
      "Design point of a single-stream gas turbine jet engine: flight condition in ISA, inlet, compressor, burner, "
      "turbine driving the compressor, optional afterburner, nozzle. Thrust, specific thrust, TSFC, thermal / "
      "propulsive / overall efficiency, station total temperatures and pressures, T–s diagram."),
    _common(0, 0.0, 50, 12, 1400, 0) + [
        In("ab", "", T("Art yakıcı", "Afterburner"), "", 0, choices=ONOFF),
        In("Tt7", "T_t7", T("Art yakıcı çıkış sıcaklığı", "Afterburner exit temperature"), "K", 2000, 800, 2600, 0, 25,
           show=lambda v: round(v["ab"]) == 1),
        In("piab", "π_AB", T("Art yakıcı toplam basınç oranı", "Afterburner total pressure ratio"), "", 0.94, 0.5, 1,
           3, 0.01, show=lambda v: round(v["ab"]) == 1),
        In("etaab", "η_AB", T("Art yakıcı yanma verimi", "Afterburner combustion efficiency"), "", 0.95, 0.5, 1, 3,
           0.01, show=lambda v: round(v["ab"]) == 1),
    ],
    _outs_head() + _turbine_outs() + [
        Out("fab", "f_AB", T("Art yakıcı yakıt / hava oranı", "Afterburner fuel–air ratio"), ""),
        Out("ft", "f_top", T("Toplam yakıt / hava oranı", "Total fuel–air ratio"), "", "f + f_AB"),
    ] + _outs_noz() + _outs_thrust(),
    _tj,
    refs=("J. D. Mattingly, Elements of Propulsion: Gas Turbines and Rockets, AIAA (2006), bölüm 7",
          "H. I. H. Saravanamuttoo vd., Gas Turbine Theory, 7. bas., bölüm 3",
          "MIL-E-5008B (giriş basınç kazanımı)", "ICAO Doc 7488/3 (ISA)", "McBride, Gordon, Reno, NASA TM-4513 (1993)"),
)


def _tf(v):
    return {k: x for k, x in cycle(v, fan=True).items() if k not in ("fab", "Tt7")}


TURBOFAN = Calc(
    "turbofan", "engine", T("Turbofan çevrimi (ayrık lüleler)", "Turbofan cycle (separate exhausts)"),
    T("İki akışlı motorun tasarım noktası: fan by-pass havasını sıkıştırır, çekirdek akış kompresör, yanma odası ve "
      "türbinden geçer; türbin kompresörü ve fanı döndürür; iki ayrı lüle. By-pass oranı, fan ve toplam basınç oranı, "
      "türbin giriş sıcaklığı → itki, çekirdek / fan itkisi, özgül yakıt tüketimi, verimler, T–s diyagramı.",
      "Design point of a two-stream engine: the fan compresses the bypass air, the core passes compressor, burner and "
      "turbine; the turbine drives compressor and fan; two separate nozzles. Bypass ratio, fan and overall pressure "
      "ratio, turbine inlet temperature → thrust, core / fan thrust, TSFC, efficiencies, T–s diagram."),
    _common(10700, 0.8, 150, 30, 1500, 0) + [
        In("bpr", "α", T("By-pass oranı", "Bypass ratio"), "", 5.5, 0, 20, 2, 0.5),
        In("pif", "π_F", T("Fan basınç oranı", "Fan pressure ratio"), "", 1.6, 1, 5, 3, 0.05),
        In("ef", "e_F", T("Fan politropik verimi", "Fan polytropic efficiency"), "", 0.89, 0.5, 1, 3, 0.01),
        In("pifn", "π_fn", T("Fan lülesi toplam basınç oranı", "Fan nozzle total pressure ratio"), "", 0.99, 0.5, 1, 3,
           0.01),
    ],
    _outs_head(True) + _turbine_outs() + [
        Out("ft", "f_top", T("Yakıt / çekirdek havası", "Fuel / core air"), ""),
        Out("mc", "ṁ_ç", T("Çekirdek hava debisi", "Core air flow"), "kg/s", "ṁ₀ / (1 + α)"),
        Out("T19", "T₁₉", T("Fan lülesi çıkış sıcaklığı", "Fan nozzle exit temperature"), "K"),
        Out("P19", "P₁₉", T("Fan lülesi çıkış basıncı", "Fan nozzle exit pressure"), "kPa"),
        Out("V19", "V₁₉", T("Fan lülesi çıkış hızı", "Fan nozzle exit velocity"), "m/s"),
        Out("M19", "M₁₉", T("Fan lülesi çıkış Mach sayısı", "Fan nozzle exit Mach number"), ""),
        Out("A19", "A₁₉", T("Fan lülesi çıkış alanı", "Fan nozzle exit area"), "m²"),
    ] + _outs_noz() + _outs_thrust(True),
    _tf,
    refs=("J. D. Mattingly, Elements of Propulsion: Gas Turbines and Rockets, AIAA (2006), bölüm 7–8",
          "H. I. H. Saravanamuttoo vd., Gas Turbine Theory, 7. bas., bölüm 3", "ICAO Doc 7488/3 (ISA)",
          "McBride, Gordon, Reno, NASA TM-4513 (1993)"),
)

CALCS = [TURBOJET, TURBOFAN]

_MAT = {"gm": 1, "hpr": 42.8, "cpc": 1.004, "gc": 1.4, "cpt": 1.239, "gt": 1.3}
_SRC = ("Elle (ayrı betik), Mattingly'nin τ–π bağıntılarıyla (Elements of Propulsion denk. 7.52 ve 8.52 dizisi): "
        "τ_r = 1 + (γ_c − 1)/2·M₀², τ_λ = c_pt·T_t4/(c_pc·T₀), τ_K = π_K^((γ_c−1)/(γ_c·e_K)), "
        "f = (τ_λ − τ_r·τ_K)/(η_b·h_PR/(c_pc·T₀) − τ_λ), τ_T = 1 − τ_r·(τ_K − 1 + α(τ_F − 1))/(η_m(1 + f)τ_λ), "
        "π_T = τ_T^(γ_t/((γ_t−1)·e_T)); ")
CASES = [
    Case("turbojet", T("Mattingly modeli: M₀ = 2, 11 km, yakınsak-ıraksak", "Mattingly model: M₀ = 2, 11 km, con-di"),
         dict(_MAT, H=11000, M0=2, pic=10, Tt4=1800, noz=1),
         {"Tt3": 810.012, "Pt3": 1605.26, "f": 0.0352986, "Tt5": 1467.91, "pit": 0.374575, "V9": 1380.87,
          "M9": 2.71017, "T9": 698.421, "Fs": 839.673, "S": 42.0385}, tol=1e-4,
         source=_SRC + "P₉ = P₀, η_r = 1 − 0,075(M₀ − 1)^1,35; ISA 11 km: 216,65 K, 22,632 kPa"),
    Case("turbojet", T("Mattingly modeli: deniz seviyesi statik, tıkalı yakınsak lüle",
                       "Mattingly model: sea-level static, choked convergent nozzle"),
         dict(_MAT, H=0, M0=0, pic=12, Tt4=1400, noz=0),
         {"f": 0.0270165, "Tt5": 1124.22, "P9": 212.74, "T9": 977.579, "V9": 602.799, "Fs": 868.487, "F": 43.4243,
          "S": 31.1075}, tol=1e-4,
         source=_SRC + "tıkalı lüle: P_t9/P₉ = ((γ_t + 1)/2)^(γ_t/(γ_t − 1)), M₉ = 1, basınç itkisi "
                       "(1 + f)·R_t·T₉/V₉·(1 − P₀/P₉)"),
    Case("turbojet", T("Mattingly modeli: art yakıcı, M₀ = 1,5, 9 km", "Mattingly model: afterburner, M₀ = 1.5, 9 km"),
         dict(_MAT, H=9000, M0=1.5, pic=15, Tt4=1700, noz=1, ab=1, Tt7=2100),
         {"f": 0.0326947, "fab": 0.0255374, "Tt5": 1340.41, "V9": 1551.59, "Fs": 1186.41, "S": 49.0827}, tol=1e-4,
         source=_SRC + "art yakıcı: f_AB = (1 + f)(τ_λAB − τ_λ·τ_T)/(η_AB·h_PR/(c_pc·T₀) − τ_λAB), "
                       "τ_λAB = c_pt·T_t7/(c_pc·T₀); ISA 9 km: 229,65 K, 30,742 kPa"),
    Case("turbofan", T("Mattingly modeli: seyir, α = 5,5, yakınsak-ıraksak", "Mattingly model: cruise, α = 5.5, con-di"),
         dict(_MAT, noz=1),
         {"Tt13": 286.739, "Tt3": 725.916, "f": 0.027884, "Tt5": 942.416, "pit": 0.106693, "V9": 827.481,
          "V19": 354.406, "Fc": 14.1582, "Ff": 14.8971, "Fs": 193.702, "S": 22.1467}, tol=1e-4,
         source=_SRC + "fan lülesi: T₁₉/T₀ = τ_r·τ_F/(P_t19/P₁₉)^((γ_c−1)/γ_c); H = 10 700 m, M₀ = 0,8, "
                       "π_K = 30, π_F = 1,6, T_t4 = 1500 K"),
    Case("turbofan", T("Mattingly modeli: seyir, iki lüle de tıkalı", "Mattingly model: cruise, both nozzles choked"),
         dict(_MAT, noz=0),
         {"P9": 58.2393, "V9": 551.911, "P19": 29.6555, "V19": 309.778, "Fs": 189.602, "S": 22.6255}, tol=1e-4,
         source=_SRC + "tıkalı lüleler: çekirdekte γ_t, fanda γ_c ile kritik basınç oranı"),
]


# ================================================================ denetimler
def _chk(v, r):
    out = []
    t4 = v["Tt4"]
    if t4 > 1900:
        out.append((WARN, T(f"T_t4 = {t4:.0f} K: soğutmalı tek kristal kanat sınırı (≈ 1900–2000 K)",
                            f"T_t4 = {t4:.0f} K: limit of cooled single-crystal blades (≈ 1900–2000 K)")))
    elif t4 > 1400:
        out.append((OK, T(f"T_t4 = {t4:.0f} K: kanat soğutması gerekir (> 1400 K)",
                          f"T_t4 = {t4:.0f} K: blade cooling required (> 1400 K)")))
    if r["Tt3"] > 950:
        out.append((WARN, T(f"Kompresör çıkışı {r['Tt3']:.0f} K: son kademe malzeme sınırına yakın (≈ 900–950 K)",
                            f"Compressor exit {r['Tt3']:.0f} K: near last-stage material limit (≈ 900–950 K)")))
    if r.get("M9", 0) > 1.0001 and round(v["noz"]) == 0:
        out.append((BAD, T("Yakınsak lülede M₉ > 1 olamaz", "M₉ > 1 impossible in a convergent nozzle")))
    if r.get("P9", 0) > r["P0"] * 1.0001:
        out.append((WARN, T(f"Lüle tıkalı, eksik genişleme (P₉ = {r['P9']:.3g} kPa > P₀): basınç itkisi var; "
                            "yakınsak-ıraksak lüle itkiyi artırır",
                            f"Nozzle choked, under-expanded (P₉ = {r['P9']:.3g} kPa > P₀): pressure thrust; a "
                            "convergent-divergent nozzle adds thrust")))
    if r.get("P19", 0) > r["P0"] * 1.0001:
        out.append((OK, T("Fan lülesi tıkalı (seyirde olağan)", "Fan nozzle choked (normal in cruise)")))
    if r["eta_p"] < 50 and v["M0"] > 0.3:
        out.append((WARN, T(f"İtki verimi %{r['eta_p']:.3g}: jet hızı uçuş hızına göre çok yüksek (by-pass oranını "
                            "artır)", f"Propulsive efficiency {r['eta_p']:.3g} %: jet much faster than flight "
                                      "(raise bypass ratio)")))
    if v["M0"] > 1:
        out.append((OK, T("Ses üstü giriş kaybı MIL-E-5008B ile: η_r = 1 − 0,075(M₀ − 1)^1,35",
                          "Supersonic inlet loss by MIL-E-5008B: η_r = 1 − 0.075(M₀ − 1)^1.35")))
    if not _nasa(v):
        out.append((OK, T("İki bölgeli sabit c_p modeli ders kitabıyla karşılaştırma içindir; yanma odasında c_p "
                          "sıçraması yakıt oranını gerçekte olduğundan büyük verir (değişken c_p modeli daha doğru)",
                          "The two-section constant c_p model is for textbook comparison; the c_p jump in the burner "
                          "overstates the fuel–air ratio (the variable c_p model is more accurate)")))
    if _nasa(v):
        out.append((OK, T("Yanma ürünleri donmuş tam yanma bileşiminde; türbin soğutma havası ve hava alma yok",
                          "Combustion products frozen at complete combustion; no turbine cooling air or bleed")))
    return out


CHECKS = {"turbojet": _chk, "turbofan": _chk}
_IN = [(T("Uçuş ve çevrim", "Flight and cycle"), "gm"), (T("Yakıt ve gaz", "Fuel and gas"), "fuel"),
       (T("Bileşen kayıpları", "Component losses"), "pid")]
GROUPS = {
    "turbojet": {"in": _IN + [(T("Art yakıcı", "Afterburner"), "ab")],
                 "out": [(T("Uçuş", "Flight"), "T0"), (T("Kompresör", "Compressor"), "Tt2"),
                         (T("Yanma ve türbin", "Burner and turbine"), "f"), (T("Lüle", "Nozzle"), "T9"),
                         (T("İtki ve tüketim", "Thrust and consumption"), "Fs"),
                         (T("Verimler", "Efficiencies"), "eta_th")]},
    "turbofan": {"in": _IN + [(T("Fan", "Fan"), "bpr")],
                 "out": [(T("Uçuş", "Flight"), "T0"), (T("Kompresör ve fan", "Compressor and fan"), "Tt2"),
                         (T("Yanma ve türbin", "Burner and turbine"), "f"),
                         (T("Fan lülesi", "Fan nozzle"), "T19"), (T("Çekirdek lülesi", "Core nozzle"), "T9"),
                         (T("İtki ve tüketim", "Thrust and consumption"), "Fs"),
                         (T("Verimler", "Efficiencies"), "eta_th")]},
}
