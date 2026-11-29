"""Mukavemet."""
from .base import Calc, CalcError, In, Out


def _beam(v):
    F, L, E, I, c = v["F"], v["L"], v["E"] * 1e9, v["I"] * 1e-8, v["c"] / 1000
    if L <= 0 or E <= 0 or I <= 0:
        raise CalcError("Açıklık, elastisite modülü ve atalet momenti sıfırdan büyük olmalı",
                        "Span, Young's modulus and second moment of area must be positive")
    M = F * L / 4
    return {"R": F / 2, "M": M, "delta": F * L ** 3 / (48 * E * I) * 1000, "sigma": M * c / I / 1e6,
            "theta": F * L ** 2 / (16 * E * I) * 1000}


BEAM = Calc(
    id="beam_center", module="strength",
    name=("Basit mesnetli kiriş, ortada tekil yük", "Simply supported beam, central point load"),
    desc=("İki ucundan mesnetli prizmatik kirişin ortasına tekil kuvvet: mesnet tepkileri, en büyük eğilme momenti, "
          "sehim ve eğilme gerilmesi (doğrusal elastik, küçük şekil değiştirme).",
          "Point load at mid-span of a prismatic simply supported beam: reactions, maximum bending moment, deflection "
          "and bending stress (linear elastic, small deformation)."),
    inputs=[
        In("F", "F", ("kuvvet", "load"), "N", 1000, 0, 1e9, 1, 100),
        In("L", "L", ("açıklık", "span"), "m", 2, 0.001, 1000, 3, 0.1),
        In("E", "E", ("elastisite modülü", "Young's modulus"), "GPa", 210, 0.001, 2000, 1, 1),
        In("I", "I", ("atalet momenti", "second moment of area"), "cm⁴", 400, 1e-6, 1e9, 2, 10),
        In("c", "c", ("tarafsız eksenden en uzak lif", "extreme fibre distance"), "mm", 50, 0, 1e5, 2, 1),
    ],
    outputs=[
        Out("R", "R", ("mesnet tepkisi (her biri)", "support reaction (each)"), "N", "F / 2"),
        Out("M", "M_max", ("en büyük eğilme momenti", "max bending moment"), "N·m", "F·L / 4"),
        Out("sigma", "σ_max", ("en büyük eğilme gerilmesi", "max bending stress"), "MPa", "M·c / I"),
        Out("delta", "δ_max", ("ortadaki sehim", "mid-span deflection"), "mm", "F·L³ / (48·E·I)"),
        Out("theta", "θ", ("mesnette dönme açısı", "end slope"), "mrad", "F·L² / (16·E·I)"),
    ],
    fn=_beam,
)

CALCS = [BEAM]
