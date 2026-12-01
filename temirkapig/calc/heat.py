"""Isı transferi: düzlem duvar, çok katmanlı duvar (TS 825 / EN ISO 6946, yoğuşma), yalıtımlı boru (EN ISO 12241),
kanatçık ve soğutucu, ısı değiştirici (LMTD + ε-NTU), taşınım katsayısı (Çengel ekleri özellikleriyle), ışınım
(kalkanlı), toplu kapasite geçici rejim.

Hava (1 atm) ve su (doymuş sıvı) özellikleri Çengel & Ghajar Tablo A-15 / A-9'dan, aralarda doğrusal ara değer."""
import bisect
import math

from .base import Calc, CalcError, Case, In, Out, fmt
from .checks import BAD, OK, WARN, Notes

SIGMA = 5.670374e-8          # Stefan–Boltzmann, W/m²K⁴
G = 9.80665
K0 = 273.15


def _wall(v):
    k, A, L = v["k"], v["A"], v["L"] / 1000
    if k <= 0 or A <= 0 or L <= 0:
        raise CalcError("Isıl iletkenlik, alan ve kalınlık sıfırdan büyük olmalı",
                        "Conductivity, area and thickness must be positive")
    R = L / (k * A)
    q = (v["t1"] - v["t2"]) / R
    return {"R": R, "q": q, "qf": q / A}


WALL = Calc(
    id="plane_wall", module="heat",
    name=("Düzlem duvarda iletim", "Conduction through a plane wall"),
    desc=("Tek katmanlı düzlem duvarda kararlı, tek boyutlu ısı iletimi (Fourier yasası).",
          "Steady one-dimensional conduction through a single-layer plane wall (Fourier's law)."),
    inputs=[
        In("k", "k", ("ısıl iletkenlik", "thermal conductivity"), "W/m·K", 0.8, 1e-4, 5000, 3, 0.05),
        In("A", "A", ("yüzey alanı", "area"), "m²", 10, 1e-6, 1e6, 3, 1),
        In("L", "L", ("kalınlık", "thickness"), "mm", 200, 0.001, 1e5, 2, 10),
        In("t1", "T₁", ("iç yüzey sıcaklığı", "inner surface temperature"), "°C", 20, -273, 5000, 1, 1),
        In("t2", "T₂", ("dış yüzey sıcaklığı", "outer surface temperature"), "°C", 0, -273, 5000, 1, 1),
    ],
    outputs=[
        Out("R", "R", ("ısıl direnç", "thermal resistance"), "K/W", "L / (k·A)"),
        Out("q", "Q̇", ("ısı akışı", "heat rate"), "W", "(T₁ − T₂) / R"),
        Out("qf", "q″", ("ısı akısı", "heat flux"), "W/m²", "Q̇ / A"),
    ],
    fn=_wall,
)


# ================================================================ özellik tabloları
# hava, 1 atm (Çengel & Ghajar Tablo A-15): T °C, ρ kg/m³, c_p J/kgK, k W/mK, ν m²/s, Pr
AIR = [
    (-50, 1.582, 999, 0.01979, 9.319e-6, 0.7440), (-40, 1.514, 1002, 0.02057, 1.008e-5, 0.7436),
    (-30, 1.451, 1004, 0.02134, 1.087e-5, 0.7425), (-20, 1.394, 1005, 0.02211, 1.169e-5, 0.7408),
    (-10, 1.341, 1006, 0.02288, 1.252e-5, 0.7387), (0, 1.292, 1006, 0.02364, 1.338e-5, 0.7362),
    (5, 1.269, 1006, 0.02401, 1.382e-5, 0.7350), (10, 1.246, 1006, 0.02439, 1.426e-5, 0.7336),
    (15, 1.225, 1007, 0.02476, 1.470e-5, 0.7323), (20, 1.204, 1007, 0.02514, 1.516e-5, 0.7309),
    (25, 1.184, 1007, 0.02551, 1.562e-5, 0.7296), (30, 1.164, 1007, 0.02588, 1.608e-5, 0.7282),
    (35, 1.145, 1007, 0.02625, 1.655e-5, 0.7268), (40, 1.127, 1007, 0.02662, 1.702e-5, 0.7255),
    (45, 1.109, 1007, 0.02699, 1.750e-5, 0.7241), (50, 1.092, 1007, 0.02735, 1.798e-5, 0.7228),
    (60, 1.059, 1007, 0.02808, 1.896e-5, 0.7202), (70, 1.028, 1007, 0.02881, 1.995e-5, 0.7177),
    (80, 0.9994, 1008, 0.02953, 2.097e-5, 0.7154), (90, 0.9718, 1008, 0.03024, 2.201e-5, 0.7132),
    (100, 0.9458, 1009, 0.03095, 2.306e-5, 0.7111), (120, 0.8977, 1011, 0.03235, 2.522e-5, 0.7073),
    (140, 0.8542, 1013, 0.03374, 2.745e-5, 0.7041), (160, 0.8148, 1016, 0.03511, 2.975e-5, 0.7014),
    (180, 0.7788, 1019, 0.03646, 3.212e-5, 0.6992), (200, 0.7459, 1023, 0.03779, 3.455e-5, 0.6974),
    (250, 0.6746, 1033, 0.04104, 4.091e-5, 0.6946), (300, 0.6158, 1044, 0.04418, 4.765e-5, 0.6935),
    (350, 0.5664, 1056, 0.04721, 5.475e-5, 0.6937), (400, 0.5243, 1069, 0.05015, 6.219e-5, 0.6948),
    (450, 0.4880, 1081, 0.05298, 6.997e-5, 0.6965), (500, 0.4565, 1093, 0.05572, 7.806e-5, 0.6986),
    (600, 0.4042, 1115, 0.06093, 9.515e-5, 0.7037), (700, 0.3627, 1135, 0.06581, 1.133e-4, 0.7092),
    (800, 0.3289, 1153, 0.07037, 1.326e-4, 0.7149), (900, 0.3008, 1169, 0.07465, 1.529e-4, 0.7206),
    (1000, 0.2772, 1184, 0.07868, 1.741e-4, 0.7260),
]
# doymuş su, sıvı (Çengel & Ghajar Tablo A-9): T °C, ρ kg/m³, c_p J/kgK, k W/mK, μ Pa·s, Pr, β 1/K
WATER = [
    (0.01, 999.8, 4217, 0.561, 1.792e-3, 13.5, -0.068e-3), (5, 999.9, 4205, 0.571, 1.519e-3, 11.2, 0.015e-3),
    (10, 999.7, 4194, 0.580, 1.307e-3, 9.45, 0.0733e-3), (15, 999.1, 4185, 0.589, 1.138e-3, 8.09, 0.138e-3),
    (20, 998.0, 4182, 0.598, 1.002e-3, 7.01, 0.195e-3), (25, 997.0, 4180, 0.607, 0.891e-3, 6.14, 0.247e-3),
    (30, 996.0, 4178, 0.615, 0.798e-3, 5.42, 0.294e-3), (35, 994.0, 4178, 0.623, 0.720e-3, 4.83, 0.337e-3),
    (40, 992.1, 4179, 0.631, 0.653e-3, 4.32, 0.377e-3), (45, 990.1, 4180, 0.637, 0.596e-3, 3.91, 0.415e-3),
    (50, 988.1, 4181, 0.644, 0.547e-3, 3.55, 0.451e-3), (55, 985.2, 4183, 0.649, 0.504e-3, 3.25, 0.484e-3),
    (60, 983.3, 4185, 0.654, 0.467e-3, 2.99, 0.517e-3), (65, 980.4, 4187, 0.659, 0.433e-3, 2.75, 0.548e-3),
    (70, 977.5, 4190, 0.663, 0.404e-3, 2.55, 0.578e-3), (75, 974.7, 4193, 0.667, 0.378e-3, 2.38, 0.607e-3),
    (80, 971.8, 4197, 0.670, 0.355e-3, 2.22, 0.653e-3), (85, 968.1, 4201, 0.673, 0.333e-3, 2.08, 0.670e-3),
    (90, 965.3, 4206, 0.675, 0.315e-3, 1.96, 0.702e-3), (95, 961.5, 4212, 0.677, 0.297e-3, 1.85, 0.716e-3),
    (100, 957.9, 4217, 0.679, 0.282e-3, 1.75, 0.750e-3), (110, 950.6, 4229, 0.682, 0.255e-3, 1.58, 0.798e-3),
    (120, 943.4, 4244, 0.683, 0.232e-3, 1.44, 0.858e-3), (140, 921.7, 4278, 0.683, 0.197e-3, 1.24, 0.970e-3),
    (160, 907.4, 4321, 0.680, 0.170e-3, 1.09, 1.145e-3), (180, 887.3, 4380, 0.673, 0.150e-3, 0.983, 1.310e-3),
    (200, 864.3, 4459, 0.663, 0.134e-3, 0.902, 1.520e-3),
]


def _lerp(tab, T):
    xs = [row[0] for row in tab]
    if T <= xs[0]:
        return tab[0]
    if T >= xs[-1]:
        return tab[-1]
    i = bisect.bisect_right(xs, T) - 1
    a, b = tab[i], tab[i + 1]
    f = (T - a[0]) / (b[0] - a[0])
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def props(fluid, T):
    """Akışkan özellikleri: {rho, cp, k, nu, mu, Pr, beta}. fluid 1 hava (1 atm), 2 su (doymuş sıvı)."""
    if fluid == 2:
        if not 0 <= T <= 200:
            raise CalcError("Su özellikleri 0–200 °C arasında tabloda (Çengel Tablo A-9)",
                            "Water properties are tabulated for 0–200 °C (Çengel Table A-9)")
        _T, rho, cp, k, mu, Pr, beta = _lerp(WATER, T)
        return {"rho": rho, "cp": cp, "k": k, "mu": mu, "nu": mu / rho, "Pr": Pr, "beta": beta}
    if not -50 <= T <= 1000:
        raise CalcError("Hava özellikleri −50…1000 °C arasında tabloda (Çengel Tablo A-15)",
                        "Air properties are tabulated for −50…1000 °C (Çengel Table A-15)")
    _T, rho, cp, k, nu, Pr = _lerp(AIR, T)
    return {"rho": rho, "cp": cp, "k": k, "nu": nu, "mu": nu * rho, "Pr": Pr, "beta": 1 / (T + K0)}


def psat(T):
    """Su buharı doyma basıncı, Pa (Magnus, Sonntag 1990; −45…60 °C)."""
    return 611.2 * math.exp(17.62 * T / (243.12 + T))


def tsat(p):
    g = math.log(p / 611.2)
    return 243.12 * g / (17.62 - g)


# ================================================================ çok katmanlı duvar
# yapı malzemeleri: ad, λ (W/mK) — TS 825 Ek E / EN ISO 10456 tasarım değerleri (yaklaşık; ürünün beyan değeri esastır)
WALL_MATS = [
    (("Alçı sıva", "Gypsum plaster"), 0.40),
    (("Kireç-çimento sıva", "Lime-cement plaster"), 1.00),
    (("Çimento harcı / şap", "Cement mortar / screed"), 1.60),
    (("Dolu tuğla (1800 kg/m³)", "Solid brick (1800 kg/m³)"), 0.81),
    (("Delikli tuğla (≈1000 kg/m³)", "Hollow brick (≈1000 kg/m³)"), 0.45),
    (("Gazbeton (≈500 kg/m³)", "Aerated concrete (≈500 kg/m³)"), 0.16),
    (("Bims blok", "Pumice block"), 0.30),
    (("Betonarme", "Reinforced concrete"), 2.50),
    (("Doğal taş", "Natural stone"), 2.30),
    (("Ahşap (çam)", "Wood (pine)"), 0.13),
    (("Alçı levha", "Gypsum board"), 0.25),
    (("EPS (TS EN 13163)", "EPS (EN 13163)"), 0.040),
    (("Grafitli EPS", "Graphite EPS"), 0.032),
    (("XPS (TS EN 13164)", "XPS (EN 13164)"), 0.035),
    (("Taş yünü levha", "Stone wool board"), 0.040),
    (("Cam yünü", "Glass wool"), 0.037),
    (("Poliüretan (PUR / PIR)", "Polyurethane (PUR / PIR)"), 0.025),
]
WALL_CHOICES = ((0, ("elle λ", "manual λ")),) + tuple(
    (i + 1, (f"{n[0]} · λ = {str(k).replace('.', ',')}", f"{n[1]} · λ = {k}")) for i, (n, k) in enumerate(WALL_MATS))
ELEMS = ((1, ("dış duvar (yatay akış)", "external wall (horizontal flow)")),
         (2, ("çatı / tavan (akış yukarı)", "roof / ceiling (upward flow)")),
         (3, ("döşeme (akış aşağı)", "floor (downward flow)")))
RS = {1: (0.13, 0.04), 2: (0.10, 0.04), 3: (0.17, 0.04)}             # EN ISO 6946 Tablo 7: R_si, R_se
# TS 825:2013 tavsiye edilen en büyük U (W/m²K): bölge -> (duvar, çatı/tavan, döşeme); temsili
U_LIM = {1: (0.70, 0.45, 0.70), 2: (0.60, 0.40, 0.60), 3: (0.50, 0.30, 0.45), 4: (0.40, 0.25, 0.40)}
ZONES = ((1, ("1. bölge (ör. İzmir, Antalya)", "zone 1 (e.g. İzmir)")), (2, ("2. bölge (ör. İstanbul, Bursa)", "zone 2 (e.g. İstanbul)")),
         (3, ("3. bölge (ör. Ankara, Konya)", "zone 3 (e.g. Ankara)")), (4, ("4. bölge (ör. Erzurum, Kars)", "zone 4 (e.g. Erzurum)")))
