"""İdeal gaz termokimyası ve yanma çekirdeği (arayüzsüz; combustion.py hesapları ve çözücü işlevleri kullanır).

- Tür özellikleri: NASA 7 katsayılı polinomlar (thermo_data.SPECIES). h oluşum entalpisini içerir (298,15 K'de
  elementler sıfır), s° 1 bar'da. Birimler: T kelvin, h kJ/kmol, c_p ve s kJ/(kmol·K), P kPa.
- Kimyasal denge: Gordon–McBride (NASA CEA, RP-1311) eleman potansiyeli Newton yöntemi, T–P sabit; adyabatik alev
  sıcaklığı H_ürün(T) = H_giren kökünden (denge ya da tam yanma).
- Yakıtlar (FUELS): gaz yakıtlar tür karışımı (ısıl değer polinomlardan), sıvı / katı yakıtlar elementel analiz +
  alt ısıl değer (oluşum entalpisi ısıl değerden geri hesaplanır). Kuru hava O₂ + 3,76 N₂ (argon azota katılır).
"""
import math
from dataclasses import dataclass, field

import numpy as np

from .base import CalcError
from .thermo_data import SPECIES

RU = 8.314462618               # kJ/(kmol·K)
P_REF = 100.0                  # kPa (NASA standart durumu 1 bar)
T_REF = 298.15                 # K
V_N = 22.414                   # m³/kmol, normal durum (0 °C, 101,325 kPa)
HF_H2O_L = -285830.0           # kJ/kmol, sıvı su oluşum entalpisi (JANAF)
N2_AIR = 3.76                  # kuru havada kmol N₂ / kmol O₂
ATOM = {"C": 12.011, "H": 1.008, "O": 15.999, "N": 14.007, "S": 32.06, "Ar": 39.948, "He": 4.002602}
ELEMS = ("C", "H", "O", "N", "S")

SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def pretty(sp):
    """CO2 → CO₂, iC4H10 → i-C₄H₁₀."""
    return (sp[0] + "-" + sp[1:] if sp.startswith("i") else sp).translate(SUB)


# ------------------------------------------------------------------ tür özellikleri
def molar_mass(sp):
    return sum(ATOM[e] * n for e, n in SPECIES[sp][0].items())


MW = {k: molar_mass(k) for k in SPECIES}


def species(name):
    """Kullanıcının yazdığı tür adı → SPECIES anahtarı (büyük / küçük harf duyarsız); yoksa CalcError."""
    if name in SPECIES:
        return name
    low = {k.lower(): k for k in SPECIES}
    k = low.get(str(name).lower())
    if k is None:
        raise CalcError(f"bilinmeyen tür {name} (bilinenler: {', '.join(SPECIES)})",
                        f"unknown species {name} (known: {', '.join(SPECIES)})")
    return k


def _poly(sp, T):
    comp, (lo, mid, hi), al, ah = SPECIES[sp]
    return (al if T < mid else ah), lo, hi


def cp(sp, T):
    """c_p, kJ/(kmol·K); aralık dışında uçtaki değer."""
    comp, (lo, mid, hi), al, ah = SPECIES[sp]
    T = min(max(T, lo), hi)
    a = al if T < mid else ah
    return RU * (a[0] + T * (a[1] + T * (a[2] + T * (a[3] + T * a[4]))))


def h(sp, T):
    """Toplam entalpi (oluşum dahil), kJ/kmol. Aralık dışında sabit c_p ile uzatılır."""
    a, lo, hi = _poly(sp, T)
    if T < lo:
        return h(sp, lo) + cp(sp, lo) * (T - lo)
    if T > hi:
        return h(sp, hi) + cp(sp, hi) * (T - hi)
    return RU * (T * (a[0] + T * (a[1] / 2 + T * (a[2] / 3 + T * (a[3] / 4 + T * a[4] / 5)))) + a[5])


def s0(sp, T):
    """Standart entropi (1 bar), kJ/(kmol·K)."""
    a, lo, hi = _poly(sp, T)
    if T < lo:
        return s0(sp, lo) + cp(sp, lo) * math.log(T / lo)
    if T > hi:
        return s0(sp, hi) + cp(sp, hi) * math.log(T / hi)
    return RU * (a[0] * math.log(T) + T * (a[1] + T * (a[2] / 2 + T * (a[3] / 3 + T * a[4] / 4))) + a[6])


