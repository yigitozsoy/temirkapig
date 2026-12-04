"""Kaynak ve akışkan gücü (module="welds", "fluidpower"): EN 1993-1-8 köşe / alın kaynağı, kaynak grubu, hidrolik /
pnömatik silindir, hidrolik hat ve akümülatör; elle hesaplanan sonuçlar (formül testte yeniden yazılır), yön denetimleri
ve her seçenekte hesap + denetim + 2B çizim."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401

WELDS = ("fillet_weld", "butt_weld", "weld_group")
FLUIDP = ("hyd_cylinder", "pneu_cylinder", "hyd_line", "accumulator")


def run(check):
    from temirkapig import calc
    B = calc.BY_ID

    # -- köşe kaynağı (iki dikiş, S235): yönsel yöntem
    r = B["fillet_weld"].run({})
    Aw, Ww = 2 * 5 * 200, 2 * 5 * 200 ** 2 / 6
    check("köşe kaynağı A_w", r["Aw"], Aw)
    check("köşe kaynağı W_w", r["Ww"], Ww)
    n = 100e3 / Aw + 6e6 / Ww
    check("σ⊥ = τ⊥ = n/√2", r["sp"], n / math.sqrt(2))
    check("τ∥ = V/A_w", r["tl"], 60e3 / Aw)
    seq = math.sqrt((n / math.sqrt(2)) ** 2 + 3 * ((n / math.sqrt(2)) ** 2 + (60e3 / Aw) ** 2))
    check("eşdeğer gerilme", r["seq"], seq)
    check("sınır f_u/(β_w·γ_M2)", r["fe"], 360 / (0.8 * 1.25))
    check("kullanım", r["util"], seq / r["fe"] * 100)
    assert B["fillet_weld"].run({"a": 7})["util"] < r["util"]

    # -- alın kaynağı + yorulma (m = 3)
    r = B["butt_weld"].run({})
    check("alın kaynağı σ", r["sig"], 150e3 / (12 * 200) + 2e6 / (12 * 200 ** 2 / 6))
    check("alın kaynağı τ", r["tau"], 40e3 / (12 * 200))
    check("alın kaynağı σ_eş", r["seq"], math.sqrt(r["sig"] ** 2 + 3 * r["tau"] ** 2))
    check("yorulma ömrü N = 2·10⁶ (Δσ_R/Δσ)³", r["N"], 2e6 * (r["dsR"] / r["ds"]) ** 3)

    # -- eksantrik kaynak grubu
    r = B["weld_group"].run({})
    check("grup dikiş boyu", r["l"], 2 * 150 + 250)
    check("grup A_w", r["Aw"], 6 * 550)
    check("doğrudan kayma P/A_w", r["tv"], 80e3 / 3300)

    # -- hidrolik silindir
    r = B["hyd_cylinder"].run({})
    A1, A2 = math.pi / 4 * 80 ** 2, math.pi / 4 * (80 ** 2 - 56 ** 2)
    check("A₁", r["A1"], A1 / 100)
    check("A₂", r["A2"], A2 / 100)
    check("itme kuvveti p·A₁·η_hm", r["F1"], 160e5 * A1 * 1e-6 * 0.95 / 1000)
    check("debi A₁·v", r["Q"], A1 * 100 * 60 / 1e6)
    check("Euler burkulma kuvveti", r["Fk"], math.pi ** 2 * 210e3 * math.pi * 56 ** 4 / 64 / r["Lk"] ** 2 / 1000, 2e-3)

    # -- pnömatik silindir
    r = B["pneu_cylinder"].run({})
    check("pnömatik A₁", r["A1"], math.pi / 4 * 50 ** 2 / 100)
    check("pnömatik teorik kuvvet", r["F1th"], 6e5 * math.pi / 4 * 0.05 ** 2)
    check("pnömatik gerçek kuvvet", r["F1"], r["F1th"] * 0.9)

    # -- hidrolik hat: laminer λ = 75/Re
    r = B["hyd_line"].run({})
    v = 60e-3 / 60 / (math.pi / 4 * (r["di"] / 1000) ** 2)
    check("hat hızı", r["v"], v)
    check("Re", r["Re"], v * r["di"] / 1000 / 46e-6)
    check("λ = 75/Re", r["lam"], 75 / r["Re"])
    check("sürtünme kaybı", r["dpf"], r["lam"] * 5 / (r["di"] / 1000) * 870 * v ** 2 / 2 / 1e5)

    # -- akümülatör: Boyle–Mariotte / adyabatik
    for mode, nn in ((1, 1.0), (2, 1.4)):
        r = B["accumulator"].run({"mode": mode})
        p0, p1, p2 = 90 + 1.01325, 100 + 1.01325, 200 + 1.01325     # mutlak basınç (çalışma sıcaklığında)
        check(f"akümülatör V₀ (n = {nn})", r["V0"], 2 / ((p0 / p1) ** (1 / nn) - (p0 / p2) ** (1 / nn)), 2e-3)

    n = sweep(WELDS + FLUIDP)
    print(f"ok   {n} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in WELDS + FLUIDP])


if __name__ == "__main__":
    standalone(run)