BOARDS = (20, 30, 40, 50, 60, 70, 80, 100, 120, 140, 150, 160, 180, 200, 250, 300)   # ticari levha kalınlıkları, mm


def layer_k(v, i):
    m = round(v[f"m{i}"])
    return v[f"k{i}"] if m <= 0 else WALL_MATS[m - 1][1]


def layer_name(v, i, tr=True):
    m = round(v[f"m{i}"])
    if m <= 0:
        return f"λ = {v[f'k{i}']:.3g}".replace(".", "," if tr else ".")
    return WALL_MATS[m - 1][0][0 if tr else 1]


def _composite(v):
    n = max(1, min(4, round(v["n"])))
    layers = []
    for i in range(1, n + 1):
        d, k = v[f"d{i}"] / 1000, layer_k(v, i)
        if d <= 0 or k <= 0:
            raise CalcError(f"{i}. katmanın kalınlığı ve λ değeri sıfırdan büyük olmalı",
                            f"Layer {i}: thickness and λ must be positive")
        layers.append((d, k, d / k))
    elem = round(v["elem"])
    Rsi, Rse = (v["Rsi"], v["Rse"]) if round(v["rs"]) == 1 else RS[elem]
    if Rsi < 0 or Rse < 0:
        raise CalcError("Yüzey ısıl dirençleri negatif olamaz", "Surface resistances cannot be negative")
    Rt = Rsi + sum(x[2] for x in layers) + Rse
    U = 1 / Rt
    Ti, To = v["Ti"], v["To"]
    q = U * (Ti - To)
    temps = [Ti - q * Rsi]
    for d, k, R in layers:
        temps.append(temps[-1] - q * R)
    Tsi, Tse = temps[0], temps[-1]
    rh = v["RH"] / 100
    if not 0 < rh < 1:
        raise CalcError("Bağıl nem %0 ile %100 arasında olmalı", "Relative humidity must be between 0 and 100 %")
    pv = rh * psat(Ti)
    Tdew = tsat(pv)
    Tmould = tsat(pv / 0.8)                                  # EN ISO 13788: yüzeyde %80 bağıl nem (küf)
    fRsi = (Tsi - To) / (Ti - To) if Ti != To else 1.0
    Umax = U_LIM[round(v["zone"])][elem - 1]
    # yalıtım katmanı: en küçük λ; sınırı sağlayan kalınlık
    ins = min(range(n), key=lambda j: layers[j][1])
    d_i, k_i, R_i = layers[ins]
    dreq = max(0.0, k_i * (1 / Umax - (Rt - R_i))) * 1000
    dstd = 0.0 if dreq <= 0 else next((b for b in BOARDS if b >= dreq - 1e-9), math.ceil(dreq / 10) * 10)
    nm = (layer_name(v, ins + 1, True), layer_name(v, ins + 1, False))
    txt = lambda tr: " → ".join(f"{t:.1f}".replace(".", "," if tr else ".") for t in [Ti] + temps + [To]) + " °C"
    return {"Rt": Rt, "U": U, "Umax": Umax, "q": q, "Q": q * v["A"], "Tsi": Tsi, "Tse": Tse,
            "temps": (txt(True), txt(False)), "Tdew": Tdew, "Tmould": Tmould, "fRsi": fRsi,
            "ins": (f"{ins + 1}. katman: {nm[0]}", f"layer {ins + 1}: {nm[1]}"), "dreq": dreq, "dstd": dstd,
            "layers": [(d, k, R) for d, k, R in layers], "Tlist": temps, "Rsi": Rsi, "Rse": Rse, "n": n, "ins_i": ins}


def _layer_inputs():
    out = []
    dflt = ((1, 20), (5, 190), (12, 60), (2, 30))           # alçı sıva, delikli tuğla, EPS, kireç-çimento sıva
    for i, (m, d) in enumerate(dflt, 1):
        on = (lambda j: lambda v: round(v["n"]) >= j)(i)
        man = (lambda j: lambda v: round(v["n"]) >= j and round(v[f"m{j}"]) == 0)(i)
        out += [In(f"m{i}", "", (f"{i}. katman malzemesi", f"layer {i} material"), "", m, choices=WALL_CHOICES, show=on),
                In(f"d{i}", f"d_{i}", (f"{i}. katman kalınlığı", f"layer {i} thickness"), "mm", d, 0.1, 5000, 1, 10,
                   show=on),
                In(f"k{i}", f"λ_{i}", (f"{i}. katman ısıl iletkenliği", f"layer {i} conductivity"), "W/m·K", 0.5, 1e-3,
                   500, 3, 0.01, show=man)]
    return out


COMPOSITE = Calc(
    id="composite_wall", module="heat",
    name=("Çok katmanlı duvar ve yalıtım", "Multi-layer wall and insulation"),
    desc=("Yapı elemanında (duvar, çatı, döşeme) 1–4 katman: içten dışa sıralı. Yüzey ısıl dirençleri EN ISO 6946, U "
          "değeri, ısı kaybı, katman ara yüz sıcaklıkları; iç yüzeyde çiğ noktası ve küf sınırı (EN ISO 13788, %80 bağıl "
          "nem). TS 825 bölgesinin U sınırını sağlayan yalıtım kalınlığı ve seçilecek ticari levha. Dış sıcaklık TS 2164 "
          "proje değeri (ör. Ankara −12 °C).",
          "Building element (wall, roof, floor) with 1–4 layers listed inside to outside. Surface resistances per "
          "EN ISO 6946, U value, heat loss, interface temperatures; dew point and mould limit on the inner surface "
          "(EN ISO 13788, 80 % RH). Insulation thickness meeting the TS 825 zone U limit and the commercial board to pick."),
    inputs=[In("n", "", ("katman sayısı", "number of layers"), "", 4,
               choices=((1, "1"), (2, "2"), (3, "3"), (4, "4")))] + _layer_inputs() + [
        In("elem", "", ("yapı elemanı", "building element"), "", 1, choices=ELEMS),
        In("rs", "", ("yüzey ısıl dirençleri", "surface resistances"), "", 0,
           choices=((0, ("EN ISO 6946 (elemana göre)", "EN ISO 6946 (by element)")), (1, ("elle", "manual")))),
        In("Rsi", "R_si", ("iç yüzey ısıl direnci", "inner surface resistance"), "m²K/W", 0.13, 0, 2, 3, 0.01,
           show=lambda v: round(v["rs"]) == 1),
        In("Rse", "R_se", ("dış yüzey ısıl direnci", "outer surface resistance"), "m²K/W", 0.04, 0, 2, 3, 0.01,
           show=lambda v: round(v["rs"]) == 1),
        In("zone", "", ("TS 825 ısı bölgesi", "TS 825 climate zone"), "", 3, choices=ZONES),
        In("Ti", "T_i", ("iç ortam sıcaklığı", "indoor temperature"), "°C", 20, -40, 60, 1, 1),
        In("To", "T_e", ("dış ortam (proje) sıcaklığı", "outdoor design temperature"), "°C", -12, -50, 60, 1, 1),
        In("RH", "φ_i", ("iç ortam bağıl nemi", "indoor relative humidity"), "%", 50, 1, 99, 0, 5),
        In("A", "A", ("eleman alanı", "element area"), "m²", 10, 0.01, 1e6, 2, 1),
    ],
    outputs=[
        Out("Rt", "R_T", ("toplam ısıl direnç", "total thermal resistance"), "m²K/W", "R_si + Σ d/λ + R_se"),
        Out("U", "U", ("ısı geçirgenlik katsayısı", "thermal transmittance"), "W/m²K", "1 / R_T"),
        Out("Umax", "U_max", ("TS 825 sınırı", "TS 825 limit"), "W/m²K"),
        Out("q", "q″", ("ısı akısı", "heat flux"), "W/m²", "U·(T_i − T_e)"),
        Out("Q", "Q̇", ("ısı kaybı", "heat loss"), "W", "q″·A"),
        Out("Tsi", "T_si", ("iç yüzey sıcaklığı", "inner surface temperature"), "°C", "T_i − q″·R_si"),
        Out("Tse", "T_se", ("dış yüzey sıcaklığı", "outer surface temperature"), "°C", "T_e + q″·R_se"),
        Out("temps", "", ("sıcaklık dağılımı (içten dışa)", "temperature profile (inside → out)"), ""),
        Out("Tdew", "T_d", ("iç havanın çiğ noktası", "indoor dew point"), "°C", "Magnus"),
        Out("Tmould", "T_si,min", ("küf sınırı (yüzeyde %80 BN)", "mould limit (80 % RH at surface)"), "°C",
            "p_v / 0,8 doyma sıcaklığı"),
        Out("fRsi", "f_Rsi", ("sıcaklık faktörü", "temperature factor"), "", "(T_si − T_e) / (T_i − T_e)"),
        Out("ins", "", ("yalıtım katmanı (en küçük λ)", "insulation layer (lowest λ)"), ""),
        Out("dreq", "d_gerek", ("sınırı sağlayan kalınlık", "thickness for the limit"), "mm",
            "λ·(1/U_max − (R_T − d/λ))"),
        Out("dstd", "d_seç", ("seçilecek ticari kalınlık", "commercial board to use"), "mm"),
    ],
    fn=_composite,
    refs=("TS 825 Binalarda ısı yalıtım kuralları (2013), Ek E λ değerleri ve tavsiye U değerleri",
          "TS EN ISO 6946 Yapı bileşenleri: ısıl direnç ve ısıl geçirgenlik (yüzey dirençleri Tablo 7)",
          "TS EN ISO 13788 Yüzey sıcaklığı ve yoğuşma (küf ölçütü, %80 bağıl nem)",
          "TS 2164 Kalorifer tesisatı projelendirme kuralları (dış proje sıcaklıkları)"),
)


# ================================================================ yalıtımlı boru
DN = ((15, 21.3), (20, 26.9), (25, 33.7), (32, 42.4), (40, 48.3), (50, 60.3), (65, 76.1), (80, 88.9), (100, 114.3),
      (125, 139.7), (150, 168.3), (200, 219.1), (250, 273.0), (300, 323.9))
DN_OD = dict(DN)
DN_CHOICES = ((0, ("elle (dış çap)", "manual (outer diameter)")),) + tuple(
    (dn, f"DN{dn} · Ø{str(od).replace('.', ',')}") for dn, od in DN)
# yalıtım malzemesi: ad, λ (W/mK, ortalama 40 °C civarı), en yüksek işletme sıcaklığı °C (temsili)
PIPE_INS = [
    (("Taş yünü boru kabuğu", "Stone wool pipe section"), 0.040, 650),
    (("Cam yünü boru kabuğu", "Glass wool pipe section"), 0.037, 250),
    (("Elastomerik kauçuk köpük", "Elastomeric foam"), 0.036, 105),
    (("PE köpük", "PE foam"), 0.040, 90),
    (("Poliüretan / PIR kabuk", "PUR / PIR section"), 0.028, 140),
    (("Aerojel battaniye", "Aerogel blanket"), 0.021, 200),
]
INS_CHOICES = ((0, ("elle λ", "manual λ")),) + tuple(
    (i + 1, (f"{n[0]} · λ = {str(k).replace('.', ',')}", f"{n[1]} · λ = {k}")) for i, (n, k, _t) in enumerate(PIPE_INS))
PLACES = ((1, ("kapalı ortam, yatay boru", "indoors, horizontal pipe")), (2, ("kapalı ortam, düşey boru", "indoors, vertical pipe")),
          (3, ("açık hava (rüzgâr)", "outdoors (wind)")), (4, ("elle h_o", "manual h_o")))
JACKETS = ((0.9, ("boyalı yüzey / PVC kaplama · ε = 0,9", "painted / PVC jacket · ε = 0.9")),
           (0.44, ("galvaniz sac, tozlu · ε = 0,44", "galvanised sheet, dusty · ε = 0.44")),
           (0.26, ("galvaniz sac, temiz · ε = 0,26", "galvanised sheet, clean · ε = 0.26")),
           (0.15, ("paslanmaz sac · ε = 0,15", "stainless sheet · ε = 0.15")),
           (0.13, ("alüminyum sac, oksitli · ε = 0,13", "aluminium sheet, oxidised · ε = 0.13")),
           (0.05, ("alüminyum, parlak · ε = 0,05", "aluminium, bright · ε = 0.05")))
EPS_BARE = 0.9                                                     # çıplak (boyalı) çelik boru


