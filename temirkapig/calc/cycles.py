"""Termodinamik çevrimler: Rankine (buharlı güç santrali, IAPWS-IF97), Otto / Diesel (hava standardı), Brayton (gaz türbini)."""
import math

from . import steam
from .base import Calc, CalcError, In, Out

K0 = 273.15


def _req(ok, tr, en):
    if not ok:
        raise CalcError(tr, en)


# ---------------------------------------------------------------- Rankine
def _rankine(v):
    pb, pc = v["pb"] / 10, v["pc"] / 1000                       # bar → MPa, kPa → MPa
    _req(0.001 <= pc < pb <= 16.5, "Kazan basıncı yoğuşturucudan büyük, en çok 165 bar olmalı (yoğuşturucu ≥ 1 kPa)",
         "Boiler pressure must exceed condenser pressure, at most 165 bar (condenser ≥ 1 kPa)")
    T3 = v["T3"] + K0
    Tb = steam.tsat(pb)
    _req(T3 > Tb + 0.5, f"Türbin girişi kızgın buhar olmalı: T₃ > {Tb - K0:.1f} °C (doyma)",
         f"Turbine inlet must be superheated: T₃ > {Tb - K0:.1f} °C (saturation)")
    _req(T3 <= 1073.15, "T₃ en çok 800 °C", "T₃ at most 800 °C")
    ett, etp = v["eta_t"], v["eta_p"]
    _req(0 < ett <= 1 and 0 < etp <= 1, "Verimler 0 ile 1 arasında", "Efficiencies between 0 and 1")
    # 1: yoğuşturucu çıkışı (doymuş sıvı)
    T1, h1, hg_c, s1, sg_c, v1, _ = steam.sat(pc)
    # 2: pompa çıkışı
    wp = v1 * (pb - pc) * 1000 / etp                             # kJ/kg
    h2 = h1 + wp
    # 3: türbin girişi
    h3, s3, _ = steam.region2(pb, T3)
    # 4: türbin çıkışı
    _, h4s, _ = steam.state_ps(pc, s3)
    h4 = h3 - ett * (h3 - h4s)
    T4, s4, x4 = steam.state_ph(pc, h4)
    wt = h3 - h4
    wnet = wt - wp
    qin = h3 - h2
    eta = wnet / qin
    m = v["P"] * 1000 / wnet                                     # MW → kg/s
    T2 = T1 + (h2 - h1) / 4.18                                   # yaklaşık (çizim için)
    s2 = s1 + (h2 - h1 - v1 * (pb - pc) * 1000) / T1
    return {"T1": T1 - K0, "h1": h1, "s1": s1, "T2": T2 - K0, "h2": h2, "s2": s2, "Tb": Tb - K0, "h3": h3, "s3": s3,
            "h4": h4, "s4": s4, "T4": T4 - K0, "x4": x4 if x4 is not None else 1.0, "wp": wp, "wt": wt, "wnet": wnet,
            "qin": qin, "qout": h4 - h1, "eta": eta, "eta_c": 1 - T1 / T3, "bwr": wp / wt, "m": m,
            "Qin": m * qin / 1000, "Qout": m * (h4 - h1) / 1000, "sup4": x4 is None}


