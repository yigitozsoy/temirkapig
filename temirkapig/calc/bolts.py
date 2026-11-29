"""Cıvata bağlantıları (Akkurt, Makina Elemanları I ekolü: öngerilme, kuvvet-uzama diyagramı, rijitlikler).

Gösterim: F_ön öngerilme, F_i bir cıvataya düşen işletme kuvveti, F_k kalan sıkma kuvveti, c_c / c_p cıvata ve
sıkıştırılan parça rijitliği, Φ = c_c / (c_c + c_p) kuvvet oranı. Metrik ISO kaba diş (ISO 261 / 724),
kalite sınıfı ISO 898-1 (8.8 → R_m = 800, R_e = 0,8·800 MPa)."""
import math

from .base import Calc, CalcError, In, Out

# d: (P, d2, d3, A_s, s anahtar ağzı, k baş yüksekliği, m somun yüksekliği, pul dış çapı, pul kalınlığı, d_h delik)
THREADS = {
    6: (1.0, 5.350, 4.773, 20.1, 10, 4.0, 5.2, 12, 1.6, 6.6),
    8: (1.25, 7.188, 6.466, 36.6, 13, 5.3, 6.8, 16, 1.6, 9.0),
    10: (1.5, 9.026, 8.160, 58.0, 16, 6.4, 8.4, 20, 2.0, 11.0),
    12: (1.75, 10.863, 9.853, 84.3, 18, 7.5, 10.8, 24, 2.5, 13.5),
    14: (2.0, 12.701, 11.546, 115.0, 21, 8.8, 12.8, 28, 2.5, 15.5),
    16: (2.0, 14.701, 13.546, 157.0, 24, 10.0, 14.8, 30, 3.0, 17.5),
    20: (2.5, 18.376, 16.933, 245.0, 30, 12.5, 18.0, 37, 3.0, 22.0),
    24: (3.0, 22.051, 20.319, 353.0, 36, 15.0, 21.5, 44, 4.0, 26.0),
    30: (3.5, 27.727, 25.706, 561.0, 46, 18.7, 25.6, 56, 4.0, 33.0),
    36: (4.0, 33.402, 31.093, 817.0, 55, 22.5, 31.0, 66, 5.0, 39.0),
}
SIZES = tuple((float(d), f"M{d}") for d in THREADS)
CLASSES = tuple((c, f"{c:.1f}") for c in (4.6, 5.6, 6.8, 8.8, 10.9, 12.9))
E_STEEL = 210.0          # GPa, cıvata


class Thread:
    """Seçilen metrik dişin ölçüleri (mm)."""

    def __init__(self, d):
        d = int(round(d))
        if d not in THREADS:
            d = min(THREADS, key=lambda x: abs(x - d))
        self.d = d
        (self.P, self.d2, self.d3, self.As, self.s, self.k, self.m, self.dwo, self.hw, self.dh) = THREADS[d]
        self.ds = (self.d2 + self.d3) / 2                       # gerilme kesiti çapı
        self.Ad = math.pi * d * d / 4
        self.A3 = math.pi * self.d3 ** 2 / 4
        self.Dkm = (self.s + self.dh) / 2                       # baş altı ortalama sürtünme çapı


def strength(cls):
    """Kalite sınıfı → (R_m, R_e) MPa. 8.8 → 800, 640."""
    rm = round(math.floor(cls + 1e-9) * 100)
    return rm, rm * round((cls - math.floor(cls + 1e-9)) * 10) / 10


def thread_torque(T, F, mu_g):
    """Diş sürtünme momenti (N·mm), helis açısı φ, eşdeğer sürtünme açısı ρ' (radyan)."""
    phi = math.atan(T.P / (math.pi * T.d2))
    rho = math.atan(mu_g / math.cos(math.radians(30)))
    return F * T.d2 / 2 * math.tan(phi + rho), phi, rho


def tightening(T, F, mu_g, mu_k):
    """F (N) öngerilme için sıkma momenti bileşenleri (N·mm): diş, baş altı, toplam; τ (MPa)."""
    mg, phi, rho = thread_torque(T, F, mu_g)
    mk = F * mu_k * T.Dkm / 2
    tau = mg / (math.pi * T.ds ** 3 / 16)
    return mg, mk, mg + mk, tau, phi, rho