def h_outer(place, D, dT, Ts, Ta, eps, w=0.0, H=1.0):
    """EN ISO 12241 dış yüzey katsayısı h_cv + h_r (W/m²K). D dış çap (m), dT = |T_s − T_a|."""
    dT = max(abs(dT), 1e-6)
    if place == 1:
        hcv = 1.25 * (dT / D) ** 0.25 if D ** 3 * dT <= 10 else 1.21 * dT ** (1 / 3)
    elif place == 2:
        hcv = 1.32 * (dT / H) ** 0.25 if H ** 3 * dT <= 10 else 1.74 * dT ** (1 / 3)
    else:
        w = max(w, 0.0)
        hcv = 8.1e-3 / D + 3.14 * math.sqrt(w / D) if w * D <= 8.55e-3 else 8.9 * w ** 0.9 / D ** 0.1
    a, b = Ts + K0, Ta + K0
    hr = eps * SIGMA * (a * a + b * b) * (a + b)
    return hcv, hr


def _pipe_q(v, Do, tins, kins, bare=False):
    """Metre başına ısı akışı q′ (W/m), yüzey sıcaklığı, dış katsayı; tins mm."""
    tp, kp = v["tp"] / 1000, v["kp"]
    Di = Do - 2 * tp
    if Di <= 0:
        raise CalcError("Et kalınlığı borunun yarıçapından küçük olmalı", "Wall thickness must be less than the radius")
    D2 = Do + 2 * tins / 1000
    Rin = 1 / (v["hi"] * math.pi * Di) + math.log(Do / Di) / (2 * math.pi * kp)
    if tins > 0:
        Rin += math.log(D2 / Do) / (2 * math.pi * kins)
    Tf, Ta, place = v["Tf"], v["Ta"], round(v["place"])
    eps = EPS_BARE if bare else v["eps"]
    Ts, h = Ta + 0.3 * (Tf - Ta), v["ho"]
    for _ in range(300):
        if place != 4:
            hcv, hr = h_outer(place, D2, Ts - Ta, Ts, Ta, eps, v["w"], max(v["L"], 0.1))
            h = hcv + hr
        Rs = 1 / (h * math.pi * D2)
        q = (Tf - Ta) / (Rin + Rs)
        Tn = Ta + q * Rs
        if abs(Tn - Ts) < 1e-7:
            Ts = Tn
            break
        Ts = 0.5 * Ts + 0.5 * Tn
    return q, Ts, h, Rin + Rs, D2


def _pipe_ins(v):
    dn = round(v["dn"])
    Do = (DN_OD.get(dn, v["Do"]) if dn > 0 else v["Do"]) / 1000
    mi = round(v["ins"])
    kins = v["kins"] if mi <= 0 else PIPE_INS[mi - 1][1]
    tins = v["tins"]
    for key, x in (("Do", Do), ("kins", kins), ("hi", v["hi"]), ("kp", v["kp"])):
        if x <= 0:
            raise CalcError("Çap, ısıl iletkenlikler ve iç taşınım katsayısı sıfırdan büyük olmalı",
                            "Diameter, conductivities and inner film coefficient must be positive")
    if tins < 0:
        raise CalcError("Yalıtım kalınlığı negatif olamaz", "Insulation thickness cannot be negative")
    if round(v["place"]) == 4 and v["ho"] <= 0:
        raise CalcError("Dış yüzey katsayısı sıfırdan büyük olmalı", "Outer coefficient must be positive")
    q, Ts, h, Rt, D2 = _pipe_q(v, Do, tins, kins)
    q0, Ts0, h0, _R0, _ = _pipe_q(v, Do, 0, kins, bare=True)
    L, hrs, price = v["L"], v["hours"], v["price"]
    E = abs(q) * L * hrs / 1000
    E0 = abs(q0) * L * hrs / 1000
    tmax = max(3 * tins, 100.0)
    curve = [(t, abs(_pipe_q(v, Do, t, kins)[0])) for t in [tmax * k / 40 for k in range(41)]]
    return {"Do": Do * 1000, "D2": D2 * 1000, "Rt": Rt, "ho": h, "Ts": Ts, "q": abs(q), "q0": abs(q0),
            "eff": (1 - abs(q) / abs(q0)) * 100 if q0 else 0.0, "rcr": kins / h * 1000, "Q": abs(q) * L,
            "E": E, "cost": E * price, "save": (E0 - E) * price, "curve": curve, "Ts0": Ts0, "kins_v": kins}


PIPE_INS_CALC = Calc(
    id="pipe_insulation", module="heat",
    name=("Yalıtımlı boru: ısı kaybı ve yüzey sıcaklığı", "Insulated pipe: heat loss and surface temperature"),
    desc=("Çelik boru + yalıtım + kaplama: radyal iletim, iç taşınım ve dış yüzeyde taşınım + ışınım (EN ISO 12241, "
          "yüzey sıcaklığı yinelemeyle). Metre başına kayıp, çıplak boruya göre yalıtım verimi, kritik yalıtım yarıçapı, "
          "yıllık enerji kaybı ve maliyeti; soğuk hatta yüzeyde yoğuşma denetimi. λ ortalama yalıtım sıcaklığındaki "
          "beyan değeri olmalı.",
          "Steel pipe + insulation + jacket: radial conduction, inner convection and outer convection + radiation "
          "(EN ISO 12241, surface temperature iterated). Loss per metre, efficiency against the bare pipe, critical "
          "radius, annual energy and cost; surface condensation check for cold lines."),
    inputs=[
        In("dn", "", ("boru (EN 10255 / EN 10220)", "pipe (EN 10255 / EN 10220)"), "", 50, choices=DN_CHOICES),
        In("Do", "D_d", ("boru dış çapı", "pipe outer diameter"), "mm", 60.3, 1, 3000, 1, 1,
           show=lambda v: round(v["dn"]) == 0),
        In("tp", "s", ("boru et kalınlığı", "pipe wall thickness"), "mm", 3.6, 0.1, 100, 2, 0.1),
        In("kp", "λ_b", ("boru ısıl iletkenliği (çelik ≈ 50)", "pipe conductivity (steel ≈ 50)"), "W/m·K", 50, 0.05, 500,
           2, 1),
        In("ins", "", ("yalıtım malzemesi", "insulation material"), "", 1, choices=INS_CHOICES),
        In("kins", "λ_y", ("yalıtım ısıl iletkenliği", "insulation conductivity"), "W/m·K", 0.04, 0.005, 5, 4, 0.001,
           show=lambda v: round(v["ins"]) == 0),
        In("tins", "δ", ("yalıtım kalınlığı", "insulation thickness"), "mm", 30, 0, 500, 1, 5),
        In("Tf", "T_f", ("akışkan sıcaklığı", "fluid temperature"), "°C", 80, -100, 600, 1, 5),
        In("hi", "h_i", ("iç taşınım katsayısı", "inner film coefficient"), "W/m²K", 1500, 1, 1e5, 1, 100),
        In("Ta", "T_a", ("ortam sıcaklığı", "ambient temperature"), "°C", 20, -50, 100, 1, 1),
        In("place", "", ("konum / dış katsayı", "location / outer coefficient"), "", 1, choices=PLACES),
        In("w", "w", ("rüzgâr hızı", "wind speed"), "m/s", 3, 0, 50, 1, 0.5, show=lambda v: round(v["place"]) == 3),
        In("ho", "h_o", ("dış yüzey katsayısı", "outer coefficient"), "W/m²K", 10, 0.1, 1e4, 2, 1,
           show=lambda v: round(v["place"]) == 4),
        In("eps", "ε", ("kaplama yüzeyi", "jacket surface"), "", 0.9, choices=JACKETS, show=lambda v: round(v["place"]) != 4),
        In("RH", "φ", ("ortam bağıl nemi (soğuk hat)", "ambient RH (cold line)"), "%", 70, 1, 99, 0, 5,
           show=lambda v: v["Tf"] < v["Ta"]),
        In("L", "L", ("hat boyu", "line length"), "m", 50, 0.01, 1e6, 1, 5),
        In("hours", "t_y", ("yıllık işletme süresi", "annual operating hours"), "h/yıl", 4320, 1, 8760, 0, 100),
        In("price", "c_E", ("ısı enerjisi birim fiyatı", "heat energy unit price"), "TL/kWh", 2.0, 0, 1e4, 2, 0.1),
    ],
    outputs=[
        Out("D2", "D_y", ("yalıtım dış çapı", "insulation outer diameter"), "mm", "D_d + 2δ"),
        Out("Rt", "R′", ("toplam ısıl direnç (metre başına)", "total resistance per metre"), "m·K/W",
            "1/(h_i·πD_i) + ln(D_d/D_i)/(2πλ_b) + ln(D_y/D_d)/(2πλ_y) + 1/(h_o·πD_y)"),
        Out("ho", "h_o", ("dış yüzey katsayısı (taşınım + ışınım)", "outer coefficient (convection + radiation)"),
            "W/m²K", "h_cv + ε·σ·(T_s² + T_a²)(T_s + T_a)"),
        Out("Ts", "T_s", ("kaplama yüzey sıcaklığı", "jacket surface temperature"), "°C", "T_a + q′/(h_o·πD_y)"),
        Out("q", "q′", ("metre başına ısı kaybı", "heat loss per metre"), "W/m", "(T_f − T_a) / R′"),
        Out("q0", "q′₀", ("yalıtımsız (çıplak) boru kaybı", "bare pipe loss"), "W/m"),
        Out("eff", "η_y", ("yalıtım verimi", "insulation efficiency"), "%", "1 − q′ / q′₀"),
        Out("rcr", "r_kr", ("kritik yalıtım yarıçapı", "critical insulation radius"), "mm", "λ_y / h_o"),
        Out("Q", "Q̇", ("hat boyunca ısı kaybı", "line heat loss"), "W", "q′·L"),
        Out("E", "E", ("yıllık enerji kaybı", "annual energy loss"), "kWh/yıl", "Q̇·t_y"),
        Out("cost", "C", ("yıllık kayıp maliyeti", "annual loss cost"), "TL/yıl", "E·c_E"),
        Out("save", "ΔC", ("yalıtımın yıllık kazancı", "annual saving of insulation"), "TL/yıl", "(E₀ − E)·c_E"),
    ],
    fn=_pipe_ins,
    refs=("TS EN ISO 12241 Bina teçhizatı ve endüstriyel tesisler için ısıl yalıtım: hesaplama kuralları",
          "VDI 2055 Isıl ve soğuk yalıtım hesabı",
          "Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 3 (silindirde iletim, kritik yarıçap)",
          "TS EN ISO 13732-1 Sıcak yüzeylerle temas (dokunma sınırları)"),
)


# ================================================================ kanatçık ve soğutucu
FIN_MATS = [(("Alüminyum alaşımı 6063", "Aluminium alloy 6063"), 200), (("Saf alüminyum", "Pure aluminium"), 237),
            (("Bakır", "Copper"), 401), (("Pirinç", "Brass"), 110), (("Karbon çeliği", "Carbon steel"), 60.5),
            (("Paslanmaz çelik 304", "Stainless steel 304"), 14.9)]
FIN_MAT_CHOICES = ((0, ("elle λ", "manual λ")),) + tuple(
    (i + 1, (f"{n[0]} · λ = {k}", f"{n[1]} · λ = {k}")) for i, (n, k) in enumerate(FIN_MATS))


def fin_k(v):
    m = round(v["mat"])
    return v["k"] if m <= 0 else FIN_MATS[m - 1][1]


def fin_temp(v, r, x):
    """Kanat boyunca sıcaklık, x / L ∈ [0, 1] (°C)."""
    m, L, hk = r["m"], v["L"] / 1000, r["hmk"]
    th_b = v["Tb"] - v["Tinf"]
    if round(v["tip"]) == 2:
        th = (math.cosh(m * L * (1 - x)) + hk * math.sinh(m * L * (1 - x))) / (math.cosh(m * L) + hk * math.sinh(m * L))
    else:
        th = math.cosh(m * L * (1 - x)) / math.cosh(m * L)
    return v["Tinf"] + th_b * th


def _fin(v):
    shape, tip = round(v["shape"]), round(v["tip"])
    k, h, L = fin_k(v), v["h"], v["L"] / 1000
    W, B, N = v["W"] / 1000, v["B"] / 1000, max(1, round(v["N"]))
    th_b = v["Tb"] - v["Tinf"]
    if min(k, h, L, W, B) <= 0:
        raise CalcError("λ, h ve ölçüler sıfırdan büyük olmalı", "λ, h and dimensions must be positive")
    if shape == 1:
        t = v["t"] / 1000
        if t <= 0:
            raise CalcError("Kanat kalınlığı sıfırdan büyük olmalı", "Fin thickness must be positive")
        P, Ac, half = 2 * (B + t), B * t, t / 2
        gap = (W - N * t) / (N - 1) if N > 1 else W - t
        Abase = N * t * B
    else:
        D = v["D"] / 1000
        if D <= 0:
            raise CalcError("İğne çapı sıfırdan büyük olmalı", "Pin diameter must be positive")
        P, Ac, half = math.pi * D, math.pi * D * D / 4, D / 2
        gap = math.sqrt(W * B / N) - D
        Abase = N * Ac
    if gap <= 0 or Abase >= W * B:
        raise CalcError("Kanatlar tabana sığmıyor: sayıyı ya da kalınlığı azaltın",
                        "Fins do not fit on the base: reduce count or thickness")
    m = math.sqrt(h * P / (k * Ac))
    M_ = math.sqrt(h * P * k * Ac) * th_b
    hmk = h / (m * k)
    mL = m * L
    if tip == 2:
        qf = M_ * (math.sinh(mL) + hmk * math.cosh(mL)) / (math.cosh(mL) + hmk * math.sinh(mL))
        Af = P * L + Ac
    else:
        qf = M_ * math.tanh(mL)
        Af = P * L
    eta = qf / (h * Af * th_b) if th_b else 1.0
    eps_f = qf / (h * Ac * th_b) if th_b else 1.0
    Aun = W * B - Abase
    Q = N * qf + h * Aun * th_b
    Atot = N * Af + Aun
    Q0 = h * W * B * th_b
    r = {"m": m, "mL": mL, "Bi": h * half / k, "Af": Af * 1e4, "eta": eta * 100, "eps": eps_f, "qf": qf,
         "s": gap * 1000, "Q": Q, "Q0": Q0, "eta_o": Q / (h * Atot * th_b) * 100 if th_b else 100.0,
         "Rth": th_b / Q if Q else 0.0, "hmk": hmk, "Atot": Atot}
    r["Ttip"] = fin_temp(v, r, 1.0)
    return r


