"""Denklem çözücünün işlev kütüphanesi: matematik, sabitler (ad#), akış (Moody), ısı transferi korelasyonları
(Nusselt), su / su buharı (IAPWS-IF97), sıvı su ve hava özellikleri, nemli hava.

Birim düzeni (EES'in SI kipi gibi): T °C, P kPa, h kJ/kg, s kJ/(kg·K), v m³/kg, ρ kg/m³, c_p kJ/(kg·K), k W/(m·K),
μ Pa·s, ν m²/s. Açılar radyan (sind / cosd / tand derece).

Her işlev FUNCS[ad] = Fn(işlev, bağımsız değişkenler, kategori, (TR, EN) açıklama). Yeni işlev: buraya ekle; çözücü,
yardım listesi ve testler buradan okur."""
import math
from dataclasses import dataclass

from . import charts, heat, steam

K0 = 273.15


@dataclass
class Fn:
    fn: object
    args: tuple                 # bağımsız değişken adları; ("*",) değişken sayıda
    cat: str
    doc: tuple                  # (TR, EN)
    unit: str = ""
    spec: object = None         # ilk bağımsız değişken ad ise (tür / yakıt): ad → anahtar çözücüsü (CalcError atar)

    def sig(self, name):
        return f"{name}({', '.join(self.args) if self.args != ('*',) else 'a, b, …'})"


FUNCS = {}
CATS = {
    "math": ("Matematik", "Mathematics"),
    "flow": ("Akış", "Fluid flow"),
    "heat": ("Isı transferi", "Heat transfer"),
    "steam": ("Su ve su buharı (IF97)", "Water and steam (IF97)"),
    "liquid": ("Sıvı su (0–200 °C)", "Liquid water (0–200 °C)"),
    "air": ("Hava (1 atm özellikleri)", "Air (1 atm properties)"),
    "psy": ("Nemli hava", "Moist air"),
    "gas": ("İdeal gazlar (NASA)", "Ideal gases (NASA)"),
    "comb": ("Yanma", "Combustion"),
}


def fn(name, args, cat, tr, en, unit=""):
    def deco(f):
        FUNCS[name] = Fn(f, tuple(args), cat, (tr, en), unit)
        return f
    return deco


def _reg(name, f, args, cat, tr, en, unit=""):
    FUNCS[name] = Fn(f, tuple(args), cat, (tr, en), unit)


# ------------------------------------------------------------------ matematik
for _n, _f, _d in (
        ("sin", math.sin, "sinüs (radyan)"), ("cos", math.cos, "kosinüs (radyan)"), ("tan", math.tan, "tanjant (radyan)"),
        ("asin", math.asin, "ters sinüs → radyan"), ("acos", math.acos, "ters kosinüs → radyan"),
        ("atan", math.atan, "ters tanjant → radyan"), ("sinh", math.sinh, "hiperbolik sinüs"),
        ("cosh", math.cosh, "hiperbolik kosinüs"), ("tanh", math.tanh, "hiperbolik tanjant"),
        ("exp", math.exp, "eˣ"), ("ln", math.log, "doğal logaritma"), ("log", math.log, "doğal logaritma (ln ile aynı)"),
        ("log10", math.log10, "10 tabanlı logaritma"), ("sqrt", math.sqrt, "karekök"), ("abs", abs, "mutlak değer"),
        ("floor", math.floor, "aşağı yuvarla"), ("ceil", math.ceil, "yukarı yuvarla"),
        ("sign", lambda x: math.copysign(1.0, x) if x else 0.0, "işaret (−1, 0, 1)")):
    _reg(_n, _f, ("x",), "math", _d, _d)
