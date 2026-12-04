"""Makine elemanları: basma yayı (DIN EN 13906-1), uygu kaması / kamalı mil (DIN 6885, ISO 14), sıkı geçme
(DIN 7190, Lamé), radyal kaymalı yatak (kısa yatak / Ocvirk), volan (gaz momenti eğrisinden enerji dalgalanması),
ISO 286 boyut toleransları ve geçmeler. Modeller sitedeki spring-sim / hub-sim / bearing-sim / iso286-sim ile aynı;
ISO 286 sapmaları formül yerine standart tablolarından."""
import math

from .base import Calc, CalcError, In, Out

NAN = float("nan")


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


def _pick(choices, x):
    return min(range(len(choices)), key=lambda i: abs(i + 1 - x))


# ================================================================ ISO 286
STEPS = [3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400, 500]          # ana kademe üst sınırları (mm)
IT = {
    4: [3, 4, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20],
    5: [4, 5, 6, 8, 9, 11, 13, 15, 18, 20, 23, 25, 27],
    6: [6, 8, 9, 11, 13, 16, 19, 22, 25, 29, 32, 36, 40],
    7: [10, 12, 15, 18, 21, 25, 30, 35, 40, 46, 52, 57, 63],
    8: [14, 18, 22, 27, 33, 39, 46, 54, 63, 72, 81, 89, 97],
    9: [25, 30, 36, 43, 52, 62, 74, 87, 100, 115, 130, 140, 155],
    10: [40, 48, 58, 70, 84, 100, 120, 140, 160, 185, 210, 230, 250],
    11: [60, 75, 90, 110, 130, 160, 190, 220, 250, 290, 320, 360, 400],
}
# mil üst sapması es (µm, eksi) — boşluklu harfler
ES_SHAFT = {
    "d": [20, 30, 40, 50, 65, 80, 100, 120, 145, 170, 190, 210, 230],
    "e": [14, 20, 25, 32, 40, 50, 60, 72, 85, 100, 110, 125, 135],
    "f": [6, 10, 13, 16, 20, 25, 30, 36, 43, 50, 56, 62, 68],
    "g": [2, 4, 5, 6, 7, 9, 10, 12, 14, 15, 17, 18, 20],
    "h": [0] * 13,
}
# mil alt sapması ei (µm, artı)
EI_SHAFT = {
    "k": [0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5],           # IT4…IT7; diğerlerinde 0
    "m": [2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23],
    "n": [4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40],
    "p": [6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68],
}
# ara kademeli harfler: (üst sınır, ei)
EI_SUB = {
    "r": [(3, 10), (6, 15), (10, 19), (18, 23), (30, 28), (50, 34), (65, 41), (80, 43), (100, 51), (120, 54), (140, 63),
          (160, 65), (180, 68), (200, 77), (225, 80), (250, 84), (280, 94), (315, 98), (355, 108), (400, 114),
          (450, 126), (500, 132)],
    "s": [(3, 14), (6, 19), (10, 23), (18, 28), (30, 35), (50, 43), (65, 53), (80, 59), (100, 71), (120, 79),
          (140, 92), (160, 100), (180, 108), (200, 122), (225, 130), (250, 140), (280, 158), (315, 170), (355, 190),
          (400, 208), (450, 232), (500, 252)],
    "u": [(3, 18), (6, 23), (10, 28), (18, 33), (24, 41), (30, 48), (40, 60), (50, 70), (65, 87), (80, 102),
          (100, 124), (120, 144), (140, 170), (160, 190), (180, 210), (200, 236), (225, 258), (250, 284), (280, 315),
          (315, 350), (355, 390), (400, 435), (450, 490), (500, 540)],
}
SHAFT_LETTERS = ["d", "e", "f", "g", "h", "js", "k", "m", "n", "p", "r", "s", "u"]
HOLE_LETTERS = ["F", "G", "H", "JS", "K", "M", "N", "P"]
SHAFT_NOTE = {
    "d": ("gevşek döner", "loose running"), "e": ("rahat döner", "easy running"), "f": ("normal kaymalı yatak", "close running"),
    "g": ("hassas kayar", "sliding"), "h": ("birim mil, elle kayar", "basic shaft, locational"),
    "js": ("simetrik ara", "symmetric transition"), "k": ("tokmakla çakılır", "light drive"), "m": ("sıkı ara", "tight transition"),
    "n": ("ağır ara / hafif sıkı", "heavy transition"), "p": ("hafif pres", "light press"), "r": ("orta pres", "medium press"),
    "s": ("ağır pres / büzme", "heavy press / shrink"), "u": ("çok ağır büzme", "force / shrink"),
}


def _rng(D):
    _req(0 < D <= 500, "Anma çapı 0…500 mm olmalı (ISO 286)", "Nominal size must be 0…500 mm (ISO 286)")
    return next(i for i, u in enumerate(STEPS) if D <= u)


def it_um(D, grade):
    return IT[int(grade)][_rng(D)]


def shaft_dev(D, letter, grade):
    """(es, ei) µm."""
    i, t = _rng(D), it_um(D, grade)
    if letter in ES_SHAFT:
        es = -ES_SHAFT[letter][i]
        return es, es - t
    if letter == "js":
        return t / 2, -t / 2
    if letter == "k":
        ei = EI_SHAFT["k"][i] if 4 <= grade <= 7 else 0
    elif letter in EI_SHAFT:
        ei = EI_SHAFT[letter][i]
    else:
        ei = next(v for u, v in EI_SUB[letter] if D <= u)
    return ei + t, ei


def hole_dev(D, letter, grade):
    """(ES, EI) µm. K, M, N (≤ IT8) ve P (≤ IT7): ES = −ei + Δ, Δ = ITn − ITn−1."""
    i, t = _rng(D), it_um(D, grade)
    if letter in ("F", "G", "H"):
        EI = ES_SHAFT[letter.lower()][i]
        return EI + t, EI
    if letter == "JS":
        return t / 2, -t / 2
    dl = 0 if D <= 3 else t - it_um(D, grade - 1)
    ei = EI_SHAFT[letter.lower()][i]
    if letter == "K":
        ES = -ei + dl if grade <= 8 else 0
    elif letter == "M":
        ES = -ei + (dl if grade <= 8 else 0)
    elif letter == "N":
        ES = -ei + dl if grade <= 8 else 0
    else:                                                           # P
        ES = -ei + (dl if grade <= 7 else 0)
    return ES, ES - t


def fit_kind(Smax, Smin):
    if Smin >= 0:
        return ("boşluklu geçme", "clearance fit")
    if Smax <= 0:
        return ("sıkı geçme", "interference fit")
    return ("ara geçme", "transition fit")


GRADES = [(g, f"IT{g}") for g in range(5, 12)]


