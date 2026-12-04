"""Birimler ve hesaplar arası bağlar: birim çevirme (tanımdan bağımsız sabitlerle), birimli yazım ("5 kN"), sonuç gösterim
birimi tercihi ve Calc.show, bağ çözümü (birim çevirme, sınıra çekme, döngü), proje dosyasında bağlar ve ana pencerede
aktarım / canlı bağ (pencere gösterilmez). Tercihler testten sonra eski haline döner."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, standalone  # noqa: E402,F401


def run(check):
    from temirkapig import calc, links, project, units
    from temirkapig.config import prefs
    saved = dict(prefs.data)
    try:
        _units(check, units, calc, prefs)
        _links(check, links, calc, project, units)
        _window(check, calc, prefs)
    finally:
        prefs.data.clear()
        prefs.data.update(saved)
        prefs.save()


def _units(check, units, calc, prefs):
    cv = units.convert
    check("1 bar = 100 kPa", cv(1, "bar", "kPa"), 100)
    check("1 psi = 6,894757 kPa", cv(1, "psi", "kPa"), 6.894757, 1e-6)
    check("1 in = 25,4 mm", cv(1, "in", "mm"), 25.4, 1e-9)
    check("1 lbf = 4,448222 N", cv(1, "lbf", "N"), 4.448222, 1e-6)
    check("1 kgf = 9,80665 N", cv(1, "kgf", "N"), 9.80665, 1e-9)
    check("1 hp = 0,7457 kW", cv(1, "hp", "kW"), 0.745700, 1e-5)
    check("5 kN·m = 5000 N·m", cv(5, "kN·m", "N·m"), 5000)
    check("300 K = 26,85 °C", cv(300, "K", "°C"), 26.85, 1e-9)
    check("212 °F = 100 °C", cv(212, "°F", "°C"), 100, 1e-9)
    try:
        cv(1, "kg", "mm")
        raise AssertionError("uyumsuz birim çevrildi")
    except ValueError:
        pass
    for u, (d, f, o) in units.UNITS.items():                     # gidiş-dönüş ve menü tutarlılığı
        base = next(b for b, (d2, f2, o2) in units.UNITS.items() if d2 == d and f2 == 1 and o2 == 0) \
            if any(d2 == d and f2 == 1 and o2 == 0 for d2, f2, o2 in units.UNITS.values()) else u
        x = 3.7
        assert math.isclose(cv(cv(x, u, base), base, u), x, rel_tol=1e-12), u
        for m in units.choices(u):
            assert units.dim(m) == d, (u, m)
    assert units.choices("°C") == [] and units.choices("K") == []   # sonuçta sıcaklık başka birime çevrilmez
    assert "bar" in units.choices("kPa") and units.choices("xyz") == []
    print(f"ok   {len(units.UNITS)} birim: gidiş-dönüş ve menüler")

    sp = units.split_unit
    assert sp("5 kN") == ("5", "kN") and sp("2,5cm") == ("2,5", "cm") and sp("12 Nm") == ("12", "N·m")
    assert sp("2*3 mm") == ("2*3", "mm") and sp("pi") == ("pi", None) and sp("7") == ("7", None)
    assert sp("2* mm")[1] is None and sp("1500 rpm") == ("1500", "d/dk")
    check("alan birimine (kN → N)", units.to_field(5, "kN", "N"), 5000)
    assert units.to_field(5, "kg", "N") is None
    print("ok   birimli yazım")

    prefs.set("units", {})
    c = calc.BY_ID["shaft_fatigue"]
    r = c.run(c.defaults())
    plain = c.show("T", r["T"], True)
    units.install()
    units.set_preferred("N·m", "kN·m")
    assert units.preferred("N·m") == "kN·m"
    x, u = units.display("N·m", r["T"])
    check("gösterim birimi N·m → kN·m", x, r["T"] / 1000)
    assert u == "kN·m" and c.show("T", r["T"], True).endswith("kN·m"), c.show("T", r["T"], True)
    units.set_preferred("N·m", "N·m")
    assert units.preferred("N·m") == "N·m" and c.show("T", r["T"], True) == plain
    prefs.set("units", {"K": "°C"})                              # sıcaklık tercihi yok sayılır
    assert units.preferred("K") == "K"
    print("ok   sonuç gösterim birimi")


def _links(check, links, calc, project, units):
    assert links.can_link("shaft_fatigue", "T", "shaft_key", "T")
    assert not links.can_link("shaft_fatigue", "T", "shaft_fatigue", "T")       # aynı hesap
    assert not links.can_link("shaft_fatigue", "T", "shaft_key", "d")           # N·m → mm
    lk = links.clean({"shaft_key": {"T": ["shaft_fatigue", "T"], "zz": ["shaft_fatigue", "T"]},
                      "yok": {"a": ["b", "c"]}, "beam": "bozuk"})
    assert lk == {"shaft_key": {"T": ["shaft_fatigue", "T"]}}, lk

    inputs = {"shaft_fatigue": {"P": 30, "n": 300}}
    v, r, st = links.solve("shaft_key", inputs, lk)
    T = calc.BY_ID["shaft_fatigue"].run(dict(calc.BY_ID["shaft_fatigue"].defaults(), P=30, n=300))["T"]
    check("bağlı girdi = kaynak çıktı", v["T"], T)
    check("elle P/ω", T, 30000 / (2 * math.pi * 300 / 60), 1e-9)
    assert st["T"] == ("shaft_fatigue", "T", None) and r, st
    assert links.upstream("shaft_key", lk) == {"shaft_fatigue"}
    assert links.would_cycle("shaft_key", "shaft_fatigue", lk)
    assert not links.would_cycle("shaft_fatigue", "shaft_key", lk)

    # döngü: elle kurulmuş karşılıklı bağ (A → B → A) çözülürken sonsuz döngüye girmez, durum "cycle" olur
    loop = {"shaft_key": {"KA": ["shaft_fatigue", "kb"]}, "shaft_fatigue": {"ka": ["shaft_key", "des"]}}
    assert links.clean(loop) == loop, links.clean(loop)
    _v, _r, st = links.solve("shaft_key", {}, loop)
    assert st["KA"][0] == "shaft_fatigue"
    _v, _r, st = links.solve("shaft_key", {}, loop, ("shaft_fatigue",))
    assert st["KA"][2] == "cycle", st
    assert links.would_cycle("shaft_fatigue", "shaft_key", {"shaft_fatigue": {"ka": ["shaft_key", "des"]}})
    print("ok   bağ çözümü")

    # sınıra çekme: kaynak, hedef girdinin aralığını aşarsa
    i = next(x for x in calc.BY_ID["shaft_key"].inputs if x.key == "T")
    v, _r, st = links.solve("shaft_key", {"shaft_fatigue": {"P": 1e5, "n": 1}}, lk)
    if st["T"][2] == "clamped":
        assert v["T"] == i.hi
    print("ok   sınıra çekme")

    assert links.describe("shaft_fatigue", "T").startswith(calc.BY_ID["shaft_fatigue"].name[0])
    t_ = links.targets("shaft_fatigue", "T")
    assert ("shaft_key", "T") in t_ and all(units.compatible("N·m", next(
        x.unit for x in calc.BY_ID[c].inputs if x.key == k)) for c, k in t_)
    assert ("shaft_fatigue", "T") in links.sources("shaft_key", "T")

    d = project.dump("shaft_key", {"shaft_key": {}}, {}, "", links=lk)
    assert d.get("links") == lk, d
    import tempfile
    path = os.path.join(tempfile.mkdtemp(prefix="temirkapig-links-"), "bag.tmrkpg")
    project.save(path, d)
    assert project.load(path)["links"] == lk
    print("ok   proje dosyasında bağlar")


def _window(check, calc, prefs):
    from PyQt6.QtWidgets import QApplication
    from temirkapig import theme
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    prefs.set("links", {})
    prefs.set("inputs", {"shaft_fatigue": {"P": 22, "n": 1450}})
    from temirkapig.window import MainWindow
    win = MainWindow()
    try:
        win.show_calc("shaft_fatigue")
        T = win.result["T"]
        assert win.transfer("shaft_fatigue", "T", "shaft_key", "T", link=False)
        assert win.cur.id == "shaft_key"
        check("aktarılan değer", win.values["T"], T)
        assert win.inspector.spins["T"].isEnabled() and not win.links

        win.show_calc("shaft_fatigue")
        assert win.transfer("shaft_fatigue", "T", "shaft_key", "T", link=True)
        assert win.links == {"shaft_key": {"T": ["shaft_fatigue", "T"]}}
        assert not win.inspector.spins["T"].isEnabled()             # bağlı girdi elle değişmez
        assert prefs.get("links") == win.links

        inp = dict(prefs.get("inputs"))                             # kaynak değişince hedef yeniden çözülür
        inp["shaft_fatigue"] = dict(inp["shaft_fatigue"], P=44)
        prefs.set("inputs", inp)
        win.show_calc("shaft_key", push=False)
        check("canlı bağ kaynakla değişir", win.values["T"], 2 * T, 1e-6)

        win.unlink("T")
        assert not win.links and win.inspector.spins["T"].isEnabled()
        print("ok   pencerede aktarım ve canlı bağ")
    finally:
        win.dirty = False
        win.close()
        win.deleteLater()


if __name__ == "__main__":
    standalone(run)