RANKINE = Calc(
    id="rankine", module="thermo",
    name=("Rankine çevrimi", "Rankine cycle"),
    desc=("Buharlı güç santrali: pompa, kazan, kızdırıcı, türbin, yoğuşturucu. Su özellikleri IAPWS-IF97; T–s diyagramı.",
          "Steam power plant: pump, boiler, superheater, turbine, condenser. Water properties IAPWS-IF97; T–s diagram."),
    inputs=[
        In("pb", "p_k", ("kazan basıncı", "boiler pressure"), "bar", 80, 0.1, 165, 1, 5),
        In("T3", "T₃", ("türbin giriş sıcaklığı", "turbine inlet temperature"), "°C", 500, 50, 800, 1, 10),
        In("pc", "p_y", ("yoğuşturucu basıncı", "condenser pressure"), "kPa", 10, 1, 1000, 2, 1),
        In("eta_t", "η_T", ("türbin izantropik verimi", "turbine isentropic efficiency"), "", 0.85, 0.1, 1, 3, 0.01),
        In("eta_p", "η_P", ("pompa izantropik verimi", "pump isentropic efficiency"), "", 0.80, 0.1, 1, 3, 0.01),
        In("P", "P_net", ("net güç", "net power"), "MW", 10, 0.001, 2000, 3, 1),
    ],
    outputs=[
        Out("h1", "h₁", ("pompa girişi (doymuş sıvı)", "pump inlet (saturated liquid)"), "kJ/kg", "h_f(p_y)"),
        Out("h2", "h₂", ("pompa çıkışı", "pump outlet"), "kJ/kg", "h₁ + v₁·Δp / η_P"),
        Out("h3", "h₃", ("türbin girişi", "turbine inlet"), "kJ/kg", "IF97 bölge 2 (p_k, T₃)"),
        Out("h4", "h₄", ("türbin çıkışı", "turbine outlet"), "kJ/kg", "h₃ − η_T·(h₃ − h₄s)"),
        Out("x4", "x₄", ("türbin çıkışı kuruluk derecesi", "turbine exit quality"), "", "(h₄ − h_f) / h_fg"),
        Out("Tb", "T_d", ("kazanda doyma sıcaklığı", "boiler saturation temperature"), "°C", "T_s(p_k)"),
        Out("wp", "w_P", ("pompa işi", "pump work"), "kJ/kg", "h₂ − h₁"),
        Out("wt", "w_T", ("türbin işi", "turbine work"), "kJ/kg", "h₃ − h₄"),
        Out("wnet", "w_net", ("net iş", "net work"), "kJ/kg", "w_T − w_P"),
        Out("qin", "q_g", ("verilen ısı", "heat added"), "kJ/kg", "h₃ − h₂"),
        Out("eta", "η", ("ısıl verim", "thermal efficiency"), "", "w_net / q_g"),
        Out("eta_c", "η_C", ("aynı sıcaklıklarda Carnot", "Carnot between same temperatures"), "", "1 − T₁ / T₃"),
        Out("bwr", "r_gi", ("geri iş oranı", "back work ratio"), "", "w_P / w_T"),
        Out("m", "ṁ", ("buhar debisi", "steam flow rate"), "kg/s", "P_net / w_net"),
        Out("Qin", "Q̇_g", ("kazan ısıl gücü", "boiler heat rate"), "MW", "ṁ·q_g"),
        Out("Qout", "Q̇_ç", ("yoğuşturucuda atılan ısı", "condenser heat rejection"), "MW", "ṁ·(h₄ − h₁)"),
    ],
    fn=_rankine,
)


# ---------------------------------------------------------------- Otto / Diesel
ENGINES = ((1, ("Otto (benzinli)", "Otto (spark ignition)")), (2, ("Diesel", "Diesel")))


def _otto(v):
    mode = round(v["mode"])
    r, k, cp = v["r"], v["k"], v["cp"]
    _req(r > 1 and k > 1 and cp > 0, "Sıkıştırma oranı ve k birden büyük olmalı", "Compression ratio and k must exceed 1")
    cv = cp / k
    Rg = cp - cv
    T1, p1 = v["T1"] + K0, v["p1"] * 100                          # K, kPa
    v1 = Rg * T1 / p1
    v2 = v1 / r
    T2 = T1 * r ** (k - 1)
    p2 = p1 * r ** k
    q = v["qin"]
    if mode == 1:
        T3 = T2 + q / cv
        p3 = p2 * T3 / T2
        v3 = v2
        rc = 1.0
        T4 = T3 / r ** (k - 1)
        eta = 1 - 1 / r ** (k - 1)
    else:
        T3 = T2 + q / cp
        rc = T3 / T2
        _req(rc < r, "Kesme oranı sıkıştırma oranını aşıyor: q_g çok büyük", "Cut-off ratio exceeds compression ratio: q_in too large")
        p3 = p2
        v3 = v2 * rc
        T4 = T3 * (v3 / v1) ** (k - 1)
        eta = 1 - (rc ** k - 1) / (k * r ** (k - 1) * (rc - 1))
    p4 = p1 * T4 / T1
    qout = cv * (T4 - T1)
    wnet = q - qout
    mep = wnet / (v1 - v2)
    return {"v1": v1, "v2": v2, "v3": v3, "T2": T2 - K0, "p2": p2 / 100, "T3": T3 - K0, "p3": p3 / 100, "T4": T4 - K0,
            "p4": p4 / 100, "rc": rc, "qout": qout, "wnet": wnet, "eta": eta, "mep": mep / 100,
            "eta_c": 1 - T1 / T3}


