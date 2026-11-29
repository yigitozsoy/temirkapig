"""Mil ve rulmanlar: milin yorulma hesabı (Goodman, Marin katsayıları), kritik devir (Rayleigh + Dunkerley),
rulman ömrü (ISO 281, L₁₀ = (C/P)^p)."""
import math

from .base import Calc, CalcError, In, Out

G = 9.81


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


def size_factor(d):
    """Marin boyut katsayısı k_b (dönen mil, d mm)."""
    if d <= 51:
        return 1.24 * max(d, 2.79) ** -0.107
    return 1.51 * min(d, 254) ** -0.157


def shaft_stress(d, M, T, Kf, Kfs):
    """d mm, M ve T N·mm → σ_a, τ_m (MPa): dönen milde eğilme tam değişken, burulma sabit."""
    return 32 * Kf * M / (math.pi * d ** 3), 16 * Kfs * T / (math.pi * d ** 3)


def goodman_S(d, M, T, v):
    sa, tm = shaft_stress(d, M, T, v["Kf"], v["Kfs"])
    Se = v["ka"] * size_factor(d) * 0.5 * min(v["Su"], 1400)
    return 1 / (sa / Se + math.sqrt(3) * tm / v["Su"]), sa, tm, Se


# ------------------------------------------------------------------ mil yorulması
def _shaft(v):
    L, a, d = v["L"], v["a"], v["d"]
    _req(L > 0 and 0 < a < L, "Yük iki yatak arasında olmalı (0 < a < L)", "The load must lie between the bearings")
    _req(d > 0 and v["Su"] > v["Sy"] > 0, "Çap > 0 ve R_m > R_e olmalı", "Diameter > 0 and S_u > S_y required")
    b = L - a
    F = v["F"] * 1000
    T = v["P"] * 1000 / (2 * math.pi * v["n"] / 60) * 1000            # N·mm
    RA, RB = F * b / L, F * a / L
    Mmax = RA * a
    S, sa, tm, Se = goodman_S(d, Mmax, T, v)
    Sy = v["Sy"] / math.sqrt(sa ** 2 + 3 * tm ** 2)   # ilk akma (en büyük σ + τ)
    lo, hi = 1.0, 2000.0                                                     # hedef güvenlik için çap (ikiye bölme)
    for _ in range(80):
        mid = (lo + hi) / 2
        if goodman_S(mid, Mmax, T, v)[0] >= v["S"]:
            hi = mid
        else:
            lo = mid
    return {"T": T / 1000, "RA": RA / 1000, "RB": RB / 1000, "M": Mmax / 1000, "sa": sa, "tm": tm,
            "kb": size_factor(d), "Se": Se, "SG": S, "Sy_": Sy, "dmin": hi}


