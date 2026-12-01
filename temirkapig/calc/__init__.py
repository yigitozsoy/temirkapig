"""Dersler (modüller) ve hesap kataloğu. Yeni hesap: ilgili ders dosyasına Calc ekle, CALCS listesine gir.

Modül dosyası isteğe bağlı CASES (doğrulama örnekleri), CHECKS (uygunluk denetimleri) ve GROUPS (form bölümleri)
tutabilir; burada ortak checks.CHECKS / groups.GROUPS sözlüklerine eklenir."""
from . import (ballistics, bolts, cases, charts, civil, combustion, cvol, cycles, drives, dynamics, electronics, elements, emach, flight,
               fluidpower, fluids, fracture, gears, heat, hvac, ice, jet, linalg, manuf, materials, mechanisms, numeric, power,
               shafts, stats, strength, thermo, turbo, welds)
from . import checks as _checks
from . import groups as _groups
from .base import Calc, CalcError, Case, In, Out, fmt  # noqa: F401

# kimlik, (Türkçe, English); sıra = ağaç sırası
MODULES = [
    ("thermo", ("Termodinamik", "Thermodynamics")),
    ("chem", ("Kimya ve yanma", "Chemistry and combustion")),
    ("engine", ("Motorlar ve itki", "Engines and propulsion")),
    ("fluids", ("Akışkanlar mekaniği", "Fluid mechanics")),
    ("cvol", ("Kontrol hacmi", "Control volume")),
    ("turbo", ("Pompa ve türbinler", "Pumps and turbines")),
    ("fluidpower", ("Hidrolik ve pnömatik", "Hydraulics and pneumatics")),
    ("gears", ("Dişliler", "Gears")),
    ("bolts", ("Cıvata bağlantıları", "Bolted joints")),
    ("welds", ("Kaynaklı bağlantılar", "Welded joints")),
    ("shafts", ("Mil ve rulmanlar", "Shafts and bearings")),
    ("drives", ("Kayış ve zincir", "Belts and chains")),
    ("elem", ("Makine elemanları", "Machine elements")),
    ("mech", ("Mekanizmalar", "Mechanisms")),
    ("dynamics", ("Makine dinamiği", "Machine dynamics")),
    ("flight", ("Uçuş mekaniği", "Flight mechanics")),
    ("ballistics", ("Dış balistik", "Exterior ballistics")),
    ("strength", ("Mukavemet", "Strength of materials")),
    ("fracture", ("Kırılma mekaniği", "Fracture mechanics")),
    ("civil", ("Betonarme ve yapı malzemeleri", "Reinforced concrete")),
    ("heat", ("Isı transferi", "Heat transfer")),
    ("hvac", ("Isıtma, soğutma ve klima", "HVAC")),
    ("manuf", ("İmalat", "Manufacturing")),
    ("charts", ("Diyagramlar", "Charts")),
    ("mat", ("Malzemeler", "Materials")),
    ("power", ("Elektrik tesisatı ve güç", "Power systems")),
    ("emach", ("Elektrik makineleri", "Electrical machines")),
    ("electronics", ("Elektronik devreler", "Electronic circuits")),
    ("stats", ("Ölçme ve veri değerlendirme", "Measurement and data analysis")),
    ("numeric", ("Sayısal analiz", "Numerical analysis")),
    ("linalg", ("Lineer cebir", "Linear algebra")),
]
# bölüm: "mech" (Makine), "elec" (Elektrik Elektronik) ya da "math" (Matematik ve Bilgisayar); listede olmayan "mech"
SECTION = {"power": "elec", "emach": "elec", "electronics": "elec", "stats": "math", "numeric": "math", "linalg": "math"}

_MODS = (thermo, cycles, combustion, ice, jet, fluids, cvol, turbo, fluidpower, gears, bolts, welds, shafts, drives, elements, mechanisms,
         dynamics, flight, ballistics, strength, fracture, civil, heat, hvac, manuf, charts, materials, power, emach,
         electronics, stats, numeric, linalg)
CALCS = [c for m in _MODS for c in m.CALCS]
BY_ID = {c.id: c for c in CALCS}
CASES = list(cases.CASES) + [k for m in _MODS for k in getattr(m, "CASES", [])]
for _m in _MODS:
    _checks.CHECKS.update(getattr(_m, "CHECKS", {}))
    _groups.GROUPS.update(getattr(_m, "GROUPS", {}))


def in_module(mid):
    return [c for c in CALCS if c.module == mid]


def section_of(mid):
    return SECTION.get(mid, "mech")


def modules_in(sec):
    """Bölümdeki (hesabı olan) modüller, sıralı."""
    return [(mid, name) for mid, name in MODULES if section_of(mid) == sec and in_module(mid)]
