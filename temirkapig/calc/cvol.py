"""Kontrol hacmi analizi (Reynolds transport teoremi): kütle, momentum, enerji (module="cvol").

Jetin plakaya / kanada çarpması, boru dirseği ve redüksiyonun ankraj kuvveti, tank doldurma / boşaltma (Torricelli),
roket itkisi ve Tsiolkovsky Δv, açık sistemde sürekli akış enerji dengesi (türbin, kompresör / pompa, lüle, kısılma
vanası, karışma odası; ideal gaz, sıkıştırılamaz akışkan ya da IAPWS-IF97 su / buhar).

Her hesapta kütle, momentum ve enerji dengesinin terimleri ayrı çıktılardır. Kaynaklar: Çengel & Cimbala, Akışkanlar
Mekaniği bölüm 5–6; White, Fluid Mechanics bölüm 3; Çengel & Boles, Termodinamik bölüm 5 ve 7; Sutton, Rocket
Propulsion Elements bölüm 2–4."""
import math

from . import steam as ST
from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

G = 9.80665
P_ATM = 101.325                     # kPa


# ================================================================ 1. jetin plakaya / kanada çarpması
SHAPES = ((1, ("dik düz plaka", "normal flat plate")), (2, ("eğik düz plaka", "inclined flat plate")),
          (3, ("eğri kanat", "curved vane")))
SERIES = ((1, ("tek plaka / kanat", "single plate / vane")), (2, ("kanat dizisi (çark)", "series of vanes (wheel)")))


def jet_geometry(v):
    """Göreli çerçevede çıkış kolları: [(kütle payı, göreli çıkış yönü (cos, sin), hız oranı)], momentum katsayısı C.

    Kuvvet (jet yönünde) F_x = ṁ_r·W·C; dik bileşen F_y = ṁ_r·W·C_y."""
    shape = round(v["shape"])
    if shape == 1:
        return [(0.5, (0.0, 1.0), 1.0), (0.5, (0.0, -1.0), 1.0)], 1.0, 0.0
    if shape == 2:
        th = math.radians(v["th"])
        c, s = math.cos(th), math.sin(th)
        return [((1 + c) / 2, (c, s), 1.0), ((1 - c) / 2, (-c, -s), 1.0)], s * s, s * c
    b, k = math.radians(v["bv"]), v["k"]
    return [(1.0, (math.cos(b), math.sin(b)), k)], 1 - k * math.cos(b), k * math.sin(b)


def _jet(v):
    rho, d, V, u = v["rho"], v["d"] / 1000, v["V"], v["u"]
    if rho <= 0 or d <= 0 or V <= 0:
        raise CalcError("Yoğunluk, jet çapı ve jet hızı sıfırdan büyük olmalı",
                        "Density, jet diameter and jet velocity must be positive")
    if u < 0 or u >= V:
        raise CalcError("Plaka / kanat hızı 0 ≤ u < V olmalı (jet plakaya yetişmeli)",
                        "Plate / vane speed must satisfy 0 ≤ u < V")
    shape = round(v["shape"])
    if shape == 2 and not 0 < v["th"] <= 90:
        raise CalcError("Eğik plaka açısı 0° < θ ≤ 90° olmalı", "Plate angle must satisfy 0° < θ ≤ 90°")
    if shape == 3 and not (0 < v["bv"] <= 180 and 0 <= v["k"] <= 1):
        raise CalcError("Sapma açısı 0° < β ≤ 180°, hız oranı 0 ≤ k ≤ 1 olmalı",
                        "Deflection angle 0° < β ≤ 180° and velocity ratio 0 ≤ k ≤ 1")
    series = round(v["series"]) == 2 and u > 0
    A = math.pi * d * d / 4
    m = rho * A * V                                            # jetin kütle debisi
    W = V - u                                                  # göreli hız
    mr = m if series else rho * A * W                          # kontrol hacmine (plakaya) giren debi
    arms, C, Cy = jet_geometry(v)
    Fx, Fy = mr * W * C, mr * W * Cy
    mom_in = mr * W
    mom_out = sum(f * mr * kk * W * e[0] for f, e, kk in arms)
    Eout, V2 = 0.0, 0.0
    for f, e, kk in arms:                                      # mutlak çıkış hızları
        vx, vy = u + kk * W * e[0], kk * W * e[1]
        Eout += 0.5 * f * mr * (vx * vx + vy * vy)
        if f == max(a[0] for a in arms):
            V2 = math.hypot(vx, vy)
    P = Fx * u
    Pjet = 0.5 * m * V * V
    loss = sum(0.5 * f * mr * W * W * (1 - kk * kk) for f, e, kk in arms)
    uopt = V / 2 if round(v["series"]) == 2 else V / 3
    Pmax = rho * A * C * V ** 3 * (0.25 if round(v["series"]) == 2 else 4 / 27)
    return {"A": A * 1e4, "Q": A * V * 1000, "m": m, "W": W, "mr": mr,
            "m1": arms[0][0] * mr, "m2": (arms[1][0] * mr if len(arms) > 1 else 0.0),
            "mom_in": mom_in, "mom_out": mom_out, "Fx": Fx, "Fy": abs(Fy), "F": math.hypot(Fx, Fy),
            "phi": math.degrees(math.atan2(abs(Fy), Fx)), "V2": V2,
            "Pjet": Pjet / 1000, "P": P / 1000, "Eout": Eout / 1000, "loss": loss / 1000, "eta": 100 * P / Pjet,
            "uopt": uopt, "Pmax": Pmax / 1000}