def _iso(v):
    D = v["D"]
    hL, sL = HOLE_LETTERS[_pick(HOLE_LETTERS, v["hl"])], SHAFT_LETTERS[_pick(SHAFT_LETTERS, v["sl"])]
    hg, sg = int(round(v["hg"])), int(round(v["sg"]))
    ES, EI = hole_dev(D, hL, hg)
    es, ei = shaft_dev(D, sL, sg)
    Smax, Smin = ES - ei, EI - es
    # sıcaklık: her parça kendi sıcaklığında genleşir (20 °C ölçü sıcaklığı)
    dH = (v["TH"] - 20) * v["aH"] * 1e-6 * D * 1000
    dS = (v["TS"] - 20) * v["aS"] * 1e-6 * D * 1000
    Sm = (Smax + Smin) / 2
    need = -Smin + 0.001 * D * 1000 if Smin < 0 else 0.0          # montaj boşluğu 0,001·D
    return {"code": f"Ø{D:g} {hL}{hg}/{sL}{sg}", "kind": fit_kind(Smax, Smin), "ITH": ES - EI, "ITS": es - ei,
            "ES": ES, "EI": EI, "es": es, "ei": ei, "Dmax": D + ES / 1000, "Dmin": D + EI / 1000,
            "dmax": D + es / 1000, "dmin": D + ei / 1000, "Smax": Smax, "Smin": Smin, "Sm": Sm,
            "Sth": Sm + dH - dS, "dTm": need / (v["aH"] * 1e-3 * D) if need else 0.0,
            "use": SHAFT_NOTE[sL], "hL": hL, "sL": sL}


ISO286 = Calc(
    id="iso286", module="elem",
    name=("ISO 286 tolerans ve geçme", "ISO 286 limits and fits"),
    desc=("Delik ve mil tolerans alanları (ISO 286-2 tabloları), sınır ölçüler, en büyük / en küçük boşluk ve geçme türü. "
          "Çalışma sıcaklığındaki ortalama boşluk ve sıkı geçmede göbeğin ısıtılacağı sıcaklık farkı.",
          "Hole and shaft tolerance zones (ISO 286-2 tables), limits of size, maximum / minimum clearance and fit type. "
          "Mean clearance at operating temperature and the hub heating needed for an interference fit."),
    inputs=[
        In("D", "D", ("anma çapı", "nominal size"), "mm", 50, 1, 500, 1, 1),
        In("hl", "", ("delik temel sapması", "hole fundamental deviation"), "", 3, 1, 8, 0, 1,
           tuple((i + 1, L) for i, L in enumerate(HOLE_LETTERS))),
        In("hg", "", ("delik kalitesi", "hole grade"), "", 7, 5, 11, 0, 1, GRADES),
        In("sl", "", ("mil temel sapması", "shaft fundamental deviation"), "", 4, 1, 13, 0, 1,
           tuple((i + 1, (f"{L} · {SHAFT_NOTE[L][0]}", f"{L} · {SHAFT_NOTE[L][1]}")) for i, L in enumerate(SHAFT_LETTERS))),
        In("sg", "", ("mil kalitesi", "shaft grade"), "", 6, 5, 11, 0, 1, GRADES),
        In("TH", "t_D", ("delik (göbek) sıcaklığı", "hole (hub) temperature"), "°C", 20, -60, 300, 0, 5),
        In("TS", "t_M", ("mil sıcaklığı", "shaft temperature"), "°C", 20, -60, 300, 0, 5),
        In("aH", "α_D", ("göbek ısıl genleşmesi", "hub expansion coefficient"), "10⁻⁶/K", 11.5, 1, 30, 1, 0.5),
        In("aS", "α_M", ("mil ısıl genleşmesi", "shaft expansion coefficient"), "10⁻⁶/K", 11.5, 1, 30, 1, 0.5),
    ],
    outputs=[
        Out("code", "", ("geçme", "fit"), "", "ISO 286-1"),
        Out("kind", "", ("geçme türü", "fit type"), "", "S_min ≥ 0 boşluklu, S_max ≤ 0 sıkı"),
        Out("ES", "ES", ("delik üst sapması", "hole upper deviation"), "µm", "ISO 286-2"),
        Out("EI", "EI", ("delik alt sapması", "hole lower deviation"), "µm", "ISO 286-2"),
        Out("es", "es", ("mil üst sapması", "shaft upper deviation"), "µm", "ISO 286-2"),
        Out("ei", "ei", ("mil alt sapması", "shaft lower deviation"), "µm", "ISO 286-2"),
        Out("ITH", "T_D", ("delik tolerans genişliği", "hole tolerance"), "µm", "ES − EI"),
        Out("ITS", "T_M", ("mil tolerans genişliği", "shaft tolerance"), "µm", "es − ei"),
        Out("Dmax", "D_maks", ("en büyük delik", "max. hole"), "mm", "D + ES"),
        Out("Dmin", "D_min", ("en küçük delik", "min. hole"), "mm", "D + EI"),
        Out("dmax", "d_maks", ("en büyük mil", "max. shaft"), "mm", "D + es"),
        Out("dmin", "d_min", ("en küçük mil", "min. shaft"), "mm", "D + ei"),
        Out("Smax", "S_maks", ("en büyük boşluk (− sıkılık)", "max. clearance (− interference)"), "µm", "ES − ei"),
        Out("Smin", "S_min", ("en küçük boşluk (− sıkılık)", "min. clearance (− interference)"), "µm", "EI − es"),
        Out("Sm", "S_ort", ("ortalama boşluk", "mean clearance"), "µm", "(S_maks + S_min) / 2"),
        Out("Sth", "S_t", ("çalışma sıcaklığında ortalama boşluk", "mean clearance at temperature"), "µm",
            "S_ort + D·(α_D·Δt_D − α_M·Δt_M)"),
        Out("dTm", "Δt", ("büzme için göbek ısıtma farkı", "hub heating for shrink fit"), "K",
            "(−S_min + 0,001·D) / (α_D·D)"),
        Out("use", "", ("mil harfi kullanımı", "shaft letter use"), "", ""),
    ],
    fn=_iso,
)


# ================================================================ basma yayı
SPRING_MATS = [   # ad, G GPa, E GPa, ρ, A, B (R_m ≈ A − B·log d), dinamik çarpan
    (("Patentli yay teli SH (EN 10270-1)", "Patented spring wire SH (EN 10270-1)"), 81.5, 206, 7850, 2230, 760, 0.85),
    (("Patentli yay teli DH (dinamik)", "Patented spring wire DH (dynamic)"), 81.5, 206, 7850, 2230, 760, 1.0),
    (("Yağda sertleştirilmiş VDSiCr", "Oil-hardened VDSiCr"), 79.5, 206, 7850, 2230, 470, 1.15),
    (("Paslanmaz 1.4310 (EN 10270-3)", "Stainless 1.4310 (EN 10270-3)"), 70, 185, 7900, 2060, 720, 0.85),
]
ENDS = [(1, ("taşlı kapalı · +2 sarım", "closed & ground · +2 coils")),
        (2, ("kapalı, taşlanmamış · +2", "closed, not ground · +2")),
        (3, ("açık · 0", "open · 0"))]
NU_CH = [(2, ("2 · bir ucu serbest", "2 · one end free")), (1, ("1 · iki ucu mafsallı", "1 · both ends pinned")),
         (0.7, ("0,7 · bir ucu ankastre", "0.7 · one end fixed")), (0.5, ("0,5 · iki ucu paralel kılavuzlu", "0.5 · both ends guided"))]


