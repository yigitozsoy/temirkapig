"""Malzemeler: çelik ve dökme demir kütüphanesi (yigitozsoy.net malzeme kütüphanesi) ile alüminyum, bakır alaşımı,
titanyum ve mühendislik plastikleri kütüphanesi (alloy_data). Seçilen malzemenin mekanik ve fiziksel özellikleri, kaynak /
korozyon dereceleri, ısıl işlem ve kullanım notları; emniyetli gerilme."""
from .alloy_data import ALLOYS, CATS as ALLOY_CATS
from .base import Calc, CalcError, Case, In, Out
from .steel_data import CATS, STEELS

CAT_EN = {"yapi": "Structural steel", "zirh": "Armour / high strength", "karbon": "Carbon / quench-and-temper steel",
          "otomat": "Free-machining steel", "sementasyon": "Case-hardening steel",
          "alasimli": "Alloy Q&T / nitriding / spring steel", "rulman": "Bearing steel", "takim": "Tool / die steel",
          "paslanmaz": "Stainless steel", "dokme": "Cast iron (GJL / GJS)", "islah": "Quench-and-temper steel"}
GRADE = {"cok-iyi": ("çok iyi", "very good"), "iyi": ("iyi", "good"), "orta": ("orta", "fair"),
         "zayif": ("zayıf", "poor"), "cok-zayif": ("çok zayıf", "very poor"), "yok": ("kaynak edilmez", "not weldable")}
GRADE_N = {"cok-iyi": 5, "iyi": 4, "orta": 3, "zayif": 2, "cok-zayif": 1, "yok": 0}
STEEL_CHOICES = tuple((k + 1, f"{s['product']} · {s['wn']}") for k, s in enumerate(STEELS))
DEFAULT = next(k + 1 for k, s in enumerate(STEELS) if s["product"] == "C45")


def steel(i):
    return STEELS[min(max(round(i), 1), len(STEELS)) - 1]


def _t(s):
    return (s, s)


def _lib(v):
    m = steel(v["steel"])
    if v["S"] <= 0:
        raise CalcError("Emniyet katsayısı pozitif olmalı", "Safety factor must be positive")
    weld = GRADE.get(m["weld"], _t(m["weld"]))
    corr = GRADE.get(m["corr"], _t(m["corr"]))
    if m.get("weldNote"):
        weld = (f"{weld[0]} · {m['weldNote']}", weld[1])
    if m.get("corrNote"):
        corr = (f"{corr[0]} · {m['corrNote']}", corr[1])
    codes = " · ".join(x for x in (m["wn"], m["us"], m.get("jis") and f"JIS {m['jis']}", m.get("old")) if x)
    return {"rp": m["rp"], "rm": m["rm"], "A": m["A"], "hb": m["hb"], "E": m["E"], "rho": m["density"], "k": m["k"],
            "cte": m["cte"], "ratio": m["rp"] / m["rm"], "spec": m["rm"] / m["density"], "sall": m["rp"] / v["S"],
            "G": m["E"] / 2.6, "cat": (CATS[m["cat"]], CAT_EN[m["cat"]]), "state": _t(m["state"]),
            "codes": _t(codes), "weld": weld, "corr": corr, "hard": _t(m.get("hard") or "—"), "ht": _t(m["ht"]),
            "use": _t(m["use"]), "forms": _t(m["forms"]), "m": m}


