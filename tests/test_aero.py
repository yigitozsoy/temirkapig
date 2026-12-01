"""Kontrol hacmi (cvol) ve uçuş mekaniği (flight): elle doğrulanmış sonuçlar, korunum dengeleri, CalcError girdileri,
her seçenekte hesap + 2B çizim (her numaralı parça çizimde), doğrulama örnekleri."""
import itertools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402

G = 9.80665
MODS = ("cvol", "flight")


def _draw(c, v, r):
    """2B çizimi ekran dışı kurar; çizimde olmayan parça anahtarlarını döndürür."""
    from PyQt6.QtGui import QImage, QPainter
    from temirkapig import diagrams, theme
    fn, keys = diagrams.DIAGRAMS[c.id]
    img = QImage(500, 310, QImage.Format.Format_ARGB32)
    p = QPainter(img)
    p.scale(0.5, 0.5)
    ctx = diagrams.Ctx(p, c, v, r, None, {"numbers": True, "dims": True, "axes": True}, theme.canvas_colors(), True)
    try:
        fn(ctx)
    finally:
        p.end()
    return [k for k in keys if k not in ctx.parts]


def _filled(r, outs):
    bad = []
    for o in outs:
        x = r.get(o.key)
        if x is None or (isinstance(x, float) and not math.isfinite(x)) or x == "—":
            bad.append(o.key)
    return bad


