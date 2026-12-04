"""Elektronik (module="electronics"): elle hesaplanan sonuçlar (formül testte yeniden yazılır), E serileri, yön
denetimleri ve her seçenekte hesap + denetim + 2B çizim."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401

IDS = ("led_resistor", "divider", "rc_filter", "opamp", "timer555", "linear_reg", "dcdc", "pcb_trace", "battery_life",
       "mosfet_loss")


def run(check):
    from temirkapig import calc
    from temirkapig.calc import electronics as EL
    B = calc.BY_ID

    # -- E serileri: on yılda 12 / 24 / 96 değer, artan
    for n in (12, 24, 96):
        s = EL.SERIES[n]
        assert len(s) == n and all(a < b for a, b in zip(s, s[1:])) and s[0] == 1.0, n
    check("E24'te en yakın (4,8 kΩ → 4,7 kΩ)", EL.std(4800, 24), 4700)
    print("ok   E12 / E24 / E96 serileri")

    r = B["led_resistor"].run({"Vs": 5, "Vf": 2, "If": 20, "n": 1})
    check("LED direnci (V_s − V_f)/I_f", r["Rc"], 150)
    check("direnç gücü I²R", r["P"], 0.02 ** 2 * r["R"] * 1000)

    r = B["divider"].run({})
    check("bölücü V_çıkış", r["Vout"], 12 * r["R2"] / (r["R1"] + r["R2"]))
    check("Thevenin direnci R₁∥R₂", r["Rth"], r["R1"] * r["R2"] / (r["R1"] + r["R2"]))

    r = B["rc_filter"].run({})
    fc = 1 / (2 * math.pi * 1000 * 100e-9)
    check("RC kesim frekansı", r["fc"], fc)
    check("RC kazanç |H|", r["H"], 1 / math.sqrt(1 + (1000 / fc) ** 2))
    check("RC faz", r["phi"], -math.degrees(math.atan(1000 / fc)))
    check("kazanç dB", r["G"], 20 * math.log10(r["H"]))

    r = B["opamp"].run({})
    check("evirici kazanç", r["Ga"], -r["Rf"] / 10)
    check("gürültü kazancı 1 + R_f/R₁", r["NG"], 1 + r["Rf"] / 10)
    check("bant genişliği GBW/NG", r["BW"], 1000 / r["NG"])
    check("tam güç bant genişliği SR/(2πV_p)", r["fp"], 0.5e6 / (2 * math.pi * abs(r["Vo"])) / 1000)

    r = B["timer555"].run({})
    th, tl = 0.693 * (r["R1"] + r["R2"]) * 1e3 * 100e-9, 0.693 * r["R2"] * 1e3 * 100e-9
    check("555 t_H", r["th"], th * 1e3, 2e-3)
    check("555 t_L", r["tl"], tl * 1e3, 2e-3)
    check("555 frekans", r["f"], 1 / (th + tl), 2e-3)

    r = B["linear_reg"].run({})
    P = (12 - 5) * 0.5 + 12 * 0.005
    check("regülatör kaybı", r["P"], P)
    check("eklem sıcaklığı", r["Tj"], 40 + P * (5 + 0.5 + 10))

    r = B["dcdc"].run({})
    Dmin = 5 / (14 * 0.9)
    check("buck D_min", r["Dmin"], Dmin * 100)
    check("buck L", r["Lreq"], (14 - 5) * Dmin / (500e3 * 0.3 * 2) * 1e6)
    check("tepe akım", r["Ipk"], 2 + r["dI"] / 2)

    r = B["pcb_trace"].run({})
    A = (2 / (0.048 * 10 ** 0.44)) ** (1 / 0.725)
    check("IPC-2221 dış katman kesit (mil²)", r["A"], A)
    check("iz genişliği (1 oz = 1,378 mil)", r["wmil"], A / 1.378, 2e-3)

    r = B["battery_life"].run({})
    Iavg = (20 * 0.5 + 120 * 0.1) / 60 + 0.010
    check("ortalama akım", r["Iavg"], Iavg)
    check("kullanılabilir kapasite", r["Cuse"], 1600)
    assert r["life_h"] < r["Cuse"] / Iavg                          # kendi kendine boşalma ömrü kısaltır

    r = B["mosfet_loss"].run({})
    check("MOSFET I_rms", r["Irms"], 5 * math.sqrt(0.5))
    check("iletim kaybı", r["Pc"], 12.5 * 0.010 * 1.5)
    check("anahtarlama kaybı", r["Psw"], 0.5 * 24 * 5 * 40e-9 * 100e3)
    check("C_oss kaybı", r["Pq"], 0.5 * 500e-12 * 24 ** 2 * 100e3)
    check("eklem sıcaklığı", r["Tj"], 40 + r["P"] * 40)

    n = sweep(IDS)
    print(f"ok   {n} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in IDS])


if __name__ == "__main__":
    standalone(run)
