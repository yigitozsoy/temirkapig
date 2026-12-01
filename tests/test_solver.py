"""Denklem makinesi (calc.eqsys + eqlib) ve çözücü sayfası: sıralı / eşzamanlı / örtük çözüm, hata iletileri (satır
numarası), işlev kütüphanesi elle doğrulanmış değerlerle, örneklerin hepsi çözülür, parametrik tablo, proje dosyası."""
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, standalone  # noqa: E402,F401


def run(check):
    from temirkapig.calc import eqlib, eqsys
    from temirkapig.calc.base import CalcError
    F = {k: f.fn for k, f in eqlib.FUNCS.items()}

    # -- kütüphane: tablo / elle hesap değerleri
    check("h_PT 10 MPa 500 °C (Çengel A-6: 3375,1)", F["h_PT"](10000, 500), 3375.1, 1e-4)
    check("s_PT 10 MPa 500 °C (6,5995)", F["s_PT"](10000, 500), 6.5995, 1e-4)
    check("T_sat 101,325 kPa", F["T_sat"](101.325), 99.97, 1e-4)
    check("P_sat 100 °C", F["P_sat"](100), 101.42, 1e-3)
    check("h_f 10 kPa (191,81)", F["h_f"](10), 191.81, 1e-3)
    check("h_g 10 kPa (2583,9)", F["h_g"](10), 2583.9, 1e-3)
    check("x_Ph ıslak", F["x_Ph"](10, F["h_Px"](10, 0.8)), 0.8, 1e-9)
    check("f_moody laminer", F["f_moody"](1000, 0.001), 0.064, 1e-12)
    check("f_moody Re 1e5 ε/D 2e-4 (Colebrook 0,01900)", F["f_moody"](1e5, 2e-4), 0.0190, 2e-3)
    check("Nu_dittus", F["Nu_dittus"](1e5, 7, 0.4), 0.023 * 1e5 ** 0.8 * 7 ** 0.4)
    check("Nu_cyl Re 1e4 Pr 0,7 (Churchill–Bernstein elle 53,3)", F["Nu_cyl"](1e4, 0.7), 53.33, 1e-3)
    check("Nu_plate laminer", F["Nu_plate"](1e5, 0.7), 0.664 * 1e5 ** 0.5 * 0.7 ** (1 / 3))
    check("Nu_vplate Ra 1e9 Pr 0,7 (Churchill–Chu)", F["Nu_vplate"](1e9, 0.7),
          (0.825 + 0.387 * 1e9 ** (1 / 6) / (1 + (0.492 / 0.7) ** (9 / 16)) ** (8 / 27)) ** 2)
    check("eps_hx ters akış Cr = 1", F["eps_hx"](2, 2, 1), 2 / 3)
    check("w_air 25 °C %50 (ASHRAE 0,00988)", F["w_air"](25, 50, 101.325), 0.00988, 2e-3)
    check("rho_air 20 °C", F["rho_air"](20, 101.325), 1.2041, 1e-3)
    for name, f in eqlib.FUNCS.items():                      # her işlevin belgesi ve kategorisi olmalı
        assert f.doc[0] and f.doc[1] and f.cat in eqlib.CATS, name
    print("ok   işlev kütüphanesi")

    # -- çözücü
    r = eqsys.solve("y = 2*x + 1\nx = 3")
    assert r.values == {"y": 7.0, "x": 3.0} and len(r.blocks) == 2
    r = eqsys.solve("x^2 + y^2 = 25\ny = x + 1", guess={"x": 2, "y": 2})
    check("eşzamanlı x", r.values["x"], 3.0)
    assert any(len(c) == 2 for c, _ in r.blocks)
    r = eqsys.solve("T[1] = 20; T[2] = T[1] + dT; dT = 5 // açıklama\n{ blok açıklaması\n z = 1 }\nq = 2*T[2]")
    check("dizin ve açıklama", r.values["q"], 50.0)
    r = eqsys.solve("a = g# * 2; b = sigma#*1e8; c = pi")
    check("sabitler", r.values["a"], 19.6133)
    check("örtük tek değişken", eqsys.solve("x*exp(x) = 1").values["x"], 0.5671432904)
    check("örtük sınırlı (negatif kök)", eqsys.solve("x^2 = 4", bounds={"x": (-10, 0)}).values["x"], -2.0)
    r = eqsys.solve("""T=20; V_dot=0.01; L=50; dP=20; eps=0.045e-3
A = pi*D^2/4; V = V_dot/A
Re = rho_l(T)*V*D/mu_l(T); f = f_moody(Re, eps/D)
dP = f*L/D*rho_l(T)*V^2/2/1000""")
    D = r.values["D"]
    rho, mu = F["rho_l"](20), F["mu_l"](20)
    V = 0.01 / (math.pi * D ** 2 / 4)
    check("boru çapı geri yerine koyma", F["f_moody"](rho * V * D / mu, 0.045e-3 / D) * 50 / D * rho * V ** 2 / 2000, 20.0,
          1e-8)
    assert r.units.get("rho") is None and eqsys.solve("h = h_PT(100, 200)").units == {"h": "kJ/kg"}
    for bad, part in (("x = 1\nx = 2", "fazla denklem: 2"), ("x + y = 1", "belirsiz değişken: y"),
                      ("x = foo(2)", "1. satır: bilinmeyen işlev"), ("\n\nx = = 2", "3. satır"),
                      ("x = sqrt(-1 - y^2)\ny = 1", "çözülemedi"), ("x = sin(1, 2)", "1 bağımsız"),
                      ("x = h_PT", "işlev"), ("x = q#", "bilinmeyen sabit"), ("", "Denklem yok"),
                      ("x = __import__('os')", "bilinmeyen işlev"), ("x = (1).real", "izin verilmeyen")):
        try:
            eqsys.solve(bad)
            raise AssertionError(f"hata beklenirdi: {bad!r}")
        except CalcError as e:
            assert part in e.pair[0], (bad, e.pair[0])
    rows = eqsys.parametric("y = x^2 + 1\nx = 5", "x", [0, 1, 2])
    assert [q["y"] for q in rows] == [1.0, 2.0, 5.0], rows                # 'x = 5' satırı taramada atlanır
    rows = eqsys.parametric("y = sqrt(x)", "x", [4, -1])
    assert rows[0]["y"] == 2.0 and isinstance(rows[1], CalcError)
    print("ok   çözücü")

    # -- örnekler ve sayfa
    from temirkapig import solver_page as SP
    for name, text in SP.EXAMPLES:
        g = {"x": 2, "y": 2} if "x^2 + y^2" in text else {}
        r = eqsys.solve(text, g)
        assert r.max_resid < 1e-6, name
    r = eqsys.solve(SP.EXAMPLES[2][1])
    check("Rankine η (10 kPa / 10 MPa / 500 °C)", r.values["eta"], 0.4019, 2e-3)
    check("Rankine x₄", r.values["x[4]"], 0.7934, 2e-3)
    assert SP.units_from_text("D = 0.05   // [m]\nV = 2; h = 3 // [kJ/kg]\nx = 1 // yok") == {"D": "m", "h": "kJ/kg"}

    from PyQt6.QtWidgets import QApplication
    from temirkapig import project, theme
    from temirkapig.config import prefs
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    saved = dict(prefs.data)
    try:
        page = SP.SolverPage()
        page.load_example(SP.EXAMPLES[0][1])
        assert page.result and page.sol.rowCount() == len(page.result.order)
        units = page.units()
        assert units["dP"] == "kPa" and units["D"] == "m", units
        page.load_example(SP.EXAMPLES[2][1])
        units = page.units()
        assert units["h[2]"] == "kJ/kg" and units["P[3]"] == "kPa" and units["h[3]"] == "kJ/kg", units
        page.edit.setPlainText("a = 2\nb = a + c")
        page.solve(force=True)
        assert page.result is None and "belirsiz" in page.status.text() and page.sol.rowCount() == 0
        page.edit.setPlainText("x*exp(x) = y\ny = 3")
        page.solve(force=True)
        page.update_guesses()
        assert abs(page.vinfo["x"]["g"] - page.result.values["x"]) < 1e-12
        page.p_var.setCurrentText("y")
        page.p_from.setText("1")
        page.p_to.setText("5")
        page.p_n.setText("5")
        page.p_out.setText("x")
        page.run_param()
        assert page.ptab.rowCount() == 5 and page.ptab.item(0, 1).text() not in ("", "—")
        assert prefs.get("solver")["text"].startswith("x*exp")
        st = page.state()
        tmp = os.path.join(tempfile.mkdtemp(prefix="tk-solver-"), "s.tmrkpg")
        project.save(tmp, project.dump("beam", {}, {}, "", st))
        back = project.load(tmp)["solver"]
        assert back["text"] == st["text"] and back["param"]["x"] == "y" and "x" in back["vinfo"], back
        page.set_state({"text": "q = 4"})
        assert page.result.values == {"q": 4.0}
        print("ok   çözücü sayfası, parametrik, proje dosyası")
    finally:
        prefs.data.clear()
        prefs.data.update(saved)


if __name__ == "__main__":
    standalone(run)
