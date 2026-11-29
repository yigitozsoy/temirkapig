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
    S = scene3d.build(calc.BY_ID["spur_pair"], {"m": 2, "z1": 13, "z2": 97, "alpha": 25},
                      calc.BY_ID["spur_pair"].run({"m": 2, "z1": 13, "z2": 97, "alpha": 25}))
    assert S is not None and len(S.parts) >= 4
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
        assert keys, f"{c.id}: çizim yok"
        for k in keys:                                   # her numaralı parça seçilebilmeli ve çizimde yer almalı
            win.select(k)
            win.canvas.grab()
            assert k in [h[0] for h in win.canvas._hits], f"{c.id}: {k} çizimde yok"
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
