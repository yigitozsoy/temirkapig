"""Mukavemet: kiriş (üç mesnet tipi, tekil + yayılı yük, kesit seçimi), burkulma (Euler / Johnson), burulma,
düzlem gerilme (Mohr dairesi, von Mises / Tresca) ve basınçlı kap (ince cidar + Lamé).

Kesitler: dikdörtgen, dolu daire, boru ve IPE (EN 10365 tablo değerleri). Kirişte eğilme güçlü eksende;
burkulmada zayıf eksen (I_min) kullanılır."""
import math

from .base import Calc, CalcError, In, Out

SHAPES = ((1, ("dikdörtgen", "rectangle")), (2, ("dolu daire", "solid round")), (3, ("boru", "tube")),
          (4, ("I profil (IPE)", "I-beam (IPE)")))

# IPE: ad, h, b, t_w, t_f (mm), A (cm²), I_y, I_z (cm⁴)
IPE = [
    ("IPE 80", 80, 46, 3.8, 5.2, 7.64, 80.1, 8.49), ("IPE 100", 100, 55, 4.1, 5.7, 10.3, 171, 15.9),
    ("IPE 120", 120, 64, 4.4, 6.3, 13.2, 318, 27.7), ("IPE 140", 140, 73, 4.7, 6.9, 16.4, 541, 44.9),
    ("IPE 160", 160, 82, 5.0, 7.4, 20.1, 869, 68.3), ("IPE 180", 180, 91, 5.3, 8.0, 23.9, 1317, 101),
    ("IPE 200", 200, 100, 5.6, 8.5, 28.5, 1943, 142), ("IPE 220", 220, 110, 5.9, 9.2, 33.4, 2772, 205),
    ("IPE 240", 240, 120, 6.2, 9.8, 39.1, 3892, 284), ("IPE 270", 270, 135, 6.6, 10.2, 45.9, 5790, 420),
    ("IPE 300", 300, 150, 7.1, 10.7, 53.8, 8356, 604), ("IPE 330", 330, 160, 7.5, 11.5, 62.6, 11770, 788),
    ("IPE 360", 360, 170, 8.0, 12.7, 72.7, 16270, 1043), ("IPE 400", 400, 180, 8.6, 13.5, 84.5, 23130, 1318),
    ("IPE 450", 450, 190, 9.4, 14.6, 98.8, 33740, 1676), ("IPE 500", 500, 200, 10.2, 16.0, 116, 48200, 2142),
]
IPE_CHOICES = tuple((k + 1, row[0]) for k, row in enumerate(IPE))


def _is(*shapes):
    return lambda v: round(v["shape"]) in shapes


def section_inputs(shape=4, b=60, h=120, d=60, t=5, ipe=7):
    return [
        In("shape", "", ("kesit", "section"), "", shape, choices=SHAPES),
        In("b", "b", ("kesit genişliği", "width"), "mm", b, 1, 5000, 1, 5, show=_is(1)),
        In("h", "h", ("kesit yüksekliği", "height"), "mm", h, 1, 5000, 1, 5, show=_is(1)),
        In("d", "D", ("dış çap", "outer diameter"), "mm", d, 1, 5000, 1, 5, show=_is(2, 3)),
        In("t", "t", ("et kalınlığı", "wall thickness"), "mm", t, 0.1, 500, 2, 0.5, show=_is(3)),
        In("ipe", "", ("profil", "profile"), "", ipe, choices=IPE_CHOICES, show=_is(4)),
    ]


