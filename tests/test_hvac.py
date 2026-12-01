"""Isıtma, soğutma ve klima (module="hvac"): elle doğrulanmış sonuçlar, sınır durumlar, CalcError beklenen girdiler,
uygunluk denetimleri ve her seçmeli girdinin her seçeneğinde hesap + 2B çizim (her numaralı parça çizimde)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402,F401

IDS = ("heat_load", "cooling_load", "panel_radiator", "floor_heating", "circ_pump", "heat_pump", "solar_thermal")


def _err(c, v):
    from temirkapig.calc.base import CalcError
    try:
        c.run(v)
    except CalcError:
        return
    raise AssertionError(f"{c.id}: CalcError bekleniyordu {v}")


def run(check):
    from temirkapig import calc
    from temirkapig.calc import checks
    from temirkapig.calc import hvac as HV
    B = calc.BY_ID

    # -- bina ısı kaybı: elle EN 12831 basitleştirilmiş
    r = B["heat_load"].run({"city": 7})                           # Erzurum −21 °C → ΔT = 41 K
    H = 0.6 * 110 + 1.8 * 18 + 0.8 * 0.4 * 100 + 0.5 * 0.6 * 100 + 0.1 * 328
    check("ısı kaybı Erzurum Φ_HL", r["PHL"], (H * 41 + 0.34 * 135 * 41) / 1000)
    check("ısı kaybı Erzurum ΔT", r["DT"], 41)
    r = B["heat_load"].run({"city": 0, "To": -5, "zone": 2, "Ti": 22})
    check("ısı kaybı elle T_e", r["DT"], 27)
    r = B["heat_load"].run({"dhw": 0, "Af": 1000, "Aw": 1100, "Ag": 180, "Ar": 1000, "Afl": 1000})
    assert r["Qstd"] >= r["Qk"] and r["Qstd"] in HV.BOILERS, r["Qstd"]
    _err(B["heat_load"], {"Ti": -15})
    _err(B["heat_load"], {"Aw": 0, "Ag": 0, "Ar": 0, "Afl": 0})
    v = dict(B["heat_load"].defaults(), Uw=2.0, Ug=5.0, Ur=2.0, Ufl=2.0)
    assert checks.worst(checks.run(B["heat_load"], v, B["heat_load"].run(v))) == checks.BAD
    print("ok   bina ısı kaybı")

    # -- soğutma yükü
    r = B["cooling_load"].run({})
    check("soğutma BTU = W·3,412", r["btu"], r["Q"] * 1000 * 3.412142)
    check("soğutma Q_d + Q_g", r["Qs"] + r["Qlat"], r["Q"])
    pv = 0.5 * 611.2 * math.exp(17.62 * 24 / (243.12 + 24))
    check("iç nem oranı (Magnus)", r["Wi"], 0.622 * pv / (101325 - pv))
    r = B["cooling_load"].run({"np": 60, "Af": 120, "Aw": 30, "Ag": 20, "equip": 3000})
    assert r["nu"] >= 1 and r["std"] * r["nu"] >= r["btu"], (r["std"], r["nu"], r["btu"])
    _err(B["cooling_load"], {"To": 20})
    _err(B["cooling_load"], {"RHo": 100})
    print("ok   soğutma yükü")

    # -- panel radyatör
    r = B["panel_radiator"].run({"kind": 5, "Q": 1000})          # alüminyum dilim 120 W, n = 1,33
    q = 120 * (15 / math.log(50 / 35) / 50) ** 1.33
    check("dilim gücü", r["q"], q)
    check("dilim sayısı", r["N"], math.ceil(1000 / q))
    r = B["panel_radiator"].run({"Tf": 75, "Tr": 65, "Ti": 20, "mount": 1.0})
    check("EN 442 anma: ΔT_ln(75/65/20)", r["dT"], 10 / math.log(55 / 45))
    r = B["panel_radiator"].run({"Q": 8000})
    assert r["N"] >= 2 and r["Lstd"] <= 3000, r
    _err(B["panel_radiator"], {"Tr": 75})
    _err(B["panel_radiator"], {"Ti": 60})
    print("ok   panel radyatör")

    # -- yerden ısıtma
    r = B["floor_heating"].run({"R": 0.0, "T": 100, "D": 20, "su": 45, "lamE": 1.0})
    aB = (1 / 10.8 + 0.045) / (1 / 10.8 + 0.045 + 0)
    check("EN 1264 K_H (R = 0, T = 0,1, D = 20, s_u = 45, λ = 1)", r["KH"], 6.7 * aB * 1.23 ** (1 - 0.1 / 0.075))
    check("EN 1264 dönüş sıcaklığı", r["tR"], 20 + 5 / (math.exp(5 / r["dH"]) - 1))
    r = B["floor_heating"].run({"Q": 2600})                        # 130 W/m² > q_G
    assert checks.worst(checks.run(B["floor_heating"], dict(B["floor_heating"].defaults(), Q=2600), r)) == checks.BAD
    r = B["floor_heating"].run({"room": 2, "Ti": 24, "Q": 2000})
    check("banyo q_G (33 / 24 °C)", r["qG"], 8.92 * 9 ** 1.1)
    _err(B["floor_heating"], {"Ti": 30, "room": 1})
    _err(B["floor_heating"], {"lc": 50})
    print("ok   yerden ısıtma")

    # -- sirkülasyon pompası ve genleşme tankı
    r = B["circ_pump"].run({"dn": 32})
    check("DN 32 iç çap", r["di"], 36.0)
    check("H = Δp/ρg", r["H"], r["dp"] * 1000 / (r["rho"] * 9.80665))
    p = r["pdata"]
    check("çalışma noktası pompa eğrisinde", r["Hop"], p[1] * (1 - (r["Qop"] / p[2]) ** 2))
    r = B["circ_pump"].run({"Q": 400, "dT": 20, "L": 200})
    assert r["DN"] >= 65 and r["w"] <= 1.0 and r["R"] <= 150, (r["DN"], r["w"], r["R"])
    r = B["circ_pump"].run({"emit": 3, "Q": 10})
    check("yerden ısıtma su hacmi 20 L/kW", r["VA"], 200)
    _err(B["circ_pump"], {"Hst": 30, "psv": 3})
    r = B["circ_pump"].run({"dn": 15})                            # seriyi aşar: tasarım noktasından geçen in-line pompa
    assert not r["wet"] and abs(r["Hop"] - r["H"]) < 1e-9 and abs(r["Qop"] - r["Vh"]) < 1e-9, r["pump"]
    print("ok   sirkülasyon pompası")

    # -- ısı pompası
    r = B["heat_pump"].run({"mode": 2, "Ts": 0, "Qr": 12})
    check("toprak kaynaklı COP_A (B0/W35)", r["copr"], 0.55 * 313.15 / (313.15 - 265.15))
    check("toprak kaynaklı iki değerlilik", r["Tbn"], 16 - 12 / (10 / 26))
    assert isinstance(r["Tb"], tuple), r["Tb"]                     # 12 kW sabit kapasite −10 °C'de yeter
    r = B["heat_pump"].run({"clim": 2})
    check("sıcak iklim bin saatleri toplamı", sum(h for _t, h in HV.BINS[2]), 3590)
    check("ortalama iklim bin saatleri toplamı", sum(h for _t, h in HV.BINS[1]), 4910)
    r = B["heat_pump"].run({"pel": 100})
    assert isinstance(r["pb"], tuple)
    _err(B["heat_pump"], {"eta": 0.95})
    _err(B["heat_pump"], {"Tco": 5, "Tch": 25, "mode": 2})
    print("ok   ısı pompası")

    # -- güneşli su ısıtıcı
    # güney yönü için sayısal R_b, Duffie–Beckman kapalı biçimiyle aynı olmalı
    lat, n, tilt = 39.9, 17, 40
    ph, b = math.radians(lat), math.radians(tilt)
    dec = math.radians(23.45 * math.sin(math.radians(360 * (284 + n) / 365)))
    ws = math.acos(-math.tan(ph) * math.tan(dec))
    wsp = min(ws, math.acos(-math.tan(ph - b) * math.tan(dec)))
    Rb = ((math.cos(ph - b) * math.cos(dec) * math.sin(wsp) + wsp * math.sin(ph - b) * math.sin(dec))
          / (math.cos(ph) * math.cos(dec) * math.sin(ws) + ws * math.sin(ph) * math.sin(dec)))
    H0 = (24 * 3600 * 1367 / math.pi * (1 + 0.033 * math.cos(math.radians(360 * n / 365)))
          * (math.cos(ph) * math.cos(dec) * math.sin(ws) + ws * math.sin(ph) * math.sin(dec))) / 3.6e6
    KT = 1.9 / H0
    fd = 1.391 - 3.560 * KT + 4.189 * KT ** 2 - 2.137 * KT ** 3
    want = 1.9 * (1 - fd) * Rb + 1.9 * fd * (1 + math.cos(b)) / 2 + 1.9 * 0.2 * (1 - math.cos(b)) / 2
    check("Ocak eğik yüzey ışınımı (Ankara, 40°)", HV._sun_month(lat, 1.9, n, tilt, 0), want, 2e-3)
    check("yatay yüzeyde H_T = H", HV._sun_month(lat, 5.0, 162, 0, 0), 5.0, 2e-3)
    check("f-chart X = 0, Y = 1", HV.fchart(0, 1), 1.029 - 0.245 + 0.0215)
    v = dict(calc.BY_ID["solar_thermal"].defaults())
    r = B["solar_thermal"].run({"ft": 50})
    assert r["Areq"] <= r["A"] and abs(HV._annual_f(dict(v, ft=50), r["Areq"], r["Vs"])[0] - 0.5) < 1e-3
    rw = B["solar_thermal"].run({"size": 2, "npan": 2, "azim": 90})
    rs = B["solar_thermal"].run({"size": 2, "npan": 2, "azim": 0})
    assert rw["Ht"] < rs["Ht"] and rw["f"] < rs["f"], (rw["Ht"], rs["Ht"])
    _err(B["solar_thermal"], {"Tw": 14, "Tcw": 12})
    _err(B["solar_thermal"], {"ft": 99})
    print("ok   güneşli su ısıtıcı")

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