FIN = Calc(
    id="fin", module="heat",
    name=("Kanatçık ve soğutucu", "Fins and heat sinks"),
    desc=("Sabit kesitli düz (dikdörtgen) ya da iğne kanat: m = √(hP/λA_c), uç yalıtılmış ya da taşınımlı. Kanat verimi, "
          "etkinliği, uç sıcaklığı; tabandaki N kanatlı soğutucunun toplam ısısı, toplam (yüzey) verimi ve ısıl direnci. "
          "Elektronik soğutucu, kanatlı boru ve motor gövdesi için.",
          "Straight rectangular or pin fin of uniform section: m = √(hP/λA_c), adiabatic or convective tip. Fin "
          "efficiency, effectiveness, tip temperature; total heat, overall surface efficiency and thermal resistance of "
          "a heat sink with N fins."),
    inputs=[
        In("shape", "", ("kanat tipi", "fin type"), "", 1,
           choices=((1, ("düz (dikdörtgen kesitli)", "straight (rectangular)")), (2, ("iğne (dairesel)", "pin (circular)")))),
        In("tip", "", ("uç koşulu", "tip condition"), "", 2,
           choices=((1, ("yalıtılmış uç", "adiabatic tip")), (2, ("taşınımlı uç", "convective tip")))),
        In("mat", "", ("malzeme", "material"), "", 1, choices=FIN_MAT_CHOICES),
        In("k", "λ", ("ısıl iletkenlik", "thermal conductivity"), "W/m·K", 200, 0.1, 3000, 2, 5,
           show=lambda v: round(v["mat"]) == 0),
        In("L", "L", ("kanat boyu", "fin length"), "mm", 30, 0.1, 5000, 2, 1),
        In("t", "t", ("kanat kalınlığı", "fin thickness"), "mm", 1.5, 0.01, 500, 2, 0.1, show=lambda v: round(v["shape"]) == 1),
        In("D", "D", ("iğne çapı", "pin diameter"), "mm", 3, 0.01, 500, 2, 0.5, show=lambda v: round(v["shape"]) == 2),
        In("W", "W", ("taban genişliği", "base width"), "mm", 80, 0.1, 1e4, 1, 5),
        In("B", "B", ("taban derinliği (kanat genişliği)", "base depth (fin width)"), "mm", 60, 0.1, 1e4, 1, 5),
        In("N", "N", ("kanat sayısı", "number of fins"), "", 12, 1, 10000, 0, 1),
        In("h", "h", ("taşınım katsayısı", "convection coefficient"), "W/m²K", 40, 0.1, 1e5, 1, 5),
        In("Tb", "T_b", ("taban sıcaklığı", "base temperature"), "°C", 80, -200, 2000, 1, 5),
        In("Tinf", "T_∞", ("akışkan sıcaklığı", "fluid temperature"), "°C", 25, -200, 2000, 1, 1),
    ],
    outputs=[
        Out("m", "m", ("kanat parametresi", "fin parameter"), "1/m", "√(h·P / (λ·A_c))"),
        Out("mL", "m·L", ("boyutsuz kanat boyu", "dimensionless length"), ""),
        Out("Bi", "Bi", ("Biot sayısı (yarı kalınlık)", "Biot number (half thickness)"), "", "h·(t/2) / λ"),
        Out("Af", "A_k", ("bir kanadın yüzeyi", "surface of one fin"), "cm²"),
        Out("eta", "η_k", ("kanat verimi", "fin efficiency"), "%", "Q̇_k / (h·A_k·θ_b)"),
        Out("eps", "ε_k", ("kanat etkinliği", "fin effectiveness"), "", "Q̇_k / (h·A_c·θ_b)"),
        Out("qf", "Q̇_k", ("bir kanadın ısısı", "heat per fin"), "W", "√(hPλA_c)·θ_b·tanh(mL) (yalıtılmış uç)"),
        Out("Ttip", "T_uç", ("uç sıcaklığı", "tip temperature"), "°C"),
        Out("s", "s", ("kanatlar arası boşluk", "fin gap"), "mm", "(W − N·t) / (N − 1)"),
        Out("Q", "Q̇", ("soğutucunun toplam ısısı", "total heat of the sink"), "W", "N·Q̇_k + h·A_kanatsız·θ_b"),
        Out("Q0", "Q̇₀", ("kanatsız taban ısısı", "bare base heat"), "W", "h·W·B·θ_b"),
        Out("eta_o", "η_o", ("toplam yüzey verimi", "overall surface efficiency"), "%", "Q̇ / (h·A_top·θ_b)"),
        Out("Rth", "R_th", ("soğutucu ısıl direnci", "heat sink thermal resistance"), "K/W", "θ_b / Q̇"),
    ],
    fn=_fin,
    refs=("Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 3-6 (kanatlı yüzeyler)",
          "Incropera, DeWitt, Bergman, Lavine, Fundamentals of Heat and Mass Transfer, Bölüm 3.6",
          "Malzeme ısıl iletkenlikleri: Incropera Tablo A.1 (300 K)"),
)


# ================================================================ ısı değiştirici
HX_KINDS = ((1, ("paralel akış", "parallel flow")), (2, ("ters akış", "counter flow")),
            (3, ("gövde-boru (1 gövde, 2·n boru geçişi)", "shell-and-tube (1 shell, 2·n tube passes)")),
            (4, ("çapraz akış, iki akışkan karışmamış", "cross flow, both unmixed")),
            (5, ("çapraz akış, sıcak karışık / soğuk karışmamış", "cross flow, hot mixed / cold unmixed")))
HX_MODES = ((1, ("U ve A belli → çıkış sıcaklıkları", "U and A known → outlet temperatures")),
            (2, ("sıcak çıkış hedefi → gereken alan", "hot outlet target → required area")),
            (3, ("soğuk çıkış hedefi → gereken alan", "cold outlet target → required area")))


def hx_eff(kind, ntu, cr, hot_min=True):
    """ε(NTU, C_r) (Incropera Tablo 11.3). hot_min: C_min sıcak akışkan mı (tip 5 için)."""
    if ntu <= 0:
        return 0.0
    if kind == 1:
        return (1 - math.exp(-ntu * (1 + cr))) / (1 + cr)
    if kind == 2:
        if abs(1 - cr) < 1e-9:
            return ntu / (1 + ntu)
        e = math.exp(-ntu * (1 - cr))
        return (1 - e) / (1 - cr * e)
    if kind == 3:
        s = math.sqrt(1 + cr * cr)
        e = math.exp(-ntu * s)
        return 2 / (1 + cr + s * (1 + e) / (1 - e))
    if kind == 4:
        if cr < 1e-9:
            return 1 - math.exp(-ntu)
        return 1 - math.exp(ntu ** 0.22 / cr * (math.exp(-cr * ntu ** 0.78) - 1))
    # tip 5: sıcak karışık. Sıcak C_max ise C_max karışık, C_min karışmamış; değilse tersi
    if cr < 1e-9:
        return 1 - math.exp(-ntu)
    if not hot_min:
        return (1 - math.exp(-cr * (1 - math.exp(-ntu)))) / cr
    return 1 - math.exp(-(1 - math.exp(-cr * ntu)) / cr)


def _ntu_for(kind, eps, cr, hot_min):
    hi = 1.0
    while hx_eff(kind, hi, cr, hot_min) < eps:
        hi *= 2
        if hi > 1e4:
            raise CalcError("Bu akış düzeninde istenen çıkış sıcaklığına ulaşılamaz (ε en büyük değeri aşıldı)",
                            "Target outlet cannot be reached with this flow arrangement (ε exceeds its maximum)")
    lo = 0.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if hx_eff(kind, mid, cr, hot_min) < eps:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def lmtd(a, b):
    if a <= 0 or b <= 0:
        return float("nan")
    return a if abs(a - b) < 1e-9 else (a - b) / math.log(a / b)


def _hx(v):
    kind, mode = round(v["kind"]), round(v["mode"])
    Thi, Tci = v["Thi"], v["Tci"]
    Ch, Cc = v["mh"] * v["cph"] * 1000, v["mc"] * v["cpc"] * 1000       # W/K
    if Ch <= 0 or Cc <= 0 or v["U"] <= 0:
        raise CalcError("Debiler, özgül ısılar ve U sıfırdan büyük olmalı",
                        "Flow rates, specific heats and U must be positive")
    if Thi <= Tci:
        raise CalcError("Sıcak akışkanın giriş sıcaklığı soğuk akışkanınkinden yüksek olmalı",
                        "Hot inlet must be hotter than the cold inlet")
    if v["Rf"] < 0:
        raise CalcError("Kirlenme direnci negatif olamaz", "Fouling resistance cannot be negative")
    Uf = 1 / (1 / v["U"] + v["Rf"])
    Cmin, Cmax = min(Ch, Cc), max(Ch, Cc)
    cr = Cmin / Cmax
    hot_min = Ch <= Cc
    Qmax = Cmin * (Thi - Tci)
    if mode == 1:
        A = v["A"]
        if A <= 0:
            raise CalcError("Alan sıfırdan büyük olmalı", "Area must be positive")
        ntu = Uf * A / Cmin
        eps = hx_eff(kind, ntu, cr, hot_min)
        Q = eps * Qmax
    else:
        if mode == 2:
            Tho = v["Tho_t"]
            if not Tci < Tho < Thi:
                raise CalcError("Sıcak çıkış hedefi soğuk giriş ile sıcak giriş arasında olmalı",
                                "Hot outlet target must lie between the cold and hot inlets")
            Q = Ch * (Thi - Tho)
        else:
            Tco = v["Tco_t"]
            if not Tci < Tco < Thi:
                raise CalcError("Soğuk çıkış hedefi soğuk giriş ile sıcak giriş arasında olmalı",
                                "Cold outlet target must lie between the cold and hot inlets")
            Q = Cc * (Tco - Tci)
        eps = Q / Qmax
        if eps >= 1:
            raise CalcError("İstenen ısı en büyük olası ısıyı (C_min·ΔT_max) aşıyor",
                            "Required duty exceeds the maximum possible (C_min·ΔT_max)")
        ntu = _ntu_for(kind, eps, cr, hot_min)
        A = ntu * Cmin / Uf
    Tho, Tco = Thi - Q / Ch, Tci + Q / Cc
    if kind == 1:
        dT1, dT2 = Thi - Tci, Tho - Tco
    else:
        dT1, dT2 = Thi - Tco, Tho - Tci
    dtlm = lmtd(dT1, dT2)
    if dtlm != dtlm:
        raise CalcError("Sıcaklık farkı sıfır ya da negatif: bu düzende sonuç fiziksel değil",
                        "Temperature difference not positive: not physical for this arrangement")
    F = Q / (Uf * A * dtlm) if kind > 2 else 1.0
    return {"Ch": Ch / 1000, "Cc": Cc / 1000, "Cr": cr, "Uf": Uf, "NTU": ntu, "eps": eps, "Q": Q / 1000,
            "Tho": Tho, "Tco": Tco, "dTlm": dtlm, "F": F, "Ar": A, "Qmax": Qmax / 1000,
            "dTmin": min(dT1, dT2), "hot_min": hot_min}


def hx_profile(v, r, n=60):
    """Boy boyunca (x = 0 sıcak giriş ucu) sıcak ve soğuk sıcaklıkları: [(x, Th, Tc)]. Paralel ve ters akışta
    analitik; gövde-boru ve çapraz akışta giriş-çıkışı birleştiren temsili eğri (ters akış biçiminde)."""
    kind = round(v["kind"])
    Thi, Tci, Tho, Tco = v["Thi"], v["Tci"], r["Tho"], r["Tco"]
    Ch, Cc = r["Ch"], r["Cc"]
    out = []
    if kind == 1:
        a = r["Uf"] * r["Ar"] / 1000 * (1 / Ch + 1 / Cc)
        d0 = Thi - Tci
        for k in range(n + 1):
            x = k / n
            d = d0 * math.exp(-a * x)
            q = (d0 - d) / (1 / Ch + 1 / Cc)                        # kW
            out.append((x, Thi - q / Ch, Tci + q / Cc))
        return out
    a = r["Uf"] * r["Ar"] / 1000 * (1 / Ch - 1 / Cc)
    d0 = Thi - Tco
    for k in range(n + 1):
        x = k / n
        if abs(a) < 1e-9:
            q = r["Q"] * x
        else:
            q = d0 * (1 - math.exp(-a * x)) / (1 / Ch - 1 / Cc)
        out.append((x, Thi - q / Ch, Tco - q / Cc))
    return out