def buckle_ratio(lam, Gr):
    """Burkulma sınırı s_K / L₀ (λ = ν·L₀/D); burkulmazsa nan."""
    disc = 1 - (1 - Gr) / (0.5 + Gr) * (math.pi / lam) ** 2
    return NAN if disc < 0 else 0.5 / (1 - Gr) * (1 - math.sqrt(disc))


def _spring(v):
    name, G, E, rho, A, B, dyn = SPRING_MATS[_pick(SPRING_MATS, v["mat"])]
    d, D, n, L0, F1, F2 = v["d"], v["D"], v["n"], v["L0"], v["F1"], v["F2"]
    _req(0 < d < D / 2, "Tel çapı sarım çapının yarısından küçük olmalı", "Wire diameter must be below half the coil diameter")
    _req(n >= 1, "Aktif sarım sayısı ≥ 1", "Active coils ≥ 1")
    _req(0 <= F1 < F2, "0 ≤ F₁ < F₂ olmalı", "Need 0 ≤ F₁ < F₂")
    ends = int(round(v["ends"]))
    G *= 1e3
    w = D / d
    nt = n + {1: 2.0, 2: 2.0, 3: 0.0}[ends]                              # EN 13906-1 soğuk sarım: kapalı uç +2
    k = (w + 0.5) / (w - 0.75)                                            # Bergsträsser
    c = G * d ** 4 / (8 * D ** 3 * n)                                     # N/mm
    Rm = A - B * math.log10(d)
    tzul = 0.5 * Rm
    Lc = {1: nt * d, 2: (nt + 1.5) * d, 3: (nt + 1) * d}[ends]       # EN 13906-1 (taşlı / taşlanmamış), açık uç Shigley
    Sa = (0.0015 * D * D / d + 0.1 * d) * n
    Ln = Lc + Sa
    _req(L0 > Lc, f"Serbest boy blok boyundan ({Lc:.1f} mm) büyük olmalı", f"Free length must exceed solid length ({Lc:.1f} mm)")
    sc = L0 - Lc
    tau = lambda F: 8 * D * F / (math.pi * d ** 3)
    s1, s2 = F1 / c, F2 / c
    tk1, tk2 = k * tau(F1), k * tau(F2)
    Gr = G / (E * 1e3)
    lam = v["nu"] * L0 / D
    bk = buckle_ratio(lam, Gr)
    sK = bk * L0 if bk == bk else NAN
    tA0 = 0.19 * Rm * dyn * (1.25 if v["peen"] >= 0.5 else 1.0)          # tam değişken genlik sınırı (tahmini)
    tkm, tka = (tk1 + tk2) / 2, (tk2 - tk1) / 2
    tAall = tA0 * max(0.0, 1 - tkm / (tzul * 1.1))
    fe = d / (2 * math.pi * n * D * D) * 1000 * math.sqrt(G * 1e6 / (2 * rho))
    if sK == sK and sK < s2:
        buck = ("burkulur: kılavuz gerekir", "buckles: guide needed")
    elif sK == sK:
        buck = ("s₂'de burkulmaz", "stable at s₂")
    else:
        buck = ("hiç burkulmaz", "never buckles")
    return {"c": c, "w": w, "k": k, "nt": nt, "s1": s1, "s2": s2, "L1": L0 - s1, "L2": L0 - s2, "Lc": Lc, "Ln": Ln,
            "Fc": c * sc, "sc": sc, "Rm": Rm, "tzul": tzul, "tk1": tk1, "tk2": tk2, "tkh": tk2 - tk1, "tc": tau(c * sc),
            "lam": lam, "sK": sK if sK == sK else ("yok (burkulmaz)", "none (stable)"), "sKn": sK, "buck": buck, "SD": tAall / max(1e-9, tka) if v["f"] > 0 else NAN, "tA0": tA0,
            "fe": fe, "fr": fe / v["f"] if v["f"] > 0 else NAN,
            "m": math.pi ** 2 * d * d * D * nt / 4 * rho * 1e-6, "W": 0.5 * (F1 + F2) * (s2 - s1) / 1000,
            "Gr": Gr, "util": tk2 / tzul * 100}


SPRING = Calc(
    id="spring", module="elem",
    name=("Silindirik basma yayı", "Helical compression spring"),
    desc=("DIN EN 13906-1: yay sabiti, Bergsträsser düzeltmeli kayma gerilmesi, blok boyu ve en küçük çalışma boyu, "
          "burkulma yolu, doğal frekans, Goodman yaklaşımıyla yorulma emniyeti (tahmini). Tel dayanımı EN 10270 "
          "en küçük değerlerine uydurulmuş R_m(d).",
          "DIN EN 13906-1: spring rate, Bergsträsser-corrected shear stress, solid and minimum working length, buckling "
          "deflection, natural frequency, fatigue safety by a Goodman approximation (estimate). Wire strength R_m(d) "
          "fitted to EN 10270 minimums."),
    inputs=[
        In("mat", "", ("tel malzemesi", "wire material"), "", 2, 1, 4, 0, 1, tuple((i + 1, m[0]) for i, m in enumerate(SPRING_MATS))),
        In("d", "d", ("tel çapı", "wire diameter"), "mm", 3, 0.2, 30, 2, 0.1),
        In("D", "D", ("ortalama sarım çapı", "mean coil diameter"), "mm", 24, 1, 300, 1, 1),
        In("n", "n", ("aktif sarım sayısı", "active coils"), "", 8, 1, 60, 1, 0.5),
        In("L0", "L₀", ("serbest boy", "free length"), "mm", 70, 2, 1000, 1, 1),
        In("ends", "", ("uçlar", "ends"), "", 1, 1, 3, 0, 1, ENDS),
        In("F1", "F₁", ("ön yük", "preload"), "N", 80, 0, 1e6, 1, 5),
        In("F2", "F₂", ("çalışma yükü", "working load"), "N", 220, 0.1, 1e6, 1, 5),
        In("f", "f", ("çalışma frekansı (0 = statik)", "load frequency (0 = static)"), "Hz", 10, 0, 500, 1, 1),
        In("nu", "ν", ("yataklama katsayısı", "end fixation factor"), "", 0.5, 0.5, 2, 1, 0.1, NU_CH),
        In("peen", "", ("bilyeli dövme", "shot peened"), "", 0, 0, 1, 0, 1, ((0, ("yok", "no")), (1, ("var", "yes")))),
    ],
    outputs=[
        Out("c", "c", ("yay sabiti", "spring rate"), "N/mm", "G·d⁴ / (8·D³·n)"),
        Out("w", "w", ("sarım oranı", "spring index"), "", "D / d"),
        Out("k", "k", ("gerilme düzeltme katsayısı", "stress correction factor"), "", "(w + 0,5) / (w − 0,75)"),
        Out("s1", "s₁", ("ön yük yolu", "preload deflection"), "mm", "F₁ / c"),
        Out("s2", "s₂", ("çalışma yolu", "working deflection"), "mm", "F₂ / c"),
        Out("L1", "L₁", ("ön yüklü boy", "preloaded length"), "mm", "L₀ − s₁"),
        Out("L2", "L₂", ("çalışma boyu", "working length"), "mm", "L₀ − s₂"),
        Out("Lc", "L_c", ("blok boyu", "solid length"), "mm", "n_t·d (taşlı), (n_t + 1,5)·d (taşlanmamış), (n_t + 1)·d (açık)"),
        Out("Ln", "L_n", ("en küçük çalışma boyu", "minimum working length"), "mm", "L_c + (0,0015·D²/d + 0,1·d)·n"),
        Out("Fc", "F_c", ("blok kuvveti", "solid force"), "N", "c·(L₀ − L_c)"),
        Out("Rm", "R_m", ("tel çekme dayanımı", "wire tensile strength"), "MPa", "A − B·log d"),
        Out("tzul", "τ_em", ("emniyetli gerilme", "allowable stress"), "MPa", "0,5·R_m"),
        Out("tk1", "τ_k1", ("ön yük gerilmesi", "preload stress"), "MPa", "k·8·D·F₁ / (π·d³)"),
        Out("tk2", "τ_k2", ("çalışma gerilmesi", "working stress"), "MPa", "k·8·D·F₂ / (π·d³)"),
        Out("util", "", ("gerilme kullanım oranı", "stress utilisation"), "%", "τ_k2 / τ_em"),
        Out("tkh", "τ_kh", ("strok gerilmesi", "stroke stress"), "MPa", "τ_k2 − τ_k1"),
        Out("sK", "s_K", ("burkulma yolu", "buckling deflection"), "mm", "DIN EN 13906-1 (ν·L₀/D)"),
        Out("buck", "", ("burkulma", "buckling"), "", "s_K > s₂"),
        Out("SD", "S_D", ("yorulma emniyeti (tahmini)", "fatigue safety (estimate)"), "", "Goodman, 10⁷ çevrim"),
        Out("fe", "f_e", ("doğal frekans", "natural frequency"), "Hz", "d / (2π·n·D²)·√(G / 2ρ)"),
        Out("fr", "", ("doğal / çalışma frekansı", "natural / load frequency"), "", "≥ 13 önerilir"),
        Out("m", "m", ("yay kütlesi", "spring mass"), "g", "π²·d²·D·n_t·ρ / 4"),
        Out("W", "W", ("s₁→s₂ depolanan iş", "work s₁→s₂"), "J", "(F₁ + F₂)·(s₂ − s₁) / 2"),
    ],
    fn=_spring,
)