def section(v):
    """Kesit özellikleri (mm, mm², mm⁴): A, I (güçlü eksen), Imin, c (en uzak lif), shear (τ_max = shear·V)."""
    s = round(v["shape"])
    if s == 1:
        b, h = v["b"], v["h"]
        if b <= 0 or h <= 0:
            raise CalcError("Kesit ölçüleri pozitif olmalı", "Section dimensions must be positive")
        A, I, Imin = b * h, b * h ** 3 / 12, min(b * h ** 3, h * b ** 3) / 12
        return {"A": A, "I": I, "Imin": Imin, "c": h / 2, "shear": 1.5 / A, "H": h, "B": b, "name": f"{b:g} × {h:g}"}
    if s == 2:
        d = v["d"]
        A, I = math.pi * d ** 2 / 4, math.pi * d ** 4 / 64
        return {"A": A, "I": I, "Imin": I, "c": d / 2, "shear": 4 / 3 / A, "H": d, "B": d, "name": f"Ø{d:g}"}
    if s == 3:
        D, t = v["d"], v["t"]
        if not 0 < t < D / 2:
            raise CalcError("Et kalınlığı dış çapın yarısından küçük olmalı", "Wall thickness must be less than D/2")
        di = D - 2 * t
        A, I = math.pi * (D ** 2 - di ** 2) / 4, math.pi * (D ** 4 - di ** 4) / 64
        return {"A": A, "I": I, "Imin": I, "c": D / 2, "shear": 2.0 / A, "H": D, "B": D, "di": di,
                "name": f"Ø{D:g} × {t:g}"}
    name, h, b, tw, tf, A, Iy, Iz = IPE[min(max(round(v["ipe"]), 1), len(IPE)) - 1]
    return {"A": A * 100, "I": Iy * 1e4, "Imin": Iz * 1e4, "c": h / 2, "shear": 1 / (h * tw), "H": h, "B": b,
            "tw": tw, "tf": tf, "name": name}


# ================================================================ kiriş
SUPPORTS = ((1, ("basit mesnetli", "simply supported")), (2, ("konsol (sol ucu ankastre)", "cantilever (fixed left)")),
            (3, ("iki ucu ankastre", "fixed both ends")))


def beam_curves(v, n=401):
    """Kesme, moment ve sehim eğrileri (x m, V N, M N·m, y m aşağı +); tepkiler. Süperpozisyon (tekil + yayılı)."""
    sup = round(v["support"])
    L, P, a, q = v["L"], v["F"] * 1000, v["a"], v["q"] * 1000
    sec = section(v)
    EI = v["E"] * 1e9 * sec["I"] * 1e-12
    if L <= 0 or EI <= 0:
        raise CalcError("Açıklık ve rijitlik pozitif olmalı", "Span and stiffness must be positive")
    if not 0 <= a <= L:
        raise CalcError("Tekil yükün konumu 0 ile L arasında olmalı", "Point load position must be between 0 and L")
    b = L - a
    if sup == 1:
        MA, MB, RA = 0.0, 0.0, P * b / L + q * L / 2
    elif sup == 2:
        RA, MA, MB = P + q * L, -(P * a + q * L ** 2 / 2), 0.0
    else:
        MA = -(P * a * b ** 2 / L ** 2 + q * L ** 2 / 12)
        MB = -(P * a ** 2 * b / L ** 2 + q * L ** 2 / 12)
        RA = P * b ** 2 * (3 * a + b) / L ** 3 + q * L / 2
    RB = P + q * L - RA
    xs, V, Mm, Y = [], [], [], []
    grid = sorted(set([L * k / (n - 1) for k in range(n)] + [a]))     # tekil yükün yeri ızgarada (M_max orada)
    for x in grid:
        xs.append(x)
        V.append(RA - (P if x > a else 0.0) - q * x)
        Mm.append(MA + RA * x - P * max(0.0, x - a) - q * x * x / 2)
        if sup == 1:
            yp = (P * b * x * (L * L - b * b - x * x) / (6 * L * EI) if x <= a
                  else P * a * (L - x) * (L * L - a * a - (L - x) ** 2) / (6 * L * EI))
            yq = q * x * (L ** 3 - 2 * L * x * x + x ** 3) / (24 * EI)
        elif sup == 2:
            yp = P * x * x * (3 * a - x) / (6 * EI) if x <= a else P * a * a * (3 * x - a) / (6 * EI)
            yq = q * x * x * (6 * L * L - 4 * L * x + x * x) / (24 * EI)
        else:
            if x <= a:
                yp = P * b * b * x * x * (3 * a * L - 3 * a * x - b * x) / (6 * EI * L ** 3)
            else:
                u = L - x
                yp = P * a * a * u * u * (3 * b * L - 3 * b * u - a * u) / (6 * EI * L ** 3)
            yq = q * x * x * (L - x) ** 2 / (24 * EI)
        Y.append(yp + yq)
    return {"x": xs, "V": V, "M": Mm, "y": Y, "RA": RA, "RB": RB, "MA": MA, "MB": MB, "sec": sec}


