"""Makine dinamiği."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes


def _sdof(v):
    m, k, c = v["m"], v["k"], v["c"]
    if m <= 0 or k <= 0 or c < 0:
        raise CalcError("Kütle ve yay sabiti sıfırdan büyük, sönüm negatif olmamalı",
                        "Mass and stiffness must be positive, damping non-negative")
    wn = math.sqrt(k / m)
    ccr = 2 * math.sqrt(k * m)
    z = c / ccr
    if z < 1:
        kind = ("az sönümlü", "underdamped") if z > 0 else ("sönümsüz", "undamped")
        wd = wn * math.sqrt(1 - z * z)
    else:
        kind = ("kritik sönümlü", "critically damped") if math.isclose(z, 1, rel_tol=1e-9) else ("aşırı sönümlü", "overdamped")
        wd = float("nan")
    return {"wn": wn, "fn": wn / (2 * math.pi), "tn": 2 * math.pi / wn, "ccr": ccr, "zeta": z, "kind": kind, "wd": wd}


SDOF = Calc(
    id="sdof", module="dynamics",
    name=("Tek serbestlik dereceli titreşim", "Single-degree-of-freedom vibration"),
    desc=("Kütle–yay–sönümleyici sisteminin doğal frekansı, kritik sönüm ve sönüm oranı.",
          "Natural frequency, critical damping and damping ratio of a mass–spring–damper."),
    inputs=[
        In("m", "m", ("kütle", "mass"), "kg", 10, 1e-6, 1e9, 3, 1),
        In("k", "k", ("yay sabiti", "stiffness"), "N/m", 4000, 1e-6, 1e12, 1, 100),
        In("c", "c", ("sönüm katsayısı", "damping coefficient"), "N·s/m", 40, 0, 1e9, 2, 5),
    ],
    outputs=[
        Out("wn", "ωₙ", ("doğal açısal frekans", "natural angular frequency"), "rad/s", "√(k / m)"),
        Out("fn", "fₙ", ("doğal frekans", "natural frequency"), "Hz", "ωₙ / 2π"),
        Out("tn", "Tₙ", ("periyot", "period"), "s", "2π / ωₙ"),
        Out("ccr", "c_kr", ("kritik sönüm", "critical damping"), "N·s/m", "2·√(k·m)"),
        Out("zeta", "ζ", ("sönüm oranı", "damping ratio"), "", "c / c_kr"),
        Out("kind", "", ("sönüm durumu", "damping case"), "", "ζ < 1 az sönümlü"),
        Out("wd", "ω_d", ("sönümlü açısal frekans", "damped angular frequency"), "rad/s", "ωₙ·√(1 − ζ²)"),
    ],
    fn=_sdof,
)


# ================================================================ tahrik ve motor seçimi
G = 9.80665
APPS = ((1, ("yatay / eğimli konveyör", "horizontal / inclined conveyor")), (2, ("kaldırma (vinç)", "hoist")),
        (3, ("döner tabla", "rotary table")))
POLES = ((2, ("2 kutup (≈ 2900 1/dk)", "2-pole (≈ 2900 rpm)")), (4, ("4 kutup (≈ 1450 1/dk)", "4-pole (≈ 1450 rpm)")),
         (6, ("6 kutup (≈ 960 1/dk)", "6-pole (≈ 960 rpm)")), (8, ("8 kutup (≈ 720 1/dk)", "8-pole (≈ 720 rpm)")))
N_MOT = {2: 2900, 4: 1450, 6: 960, 8: 720}             # 50 Hz anma devri (yaklaşık)
J_SCALE = {2: 0.55, 4: 1.0, 6: 1.6, 8: 2.0}            # rotor ataleti, 4 kutba göre yaklaşık oran
# IEC 60072 standart güçleri (kW), 4 kutuplu gövde büyüklüğü, rotor ataleti J (kg·m², IE3 katalog ortalaması, yaklaşık)
MOTORS = [
    (0.18, "63M", 0.0004), (0.25, "71M", 0.0006), (0.37, "71M", 0.0008), (0.55, "80M", 0.0016), (0.75, "80M", 0.0021),
    (1.1, "90S", 0.0035), (1.5, "90L", 0.0046), (2.2, "100L", 0.0083), (3.0, "100L", 0.0105), (4.0, "112M", 0.0141),
    (5.5, "132S", 0.027), (7.5, "132M", 0.035), (11, "160M", 0.07), (15, "160L", 0.095), (18.5, "180M", 0.17),
    (22, "180L", 0.2), (30, "200L", 0.29), (37, "225S", 0.5), (45, "225M", 0.58), (55, "250M", 0.9), (75, "280S", 1.4),
    (90, "280M", 1.7), (110, "315S", 2.3), (132, "315M", 2.7), (160, "315L", 3.2), (200, "315L", 3.9),
]


def _app(v):
    return min((1, 2, 3), key=lambda k: abs(k - v["app"]))


def _poles(v):
    return min(N_MOT, key=lambda k: abs(k - v["poles"]))


def _drive(v):
    app, m = _app(v), v["m"]
    if m <= 0:
        raise CalcError("Kütle sıfırdan büyük olmalı", "Mass must be positive")
    for key, tr, en in (("etal", "Yük tarafı verimi", "Load-side efficiency"), ("etag", "Redüktör verimi", "Gearbox efficiency")):
        if not 0 < v[key] <= 1:
            raise CalcError(f"{tr} 0 ile 1 arasında olmalı", f"{en} must be between 0 and 1")
    if v["ta"] <= 0 or v["kM"] <= 0 or v["fB"] <= 0:
        raise CalcError("İvmelenme süresi, moment oranı ve işletme faktörü pozitif olmalı",
                        "Acceleration time, torque ratio and service factor must be positive")
    if app in (1, 2):
        if v["v"] <= 0 or v["D"] <= 0:
            raise CalcError("Hız ve tambur çapı sıfırdan büyük olmalı", "Speed and drum diameter must be positive")
        rr = v["D"] / 2000
        wL = v["v"] / rr
        if app == 1:
            a = math.radians(v["alpha"])
            F = m * G * (v["mu"] * math.cos(a) + math.sin(a))
        else:
            F = m * G
        if F <= 0:
            raise CalcError("Yük kuvveti pozitif olmalı (iniş yönündeki eğimde frenleme hesabı gerekir)",
                            "Load force must be positive (a downhill slope needs a braking calculation)")
        ML = F * rr
        JL = m * rr * rr
    else:
        if v["nt"] <= 0 or v["Dt"] <= 0 or v["db"] <= 0:
            raise CalcError("Tabla devri, tabla çapı ve yatak çapı sıfırdan büyük olmalı",
                            "Table speed, table diameter and bearing diameter must be positive")
        wL = v["nt"] * 2 * math.pi / 60
        ML = v["mu"] * m * G * v["db"] / 2000
        JL = m * (v["Dt"] / 1000) ** 2 / 8
        F = v["mu"] * m * G
    if ML <= 0:
        raise CalcError("Yük momenti pozitif olmalı (sürtünme katsayısını girin)", "Load torque must be positive (enter friction)")
    nL = wL * 60 / (2 * math.pi)
    p = _poles(v)
    nm = N_MOT[p]
    wm = nm * 2 * math.pi / 60
    i = nm / nL
    eta = v["etal"] * v["etag"]
    PL = ML * wL
    Pst = PL / eta
    Mst = Pst / wm
    Jred = JL / i ** 2
    am = wm / v["ta"]
    pick = None
    for P, frame, J4 in MOTORS:
        J = J4 * J_SCALE[p]
        MN = P * 1000 / wm
        Ma = (Jred / eta + J) * am
        if P * 1000 >= Pst and v["kM"] * MN >= Mst + Ma:
            pick = (P, frame, J, MN, Ma)
            break
    if pick is None:
        raise CalcError("Gereken güç 200 kW'ı aşıyor: standart alçak gerilim motor listesinin dışında",
                        "Required power exceeds 200 kW: outside the standard low-voltage motor list")
    P, frame, J, MN, Ma = pick
    Mreq = Mst + Ma
    Ps = f"{P:g}".replace(".", ",")
    mot = ((f"{Ps} kW · IEC {frame} · 4 kutup", f"{P:g} kW · IEC {frame} · 4-pole") if p == 4
           else (f"{Ps} kW · {p} kutup", f"{P:g} kW · {p}-pole"))
    M2 = ML / v["etal"]
    return {"F": F, "nL": nL, "ML": ML, "PL": PL / 1000, "i": i, "nm": nm, "Pst": Pst / 1000, "Mst": Mst, "Jred": Jred,
            "Ma": Ma, "Mreq": Mreq, "Preq": Mreq * wm / 1000, "mot": mot, "PN": P, "MN": MN, "Jm": J,
            "load": 100 * Pst / (P * 1000), "kreq": Mreq / MN, "lam": Jred / J, "M2": M2, "M2B": M2 * v["fB"]}


def _lin(v):
    return _app(v) in (1, 2)


DRIVE = Calc(
    id="drive_sizing", module="dynamics",
    name=("Tahrik ve motor seçimi", "Drive and motor sizing"),
    desc=("Konveyör, kaldırma ya da döner tabla tahriki için yük momenti ve gücü, redüktör oranı, motora indirgenmiş "
          "atalet, ivmelenme momenti, sürekli ve kalkış momenti; IEC standart güç listesinden (0,18 … 200 kW) hem "
          "sürekli gücü hem kalkış momentini karşılayan en küçük motorun seçimi, atalet oranı ve redüktör seçim momenti. "
          "Rotor atalet değerleri katalog ortalamasıdır; seçimi üretici kataloğundan doğrulayın.",
          "Load torque and power, gear ratio, load inertia referred to the motor, acceleration torque, continuous and "
          "starting torque for a conveyor, hoist or rotary table; selection of the smallest IEC standard motor "
          "(0.18 … 200 kW) meeting both continuous power and starting torque, inertia ratio and gearbox selection "
          "torque. Rotor inertias are catalogue averages; confirm against the manufacturer's data."),
    inputs=[
        In("app", "", ("uygulama", "application"), "", 1, choices=APPS),
        In("m", "m", ("hareket eden kütle", "moving mass"), "kg", 1000, 0.01, 1e7, 1, 50),
        In("v", "v", ("doğrusal hız", "linear speed"), "m/s", 0.5, 0.001, 50, 3, 0.05, show=_lin),
        In("alpha", "α", ("eğim açısı", "incline angle"), "°", 0, -45, 60, 1, 1, show=lambda v: _app(v) == 1),
        In("mu", "μ", ("sürtünme / yuvarlanma direnci katsayısı", "friction / rolling resistance coefficient"), "", 0.05,
           0, 1, 3, 0.01, show=lambda v: _app(v) in (1, 3)),
        In("D", "D", ("tambur / kasnak çapı", "drum / pulley diameter"), "mm", 250, 1, 1e4, 1, 10, show=_lin),
        In("nt", "n_t", ("tabla devri", "table speed"), "1/dk", 5, 0.01, 1000, 2, 1, show=lambda v: _app(v) == 3),
        In("Dt", "D_t", ("tabla çapı (dolu disk)", "table diameter (solid disc)"), "mm", 1500, 1, 2e4, 0, 50,
           show=lambda v: _app(v) == 3),
        In("db", "d_y", ("döner yatak ortalama çapı", "slewing bearing mean diameter"), "mm", 500, 1, 2e4, 0, 10,
           show=lambda v: _app(v) == 3),
        In("etal", "η_L", ("yük tarafı verimi (tambur, halat, zincir)", "load-side efficiency (drum, rope, chain)"), "",
           0.9, 0.05, 1, 3, 0.01),
        In("poles", "", ("motor kutup sayısı", "motor poles"), "", 4, choices=POLES),
        In("etag", "η_G", ("redüktör verimi", "gearbox efficiency"), "", 0.95, 0.05, 1, 3, 0.01),
        In("fB", "f_B", ("redüktör işletme faktörü", "gearbox service factor"), "", 1.4, 0.5, 5, 2, 0.1),
        In("ta", "t_a", ("ivmelenme süresi", "acceleration time"), "s", 1, 0.01, 600, 2, 0.1),
        In("kM", "M_H/M_N", ("izin verilen kalkış momenti oranı", "allowed starting torque ratio"), "", 1.5, 0.5, 4, 2, 0.1),
    ],
    outputs=[
        Out("F", "F", ("yük kuvveti", "load force"), "N", "m·g·(μ·cos α + sin α)  ya da  m·g"),
        Out("nL", "n_L", ("yük mili devri", "load shaft speed"), "1/dk", "60·v / (π·D)"),
        Out("ML", "M_L", ("yük mili momenti", "load shaft torque"), "N·m", "F·D / 2"),
        Out("PL", "P_L", ("yük gücü", "load power"), "kW", "M_L·ω_L"),
        Out("i", "i", ("gereken redüktör oranı", "required gear ratio"), "", "n_mot / n_L"),
        Out("nm", "n_mot", ("motor devri", "motor speed"), "1/dk"),
        Out("Pst", "P_st", ("gereken sürekli güç", "required continuous power"), "kW", "P_L / (η_L·η_G)"),
        Out("Mst", "M_st", ("motor milinde sürekli moment", "continuous torque at motor"), "N·m", "P_st / ω_mot"),
        Out("Jred", "J_L'", ("motora indirgenmiş yük ataleti", "load inertia referred to motor"), "kg·m²",
            "m·(D/2)² / i²  ya da  (m·D_t²/8) / i²"),
        Out("Ma", "M_a", ("ivmelenme momenti", "acceleration torque"), "N·m", "(J_L' / η + J_mot)·ω_mot / t_a"),
        Out("Mreq", "M_H", ("gereken kalkış momenti", "required starting torque"), "N·m", "M_st + M_a"),
        Out("Preq", "P_H", ("kalkışta tepe güç", "peak power at start"), "kW", "M_H·ω_mot"),
        Out("mot", "", ("seçilen motor", "selected motor"), "", "P_N ≥ P_st  ve  (M_H/M_N)·M_N ≥ M_H"),
        Out("PN", "P_N", ("motor anma gücü", "motor rated power"), "kW"),
        Out("MN", "M_N", ("motor anma momenti", "motor rated torque"), "N·m", "P_N / ω_mot"),
        Out("Jm", "J_mot", ("rotor ataleti (yaklaşık)", "rotor inertia (approx.)"), "kg·m²"),
        Out("load", "P_st/P_N", ("motor yük oranı", "motor load factor"), "%", "100·P_st / P_N"),
        Out("kreq", "M_H/M_N", ("kalkış momenti oranı", "starting torque ratio"), "", "M_H / M_N"),
        Out("lam", "λ_J", ("atalet oranı", "inertia ratio"), "", "J_L' / J_mot"),
        Out("M2", "M_2", ("redüktör çıkış momenti", "gearbox output torque"), "N·m", "M_L / η_L"),
        Out("M2B", "M_2B", ("redüktör seçim momenti", "gearbox selection torque"), "N·m", "M_2·f_B"),
    ],
    fn=_drive,
    refs=("SEW-Eurodrive: Drive Engineering – Practical Implementation, Project Planning of Drives",
          "IEC 60034-30-1 (verim sınıfları), IEC 60072-1 (gövde büyüklükleri ve standart güçler)",
          "Roloff/Matek Maschinenelemente: Antriebe, Anlauf und Massenträgheitsmoment"),
)


# ================================================================ titreşim yalıtımı
VMODES = ((1, ("takoz yay sabitinden", "from mount stiffness")), (2, ("statik çökmeden (katalog)", "from static deflection")))


def transmissibility(r, z):
    return math.sqrt((1 + (2 * z * r) ** 2) / ((1 - r * r) ** 2 + (2 * z * r) ** 2))


def _vib(v):
    m, n, N, z = v["m"], v["n"], round(v["N"]), v["zeta"]
    if m <= 0 or n <= 0 or N < 1:
        raise CalcError("Kütle, devir ve takoz sayısı sıfırdan büyük olmalı", "Mass, speed and number of mounts must be positive")
    if not 0 < z < 1:
        raise CalcError("Sönüm oranı 0 ile 1 arasında olmalı", "Damping ratio must be between 0 and 1")
    if not 0 < v["etat"] < 100:
        raise CalcError("Hedef yalıtım verimi %0 … %100 arasında olmalı", "Target isolation must be between 0 and 100 %")
    Wm = m * G / N
    if round(v["mode"]) == 1:
        if v["k"] <= 0:
            raise CalcError("Yay sabiti sıfırdan büyük olmalı", "Stiffness must be positive")
        k = v["k"]
        d = Wm / k
    else:
        if v["dst"] <= 0:
            raise CalcError("Statik çökme sıfırdan büyük olmalı", "Static deflection must be positive")
        d = v["dst"]
        k = Wm / d
    wn = math.sqrt(N * k * 1000 / m)
    fn = wn / (2 * math.pi)
    f = n / 60
    r = f / fn
    TR = transmissibility(r, z)
    TRt = 1 - v["etat"] / 100
    lo, hi = math.sqrt(2) * 1.000001, 1e4                    # r > √2'de T azalır: ikiye bölme
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if transmissibility(mid, z) > TRt:
            lo = mid
        else:
            hi = mid
    rreq = hi
    if transmissibility(rreq, z) > TRt * 1.001:
        raise CalcError("Bu sönümle hedef yalıtım verimine ulaşılamıyor", "Target isolation cannot be reached with this damping")
    fnr = f / rreq
    dreq = G / (2 * math.pi * fnr) ** 2 * 1000
    if r < 0.9:
        zone = ("yay bölgesi (r < 1): yalıtım yok", "stiffness region (r < 1): no isolation")
    elif r < math.sqrt(2):
        zone = ("rezonans bölgesi: titreşim büyür", "resonance region: vibration amplified")
    else:
        zone = ("yalıtım bölgesi (r > √2)", "isolation region (r > √2)")
    return {"Wm": Wm, "kk": k, "dd": d, "fn": fn, "f": f, "r": r, "zone": zone, "TR": TR, "eta": 100 * (1 - TR),
            "FT": TR * v["F0"], "Qres": transmissibility(1.0, z), "rreq": rreq, "fnreq": fnr, "dreq": dreq,
            "kreq": Wm / dreq}


VIB = Calc(
    id="vib_isolation", module="dynamics",
    name=("Titreşim yalıtımı (takoz seçimi)", "Vibration isolation (mount selection)"),
    desc=("Takozlar üstündeki makinenin (tek serbestlik dereceli, düşey) doğal frekansı, uyarı frekansına oranı, kuvvet "
          "iletkenliği ve yalıtım verimi; zemine iletilen kuvvet, rezonanstan geçişte büyütme ve hedef verim için "
          "gereken statik çökme ile takoz yay sabiti.",
          "Natural frequency, frequency ratio, force transmissibility and isolation efficiency of a machine on mounts "
          "(single degree of freedom, vertical); force transmitted to the floor, amplification when passing resonance "
          "and the static deflection and mount stiffness needed for a target efficiency."),
    inputs=[
        In("m", "m", ("makine + taban kütlesi", "machine + base mass"), "kg", 800, 0.01, 1e7, 1, 50),
        In("n", "n", ("uyarı devri (işletme devri)", "excitation speed (running speed)"), "1/dk", 1480, 1, 1e6, 0, 10),
        In("F0", "F₀", ("uyarı kuvveti genliği (dengesizlik)", "excitation force amplitude (unbalance)"), "N", 1000, 0, 1e9,
           1, 50),
        In("N", "N", ("takoz sayısı", "number of mounts"), "", 4, 1, 100, 0, 1),
        In("mode", "", ("takoz verisi", "mount data"), "", 1, choices=VMODES),
        In("k", "k", ("takoz başına yay sabiti", "stiffness per mount"), "N/mm", 250, 0.001, 1e8, 2, 10,
           show=lambda v: round(v["mode"]) == 1),
        In("dst", "δ_st", ("statik çökme", "static deflection"), "mm", 5, 0.001, 1000, 3, 0.5,
           show=lambda v: round(v["mode"]) == 2),
        In("zeta", "ζ", ("sönüm oranı", "damping ratio"), "", 0.05, 0.001, 0.99, 3, 0.01),
        In("etat", "η_hedef", ("hedef yalıtım verimi", "target isolation efficiency"), "%", 90, 1, 99.9, 1, 1),
    ],
    outputs=[
        Out("Wm", "W₁", ("takoz başına yük", "load per mount"), "N", "m·g / N"),
        Out("kk", "k", ("takoz yay sabiti", "mount stiffness"), "N/mm", "W₁ / δ_st"),
        Out("dd", "δ_st", ("statik çökme", "static deflection"), "mm", "W₁ / k"),
        Out("fn", "f_n", ("doğal frekans", "natural frequency"), "Hz", "(1 / 2π)·√(N·k / m) = (1 / 2π)·√(g / δ_st)"),
        Out("f", "f", ("uyarı frekansı", "excitation frequency"), "Hz", "n / 60"),
        Out("r", "r", ("frekans oranı", "frequency ratio"), "", "f / f_n"),
        Out("zone", "", ("çalışma bölgesi", "operating region"), "", "r > √2: yalıtım"),
        Out("TR", "T", ("kuvvet iletkenliği", "transmissibility"), "", "√((1 + (2ζr)²) / ((1 − r²)² + (2ζr)²))"),
        Out("eta", "η_y", ("yalıtım verimi", "isolation efficiency"), "%", "100·(1 − T)"),
        Out("FT", "F_T", ("zemine iletilen kuvvet", "force transmitted to floor"), "N", "T·F₀"),
        Out("Qres", "T_r", ("rezonansta iletkenlik", "transmissibility at resonance"), "", "√(1 + 4ζ²) / (2ζ)"),
        Out("rreq", "r_gerek", ("hedef için frekans oranı", "frequency ratio for target"), "", "T(r) = 1 − η_hedef"),
        Out("fnreq", "f_gerek", ("hedef için en yüksek doğal frekans", "max natural frequency for target"), "Hz",
            "f / r_gerek"),
        Out("dreq", "δ_gerek", ("hedef için en küçük statik çökme", "min static deflection for target"), "mm",
            "g / (2π·f_gerek)²"),
        Out("kreq", "k_gerek", ("hedef için en büyük takoz yay sabiti", "max mount stiffness for target"), "N/mm",
            "W₁ / δ_gerek"),
    ],
    fn=_vib,
    refs=("Rao, S. S.: Mechanical Vibrations, kuvvet iletkenliği ve titreşim yalıtımı",
          "Thomson, W. T.: Theory of Vibration with Applications", "VDI 2062 Blatt 2: Schwingungsisolierung"),
)


# ================================================================ denetimler
def _chk_drive(v, r):
    n = Notes()
    n.add(OK, "Seçilen motor: P_st = {} kW ≤ P_N = {} kW, M_H/M_N = {} ≤ {}",
          "Selected motor: P_st = {} kW ≤ P_N = {} kW, M_H/M_N = {} ≤ {}", r["Pst"], r["PN"], r["kreq"], v["kM"])
    if r["load"] < 50:
        n.add(WARN, "Motor yükü %{}: sürekli güce göre büyük (kalkış momenti belirleyici), verim ve güç katsayısı düşer",
              "Motor load {} %: oversized for continuous power (start-up governs), lower efficiency and power factor",
              r["load"])
    if r["lam"] > 30:
        n.add(BAD, "Atalet oranı λ_J = {} > 30: kalkış uzun ve sarsıntılı; ivmelenme süresini ya da redüktör oranını artırın",
              "Inertia ratio λ_J = {} > 30: long, jerky start; increase acceleration time or gear ratio", r["lam"])
    elif r["lam"] > 10:
        n.add(WARN, "Atalet oranı λ_J = {} > 10: frekans çevirici ile yumuşak kalkış önerilir (servo için ≤ 5)",
              "Inertia ratio λ_J = {} > 10: VFD soft start recommended (servo ≤ 5)", r["lam"])
    else:
        n.add(OK, "Atalet oranı λ_J = {} ≤ 10", "Inertia ratio λ_J = {} ≤ 10", r["lam"])
    if r["i"] > 300:
        n.add(WARN, "Redüktör oranı i = {} > 300: ara kademe (kayış / zincir) ya da daha çok kutuplu motor gerekir",
              "Gear ratio i = {} > 300: add an intermediate stage or use a motor with more poles", r["i"])
    elif r["i"] < 1:
        n.add(WARN, "Redüktör oranı i = {} < 1: hız artırıcı gerekir, daha çok kutuplu motor seçin",
              "Gear ratio i = {} < 1: step-up needed, use more poles", r["i"])
    if _app(v) == 2:
        n.add(WARN, "Kaldırmada tutma freni (≥ 1,5·M_st) ve FEM 1.001 / ISO 4301 işletme grubu ayrıca seçilmeli",
              "Hoists need a holding brake (≥ 1.5·M_st) and an FEM 1.001 / ISO 4301 duty group")
    return n


def _chk_vib(v, r):
    n = Notes()
    if r["r"] < math.sqrt(2):
        n.add(BAD, "r = {} < √2: takozlar titreşimi azaltmıyor, büyütüyor (T = {}); daha yumuşak takoz seçin",
              "r = {} < √2: mounts amplify vibration (T = {}); choose softer mounts", r["r"], r["TR"])
    elif r["r"] < 2.5:
        n.add(WARN, "r = {}: yalıtım bölgesinde ama zayıf (önerilen r ≥ 3)", "r = {}: isolating but weak (r ≥ 3 recommended)",
              r["r"])
    else:
        n.add(OK, "r = {} ≥ 2,5: yalıtım bölgesi", "r = {} ≥ 2.5: isolation region", r["r"])
    if r["r"] >= math.sqrt(2):
        if r["eta"] >= v["etat"]:
            n.add(OK, "Yalıtım verimi %{} ≥ hedef %{}", "Isolation {} % ≥ target {} %", r["eta"], v["etat"])
        else:
            n.add(WARN, "Yalıtım verimi %{} < hedef %{}: statik çökme en az {} mm olmalı",
                  "Isolation {} % < target {} %: static deflection must be at least {} mm", r["eta"], v["etat"], r["dreq"])
    if r["Qres"] > 10:
        n.add(WARN, "Kalkış / duruşta rezonanstan geçerken iletkenlik ≈ {}: hızlı geçin, sönümleyici ya da sınırlayıcı ekleyin",
              "Passing resonance at start / stop, transmissibility ≈ {}: pass quickly or add damping / snubbers", r["Qres"])
    if r["dd"] > 25:
        n.add(WARN, "Statik çökme {} mm büyük: çelik yay + yanal tutucu ya da atalet bloğu kullanın",
              "Static deflection {} mm large: use steel springs with lateral restraint or an inertia base", r["dd"])
    return n


CALCS = [SDOF, DRIVE, VIB]
CHECKS = {"drive_sizing": _chk_drive, "vib_isolation": _chk_vib}
GROUPS = {
    "drive_sizing": {"in": [(("Yük", "Load"), None), (("Motor ve redüktör", "Motor and gearbox"), "poles"),
                            (("Kalkış", "Start-up"), "ta")],
                     "out": [(("Yük tarafı", "Load side"), None), (("Motor milinde", "At the motor shaft"), "i"),
                             (("Kalkış", "Start-up"), "Jred"), (("Seçilen motor", "Selected motor"), "mot"),
                             (("Redüktör", "Gearbox"), "M2")]},
    "vib_isolation": {"in": [(("Makine", "Machine"), None), (("Takozlar", "Mounts"), "N"), (("Hedef", "Target"), "etat")],
                      "out": [(("Takoz ve doğal frekans", "Mount and natural frequency"), None),
                              (("İletkenlik", "Transmissibility"), "f"), (("Hedef için takoz", "Mount for target"), "rreq")]},
}


CASES = [
    Case("drive_sizing", ("Konveyör: 1 t, 0,5 m/s, μ 0,05, Ø250 tambur (elle)", "Conveyor: 1 t, 0.5 m/s, μ 0.05, 250 mm drum (hand)"),
         {}, {"F": 490.33, "nL": 38.197, "i": 37.961, "Pst": 0.28674, "Mst": 1.8884, "Jred": 0.010843, "PN": 0.55},
         source="Elle: F = 1000·9,807·0,05 = 490,3 N; P_st = 490,3·0,5/(0,9·0,95) = 286,7 W; n_L = 0,5·60/(π·0,25) = "
                "38,20; i = 1450/38,20 = 37,96; J' = 1000·0,125²/37,96² = 0,010 84; 0,37 kW: 1,5·M_N = 3,66 < M_H = 3,94 "
                "N·m → 0,55 kW"),
    Case("drive_sizing", ("Vinç: 1 t, 0,2 m/s, Ø300 tambur (elle)", "Hoist: 1 t, 0.2 m/s, 300 mm drum (hand)"),
         {"app": 2, "v": 0.2, "D": 300},
         {"Pst": 2.29395, "i": 113.883, "Mst": 15.107, "PN": 3.0},
         source="Elle: P = m·g·v / (η_L·η_G) = 9807·0,2/0,855 = 2294 W → standart 3 kW (IEC 100L)"),
    Case("drive_sizing", ("Döner tabla: 500 kg, Ø1500, 5 1/dk (elle)", "Rotary table: 500 kg, 1500 mm, 5 rpm (hand)"),
         {"app": 3, "m": 500, "ta": 2},
         {"ML": 61.292, "Pst": 0.037535, "Jred": 0.0016721, "i": 290, "PN": 0.18},
         source="Elle: J = 500·1,5²/8 = 140,6 kg·m²; M_L = 0,05·500·9,807·0,25 = 61,29 N·m; i = 1450/5 = 290; "
                "J' = 140,6/290² = 0,001 672 kg·m²"),
    Case("vib_isolation", ("δ_st = 10 mm, r = 3, sönümsüz: T = 1/8", "δ_st = 10 mm, r = 3, undamped: T = 1/8"),
         {"mode": 2, "dst": 10, "n": 897.125, "zeta": 0.001},
         {"fn": 4.9840, "r": 3.0, "TR": 0.125, "eta": 87.5},
         source="Rao, Mechanical Vibrations: T = 1/(r² − 1) (sönümsüz) → r = 3 için 1/8; f_n = √(g/δ)/2π = 4,984 Hz"),
    Case("vib_isolation", ("1 t, 4 takoz × 400 N/mm, 1500 1/dk, ζ = 0,1 (elle)", "1 t, 4 × 400 N/mm, 1500 rpm, ζ = 0.1 (hand)"),
         {"m": 1000, "N": 4, "k": 400, "n": 1500, "zeta": 0.1},
         {"fn": 6.3662, "r": 3.92699, "TR": 0.088042, "dd": 6.1292},
         source="Elle: ω_n = √(1,6·10⁶/1000) = 40 rad/s; r = 25/6,366 = 3,927; T = √(1 + 0,7854²)/√((1 − 15,42)² + "
                "0,7854²) = 0,0880"),
    Case("vib_isolation", ("%90 yalıtım, 1500 1/dk: gereken δ_st", "90 % isolation at 1500 rpm: required δ_st"),
         {"n": 1500, "zeta": 0.001, "etat": 90},
         {"rreq": 3.3166, "fnreq": 7.5378, "dreq": 4.3719},
         source="Sönümsüz: r = √(1 + 1/0,1) = √11; f_n = 25/√11 = 7,538 Hz; δ = g/(2π·f_n)² = 4,372 mm (elle)"),
]
