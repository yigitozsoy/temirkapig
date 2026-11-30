"""Akışkanlar mekaniği: düz boruda kayıp, yerel kayıplı boru hattı ve pompa gücü, orifis / lüle / venturi
ile debi ölçümü (ISO 5167)."""
import math

from .base import Calc, CalcError, In, Out

G = 9.80665


def friction(re, rel_rough):
    """Darcy sürtünme katsayısı: laminerde 64/Re, değilse Swamee–Jain (Colebrook'a ±%1)."""
    if re < 2300:
        return 64 / re
    return 0.25 / math.log10(rel_rough / 3.7 + 5.74 / re ** 0.9) ** 2


def _pipe(v):
    rho, mu, vel = v["rho"], v["mu"], v["v"]
    d, L, eps = v["d"] / 1000, v["L"], v["eps"] / 1000
    if rho <= 0 or mu <= 0 or vel <= 0 or d <= 0:
        raise CalcError("Yoğunluk, viskozite, hız ve çap sıfırdan büyük olmalı",
                        "Density, viscosity, velocity and diameter must be positive")
    re = rho * vel * d / mu
    f = friction(re, eps / d)
    dp = f * (L / d) * rho * vel ** 2 / 2
    regime = (("laminer", "laminar") if re < 2300 else
              ("geçiş bölgesi", "transitional") if re < 4000 else ("türbülanslı", "turbulent"))
    return {"re": re, "regime": regime, "f": f, "dp": dp / 1000, "hf": dp / (rho * G),
            "q": vel * math.pi * d ** 2 / 4 * 1000}