_reg("sind", lambda x: math.sin(math.radians(x)), ("x",), "math", "sinüs (derece)", "sine (degrees)")
_reg("cosd", lambda x: math.cos(math.radians(x)), ("x",), "math", "kosinüs (derece)", "cosine (degrees)")
_reg("tand", lambda x: math.tan(math.radians(x)), ("x",), "math", "tanjant (derece)", "tangent (degrees)")
_reg("asind", lambda x: math.degrees(math.asin(x)), ("x",), "math", "ters sinüs → derece", "arcsine → degrees")
_reg("acosd", lambda x: math.degrees(math.acos(x)), ("x",), "math", "ters kosinüs → derece", "arccosine → degrees")
_reg("atand", lambda x: math.degrees(math.atan(x)), ("x",), "math", "ters tanjant → derece", "arctangent → degrees")
_reg("atan2", math.atan2, ("y", "x"), "math", "dörtte bir doğru ters tanjant → radyan", "quadrant-aware arctangent")
_reg("hypot", math.hypot, ("x", "y"), "math", "√(x² + y²)", "√(x² + y²)")
_reg("pow", math.pow, ("x", "y"), "math", "xʸ", "xʸ")
_reg("min", lambda *a: min(a), ("*",), "math", "en küçük", "minimum")
_reg("max", lambda *a: max(a), ("*",), "math", "en büyük", "maximum")
_reg("deg", math.degrees, ("x",), "math", "radyan → derece", "radians → degrees")
_reg("rad", math.radians, ("x",), "math", "derece → radyan", "degrees → radians")

# sabitler: denklemde ad# (g#, R#…); pi düz yazılır
CONSTS = {
    "pi": (math.pi, "", ("π", "π")),
    "g": (9.80665, "m/s²", ("yerçekimi ivmesi", "standard gravity")),
    "R": (8.314462618, "kJ/(kmol·K)", ("evrensel gaz sabiti", "universal gas constant")),
    "R_air": (0.287042, "kJ/(kg·K)", ("havanın gaz sabiti", "gas constant of air")),
    "sigma": (5.670374419e-8, "W/(m²·K⁴)", ("Stefan–Boltzmann sabiti", "Stefan–Boltzmann constant")),
    "k_B": (1.380649e-23, "J/K", ("Boltzmann sabiti", "Boltzmann constant")),
    "N_A": (6.02214076e23, "1/mol", ("Avogadro sayısı", "Avogadro number")),
    "h_P": (6.62607015e-34, "J·s", ("Planck sabiti", "Planck constant")),
    "c": (299792458.0, "m/s", ("ışık hızı", "speed of light")),
    "T0": (K0, "K", ("0 °C mutlak sıcaklık", "0 °C in kelvin")),
    "P0": (101.325, "kPa", ("standart atmosfer", "standard atmosphere")),
}


# ------------------------------------------------------------------ akış
def _f_moody(Re, eD):
    if Re <= 0 or eD < 0:
        raise ValueError("Re > 0, ε/D ≥ 0")
    return charts.colebrook(Re, eD)


_reg("f_moody", _f_moody, ("Re", "eD"), "flow", "Darcy sürtünme faktörü: Re < 2300 laminer 64/Re, üstü Colebrook–White",
     "Darcy friction factor: 64/Re below Re 2300, Colebrook–White above")
_reg("f_colebrook", _f_moody, ("Re", "eD"), "flow", "f_moody ile aynı", "same as f_moody")
_reg("f_haaland", lambda Re, eD: (-1.8 * math.log10((eD / 3.7) ** 1.11 + 6.9 / Re)) ** -2, ("Re", "eD"), "flow",
     "Haaland açık formülü (türbülanslı)", "Haaland explicit formula (turbulent)")
_reg("f_swamee", lambda Re, eD: 0.25 / math.log10(eD / 3.7 + 5.74 / Re ** 0.9) ** 2, ("Re", "eD"), "flow",
     "Swamee–Jain açık formülü (türbülanslı)", "Swamee–Jain explicit formula (turbulent)")


# ------------------------------------------------------------------ ısı transferi
@fn("Nu_dittus", ("Re", "Pr", "n"), "heat", "Dittus–Boelter: 0,023 Re^0,8 Pr^n (ısıtmada n = 0,4, soğutmada 0,3); Re > 10⁴",
    "Dittus–Boelter: 0.023 Re^0.8 Pr^n (n = 0.4 heating, 0.3 cooling); Re > 10⁴")
def nu_dittus(Re, Pr, n):
    return 0.023 * Re ** 0.8 * Pr ** n


@fn("Nu_gnielinski", ("Re", "Pr"), "heat", "Gnielinski, düz boru türbülanslı (3000 < Re < 5·10⁶), f Petukhov",
    "Gnielinski, smooth tube turbulent (3000 < Re < 5·10⁶), Petukhov f")