def s(sp, T, P):
    """Saf ideal gazın entropisi P basıncında, kJ/(kmol·K)."""
    return s0(sp, T) - RU * math.log(P / P_REF)


def g0(sp, T):
    return h(sp, T) - T * s0(sp, T)


def hf(sp):
    return h(sp, T_REF)


def mix_h(n, T):
    """Σ n_j·h_j(T), kJ (n kmol)."""
    return sum(q * h(k, T) for k, q in n.items() if q)


def mix_cp(n, T):
    return sum(q * cp(k, T) for k, q in n.items() if q)


def mix_M(n):
    tot = sum(n.values())
    return sum(q * MW[k] for k, q in n.items()) / tot


def elements(n):
    """Tür kmol'lerinden eleman kmol'leri."""
    b = {}
    for k, q in n.items():
        for e, a in SPECIES[k][0].items():
            b[e] = b.get(e, 0.0) + a * q
    return b


def kp(reac, prod, T):
    """Denge sabiti K_p (P° = 1 bar) {tür: ν} tepkimesi için."""
    dg = sum(v * g0(k, T) for k, v in prod.items()) - sum(v * g0(k, T) for k, v in reac.items())
    return math.exp(-dg / (RU * T))


# ------------------------------------------------------------------ kimyasal denge (CEA)
PRODUCTS = ("CO2", "CO", "H2O", "H2", "O2", "N2", "OH", "H", "O", "NO", "N", "SO2", "SO3", "NO2", "Ar")


def equilibrium(b, T, P, species=PRODUCTS, init=None):
    """T (K), P (kPa) sabitken ideal gaz karışımının denge bileşimi (Gibbs enerjisi en küçük). b = {eleman: kmol}.
    Dönüş {tür: kmol}. init: önceki çözüm (sıcak başlangıç)."""
    els = [e for e in b if b[e] > 1e-15]
    sp = [k for k in species if all(e in els for e in SPECIES[k][0])]
    if not sp:
        raise CalcError("Denge için tür yok", "No species for equilibrium")
    A = np.array([[SPECIES[k][0].get(e, 0) for k in sp] for e in els], dtype=float)
    mass = sum(ATOM[e] * b[e] for e in els)
    b0 = np.array([b[e] for e in els]) / mass                  # 1 kg başına (CEA ölçeği)
    g = np.array([g0(k, T) / (RU * T) for k in sp])
    lnP = math.log(P / P_REF)
    ne, ns = len(els), len(sp)
    if init:
        nj = np.array([max(init.get(k, 0.0) / mass, 1e-20) for k in sp])
        n = float(nj.sum())
    else:
        nj = np.full(ns, 0.1 / ns)
        n = 0.1
    for _ in range(400):
        mu = g + np.log(nj / n) + lnP
        An = A * nj
        M = np.empty((ne + 1, ne + 1))
        M[:ne, :ne] = An @ A.T
        M[:ne, ne] = An.sum(1)
        M[ne, :ne] = An.sum(1)
        M[ne, ne] = nj.sum() - n
        rhs = np.empty(ne + 1)
        rhs[:ne] = b0 - A @ nj + An @ mu
        rhs[ne] = n - nj.sum() + nj @ mu
        try:
            sol = np.linalg.solve(M, rhs)
        except np.linalg.LinAlgError:
            sol = np.linalg.lstsq(M, rhs, rcond=None)[0]
        pi, dlnn = sol[:ne], sol[ne]
        dln = -mu + A.T @ pi + dlnn
        lnx = np.log(nj / n)
        big = (lnx > -18.420681) & (dln > 0)
        l1 = 2.0 / max(5 * abs(dlnn), float(np.abs(dln[big]).max()) if big.any() else 0.0, 1e-300)
        small = (lnx <= -18.420681) & (dln >= 0)
        l2 = 1.0
        if small.any():
            den = np.abs(dln[small] - dlnn)
            with np.errstate(divide="ignore"):
                l2 = float(np.min(np.where(den > 0, np.abs((-lnx[small] - 9.2103404) / den), np.inf)))
        lam = min(1.0, l1, l2)
        nj = nj * np.exp(lam * dln)
        nj = np.maximum(nj, 1e-300)
        n = n * math.exp(lam * dlnn)
        tot = nj.sum()
        if (np.max(nj * np.abs(dln)) / tot < 5e-7 and n * abs(dlnn) / tot < 5e-7
                and np.max(np.abs(b0 - A @ nj)) < 1e-9 * b0.max()):
            break
    else:
        raise CalcError(f"Denge bileşimi yakınsamadı (T = {T:.0f} K)", f"Equilibrium did not converge (T = {T:.0f} K)")
    return {k: float(q) * mass for k, q in zip(sp, nj)}


