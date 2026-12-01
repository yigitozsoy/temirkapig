"""Elektrik makineleri (module="emach", bölüm "elec"): üç fazlı asenkron motor (anma değerleri, yol verme, Kloss
moment–devir eğrisi, IEC 60034-30-1 verim sınıfı), dağıtım transformatörü (verim, regülasyon, kısa devre akımı,
AB 548/2014 kayıp sınırları), dizel jeneratör gücü seçimi (sürekli yük + en büyük motorun kalkışı)."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

SQ3 = math.sqrt(3)

# ================================================================ asenkron motor
# IEC 60034-30-1:2014, 50 Hz, en küçük verim %: güç kW -> {IE sınıfı: (2 kutup, 4 kutup, 6 kutup)}
_IE_P = (0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90, 110, 132, 160, 200)
_IE = {
    1: ((72.1, 72.1, 70.0), (75.0, 75.0, 72.9), (77.2, 77.2, 75.2), (79.7, 79.7, 77.7), (81.5, 81.5, 79.7),
        (83.1, 83.1, 81.4), (84.7, 84.7, 83.1), (86.0, 86.0, 84.7), (87.6, 87.6, 86.4), (88.7, 88.7, 87.7),
        (89.3, 89.3, 88.6), (89.9, 89.9, 89.2), (90.7, 90.7, 90.2), (91.2, 91.2, 90.8), (91.7, 91.7, 91.4),
        (92.1, 92.1, 91.9), (92.7, 92.7, 92.6), (93.0, 93.0, 92.9), (93.3, 93.3, 93.3), (93.5, 93.5, 93.5),
        (93.8, 93.8, 93.8), (94.0, 94.0, 94.0)),
    2: ((77.4, 79.6, 75.9), (79.6, 81.4, 78.1), (81.3, 82.8, 79.8), (83.2, 84.3, 81.8), (84.6, 85.5, 83.3),
        (85.8, 86.6, 84.6), (87.0, 87.7, 86.0), (88.1, 88.7, 87.2), (89.4, 89.8, 88.7), (90.3, 90.6, 89.7),
        (90.9, 91.2, 90.4), (91.3, 91.6, 90.9), (92.0, 92.3, 91.7), (92.5, 92.7, 92.2), (92.9, 93.1, 92.7),
        (93.2, 93.5, 93.1), (93.8, 94.0, 93.7), (94.1, 94.2, 94.0), (94.3, 94.5, 94.3), (94.6, 94.7, 94.6),
        (94.8, 94.9, 94.8), (95.0, 95.1, 95.0)),
    3: ((80.7, 82.5, 78.9), (82.7, 84.1, 81.0), (84.2, 85.3, 82.5), (85.9, 86.7, 84.3), (87.1, 87.7, 85.6),
        (88.1, 88.6, 86.8), (89.2, 89.6, 88.0), (90.1, 90.4, 89.1), (91.2, 91.4, 90.3), (91.9, 92.1, 91.2),
        (92.4, 92.6, 91.7), (92.7, 93.0, 92.2), (93.3, 93.6, 92.9), (93.7, 93.9, 93.3), (94.0, 94.2, 93.7),
        (94.3, 94.6, 94.1), (94.7, 95.0, 94.6), (95.0, 95.2, 94.9), (95.2, 95.4, 95.1), (95.4, 95.6, 95.4),
        (95.6, 95.8, 95.6), (95.8, 96.0, 95.8)),
    4: ((83.5, 85.7, 82.7), (85.2, 87.2, 84.5), (86.5, 88.2, 85.9), (88.0, 89.5, 87.4), (89.1, 90.4, 88.6),
        (90.0, 91.1, 89.5), (90.9, 91.9, 90.5), (91.7, 92.6, 91.3), (92.6, 93.3, 92.3), (93.3, 93.9, 92.9),
        (93.7, 94.2, 93.4), (94.0, 94.5, 93.7), (94.5, 94.9, 94.2), (94.8, 95.2, 94.5), (95.0, 95.4, 94.8),
        (95.3, 95.7, 95.1), (95.6, 96.0, 95.4), (95.8, 96.1, 95.6), (96.0, 96.3, 95.8), (96.2, 96.4, 96.0),
        (96.3, 96.6, 96.2), (96.5, 96.7, 96.3)),
}
# standart motor güçleri (IEC 60072), kW
MOTOR_KW = (0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90, 110, 132, 160,
            200, 250, 315, 355, 400, 450, 500)


def ie_limit(cls, P, poles):
    """IEC 60034-30-1 en küçük verim (%), ara güçte log P üzerinde doğrusal ara değer; tablo dışında None."""
    col = {2: 0, 4: 1, 6: 2}.get(int(poles))
    if col is None or P < _IE_P[0] - 1e-9:
        return None
    tab = _IE[cls]
    if P >= _IE_P[-1]:
        return tab[-1][col]
    for i in range(len(_IE_P) - 1):
        p0, p1 = _IE_P[i], _IE_P[i + 1]
        if p0 <= P <= p1:
            t = (math.log10(P) - math.log10(p0)) / (math.log10(p1) - math.log10(p0))
            return tab[i][col] + t * (tab[i + 1][col] - tab[i][col])
    return None


def ie_class(eta, P, poles):
    if ie_limit(1, P, poles) is None:
        return 0
    return max((c for c in (1, 2, 3, 4) if eta >= ie_limit(c, P, poles) - 1e-9), default=0)


def kloss(s, sk, Mk):
    """Kloss: M = 2·M_k / (s/s_k + s_k/s)."""
    return 0.0 if s <= 0 else 2 * Mk / (s / sk + sk / s)


def _motor(v):
    P, U, f, p = v["P"], v["U"], v["f"], int(round(v["p"]))
    n, eta, cos = v["n"], v["eta"] / 100, v["cos"]
    if min(P, U, f, n) <= 0 or not (0 < eta < 1) or not (0 < cos <= 1):
        raise CalcError("Güç, gerilim, frekans, devir pozitif; verim ve cos φ 0–1 arasında olmalı",
                        "Power, voltage, frequency, speed positive; efficiency and cos φ between 0 and 1")
    ns = 120 * f / p
    if n >= ns:
        raise CalcError(f"Anma devri senkron devirden ({ns:.0f} d/dk) küçük olmalı",
                        f"Rated speed must be below synchronous speed ({ns:.0f} rpm)")
    s = (ns - n) / ns
    Mn = P * 1000 / (2 * math.pi * n / 60)
    P1 = P / eta
    In_ = P1 * 1000 / (SQ3 * U * cos)
    m = v["kK"]
    if m <= 1:
        raise CalcError("Devrilme momenti anma momentinden büyük olmalı (M_k/M_n > 1)",
                        "Breakdown torque must exceed rated torque (M_k/M_n > 1)")
    sk = s * (m + math.sqrt(m * m - 1))
    cls = ie_class(v["eta"], P, p)
    if cls == 0:
        ie = (("tablo dışı (< 0,75 kW ya da 8 kutup)", "outside table (< 0.75 kW or 8 poles)")
              if ie_limit(1, P, p) is None else ("IE1 altı", "below IE1"))
    else:
        ie = (f"IE{cls}", f"IE{cls}")
    ie3 = ie_limit(3, P, p)
    Ma = v["kA"] * Mn
    return {"ns": ns, "s": 100 * s, "Mn": Mn, "P1": P1, "Pv": P1 - P, "In": In_, "Ik": v["kI"] * In_,
            "IkY": v["kI"] * In_ / 3, "Ma": Ma, "MaY": Ma / 3, "ML": v["kL"] * Mn, "Mk": m * Mn, "sk": 100 * sk,
            "nk": ns * (1 - min(sk, 1)), "ie": ie,
            "ie3": ie3 if ie3 is not None else ("tablo dışı", "outside table")}


MOTOR = Calc(
    id="induction_motor", module="emach",
    name=("Asenkron motor", "Induction motor"),
    desc=("Üç fazlı sincap kafesli asenkron motorun etiket değerlerinden: senkron devir, kayma, anma momenti, şebekeden "
          "çekilen güç ve anma akımı, doğrudan (DOL) ve yıldız-üçgen yol vermede kalkış akımı ve momenti, devrilme "
          "kayması (Kloss), IEC 60034-30-1 verim sınıfı. Moment–devir eğrisi Kloss bağıntısıyla çizilir (kalkış bölgesi "
          "için yaklaşık; kalkış momenti katalogdan). Yıldız-üçgen için motor 400 V şebekede üçgen (400/690 V) olmalıdır.",
          "From the nameplate of a three-phase squirrel-cage induction motor: synchronous speed, slip, rated torque, "
          "input power and rated current, starting current and torque for direct-on-line and star-delta starting, "
          "breakdown slip (Kloss), IEC 60034-30-1 efficiency class. The torque–speed curve uses the Kloss relation "
          "(approximate near standstill; starting torque from the catalogue). Star-delta needs a delta-rated winding "
          "(400/690 V on a 400 V supply)."),
    inputs=[
        In("P", "P_n", ("anma (mil) gücü", "rated (shaft) power"), "kW", 15, 0.05, 1e5, 2, 0.5),
        In("U", "U", ("hat gerilimi", "line voltage"), "V", 400, 50, 15000, 0, 10),
        In("f", "f", ("frekans", "frequency"), "Hz", 50, 1, 400, 0, 10),
        In("p", "2p", ("kutup sayısı", "number of poles"), "", 4,
           choices=((2, ("2 kutup", "2 poles")), (4, ("4 kutup", "4 poles")), (6, ("6 kutup", "6 poles")),
                    (8, ("8 kutup", "8 poles")))),
        In("n", "n", ("anma devri", "rated speed"), "d/dk", 1465, 1, 1e5, 0, 5),
        In("eta", "η", ("anma verimi", "rated efficiency"), "%", 92.2, 10, 99.9, 1, 0.1),
        In("cos", "cos φ", ("anma güç faktörü", "rated power factor"), "", 0.84, 0.1, 1, 2, 0.01),
        In("kI", "I_k/I_n", ("kalkış akımı oranı", "locked-rotor current ratio"), "", 7.3, 1, 15, 1, 0.1),
        In("kA", "M_a/M_n", ("kalkış momenti oranı", "locked-rotor torque ratio"), "", 2.3, 0.2, 5, 1, 0.1),
        In("kK", "M_k/M_n", ("devrilme momenti oranı", "breakdown torque ratio"), "", 2.9, 1.1, 6, 1, 0.1),
        In("kL", "M_L/M_n", ("kalkışta yük momenti oranı", "load torque at start ratio"), "", 0.3, 0, 3, 2, 0.05),
    ],
    outputs=[
        Out("ns", "n_s", ("senkron devir", "synchronous speed"), "d/dk", "120·f / 2p"),
        Out("s", "s", ("anma kayması", "rated slip"), "%", "(n_s − n) / n_s"),
        Out("Mn", "M_n", ("anma momenti", "rated torque"), "N·m", "P_n / ω = 9550·P_n / n"),
        Out("P1", "P_1", ("şebekeden çekilen güç", "input power"), "kW", "P_n / η"),
        Out("Pv", "P_v", ("kayıplar", "losses"), "kW", "P_1 − P_n"),
        Out("In", "I_n", ("anma akımı", "rated current"), "A", "P_1 / (√3·U·cos φ)"),
        Out("Ik", "I_k", ("kalkış akımı (doğrudan)", "starting current (DOL)"), "A", "(I_k/I_n)·I_n"),
        Out("IkY", "I_kY", ("kalkış akımı (yıldız-üçgen)", "starting current (star-delta)"), "A", "I_k / 3"),
        Out("Ma", "M_a", ("kalkış momenti (doğrudan)", "starting torque (DOL)"), "N·m", "(M_a/M_n)·M_n"),
        Out("MaY", "M_aY", ("kalkış momenti (yıldız-üçgen)", "starting torque (star-delta)"), "N·m", "M_a / 3"),
        Out("ML", "M_L", ("kalkışta yük momenti", "load torque at start"), "N·m", ""),
        Out("Mk", "M_k", ("devrilme momenti", "breakdown torque"), "N·m", "(M_k/M_n)·M_n"),
        Out("sk", "s_k", ("devrilme kayması", "breakdown slip"), "%", "s·(m + √(m² − 1)), m = M_k/M_n"),
        Out("nk", "n_k", ("devrilme devri", "breakdown speed"), "d/dk", "n_s·(1 − s_k)"),
        Out("ie", "", ("verim sınıfı (IEC 60034-30-1)", "efficiency class (IEC 60034-30-1)"), ""),
        Out("ie3", "η_IE3", ("IE3 en küçük verimi", "IE3 minimum efficiency"), "%", "tablo, log P ara değer"),
    ],
    fn=_motor,
    refs=("IEC 60034-1 (anma değerleri)", "IEC 60034-30-1:2014 (verim sınıfları, 50 Hz)",
          "AB 2019/1781 ekotasarım tüzüğü (0,75–1000 kW IE3; 75–200 kW IE4)", "Kloss bağıntısı"),
)


def _ch_motor(v, r):
    n = Notes()
    if r["MaY"] > 1.2 * r["ML"]:
        n.add(OK, "Yıldız-üçgen kalkış momenti M_aY = {} N·m ≥ 1,2·M_L: yıldızda kalkar",
              "Star-delta starting torque M_aY = {} N·m ≥ 1.2·M_L: starts in star", r["MaY"])
    else:
        n.add(WARN, "Yıldızda kalkış momenti ({} N·m) yük momentine ({} N·m) yetmiyor: doğrudan, yumuşak yolverici ya da "
              "sürücü kullanın", "Star starting torque ({} N·m) insufficient for load ({} N·m): use DOL, soft starter or "
              "drive", r["MaY"], r["ML"])
    if r["Ma"] < 1.2 * r["ML"]:
        n.add(BAD, "Doğrudan kalkış momenti bile yük momentinin 1,2 katına ulaşmıyor", "Even DOL starting torque is below "
              "1.2 × load torque")
    ie3 = r["ie3"]
    if isinstance(ie3, float) and ie3 > 0:
        if v["eta"] < ie3:
            n.add(WARN, "η = %{} < IE3 sınırı %{}: AB 2019/1781 uyarınca yeni motor en az IE3 olmalı",
                  "η = {} % < IE3 limit {} %: new motors must be at least IE3 (EU 2019/1781)", v["eta"], ie3)
        else:
            n.add(OK, "η = %{} ≥ IE3 sınırı %{}", "η = {} % ≥ IE3 limit {} %", v["eta"], ie3)
        ie4 = ie_limit(4, v["P"], v["p"])
        if 75 <= v["P"] <= 200 and ie4 and v["eta"] < ie4:
            n.add(WARN, "75–200 kW aralığında (2, 4, 6 kutup) 2023'ten beri IE4 gerekir (η_IE4 = %{})",
                  "75–200 kW (2, 4, 6 poles) requires IE4 since 2023 (η_IE4 = {} %)", ie4)
    if v["P"] >= 5.5 and v["kI"] * r["In"] > 0:
        n.add(WARN if v["P"] >= 15 else OK,
              "Doğrudan kalkış akımı {} A: dağıtım şirketi genellikle ≥ 5,5–15 kW için yolverme (Y-Δ, yumuşak) ister",
              "DOL starting current {} A: utilities usually require reduced-voltage starting above 5.5–15 kW", r["Ik"])
    return n


# ================================================================ transformatör
# AB 548/2014 Aşama 2 (2021), U_m ≤ 24 kV: S_n kVA -> (P_k, P_0) W; U_m 36 kV'ta P_0 +%15, P_k +%10
ECO = ((25, 600, 63), (50, 750, 81), (100, 1250, 130), (160, 1750, 189), (250, 2350, 270), (315, 2800, 324),
       (400, 3250, 387), (500, 3900, 459), (630, 4600, 540), (800, 6000, 585), (1000, 7600, 693), (1250, 9500, 832),
       (1600, 12000, 972), (2000, 15000, 1150), (2500, 18500, 1305), (3150, 23000, 1566))
TR_KVA = (25, 50, 100, 160, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150)


def eco_limits(Sn, U1):
    row = next((r for r in ECO if abs(r[0] - Sn) < 1e-6), None)
    if row is None:
        return None
    k0, kk = (1.15, 1.10) if U1 > 24 else (1.0, 1.0)
    return row[1] * kk, row[2] * k0


def regulation(beta, ur, ux, cos):
    """IEC 60076-1 Ek: ε = ε_r·cos φ + ε_x·sin φ + (ε_x·cos φ − ε_r·sin φ)² / 200 (yüzde)."""
    sin = math.sqrt(max(0.0, 1 - cos * cos))
    er, ex = beta * ur, beta * ux
    return er * cos + ex * sin + (ex * cos - er * sin) ** 2 / 200


def efficiency(beta, Sn, cos, P0, Pk):
    out = beta * Sn * 1000 * cos
    return out / (out + P0 + beta * beta * Pk) if out > 0 else 0.0


def _trafo(v):
    Sn, U1, U2, uk, P0, Pk = v["Sn"], v["U1"], v["U2"], v["uk"], v["P0"], v["Pk"]
    beta, cos = v["beta"], v["cos"]
    if min(Sn, U1, U2, uk) <= 0 or P0 < 0 or Pk <= 0:
        raise CalcError("Güç, gerilimler, u_k ve P_k sıfırdan büyük olmalı", "Rating, voltages, u_k and P_k must be positive")
    if not 0 < cos <= 1 or beta < 0:
        raise CalcError("cos φ 0–1 arasında, yük oranı ≥ 0 olmalı", "cos φ between 0 and 1, load factor ≥ 0")
    ur = Pk / (Sn * 1000) * 100
    if ur >= uk:
        raise CalcError("P_k ile u_k tutarsız (u_r ≥ u_k)", "P_k inconsistent with u_k (u_r ≥ u_k)")
    ux = math.sqrt(uk * uk - ur * ur)
    I1, I2 = Sn * 1000 / (SQ3 * U1 * 1000), Sn * 1000 / (SQ3 * U2)
    PL = P0 + beta * beta * Pk
    bopt = math.sqrt(P0 / Pk)
    eps = regulation(beta, ur, ux, cos)
    return {"I1": I1, "I2": I2, "a": U1 * 1000 / U2, "ur": ur, "ux": ux, "S": beta * Sn, "PL": PL,
            "eta": 100 * efficiency(beta, Sn, cos, P0, Pk), "bopt": bopt,
            "etamax": 100 * efficiency(bopt, Sn, cos, P0, Pk), "eps": eps, "U2L": U2 * (1 - eps / 100),
            "Ik2": I2 * 100 / uk / 1000, "Eloss": (P0 + beta * beta * Pk) * 8760 / 1e6}


TRAFO = Calc(
    id="transformer", module="emach",
    name=("Dağıtım transformatörü", "Distribution transformer"),
    desc=("Üç fazlı dağıtım transformatörünün anma akımları, kısa devre geriliminin direnç ve reaktans bileşenleri, "
          "yük oranı β'da kayıp ve verim, en yüksek verimin elde edildiği yük (β = √(P₀/P_k)), gerilim regülasyonu "
          "(IEC 60076-1), sonsuz güçlü şebekede AG kısa devre akımı ve sürekli işletmede yıllık kayıp enerjisi. Kayıplar "
          "AB 548/2014 Aşama 2 sınırlarıyla (U_m 36 kV'ta izinli artışla) karşılaştırılır.",
          "Three-phase distribution transformer: rated currents, resistive and reactive parts of the impedance "
          "voltage, losses and efficiency at load factor β, load of maximum efficiency (β = √(P₀/P_k)), voltage "
          "regulation (IEC 60076-1), LV short-circuit current on an infinite network and annual energy loss in "
          "continuous service. Losses are compared with EU 548/2014 Tier 2 limits (with the allowance for U_m 36 kV)."),
    inputs=[
        In("Sn", "S_n", ("anma gücü", "rated power"), "kVA", 1000, choices=tuple((x, f"{x} kVA") for x in TR_KVA)),
        In("U1", "U_1", ("OG anma gerilimi", "MV rated voltage"), "kV", 34.5, 0.4, 400, 2, 0.5),
        In("U2", "U_2", ("AG boşta gerilimi", "LV no-load voltage"), "V", 400, 100, 1000, 0, 10),
        In("uk", "u_k", ("kısa devre gerilimi", "impedance voltage"), "%", 6, 1, 20, 2, 0.5),
        In("P0", "P_0", ("boşta (demir) kayıp", "no-load (iron) loss"), "W", 750, 0, 1e6, 0, 10),
        In("Pk", "P_k", ("yük (bakır) kaybı, 75 °C", "load (copper) loss at 75 °C"), "W", 8200, 1, 1e6, 0, 100),
        In("beta", "β", ("yük oranı S / S_n", "load factor S / S_n"), "", 0.75, 0, 2, 2, 0.05),
        In("cos", "cos φ", ("yük güç faktörü", "load power factor"), "", 0.9, 0.1, 1, 2, 0.01),
    ],
    outputs=[
        Out("I1", "I_1n", ("OG anma akımı", "MV rated current"), "A", "S_n / (√3·U_1)"),
        Out("I2", "I_2n", ("AG anma akımı", "LV rated current"), "A", "S_n / (√3·U_2)"),
        Out("a", "a", ("dönüştürme oranı", "voltage ratio"), "", "U_1 / U_2"),
        Out("ur", "u_r", ("kısa devre geriliminin direnç bileşeni", "resistive component of u_k"), "%", "P_k / S_n"),
        Out("ux", "u_x", ("kısa devre geriliminin reaktans bileşeni", "reactive component of u_k"), "%", "√(u_k² − u_r²)"),
        Out("S", "S", ("yük gücü", "load"), "kVA", "β·S_n"),
        Out("PL", "P_v", ("toplam kayıp", "total loss"), "W", "P_0 + β²·P_k"),
        Out("eta", "η", ("verim", "efficiency"), "%", "β·S_n·cos φ / (β·S_n·cos φ + P_0 + β²·P_k)"),
        Out("bopt", "β_opt", ("en yüksek verim yük oranı", "load factor of max efficiency"), "", "√(P_0 / P_k)"),
        Out("etamax", "η_max", ("en yüksek verim", "maximum efficiency"), "%", ""),
        Out("eps", "ε", ("gerilim regülasyonu", "voltage regulation"), "%",
            "ε_r·cos φ + ε_x·sin φ + (ε_x·cos φ − ε_r·sin φ)² / 200"),
        Out("U2L", "U_2y", ("yükte AG gerilimi", "LV voltage on load"), "V", "U_2·(1 − ε)"),
        Out("Ik2", "I_k2", ("AG kısa devre akımı (sonsuz şebeke)", "LV short-circuit current (infinite network)"), "kA",
            "I_2n / u_k"),
        Out("Eloss", "E_v", ("yıllık kayıp enerjisi (sürekli β)", "annual energy loss (constant β)"), "MWh",
            "8760·(P_0 + β²·P_k)"),
    ],
    fn=_trafo,
    refs=("IEC 60076-1 (regülasyon), IEC 60076-5 (kısa devre dayanımı), IEC 60076-7 (yükleme kılavuzu)",
          "AB 548/2014 ekotasarım tüzüğü, Aşama 2 (EN 50588-1: A_k, A_0 − %10)"),
)


def _ch_trafo(v, r):
    n = Notes()
    b = v["beta"]
    if b > 1.2:
        n.add(BAD, "Yük oranı β = {} > 1,2: sürekli aşırı yük, sargı sıcaklığı ve ömür (IEC 60076-7)",
              "Load factor β = {} > 1.2: continuous overload, winding temperature and life (IEC 60076-7)", b)
    elif b > 1:
        n.add(WARN, "Yük oranı β = {} > 1: yalnız kısa süreli / çevrimsel aşırı yük kabul edilir (IEC 60076-7)",
              "Load factor β = {} > 1: only short-time / cyclic overload acceptable (IEC 60076-7)", b)
    else:
        n.add(OK, "Yük oranı β = {} ≤ 1", "Load factor β = {} ≤ 1", b)
    n.le(("Gerilim regülasyonu", "Voltage regulation"), r["eps"], 5, "%", warn=0.8)
    lim = eco_limits(v["Sn"], v["U1"])
    if lim:
        Pk_l, P0_l = lim
        if v["P0"] > P0_l * 1.0001 or v["Pk"] > Pk_l * 1.0001:
            n.add(WARN, "Kayıplar AB 548/2014 Aşama 2 sınırının üstünde (P₀ ≤ {} W, P_k ≤ {} W)",
                  "Losses exceed EU 548/2014 Tier 2 limits (P₀ ≤ {} W, P_k ≤ {} W)", P0_l, Pk_l)
        else:
            n.add(OK, "Kayıplar AB 548/2014 Aşama 2 sınırında (P₀ ≤ {} W, P_k ≤ {} W)",
                  "Losses within EU 548/2014 Tier 2 (P₀ ≤ {} W, P_k ≤ {} W)", P0_l, Pk_l)
    return n


# ================================================================ jeneratör gücü
GEN_KVA = (10, 15, 20, 30, 40, 50, 60, 80, 100, 125, 150, 200, 250, 300, 350, 400, 500, 630, 800, 1000, 1250, 1500,
           2000, 2500)


def _gen(v):
    P, cos, kd = v["P"], v["cos"], v["kd"]
    Pm, Um = v["Pm"], 400.0
    if P <= 0 or not 0 < cos <= 1 or kd <= 0:
        raise CalcError("Yük gücü pozitif, cos φ 0–1 arasında olmalı", "Load must be positive, cos φ between 0 and 1")
    S_run = P * kd / cos
    # en büyük motorun kalkışı: kVA_kalkış = √3·U·I_k (yolverme yöntemine göre azaltılmış)
    In_m = Pm * 1000 / (SQ3 * Um * v["etam"] / 100 * v["cosm"]) if Pm > 0 else 0.0
    red = {0: 1.0, 1: 1 / 3, 2: 0.5, 3: 0.25}[int(round(v["start"]))]   # DOL, Y-Δ, yumuşak, sürücü
    S_start = SQ3 * Um * In_m * v["kI"] * red / 1000
    xd = v["xd"] / 100
    # anlık gerilim düşümü (basit model): ΔU ≈ x_d"·S_kalkış / (S_gen + x_d"·S_kalkış)
    need_dip = S_start * xd * (1 - v["dU"] / 100) / (v["dU"] / 100) if S_start > 0 else 0.0
    S_req = max(S_run / 0.8, need_dip)
    S_std = next((x for x in GEN_KVA if x >= S_req - 1e-9), math.ceil(S_req / 500) * 500)
    dip = 100 * xd * S_start / (S_std + xd * S_start) if S_start > 0 else 0.0
    return {"Srun": S_run, "Prun": P * kd, "Inm": In_m, "Sst": S_start, "Sdip": need_dip, "Sreq": S_req,
            "Sstd": S_std, "Pstd": S_std * 0.8, "load": 100 * S_run / S_std, "dip": dip,
            "Ign": S_std * 1000 / (SQ3 * Um)}


GEN = Calc(
    id="generator", module="emach",
    name=("Jeneratör gücü seçimi", "Generator set sizing"),
    desc=("Dizel jeneratör grubunun (400 V, cos φ 0,8 anma) gücü: eşzamanlılık katsayılı sürekli yük, %80 yüklemeyle "
          "standart güç; en büyük motorun kalkışında alternatörün geçici reaktansı x_d\" ile anlık gerilim çökmesi "
          "ΔU ≈ x_d\"·S_k / (S_G + x_d\"·S_k) sınırı. Yolverme yöntemi kalkış kVA'sını azaltır. ISO 8528-1 'prime' "
          "(PRP) gücü esas alınır; kesin seçim üreticinin motor kalkış eğrisiyle yapılmalıdır.",
          "Diesel generator set rating (400 V, rated at pf 0.8): continuous load with diversity factor, standard size "
          "at 80 % loading; transient voltage dip on starting the largest motor using the alternator subtransient "
          "reactance x_d\": ΔU ≈ x_d\"·S_st / (S_G + x_d\"·S_st). The starting method reduces starting kVA. Based on "
          "ISO 8528-1 prime power (PRP); confirm with the manufacturer's motor-starting curves."),
    inputs=[
        In("P", "P", ("toplam kurulu yük", "total connected load"), "kW", 120, 0.1, 1e5, 1, 5),
        In("kd", "k_e", ("eşzamanlılık katsayısı", "diversity factor"), "", 0.8, 0.1, 1, 2, 0.05),
        In("cos", "cos φ", ("yük güç faktörü", "load power factor"), "", 0.85, 0.3, 1, 2, 0.01),
        In("Pm", "P_m", ("en büyük motor gücü", "largest motor rating"), "kW", 30, 0, 1e4, 1, 1),
        In("etam", "η_m", ("motor verimi", "motor efficiency"), "%", 93, 50, 99, 1, 0.5),
        In("cosm", "cos φ_m", ("motor güç faktörü", "motor power factor"), "", 0.86, 0.3, 1, 2, 0.01),
        In("kI", "I_k/I_n", ("motor kalkış akımı oranı", "motor locked-rotor current ratio"), "", 7, 1, 12, 1, 0.5),
        In("start", "", ("yolverme", "starting method"), "", 1,
           choices=((0, ("doğrudan (DOL)", "direct-on-line")), (1, ("yıldız-üçgen (1/3)", "star-delta (1/3)")),
                    (2, ("yumuşak yolverici (~1/2)", "soft starter (~1/2)")), (3, ("frekans sürücüsü (~1/4)", "VFD (~1/4)")))),
        In("xd", "x_d\"", ("alternatör geçici reaktansı", "alternator subtransient reactance"), "%", 12, 5, 40, 1, 1),
        In("dU", "ΔU_max", ("izin verilen anlık gerilim çökmesi", "permitted transient voltage dip"), "%", 15, 5, 40, 0, 1),
    ],
    outputs=[
        Out("Prun", "P_s", ("sürekli yük (eşzamanlı)", "continuous load (diversified)"), "kW", "k_e·P"),
        Out("Srun", "S_s", ("sürekli görünür güç", "continuous apparent power"), "kVA", "k_e·P / cos φ"),
        Out("Inm", "I_nm", ("motor anma akımı", "motor rated current"), "A", "P_m / (√3·U·η·cos φ)"),
        Out("Sst", "S_k", ("motor kalkış görünür gücü", "motor starting kVA"), "kVA", "√3·U·I_k·k_yol"),
        Out("Sdip", "S_ΔU", ("gerilim çökmesi için gereken güç", "rating for voltage dip"), "kVA",
            "x_d\"·S_k·(1 − ΔU) / ΔU"),
        Out("Sreq", "S_gerek", ("gereken jeneratör gücü", "required generator rating"), "kVA", "max(S_s / 0,8; S_ΔU)"),
        Out("Sstd", "S_G", ("seçilen standart güç", "selected standard rating"), "kVA", ""),
        Out("Pstd", "P_G", ("anma aktif gücü (cos φ 0,8)", "rated active power (pf 0.8)"), "kW", "0,8·S_G"),
        Out("Ign", "I_G", ("jeneratör anma akımı", "generator rated current"), "A", "S_G / (√3·400 V)"),
        Out("load", "S_s/S_G", ("sürekli yükleme oranı", "continuous loading"), "%", ""),
        Out("dip", "ΔU", ("kalkışta anlık gerilim çökmesi", "transient voltage dip at start"), "%",
            "x_d\"·S_k / (S_G + x_d\"·S_k)"),
    ],
    fn=_gen,
    refs=("ISO 8528-1 (güç tanımları: COP, PRP, ESP)", "ISO 8528-5 (geçici gerilim çökmesi sınıfları G1–G4)",
          "IEEE Std 446 (Orange Book), motor kalkışı ve jeneratör seçimi"),
)


def _ch_gen(v, r):
    n = Notes()
    n.le(("Kalkışta gerilim çökmesi", "Voltage dip at start"), r["dip"], v["dU"], "%", warn=0.95)
    if r["load"] < 30:
        n.add(WARN, "Sürekli yükleme %{} < %30: düşük yükte dizel 'ıslak istifleme' (wet stacking) riski",
              "Continuous loading {} % < 30 %: wet-stacking risk at light load", r["load"])
    else:
        n.le(("Sürekli yükleme", "Continuous loading"), r["load"], 80, "%", warn=0.99)
    return n


# ================================================================ katalog
CALCS = [MOTOR, TRAFO, GEN]

CHECKS = {"induction_motor": _ch_motor, "transformer": _ch_trafo, "generator": _ch_gen}

GROUPS = {
    "induction_motor": {"in": [(("Etiket değerleri", "Nameplate"), None), (("Kalkış", "Starting"), "kI")],
                        "out": [(("Anma noktası", "Rated point"), "ns"), (("Kalkış", "Starting"), "Ik"),
                                (("Devrilme ve verim sınıfı", "Breakdown and efficiency class"), "Mk")]},
    "transformer": {"in": [(("Etiket değerleri", "Nameplate"), None), (("İşletme", "Operation"), "beta")],
                    "out": [(("Anma değerleri", "Ratings"), "I1"), (("Yük ve verim", "Load and efficiency"), "S"),
                            (("Gerilim ve kısa devre", "Voltage and short circuit"), "eps")]},
    "generator": {"in": [(("Yük", "Load"), None), (("En büyük motor", "Largest motor"), "Pm"),
                         (("Jeneratör", "Generator"), "xd")],
                  "out": [(("Yük", "Load"), "Prun"), (("Seçim", "Selection"), "Sreq")]},
}

CASES = [
    Case("induction_motor", ("15 kW, 4 kutup, 1465 d/dk", "15 kW, 4-pole, 1465 rpm"), {},
         {"ns": 1500, "s": 2.333, "Mn": 97.78, "In": 27.95, "IkY": 68.02},
         source="Elle hesap: M = 15000/(2π·1465/60) = 97,78 N·m; I = 15000/(0,922·√3·400·0,84) = 27,95 A; "
                "I_kY = 7,3·27,95/3"),
    Case("induction_motor", ("Kloss devrilme kayması: s = %3, M_k/M_n = 2,5", "Kloss breakdown slip: s = 3 %, M_k/M_n = 2.5"),
         {"n": 1455, "kK": 2.5}, {"s": 3.0, "sk": 14.37}, tol=0.002,
         source="Elle hesap: s_k = 0,03·(2,5 + √(2,5² − 1)) = 0,03·4,7913 = 0,1437"),
    Case("induction_motor", ("IE3 sınırı 11 kW 4 kutup", "IE3 limit 11 kW 4-pole"), {"P": 11, "eta": 91.4},
         {"ie3": 91.4}, tol=0.0005, source="IEC 60034-30-1:2014 Tablo 2, 11 kW 4 kutup IE3: %91,4"),
    Case("transformer", ("1000 kVA %6, P₀ 750 W, P_k 8200 W, β 0,75, cos φ 0,9", "1000 kVA 6 %, β 0.75, pf 0.9"), {},
         {"I2": 1443.4, "ur": 0.82, "PL": 5362.5, "eta": 99.212, "bopt": 0.3024, "Ik2": 24.06}, tol=0.002,
         source="Elle hesap: I = 1e6/(√3·400); P_v = 750 + 0,5625·8200 = 5362,5 W; η = 675/(675 + 5,3625) kW; "
                "β_opt = √(750/8200)"),
    Case("transformer", ("Regülasyon, β = 1, cos φ = 0,8", "Regulation, β = 1, pf 0.8"), {"beta": 1, "cos": 0.8},
         {"eps": 4.313}, tol=0.002,
         source="Elle hesap (IEC 60076-1): u_r = 0,82, u_x = 5,9437; ε = 0,656 + 3,566 + (4,755 − 0,492)²/200 = 4,313 %"),
    Case("generator", ("120 kW, 30 kW motor yıldız-üçgen", "120 kW, 30 kW motor star-delta"), {},
         {"Srun": 112.94, "Sst": 87.53, "Sdip": 59.52, "Sreq": 141.18, "Sstd": 150}, tol=0.003,
         source="Elle hesap: S_s = 96/0,85 = 112,9 kVA; I_n = 30000/(√3·400·0,93·0,86) = 54,15 A; "
                "S_k = √3·400·7·54,15/3 = 87,53 kVA; S_ΔU = 87,53·0,12·0,85/0,15 = 59,5 kVA; 112,9/0,8 = 141,2 → 150 kVA"),
]