SHAFT = Calc(
    id="shaft_fatigue", module="shafts",
    name=("Mil mukavemeti (yorulma)", "Shaft strength (fatigue)"),
    desc=("İki yatak arasında, a uzaklığında radyal kuvvet (dişli / kasnak) ve iletilen güç. Dönen milde eğilme tam "
          "değişken, burulma sabit: Goodman ölçütü 1/S = σ_a/S_e + √3·τ_m/R_m. S_e = k_a·k_b·0,5·R_m (Marin).",
          "Radial load (gear / pulley) at distance a between two bearings, transmitted power. Bending fully reversed, "
          "torsion steady on a rotating shaft: Goodman 1/S = σ_a/S_e + √3·τ_m/S_u, S_e = k_a·k_b·0.5·S_u (Marin)."),
    inputs=[
        In("F", "F", ("radyal kuvvet", "radial force"), "kN", 6, 0.01, 1e4, 2, 0.5),
        In("L", "L", ("yataklar arası", "bearing span"), "mm", 300, 10, 1e4, 1, 10),
        In("a", "a", ("yükün A yatağına uzaklığı", "load distance from A"), "mm", 110, 1, 1e4, 1, 5),
        In("P", "P", ("iletilen güç", "power"), "kW", 15, 0.01, 1e5, 2, 1),
        In("n", "n", ("devir", "speed"), "d/dk", 960, 1, 1e5, 0, 10),
        In("d", "d", ("mil çapı (yük kesitinde)", "shaft diameter (at load)"), "mm", 40, 2, 1000, 1, 1),
        In("Su", "R_m", ("çekme dayanımı", "ultimate strength"), "MPa", 600, 100, 2500, 0, 10),
        In("Sy", "R_e", ("akma dayanımı", "yield strength"), "MPa", 350, 50, 2400, 0, 10),
        In("ka", "k_a", ("yüzey katsayısı", "surface factor"), "", 0.85, 0.2, 1, 3, 0.01),
        In("Kf", "K_f", ("eğilme çentik katsayısı", "bending notch factor"), "", 1.7, 1, 5, 2, 0.05),
        In("Kfs", "K_fs", ("burulma çentik katsayısı", "torsion notch factor"), "", 1.5, 1, 5, 2, 0.05),
        In("S", "S", ("hedef güvenlik", "target safety"), "", 2, 1, 10, 2, 0.1),
    ],
    outputs=[
        Out("T", "T", ("burulma momenti", "torque"), "N·m", "P / ω"),
        Out("RA", "R_A", ("A yatak tepkisi", "reaction A"), "kN", "F·(L − a) / L"),
        Out("RB", "R_B", ("B yatak tepkisi", "reaction B"), "kN", "F·a / L"),
        Out("M", "M", ("en büyük eğilme momenti", "maximum bending moment"), "N·m", "R_A·a"),
        Out("sa", "σ_a", ("eğilme gerilme genliği", "bending stress amplitude"), "MPa", "32·K_f·M / (π·d³)"),
        Out("tm", "τ_m", ("ortalama burulma gerilmesi", "mean torsional stress"), "MPa", "16·K_fs·T / (π·d³)"),
        Out("kb", "k_b", ("boyut katsayısı", "size factor"), "", "1,24·d^−0,107 (d ≤ 51)  ·  1,51·d^−0,157"),
        Out("Se", "S_e", ("düzeltilmiş yorulma dayanımı", "corrected endurance limit"), "MPa", "k_a·k_b·0,5·R_m"),
        Out("SG", "S", ("yorulma güvenliği (Goodman)", "fatigue safety (Goodman)"), "", "1 / (σ_a/S_e + √3·τ_m/R_m)"),
        Out("Sy_", "S_y", ("akmaya karşı güvenlik", "safety against yield"), "", "R_e / √(σ_a² + 3τ_m²)"),
        Out("dmin", "d_min", ("hedef güvenlik için çap", "diameter for target safety"), "mm", "S(d) = S_hedef"),
    ],
    fn=_shaft,
)


# ------------------------------------------------------------------ kritik devir
def _critical(v):
    d, L, a = v["d"] / 1000, v["L"] / 1000, v["a"] / 1000
    _req(d > 0 and L > 0 and 0 < a < L, "Disk iki yatak arasında olmalı (0 < a < L)", "The disc must lie between the bearings")
    b = L - a
    E = v["E"] * 1e9
    I = math.pi * d ** 4 / 64
    A = math.pi * d ** 2 / 4
    dst = v["m"] * G * a * a * b * b / (3 * E * I * L)                         # m
    wd = math.sqrt(G / dst) if dst > 0 else float("inf")
    ws = (math.pi / L) ** 2 * math.sqrt(E * I / (v["rho"] * A))                # milin kendi 1. doğal frekansı
    wc = 1 / math.sqrt(1 / wd ** 2 + 1 / ws ** 2)                              # Dunkerley
    k = 30 / math.pi
    ratio = v["n"] / (wc * k)
    state = (("rijit mil (n < 0,7·n_kr)", "rigid shaft (n < 0.7·n_kr)") if ratio < 0.7 else
             ("rezonans bölgesi!", "near resonance!") if ratio < 1.3 else ("esnek mil (n > 1,3·n_kr)", "flexible shaft"))
    return {"delta": dst * 1000, "nd": wd * k, "ns": ws * k, "nkr": wc * k, "ratio": ratio, "state": state,
            "I": I * 1e12}