def _root(f, lo, hi, tol=1e-3):
    """f(lo) < 0 < f(hi) aralığında kök (Illinois yöntemi)."""
    flo, fhi = f(lo), f(hi)
    if flo > 0 or fhi < 0:
        raise CalcError("Alev sıcaklığı 250–5500 K aralığında bulunamadı",
                        "Flame temperature not found in 250–5500 K")
    side = 0
    for _ in range(100):
        x = hi - fhi * (hi - lo) / (fhi - flo)
        fx = f(x)
        if abs(fx) < 1e-9 * max(1.0, abs(flo)) or hi - lo < tol:
            return x
        if fx > 0:
            hi, fhi = x, fx
            if side == -1:
                flo /= 2
            side = -1
        else:
            lo, flo = x, fx
            if side == 1:
                fhi /= 2
            side = 1
    return x


# ------------------------------------------------------------------ yakıtlar
@dataclass
class Fuel:
    """Gaz yakıt: mix = {tür: mol kesri}. Sıvı / katı: ult = {C, H, O, N, S, W (nem), A (kül): kütle kesri},
    lhv MJ/kg (as received). cp_c: yoğuşkan yakıtın özgül ısısı kJ/(kg·K) (giriş sıcaklığı düzeltmesi)."""
    key: str
    name: tuple
    kind: str                                   # "gas" | "liquid" | "solid"
    mix: dict = field(default_factory=dict)
    ult: dict = field(default_factory=dict)
    lhv_in: float = 0.0
    rho: float = 0.0                            # kg/m³ (sıvı yoğunluğu, bilgi için)
    source: str = ""
    siegert: tuple = ()                         # (A₂, B) baca gazı kaybı yaklaşık formülü (1. BImSchV)

    # --- eleman bileşimi, 1 kg yakıt başına kmol atom
    def b(self):
        if self.mix:
            M = self.M()
            return {e: q / M for e, q in elements(self.mix).items()}
        u = self.ult
        b = {e: u.get(e, 0.0) / ATOM[e] for e in ELEMS if u.get(e, 0.0) > 0}
        w = u.get("W", 0.0) / MW["H2O"]                     # nem: H₂O olarak
        if w:
            b["H"] = b.get("H", 0.0) + 2 * w
            b["O"] = b.get("O", 0.0) + w
        return b

    def M(self):
        """Gaz yakıtın mol kütlesi kg/kmol (yoğuşkanda 0)."""
        if not self.mix:
            return 0.0
        tot = sum(self.mix.values())
        return sum(q * MW[k] for k, q in self.mix.items()) / tot

    def h(self, T):
        """1 kg yakıtın toplam entalpisi (oluşum dahil), kJ/kg; T kelvin."""
        if self.mix:
            tot = sum(self.mix.values())
            return mix_h({k: q / tot for k, q in self.mix.items()}, T) / self.M()
        return self.lhv() * 1000 + _prod_h(self.b(), T_REF) + self.cp_c() * (T - T_REF)

    def cp_c(self):
        return 2.0 if self.kind == "liquid" else 1.3

    def lhv(self):
        """Alt ısıl değer MJ/kg (su buhar)."""
        if self.mix:
            return (self.h(T_REF) - _prod_h(self.b(), T_REF)) / 1000
        if self.lhv_in > 0:
            return self.lhv_in
        return self.hhv() - 2.442 * (8.937 * self.ult.get("H", 0.0) + self.ult.get("W", 0.0))

    def hhv(self):
        """Üst ısıl değer MJ/kg: yakıttaki hidrojenden oluşan su ve yakıt nemi yoğuşur."""
        if self.mix or self.lhv_in > 0:
            w = self.b().get("H", 0.0) / 2                      # kmol H₂O / kg (yakıt nemi dahil)
            return self.lhv() + w * (hf("H2O") - HF_H2O_L) / 1000
        return channiwala(self.ult)

    def lhv_vol(self):
        """Gaz yakıtta MJ/Nm³."""
        return self.lhv() * self.M() / V_N if self.mix else 0.0

    def formula(self):
        """Ekranda bileşim: CH₄ ya da %93 CH₄ + … ya da C 85,5 · H 14,5 (kütle %)."""
        if self.mix:
            if len(self.mix) == 1:
                return pretty(next(iter(self.mix)))
            tot = sum(self.mix.values())
            return " + ".join(f"{100 * q / tot:.3g} {pretty(k)}" for k, q in self.mix.items())
        return " · ".join(f"{e} {100 * self.ult[e]:.3g}" for e in ("C", "H", "O", "N", "S", "W", "A")
                          if self.ult.get(e, 0) > 0)