def nu_gnielinski(Re, Pr):
    f = (0.790 * math.log(Re) - 1.64) ** -2
    return (f / 8) * (Re - 1000) * Pr / (1 + 12.7 * math.sqrt(f / 8) * (Pr ** (2 / 3) - 1))


@fn("Nu_tube", ("Re", "Pr", "LD"), "heat", "Boru içi ortalama Nu: laminerde Hausen (gelişen, T_s sabit, L/D), Re ≥ 3000 "
    "Gnielinski, arada doğrusal geçiş", "Tube mean Nu: Hausen in laminar (developing, constant T_s, L/D), Gnielinski "
    "for Re ≥ 3000, linear blend between")
def nu_tube(Re, Pr, LD):
    def lam(Re_):
        gz = Re_ * Pr / LD
        return 3.66 + 0.0668 * gz / (1 + 0.04 * gz ** (2 / 3))
    if Re <= 2300:
        return lam(Re)
    if Re >= 3000:
        return nu_gnielinski(Re, Pr)
    a = (Re - 2300) / 700
    return (1 - a) * lam(2300) + a * nu_gnielinski(3000, Pr)


@fn("Nu_plate", ("Re", "Pr"), "heat", "Düz levha, ortalama: Re < 5·10⁵ laminer 0,664 Re^½ Pr^⅓; üstü karışık "
    "(0,037 Re^0,8 − 871) Pr^⅓", "Flat plate, average: laminar 0.664 Re^½ Pr^⅓ below 5·10⁵; mixed above")
def nu_plate(Re, Pr):
    if Re < 5e5:
        return 0.664 * Re ** 0.5 * Pr ** (1 / 3)
    return (0.037 * Re ** 0.8 - 871) * Pr ** (1 / 3)


@fn("Nu_cyl", ("Re", "Pr"), "heat", "Silindir dik akış, Churchill–Bernstein (Re·Pr > 0,2)",
    "Cylinder in cross flow, Churchill–Bernstein (Re·Pr > 0.2)")
def nu_cyl(Re, Pr):
    return 0.3 + 0.62 * Re ** 0.5 * Pr ** (1 / 3) / (1 + (0.4 / Pr) ** (2 / 3)) ** 0.25 * (1 + (Re / 282000) ** 0.625) ** 0.8


@fn("Nu_sphere", ("Re", "Pr"), "heat", "Küre, Whitaker (μ oranı 1 alınır): 2 + (0,4 Re^½ + 0,06 Re^⅔) Pr^0,4",
    "Sphere, Whitaker (viscosity ratio 1): 2 + (0.4 Re^½ + 0.06 Re^⅔) Pr^0.4")
def nu_sphere(Re, Pr):
    return 2 + (0.4 * Re ** 0.5 + 0.06 * Re ** (2 / 3)) * Pr ** 0.4


def _psi(Pr, a, b):
    return (1 + (a / Pr) ** b)


@fn("Nu_vplate", ("Ra", "Pr"), "heat", "Doğal taşınım, düşey levha, Churchill–Chu (tüm Ra)",
    "Natural convection, vertical plate, Churchill–Chu (all Ra)")
def nu_vplate(Ra, Pr):
    return (0.825 + 0.387 * Ra ** (1 / 6) / _psi(Pr, 0.492, 9 / 16) ** (8 / 27)) ** 2


@fn("Nu_hcyl", ("Ra", "Pr"), "heat", "Doğal taşınım, yatay silindir, Churchill–Chu (Ra < 10¹²)",
    "Natural convection, horizontal cylinder, Churchill–Chu (Ra < 10¹²)")
def nu_hcyl(Ra, Pr):
    return (0.60 + 0.387 * Ra ** (1 / 6) / _psi(Pr, 0.559, 9 / 16) ** (8 / 27)) ** 2


@fn("Nu_hplate_up", ("Ra",), "heat", "Doğal taşınım, yatay levha, sıcak yüz üstte: 0,54 Ra^¼ (Ra < 10⁷), 0,15 Ra^⅓",
    "Natural convection, horizontal plate, hot side up: 0.54 Ra^¼ (Ra < 10⁷), 0.15 Ra^⅓")
def nu_hup(Ra):
    return 0.54 * Ra ** 0.25 if Ra < 1e7 else 0.15 * Ra ** (1 / 3)


