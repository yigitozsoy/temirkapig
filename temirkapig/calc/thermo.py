"""Termodinamik."""
from .base import Calc, CalcError, In, Out

K0 = 273.15


def _carnot(v):
    th, tl = v["th"] + K0, v["tl"] + K0
    if tl <= 0 or th <= tl:
        raise CalcError("Sıcak kaynak soğuktan sıcak olmalı (mutlak sıcaklıklar pozitif)",
                        "The hot reservoir must be hotter than the cold one (absolute temperatures positive)")
    return {"thk": th, "tlk": tl, "eta": 1 - tl / th, "copr": tl / (th - tl), "cophp": th / (th - tl)}


CARNOT = Calc(
    id="carnot", module="thermo",
    name=("Carnot çevrimi", "Carnot cycle"),
    desc=("İki ısıl kaynak arasında çalışan tersinir makine: ısı makinesi verimi, soğutma ve ısı pompası etkinlik katsayıları.",
          "Reversible engine between two reservoirs: heat engine efficiency, refrigerator and heat pump COP."),
    inputs=[
        In("th", "T_H", ("sıcak kaynak", "hot reservoir"), "°C", 500, -273, 5000, 1, 10),
        In("tl", "T_L", ("soğuk kaynak", "cold reservoir"), "°C", 25, -273, 5000, 1, 5),
    ],
    outputs=[
        Out("thk", "T_H", ("sıcak kaynak, mutlak", "hot reservoir, absolute"), "K", "T + 273,15"),
        Out("tlk", "T_L", ("soğuk kaynak, mutlak", "cold reservoir, absolute"), "K", "T + 273,15"),
        Out("eta", "η", ("ısıl verim", "thermal efficiency"), "", "1 − T_L / T_H"),
        Out("copr", "COP_R", ("soğutma etkinliği", "refrigerator COP"), "", "T_L / (T_H − T_L)"),
        Out("cophp", "COP_HP", ("ısı pompası etkinliği", "heat pump COP"), "", "T_H / (T_H − T_L)"),
    ],
    fn=_carnot,
)

CALCS = [CARNOT]