CRIT = Calc(
    id="shaft_critical", module="shafts",
    name=("Milin kritik devri", "Critical speed of a shaft"),
    desc=("İki yatak arasında tek disk. Diskin statik çökmesinden n = (30/π)·√(g/δ) (Rayleigh), milin kendi kütlesi "
          "için düzgün kiriş frekansı, ikisi Dunkerley ile birleştirilir. Çalışma devri kritik devirden ±%30 uzak olmalı.",
          "A single disc between two bearings. From the static deflection n = (30/π)·√(g/δ) (Rayleigh), the shaft's own "
          "mass as a uniform beam, combined by Dunkerley. Keep the running speed ±30 % away from it."),
    inputs=[
        In("d", "d", ("mil çapı", "shaft diameter"), "mm", 30, 2, 1000, 1, 1),
        In("L", "L", ("yataklar arası", "bearing span"), "mm", 600, 10, 1e4, 1, 10),
        In("a", "a", ("diskin A yatağına uzaklığı", "disc distance from A"), "mm", 300, 1, 1e4, 1, 10),
        In("m", "m", ("disk kütlesi", "disc mass"), "kg", 25, 0.01, 1e5, 2, 1),
        In("n", "n", ("çalışma devri", "running speed"), "d/dk", 1450, 1, 1e5, 0, 10),
        In("E", "E", ("elastisite modülü", "Young's modulus"), "GPa", 210, 10, 500, 0, 5),
        In("rho", "ρ", ("mil yoğunluğu", "shaft density"), "kg/m³", 7850, 1000, 20000, 0, 50),
    ],
    outputs=[
        Out("I", "I", ("atalet momenti", "second moment of area"), "mm⁴", "π·d⁴ / 64"),
        Out("delta", "δ", ("diskin statik çökmesi", "static deflection at disc"), "mm", "m·g·a²·b² / (3·E·I·L)"),
        Out("nd", "n_d", ("disk için kritik devir", "critical speed, disc"), "d/dk", "(30/π)·√(g/δ)"),
        Out("ns", "n_m", ("mil için kritik devir", "critical speed, shaft"), "d/dk", "(30/π)·(π/L)²·√(E·I / (ρ·A))"),
        Out("nkr", "n_kr", ("kritik devir (Dunkerley)", "critical speed (Dunkerley)"), "d/dk", "1/n_kr² = 1/n_d² + 1/n_m²"),
        Out("ratio", "n / n_kr", ("devir oranı", "speed ratio"), "", "n / n_kr"),
        Out("state", "", ("durum", "verdict")),
    ],
    fn=_critical,
)


# ------------------------------------------------------------------ rulman ömrü
BTYPES = ((1.0, ("sabit bilyalı", "deep groove ball")), (2.0, ("silindirik makaralı", "cylindrical roller")))
REL = ((90.0, "%90"), (95.0, "%95"), (96.0, "%96"), (97.0, "%97"), (98.0, "%98"), (99.0, "%99"))
A1 = {90: 1.0, 95: 0.64, 96: 0.55, 97: 0.47, 98: 0.37, 99: 0.25}               # ISO 281 güvenilirlik katsayısı
# sabit bilyalı rulman: F_a / C₀ → e, Y (X = 0,56 F_a/F_r > e iken)
EY = [(0.014, 0.19, 2.30), (0.021, 0.21, 2.15), (0.028, 0.22, 1.99), (0.042, 0.24, 1.85), (0.056, 0.26, 1.71),
      (0.070, 0.27, 1.63), (0.084, 0.28, 1.55), (0.110, 0.30, 1.45), (0.170, 0.34, 1.31), (0.280, 0.38, 1.15),
      (0.420, 0.42, 1.04), (0.560, 0.44, 1.00)]


def e_y(r):
    if r <= EY[0][0]:
        return EY[0][1], EY[0][2]
    for (r0, e0, y0), (r1, e1, y1) in zip(EY, EY[1:]):
        if r <= r1:
            t = (r - r0) / (r1 - r0)
            return e0 + t * (e1 - e0), y0 + t * (y1 - y0)
    return EY[-1][1], EY[-1][2]