def stiffness(T, lk, ep):
    """Cıvata ve parça rijitliği (N/mm). Cıvata: kavrama boyunca gövde, başta / somunda 0,4d, dişte 0,5d.
    Parça: Akkurt eşdeğer silindiri D_eş = s + l_k / 10 (deliksiz kesitten delik düşülür)."""
    e = E_STEEL * 1000
    dl = (0.4 * T.d + lk) / (e * T.Ad) + (0.5 * T.d + 0.4 * T.d) / (e * T.A3)
    cc = 1 / dl
    deq = T.s + lk / 10
    ap = math.pi / 4 * (deq ** 2 - T.dh ** 2)
    cp = ep * 1000 * ap / lk
    return cc, cp, deq


def fatigue_limit(T):
    """Diş açıldıktan sonra ısıl işlem görmüş (haddelenmiş) cıvata genlik dayanımı, MPa (VDI 2230 yaklaşımı)."""
    return 0.85 * (150 / T.d + 45)


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


# ------------------------------------------------------------------ öngerilmeli flanş
def _flange(v):
    T = Thread(v["d"])
    rm, re = strength(v["cls"])
    n = max(1, round(v["n"]))
    _req(v["p"] > 0 and v["Dc"] > 0 and v["lk"] > 0 and v["Ep"] > 0, "Basınç, çaplar ve boylar sıfırdan büyük olmalı",
         "Pressure, diameters and lengths must be positive")
    _req(v["Db"] > v["Dc"] + T.dh, "Cıvata dairesi sızdırmazlık çapının dışında olmalı (D_b > D_c + d_h)",
         "Bolt circle must lie outside the seal diameter (D_b > D_c + d_h)")
    F = v["p"] * 0.1 * math.pi * v["Dc"] ** 2 / 4                 # bar → N/mm²
    Fi = F / n
    cc, cp, _ = stiffness(T, v["lk"], v["Ep"])
    phi = cc / (cc + cp)
    Fk = v["kr"] * Fi
    Fon = Fk + (1 - phi) * Fi
    Fmax = Fon + phi * Fi
    mg, mk, ma, tau, _, _ = tightening(T, Fon, v["mu"], v["mu"])
    sig = Fmax / T.As
    sigv = math.sqrt(sig ** 2 + 3 * tau ** 2)
    sa = phi * Fi / (2 * T.As)
    return {
        "F": F / 1000, "Fi": Fi / 1000, "cc": cc / 1000, "cp": cp / 1000, "Phi": phi,
        "Fk": Fk / 1000, "Fon": Fon / 1000, "Fmax": Fmax / 1000,
        "sig": sig, "tau": tau, "sigv": sigv, "S": re / sigv,
        "sa": sa, "SD": fatigue_limit(T) / sa if sa > 0 else float("inf"),
        "MA": ma / 1000, "t": math.pi * v["Db"] / n,
    }


