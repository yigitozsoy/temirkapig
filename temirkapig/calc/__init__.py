"""Dersler (modüller) ve hesap kataloğu. Yeni hesap: ilgili ders dosyasına Calc ekle, CALCS listesine gir."""
from . import dynamics, elements, fluids, heat, strength, thermo
from .base import Calc, CalcError, In, Out, fmt  # noqa: F401

# kimlik, (Türkçe, English); sıra = sekme sırası
MODULES = [
    ("thermo", ("Termodinamik", "Thermodynamics")),
    ("fluids", ("Akışkanlar mekaniği", "Fluid mechanics")),
    ("elements", ("Makine elemanları", "Machine elements")),
    ("dynamics", ("Makine dinamiği", "Machine dynamics")),
    ("strength", ("Mukavemet", "Strength of materials")),
    ("heat", ("Isı transferi", "Heat transfer")),
]

CALCS = thermo.CALCS + fluids.CALCS + elements.CALCS + dynamics.CALCS + strength.CALCS + heat.CALCS
BY_ID = {c.id: c for c in CALCS}


def in_module(mid):
    return [c for c in CALCS if c.module == mid]