def _bearing(v):
    Fr, Fa, n, C, C0 = v["Fr"], v["Fa"], v["n"], v["C"], v["C0"]
    _req(Fr >= 0 and Fa >= 0 and Fr + Fa > 0, "Yükler negatif olamaz, en az biri sıfırdan büyük olmalı",
         "Loads must be non-negative and not both zero")
    _req(n > 0 and C > 0 and C0 > 0, "Devir ve yük sayıları sıfırdan büyük olmalı", "Speed and load ratings must be positive")
    ball = round(v["type"]) == 1
    if ball:
        p = 3.0
        r = Fa / C0
        e, Y = e_y(r)
        if Fr > 0 and Fa / Fr <= e:
            X, Y = 1.0, 0.0
        else:
            X = 0.56
        P = X * Fr + Y * Fa
        P0 = max(Fr, 0.6 * Fr + 0.5 * Fa)
    else:
        _req(Fa <= 0.0 + 1e-12, "Silindirik makaralı rulman (NU) eksenel yük taşımaz: F_a = 0 olmalı",
             "Cylindrical roller bearings (NU) carry no axial load: F_a = 0")
        p, r, e, X, Y = 10 / 3, 0.0, 0.0, 1.0, 0.0
        P = P0 = Fr
    a1 = A1[round(v["rel"])]
    L10 = (C / P) ** p
    L10h = L10 * 1e6 / (60 * n)
    Creq = P * (v["Lreq"] * 60 * n / 1e6 / a1) ** (1 / p)
    return {"r": r, "e": e, "X": X, "Y": Y, "P": P, "L10": L10, "L10h": L10h, "a1": a1, "Lnah": a1 * L10h,
            "Creq": Creq, "s0": C0 / P0,
            "state": (("yeterli", "sufficient") if a1 * L10h >= v["Lreq"] else ("yetersiz: daha büyük rulman", "too short"))}


BEARING = Calc(
    id="bearing_life", module="shafts",
    name=("Rulman ömrü", "Bearing life"),
    desc=("Eşdeğer dinamik yük P = X·F_r + Y·F_a (sabit bilyalıda e ve Y, F_a/C₀'a göre tablodan), nominal ömür "
          "L₁₀ = (C/P)^p milyon devir (bilya p = 3, makara p = 10/3), güvenilirlik katsayısı a₁ (ISO 281).",
          "Equivalent dynamic load P = X·F_r + Y·F_a (ball bearing e and Y from F_a/C₀ table), basic rating life "
          "L₁₀ = (C/P)^p million revolutions (ball p = 3, roller p = 10/3), reliability factor a₁ (ISO 281)."),
    inputs=[
        In("type", "", ("rulman tipi", "bearing type"), "", 1, choices=BTYPES),
        In("Fr", "F_r", ("radyal yük", "radial load"), "kN", 4.2, 0, 1e4, 2, 0.1),
        In("Fa", "F_a", ("eksenel yük", "axial load"), "kN", 1.5, 0, 1e4, 2, 0.1),
        In("n", "n", ("devir", "speed"), "d/dk", 960, 1, 1e5, 0, 10),
        In("C", "C", ("dinamik yük sayısı", "dynamic load rating"), "kN", 61.8, 0.1, 1e5, 2, 0.5),
        In("C0", "C₀", ("statik yük sayısı", "static load rating"), "kN", 38, 0.1, 1e5, 2, 0.5),
        In("rel", "", ("güvenilirlik", "reliability"), "", 90, choices=REL),
        In("Lreq", "L_h,ist", ("istenen ömür", "required life"), "h", 20000, 1, 1e7, 0, 1000),
    ],
    outputs=[
        Out("r", "F_a / C₀", ("eksenel yük oranı", "axial load ratio"), "", "F_a / C₀"),
        Out("e", "e", ("sınır değer", "limit value"), "", "tablo (F_a / C₀)"),
        Out("X", "X", ("radyal katsayı", "radial factor"), "", "F_a/F_r ≤ e: 1 · değilse 0,56"),
        Out("Y", "Y", ("eksenel katsayı", "axial factor"), "", "F_a/F_r ≤ e: 0 · değilse tablo"),
        Out("P", "P", ("eşdeğer dinamik yük", "equivalent dynamic load"), "kN", "X·F_r + Y·F_a"),
        Out("L10", "L₁₀", ("nominal ömür", "basic rating life"), "10⁶ dev", "(C / P)^p"),
        Out("L10h", "L₁₀h", ("nominal ömür (saat)", "basic rating life (hours)"), "h", "10⁶·L₁₀ / (60·n)"),
        Out("a1", "a₁", ("güvenilirlik katsayısı", "reliability factor"), "", "ISO 281"),
        Out("Lnah", "L_nh", ("düzeltilmiş ömür", "adjusted life"), "h", "a₁·L₁₀h"),
        Out("Creq", "C_gerekli", ("istenen ömür için C", "C for required life"), "kN", "P·(60·n·L_h / (10⁶·a₁))^(1/p)"),
        Out("s0", "s₀", ("statik güvenlik", "static safety"), "", "C₀ / P₀,  P₀ = max(F_r, 0,6F_r + 0,5F_a)"),
        Out("state", "", ("sonuç", "verdict")),
    ],
    fn=_bearing,
)

CALCS = [SHAFT, CRIT, BEARING]
