"""Makine dinamiği."""
import math

from .base import Calc, CalcError, In, Out


def _sdof(v):
    m, k, c = v["m"], v["k"], v["c"]
    if m <= 0 or k <= 0 or c < 0:
        raise CalcError("Kütle ve yay sabiti sıfırdan büyük, sönüm negatif olmamalı",
                        "Mass and stiffness must be positive, damping non-negative")
    wn = math.sqrt(k / m)
    ccr = 2 * math.sqrt(k * m)
    z = c / ccr
    if z < 1:
        kind = ("az sönümlü", "underdamped") if z > 0 else ("sönümsüz", "undamped")
        wd = wn * math.sqrt(1 - z * z)
    else:
        kind = ("kritik sönümlü", "critically damped") if math.isclose(z, 1, rel_tol=1e-9) else ("aşırı sönümlü", "overdamped")
        wd = float("nan")
    return {"wn": wn, "fn": wn / (2 * math.pi), "tn": 2 * math.pi / wn, "ccr": ccr, "zeta": z, "kind": kind, "wd": wd}


SDOF = Calc(
    id="sdof", module="dynamics",
    name=("Tek serbestlik dereceli titreşim", "Single-degree-of-freedom vibration"),
    desc=("Kütle–yay–sönümleyici sisteminin doğal frekansı, kritik sönüm ve sönüm oranı.",
          "Natural frequency, critical damping and damping ratio of a mass–spring–damper."),
    inputs=[
        In("m", "m", ("kütle", "mass"), "kg", 10, 1e-6, 1e9, 3, 1),
        In("k", "k", ("yay sabiti", "stiffness"), "N/m", 4000, 1e-6, 1e12, 1, 100),
        In("c", "c", ("sönüm katsayısı", "damping coefficient"), "N·s/m", 40, 0, 1e9, 2, 5),
    ],
    outputs=[
        Out("wn", "ωₙ", ("doğal açısal frekans", "natural angular frequency"), "rad/s", "√(k / m)"),
        Out("fn", "fₙ", ("doğal frekans", "natural frequency"), "Hz", "ωₙ / 2π"),
        Out("tn", "Tₙ", ("periyot", "period"), "s", "2π / ωₙ"),
        Out("ccr", "c_kr", ("kritik sönüm", "critical damping"), "N·s/m", "2·√(k·m)"),
        Out("zeta", "ζ", ("sönüm oranı", "damping ratio"), "", "c / c_kr"),
        Out("kind", "", ("sönüm durumu", "damping case"), "", "ζ < 1 az sönümlü"),
        Out("wd", "ω_d", ("sönümlü açısal frekans", "damped angular frequency"), "rad/s", "ωₙ·√(1 − ζ²)"),
    ],
    fn=_sdof,
)

CALCS = [SDOF]