@fn("Nu_hplate_down", ("Ra",), "heat", "Doğal taşınım, yatay levha, sıcak yüz altta: 0,27 Ra^¼",
    "Natural convection, horizontal plate, hot side down: 0.27 Ra^¼")
def nu_hdown(Ra):
    return 0.27 * Ra ** 0.25


_reg("LMTD", lambda a, b: heat.lmtd(a, b) if a > 0 and b > 0 else float("nan"), ("dT1", "dT2"), "heat",
     "logaritmik ortalama sıcaklık farkı", "log-mean temperature difference")
_reg("eps_hx", lambda kind, NTU, Cr: heat.hx_eff(int(round(kind)), NTU, Cr), ("tip", "NTU", "Cr"), "heat",
     "ısı değiştirici etkinliği; tip 1 paralel, 2 ters akış, 3 gövde-boru (1 geçiş), 4 çapraz (ikisi karışmamış), "
     "5 çapraz (C_max karışık)", "heat exchanger effectiveness; type 1 parallel, 2 counterflow, 3 shell-and-tube, "
     "4 crossflow unmixed, 5 crossflow C_max mixed")


# ------------------------------------------------------------------ su ve su buharı (IF97; içte MPa, K)
def _mpa(P):
    if not 0.611 < P <= 100000:
        raise ValueError("P aralık dışı")
    return P / 1000.0


def _pt(P, T):
    p, Tk = _mpa(P), T + K0
    if not 273.15 <= Tk <= 1073.15:
        raise ValueError("T aralık dışı")
    ts = steam.tsat(p) if p < steam.PC else 0
    return steam.region1(p, Tk) if Tk < ts else steam.region2(p, Tk)


def _sat(P):
    p = _mpa(P)
    if p >= steam.PC:
        raise ValueError("kritik basınç üstü")
    return steam.sat(p)


def _x_ext(P, val, i):
    """Kuruluk, doyma eğrilerine göre doğrusal (çözücüde sürekli kalsın): <0 sıkıştırılmış sıvı, >1 kızgın."""
    T, hf, hg, sf, sg, vf, vg = _sat(P)
    a, b = ((hf, hg), (sf, sg))[i]
    return (val - a) / (b - a)


_reg("P_sat", lambda T: steam.psat(T + K0) * 1000, ("T",), "steam", "doyma basıncı [kPa], T [°C]",
     "saturation pressure [kPa], T [°C]", "kPa")
_reg("T_sat", lambda P: steam.tsat(_mpa(P)) - K0, ("P",), "steam", "doyma sıcaklığı [°C], P [kPa]",
     "saturation temperature [°C], P [kPa]", "°C")
_reg("h_PT", lambda P, T: _pt(P, T)[0], ("P", "T"), "steam", "entalpi (sıkıştırılmış sıvı / kızgın buhar)",
     "enthalpy (compressed liquid / superheated)", "kJ/kg")
_reg("s_PT", lambda P, T: _pt(P, T)[1], ("P", "T"), "steam", "entropi", "entropy", "kJ/(kg·K)")
_reg("v_PT", lambda P, T: _pt(P, T)[2], ("P", "T"), "steam", "özgül hacim", "specific volume", "m³/kg")
_reg("rho_PT", lambda P, T: 1 / _pt(P, T)[2], ("P", "T"), "steam", "yoğunluk", "density", "kg/m³")
_reg("h_f", lambda P: _sat(P)[1], ("P",), "steam", "doymuş sıvı entalpisi", "saturated liquid enthalpy", "kJ/kg")
_reg("h_g", lambda P: _sat(P)[2], ("P",), "steam", "doymuş buhar entalpisi", "saturated vapour enthalpy", "kJ/kg")
_reg("s_f", lambda P: _sat(P)[3], ("P",), "steam", "doymuş sıvı entropisi", "saturated liquid entropy", "kJ/(kg·K)")
_reg("s_g", lambda P: _sat(P)[4], ("P",), "steam", "doymuş buhar entropisi", "saturated vapour entropy", "kJ/(kg·K)")
_reg("v_f", lambda P: _sat(P)[5], ("P",), "steam", "doymuş sıvı özgül hacmi", "saturated liquid volume", "m³/kg")
_reg("v_g", lambda P: _sat(P)[6], ("P",), "steam", "doymuş buhar özgül hacmi", "saturated vapour volume", "m³/kg")
_reg("h_Px", lambda P, x: (lambda s: s[1] + x * (s[2] - s[1]))(_sat(P)), ("P", "x"), "steam",
     "ıslak buhar entalpisi, x kuruluk", "wet steam enthalpy, x quality", "kJ/kg")
