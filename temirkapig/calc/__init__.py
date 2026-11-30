"""Dersler (modüller) ve hesap kataloğu. Yeni hesap: ilgili ders dosyasına Calc ekle, CALCS listesine gir."""
from . import bolts, charts, cycles, drives, dynamics, elements, fluids, gears, heat, materials, mechanisms, shafts, strength, thermo, turbo
from .base import Calc, CalcError, In, Out, fmt  # noqa: F401

# kimlik, (Türkçe, English); sıra = sekme sırası
MODULES = [
    ("thermo", ("Termodinamik", "Thermodynamics")),
    ("fluids", ("Akışkanlar mekaniği", "Fluid mechanics")),
    ("turbo", ("Pompa ve türbinler", "Pumps and turbines")),
    ("gears", ("Dişliler", "Gears")),
    ("bolts", ("Cıvata bağlantıları", "Bolted joints")),
    ("shafts", ("Mil ve rulmanlar", "Shafts and bearings")),
    ("drives", ("Kayış ve zincir", "Belts and chains")),
    ("elem", ("Makine elemanları", "Machine elements")),
    ("mech", ("Mekanizmalar", "Mechanisms")),
    ("dynamics", ("Makine dinamiği", "Machine dynamics")),
    ("strength", ("Mukavemet", "Strength of materials")),
    ("heat", ("Isı transferi", "Heat transfer")),
    ("charts", ("Diyagramlar", "Charts")),
    ("mat", ("Malzemeler", "Materials")),
]

CALCS = thermo.CALCS + cycles.CALCS + fluids.CALCS + turbo.CALCS + gears.CALCS + bolts.CALCS + shafts.CALCS + drives.CALCS + elements.CALCS + mechanisms.CALCS + dynamics.CALCS + strength.CALCS + heat.CALCS + charts.CALCS + materials.CALCS
BY_ID = {c.id: c for c in CALCS}


def in_module(mid):
    return [c for c in CALCS if c.module == mid]