FLANGE = Calc(
    id="bolt_flange", module="bolts",
    name=("Öngerilmeli flanş cıvataları", "Preloaded flange bolts"),
    desc=("İç basınçla yüklü flanş. Kuvvet-uzama diyagramı: cıvata F_ön + Φ·F_i taşır, conta F_k = k·F_i ile sıkılı "
          "kalır. Gerilme kesitinde sıkmadan kalan burulmayla eşdeğer gerilme.",
          "Flange under internal pressure. Force–elongation diagram: the bolt carries F_p + Φ·F_i, the gasket stays "
          "clamped with F_k = k·F_i. Equivalent stress with residual torsion from tightening."),
    inputs=[
        In("p", "p", ("iç basınç", "internal pressure"), "bar", 16, 0.1, 2000, 2, 1),
        In("Dc", "D_c", ("sızdırmazlık çapı", "seal diameter"), "mm", 200, 5, 5000, 1, 5),
        In("Db", "D_b", ("cıvata dairesi çapı", "bolt circle diameter"), "mm", 270, 10, 6000, 1, 5),
        In("n", "n", ("cıvata sayısı", "number of bolts"), "", 8, 3, 64, 0, 1),
        In("d", "d", ("cıvata", "bolt"), "", 16, choices=SIZES),
        In("cls", "", ("kalite sınıfı", "property class"), "", 8.8, choices=CLASSES),
        In("lk", "l_k", ("sıkıştırma boyu", "clamp length"), "mm", 48, 2, 1000, 1, 2),
        In("Ep", "E_p", ("flanş elastisite modülü", "flange Young's modulus"), "GPa", 210, 10, 400, 0, 5),
        In("kr", "k", ("kalan sıkma katsayısı", "residual clamp factor"), "", 1.6, 0, 5, 2, 0.1),
        In("mu", "μ", ("sürtünme katsayısı", "friction coefficient"), "", 0.14, 0.04, 0.5, 3, 0.01),
    ],
    outputs=[
        Out("F", "F", ("toplam basınç kuvveti", "total pressure force"), "kN", "p·π·D_c² / 4"),
        Out("Fi", "F_i", ("cıvata başına işletme kuvveti", "working force per bolt"), "kN", "F / n"),
        Out("cc", "c_c", ("cıvata rijitliği", "bolt stiffness"), "kN/mm", "1 / Σ lᵢ / (E·Aᵢ)"),
        Out("cp", "c_p", ("flanş rijitliği", "flange stiffness"), "kN/mm", "E_p·π·(D_eş² − d_h²) / (4·l_k),  D_eş = s + l_k / 10"),
        Out("Phi", "Φ", ("kuvvet oranı", "load factor"), "", "c_c / (c_c + c_p)"),
        Out("Fk", "F_k", ("kalan sıkma kuvveti", "residual clamp force"), "kN", "k·F_i"),
        Out("Fon", "F_ön", ("gerekli öngerilme", "required preload"), "kN", "F_k + (1 − Φ)·F_i"),
        Out("Fmax", "F_max", ("en büyük cıvata kuvveti", "maximum bolt force"), "kN", "F_ön + Φ·F_i"),
        Out("sig", "σ", ("çekme gerilmesi", "tensile stress"), "MPa", "F_max / A_s"),
        Out("tau", "τ", ("burulma gerilmesi", "torsional stress"), "MPa", "M_G / (π·d_s³ / 16)"),
        Out("sigv", "σ_v", ("eşdeğer gerilme", "equivalent stress"), "MPa", "√(σ² + 3τ²)"),
        Out("S", "S", ("akmaya göre güvenlik", "safety against yield"), "", "R_e / σ_v"),
        Out("sa", "σ_a", ("gerilme genliği", "stress amplitude"), "MPa", "Φ·F_i / (2·A_s)"),
        Out("SD", "S_D", ("yorulma güvenliği", "fatigue safety"), "", "0,85·(150 / d + 45) / σ_a"),
        Out("MA", "M_A", ("sıkma momenti", "tightening torque"), "N·m", "F_ön·[d₂/2·tan(φ + ρ') + μ·D_km/2]"),
        Out("t", "t", ("cıvata aralığı", "bolt pitch"), "mm", "π·D_b / n"),
    ],
    fn=_flange,
)


# ------------------------------------------------------------------ gerekli cıvata sayısı
def _ceil4(x):
    return max(4, 4 * math.ceil(x / 4 - 1e-9))


def _count(v):
    T = Thread(v["d"])
    rm, re = strength(v["cls"])
    _req(v["p"] > 0 and v["Dc"] > 0 and v["S"] > 0 and v["kt"] >= 1, "Basınç, çap ve güvenlik sıfırdan büyük olmalı",
         "Pressure, diameter and safety must be positive")
    _req(v["Db"] > v["Dc"] + T.dh, "Cıvata dairesi sızdırmazlık çapının dışında olmalı (D_b > D_c + d_h)",
         "Bolt circle must lie outside the seal diameter (D_b > D_c + d_h)")
    F = v["p"] * 0.1 * math.pi * v["Dc"] ** 2 / 4
    Fem = re * T.As / (v["S"] * v["kt"])
    nc = (1 + v["kr"]) * F / Fem
    circ = math.pi * v["Db"]
    ns = circ / (6 * T.d)                        # sızdırmazlık: t ≤ 6d
    n = _ceil4(max(nc, ns))
    nmax = math.floor(circ / (3 * T.d))          # anahtar boşluğu: t ≥ 3d
    if n > nmax:
        state = (f"Sığmıyor: en çok {nmax} adet M{T.d} girer, daha büyük cıvata seçin",
                 f"Does not fit: at most {nmax} × M{T.d}, choose a larger bolt")
    elif ns > nc:
        state = ("Sayıyı sızdırmazlık (t ≤ 6d) belirliyor", "Count set by sealing (t ≤ 6d)")
    else:
        state = ("Sayıyı mukavemet belirliyor", "Count set by strength")
    Fb = (1 + v["kr"]) * F / n
    return {
        "F": F / 1000, "Fem": Fem / 1000, "nc": nc, "ns": ns, "n": n, "nmax": nmax,
        "t": circ / n, "tmin": 3 * T.d, "tmax": 6 * T.d, "Fb": Fb / 1000, "u": 100 * Fb / Fem, "state": state,
    }