# ================================================================ kama ve kamalı mil
KEYS = [(10, 12, 4, 4, 2.5), (12, 17, 5, 5, 3), (17, 22, 6, 6, 3.5), (22, 30, 8, 7, 4), (30, 38, 10, 8, 5),
        (38, 44, 12, 8, 5), (44, 50, 14, 9, 5.5), (50, 58, 16, 10, 6), (58, 65, 18, 11, 7), (65, 75, 20, 12, 7.5),
        (75, 85, 22, 14, 9), (85, 95, 25, 14, 9), (95, 110, 28, 16, 10), (110, 130, 32, 18, 11), (130, 150, 36, 20, 12),
        (150, 170, 40, 22, 13), (170, 200, 45, 25, 15), (200, 230, 50, 28, 17)]
SPLINES = [(6, 23, 26, 6), (6, 26, 30, 6), (6, 28, 32, 7), (8, 32, 36, 6), (8, 36, 40, 7), (8, 42, 46, 8), (8, 46, 50, 9),
           (8, 52, 58, 10), (8, 56, 62, 10), (8, 62, 68, 12), (10, 72, 78, 12), (10, 82, 88, 12), (10, 92, 98, 14),
           (10, 102, 108, 16), (10, 112, 120, 18)]                     # ISO 14 hafif seri: n × d × D, b
HUBS = [   # ad, E GPa, ν, α, R_p, p_em (kama yüzey basıncı)
    (("Çelik (S355 / C45)", "Steel (S355 / C45)"), 210, 0.30, 11.5e-6, 355, 150),
    (("Dökme demir EN-GJL-250", "Grey cast iron EN-GJL-250"), 110, 0.26, 10e-6, 165, 90),
    (("Küresel grafitli GJS-500", "Ductile iron GJS-500"), 169, 0.275, 11e-6, 320, 130),
    (("Al alaşımı (AlZnMgCu)", "Al alloy (AlZnMgCu)"), 71, 0.33, 23e-6, 350, 90),
    (("Pirinç CuZn39Pb3", "Brass CuZn39Pb3"), 100, 0.34, 19e-6, 200, 60),
]
KEY_KIND = [(1, ("uygu kaması A (yuvarlak uçlu)", "parallel key A (round ends)")),
            (2, ("uygu kaması B (düz uçlu)", "parallel key B (square ends)")),
            (3, ("kamalı mil ISO 14 hafif seri", "spline ISO 14 light series"))]


def key_of(d):
    return next((k for k in KEYS if k[0] < d <= k[1]), KEYS[-1] if d > 10 else KEYS[0])


def spline_of(d):
    return min(SPLINES, key=lambda s: abs(s[1] - d))


def _key(v):
    d, L, kind = v["d"], v["L"], int(round(v["kind"]))
    hub = HUBS[_pick(HUBS, v["hub"])]
    Td = v["T"] * v["KA"] * 1e3                                           # N·mm
    pz = hub[5]
    _req(d >= 6 and L > 0, "Mil çapı ≥ 6 mm, boy > 0", "Shaft diameter ≥ 6 mm, length > 0")
    if kind == 3:
        n, di, Do, b = spline_of(d)
        dm, hp, phi = (di + Do) / 2, 0.4 * (Do - di), 0.75
        p = 2 * Td / (dm * hp * L * n * phi)
        lreq = 2 * Td / (dm * hp * pz * n * phi)
        return {"des": (f"Kamalı mil {n} × {di} × {Do} ISO 14", f"Spline {n} × {di} × {Do} ISO 14"), "b": b,
                "h": (Do - di) / 2, "t1": NAN, "lt": L, "p": p, "pz": pz, "S": pz / p, "tau": NAN, "lreq": lreq,
                "nk": n, "di": di, "Do": Do, "hp": hp, "dm": dm, "Fu": 2 * Td / dm / 1000}
    _, _, b, h, t1 = key_of(d)
    nk = 2 if v["nk"] >= 1.5 else 1
    phi = 0.75 if nk == 2 else 1.0
    lt = L - b if kind == 1 else L
    _req(lt > 0, "Kama boyu genişliğinden büyük olmalı", "Key length must exceed its width")
    hs = h - t1
    p = 2 * Td / (d * hs * lt * nk * phi)
    tau = 2 * Td / (d * b * lt * nk * phi)
    lreq = 2 * Td / (d * hs * pz * nk * phi) + (b if kind == 1 else 0)
    form = "A" if kind == 1 else "B"
    return {"des": (f"Uygu kaması DIN 6885 {form} {b} × {h} × {L:g}" + (" (2 adet)" if nk == 2 else ""),
                    f"Parallel key DIN 6885 {form} {b} × {h} × {L:g}" + (" (2 pcs)" if nk == 2 else "")),
            "b": b, "h": h, "t1": t1, "lt": lt, "p": p, "pz": pz, "S": pz / p, "tau": tau, "lreq": lreq, "nk": nk,
            "hp": hs, "Fu": 2 * Td / d / 1000}


