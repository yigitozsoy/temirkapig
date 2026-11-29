"""Akışkanlar mekaniği."""
import math

from .base import Calc, CalcError, In, Out

G = 9.80665


def friction(re, rel_rough):
    """Darcy sürtünme katsayısı: laminerde 64/Re, değilse Swamee–Jain (Colebrook'a ±%1)."""
    if re < 2300:
        return 64 / re
    return 0.25 / math.log10(rel_rough / 3.7 + 5.74 / re ** 0.9) ** 2


def _pipe(v):
    rho, mu, vel = v["rho"], v["mu"], v["v"]
    d, L, eps = v["d"] / 1000, v["L"], v["eps"] / 1000
    if rho <= 0 or mu <= 0 or vel <= 0 or d <= 0:
        raise CalcError("Yoğunluk, viskozite, hız ve çap sıfırdan büyük olmalı",
                        "Density, viscosity, velocity and diameter must be positive")
    re = rho * vel * d / mu
    f = friction(re, eps / d)
    dp = f * (L / d) * rho * vel ** 2 / 2
    regime = (("laminer", "laminar") if re < 2300 else
              ("geçiş bölgesi", "transitional") if re < 4000 else ("türbülanslı", "turbulent"))
    return {"re": re, "regime": regime, "f": f, "dp": dp / 1000, "hf": dp / (rho * G),
            "q": vel * math.pi * d ** 2 / 4 * 1000}


PIPE = Calc(
    id="pipe_loss", module="fluids",
    name=("Boruda basınç kaybı", "Pipe pressure loss"),
    desc=("Dairesel düz boruda tam gelişmiş akış: Reynolds sayısı, Darcy sürtünme katsayısı (Swamee–Jain) ve "
          "Darcy–Weisbach ile sürekli kayıp. Varsayılanlar 20 °C su, ticari çelik boru.",
          "Fully developed flow in a straight circular pipe: Reynolds number, Darcy friction factor (Swamee–Jain) and "
          "major loss by Darcy–Weisbach. Defaults are water at 20 °C in commercial steel pipe."),
    inputs=[
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 0.01, 30000, 1, 1),
        In("mu", "μ", ("dinamik viskozite", "dynamic viscosity"), "Pa·s", 0.001002, 1e-7, 100, 6, 0.0001),
        In("v", "V", ("ortalama hız", "mean velocity"), "m/s", 2, 0.0001, 500, 3, 0.1),
        In("d", "D", ("iç çap", "inner diameter"), "mm", 50, 0.1, 10000, 2, 1),
        In("L", "L", ("boru boyu", "pipe length"), "m", 10, 0, 1e6, 2, 1),
        In("eps", "ε", ("yüzey pürüzlülüğü", "surface roughness"), "mm", 0.045, 0, 50, 4, 0.005),
    ],
    outputs=[
        Out("re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "ρ·V·D / μ"),
        Out("regime", "", ("akış rejimi", "flow regime"), "", "Re < 2300 laminer"),
        Out("f", "f", ("Darcy sürtünme katsayısı", "Darcy friction factor"), "", "Swamee–Jain"),
        Out("dp", "Δp", ("basınç kaybı", "pressure loss"), "kPa", "f·(L/D)·ρV²/2"),
        Out("hf", "h_f", ("yük kaybı", "head loss"), "m", "Δp / (ρ·g)"),
        Out("q", "Q", ("debi", "flow rate"), "L/s", "V·πD²/4"),
    ],
    fn=_pipe,
)

CALCS = [PIPE]