COUNT = Calc(
    id="bolt_count", module="bolts",
    name=("Gerekli cıvata sayısı", "Required number of bolts"),
    desc=("Flanşa kaç cıvata gerekir: mukavemet n ≥ (1 + k)·F / F_em, sızdırmazlık t ≤ 6d, anahtar boşluğu t ≥ 3d. "
          "Sayı 4'ün katına yuvarlanır. Sıkmadaki burulma etkisi k_t ile.",
          "How many bolts the flange needs: strength n ≥ (1 + k)·F / F_all, sealing t ≤ 6d, wrench clearance "
          "t ≥ 3d. Rounded up to a multiple of 4. Torsion during tightening via k_t."),
    inputs=[
        In("p", "p", ("iç basınç", "internal pressure"), "bar", 16, 0.1, 2000, 2, 1),
        In("Dc", "D_c", ("sızdırmazlık çapı", "seal diameter"), "mm", 200, 5, 5000, 1, 5),
        In("Db", "D_b", ("cıvata dairesi çapı", "bolt circle diameter"), "mm", 270, 10, 6000, 1, 5),
        In("d", "d", ("cıvata", "bolt"), "", 16, choices=SIZES),
        In("cls", "", ("kalite sınıfı", "property class"), "", 8.8, choices=CLASSES),
        In("S", "S", ("akmaya göre güvenlik", "safety against yield"), "", 1.5, 1, 5, 2, 0.1),
        In("kr", "k", ("kalan sıkma katsayısı", "residual clamp factor"), "", 1.6, 0, 5, 2, 0.1),
        In("kt", "k_t", ("burulma katsayısı", "torsion factor"), "", 1.3, 1, 2, 2, 0.05),
    ],
    outputs=[
        Out("F", "F", ("toplam basınç kuvveti", "total pressure force"), "kN", "p·π·D_c² / 4"),
        Out("Fem", "F_em", ("bir cıvatanın taşıyabileceği", "allowable force per bolt"), "kN", "R_e·A_s / (S·k_t)"),
        Out("nc", "n_σ", ("mukavemete göre", "by strength"), "", "(1 + k)·F / F_em"),
        Out("ns", "n_s", ("sızdırmazlığa göre", "by sealing"), "", "π·D_b / (6d)"),
        Out("n", "n", ("seçilen cıvata sayısı", "selected number of bolts"), "", "max(n_σ, n_s) → 4'ün katı"),
        Out("nmax", "n_max", ("sığabilecek en çok", "most that fit"), "", "π·D_b / (3d)"),
        Out("t", "t", ("cıvata aralığı", "bolt pitch"), "mm", "π·D_b / n"),
        Out("tmin", "t_min", ("en küçük aralık", "minimum pitch"), "mm", "3d"),
        Out("tmax", "t_max", ("en büyük aralık", "maximum pitch"), "mm", "6d"),
        Out("Fb", "F_max", ("cıvata başına en büyük kuvvet", "maximum force per bolt"), "kN", "(1 + k)·F / n"),
        Out("u", "", ("kullanma oranı", "utilisation"), "%", "F_max / F_em"),
        Out("state", "", ("sonuç", "verdict")),
    ],
    fn=_count,
)


# ------------------------------------------------------------------ enine yüklü (sürtünmeli)
def _shear(v):
    T = Thread(v["d"])
    rm, re = strength(v["cls"])
    n, m = max(1, round(v["n"])), max(1, round(v["m"]))
    _req(v["FQ"] > 0 and v["mu"] > 0 and v["Sk"] > 0, "Kuvvet, sürtünme ve güvenlik sıfırdan büyük olmalı",
         "Force, friction and safety must be positive")
    FQ = v["FQ"] * 1000
    Fon = v["Sk"] * FQ / (v["mu"] * m * n)
    mg, mk, ma, tau, _, _ = tightening(T, Fon, v["muG"], v["muG"])
    sig = Fon / T.As
    sigv = math.sqrt(sig ** 2 + 3 * tau ** 2)
    return {
        "Fon": Fon / 1000, "Fr": v["mu"] * m * n * Fon / 1000, "sig": sig, "tau": tau, "sigv": sigv, "S": re / sigv,
        "MA": ma / 1000, "tq": FQ / (n * m * T.Ad),
    }