def _beam(v):
    cv = beam_curves(v)
    sec = cv["sec"]
    iM = max(range(len(cv["M"])), key=lambda k: abs(cv["M"][k]))
    iy = max(range(len(cv["y"])), key=lambda k: abs(cv["y"][k]))
    Mmax, Vmax = cv["M"][iM], max(abs(x) for x in cv["V"])
    sigma = abs(Mmax) * 1000 * sec["c"] / sec["I"]                # N·mm · mm / mm⁴ = MPa
    dmax = cv["y"][iy] * 1000
    inf = float("inf")
    return {"sec": sec["name"], "A": sec["A"] / 100, "I": sec["I"] / 1e4, "W": sec["I"] / sec["c"] / 1000,
            "RA": cv["RA"] / 1000, "RB": cv["RB"] / 1000, "MA": cv["MA"] / 1000, "MB": cv["MB"] / 1000,
            "Vmax": Vmax / 1000, "Mmax": abs(Mmax) / 1000, "xM": cv["x"][iM],
            "sigma": sigma, "tau": Vmax * sec["shear"], "S": v["Re"] / sigma if sigma > 0 else inf,
            "delta": abs(dmax), "xd": cv["x"][iy], "Lr": v["L"] * 1000 / abs(dmax) if dmax else inf, "curves": cv}


BEAM = Calc(
    id="beam", module="strength",
    name=("Kiriş: mesnet ve yük tipleri", "Beam: supports and loads"),
    desc=("Basit mesnetli, konsol ya da iki ucu ankastre prizmatik kiriş; istenen yerde tekil yük ve tüm boyca yayılı "
          "yük. Mesnet tepkileri, kesme kuvveti ve eğilme momenti diyagramları, sehim eğrisi, eğilme ve kayma "
          "gerilmesi (doğrusal elastik, süperpozisyon).",
          "Simply supported, cantilever or fixed-fixed prismatic beam with a point load anywhere and a full-length "
          "uniform load. Reactions, shear and bending moment diagrams, deflection curve, bending and shear stress "
          "(linear elastic, superposition)."),
    inputs=[
        In("support", "", ("mesnet", "supports"), "", 1, choices=SUPPORTS),
        In("L", "L", ("açıklık", "span"), "m", 3, 0.01, 1000, 3, 0.1),
        In("F", "F", ("tekil yük", "point load"), "kN", 10, 0, 1e6, 2, 1),
        In("a", "a", ("tekil yükün konumu (soldan)", "point load position (from left)"), "m", 1.5, 0, 1000, 3, 0.1),
        In("q", "q", ("yayılı yük", "distributed load"), "kN/m", 2, 0, 1e6, 2, 0.5),
    ] + section_inputs() + [
        In("E", "E", ("elastisite modülü", "Young's modulus"), "GPa", 210, 0.1, 2000, 1, 1),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 235, 1, 5000, 0, 5),
    ],
    outputs=[
        Out("sec", "", ("kesit", "section")),
        Out("A", "A", ("kesit alanı", "area"), "cm²"),
        Out("I", "I", ("atalet momenti", "second moment of area"), "cm⁴"),
        Out("W", "W", ("mukavemet momenti", "section modulus"), "cm³", "I / c"),
        Out("RA", "R_A", ("sol mesnet tepkisi", "left reaction"), "kN", "ΣF = 0, ΣM = 0"),
        Out("RB", "R_B", ("sağ mesnet tepkisi", "right reaction"), "kN", "F + q·L − R_A"),
        Out("MA", "M_A", ("sol uç momenti", "left end moment"), "kN·m"),
        Out("MB", "M_B", ("sağ uç momenti", "right end moment"), "kN·m"),
        Out("Vmax", "V_max", ("en büyük kesme kuvveti", "max shear force"), "kN", "V(x) = R_A − F·⟨x − a⟩⁰ − q·x"),
        Out("Mmax", "M_max", ("en büyük eğilme momenti", "max bending moment"), "kN·m",
            "M(x) = M_A + R_A·x − F·⟨x − a⟩ − q·x²/2"),
        Out("xM", "x_M", ("en büyük momentin yeri", "location of max moment"), "m"),
        Out("sigma", "σ_max", ("en büyük eğilme gerilmesi", "max bending stress"), "MPa", "M_max / W"),
        Out("tau", "τ_max", ("en büyük kayma gerilmesi", "max shear stress"), "MPa", "k·V_max / A"),
        Out("S", "S", ("akmaya karşı güvenlik", "safety against yield"), "", "R_e / σ_max"),
        Out("delta", "δ_max", ("en büyük sehim", "max deflection"), "mm", "E·I·y'' = −M(x)"),
        Out("xd", "x_δ", ("en büyük sehimin yeri", "location of max deflection"), "m"),
        Out("Lr", "L/δ", ("sehim oranı", "span / deflection"), "", "L / δ_max"),
    ],
    fn=_beam,
)