_reg("s_Px", lambda P, x: (lambda s: s[3] + x * (s[4] - s[3]))(_sat(P)), ("P", "x"), "steam",
     "ıslak buhar entropisi", "wet steam entropy", "kJ/(kg·K)")
_reg("v_Px", lambda P, x: (lambda s: s[5] + x * (s[6] - s[5]))(_sat(P)), ("P", "x"), "steam",
     "ıslak buhar özgül hacmi", "wet steam specific volume", "m³/kg")
_reg("x_Ph", lambda P, h: _x_ext(P, h, 0), ("P", "h"), "steam", "kuruluk (0–1 ıslak; < 0 sıvı, > 1 kızgın)",
     "quality (0–1 wet; < 0 liquid, > 1 superheated)")
_reg("x_Ps", lambda P, s: _x_ext(P, s, 1), ("P", "s"), "steam", "kuruluk (0–1 ıslak; < 0 sıvı, > 1 kızgın)",
     "quality (0–1 wet; < 0 liquid, > 1 superheated)")
_reg("T_Ps", lambda P, s: steam.state_ps(_mpa(P), s)[0] - K0, ("P", "s"), "steam", "sıcaklık (P, s)",
     "temperature from (P, s)", "°C")
_reg("h_Ps", lambda P, s: steam.state_ps(_mpa(P), s)[1], ("P", "s"), "steam", "entalpi (P, s): izantropik genişleme",
     "enthalpy from (P, s): isentropic expansion", "kJ/kg")
_reg("T_Ph", lambda P, h: steam.state_ph(_mpa(P), h)[0] - K0, ("P", "h"), "steam", "sıcaklık (P, h)",
     "temperature from (P, h)", "°C")
_reg("s_Ph", lambda P, h: steam.state_ph(_mpa(P), h)[1], ("P", "h"), "steam", "entropi (P, h)", "entropy from (P, h)",
     "kJ/(kg·K)")


# ------------------------------------------------------------------ sıvı su ve hava taşınım özellikleri
def _liq(T, key):
    if not 0 <= T <= 200:
        raise ValueError("su 0–200 °C")
    return heat.props(2, T)[key]


def _air(T, key):
    if not -50 <= T <= 1000:
        raise ValueError("hava −50…1000 °C")
    return heat.props(1, T)[key]


_reg("rho_l", lambda T: _liq(T, "rho"), ("T",), "liquid", "doymuş sıvı su yoğunluğu", "saturated water density", "kg/m³")
_reg("cp_l", lambda T: _liq(T, "cp") / 1000, ("T",), "liquid", "özgül ısı", "specific heat", "kJ/(kg·K)")
_reg("k_l", lambda T: _liq(T, "k"), ("T",), "liquid", "ısı iletkenliği", "thermal conductivity", "W/(m·K)")
_reg("mu_l", lambda T: _liq(T, "mu"), ("T",), "liquid", "dinamik viskozite", "dynamic viscosity", "Pa·s")
_reg("nu_l", lambda T: _liq(T, "nu"), ("T",), "liquid", "kinematik viskozite", "kinematic viscosity", "m²/s")
_reg("Pr_l", lambda T: _liq(T, "Pr"), ("T",), "liquid", "Prandtl sayısı", "Prandtl number")
_reg("beta_l", lambda T: _liq(T, "beta"), ("T",), "liquid", "hacimsel genleşme katsayısı", "volume expansion coefficient",
     "1/K")
_reg("rho_air", lambda T, P: P / (0.287042 * (T + K0)), ("T", "P"), "air", "kuru hava yoğunluğu (ideal gaz), P [kPa]",
     "dry air density (ideal gas), P [kPa]", "kg/m³")
