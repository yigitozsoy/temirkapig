"""Isı transferi."""
from .base import Calc, CalcError, In, Out


def _wall(v):
    k, A, L = v["k"], v["A"], v["L"] / 1000
    if k <= 0 or A <= 0 or L <= 0:
        raise CalcError("Isıl iletkenlik, alan ve kalınlık sıfırdan büyük olmalı",
                        "Conductivity, area and thickness must be positive")
    R = L / (k * A)
    q = (v["t1"] - v["t2"]) / R
    return {"R": R, "q": q, "qf": q / A}


WALL = Calc(
    id="plane_wall", module="heat",
    name=("Düzlem duvarda iletim", "Conduction through a plane wall"),
    desc=("Tek katmanlı düzlem duvarda kararlı, tek boyutlu ısı iletimi (Fourier yasası).",
          "Steady one-dimensional conduction through a single-layer plane wall (Fourier's law)."),
    inputs=[
        In("k", "k", ("ısıl iletkenlik", "thermal conductivity"), "W/m·K", 0.8, 1e-4, 5000, 3, 0.05),
        In("A", "A", ("yüzey alanı", "area"), "m²", 10, 1e-6, 1e6, 3, 1),
        In("L", "L", ("kalınlık", "thickness"), "mm", 200, 0.001, 1e5, 2, 10),
        In("t1", "T₁", ("iç yüzey sıcaklığı", "inner surface temperature"), "°C", 20, -273, 5000, 1, 1),
        In("t2", "T₂", ("dış yüzey sıcaklığı", "outer surface temperature"), "°C", 0, -273, 5000, 1, 1),
    ],
    outputs=[
        Out("R", "R", ("ısıl direnç", "thermal resistance"), "K/W", "L / (k·A)"),
        Out("q", "Q̇", ("ısı akışı", "heat rate"), "W", "(T₁ − T₂) / R"),
        Out("qf", "q″", ("ısı akısı", "heat flux"), "W/m²", "Q̇ / A"),
    ],
    fn=_wall,
)

CALCS = [WALL]
