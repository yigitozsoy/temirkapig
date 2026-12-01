"""Uçuş mekaniği: ISA atmosfer, kaldırma / sürükleme, performans (module="flight").

Standart atmosfer ICAO Doc 7488 (0–20 km jeopotansiyel: troposfer + alt stratosfer), parabolik sürükleme kutupsalı
CD = CD0 + CL²/(π·e·AR), sonlu kanat kaldırma eğimi (Helmbold / DATCOM), kalkış ve iniş yer koşusu (Anderson,
ortalama kuvvet 0,7·V'de, yer etkisi McCormick), tırmanma, servis tavanı, Breguet menzil ve havada kalma süresi
(pervaneli ve jet), dönüş. Kaynaklar: Anderson, Introduction to Flight bölüm 3, 5, 6; Raymer, Aircraft Design bölüm 12,
17; ICAO Doc 7488/3."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

G0 = 9.80665
R_AIR = 287.05287                  # J/(kg·K), ICAO
K_AIR = 1.4
T0, P0, RHO0 = 288.15, 101325.0, 1.225
LAPSE = 0.0065                     # K/m, troposfer
H11, T11 = 11000.0, 216.65
P11 = P0 * (T11 / T0) ** (G0 / (LAPSE * R_AIR))
RHO11 = P11 / (R_AIR * T11)
R_EARTH = 6356766.0                # m, ICAO jeopotansiyel yarıçap
A0 = math.sqrt(K_AIR * R_AIR * T0)
H_MAX = 20000.0


def isa(H, dT=0.0):
    """Jeopotansiyel irtifa H (m) → (T K, p Pa, ρ kg/m³); dT: ISA sapması (basınç irtifası H'de, sıcaklık T + dT)."""
    if H <= H11:
        T = T0 - LAPSE * H
        p = P0 * (T / T0) ** (G0 / (LAPSE * R_AIR))
    else:
        T = T11
        p = P11 * math.exp(-G0 * (H - H11) / (R_AIR * T11))
    T += dT
    return T, p, p / (R_AIR * T)


def density_altitude(rho):
    """ISA'da aynı yoğunluğun bulunduğu jeopotansiyel irtifa (m)."""
    if rho >= RHO11:
        n = G0 / (LAPSE * R_AIR) - 1
        return (T0 - T0 * (rho / RHO0) ** (1 / n)) / LAPSE
    return H11 - R_AIR * T11 / G0 * math.log(rho / RHO11)


def sutherland(T):
    return 1.458e-6 * T ** 1.5 / (T + 110.4)


def _rho_at(h):
    if not -1000 <= h <= H_MAX:
        raise CalcError("İrtifa −1000 … 20 000 m aralığında olmalı (ISA troposfer + alt stratosfer)",
                        "Altitude must lie in −1000 … 20 000 m (ISA troposphere + lower stratosphere)")
    return isa(h)[2]


# ================================================================ 6. standart atmosfer
ALT_KIND = ((1, ("jeopotansiyel irtifa H", "geopotential altitude H")), (2, ("geometrik irtifa z", "geometric altitude z")))


def _isa(v):
    h = v["h"]
    H = R_EARTH * h / (R_EARTH + h) if round(v["hk"]) == 2 else h
    if not -1000 <= H <= H_MAX:
        raise CalcError("İrtifa −1000 … 20 000 m aralığında olmalı (ISA troposfer + alt stratosfer)",
                        "Altitude must lie in −1000 … 20 000 m (ISA troposphere + lower stratosphere)")
    T, p, rho = isa(H, v["dT"])
    if T <= 0:
        raise CalcError("Sıcaklık sapması mutlak sıfırın altına indiriyor", "Temperature offset below absolute zero")
    a = math.sqrt(K_AIR * R_AIR * T)
    mu = sutherland(T)
    V, L = v["V"], v["L"]
    if V < 0 or L <= 0:
        raise CalcError("Hız negatif olamaz, uzunluk sıfırdan büyük olmalı", "Speed non-negative, length positive")
    M = V / a
    q = 0.5 * rho * V * V
    if M < 1:
        qc = p * ((1 + 0.2 * M * M) ** 3.5 - 1)                 # izantropik pitot (ses altı)
        cas = A0 * math.sqrt(5 * ((qc / P0 + 1) ** (2 / 7) - 1))
    else:
        cas = ("M ≥ 1: ses altı bağıntı geçersiz", "M ≥ 1: subsonic relation invalid")
    layer = (("troposfer", "troposphere") if H < H11 else ("alt stratosfer (izotermal)", "lower stratosphere (isothermal)"))
    return {"H": H, "T": T, "Tc": T - 273.15, "p": p / 1000, "rho": rho, "a": a, "mu": mu, "nu": mu / rho,
            "sigma": rho / RHO0, "pr": p / P0, "layer": layer, "Hd": density_altitude(rho),
            "M": M, "Re": rho * V * L / mu, "q": q / 1000, "eas": V * math.sqrt(rho / RHO0), "cas": cas}


ISA = Calc(
    id="isa_atm", module="flight",
    name=("Standart atmosfer (ISA)", "International Standard Atmosphere (ISA)"),
    desc=("ICAO standart atmosferi (Doc 7488), −1 … 20 km jeopotansiyel: 11 km'ye kadar −6,5 K/km troposfer, üstünde "
          "216,65 K izotermal alt stratosfer. Sıcaklık, basınç, yoğunluk, ses hızı, viskozite (Sutherland); ISA sapmasıyla "
          "yoğunluk irtifası; verilen hızda Mach, Reynolds sayısı, dinamik basınç, eşdeğer ve kalibre hava hızı.",
          "ICAO standard atmosphere (Doc 7488), −1 … 20 km geopotential: −6.5 K/km troposphere up to 11 km, isothermal "
          "216.65 K lower stratosphere above. Temperature, pressure, density, speed of sound, viscosity (Sutherland); "
          "density altitude with an ISA deviation; Mach and Reynolds number, dynamic pressure, equivalent and calibrated "
          "airspeed at the given speed."),
    inputs=[
        In("hk", "", ("irtifa türü", "altitude type"), "", 1, choices=ALT_KIND),
        In("h", "h", ("irtifa (basınç irtifası)", "altitude (pressure altitude)"), "m", 3000, -1000, 20100, 1, 500),
        In("dT", "ΔT", ("ISA sıcaklık sapması", "ISA temperature deviation"), "°C", 0, -100, 100, 1, 5),
        In("V", "V", ("gerçek hava hızı (TAS)", "true airspeed (TAS)"), "m/s", 100, 0, 3000, 2, 5),
        In("L", "L", ("karakteristik uzunluk (veter)", "reference length (chord)"), "m", 1.5, 1e-4, 1e4, 3, 0.1),
    ],
    outputs=[
        Out("H", "H", ("jeopotansiyel irtifa", "geopotential altitude"), "m", "r_0·z / (r_0 + z)"),
        Out("layer", "", ("katman", "layer"), ""),
        Out("T", "T", ("sıcaklık", "temperature"), "K", "T_0 − 0,0065·H (+ ΔT)"),
        Out("Tc", "t", ("sıcaklık", "temperature"), "°C"),
        Out("p", "p", ("basınç", "pressure"), "kPa", "p_0·(T/T_0)^5,2559"),
        Out("rho", "ρ", ("yoğunluk", "density"), "kg/m³", "p / (R·T)"),
        Out("sigma", "σ", ("yoğunluk oranı", "density ratio"), "", "ρ / ρ_0"),
        Out("pr", "δ", ("basınç oranı", "pressure ratio"), "", "p / p_0"),
        Out("a", "a", ("ses hızı", "speed of sound"), "m/s", "√(γ·R·T)"),
        Out("mu", "μ", ("dinamik viskozite", "dynamic viscosity"), "Pa·s", "1,458·10⁻⁶·T^1,5 / (T + 110,4)"),
        Out("nu", "ν", ("kinematik viskozite", "kinematic viscosity"), "m²/s", "μ / ρ"),
        Out("Hd", "H_ρ", ("yoğunluk irtifası", "density altitude"), "m", "ρ_ISA(H_ρ) = ρ"),
        Out("M", "M", ("Mach sayısı", "Mach number"), "", "V / a"),
        Out("Re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "ρ·V·L / μ"),
        Out("q", "q", ("dinamik basınç", "dynamic pressure"), "kPa", "ρ·V²/2"),
        Out("eas", "V_E", ("eşdeğer hava hızı (EAS)", "equivalent airspeed (EAS)"), "m/s", "V·√σ"),
        Out("cas", "V_C", ("kalibre hava hızı (CAS)", "calibrated airspeed (CAS)"), "m/s",
            "a_0·√(5·[(q_c/p_0 + 1)^(2/7) − 1])"),
    ],
    fn=_isa,
    refs=("ICAO Doc 7488/3, Manual of the ICAO Standard Atmosphere", "ISO 2533:1975 Standard Atmosphere",
          "Anderson, Introduction to Flight, bölüm 3"),
)


# ================================================================ 7. kanat kaldırma ve sürükleme
def wing_basics(v):
    m, S, b = v["m"], v["S"], v["b"]
    if m <= 0 or S <= 0 or b <= 0 or v["CD0"] <= 0 or not 0 < v["e"] <= 1:
        raise CalcError("Kütle, kanat alanı, açıklık, CD0 pozitif ve 0 < e ≤ 1 olmalı",
                        "Mass, wing area, span, CD0 must be positive and 0 < e ≤ 1")
    AR = b * b / S
    K = 1 / (math.pi * v["e"] * AR)
    return m * G0, S, AR, K


def polar_points(CD0, K, CLmax, n=60):
    return [(CD0 + K * cl * cl, cl) for cl in (CLmax * (-0.2 + 1.2 * i / n) for i in range(n + 1))]


def _wing(v):
    W, S, AR, K = wing_basics(v)
    CD0, CLmax, V, eta = v["CD0"], v["CLmax"], v["V"], v["eta"]
    if V <= 0 or CLmax <= 0 or not 0 < eta <= 1 or v["a0"] <= 0:
        raise CalcError("Hız, CL_max, a_0 pozitif ve 0 < η ≤ 1 olmalı", "Speed, CL_max, a_0 positive and 0 < η ≤ 1")
    rho = _rho_at(v["h"])
    q = 0.5 * rho * V * V
    k2 = v["a0"] / (2 * math.pi)
    a = 2 * math.pi * AR / (2 + math.sqrt(4 + (AR / k2) ** 2))  # Helmbold / DATCOM (ok açısı 0, ses altı)
    CL = W / (q * S)
    CDi = K * CL * CL
    CD = CD0 + CDi
    D = q * S * CD
    CLs = math.sqrt(CD0 / K)
    Vmd = math.sqrt(2 * W / (rho * S * CLs))
    Vmp = Vmd / 3 ** 0.25
    CLp = math.sqrt(3 * CD0 / K)
    Pmin = W * Vmp * (CD0 + K * CLp * CLp) / CLp
    Vs = math.sqrt(2 * W / (rho * S * CLmax))
    return {"AR": AR, "K": K, "a": a, "rho": rho, "q": q, "WS": W / S, "CL": CL,
            "aoa": v["aL0"] + math.degrees(CL / a), "CDi": CDi, "CD": CD, "LD": CL / CD, "D": D,
            "PR": D * V / 1000, "Psh": D * V / eta / 1000, "CLs": CLs, "LDmax": 1 / (2 * math.sqrt(CD0 * K)),
            "Vmd": Vmd, "Vmp": Vmp, "Pmin": Pmin / 1000, "Vs": Vs, "VVs": V / Vs, "W": W}


WING = Calc(
    id="wing_polar", module="flight",
    name=("Kanat kaldırma ve sürükleme", "Wing lift and drag"),
    desc=("Düz uçuşta (L = W) gereken kaldırma katsayısı ve hücum açısı: kesit kaldırma eğiminden sonlu kanat eğimi "
          "(Helmbold / DATCOM, en-boy oranıyla); parabolik sürükleme kutupsalı CD = CD0 + CL²/(π·e·AR), indüklenmiş "
          "sürükleme, L/D ve en büyük L/D, en az sürükleme ve en az güç hızları, tutunma kaybı hızı, gereken güç.",
          "Lift coefficient and angle of attack required in level flight (L = W): finite-wing lift slope from the "
          "section slope (Helmbold / DATCOM, with aspect ratio); parabolic drag polar CD = CD0 + CL²/(π·e·AR), induced "
          "drag, L/D and maximum L/D, minimum-drag and minimum-power speeds, stall speed, power required."),
    inputs=[
        In("m", "m", ("uçak kütlesi", "aircraft mass"), "kg", 1100, 0.01, 1e6, 1, 50),
        In("S", "S", ("kanat alanı", "wing area"), "m²", 16.2, 0.01, 2000, 2, 0.5),
        In("b", "b", ("kanat açıklığı", "wing span"), "m", 11.0, 0.1, 200, 2, 0.5),
        In("e", "e", ("Oswald verim katsayısı", "Oswald efficiency factor"), "", 0.80, 0.3, 1, 3, 0.01),
        In("CD0", "C_D0", ("sıfır kaldırmada sürükleme katsayısı", "zero-lift drag coefficient"), "", 0.027, 0.003, 0.3, 4,
           0.001),
        In("a0", "a_0", ("kesit kaldırma eğimi (ince kanat 2π)", "section lift slope (thin airfoil 2π)"), "1/rad", 6.2832,
           1, 8, 4, 0.1),
        In("aL0", "α_L0", ("sıfır kaldırma açısı (NACA 2412: −2,1°)", "zero-lift angle (NACA 2412: −2.1°)"), "°", -2.1, -10,
           5, 2, 0.1),
        In("CLmax", "C_Lmax", ("en büyük kaldırma katsayısı", "maximum lift coefficient"), "", 1.5, 0.3, 4, 3, 0.05),
        In("h", "h", ("irtifa (ISA)", "altitude (ISA)"), "m", 1500, -1000, 20000, 1, 500),
        In("V", "V", ("uçuş hızı (TAS)", "flight speed (TAS)"), "m/s", 55, 0.1, 1000, 2, 1),
        In("eta", "η_p", ("pervane verimi", "propeller efficiency"), "", 0.80, 0.05, 1, 3, 0.01),
    ],
    outputs=[
        Out("AR", "AR", ("en-boy oranı", "aspect ratio"), "", "b² / S"),
        Out("K", "K", ("indüklenmiş sürükleme çarpanı", "induced drag factor"), "", "1 / (π·e·AR)"),
        Out("a", "a", ("kanat kaldırma eğimi", "wing lift slope"), "1/rad", "2πAR / (2 + √(4 + (AR·2π/a_0)²))"),
        Out("rho", "ρ", ("hava yoğunluğu (ISA)", "air density (ISA)"), "kg/m³"),
        Out("q", "q", ("dinamik basınç", "dynamic pressure"), "Pa", "ρ·V²/2"),
        Out("WS", "W/S", ("kanat yüklemesi", "wing loading"), "N/m²", "m·g / S"),
        Out("CL", "C_L", ("gereken kaldırma katsayısı", "required lift coefficient"), "", "W / (q·S)"),
        Out("aoa", "α", ("gereken hücum açısı", "required angle of attack"), "°", "α_L0 + C_L / a"),
        Out("CDi", "C_Di", ("indüklenmiş sürükleme katsayısı", "induced drag coefficient"), "", "K·C_L²"),
        Out("CD", "C_D", ("sürükleme katsayısı", "drag coefficient"), "", "C_D0 + K·C_L²"),
        Out("LD", "L/D", ("kaldırma / sürükleme", "lift-to-drag ratio"), "", "C_L / C_D"),
        Out("D", "D", ("sürükleme kuvveti (= gereken itki)", "drag (= thrust required)"), "N", "q·S·C_D"),
        Out("PR", "P_R", ("gereken güç", "power required"), "kW", "D·V"),
        Out("Psh", "P_m", ("gereken mil gücü", "shaft power required"), "kW", "P_R / η_p"),
        Out("CLs", "C_L*", ("en büyük L/D'de C_L", "C_L at maximum L/D"), "", "√(C_D0 / K)"),
        Out("LDmax", "(L/D)_max", ("en büyük L/D", "maximum L/D"), "", "1 / (2·√(C_D0·K))"),
        Out("Vmd", "V_md", ("en az sürükleme hızı", "minimum-drag speed"), "m/s", "√(2W / ρSC_L*)"),
        Out("Vmp", "V_mp", ("en az güç hızı", "minimum-power speed"), "m/s", "V_md / 3^¼"),
        Out("Pmin", "P_min", ("en az gereken güç", "minimum power required"), "kW"),
        Out("Vs", "V_s", ("tutunma kaybı hızı", "stall speed"), "m/s", "√(2W / ρSC_Lmax)"),
        Out("VVs", "V/V_s", ("tutunma kaybı payı", "stall margin"), "", "V / V_s"),
    ],
    fn=_wing,
    refs=("Anderson, Introduction to Flight, bölüm 5 (sonlu kanat, indüklenmiş sürükleme) ve 6 (sürükleme kutupsalı)",
          "Raymer, Aircraft Design: A Conceptual Approach, bölüm 12 (DATCOM kaldırma eğimi)",
          "Abbott & von Doenhoff, Theory of Wing Sections (NACA profilleri)"),
)


# ================================================================ 8. uçak performansı
ENGINES = ((1, ("pervaneli (pistonlu)", "propeller (piston)")), (2, ("jet (turbofan / turbojet)", "jet (turbofan / turbojet)")))
CATS = ((1, ("CS-23 normal (n = 3,8)", "CS-23 normal (n = 3.8)")), (2, ("CS-23 utility (n = 4,4)", "CS-23 utility (n = 4.4)")),
        (3, ("CS-23 akrobasi (n = 6,0)", "CS-23 aerobatic (n = 6.0)")), (4, ("CS-25 nakliye (n = 2,5)",
                                                                           "CS-25 transport (n = 2.5)")))
N_LIM = {1: 3.8, 2: 4.4, 3: 6.0, 4: 2.5}


class Plane:
    """Parabolik kutupsal, motor modeli ve performans bağıntıları (SI)."""

    def __init__(self, v):
        self.W, self.S, self.AR, self.K = wing_basics(v)
        self.CD0, self.b = v["CD0"], v["b"]
        self.jet = round(v["eng"]) == 2
        self.eta = v["eta"]
        self.P0, self.F0 = v["P0"] * 1000, v["F0"] * 1000
        if (not self.jet and (self.P0 <= 0 or not 0 < self.eta <= 1 or v["sfc"] <= 0)) or \
                (self.jet and (self.F0 <= 0 or v["tsfc"] <= 0)):
            raise CalcError("Motor gücü / itkisi, verim ve yakıt tüketimi pozitif olmalı",
                            "Engine power / thrust, efficiency and fuel consumption must be positive")
        self.cp = v["sfc"] * G0 / 3.6e6          # pervaneli: 1/m
        self.ct = v["tsfc"] / 3600               # jet: 1/s

    def drag(self, rho, V, W=None, n=1.0):
        W = self.W if W is None else W
        q = 0.5 * rho * V * V
        CL = n * W / (q * self.S)
        return q * self.S * (self.CD0 + self.K * CL * CL)

    def p_avail(self, rho, V):
        s = rho / RHO0
        if self.jet:
            return self.F0 * s * V                       # T ∝ σ (Anderson)
        return self.eta * self.P0 * max(0.0, 1.132 * s - 0.132)   # Gagg–Ferrar

    def thrust(self, rho, V):
        return self.p_avail(rho, V) / V

    def excess(self, rho, V):
        return (self.p_avail(rho, V) - self.drag(rho, V) * V) / self.W

    def climb(self, rho, Vs):
        """(R/C_max, V_y, γ_max °, V_x): 1,1·V_s ≤ V ≤ 6·V_s taraması + altın oran inceltmesi."""
        grid = [Vs * (1.1 + 4.9 * i / 400) for i in range(401)]           # V ≥ 1,1·V_s (tutunma payı)
        def best(f):
            i = max(range(len(grid)), key=lambda j: f(grid[j]))
            lo, hi = grid[max(0, i - 1)], grid[min(len(grid) - 1, i + 1)]
            for _ in range(60):
                m1, m2 = lo + 0.382 * (hi - lo), lo + 0.618 * (hi - lo)
                if f(m1) < f(m2):
                    lo = m1
                else:
                    hi = m2
            x = (lo + hi) / 2
            return f(x), x
        rc, vy = best(lambda V: self.excess(rho, V))
        sg, vx = best(lambda V: (self.thrust(rho, V) - self.drag(rho, V)) / self.W)
        return rc, vy, math.degrees(math.asin(max(-1.0, min(1.0, sg)))), vx

    def vmax(self, rho, Vs):
        """Düz uçuşta en büyük hız (P_A = P_R); yoksa None."""
        f = lambda V: self.excess(rho, V)
        Vmd = math.sqrt(2 * self.W / (rho * self.S * math.sqrt(self.CD0 / self.K)))
        lo = max(Vs, Vmd)
        if f(lo) <= 0:
            grid = [Vs * (1 + 5 * i / 200) for i in range(201)]
            ok = [V for V in grid if f(V) > 0]
            if not ok:
                return None
            lo = max(ok)
        hi = lo * 1.5
        while f(hi) > 0 and hi < 2000:
            hi *= 1.5
        for _ in range(80):
            mid = (lo + hi) / 2
            if f(mid) > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2


def _ground(plane, rho, CLmax, CLg, hw, mu, V_factor, thrust=True):
    """Anderson yer koşusu: s = f²·W² / (g·ρ·S·C_Lmax·F_ort), F_ort 0,7·V'de; yer etkisi φ (McCormick)."""
    W, S = plane.W, plane.S
    Vs = math.sqrt(2 * W / (rho * S * CLmax))
    V = V_factor * Vs
    Va = 0.7 * V
    r = (16 * hw / plane.b) ** 2
    phi = r / (1 + r)
    q = 0.5 * rho * Va * Va
    L = q * S * CLg
    D = q * S * (plane.CD0 + phi * plane.K * CLg * CLg)
    T = plane.thrust(rho, Va) if thrust else 0.0
    F = (T - (D + mu * (W - L))) if thrust else (D + mu * (W - L))
    if F <= 0:
        return Vs, V, None
    return Vs, V, V_factor ** 2 * W * W / (G0 * rho * S * CLmax * F)


def _perf(v):
    pl = Plane(v)
    W, S, K, CD0 = pl.W, pl.S, pl.K, pl.CD0
    CLmax, CLto, CLl = v["CLmax"], v["CLto"], v["CLl"]
    if min(CLmax, CLto, CLl) <= 0 or v["mf"] < 0 or v["mf"] >= v["m"]:
        raise CalcError("CL_max değerleri pozitif, yakıt kütlesi uçak kütlesinden küçük olmalı",
                        "CL_max values positive, fuel mass below aircraft mass")
    if not 0 <= v["phi"] < 89:
        raise CalcError("Yatış açısı 0° ≤ φ < 89° olmalı", "Bank angle must satisfy 0° ≤ φ < 89°")
    rf = _rho_at(v["hf"])
    rc_ = _rho_at(v["h"])
    V = v["V"]
    if V <= 0:
        raise CalcError("Seyir hızı sıfırdan büyük olmalı", "Cruise speed must be positive")
    # kalkış / iniş (Anderson: V_LO = 1,2·V_s, V_T = 1,3·V_s)
    _vs, Vlo, sto = _ground(pl, rf, CLto, v["CLg"], v["hw"], v["mu"], 1.2)
    _vs, Vtd, sl = _ground(pl, rf, CLl, v["CLg"], v["hw"], v["mub"], 1.3, thrust=False)
    if sto is None:
        sto = ("kalkamaz (itki < sürükleme + sürtünme)", "cannot take off (thrust < drag + friction)")
    # tırmanma ve tavan (temiz biçim)
    Vs_f = math.sqrt(2 * W / (rf * S * CLmax))
    rc, vy, gam, vx = pl.climb(rf, Vs_f)

    def rcmax(h):
        rho = isa(h)[2]
        return pl.climb(rho, math.sqrt(2 * W / (rho * S * CLmax)))[0]
    target = 0.508                                      # 100 ft/dk: servis tavanı
    if rcmax(v["hf"]) < target:
        ceil = ("tırmanamaz", "cannot climb")
    elif rcmax(H_MAX) >= target:
        ceil = ("> 20 000 m", "> 20 000 m")
    else:
        lo, hi = v["hf"], H_MAX
        for _ in range(40):
            mid = (lo + hi) / 2
            if rcmax(mid) >= target:
                lo = mid
            else:
                hi = mid
        ceil = (lo + hi) / 2
    # seyir
    Vs_c = math.sqrt(2 * W / (rc_ * S * CLmax))
    qc = 0.5 * rc_ * V * V
    CLc = W / (qc * S)
    LDc = CLc / (CD0 + K * CLc * CLc)
    Preq = pl.drag(rc_, V) * V
    Pav = pl.p_avail(rc_, V)
    vmax = pl.vmax(rc_, Vs_c)
    if vmax is None:
        vmax = ("düz uçuş yapamaz", "cannot sustain level flight")
    # menzil ve havada kalma (Breguet; seyir-tırmanma, başlangıç ağırlığında hız)
    W0, W1 = W, (v["m"] - v["mf"]) * G0
    ln = math.log(W0 / W1)
    LDmax = 1 / (2 * math.sqrt(CD0 * K))
    if pl.jet:
        Rc = V / pl.ct * LDc * ln
        CLr = math.sqrt(CD0 / (3 * K))
        Vr = math.sqrt(2 * W0 / (rc_ * S * CLr))
        Rmax = Vr / pl.ct * CLr / (CD0 + K * CLr * CLr) * ln
        Emax = LDmax / pl.ct * ln
        Ec = LDc / pl.ct * ln
    else:
        Rc = pl.eta / pl.cp * LDc * ln
        Rmax = pl.eta / pl.cp * LDmax * ln
        CLe = math.sqrt(3 * CD0 / K)
        Emax = pl.eta / pl.cp * CLe ** 1.5 / (CD0 + K * CLe * CLe) * math.sqrt(2 * rc_ * S) * (W1 ** -0.5 - W0 ** -0.5)
        Ec = Rc / V
    # dönüş (seyir hızı ve irtifasında, sabit irtifa)
    ph = math.radians(v["phi"])
    n = 1 / math.cos(ph)
    Rt = V * V / (G0 * math.tan(ph)) if ph > 0 else ("sonsuz (düz uçuş)", "infinite (level flight)")
    om = math.degrees(G0 * math.tan(ph) / V)
    t360 = 360 / om if om > 0 else ("düz uçuş", "level flight")
    Pturn = pl.drag(rc_, V, n=n) * V
    return {"W": W, "AR": pl.AR, "Vlo": Vlo, "sto": sto, "Vtd": Vtd, "sl": sl, "Vs": Vs_f, "rc": rc, "vy": vy,
            "gam": gam, "vx": vx, "ceil": ceil, "rhoc": rc_, "CLc": CLc, "LDc": LDc, "Preq": Preq / 1000,
            "Pav": Pav / 1000, "thr": 100 * Preq / Pav if Pav > 0 else 999.0, "vmax": vmax, "LDmax": LDmax,
            "Rc": Rc / 1000, "Ec": Ec / 3600, "Rmax": Rmax / 1000, "Emax": Emax / 3600, "n": n, "Rt": Rt, "om": om,
            "t360": t360,
            "Vst": Vs_c * math.sqrt(n), "Pturn": Pturn / 1000, "nlim": N_LIM[round(v["cat"])], "Vsc": Vs_c}


PERF = Calc(
    id="aircraft_perf", module="flight",
    name=("Uçak performansı", "Aircraft performance"),
    desc=("Parabolik kutupsallı uçağın performansı: kalkış ve iniş yer koşusu (Anderson, ortalama kuvvetler 0,7·V'de, "
          "yer etkisi), en büyük tırmanma hızı ve açısı, servis tavanı (100 ft/dk), seyirde gereken / mevcut güç ve "
          "en büyük hız, Breguet menzil ve havada kalma süresi (pervaneli: η/c, jet: 1/c_t), koordineli dönüş: yük "
          "katsayısı, dönüş yarıçapı ve hızı. Motor gücü irtifayla Gagg–Ferrar (pistonlu), itki ρ/ρ_0 (jet) ile düşer.",
          "Performance of an aircraft with a parabolic polar: take-off and landing ground roll (Anderson, average forces "
          "at 0.7·V, ground effect), maximum rate and angle of climb, service ceiling (100 ft/min), power required / "
          "available and top speed in cruise, Breguet range and endurance (propeller: η/c, jet: 1/c_t), coordinated "
          "turn: load factor, turn radius and rate. Engine power lapses with Gagg–Ferrar (piston), thrust with ρ/ρ_0 "
          "(jet)."),
    inputs=[
        In("m", "m", ("kalkış kütlesi", "take-off mass"), "kg", 1100, 1, 1e6, 1, 50),
        In("S", "S", ("kanat alanı", "wing area"), "m²", 16.2, 0.1, 2000, 2, 0.5),
        In("b", "b", ("kanat açıklığı", "wing span"), "m", 11.0, 0.5, 200, 2, 0.5),
        In("e", "e", ("Oswald verim katsayısı", "Oswald efficiency factor"), "", 0.78, 0.3, 1, 3, 0.01),
        In("CD0", "C_D0", ("sıfır kaldırmada sürükleme katsayısı", "zero-lift drag coefficient"), "", 0.030, 0.003, 0.3, 4,
           0.001),
        In("CLmax", "C_Lmax", ("en büyük C_L (temiz)", "maximum C_L (clean)"), "", 1.5, 0.3, 4, 3, 0.05),
        In("CLto", "C_L,K", ("en büyük C_L (kalkış flabı)", "maximum C_L (take-off flap)"), "", 1.7, 0.3, 4, 3, 0.05),
        In("CLl", "C_L,İ", ("en büyük C_L (iniş flabı)", "maximum C_L (landing flap)"), "", 2.1, 0.3, 4, 3, 0.05),
        In("eng", "", ("motor", "engine"), "", 1, choices=ENGINES),
        In("P0", "P_0", ("mil gücü (deniz seviyesi)", "shaft power (sea level)"), "kW", 120, 0.1, 1e5, 1, 5,
           show=lambda v: round(v["eng"]) == 1),
        In("eta", "η_p", ("pervane verimi", "propeller efficiency"), "", 0.80, 0.05, 1, 3, 0.01,
           show=lambda v: round(v["eng"]) == 1),
        In("sfc", "c", ("özgül yakıt tüketimi", "specific fuel consumption"), "kg/(kW·h)", 0.30, 0.01, 5, 3, 0.01,
           show=lambda v: round(v["eng"]) == 1),
        In("F0", "F_0", ("itki (deniz seviyesi)", "thrust (sea level)"), "kN", 20, 0.01, 1e4, 2, 1,
           show=lambda v: round(v["eng"]) == 2),
        In("tsfc", "c_t", ("itkiye özgül yakıt tüketimi", "thrust specific fuel consumption"), "1/h", 0.6, 0.01, 5, 3,
           0.05, show=lambda v: round(v["eng"]) == 2),
        In("hf", "h_p", ("pist irtifası", "airfield elevation"), "m", 0, -500, 5000, 1, 100),
        In("mu", "μ_r", ("yuvarlanma sürtünmesi (beton 0,02, çim 0,05)", "rolling friction (concrete 0.02, grass 0.05)"),
           "", 0.02, 0, 0.5, 3, 0.01),
        In("mub", "μ_f", ("frenli sürtünme (kuru beton 0,4)", "braking friction (dry concrete 0.4)"), "", 0.4, 0.05, 1, 3,
           0.05),
        In("CLg", "C_L,y", ("yer koşusunda C_L", "C_L during ground roll"), "", 0.4, 0, 2, 3, 0.05),
        In("hw", "h_k", ("kanadın yerden yüksekliği", "wing height above ground"), "m", 1.2, 0.1, 20, 2, 0.1),
        In("Lr", "L_p", ("pist uzunluğu", "runway length"), "m", 800, 10, 10000, 0, 50),
        In("h", "h", ("seyir irtifası (ISA)", "cruise altitude (ISA)"), "m", 2500, -500, 20000, 1, 500),
        In("V", "V", ("seyir hızı (TAS)", "cruise speed (TAS)"), "m/s", 55, 1, 1000, 2, 1),
        In("mf", "m_y", ("kullanılabilir yakıt", "usable fuel"), "kg", 100, 0, 1e6, 1, 10),
        In("phi", "φ", ("dönüşte yatış açısı", "bank angle in the turn"), "°", 30, 0, 85, 1, 5),
        In("cat", "", ("yapı sınıfı (yük katsayısı sınırı)", "category (limit load factor)"), "", 1, choices=CATS),
    ],
    outputs=[
        Out("W", "W", ("ağırlık", "weight"), "N", "m·g"),
        Out("AR", "AR", ("en-boy oranı", "aspect ratio"), "", "b² / S"),
        Out("LDmax", "(L/D)_max", ("en büyük L/D", "maximum L/D"), "", "1 / (2·√(C_D0·K))"),
        Out("Vlo", "V_LO", ("kalkış (teker kesme) hızı", "lift-off speed"), "m/s", "1,2·V_s,K"),
        Out("sto", "s_K", ("kalkış yer koşusu", "take-off ground roll"), "m",
            "1,44·W² / (g·ρ·S·C_L,K·[T − D − μ_r(W − L)]_0,7V)"),
        Out("Vtd", "V_T", ("teker koyma hızı", "touchdown speed"), "m/s", "1,3·V_s,İ"),
        Out("sl", "s_İ", ("iniş yer koşusu", "landing ground roll"), "m", "1,69·W² / (g·ρ·S·C_L,İ·[D + μ_f(W − L)]_0,7V)"),
        Out("Vs", "V_s", ("tutunma kaybı hızı (temiz, pistte)", "stall speed (clean, airfield)"), "m/s"),
        Out("rc", "R/C", ("en büyük tırmanma hızı (pistte)", "maximum rate of climb (airfield)"), "m/s",
            "max (P_A − P_R) / W"),
        Out("vy", "V_y", ("en iyi tırmanma hızı için uçuş hızı", "best rate-of-climb speed"), "m/s"),
        Out("gam", "γ_max", ("en büyük tırmanma açısı", "maximum climb angle"), "°", "max asin((T − D) / W)"),
        Out("vx", "V_x", ("en iyi tırmanma açısı için uçuş hızı", "best angle-of-climb speed"), "m/s"),
        Out("ceil", "h_s", ("servis tavanı (R/C = 0,5 m/s)", "service ceiling (R/C = 0.5 m/s)"), "m"),
        Out("rhoc", "ρ", ("seyirde hava yoğunluğu", "air density in cruise"), "kg/m³"),
        Out("CLc", "C_L", ("seyirde C_L", "cruise C_L"), "", "W / (q·S)"),
        Out("LDc", "L/D", ("seyirde L/D", "cruise L/D"), ""),
        Out("Preq", "P_R", ("seyirde gereken güç", "power required in cruise"), "kW", "D·V"),
        Out("Pav", "P_A", ("seyirde mevcut güç", "power available in cruise"), "kW", "η·P_0·(1,132σ − 0,132) | F_0·σ·V"),
        Out("thr", "P_R/P_A", ("gaz kolu (güç oranı)", "throttle (power ratio)"), "%", "P_R / P_A"),
        Out("vmax", "V_max", ("seyir irtifasında en büyük hız", "top speed at cruise altitude"), "m/s", "P_A = P_R"),
        Out("Rc", "R", ("seyir hızında menzil", "range at cruise speed"), "km", "η/c·(L/D)·ln(W_0/W_1) | V/c_t·(L/D)·ln"),
        Out("Ec", "E", ("seyir hızında havada kalma", "endurance at cruise speed"), "h"),
        Out("Rmax", "R_max", ("en büyük menzil", "maximum range"), "km", "pervane: (L/D)_max, jet: (√C_L/C_D)_max"),
        Out("Emax", "E_max", ("en uzun havada kalma", "maximum endurance"), "h", "pervane: (C_L^1,5/C_D)_max, jet: (L/D)_max"),
        Out("n", "n", ("dönüşte yük katsayısı", "load factor in the turn"), "", "1 / cos φ"),
        Out("nlim", "n_lim", ("yük katsayısı sınırı", "limit load factor"), "", "CS-23 / CS-25"),
        Out("Rt", "R_d", ("dönüş yarıçapı", "turn radius"), "m", "V² / (g·tan φ)"),
        Out("om", "ω", ("dönüş hızı", "turn rate"), "°/s", "g·tan φ / V"),
        Out("t360", "t_360", ("360° dönüş süresi", "time for 360°"), "s", "360 / ω"),
        Out("Vst", "V_s,n", ("dönüşte tutunma kaybı hızı", "stall speed in the turn"), "m/s", "V_s·√n"),
        Out("Pturn", "P_R,d", ("dönüşte gereken güç", "power required in the turn"), "kW"),
    ],
    fn=_perf,
    refs=("Anderson, Introduction to Flight, bölüm 6 (performans: kalkış, iniş, tırmanma, menzil, dönüş)",
          "Raymer, Aircraft Design: A Conceptual Approach, bölüm 17", "EASA CS-23 / CS-25 (yük katsayısı sınırları)",
          "Gudmundsson, General Aviation Aircraft Design (Gagg–Ferrar güç düşümü)"),
)

CALCS = [ISA, WING, PERF]


# ================================================================ uygunluk denetimleri
def _isa_chk(v, r):
    n = Notes()
    M = r["M"]
    if M > 0.8:
        n.add(WARN, "M = {} > 0,8: transonik / sesüstü bölge, sıkıştırılabilirlik etkileri baskın",
              "M = {} > 0.8: transonic / supersonic, compressibility dominant", M)
    elif M > 0.3:
        n.add(WARN, "M = {} > 0,3: sıkıştırılabilirlik ihmal edilemez (CAS ≠ EAS)",
              "M = {} > 0.3: compressibility not negligible (CAS ≠ EAS)", M)
    else:
        n.add(OK, "M = {} ≤ 0,3: sıkıştırılamaz kabul geçerli", "M = {} ≤ 0.3: incompressible assumption valid", M)
    if r["Hd"] - r["H"] > 600:
        n.add(WARN, "Yoğunluk irtifası basınç irtifasından {} m yüksek: kalkış mesafesi ve tırmanma kötüleşir",
              "Density altitude {} m above pressure altitude: take-off and climb degrade", r["Hd"] - r["H"])
    return n


def _wing_chk(v, r):
    n = Notes()
    vv = r["VVs"]
    if vv < 1:
        n.add(BAD, "V/V_s = {} < 1: gereken C_L = {} > C_Lmax, tutunma kaybı", "V/V_s = {} < 1: required C_L = {} > C_Lmax, "
              "stall", vv, r["CL"])
    elif vv < 1.3:
        n.add(WARN, "V/V_s = {} < 1,3: yaklaşma payı yetersiz (CS-23: V_ref ≥ 1,3·V_s)",
              "V/V_s = {} < 1.3: insufficient margin (CS-23: V_ref ≥ 1.3·V_s)", vv)
    else:
        n.add(OK, "V/V_s = {} ≥ 1,3", "V/V_s = {} ≥ 1.3", vv)
    if r["AR"] < 3:
        n.add(WARN, "AR = {} < 3: düşük en-boy oranı, Helmbold eğimi ve parabolik kutupsal yaklaşık",
              "AR = {} < 3: low aspect ratio, Helmbold slope and parabolic polar approximate", r["AR"])
    ld = r["LD"] / r["LDmax"]
    if ld < 0.8:
        n.add(WARN, "L/D = {}, en büyük değerin %{}'i: verimli hız V_md = {} m/s",
              "L/D = {} is {} % of the maximum: efficient speed V_md = {} m/s", r["LD"], 100 * ld, r["Vmd"])
    return n


def _perf_chk(v, r):
    n = Notes()
    Lr = v["Lr"]
    if isinstance(r["sto"], tuple):
        n.add(BAD, "Kalkış yapılamaz: itki yer koşusundaki sürükleme ve sürtünmeyi yenemiyor",
              "Take-off impossible: thrust does not overcome drag and friction")
    else:
        n.le(("Kalkış yer koşusu × 1,25", "Take-off ground roll × 1.25"), 1.25 * r["sto"], Lr, "m",
             hint=(" (pist yetersiz)", " (runway too short)"))
    n.le(("İniş yer koşusu / 0,6", "Landing ground roll / 0.6"), r["sl"] / 0.6, Lr, "m",
         hint=(" (pist yetersiz)", " (runway too short)"))
    rc = r["rc"]
    if rc < 1.52:
        n.add(WARN, "R/C = {} m/s < 1,52 m/s (300 ft/dk, eski FAR 23.65 alt sınırı)",
              "R/C = {} m/s < 1.52 m/s (300 ft/min, former FAR 23.65 minimum)", rc)
    else:
        n.add(OK, "R/C = {} m/s ≥ 1,52 m/s (300 ft/dk)", "R/C = {} m/s ≥ 1.52 m/s (300 ft/min)", rc)
    if isinstance(r["ceil"], float) and v["h"] > r["ceil"]:
        n.add(BAD, "Seyir irtifası {} m servis tavanının ({} m) üstünde", "Cruise altitude {} m above service ceiling ({} m)",
              v["h"], r["ceil"])
    if r["thr"] > 100:
        n.add(BAD, "Seyirde gereken güç mevcut gücün %{}'i: bu hız bu irtifada tutulamaz",
              "Power required is {} % of available: speed not sustainable at this altitude", r["thr"])
    elif r["thr"] > 80:
        n.add(WARN, "Seyir gücü %{} > %75: sürekli seyir için yüksek", "Cruise power {} % > 75 %: high for continuous cruise",
              r["thr"])
    n.le(("Dönüşte yük katsayısı", "Turn load factor"), r["n"], r["nlim"], hint=(" (yapı sınırı aşılır)",
                                                                                  " (structural limit exceeded)"))
    if r["Vst"] > v["V"]:
        n.add(BAD, "Dönüşte tutunma kaybı hızı {} m/s > seyir hızı: bu yatışla dönülemez",
              "Stall speed in the turn {} m/s > cruise speed: turn not possible at this bank", r["Vst"])
    return n


CHECKS = {"isa_atm": _isa_chk, "wing_polar": _wing_chk, "aircraft_perf": _perf_chk}

GROUPS = {
    "isa_atm": {"in": [(("İrtifa", "Altitude"), None), (("Hız ve uzunluk", "Speed and length"), "V")],
                "out": [(("Atmosfer", "Atmosphere"), None), (("Oranlar", "Ratios"), "sigma"),
                        (("Ses ve viskozite", "Sound and viscosity"), "a"), (("Hız", "Speed"), "M")]},
    "wing_polar": {"in": [(("Uçak", "Aircraft"), None), (("Kanat profili", "Airfoil"), "a0"), (("Uçuş", "Flight"), "h")],
                   "out": [(("Kanat", "Wing"), None), (("Uçuş hali", "Flight condition"), "rho"),
                           (("Sürükleme ve güç", "Drag and power"), "CDi"), (("Karakteristik hızlar", "Key speeds"), "CLs")]},
    "aircraft_perf": {"in": [(("Uçak", "Aircraft"), None), (("Motor", "Engine"), "eng"),
                             (("Kalkış ve iniş", "Take-off and landing"), "hf"), (("Seyir", "Cruise"), "h"),
                             (("Dönüş", "Turn"), "phi")],
                      "out": [(("Uçak", "Aircraft"), None), (("Kalkış ve iniş", "Take-off and landing"), "Vlo"),
                              (("Tırmanma", "Climb"), "Vs"), (("Seyir", "Cruise"), "rhoc"),
                              (("Menzil ve havada kalma", "Range and endurance"), "Rc"), (("Dönüş", "Turn"), "n")]},
}

CASES = [
    Case("isa_atm", ("ISA 11 000 m (tropopoz)", "ISA 11 000 m (tropopause)"), {"h": 11000},
         {"T": 216.65, "p": 22.632, "rho": 0.36392, "a": 295.07, "mu": 1.4216e-5},
         source="ICAO Doc 7488/3 tablosu, H = 11 000 m: 216,65 K, 226,32 hPa, 0,363 92 kg/m³, 295,07 m/s, 1,4216·10⁻⁵ Pa·s"),
    Case("isa_atm", ("Geometrik 3000 m", "Geometric 3000 m"), {"hk": 2, "h": 3000},
         {"T": 268.66, "p": 70.121, "rho": 0.90925, "a": 328.58, "mu": 1.6938e-5}, tol=0.002,
         source="U.S. Standard Atmosphere 1976 (0–20 km'de ICAO ile aynı), z = 3000 m tablo değerleri"),
    Case("isa_atm", ("Geometrik 20 000 m", "Geometric 20 000 m"), {"hk": 2, "h": 20000},
         {"T": 216.65, "p": 5.5293, "rho": 0.088910}, tol=0.002,
         source="U.S. Standard Atmosphere 1976, z = 20 000 m: 5,5293 kPa, 0,088 910 kg/m³"),
    Case("isa_atm", ("ISA+20, basınç irtifası 1000 m: yoğunluk irtifası", "ISA+20 at 1000 m: density altitude"),
         {"h": 1000, "dT": 20},
         {"p": 89.8746, "rho": 1.03794, "Hd": 1692.87},
         source="Elle (ayrı betik): T = 281,65 + 20 K, p = p_0(T_ISA/T_0)^5,2559 = 89,87 kPa, ρ = p/RT = 1,0379; "
                "H_ρ = (T_0/L)·[1 − (ρ/ρ_0)^(1/4,2559)] = 1693 m"),
    Case("wing_polar", ("CP-1 (Cessna 210 benzeri): (L/D)_max", "CP-1 (Cessna 210-like): (L/D)_max"),
         {"m": 1338.10, "S": 16.1651, "b": 10.9118, "CD0": 0.025, "e": 0.8},
         {"AR": 7.3657, "LDmax": 13.6},
         source="Anderson, Introduction to Flight, bölüm 6 (CP-1: W = 2950 lb, S = 174 ft², b = 35,8 ft, C_D0 = 0,025, "
                "e = 0,8): (L/D)_max = 13,6"),
    Case("wing_polar", ("1100 kg, deniz seviyesi, 50 m/s (elle)", "1100 kg, sea level, 50 m/s (hand)"),
         {"h": 0, "V": 50},
         {"CL": 0.434863, "CD": 0.0370738, "D": 919.662, "Vs": 26.9216, "aoa": 3.0670, "Vmd": 39.0776},
         source="Elle: q = 1531,25 Pa, C_L = 10 787/(1531,25·16,2) = 0,4349; K = 1/(π·0,8·7,469) = 0,05327; "
                "C_D = 0,027 + K·C_L² = 0,03707; a = 2π·AR/(2 + √(4 + AR²)) = 4,822/rad; V_s = √(2W/ρSC_Lmax) = 26,92 m/s"),
    Case("aircraft_perf", ("Dönüş 30°, 55 m/s ve Breguet (pervaneli, elle)", "30° turn at 55 m/s and Breguet (prop, hand)"),
         {},
         {"n": 1.15470, "Rt": 534.276, "om": 5.89821, "Rmax": 1152.28, "Emax": 8.62131, "LDmax": 12.35},
         source="Elle: n = 1/cos 30°; R = V²/(g·tan φ) = 534,3 m; R_max = η/(c·g)·(L/D)_max·ln(1100/1000), "
                "c = 0,30 kg/kWh → 8,172·10⁻⁷ 1/m; E_max = η/c·C_L^1,5/C_D·√(2ρS)·(W_1^−½ − W_0^−½), ρ(2500 m) = 0,9569"),
    Case("aircraft_perf", ("Kalkış ve iniş yer koşusu (Anderson, elle)", "Take-off and landing ground roll (Anderson, hand)"),
         {},
         {"Vlo": 30.3461, "sto": 121.298, "sl": 126.967},
         source="Anderson, Introduction to Flight, denk. 6.95 ve 6.111 ile elle: V_LO = 1,2·V_s; s = 1,44·W²/(gρSC_Lmax·"
                "[T − D − μ(W − L)]) 0,7·V_LO'da, φ = (16h/b)²/(1 + (16h/b)²), T = η·P/V"),
    Case("aircraft_perf", ("Jet: 20 t, 10 km, Breguet (elle)", "Jet: 20 t, 10 km, Breguet (hand)"),
         {"eng": 2, "m": 20000, "S": 60, "b": 20, "F0": 60, "CLmax": 1.4, "CLto": 1.9, "CLl": 2.4, "h": 10000, "V": 220,
          "mf": 4000, "Lr": 2000, "cat": 4},
         {"Emax": 4.33929, "Rmax": 2678.29},
         source="Elle (Anderson bölüm 6.13): E_max = (L/D)_max/c_t·ln(W_0/W_1); R_max = V·(√C_L/C_D)… C_L = √(C_D0/3K), "
                "c_t = 0,6 1/h, ρ(10 km) = 0,4135 kg/m³"),
]