def channiwala(u):
    """Channiwala–Parikh (2002) üst ısıl değer, MJ/kg; u kütle kesirleri (as received, nem terimsiz)."""
    p = {k: 100 * u.get(k, 0.0) for k in ("C", "H", "S", "O", "N", "A")}
    return 0.3491 * p["C"] + 1.1783 * p["H"] + 0.1005 * p["S"] - 0.1034 * p["O"] - 0.0151 * p["N"] - 0.0211 * p["A"]


def _prod_h(b, T):
    """Tam yanma ürünlerinin (CO₂, H₂O buhar, SO₂, N₂) entalpisi eksi tüketilen O₂, kJ (b kmol atom)."""
    o2 = b.get("C", 0) + b.get("H", 0) / 4 + b.get("S", 0) - b.get("O", 0) / 2
    return (b.get("C", 0) * h("CO2", T) + b.get("H", 0) / 2 * h("H2O", T) + b.get("S", 0) * h("SO2", T)
            + b.get("N", 0) / 2 * h("N2", T) - o2 * h("O2", T))


def _ult(formula):
    """{C: x, H: y, ...} atom sayılarından kütle kesirleri."""
    m = sum(ATOM[e] * q for e, q in formula.items())
    return {e: ATOM[e] * q / m for e, q in formula.items() if q}


T_ = lambda a, b: (a, b)  # noqa: E731
_IPCC = "IPCC 2006 Kılavuzu, Cilt 2, Bölüm 1, Tablo 1.2 (varsayılan alt ısıl değer)"
_CEN = "Çengel & Boles, Termodinamik, Tablo A-27 (sıvı yakıt ısıl değeri)"

