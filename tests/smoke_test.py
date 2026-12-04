"""Duman testi: hesapların bilinen sonuçları, biçimlendirme, arayüzün kurulması (pencere ekranda değil).

Kullanım: python tests/smoke_test.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import area_tests, check, fails, run_cases  # noqa: E402


def main():
    from temirkapig import calc
    from temirkapig.calc.base import CalcError, fmt

    ids = [c.id for c in calc.CALCS]
    assert len(ids) == len(set(ids)), "yinelenen hesap kimliği"
    for c in calc.CALCS:
        assert c.module in dict(calc.MODULES), c.id
        c.run(c.defaults())                              # varsayılanlarla hata vermemeli

    r = calc.BY_ID["spur_pair"].run({"m": 3, "z1": 20, "z2": 60, "alpha": 20})
    check("dişli a", r["a"], 120)
    check("dişli d1", r["d1"], 60)
    check("dişli d2", r["d2"], 180)
    check("dişli da1", r["da1"], 66)
    check("dişli p", r["p"], 3 * math.pi)
    check("dişli i", r["i"], 3)

    r = calc.BY_ID["carnot"].run({"th": 500, "tl": 25})
    check("Carnot η", r["eta"], 1 - 298.15 / 773.15)
    try:
        calc.BY_ID["carnot"].run({"th": 20, "tl": 25})
        fails.append("Carnot TH<TL hata vermedi")
    except CalcError:
        print("ok   Carnot TH ≤ TL → CalcError")

    pipe = calc.BY_ID["pipe_loss"]
    v = pipe.defaults()
    v["mu"] = 0.001
    r = pipe.run(v)
    check("boru Re", r["re"], 99800)
    check("boru Q", r["q"], math.pi * 0.025 ** 2 * 2 * 1000)

    r = calc.BY_ID["sdof"].run({"m": 10, "k": 4000, "c": 40})
    check("titreşim ωn", r["wn"], 20)
    check("titreşim ccr", r["ccr"], 400)
    check("titreşim ζ", r["zeta"], 0.1)

    strength(check)

    r = calc.BY_ID["plane_wall"].run(calc.BY_ID["plane_wall"].defaults())
    check("duvar Q", r["q"], 800)

    for x, tr_, want in [(2.375, True, "2,375"), (2.375, False, "2.375"), (float("nan"), True, "—")]:
        got = fmt(x, tr_)
        print(f"{'ok  ' if got == want else 'HATA'} fmt({x}) = {got!r}")
        if got != want:
            fails.append(f"fmt {x}")

    # cıvata bağlantıları (elle: M12 P=1,75 d2=10,863 s=18 dh=13,5; M16 A_s=157)
    r = calc.BY_ID["bolt_torque"].run({"d": 12, "cls": 8.8, "Fon": 30, "muG": 0.14, "muK": 0.14})
    check("cıvata φ", r["phi"], math.degrees(math.atan(1.75 / (math.pi * 10.863))))
    check("cıvata ρ'", r["rho"], math.degrees(math.atan(0.14 / math.cos(math.radians(30)))))
    check("cıvata M_K", r["MK"], 30000 * 0.14 * (18 + 13.5) / 4 / 1000)
    check("cıvata R_e 8.8", r["Re"], 640)
    r = calc.BY_ID["bolt_flange"].run({})
    check("flanş F", r["F"], 1.6 * math.pi * 200 ** 2 / 4 / 1000)
    check("flanş F_max = F_k + F_i", r["Fmax"], r["Fk"] + r["Fi"])
    r = calc.BY_ID["bolt_count"].run({})
    check("cıvata F_em", r["Fem"], 640 * 157 / (1.5 * 1.3) / 1000)
    assert r["n"] % 4 == 0 and r["t"] <= r["tmax"] + 1e-9, r
    r = calc.BY_ID["bolt_shear"].run({})
    check("sürtünmeli F_ön", r["Fon"], 1.3 * 12 / (0.15 * 1 * 4))
    assert calc.BY_ID["bolt_flange"].show("d", 16) == "M16" and calc.BY_ID["bolt_flange"].show("cls", 10.9) == "10.9"

    # pompa ve türbinler (elle: Euler, Wiesner kayması, Pelton)
    g = 9.81
    r = calc.BY_ID["pump_euler"].run(calc.BY_ID["pump_euler"].defaults())
    u2, cm2 = math.pi * 0.29 * 1450 / 60, 120 / 3600 / (math.pi * 0.29 * 0.016)
    check("çark u₂", r["u2"], u2)
    check("çark c_m2", r["cm2"], cm2)
    check("çark c_u2∞", r["cu2i"], u2 - cm2 / math.tan(math.radians(25)))
    check("çark H_th∞", r["Hinf"], u2 * r["cu2i"] / g)
    check("çark kayma", r["cu2"], r["cu2i"] - (1 - r["sig"]) * u2)
    check("çark H", r["H"], 0.85 * u2 * r["cu2"] / g)
    check("çark P", r["P"], 998 * g * 120 / 3600 * r["H"] / 0.75 / 1000)
    r = calc.BY_ID["pump_point"].run(calc.BY_ID["pump_point"].defaults())
    check("çalışma noktası H_p = H_s", r["Hop"], 18 + 10 * (r["Qop"] / 100) ** 2)
    r = calc.BY_ID["pump_nq"].run(calc.BY_ID["pump_nq"].defaults())
    check("n_q", r["nq"], 1450 * math.sqrt(120 / 3600) / 32 ** 0.75)
    check("NPSH_m", r["NPSHa"], (101300 - 2340) / (998 * g) - 4 - 1.2)
    r = calc.BY_ID["pelton"].run(calc.BY_ID["pelton"].defaults())
    check("Pelton c₁", r["c1"], 0.98 * math.sqrt(2 * g * 400))
    check("Pelton D", r["D"], 60 * 0.46 * math.sqrt(2 * g * 400) / (math.pi * 750) * 1000)

    # mil ve rulmanlar (elle: basit kiriş, Rayleigh, ISO 281)
    r = calc.BY_ID["shaft_fatigue"].run(calc.BY_ID["shaft_fatigue"].defaults())
    check("mil T", r["T"], 15000 / (2 * math.pi * 960 / 60))
    check("mil R_A", r["RA"], 6 * 190 / 300)
    check("mil M", r["M"], 6000 * 190 / 300 * 0.110)
    r = calc.BY_ID["shaft_critical"].run(calc.BY_ID["shaft_critical"].defaults())
    dl = 25 * g * 300 ** 2 * 300 ** 2 / (3 * 210000 * (math.pi * 30 ** 4 / 64) * 600)
    check("mil δ", r["delta"], dl)
    check("mil n_d", r["nd"], 30 / math.pi * math.sqrt(g * 1000 / dl))
    assert r["nkr"] < min(r["nd"], r["ns"])
    r = calc.BY_ID["bearing_life"].run(calc.BY_ID["bearing_life"].defaults())
    check("rulman P", r["P"], 0.56 * 4.2 + r["Y"] * 1.5)
    check("rulman L10h", r["L10h"], (61.8 / r["P"]) ** 3 * 1e6 / (60 * 960))

    # termodinamik çevrimler (IAPWS-IF97 resmi doğrulama değerleri; ideal Rankine 80 bar / 500 °C / 10 kPa, Çengel)
    from temirkapig.calc import steam
    check("IF97 bölge 1 h", steam.region1(3, 300)[0], 115.331273, 1e-7)
    check("IF97 bölge 1 s", steam.region1(3, 500)[1], 2.58041912, 1e-7)
    check("IF97 bölge 2 h", steam.region2(0.0035, 700)[0], 3335.68375, 1e-7)
    check("IF97 doyma p", steam.psat(500), 2.63889776, 1e-7)
    check("IF97 doyma T", steam.tsat(10), 584.149488, 1e-7)
    r = calc.BY_ID["rankine"].run({"eta_t": 1, "eta_p": 1})
    check("Rankine h₃", r["h3"], 3399.5, 1e-3)
    check("Rankine x₄", r["x4"], 0.8103, 1e-3)
    check("Rankine η = w_net/q_g", r["eta"], (r["wt"] - r["wp"]) / (r["h3"] - r["h2"]))
    r = calc.BY_ID["otto_diesel"].run({"mode": 1, "r": 8, "qin": 800})
    check("Otto η", r["eta"], 1 - 8 ** -0.4)
    check("Otto T₂", r["T2"] + 273.15, 300.15 * 8 ** 0.4)
    r = calc.BY_ID["otto_diesel"].run({"mode": 2, "r": 18, "qin": 800})
    rc = r["rc"]
    check("Diesel η", r["eta"], 1 - (rc ** 1.4 - 1) / (1.4 * 18 ** 0.4 * (rc - 1)))
    check("Diesel η = w_net/q_g", r["eta"], r["wnet"] / 800)
    r = calc.BY_ID["brayton"].run({})
    check("Brayton T₂", r["T2"] + 273.15, 288.15 * (1 + (10 ** (0.4 / 1.4) - 1) / 0.85))
    check("Brayton η", r["eta"], r["wnet"] / r["qin"])
    assert calc.BY_ID["brayton"].run({"eps": 0.8})["eta"] > r["eta"]

    # kayış, zincir, krank-biyel (elle)
    r = calc.BY_ID["belt"].run({})
    g = math.asin((312.5 - 125) / 1000)
    check("kayış β₁", r["beta1"], 180 - 2 * math.degrees(g))
    check("kayış L", r["L"], 1000 * math.cos(g) + math.pi * 437.5 / 2 + g * 187.5)
    check("kayış F₁ − F₂ = F_t", r["F1"] - r["F2"], r["Ft"])
    m_ = math.exp(0.25 / math.sin(math.radians(19)) * math.radians(r["beta1"]))
    check("Euler–Eytelwein", (r["F1"] - r["Fc"]) / (r["F2"] - r["Fc"]), m_)
    r = calc.BY_ID["chain"].run({})
    check("zincir d₁", r["d1"], 19.05 / math.sin(math.pi / 19))
    check("zincir v", r["v"], 19 * 19.05 * 720 / 60000)
    assert r["X"] % 2 == 0 and r["z2"] == 57
    r = calc.BY_ID["crank_slider"].run({})
    w = 2 * math.pi * 3000 / 60
    check("krank s", r["s"], 45 + 150 - 45 * math.cos(math.radians(30)) - math.sqrt(150 ** 2 - (45 * math.sin(math.radians(30))) ** 2))
    check("krank a(ÜÖN)", calc.BY_ID["crank_slider"].run({"th": 0})["ap"], 0.045 * w * w * 1.3, 1e-5)
    check("krank F_g", r["Fg"], 40 * 0.1 * math.pi * 80 ** 2 / 4 / 1000)
    check("krank M_d = F_b·r·sin(θ+β)", r["T"], r["Fr"] * 45 * math.sin(math.radians(30 + r["beta"])))
    check("krank güç dengesi F·v = M·ω", r["F"] * 1000 * r["vp"], r["T"] * w, 1e-4)

    # dört çubuk (elle: döngü kapanması, sayısal türev, kol-sarkaçta μ uçları ve Grashof sınıfları)
    from temirkapig.calc import mechanisms as mech
    r = calc.BY_ID["fourbar"].run({})
    a_, b_, c_, d_ = 35, 110, 100, 110
    t2_, t3_, t4_ = math.radians(60), math.radians(r["t3"]), math.radians(r["t4"])
    check("dört çubuk döngü x", a_ * math.cos(t2_) + b_ * math.cos(t3_) - c_ * math.cos(t4_), d_, 1e-9)
    check("dört çubuk döngü y", a_ * math.sin(t2_) + b_ * math.sin(t3_) - c_ * math.sin(t4_) + 1, 1, 1e-9)
    w2_, h_ = 2 * math.pi, 1e-5
    th = lambda t: mech.fourbar_pos(a_, b_, c_, d_, t)[3]
    check("dört çubuk ω₄ (sayısal)", r["w4"], (th(t2_ + h_) - th(t2_ - h_)) / (2 * h_) * w2_, 1e-6)
    check("dört çubuk α₄ (sayısal)", r["al4"], (th(t2_ + h_) - 2 * th(t2_) + th(t2_ - h_)) / h_ ** 2 * w2_ ** 2, 1e-4)
    check("μ_min (θ₂ = 0)", r["mumin"], math.degrees(math.acos((b_ ** 2 + c_ ** 2 - (d_ - a_) ** 2) / (2 * b_ * c_))), 1e-4)
    assert r["kind"][1] == "crank-rocker" and r["Q"] > 1
    assert mech.grashof(60, 100, 90, 40)[0][1] == "drag link (double crank)"
    assert mech.grashof(80, 40, 90, 70)[0][1] == "double rocker (Grashof)"
    assert mech.grashof(85, 90, 100, 110)[0][1] == "triple rocker (non-Grashof)"

    # diyagramlar: Moody (laminer 64/Re, Colebrook artığı, pürüzsüz boru), demir–karbon (kaldıraç), TTT, psikrometri
    from temirkapig.calc import charts as ch
    check("Moody laminer f(Re 1000)", calc.BY_ID["moody"].run({"Re": 1000})["f"], 0.064, 1e-12)
    r = calc.BY_ID["moody"].run({})
    check("Colebrook artığı", 1 / math.sqrt(r["f"]) + 2 * math.log10(2e-4 / 3.7 + 2.51 / (1e5 * math.sqrt(r["f"]))) + 1, 1,
          1e-9)
    check("pürüzsüz boru f(Re 10⁵)", calc.BY_ID["moody"].run({"eD": 0})["f"], 0.01799, 2e-3)
    r = calc.BY_ID["iron_carbon"].run({"c": 0.45, "T": 500})
    check("Fe–C sementit oranı (0,45 %, 500 °C)", r["w2"], (0.45 - 0.006) / (6.67 - 0.006) * 100, 1e-9)
    check("Fe–C öncü ferrit (0,45 %)", r["rs"][0][1], (0.76 - 0.45) / (0.76 - 0.022), 1e-9)
    assert calc.BY_ID["iron_carbon"].run({"c": 1.0, "T": 1000})["rid"] == "g"
    assert calc.BY_ID["iron_carbon"].run({"c": 3.0, "T": 1600})["rid"] == "L"
    w_ = calc.BY_ID["ttt_cct"].run({"steel": 2, "medium": 1})
    f_ = calc.BY_ID["ttt_cct"].run({"steel": 2, "medium": 5})
    assert w_["M"] > 90 and f_["M"] < 0.1 and w_["HV"] > 2 * f_["HV"], "TTT: su verme / fırın"
    vc = [calc.BY_ID["ttt_cct"].run({"steel": k})["vcr"] for k in (2, 4, 5)]
    assert vc[0] > vc[1] > vc[2], "kritik soğuma hızı alaşımla düşmeli"
    check("p_ws(20 °C) ASHRAE", ch.p_ws(20), 2.3389, 2e-4)
    from temirkapig.calc import steam as st_
    for t_ in (10, 25, 60):                                        # Hyland–Wexler ile IAPWS-IF97 farkı < %0,03
        check(f"p_ws({t_} °C) ~ IF97", ch.p_ws(t_), st_.psat(t_ + 273.15) * 1000, 3e-4)
    r = calc.BY_ID["psychro"].run({})
    check("çiğ noktası p_ws(t_ç) = p_w", ch.p_ws(r["tdp"]), r["pw"], 1e-9)
    check("entalpi", r["h"], 1.006 * 25 + r["W"] / 1000 * (2501 + 1.86 * 25), 1e-12)
    assert r["tdp"] < r["twb"] < 25
    check("doymuş havada t_y = t", calc.BY_ID["psychro"].run({"rh": 100})["twb"], 25, 1e-6)
    r = calc.BY_ID["steel_lib"].run({})
    check("C45 σ_em = R_p/S", r["sall"], 340 / 1.5, 1e-12)

    # makine elemanları: ISO 286-2 tablo değerleri (µm)
    from temirkapig.calc import elements as el
    for D_, L_, g_, want in ((50, "H", 7, (25, 0)), (25, "P", 7, (-14, -35)), (40, "K", 8, (12, -27)),
                             (100, "M", 7, (0, -35)), (50, "F", 8, (64, 25)), (30, "N", 7, (-7, -28))):
        assert el.hole_dev(D_, L_, g_) == want, (D_, L_, g_, el.hole_dev(D_, L_, g_))
    for D_, L_, g_, want in ((50, "g", 6, (-9, -25)), (60, "s", 6, (72, 53)), (70, "r", 6, (62, 43)),
                             (20, "u", 6, (54, 41)), (10, "js", 6, (4.5, -4.5)), (40, "e", 8, (-50, -89))):
        assert el.shaft_dev(D_, L_, g_) == want, (D_, L_, g_, el.shaft_dev(D_, L_, g_))
    r = calc.BY_ID["iso286"].run({})
    assert r["Smax"] == 50 and r["Smin"] == 9 and r["kind"][1] == "clearance fit"
    assert calc.BY_ID["iso286"].run({"sl": 12})["kind"][1] == "interference fit"
    # basma yayı (elle: c = G·d⁴ / 8D³n, Bergsträsser)
    r = calc.BY_ID["spring"].run({})
    check("yay c", r["c"], 81500 * 3 ** 4 / (8 * 24 ** 3 * 8), 1e-12)
    check("Bergsträsser k (w = 8)", r["k"], 8.5 / 7.25, 1e-12)
    check("τ_k2", r["tk2"], r["k"] * 8 * 24 * 220 / (math.pi * 27), 1e-12)
    assert r["sKn"] != r["sKn"] and calc.BY_ID["spring"].run({"n": 22, "L0": 130, "d": 2, "D": 16, "nu": 1, "F1": 10,
                                                            "F2": 40, "ends": 3})["sKn"] < 30
    # kama: p = 2·T·K_A / (d·(h − t₁)·(l − b))
    r = calc.BY_ID["shaft_key"].run({})
    check("kama p", r["p"], 2 * 250e3 * 1.3 / (50 * 3.5 * 49), 1e-12)
    assert r["b"] == 14 and r["h"] == 9
    assert "8 × 52 × 58" in calc.BY_ID["shaft_key"].run({"kind": 3, "d": 52})["des"][0]
    # sıkı geçme: Lamé iç çeperde σ_r = −p, σ_t = p(1 + Q²)/(1 − Q²)
    r = calc.BY_ID["press_fit"].run({})
    assert (r["Umin"], r["Umax"]) == (23, 72)
    sr_, st_ = el.lame(r["pmax"], 30, 55, 30)
    check("Lamé σ_r(r_i)", sr_, -r["pmax"], 1e-12)
    check("Lamé σ_t(r_i)", st_, r["sA"], 1e-12)
    check("T_min = μ·p·π·d²·l/2", r["Tmin"], 0.12 * r["pmin"] * math.pi * 60 ** 2 * 70 / 2000, 1e-12)
    # kaymalı yatak: Walther VG değerlerinden geçer, So(ε) geri döner, devirle ε azalır
    check("ν40 = VG 68", el.viscosity(68, 40)[0], 68, 1e-9)
    check("ν100 (VG 68)", el.viscosity(68, 100)[0], 8.7, 1e-9)
    r = calc.BY_ID["journal_bearing"].run({})
    check("So(ε)", el.so_of(r["e"], 0.6), r["So"], 1e-6)
    check("h₀ = c(1 − ε)", r["hmin"], r["c"] * (1 - r["e"]), 1e-12)
    assert calc.BY_ID["journal_bearing"].run({"n": 6000})["e"] < r["e"] < calc.BY_ID["journal_bearing"].run({"n": 300})["e"]
    # volan: şekil ortalaması 1, J·δ·ω² = ΔE, çok silindirde dalgalanma azalır
    check("moment şekli ortalaması", sum(el.engine_torque(1)) / 720, 1.0, 1e-12)
    r = calc.BY_ID["flywheel"].run({})
    check("J·δ·ω² = ΔE", r["I"] * 0.03 * (2 * math.pi * 1500 / 60) ** 2, r["dE"], 1e-12)
    ces = [calc.BY_ID["flywheel"].run({"z": z_})["Ce"] for z_ in (1, 2, 4, 6)]
    assert ces == sorted(ces, reverse=True), ces

    # dişliler: yigitozsoy.net Tip 3 konik–helisel redüktör (8,5 kW, 990 d/dk, z 20/80 + 20/65, β 15°)
    r = calc.BY_ID["reducer"].run(calc.BY_ID["reducer"].defaults())
    check("redüktör M_d1", r["Md1"], 82.0, 1e-3)
    check("redüktör M_d2", r["Md2"], 321.4, 1e-3)
    check("redüktör M_d3", r["Md3"], 1023.8, 1e-3)
    check("redüktör n₃", r["n3"], 76.15, 1e-3)
    check("redüktör d_m1", r["dm1"], 70.30, 1e-3)
    check("redüktör Rₑ", r["Re"], 164.92, 1e-3)
    check("redüktör F_t1", r["Ft1"], 2332.8, 1e-3)
    check("redüktör F_r1", r["Fr1"], 823.8, 1e-3)
    check("redüktör F_t3", r["Ft3"], 6209.4, 1e-3)
    check("redüktör F_r3", r["Fr3"], 2339.8, 1e-3)
    check("redüktör F_a3", r["Fa3"], 1663.8, 1e-3)
    check("redüktör a", r["a2"], 220, 1e-3)
    r = calc.BY_ID["helical_pair"].run(calc.BY_ID["helical_pair"].defaults())
    check("helisel d₁", r["d1"], 5 * 20 / math.cos(math.radians(15)))
    check("helisel F_a = F_t·tan β", r["Fa"], r["Ft"] * math.tan(math.radians(15)))
    r = calc.BY_ID["helical_pair"].run(dict(calc.BY_ID["helical_pair"].defaults(), hand=2))
    check("ok dişli F_a", r["Fa"] + 1, 1)
    r = calc.BY_ID["bevel_pair"].run(calc.BY_ID["bevel_pair"].defaults())
    check("konik δ₁", r["delta1"], math.degrees(math.atan(20 / 80)))
    r = calc.BY_ID["planetary"].run(calc.BY_ID["planetary"].defaults())
    check("planet i (halka sabit)", r["i"], 1 + 60 / 24)
    r = calc.BY_ID["planetary"].run(dict(calc.BY_ID["planetary"].defaults(), mode=1))
    check("planet i (taşıyıcı sabit)", r["i"], -60 / 24)
    r = calc.BY_ID["differential"].run(calc.BY_ID["differential"].defaults())
    check("diferansiyel (n_sol + n_sağ)/2", (r["nL"] + r["nR"]) / 2, r["nc"])
    r = calc.BY_ID["differential"].run(dict(calc.BY_ID["differential"].defaults(), R=0))
    check("diferansiyel düz yol", r["nL"], r["nR"])
    r = calc.BY_ID["gearbox"].run(dict(calc.BY_ID["gearbox"].defaults(), gear=3))
    check("şanzıman 4. vites direkt", r["i"], 1)
    r = calc.BY_ID["gearbox"].run(calc.BY_ID["gearbox"].defaults())
    check("şanzıman 1. vites", r["i"], 31 / 19 * 37 / 13)

    # 3B sahneler: her numaralı parçanın bağlantı noktası olmalı, ağlar sonlu ve üçgen sayısı tam
    import numpy as np
    from temirkapig import diagrams as _dg
    from temirkapig import scene3d
    for c in calc.CALCS:
        v = c.defaults()
        assert c.id in _dg.DIAGRAMS or scene3d.has(c.id), f"{c.id}: ne 2B çizimi ne 3B sahnesi var"
        if not scene3d.has(c.id):                         # yalnız 2B çizimli hesap (elektrik / elektronik)
            continue
        S = scene3d.build(c, v, c.run(v))
        assert S is not None, f"{c.id}: 3B sahne yok"
        missing = [k for k in _dg.keys(c.id) if k not in S.anchors]
        assert not missing, f"{c.id}: 3B'de bağlantısı olmayan parça {missing}"
        for p in S.parts:
            assert len(p.mesh.pos) % 3 == 0 and len(p.mesh.pos) == len(p.mesh.nrm), f"{c.id}/{p.name}"
            assert np.isfinite(p.mesh.pos).all() and np.isfinite(p.mesh.nrm).all(), f"{c.id}/{p.name}"
        lo, hi = S.bounds()
        assert (hi - lo).max() > 0
    sp = calc.BY_ID["spur_pair"]
    v = dict(sp.defaults(), m=2, z1=13, z2=97, alpha=25)
    S = scene3d.build(sp, v, sp.run(v))
    assert S is not None and len(S.parts) >= 4
    for c in calc.in_module("gears"):                    # dönen parçalar: dönme matrisi dik, sonuç sonlu
        v = c.defaults()
        S = scene3d.build(c, v, c.run(v))
        assert any(p.motion for p in S.parts), c.id
        for p in S.parts:
            if p.motion:
                R, tt = p.motion(1.3)
                assert np.allclose(R @ R.T, np.eye(3), atol=1e-9) and np.isfinite(tt).all(), f"{c.id}/{p.name}"
    for hand in (0, 1, 2):
        hc = calc.BY_ID["helical_pair"]
        v = dict(hc.defaults(), hand=hand)
        assert scene3d.build(hc, v, hc.run(v)) is not None
    for mode in (0, 1, 2):
        pc = calc.BY_ID["planetary"]
        v = dict(pc.defaults(), mode=mode)
        assert scene3d.build(pc, v, pc.run(v)) is not None
    for g in range(5):
        gc = calc.BY_ID["gearbox"]
        v = dict(gc.defaults(), gear=g)
        assert scene3d.build(gc, v, gc.run(v)) is not None
    print("ok   3B sahneler")

    # doğrulama örnekleri (calc.CASES) ve alan testleri (tests/test_*.py)
    run_cases()
    for name, mod in area_tests():
        print(f"--- {name}")
        mod.run(check)

    # arayüz: her modül, her hesap kartı kurulabilmeli
    from PyQt6.QtWidgets import QApplication
    from temirkapig import theme
    from temirkapig.window import MainWindow
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    electro(app)        # pencere açılmadan: ekranda olmayan açık pencereyle processEvents çöküyor (3B görünüm)
    from temirkapig import diagrams
    win = MainWindow()
    win.resize(1320, 800)
    win.show()
    for c in calc.CALCS:
        win.show_calc(c.id)
        assert win.panel.calc is c
        assert all(lb.text() not in ("", "—") for lb in win.panel.vals.values()), c.id
        keys = diagrams.keys(c.id)
        assert keys, f"{c.id}: numaralı parça yok"
        for k in keys:                                   # her numaralı parça seçilebilmeli ve çizimde yer almalı
            win.select(k)
            if c.id in diagrams.DIAGRAMS:
                win.canvas.grab()
                assert k in [h[0] for h in win.canvas._hits], f"{c.id}: {k} çizimde yok"
            else:
                assert not win.mode_btns["2d"].isEnabled() and win.views.currentIndex() == 0, c.id
        if not scene3d.has(c.id):
            assert not win.mode_btns["3d"].isEnabled() and win.views.currentIndex() == 1, c.id
        win.select(None)
    win.show_calc("spur_pair")
    win.panel.spins["z2"].setValue(40)
    assert win.panel.result["a"] == 90, win.panel.result["a"]
    assert win.part_items[("spur_pair", "a")].text(1) == "90 mm"
    win.select("a")
    win.restyle()
    assert win.panel.calc.id == "spur_pair" and win.sel == "a"
    win.go(-1)
    win.search.setText("kiriş")
    assert not win.tree_items["beam"].isHidden() and win.tree_items["spur_pair"].isHidden()
    win.search.setText("")
    print("ok   arayüz")
    win.close()

    print("\n" + ("BAŞARISIZ: " + ", ".join(fails) if fails else "hepsi tamam"))
    return 1 if fails else 0


def strength(check):
    """Mukavemet ve akışkanlar (elle: ders kitabı formülleri), uygunluk denetimleri, bölümler, proje dosyası."""
    from temirkapig import calc, project
    from temirkapig.calc import checks, groups
    from temirkapig.calc.base import formula_html
    B = calc.BY_ID
    # basit mesnetli IPE 200, ortada F = 10 kN + q = 2 kN/m, L = 3 m: M = FL/4 + qL²/8, δ = FL³/48EI + 5qL⁴/384EI
    r = B["beam"].run({})
    EI = 210e9 * 1943e-8
    check("kiriş M_max", r["Mmax"], 10 * 3 / 4 + 2 * 9 / 8)
    check("kiriş R_A", r["RA"], 5 + 3)
    check("kiriş σ = M/W", r["sigma"], 9.75e6 / 194.3e3)
    check("kiriş δ", r["delta"], (10e3 * 27 / (48 * EI) + 5 * 2e3 * 81 / (384 * EI)) * 1000)
    r = B["beam"].run({"support": 2, "q": 0, "a": 3})                           # konsol, uçta F: M = FL, δ = FL³/3EI
    check("konsol M_A", abs(r["MA"]), 30)
    check("konsol δ", r["delta"], 10e3 * 27 / (3 * EI) * 1000)
    r = B["beam"].run({"support": 3, "F": 0})                                 # iki ucu ankastre, q: M_uç = qL²/12
    check("ankastre M_A", abs(r["MA"]), 2 * 9 / 12)
    check("ankastre δ = qL⁴/384EI", r["delta"], 2e3 * 81 / (384 * EI) * 1000)
    c_ = B["column"]
    for v in ({}, {"L": 5}):
        r = c_.run(v)
        E = 210000
        want = (math.pi ** 2 * E / r["lam"] ** 2 if r["lam"] >= r["lam1"]
                else 235 - (235 * r["lam"] / (2 * math.pi)) ** 2 / E)
        check(f"burkulma σ_k (λ = {r['lam']:.0f})", r["sk"], want)
        check("burkulma F_k = σ_k·A", r["Fk"], r["sk"] * r["A"] * 100 / 1000)
    r = B["torsion"].run({})
    check("burulma τ = 16T/πD³", r["tau"], 16 * 500e3 / (math.pi * 40 ** 3))
    check("burulma φ = TL/GI_p", r["phi"], math.degrees(500e3 * 1000 / (80000 * math.pi * 40 ** 4 / 32)))
    r = B["combined"].run({})
    check("Mohr σ₁", r["s1"], 30 + math.hypot(50, 40))
    check("Mohr θ_p", r["tp"], math.degrees(math.atan2(80, 100)) / 2)
    check("von Mises", r["vm"], math.sqrt(80 ** 2 + 20 ** 2 + 80 * 20 + 3 * 40 ** 2))
    r = B["vessel"].run({})
    check("kap σ_t = pD/2tz", r["st"], 1.6 * 500 / (2 * 6 * 0.85))
    check("kap σ_a = σ_t/2", r["sa"], r["st"] / 2)
    r = B["pipe_system"].run({})
    check("hat v = Q/A", r["v"], 30 / 3600 / (math.pi * 0.04 ** 2))
    check("hat H = Δz + h_f + h_m", r["H"], 15 + r["hf"] + r["hm"])
    check("hat h_m = ΣK·v²/2g", r["hm"], r["K"] * r["v"] ** 2 / (2 * 9.80665))
    r = B["orifice"].run({})
    check("orifis Q = C·E·A·√(2Δp/ρ)", r["Q"],
          r["C"] * r["E"] * math.pi * 0.06 ** 2 / 4 * math.sqrt(2 * 25e3 / 998) * 3600)
    check("orifis E = 1/√(1−β⁴)", r["E"], 1 / math.sqrt(1 - 0.6 ** 4))

    # uygunluk denetimleri: varsayılanlar uygun, aşırı yükte BAD; her hesabın bölümleri tüm girdileri kapsar
    assert checks.worst(checks.run(B["beam"], B["beam"].defaults(), B["beam"].run({}))) == checks.OK
    v = dict(B["beam"].defaults(), F=200)
    assert checks.worst(checks.run(B["beam"], v, B["beam"].run(v))) == checks.BAD
    v = dict(B["column"].defaults(), F=200)
    assert checks.worst(checks.run(B["column"], v, B["column"].run(v))) == checks.BAD
    for c in calc.CALCS:
        r = c.run(c.defaults())
        for lv, msg in checks.run(c, c.defaults(), r):
            assert lv in (checks.OK, checks.WARN, checks.BAD) and len(msg) == 2, c.id
        for which, items in (("in", c.inputs), ("out", c.outputs)):
            got = [x.key for _n, xs in groups.sections(c, which) for x in xs]
            assert got == [x.key for x in items], f"{c.id}: bölümler {which}"
    assert all(cid in calc.BY_ID for cid in checks.CHECKS), "denetimi olan bilinmeyen hesap"
    assert all(cid in calc.BY_ID for cid in groups.GROUPS), "bölümü olan bilinmeyen hesap"
    assert formula_html("M_d1·i < σ_em") == "M<sub>d1</sub>·i &lt; σ<sub>em</sub>", formula_html("M_d1·i < σ_em")

    # proje dosyası: yaz → oku aynı; bilinmeyen anahtar / hesap atılır; yabancı dosya ProjectError
    d = os.environ["TEMIRKAPIG_DATA_DIR"]
    data = project.dump("beam", {"beam": {"L": 4, "zzz": 1}, "nope": {"a": 1}}, {"beam": {"L": 3}}, "not")
    path = project.save(os.path.join(d, "deneme"), data)
    assert path.endswith(project.EXT)
    back = project.load(path)
    assert back == {"calc": "beam", "inputs": {"beam": {"L": 4.0}}, "pins": {"beam": {"L": 3.0}}, "note": "not",
                    "solver": None, "links": {}}, back
    bad = os.path.join(d, "yabanci.tmrkpg")
    open(bad, "w", encoding="utf-8").write("{}")
    try:
        project.load(bad)
        raise AssertionError("yabancı dosya kabul edildi")
    except project.ProjectError:
        pass
    print("ok   mukavemet, akışkanlar, denetimler, proje dosyası")


def electro(app):
    """Elektrik Elektronik: kütüphane listesi, PlatformIO projesi, MCP sunucusu (ağ yok, web görünümü kurulmaz)."""
    import json
    import threading
    import urllib.error
    import urllib.request
    from temirkapig.config import prefs
    from temirkapig.electro import flasher, libs, mcp, tools

    assert len(libs.TOP) == 50 and len({libs._key(s) for s in libs.TOP_SPECS}) == 50, "önerilen 50 kütüphane"
    code = "#include <Servo.h>\n#include <DHT.h>\nvoid setup(){Serial.begin(115200);}\nvoid loop(){}\n"
    proj = flasher.write_project(code, "espressif32", "esp32dev", "COM9")
    ini = open(os.path.join(proj, "platformio.ini"), encoding="utf-8").read()
    src = open(os.path.join(proj, "src", "main.ino"), encoding="utf-8").read()
    assert "lib_extra_dirs = " in ini and "upload_port = COM9" in ini and "monitor_speed = 115200" in ini, ini
    assert "adafruit/DHT sensor library" in ini and "ESP32Servo.h" in src, (ini, src)
    assert flasher.board_for("raspberry-pi-pico-w") == ("raspberrypi", "rpipicow")

    prefs.set("mcp_port", 39599)
    prefs.set("mcp_token", "test")
    from temirkapig.electro.page import ElectroPage
    page = ElectroPage()
    srv = page.mcp
    ok, err = srv.start()
    assert ok, err
    res = {}

    def client():
        def call(body, token="test"):
            req = urllib.request.Request(mcp.url(), json.dumps(body).encode(),
                                         {"Content-Type": "application/json", "Authorization": "Bearer " + token})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status, json.loads(r.read() or b"null")
            except urllib.error.HTTPError as e:
                return e.code, None
        res["bad"] = call({"jsonrpc": "2.0", "id": 1, "method": "ping"}, token="x")[0]
        res["init"] = call({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})[1]
        res["note"] = call({"jsonrpc": "2.0", "method": "notifications/initialized"})[0]
        res["list"] = call({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})[1]
        res["libs"] = call({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                            "params": {"name": "list_libraries", "arguments": {}}})[1]
    th = threading.Thread(target=client)
    th.start()
    while th.is_alive():
        app.processEvents()
        th.join(0.01)
    srv.stop()
    assert res["bad"] == 401 and res["note"] == 202, res
    assert res["init"]["result"]["serverInfo"]["name"] == "temirkapig", res["init"]
    names = [t["name"] for t in res["list"]["result"]["tools"]]
    assert names == [t[0] for t in tools.TOOLS] and "upload" in names, names
    d = json.loads(res["libs"]["result"]["content"][0]["text"])
    assert len(d["recommended"]) == 50 and d["installed"] == [], d["installed"]
    print("ok   elektronik (PlatformIO projesi, MCP)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