HX = Calc(
    id="heat_exchanger", module="heat",
    name=("Isı değiştirici (LMTD ve ε-NTU)", "Heat exchanger (LMTD and ε-NTU)"),
    desc=("Paralel, ters akışlı, gövde-borulu (1 gövde, çift geçiş) ve çapraz akışlı ısı değiştirici. Kirlenme direnciyle "
          "U, ε-NTU bağıntılarıyla (a) U ve A belliyken çıkış sıcaklıkları ve ısı yükü, (b) bir çıkış sıcaklığı hedefiyle "
          "gereken alan. Ters akış LMTD'si ve F düzeltme katsayısı (Q̇ = U·A·F·ΔT_lm) birlikte verilir.",
          "Parallel, counter, shell-and-tube (1 shell, even passes) and cross-flow exchangers. U with fouling, ε-NTU "
          "relations for (a) outlet temperatures and duty with U and A known, (b) required area for an outlet target. "
          "Counter-flow LMTD and the F correction factor (Q̇ = U·A·F·ΔT_lm) are reported together."),
    inputs=[
        In("kind", "", ("akış düzeni", "flow arrangement"), "", 3, choices=HX_KINDS),
        In("mode", "", ("hesap kipi", "calculation mode"), "", 1, choices=HX_MODES),
        In("Thi", "T_h1", ("sıcak akışkan giriş sıcaklığı", "hot inlet temperature"), "°C", 90, -270, 2000, 1, 1),
        In("mh", "ṁ_h", ("sıcak akışkan debisi", "hot mass flow"), "kg/s", 0.8, 1e-6, 1e5, 3, 0.1),
        In("cph", "c_ph", ("sıcak akışkan özgül ısısı (su ≈ 4,19)", "hot specific heat (water ≈ 4.19)"), "kJ/kg·K",
           4.19, 0.01, 100, 3, 0.01),
        In("Tci", "T_c1", ("soğuk akışkan giriş sıcaklığı", "cold inlet temperature"), "°C", 15, -270, 2000, 1, 1),
        In("mc", "ṁ_c", ("soğuk akışkan debisi", "cold mass flow"), "kg/s", 1.2, 1e-6, 1e5, 3, 0.1),
        In("cpc", "c_pc", ("soğuk akışkan özgül ısısı", "cold specific heat"), "kJ/kg·K", 4.18, 0.01, 100, 3, 0.01),
        In("U", "U", ("temiz yüzey toplam ısı geçiş katsayısı", "clean overall coefficient"), "W/m²K", 1500, 0.1, 1e5, 1, 50),
        In("Rf", "R_f", ("toplam kirlenme direnci (TEMA)", "total fouling resistance (TEMA)"), "m²K/W", 0.0002, 0, 0.1,
           5, 0.0001),
        In("A", "A", ("ısı transfer alanı", "heat transfer area"), "m²", 4, 1e-4, 1e6, 3, 0.5,
           show=lambda v: round(v["mode"]) == 1),
        In("Tho_t", "T_h2", ("hedef sıcak çıkış sıcaklığı", "target hot outlet"), "°C", 45, -270, 2000, 1, 1,
           show=lambda v: round(v["mode"]) == 2),
        In("Tco_t", "T_c2", ("hedef soğuk çıkış sıcaklığı", "target cold outlet"), "°C", 40, -270, 2000, 1, 1,
           show=lambda v: round(v["mode"]) == 3),
    ],
    outputs=[
        Out("Ch", "C_h", ("sıcak ısıl kapasite debisi", "hot capacity rate"), "kW/K", "ṁ_h·c_ph"),
        Out("Cc", "C_c", ("soğuk ısıl kapasite debisi", "cold capacity rate"), "kW/K", "ṁ_c·c_pc"),
        Out("Cr", "C_r", ("kapasite oranı", "capacity ratio"), "", "C_min / C_max"),
        Out("Uf", "U_k", ("kirli yüzey U", "fouled U"), "W/m²K", "1 / (1/U + R_f)"),
        Out("NTU", "NTU", ("transfer birimi sayısı", "number of transfer units"), "", "U_k·A / C_min"),
        Out("eps", "ε", ("etkenlik", "effectiveness"), "", "Q̇ / (C_min·(T_h1 − T_c1))"),
        Out("Q", "Q̇", ("ısı yükü", "heat duty"), "kW", "ε·C_min·(T_h1 − T_c1)"),
        Out("Tho", "T_h2", ("sıcak çıkış sıcaklığı", "hot outlet"), "°C", "T_h1 − Q̇/C_h"),
        Out("Tco", "T_c2", ("soğuk çıkış sıcaklığı", "cold outlet"), "°C", "T_c1 + Q̇/C_c"),
        Out("dTlm", "ΔT_lm", ("logaritmik ortalama sıcaklık farkı (ters akış)", "log mean temperature difference (counter)"),
            "K", "(ΔT₁ − ΔT₂) / ln(ΔT₁/ΔT₂)"),
        Out("F", "F", ("LMTD düzeltme katsayısı", "LMTD correction factor"), "", "Q̇ / (U_k·A·ΔT_lm)"),
        Out("Ar", "A", ("ısı transfer alanı", "heat transfer area"), "m²", "NTU·C_min / U_k"),
    ],
    fn=_hx,
    refs=("Incropera, DeWitt, Bergman, Lavine, Fundamentals of Heat and Mass Transfer, Bölüm 11 (Tablo 11.3, 11.4)",
          "Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 11 (LMTD ve ε-NTU yöntemleri)",
          "TEMA Standards, kirlenme dirençleri (RGP-T-2.4)"),
)


# ================================================================ taşınım katsayısı
CONV_CASES = ((1, ("boru içinde zorlanmış akış", "forced flow inside a pipe")),
              (2, ("düz levha üzerinde paralel akış", "parallel flow over a flat plate")),
              (3, ("silindire dik akış (çapraz)", "cross flow over a cylinder")),
              (4, ("dikey levhada doğal taşınım", "natural convection, vertical plate")),
              (5, ("yatay silindirde doğal taşınım", "natural convection, horizontal cylinder")))
FLUIDS = ((1, ("hava (1 atm)", "air (1 atm)")), (2, ("su", "water")))