# ================================================================ burkulma
ENDS = ((1, ("iki ucu mafsallı (K = 1)", "pinned–pinned (K = 1)")),
        (2, ("ankastre – serbest (K = 2)", "fixed–free (K = 2)")),
        (3, ("ankastre – mafsallı (K = 0,7)", "fixed–pinned (K = 0.7)")),
        (4, ("iki ucu ankastre (K = 0,5)", "fixed–fixed (K = 0.5)")))
K_END = {1: 1.0, 2: 2.0, 3: 0.7, 4: 0.5}


def _column(v):
    sec = section(v)
    K = K_END[round(v["ends"])]
    L, E, Re, F = v["L"] * 1000, v["E"] * 1000, v["Re"], v["F"] * 1000
    if L <= 0 or E <= 0 or Re <= 0:
        raise CalcError("Boy, elastisite modülü ve akma dayanımı pozitif olmalı",
                        "Length, modulus and yield strength must be positive")
    A, Imin = sec["A"], sec["Imin"]
    i = math.sqrt(Imin / A)
    lam = K * L / i
    lam1 = math.pi * math.sqrt(2 * E / Re)                  # Euler – Johnson geçişi
    if lam >= lam1:
        sk, regime = math.pi ** 2 * E / lam ** 2, ("elastik burkulma (Euler)", "elastic buckling (Euler)")
    else:
        sk = Re - (Re * lam / (2 * math.pi)) ** 2 / E
        regime = ("elastik olmayan (Johnson parabolü)", "inelastic (Johnson parabola)")
    Fk = sk * A
    return {"sec": sec["name"], "A": A / 100, "Imin": Imin / 1e4, "i": i, "K": K, "Le": K * L / 1000, "lam": lam,
            "lam1": lam1, "regime": regime, "sk": sk, "Fk": Fk / 1000, "sigma": F / A,
            "Sk": Fk / F if F > 0 else float("inf"), "Fem": Fk / v["Sreq"] / 1000}


COLUMN = Calc(
    id="column", module="strength",
    name=("Burkulma (Euler, Johnson)", "Column buckling (Euler, Johnson)"),
    desc=("Eksenel basıya çalışan çubukta burkulma: uç bağlantısına göre burkulma boyu, narinlik derecesi, Euler "
          "(elastik) ya da Johnson parabolü (elastik olmayan) ile kritik gerilme ve yük; zayıf eksen alınır.",
          "Buckling of an axially compressed member: effective length from end conditions, slenderness, critical "
          "stress and load by Euler (elastic) or the Johnson parabola (inelastic); weak axis governs."),
    inputs=[
        In("ends", "", ("uç bağlantısı", "end conditions"), "", 1, choices=ENDS),
        In("L", "L", ("çubuk boyu", "length"), "m", 2.5, 0.01, 1000, 3, 0.1),
        In("F", "F", ("eksenel basma yükü", "axial load"), "kN", 50, 0, 1e6, 2, 5),
    ] + section_inputs(shape=3, d=76.1, t=4) + [
        In("E", "E", ("elastisite modülü", "Young's modulus"), "GPa", 210, 0.1, 2000, 1, 1),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 235, 1, 5000, 0, 5),
        In("Sreq", "S_k", ("istenen burkulma güvenliği", "required buckling safety"), "", 3, 1, 10, 2, 0.5),
    ],
    outputs=[
        Out("sec", "", ("kesit", "section")),
        Out("A", "A", ("kesit alanı", "area"), "cm²"),
        Out("Imin", "I_min", ("en küçük atalet momenti", "minimum second moment"), "cm⁴"),
        Out("i", "i", ("atalet yarıçapı", "radius of gyration"), "mm", "√(I_min / A)"),
        Out("K", "K", ("burkulma boyu katsayısı", "effective length factor"), ""),
        Out("Le", "L_k", ("burkulma boyu", "effective length"), "m", "K·L"),
        Out("lam", "λ", ("narinlik derecesi", "slenderness ratio"), "", "L_k / i"),
        Out("lam1", "λ₁", ("Euler sınırı", "Euler limit"), "", "π·√(2E / R_e)"),
        Out("regime", "", ("burkulma bölgesi", "buckling regime"), "", "λ ≥ λ₁: Euler"),
        Out("sk", "σ_k", ("kritik gerilme", "critical stress"), "MPa", "π²E / λ²  ya da  R_e − (R_e·λ / 2π)² / E"),
        Out("Fk", "F_k", ("kritik burkulma yükü", "critical load"), "kN", "σ_k·A"),
        Out("sigma", "σ", ("basma gerilmesi", "compressive stress"), "MPa", "F / A"),
        Out("Sk", "S", ("burkulma güvenliği", "buckling safety"), "", "F_k / F"),
        Out("Fem", "F_em", ("izin verilen yük", "allowable load"), "kN", "F_k / S_k"),
    ],
    fn=_column,
)


