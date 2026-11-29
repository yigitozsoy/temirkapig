"""Duman testi: hesapların bilinen sonuçları, biçimlendirme, arayüzün kurulması (pencere ekranda değil).

Kullanım: python tests/smoke_test.py
"""
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["TEMIRKAPIG_DATA_DIR"] = tempfile.mkdtemp(prefix="temirkapig-test-")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

fails = []


def check(name, got, want, rel=1e-3):
    ok = math.isclose(got, want, rel_tol=rel, abs_tol=1e-9)
    print(f"{'ok  ' if ok else 'HATA'} {name}: {got:.6g} (beklenen {want:.6g})")
    if not ok:
        fails.append(name)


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

    r = calc.BY_ID["beam_center"].run(calc.BY_ID["beam_center"].defaults())
    check("kiriş M", r["M"], 500)
    check("kiriş σ", r["sigma"], 6.25)
    check("kiriş δ", r["delta"], 1000 * 8 / (48 * 210e9 * 400e-8) * 1000)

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

    # arayüz: her modül, her hesap kartı kurulabilmeli
    from PyQt6.QtWidgets import QApplication
    from temirkapig import theme
    from temirkapig.window import MainWindow
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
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
    assert not win.tree_items["beam_center"].isHidden() and win.tree_items["spur_pair"].isHidden()
    win.search.setText("")
    print("ok   arayüz")
    win.close()

    print("\n" + ("BAŞARISIZ: " + ", ".join(fails) if fails else "hepsi tamam"))
    return 1 if fails else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