JET = Calc(
    id="jet_impact", module="cvol",
    name=("Jetin plakaya ve kanada çarpması", "Jet impact on plates and vanes"),
    desc=("Serbest su jetinin sabit ya da hareketli düz plakaya, eğik plakaya veya eğri kanada çarpması: kontrol hacminde "
          "kütle, momentum (x) ve enerji dengesi; kuvvet bileşenleri, plakaya aktarılan güç ve verim, en iyi plaka hızı. "
          "Jet atmosfere açık (basınç terimi yok), yerçekimi ihmal. Tek plakada kontrol hacmine giren debi ρ·A·(V − u), "
          "kanat dizisinde (Pelton çarkı) jetin tamamı ρ·A·V'dir.",
          "Free water jet striking a fixed or moving flat plate, inclined plate or curved vane: mass, x-momentum and energy "
          "balance of the control volume; force components, power delivered and efficiency, best plate speed. The jet is "
          "at atmospheric pressure, gravity neglected. A single plate receives ρ·A·(V − u), a series of vanes (Pelton "
          "wheel) the whole jet ρ·A·V."),
    inputs=[
        In("shape", "", ("çarpma yüzeyi", "target"), "", 1, choices=SHAPES),
        In("series", "", ("hareketli yüzey", "moving target"), "", 1, choices=SERIES, show=lambda v: v["u"] > 0),
        In("rho", "ρ", ("akışkan yoğunluğu", "fluid density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("d", "d", ("jet çapı", "jet diameter"), "mm", 50, 0.1, 5000, 2, 1),
        In("V", "V", ("jet hızı", "jet velocity"), "m/s", 25, 0.01, 1000, 2, 1),
        In("u", "u", ("plaka / kanat hızı (jet yönünde)", "plate / vane speed (along the jet)"), "m/s", 0, 0, 1000, 2, 1),
        In("th", "θ", ("plakanın jetle açısı", "plate angle to the jet"), "°", 60, 1, 90, 1, 5,
           show=lambda v: round(v["shape"]) == 2),
        In("bv", "β", ("kanadın sapma açısı", "vane deflection angle"), "°", 165, 1, 180, 1, 5,
           show=lambda v: round(v["shape"]) == 3),
        In("k", "k", ("kanatta hız oranı W₂/W₁ (sürtünmesiz 1)", "vane velocity ratio W₂/W₁ (frictionless 1)"), "", 1.0,
           0, 1, 3, 0.01, show=lambda v: round(v["shape"]) == 3),
    ],
    outputs=[
        Out("A", "A", ("jet kesiti", "jet area"), "cm²", "π·d²/4"),
        Out("Q", "Q", ("jet debisi", "jet flow rate"), "L/s", "A·V"),
        Out("m", "ṁ", ("jetin kütle debisi", "jet mass flow"), "kg/s", "ρ·A·V"),
        Out("W", "W", ("göreli hız", "relative velocity"), "m/s", "V − u"),
        Out("mr", "ṁ_r", ("kontrol hacmine giren debi", "mass flow into the CV"), "kg/s", "ρ·A·(V − u); dizide ρ·A·V"),
        Out("m1", "ṁ_1", ("1. çıkış kolu debisi", "outlet branch 1 mass flow"), "kg/s", "eğik plaka: ṁ_r·(1 + cos θ)/2"),
        Out("m2", "ṁ_2", ("2. çıkış kolu debisi", "outlet branch 2 mass flow"), "kg/s", "ṁ_r − ṁ_1"),
        Out("mom_in", "ṁW_g", ("giren momentum akısı (x)", "momentum flux in (x)"), "N", "ṁ_r·W"),
        Out("mom_out", "ṁW_ç", ("çıkan momentum akısı (x)", "momentum flux out (x)"), "N", "Σ ṁ_i·W_i,x"),
        Out("Fx", "F_x", ("jet yönünde kuvvet", "force along the jet"), "N", "ṁ_r·W − Σ ṁ_i·W_i,x"),
        Out("Fy", "F_y", ("jete dik kuvvet", "force normal to the jet"), "N", "|Σ ṁ_i·W_i,y|"),
        Out("F", "F", ("bileşke kuvvet", "resultant force"), "N", "√(F_x² + F_y²)"),
        Out("phi", "φ", ("bileşkenin jetle açısı", "resultant angle to the jet"), "°", "atan(F_y / F_x)"),
        Out("V2", "V_2", ("ana koldaki mutlak çıkış hızı", "absolute outlet velocity (main branch)"), "m/s",
            "|u + W_2|"),
        Out("Pjet", "P_j", ("jetin kinetik gücü", "jet kinetic power"), "kW", "ṁ·V²/2"),
        Out("P", "P", ("yüzeye aktarılan güç", "power delivered"), "kW", "F_x·u"),
        Out("Eout", "E_ç", ("çıkan kinetik enerji akısı", "kinetic energy flux out"), "kW", "Σ ṁ_i·V_i²/2"),
        Out("loss", "E_k", ("kanattaki sürtünme kaybı", "vane friction loss"), "kW", "ṁ_r·W²·(1 − k²)/2"),
        Out("eta", "η", ("verim (güç / jet gücü)", "efficiency (power / jet power)"), "%", "P / P_j"),
        Out("uopt", "u_opt", ("en iyi yüzey hızı", "best target speed"), "m/s", "tek: V/3, dizi: V/2"),
        Out("Pmax", "P_max", ("en iyi hızda güç", "power at best speed"), "kW", "tek: 4ρAV³C/27, dizi: ρAV³C/4"),
    ],
    fn=_jet,
    refs=("Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 6 (doğrusal momentum denklemi, jet kuvvetleri)",
          "White, Fluid Mechanics, bölüm 3.4 (hareketli kontrol hacmi, kanat dizisi)"),
)


# ================================================================ 2. boru dirseği ve redüksiyon
PLANES = ((1, ("yatay düzlem", "horizontal plane")), (2, ("düşey düzlem (yukarı saptırır)", "vertical plane (turns up)")))
KNOWN = ((1, ("giriş basıncı bilinir", "inlet pressure known")), (2, ("çıkış basıncı bilinir", "outlet pressure known")))


def _bend(v):
    rho, Q = v["rho"], v["Q"] / 1000
    D1, D2 = v["D1"] / 1000, v["D2"] / 1000
    th = math.radians(v["th"])
    if rho <= 0 or Q <= 0 or D1 <= 0 or D2 <= 0:
        raise CalcError("Yoğunluk, debi ve çaplar sıfırdan büyük olmalı",
                        "Density, flow rate and diameters must be positive")
    if not 0 <= v["th"] <= 180:
        raise CalcError("Dirsek açısı 0° … 180° olmalı", "Bend angle must be 0° … 180°")
    vert = round(v["plane"]) == 2
    dz = v["dz"] if vert else 0.0
    A1, A2 = math.pi * D1 * D1 / 4, math.pi * D2 * D2 / 4
    V1, V2 = Q / A1, Q / A2
    m = rho * Q
    hL = v["K"] * V2 * V2 / (2 * G)
    # Bernoulli + kayıp: p1/ρ + V1²/2 = p2/ρ + V2²/2 + g·Δz + K·V2²/2 (gösterge basınçları)
    if round(v["known"]) == 1:
        p1 = v["p1"] * 1000
        p2 = p1 + rho * (V1 * V1 - V2 * V2) / 2 - rho * G * (dz + hL)
    else:
        p2 = v["p2"] * 1000
        p1 = p2 - rho * (V1 * V1 - V2 * V2) / 2 + rho * G * (dz + hL)
    b = v["bm"]
    Wt = v["mw"] * G
    c, s = math.cos(th), math.sin(th)
    # x: giriş akış yönü; y: dirseğin saptırdığı yön (düşey düzlemde yukarı)
    FRx = b * m * (V2 * c - V1) - p1 * A1 + p2 * A2 * c
    FRy = b * m * V2 * s + p2 * A2 * s + (Wt if vert else 0.0)
    FRz = 0.0 if vert else Wt
    if abs(FRy) < 1e-9 * (abs(FRx) + 1):
        FRy = 0.0
    FR = math.sqrt(FRx * FRx + FRy * FRy + FRz * FRz)
    return {"A1": A1 * 1e4, "A2": A2 * 1e4, "V1": V1, "V2": V2, "m": m, "p1": p1 / 1000, "p2": p2 / 1000,
            "hL": hL, "M1": b * m * V1, "M2": b * m * V2, "F1": p1 * A1, "F2": p2 * A2, "Fw": Wt,
            "FRx": FRx, "FRy": FRy, "FRz": FRz, "FR": FR, "ang": math.degrees(math.atan2(FRy, FRx)),
            "Ploss": rho * G * Q * hL / 1000}


BEND = Calc(
    id="pipe_bend", module="cvol",
    name=("Boru dirseği ve redüksiyon: ankraj kuvveti", "Pipe bend and reducer: anchoring force"),
    desc=("Dirsek / redüksiyon kontrol hacminde doğrusal momentum denklemi: giriş ve çıkıştaki basınç kuvvetleri (gösterge "
          "basıncı), momentum akıları, ağırlık ve ankrajın (beton blok, kelepçe) dirseğe uyguladığı kuvvet. Bilinmeyen "
          "basınç Bernoulli + yerel kayıp (K, çıkış hızına göre) ile bulunur. 0° açı düz redüksiyondur.",
          "Linear momentum equation on a bend / reducer control volume: pressure forces at inlet and outlet (gauge), "
          "momentum fluxes, weight and the force the anchor (thrust block, clamp) exerts on the bend. The unknown pressure "
          "follows from Bernoulli with a minor loss (K, based on the outlet velocity). An angle of 0° is a straight "
          "reducer."),
    inputs=[
        In("plane", "", ("dirsek düzlemi", "bend plane"), "", 1, choices=PLANES),
        In("known", "", ("bilinen basınç", "known pressure"), "", 1, choices=KNOWN),
        In("rho", "ρ", ("akışkan yoğunluğu", "fluid density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("Q", "Q", ("debi", "flow rate"), "L/s", 40, 0.001, 1e6, 3, 1),
        In("D1", "D_1", ("giriş iç çapı", "inlet inner diameter"), "mm", 150, 1, 10000, 2, 5),
        In("D2", "D_2", ("çıkış iç çapı", "outlet inner diameter"), "mm", 100, 1, 10000, 2, 5),
        In("th", "θ", ("dirsek (saptırma) açısı", "bend (deflection) angle"), "°", 90, 0, 180, 1, 15),
        In("p1", "p_1", ("giriş basıncı (gösterge)", "inlet pressure (gauge)"), "kPa", 300, -100, 1e5, 2, 10,
           show=lambda v: round(v["known"]) == 1),
        In("p2", "p_2", ("çıkış basıncı (gösterge)", "outlet pressure (gauge)"), "kPa", 0, -100, 1e5, 2, 10,
           show=lambda v: round(v["known"]) == 2),
        In("dz", "Δz", ("çıkışın girişe göre yüksekliği", "outlet elevation above inlet"), "m", 0.3, -100, 100, 3, 0.1,
           show=lambda v: round(v["plane"]) == 2),
        In("K", "K", ("yerel kayıp katsayısı (90° dirsek ≈ 0,3)", "loss coefficient (90° bend ≈ 0.3)"), "", 0.3, 0, 50, 3,
           0.05),
        In("bm", "β", ("momentum akısı düzeltme katsayısı", "momentum flux correction factor"), "", 1.0, 1, 1.4, 3, 0.01),
        In("mw", "m_d", ("dirsek + içindeki akışkan kütlesi", "mass of bend + contained fluid"), "kg", 40, 0, 1e6, 2, 5),
    ],
    outputs=[
        Out("A1", "A_1", ("giriş kesiti", "inlet area"), "cm²", "π·D_1²/4"),
        Out("A2", "A_2", ("çıkış kesiti", "outlet area"), "cm²", "π·D_2²/4"),
        Out("m", "ṁ", ("kütle debisi (ṁ_1 = ṁ_2)", "mass flow (ṁ_1 = ṁ_2)"), "kg/s", "ρ·Q"),
        Out("V1", "V_1", ("giriş hızı", "inlet velocity"), "m/s", "Q / A_1"),
        Out("V2", "V_2", ("çıkış hızı", "outlet velocity"), "m/s", "Q / A_2"),
        Out("p1", "p_1", ("giriş basıncı (gösterge)", "inlet pressure (gauge)"), "kPa",
            "p_2 + ρ(V_2² − V_1²)/2 + ρg(Δz + h_L)"),
        Out("p2", "p_2", ("çıkış basıncı (gösterge)", "outlet pressure (gauge)"), "kPa"),
        Out("hL", "h_L", ("yük kaybı", "head loss"), "m", "K·V_2²/2g"),
        Out("Ploss", "P_k", ("kayıp gücü", "power loss"), "kW", "ρ·g·Q·h_L"),
        Out("M1", "βṁV_1", ("giren momentum akısı", "momentum flux in"), "N", "β·ṁ·V_1"),
        Out("M2", "βṁV_2", ("çıkan momentum akısı", "momentum flux out"), "N", "β·ṁ·V_2"),
        Out("F1", "p_1A_1", ("giriş basınç kuvveti", "inlet pressure force"), "N", "p_1·A_1"),
        Out("F2", "p_2A_2", ("çıkış basınç kuvveti", "outlet pressure force"), "N", "p_2·A_2"),
        Out("Fw", "W", ("ağırlık", "weight"), "N", "m_d·g"),
        Out("FRx", "F_Rx", ("ankraj kuvveti, x (giriş yönü)", "anchor force, x (inlet direction)"), "N",
            "βṁ(V_2·cos θ − V_1) − p_1A_1 + p_2A_2·cos θ"),
        Out("FRy", "F_Ry", ("ankraj kuvveti, y (saptırma yönü)", "anchor force, y (deflection side)"), "N",
            "βṁV_2·sin θ + p_2A_2·sin θ (+ W düşeyde)"),
        Out("FRz", "F_Rz", ("ankraj kuvveti, düşey (yatay düzlemde)", "anchor force, vertical (horizontal plane)"), "N",
            "W"),
        Out("FR", "F_R", ("bileşke ankraj kuvveti", "resultant anchor force"), "N", "√(F_Rx² + F_Ry² + F_Rz²)"),
        Out("ang", "α_R", ("bileşkenin düzlemdeki yönü", "in-plane direction of the resultant"), "°", "atan2(F_Ry, F_Rx)"),
    ],
    fn=_bend,
    refs=("Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 6, örnek 6-8 ve 6-9 (saptırma ve ters dirsek)",
          "White, Fluid Mechanics, bölüm 3.4", "DVGW GW 310 / AWWA M9: dirsek ankraj (beton blok) kuvvetleri"),
)


# ================================================================ 3. tank doldurma / boşaltma
ORIFICES = ((1, ("keskin kenarlı delik (C_d = 0,61)", "sharp-edged orifice (C_d = 0.61)")),
            (2, ("kısa boru ağzı (C_d = 0,82)", "short tube (C_d = 0.82)")),
            (3, ("yuvarlatılmış ağız (C_d = 0,97)", "rounded nozzle (C_d = 0.97)")),
            (4, ("ideal, Torricelli (C_d = 1)", "ideal, Torricelli (C_d = 1)")),
            (5, ("özel C_d", "custom C_d")))
CD_TYPE = {1: 0.61, 2: 0.82, 3: 0.97, 4: 1.0}


def tank_time(At, k, Qin, y0, y):
    """√h = y0'dan y'ye süre (s): dh/dt = (Q_g − k·√h)/A_t, k = C_d·A_o·√(2g)."""
    if Qin <= 0:
        return 2 * At * (y0 - y) / k
    return 2 * At * (-(y - y0) / k - Qin / k ** 2 * math.log((Qin - k * y) / (Qin - k * y0)))


def tank_curve(At, k, Qin, H0, t_end, n=120):
    """h(t) eğrisi (RK4): [(t s, h m)]."""
    f = lambda h: (Qin - k * math.sqrt(max(h, 0.0))) / At
    out, h, dt = [(0.0, H0)], H0, t_end / n
    for i in range(n):
        k1 = f(h)
        k2 = f(h + dt / 2 * k1)
        k3 = f(h + dt / 2 * k2)
        k4 = f(h + dt * k3)
        h = max(0.0, h + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4))
        out.append(((i + 1) * dt, h))
    return out


def _tank(v):
    Dt, Ht, H0, h2 = v["Dt"], v["Ht"], v["H0"], v["h2"]
    d, Qin, rho = v["d"] / 1000, v["Qin"] / 1000, v["rho"]
    if Dt <= 0 or Ht <= 0 or d <= 0 or rho <= 0:
        raise CalcError("Tank çapı, yüksekliği, delik çapı ve yoğunluk sıfırdan büyük olmalı",
                        "Tank diameter, height, orifice diameter and density must be positive")
    if d >= Dt:
        raise CalcError("Delik çapı tank çapından küçük olmalı", "Orifice must be smaller than the tank")
    if not (0 <= H0 <= Ht and 0 <= h2 <= Ht):
        raise CalcError("Başlangıç ve hedef seviye 0 ile tank yüksekliği arasında olmalı",
                        "Initial and target levels must lie between 0 and the tank height")
    kind = round(v["kind"])
    Cd = CD_TYPE.get(kind, v["Cd"])
    if not 0 < Cd <= 1:
        raise CalcError("Boşalma katsayısı 0 < C_d ≤ 1 olmalı", "Discharge coefficient must satisfy 0 < C_d ≤ 1")
    At, Ao = math.pi * Dt * Dt / 4, math.pi * d * d / 4
    k = Cd * Ao * math.sqrt(2 * G)
    Q0 = k * math.sqrt(H0)
    heq = (Qin / k) ** 2 if Qin > 0 else 0.0
    y0, y2, ye = math.sqrt(H0), math.sqrt(h2), math.sqrt(heq)
    reach = abs(h2 - H0) < 1e-12 or (min(H0, heq) < h2 < max(H0, heq)) or (Qin <= 0 and h2 < H0)
    if reach:
        t = tank_time(At, k, Qin, y0, y2) / 60 if abs(h2 - H0) > 1e-12 else 0.0
    else:
        t = (f"ulaşılmaz (denge seviyesi {heq:.3g} m)".replace(".", ","), f"not reached (equilibrium {heq:.3g} m)")
    tempty = 2 * At * y0 / k / 60
    # eğri: hedefe varış süresinin %25 fazlası (ulaşılmıyorsa dengeye yaklaşma süresi)
    if isinstance(t, float) and t > 0:
        t_end = 1.25 * t * 60
    elif Qin > 0 and abs(H0 - heq) > 1e-9:
        target = heq + 0.05 * (H0 - heq)
        t_end = 1.25 * tank_time(At, k, Qin, y0, math.sqrt(target))
    else:
        t_end = max(tempty * 60, 1.0)
    curve = tank_curve(At, k, Qin, H0, t_end)
    if Qin > 0 and ye > 0 and heq > Ht:
        over = tank_time(At, k, Qin, y0, math.sqrt(Ht)) / 60 if H0 < Ht else 0.0
    else:
        over = None
    return {"At": At, "Ao": Ao * 1e4, "Cd": Cd, "Vol0": At * H0, "Vt": At * Ht,
            "V0": math.sqrt(2 * G * H0), "Q0": Q0 * 1000, "min": rho * Qin, "mout": rho * Q0,
            "dmdt": rho * (Qin - Q0), "dhdt": (Qin - Q0) / At * 1000, "heq": heq, "t": t, "tempty": tempty,
            "curve": curve, "t_over": over}


TANK = Calc(
    id="tank_drain", module="cvol",
    name=("Tank doldurma ve boşaltma", "Tank filling and draining"),
    desc=("Dik silindirik açık tankta zamana bağlı kütle dengesi: d(ρ·A_t·h)/dt = ṁ_g − ṁ_ç. Çıkış dipteki delikten "
          "Torricelli hızıyla (V = C_v·√(2gh)), debi Q = C_d·A_o·√(2gh). Hedef seviyeye varış süresi kapalı çözümle, h(t) "
          "eğrisi sayısal; giriş debisi varsa denge seviyesi.",
          "Unsteady mass balance of an open vertical cylindrical tank: d(ρ·A_t·h)/dt = ṁ_in − ṁ_out. Outflow through a "
          "bottom orifice at Torricelli velocity, Q = C_d·A_o·√(2gh). Time to the target level in closed form, h(t) "
          "numerically; with an inflow, the equilibrium level."),
    inputs=[
        In("Dt", "D_t", ("tank iç çapı", "tank inner diameter"), "m", 1.2, 0.01, 1000, 3, 0.1),
        In("Ht", "H_t", ("tank yüksekliği", "tank height"), "m", 2.0, 0.01, 1000, 3, 0.1),
        In("H0", "h_0", ("başlangıç seviyesi", "initial level"), "m", 1.8, 0, 1000, 3, 0.1),
        In("h2", "h_2", ("hedef seviye", "target level"), "m", 0.3, 0, 1000, 3, 0.1),
        In("kind", "", ("çıkış ağzı", "outlet"), "", 1, choices=ORIFICES),
        In("Cd", "C_d", ("boşalma katsayısı", "discharge coefficient"), "", 0.61, 0.01, 1, 3, 0.01,
           show=lambda v: round(v["kind"]) == 5),
        In("d", "d", ("delik / ağız çapı", "orifice diameter"), "mm", 25, 0.1, 10000, 2, 1),
        In("Qin", "Q_g", ("giren debi", "inflow"), "L/s", 0, 0, 1e6, 3, 0.1),
        In("rho", "ρ", ("akışkan yoğunluğu", "fluid density"), "kg/m³", 998, 0.01, 30000, 1, 1),
    ],
    outputs=[
        Out("At", "A_t", ("tank kesiti", "tank cross-section"), "m²", "π·D_t²/4"),
        Out("Ao", "A_o", ("delik kesiti", "orifice area"), "cm²", "π·d²/4"),
        Out("Cd", "C_d", ("kullanılan boşalma katsayısı", "discharge coefficient used"), "", "C_c·C_v"),
        Out("Vol0", "V_0", ("başlangıçtaki hacim", "initial volume"), "m³", "A_t·h_0"),
        Out("Vt", "V_t", ("tank hacmi", "tank volume"), "m³", "A_t·H_t"),
        Out("V0", "V_j", ("başlangıçta jet hızı (ideal)", "initial jet velocity (ideal)"), "m/s", "√(2g·h_0)"),
        Out("Q0", "Q_ç", ("başlangıçta çıkış debisi", "initial outflow"), "L/s", "C_d·A_o·√(2g·h_0)"),
        Out("min", "ṁ_g", ("giren kütle debisi", "mass inflow"), "kg/s", "ρ·Q_g"),
        Out("mout", "ṁ_ç", ("başlangıçta çıkan kütle debisi", "initial mass outflow"), "kg/s", "ρ·Q_ç"),
        Out("dmdt", "dm/dt", ("başlangıçta kütle değişim hızı", "initial rate of mass change"), "kg/s", "ṁ_g − ṁ_ç"),
        Out("dhdt", "dh/dt", ("başlangıçta seviye değişim hızı", "initial rate of level change"), "mm/s",
            "(Q_g − Q_ç) / A_t"),
        Out("heq", "h_d", ("denge seviyesi", "equilibrium level"), "m", "(Q_g / C_d·A_o)² / 2g"),
        Out("t", "t", ("hedef seviyeye varış süresi", "time to the target level"), "dk",
            "Q_g = 0: (A_t / C_dA_o)·√(2/g)·(√h_0 − √h_2)"),
        Out("tempty", "t_b", ("tamamen boşalma süresi (girişsiz)", "time to empty (no inflow)"), "dk",
            "(A_t / C_dA_o)·√(2h_0 / g)"),
    ],
    fn=_tank,
    refs=("Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 5 (kütle korunumu, tankın boşalması)",
          "White, Fluid Mechanics, bölüm 3.2 ve 6.12 (delik akışı, boşalma katsayısı)"),
)


# ================================================================ 4. roket itkisi
def _rocket(v):
    md, ve, pe, pa = v["mdot"], v["ve"], v["pe"] * 1000, v["pa"] * 1000
    De, m0, mp = v["De"] / 1000, v["m0"], v["mp"]
    if md <= 0 or ve <= 0 or De <= 0 or m0 <= 0:
        raise CalcError("Debi, çıkış hızı, lüle çapı ve kütle sıfırdan büyük olmalı",
                        "Mass flow, exhaust velocity, nozzle diameter and mass must be positive")
    if not 0 < mp < m0:
        raise CalcError("İtici kütlesi 0 ile kalkış kütlesi arasında olmalı",
                        "Propellant mass must lie between 0 and the lift-off mass")
    if pe < 0 or pa < 0:
        raise CalcError("Basınçlar negatif olamaz", "Pressures cannot be negative")
    Ae = math.pi * De * De / 4
    Fm, Fp = md * ve, (pe - pa) * Ae
    F = Fm + Fp
    if F <= 0:
        raise CalcError("İtki sıfırdan büyük olmalı (aşırı genişleme: pₑ çok düşük)",
                        "Thrust must be positive (over-expansion: pₑ too low)")
    c = F / md
    tb = mp / md
    mf = m0 - mp
    MR = m0 / mf
    dv = c * math.log(MR)
    TW = F / (m0 * G)
    # düşey çıkış, sürüklemesiz, sabit g: kalkış ağırlık itkiye eşit olunca
    m_lo = min(m0, F / G)
    t_lo = (m0 - m_lo) / md
    if m_lo <= mf:
        vb = hb = hmax = 0.0
    else:
        t1 = tb - t_lo
        vb = c * math.log(m_lo / mf) - G * t1
        hb = c * (t1 - mf / md * math.log(m_lo / mf)) - 0.5 * G * t1 * t1
        hmax = hb + vb * vb / (2 * G)
    return {"Ae": Ae, "Fm": Fm / 1000, "Fp": Fp / 1000, "F": F / 1000, "c": c, "Isp": c / G, "tb": tb,
            "It": F * tb / 1000, "mf": mf, "MR": MR, "zeta": mp / m0, "dv": dv, "TW": TW,
            "dvg": vb, "hb": hb / 1000, "hmax": hmax / 1000, "pr": pe / pa if pa > 0 else 0.0}


ROCKET = Calc(
    id="rocket_thrust", module="cvol",
    name=("Roket itkisi ve Tsiolkovsky Δv", "Rocket thrust and Tsiolkovsky Δv"),
    desc=("Roketi saran kontrol hacminde momentum dengesi: momentum itkisi ṁ·vₑ ve basınç itkisi (pₑ − pₐ)·Aₑ, etkin "
          "çıkış hızı, özgül itki, yanma süresi, toplam impuls. Kütle oranından Tsiolkovsky ideal Δv; düşey çıkışta "
          "yerçekimi kaybıyla yanma sonu hızı, yanma sonu ve tepe irtifası (sürükleme yok, g sabit).",
          "Momentum balance on a control volume around the rocket: momentum thrust ṁ·vₑ and pressure thrust (pₑ − pₐ)·Aₑ, "
          "effective exhaust velocity, specific impulse, burn time, total impulse. Ideal Tsiolkovsky Δv from the mass "
          "ratio; for a vertical ascent the burnout velocity with gravity loss, burnout and apogee altitude (no drag, "
          "constant g)."),
    inputs=[
        In("mdot", "ṁ", ("itici kütle debisi", "propellant mass flow"), "kg/s", 50, 1e-6, 1e6, 3, 1),
        In("ve", "vₑ", ("lüle çıkış hızı", "nozzle exit velocity"), "m/s", 2600, 1, 20000, 1, 50),
        In("pe", "pₑ", ("lüle çıkış basıncı", "nozzle exit pressure"), "kPa", 80, 0, 1e5, 2, 5),
        In("pa", "pₐ", ("ortam basıncı (deniz seviyesi 101,325)", "ambient pressure (sea level 101.325)"), "kPa", 101.325,
           0, 1e4, 3, 5),
        In("De", "Dₑ", ("lüle çıkış çapı", "nozzle exit diameter"), "mm", 400, 1, 1e5, 1, 10),
        In("m0", "m_0", ("kalkış kütlesi", "lift-off mass"), "kg", 5000, 0.001, 1e8, 1, 100),
        In("mp", "m_p", ("itici kütlesi", "propellant mass"), "kg", 3500, 0.001, 1e8, 1, 100),
    ],
    outputs=[
        Out("Ae", "Aₑ", ("lüle çıkış kesiti", "nozzle exit area"), "m²", "π·Dₑ²/4"),
        Out("Fm", "F_m", ("momentum itkisi", "momentum thrust"), "kN", "ṁ·vₑ"),
        Out("Fp", "F_p", ("basınç itkisi", "pressure thrust"), "kN", "(pₑ − pₐ)·Aₑ"),
        Out("F", "F", ("toplam itki", "total thrust"), "kN", "ṁ·vₑ + (pₑ − pₐ)·Aₑ"),
        Out("pr", "pₑ/pₐ", ("genişleme oranı (çıkış / ortam)", "exit / ambient pressure ratio"), "", "pₑ / pₐ"),
        Out("c", "c", ("etkin çıkış hızı", "effective exhaust velocity"), "m/s", "F / ṁ"),
        Out("Isp", "I_sp", ("özgül itki", "specific impulse"), "s", "F / (ṁ·g_0)"),
        Out("tb", "t_y", ("yanma süresi", "burn time"), "s", "m_p / ṁ"),
        Out("It", "I_t", ("toplam impuls", "total impulse"), "kN·s", "F·t_y"),
        Out("mf", "m_f", ("yanma sonu kütlesi", "burnout mass"), "kg", "m_0 − m_p"),
        Out("MR", "MR", ("kütle oranı", "mass ratio"), "", "m_0 / m_f"),
        Out("zeta", "ζ", ("itici kütle oranı", "propellant mass fraction"), "", "m_p / m_0"),
        Out("dv", "Δv", ("ideal hız artışı (Tsiolkovsky)", "ideal velocity change (Tsiolkovsky)"), "m/s", "c·ln(m_0 / m_f)"),
        Out("TW", "F/W", ("kalkışta itki / ağırlık", "lift-off thrust-to-weight"), "", "F / (m_0·g_0)"),
        Out("dvg", "v_b", ("düşey çıkışta yanma sonu hızı", "vertical burnout velocity"), "m/s", "c·ln(m_0/m_f) − g_0·t_y"),
        Out("hb", "h_b", ("yanma sonu irtifası", "burnout altitude"), "km", "c·(t_y − m_f/ṁ·ln MR) − g_0·t_y²/2"),
        Out("hmax", "h_max", ("tepe irtifası (sürüklemesiz)", "apogee (no drag)"), "km", "h_b + v_b²/2g_0"),
    ],
    fn=_rocket,
    refs=("Sutton & Biblarz, Rocket Propulsion Elements, bölüm 2–4", "Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 6 "
          "(roket itkisi)", "Anderson, Introduction to Flight, bölüm 9"),
)


# ================================================================ 5. açık sistemde enerji dengesi
DEVICES = ((1, ("türbin", "turbine")), (2, ("kompresör / pompa", "compressor / pump")), (3, ("lüle", "nozzle")),
           (4, ("kısılma vanası", "throttling valve")), (5, ("karışma odası", "mixing chamber")))
FLUIDS = ((1, ("ideal gaz", "ideal gas")), (2, ("sıkıştırılamaz akışkan", "incompressible fluid")),
          (3, ("su / su buharı (IF97)", "water / steam (IF97)")))
T_REF = 273.15


class _Fluid:
    """h (kJ/kg), s (kJ/kg·K) ve ters bağıntılar; p kPa, T K."""

    def __init__(self, v):
        self.kind = round(v["fluid"])
        if self.kind == 1:
            self.cp, self.k = v["cp"], v["kk"]
            if self.cp <= 0 or self.k <= 1:
                raise CalcError("c_p > 0 ve k > 1 olmalı", "c_p > 0 and k > 1 required")
            self.R = self.cp * (self.k - 1) / self.k
        elif self.kind == 2:
            self.c, self.rho = v["c"], v["rho"]
            if self.c <= 0 or self.rho <= 0:
                raise CalcError("Özgül ısı ve yoğunluk sıfırdan büyük olmalı", "Specific heat and density must be positive")

    def check(self, p, T):
        if p <= 0 or T <= 0:
            raise CalcError("Mutlak basınç ve sıcaklık sıfırdan büyük olmalı",
                            "Absolute pressure and temperature must be positive")
        if self.kind == 3 and not (0.6113 < p <= 16500 and 273.16 <= T <= 1073.15):
            raise CalcError("IF97 aralığı: 0,61 kPa < p ≤ 16,5 MPa, 0,01 °C ≤ T ≤ 800 °C",
                            "IF97 range: 0.61 kPa < p ≤ 16.5 MPa, 0.01 °C ≤ T ≤ 800 °C")

    def hs(self, p, T):
        if self.kind == 1:
            return self.cp * (T - T_REF), self.cp * math.log(T / T_REF) - self.R * math.log(p / P_ATM)
        if self.kind == 2:
            return self.c * (T - T_REF) + (p - P_ATM) / self.rho, self.c * math.log(T / T_REF)
        pm = p / 1000
        h, s, _v = (ST.region1 if T < ST.tsat(pm) else ST.region2)(pm, T)
        return h, s

    def T_ph(self, p, h):
        """(T, x): x yalnız su / buharın ıslak bölgesinde sayı."""
        if self.kind == 1:
            return h / self.cp + T_REF, None
        if self.kind == 2:
            return (h - (p - P_ATM) / self.rho) / self.c + T_REF, None
        pm = p / 1000
        Ts, hf, hg, sf, sg, _, _ = ST.sat(pm)
        if h < hf:
            return _bisect(lambda T: ST.region1(pm, T)[0] - h, 273.16, Ts), -1
        if h <= hg:
            return Ts, (h - hf) / (hg - hf)
        return _bisect(lambda T: ST.region2(pm, T)[0] - h, Ts, 1073.15), 2

    def T_ps(self, p, s):
        if self.kind == 1:
            return T_REF * math.exp((s + self.R * math.log(p / P_ATM)) / self.cp)
        if self.kind == 2:
            return T_REF * math.exp(s / self.c)
        pm = p / 1000
        Ts, hf, hg, sf, sg, _, _ = ST.sat(pm)
        if s < sf:
            return _bisect(lambda T: ST.region1(pm, T)[1] - s, 273.16, Ts)
        if s <= sg:
            return Ts
        return _bisect(lambda T: ST.region2(pm, T)[1] - s, Ts, 1073.15)

    def h_ps(self, p, s):
        if self.kind == 3:
            pm = p / 1000
            Ts, hf, hg, sf, sg, _, _ = ST.sat(pm)
            if sf <= s <= sg:
                return hf + (s - sf) / (sg - sf) * (hg - hf)
        return self.hs(p, self.T_ps(p, s))[0]


def _bisect(f, lo, hi, n=80):
    flo = f(lo)
    if flo * f(hi) > 0:
        raise CalcError("Hal IF97 bölge 1–2 aralığı dışında", "State outside IF97 regions 1–2")
    for _ in range(n):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm < 0) == (flo < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def _phase(x, fl):
    if fl.kind == 1:
        return ("tek faz (ideal gaz)", "single phase (ideal gas)")
    if fl.kind == 2:
        return ("tek faz (sıvı)", "single phase (liquid)")
    if x == -1:
        return ("sıkıştırılmış sıvı", "compressed liquid")
    if x == 2:
        return ("kızgın buhar", "superheated vapour")
    return x


def _energy(v):
    dev = round(v["dev"])
    fl = _Fluid(v)
    m = v["m"]
    p1, T1, V1 = v["p1"], v["T1"] + T_REF, v["V1"]
    p2 = p1 if dev == 5 else v["p2"]
    T0 = v["T0"] + T_REF
    if m <= 0 or T0 <= 0:
        raise CalcError("Kütle debisi ve çevre sıcaklığı pozitif olmalı", "Mass flow and ambient temperature must be positive")
    fl.check(p1, T1)
    fl.check(p2, T1 if fl.kind != 3 else 300)
    if dev in (1, 3, 4) and p2 >= p1:
        raise CalcError("Türbin, lüle ve vanada çıkış basıncı girişten küçük olmalı",
                        "Outlet pressure must be below inlet for a turbine, nozzle or valve")
    if dev == 2 and p2 <= p1:
        raise CalcError("Kompresör / pompada çıkış basıncı girişten büyük olmalı",
                        "Outlet pressure must exceed inlet for a compressor / pump")
    eta = v["eta"]
    if dev in (1, 2, 3) and not 0 < eta <= 1:
        raise CalcError("İzantropik verim 0 < η ≤ 1 olmalı", "Isentropic efficiency must satisfy 0 < η ≤ 1")
    h1, s1 = fl.hs(p1, T1)
    Q, V2, dz, m2, h3, s3 = 0.0, V1, 0.0, 0.0, 0.0, 0.0
    T2s = None
    if dev in (1, 2, 3):
        h2s = fl.h_ps(p2, s1)
        T2s = fl.T_ps(p2, s1)
        if dev == 1:
            h2 = h1 - eta * (h1 - h2s)
        elif dev == 2:
            h2 = h1 + (h2s - h1) / eta
        else:
            h2 = h1 - eta * (h1 - h2s)
        if dev == 3:
            V2 = math.sqrt(V1 * V1 + 2000 * (h1 - h2))
        else:
            V2, dz, Q = v["V2"], v["dz"], v["Q"]
    elif dev == 4:
        h2 = h1
    else:
        m2, T3, Q = v["m2"], v["T3"] + T_REF, v["Q"]
        if m2 <= 0:
            raise CalcError("İkinci girişin debisi sıfırdan büyük olmalı", "Second inlet mass flow must be positive")
        fl.check(p1, T3)
        h3, s3 = fl.hs(p1, T3)
        h2 = (m * h1 + m2 * h3 + Q) / (m + m2)
    mo = m + m2
    T2, x = fl.T_ph(p2, h2)
    if T2 <= 0:
        raise CalcError("Çıkış sıcaklığı mutlak sıfırın altına düşüyor", "Outlet temperature falls below absolute zero")
    _h, s2 = fl.hs(p2, T2) if x is None or x in (-1, 2) else (None, None)
    if s2 is None:                                           # ıslak buhar
        Ts, hf, hg, sf, sg, _, _ = ST.sat(p2 / 1000)
        s2 = sf + x * (sg - sf)
    dH = mo * h2 - m * h1 - m2 * h3
    dKE = mo * V2 * V2 / 2000 - (m * V1 * V1 + m2 * V1 * V1) / 2000
    dPE = mo * G * dz / 1000
    W = Q - dH - dKE - dPE
    if abs(W) < 1e-9 * (abs(dH) + 1):
        W = 0.0
    Sgen = mo * s2 - m * s1 - m2 * s3 - Q / T0
    na = ("uygulanmaz (izantropik hal yok)", "not applicable (no isentropic state)")
    return {"h1": h1, "s1": s1, "h2": h2, "s2": s2, "T2": T2 - T_REF, "T2s": (T2s - T_REF) if T2s else na,
            "x2": _phase(x, fl), "V2": V2, "mo": mo, "dH": dH, "dKE": dKE, "dPE": dPE, "Q": Q, "W": W, "w": W / mo,
            "Sgen": Sgen, "Xd": T0 * Sgen, "dev": dev, "h3": h3}


ENERGY = Calc(
    id="cv_energy", module="cvol",
    name=("Açık sistemde enerji dengesi (sürekli akış)", "Steady-flow energy balance (open system)"),
    desc=("Sürekli akışlı açık sistem: Q̇ − Ẇ = Σṁ_ç(h + V²/2 + gz) − Σṁ_g(h + V²/2 + gz). Türbin ve kompresör / "
          "pompada izantropik verimle çıkış hali ve mil gücü; lülede çıkış hızı; kısılma vanasında h = sabit; karışma "
          "odasında iki girişin karışım sıcaklığı. İdeal gaz (sabit c_p), sıkıştırılamaz akışkan ya da IAPWS-IF97 su / "
          "buhar. Entropi üretimi ve tersinmezlik (ekserji yıkımı) çevre sıcaklığına göre.",
          "Steady-flow open system: Q̇ − Ẇ = Σṁ_out(h + V²/2 + gz) − Σṁ_in(h + V²/2 + gz). Turbine and compressor / "
          "pump with isentropic efficiency; nozzle exit velocity; throttling valve h = const; adiabatic mixing of two "
          "inlets. Ideal gas (constant c_p), incompressible fluid or IAPWS-IF97 water / steam. Entropy generation and "
          "exergy destruction referred to the ambient temperature."),
    inputs=[
        In("dev", "", ("cihaz", "device"), "", 1, choices=DEVICES),
        In("fluid", "", ("akışkan", "fluid"), "", 3, choices=FLUIDS),
        In("m", "ṁ_1", ("kütle debisi (1. giriş)", "mass flow (inlet 1)"), "kg/s", 10, 1e-6, 1e6, 3, 1),
        In("p1", "p_1", ("giriş basıncı (mutlak)", "inlet pressure (absolute)"), "kPa", 4000, 0.1, 1e6, 2, 100),
        In("T1", "T_1", ("giriş sıcaklığı", "inlet temperature"), "°C", 450, -270, 3000, 2, 10),
        In("V1", "V_1", ("giriş hızı", "inlet velocity"), "m/s", 30, 0, 3000, 2, 5),
        In("p2", "p_2", ("çıkış basıncı (mutlak)", "outlet pressure (absolute)"), "kPa", 20, 0.1, 1e6, 3, 10,
           show=lambda v: round(v["dev"]) != 5),
        In("eta", "η_s", ("izantropik verim", "isentropic efficiency"), "", 0.85, 0.01, 1, 3, 0.01,
           show=lambda v: round(v["dev"]) in (1, 2, 3)),
        In("V2", "V_2", ("çıkış hızı", "outlet velocity"), "m/s", 30, 0, 3000, 2, 5, show=lambda v: round(v["dev"]) in (1, 2)),
        In("dz", "Δz", ("çıkışın girişe göre yüksekliği", "outlet elevation above inlet"), "m", 0, -1e4, 1e4, 2, 1,
           show=lambda v: round(v["dev"]) in (1, 2)),
        In("Q", "Q̇", ("ısı geçişi (+ sisteme)", "heat transfer (+ into system)"), "kW", 0, -1e7, 1e7, 2, 10,
           show=lambda v: round(v["dev"]) in (1, 2, 5)),
        In("m2", "ṁ_2", ("2. giriş debisi", "inlet 2 mass flow"), "kg/s", 2, 1e-6, 1e6, 3, 0.5,
           show=lambda v: round(v["dev"]) == 5),
        In("T3", "T_3", ("2. giriş sıcaklığı", "inlet 2 temperature"), "°C", 20, -270, 3000, 2, 5,
           show=lambda v: round(v["dev"]) == 5),
        In("cp", "c_p", ("sabit basınçta özgül ısı (hava 1,005)", "specific heat at const. pressure (air 1.005)"),
           "kJ/(kg·K)", 1.005, 0.01, 100, 4, 0.01, show=lambda v: round(v["fluid"]) == 1),
        In("kk", "k", ("özgül ısılar oranı (hava 1,4)", "specific heat ratio (air 1.4)"), "", 1.4, 1.0001, 2, 3, 0.01,
           show=lambda v: round(v["fluid"]) == 1),
        In("c", "c", ("özgül ısı (su 4,18)", "specific heat (water 4.18)"), "kJ/(kg·K)", 4.18, 0.01, 100, 3, 0.01,
           show=lambda v: round(v["fluid"]) == 2),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 0.01, 30000, 1, 1, show=lambda v: round(v["fluid"]) == 2),
        In("T0", "T_0", ("çevre sıcaklığı", "ambient temperature"), "°C", 25, -100, 500, 1, 1),
    ],
    outputs=[
        Out("h1", "h_1", ("giriş entalpisi", "inlet enthalpy"), "kJ/kg", "ideal gaz: c_p·T (0 °C referans)"),
        Out("s1", "s_1", ("giriş entropisi", "inlet entropy"), "kJ/(kg·K)"),
        Out("h2", "h_2", ("çıkış entalpisi", "outlet enthalpy"), "kJ/kg", "türbin: h_1 − η_s(h_1 − h_2s)"),
        Out("s2", "s_2", ("çıkış entropisi", "outlet entropy"), "kJ/(kg·K)"),
        Out("T2", "T_2", ("çıkış sıcaklığı", "outlet temperature"), "°C"),
        Out("T2s", "T_2s", ("izantropik çıkış sıcaklığı", "isentropic outlet temperature"), "°C", "s_2s = s_1"),
        Out("x2", "x_2", ("çıkış kuruluk derecesi / fazı", "outlet quality / phase"), ""),
        Out("V2", "V_2", ("çıkış hızı", "outlet velocity"), "m/s", "lüle: √(V_1² + 2(h_1 − h_2))"),
        Out("mo", "ṁ_ç", ("çıkan kütle debisi", "mass flow out"), "kg/s", "Σṁ_g"),
        Out("dH", "ΔḢ", ("entalpi akısı değişimi", "enthalpy flow change"), "kW", "Σṁ_ç·h − Σṁ_g·h"),
        Out("dKE", "ΔĖ_k", ("kinetik enerji akısı değişimi", "kinetic energy flow change"), "kW", "ṁ(V_2² − V_1²)/2"),
        Out("dPE", "ΔĖ_p", ("potansiyel enerji akısı değişimi", "potential energy flow change"), "kW", "ṁ·g·Δz"),
        Out("Q", "Q̇", ("ısı geçişi", "heat transfer"), "kW"),
        Out("W", "Ẇ", ("mil gücü (+ üretilen, − harcanan)", "shaft power (+ produced, − consumed)"), "kW",
            "Q̇ − ΔḢ − ΔĖ_k − ΔĖ_p"),
        Out("w", "w", ("özgül iş", "specific work"), "kJ/kg", "Ẇ / ṁ_ç"),
        Out("Sgen", "Ṡ_üre", ("entropi üretimi", "entropy generation"), "kW/K", "Σṁ_ç·s − Σṁ_g·s − Q̇/T_0"),
        Out("Xd", "Ẋ_y", ("ekserji yıkımı (tersinmezlik)", "exergy destruction"), "kW", "T_0·Ṡ_üre"),
    ],
    fn=_energy,
    refs=("Çengel & Boles, Termodinamik, bölüm 5 (kontrol hacminde enerji) ve 7 (izantropik verim, entropi üretimi)",
          "IAPWS-IF97 (bölge 1, 2, 4)", "Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 5"),
)

CALCS = [JET, BEND, TANK, ROCKET, ENERGY]


# ================================================================ uygunluk denetimleri
def _jet_chk(v, r):
    n = Notes()
    if v["u"] > 0:
        ratio = v["u"] / r["uopt"]
        if 0.85 <= ratio <= 1.15:
            n.add(OK, "u / u_opt = {}: en iyi hıza yakın (verim %{})", "u / u_opt = {}: near the best speed ({} %)",
                  ratio, r["eta"])
        else:
            n.add(WARN, "u / u_opt = {}: en iyi hız {} m/s, o hızda güç {} kW",
                  "u / u_opt = {}: best speed {} m/s, power there {} kW", ratio, r["uopt"], r["Pmax"])
    if v["V"] > 150:
        n.add(WARN, "Jet hızı {} m/s yüksek: jet dağılır, kavitasyon / erozyon riski", "Jet velocity {} m/s high: jet breaks "
              "up, cavitation / erosion risk", v["V"])
    if round(v["shape"]) == 3 and v["bv"] > 170 and v["u"] > 0:
        n.add(WARN, "β = {}° > 170°: dönen su arkadaki kanada çarpar (Pelton'da 165° önerilir)",
              "β = {}° > 170°: returning water hits the next bucket (165° recommended for Pelton)", v["bv"])
    if not n:
        n.add(OK, "Bileşke kuvvet F = {} N, yönü jetle {}°", "Resultant force F = {} N at {}° to the jet", r["F"], r["phi"])
    return n


def _bend_chk(v, r):
    n = Notes()
    vmax = max(r["V1"], r["V2"])
    if vmax > 5:
        n.add(WARN, "Hız {} m/s > 5 m/s: su borusu için yüksek (su darbesi, erozyon, gürültü)",
              "Velocity {} m/s > 5 m/s: high for water piping (water hammer, erosion, noise)", vmax)
    else:
        n.add(OK, "En büyük hız {} m/s ≤ 5 m/s", "Maximum velocity {} m/s ≤ 5 m/s", vmax)
    pmin = min(r["p1"], r["p2"]) + P_ATM
    if pmin < 2.34 * 1.5:
        n.add(BAD, "En düşük mutlak basınç {} kPa: buharlaşma basıncına yakın, kavitasyon",
              "Lowest absolute pressure {} kPa: near vapour pressure, cavitation", pmin)
    n.add(OK, "Ankraj (beton blok) en az F_R = {} N için boyutlandırılmalı; deneme basıncında (1,5·p) yeniden hesaplayın",
          "Size the anchor (thrust block) for at least F_R = {} N; recheck at test pressure (1.5·p)", r["FR"])
    return n


def _tank_chk(v, r):
    n = Notes()
    if r["t_over"] is not None:
        n.add(BAD, "Denge seviyesi {} m > tank yüksekliği: tank {} dk sonra taşar",
              "Equilibrium level {} m > tank height: overflows after {} min", r["heq"], r["t_over"])
    if isinstance(r["t"], tuple):
        n.add(WARN, "Hedef seviyeye ulaşılmaz: seviye denge değerine ({} m) yaklaşır",
              "Target level not reached: level approaches equilibrium ({} m)", r["heq"])
    else:
        n.add(OK, "Hedef seviyeye {} dk'da ulaşılır", "Target level reached in {} min", r["t"])
    if v["d"] / 1000 / v["Dt"] > 0.2:
        n.add(WARN, "d / D_t = {} > 0,2: tank içinde yaklaşma hızı ihmal edilemez, Torricelli yaklaşımı zayıflar",
              "d / D_t = {} > 0.2: approach velocity not negligible, Torricelli less accurate", v["d"] / 1000 / v["Dt"])
    return n


def _rocket_chk(v, r):
    n = Notes()
    if r["TW"] < 1:
        n.add(BAD, "F/W = {} < 1: roket kalkışta yerden ayrılamaz", "F/W = {} < 1: rocket cannot lift off", r["TW"])
    elif r["TW"] < 1.3:
        n.add(WARN, "F/W = {}: kalkış yavaş, yerçekimi kaybı büyük (≥ 1,3 önerilir)",
              "F/W = {}: slow lift-off, large gravity loss (≥ 1.3 recommended)", r["TW"])
    else:
        n.add(OK, "F/W = {} ≥ 1,3", "F/W = {} ≥ 1.3", r["TW"])
    if v["pa"] > 0:
        if r["pr"] < 0.4:
            n.add(WARN, "pₑ/pₐ = {} < 0,4: aşırı genişleme, lülede akış ayrılması (Summerfield ölçütü)",
                  "pₑ/pₐ = {} < 0.4: over-expanded, flow separation in the nozzle (Summerfield criterion)", r["pr"])
        elif abs(r["pr"] - 1) < 0.05:
            n.add(OK, "pₑ ≈ pₐ: en iyi genişleme (basınç itkisi ≈ 0)", "pₑ ≈ pₐ: optimum expansion (pressure thrust ≈ 0)")
    if r["zeta"] > 0.92:
        n.add(WARN, "İtici kütle oranı {} > 0,92: tek kademede yapısal olarak zor, kademelendirme düşünün",
              "Propellant fraction {} > 0.92: hard for a single stage, consider staging", r["zeta"])
    return n


def _energy_chk(v, r):
    n = Notes()
    if r["Sgen"] < -1e-6:
        n.add(BAD, "Ṡ_üre = {} kW/K < 0: termodinamiğin ikinci yasasına aykırı, girdileri denetleyin",
              "Ṡ_gen = {} kW/K < 0: violates the second law, check the inputs", r["Sgen"])
    else:
        n.add(OK, "Ṡ_üre = {} kW/K ≥ 0", "Ṡ_gen = {} kW/K ≥ 0", r["Sgen"])
    x = r["x2"]
    if r["dev"] == 1 and isinstance(x, float):
        if x < 0.88:
            n.add(WARN, "Türbin çıkışında kuruluk x = {} < 0,88: kanat erozyonu (ara kızdırma ya da daha yüksek T_1)",
                  "Turbine exit quality x = {} < 0.88: blade erosion (reheat or higher T_1)", x)
        else:
            n.add(OK, "Türbin çıkışında kuruluk x = {} ≥ 0,88", "Turbine exit quality x = {} ≥ 0.88", x)
    if r["dev"] == 2 and round(v["fluid"]) == 3 and isinstance(x, float):
        n.add(BAD, "Pompaya ıslak buhar giriyor (x = {}): kavitasyon / sıvı darbesi", "Wet steam at the pump (x = {})", x)
    if r["dev"] == 3 and round(v["fluid"]) == 1:
        crit = (2 / (v["kk"] + 1)) ** (v["kk"] / (v["kk"] - 1))
        if v["p2"] / v["p1"] < crit:
            n.add(WARN, "p_2/p_1 = {} < kritik oran {}: çıkış sesüstü, yakınsak-ıraksak (de Laval) lüle gerekir",
                  "p_2/p_1 = {} < critical {}: supersonic exit, a converging-diverging nozzle is needed",
                  v["p2"] / v["p1"], crit)
    if r["dev"] in (1, 2) and abs(r["dKE"]) > 0.05 * abs(r["dH"]) and abs(r["dH"]) > 0:
        n.add(WARN, "Kinetik enerji değişimi entalpi değişiminin %{}'i: ihmal edilemez",
              "Kinetic energy change is {} % of the enthalpy change: not negligible", 100 * abs(r["dKE"] / r["dH"]))
    return n


CHECKS = {"jet_impact": _jet_chk, "pipe_bend": _bend_chk, "tank_drain": _tank_chk, "rocket_thrust": _rocket_chk,
          "cv_energy": _energy_chk}

MASS = ("Kütle dengesi", "Mass balance")
MOM = ("Momentum dengesi", "Momentum balance")
ENER = ("Enerji dengesi", "Energy balance")
GROUPS = {
    "jet_impact": {"in": [(("Jet ve hedef", "Jet and target"), None), (("Hedefin açısı", "Target angle"), "th")],
                   "out": [(MASS, None), (MOM, "mom_in"), (ENER, "Pjet")]},
    "pipe_bend": {"in": [(("Düzen", "Layout"), None), (("Akış ve geometri", "Flow and geometry"), "rho"),
                         (("Basınç ve kayıp", "Pressure and loss"), "p1"), (("Ağırlık", "Weight"), "mw")],
                  "out": [(MASS, None), (ENER, "p1"), (MOM, "M1"), (("Ankraj kuvveti", "Anchor force"), "FRx")]},
    "tank_drain": {"in": [(("Tank", "Tank"), None), (("Çıkış ve giriş", "Outlet and inlet"), "kind")],
                   "out": [(("Geometri", "Geometry"), None), (MASS, "V0"), (("Süre", "Time"), "heq")]},
    "rocket_thrust": {"in": [(("Lüle", "Nozzle"), None), (("Kütle", "Mass"), "m0")],
                      "out": [(MOM, None), (("İtki performansı", "Performance"), "c"), (("Kütle ve Δv", "Mass and Δv"),
                                                                                       "tb")]},
    "cv_energy": {"in": [(("Cihaz ve akışkan", "Device and fluid"), None), (("Giriş", "Inlet"), "m"),
                         (("Çıkış", "Outlet"), "p2"), (("Akışkan özellikleri", "Fluid properties"), "cp"),
                         (("Çevre", "Ambient"), "T0")],
                  "out": [(("Hal noktaları", "State points"), None), (MASS, "mo"), (ENER, "dH"),
                          (("İkinci yasa", "Second law"), "Sgen")]},
}


CASES = [
    Case("jet_impact", ("Sabit dik plaka: 10 kg/s, 20 m/s → 200 N", "Fixed normal plate: 10 kg/s, 20 m/s → 200 N"),
         {"rho": 1000, "d": 25.2313, "V": 20},
         {"m": 10.0, "Fx": 200.0, "P": 0.0},
         source="Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-7 (sabit plakaya çarpan su jeti, F_R = 200 N)"),
    Case("jet_impact", ("Kanat dizisi β = 165°, u = V/2 (elle)", "Vane series β = 165°, u = V/2 (hand)"),
         {"shape": 3, "series": 2, "rho": 1000, "d": 50, "V": 25, "u": 12.5, "bv": 165, "k": 1},
         {"m": 49.0874, "Fx": 1206.28, "Fy": 158.809, "P": 15.0785, "eta": 98.296},
         source="Elle: ṁ = 1000·π·0,05²/4·25 = 49,087 kg/s; F_x = ṁ·(V − u)·(1 − cos 165°) = 49,087·12,5·1,96593 = "
                "1206,3 N; F_y = ṁ·12,5·sin 165° = 158,8 N; P = F_x·u = 15,08 kW; η = P/(ṁV²/2) = %98,30"),
    Case("jet_impact", ("Eğik plaka θ = 30°, sabit (elle)", "Inclined plate θ = 30°, fixed (hand)"),
         {"shape": 2, "rho": 1000, "d": 50, "V": 25, "th": 30},
         {"m1": 45.7992, "m2": 3.28823, "Fx": 306.796, "F": 613.592},
         source="Elle (White, örnek 3.8 bağıntıları): F_n = ṁV·sin θ = 49,087·25·0,5 = 613,6 N; F_x = F_n·sin θ; "
                "ṁ_1 = ṁ(1 + cos θ)/2 = 45,80 kg/s"),
    Case("pipe_bend", ("Saptıran dirsek: 14 kg/s, 30° yukarı, atmosfere boşaltma", "Deflecting elbow: 14 kg/s, 30° up"),
         {"plane": 2, "known": 2, "rho": 1000, "Q": 14, "D1": 119.949, "D2": 29.8541, "th": 30, "p2": 0, "dz": 0.3,
          "K": 0, "bm": 1.03, "mw": 0},
         {"p1": 202.2, "FRx": -2053.0, "FRy": 144.2},
         source="Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-8: P_1,gösterge = 202,2 kPa, F_Rx = −2053 N, "
                "F_Rz = 144,2 N"),
    Case("pipe_bend", ("Ters dirsek 180°", "Reversing elbow 180°"),
         {"plane": 2, "known": 2, "rho": 1000, "Q": 14, "D1": 119.949, "D2": 29.8541, "th": 180, "p2": 0, "dz": 0.3,
          "K": 0, "bm": 1.03, "mw": 0},
         {"p1": 202.2, "FRx": -2591.0},
         source="Çengel & Cimbala, Akışkanlar Mekaniği, örnek 6-9: F_Rx = −2591 N"),
    Case("pipe_bend", ("Yatay 90° dirsek, eşit çap, K = 0 (elle)", "Horizontal 90° bend, equal bore, K = 0 (hand)"),
         {"Q": 40, "D1": 150, "D2": 150, "th": 90, "p1": 300, "K": 0, "bm": 1, "mw": 40, "rho": 1000},
         {"FRx": -5391.98, "FRy": 5391.98, "FRz": 392.266},
         source="Elle: A = 0,017 671 m², V = 2,2635 m/s, ṁ = 40 kg/s, p_2 = p_1; F_Rx = −(ṁV + p·A) = −(90,54 + "
                "5301,4) = −5392 N; F_Ry = ṁV + p·A = 5392 N; F_Rz = 40·9,80665 = 392,3 N"),
    Case("tank_drain", ("Silindirik tankın boşalması: 4 ft → 2 ft, 0,5 in jet", "Tank draining: 4 ft → 2 ft, 0.5 in jet"),
         {"Dt": 0.9144, "Ht": 1.2192, "H0": 1.2192, "h2": 0.6096, "d": 12.7, "kind": 4, "Qin": 0},
         {"t": 12.62},
         source="Çengel & Cimbala, Akışkanlar Mekaniği, bölüm 5 çözümlü örnek (silindirik su tankının boşalması): t = 757 s"),
    Case("tank_drain", ("Girişli tank: Q_g = 1 L/s, C_d = 0,61 (elle)", "Tank with inflow 1 L/s, C_d = 0.61 (hand)"),
         {"Qin": 1.0, "h2": 0.8},
         {"heq": 0.568656, "Q0": 1.77914, "t": 43.41},
         source="Elle: k = 0,61·π·0,025²/4·√(2·9,80665) = 1,3261·10⁻³; h_d = (0,001/k)² = 0,5687 m; Q_ç = k·√1,8 = "
                "1,779 L/s; 1,8 → 0,8 m süresi ayrı betikte Euler tümlevi (dt = 0,01 s): 43,41 dk"),
    Case("rocket_thrust", ("Tsiolkovsky: I_sp = 300 s, MR = 3", "Tsiolkovsky: I_sp = 300 s, MR = 3"),
         {"mdot": 10, "ve": 2941.995, "pe": 101.325, "pa": 101.325, "m0": 3000, "mp": 2000},
         {"Isp": 300.0, "dv": 3232.11, "F": 29.41995, "tb": 200.0},
         source="Elle: Δv = I_sp·g_0·ln MR = 300·9,80665·ln 3 = 3232,1 m/s (Sutton, denk. 4-6)"),
    Case("rocket_thrust", ("Basınç itkisi: pₑ = 80 kPa, Dₑ = 400 mm (elle)", "Pressure thrust (hand)"),
         {},
         {"Fm": 130.0, "Fp": -2.67978, "F": 127.320, "Isp": 259.661, "dvg": 2379.34, "hb": 62.248, "hmax": 350.89},
         source="Elle: F_m = 50·2600 = 130 kN; F_p = (80 − 101,325)·π·0,4²/4 = −2,680 kN; I_sp = 127 320/(50·9,80665) = "
                "259,7 s; v_b ve h_b ayrı betikte sayısal tümlevle (dt = 1 ms) doğrulandı: 2379 m/s, 62,25 km"),
    Case("cv_energy", ("Buhar türbini 4 MPa 450 °C → 20 kPa, η = 0,85", "Steam turbine 4 MPa 450 °C → 20 kPa, η = 0.85"),
         {"V1": 30, "V2": 30},
         {"h1": 3331.2, "h2": 2442.93, "W": 8882.7},
         source="Çengel & Boles tablo A-5 / A-6 ile elle: h_1 = 3331,2, s_1 = 6,9386; 20 kPa'da x_2s = 0,8631, "
                "h_2s = 2286,2; h_2 = 3331,2 − 0,85·1045,0 = 2442,95 kJ/kg; Ẇ = 10·888,25 = 8882,5 kW"),
    Case("cv_energy", ("Hava kompresörü 100 kPa 27 °C → 800 kPa, η = 0,8 (elle)", "Air compressor (hand)"),
         {"dev": 2, "fluid": 1, "m": 1, "p1": 100, "T1": 26.85, "V1": 0, "p2": 800, "eta": 0.8, "V2": 0},
         {"T2s": 270.284, "T2": 331.143, "W": -305.814},
         source="Elle (Çengel & Boles, bölüm 7): T_2s = 300·8^(0,4/1,4) = 543,43 K; T_2 = 300 + 243,43/0,8 = 604,29 K; "
                "Ẇ = −1,005·304,29 = −305,8 kW"),
]