FUELS = [
    Fuel("ng", T_("Doğal gaz (tipik)", "Natural gas (typical)"), "gas",
         mix={"CH4": 0.93, "C2H6": 0.035, "C3H8": 0.01, "C4H10": 0.004, "N2": 0.015, "CO2": 0.006},
         source="Temsili şebeke gazı bileşimi (mol %); ısıl değer NASA polinomlarından", siegert=(0.66, 0.009)),
    Fuel("ch4", T_("Metan", "Methane"), "gas", mix={"CH4": 1.0}, siegert=(0.66, 0.009)),
    Fuel("c3h8", T_("Propan", "Propane"), "gas", mix={"C3H8": 1.0}, siegert=(0.63, 0.008)),
    Fuel("c4h10", T_("Bütan", "Butane"), "gas", mix={"C4H10": 1.0}, siegert=(0.63, 0.008)),
    Fuel("lpg", T_("LPG (%30 propan, %70 bütan)", "LPG (30 % propane, 70 % butane)"), "gas",
         mix={"C3H8": 0.3, "C4H10": 0.7}, source="Temsili otogaz karışımı (mol %)", siegert=(0.63, 0.008)),
    Fuel("h2", T_("Hidrojen", "Hydrogen"), "gas", mix={"H2": 1.0}),
    Fuel("biogas", T_("Biyogaz (%60 CH₄)", "Biogas (60 % CH₄)"), "gas", mix={"CH4": 0.60, "CO2": 0.39, "N2": 0.01},
         source="Temsili biyogaz"),
    Fuel("nh3", T_("Amonyak", "Ammonia"), "gas", mix={"NH3": 1.0}),
    Fuel("co", T_("Karbonmonoksit", "Carbon monoxide"), "gas", mix={"CO": 1.0}),
    Fuel("gasoline", T_("Benzin", "Gasoline"), "liquid", ult={"C": 0.855, "H": 0.145}, lhv_in=44.3, rho=745,
         source=_IPCC + "; bileşim temsili", siegert=(0.68, 0.007)),
    Fuel("diesel", T_("Motorin", "Diesel"), "liquid", ult={"C": 0.862, "H": 0.138}, lhv_in=43.0, rho=835,
         source=_IPCC + "; bileşim temsili", siegert=(0.68, 0.007)),
    Fuel("kerosene", T_("Kerosen / jet yakıtı", "Kerosene / jet fuel"), "liquid", ult={"C": 0.86, "H": 0.14},
         lhv_in=44.1, rho=800, source=_IPCC + "; bileşim temsili", siegert=(0.68, 0.007)),
    Fuel("fueloil", T_("Fuel oil (No. 6)", "Fuel oil (No. 6)"), "liquid",
         ult={"C": 0.857, "H": 0.105, "S": 0.025, "N": 0.003, "O": 0.007, "W": 0.002, "A": 0.001}, lhv_in=40.4,
         rho=980, source=_IPCC + "; bileşim temsili"),
    Fuel("octane", T_("Oktan (sıvı)", "Octane (liquid)"), "liquid", ult=_ult({"C": 8, "H": 18}), lhv_in=44.43,
         rho=703, source=_CEN),
    Fuel("ethanol", T_("Etanol (sıvı)", "Ethanol (liquid)"), "liquid", ult=_ult({"C": 2, "H": 6, "O": 1}),
         lhv_in=26.81, rho=789, source=_CEN),
    Fuel("methanol", T_("Metanol (sıvı)", "Methanol (liquid)"), "liquid", ult=_ult({"C": 1, "H": 4, "O": 1}),
         lhv_in=19.92, rho=792, source=_CEN),
    Fuel("lignite", T_("Linyit (temsili)", "Lignite (representative)"), "solid",
         ult={"C": 0.30, "H": 0.025, "O": 0.10, "N": 0.006, "S": 0.015, "W": 0.35, "A": 0.204},
         source="Temsili bileşim; ısıl değer Channiwala–Parikh"),
    Fuel("coal", T_("Taşkömürü (temsili)", "Bituminous coal (representative)"), "solid",
         ult={"C": 0.65, "H": 0.042, "O": 0.07, "N": 0.013, "S": 0.008, "W": 0.08, "A": 0.137},
         source="Temsili bileşim; ısıl değer Channiwala–Parikh"),
    Fuel("wood", T_("Odun (%20 nem)", "Wood (20 % moisture)"), "solid",
         ult={"C": 0.40, "H": 0.048, "O": 0.344, "N": 0.002, "W": 0.20, "A": 0.006},
         source="Temsili bileşim; ısıl değer Channiwala–Parikh"),
]
FUEL_BY = {f.key: f for f in FUELS}


def custom_formula(c, hh, o, nn, ss, lhv, kind="liquid"):
    """CₓHᵧO_zN_wS_v (atom sayıları) + alt ısıl değer (0: Channiwala tahmini)."""
    f = {"C": c, "H": hh, "O": o, "N": nn, "S": ss}
    if c <= 0 and hh <= 0:
        raise CalcError("Yakıtta C ya da H olmalı", "The fuel needs C or H")
    if any(q < 0 for q in f.values()):
        raise CalcError("Atom sayıları negatif olamaz", "Atom counts cannot be negative")
    fu = Fuel("custom", T_("Özel formül", "Custom formula"), kind, ult=_ult(f), lhv_in=lhv)
    _check_lhv(fu)
    return fu