KEY = Calc(
    id="shaft_key", module="elem",
    name=("Kama ve kamalı mil", "Key and spline"),
    desc=("Mil–göbek şekil bağlantısı. Uygu kaması DIN 6885-1 (boyutlar mil çapından) ya da ISO 14 hafif seri kamalı mil: "
          "göbek tarafı yüzey basıncı, kama kesme gerilmesi, gereken boy. İki kamada ve kamalı milde yük paylaşımı 0,75.",
          "Form-fit shaft–hub joint. Parallel key DIN 6885-1 (size from shaft diameter) or ISO 14 light-series spline: "
          "hub-side bearing pressure, key shear stress, required length. Load share 0.75 for two keys and splines."),
    inputs=[
        In("kind", "", ("bağlantı", "joint"), "", 1, 1, 3, 0, 1, KEY_KIND),
        In("T", "T", ("iletilecek moment", "torque"), "N·m", 250, 0.1, 1e6, 1, 10),
        In("KA", "K_A", ("işletme faktörü", "application factor"), "", 1.3, 1, 3, 2, 0.05),
        In("d", "d", ("mil çapı", "shaft diameter"), "mm", 50, 6, 230, 0, 1),
        In("L", "l", ("kama / göbek boyu", "key / hub length"), "mm", 63, 4, 1000, 0, 1),
        In("nk", "i", ("kama sayısı", "number of keys"), "", 1, 1, 2, 0, 1, ((1, "1"), (2, ("2 (180°)", "2 (180°)")))),
        In("hub", "", ("göbek malzemesi", "hub material"), "", 2, 1, 5, 0, 1, tuple((i + 1, h[0]) for i, h in enumerate(HUBS))),
    ],
    outputs=[
        Out("des", "", ("seçilen eleman", "selected element"), "", "DIN 6885-1 / ISO 14"),
        Out("b", "b", ("kama genişliği", "key width"), "mm", "tablo"),
        Out("h", "h", ("kama yüksekliği", "key height"), "mm", "tablo"),
        Out("t1", "t₁", ("mil kanal derinliği", "shaft keyway depth"), "mm", "tablo"),
        Out("lt", "l_t", ("taşıyan boy", "bearing length"), "mm", "A: l − b"),
        Out("p", "p", ("göbek yüzey basıncı", "hub bearing pressure"), "MPa", "2·T·K_A / (d·(h − t₁)·l_t·i·φ)"),
        Out("pz", "p_em", ("izin verilen basınç", "allowable pressure"), "MPa", "göbek malzemesi"),
        Out("S", "S", ("basınç emniyeti", "pressure safety"), "", "p_em / p"),
        Out("tau", "τ", ("kama kesme gerilmesi", "key shear stress"), "MPa", "2·T·K_A / (d·b·l_t·i·φ)"),
        Out("lreq", "l_ger", ("gereken boy", "required length"), "mm", "p = p_em için"),
        Out("Fu", "F_t", ("çevre kuvveti", "tangential force"), "kN", "2·T·K_A / d"),
    ],
    fn=_key,
)


# ================================================================ sıkı geçme (DIN 7190)
FIT_HOLES = [("H", 6), ("H", 7), ("H", 8)]
FIT_SHAFTS = [("k", 6), ("m", 6), ("n", 6), ("p", 6), ("r", 6), ("s", 6), ("u", 6), ("s", 7), ("u", 7)]


def lame(p, ri, ro, r):
    """Kalın cidarlı silindir, iç basınç p: (σ_r, σ_t). Dış basınç için işareti ters çevirip ri/ro değiştir."""
    a = ri * ri / (ro * ro - ri * ri)
    return p * a * (1 - ro * ro / (r * r)), p * a * (1 + ro * ro / (r * r))


def _fit(v):
    d, DA, l, dI = v["d"], v["DA"], v["l"], v["dI"]
    _req(d < DA and 0 <= dI < d, "d_I < d < D_A olmalı", "Need d_I < d < D_A")
    hL, hg = FIT_HOLES[_pick(FIT_HOLES, v["hole"])]
    sL, sg = FIT_SHAFTS[_pick(FIT_SHAFTS, v["shaft"])]
    ES, EI = hole_dev(d, hL, hg)
    es, ei = shaft_dev(d, sL, sg)
    Umax, Umin = es - EI, ei - ES                                         # µm
    _, EA, nuA, aA, RpA, _ = HUBS[_pick(HUBS, v["hub"])]
    QA, QI = d / DA, dI / d
    KA_ = (1 / (EA * 1e3)) * ((1 + QA * QA) / (1 - QA * QA) + nuA)
    KI_ = (1 / 210e3) * ((1 + QI * QI) / (1 - QI * QI) - 0.3)
    G = 0.8 * (v["RzI"] + v["RzA"])                                       # düzleşme (µm)
    pOf = lambda U: max(0.0, U - G) / 1000 / (d * (KA_ + KI_))
    pmin, pmax = pOf(Umin), pOf(Umax)
    Tt = lambda p: v["mu"] * p * math.pi * d * d * l / 2 / 1000         # N·m
    pzA = RpA * (1 - QA * QA) / math.sqrt(3)
    pzI = v["RpI"] * (1 - QI * QI) / 2 if QI > 0 else v["RpI"]
    Treq = v["T"] * v["KA"]
    dT = (Umax / 1000 + 0.001 * d) / (aA * d)
    return {"code": f"Ø{d:g} {hL}{hg}/{sL}{sg}", "kind": fit_kind(-Umin, -Umax), "Umin": Umin, "Umax": Umax, "dU": G,
            "pmin": pmin, "pmax": pmax, "Tmin": Tt(pmin), "Tmax": Tt(pmax), "S": Tt(pmin) / Treq,
            "sA": pmax * (1 + QA * QA) / (1 - QA * QA), "pzA": pzA, "SA": pzA / pmax if pmax > 0 else NAN,
            "pzI": pzI, "SI": pzI / pmax if pmax > 0 else NAN, "Fp": v["mu"] * pmax * math.pi * d * l / 1000,
            "tm": dT + v["Tamb"], "QA": QA, "QI": QI, "ES": ES, "EI": EI, "es": es, "ei": ei}


