"""İmalat: talaşlı işleme (tornalama, frezeleme, delme), sac büküm ve tolerans zinciri (module="manuf").

Kesme kuvveti Kienzle bağıntısıyla: k_c = k_c1.1 · h^(−m_c) · (1 − γ₀/100) (Sandvik Coromant), F_c = k_c · A.
k_c1.1 ve m_c malzeme grubunun temsili değerleri (Sandvik Coromant / König–Klocke tabloları, h = 1 mm, γ₀ = 0);
gerçek değer malzemenin durumuna ve takım aşınmasına göre ±%20 değişebilir. Önerilen kesme hızı aralıkları kaplamalı
sert metal ve HSS takım için katalog ortalamalarıdır (yön gösterir)."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

G = 9.80665

# malzeme grubu: (ad, k_c1.1 N/mm², m_c, ISO grubu)
MATS = {
    1: (("Yapı çeliği (S235, C15)", "Structural steel (S235, C15)"), 1500, 0.25, "P"),
    2: (("Islah çeliği (C45, 42CrMo4)", "Q&T steel (C45, 42CrMo4)"), 1700, 0.25, "P"),
    3: (("Paslanmaz çelik, östenitik (1.4301)", "Stainless steel, austenitic (1.4301)"), 2000, 0.21, "M"),
    4: (("Gri dökme demir (EN-GJL-250)", "Grey cast iron (EN-GJL-250)"), 1100, 0.28, "K"),
    5: (("Alüminyum alaşımı", "Aluminium alloy"), 500, 0.25, "N"),
}
MAT_CHOICES = tuple((k, v[0]) for k, v in MATS.items())
TOOLS = ((1, ("HSS", "HSS")), (2, ("sert metal (kaplamalı)", "carbide (coated)")))
# önerilen kesme hızı v_c (m/dk): [işlem][malzeme] = ((HSS alt, üst), (sert metal alt, üst))
VC = {
    "turn": {1: ((30, 50), (180, 300)), 2: ((20, 35), (120, 220)), 3: ((12, 25), (100, 180)), 4: ((20, 35), (120, 250)),
             5: ((100, 250), (300, 1000))},
    "mill": {1: ((25, 40), (150, 280)), 2: ((18, 30), (120, 220)), 3: ((10, 20), (100, 180)), 4: ((18, 30), (120, 220)),
             5: ((80, 200), (300, 1000))},
    "drill": {1: ((20, 35), (80, 150)), 2: ((15, 25), (60, 120)), 3: ((8, 15), (40, 80)), 4: ((20, 35), (80, 140)),
              5: ((50, 100), (150, 400))},
}
# ISO 1302 pürüzlülük sınıfları: N sınıfı -> Ra üst sınırı (µm)
N_CLASS = ((1, 0.025), (2, 0.05), (3, 0.1), (4, 0.2), (5, 0.4), (6, 0.8), (7, 1.6), (8, 3.2), (9, 6.3), (10, 12.5),
           (11, 25), (12, 50))

KIENZLE = "Kienzle, O.: Die Bestimmung von Kräften und Leistungen an spanenden Werkzeugen (VDI-Z 94, 1952)"
SANDVIK = "Sandvik Coromant: Metal cutting technical guide / Formulas and definitions (tornalama, frezeleme, delme)"
KLOCKE = "Klocke, F., König, W.: Fertigungsverfahren 1, Drehen, Fräsen, Bohren (k_c1.1, m_c tabloları)"
KALPAKJIAN = "Kalpakjian, S., Schmid, S.: Manufacturing Engineering and Technology (bölüm 21–24)"


def _mat(v):
    k = min(MATS, key=lambda x: abs(x - v["mat"]))
    return k, MATS[k]


def _tool(v):
    return 1 if round(v["tool"]) == 1 else 2


def vc_range(op, v):
    k, _m = _mat(v)
    return VC[op][k][_tool(v) - 1]


def _range_txt(lo, hi):
    return (f"{lo:g}–{hi:g} m/dk", f"{lo:g}–{hi:g} m/min")


def kc(v, h):
    """Özgül kesme kuvveti (N/mm²), Kienzle + talaş açısı düzeltmesi."""
    _k, (_n, kc1, mc, _iso) = _mat(v)
    if h <= 0:
        raise CalcError("Talaş kalınlığı sıfırdan büyük olmalı", "Chip thickness must be positive")
    return kc1 * h ** (-mc) * (1 - v["gam"] / 100)


def _common(v):
    for key, tr, en in (("vc", "Kesme hızı", "Cutting speed"), ("ap", "Talaş derinliği", "Depth of cut")):
        if v[key] <= 0:
            raise CalcError(f"{tr} sıfırdan büyük olmalı", f"{en} must be positive")
    if not 0 < v["eta"] <= 1:
        raise CalcError("Tezgah verimi 0 ile 1 arasında olmalı", "Machine efficiency must be between 0 and 1")
    if not -20 <= v["gam"] <= 40:
        raise CalcError("Talaş açısı −20° … 40° arasında olmalı", "Rake angle must be between −20° and 40°")


def n_class(ra):
    for n, lim in N_CLASS:
        if ra <= lim * 1.0001:
            return n, lim
    return None, None


def machine_inputs(eta=0.8, Pm=11, nmax=4000):
    return [
        In("eta", "η", ("tezgah verimi", "machine efficiency"), "", eta, 0.1, 1, 2, 0.05),
        In("Pm", "P_m", ("tezgah motor gücü", "machine motor power"), "kW", Pm, 0.1, 1000, 2, 0.5),
        In("nmax", "n_max", ("iş mili en yüksek devri", "max spindle speed"), "1/dk", nmax, 10, 1e5, 0, 100),
    ]


# ================================================================ tornalama
def _turning(v):
    _common(v)
    D, f, ap, L, re = v["D"], v["f"], v["ap"], v["L"], v["re"]
    if D <= 0 or f <= 0 or L <= 0 or re <= 0:
        raise CalcError("Çap, ilerleme, işleme boyu ve köşe yarıçapı sıfırdan büyük olmalı",
                        "Diameter, feed, length and nose radius must be positive")
    if 2 * ap >= D:
        raise CalcError("Talaş derinliği yarıçaptan küçük olmalı", "Depth of cut must be less than the radius")
    if not 10 <= v["kr"] <= 120:
        raise CalcError("Kesme ağzı açısı 10° … 120° arasında olmalı", "Entering angle must be between 10° and 120°")
    n = 1000 * v["vc"] / (math.pi * D)
    vf = f * n
    h = f * math.sin(math.radians(v["kr"]))
    k = kc(v, h)
    Fc = k * ap * f
    Pc = v["vc"] * ap * f * k / 60e3
    Rt = f * f / (8 * re) * 1000
    Ra = f * f / (32 * re) * 1000
    nc, _lim = n_class(Ra)
    lo, hi = vc_range("turn", v)
    return {"vrec": _range_txt(lo, hi), "n": n, "vf": vf, "Q": v["vc"] * ap * f, "h": h, "kc": k, "Fc": Fc,
            "Mc": Fc * D / 2000, "Pc": Pc, "Pmot": Pc / v["eta"], "tc": L / vf, "Rt": Rt, "Ra": Ra,
            "N": (f"N{nc}" if nc else "> N12", f"N{nc}" if nc else "> N12"), "d2": D - 2 * ap}


TURNING = Calc(
    id="turning", module="manuf",
    name=("Tornalama: kesme değerleri ve güç", "Turning: cutting data and power"),
    desc=("Boyuna dış tornalamada iş mili devri, ilerleme hızı, talaş kaldırma hızı, Kienzle bağıntısıyla özgül kesme "
          "kuvveti, kesme kuvveti, kesme ve motor gücü, işleme süresi ve köşe yarıçapından teorik yüzey pürüzlülüğü. "
          "Malzeme grubu ve takıma göre önerilen kesme hızı aralığı verilir.",
          "Spindle speed, feed rate, metal removal rate, specific cutting force by Kienzle, cutting force, cutting and "
          "motor power, machining time and theoretical surface roughness from the nose radius in longitudinal "
          "external turning, with the recommended cutting speed range for the material group and tool."),
    inputs=[
        In("mat", "", ("iş parçası malzemesi", "workpiece material"), "", 2, choices=MAT_CHOICES),
        In("tool", "", ("takım", "tool"), "", 2, choices=TOOLS),
        In("D", "D", ("iş parçası çapı", "workpiece diameter"), "mm", 60, 0.5, 5000, 2, 5),
        In("L", "L", ("işleme boyu", "length of cut"), "mm", 150, 0.1, 1e5, 1, 10),
        In("vc", "v_c", ("kesme hızı", "cutting speed"), "m/dk", 180, 1, 3000, 0, 10),
        In("f", "f", ("ilerleme", "feed"), "mm/dev", 0.25, 0.005, 5, 3, 0.05),
        In("ap", "a_p", ("talaş derinliği", "depth of cut"), "mm", 2, 0.01, 100, 2, 0.5),
        In("kr", "κ_r", ("kesme ağzı açısı", "entering angle"), "°", 95, 10, 120, 0, 5),
        In("gam", "γ₀", ("talaş açısı", "rake angle"), "°", 6, -20, 40, 0, 1),
        In("re", "r_ε", ("köşe yarıçapı", "nose radius"), "mm", 0.8, 0.05, 10, 2, 0.4),
    ] + machine_inputs(),
    outputs=[
        Out("vrec", "", ("önerilen kesme hızı", "recommended cutting speed"), "", "malzeme grubu ve takım tablosu"),
        Out("n", "n", ("iş mili devri", "spindle speed"), "1/dk", "1000·v_c / (π·D)"),
        Out("vf", "v_f", ("ilerleme hızı", "feed rate"), "mm/dk", "f·n"),
        Out("Q", "Q", ("talaş kaldırma hızı", "metal removal rate"), "cm³/dk", "v_c·a_p·f"),
        Out("h", "h", ("talaş kalınlığı", "chip thickness"), "mm", "f·sin κ_r"),
        Out("kc", "k_c", ("özgül kesme kuvveti", "specific cutting force"), "N/mm²",
            "k_c1.1·h^(−m_c)·(1 − γ₀/100)"),
        Out("Fc", "F_c", ("kesme kuvveti", "cutting force"), "N", "k_c·a_p·f"),
        Out("Mc", "M_c", ("iş mili momenti", "spindle torque"), "N·m", "F_c·D / 2"),
        Out("Pc", "P_c", ("kesme gücü", "cutting power"), "kW", "v_c·a_p·f·k_c / (60·10³)"),
        Out("Pmot", "P_mot", ("gereken motor gücü", "required motor power"), "kW", "P_c / η"),
        Out("tc", "t_c", ("işleme süresi (bir paso)", "machining time (one pass)"), "dk", "L / v_f"),
        Out("d2", "d", ("işlenmiş çap", "machined diameter"), "mm", "D − 2·a_p"),
        Out("Rt", "R_t", ("teorik profil yüksekliği", "theoretical peak-to-valley"), "µm", "f² / (8·r_ε)"),
        Out("Ra", "R_a", ("teorik ortalama pürüzlülük", "theoretical average roughness"), "µm", "f² / (32·r_ε)"),
        Out("N", "", ("pürüzlülük sınıfı (ISO 1302)", "roughness grade (ISO 1302)"), ""),
    ],
    fn=_turning,
    refs=(SANDVIK, KIENZLE, KLOCKE, KALPAKJIAN, "ISO 1302: pürüzlülük sınıfları N1–N12"),
)


# ================================================================ frezeleme
def _milling(v):
    _common(v)
    D, z, fz, ae, ap, L = v["D"], round(v["z"]), v["fz"], v["ae"], v["ap"], v["L"]
    if D <= 0 or z < 1 or fz <= 0 or ae <= 0 or L <= 0:
        raise CalcError("Takım çapı, diş sayısı, diş başı ilerleme, kesme genişliği ve boy sıfırdan büyük olmalı",
                        "Cutter diameter, teeth, feed per tooth, width of cut and length must be positive")
    if ae > D:
        raise CalcError("Radyal kesme genişliği takım çapını aşamaz", "Radial width of cut cannot exceed the cutter diameter")
    if not 10 <= v["kr"] <= 90:
        raise CalcError("Kesme ağzı açısı 10° … 90° arasında olmalı", "Entering angle must be between 10° and 90°")
    n = 1000 * v["vc"] / (math.pi * D)
    vf = fz * z * n
    phi = math.acos(1 - 2 * ae / D)                         # kavrama açısı (kenardan, yandan frezeleme)
    hm = fz * math.sin(math.radians(v["kr"])) * (2 * ae / D) / phi
    hmax = fz * math.sin(math.radians(v["kr"])) * (math.sin(phi) if phi < math.pi / 2 else 1.0)
    k = kc(v, hm)
    Q = ap * ae * vf / 1000
    Pc = ap * ae * vf * k / 60e6
    Mc = Pc * 30e3 / (math.pi * n)
    lo, hi = vc_range("mill", v)
    return {"vrec": _range_txt(lo, hi), "n": n, "vf": vf, "phi": math.degrees(phi), "zc": z * phi / (2 * math.pi),
            "hm": hm, "hmax": hmax, "Q": Q, "kc": k, "Pc": Pc, "Mc": Mc, "Fc": 2000 * Mc / D, "Pmot": Pc / v["eta"],
            "tc": (L + D) / vf}


MILLING = Calc(
    id="milling", module="manuf",
    name=("Frezeleme: kesme değerleri ve güç", "Milling: cutting data and power"),
    desc=("Alın ve yan frezelemede iş mili devri, tabla ilerlemesi, kavrama açısı, ortalama talaş kalınlığı (talaş "
          "incelmesi dahil), talaş kaldırma hızı, Kienzle bağıntısıyla kesme gücü, moment, ortalama kesme kuvveti ve "
          "işleme süresi. Takım kenarı iş parçası kenarıyla aynı hizada (yandan kavrama) kabul edilir.",
          "Spindle speed, table feed, engagement angle, mean chip thickness (including chip thinning), metal removal "
          "rate, cutting power, torque, mean cutting force by Kienzle and machining time in face and side milling. "
          "The cutter edge is assumed flush with the workpiece edge (side engagement)."),
    inputs=[
        In("mat", "", ("iş parçası malzemesi", "workpiece material"), "", 2, choices=MAT_CHOICES),
        In("tool", "", ("takım", "tool"), "", 2, choices=TOOLS),
        In("D", "D_c", ("takım çapı", "cutter diameter"), "mm", 50, 0.5, 1000, 2, 5),
        In("z", "z", ("diş sayısı", "number of teeth"), "", 4, 1, 200, 0, 1),
        In("vc", "v_c", ("kesme hızı", "cutting speed"), "m/dk", 180, 1, 3000, 0, 10),
        In("fz", "f_z", ("diş başına ilerleme", "feed per tooth"), "mm/diş", 0.12, 0.002, 2, 3, 0.01),
        In("ae", "a_e", ("radyal kesme genişliği", "radial width of cut"), "mm", 30, 0.01, 1000, 2, 1),
        In("ap", "a_p", ("eksenel talaş derinliği", "axial depth of cut"), "mm", 3, 0.01, 200, 2, 0.5),
        In("kr", "κ_r", ("kesme ağzı açısı", "entering angle"), "°", 90, 10, 90, 0, 5),
        In("gam", "γ₀", ("talaş açısı", "rake angle"), "°", 6, -20, 40, 0, 1),
        In("L", "L", ("işleme boyu", "length of cut"), "mm", 300, 0.1, 1e5, 1, 10),
    ] + machine_inputs(Pm=7.5, nmax=8000),
    outputs=[
        Out("vrec", "", ("önerilen kesme hızı", "recommended cutting speed"), "", "malzeme grubu ve takım tablosu"),
        Out("n", "n", ("iş mili devri", "spindle speed"), "1/dk", "1000·v_c / (π·D_c)"),
        Out("vf", "v_f", ("tabla ilerlemesi", "table feed"), "mm/dk", "f_z·z·n"),
        Out("phi", "φ", ("kavrama açısı", "engagement angle"), "°", "arccos(1 − 2·a_e / D_c)"),
        Out("zc", "z_c", ("aynı anda kesen diş", "teeth in cut"), "", "z·φ / 360°"),
        Out("hm", "h_m", ("ortalama talaş kalınlığı", "mean chip thickness"), "mm", "f_z·sin κ_r·(2·a_e / D_c) / φ"),
        Out("hmax", "h_max", ("en büyük talaş kalınlığı", "max chip thickness"), "mm", "f_z·sin κ_r·sin φ"),
        Out("Q", "Q", ("talaş kaldırma hızı", "metal removal rate"), "cm³/dk", "a_p·a_e·v_f / 1000"),
        Out("kc", "k_c", ("özgül kesme kuvveti", "specific cutting force"), "N/mm²",
            "k_c1.1·h_m^(−m_c)·(1 − γ₀/100)"),
        Out("Pc", "P_c", ("kesme gücü", "cutting power"), "kW", "a_p·a_e·v_f·k_c / (60·10⁶)"),
        Out("Mc", "M_c", ("iş mili momenti", "spindle torque"), "N·m", "P_c·30·10³ / (π·n)"),
        Out("Fc", "F_c", ("ortalama kesme kuvveti", "mean cutting force"), "N", "2·M_c / D_c"),
        Out("Pmot", "P_mot", ("gereken motor gücü", "required motor power"), "kW", "P_c / η"),
        Out("tc", "t_c", ("işleme süresi (giriş-çıkış dahil)", "machining time (incl. approach)"), "dk",
            "(L + D_c) / v_f"),
    ],
    fn=_milling,
    refs=(SANDVIK, KIENZLE, KLOCKE, KALPAKJIAN),
)


# ================================================================ delme
SIGMA = ((118, "118°"), (130, "130°"), (140, "140°"))


def _drilling(v):
    _common_drill(v)
    D, f, L = v["D"], v["f"], v["L"]
    kr = math.radians(v["sig"] / 2)
    n = 1000 * v["vc"] / (math.pi * D)
    vf = f * n
    hm = f / 2 * math.sin(kr)                                 # iki kesici ağız
    k = kc(v, hm)
    Pc = f * v["vc"] * D * k / 240e3
    Mc = Pc * 30e3 / (math.pi * n)
    Ff = 0.5 * k * D / 2 * f * math.sin(kr)
    la = D / 2 / math.tan(kr)
    lo, hi = vc_range("drill", v)
    return {"vrec": _range_txt(lo, hi), "n": n, "vf": vf, "Q": D * f * v["vc"] / 4, "hm": hm, "kc": k, "Mc": Mc,
            "Ff": Ff, "Pc": Pc, "Pmot": Pc / v["eta"], "la": la, "tc": (L + la) / vf, "LD": L / D}


def _common_drill(v):
    if v["vc"] <= 0:
        raise CalcError("Kesme hızı sıfırdan büyük olmalı", "Cutting speed must be positive")
    if v["D"] <= 0 or v["f"] <= 0 or v["L"] <= 0:
        raise CalcError("Matkap çapı, ilerleme ve delik derinliği sıfırdan büyük olmalı",
                        "Drill diameter, feed and hole depth must be positive")
    if not 0 < v["eta"] <= 1:
        raise CalcError("Tezgah verimi 0 ile 1 arasında olmalı", "Machine efficiency must be between 0 and 1")
    if not 60 <= v["sig"] <= 180:
        raise CalcError("Uç açısı 60° … 180° arasında olmalı", "Point angle must be between 60° and 180°")


DRILLING = Calc(
    id="drilling", module="manuf",
    name=("Delme: kesme değerleri, moment ve itme", "Drilling: cutting data, torque and thrust"),
    desc=("Helisel matkapla dolu malzemeye delmede iş mili devri, ilerleme hızı, talaş kaldırma hızı, Kienzle "
          "bağıntısıyla özgül kesme kuvveti, delme momenti, ilerleme (itme) kuvveti, kesme ve motor gücü, uç boyu "
          "dahil delme süresi.",
          "Spindle speed, feed rate, metal removal rate, specific cutting force by Kienzle, drilling torque, feed "
          "(thrust) force, cutting and motor power, and drilling time including the point length for twist drilling "
          "into solid material."),
    inputs=[
        In("mat", "", ("iş parçası malzemesi", "workpiece material"), "", 1, choices=MAT_CHOICES),
        In("tool", "", ("takım", "tool"), "", 1, choices=TOOLS),
        In("D", "D_c", ("matkap çapı", "drill diameter"), "mm", 10, 0.3, 200, 2, 1),
        In("sig", "σ", ("uç açısı", "point angle"), "", 118, choices=SIGMA),
        In("vc", "v_c", ("kesme hızı", "cutting speed"), "m/dk", 25, 1, 1000, 0, 5),
        In("f", "f", ("ilerleme", "feed"), "mm/dev", 0.2, 0.005, 3, 3, 0.02),
        In("L", "L", ("delik derinliği", "hole depth"), "mm", 30, 0.1, 5000, 1, 5),
        In("gam", "γ₀", ("talaş açısı", "rake angle"), "°", 6, -20, 40, 0, 1),
    ] + machine_inputs(Pm=4, nmax=4000),
    outputs=[
        Out("vrec", "", ("önerilen kesme hızı", "recommended cutting speed"), "", "malzeme grubu ve takım tablosu"),
        Out("n", "n", ("iş mili devri", "spindle speed"), "1/dk", "1000·v_c / (π·D_c)"),
        Out("vf", "v_f", ("ilerleme hızı", "feed rate"), "mm/dk", "f·n"),
        Out("Q", "Q", ("talaş kaldırma hızı", "metal removal rate"), "cm³/dk", "D_c·f·v_c / 4"),
        Out("hm", "h_m", ("talaş kalınlığı", "chip thickness"), "mm", "(f / 2)·sin(σ / 2)"),
        Out("kc", "k_c", ("özgül kesme kuvveti", "specific cutting force"), "N/mm²",
            "k_c1.1·h_m^(−m_c)·(1 − γ₀/100)"),
        Out("Mc", "M_c", ("delme momenti", "drilling torque"), "N·m", "P_c·30·10³ / (π·n) = k_c·D_c²·f / 8000"),
        Out("Ff", "F_f", ("ilerleme (itme) kuvveti", "feed (thrust) force"), "N", "0,5·k_c·(D_c / 2)·f·sin(σ / 2)"),
        Out("Pc", "P_c", ("kesme gücü", "cutting power"), "kW", "f·v_c·D_c·k_c / (240·10³)"),
        Out("Pmot", "P_mot", ("gereken motor gücü", "required motor power"), "kW", "P_c / η"),
        Out("la", "l_a", ("uç boyu", "point length"), "mm", "(D_c / 2) / tan(σ / 2)"),
        Out("tc", "t_c", ("delme süresi", "drilling time"), "dk", "(L + l_a) / v_f"),
        Out("LD", "L/D", ("derinlik / çap oranı", "depth to diameter ratio"), "", "L / D_c"),
    ],
    fn=_drilling,
    refs=(SANDVIK, KIENZLE, KLOCKE, KALPAKJIAN),
)


# ================================================================ sac büküm
KMODES = ((1, ("DIN 6935 bağıntısından", "from DIN 6935")), (2, ("elle girilen", "user input")))
V_STD = (4, 6, 8, 10, 12, 16, 20, 24, 30, 35, 40, 50, 60, 70, 80, 100, 120, 160, 200, 250, 300)


def k_din6935(ri, t):
    """DIN 6935 düzeltme katsayısı k = 0,65 + 0,5·lg(r/s) (r/s ≤ 5), nötr eksen konumu K = k/2."""
    q = ri / t
    k = 1.0 if q > 5 else 0.65 + 0.5 * math.log10(max(q, 0.1))
    return max(k, 0.0) / 2


def _bending(v):
    t, ri, A, a, b = v["t"], v["Ri"], v["ang"], v["a"], v["b"]
    if t <= 0 or ri < 0:
        raise CalcError("Sac kalınlığı pozitif, iç yarıçap negatif olmamalı", "Thickness must be positive, inner radius non-negative")
    if not 1 <= A <= 170:
        raise CalcError("Büküm açısı 1° … 170° arasında olmalı", "Bend angle must be between 1° and 170°")
    K = k_din6935(ri, t) if round(v["kmode"]) == 1 else v["K"]
    if not 0 < K <= 0.5:
        raise CalcError("K faktörü 0 … 0,5 arasında olmalı", "K-factor must be between 0 and 0.5")
    Ar = math.radians(A)
    BA = Ar * (ri + K * t)
    OSSB = (ri + t) * math.tan(Ar / 2)
    BD = 2 * OSSB - BA
    if a <= OSSB or b <= OSSB:
        raise CalcError("Kanat boyları dış geri çekme payından büyük olmalı",
                        "Flange lengths must exceed the outside setback")
    Lf = a + b - BD
    Vt = 8 * t
    V = min(V_STD, key=lambda x: (abs(x - Vt), -x))
    F = 1.42 * v["Rm"] * t * t * v["Lb"] / V                 # N
    E, Re = v["E"] * 1000, v["Re"]
    if E <= 0 or Re <= 0 or v["Rm"] <= 0:
        raise CalcError("E, R_e ve R_m pozitif olmalı", "E, R_e and R_m must be positive")
    if ri <= 0:
        ks = 1.0
    else:
        x = ri * Re / (E * t)
        rf = ri / (4 * x ** 3 - 3 * x + 1) if 4 * x ** 3 - 3 * x + 1 > 0.05 else ri * 20
        ks = (2 * ri / t + 1) / (2 * rf / t + 1)
    return {"K": K, "BA": BA, "OSSB": OSSB, "BD": BD, "Lf": Lf, "V": V, "ri_air": 0.156 * V, "F": F / 1000,
            "Fton": F / 1000 / G, "Fm": F / v["Lb"], "bmin": 0.7 * V, "Ks": ks, "dang": A * (1 - ks),
            "aover": A / ks}


BENDING = Calc(
    id="sheet_bending", module="manuf",
    name=("Sac büküm: açınım ve pres kuvveti", "Sheet bending: flat length and press force"),
    desc=("İki kanatlı (L) sac parçanın açınım boyu: K faktörü (DIN 6935 ya da elle), büküm payı, dış geri çekme ve "
          "büküm düşümü. Abkant preste hava bükümü için V kalıp açıklığı önerisi (≈ 8t), doğal iç yarıçap, pres kuvveti, "
          "en küçük kanat boyu ve geri esneme (Kalpakjian) ile gereken aşırı büküm açısı.",
          "Flat length of a two-flange (L) sheet part: K-factor (DIN 6935 or user input), bend allowance, outside setback "
          "and bend deduction. For air bending on a press brake: recommended V-die opening (≈ 8t), natural inner radius, "
          "press force, minimum flange length, and springback (Kalpakjian) with the required overbend angle."),
    inputs=[
        In("t", "t", ("sac kalınlığı", "sheet thickness"), "mm", 2, 0.1, 50, 2, 0.5),
        In("Ri", "r_i", ("iç büküm yarıçapı", "inside bend radius"), "mm", 2.5, 0, 500, 2, 0.5),
        In("ang", "β", ("büküm açısı", "bend angle"), "°", 90, 1, 170, 1, 5),
        In("a", "a", ("1. kanat dış ölçüsü", "flange 1 outside length"), "mm", 50, 0.1, 1e5, 2, 5),
        In("b", "b", ("2. kanat dış ölçüsü", "flange 2 outside length"), "mm", 30, 0.1, 1e5, 2, 5),
        In("kmode", "", ("K faktörü", "K-factor"), "", 1, choices=KMODES),
        In("K", "K", ("K faktörü (nötr eksen / t)", "K-factor (neutral axis / t)"), "", 0.33, 0.01, 0.5, 3, 0.01,
           show=lambda v: round(v["kmode"]) == 2),
        In("Lb", "L_b", ("büküm boyu", "bend length"), "mm", 1000, 1, 20000, 0, 50),
        In("Rm", "R_m", ("çekme dayanımı", "tensile strength"), "MPa", 400, 10, 3000, 0, 10),
        In("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa", 250, 10, 3000, 0, 10),
        In("E", "E", ("elastisite modülü", "Young's modulus"), "GPa", 210, 1, 500, 1, 5),
    ],
    outputs=[
        Out("K", "K", ("K faktörü", "K-factor"), "", "(0,65 + 0,5·lg(r_i / t)) / 2  (DIN 6935)"),
        Out("BA", "BA", ("büküm payı (nötr eksen yayı)", "bend allowance (neutral arc)"), "mm", "β·(r_i + K·t)"),
        Out("OSSB", "OSSB", ("dış geri çekme", "outside setback"), "mm", "(r_i + t)·tan(β / 2)"),
        Out("BD", "BD", ("büküm düşümü", "bend deduction"), "mm", "2·OSSB − BA"),
        Out("Lf", "L_a", ("açınım boyu", "flat length"), "mm", "a + b − BD"),
        Out("V", "V", ("önerilen V kalıp açıklığı", "recommended V-die opening"), "mm", "≈ 8·t, standart dizi"),
        Out("ri_air", "r_h", ("hava bükümünde doğal iç yarıçap", "natural inner radius in air bending"), "mm", "≈ 0,156·V"),
        Out("F", "F", ("pres kuvveti", "press force"), "kN", "1,42·R_m·t²·L_b / V"),
        Out("Fton", "F", ("pres kuvveti", "press force"), "t", "F / g"),
        Out("Fm", "F/L", ("metre başına kuvvet", "force per metre"), "kN/m", "1,42·R_m·t² / V"),
        Out("bmin", "b_min", ("en küçük kanat boyu", "minimum flange length"), "mm", "≈ 0,7·V"),
        Out("Ks", "K_s", ("geri esneme katsayısı", "springback factor"), "",
            "(2·r_i/t + 1) / (2·r_f/t + 1);  r_i/r_f = 4x³ − 3x + 1,  x = r_i·R_e / (E·t)"),
        Out("dang", "Δβ", ("geri esneme açısı", "springback angle"), "°", "β·(1 − K_s)"),
        Out("aover", "β_b", ("gereken büküm açısı (aşırı büküm)", "required bend angle (overbend)"), "°", "β / K_s"),
    ],
    fn=_bending,
    refs=("DIN 6935: Kaltbiegen von Flacherzeugnissen aus Stahl (k düzeltme katsayısı)", KALPAKJIAN + ", geri esneme",
          "Abkant pres hava bükümü tonaj bağıntısı F = 1,42·R_m·t²·L / V (pres üreticisi tabloları)"),
)


# ================================================================ tolerans zinciri
NMAX_RING = 6
DIRS = ((1, ("artıran (+)", "increasing (+)")), (2, ("azaltan (−)", "decreasing (−)")))
RING_DEF = [(60, 0.10, 0.0, 1), (20, 0.0, -0.12, 2), (19.7, 0.05, -0.05, 2), (20, 0.0, -0.12, 2), (10, 0.05, -0.05, 2),
            (5, 0.03, -0.03, 2)]


def _ring_inputs():
    out = []
    for i, (L, es, ei, s) in enumerate(RING_DEF, 1):
        on = (lambda k: lambda v: round(v["n"]) >= k)(i)
        out += [
            In(f"L{i}", f"L_{i}", (f"{i}. halka anma ölçüsü", f"link {i} nominal size"), "mm", L, 0, 1e5, 3, 1, show=on),
            In(f"es{i}", f"es_{i}", (f"{i}. halka üst sapma", f"link {i} upper deviation"), "mm", es, -100, 100, 3, 0.01,
               show=on),
            In(f"ei{i}", f"ei_{i}", (f"{i}. halka alt sapma", f"link {i} lower deviation"), "mm", ei, -100, 100, 3, 0.01,
               show=on),
            In(f"s{i}", "", (f"{i}. halka yönü", f"link {i} direction"), "", s, choices=DIRS, show=on),
        ]
    return out


def rings(v):
    """Etkin halkalar: [(i, işaret, L, es, ei)]."""
    n = min(max(round(v["n"]), 2), NMAX_RING)
    return [(i, 1 if round(v[f"s{i}"]) == 1 else -1, v[f"L{i}"], v[f"es{i}"], v[f"ei{i}"]) for i in range(1, n + 1)]


def _phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _stack(v):
    rs = rings(v)
    for i, s, L, es, ei in rs:
        if es < ei:
            raise CalcError(f"{i}. halkada üst sapma alt sapmadan küçük", f"Link {i}: upper deviation below lower deviation")
    if not any(s > 0 for _i, s, *_r in rs):
        raise CalcError("Zincirde en az bir artıran halka olmalı", "The chain needs at least one increasing link")
    L0 = sum(s * L for _i, s, L, _es, _ei in rs)
    ES = sum(es if s > 0 else -ei for _i, s, _L, es, ei in rs)
    EI = sum(ei if s > 0 else -es for _i, s, _L, es, ei in rs)
    T = [es - ei for _i, _s, _L, es, ei in rs]
    Twc = sum(T)
    Trss = math.sqrt(sum(x * x for x in T))
    mu = L0 + sum(s * (es + ei) / 2 for _i, s, _L, es, ei in rs)
    lo, hi = v["Gmin"], v["Gmax"]
    if hi <= lo:
        raise CalcError("Kapanış halkasının üst sınırı alt sınırından büyük olmalı",
                        "The closing link upper limit must exceed the lower limit")
    sig = Trss / 6
    rej = 100 * ((_phi((lo - mu) / sig) + 1 - _phi((hi - mu) / sig)) if sig > 0 else (0.0 if lo <= mu <= hi else 1.0))
    s2 = sum(x * x for x in T) or 1
    k = max(range(len(T)), key=lambda j: T[j])
    top = rs[k][0]
    share = 100 * T[k] ** 2 / s2
    Tb = 1.5 * Trss
    if L0 + EI >= lo - 1e-12 and L0 + ES <= hi + 1e-12:
        verdict = ("en kötü durumda da sağlanıyor", "met in the worst case")
    elif mu - Trss / 2 >= lo - 1e-12 and mu + Trss / 2 <= hi + 1e-12:
        verdict = ("yalnız istatistiksel (RSS) olarak sağlanıyor", "met statistically (RSS) only")
    else:
        verdict = ("sağlanmıyor", "not met")
    return {"L0": L0, "ES": ES, "EI": EI, "Lmax": L0 + ES, "Lmin": L0 + EI, "Twc": Twc, "mu": mu, "Trss": Trss,
            "Lmax_s": mu + Trss / 2, "Lmin_s": mu - Trss / 2, "Tb": Tb, "rej": rej,
            "top": (f"{top}. halka (%{share:.0f})", f"link {top} ({share:.0f} %)"),
            "verdict": verdict, "Treq": hi - lo}


STACK = Calc(
    id="tolerance_stack", module="manuf",
    name=("Tolerans zinciri (boyut zinciri)", "Tolerance stack-up (dimension chain)"),
    desc=("2–6 halkalı doğrusal boyut zincirinde kapanış halkasının anma ölçüsü, en kötü durum (aritmetik) sınırları "
          "ve istatistiksel (RSS, her halka ±3σ normal dağılım) sınırları; Bender düzeltmesi, kapanış şartına göre "
          "tahmini ıskarta oranı ve en çok katkı yapan halka.",
          "Nominal size, worst-case (arithmetic) limits and statistical (RSS, each link ±3σ normal) limits of the "
          "closing link in a linear chain of 2–6 links; Bender correction, estimated reject rate against the "
          "closing requirement and the largest contributor."),
    inputs=[In("n", "", ("halka sayısı", "number of links"), "", 4, choices=tuple((k, str(k)) for k in range(2, 7)))]
    + _ring_inputs() + [
        In("Gmin", "G_min", ("kapanış halkası alt sınırı", "closing link lower limit"), "mm", 0.05, -1e5, 1e5, 3, 0.01),
        In("Gmax", "G_max", ("kapanış halkası üst sınırı", "closing link upper limit"), "mm", 0.6, -1e5, 1e5, 3, 0.01),
    ],
    outputs=[
        Out("L0", "L₀", ("kapanış halkası anma ölçüsü", "closing link nominal"), "mm", "Σ L_art − Σ L_az"),
        Out("ES", "ES₀", ("kapanış üst sapması", "closing upper deviation"), "mm", "Σ es_art − Σ ei_az"),
        Out("EI", "EI₀", ("kapanış alt sapması", "closing lower deviation"), "mm", "Σ ei_art − Σ es_az"),
        Out("Lmax", "L_max", ("en kötü durum üst sınırı", "worst-case maximum"), "mm", "L₀ + ES₀"),
        Out("Lmin", "L_min", ("en kötü durum alt sınırı", "worst-case minimum"), "mm", "L₀ + EI₀"),
        Out("Twc", "T₀", ("en kötü durum toleransı", "worst-case tolerance"), "mm", "Σ T_i"),
        Out("mu", "μ₀", ("istatistiksel ortalama", "statistical mean"), "mm", "Σ ±(L_i + (es_i + ei_i) / 2)"),
        Out("Trss", "T_RSS", ("istatistiksel tolerans (RSS)", "statistical tolerance (RSS)"), "mm", "√(Σ T_i²)"),
        Out("Lmax_s", "L_smax", ("istatistiksel üst sınır", "statistical maximum"), "mm", "μ₀ + T_RSS / 2"),
        Out("Lmin_s", "L_smin", ("istatistiksel alt sınır", "statistical minimum"), "mm", "μ₀ − T_RSS / 2"),
        Out("Tb", "T_B", ("Bender düzeltmeli tolerans", "Bender-corrected tolerance"), "mm", "1,5·T_RSS"),
        Out("Treq", "T_ş", ("istenen kapanış toleransı", "required closing tolerance"), "mm", "G_max − G_min"),
        Out("rej", "p", ("tahmini ıskarta (RSS)", "estimated reject rate (RSS)"), "%", "σ₀ = T_RSS / 6, normal dağılım"),
        Out("top", "", ("en çok katkı yapan halka", "largest contributor"), "", "en büyük T_i² / Σ T_i²"),
        Out("verdict", "", ("kapanış şartı", "closing requirement"), ""),
    ],
    fn=_stack,
    refs=("ISO 286-1, DIN 7186 (boyut zincirleri)", "Bender, A.: Statistical tolerancing as it relates to quality "
          "control and the designer (SAE 680490, 1968)", "Fortini, E. T.: Dimensioning for Interchangeable Manufacture"),
)

CALCS = [TURNING, MILLING, DRILLING, BENDING, STACK]


# ================================================================ denetimler
def _vc_check(n, v, op):
    lo, hi = vc_range(op, v)
    if v["vc"] > hi * 1.0001:
        n.add(WARN, "Kesme hızı {} m/dk önerilen aralığın üstünde ({}–{}): takım ömrü kısalır",
              "Cutting speed {} m/min above the recommended range ({}–{}): short tool life", v["vc"], lo, hi)
    elif v["vc"] < lo * 0.9999:
        n.add(WARN, "Kesme hızı {} m/dk önerilen aralığın altında ({}–{}): yığıntı talaş, verim düşük",
              "Cutting speed {} m/min below the recommended range ({}–{}): built-up edge, low productivity", v["vc"], lo, hi)
    else:
        n.add(OK, "Kesme hızı {} m/dk önerilen aralıkta ({}–{})", "Cutting speed {} m/min within the recommended range ({}–{})",
              v["vc"], lo, hi)


def _machine_check(n, v, r):
    if r["n"] > v["nmax"]:
        n.add(BAD, "Gereken devir {} 1/dk tezgahın en yüksek devrinden ({}) büyük: kesme hızını düşürün",
              "Required speed {} rpm exceeds the machine maximum ({}): lower the cutting speed", r["n"], v["nmax"])
    else:
        n.add(OK, "Devir {} 1/dk ≤ {} 1/dk", "Speed {} rpm ≤ {} rpm", r["n"], v["nmax"])
    n.le(("Gereken motor gücü", "Required motor power"), r["Pmot"], v["Pm"], "kW",
         hint=(": paso derinliğini ya da ilerlemeyi azaltın", ": reduce depth of cut or feed"))


def _chk_turning(v, r):
    n = Notes()
    _vc_check(n, v, "turn")
    _machine_check(n, v, r)
    if r["h"] < 0.05:
        n.add(WARN, "Talaş kalınlığı {} mm < 0,05 mm: kesme yerine sürtünme, aşınma artar",
              "Chip thickness {} mm < 0.05 mm: rubbing instead of cutting", r["h"])
    if v["f"] > 0.8 * v["re"]:
        n.add(WARN, "İlerleme köşe yarıçapının %80'inden büyük (f = {} mm, r_ε = {} mm): kesici kırılma riski, R_a "
              "bağıntısı geçersizleşir", "Feed above 80 % of nose radius (f = {} mm, r_ε = {} mm): insert breakage risk",
              v["f"], v["re"])
    if v["ap"] < 2 / 3 * v["re"]:
        n.add(WARN, "Talaş derinliği {} mm köşe yarıçapının 2/3'ünden küçük: talaş kırılmaz, titreşim",
              "Depth of cut {} mm below 2/3 of the nose radius: poor chip breaking, vibration", v["ap"])
    return n


def _chk_milling(v, r):
    n = Notes()
    _vc_check(n, v, "mill")
    _machine_check(n, v, r)
    if r["hm"] < 0.03:
        n.add(WARN, "Ortalama talaş kalınlığı h_m = {} mm < 0,03 mm: talaş incelmesi, f_z'yi artırın",
              "Mean chip thickness h_m = {} mm < 0.03 mm: chip thinning, increase f_z", r["hm"])
    else:
        n.add(OK, "Ortalama talaş kalınlığı h_m = {} mm", "Mean chip thickness h_m = {} mm", r["hm"])
    ratio = v["ae"] / v["D"]
    if 0.4 < ratio < 0.6 or ratio >= 0.95:
        n.add(WARN, "a_e / D_c = {}: takım kenarı iş parçası ortasına / tam boy kavramaya yakın, titreşim ve kenar darbesi",
              "a_e / D_c = {}: centred or full-slot engagement, vibration and edge impact", ratio)
    if v["ap"] > 0.8 * v["D"]:
        n.add(WARN, "Eksenel derinlik takım çapının %80'inden büyük: takım eğilmesi", "Axial depth above 80 % of D_c: tool deflection")
    return n


def _chk_drilling(v, r):
    n = Notes()
    _vc_check(n, v, "drill")
    _machine_check(n, v, r)
    fd = v["f"] / v["D"]
    if fd > 0.04:
        n.add(WARN, "İlerleme {} mm/dev çapa göre yüksek (f/D = {}, önerilen ≤ 0,03): matkap kırılması",
              "Feed {} mm/rev high for the diameter (f/D = {}, ≤ 0.03 recommended): drill breakage", v["f"], fd)
    elif fd < 0.005:
        n.add(WARN, "İlerleme {} mm/dev çapa göre düşük (f/D = {}): sürtünme, pekleşme", "Feed {} mm/rev low (f/D = {}): rubbing",
              v["f"], fd)
    else:
        n.add(OK, "İlerleme / çap oranı f/D = {}", "Feed to diameter ratio f/D = {}", fd)
    if r["LD"] > 10:
        n.add(BAD, "Derin delik (L/D = {} > 10): derin delik matkabı ve basınçlı soğutma gerekir",
              "Deep hole (L/D = {} > 10): gun drill and high-pressure coolant needed", r["LD"])
    elif r["LD"] > 5:
        n.add(WARN, "L/D = {} > 5: gagalama (talaş boşaltma) ya da iç soğutmalı matkap", "L/D = {} > 5: peck drilling or "
              "through-coolant drill", r["LD"])
    return n


def _chk_bending(v, r):
    n = Notes()
    t = v["t"]
    if v["Ri"] < 0.5 * t:
        n.add(BAD, "İç yarıçap r_i = {} mm < 0,5·t: dış lifte çatlama riski", "Inner radius r_i = {} mm < 0.5·t: cracking risk",
              v["Ri"])
    elif v["Ri"] < t:
        n.add(WARN, "İç yarıçap r_i = {} mm < t: malzemenin en küçük büküm yarıçapını ve hadde yönünü kontrol edin",
              "Inner radius r_i = {} mm < t: check minimum bend radius and rolling direction", v["Ri"])
    else:
        n.add(OK, "İç yarıçap r_i = {} mm ≥ t", "Inner radius r_i = {} mm ≥ t", v["Ri"])
    for key, nm in (("a", ("1. kanat", "Flange 1")), ("b", ("2. kanat", "Flange 2"))):
        if v[key] < r["bmin"]:
            n.add(BAD, f"{nm[0]} {{}} mm < b_min = {{}} mm: kanat V kalıba oturmaz, daha dar kalıp seçin",
                  f"{nm[1]} {{}} mm < b_min = {{}} mm: flange does not span the die, use a narrower V", v[key], r["bmin"])
    if v["Ri"] > 0 and abs(v["Ri"] - r["ri_air"]) > 0.5 * r["ri_air"]:
        n.add(WARN, "İstenen r_i = {} mm, V = {} mm kalıpta hava bükümünün doğal yarıçapından (≈ {} mm) çok farklı: "
              "açınımı r_h ile ya da uygun kalıp ile hesaplayın",
              "Requested r_i = {} mm differs from the natural air-bend radius in a V = {} mm die (≈ {} mm)",
              v["Ri"], r["V"], r["ri_air"])
    if r["dang"] > 3:
        n.add(WARN, "Geri esneme {}°: {}° bükün ya da taban bükümü (coining) kullanın",
              "Springback {}°: overbend to {}° or use bottoming", r["dang"], r["aover"])
    return n


def _chk_stack(v, r):
    n = Notes()
    lo, hi = v["Gmin"], v["Gmax"]
    if r["Lmin"] >= lo - 1e-12 and r["Lmax"] <= hi + 1e-12:
        n.add(OK, "En kötü durumda kapanış {} … {} mm, şart {} … {} mm içinde", "Worst case {} … {} mm within {} … {} mm",
              r["Lmin"], r["Lmax"], lo, hi)
    elif r["Lmin_s"] >= lo - 1e-12 and r["Lmax_s"] <= hi + 1e-12:
        n.add(WARN, "En kötü durum ({} … {} mm) şartı aşıyor, istatistiksel olarak sağlanıyor (tahmini ıskarta %{})",
              "Worst case ({} … {} mm) violates the requirement, met statistically (est. rejects {} %)",
              r["Lmin"], r["Lmax"], r["rej"])
    else:
        n.add(BAD, "Kapanış şartı istatistiksel olarak da sağlanmıyor ({} … {} mm): toleransları daraltın ya da "
              "ayar halkası ekleyin", "Requirement not met even statistically ({} … {} mm): tighten tolerances or add "
              "a shim", r["Lmin_s"], r["Lmax_s"])
    if r["Lmin"] < 0 <= lo:
        n.add(WARN, "En kötü durumda kapanış ölçüsü negatif ({} mm): parçalar çakışabilir",
              "Worst-case closing size negative ({} mm): interference possible", r["Lmin"])
    return n


CHECKS = {"turning": _chk_turning, "milling": _chk_milling, "drilling": _chk_drilling, "sheet_bending": _chk_bending,
          "tolerance_stack": _chk_stack}

# ================================================================ form bölümleri
_MAT = ("Malzeme ve takım", "Material and tool")
_GEO = ("İş parçası", "Workpiece")
_CUT = ("Kesme değerleri", "Cutting data")
_TGEO = ("Takım geometrisi", "Tool geometry")
_MCH = ("Tezgah", "Machine")
_SPD = ("Devir ve ilerleme", "Speed and feed")
_FRC = ("Kuvvet ve güç", "Force and power")
_TIME = ("Süre ve yüzey", "Time and surface")

GROUPS = {
    "turning": {"in": [(_MAT, None), (_GEO, "D"), (_CUT, "vc"), (_TGEO, "kr"), (_MCH, "eta")],
                "out": [(_SPD, None), (_FRC, "h"), (_TIME, "tc")]},
    "milling": {"in": [(_MAT, None), (("Takım", "Cutter"), "D"), (_CUT, "vc"), (_TGEO, "kr"), (_GEO, "L"), (_MCH, "eta")],
                "out": [(_SPD, None), (("Kavrama ve talaş", "Engagement and chip"), "phi"), (_FRC, "kc"),
                        (("Süre", "Time"), "tc")]},
    "drilling": {"in": [(_MAT, None), (("Matkap", "Drill"), "D"), (_CUT, "vc"), (_MCH, "eta")],
                 "out": [(_SPD, None), (_FRC, "hm"), (("Süre", "Time"), "la")]},
    "sheet_bending": {"in": [(("Parça", "Part"), None), (("Malzeme ve kalıp", "Material and tooling"), "Lb")],
                      "out": [(("Açınım", "Flat pattern"), None), (("Abkant pres", "Press brake"), "V"),
                              (("Geri esneme", "Springback"), "Ks")]},
    "tolerance_stack": {"in": [(("Halkalar", "Links"), None), (("Kapanış şartı", "Closing requirement"), "Gmin")],
                        "out": [(("En kötü durum", "Worst case"), None), (("İstatistiksel (RSS)", "Statistical (RSS)"), "mu"),
                                (("Değerlendirme", "Assessment"), "Treq")]},
}

# ================================================================ doğrulama örnekleri
CASES = [
    Case("turning", ("Kalpakjian örnek: Ø12,7 mm çubuk, 400 1/dk, 8 in/dk ilerleme",
                     "Kalpakjian example: 0.5 in bar, 400 rpm, 8 in/min feed"),
         {"D": 12.7, "vc": math.pi * 12.7 * 400 / 1000, "f": 0.508, "ap": 0.254, "L": 152.4, "re": 0.8},
         {"n": 400, "vf": 203.2, "tc": 0.75},
         source="Kalpakjian & Schmid, Manufacturing Engineering and Technology, örnek 'Material-removal rate and "
                "cutting force in turning' (6 in boy, 0,5 in çap, N = 400 1/dk, 8 in/dk → t = 0,75 dk)"),
    Case("turning", ("Kienzle elle hesap: C45, v_c 200, f 0,3, a_p 3, κ_r 90°, γ₀ 0°",
                     "Kienzle hand calc: C45, v_c 200, f 0.3, a_p 3, κ_r 90°, γ₀ 0°"),
         {"mat": 2, "D": 80, "vc": 200, "f": 0.3, "ap": 3, "kr": 90, "gam": 0, "re": 1.2, "eta": 0.8},
         {"kc": 2297.0, "Fc": 2067.3, "Pc": 6.891, "Pmot": 8.614, "Rt": 9.375, "Ra": 2.344, "n": 795.77},
         source="Elle: h = 0,3 mm, 0,3^−0,25 = 1,3512; k_c = 1700·1,3512 = 2297,0 N/mm², "
                "F_c = k_c·3·0,3 = 2067,3 N, P_c = 200·3·0,3·2297,0/60000 = 6,891 kW, P_mot = 6,891/0,8, "
                "R_t = 0,09/9,6·1000 = 9,375 µm"),
    Case("milling", ("Elle hesap: Ø50, z 4, a_e 25 (yarım), f_z 0,1, v_c 157,08",
                     "Hand calc: Ø50, z 4, a_e 25 (half), f_z 0.1, v_c 157.08"),
         {"mat": 1, "D": 50, "z": 4, "vc": 157.0796, "fz": 0.1, "ae": 25, "ap": 4, "kr": 90, "gam": 0, "L": 200},
         {"n": 1000, "vf": 400, "phi": 90, "hm": 0.063662, "Q": 40, "kc": 2986.2, "Pc": 1.9908, "tc": 0.625},
         source="Elle: n = 157,08·1000/(π·50) = 1000; v_f = 0,1·4·1000 = 400; φ = arccos(0) = 90°; "
                "h_m = 0,1·(2·25/50)/(π/2) = 0,063 66; k_c = 1500·0,063 66^−0,25 = 2986,2; "
                "P_c = 4·25·400·2986,2/6·10⁷ = 1,991 kW; t = (200 + 50)/400 = 0,625 dk"),
    Case("drilling", ("Kalpakjian örnek: Ø10 mm, f 0,2 mm/dev, 800 1/dk", "Kalpakjian example: 10 mm, 0.2 mm/rev, 800 rpm"),
         {"D": 10, "f": 0.2, "vc": math.pi * 10 * 800 / 1000},
         {"n": 800, "vf": 160, "Q": 12.566},
         source="Kalpakjian & Schmid, 'Material-removal rate and torque in drilling': MRR = π·10²/4·0,2·800 = "
                "12 570 mm³/dk (210 mm³/s)"),
    Case("drilling", ("Elle hesap: yapı çeliği Ø20, σ 118°, f 0,25, v_c 25, γ₀ 0°",
                      "Hand calc: structural steel 20 mm, σ 118°, f 0.25, v_c 25, γ₀ 0°"),
         {"mat": 1, "D": 20, "sig": 118, "f": 0.25, "vc": 25, "gam": 0, "L": 40},
         {"hm": 0.107146, "kc": 2621.7, "Mc": 32.771, "Ff": 2809.1, "Pc": 1.3655, "la": 6.0086},
         source="Elle: h_m = 0,125·sin 59° = 0,107 15; k_c = 1500·0,107 15^−0,25 = 2621,7; "
                "M_c = k_c·D²·f/8000 = 2621,7·400·0,25/8000 = 32,77 N·m; F_f = 0,5·2621,7·10·0,25·sin 59° = 2809,1 N; "
                "l_a = 10/tan 59° = 6,009 mm"),
    Case("sheet_bending", ("DIN 6935: t 2, r_i 2, 90°, a 50, b 30", "DIN 6935: t 2, r_i 2, 90°, a 50, b 30"),
         {"t": 2, "Ri": 2, "ang": 90, "a": 50, "b": 30, "kmode": 1},
         {"K": 0.325, "BA": 4.1626, "OSSB": 4.0, "BD": 3.8374, "Lf": 76.1626, "V": 16},
         source="DIN 6935: k = 0,65 + 0,5·lg(1) = 0,65 → K = 0,325; BA = π/2·(2 + 0,65) = 4,1626; "
                "BD = 2·4 − 4,1626 = 3,8374; L = 80 − 3,8374 (elle)"),
    Case("sheet_bending", ("Abkant tonaj tablosu: σ_b 45 kgf/mm², t 2, V 16 → ≈ 16 t/m",
                           "Press brake tonnage chart: σ_b 45 kgf/mm², t 2, V 16 → ≈ 16 t/m"),
         {"t": 2, "Ri": 2.5, "Rm": 45 * G, "Lb": 1000},
         {"Fton": 16.0, "V": 16},
         source="Hava bükümü tonaj tablosu (yumuşak çelik σ_b = 45 kgf/mm²): t = 2 mm, V = 16 mm → 16 t/m"),
    Case("tolerance_stack", ("Varsayılan zincir: yatak + burç + yatak (elle)", "Default chain: bearing + spacer + bearing (hand)"),
         {}, {"L0": 0.3, "ES": 0.39, "EI": -0.05, "Twc": 0.44, "Trss": 0.220907, "mu": 0.47},
         source="Elle: L₀ = 60 − 20 − 19,7 − 20 = 0,3; ES = 0,1 + 0,12 + 0,05 + 0,12 = 0,39; EI = 0 − 0 − 0,05 − 0 = −0,05; "
                "T_RSS = √(0,1² + 0,12² + 0,1² + 0,12²) = 0,2209"),
    Case("tolerance_stack", ("İki halka, ±0,1 ve ±0,1: RSS = 0,2·√2/2", "Two links ±0.1: RSS = 0.1414·2"),
         {"n": 2, "L1": 50, "es1": 0.1, "ei1": -0.1, "s1": 1, "L2": 30, "es2": 0.1, "ei2": -0.1, "s2": 2,
          "Gmin": 19.6, "Gmax": 20.4},
         {"L0": 20, "Twc": 0.4, "Trss": 0.282843, "Lmax": 20.2, "Lmin": 19.8},
         source="Elle: T_RSS = √(0,2² + 0,2²) = 0,2828"),
]