# ================================================================ burulma
def _torsion(v):
    T, D, d, L = v["T"], v["D"], v["d"], v["L"]
    if D <= 0 or not 0 <= d < D:
        raise CalcError("İç çap dış çaptan küçük olmalı", "Inner diameter must be smaller than outer")
    Ip = math.pi * (D ** 4 - d ** 4) / 32                     # mm⁴
    Wp = Ip / (D / 2)
    tau = T * 1000 / Wp
    phi = T * L / (v["G"] * 1e9 * Ip * 1e-12)
    tau_y = 0.577 * v["Re"]                                   # von Mises kayma akması
    k = d / D
    Dreq = (16 * T * 1000 * v["Sreq"] / (math.pi * tau_y * (1 - k ** 4))) ** (1 / 3)
    return {"Ip": Ip / 1e4, "Wp": Wp / 1000, "tau": tau, "phi": math.degrees(phi),
            "phi_m": math.degrees(phi) / L if L > 0 else 0.0, "tauy": tau_y,
            "S": tau_y / tau if tau > 0 else float("inf"), "Dreq": Dreq, "P": T * v["n"] * 2 * math.pi / 60 / 1000}


TORSION = Calc(
    id="torsion", module="strength",
    name=("Burulma: dolu ve içi boş mil", "Torsion: solid and hollow shaft"),
    desc=("Dairesel kesitli milde burulma: polar atalet ve mukavemet momenti, en büyük kayma gerilmesi, burulma açısı, "
          "akmaya karşı güvenlik (τ_A = 0,577·R_e) ve hedef güvenlik için gereken dış çap.",
          "Torsion of a circular shaft: polar moment and section modulus, maximum shear stress, angle of twist, safety "
          "against yield (τ_y = 0.577·R_e) and the outer diameter needed for the target safety."),
    inputs=[
        In("T", "M_b", ("burulma momenti", "torque"), "N·m", 500, 0, 1e9, 1, 10),
        In("n", "n", ("devir (güç için)", "speed (for power)"), "d/dk", 1450, 0, 1e6, 0, 10),
        In("D", "D", ("dış çap", "outer diameter"), "mm", 40, 1, 5000, 2, 1),
        In("d", "d", ("iç çap (dolu = 0)", "inner diameter (solid = 0)"), "mm", 0, 0, 5000, 2, 1),
        In("L", "L", ("mil boyu", "shaft length"), "m", 1, 0.001, 1000, 3, 0.1),
        In("G", "G", ("kayma modülü", "shear modulus"), "GPa", 80, 1, 500, 1, 1),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 350, 1, 5000, 0, 5),
        In("Sreq", "S", ("hedef güvenlik", "target safety"), "", 2, 1, 10, 2, 0.5),
    ],
    outputs=[
        Out("Ip", "I_p", ("polar atalet momenti", "polar moment"), "cm⁴", "π(D⁴ − d⁴) / 32"),
        Out("Wp", "W_p", ("polar mukavemet momenti", "polar section modulus"), "cm³", "2·I_p / D"),
        Out("tau", "τ_max", ("en büyük kayma gerilmesi", "max shear stress"), "MPa", "M_b / W_p"),
        Out("phi", "φ", ("burulma açısı", "angle of twist"), "°", "M_b·L / (G·I_p)"),
        Out("phi_m", "φ'", ("metre başına burulma", "twist per metre"), "°/m", "φ / L"),
        Out("tauy", "τ_A", ("kayma akma dayanımı", "shear yield strength"), "MPa", "0,577·R_e"),
        Out("S", "S", ("akmaya karşı güvenlik", "safety against yield"), "", "τ_A / τ_max"),
        Out("Dreq", "D_gr", ("hedef güvenlik için dış çap", "outer diameter for target"), "mm",
            "∛(16·M_b·S / (π·τ_A·(1 − k⁴)))"),
        Out("P", "P", ("iletilen güç", "power"), "kW", "M_b·ω"),
    ],
    fn=_torsion,
)