OTTO = Calc(
    id="otto_diesel", module="thermo",
    name=("Otto ve Diesel çevrimi", "Otto and Diesel cycles"),
    desc=("Hava standardı içten yanmalı motor çevrimi: izantropik sıkıştırma, sabit hacimde (Otto) ya da sabit basınçta "
          "(Diesel) ısı verme, izantropik genişleme. p–v diyagramı, ortalama efektif basınç.",
          "Air-standard internal combustion cycle: isentropic compression, heat addition at constant volume (Otto) or "
          "constant pressure (Diesel), isentropic expansion. p–v diagram, mean effective pressure."),
    inputs=[
        In("mode", "", ("çevrim", "cycle"), "", 1, 1, 2, 0, 1, ENGINES),
        In("r", "ε", ("sıkıştırma oranı", "compression ratio"), "", 9, 1.1, 30, 2, 0.5),
        In("T1", "T₁", ("emme sıcaklığı", "intake temperature"), "°C", 27, -50, 200, 1, 5),
        In("p1", "p₁", ("emme basıncı", "intake pressure"), "bar", 1.0, 0.1, 5, 3, 0.05),
        In("qin", "q_g", ("verilen ısı", "heat added"), "kJ/kg", 800, 1, 5000, 1, 50),
        In("k", "k", ("özgül ısılar oranı", "specific heat ratio"), "", 1.4, 1.01, 1.7, 3, 0.01),
        In("cp", "c_p", ("sabit basınçta özgül ısı", "specific heat at constant pressure"), "kJ/(kg·K)", 1.005, 0.1, 20, 3, 0.01),
    ],
    outputs=[
        Out("T2", "T₂", ("sıkıştırma sonu sıcaklığı", "end of compression temperature"), "°C", "T₁·ε^(k−1)"),
        Out("p2", "p₂", ("sıkıştırma sonu basıncı", "end of compression pressure"), "bar", "p₁·ε^k"),
        Out("T3", "T₃", ("en yüksek sıcaklık", "peak temperature"), "°C", "Otto: T₂ + q/c_v · Diesel: T₂ + q/c_p"),
        Out("p3", "p₃", ("en yüksek basınç", "peak pressure"), "bar", "Otto: p₂·T₃/T₂ · Diesel: p₂"),
        Out("rc", "ρ", ("kesme (ön genişleme) oranı", "cut-off ratio"), "", "v₃ / v₂ = T₃ / T₂"),
        Out("T4", "T₄", ("genişleme sonu sıcaklığı", "end of expansion temperature"), "°C", "T₃·(v₃/v₁)^(k−1)"),
        Out("p4", "p₄", ("genişleme sonu basıncı", "end of expansion pressure"), "bar", "p₁·T₄/T₁"),
        Out("wnet", "w_net", ("net iş", "net work"), "kJ/kg", "q_g − c_v·(T₄ − T₁)"),
        Out("eta", "η", ("ısıl verim", "thermal efficiency"), "", "Otto: 1 − 1/ε^(k−1)"),
        Out("mep", "p_e", ("ortalama efektif basınç", "mean effective pressure"), "bar", "w_net / (v₁ − v₂)"),
        Out("eta_c", "η_C", ("aynı sıcaklıklarda Carnot", "Carnot between same temperatures"), "", "1 − T₁ / T₃"),
    ],
    fn=_otto,
)


# ---------------------------------------------------------------- Brayton
def _brayton(v):
    rp, k, cp = v["rp"], v["k"], v["cp"]
    _req(rp > 1 and k > 1, "Basınç oranı ve k birden büyük olmalı", "Pressure ratio and k must exceed 1")
    ec, et, ep = v["eta_c"], v["eta_t"], v["eps"]
    _req(0 < ec <= 1 and 0 < et <= 1 and 0 <= ep < 1, "Verimler 0–1, rejeneratör etkinliği 0 ≤ ε < 1",
         "Efficiencies 0–1, regenerator effectiveness 0 ≤ ε < 1")
    T1, T3 = v["T1"] + K0, v["T3"] + K0
    a = rp ** ((k - 1) / k)
    T2 = T1 + T1 * (a - 1) / ec
    T4 = T3 - et * T3 * (1 - 1 / a)
    _req(T3 > T2, "Türbin girişi kompresör çıkışından sıcak olmalı", "Turbine inlet must be hotter than compressor exit")
    wc, wt = cp * (T2 - T1), cp * (T3 - T4)
    wnet = wt - wc
    _req(wnet > 0, "Net iş negatif: T₃'ü artırın ya da basınç oranını düşürün",
         "Negative net work: raise T₃ or lower the pressure ratio")
    T5 = T2 + ep * (T4 - T2) if T4 > T2 else T2                 # rejeneratörden sonra yanma odasına giriş
    qin = cp * (T3 - T5)
    eta = wnet / qin
    m = v["P"] * 1000 / wnet
    rp_opt = (T3 / T1) ** (k / (2 * (k - 1)))                   # ideal: en büyük net iş
    s = lambda T, p: cp * math.log(T / T1) - (cp - cp / k) * math.log(p)
    return {"T2": T2 - K0, "T4": T4 - K0, "T5": T5 - K0, "wc": wc, "wt": wt, "wnet": wnet, "bwr": wc / wt, "qin": qin,
            "eta": eta, "eta_i": 1 - 1 / a, "m": m, "rp_opt": rp_opt, "Qin": m * qin / 1000,
            "s2": s(T2, rp), "s3": s(T3, rp), "s4": s(T4, 1.0), "regen": ep > 0 and T4 > T2}