FIT = Calc(
    id="press_fit", module="elem",
    name=("Sıkı geçme (DIN 7190)", "Interference fit (DIN 7190)"),
    desc=("Mil–göbek sürtünme bağlantısı: ISO 286 sıkılıkları, pürüz düzleşmesi, Lamé kalın cidarlı silindir ile birleşme "
          "basıncı, iletilebilir moment, göbek ve milde plastikleşme sınırı, presleme kuvveti ve ısıtarak montaj sıcaklığı.",
          "Shaft–hub friction joint: ISO 286 interference, surface smoothing, joint pressure by Lamé thick-walled cylinders, "
          "transmissible torque, yield limits in hub and shaft, press-in force and shrink-fit temperature."),
    inputs=[
        In("T", "T", ("iletilecek moment", "torque"), "N·m", 600, 0.1, 1e6, 1, 10),
        In("KA", "K_A", ("işletme faktörü", "application factor"), "", 1.3, 1, 3, 2, 0.05),
        In("d", "d", ("birleşme çapı", "joint diameter"), "mm", 60, 3, 500, 0, 1),
        In("DA", "D_A", ("göbek dış çapı", "hub outer diameter"), "mm", 110, 5, 1500, 0, 1),
        In("l", "l", ("göbek boyu", "hub length"), "mm", 70, 2, 1000, 0, 1),
        In("dI", "d_I", ("mil iç çapı (dolu = 0)", "shaft bore (solid = 0)"), "mm", 0, 0, 400, 0, 1),
        In("hole", "", ("delik toleransı", "hole tolerance"), "", 2, 1, 3, 0, 1,
           tuple((i + 1, f"{L}{g}") for i, (L, g) in enumerate(FIT_HOLES))),
        In("shaft", "", ("mil toleransı", "shaft tolerance"), "", 6, 1, 9, 0, 1,
           tuple((i + 1, f"{L}{g}") for i, (L, g) in enumerate(FIT_SHAFTS))),
        In("hub", "", ("göbek malzemesi", "hub material"), "", 1, 1, 5, 0, 1, tuple((i + 1, h[0]) for i, h in enumerate(HUBS))),
        In("RpI", "R_p,M", ("mil akma dayanımı", "shaft yield strength"), "MPa", 490, 100, 2000, 0, 10),
        In("mu", "μ", ("sürtünme katsayısı", "friction coefficient"), "", 0.12, 0.03, 0.4, 2, 0.01),
        In("RzI", "Rz_M", ("mil pürüzlülüğü", "shaft roughness"), "µm", 4, 0.2, 40, 1, 0.5),
        In("RzA", "Rz_D", ("delik pürüzlülüğü", "bore roughness"), "µm", 6, 0.2, 40, 1, 0.5),
        In("Tamb", "t_o", ("ortam sıcaklığı", "ambient temperature"), "°C", 20, -40, 60, 0, 1),
    ],
    outputs=[
        Out("code", "", ("geçme", "fit"), "", "ISO 286"),
        Out("kind", "", ("geçme türü", "fit type"), "", ""),
        Out("Umin", "U_min", ("en küçük sıkılık", "min. interference"), "µm", "ei − ES"),
        Out("Umax", "U_maks", ("en büyük sıkılık", "max. interference"), "µm", "es − EI"),
        Out("dU", "ΔU", ("düzleşme kaybı", "smoothing loss"), "µm", "0,8·(Rz_M + Rz_D)"),
        Out("pmin", "p_min", ("en küçük birleşme basıncı", "min. joint pressure"), "MPa", "(U − ΔU) / (d·(K_D + K_M))"),
        Out("pmax", "p_maks", ("en büyük birleşme basıncı", "max. joint pressure"), "MPa", "Lamé"),
        Out("Tmin", "T_min", ("iletilebilir moment (en kötü)", "transmissible torque (worst)"), "N·m", "μ·p_min·π·d²·l / 2"),
        Out("Tmax", "T_maks", ("iletilebilir moment (en iyi)", "transmissible torque (best)"), "N·m", "μ·p_maks·π·d²·l / 2"),
        Out("S", "S_R", ("kayma emniyeti", "slip safety"), "", "T_min / (T·K_A)"),
        Out("sA", "σ_t", ("göbek iç çeper teğetsel gerilmesi", "hub bore hoop stress"), "MPa", "p·(1 + Q_D²) / (1 − Q_D²)"),
        Out("pzA", "p_em,D", ("göbek akma sınırı basıncı", "hub yield pressure"), "MPa", "R_p·(1 − Q_D²) / √3"),
        Out("SA", "S_D", ("göbek akma emniyeti", "hub yield safety"), "", "p_em,D / p_maks"),
        Out("pzI", "p_em,M", ("mil akma sınırı basıncı", "shaft yield pressure"), "MPa", "dolu milde R_p"),
        Out("SI", "S_M", ("mil akma emniyeti", "shaft yield safety"), "", "p_em,M / p_maks"),
        Out("Fp", "F_p", ("presleme kuvveti", "press-in force"), "kN", "μ·p_maks·π·d·l"),
        Out("tm", "t_m", ("ısıtarak montaj sıcaklığı", "shrink-fit temperature"), "°C", "t_o + (U_maks + 0,001·d) / (α·d)"),
    ],
    fn=_fit,
)


# ================================================================ radyal kaymalı yatak
VG = {32: 5.4, 46: 6.8, 68: 8.7, 100: 11.2, 150: 14.7, 220: 19.0}       # ν40 = VG, ν100 (VI ≈ 100)
LININGS = [(("Beyaz metal (Sn-Sb)", "White metal (Sn-Sb)"), 10, 110), (("Kalay bronzu", "Tin bronze"), 20, 150),
           (("Al-Sn alaşımı", "Al-Sn alloy"), 25, 130), (("PTFE kompozit", "PTFE composite"), 8, 90)]


def viscosity(vg, Tc):
    """Walther (ASTM D341): ν (mm²/s), ρ, η (Pa·s)."""
    n40, n100 = vg, VG[vg]
    W = lambda x: math.log10(math.log10(x + 0.7))
    B = (W(n40) - W(n100)) / (math.log10(373.15) - math.log10(313.15))
    A = W(n40) + B * math.log10(313.15)
    nu = 10 ** (10 ** (A - B * math.log10(Tc + 273.15))) - 0.7
    rho = 870 * (1 - 0.00065 * (Tc - 15))
    return nu, rho, nu * 1e-6 * rho


def so_of(e, bd):
    return bd * bd / 2 * e * math.sqrt(math.pi ** 2 * (1 - e * e) + 16 * e * e) / (1 - e * e) ** 2


def eps_of(So, bd):
    lo, hi = 1e-6, 0.9999
    for _ in range(50):
        m = (lo + hi) / 2
        if so_of(m, bd) < So:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def journal_solve(Dmm, BD, psi_pm, n, FkN, vg, Tin):
    D = Dmm / 1000
    B, R, psi = D * BD, D / 2, psi_pm / 1000
    c, F, om = psi * R, FkN * 1e3, 2 * math.pi * n / 60
    U = om * R
    Te, out = Tin + 10, None
    for _ in range(60):
        nu, rho, eta = viscosity(vg, Te)
        So = F * psi * psi / (B * D * eta * om)
        e = eps_of(So, BD)
        beta = math.atan2(math.pi * math.sqrt(1 - e * e), 4 * e)
        mu = math.pi * psi / (So * math.sqrt(1 - e * e)) + psi * e * math.sin(beta) / 2
        Pf = mu * F * U
        Q = U * c * B * e + 0.15 * U * c * B
        dT = 0.8 * Pf / (rho * 1900 * Q)
        out = dict(nu=nu, rho=rho, eta=eta, So=So, e=e, beta=beta, mu=mu, Pf=Pf, Q=Q, dT=dT, Te=Te, hmin=c * (1 - e), c=c,
                   U=U, B=B)
        Tn = Tin + dT / 2
        if abs(Tn - Te) < 0.01:
            break
        Te += 0.5 * (Tn - Te)
    K0 = 3 * out["eta"] * U / (c * c * R)
    e = out["e"]
    pmax = max(K0 * B * B / 4 * e * math.sin(t) / (1 + e * math.cos(t)) ** 3
               for t in (k / 360 * math.pi for k in range(1, 360)))
    out.update(pmax=pmax, K0=K0, pm=F / (B * D))
    return out


