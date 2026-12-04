"""Arayüz ergonomisi: ifade ayrıştırıcı, Türkçe harf duyarsız arama, kısayol tablosu, bölümler, komut paleti,
girdi kutusu (sınıra çekme), 3B sahne gecikmesi, sık kullanılanlar. Pencere gösterilmez (offscreen'de gösterilmiş
pencereyle processEvents çöker); tercihler testten sonra eski haline döner."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, standalone  # noqa: E402,F401


_APP = None


def run(check):
    from temirkapig.inputs import parse_expr
    for s, want in (("2*3+1", 7), ("1,5e3", 1500), ("450/2", 225), ("(2+3)*4", 20), ("2^3", 8), ("-3,25", -3.25),
                    ("pi*20^2/4", 314.159265), ("2×3", 6), ("10:4", 2.5), ("  12  ", 12)):
        check(f"ifade {s}", parse_expr(s), want)
    for bad in ("", "1/0", "2**1000", "__import__('os')", "a+1", "abs(3)", "1,,2", "2*", "(1", "[1]", "1 if 1 else 2",
                "(-8)**0.5", "9" * 400):
        assert parse_expr(bad) is None, bad
    print("ok   ifade ayrıştırıcı")

    from temirkapig.palette_cmd import Entry, fold, search
    assert fold("Çıkış ŞİĞ öü İı I") == "cikis sig ou ii i", fold("Çıkış ŞİĞ öü İı I")
    es = [Entry("calc:a", "calc", "Kiriş: mesnet ve yük tipleri", words="beam"),
          Entry("calc:b", "calc", "Düz dişli çifti", words="spur gear"),
          Entry("part:b:a", "part", "Eksen aralığı", sub="Düz dişli çifti"),
          Entry("act:x", "action", "Sonuçları kopyala")]
    assert search(es, "kiris")[0].id == "calc:a"
    assert search(es, "KİRİŞ")[0].id == "calc:a"
    assert search(es, "dis cif")[0].id == "calc:b"                 # çok sözcük, harf duyarsız
    assert search(es, "disli")[0].kind == "calc"                    # parça hesaptan sonra
    assert search(es, "spur")[0].id == "calc:b"                     # İngilizce ad (ek metin)
    assert search(es, "sncl") == [] or search(es, "sncl")[0].id == "act:x"
    assert [e.id for e in search(es, "", recent=["calc:b"])] == ["calc:b", "act:x"]
    assert search(es, "dis", recent=["part:b:a"])[0].id in ("calc:b", "part:b:a")
    assert search(es, "zzzz") == []
    print("ok   Türkçe duyarsız arama")

    from temirkapig import shortcuts
    assert shortcuts.conflicts() == [], shortcuts.conflicts()
    ids = [s[0] for s in shortcuts.SHORTCUTS]
    assert len(ids) == len(set(ids))
    need = {"palette": "Ctrl+K", "help": "F1", "back": "Alt+Left", "forward": "Alt+Right", "sec_mech": "Ctrl+1",
            "sec_elec": "Ctrl+2", "sec_math": "Ctrl+3", "sec_solver": "Ctrl+4", "sec_circuit": "Ctrl+5", "copy_results": "Ctrl+Shift+C", "pin": "Ctrl+L",
            "sidebar": "Ctrl+B", "fullscreen": "F11", "focus_input": "Ctrl+E", "toggle_mode": "Ctrl+D", "fit": "Ctrl+0",
            "zoom_in": "Ctrl+=", "zoom_out": "Ctrl+-", "verify": "F9", "project_report": "Ctrl+Shift+P",
            "report": "Ctrl+P"}
    for sid, k in need.items():
        assert k in shortcuts.keys_of(sid), (sid, k)
    print("ok   kısayol tablosu")

    from PyQt6.QtWidgets import QApplication
    from temirkapig import calc, theme
    from temirkapig.config import prefs
    global _APP
    app = _APP = QApplication.instance() or QApplication(sys.argv)     # duman testi de aynı uygulamayı kullanır
    app.setStyleSheet(theme.stylesheet())
    saved = dict(prefs.data)

    from temirkapig.inputs import NumBox
    nb = NumBox()
    nb.setDecimals(2)
    nb.setRange(0, 100)
    nb.setSuffix(" mm")
    nb.setValue(10)
    from PyQt6.QtGui import QValidator
    assert nb.validate("2*3 mm", 0)[0] == QValidator.State.Acceptable
    assert nb.validate("2* mm", 0)[0] == QValidator.State.Intermediate
    assert nb.validate("abc mm", 0)[0] == QValidator.State.Intermediate      # birim yazılıyor olabilir
    nb.field_unit = "mm"
    assert nb.validate("2,5 cm mm", 0)[0] == QValidator.State.Acceptable     # birimli yazım: 2,5 cm = 25 mm
    assert nb.validate("3 kg mm", 0)[0] == QValidator.State.Intermediate     # uyumsuz birim
    nb.lineEdit().setText("2,5 cm")
    nb.interpretText()
    check("kutu birimli yazım (2,5 cm)", nb.value(), 25)
    nb.lineEdit().setText("2*3+1,5")
    nb.interpretText()
    check("kutu ifade", nb.value(), 7.5)
    nb.lineEdit().setText("450")
    nb.interpretText()
    check("kutu sınıra çekilir", nb.value(), 100)
    print("ok   sayı kutusu")

    prefs.set("section", "elec")                       # 0.7 öncesi: "elec" devre sayfası → "circuit"
    prefs.data.pop("section_v", None)
    from temirkapig.window import MainWindow
    win = MainWindow()
    try:
        assert win.sec == "circuit" and win.pages.currentIndex() == 1, win.sec
        assert not win._shortcuts["pin"][0].isEnabled() and win._shortcuts["palette"][0].isEnabled()
        h = win._handlers()
        assert all(s[0] in h for s in shortcuts.SHORTCUTS if s[3] != "none"), "kısayolun işlevi yok"
        win.set_section("mech")
        assert win.pages.currentIndex() == 0 and calc.section_of(win.cur.module) == "mech"
        assert win._shortcuts["pin"][0].isEnabled()
        mech_cid = win.cur.id
        elec = calc.modules_in("elec")
        if elec:
            win.set_section("elec")
            assert calc.section_of(win.cur.module) == "elec", win.cur.id
            assert not win.mode_btns["3d"].isEnabled() and win.views.currentIndex() == 1
            for mid, mi in win.mod_items.items():
                assert mi.isHidden() == (calc.section_of(mid) != "elec"), mid
            elec_cid = win.cur.id
            win.set_section("mech")
            assert win.cur.id == mech_cid                  # her bölüm son hesabını hatırlar
            win.set_section("elec")
            assert win.cur.id == elec_cid
            win.show_calc("beam")                          # başka bölümdeki hesap: bölüm kendiliğinden değişir
            assert win.sec == "mech"
        for mid, _n in calc.MODULES:
            assert (mid in win.mod_items) == bool(calc.in_module(mid)), f"boş modül: {mid}"
        print("ok   bölümler")

        win.show_calc("beam")
        win.search.setText("KİRİŞ")
        assert not win.tree_items["beam"].isHidden() and win.tree_items["spur_pair"].isHidden()
        win.search.setText("")
        win.toggle_favorite("beam")
        assert not win.fav_item.isHidden() and win.fav_item.childCount() == 1
        win.toggle_favorite("beam")
        assert win.fav_item.isHidden()
        print("ok   ağaç (süzgeç, sık kullanılanlar)")

        ents = win.palette_entries()
        from temirkapig.window import code
        beam = calc.BY_ID["beam"]
        assert search(ents, "kiris")[0].id == "calc:beam", [e.id for e in search(ents, "kiris")[:3]]
        assert search(ents, code(beam))[0].id == "calc:beam"
        assert search(ents, "duz disli")[0].id == "calc:spur_pair", search(ents, "duz disli")[0].id
        assert any(e.id == "act:copy_results" for e in search(ents, "sonuclari kopyala")[:3])
        assert any(e.kind == "part" for e in ents) and any(e.id == "act:theme" for e in ents)
        assert search(ents, "")[0].kind == "action"
        win.set_section("circuit")
        assert not any(e.id == "act:pin" for e in win.palette_entries())
        win.set_section("mech")
        print("ok   komut paleti")

        win.show_calc("spur_pair")
        S0 = win.viewer.scene
        win.panel.spins["z2"].setValue(41)
        assert win.panel.result and win._scene_timer.isActive() and win.viewer.scene is S0   # sonuç hemen, 3B sonra
        win._build_scene()
        assert win.viewer.scene is not S0 and not win._scene_timer.isActive()
        row = win.panel.rows["a"]
        assert row.text_line().startswith("a = ") and row.text_line().endswith("mm"), row.text_line()
        win.focus_input()
        win.show_calc("beam")
        win.set_mode("3d")
        win.toggle_mode()
        assert win.views.currentIndex() == 1
        win.view_zoom(1.15)
        check("çizim yakınlaştırma", win.canvas.zoom, 1.15)
        win.view_fit()
        check("çizim sığdır", win.canvas.zoom, 1.0)
        win.toggle_mode()
        assert win.views.currentIndex() == 0
        img = win.view_image(False)
        assert img is not None and not img.isNull()
        print("ok   girdi / sonuç / görünüm")
    finally:
        win.dirty = False
        win.close()
        win.deleteLater()
        prefs.data.clear()
        prefs.data.update(saved)
        prefs.save()


if __name__ == "__main__":
    standalone(run)