_reg("cp_air", lambda T: _air(T, "cp") / 1000, ("T",), "air", "özgül ısı", "specific heat", "kJ/(kg·K)")
_reg("k_air", lambda T: _air(T, "k"), ("T",), "air", "ısı iletkenliği", "thermal conductivity", "W/(m·K)")
_reg("mu_air", lambda T: _air(T, "mu"), ("T",), "air", "dinamik viskozite", "dynamic viscosity", "Pa·s")
_reg("nu_air", lambda T, P: _air(T, "mu") * 0.287042 * (T + K0) / P, ("T", "P"), "air",
     "kinematik viskozite (P'ye göre düzeltilmiş)", "kinematic viscosity (pressure-corrected)", "m²/s")
_reg("Pr_air", lambda T: _air(T, "Pr"), ("T",), "air", "Prandtl sayısı", "Prandtl number")


# ------------------------------------------------------------------ nemli hava (ASHRAE, Hyland–Wexler)
def _w(T, RH, P):
    pw = RH / 100 * charts.p_ws(T)
    if pw >= P:
        raise ValueError("kaynama")
    return charts.W_of(pw, P)


_reg("w_air", _w, ("T", "RH", "P"), "psy", "özgül nem [kg/kg kuru hava], RH [%], P [kPa]",
     "humidity ratio [kg/kg dry air], RH [%], P [kPa]", "kg/kg")
_reg("RH_air", lambda T, w, P: 100 * (w * P / (0.621945 + w)) / charts.p_ws(T), ("T", "w", "P"), "psy",
     "bağıl nem [%]", "relative humidity [%]", "%")
_reg("h_moist", lambda T, w: charts.h_of(T, w), ("T", "w"), "psy", "nemli hava entalpisi [kJ/kg kuru hava]",
     "moist air enthalpy [kJ/kg dry air]", "kJ/kg")
_reg("T_dew", lambda T, RH: charts.t_dew(RH / 100 * charts.p_ws(T)), ("T", "RH"), "psy", "çiğ noktası", "dew point",
     "°C")
_reg("T_wb", lambda T, RH, P: charts.t_wet(T, _w(T, RH, P), P), ("T", "RH", "P"), "psy", "yaş termometre sıcaklığı",
     "wet-bulb temperature", "°C")
_reg("P_ws", lambda T: charts.p_ws(T), ("T",), "psy", "doymuş su buharı basıncı (Hyland–Wexler)",
     "saturation vapour pressure (Hyland–Wexler)", "kPa")


# ------------------------------------------------------------------ ideal gazlar ve yanma (thermochem)
# İlk bağımsız değişken tür / yakıt adıdır, tırnaksız yazılır: h_ig(CO2, T), T_ad(dogalgaz, 1.2, 25).
from . import thermochem as _tc  # noqa: E402

_FUEL_ALIAS = {"dogalgaz": "ng", "ng": "ng", "metan": "ch4", "propan": "c3h8", "butan": "c4h10", "lpg": "lpg",
               "hidrojen": "h2", "biyogaz": "biogas", "amonyak": "nh3", "benzin": "gasoline", "motorin": "diesel",
               "dizel": "diesel", "kerosen": "kerosene", "fueloil": "fueloil", "oktan": "octane", "etanol": "ethanol",
               "metanol": "methanol", "linyit": "lignite", "taskomuru": "coal", "komur": "coal", "odun": "wood"}
_FUEL_CACHE = {}


def _fuel(name):
    """Yakıt adı (dogalgaz, motorin, …) ya da tür adı (CH4, C3H8, H2, …) → thermochem.Fuel."""
    k = str(name).lower()
    if k in _FUEL_ALIAS:
        return _tc.FUEL_BY[_FUEL_ALIAS[k]]
    try:
        sp = _tc.species(name)
    except Exception:                                   # noqa: BLE001
        from .base import CalcError
        raise CalcError(f"bilinmeyen yakıt {name} (ör. dogalgaz, motorin, benzin, linyit, CH4, C3H8, H2)",
                        f"unknown fuel {name} (e.g. dogalgaz, motorin, benzin, linyit, CH4, C3H8, H2)") from None
    if sp not in _FUEL_CACHE:
        _FUEL_CACHE[sp] = _tc.Fuel(sp, (sp, sp), "gas", mix={sp: 1.0})
    return _FUEL_CACHE[sp]


def _fuel_key(name):
    _fuel(name)
    return str(name)


def _gas(name, f, args, tr, en, unit=""):
    FUNCS[name] = Fn(f, ("tür",) + tuple(args), "gas", (tr, en), unit, _tc.species)