def _journal(v):
    D, BD, psi, n, F, Tin = v["D"], v["BD"], v["psi"], v["n"], v["F"], v["Tin"]
    _req(D > 0 and 0.2 <= BD <= 1.5 and psi > 0 and n > 0 and F > 0, "Kısa yatak: B/D 0,2…1,5; çap, boşluk, devir ve yük > 0",
         "Short bearing: B/D 0.2…1.5; diameter, clearance, speed and load > 0")
    vg = min(VG, key=lambda k: abs(k - v["vg"]))
    lin = LININGS[_pick(LININGS, v["lin"])]
    r = journal_solve(D, BD, psi, n, F, vg, Tin)
    hlim = (v["RzW"] + v["RzB"]) * 1e-6 + 2e-6 + D * 1e-6 * 0.01
    lo, hi = 0.5, n * 4
    for _ in range(30):
        m = math.sqrt(lo * hi)
        if journal_solve(D, BD, psi, m, F, vg, Tin)["hmin"] > hlim:
            hi = m
        else:
            lo = m
    curve = []
    for k in range(25):                                                   # Stribeck / film eğrileri
        nn = hi * 0.25 * (max(4 * n, 8 * hi) / (hi * 0.25)) ** (k / 24)
        s = journal_solve(D, BD, psi, nn, F, vg, Tin)
        curve.append((nn, s["mu"], s["hmin"] * 1e6, s["e"], s["beta"]))
    Tout = Tin + r["dT"]
    return {"pm": r["pm"] / 1e6, "pmax": r["pmax"] / 1e6, "So": r["So"], "e": r["e"], "beta": math.degrees(r["beta"]),
            "hmin": r["hmin"] * 1e6, "hlim": hlim * 1e6, "c": r["c"] * 1e6, "mu": r["mu"], "Pf": r["Pf"],
            "Q": r["Q"] * 60000, "dT": r["dT"], "Tout": Tout, "eta": r["eta"] * 1000, "Te": r["Te"], "U": r["U"], "ntr": hi,
            "Sn": n / hi, "plim": lin[1], "Tlim": lin[2], "Sp": lin[1] / (r["pm"] / 1e6), "K0": r["K0"], "Bm": r["B"],
            "curve": curve, "state": (("hidrodinamik", "hydrodynamic") if n > 3 * hi else
                                     ("geçişe yakın", "near transition") if n > hi else ("karma sürtünme", "mixed friction"))}


JOURNAL = Calc(
    id="journal_bearing", module="elem",
    name=("Radyal kaymalı yatak", "Hydrodynamic journal bearing"),
    desc=("Kısa yatak (Ocvirk) çözümü: Sommerfeld sayısı, bağıl eksantriklik, konum açısı, en küçük film kalınlığı, "
          "sürtünme, yağ debisi; Walther viskozitesiyle ısıl denge ve karma sürtünmeye geçiş devri.",
          "Short-bearing (Ocvirk) solution: Sommerfeld number, relative eccentricity, attitude angle, minimum film thickness, "
          "friction, oil flow; thermal balance with Walther viscosity and the transition speed to mixed friction."),
    inputs=[
        In("D", "D", ("muylu çapı", "journal diameter"), "mm", 80, 5, 1000, 0, 5),
        In("BD", "B/D", ("genişlik oranı", "width ratio"), "", 0.6, 0.2, 1.5, 2, 0.05),
        In("psi", "ψ", ("bağıl boşluk", "relative clearance"), "‰", 1.3, 0.3, 5, 2, 0.1),
        In("n", "n", ("devir", "speed"), "d/dk", 1500, 1, 1e5, 0, 50),
        In("F", "F", ("radyal yük", "radial load"), "kN", 12, 0.01, 1e4, 2, 1),
        In("vg", "", ("yağ sınıfı", "oil grade"), "", 68, 32, 220, 0, 1, tuple((k, f"ISO VG {k}") for k in VG)),
        In("Tin", "t_g", ("yağ giriş sıcaklığı", "oil inlet temperature"), "°C", 45, 10, 120, 0, 1),
        In("RzW", "Rz_M", ("muylu pürüzlülüğü", "journal roughness"), "µm", 2, 0.2, 20, 1, 0.5),
        In("RzB", "Rz_Y", ("yatak pürüzlülüğü", "bearing roughness"), "µm", 3, 0.2, 20, 1, 0.5),
        In("lin", "", ("yatak malzemesi", "lining"), "", 1, 1, 4, 0, 1, tuple((i + 1, m[0]) for i, m in enumerate(LININGS))),
    ],
    outputs=[
        Out("pm", "p̄", ("ortalama basınç", "mean pressure"), "MPa", "F / (B·D)"),
        Out("pmax", "p_maks", ("en büyük film basıncı", "peak film pressure"), "MPa", "Ocvirk, orta düzlem"),
        Out("So", "So", ("Sommerfeld sayısı", "Sommerfeld number"), "", "F·ψ² / (B·D·η·ω)"),
        Out("e", "ε", ("bağıl eksantriklik", "relative eccentricity"), "", "So(ε) = So"),
        Out("beta", "β", ("konum açısı", "attitude angle"), "°", "atan(π·√(1 − ε²) / 4ε)"),
        Out("hmin", "h₀", ("en küçük film kalınlığı", "minimum film thickness"), "µm", "c·(1 − ε)"),
        Out("hlim", "h_sın", ("sınır film kalınlığı", "limiting film thickness"), "µm", "Rz_M + Rz_Y + 2 µm + 0,01‰·D"),
        Out("c", "c", ("radyal boşluk", "radial clearance"), "µm", "ψ·D / 2"),
        Out("mu", "μ", ("sürtünme katsayısı", "friction coefficient"), "", "π·ψ / (So·√(1 − ε²)) + ψ·ε·sinβ / 2"),
        Out("Pf", "P_f", ("sürtünme gücü", "friction power"), "W", "μ·F·U"),
        Out("Q", "Q", ("yağ debisi", "oil flow"), "L/dk", "U·c·B·(ε + 0,15)"),
        Out("dT", "Δt", ("yağ sıcaklık artışı", "oil temperature rise"), "K", "0,8·P_f / (ρ·c_p·Q)"),
        Out("Tout", "t_ç", ("yağ çıkış sıcaklığı", "oil outlet temperature"), "°C", "t_g + Δt"),
        Out("eta", "η", ("efektif viskozite", "effective viscosity"), "mPa·s", "Walther, t_g + Δt/2"),
        Out("U", "U", ("çevresel hız", "surface speed"), "m/s", "ω·D / 2"),
        Out("ntr", "n_g", ("geçiş devri", "transition speed"), "d/dk", "h₀(n_g) = h_sın"),
        Out("Sn", "", ("devir / geçiş devri", "speed / transition"), "", "≥ 3 önerilir"),
        Out("state", "", ("sürtünme durumu", "lubrication regime"), "", ""),
        Out("plim", "p_em", ("malzeme basınç sınırı", "lining pressure limit"), "MPa", "yatak malzemesi"),
        Out("Sp", "", ("basınç emniyeti", "pressure safety"), "", "p_em / p̄"),
    ],
    fn=_journal,
)