def run(check):
    from PyQt6.QtWidgets import QApplication
    from temirkapig import calc
    from temirkapig.calc import CalcError
    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841
    B = calc.BY_ID

    # ---- jet: hareketli tek plaka, enerji dengesi kapanır (sürtünmesiz); eğik plakada kütle korunumu
    r = B["jet_impact"].run({"u": 10, "rho": 1000})
    m_r = 1000 * math.pi * 0.05 ** 2 / 4 * 15
    check("jet tek plaka ṁ_r = ρA(V − u)", r["mr"], m_r)
    check("jet tek plaka F = ṁ_r·(V − u)", r["Fx"], m_r * 15)
    check("jet enerji: P_j(ṁ_r) = P + E_ç", 0.5 * m_r * 25 ** 2 / 1000, r["P"] + r["Eout"] + r["loss"])
    r = B["jet_impact"].run({"shape": 2, "th": 40})
    check("eğik plaka ṁ_1 + ṁ_2 = ṁ", r["m1"] + r["m2"], r["m"])
    check("eğik plaka F_x = F_x,giren − F_x,çıkan", r["Fx"], r["mom_in"] - r["mom_out"])
    r = B["jet_impact"].run({"shape": 3, "series": 2, "u": 10, "bv": 160, "k": 0.9})
    loss = 0.5 * r["mr"] * 15 ** 2 * (1 - 0.81) / 1000
    check("kanat dizisi sürtünme kaybı", r["loss"], loss)
    check("kanat dizisi enerji dengesi", r["Pjet"], r["P"] + r["Eout"] + r["loss"])
    r = B["jet_impact"].run({"series": 2, "u": 12.5})
    check("dizi en iyi hızda P = P_max", r["P"], r["Pmax"])

    # ---- dirsek: 0° düz redüksiyonda F_Ry = 0; eşit çaplı 180° dirsekte F_Rx = −2(ṁV + pA)
    r = B["pipe_bend"].run({"th": 0, "mw": 0})
    check("redüksiyon F_Rx", r["FRx"], r["M2"] - r["M1"] - r["F1"] + r["F2"])
    assert abs(r["FRy"]) < 1e-6, r["FRy"]
    r = B["pipe_bend"].run({"th": 180, "D2": 150, "K": 0, "rho": 1000})
    A = math.pi * 0.15 ** 2 / 4
    check("ters dirsek F_Rx = −2(ṁV + pA)", r["FRx"], -2 * (40 * 0.04 / A + 300e3 * A))
    r = B["pipe_bend"].run({"known": 2, "p2": 150, "rho": 1000})
    check("bilinen p_2 → p_1 (Bernoulli + kayıp)", r["p1"],
          150 + 1000 * (r["V2"] ** 2 - r["V1"] ** 2) / 2000 + 1000 * G * r["hL"] / 1000)

    # ---- tank: kapalı çözüm ile sayısal h(t) aynı noktaya varmalı; doldurmada t > 0
    c = B["tank_drain"]
    r = c.run({})
    t_end, h_end = r["curve"][-1]
    from temirkapig.calc import cvol
    At = math.pi * 1.2 ** 2 / 4
    k = 0.61 * math.pi * 0.025 ** 2 / 4 * math.sqrt(2 * G)
    check("tank RK4 = kapalı çözüm", t_end, cvol.tank_time(At, k, 0, math.sqrt(1.8), math.sqrt(h_end)), 2e-3)
    r = c.run({"Qin": 5, "H0": 0.2, "h2": 1.0})
    assert isinstance(r["t"], float) and r["t"] > 0 and r["dhdt"] > 0, r["t"]
    r = c.run({"Qin": 1, "h2": 0.3})                      # denge 0,57 m: 0,3 m'ye inilmez
    assert isinstance(r["t"], tuple), r["t"]
    r = c.run({"Qin": 5, "H0": 1.0, "h2": 1.5})
    assert r["t_over"] is not None and r["heq"] > 2

    # ---- roket: F/W < 1'de kalkış kütlesi itkiye inince kalkar; tepe ≥ yanma sonu
    r = B["rocket_thrust"].run({"m0": 20000, "mp": 18000})
    assert r["TW"] < 1 and r["hb"] > 0 and r["hmax"] >= r["hb"]
    r = B["rocket_thrust"].run({"m0": 200000, "mp": 3000})
    assert r["hb"] == 0 and r["dvg"] == 0

    # ---- enerji dengesi: kısılmada h sabit (ideal gazda T sabit), lüle hızı, karışma
    E = B["cv_energy"]
    r = E.run({"dev": 4, "fluid": 1, "p1": 800, "T1": 50, "p2": 200})
    check("kısılma ideal gaz T_2 = T_1", r["T2"], 50)
    check("kısılma Ṡ = −ṁR·ln(p2/p1)", r["Sgen"], -10 * 1.005 * 0.4 / 1.4 * math.log(200 / 800))
    r = E.run({"dev": 4, "fluid": 3, "p1": 1000, "T1": 179.0, "p2": 100})   # doymuş sıvıya yakın: kısılınca ıslak
    assert isinstance(r["x2"], float) and 0 < r["x2"] < 0.2, r["x2"]
    r = E.run({"dev": 3, "fluid": 1, "p1": 300, "T1": 200, "V1": 30, "p2": 200, "eta": 1})
    T2s = 473.15 * (2 / 3) ** (0.4 / 1.4)
    check("lüle V_2 = √(V_1² + 2c_p(T_1 − T_2s))", r["V2"], math.sqrt(900 + 2 * 1005 * (473.15 - T2s)))
    r = E.run({"dev": 5, "fluid": 2, "m": 2, "T1": 80, "m2": 3, "T3": 20, "p1": 200})
    check("karışma T = Σṁt/Σṁ (sıvı)", r["T2"], (2 * 80 + 3 * 20) / 5)
    r = E.run({"dev": 2, "fluid": 2, "m": 10, "p1": 100, "T1": 20, "p2": 1100, "eta": 0.75, "V2": 30, "V1": 30})
    check("pompa Ẇ = −ṁ·vΔp/η", r["W"], -10 * 1000 / 998 / 0.75)
    r = E.run({"dev": 2, "fluid": 3, "m": 10, "p1": 20, "T1": 50, "p2": 4000, "eta": 1, "V1": 0, "V2": 0})
    check("su pompası izantropik w ≈ vΔp", -r["w"], 0.001012 * 3980, 5e-3)

    # ---- ISA: troposferde p = p0(T/T0)^5,2559; geometrik ↔ jeopotansiyel; yoğunluk irtifası ISA'da H
    I = B["isa_atm"]
    r = I.run({"h": 5000})
    check("ISA 5 km T", r["T"], 288.15 - 32.5)
    check("ISA 5 km p", r["p"], 101.325 * (255.65 / 288.15) ** 5.25588, 1e-4)
    check("ISA'da H_ρ = H", r["Hd"], 5000, 1e-6)
    r = I.run({"h": 15000})
    check("ISA 15 km (izotermal) ρ", r["rho"], 0.19367, 2e-3)
    for h in (-1500, 20500):
        try:
            I.run({"h": h})
            raise AssertionError(f"ISA {h} m CalcError vermeli")
        except CalcError:
            pass
    r = I.run({"V": 400})
    assert isinstance(r["cas"], tuple)

    # ---- kanat: L/D en büyük C_L* noktasında; P_min = W·V_mp/(L/D)_Vmp
    W = B["wing_polar"]
    r = W.run({})
    rs = W.run({"V": r["Vmd"]})
    check("V_md'de L/D = (L/D)_max", rs["LD"], r["LDmax"], 1e-6)
    rp = W.run({"V": r["Vmp"]})
    check("V_mp'de P_R = P_min", rp["PR"], r["Pmin"], 1e-6)
    rs = W.run({"V": r["Vs"]})
    check("V_s'de C_L = C_Lmax", rs["CL"], 1.5, 1e-9)

    # ---- performans: jette Vmax'ta P_A = P_R; servis tavanı R/C = 0,508 m/s
    P = B["aircraft_perf"]
    v = {"eng": 2, "m": 20000, "S": 60, "b": 20, "F0": 60, "CLmax": 1.4, "CLto": 1.9, "CLl": 2.4, "h": 10000, "V": 220,
         "mf": 4000, "Lr": 2000, "cat": 4}
    r = P.run(v)
    assert isinstance(r["ceil"], float) and r["ceil"] > 10000
    rc = P.run(dict(v, hf=0, h=10000))
    assert rc["rc"] > 0
    from temirkapig.calc import flight as FL
    pl = FL.Plane(dict(P.defaults(), **v))
    rho = FL.isa(10000)[2]
    check("jet V_max'ta P_A = P_R", pl.p_avail(rho, r["vmax"]), pl.drag(rho, r["vmax"]) * r["vmax"], 1e-4)
    rho_c = FL.isa(r["ceil"])[2]
    Vs = math.sqrt(2 * pl.W / (rho_c * pl.S * 1.4))
    check("servis tavanında R/C = 0,508 m/s", pl.climb(rho_c, Vs)[0], 0.508, 1e-3)
    r = P.run({"phi": 80})
    assert r["n"] > r["nlim"]
    r = P.run({"P0": 5})
    assert isinstance(r["sto"], tuple)

    # ---- geçersiz girdiler
    for cid, bad in (("jet_impact", {"u": 30}), ("pipe_bend", {"Q": 0}), ("tank_drain", {"H0": 3}),
                     ("rocket_thrust", {"mp": 6000}), ("cv_energy", {"p2": 5000}), ("wing_polar", {"e": 0}),
                     ("aircraft_perf", {"mf": 2000})):
        try:
            B[cid].run(bad)
            raise AssertionError(f"{cid} {bad}: CalcError bekleniyordu")
        except CalcError:
            pass

    # ---- her seçenek bileşiminde hesap dolu, 2B çizim kurulur, her numaralı parça çizimde
    n = 0
    for c in calc.CALCS:
        if c.module not in MODS:
            continue
        ch = [i for i in c.inputs if i.choices]
        extra = [{}]
        if c.id == "jet_impact":
            extra = [{}, {"u": 8}]
        if c.id == "tank_drain":
            extra = [{}, {"Qin": 1}, {"Qin": 5, "H0": 0.2, "h2": 1.0}]
        if c.id == "cv_energy":
            extra = [{}, {"fluid": 1, "p1": 400, "T1": 300, "p2": 100}, {"fluid": 2, "p1": 400, "T1": 30, "p2": 100}]
        for combo in itertools.product(*[[x for x, _l in i.choices] for i in ch]):
            for ex in extra:
                v = dict(c.defaults(), **{i.key: x for i, x in zip(ch, combo)})
                v.update(ex)
                if c.id == "cv_energy" and round(v["dev"]) == 2:     # kompresör / pompa: basınç artar
                    v["p1"], v["p2"] = v["p2"], v["p1"]
                    if round(v["fluid"]) == 3:
                        v["T1"] = 40
                r = c.run(v)
                empty = _filled(r, c.outputs)
                assert not empty, f"{c.id} {combo} {ex}: boş çıktı {empty}"
                miss = _draw(c, v, r)
                assert not miss, f"{c.id} {combo} {ex}: çizimde olmayan {miss}"
                n += 1
    print(f"ok   {n} seçenek bileşiminde hesap + 2B çizim")

    run_cases([k for k in calc.CASES if B[k.calc].module in MODS])


if __name__ == "__main__":
    standalone(run)