def _comb(name, f, args, tr, en, unit=""):
    FUNCS[name] = Fn(f, ("yakıt",) + tuple(args), "comb", (tr, en), unit, _fuel_key)


_gas("h_ig", lambda s, T: _tc.h(s, T + K0), ("T",), "entalpi (oluşum dahil, 25 °C'de elementler 0)",
     "enthalpy (incl. formation, elements 0 at 25 °C)", "kJ/kmol")
_gas("hs_ig", lambda s, T: _tc.h(s, T + K0) - _tc.hf(s), ("T",), "duyulur entalpi h − h_f", "sensible enthalpy h − h_f",
     "kJ/kmol")
_gas("cp_ig", lambda s, T: _tc.cp(s, T + K0), ("T",), "c_p", "c_p", "kJ/(kmol·K)")
_gas("s_ig", lambda s, T, P: _tc.s(s, T + K0, P), ("T", "P"), "entropi (P kPa)", "entropy (P kPa)", "kJ/(kmol·K)")
_gas("g_ig", lambda s, T: _tc.g0(s, T + K0), ("T",), "standart Gibbs enerjisi (1 bar)", "standard Gibbs energy (1 bar)",
     "kJ/kmol")
_gas("h_igm", lambda s, T: _tc.h(s, T + K0) / _tc.MW[s], ("T",), "entalpi, kütlece", "enthalpy, mass basis", "kJ/kg")
_gas("cp_igm", lambda s, T: _tc.cp(s, T + K0) / _tc.MW[s], ("T",), "c_p, kütlece", "c_p, mass basis", "kJ/(kg·K)")
_gas("s_igm", lambda s, T, P: _tc.s(s, T + K0, P) / _tc.MW[s], ("T", "P"), "entropi, kütlece", "entropy, mass basis",
     "kJ/(kg·K)")
_gas("MW", lambda s: _tc.MW[s], (), "mol kütlesi", "molar mass", "kg/kmol")
_gas("hf", lambda s: _tc.hf(s), (), "oluşum entalpisi (25 °C)", "enthalpy of formation (25 °C)", "kJ/kmol")
_comb("LHV", lambda f: _fuel(f).lhv(), (), "alt ısıl değer", "lower heating value", "MJ/kg")
_comb("HHV", lambda f: _fuel(f).hhv(), (), "üst ısıl değer", "higher heating value", "MJ/kg")
_comb("AF_st", lambda f: _tc.burn(_fuel(f), 1.0).m_air_st, (), "stokiyometrik hava / yakıt (kuru)",
      "stoichiometric air–fuel ratio (dry)", "kg/kg")
_comb("CO2_max", lambda f: 100 * _tc.co2_max(_fuel(f)), (), "λ = 1'de kuru CO₂", "dry CO₂ at λ = 1", "%")
_comb("lambda_O2", lambda f, O2: _tc.lam_from_o2(_fuel(f), O2 / 100), ("O2",), "kuru O₂ ölçümünden λ",
      "λ from dry O₂ reading", "")
_comb("T_ad", lambda f, lam, Ta: _tc.flame(_fuel(f), lam, 298.15, Ta + K0, 101.325)[0] - K0, ("lam", "T_hava"),
      "adyabatik alev sıcaklığı (denge, 1 atm, yakıt 25 °C)", "adiabatic flame temperature (equilibrium, 1 atm)", "°C")
_comb("T_adc", lambda f, lam, Ta: _tc.flame(_fuel(f), lam, 298.15, Ta + K0, 101.325, equil=False)[0] - K0,
      ("lam", "T_hava"), "adyabatik alev sıcaklığı (ayrışmasız)", "adiabatic flame temperature (no dissociation)",
      "°C")


def help_rows(tr=True):
    """[(kategori adı, [(imza, açıklama, birim), ...]), ...] yardım listesi için."""
    out = []
    for cat, name in CATS.items():
        rows = [(f.sig(n), f.doc[0 if tr else 1], f.unit) for n, f in FUNCS.items() if f.cat == cat]
        out.append((name[0 if tr else 1], rows))
    out.append((("Sabitler (ad#)" if tr else "Constants (name#)"),
                [(f"{k}#" if k != "pi" else k, d[0 if tr else 1] + f" = {v:.10g}", u) for k, (v, u, d) in CONSTS.items()]))
    return out

