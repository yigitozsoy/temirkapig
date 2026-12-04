"""Elektrik tesisatı ve elektrik makineleri (module="power", "emach"): elle hesaplanan sonuçlar (formül testte yeniden
yazılır, modül çağrılmadan), orantı / yön denetimleri ve her seçenekte hesap + denetim + 2B çizim."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401

POWER = ("cable", "pf_correction", "short_circuit", "three_phase", "earthing", "lighting", "ups_battery")
EMACH = ("induction_motor", "transformer", "generator")


def run(check):
    from temirkapig import calc
    B = calc.BY_ID
    tan = lambda c: math.tan(math.acos(c))                       # noqa: E731

    # -- kompanzasyon: Q = P·tan φ
    r = B["pf_correction"].run({"P": 100, "c1": 0.75, "c2": 0.99})
    check("kompanzasyon Q₁", r["Q1"], 100 * tan(0.75))
    check("kompanzasyon Q₂", r["Q2"], 100 * tan(0.99))
    check("kompanzasyon Q_c", r["Qc"], 100 * (tan(0.75) - tan(0.99)))
    check("kompanzasyon S₁", r["S1"], 100 / 0.75)

    # -- dengesiz üç faz (yıldız): faz akımı P / (U₀ cos φ), toplam güçler
    r = B["three_phase"].run({"U": 400, "Pa": 10, "ca": 0.9, "Pb": 9, "cb": 0.85, "Pc": 8, "cc": 0.8})
    U0 = 400 / math.sqrt(3)
    check("üç faz I_a", r["Ia"], 10000 / (U0 * 0.9))
    check("üç faz P", r["P"], 27)
    Q = 10 * tan(0.9) + 9 * tan(0.85) + 8 * tan(0.8)
    check("üç faz Q", r["Q"], Q)
    check("üç faz S", r["S"], math.hypot(27, Q))

    # -- kısa devre (IEC 60909): şebeke ve trafo empedansı
    r = B["short_circuit"].run({})
    check("kısa devre Z_Q = c·U²/S_k", r["ZQ"], 1.1 * 400 ** 2 / 500e6 * 1e3)
    check("trafo anma akımı", r["In2"], 630e3 / (math.sqrt(3) * 400))
    check("Z_T = K_T·u_k·U²/S_n", r["ZT"], r["KT"] * 0.06 * 400 ** 2 / 630e3 * 1e3)
    assert r["Ik3b"] > r["Ik3e"] > r["Ik1min"] > 0                # hat ucunda kısa devre akımı düşer
    assert r["ipb"] > math.sqrt(2) * r["Ik3b"]                    # darbe akımı κ > 1

    # -- kablo: akım ve gerilim düşümü
    c = B["cable"]
    r = c.run({})
    check("kablo I_b = P/(√3·U·cos φ)", r["Ib"], 30000 / (math.sqrt(3) * 400 * 0.85))
    r2 = c.run({"L": 100})
    check("gerilim düşümü boyla orantılı", r2["du"] / r["du"], 2, 0.02)
    assert r["Iz"] >= r["In"] >= r["Ib"], "I_b ≤ I_n ≤ I_z"

    # -- topraklama çubuğu: R = ρ/(2πL)·(ln(8L/d) − 1)
    r = B["earthing"].run({})
    check("çubuk topraklayıcı R₁", r["R1"], 100 / (2 * math.pi * 3) * (math.log(8 * 3 / 0.02) - 1))

    # -- aydınlatma: lümen yöntemi
    r = B["lighting"].run({})
    check("oda indeksi k", r["k"], 80 / (2.15 * 18))
    check("ortalama aydınlık E_m", r["Em"], r["N"] * 4000 * 0.6 * 0.8 / 80)
    assert r["Em"] >= 500 and r["N"] == r["nx"] * r["ny"]

    # -- UPS
    r = B["ups_battery"].run({})
    check("UPS S = P/pf", r["S"], 5 / 0.9)
    check("UPS akü akımı", r["Idc"], 5000 / 0.92 / 192)
    assert r["tact"] >= 30                                        # seçilen akü istenen süreyi karşılar

    # -- asenkron motor
    r = B["induction_motor"].run({})
    check("senkron devir", r["ns"], 1500)
    check("kayma", r["s"], (1500 - 1465) / 1500 * 100)
    check("anma momenti", r["Mn"], 15000 / (2 * math.pi * 1465 / 60))
    check("anma akımı", r["In"], 15000 / 0.922 / (math.sqrt(3) * 400 * 0.84))
    check("yıldız-üçgen akımı 1/3", r["IkY"], r["Ik"] / 3)
    check("yıldız-üçgen momenti 1/3", r["MaY"], r["Ma"] / 3)

    # -- transformatör
    r = B["transformer"].run({})
    Sn = r["S"] / 0.75
    check("trafo u_r = P_k/S_n", r["ur"], 8200 / (Sn * 1e3) * 100)
    check("trafo u_x", r["ux"], math.sqrt(6 ** 2 - r["ur"] ** 2))
    check("trafo kayıp P₀ + β²P_k", r["PL"], 750 + 0.75 ** 2 * 8200)
    check("en verimli yük", r["bopt"], math.sqrt(750 / 8200))
    assert r["etamax"] >= r["eta"]

    # -- jeneratör
    r = B["generator"].run({})
    check("jeneratör sürekli yük", r["Prun"], 120 * 0.8)
    assert r["Sstd"] >= r["Sreq"]

    n = sweep(POWER + EMACH)
    print(f"ok   {n} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in POWER + EMACH])


if __name__ == "__main__":
    standalone(run)