SHEAR = Calc(
    id="bolt_shear", module="bolts",
    name=("Enine yüklü cıvata (sürtünmeli)", "Transversely loaded bolts (friction)"),
    desc=("Levhalar kaymasın diye kuvvet sürtünmeyle iletilir: F_ön = S_k·F_Q / (μ·m·n). Cıvata kesmeye çalışmaz; "
          "kıyas için geçme cıvatadaki kesme gerilmesi de verilir.",
          "The load is carried by friction so the plates do not slip: F_p = S_k·F_Q / (μ·m·n). The bolt is not "
          "sheared; shear stress of a fitted bolt is given for comparison."),
    inputs=[
        In("FQ", "F_Q", ("enine kuvvet", "transverse force"), "kN", 24, 0.01, 1e5, 2, 1),
        In("n", "n", ("cıvata sayısı", "number of bolts"), "", 4, 1, 36, 0, 1),
        In("m", "m", ("sürtünme yüzeyi sayısı", "friction interfaces"), "", 1, 1, 4, 0, 1),
        In("mu", "μ", ("levhalar arası sürtünme", "plate friction"), "", 0.15, 0.05, 0.8, 3, 0.01),
        In("Sk", "S_k", ("kaymaya karşı güvenlik", "safety against slip"), "", 1.3, 1, 3, 2, 0.05),
        In("d", "d", ("cıvata", "bolt"), "", 12, choices=SIZES),
        In("cls", "", ("kalite sınıfı", "property class"), "", 8.8, choices=CLASSES),
        In("muG", "μ_G", ("diş ve baş altı sürtünmesi", "thread and head friction"), "", 0.14, 0.04, 0.5, 3, 0.01),
    ],
    outputs=[
        Out("Fon", "F_ön", ("gerekli öngerilme", "required preload"), "kN", "S_k·F_Q / (μ·m·n)"),
        Out("Fr", "F_R", ("sürtünme kuvveti", "friction force"), "kN", "μ·m·n·F_ön"),
        Out("sig", "σ", ("çekme gerilmesi", "tensile stress"), "MPa", "F_ön / A_s"),
        Out("tau", "τ", ("burulma gerilmesi", "torsional stress"), "MPa", "M_G / (π·d_s³ / 16)"),
        Out("sigv", "σ_v", ("eşdeğer gerilme", "equivalent stress"), "MPa", "√(σ² + 3τ²)"),
        Out("S", "S", ("akmaya göre güvenlik", "safety against yield"), "", "R_e / σ_v"),
        Out("MA", "M_A", ("sıkma momenti", "tightening torque"), "N·m", "F_ön·[d₂/2·tan(φ + ρ') + μ_G·D_km/2]"),
        Out("tq", "τ_k", ("geçme cıvatada kesme", "shear in a fitted bolt"), "MPa", "F_Q / (n·m·π·d² / 4)"),
    ],
    fn=_shear,
)


# ------------------------------------------------------------------ vida mekaniği, sıkma momenti
def _torque(v):
    T = Thread(v["d"])
    rm, re = strength(v["cls"])
    _req(v["Fon"] > 0, "Öngerilme sıfırdan büyük olmalı", "Preload must be positive")
    F = v["Fon"] * 1000
    mg, mk, ma, tau, phi, rho = tightening(T, F, v["muG"], v["muK"])
    ms = F * T.d2 / 2 * math.tan(rho - phi) + mk                  # söküm momenti
    sig = F / T.As
    sigv = math.sqrt(sig ** 2 + 3 * tau ** 2)
    z = T.m / T.P                                                  # taşıyan diş sayısı
    lock = (("Kendiliğinden çözülmez (φ < ρ')", "Self-locking (φ < ρ')") if phi < rho
            else ("Kendiliğinden çözülür (φ ≥ ρ')", "Not self-locking (φ ≥ ρ')"))
    return {
        "P": T.P, "d2": T.d2, "phi": math.degrees(phi), "rho": math.degrees(rho), "lock": lock,
        "MG": mg / 1000, "MK": mk / 1000, "MA": ma / 1000, "Ms": ms / 1000,
        "eta": 100 * math.tan(phi) / math.tan(phi + rho),
        "Rm": rm, "Re": re, "sig": sig, "tau": tau, "sigv": sigv, "nu": 100 * sigv / re,
        "pk": F / (math.pi / 4 * (T.s ** 2 - T.dh ** 2)),
        "pn": F / (z * math.pi * T.d2 * 0.541 * T.P),
    }


