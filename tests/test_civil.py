"""Betonarme ve yapı malzemeleri (civil): elle doğrulanmış sonuçlar, sınır durumlar, CalcError beklenen girdiler,
her seçenekte 2B çizim kurulumu, denetimler ve doğrulama örnekleri.

Tek başına: python tests/test_civil.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import run_cases, standalone  # noqa: E402

_APP = None
IDS = ("rc_beam", "rc_shear", "rc_column", "rc_slab", "concrete_mix")


def _draw_all(cid, variants):
    """Her girdi takımında 2B çizim kurulur ve bütün numaralı parçalar yerleşir."""
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication

    from temirkapig import calc, diagrams, theme
    global _APP
    _APP = QApplication.instance() or QApplication(sys.argv)     # başvuru tutulmalı (yoksa uygulama silinir)
    c = calc.BY_ID[cid]
    fn, keys = diagrams.DIAGRAMS[cid]
    for extra in variants:
        v = dict(c.defaults(), **extra)
        r = c.run(v)
        img = QImage(400, 250, QImage.Format.Format_ARGB32)
        p = QPainter(img)
        ctx = diagrams.Ctx(p, c, v, r, keys[0], {"dims": True}, theme.canvas_colors(), True)
        fn(ctx)
        p.end()
        missing = [k for k in keys if k not in ctx.parts]
        assert not missing, f"{cid} {extra}: çizimde olmayan {missing}"
        assert all(r.get(o.key) is not None for o in c.outputs), f"{cid} {extra}: boş çıktı"
        for o in c.outputs:
            x = r[o.key]
            assert isinstance(x, (tuple, str)) or math.isfinite(x), f"{cid} {extra}: {o.key} = {x}"


def _err(cid, v):
    from temirkapig import calc
    try:
        calc.BY_ID[cid].run(v)
    except calc.CalcError:
        return
    raise AssertionError(f"{cid} {v}: CalcError bekleniyordu")


def run(check):
    from temirkapig import calc
    from temirkapig.calc import checks
    from temirkapig.calc import civil as CV
    B = calc.BY_ID

    # malzeme tablosu: TS 500 Çizelge 3.1 / 7.1
    c25, c40 = CV.concrete(25), CV.concrete(40)
    check("C25 f_cd", c25["fcd"], 25 / 1.5)
    check("C25 f_ctd", c25["fctd"], 1.2)
    check("C40 k₁ = 0,76", c40["k1"], 0.76)
    check("C50 k₁ = 0,70", CV.concrete(50)["k1"], 0.70)
    check("B500C f_yd", CV.rebar(500)["fyd"], 500 / 1.15)
    check("Ø20 alanı", CV.BAR_AREA[20], 314.159, 1e-5)

    # kiriş: tek donatılıda M_r = A_s·f_yd·(d − a/2) (donatı akıyor)
    r = B["rc_beam"].run({})
    fyd, fcd = 420 / 1.15, 25 / 1.5
    a = r["As_p"] * fyd / (0.85 * fcd * 300)
    check("kiriş M_r (dikdörtgen blok)", r["Mr"], r["As_p"] * fyd * (r["d"] - a / 2) / 1e6)
    check("kiriş ρ_b·0,85", r["rho_max"], 0.85 * 0.85 * 0.85 * fcd / fyd * 600 / (600 + fyd))
    assert r["As2"] == 0 and r["sel"] == "4Ø16", r["sel"]
    # çift donatı: M_r ≥ M_d (seçim yukarı yuvarlar)
    v = {"conc": 30, "steel": 500, "b": 250, "h": 450, "cc": 25, "dst": 10, "dl": 20, "Md": 260}
    r = B["rc_beam"].run(v)
    assert r["As2"] > 0 and r["util"] <= 1.0, (r["As2"], r["util"])
    lv = checks.worst(checks.run(B["rc_beam"], dict(B["rc_beam"].defaults(), **v), r))
    assert lv == checks.WARN, lv                                     # çift donatı uyarısı
    # çok büyük moment → iki sıraya sığmaz
    _err("rc_beam", {"Md": 900, "b": 200})
    _err("rc_beam", {"cc": 200})
    assert checks.worst(checks.run(B["rc_beam"], B["rc_beam"].defaults(), B["rc_beam"].run({}))) == checks.OK

    # kesme: V_r = V_c + A_sw·f_ywd·d/s
    r = B["rc_shear"].run({})
    check("kesme V_r", r["Vr"], r["Vc"] + 2 * CV.BAR_AREA[8] * fyd * r["d"] / r["s_mid"] / 1000)
    check("kesme sarılma boyu 2h", r["l_conf"], 1000)
    assert r["s_conf"] <= min(500 / 4, 8 * 16, 150) and r["s_mid"] <= r["s_max"]
    r = B["rc_shear"].run({"Vd": 600})
    v = dict(B["rc_shear"].defaults(), Vd=600)
    assert checks.worst(checks.run(B["rc_shear"], v, r)) == checks.BAD   # V_d > V_maks
    r = B["rc_shear"].run({"Nd": -200})                                # çekme: V_cr azalır
    check("kesme çekmede V_cr", r["Vcr"], 0.65 * 1.2 * 300 * 454 * (1 - 0.3 * 200e3 / 150000) / 1000)
    _err("rc_shear", {"Nd": -600})

    # kolon: N–M uçları ve dengeli nokta
    r = B["rc_column"].run({})
    Ast = 10 * CV.BAR_AREA[18]
    check("kolon N_0", r["N0"], (0.85 * 20 * (200000 - Ast) + fyd * Ast) / 1000)
    check("kolon N_t", r["T0"], -fyd * Ast / 1000)
    pts = CV.nm_curve(dict(B["rc_column"].defaults()), CV.concrete(30), fyd)
    assert max(p[0] for p in pts) >= r["Mb"] * 0.98                  # en büyük moment dengeli nokta yakınında
    assert all(p2[1] >= p1[1] - 1e-6 for p1, p2 in zip(pts, pts[1:])), "N(c) artan olmalı"
    # narin kolon: β > 1, N_k elle
    v = dict(B["rc_column"].defaults(), lk=9.0)
    r = B["rc_column"].run(v)
    EI = 0.4 * 32000 * 400 * 500 ** 3 / 12 / 1.6
    Nk = math.pi ** 2 * EI / 9000 ** 2
    check("kolon N_k", r["Nk"], Nk / 1000)
    check("kolon β", r["mag"], max(1, (0.6 + 0.4 * 0.5) / (1 - 1.3 * 1800e3 / Nk)))
    assert checks.worst(checks.run(B["rc_column"], v, r)) >= checks.WARN
    r = B["rc_column"].run({"Md": 5})                                  # en az dışmerkezlik
    check("kolon M_min", r["Mdes"], 1800 * (15 + 0.03 * 500) / 1000)
    _err("rc_column", {"Nd": 9000})
    _err("rc_column", {"nx": 12, "b": 300})
    v = dict(B["rc_column"].defaults(), Md=500)
    assert checks.worst(checks.run(B["rc_column"], v, B["rc_column"].run(v))) == checks.BAD

    # döşeme: varsayılan kenar açıklık
    r = B["rc_slab"].run({})
    check("döşeme p_d", r["pd"], 1.4 * (25 * 0.13 + 1.5) + 1.6 * 2)
    assert r["s_pos"] <= min(1.5 * 130, 200) and r["s_dist"] <= 300
    r = B["rc_slab"].run({"ll": 6.0})                                  # l_u/l_k ≤ 2 → iki doğrultu uyarısı
    v = dict(B["rc_slab"].defaults(), ll=6.0)
    assert any(lv == checks.WARN for lv, _ in checks.run(B["rc_slab"], v, r))
    _err("rc_slab", {"ll": 3.0})
    _err("rc_slab", {"h": 60, "ls": 6.0, "q": 20})

    # karışım: mutlak hacim toplamı 1000 L
    r = B["concrete_mix"].run({})
    v = B["concrete_mix"].defaults()
    tot = r["W"] + r["C"] / 3.15 + r["air"] * 10 + (r["A_fine"] + r["A_coarse"]) / 2.65
    check("karışım hacim toplamı", tot, 1000)
    check("karışım β_cc(28) = 1", CV.strength_gain(28 * math.exp(-(13.65 - 4000 / 293)), 20, 0.25)[1], 1.0)
    r = B["concrete_mix"].run({"expo": 4})                             # XC4: s/ç ≤ 0,50, en az C30
    assert r["wc"] <= 0.5 + 1e-9
    v = dict(B["concrete_mix"].defaults(), expo=4)
    assert checks.worst(checks.run(B["concrete_mix"], v, r)) == checks.BAD

    # her seçenekte hesap ve 2B çizim
    _draw_all("rc_beam", [{}, {"Md": 260, "b": 250, "h": 450, "dl": 20, "dst": 10, "conc": 30, "steel": 500},
                          {"Md": 25}, {"dl": 12, "Md": 150}, {"dst": 12}])
    _draw_all("rc_shear", [{}, {"Vd": 60}, {"Vd": 600}, {"legs": 3}, {"legs": 4, "b": 500}, {"Nd": -200},
                           {"dst": 12, "dl": 25}])
    _draw_all("rc_column", [{}, {"ny": 2}, {"nx": 2, "ny": 2}, {"lk": 9.0}, {"sway": 2, "lk": 5.0},
                            {"Nd": -300, "Md": 50}, {"Md": 500}])
    _draw_all("rc_slab", [{"sup": s} for s in (1, 2, 3, 4)] + [{"ll": 6.0}, {"dl": 8}, {"dl": 16, "h": 200}])
    _draw_all("concrete_mix", [{"slump": s} for s in (1, 2, 3, 4)] + [{"dmax": d} for d in (8, 11.2, 16, 31.5)]
              + [{"cem": k, "sdk": 1, "T": 5, "t": 3} for k in (1, 2, 3)] + [{"expo": e} for e in range(1, 9)]
              + [{"conc": f} for f in (16, 50)])
    print("ok   civil: her seçenekte hesap ve 2B çizim")

    run_cases([k for k in calc.CASES if k.calc in IDS])


if __name__ == "__main__":
    standalone(run)