STEEL_LIB = Calc(
    id="steel_lib", module="mat",
    name=("Çelik kütüphanesi", "Steel library"),
    desc=("85 çelik ve dökme demir: yapı, ıslah, sementasyon, takım, paslanmaz, zırh ve havacılık çelikleri. Akma ve çekme "
          "dayanımı, uzama, sertlik, elastisite modülü, yoğunluk, ısıl iletkenlik ve genleşme; kaynak ve korozyon "
          "dereceleri, ısıl işlem ve kullanım notları. Değerler belirtilen durum için tipik / nominaldir.",
          "85 steels and cast irons: structural, Q&T, case-hardening, tool, stainless, armour and aerospace grades. Yield "
          "and tensile strength, elongation, hardness, elastic modulus, density, thermal conductivity and expansion; "
          "weldability and corrosion grades, heat treatment and usage notes (in Turkish). Typical / nominal values."),
    inputs=[
        In("steel", "", ("malzeme", "material"), "", DEFAULT, 1, len(STEELS), 0, 1, STEEL_CHOICES),
        In("S", "S", ("emniyet katsayısı", "safety factor"), "", 1.5, 0.1, 20, 2, 0.1),
    ],
    outputs=[
        Out("cat", "", ("sınıf", "category")),
        Out("codes", "", ("karşılıklar (W.Nr. · AISI/ASTM · JIS · eski)", "equivalents (W.Nr. · AISI/ASTM · JIS · old)")),
        Out("state", "", ("durum", "condition")),
        Out("rp", "R_p0,2", ("akma dayanımı", "yield strength"), "MPa"),
        Out("rm", "R_m", ("çekme dayanımı", "tensile strength"), "MPa"),
        Out("A", "A", ("kopma uzaması", "elongation at break"), "%"),
        Out("hb", "HB", ("sertlik", "hardness"), "HB"),
        Out("sall", "σ_em", ("emniyetli gerilme", "allowable stress"), "MPa", "R_p0,2 / S"),
        Out("ratio", "R_p/R_m", ("akma oranı", "yield ratio"), "", "R_p0,2 / R_m"),
        Out("spec", "R_m/ρ", ("özgül dayanım", "specific strength"), "kN·m/kg", "R_m / ρ"),
        Out("E", "E", ("elastisite modülü", "elastic modulus"), "GPa"),
        Out("G", "G", ("kayma modülü (yaklaşık)", "shear modulus (approx.)"), "GPa", "E / 2(1 + 0,3)"),
        Out("rho", "ρ", ("yoğunluk", "density"), "g/cm³"),
        Out("k", "k", ("ısıl iletkenlik", "thermal conductivity"), "W/(m·K)"),
        Out("cte", "α", ("ısıl genleşme", "thermal expansion"), "10⁻⁶/K"),
        Out("weld", "", ("kaynak edilebilirlik", "weldability")),
        Out("corr", "", ("korozyon dayanımı", "corrosion resistance")),
        Out("hard", "", ("sertleşme", "hardening")),
        Out("ht", "", ("ısıl işlem", "heat treatment")),
        Out("use", "", ("kullanım", "applications")),
        Out("forms", "", ("ürün biçimleri", "product forms")),
    ],
    fn=_lib,
)



ALLOY_CHOICES = tuple((k + 1, f"{m['product']} {m['state']} · {ALLOY_CATS[m['cat']][0].split()[0].lower()}"
                       if m["cat"] != "pl" else f"{m['product']} · plastik") for k, m in enumerate(ALLOYS))
ALLOY_DEFAULT = next(k + 1 for k, m in enumerate(ALLOYS) if m["product"] == "EN AW-6082")


def alloy(i):
    return ALLOYS[min(max(round(i), 1), len(ALLOYS)) - 1]


def _alloy(v):
    m = alloy(v["mat"])
    if v["S"] <= 0:
        raise CalcError("Emniyet katsayısı pozitif olmalı", "Safety factor must be positive")
    codes = " · ".join(x for x in (m["wn"], m["us"]) if x and x != m["product"])
    return {"cat": ALLOY_CATS[m["cat"]], "codes": _t(codes or "—"), "state": _t(m["state"]), "rp": m["rp"],
            "rm": m["rm"], "A": m["A"], "hard": _t(m["hard"]), "sall": m["rp"] / v["S"], "ratio": m["rp"] / m["rm"],
            "spec": m["rm"] / m["density"], "E": m["E"], "nu": m["nu"], "G": m["E"] / (2 * (1 + m["nu"])),
            "rho": m["density"], "k": m["k"], "cte": m["cte"], "tmax": m["tmax"],
            "weld": GRADE.get(m["weld"], _t(m["weld"])), "corr": GRADE.get(m["corr"], _t(m["corr"])),
            "note": _t(m["note"] or "—"), "use": _t(m["use"]), "forms": _t(m["forms"]), "src": _t(m["src"]), "m": m}


