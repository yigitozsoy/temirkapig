"""Doğrulama ve test modülü: motor (run_case / run_all), CASES kayıtlarının tutarlılığı, prosedürler, test turu kaydı,
PDF'ler ve pencerenin ekran dışı kurulması (pencere gösterilmez; MainWindow yerine sahte nesne).

Tek başına: python tests/test_verify.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402,F401


class FakeWin:
    """MainWindow'un doğrulama penceresinin kullandığı kısmı."""

    def __init__(self, d):
        self.d, self.loaded = d, []

    def load_inputs(self, cid, values):
        self.loaded.append((cid, values))

    def _dialog_dir(self):
        return self.d

    def raise_(self):
        pass

    def activateWindow(self):
        pass


def run(check):
    import json
    import tempfile
    from temirkapig import calc, procedures, verify
    from temirkapig.calc import cases
    from temirkapig.calc.base import Case

    # CASES: her kayıt bilinen bir hesaba, bilinen girdi ve (Out olarak tanımlı) çıktı anahtarlarına bakar.
    # 0.6 örnekleri (cases.py) kesin; diğer modüllerin örneklerindeki sorun uyarı olarak yazılır (o modülün işi).
    mine = {id(k) for k in cases.CASES}
    warn = []
    for k in calc.CASES:
        c = calc.BY_ID.get(k.calc)
        probs = []
        if c is None:
            probs.append("bilinmeyen hesap")
        else:
            ins, outs = {i.key for i in c.inputs}, {o.key for o in c.outputs}
            if not set(k.inputs) <= ins:
                probs.append(f"bilinmeyen girdi {sorted(set(k.inputs) - ins)}")
            if not k.expect or not set(k.expect) <= outs:
                probs.append(f"tanımsız çıktı {sorted(set(k.expect) - outs)}")
        if not (len(k.title) == 2 and all(k.title) and k.source and 0 < k.tol < 0.1):
            probs.append("başlık / kaynak / tol")
        if probs:
            msg = f"{k.calc} “{k.title[0]}”: {', '.join(probs)}"
            assert id(k) not in mine, msg
            warn.append(msg)
    for w in warn:
        print("UYARI", w)
    # 0.6 modüllerindeki hesapların hepsinin (kendi CASES listesini tutan yeni modüller hariç) en az bir örneği var;
    # eski modüle sonradan eklenen hesabın örneği modül dosyasında olabilir (ör. materials.alloy_lib)
    new = {"power", "emach", "electronics", "welds", "fluidpower", "manuf", "heat", "dynamics",       # 0.7
           "cvol", "flight", "ballistics", "fracture", "civil", "hvac", "stats", "numeric", "linalg", "chem", "engine"}  # 0.8
    have = {k.calc for k in calc.CASES}
    old = [c.id for c in calc.CALCS if c.module not in new] + ["plane_wall", "sdof"]
    missing = [cid for cid in old if cid in calc.BY_ID and cid not in have]
    assert not missing, f"doğrulama örneği olmayan hesap: {missing}"
    print(f"ok   CASES tutarlı ({len(calc.CASES)} örnek, 0.6 hesapları {len(cases.CASES)} örnek)")

    # motor: kendi örneklerim geçer; run_all bütün örnekleri döndürür
    res = verify.run_all(cases.CASES)
    bad = [f"{r.case.calc}: {r.case.title[0]}" for r in res if not r.ok]
    assert not bad, f"başarısız doğrulama örnekleri: {bad}"
    allr = verify.run_all()
    assert len(allr) == len(calc.CASES)
    s = verify.summary(allr)
    assert s["total"] == len(allr) and s["passed"] + s["failed"] == s["total"]
    assert sum(t for _p, t in s["modules"].values()) == s["total"]
    print(f"ok   run_all: {s['passed']} / {s['total']} örnek, {s['values_ok']} / {s['values']} değer")
    # motor bozuk örneği yakalar: yanlış beklenen, bilinmeyen hesap, CalcError
    r = verify.run_case(Case("spur_pair", ("x", "x"), {"m": 3, "z1": 20, "z2": 60}, {"a": 121, "d1": 60}, 0.001))
    assert not r.ok and [i.ok for i in r.items] == [False, True], r
    check("bağıl hata", r.items[0].err, 1 / 121)
    assert verify.run_case(Case("yok", ("x", "x"), {}, {"a": 1})).error is not None
    assert verify.run_case(Case("carnot", ("x", "x"), {"th": 10, "tl": 25}, {"eta": 1})).error is not None
    assert verify.pct(0.0123, True) == "%1,2" and verify.pct(0.0123, False) == "1.2 %", verify.pct(0.0123, True)
    print("ok   motor hata yakalıyor")

    # prosedürler: tutarlı, kimlikler eşsiz, her ders için hesap doğrulama prosedürü, Markdown
    procs = procedures.all_procedures()
    assert procedures.check(procs) == [], procedures.check(procs)
    ids = [p.id for p in procs]
    assert len(ids) == len(set(ids)) and len([p for p in procs if p.kind == "app"]) >= 20
    mods = {calc.BY_ID[k.calc].module for k in calc.CASES}
    assert {f"HD-{m.upper()}" for m in mods} <= set(ids), "her dersin hesap doğrulama prosedürü olmalı"
    n_calc_steps = sum(len(p.steps) for p in procs if p.kind == "calc")
    assert n_calc_steps == len(calc.CASES), (n_calc_steps, len(calc.CASES))
    md = procedures.markdown(procs)
    assert "| TP-01 |" in md and "## HD-THERMO" in md and "| Sonuç | Not |" in md
    assert "## HD-THERMO" in procedures.markdown(procs, "en") or "Calculation check" in procedures.markdown(procs, "en")
    print(f"ok   prosedürler ({len(procs)} prosedür, {sum(len(p.steps) for p in procs)} adım)")

    # test turu: yaz → geri oku, en son tur bulunur
    run_ = verify.TestRun(tester="Deneme")
    run_.set("TP-01/1", status="pass")
    run_.set("TP-01/2", status="fail", note="kurulum uyarısı")
    run_.set("TP-01/3", status="skip")
    run_.set("TP-01/4", status="pass")
    run_.set("TP-01/4", status="")                  # temizlenen adım kayıttan düşer
    path = run_.save()
    assert path.startswith(verify.runs_dir()) and os.path.isfile(path)
    back = verify.TestRun.load(path)
    assert back.tester == "Deneme" and back.status("TP-01/2") == "fail" and back.note("TP-01/2") == "kurulum uyarısı"
    assert "TP-01/4" not in back.steps and json.load(open(path, encoding="utf-8"))["format"] == "temirkapig-test-run"
    assert verify.TestRun.latest().path == path
    c = back.counts(procs)
    assert (c["pass"], c["fail"], c["skip"], c["done"]) == (1, 1, 1, 3) and c["total"] > 100
    print("ok   test turu JSON")

    # PDF'ler ve pencere (ekranda değil)
    from PyQt6.QtWidgets import QApplication
    from temirkapig import theme
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    d = tempfile.mkdtemp(prefix="temirkapig-verify-")
    p1 = verify.write_cases_pdf(os.path.join(d, "dogrulama.pdf"), allr)
    p2 = verify.write_run_pdf(os.path.join(d, "test.pdf"), back, procs)
    for p in (p1, p2):
        assert os.path.getsize(p) > 5000 and open(p, "rb").read(4) == b"%PDF", p
    win = FakeWin(d)
    dlg = verify.dialog_class()(win)
    dlg.run_all()
    assert dlg.lb_sum.text().startswith(f"{s['passed']} / {s['total']}"), dlg.lb_sum.text()
    first, first_r = dlg.case_items[0]
    dlg.tree.setCurrentItem(first)
    assert "Kaynak" in dlg.detail.toPlainText() or "Source" in dlg.detail.toPlainText()
    dlg.open_in_calc()
    assert win.loaded and win.loaded[0][0] == first_r.case.calc
    dlg.chk_failed.setChecked(True)
    assert all(it.isHidden() == r.ok for it, r in dlg.case_items)
    dlg.chk_failed.setChecked(False)
    assert dlg.run.path == path, "son tur açılışta yüklenmeli"
    dlg.set_page("procedures")
    assert dlg.stack.currentIndex() == 1
    dlg.ptree.setCurrentItem(dlg.proc_items[1][0])          # TP-02
    dlg.steps.setCurrentCell(0, 1)
    dlg.mark("pass")
    assert dlg.run.status("TP-02/1") == "pass" and dlg.steps.currentRow() == 1
    dlg.ed_note.setText("not")
    dlg._note_changed("not")
    dlg._cell_clicked(1, 3)
    assert dlg.run.status("TP-02/2") == "pass" and dlg.run.note("TP-02/2") == "not"
    assert verify.TestRun.load(path).status("TP-02/1") == "pass", "durum hemen kaydedilmeli"
    assert dlg.progress.value() == 5
    old = dlg.run.path
    nr = dlg.new_run(confirm=False)
    assert nr.path != old and not nr.steps and nr.tester == "Deneme" and dlg.progress.value() == 0
    assert verify.TestRun.latest().path == nr.path
    app.processEvents()                                     # kurulumda bekleyen run_all
    dlg.close()
    dlg.deleteLater()
    app.processEvents()
    print("ok   PDF'ler, doğrulama penceresi")


if __name__ == "__main__":
    standalone(run)