def _conv(v):
    case, fluid = round(v["case"]), round(v["fluid"])
    Tinf, Ts = v["Tinf"], v["Ts"]
    D, L, W, V = v["D"] / 1000, v["L"], v["W"], v["V"]
    if L <= 0 or (case in (1, 3, 5) and D <= 0) or (case in (2, 4) and W <= 0):
        raise CalcError("Ölçüler sıfırdan büyük olmalı", "Dimensions must be positive")
    if case in (1, 2, 3) and V <= 0:
        raise CalcError("Akış hızı sıfırdan büyük olmalı", "Velocity must be positive")
    Tp = Tinf if case == 1 else (Ts + Tinf) / 2          # boru içinde yığın, dışta film sıcaklığı
    p = props(fluid, Tp)
    k, nu, Pr = p["k"], p["nu"], p["Pr"]
    Re = Ra = None
    if case == 1:
        Re = V * D / nu
        if Re < 2300:
            if round(v["bc"]) == 1:
                gz = D / L * Re * Pr
                Nu = 3.66 + 0.065 * gz / (1 + 0.04 * gz ** (2 / 3))
                meth = ("laminer, T_s sabit (Hausen giriş bölgesiyle)", "laminar, constant T_s (Hausen, entry)")
            else:
                Nu = 4.36
                meth = ("laminer, q″ sabit, tam gelişmiş", "laminar, constant q″, fully developed")
        elif round(v["corr"]) == 2:
            Nu = 0.023 * Re ** 0.8 * Pr ** (0.4 if Ts > Tinf else 0.3)
            meth = ("Dittus–Boelter", "Dittus–Boelter")
        else:
            f = (0.790 * math.log(Re) - 1.64) ** -2
            Nu = (f / 8) * (Re - 1000) * Pr / (1 + 12.7 * math.sqrt(f / 8) * (Pr ** (2 / 3) - 1))
            meth = ("Gnielinski (Petukhov f)", "Gnielinski (Petukhov f)")
        Lc, A = D, math.pi * D * L
    elif case == 2:
        Re = V * L / nu
        if Re <= 5e5:
            Nu = 0.664 * Re ** 0.5 * Pr ** (1 / 3)
            meth = ("laminer levha, ortalama", "laminar plate, average")
        else:
            Nu = (0.037 * Re ** 0.8 - 871) * Pr ** (1 / 3)
            meth = ("karışık sınır tabaka (Re_kr = 5·10⁵)", "mixed boundary layer (Re_cr = 5·10⁵)")
        Lc, A = L, L * W
    elif case == 3:
        Re = V * D / nu
        Nu = 0.3 + 0.62 * Re ** 0.5 * Pr ** (1 / 3) / (1 + (0.4 / Pr) ** (2 / 3)) ** 0.25 * (
            1 + (Re / 282000) ** 0.625) ** 0.8
        meth = ("Churchill–Bernstein", "Churchill–Bernstein")
        Lc, A = D, math.pi * D * L
    else:
        Lc = L if case == 4 else D
        beta = p["beta"]
        Ra = G * abs(beta) * abs(Ts - Tinf) * Lc ** 3 / nu ** 2 * Pr
        if case == 4:
            Nu = (0.825 + 0.387 * Ra ** (1 / 6) / (1 + (0.492 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
            meth = ("Churchill–Chu (dikey levha)", "Churchill–Chu (vertical plate)")
            A = L * W
        else:
            Nu = (0.6 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
            meth = ("Churchill–Chu (yatay silindir)", "Churchill–Chu (horizontal cylinder)")
            A = math.pi * D * L
    h = Nu * k / Lc
    qf = h * (Ts - Tinf)
    if Re is not None:
        reg = (("laminer", "laminar") if (Re < 2300 if case == 1 else Re < 5e5 if case == 2 else Re < 2e5)
               else ("geçiş", "transitional") if case == 1 and Re < 10000 else ("türbülanslı", "turbulent"))
        f = lambda tr: f"Re = {_g(Re, tr)} ({reg[0] if tr else reg[1]})"
    else:
        reg = ("laminer", "laminar") if Ra < 1e9 else ("türbülanslı", "turbulent")
        f = lambda tr: f"Ra = {_g(Ra, tr)} ({reg[0] if tr else reg[1]})"
    return {"Tp": Tp, "k": k, "nu": nu, "Pr": Pr, "flow": (f(True), f(False)), "method": meth, "Nu": Nu, "h": h,
            "A": A, "Q": qf * A, "qf": qf, "Re": Re if Re is not None else 0.0, "Ra": Ra if Ra is not None else 0.0}


def _g(x, tr):
    return fmt(x, tr)


CONV = Calc(
    id="convection", module="heat",
    name=("Taşınım katsayısı", "Convection coefficient"),
    desc=("Hava (1 atm) ya da su için Nusselt bağıntıları: boru içinde (laminer 3,66 / 4,36, Gnielinski ya da "
          "Dittus–Boelter), düz levhada, silindire dik akışta (Churchill–Bernstein) ve doğal taşınımda (Churchill–Chu). "
          "Özellikler boru içinde yığın, dışta film sıcaklığında Çengel tablolarından ara değerle; Re / Ra, Nu, h, ısı akışı.",
          "Nusselt correlations for air (1 atm) or water: inside a pipe (laminar 3.66 / 4.36, Gnielinski or "
          "Dittus–Boelter), over a flat plate, in cross flow over a cylinder (Churchill–Bernstein) and in natural "
          "convection (Churchill–Chu). Properties at bulk (pipe) or film temperature from Çengel's tables."),
    inputs=[
        In("case", "", ("durum", "case"), "", 1, choices=CONV_CASES),
        In("fluid", "", ("akışkan", "fluid"), "", 2, choices=FLUIDS),
        In("Tinf", "T_∞", ("akışkan sıcaklığı (boruda ortalama)", "fluid temperature (bulk in pipe)"), "°C", 20, -50, 1000,
           1, 1),
        In("Ts", "T_s", ("yüzey sıcaklığı", "surface temperature"), "°C", 60, -50, 1000, 1, 1),
        In("V", "V", ("akış hızı", "velocity"), "m/s", 1, 1e-4, 500, 3, 0.1, show=lambda v: round(v["case"]) <= 3),
        In("D", "D", ("çap (boruda iç çap)", "diameter (inner in pipe)"), "mm", 25, 0.01, 1e4, 2, 1,
           show=lambda v: round(v["case"]) in (1, 3, 5)),
        In("L", "L", ("boy (levhada akış yönünde, dikeyde yükseklik)", "length (along flow; height if vertical)"), "m", 2,
           1e-4, 1e4, 3, 0.1),
        In("W", "W", ("levha genişliği", "plate width"), "m", 1, 1e-4, 1e4, 3, 0.1,
           show=lambda v: round(v["case"]) in (2, 4)),
        In("bc", "", ("laminerde ısıl koşul", "thermal condition (laminar)"), "", 1,
           choices=((1, ("sabit yüzey sıcaklığı", "constant surface temperature")), (2, ("sabit ısı akısı", "constant heat flux"))),
           show=lambda v: round(v["case"]) == 1),
        In("corr", "", ("türbülans bağıntısı", "turbulent correlation"), "", 1,
           choices=((1, "Gnielinski"), (2, "Dittus–Boelter")), show=lambda v: round(v["case"]) == 1),
    ],
    outputs=[
        Out("Tp", "T_öz", ("özellik sıcaklığı", "property temperature"), "°C", "boruda T_∞, dışta (T_s + T_∞)/2"),
        Out("k", "k", ("ısıl iletkenlik", "thermal conductivity"), "W/m·K"),
        Out("nu", "ν", ("kinematik viskozite", "kinematic viscosity"), "m²/s"),
        Out("Pr", "Pr", ("Prandtl sayısı", "Prandtl number"), ""),
        Out("Re", "Re", ("Reynolds sayısı (doğal taşınımda 0)", "Reynolds number (0 in natural convection)"), "",
            "V·L_c / ν"),
        Out("Ra", "Ra", ("Rayleigh sayısı (zorlanmış akışta 0)", "Rayleigh number (0 in forced flow)"), "",
            "g·β·ΔT·L_c³·Pr / ν²"),
        Out("flow", "", ("akış rejimi", "flow regime"), ""),
        Out("method", "", ("bağıntı", "correlation"), ""),
        Out("Nu", "Nu", ("Nusselt sayısı (ortalama)", "Nusselt number (average)"), ""),
        Out("h", "h", ("taşınım katsayısı", "convection coefficient"), "W/m²K", "Nu·k / L_c"),
        Out("A", "A", ("ısı transfer alanı", "heat transfer area"), "m²"),
        Out("Q", "Q̇", ("ısı akışı (yüzeyden akışkana)", "heat rate (surface to fluid)"), "W", "h·A·(T_s − T_∞)"),
        Out("qf", "q″", ("ısı akısı", "heat flux"), "W/m²", "h·(T_s − T_∞)"),
    ],
    fn=_conv,
    refs=("Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 7-9 ve Tablo A-9, A-15",
          "Gnielinski, V. (1976), Int. Chem. Eng. 16, 359-368", "Churchill & Bernstein (1977), J. Heat Transfer 99, 300",
          "Churchill & Chu (1975), Int. J. Heat Mass Transfer 18, 1323 ve 1049"),
)


# ================================================================ ışınım
RAD_GEOS = ((1, ("paralel büyük levhalar", "large parallel plates")),
            (2, ("eş merkezli uzun silindirler", "long concentric cylinders")),
            (3, ("eş merkezli küreler", "concentric spheres")),
            (4, ("küçük cisim, büyük ortamda", "small body in a large enclosure")))


def _rad(v):
    geo, n = round(v["geo"]), max(0, round(v["n"]))
    T1, T2 = v["T1"] + K0, v["T2"] + K0
    e1, e2, es = v["e1"], v["e2"], v["es"]
    if T1 <= 0 or T2 <= 0:
        raise CalcError("Sıcaklıklar mutlak sıfırın üstünde olmalı", "Temperatures must be above absolute zero")
    for e in (e1, e2) + ((es,) if n else ()):
        if not 0 < e <= 1:
            raise CalcError("Yayıcılık 0 ile 1 arasında olmalı", "Emissivity must be between 0 and 1")
    if geo == 4:
        n = 0
    D1, D2 = v["D1"] / 1000, v["D2"] / 1000
    if geo == 1:
        A1, areas = v["A"], lambda k: v["A"]
        A2 = A1
    elif geo == 2:
        if D2 <= D1:
            raise CalcError("Dış çap iç çaptan büyük olmalı", "Outer diameter must exceed the inner")
        A1, A2 = math.pi * D1 * v["L"], math.pi * D2 * v["L"]
        areas = lambda k: math.pi * (D1 + (D2 - D1) * k / (n + 1)) * v["L"]
    elif geo == 3:
        if D2 <= D1:
            raise CalcError("Dış çap iç çaptan büyük olmalı", "Outer diameter must exceed the inner")
        A1, A2 = math.pi * D1 ** 2, math.pi * D2 ** 2
        areas = lambda k: math.pi * (D1 + (D2 - D1) * k / (n + 1)) ** 2
    else:
        A1, A2, areas = v["A"], float("inf"), None
    if A1 <= 0:
        raise CalcError("Alan sıfırdan büyük olmalı", "Area must be positive")
    Eb1, Eb2 = SIGMA * T1 ** 4, SIGMA * T2 ** 4
    if geo == 4:
        R0 = 1 / (e1 * A1)
        Rt = R0
        nodes = []
    else:
        R0 = (1 - e1) / (e1 * A1) + 1 / A1 + (1 - e2) / (e2 * A2)
        # kalkanlar: k = 1..n, alan areas(k); her kalkanın iki yüzü, aradaki boşluk dirençleri 1/A
        Rt = (1 - e1) / (e1 * A1) + 1 / A1
        nodes = []
        for k in range(1, n + 1):
            Ak = areas(k)
            Rt += (1 - es) / (es * Ak)
            nodes.append(Rt)                              # kalkanın kendi siyah cisim düğümü
            Rt += (1 - es) / (es * Ak) + 1 / Ak
        Rt += (1 - e2) / (e2 * A2)
    Q = (Eb1 - Eb2) / Rt
    Q0 = (Eb1 - Eb2) / R0
    shields = [((Eb1 - Q * x) / SIGMA) ** 0.25 - K0 for x in nodes]
    if shields:
        s = " · ".join(f"{t:.1f}" for t in shields)
        txt = (s.replace(".", ",") + " °C", s + " °C")
    else:
        txt = ("kalkan yok", "no shield")
    hc = v["hc"] if geo == 4 else 0.0
    Qc = hc * A1 * (T1 - T2)
    dT = T1 - T2
    hr = Q / (A1 * dT) if abs(dT) > 1e-9 else 4 * e1 * SIGMA * T1 ** 3
    return {"Q": Q, "qf": Q / A1, "Q0": Q0, "red": (1 - Q / Q0) * 100 if Q0 else 0.0, "Tsh": txt, "hr": hr,
            "Qc": Qc, "Qt": Q + Qc, "A1": A1, "shields": shields, "n_sh": n}


RAD = Calc(
    id="radiation", module="heat",
    name=("Işınımla ısı geçişi", "Radiation heat transfer"),
    desc=("Gri, yayınık yüzeyler arasında net ışınım (direnç ağı): paralel levhalar, eş merkezli silindir / küre, büyük "
          "ortamdaki küçük cisim. İnce ışınım kalkanlarının etkisi ve kalkan sıcaklıkları, eşdeğer ışınım katsayısı h_r; "
          "küçük cisimde taşınımla birlikte toplam kayıp.",
          "Net radiation between grey diffuse surfaces (resistance network): parallel plates, concentric cylinders / "
          "spheres, small body in a large enclosure. Effect of thin radiation shields and their temperatures, equivalent "
          "radiation coefficient h_r; total loss with convection for the small body."),
    inputs=[
        In("geo", "", ("geometri", "geometry"), "", 1, choices=RAD_GEOS),
        In("T1", "T₁", ("1. yüzey sıcaklığı (iç / sıcak)", "surface 1 temperature (inner / hot)"), "°C", 500, -273, 5000, 1, 10),
        In("T2", "T₂", ("2. yüzey / ortam sıcaklığı", "surface 2 / surroundings temperature"), "°C", 50, -273, 5000, 1, 10),
        In("e1", "ε₁", ("1. yüzeyin yayıcılığı", "emissivity of surface 1"), "", 0.8, 0.001, 1, 3, 0.05),
        In("e2", "ε₂", ("2. yüzeyin yayıcılığı", "emissivity of surface 2"), "", 0.8, 0.001, 1, 3, 0.05,
           show=lambda v: round(v["geo"]) != 4),
        In("A", "A", ("yüzey alanı (1. yüzey)", "surface area (surface 1)"), "m²", 1, 1e-6, 1e6, 3, 0.1,
           show=lambda v: round(v["geo"]) in (1, 4)),
        In("D1", "D₁", ("iç çap", "inner diameter"), "mm", 100, 0.01, 1e5, 2, 5, show=lambda v: round(v["geo"]) in (2, 3)),
        In("D2", "D₂", ("dış çap", "outer diameter"), "mm", 200, 0.01, 1e5, 2, 5, show=lambda v: round(v["geo"]) in (2, 3)),
        In("L", "L", ("silindir boyu", "cylinder length"), "m", 1, 1e-4, 1e5, 3, 0.1, show=lambda v: round(v["geo"]) == 2),
        In("n", "n", ("ışınım kalkanı sayısı", "number of radiation shields"), "", 1, 0, 20, 0, 1,
           show=lambda v: round(v["geo"]) != 4),
        In("es", "ε_k", ("kalkan yayıcılığı (iki yüz)", "shield emissivity (both sides)"), "", 0.1, 0.001, 1, 3, 0.01,
           show=lambda v: round(v["geo"]) != 4 and round(v["n"]) > 0),
        In("hc", "h_c", ("taşınım katsayısı", "convection coefficient"), "W/m²K", 5, 0, 1e5, 2, 1,
           show=lambda v: round(v["geo"]) == 4),
    ],
    outputs=[
        Out("Q", "Q̇_ış", ("net ışınım", "net radiation"), "W", "(E_b1 − E_b2) / ΣR"),
        Out("qf", "q″", ("ısı akısı (1. yüzey)", "heat flux (surface 1)"), "W/m²", "Q̇ / A₁"),
        Out("Q0", "Q̇₀", ("kalkansız ışınım", "radiation without shields"), "W",
            "σ(T₁⁴ − T₂⁴) / ((1−ε₁)/ε₁A₁ + 1/A₁ + (1−ε₂)/ε₂A₂)"),
        Out("red", "", ("kalkanla azalma", "reduction by shields"), "%", "1 − Q̇ / Q̇₀"),
        Out("Tsh", "T_k", ("kalkan sıcaklıkları", "shield temperatures"), ""),
        Out("hr", "h_r", ("eşdeğer ışınım katsayısı", "equivalent radiation coefficient"), "W/m²K", "Q̇ / (A₁·(T₁ − T₂))"),
        Out("Qc", "Q̇_t", ("taşınımla geçen ısı", "convective heat"), "W", "h_c·A·(T₁ − T₂)"),
        Out("Qt", "Q̇_top", ("toplam ısı", "total heat"), "W", "Q̇_ış + Q̇_t"),
    ],
    fn=_rad,
    refs=("Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 13 (ışınım direnç ağı, ışınım kalkanları)",
          "Incropera, DeWitt, Bergman, Lavine, Fundamentals of Heat and Mass Transfer, Bölüm 13.3 (Tablo 13.3)"),
)


# ================================================================ toplu kapasite (geçici rejim)
LUMP_MATS = [(("Karbon çeliği (AISI 1010)", "Carbon steel (AISI 1010)"), 7832, 434, 63.9),
             (("Paslanmaz çelik 304", "Stainless steel 304"), 7900, 477, 14.9),
             (("Alüminyum", "Aluminium"), 2702, 903, 237), (("Bakır", "Copper"), 8933, 385, 401),
             (("Pirinç (%70 Cu)", "Brass (70 % Cu)"), 8530, 380, 110)]
LUMP_CHOICES = ((0, ("elle (ρ, c, λ)", "manual (ρ, c, λ)")),) + tuple(
    (i + 1, n) for i, (n, _r, _c, _k) in enumerate(LUMP_MATS))
SHAPES = ((1, ("küre", "sphere")), (2, ("silindir (uçlar dahil)", "cylinder (ends included)")),
          (3, ("levha (iki yüzden)", "plate (both faces)")), (4, ("elle V ve A", "manual V and A")))


def lump_props(v):
    m = round(v["mat"])
    if m <= 0:
        return v["rho"], v["c"], v["k"]
    _n, rho, c, k = LUMP_MATS[m - 1]
    return rho, c, k


def _lumped(v):
    shape, mode = round(v["shape"]), round(v["mode"])
    rho, c, k = lump_props(v)
    if min(rho, c, k, v["h"]) <= 0:
        raise CalcError("ρ, c, λ ve h sıfırdan büyük olmalı", "ρ, c, λ and h must be positive")
    D, L, b = v["D"] / 1000, v["Lc_"] / 1000, v["b"] / 1000
    if shape == 1:
        V, A = math.pi * D ** 3 / 6, math.pi * D ** 2
    elif shape == 2:
        V, A = math.pi * D ** 2 / 4 * L, math.pi * D * L + math.pi * D ** 2 / 2
    elif shape == 3:
        V, A = b, 2.0                                         # 1 m² levha, iki yüz
    else:
        V, A = v["V"] * 1e-6, v["As"] * 1e-4
    if V <= 0 or A <= 0:
        raise CalcError("Hacim ve yüzey sıfırdan büyük olmalı", "Volume and surface must be positive")
    Lc = V / A
    Bi = v["h"] * Lc / k
    tau = rho * c * Lc / v["h"]
    Ti, Tinf = v["Ti"], v["Tinf"]
    if Ti == Tinf:
        raise CalcError("Başlangıç ve ortam sıcaklığı farklı olmalı", "Initial and ambient temperatures must differ")
    if mode == 1:
        t = v["t"]
        if t < 0:
            raise CalcError("Süre negatif olamaz", "Time cannot be negative")
        T = Tinf + (Ti - Tinf) * math.exp(-t / tau)
    else:
        T = v["Tt"]
        ratio = (T - Tinf) / (Ti - Tinf)
        if not 0 < ratio < 1:
            raise CalcError("Hedef sıcaklık başlangıç ile ortam sıcaklığı arasında olmalı",
                            "Target must lie between the initial and ambient temperatures")
        t = -tau * math.log(ratio)
    mass = rho * V
    Qmax = mass * c * (Ti - Tinf) / 1000
    Q = mass * c * (Ti - T) / 1000
    return {"mass": mass, "Lc": Lc * 1000, "Bi": Bi, "tau": tau, "Tend": T, "tend": t,
            "Q": abs(Q), "frac": Q / Qmax * 100, "Qmax": abs(Qmax)}


LUMPED = Calc(
    id="lumped", module="heat",
    name=("Toplu kapasite: ısınma ve soğuma süresi", "Lumped capacitance: heating and cooling time"),
    desc=("İç sıcaklığı düzgün kabul edilebilen cisimde (Bi < 0,1) geçici rejim: L_c = V/A, zaman sabiti τ = ρcL_c/h, "
          "verilen sürede sıcaklık ya da hedef sıcaklığa varma süresi, aktarılan ısı. Isıl çift tepki süresi, parça "
          "soğutma, su verme öncesi tahmin. Levhada 1 m² başına değerler.",
          "Transient response of a body with uniform temperature (Bi < 0.1): L_c = V/A, time constant τ = ρcL_c/h, "
          "temperature after a given time or time to reach a target, heat transferred. Plate values per 1 m²."),
    inputs=[
        In("shape", "", ("cisim", "body"), "", 1, choices=SHAPES),
        In("D", "D", ("çap", "diameter"), "mm", 50, 1e-3, 1e5, 3, 5, show=lambda v: round(v["shape"]) in (1, 2)),
        In("Lc_", "L", ("silindir boyu", "cylinder length"), "mm", 200, 1e-3, 1e6, 2, 10, show=lambda v: round(v["shape"]) == 2),
        In("b", "b", ("levha kalınlığı", "plate thickness"), "mm", 10, 1e-3, 1e5, 2, 1, show=lambda v: round(v["shape"]) == 3),
        In("V", "V", ("hacim", "volume"), "cm³", 100, 1e-9, 1e9, 3, 10, show=lambda v: round(v["shape"]) == 4),
        In("As", "A_s", ("yüzey alanı", "surface area"), "cm²", 150, 1e-9, 1e9, 3, 10, show=lambda v: round(v["shape"]) == 4),
        In("mat", "", ("malzeme", "material"), "", 1, choices=LUMP_CHOICES),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 7850, 1, 30000, 1, 10, show=lambda v: round(v["mat"]) == 0),
        In("c", "c", ("özgül ısı", "specific heat"), "J/kg·K", 460, 1, 20000, 1, 10, show=lambda v: round(v["mat"]) == 0),
        In("k", "λ", ("ısıl iletkenlik", "thermal conductivity"), "W/m·K", 50, 0.01, 3000, 3, 1,
           show=lambda v: round(v["mat"]) == 0),
        In("h", "h", ("taşınım katsayısı (hava 5–25, yağ 100–500)", "convection coefficient (air 5–25, oil 100–500)"),
           "W/m²K", 25, 0.01, 1e6, 2, 5),
        In("Ti", "T_i", ("başlangıç sıcaklığı", "initial temperature"), "°C", 300, -273, 5000, 1, 10),
        In("Tinf", "T_∞", ("ortam sıcaklığı", "ambient temperature"), "°C", 25, -273, 5000, 1, 1),
        In("mode", "", ("hesap kipi", "calculation mode"), "", 1,
           choices=((1, ("süre → sıcaklık", "time → temperature")), (2, ("hedef sıcaklık → süre", "target temperature → time")))),
        In("t", "t", ("süre", "time"), "s", 1800, 0, 1e9, 1, 60, show=lambda v: round(v["mode"]) == 1),
        In("Tt", "T_h", ("hedef sıcaklık", "target temperature"), "°C", 50, -273, 5000, 1, 5, show=lambda v: round(v["mode"]) == 2),
    ],
    outputs=[
        Out("mass", "m", ("kütle", "mass"), "kg", "ρ·V"),
        Out("Lc", "L_c", ("karakteristik boy", "characteristic length"), "mm", "V / A_s"),
        Out("Bi", "Bi", ("Biot sayısı", "Biot number"), "", "h·L_c / λ"),
        Out("tau", "τ", ("zaman sabiti", "time constant"), "s", "ρ·c·L_c / h"),
        Out("Tend", "T(t)", ("sıcaklık", "temperature"), "°C", "T_∞ + (T_i − T_∞)·e^(−t/τ)"),
        Out("tend", "t", ("süre", "time"), "s", "−τ·ln((T − T_∞)/(T_i − T_∞))"),
        Out("Q", "Q", ("aktarılan ısı", "heat transferred"), "kJ", "m·c·|T_i − T|"),
        Out("frac", "Q/Q_max", ("en büyük ısıya oranı", "fraction of maximum"), "%"),
    ],
    fn=_lumped,
    refs=("Çengel & Ghajar, Isı ve Kütle Transferi, Bölüm 4-1 (toplu sistem analizi)",
          "Incropera, DeWitt, Bergman, Lavine, Fundamentals of Heat and Mass Transfer, Bölüm 5.1–5.3",
          "Malzeme özellikleri: Incropera Tablo A.1 (300 K)"),
)

CALCS = [WALL, COMPOSITE, PIPE_INS_CALC, FIN, HX, CONV, RAD, LUMPED]


# ================================================================ uygunluk denetimleri
def _chk_composite(v, r):
    n = Notes()
    n.le(("U değeri", "U value"), r["U"], r["Umax"], "W/m²K", warn=0.95,
         hint=(": TS 825 bölge sınırı aşıldı, yalıtımı kalınlaştırın", ": TS 825 zone limit exceeded, add insulation"))
    if r["Tsi"] < r["Tdew"]:
        n.add(BAD, "İç yüzey {} °C < çiğ noktası {} °C: yüzeyde yoğuşma", "Inner surface {} °C < dew point {} °C: "
              "surface condensation", r["Tsi"], r["Tdew"])
    elif r["Tsi"] < r["Tmould"]:
        n.add(WARN, "İç yüzey {} °C < küf sınırı {} °C (EN ISO 13788): küf riski", "Inner surface {} °C < mould limit "
              "{} °C (EN ISO 13788): mould risk", r["Tsi"], r["Tmould"])
    else:
        n.add(OK, "İç yüzey {} °C ≥ küf sınırı {} °C", "Inner surface {} °C ≥ mould limit {} °C", r["Tsi"], r["Tmould"])
    if v["Ti"] - r["Tsi"] > 3 and round(v["elem"]) == 1:
        n.add(WARN, "İç yüzey ile hava farkı {} K > 3 K: soğuk duvar etkisi (konfor)",
              "Indoor air to surface difference {} K > 3 K: cold wall discomfort", v["Ti"] - r["Tsi"])
    return n


def _chk_pipe(v, r):
    n = Notes()
    Ts = r["Ts"]
    if v["Tf"] > v["Ta"]:
        if Ts > 60:
            n.add(BAD, "Yüzey {} °C > 60 °C: dokunmada yanık riski (TS EN ISO 13732-1), yalıtımı artırın",
                  "Surface {} °C > 60 °C: burn risk on contact (EN ISO 13732-1), add insulation", Ts)
        elif Ts > 50:
            n.add(WARN, "Yüzey {} °C: 50 °C üstü, uzun temasta yanık riski", "Surface {} °C above 50 °C: burn risk on "
                  "prolonged contact", Ts)
        else:
            n.add(OK, "Yüzey sıcaklığı {} °C ≤ 50 °C (dokunma güvenli)", "Surface temperature {} °C ≤ 50 °C (touch safe)", Ts)
    else:
        Td = tsat(v["RH"] / 100 * psat(v["Ta"]))
        if Ts < Td:
            n.add(BAD, "Yüzey {} °C < çiğ noktası {} °C: kaplamada yoğuşma, kalınlığı artırın ve buhar kesici kullanın",
                  "Surface {} °C < dew point {} °C: condensation on the jacket, add thickness and a vapour barrier", Ts, Td)
        elif Ts < Td + 1:
            n.add(WARN, "Yüzey {} °C çiğ noktasına ({} °C) 1 K'den yakın", "Surface {} °C within 1 K of the dew point "
                  "({} °C)", Ts, Td)
        else:
            n.add(OK, "Yüzey {} °C > çiğ noktası {} °C: yoğuşma yok", "Surface {} °C > dew point {} °C: no condensation", Ts, Td)
    mi = round(v["ins"])
    if mi > 0 and max(v["Tf"], v["Ta"]) > PIPE_INS[mi - 1][2]:
        n.add(BAD, "Akışkan {} °C, malzemenin üst sınırı ({} °C) üstünde", "Fluid {} °C above the material limit "
              "({} °C)", v["Tf"], PIPE_INS[mi - 1][2])
    if v["tins"] > 0 and (v["Do"] if round(v["dn"]) == 0 else DN_OD[round(v["dn"])]) / 2 < r["rcr"]:
        n.add(WARN, "Boru yarıçapı kritik yarıçaptan ({} mm) küçük: ince yalıtım kaybı artırabilir",
              "Pipe radius below the critical radius ({} mm): thin insulation may increase the loss", r["rcr"])
    if v["tins"] > 0:
        n.ge(("Yalıtım verimi %", "Insulation efficiency %"), r["eff"], 50, warn=80)
    return n


def _chk_fin(v, r):
    n = Notes()
    n.ge(("Kanat etkinliği ε_k", "Fin effectiveness ε_k"), r["eps"], 1, warn=2,
         hint=(" (kanat ısıyı artırmıyor)", " (fin does not help)"))
    if r["eta"] < 50:
        n.add(WARN, "Kanat verimi %{}: kanat çok uzun ya da ince, malzemesi iletken değil", "Fin efficiency {} %: fin too "
              "long / thin or conductivity low", r["eta"])
    else:
        n.add(OK, "Kanat verimi %{}", "Fin efficiency {} %", r["eta"])
    if r["Bi"] > 0.1:
        n.add(WARN, "Bi = {} > 0,1: tek boyutlu kanat varsayımı zayıf", "Bi = {} > 0.1: one-dimensional fin assumption weak",
              r["Bi"])
    if r["mL"] > 3:
        n.add(WARN, "m·L = {} > 3: uç bölge ısıya katkı vermiyor, kanat kısaltılabilir", "m·L = {} > 3: the tip adds "
              "little, the fin can be shorter", r["mL"])
    if r["s"] < 4 and v["h"] < 15:
        n.add(WARN, "Doğal taşınımda kanat aralığı {} mm dar (öneri ≥ 6 mm): sınır tabakalar birleşir",
              "Gap {} mm is tight for natural convection (≥ 6 mm advised): boundary layers merge", r["s"])
    return n


def _chk_hx(v, r):
    n = Notes()
    kind = round(v["kind"])
    if kind > 2:
        F = r["F"]
        if F < 0.75:
            n.add(BAD, "F = {} < 0,75: verimsiz düzen, gövde sayısını artırın ya da ters akış kullanın",
                  "F = {} < 0.75: inefficient, add shells or use counter flow", F)
        elif F < 0.8:
            n.add(WARN, "F = {}: sınıra yakın (öneri ≥ 0,8)", "F = {}: close to the limit (≥ 0.8 advised)", F)
        else:
            n.add(OK, "F = {} ≥ 0,8", "F = {} ≥ 0.8", F)
        if kind == 3 and r["Tco"] > r["Tho"]:
            n.add(WARN, "Sıcaklık çaprazlaması (T_c2 {} > T_h2 {} °C): tek gövdede verimsiz",
                  "Temperature cross (T_c2 {} > T_h2 {} °C): poor in a single shell", r["Tco"], r["Tho"])
    if r["dTmin"] < 3:
        n.add(WARN, "En küçük sıcaklık farkı {} K < 3 K: alan çok büyür (yaklaşma sıcaklığı)",
              "Minimum temperature difference {} K < 3 K: area grows large (approach)", r["dTmin"])
    else:
        n.add(OK, "En küçük sıcaklık farkı (yaklaşma) {} K", "Minimum temperature difference (approach) {} K", r["dTmin"])
    if v["Rf"] > 0:
        n.add(OK, "Kirlenme payı: U {} → {} W/m²K (alan fazlası %{})", "Fouling allowance: U {} → {} W/m²K "
              "(oversurface {} %)", v["U"], r["Uf"], (v["U"] / r["Uf"] - 1) * 100)
    return n


def _chk_conv(v, r):
    n = Notes()
    case = round(v["case"])
    Re, Ra, Pr = r["Re"], r["Ra"], r["Pr"]
    if case == 1:
        if 2300 <= Re < 10000:
            n.add(WARN, "Re = {}: geçiş bölgesi, sonuç belirsiz (±%25)", "Re = {}: transitional, uncertain (±25 %)", Re)
        if Re >= 2300 and round(v["corr"]) == 2 and Re < 10000:
            n.add(WARN, "Dittus–Boelter Re ≥ 10⁴ için geçerli; Gnielinski seçin", "Dittus–Boelter valid for Re ≥ 10⁴; use "
                  "Gnielinski")
        if Re >= 3000 and not 0.5 <= Pr <= 2000:
            n.add(WARN, "Pr = {}: Gnielinski aralığı dışında (0,5–2000)", "Pr = {}: outside Gnielinski range (0.5–2000)", Pr)
        if Re < 2300 and round(v["bc"]) == 1:
            n.add(OK, "Laminer akış: giriş bölgesi etkisi Hausen bağıntısıyla", "Laminar flow: entry effect by Hausen")
    if case == 2 and Re > 1e7:
        n.add(WARN, "Re = {} > 10⁷: bağıntı aralığı dışında", "Re = {} > 10⁷: outside correlation range", Re)
    if case == 3 and Re * Pr < 0.2:
        n.add(WARN, "Re·Pr < 0,2: Churchill–Bernstein geçersiz", "Re·Pr < 0.2: Churchill–Bernstein invalid")
    if case == 5 and Ra > 1e12:
        n.add(WARN, "Ra = {} > 10¹²: bağıntı aralığı dışında", "Ra = {} > 10¹²: outside range", Ra)
    if case in (4, 5) and v["Ts"] == v["Tinf"]:
        n.add(WARN, "Yüzey ve akışkan sıcaklığı eşit: doğal taşınım yok", "Surface equals fluid temperature: no natural "
              "convection")
    if not n:
        n.add(OK, "Bağıntı geçerlilik aralığında", "Correlation within its validity range")
    return n


def _chk_rad(v, r):
    n = Notes()
    if round(v["geo"]) != 4 and round(v["n"]) > 0:
        n.add(OK, "{} kalkan ışınımı %{} azaltıyor", "{} shield(s) cut radiation by {} %", round(v["n"]), r["red"])
    if round(v["geo"]) == 4 and r["Qt"]:
        share = r["Q"] / r["Qt"] * 100 if r["Qt"] else 0
        n.add(OK, "Işınımın toplam içindeki payı %{}", "Radiation share of the total {} %", share)
    if v["T1"] > 60 and round(v["geo"]) == 4:
        n.add(WARN, "Yüzey {} °C > 60 °C: dokunma güvenliği için yalıtın ya da koruyun",
              "Surface {} °C > 60 °C: insulate or guard for touch safety", v["T1"])
    return n


def _chk_lumped(v, r):
    n = Notes()
    if r["Bi"] > 0.1:
        n.add(BAD, "Bi = {} > 0,1: toplu kapasite geçersiz, tek terim (Heisler) çözümü kullanın",
              "Bi = {} > 0.1: lumped model invalid, use the one-term (Heisler) solution", r["Bi"])
    else:
        n.add(OK, "Bi = {} ≤ 0,1: toplu kapasite geçerli", "Bi = {} ≤ 0.1: lumped model valid", r["Bi"])
    return n


CHECKS = {"composite_wall": _chk_composite, "pipe_insulation": _chk_pipe, "fin": _chk_fin, "heat_exchanger": _chk_hx,
          "convection": _chk_conv, "radiation": _chk_rad, "lumped": _chk_lumped}


# ================================================================ form bölümleri
GROUPS = {
    "composite_wall": {"in": [(("Katmanlar (içten dışa)", "Layers (inside → out)"), None),
                              (("Yapı elemanı", "Building element"), "elem"), (("Ortam", "Conditions"), "Ti")],
                       "out": [(("Isıl direnç ve U", "Resistance and U"), "Rt"), (("Isı kaybı", "Heat loss"), "q"),
                               (("Sıcaklıklar ve yoğuşma", "Temperatures and condensation"), "Tsi"),
                               (("Yalıtım seçimi", "Insulation choice"), "ins")]},
    "pipe_insulation": {"in": [(("Boru", "Pipe"), None), (("Yalıtım", "Insulation"), "ins"),
                               (("İşletme ve ortam", "Operation and ambient"), "Tf"), (("Ekonomi", "Economics"), "L")],
                        "out": [(("Isıl direnç ve yüzey", "Resistance and surface"), "D2"), (("Kayıp", "Loss"), "q"),
                                (("Yıllık", "Annual"), "E")]},
    "fin": {"in": [(("Kanat", "Fin"), None), (("Soğutucu", "Heat sink"), "W"), (("İşletme", "Operation"), "h")],
            "out": [(("Tek kanat", "Single fin"), "m"), (("Soğutucu", "Heat sink"), "s")]},
    "heat_exchanger": {"in": [(("Düzen ve kip", "Arrangement and mode"), None), (("Sıcak akışkan", "Hot fluid"), "Thi"),
                              (("Soğuk akışkan", "Cold fluid"), "Tci"), (("Yüzey", "Surface"), "U")],
                       "out": [(("Isıl kapasiteler", "Capacity rates"), "Ch"), (("ε-NTU", "ε-NTU"), "Uf"),
                               (("Isı yükü ve sıcaklıklar", "Duty and temperatures"), "Q"), (("LMTD", "LMTD"), "dTlm")]},
    "convection": {"out": [(("Akışkan özellikleri", "Fluid properties"), "Tp"), (("Akış", "Flow"), "Re"),
                           (("Isı geçişi", "Heat transfer"), "Nu")]},
    "lumped": {"in": [(("Cisim", "Body"), None), (("Malzeme", "Material"), "mat"), (("Koşullar", "Conditions"), "h")],
               "out": [(("Cisim", "Body"), "mass"), (("Sonuç", "Result"), "Tend")]},
}


# ================================================================ doğrulama örnekleri
CASES = [
    Case("composite_wall", ("Sıvalı tuğla + 60 mm EPS duvar (varsayılan)", "Plastered brick + 60 mm EPS (default)"), {},
         {"Rt": 0.13 + 0.02 / 0.40 + 0.19 / 0.45 + 0.06 / 0.040 + 0.03 / 1.0 + 0.04,
          "U": 1 / (0.13 + 0.05 + 0.19 / 0.45 + 1.5 + 0.03 + 0.04), "dreq": 0.04 * (2 - (0.13 + 0.05 + 0.19 / 0.45 + 0.03 + 0.04)) * 1000,
          "dstd": 60},
         tol=0.001, source="Elle hesap: R_T = R_si + Σd/λ + R_se (TS 825 / EN ISO 6946)"),
    Case("composite_wall", ("Tek katman 200 mm betonarme, elle λ = 2,5", "Single 200 mm concrete, manual λ = 2.5"),
         {"n": 1, "m1": 0, "k1": 2.5, "d1": 200, "Ti": 20, "To": 0, "RH": 50},
         {"U": 1 / (0.13 + 0.08 + 0.04), "q": 20 / 0.25, "Tsi": 20 - 80 * 0.13},
         tol=0.001, source="Elle hesap: U = 1/(0,13 + 0,2/2,5 + 0,04) = 4,0 W/m²K"),
    Case("pipe_insulation", ("Yalıtımlı buhar borusu, h_o = 18", "Insulated steam pipe, h_o = 18"),
         {"dn": 0, "Do": 55, "tp": 2.5, "kp": 80, "ins": 0, "kins": 0.05, "tins": 30, "Tf": 320, "hi": 60, "Ta": 5,
          "place": 4, "ho": 18},
         {"q": 121}, tol=0.01, source="Çengel & Ghajar, Bölüm 3, yalıtımlı buhar borusundan ısı kaybı örneği (121 W/m)"),
    Case("fin", ("Uzun bakır çubuk, D = 5 mm", "Long copper rod, D = 5 mm"),
         {"shape": 2, "tip": 1, "mat": 0, "k": 398, "D": 5, "L": 500, "h": 100, "Tb": 100, "Tinf": 25, "N": 1,
          "W": 50, "B": 50},
         {"qf": 8.3}, tol=0.01, source="Incropera, Bölüm 3.6, çok uzun çubuk kanat örneği (bakır, k = 398, 8,3 W)"),
    Case("fin", ("Alüminyum dikdörtgen kanat, yalıtılmış uç", "Aluminium rectangular fin, adiabatic tip"),
         {"shape": 1, "tip": 1, "mat": 0, "k": 200, "L": 30, "t": 1.5, "B": 60, "h": 40, "Tb": 80, "Tinf": 25},
         {"qf": math.sqrt(40 * 0.123 * 200 * 9e-5) * 55 * math.tanh(math.sqrt(40 * 0.123 / (200 * 9e-5)) * 0.03)},
         tol=0.001, source="Elle hesap: Q̇ = √(hPλA_c)·θ_b·tanh(mL)"),
    Case("heat_exchanger", ("Ters akış yağ soğutucu: gereken alan", "Counter-flow oil cooler: required area"),
         {"kind": 2, "mode": 2, "Thi": 100, "mh": 0.1, "cph": 2.131, "Tci": 30, "mc": 0.2, "cpc": 4.178, "U": 38.1,
          "Rf": 0, "Tho_t": 60},
         {"Q": 8.524, "Tco": 40.2, "Ar": 5.18}, tol=0.01,
         source="Incropera, Örnek 11.1 (eş merkezli borulu ters akış, A = πDL = 5,18 m², L = 65,9 m)"),
    Case("heat_exchanger", ("Ters akış, NTU = 2, C_r = 0,5", "Counter flow, NTU = 2, C_r = 0.5"),
         {"kind": 2, "mode": 1, "Thi": 100, "mh": 1, "cph": 1, "Tci": 0, "mc": 2, "cpc": 1, "U": 1000, "Rf": 0, "A": 2},
         {"eps": (1 - math.exp(-1)) / (1 - 0.5 * math.exp(-1)), "NTU": 2}, tol=0.001,
         source="Elle hesap: ε = (1 − e^(−NTU(1−C_r))) / (1 − C_r·e^(−NTU(1−C_r)))"),
    Case("convection", ("Rüzgârda buhar borusu (film 60 °C)", "Steam pipe in wind (film 60 °C)"),
         {"case": 3, "fluid": 1, "Tinf": 4, "Ts": 116, "V": 8, "D": 100, "L": 1},
         {"Re": 4.219e4, "Nu": 124}, tol=0.01, source="Çengel & Ghajar, Bölüm 7, rüzgârdaki buhar borusu örneği (özellikler 60 °C, Nu = 124)"),
    Case("convection", ("Yatay sıcak su borusu, doğal taşınım", "Horizontal hot water pipe, natural convection"),
         {"case": 5, "fluid": 1, "Tinf": 20, "Ts": 70, "D": 80, "L": 6},
         {"Ra": 1.867e6, "Nu": 17.40, "Q": 443}, tol=0.01,
         source="Çengel & Ghajar, Bölüm 9, yatay sıcak su borusu örneği (6 m, Ø8 cm, Q̇ = 443 W)"),
    Case("convection", ("Boruda su ısıtma, Dittus–Boelter", "Water heating in a tube, Dittus–Boelter"),
         {"case": 1, "fluid": 2, "Tinf": 40, "Ts": 80, "V": 0.2358, "D": 30, "L": 5, "corr": 2},
         {"Re": 10750, "Nu": 69.4, "h": 1460}, tol=0.01,
         source="Çengel & Ghajar, Bölüm 8, borudaki suyun elektrikle ısıtılması örneği (40 °C, D = 3 cm, h = 1460 W/m²K)"),
    Case("radiation", ("Paralel levhalar, 800 K / 500 K", "Parallel plates, 800 K / 500 K"),
         {"geo": 1, "T1": 526.85, "T2": 226.85, "e1": 0.2, "e2": 0.7, "A": 1, "n": 0},
         {"qf": 3625}, tol=0.005, source="Çengel & Ghajar, Bölüm 13, paralel levhalar arası ışınım örneği (3625 W/m²)"),
    Case("radiation", ("Aynı levhalar, ε = 0,1 alüminyum kalkan", "Same plates, ε = 0.1 aluminium shield"),
         {"geo": 1, "T1": 526.85, "T2": 226.85, "e1": 0.2, "e2": 0.7, "A": 1, "n": 1, "es": 0.1},
         {"qf": 806}, tol=0.005, source="Çengel & Ghajar, Bölüm 13, ışınım kalkanı örneği (806 W/m²)"),
    Case("lumped", ("Isıl çift bağlantısı, %99'a varma", "Thermocouple junction, 99 % response"),
         {"shape": 1, "D": 1, "mat": 0, "rho": 8500, "c": 320, "k": 35, "h": 210, "Ti": 0, "Tinf": 100, "mode": 2,
          "Tt": 99},
         {"tend": 10}, tol=0.01, source="Çengel & Ghajar, Örnek 4-1 (t ≈ 10 s)"),
    Case("lumped", ("Isıl çift, τ = 1 s, 199 °C'ye varma", "Thermocouple, τ = 1 s, time to 199 °C"),
         {"shape": 1, "D": 0.706, "mat": 0, "rho": 8500, "c": 400, "k": 20, "h": 400, "Ti": 25, "Tinf": 200, "mode": 2,
          "Tt": 199},
         {"tau": 1.0, "tend": 5.2}, tol=0.01, source="Incropera, Örnek 5.1 (D = 0,706 mm, t = 5,2 s)"),
]
