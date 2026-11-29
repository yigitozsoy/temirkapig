"""Makine elemanları."""
import math

from .base import Calc, CalcError, In, Out


def _spur(v):
    m, z1, z2, a_deg = v["m"], v["z1"], v["z2"], v["alpha"]
    if m <= 0 or z1 < 1 or z2 < 1:
        raise CalcError("Modül ve diş sayıları sıfırdan büyük olmalı", "Module and tooth counts must be positive")
    d1, d2 = m * z1, m * z2
    al = math.radians(a_deg)
    return {
        "i": z2 / z1,
        "d1": d1, "d2": d2,
        "da1": d1 + 2 * m, "da2": d2 + 2 * m,
        "df1": d1 - 2.5 * m, "df2": d2 - 2.5 * m,
        "db1": d1 * math.cos(al), "db2": d2 * math.cos(al),
        "a": (d1 + d2) / 2,
        "p": math.pi * m,
    }


SPUR = Calc(
    id="spur_pair", module="elements",
    name=("Düz dişli çifti", "Spur gear pair"),
    desc=("Standart (kaydırmasız) evolvent düz dişli çiftinin ana ölçüleri. Baş yüksekliği m, taban yüksekliği 1,25·m.",
          "Main dimensions of a standard (unshifted) involute spur gear pair. Addendum m, dedendum 1.25·m."),
    inputs=[
        In("m", "m", ("modül", "module"), "mm", 3, 0.1, 100, 2, 0.25),
        In("z1", "z₁", ("pinyon diş sayısı", "pinion teeth"), "", 20, 1, 1000, 0, 1),
        In("z2", "z₂", ("çark diş sayısı", "gear teeth"), "", 60, 1, 1000, 0, 1),
        In("alpha", "α", ("kavrama açısı", "pressure angle"), "°", 20, 1, 45, 1, 0.5),
    ],
    outputs=[
        Out("i", "i", ("çevrim oranı", "gear ratio"), "", "z₂ / z₁"),
        Out("d1", "d₁", ("pinyon bölüm dairesi", "pinion pitch diameter"), "mm", "m·z₁"),
        Out("d2", "d₂", ("çark bölüm dairesi", "gear pitch diameter"), "mm", "m·z₂"),
        Out("a", "a", ("eksenler arası", "centre distance"), "mm", "(d₁ + d₂) / 2"),
        Out("da1", "d_a1", ("pinyon baş dairesi", "pinion tip diameter"), "mm", "d₁ + 2m"),
        Out("da2", "d_a2", ("çark baş dairesi", "gear tip diameter"), "mm", "d₂ + 2m"),
        Out("df1", "d_f1", ("pinyon taban dairesi", "pinion root diameter"), "mm", "d₁ − 2,5m"),
        Out("df2", "d_f2", ("çark taban dairesi", "gear root diameter"), "mm", "d₂ − 2,5m"),
        Out("db1", "d_b1", ("pinyon temel dairesi", "pinion base diameter"), "mm", "d₁·cos α"),
        Out("db2", "d_b2", ("çark temel dairesi", "gear base diameter"), "mm", "d₂·cos α"),
        Out("p", "p", ("adım", "circular pitch"), "mm", "π·m"),
    ],
    fn=_spur,
)

CALCS = [SPUR]