def custom_ult(u, lhv):
    """Kütle % (C, H, O, N, S, W, A; toplam 100) + alt ısıl değer (0: Channiwala)."""
    tot = sum(u.values())
    if abs(tot - 100) > 0.5:
        raise CalcError(f"Elementel analiz toplamı %100 olmalı (şu an %{tot:.4g})",
                        f"The ultimate analysis must add up to 100 % (now {tot:.4g} %)")
    if u.get("C", 0) <= 0 and u.get("H", 0) <= 0:
        raise CalcError("Yakıtta C ya da H olmalı", "The fuel needs C or H")
    fu = Fuel("custom", T_("Özel analiz", "Custom analysis"), "solid", ult={k: q / tot for k, q in u.items() if q > 0},
              lhv_in=lhv)
    _check_lhv(fu)
    return fu


def _check_lhv(fu):
    if fu.lhv() <= 0:
        raise CalcError("Alt ısıl değer sıfırdan büyük olmalı (bileşim yanabilir değil)",
                        "The lower heating value must be positive (composition not combustible)")


# ------------------------------------------------------------------ yanma
def o2_stoich(b):
    """1 kg yakıtın stokiyometrik O₂ gereksinimi, kmol."""
    return b.get("C", 0) + b.get("H", 0) / 4 + b.get("S", 0) - b.get("O", 0) / 2


def humidity(T_air_C, RH, P):
    """Kuru havanın kmol'ü başına su buharı kmol'ü."""
    from .charts import p_ws
    pv = RH / 100 * p_ws(T_air_C)
    if pv >= P:
        raise CalcError("Hava nemi basınçtan büyük", "Air humidity exceeds pressure")
    return pv / (P - pv)


@dataclass
class Burn:
    """1 kg yakıtın yanması: girenler, tam yanma ürünleri (fazla havada), oranlar."""
    fuel: Fuel
    lam: float
    b: dict
    o2st: float
    air: dict          # kmol O₂, N₂, H₂O (nem)
    prod: dict         # kmol (tam yanma; zengin karışımda su gazı dengesi)

    @property
    def m_air(self):                       # kg hava (nem dahil) / kg yakıt
        return sum(q * MW[k] for k, q in self.air.items())

    @property
    def m_dry_air(self):
        return self.air["O2"] * MW["O2"] + self.air["N2"] * MW["N2"]

    @property
    def m_air_st(self):
        return self.o2st * (MW["O2"] + N2_AIR * MW["N2"])


def burn(fuel, lam, w_air=0.0, T_wgs=None):
    """λ hava fazlalık katsayısıyla 1 kg yakıtın tam yanması. λ < 1'de CO / H₂ ayrımı su gazı dengesinden
    (T_wgs kelvin; verilmezse 1700 K). w_air: kuru havanın kmol'ü başına nem kmol'ü."""
    b = fuel.b()
    st = o2_stoich(b)
    if st <= 0:
        raise CalcError("Yakıt oksijen gerektirmiyor", "Fuel needs no oxygen")
    o2 = lam * st
    air = {"O2": o2, "N2": N2_AIR * o2, "H2O": 4.76 * o2 * w_air}
    C, H, S, N = b.get("C", 0), b.get("H", 0), b.get("S", 0), b.get("N", 0)
    p = {"N2": N / 2 + air["N2"], "SO2": S}
    if lam >= 1:
        p.update(CO2=C, H2O=H / 2 + air["H2O"], O2=o2 - st)
    else:
        # O dengesi: 2·CO2 + CO + H2O + 2·SO2 = O_yakıt + 2·O2 + H2O_hava; su gazı: CO + H2O ⇌ CO2 + H2
        Ot = b.get("O", 0) + 2 * o2 + air["H2O"] - 2 * S
        Ht = H + 2 * air["H2O"]
        K = kp({"CO": 1, "H2O": 1}, {"CO2": 1, "H2": 1}, T_wgs or 1700.0)
        # x = CO: CO2 = C − x, H2O = Ot − 2C + x, H2 = Ht/2 − H2O
        a0 = Ot - 2 * C
        lo = max(0.0, -a0)
        hi = min(C, Ht / 2 - a0)
        if C <= 1e-15 and 0 <= a0 <= Ht / 2:                # karbonsuz yakıt (H₂, NH₃): fazla H₂ kalır
            p.update(H2O=a0, H2=Ht / 2 - a0, O2=0.0)
            p = {k: q for k, q in p.items() if q > 1e-15}
            return Burn(fuel, lam, b, st, air, p)
        if hi <= lo:
            raise CalcError("Karışım çok zengin: tam yanma ürünleri kurulamıyor (is oluşur)",
                            "Mixture too rich: products cannot form without soot")

        def f(x):
            return (C - x) * (Ht / 2 - (a0 + x)) - K * x * (a0 + x)
        for _ in range(200):
            m = (lo + hi) / 2
            if f(m) > 0:
                lo = m
            else:
                hi = m
        x = (lo + hi) / 2
        p.update(CO2=C - x, CO=x, H2O=a0 + x, H2=Ht / 2 - (a0 + x), O2=0.0)
    p = {k: q for k, q in p.items() if q > 1e-15}
    return Burn(fuel, lam, b, st, air, p)