ALLOY_LIB = Calc(
    id="alloy_lib", module="mat",
    name=("Alüminyum, bakır, titanyum ve plastik", "Aluminium, copper, titanium and plastics"),
    desc=(f"{len(ALLOYS)} malzeme: alüminyum levha / profil / döküm alaşımları, bakır, pirinç ve bronzlar, titanyum ve "
          "mühendislik plastikleri. Metallerde dayanım değerleri standardın asgari değeridir (kaynak sonuçta), "
          "plastiklerde kuru 23 °C tipik değerdir; plastikler sürünür, uzun süreli yükte emniyet katsayısını büyük seçin.",
          f"{len(ALLOYS)} materials: wrought and cast aluminium, copper, brasses and bronzes, titanium and engineering "
          "plastics. Metal strengths are standard minimum values (source in the results), plastics typical dry values at "
          "23 °C; plastics creep, use a large safety factor for sustained load. Notes are in Turkish."),
    inputs=[
        In("mat", "", ("malzeme", "material"), "", ALLOY_DEFAULT, 1, len(ALLOYS), 0, 1, ALLOY_CHOICES),
        In("S", "S", ("emniyet katsayısı", "safety factor"), "", 1.5, 0.1, 20, 2, 0.1),
    ],
    outputs=[
        Out("cat", "", ("sınıf", "category")),
        Out("codes", "", ("karşılıklar", "equivalents")),
        Out("state", "", ("durum", "condition")),
        Out("rp", "R_p0,2", ("akma dayanımı", "yield strength"), "MPa"),
        Out("rm", "R_m", ("çekme dayanımı", "tensile strength"), "MPa"),
        Out("A", "A", ("kopma uzaması", "elongation at break"), "%"),
        Out("hard", "", ("sertlik", "hardness")),
        Out("sall", "σ_em", ("emniyetli gerilme", "allowable stress"), "MPa", "R_p0,2 / S"),
        Out("ratio", "R_p/R_m", ("akma oranı", "yield ratio"), "", "R_p0,2 / R_m"),
        Out("spec", "R_m/ρ", ("özgül dayanım", "specific strength"), "kN·m/kg", "R_m / ρ"),
        Out("E", "E", ("elastisite modülü", "elastic modulus"), "GPa"),
        Out("nu", "ν", ("Poisson oranı", "Poisson's ratio"), ""),
        Out("G", "G", ("kayma modülü", "shear modulus"), "GPa", "E / 2(1 + ν)"),
        Out("rho", "ρ", ("yoğunluk", "density"), "g/cm³"),
        Out("k", "k", ("ısıl iletkenlik", "thermal conductivity"), "W/(m·K)"),
        Out("cte", "α", ("ısıl genleşme", "thermal expansion"), "10⁻⁶/K"),
        Out("tmax", "T_maks", ("sürekli kullanım sıcaklığı (tipik üst sınır)", "continuous service temperature (typ. max)"),
            "°C"),
        Out("weld", "", ("kaynak edilebilirlik", "weldability")),
        Out("corr", "", ("korozyon dayanımı", "corrosion resistance")),
        Out("note", "", ("not", "note")),
        Out("use", "", ("kullanım", "applications")),
        Out("forms", "", ("ürün biçimleri", "product forms")),
        Out("src", "", ("dayanım değerlerinin kaynağı", "source of strength values")),
    ],
    fn=_alloy,
)


def _idx(product):
    return next(k + 1 for k, m in enumerate(ALLOYS) if m["product"] == product)


CASES = [
    Case("alloy_lib", ("EN AW-6082 T6 profil akma dayanımı", "EN AW-6082 T6 extrusion yield strength"),
         {"mat": _idx("EN AW-6082"), "S": 2}, {"rp": 250, "rm": 290, "sall": 125}, 1e-9,
         "EN 755-2:2016 tablo, 6082 T6 açık profil e ≤ 5 mm: R_p0,2 ≥ 250, R_m ≥ 290 MPa"),
    Case("alloy_lib", ("Ti-6Al-4V tavlı akma dayanımı", "Ti-6Al-4V annealed yield strength"),
         {"mat": _idx("Ti-6Al-4V"), "S": 1.5}, {"rp": 828, "rm": 895, "sall": 552}, 1e-9,
         "ASTM B348 Grade 5: R_p0,2 ≥ 828 MPa (120 ksi), R_m ≥ 895 MPa (130 ksi)"),
    Case("alloy_lib", ("CuAl10Fe5Ni5-C kum döküm", "CuAl10Fe5Ni5-C sand cast"),
         {"mat": _idx("CuAl10Fe5Ni5-C"), "S": 2}, {"rp": 250, "rm": 600, "A": 13}, 1e-9,
         "EN 1982:2017, CC333G GS: R_p0,2 ≥ 250, R_m ≥ 600 MPa, A ≥ %13"),
    Case("alloy_lib", ("Alüminyum kayma modülü", "Aluminium shear modulus"),
         {"mat": _idx("EN AW-6082"), "S": 1}, {"G": 26.316}, 1e-4,
         "Elle: G = E / 2(1 + ν) = 70 / (2 · 1,33) = 26,316 GPa"),
]

CALCS = [STEEL_LIB, ALLOY_LIB]
