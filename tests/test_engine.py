"""Motorlar ve itki: performans ısı bilançosu ve yük girdileri, çevrim benzetiminde birinci yasa (iç enerji + iş + ısı),
izantropik sıkıştırma ve sabit hacimde yanma sınırı, Wiebe; jet çevriminde yanma odası enerji dengesi, α = 0 turbofan =
turbojet, lüle tıkanması, ses üstü giriş, makul değerler; her seçenekte hesap + 2B çizim; doğrulama örnekleri."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402,F401

IDS = ("ice_perf", "ice_sim", "turbojet", "turbofan")


def _err(c, v, part=""):
    from temirkapig.calc.base import CalcError
    try:
        c.run(dict(c.defaults(), **v))
    except CalcError as e:
        assert part in e.pair[0], (v, e.pair[0])
        return
    raise AssertionError(f"{c.id}: hata beklenirdi {v}")


def run(check):
    from temirkapig import calc
    from temirkapig.calc import checks, ice, jet
    from temirkapig.calc import thermochem as tc
    B = calc.BY_ID

    # -- performans: bilanço kapanır, yük girdileri birbirini verir, 2 zamanlı
    P = B["ice_perf"]
    r = P.run(P.defaults())
    check("ısı bilançosu kapanır", r["Pb"] + r["Qex"] + r["Qch"] + r["Qc"], r["Qf"], 1e-12)
    r1 = P.run(dict(P.defaults(), load=1, Pb=r["Pb"]))
    r2 = P.run(dict(P.defaults(), load=2, bmep=r["bmep"]))
    check("güçten moment", r1["Tq"], 180, 1e-12)
    check("p_me'den moment", r2["Tq"], 180, 1e-12)
    r3 = P.run(dict(P.defaults(), air=1, lam=r["lam"]))
    check("λ girdisinden hava debisi", r3["ma_o"], 370, 1e-12)
    r4 = P.run(dict(P.defaults(), zt=2))
    check("2 zamanlıda p_me yarı", r4["bmep"], r["bmep"] / 2, 1e-12)
    assert r["Qch"] > 0 and P.run(dict(P.defaults(), air=1, lam=1.2))["Qch"] == 0
    _err(P, {"fuel": 16}, "Katı yakıt")
    _err(P, {"Tex": 20}, "Egzoz")
    print("ok   performans ve ısı bilançosu")

    # -- çevrim benzetimi: birinci yasa
    S = B["ice_sim"]
    v = dict(S.defaults(), fuel=9)
    s = ice.simulate(v)
    gu, gb, m = s["gu"], s["gb"], s["m"]
    xb_end = s["etac"] * ice.wiebe(180, v["ths"], v["dth"], v["wa"], v["wm"])[0]
    T1 = v["T1"] + 273.15
    U0 = m * gu.at(T1)[0]
    Te = s["T_end"]
    U1 = m * ((1 - xb_end) * gu.at(Te)[0] + xb_end * gb.at(Te)[0])
    Qf = s["mf"] * s["fuel"].lhv() * 1000
    check("birinci yasa: ΔU + W + Q_d = 0 (yakıt enerjisine göre)", 1 + (U1 - U0 + s["W"] + s["Qw"]) / Qf, 1.0, 1e-5)
    # yanmasız, adyabatik: ÜÖN'de izantropik (∫c_v/T dT = R·ln(V₁/V_c))
    va = dict(v, Cw=0)
    sm = ice.simulate(va, burn=False)
    tdc = next(c for c in sm["curve"] if abs(c[0]) < 1e-9)
    Tt, n = tdc[3], 4000
    integ = sum(gu.at(T1 + (Tt - T1) * (i + 0.5) / n)[1] / (T1 + (Tt - T1) * (i + 0.5) / n) for i in range(n)) * (
        Tt - T1) / n
    check("izantropik sıkıştırma (frozen karışım)", integ, gu.R * math.log(v["eps"]), 2e-4)
    # sabit hacimde ani yanma sınırı: u_b(T₃) = u_u(T₂)
    sv = ice.simulate(dict(va, ths=-0.25, dth=0.5, etac=100))
    T3 = tc._root(lambda T: gb.at(T)[0] - gu.at(Tt)[0], 300.0, 5000.0, 1e-6)
    check("ani yanma ÜÖN'de: T_maks = sabit hacim yanma sıcaklığı", sv["Tmax"], T3, 5e-3)
    rs = S.run(v)
    assert 35 < rs["eta_i"] < 48 and 50 < rs["pmax"] < 95 and 10 < rs["imep"] < 16, rs
    assert S.run(dict(v, Cw=0))["eta_i"] > rs["eta_i"]                       # ısı kaybı yok → verim artar
    assert S.run(dict(v, ths=-30))["pmax"] > rs["pmax"]                       # erken yanma → basınç artar
    assert S.run(dict(v, xr=15))["pmax"] < rs["pmax"]                         # artık gaz seyreltir
    assert rs["eta_i"] < rs["eta_o"]                                          # gerçek gaz < hava standardı
    x50 = next(c for c in rs["_curve"] if c[4] >= 0.5 * v["etac"] / 100)
    assert abs(x50[0] - rs["CA50"]) <= 1.0, (x50[0], rs["CA50"])
    _err(S, {"l": 40}, "Biyel")
    _err(S, {"fuel": 17}, "Katı yakıt")
    rh = S.run(dict(v, fuel=5, lam=2.0))                                     # hidrojen, gaz yakıt
    assert rh["pmax"] > 0 and rh["eta_i"] > 0
    print("ok   çevrim benzetimi")

    # -- jet: yanma odası enerji dengesi (değişken c_p)
    md = jet._Nasa(tc.FUEL_BY["kerosene"])
    f, g4 = md.burner(jet.AIR.h(700.0), 0.0, 1600.0, 0.99, 700.0)
    lhs = (1 + f) * g4.h(1600.0)
    rhs = jet.AIR.h(700.0) + f * (md.fu.h(tc.T_REF) - 0.01 * md.lhv)
    check("yanma odası enerji dengesi", lhs - rhs + 1000, 1000, 1e-9)
    TJ, TF = B["turbojet"], B["turbofan"]
    for gm in (0, 1):
        base = dict(TJ.defaults(), gm=gm, H=8000, M0=0.85, pic=20, Tt4=1500)
        a = TJ.run(base)
        b = TF.run(dict(TF.defaults(), **{k: base[k] for k in base if k in {i.key for i in TF.inputs}}, bpr=0, pif=1))
        check(f"α = 0 turbofan = turbojet (model {gm}): F/ṁ", b["Fs"], a["Fs"], 1e-9)
        check(f"α = 0 turbofan = turbojet (model {gm}): TSFC", b["S"], a["S"], 1e-9)
    # iki model düşük sıcaklıkta yakın: kompresör çıkışı
    a0, a1 = TJ.run(TJ.defaults()), TJ.run(dict(TJ.defaults(), gm=1))
    check("NASA ve sabit c_p: T_t3", a0["Tt3"], a1["Tt3"], 0.02)
    # lüle: tıkalı yakınsakta M = 1, yakınsak-ıraksakta P₉ = P₀ ve daha çok itki
    assert abs(a0["M9"] - 1) < 1e-6 and a0["P9"] > a0["P0"]
    cd = TJ.run(dict(TJ.defaults(), noz=1))
    assert abs(cd["P9"] - cd["P0"]) < 1e-9 and cd["Fs"] > a0["Fs"] and cd["M9"] > 1
    # ses üstü giriş: η_r = 1 − 0,075(M₀ − 1)^1,35
    rs2 = TJ.run(dict(TJ.defaults(), gm=1, M0=2.0, H=11000))
    pt0 = rs2["P0"] * (1 + 0.2 * 4) ** 3.5
    check("ses üstü giriş kaybı", rs2["Pt2"], 0.98 * (1 - 0.075) * pt0, 1e-9)
    # makul değerler: statik turbojet, seyirde turbofan (CFM56 sınıfı ≈ 15–19 g/(kN·s))
    assert 22 < a0["S"] < 30, a0["S"]
    tf = TF.run(TF.defaults())
    assert 14 < tf["S"] < 21 and 40 < tf["Ffr"] < 75, (tf["S"], tf["Ffr"])
    ab = TJ.run(dict(TJ.defaults(), ab=1))
    assert ab["F"] > a0["F"] and ab["S"] > a0["S"] and ab["fab"] > 0
    from temirkapig.calc.base import CalcError
    try:
        md.burner(jet.AIR.h(900.0), 0.0, 3000.0, 0.99, 900.0)
        raise AssertionError("3000 K erişilemez olmalı")
    except CalcError as e:
        assert "stokiyometrik" in e.pair[0]
    _err(TJ, {"Tt4": 650, "pic": 30}, "girişten büyük")
    _err(TF, {"pif": 40}, "Fan basınç oranı")
    _err(TJ, {"fuel": 18}, "Katı yakıt")                     # listede yok ama dosyadan gelebilir
    print("ok   jet çevrimleri")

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
        if cid == "turbojet":
            variants += [{"ab": 1, "noz": 1, "M0": 1.6, "H": 11000}, {"gm": 1, "ab": 1}]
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
