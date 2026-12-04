"""İmalat ve dinamik (module="manuf", "dynamics"): talaş kaldırma (Kienzle), sac büküm (DIN 6935), tolerans zinciri,
tek serbestlik dereceli titreşim, tahrik seçimi ve titreşim yalıtımı; elle hesaplanan sonuçlar (formül testte yeniden
yazılır), yön denetimleri ve her seçenekte hesap + denetim + 2B çizim."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401

MANUF = ("turning", "milling", "drilling", "sheet_bending", "tolerance_stack")
DYN = ("sdof", "drive_sizing", "vib_isolation")
G = 9.80665


def run(check):
    from temirkapig import calc
    B = calc.BY_ID

    # -- tornalama
    r = B["turning"].run({})
    check("torna devri 1000·v_c/(πD)", r["n"], 1000 * 180 / (math.pi * 60))
    check("ilerleme hızı", r["vf"], r["n"] * 0.25)
    check("talaş hacmi v_c·f·a_p", r["Q"], 180 * 0.25 * 2)
    check("talaş kalınlığı f·sin κ", r["h"], 0.25 * math.sin(math.radians(95)))
    check("kesme kuvveti k_c·a_p·f", r["Fc"], r["kc"] * 2 * 0.25)
    check("kesme gücü F_c·v_c", r["Pc"], r["Fc"] * 180 / 60000)
    check("teorik pürüzlülük f²/(8r)", r["Rt"], 0.25 ** 2 / (8 * 0.8) * 1000)
    assert B["turning"].run({"f": 0.4})["kc"] < r["kc"]          # kalın talaşta özgül kuvvet düşer

    r = B["milling"].run({})
    check("freze devri", r["n"], 1000 * 180 / (math.pi * 50))
    check("freze ilerlemesi f_z·z·n", r["vf"], 0.12 * 4 * r["n"])
    check("freze talaş hacmi", r["Q"], 30 * 3 * r["vf"] / 1000)

    r = B["drilling"].run({})
    check("matkap devri", r["n"], 1000 * 25 / (math.pi * 10))
    check("matkap talaş hacmi", r["Q"], math.pi / 4 * 10 ** 2 * r["vf"] / 1000)

    # -- sac büküm (DIN 6935 düzeltme katsayısı)
    r = B["sheet_bending"].run({})
    K = (0.65 + 0.5 * math.log10(2.5 / 2)) / 2
    check("K faktörü (DIN 6935)", r["K"], K)
    BA = math.pi / 2 * (2.5 + K * 2)
    check("büküm payı", r["BA"], BA)
    check("dış geri çekme", r["OSSB"], (2.5 + 2) * math.tan(math.radians(45)))
    check("açınım boyu", r["Lf"], 50 + 30 - (2 * r["OSSB"] - BA))

    # -- tolerans zinciri: en kötü durum ve RSS
    r = B["tolerance_stack"].run({})
    T = (0.1, 0.12, 0.1, 0.12)
    check("en kötü durum toleransı", r["Twc"], sum(T))
    check("istatistik (RSS) tolerans", r["Trss"], math.sqrt(sum(t * t for t in T)))
    check("aralık", r["Lmax"] - r["Lmin"], r["Twc"])

    # -- tek serbestlik dereceli sistem
    r = B["sdof"].run({"m": 10, "k": 4000, "c": 40})
    check("ω_n = √(k/m)", r["wn"], 20)
    check("ζ = c/(2√(km))", r["zeta"], 0.1)
    check("ω_d", r["wd"], 20 * math.sqrt(1 - 0.01))
    check("kritik sönüm", r["ccr"], 400)

    # -- titreşim yalıtımı
    r = B["vib_isolation"].run({})
    W = 800 * G / 4
    check("takoz başına yük", r["Wm"], W)
    check("statik çökme", r["dd"], W / 250)
    fn = math.sqrt(G / (r["dd"] / 1000)) / (2 * math.pi)
    check("doğal frekans √(g/δ)/2π", r["fn"], fn)
    rr = 1480 / 60 / fn
    check("frekans oranı", r["r"], rr)
    TR = math.sqrt((1 + (2 * 0.05 * rr) ** 2) / ((1 - rr ** 2) ** 2 + (2 * 0.05 * rr) ** 2))
    check("iletkenlik TR", r["TR"], TR)

    # -- tahrik seçimi (yatay konveyör)
    r = B["drive_sizing"].run({})
    F = 1000 * G * 0.05
    check("çekme kuvveti m·g·μ", r["F"], F)
    check("tambur devri", r["nL"], 0.5 / (math.pi * 0.25) * 60)
    check("tambur momenti", r["ML"], F * 0.125)
    check("yük gücü", r["PL"], F * 0.5 / 1000)
    assert r["Pst"] <= r["PN"] and r["kreq"] <= 1.5             # sürekli güç ve kalkış momenti (k_M) sınırı

    n = sweep(MANUF + DYN)
    print(f"ok   {n} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in MANUF + DYN])


if __name__ == "__main__":
    standalone(run)
