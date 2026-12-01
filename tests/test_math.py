"""Matematik ve Bilgisayar bölümü ve sayı dışı girdiler: güvenli ifade derleyici, dağılım işlevleri, In.coerce,
TextBox / GridBox (Excel yapıştırma), pencerede tablo / metin girdisi, geri al, proje dosyası, PDF ve CSV."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402,F401

MATH = ("stats", "numeric", "linalg")


def run(check):
    import numpy as np
    from temirkapig import calc
    from temirkapig.calc.base import CalcError
    from temirkapig.calc.expr import compile_expr

    # -- ifade derleyici
    f = compile_expr("x^2*sin(x) + 2·π", ("x",))
    check("ifade dizi", float(f(x=np.array([1.0]))[0]), 1 * np.sin(1) + 2 * np.pi)
    check("ifade atan2", compile_expr("atan2(y, x)", ("x", "y")).scalar(x=1, y=1), np.pi / 4)
    assert compile_expr("a + b*c", ("a", "b", "c", "d")).used == {"a", "b", "c"}
    for bad in ("__import__('os')", "x.real", "(lambda: 1)()", "[1, 2]", "foo(x)", "y + 1", "", "x if x else 1",
                "open('a')", "x" * 600):
        try:
            compile_expr(bad, ("x",))
        except CalcError:
            continue
        raise AssertionError(f"ifade kabul edilmemeliydi: {bad!r}")
    try:
        compile_expr("1/x", ("x",)).scalar(x=0)
        raise AssertionError("1/0 tanımsız olmalı")
    except CalcError:
        pass
    print("ok   güvenli ifade derleyici")

    # -- dağılımlar (Student-t ve normal tabloları)
    from temirkapig.calc import stats as S
    check("Φ(1,96)", S.norm_cdf(1.959964), 0.975, 1e-6)
    for nu, want in ((1, 12.7062), (4, 2.7764), (9, 2.2622), (30, 2.0423), (120, 1.9799)):
        check(f"t(0,975; {nu})", S.t_ppf(0.975, nu), want, 1e-4)
    check("t(0,995; 10)", S.t_ppf(0.995, 10), 3.1693, 1e-4)
    check("Chauvenet z_c (n = 10)", S.chauvenet(np.arange(10.0))[2], 1.95996, 1e-4)
    print("ok   dağılım işlevleri")

    # -- girdi türleri
    c = calc.BY_ID["linsolve"]
    i = c.inp("A")
    assert i.coerce([[1, 2], [3, 4]]) == [[1.0, 2.0], [3.0, 4.0]]
    for bad in ([], [[1, 2], [3]], [[1, float("nan")]], "abc", [[1, "x"]]):
        try:
            i.coerce(bad)
            raise AssertionError(f"tablo kabul edilmemeliydi: {bad!r}")
        except (TypeError, ValueError):
            pass
    try:
        calc.BY_ID["meas_series"].inp("data").coerce([[1, 2]])          # sütun sayısı sabit (x)
        raise AssertionError("sütun sayısı denetlenmeli")
    except ValueError:
        pass
    assert c.coerce({"A": "bozuk", "b": [[1], [2]], "zz": 1}) == {"b": [[1.0], [2.0]]}
    d1, d2 = c.defaults(), c.defaults()
    d1["A"][0][0] = 99
    assert d2["A"][0][0] == 3 and c.inp("A").default[0][0] == 3, "varsayılan tablo kopyalanmalı"
    assert c.show("A", [[1, 2], [3, 4]]) == "2×2 matris"
    assert c.inp("A").full_text([[1, 2.5], [3, 4]]) == "[1 2,5; 3 4]"
    print("ok   girdi türleri")

    # -- her hesap her seçenekte çalışır, çizim kurulur
    from temirkapig import diagrams
    for c in calc.CALCS:
        if c.module not in MATH:
            continue
        assert calc.section_of(c.module) == "math"
        assert c.id in diagrams.DIAGRAMS
        for inp in c.inputs:
            for val, _lab in inp.choices:
                r = c.run(dict(c.defaults(), **{inp.key: val}))
                assert all(r.get(o.key) is not None for o in c.outputs), (c.id, inp.key, val)
    for m in (1, 2, 3, 4):
        r = calc.BY_ID["root"].run({"f": "x^2 - 2", "a": 1, "b": 2, "method": m})
        check(f"√2 yöntem {m}", r["x"], 2 ** 0.5, 1e-7)
    try:
        calc.BY_ID["root"].run({"f": "x^2 + 1", "a": -1, "b": 1, "method": 1})
        raise AssertionError("işaret değişimi denetlenmeli")
    except CalcError:
        pass
    try:
        calc.BY_ID["linsolve"].run({"A": [[1, 2], [2, 4]], "b": [[1], [2]]})
        raise AssertionError("tekil matris denetlenmeli")
    except CalcError:
        pass
    r = calc.BY_ID["eigen"].run({"A": [[0, -1], [1, 0]]})               # dönme: λ = ±i
    check("dönme matrisi ρ", r["rho"], 1.0)
    assert "i" in r["lam"][0] and r["real"][1] == "complex present"
    r = calc.BY_ID["meas_series"].run({"rule": 0})
    assert r["nu"] == r["n"] == 10
    big = [[float(k % 7)] for k in range(400)]
    check("400 satır", calc.BY_ID["meas_series"].run({"data": big, "rule": 0})["mean"], np.mean([k % 7 for k in range(400)]))
    print("ok   hesaplar ve seçenekler")

    # -- arayüz
    from PyQt6.QtWidgets import QApplication
    from temirkapig import project, report, theme
    from temirkapig.config import prefs
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    saved = dict(prefs.data)
    from temirkapig.inputs import GridBox, TextBox, cell_num, parse_grid
    assert cell_num("1,5") == 1.5 and cell_num("1.5") == 1.5 and cell_num("1.234,5") == 1234.5
    assert cell_num("2*3") == 6 and cell_num("abc") is None and cell_num("") is None
    assert parse_grid("x\ty\n1,5\t2\n3\t4\n") == [[1.5, 2.0], [3.0, 4.0]]          # başlık atlanır
    assert parse_grid("1;2\n3;4") == [[1.0, 2.0], [3.0, 4.0]]
    assert parse_grid("1 2\n3 x") is None
    g = GridBox(calc.BY_ID["linsolve"].inp("A"), True)
    got = []
    g.valueChanged.connect(got.append)
    g.setValue([[1, 2], [3, 4]])
    assert got == [[[1, 2], [3, 4]]] and g.table.rowCount() == 2
    g.setValue([[1, 2], [3, 4]])
    assert len(got) == 1                                                # aynı değer: sinyal yok
    g.table.item(0, 1).setText("2,5")
    assert got[-1] == [[1, 2.5], [3, 4]]
    g.table.item(1, 0).setText("abc")                                   # geçersiz: değer değişmez
    assert g.value() == [[1, 2.5], [3, 4]]
    g.table.setCurrentCell(0, 0)
    g.paste("1\t0\t0\n0\t1\t0\n0\t0\t1")                                 # büyür
    assert g.value() == [[1, 0, 0], [0, 1, 0], [0, 0, 1]], g.value()
    g._resize(-1, -1)
    assert g.value() == [[1, 0], [0, 1]]
    gt = GridBox(calc.BY_ID["meas_series"].inp("data"), True)
    gt.setValue([[1], [2]])
    gt.table.setCurrentCell(0, 0)
    gt.paste("5\t6\n7\t8")                                               # sütun sabit: ikinci sütun kesilir
    assert gt.value() == [[5], [7]], gt.value()
    tb = TextBox()
    tv = []
    tb.valueChanged.connect(tv.append)
    tb.setValue("x^2")
    tb.setText("x^3")
    tb.editingFinished.emit()
    assert tv == ["x^2", "x^3"] and tb.value() == "x^3", tv
    print("ok   tablo ve metin kutuları")

    from temirkapig.window import MainWindow
    win = MainWindow()
    try:
        win.set_section("math")
        assert win.sec == "math" and calc.section_of(win.cur.module) == "math"
        assert not win.mode_btns["3d"].isEnabled()
        for mid, mi in win.mod_items.items():
            assert mi.isHidden() == (calc.section_of(mid) != "math"), mid
        win.show_calc("linsolve")
        box = win.panel.spins["A"]
        assert isinstance(box, GridBox) and isinstance(win.panel.spins["b"], GridBox)
        box.setValue([[2, 1, 0], [1, 3, 0], [0, 0, 1]])
        check("pencere: setValue", win.panel.result["det"], 5.0)
        win.undo_stack[-1] = win.undo_stack[-1][:4] + (0.0,)            # sonraki düzenleme ayrı adım olsun
        box.table.item(2, 2).setText("4")
        check("pencere: det", win.panel.result["det"], 20.0)
        assert prefs.get("inputs")["linsolve"]["A"][2][2] == 4.0
        win.undo()
        check("geri al: det", win.panel.result["det"], 5.0)
        assert box.value()[2][2] == 1.0
        win.redo()
        check("yinele: det", win.panel.result["det"], 20.0)
        win.toggle_pin()
        box.table.item(0, 0).setText("3")
        assert win.panel.ref_result is not None and win.pins["linsolve"]["A"][0][0] == 2.0, "sabit kopya olmalı"
        win.copy()
        assert "3×3 matris" in QApplication.clipboard().text()

        win.show_calc("integral")
        tb = win.panel.spins["f"]
        assert isinstance(tb, TextBox)
        tb.setText("x^2")
        tb.editingFinished.emit()
        win.panel.spins["a"].setValue(0)
        win.panel.spins["b"].setValue(3)
        check("pencere: ∫x² 0…3", win.panel.result["Iref"], 9.0)
        tb.setText("x^^2")
        tb.editingFinished.emit()
        assert win.panel.err.isVisibleTo(win.panel) and not win.panel.result
        tb.setText("x^2")
        tb.editingFinished.emit()

        # proje dosyası: tablo ve metin girdisi korunur
        tmp = tempfile.mkdtemp(prefix="tk-math-")
        path = os.path.join(tmp, "m.tmrkpg")
        data = project.dump("integral", prefs.get("inputs"), win.pins)
        project.save(path, data)
        back = project.load(path)
        assert back["inputs"]["linsolve"]["A"][0][0] == 3.0 and back["inputs"]["integral"]["f"] == "x^2", back
        assert back["pins"]["linsolve"]["A"][0][0] == 2.0

        # rapor: PDF ve CSV
        pdf, csv = os.path.join(tmp, "m.pdf"), os.path.join(tmp, "m.csv")
        report.write_pdf(pdf, win, ["linsolve", "meas_series", "integral"])
        assert os.path.getsize(pdf) > 5000
        report.write_csv(csv, win, ["linsolve", "meas_series"])
        txt = open(csv, encoding="utf-8-sig").read()
        assert "25,31" in txt or "25.31" in txt, txt[:400]
        print("ok   pencere, proje dosyası, rapor")
    finally:
        win.close()
        win.deleteLater()
        prefs.data.clear()
        prefs.data.update(saved)

    run_cases([k for k in calc.CASES if calc.BY_ID[k.calc].module in MATH])


if __name__ == "__main__":
    standalone(run)