TORQUE = Calc(
    id="bolt_torque", module="bolts",
    name=("Vida mekaniği ve sıkma momenti", "Screw mechanics and tightening torque"),
    desc=("Metrik dişte (60°) helis açısı, eşdeğer sürtünme açısı ρ' = arctan(μ_G / cos 30°), diş ve baş altı "
          "momentleri, kendiliğinden çözülmezlik, verim, baş altı ve somun dişi yüzey basınçları.",
          "Metric thread (60°): helix angle, equivalent friction angle ρ' = arctan(μ_G / cos 30°), thread and "
          "head torques, self-locking, efficiency, bearing pressure under the head and in the nut threads."),
    inputs=[
        In("d", "d", ("cıvata", "bolt"), "", 12, choices=SIZES),
        In("cls", "", ("kalite sınıfı", "property class"), "", 8.8, choices=CLASSES),
        In("Fon", "F_ön", ("öngerilme kuvveti", "preload"), "kN", 30, 0.01, 1e4, 2, 1),
        In("muG", "μ_G", ("diş sürtünmesi", "thread friction"), "", 0.14, 0.04, 0.5, 3, 0.01),
        In("muK", "μ_K", ("baş altı sürtünmesi", "head friction"), "", 0.14, 0.04, 0.5, 3, 0.01),
    ],
    outputs=[
        Out("P", "P", ("adım", "pitch"), "mm", "ISO 261"),
        Out("d2", "d₂", ("bölüm çapı", "pitch diameter"), "mm", "d − 0,6495·P"),
        Out("phi", "φ", ("helis açısı", "helix angle"), "°", "arctan(P / (π·d₂))"),
        Out("rho", "ρ'", ("eşdeğer sürtünme açısı", "equivalent friction angle"), "°", "arctan(μ_G / cos 30°)"),
        Out("lock", "", ("kendiliğinden çözülme", "self-locking")),
        Out("MG", "M_G", ("diş momenti", "thread torque"), "N·m", "F_ön·d₂/2·tan(φ + ρ')"),
        Out("MK", "M_K", ("baş altı momenti", "head torque"), "N·m", "F_ön·μ_K·D_km / 2"),
        Out("MA", "M_A", ("sıkma momenti", "tightening torque"), "N·m", "M_G + M_K"),
        Out("Ms", "M_s", ("söküm momenti", "loosening torque"), "N·m", "F_ön·[d₂/2·tan(ρ' − φ) + μ_K·D_km/2]"),
        Out("eta", "η", ("vida verimi", "screw efficiency"), "%", "tan φ / tan(φ + ρ')"),
        Out("Rm", "R_m", ("çekme dayanımı", "tensile strength"), "MPa", "kalite sınıfı"),
        Out("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", "kalite sınıfı"),
        Out("sig", "σ", ("çekme gerilmesi", "tensile stress"), "MPa", "F_ön / A_s"),
        Out("tau", "τ", ("burulma gerilmesi", "torsional stress"), "MPa", "M_G / (π·d_s³ / 16)"),
        Out("sigv", "σ_v", ("eşdeğer gerilme", "equivalent stress"), "MPa", "√(σ² + 3τ²)"),
        Out("nu", "ν", ("akma sınırından kullanılan", "share of yield used"), "%", "σ_v / R_e"),
        Out("pk", "p_k", ("baş altı yüzey basıncı", "head bearing pressure"), "MPa", "F_ön / (π/4·(s² − d_h²))"),
        Out("pn", "p_n", ("somun dişi yüzey basıncı", "nut thread pressure"), "MPa", "F_ön / (z·π·d₂·H₁),  z = m / P"),
    ],
    fn=_torque,
)

CALCS = [FLANGE, COUNT, SHEAR, TORQUE]