BRAYTON = Calc(
    id="brayton", module="thermo",
    name=("Brayton çevrimi (gaz türbini)", "Brayton cycle (gas turbine)"),
    desc=("Kompresör, yanma odası, türbin; kayıplı sıkıştırma ve genişleme, isteğe bağlı rejeneratör. T–s diyagramı.",
          "Compressor, combustor, turbine with losses and an optional regenerator. T–s diagram."),
    inputs=[
        In("rp", "r_p", ("basınç oranı", "pressure ratio"), "", 10, 1.1, 60, 2, 1),
        In("T1", "T₁", ("kompresör girişi", "compressor inlet"), "°C", 15, -60, 200, 1, 5),
        In("T3", "T₃", ("türbin giriş sıcaklığı", "turbine inlet temperature"), "°C", 1100, 100, 1800, 1, 25),
        In("eta_c", "η_K", ("kompresör verimi", "compressor efficiency"), "", 0.85, 0.1, 1, 3, 0.01),
        In("eta_t", "η_T", ("türbin verimi", "turbine efficiency"), "", 0.88, 0.1, 1, 3, 0.01),
        In("eps", "ε_r", ("rejeneratör etkinliği (0: yok)", "regenerator effectiveness (0: none)"), "", 0, 0, 0.99, 2, 0.05),
        In("k", "k", ("özgül ısılar oranı", "specific heat ratio"), "", 1.4, 1.01, 1.7, 3, 0.01),
        In("cp", "c_p", ("özgül ısı", "specific heat"), "kJ/(kg·K)", 1.005, 0.1, 20, 3, 0.01),
        In("P", "P_net", ("net güç", "net power"), "MW", 5, 0.001, 1000, 3, 0.5),
    ],
    outputs=[
        Out("T2", "T₂", ("kompresör çıkışı", "compressor exit"), "°C", "T₁ + T₁·(r_p^((k−1)/k) − 1)/η_K"),
        Out("T4", "T₄", ("türbin çıkışı", "turbine exit"), "°C", "T₃ − η_T·T₃·(1 − r_p^(−(k−1)/k))"),
        Out("T5", "T₅", ("yanma odası girişi", "combustor inlet"), "°C", "T₂ + ε_r·(T₄ − T₂)"),
        Out("wc", "w_K", ("kompresör işi", "compressor work"), "kJ/kg", "c_p·(T₂ − T₁)"),
        Out("wt", "w_T", ("türbin işi", "turbine work"), "kJ/kg", "c_p·(T₃ − T₄)"),
        Out("wnet", "w_net", ("net iş", "net work"), "kJ/kg", "w_T − w_K"),
        Out("bwr", "r_gi", ("geri iş oranı", "back work ratio"), "", "w_K / w_T"),
        Out("qin", "q_g", ("verilen ısı", "heat added"), "kJ/kg", "c_p·(T₃ − T₅)"),
        Out("eta", "η", ("ısıl verim", "thermal efficiency"), "", "w_net / q_g"),
        Out("eta_i", "η_i", ("ideal Brayton verimi", "ideal Brayton efficiency"), "", "1 − r_p^(−(k−1)/k)"),
        Out("rp_opt", "r_p,opt", ("en büyük net iş için basınç oranı (ideal)", "pressure ratio for maximum net work (ideal)"),
            "", "(T₃/T₁)^(k/(2(k−1)))"),
        Out("m", "ṁ", ("hava debisi", "air flow rate"), "kg/s", "P_net / w_net"),
        Out("Qin", "Q̇_g", ("yakıt ısıl gücü", "fuel heat rate"), "MW", "ṁ·q_g"),
    ],
    fn=_brayton,
)

CALCS = [RANKINE, OTTO, BRAYTON]
