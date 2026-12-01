"""Kimya ve yanma: NASA polinomları (JANAF değerleri), kimyasal denge (kütle etkisi yasası, eleman korunumu), alev
sıcaklığı enerji dengesi, yakıtlar, yanma / alev / kazan hesapları her seçenekte + 2B çizim, çözücü işlevleri."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402,F401

IDS = ("combustion", "flame_temp", "boiler_eff")


def _err(c, v, part=""):
    from temirkapig.calc.base import CalcError
    try:
        c.run(v)
    except CalcError as e:
        assert part in e.pair[0], (v, e.pair[0])
        return
    raise AssertionError(f"{c.id}: hata beklenirdi {v}")


def run(check):
    from temirkapig import calc
    from temirkapig.calc import checks
    from temirkapig.calc import combustion as C
    from temirkapig.calc import thermochem as tc
    B = calc.BY_ID

    # -- tür özellikleri: JANAF (Chase 1998) H(1000 K) − H(298 K), S°(298 K), h_f
    for sp, dh in (("CO2", 33397), ("N2", 21463), ("O2", 22703), ("H2O", 26000), ("CO", 21686), ("H2", 20680)):
        check(f"Δh {sp} 298→1000 K (JANAF)", tc.h(sp, 1000) - tc.h(sp, 298.15), dh, 1e-3)
    for sp, s in (("CO2", 213.79), ("H2O", 188.83), ("N2", 191.61), ("O2", 205.15)):
        check(f"s° {sp} 298 K", tc.s0(sp, 298.15), s, 1e-3)
    for sp, hf in (("CO2", -393522), ("H2O", -241826), ("CO", -110527), ("CH4", -74873)):
        check(f"h_f {sp}", tc.hf(sp), hf, 4e-3)
    check("M CO2", tc.MW["CO2"], 44.009, 1e-4)
    # aralık dışı: sürekli
    assert abs(tc.h("N2", 199.999) - tc.h("N2", 200.0)) < 0.1 and abs(tc.h("N2", 6000.001) - tc.h("N2", 6000)) < 0.1
    print("ok   tür özellikleri")

    # -- denge: eleman korunumu ve kütle etkisi yasası
    b = {"C": 1.0, "H": 4.0, "O": 4.0, "N": 15.04}
    for T in (1500.0, 2500.0, 3500.0):
        for P in (101.325, 2000.0):
            n = tc.equilibrium(b, T, P)
            got = tc.elements(n)
            for e, q in b.items():
                assert abs(got[e] - q) < 1e-8 * q, (T, P, e, got[e])
            tot = sum(n.values())
            x = {k: q / tot for k, q in n.items()}
            pr = P / tc.P_REF
            for reac, prod in (({"CO2": 1}, {"CO": 1, "O2": 0.5}), ({"H2O": 1}, {"H2": 1, "O2": 0.5}),
                               ({"N2": 0.5, "O2": 0.5}, {"NO": 1}), ({"H2": 1}, {"H": 2})):
                q = (math.prod((x[k] * pr) ** v for k, v in prod.items())
                     / math.prod((x[k] * pr) ** v for k, v in reac.items()))
                check(f"K_p {list(reac)}→{list(prod)} {T:.0f} K {P:.0f} kPa", q, tc.kp(reac, prod, T), 1e-5)
    n_hi = tc.equilibrium(b, 2500.0, 2000.0)
    n_lo = tc.equilibrium(b, 2500.0, 101.325)
    assert n_hi["CO"] < n_lo["CO"]                         # Le Chatelier: basınç ayrışmayı bastırır
    print("ok   kimyasal denge")

    # -- alev: enerji dengesi kapanır, ön ısıtma ve basınç etkisi, zengin karışım
    ch4 = tc.FUEL_BY["ch4"]
    T, n = tc.flame(ch4, 1.0, 298.15, 298.15, 101.325)
    Bn = tc.burn(ch4, 1.0)
    check("alev enerji dengesi", tc.mix_h(n, T), tc.reactant_h(ch4, Bn, 298.15, 298.15), 1e-6)
    Tp, _ = tc.flame(ch4, 1.0, 298.15, 600.0, 101.325)
    Thp, _ = tc.flame(ch4, 1.0, 298.15, 298.15, 2000.0)
    assert Tp > T + 80 and Thp > T, (T, Tp, Thp)            # ayrışma ön ısıtma kazancını yutar
    Tr, nr = tc.flame(ch4, 0.8, 298.15, 298.15, 101.325, equil=False)
    Ki = nr["CO2"] * nr["H2"] / (nr["CO"] * nr["H2O"])
    check("zengin tam yanma: su gazı dengesi alev sıcaklığında", Ki, tc.kp({"CO": 1, "H2O": 1}, {"CO2": 1, "H2": 1}, Tr),
          1e-6)
    # çözücüyle aynı sonuç: ayrışmasız metan 2053 °C (elle enerji dengesi)
    from temirkapig.calc import eqsys
    r = eqsys.solve("H_r = h_ig(CH4, 25) + 2*h_ig(O2, 25) + 7.52*h_ig(N2, 25)\n"
                    "H_r = h_ig(CO2, T) + 2*h_ig(H2O, T) + 7.52*h_ig(N2, T)", guess={"T": 1500})
    check("çözücü enerji dengesi = tam yanma alev sıcaklığı", r.values["T"] + 273.15,
          tc.flame(ch4, 1.0, 298.15, 298.15, 101.325, equil=False)[0], 1e-6)
    print("ok   alev sıcaklığı")

    # -- yakıtlar: ısıl değerler, ölçümden λ
    for f in tc.FUELS:
        assert f.lhv() > 0 and f.hhv() >= f.lhv(), f.key
        bb = f.b()
        assert all(q > 0 for q in bb.values()), f.key
        if bb.get("C", 0) > 0:
            for lam in (1.0, 1.3, 2.0):
                Bx = tc.burn(f, lam)
                dry = sum(q for k, q in Bx.prod.items() if k != "H2O")
                check(f"λ ← O₂ ({f.key}, {lam})", tc.lam_from_o2(f, Bx.prod.get("O2", 0) / dry), lam, 1e-9)
                check(f"λ ← CO₂ ({f.key}, {lam})", tc.lam_from_co2(f, Bx.prod["CO2"] / dry), lam, 1e-9)
    check("Channiwala oktan (gerçek H_o 47,89)", tc.custom_formula(8, 18, 0, 0, 0, 0).hhv(), 47.89, 0.01)
    check("Siegert yaklaşığı kesin baca kaybına yakın", B["boiler_eff"].run({})["qS"], B["boiler_eff"].run({})["qA"],
          0.05)
    print("ok   yakıtlar")

    # -- hesaplar: hata girdileri, yoğuşmalı kazan
    _err(B["combustion"], {"how": 0, "lam": 0.9}, "λ ≥ 1")
    _err(B["combustion"], {"how": 1, "o2": 21.5}, "O₂")
    _err(B["combustion"], {"how": 2, "co2": 15}, "CO₂,maks")
    _err(B["combustion"], {"fuel": 5, "how": 2, "co2": 5}, "karbon")
    _err(B["combustion"], {"fuel": C.F_ULT, "mC": 50}, "%100")
    _err(B["combustion"], {"fuel": C.F_FORM, "cx": 0, "hy": 0}, "C ya da H")
    _err(B["boiler_eff"], {"Tg": 10, "Ta": 20}, "Baca gazı")
    _err(B["combustion"], {"Ta": 300, "RH": 50}, "150 °C")
    r = B["boiler_eff"].run({"Tg": 40, "Ta": 15})
    assert r["eta"] > 100 and r["mc"] > 0 and r["qc"] > 0, r["eta"]
    r2 = B["boiler_eff"].run({"Tg": 120, "Ta": 15})
    assert r2["mc"] == 0 and r2["eta"] < r["eta"]
    r = B["combustion"].run({"fuel": 12})                    # fuel oil: kükürt
    assert isinstance(r["Tacid"], float) and r["Tacid"] > r["Tdew"] + 50, (r["Tacid"], r["Tdew"])
    r = B["flame_temp"].run({"lam": 0.7})
    assert r["xCO"] > 3 and r["Tad"] < B["flame_temp"].run({})["Tad"]
    print("ok   hesap sınırları, yoğuşma, asit çiğ noktası")

    # -- çözücü işlevleri
    from temirkapig import solver_page as SP
    r = eqsys.solve("a = LHV(dogalgaz); b = LHV(motorin); c = AF_st(benzin); d = CO2_max(CH4); e = MW(N2)\n"
                    "f = lambda_O2(metan, 3); g = cp_igm(N2, 25); h = s_ig(O2, 25, 100)")
    check("LHV(dogalgaz)", r.values["a"], tc.FUEL_BY["ng"].lhv(), 1e-12)
    check("LHV(motorin)", r.values["b"], 43.0, 1e-12)
    check("lambda_O2(metan, 3)", r.values["f"], 1.14909, 1e-4)
    check("cp_igm(N2, 25) (Çengel A-2: 1,039)", r.values["g"], 1.039, 2e-3)
    check("s_ig(O2, 25 °C, 1 bar)", r.values["h"], 205.15, 1e-3)
    ex = next(t for (n, t) in SP.EXAMPLES if n[0].startswith("Yanma"))
    r = eqsys.solve(ex)
    assert 1600 < r.values["T_p"] < 2100 and r.values["T_dengede"] < r.values["T_p"], r.values
    print("ok   çözücü işlevleri")

    # -- her seçenekte hesap + çizim; her numaralı parça çizimde, denetimler çalışır
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication
    from temirkapig import diagrams, theme
    app = QApplication.instance() or QApplication(sys.argv)       # noqa: F841
    cols = theme.canvas_colors()
    n_draw = 0
    for cid in IDS:
        c = B[cid]
        fn, keys = diagrams.DIAGRAMS[cid]
        variants = [{}]
        for i in c.inputs:
            variants += [{i.key: val} for val, _lab in i.choices]
        for var in variants:
            v = dict(c.defaults(), **var)
            r = c.run(v)
            for o in c.outputs:
                x = r[o.key]
                assert isinstance(x, tuple) or (isinstance(x, (int, float)) and math.isfinite(x)), (cid, var, o.key, x)
            for lv, msg in checks.run(c, v, r):
                assert lv in (checks.OK, checks.WARN, checks.BAD) and len(msg) == 2
            img = QImage(500, 310, QImage.Format.Format_ARGB32)
            p = QPainter(img)
            p.scale(0.5, 0.5)
            ctx = diagrams.Ctx(p, c, v, r, keys[0], {"dims": True, "axes": True}, cols, True)
            fn(ctx)
            p.end()
            missing = [k for k in keys if k not in ctx.parts]
            assert not missing, f"{cid} {var}: çizimde olmayan {missing}"
            n_draw += 1
    print(f"ok   {n_draw} seçenek: hesap, denetim ve 2B çizim")

    run_cases([k for k in calc.CASES if k.calc in IDS])


if __name__ == "__main__":
    standalone(run)