# ================================================================ düzlem gerilme (Mohr)
def _mohr(v):
    sx, sy, txy, Re = v["sx"], v["sy"], v["txy"], v["Re"]
    c = (sx + sy) / 2
    R = math.hypot((sx - sy) / 2, txy)
    s1, s2 = c + R, c - R
    tabs = max(abs(s1), abs(s2), abs(s1 - s2)) / 2
    vm = math.sqrt(sx * sx - sx * sy + sy * sy + 3 * txy * txy)
    inf = float("inf")
    return {"c": c, "R": R, "s1": s1, "s2": s2, "tp": 0.5 * math.degrees(math.atan2(2 * txy, sx - sy)), "tmax": R,
            "tabs": tabs, "vm": vm, "tr": 2 * tabs, "S": Re / vm if vm > 0 else inf,
            "Str": Re / (2 * tabs) if tabs > 0 else inf}


MOHR = Calc(
    id="combined", module="strength",
    name=("Düzlem gerilme ve Mohr dairesi", "Plane stress and Mohr's circle"),
    desc=("Bir noktadaki düzlem gerilme durumu: asal gerilmeler ve doğrultuları, en büyük kayma gerilmesi, von Mises ve "
          "Tresca eşdeğer gerilmeleri, akmaya karşı güvenlik. Mohr dairesi ve döndürülmüş eleman çizilir.",
          "Plane stress at a point: principal stresses and directions, maximum shear stress, von Mises and Tresca "
          "equivalent stresses, safety against yield. Mohr's circle and the rotated element are drawn."),
    inputs=[
        In("sx", "σ_x", ("x yönünde normal gerilme", "normal stress x"), "MPa", 80, -1e5, 1e5, 2, 5),
        In("sy", "σ_y", ("y yönünde normal gerilme", "normal stress y"), "MPa", -20, -1e5, 1e5, 2, 5),
        In("txy", "τ_xy", ("kayma gerilmesi", "shear stress"), "MPa", 40, -1e5, 1e5, 2, 5),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 350, 1, 5000, 0, 5),
    ],
    outputs=[
        Out("c", "σ_ort", ("daire merkezi", "circle centre"), "MPa", "(σ_x + σ_y) / 2"),
        Out("R", "R", ("daire yarıçapı", "circle radius"), "MPa", "√(((σ_x − σ_y)/2)² + τ_xy²)"),
        Out("s1", "σ₁", ("en büyük asal gerilme", "major principal stress"), "MPa", "σ_ort + R"),
        Out("s2", "σ₂", ("en küçük asal gerilme", "minor principal stress"), "MPa", "σ_ort − R"),
        Out("tp", "θ_p", ("asal doğrultu açısı", "principal angle"), "°", "½·atan(2τ_xy / (σ_x − σ_y))"),
        Out("tmax", "τ_max", ("düzlem içi en büyük kayma", "max in-plane shear"), "MPa", "R"),
        Out("tabs", "τ_mut", ("mutlak en büyük kayma", "absolute max shear"), "MPa", "max(|σ₁|, |σ₂|, |σ₁ − σ₂|) / 2"),
        Out("vm", "σ_vM", ("von Mises eşdeğer gerilmesi", "von Mises stress"), "MPa",
            "√(σ_x² − σ_x·σ_y + σ_y² + 3τ_xy²)"),
        Out("tr", "σ_Tr", ("Tresca eşdeğer gerilmesi", "Tresca stress"), "MPa", "2·τ_mut"),
        Out("S", "S", ("güvenlik (von Mises)", "safety (von Mises)"), "", "R_e / σ_vM"),
        Out("Str", "S_Tr", ("güvenlik (Tresca)", "safety (Tresca)"), "", "R_e / σ_Tr"),
    ],
    fn=_mohr,
)