# ================================================================ volan
FW_MATS = [(("Lamel grafitli dökme demir GJL-250", "Grey cast iron GJL-250"), 7200, 30),
           (("Küresel grafitli GJS-500", "Ductile iron GJS-500"), 7100, 45),
           (("Dökme çelik GS-45", "Cast steel GS-45"), 7850, 55),
           (("Dövme çelik C45", "Forged steel C45"), 7850, 90)]


def engine_torque(z, N=720):
    """Dört zamanlı z silindirli motorun gaz momenti şekli (ortalama 1), θ = 0…720° (N nokta). Ataletler ihmal."""
    eps, kap, lam, pr = 10.0, 1.32, 0.28, 3.2
    Vc = 1 / (eps - 1)
    x = lambda t: ((1 - math.cos(t)) + (1 - math.sqrt(1 - lam * lam * math.sin(t) ** 2)) / lam) / 2
    V = lambda t: Vc + x(t)
    V180 = V(math.pi)
    p2 = 0.9 * (V180 / Vc) ** kap
    one = []
    for k in range(N):
        t = 4 * math.pi * k / N
        if t < math.pi:
            p = 0.9
        elif t < 2 * math.pi:
            p = 0.9 * (V180 / V(t)) ** kap
        elif t < 3 * math.pi:
            p = p2 * pr * (Vc / V(t)) ** kap
        else:
            p = 1.15
        s = math.sin(t)
        one.append((p - 1.0) * s * (1 + lam * math.cos(t) / math.sqrt(1 - lam * lam * s * s)))
    tot = [sum(one[(k + j * N // z) % N] for j in range(z)) for k in range(N)]
    m = sum(tot) / N
    return [y / m for y in tot]


def _flywheel(v):
    z = int(round(v["z"]))
    P, n, dlt, Dm, b = v["P"], v["n"], v["delta"], v["Dm"], v["b"]
    _req(P > 0 and n > 0 and 0 < dlt < 0.5 and Dm > 0 and b > 0, "Güç, devir, ölçüler > 0; 0 < δ < 0,5",
         "Power, speed, sizes > 0; 0 < δ < 0.5")
    _, rho, vmax = FW_MATS[_pick(FW_MATS, v["mat"])]
    om = 2 * math.pi * n / 60
    Tm = P * 1e3 / om
    N = 720
    shape = engine_torque(z, N)
    dth = 4 * math.pi / N
    cum, acc = [], 0.0
    for y in shape:
        cum.append(acc)
        acc += (y - 1) * Tm * dth
    dE = max(cum) - min(cum)
    Wc = Tm * 4 * math.pi
    I = dE / (dlt * om * om)
    R = Dm / 2000
    m_rim = 0.9 * I / (R * R)
    t = m_rim / (rho * math.pi * Dm / 1000 * b / 1000) * 1000              # mm
    vr = om * R
    return {"Tm": Tm, "Tpk": max(shape) * Tm, "dE": dE, "Ce": dE / Wc, "Wc": Wc, "I": I, "m": m_rim, "t": t, "v": vr,
            "vmax": vmax, "Sv": vmax / vr, "sig": rho * vr * vr / 1e6, "E": 0.5 * I * om * om / 1000,
            "nmax": n * (1 + dlt / 2), "nmin": n * (1 - dlt / 2), "shape": shape, "cum": cum, "tb": t / b}


FLYWHEEL = Calc(
    id="flywheel", module="elem",
    name=("Volan", "Flywheel"),
    desc=("Dört zamanlı motorun gaz momenti eğrisinden (sıkıştırma ve genişleme politropik, ataletler ihmal) en büyük enerji "
          "dalgalanması ΔE; istenen düzgünsüzlük derecesi δ için gereken atalet momenti, jant kütlesi ve kalınlığı "
          "(ataletin %90'ı jantta), çevresel hız ve jant gerilmesi ρ·v².",
          "Maximum energy fluctuation ΔE from the gas torque curve of a four-stroke engine (polytropic compression and "
          "expansion, inertia forces neglected); inertia, rim mass and thickness (90 % of inertia in the rim) for the "
          "required coefficient of speed fluctuation δ, rim speed and hoop stress ρ·v²."),
    inputs=[
        In("z", "z", ("silindir sayısı (4 zamanlı)", "cylinders (four-stroke)"), "", 1, 1, 6, 0, 1,
           ((1, "1"), (2, "2"), (3, "3"), (4, "4"), (6, "6"))),
        In("P", "P", ("ortalama güç", "mean power"), "kW", 5, 0.01, 1e5, 2, 1),
        In("n", "n", ("ortalama devir", "mean speed"), "d/dk", 1500, 10, 2e4, 0, 50),
        In("delta", "δ", ("düzgünsüzlük derecesi", "coefficient of fluctuation"), "", 0.03, 0.001, 0.4, 3, 0.005),
        In("Dm", "D_m", ("jant ortalama çapı", "rim mean diameter"), "mm", 380, 20, 5000, 0, 10),
        In("b", "b", ("jant genişliği", "rim width"), "mm", 60, 2, 2000, 0, 5),
        In("mat", "", ("malzeme", "material"), "", 2, 1, 4, 0, 1, tuple((i + 1, m[0]) for i, m in enumerate(FW_MATS))),
    ],
    outputs=[
        Out("Tm", "T_m", ("ortalama moment", "mean torque"), "N·m", "P / ω"),
        Out("Tpk", "T_maks", ("en büyük gaz momenti", "peak gas torque"), "N·m", "eğriden"),
        Out("Wc", "W_ç", ("çevrim işi", "work per cycle"), "J", "T_m·4π"),
        Out("dE", "ΔE", ("en büyük enerji dalgalanması", "max. energy fluctuation"), "J", "∫(T − T_m) dθ, maks − min"),
        Out("Ce", "C_E", ("enerji dalgalanma katsayısı", "energy fluctuation coefficient"), "", "ΔE / W_ç"),
        Out("I", "J", ("gereken atalet momenti", "required inertia"), "kg·m²", "ΔE / (δ·ω²)"),
        Out("m", "m_j", ("jant kütlesi", "rim mass"), "kg", "0,9·J / (D_m/2)²"),
        Out("t", "t", ("jant kalınlığı", "rim thickness"), "mm", "m_j / (ρ·π·D_m·b)"),
        Out("v", "v", ("jant çevresel hızı", "rim speed"), "m/s", "ω·D_m / 2"),
        Out("vmax", "v_em", ("izin verilen çevresel hız", "allowable rim speed"), "m/s", "malzeme"),
        Out("Sv", "", ("hız emniyeti", "speed safety"), "", "v_em / v"),
        Out("sig", "σ_t", ("jant teğetsel gerilmesi", "rim hoop stress"), "MPa", "ρ·v²"),
        Out("E", "E", ("depolanan kinetik enerji", "stored kinetic energy"), "kJ", "J·ω² / 2"),
        Out("nmax", "n_maks", ("en yüksek devir", "max. speed"), "d/dk", "n·(1 + δ/2)"),
        Out("nmin", "n_min", ("en düşük devir", "min. speed"), "d/dk", "n·(1 − δ/2)"),
    ],
    fn=_flywheel,
)

CALCS = [SPRING, KEY, FIT, JOURNAL, FLYWHEEL, ISO286]