PIPE = Calc(
    id="pipe_loss", module="fluids",
    name=("Boruda basınç kaybı", "Pipe pressure loss"),
    desc=("Dairesel düz boruda tam gelişmiş akış: Reynolds sayısı, Darcy sürtünme katsayısı (Swamee–Jain) ve "
          "Darcy–Weisbach ile sürekli kayıp. Varsayılanlar 20 °C su, ticari çelik boru.",
          "Fully developed flow in a straight circular pipe: Reynolds number, Darcy friction factor (Swamee–Jain) and "
          "major loss by Darcy–Weisbach. Defaults are water at 20 °C in commercial steel pipe."),
    inputs=[
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("mu", "μ", ("dinamik viskozite", "dynamic viscosity"), "Pa·s", 0.001002, 1e-7, 100, 6, 0.0001),
        In("v", "V", ("ortalama hız", "mean velocity"), "m/s", 2, 0.0001, 500, 3, 0.1),
        In("d", "D", ("iç çap", "inner diameter"), "mm", 50, 0.1, 10000, 2, 1),
        In("L", "L", ("boru boyu", "pipe length"), "m", 10, 0, 1e6, 2, 1),
        In("eps", "ε", ("yüzey pürüzlülüğü", "surface roughness"), "mm", 0.045, 0, 50, 4, 0.005),
    ],
    outputs=[
        Out("re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "ρ·V·D / μ"),
        Out("regime", "", ("akış rejimi", "flow regime"), "", "Re < 2300 laminer"),
        Out("f", "f", ("Darcy sürtünme katsayısı", "Darcy friction factor"), "", "Swamee–Jain"),
        Out("dp", "Δp", ("basınç kaybı", "pressure loss"), "kPa", "f·(L/D)·ρV²/2"),
        Out("hf", "h_f", ("yük kaybı", "head loss"), "m", "Δp / (ρ·g)"),
        Out("q", "Q", ("debi", "flow rate"), "L/s", "V·πD²/4"),
    ],
    fn=_pipe,
)


# ================================================================ boru hattı (yerel kayıplar, pompa)
K_ELBOW, K_VALVE, K_CHECK = 0.75, 0.2, 2.0         # 90° standart dirsek, açık sürgülü vana, çekvalf (tipik)


def _system(v):
    rho, mu = v["rho"], v["mu"]
    Q, d, L, eps = v["Q"] / 3600, v["d"] / 1000, v["L"], v["eps"] / 1000
    if rho <= 0 or mu <= 0 or Q <= 0 or d <= 0:
        raise CalcError("Yoğunluk, viskozite, debi ve çap sıfırdan büyük olmalı",
                        "Density, viscosity, flow rate and diameter must be positive")
    vel = Q / (math.pi * d * d / 4)
    re = rho * vel * d / mu
    f = friction(re, eps / d)
    dyn = vel * vel / (2 * G)
    hf = f * L / d * dyn
    K = v["n_elb"] * K_ELBOW + v["n_valve"] * K_VALVE + v["n_check"] * K_CHECK + v["Kx"]
    hm = K * dyn
    H = v["dz"] + hf + hm + v["dp2"] * 1e5 / (rho * G)
    P = rho * G * Q * H
    regime = (("laminer", "laminar") if re < 2300 else
              ("geçiş bölgesi", "transitional") if re < 4000 else ("türbülanslı", "turbulent"))
    return {"v": vel, "re": re, "regime": regime, "f": f, "hf": hf, "K": K, "hm": hm,
            "dpl": rho * G * (hf + hm) / 1000, "H": H, "Ph": P / 1000, "Pm": P / v["eta"] / 1000,
            "share": 100 * hm / (hf + hm) if hf + hm > 0 else 0.0}


SYSTEM = Calc(
    id="pipe_system", module="fluids",
    name=("Boru hattı ve pompa gücü", "Pipe system and pump power"),
    desc=("Dirsek, vana ve çekvalfli boru hattı: sürekli (Darcy–Weisbach) ve yerel kayıplar (K katsayıları), yükseklik ve "
          "basınç farkıyla gereken pompa basma yüksekliği, hidrolik ve mil gücü. Varsayılan 20 °C su.",
          "Pipe run with elbows, valves and a check valve: major (Darcy–Weisbach) and minor losses (K factors), required "
          "pump head with elevation and pressure difference, hydraulic and shaft power. Defaults: water at 20 °C."),
    inputs=[
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("mu", "μ", ("dinamik viskozite", "dynamic viscosity"), "Pa·s", 0.001002, 1e-7, 100, 6, 0.0001),
        In("Q", "Q", ("debi", "flow rate"), "m³/h", 30, 0.001, 1e6, 2, 1),
        In("d", "D", ("boru iç çapı", "pipe inner diameter"), "mm", 80, 1, 10000, 1, 5),
        In("L", "L", ("toplam boru boyu", "total pipe length"), "m", 120, 0, 1e6, 1, 5),
        In("eps", "ε", ("yüzey pürüzlülüğü", "surface roughness"), "mm", 0.045, 0, 50, 4, 0.005),
        In("dz", "Δz", ("yükseklik farkı (çıkış − giriş)", "elevation gain"), "m", 15, -1e4, 1e4, 2, 1),
        In("dp2", "Δp", ("basınç farkı (çıkış − giriş)", "pressure difference"), "bar", 0, -1e3, 1e3, 2, 0.5),
        In("n_elb", "", ("90° dirsek sayısı (K = 0,75)", "90° elbows (K = 0.75)"), "", 6, 0, 500, 0, 1),
        In("n_valve", "", ("sürgülü vana sayısı (K = 0,2)", "gate valves (K = 0.2)"), "", 2, 0, 500, 0, 1),
        In("n_check", "", ("çekvalf sayısı (K = 2)", "check valves (K = 2)"), "", 1, 0, 100, 0, 1),
        In("Kx", "K_d", ("diğer kayıplar (giriş 0,5 + çıkış 1)", "other losses (entry 0.5 + exit 1)"), "", 1.5, 0, 1000, 2,
           0.1),
        In("eta", "η", ("pompa verimi", "pump efficiency"), "", 0.7, 0.05, 1, 2, 0.05),
    ],
    outputs=[
        Out("v", "V", ("ortalama hız", "mean velocity"), "m/s", "4Q / (π·D²)"),
        Out("re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "ρ·V·D / μ"),
        Out("regime", "", ("akış rejimi", "flow regime"), ""),
        Out("f", "f", ("Darcy sürtünme katsayısı", "Darcy friction factor"), "", "Swamee–Jain"),
        Out("hf", "h_f", ("sürekli kayıp", "major loss"), "m", "f·(L/D)·V²/2g"),
        Out("K", "ΣK", ("yerel kayıp katsayıları toplamı", "sum of K factors"), ""),
        Out("hm", "h_m", ("yerel kayıp", "minor loss"), "m", "ΣK·V²/2g"),
        Out("share", "", ("yerel kayıpların payı", "minor loss share"), "%", "h_m / (h_f + h_m)"),
        Out("dpl", "Δp_k", ("kayıplardan basınç düşümü", "pressure drop from losses"), "kPa", "ρ·g·(h_f + h_m)"),
        Out("H", "H", ("gereken basma yüksekliği", "required pump head"), "m", "Δz + Δp/ρg + h_f + h_m"),
        Out("Ph", "P_h", ("hidrolik güç", "hydraulic power"), "kW", "ρ·g·Q·H"),
        Out("Pm", "P", ("mil gücü", "shaft power"), "kW", "P_h / η"),
    ],
    fn=_system,
)


# ================================================================ debi ölçümü (ISO 5167)
METERS = ((1, ("orifis (köşe basınç alma)", "orifice (corner taps)")), (2, ("ISA 1932 lülesi", "ISA 1932 nozzle")),
          (3, ("klasik venturi", "classical venturi")))


def discharge(kind, beta, re):
    """Boşalma katsayısı C (ISO 5167-2/-3/-4)."""
    if kind == 1:                                          # Reader-Harris/Gallagher, köşe basınç alma (L1 = L2 = 0)
        A = (19000 * beta / re) ** 0.8
        return (0.5961 + 0.0261 * beta ** 2 - 0.216 * beta ** 8 + 0.000521 * (1e6 * beta / re) ** 0.7
                + (0.0188 + 0.0063 * A) * beta ** 3.5 * (1e6 / re) ** 0.3)
    if kind == 2:
        return 0.99 - 0.2262 * beta ** 4.1 - (0.00175 * beta ** 2 - 0.0033 * beta ** 4.15) * (1e6 / re) ** 1.15
    return 0.995


def _meter(v):
    kind = round(v["kind"])
    D, d, dp, rho, mu = v["D"] / 1000, v["dd"] / 1000, v["dp"] * 1000, v["rho"], v["mu"]
    if D <= 0 or not 0 < d < D or dp <= 0 or rho <= 0 or mu <= 0:
        raise CalcError("Daralma çapı boru çapından küçük, fark basınç pozitif olmalı",
                        "Throat must be smaller than the pipe and the differential pressure positive")
    beta = d / D
    E = 1 / math.sqrt(1 - beta ** 4)
    Ad = math.pi * d * d / 4
    re, C = 1e5, 0.6
    for _ in range(40):                                    # C(Re) → Q → Re yinelemesi
        C = discharge(kind, beta, max(re, 1.0))
        q = C * E * Ad * math.sqrt(2 * dp / rho)
        re_new = 4 * rho * q / (math.pi * D * mu)
        done = abs(re_new - re) < 1e-7 * re
        re = re_new
        if done:
            break
    q = C * E * Ad * math.sqrt(2 * dp / rho)
    if kind == 3:
        loss = 0.12 * dp
    else:
        s = math.sqrt(1 - beta ** 4 * (1 - C * C))
        loss = (s - C * beta ** 2) / (s + C * beta ** 2) * dp
    return {"beta": beta, "C": C, "E": E, "Q": q * 3600, "m": q * rho, "vd": q / Ad, "V": q / (math.pi * D * D / 4),
            "re": re, "loss": loss / 1000, "lossr": 100 * loss / dp}


METER = Calc(
    id="orifice", module="fluids",
    name=("Debi ölçümü: orifis, lüle, venturi", "Flow metering: orifice, nozzle, venturi"),
    desc=("Fark basınçlı debi ölçer: çap oranı, boşalma katsayısı (ISO 5167, Reynolds sayısına bağlı, yinelemeli), "
          "hacimsel ve kütlesel debi, kalıcı basınç kaybı. Sıvılar için (genleşme katsayısı 1).",
          "Differential pressure flow meter: diameter ratio, discharge coefficient (ISO 5167, Reynolds dependent, "
          "iterated), volume and mass flow, permanent pressure loss. For liquids (expansibility 1)."),
    inputs=[
        In("kind", "", ("ölçer", "meter"), "", 1, choices=METERS),
        In("D", "D", ("boru iç çapı", "pipe inner diameter"), "mm", 100, 5, 5000, 1, 5),
        In("dd", "d", ("daralma çapı", "throat / bore diameter"), "mm", 60, 1, 5000, 1, 1),
        In("dp", "Δp", ("fark basınç", "differential pressure"), "kPa", 25, 0.001, 1e5, 3, 1),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("mu", "μ", ("dinamik viskozite", "dynamic viscosity"), "Pa·s", 0.001002, 1e-7, 100, 6, 0.0001),
    ],
    outputs=[
        Out("beta", "β", ("çap oranı", "diameter ratio"), "", "d / D"),
        Out("C", "C", ("boşalma katsayısı", "discharge coefficient"), "", "ISO 5167 (Reader-Harris/Gallagher)"),
        Out("E", "E", ("yaklaşma hızı katsayısı", "velocity of approach factor"), "", "1 / √(1 − β⁴)"),
        Out("Q", "Q", ("hacimsel debi", "volume flow"), "m³/h", "C·E·(π/4)·d²·√(2Δp/ρ)"),
        Out("m", "ṁ", ("kütlesel debi", "mass flow"), "kg/s", "ρ·Q"),
        Out("V", "V", ("borudaki hız", "pipe velocity"), "m/s", "4Q / (π·D²)"),
        Out("vd", "V_d", ("daralmadaki hız", "throat velocity"), "m/s", "4Q / (π·d²)"),
        Out("re", "Re_D", ("Reynolds sayısı (boru)", "Reynolds number (pipe)"), "", "ρ·V·D / μ"),
        Out("loss", "Δϖ", ("kalıcı basınç kaybı", "permanent pressure loss"), "kPa", "ISO 5167 (venturi ≈ 0,12·Δp)"),
        Out("lossr", "", ("kaybın fark basınca oranı", "loss / differential"), "%", "Δϖ / Δp"),
    ],
    fn=_meter,
)

CALCS = [PIPE, SYSTEM, METER]