# ================================================================ basınçlı kap
def _vessel(v):
    p = v["p"] / 10                                            # bar → MPa
    Di, t, z, Re, S = v["Di"], v["t"], v["z"], v["Re"], v["Sreq"]
    if Di <= 0 or t <= 0:
        raise CalcError("Çap ve et kalınlığı pozitif olmalı", "Diameter and wall thickness must be positive")
    ri, ro = Di / 2, Di / 2 + t
    st_l, sr_l, sa_l = p * (ro ** 2 + ri ** 2) / (ro ** 2 - ri ** 2), -p, p * ri ** 2 / (ro ** 2 - ri ** 2)
    vm = math.sqrt(0.5 * ((st_l - sr_l) ** 2 + (sr_l - sa_l) ** 2 + (sa_l - st_l) ** 2)) / z
    treq = p * Di * S / (2 * Re * z - p * S) if 2 * Re * z > p * S else float("inf")
    return {"st": p * Di / (2 * t * z), "sa": p * Di / (4 * t * z), "stl": st_l, "sr": sr_l, "vm": vm,
            "S": Re / vm if vm > 0 else float("inf"), "treq": treq, "ratio": Di / t, "pb": 2 * Re * z * t / (Di + t) * 10}


VESSEL = Calc(
    id="vessel", module="strength",
    name=("Basınçlı kap (silindirik)", "Pressure vessel (cylindrical)"),
    desc=("İç basınç altında silindirik kap: ince cidar çevresel ve eksenel gerilmeleri, Lamé ile iç çeperdeki "
          "gerilmeler ve von Mises eşdeğeri, kaynak verimiyle akmaya karşı güvenlik ve gereken et kalınlığı.",
          "Cylindrical shell under internal pressure: thin-wall hoop and axial stresses, Lamé stresses at the bore and "
          "the von Mises equivalent, safety against yield with weld efficiency and the required wall thickness."),
    inputs=[
        In("p", "p", ("iç basınç", "internal pressure"), "bar", 16, 0, 1e5, 2, 1),
        In("Di", "D_i", ("iç çap", "inner diameter"), "mm", 500, 1, 1e5, 1, 10),
        In("t", "t", ("et kalınlığı", "wall thickness"), "mm", 6, 0.1, 1000, 2, 0.5),
        In("z", "z", ("kaynak verimi", "weld efficiency"), "", 0.85, 0.3, 1, 2, 0.05),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 265, 1, 5000, 0, 5),
        In("Sreq", "S", ("hedef güvenlik", "target safety"), "", 1.5, 1, 5, 2, 0.1),
    ],
    outputs=[
        Out("st", "σ_t", ("çevresel gerilme (ince cidar)", "hoop stress (thin wall)"), "MPa", "p·D_i / (2t·z)"),
        Out("sa", "σ_a", ("eksenel gerilme (ince cidar)", "axial stress (thin wall)"), "MPa", "p·D_i / (4t·z)"),
        Out("stl", "σ_t,i", ("iç çeperde çevresel (Lamé)", "hoop at bore (Lamé)"), "MPa",
            "p·(r_d² + r_i²) / (r_d² − r_i²)"),
        Out("sr", "σ_r,i", ("iç çeperde radyal", "radial at bore"), "MPa", "−p"),
        Out("vm", "σ_vM", ("eşdeğer gerilme", "equivalent stress"), "MPa", "von Mises (Lamé) / z"),
        Out("S", "S", ("akmaya karşı güvenlik", "safety against yield"), "", "R_e / σ_vM"),
        Out("treq", "t_gr", ("gereken et kalınlığı", "required thickness"), "mm", "p·D_i·S / (2R_e·z − p·S)"),
        Out("pb", "p_A", ("akma basıncı (yaklaşık)", "yield pressure (approx.)"), "bar", "2R_e·z·t / (D_i + t)"),
        Out("ratio", "D_i/t", ("çap / et oranı", "diameter / thickness"), "", "D_i / t"),
    ],
    fn=_vessel,
)

CALCS = [BEAM, COLUMN, TORSION, MOHR, VESSEL]
