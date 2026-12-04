"""Isı transferi (module="heat"): elle hesaplanan sonuçlar (formül testte yeniden yazılır), enerji dengeleri, yön
denetimleri ve her seçenekte hesap + denetim + 2B çizim."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401

IDS = ("plane_wall", "composite_wall", "pipe_insulation", "fin", "heat_exchanger", "convection", "radiation", "lumped")
SIGMA = 5.670374419e-8


def run(check):
    from temirkapig import calc
    B = calc.BY_ID

    r = B["plane_wall"].run({"k": 0.8, "A": 10, "L": 200, "t1": 20, "t2": 0})
    check("düz duvar R = L/(kA)", r["R"], 0.2 / (0.8 * 10))
    check("düz duvar Q", r["q"], 20 / 0.025)
    check("ısı akısı", r["qf"], 80)

    r = B["composite_wall"].run({})
    check("çok katmanlı U = 1/R", r["U"], 1 / r["Rt"])
    check("çok katmanlı q = U·ΔT", r["q"], r["U"] * 32)
    check("iç yüzey sıcaklığı", r["Tsi"], 20 - r["q"] * 0.13)
    check("dış yüzey sıcaklığı", r["Tse"], -12 + r["q"] * 0.04)
    assert r["Tsi"] > r["Tmould"] > r["Tdew"]

    r = B["pipe_insulation"].run({})
    check("boru: toplam kayıp q·L", r["Q"], r["q"] * 50)
    check("yalıtım verimi 1 − q/q₀", r["eff"], (1 - r["q"] / r["q0"]) * 100)
    assert 20 < r["Ts"] < 80
    assert B["pipe_insulation"].run({"tins": 60})["q"] < r["q"]   # kalın yalıtım daha az kayıp

    r = B["fin"].run({})
    assert 0 < r["eta"] <= 100 and r["Ttip"] < 80
    assert B["fin"].run({"L": 60})["eta"] < r["eta"]              # uzun kanat daha az verimli
    r1 = B["fin"].run({"tip": 1})                                 # yalıtılmış uç: η = tanh(mL)/(mL)
    check("yalıtılmış uç kanat verimi", r1["eta"], math.tanh(r1["mL"]) / r1["mL"] * 100)

    for kind in (1, 2, 3, 4, 5):
        r = B["heat_exchanger"].run({"kind": kind})
        Cmin, Cmax = min(r["Ch"], r["Cc"]), max(r["Ch"], r["Cc"])
        check(f"ısı değiştirici {kind}: NTU = UA/C_min", r["NTU"], r["Uf"] * 4 / (Cmin * 1000))
        check(f"ısı değiştirici {kind}: Q = ε·C_min·ΔT", r["Q"], r["eps"] * Cmin * 75)
        check(f"ısı değiştirici {kind}: sıcak taraf dengesi", r["Tho"], 90 - r["Q"] / r["Ch"])
        check(f"ısı değiştirici {kind}: soğuk taraf dengesi", r["Tco"], 15 + r["Q"] / r["Cc"])
        if kind == 2:
            N, Cr = r["NTU"], Cmin / Cmax
            check("ters akış ε-NTU", r["eps"], (1 - math.exp(-N * (1 - Cr))) / (1 - Cr * math.exp(-N * (1 - Cr))))
        if kind == 1:
            N, Cr = r["NTU"], Cmin / Cmax
            check("paralel akış ε-NTU", r["eps"], (1 - math.exp(-N * (1 + Cr))) / (1 + Cr))

    r = B["convection"].run({})
    check("taşınım Re = VD/ν", r["Re"], 1 * 0.025 / r["nu"])
    check("taşınım h = Nu·k/D", r["h"], r["Nu"] * r["k"] / 0.025)
    check("taşınım Q = hAΔT", r["Q"], r["h"] * r["A"] * 40)

    r = B["radiation"].run({"geo": 1, "n": 0})
    E = SIGMA * (773.15 ** 4 - 323.15 ** 4)
    check("paralel levha ışınımı", r["Q"], E / (1 / 0.8 + 1 / 0.8 - 1), 2e-4)
    r = B["radiation"].run({"geo": 1, "n": 1, "es": 0.1})
    check("tek siper", r["Q"], E / ((1 / 0.8 + 1 / 0.8 - 1) + (2 / 0.1 - 1)), 2e-4)

    r = B["lumped"].run({})
    check("toplu kapasite T(t)", r["Tend"], 25 + 275 * math.exp(-1800 / r["tau"]))
    assert r["Bi"] < 0.1

    n = sweep(IDS)
    print(f"ok   {n} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in IDS])


if __name__ == "__main__":
    standalone(run)