def reactant_h(fuel, burn_, T_fuel, T_air):
    """Girenlerin toplam entalpisi (1 kg yakıt + hava), kJ; sıcaklıklar kelvin."""
    return fuel.h(T_fuel) + mix_h(burn_.air, T_air)


def _bracket(f, guess, span=250.0):
    """guess çevresinde işaret değiştiren dar aralık (eğri taramasında komşu λ'nın sıcaklığı); bulunamazsa tüm aralık."""
    if guess:
        lo, hi = max(250.0, guess - span), min(5500.0, guess + span)
        if f(lo) <= 0 <= f(hi):
            return lo, hi
    return 250.0, 5500.0


def flame(fuel, lam, T_fuel, T_air, P, w_air=0.0, equil=True, init=None, guess=None):
    """Adyabatik alev sıcaklığı (K) ve ürün bileşimi {tür: kmol / kg yakıt}. equil=False: tam yanma (λ < 1'de
    su gazı dengesi alev sıcaklığında). guess: beklenen sıcaklık (K), kök aralığını daraltır."""
    B = burn(fuel, lam, w_air)
    H0 = reactant_h(fuel, B, T_fuel, T_air)
    if not equil:
        def g(T):
            return mix_h(burn(fuel, lam, w_air, T).prod, T) - H0
        T = _root(g, *_bracket(g, guess))
        return T, burn(fuel, lam, w_air, T).prod
    b = elements(B.prod)
    state = {"n": init}

    def f(T):
        n = equilibrium(b, T, P, init=state["n"])
        state["n"] = n
        return mix_h(n, T) - H0
    T = _root(f, *_bracket(f, guess))
    return T, equilibrium(b, T, P, init=state["n"])


def lam_from_o2(fuel, x):
    """Kuru baca gazında O₂ hacim kesrinden λ (tam yanma)."""
    b = fuel.b()
    st = o2_stoich(b)
    D0 = b.get("C", 0) + b.get("S", 0) + b.get("N", 0) / 2 - st
    if not 0 <= x < 1 / 4.76:
        raise CalcError("O₂ %0 ile %21 arasında olmalı", "O₂ must be between 0 and 21 %")
    return (x * D0 + st) / (st * (1 - 4.76 * x))


def co2_max(fuel):
    """Stokiyometrik kuru baca gazında CO₂ hacim kesri."""
    B = burn(fuel, 1.0)
    dry = sum(q for k, q in B.prod.items() if k != "H2O")
    return B.prod.get("CO2", 0.0) / dry


def lam_from_co2(fuel, x):
    b = fuel.b()
    st = o2_stoich(b)
    C = b.get("C", 0)
    D0 = C + b.get("S", 0) + b.get("N", 0) / 2 - st
    if C <= 0:
        raise CalcError("Yakıtta karbon yok: CO₂ ölçümünden λ bulunamaz", "No carbon in fuel: λ cannot come from CO₂")
    cm = co2_max(fuel)
    if not 0 < x <= cm:
        raise CalcError(f"CO₂ %0 ile CO₂,maks = %{100 * cm:.3g} arasında olmalı",
                        f"CO₂ must be between 0 and CO₂,max = {100 * cm:.3g} %")
    return (C / x - D0) / (4.76 * st)


def acid_dew(p_h2o, p_so3):
    """Sülfürik asit çiğ noktası (Verhoff–Banchero 1974), °C; kısmi basınçlar kPa."""
    a, b = math.log(p_h2o * 7.50062), math.log(p_so3 * 7.50062)          # mmHg
    return 1000.0 / (2.276 - 0.0294 * a - 0.0858 * b + 0.0062 * a * b) - 273.15
