"""Elektronik devre hesapları (module="electronics", bölüm "elec"): LED ön direnci, gerilim bölücü, pasif filtre,
işlemsel kuvvetlendirici, 555 zamanlayıcı, doğrusal regülatör ve soğutucu, DC-DC dönüştürücü, PCB iz genişliği,
pil ömrü, MOSFET kayıpları.

Standart değer serileri (IEC 60063 E12 / E24 / E96) burada tek yerde: std(x, seri, kip) en yakın / üstteki / alttaki
standart değeri verir. Girdiler arayüz biriminde (kΩ, nF, mA…) gelir, işlev içinde SI'ya çevrilir."""
import bisect
import cmath
import functools
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

# ================================================================ IEC 60063 standart değer serileri
E6 = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)
E12 = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)
E24 = (1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5,
       8.2, 9.1)
E96 = tuple(x / 100 for x in (
    100, 102, 105, 107, 110, 113, 115, 118, 121, 124, 127, 130, 133, 137, 140, 143, 147, 150, 154, 158, 162, 165, 169,
    174, 178, 182, 187, 191, 196, 200, 205, 210, 215, 221, 226, 232, 237, 243, 249, 255, 261, 267, 274, 280, 287, 294,
    301, 309, 316, 324, 332, 340, 348, 357, 365, 374, 383, 392, 402, 412, 422, 432, 442, 453, 464, 475, 487, 499, 511,
    523, 536, 549, 562, 576, 590, 604, 619, 634, 649, 665, 681, 698, 715, 732, 750, 768, 787, 806, 825, 845, 866, 887,
    909, 931, 953, 976))
SERIES = {6: E6, 12: E12, 24: E24, 96: E96}
SER_CHOICES = ((12, "E12 (%10)"), (24, "E24 (%5)"), (96, "E96 (%1)"))
SER_FINE = ((24, "E24 (%5)"), (96, "E96 (%1)"))
TOL_CHOICES = ((0.1, "%0,1"), (0.5, "%0,5"), (1, "%1"), (2, "%2"), (5, "%5"))


def _r(x):
    return float(f"{x:.4g}")


@functools.lru_cache(maxsize=None)
def _decades(n, d):
    """d - 1, d, d + 1 onluklarındaki standart değerler, sıralı (std'nin aday listesi; önbellekli)."""
    return tuple(sorted({_r(b * 10.0 ** k) for k in (d - 1, d, d + 1) for b in SERIES[n]}))


def std(x, n=24, mode="near"):
    """x'e karşılık En serisinden standart değer. mode: "near" (logaritmik en yakın), "up" (≥ x), "down" (≤ x)."""
    if not x > 0:
        raise ValueError(x)
    cands = _decades(int(n), math.floor(math.log10(x)))
    if mode == "up":
        return cands[bisect.bisect_left(cands, x * (1 - 1e-9))]
    if mode == "down":
        return cands[bisect.bisect_right(cands, x * (1 + 1e-9)) - 1]
    i = bisect.bisect_left(cands, x)
    return min(cands[max(i - 1, 0):i + 1], key=lambda c: abs(math.log(c / x)))


def values(n, lo=1.0, hi=1e7):
    """lo..hi aralığındaki bütün standart değerler (sıralı)."""
    out = []
    for k in range(math.floor(math.log10(lo)) - 1, math.ceil(math.log10(hi)) + 1):
        out += [_r(b * 10.0 ** k) for b in SERIES[int(n)]]
    return sorted(x for x in out if lo <= x <= hi)


def par(a, b):
    """Paralel bağlı iki direnç (biri sıfır ya da sonsuzsa diğeri)."""
    if a <= 0 or b <= 0:
        return 0.0
    return a * b / (a + b)


def _t(tr, en):
    return (tr, en)


NA = ("kullanılmaz", "not used")


# ================================================================ LED ön direnci
RATINGS = ((0.125, "1/8 W"), (0.25, "1/4 W"), (0.5, "1/2 W"), (1.0, "1 W"), (2.0, "2 W"), (3.0, "3 W"), (5.0, "5 W"))
DERATE = 0.5          # direnç anma gücünün en çok yarısıyla çalışsın (yaygın tasarım kuralı)


def rating_for(P):
    """P [W] için yükü anma gücünün %50'sinde tutan en küçük standart sınıf: (W, etiket) ya da None."""
    return next(((w, lab) for w, lab in RATINGS if P <= DERATE * w + 1e-12), None)


def _led(v):
    Vs, Vf, If = v["Vs"], v["Vf"], v["If"] / 1000
    n, ns = max(1, round(v["n"])), max(1, round(v["ns"]))
    Vr = Vs - n * Vf
    if Vr <= 0:
        raise CalcError(f"Besleme gerilimi LED'lerin toplam ileri geriliminden (n·V_F = {n * Vf:g} V) büyük olmalı",
                        f"Supply must exceed the total LED forward voltage (n·V_F = {n * Vf:g} V)")
    if If <= 0:
        raise CalcError("LED akımı sıfırdan büyük olmalı", "LED current must be positive")
    Rc = Vr / If
    R = std(Rc, v["ser"], "up")                     # güvenli taraf: akım hedefi aşılmasın
    I = Vr / R
    P = I * I * R
    rt = rating_for(P)
    rat = (rt[1], rt[1]) if rt else ("> 5 W: güç direnci ya da akım kaynağı", "> 5 W: power resistor or current source")
    return {"Rc": Rc, "R": R, "I": I * 1000, "P": P * 1000, "Prat": rat, "Pled": n * Vf * I * 1000,
            "Itot": ns * I * 1000, "Ptot": Vs * ns * I * 1000, "eta": n * Vf / Vs * 100, "dI": n * 0.1 / R * 1000,
            "_prat": rt[0] if rt else 5.0, "_n": n, "_ns": ns}


LED = Calc(
    id="led_resistor", module="electronics",
    name=("LED ön direnci", "LED series resistor"),
    desc=("LED (ya da seri LED dizisi) için akım sınırlayıcı direnç: hesaplanan değer, akımı aşmayan en yakın E12 / E24 "
          "standart direnç, gerçek akım, direnç kaybı ve %50 güç payıyla önerilen anma gücü, verim ve V_F sapmasına "
          "duyarlılık. Paralel diziler her biri kendi direnciyle.",
          "Current-limiting resistor for an LED (or a series string): calculated value, nearest E12 / E24 standard "
          "resistor not exceeding the current, actual current, resistor dissipation and recommended power rating with "
          "50 % margin, efficiency and sensitivity to V_F spread. Parallel strings each have their own resistor."),
    inputs=[
        In("Vs", "V_S", ("besleme gerilimi", "supply voltage"), "V", 5, 0.1, 1000, 2, 0.1),
        In("Vf", "V_F", ("LED ileri gerilimi (veri sayfası)", "LED forward voltage (datasheet)"), "V", 2.0, 0.1, 50, 2, 0.1),
        In("If", "I_F", ("LED akımı (hedef)", "LED current (target)"), "mA", 20, 0.01, 10000, 2, 1),
        In("n", "n", ("seri LED sayısı", "LEDs in series"), "", 1, 1, 100, 0, 1),
        In("ns", "m", ("paralel dizi sayısı (her biri kendi direnciyle)", "parallel strings (each with own resistor)"),
           "", 1, 1, 1000, 0, 1),
        In("ser", "", ("direnç serisi", "resistor series"), "", 24, choices=SER_CHOICES[:2]),
    ],
    outputs=[
        Out("Rc", "R_hes", ("hesaplanan direnç", "calculated resistance"), "Ω", "(V_S − n·V_F) / I_F"),
        Out("R", "R", ("seçilen standart direnç (üstteki)", "selected standard resistor (next higher)"), "Ω"),
        Out("I", "I", ("gerçek LED akımı", "actual LED current"), "mA", "(V_S − n·V_F) / R"),
        Out("P", "P_R", ("direnç kaybı", "resistor dissipation"), "mW", "I²·R"),
        Out("Prat", "", ("önerilen direnç anma gücü (%50 pay)", "recommended resistor rating (50 % margin)"), ""),
        Out("Pled", "P_LED", ("LED gücü (dizi başına)", "LED power (per string)"), "mW", "n·V_F·I"),
        Out("Itot", "I_top", ("toplam akım", "total current"), "mA", "m·I"),
        Out("Ptot", "P_top", ("kaynaktan çekilen güç", "power from supply"), "mW", "V_S·m·I"),
        Out("eta", "η", ("verim", "efficiency"), "%", "n·V_F / V_S"),
        Out("dI", "ΔI", ("V_F +0,1 V saparsa akım düşüşü", "current drop if V_F is 0.1 V higher"), "mA", "n·0,1 V / R"),
    ],
    fn=_led,
    refs=("IEC 60063:2015 — direnç ve kondansatörler için tercih edilen sayı serileri",
          "Horowitz, Hill: The Art of Electronics, 3. bas., 2.1 ve 12.5 (LED sürme)",
          "Vishay: Resistor power rating and derating (uygulama notu)"),
)


def _led_chk(v, r):
    n = Notes()
    lim = r["_prat"]
    if r["P"] / 1000 > DERATE * lim:
        n.add(BAD, "Direnç kaybı {} mW: 5 W sınıfının da %50'sini aşıyor, akım kaynağı kullanın",
              "Resistor loss {} mW exceeds 50 % of a 5 W part; use a current source", r["P"])
    else:
        n.add(OK, "Direnç kaybı {} mW, önerilen sınıf {} (yük ≤ %50)", "Resistor loss {} mW, recommended rating {} (load ≤ 50 %)",
              r["P"], r["Prat"][0])
    head = v["Vs"] - r["_n"] * v["Vf"]
    if head < 0.1 * v["Vs"] or head < 0.5:
        n.add(WARN, "Dirençteki gerilim {} V çok düşük: V_F dağılımı ve sıcaklıkla akım çok değişir (sabit akım sürücüsü önerilir)",
              "Only {} V across the resistor: current varies strongly with V_F spread and temperature (use a constant-current driver)",
              head)
    if r["eta"] < 40:
        n.add(WARN, "Verim %{}: gücün çoğu dirençte ısınıyor; daha çok LED'i seri bağlayın ya da anahtarlamalı sürücü kullanın",
              "Efficiency {} %: most power is burnt in the resistor; put more LEDs in series or use a switching driver",
              r["eta"])
    n.add(OK, "Gerçek akım {} mA ≤ hedef {} mA (direnç üstteki standart değerden)",
          "Actual current {} mA ≤ target {} mA (next higher standard resistor)", r["I"], v["If"])
    return n


# ================================================================ gerilim bölücü
def vdiv(Vin, R1, R2, RL=0.0):
    R2e = par(R2, RL) if RL > 0 else R2
    return Vin * R2e / (R1 + R2e)


def best_pair(Vin, Vo, Rt, RL, n):
    """En küçük oran hatalı (R1, R2) çifti; R1 + R2 ∈ [Rt/2, 2·Rt], eşitlikte toplamı Rt'ye yakın olan."""
    best = None
    for R2 in values(n, 1.0, 2 * Rt):
        R2e = par(R2, RL) if RL > 0 else R2
        R1x = R2e * (Vin - Vo) / Vo
        if R1x < 0.5:
            continue
        for R1 in {std(R1x, n, "up"), std(R1x, n, "down")}:
            s = R1 + R2
            if not Rt / 2 <= s <= 2 * Rt:
                continue
            e = vdiv(Vin, R1, R2, RL) / Vo - 1
            key = (round(abs(e), 9), abs(math.log(s / Rt)))
            if best is None or key < best[0]:
                best = (key, R1, R2)
    return best


def _divider(v):
    Vin, Vo, Rt, RL, t = v["Vin"], v["Vo"], v["Rt"] * 1e3, v["RL"] * 1e3, v["tol"] / 100
    if not 0 < Vo < Vin:
        raise CalcError("Çıkış gerilimi 0 ile giriş gerilimi arasında olmalı", "Output voltage must be between 0 and the input voltage")
    b = best_pair(Vin, Vo, Rt, RL, v["ser"])
    if b is None:
        raise CalcError("Bu toplam direnç aralığında uygun çift yok: toplam direnci ya da yükü değiştirin",
                        "No suitable pair in this total-resistance range: change the total resistance or the load")
    _k, R1, R2 = b
    Vout = vdiv(Vin, R1, R2, RL)
    R2e = par(R2, RL) if RL > 0 else R2
    I = Vin / (R1 + R2e)
    P = I * I * R1 + Vout ** 2 / R2
    return {"R1": R1 / 1e3, "R2": R2 / 1e3, "Vout": Vout, "err": (Vout / Vo - 1) * 100,
            "Vmin": vdiv(Vin, R1 * (1 + t), R2 * (1 - t), RL), "Vmax": vdiv(Vin, R1 * (1 - t), R2 * (1 + t), RL),
            "Rth": par(R1, R2) / 1e3, "I": I * 1e3, "P": P * 1e3}


DIVIDER = Calc(
    id="divider", module="electronics",
    name=("Gerilim bölücü", "Voltage divider"),
    desc=("İki dirençli gerilim bölücü: istenen çıkış için E24 / E96 serisinden oran hatası en küçük direnç çifti (yük "
          "direnci hesaba katılır), toleranslı en kötü durum çıkış aralığı, Thevenin (kaynak) direnci, akım ve kayıp. "
          "ADC girişi, geri besleme bölücüsü, seviye ölçümü için.",
          "Two-resistor voltage divider: the E24 / E96 pair with the smallest ratio error for the wanted output (load "
          "resistance included), worst-case output range with tolerances, Thevenin (source) resistance, current and "
          "loss. For ADC inputs, feedback dividers, level sensing."),
    inputs=[
        In("Vin", "V_in", ("giriş gerilimi", "input voltage"), "V", 12, 0.001, 1e5, 3, 0.5),
        In("Vo", "V_out", ("istenen çıkış gerilimi", "wanted output voltage"), "V", 3.3, 0.001, 1e5, 3, 0.1),
        In("Rt", "R_1+R_2", ("toplam direnç (yaklaşık)", "total resistance (approx.)"), "kΩ", 20, 0.01, 10000, 2, 10),
        In("RL", "R_L", ("yük direnci (0 = yüksüz)", "load resistance (0 = unloaded)"), "kΩ", 0, 0, 1e6, 2, 10),
        In("ser", "", ("direnç serisi", "resistor series"), "", 96, choices=SER_CHOICES),
        In("tol", "t", ("direnç toleransı", "resistor tolerance"), "%", 1, choices=TOL_CHOICES),
    ],
    outputs=[
        Out("R1", "R_1", ("üst direnç (standart)", "upper resistor (standard)"), "kΩ"),
        Out("R2", "R_2", ("alt direnç (standart)", "lower resistor (standard)"), "kΩ"),
        Out("Vout", "V_out", ("gerçek çıkış (yüklü)", "actual output (loaded)"), "V", "V_in·(R_2∥R_L) / (R_1 + R_2∥R_L)"),
        Out("err", "e", ("oran hatası", "ratio error"), "%", "V_out / V_hedef − 1"),
        Out("Vmin", "V_min", ("en kötü durum alt sınır", "worst-case minimum"), "V", "R_1·(1+t), R_2·(1−t)"),
        Out("Vmax", "V_max", ("en kötü durum üst sınır", "worst-case maximum"), "V", "R_1·(1−t), R_2·(1+t)"),
        Out("Rth", "R_th", ("Thevenin (çıkış) direnci", "Thevenin (output) resistance"), "kΩ", "R_1∥R_2"),
        Out("I", "I", ("bölücü akımı", "divider current"), "mA", "V_in / (R_1 + R_2∥R_L)"),
        Out("P", "P", ("dirençlerdeki kayıp", "loss in the resistors"), "mW", "I²·R_1 + V_out²/R_2"),
    ],
    fn=_divider,
    refs=("IEC 60063:2015 — tercih edilen sayı serileri (E24, E96)",
          "Horowitz, Hill: The Art of Electronics, 3. bas., 1.2.3 (gerilim bölücü, Thevenin eşdeğeri)",
          "Analog Devices MT-031: ADC sürme ve kaynak empedansı"),
)


def _divider_chk(v, r):
    n = Notes()
    tol = v["tol"]
    e = abs(r["err"])
    if e > tol:
        n.add(WARN, "Oran hatası %{} direnç toleransından (%{}) büyük: daha ince seri (E96) ya da başka toplam direnç deneyin",
              "Ratio error {} % exceeds resistor tolerance ({} %): try E96 or a different total", e, tol)
    else:
        n.add(OK, "Oran hatası %{} ≤ tolerans %{}", "Ratio error {} % ≤ tolerance {} %", e, tol)
    if r["Rth"] > 10:
        n.add(WARN, "Thevenin direnci {} kΩ > 10 kΩ: MCU ADC'leri için çok yüksek, çıkışa 100 nF kondansatör ya da tampon koyun",
              "Thevenin resistance {} kΩ > 10 kΩ: too high for MCU ADCs, add a 100 nF capacitor or a buffer", r["Rth"])
    if v["RL"] > 0 and v["RL"] < 10 * r["Rth"]:
        n.add(WARN, "Yük direnci Thevenin direncinin 10 katından küçük: çıkış yüke çok bağımlı",
              "Load is less than 10× the Thevenin resistance: output depends strongly on the load")
    if r["P"] > 125 * DERATE:
        n.add(WARN, "Bölücü kaybı {} mW: 0603 / 1/8 W dirençler için fazla", "Divider loss {} mW: too much for 0603 / 1/8 W parts", r["P"])
    return n


# ================================================================ pasif filtre
FILTERS = (
    (1, ("RC alçak geçiren", "RC low-pass")), (2, ("RC yüksek geçiren", "RC high-pass")),
    (3, ("RL alçak geçiren", "RL low-pass")), (4, ("RL yüksek geçiren", "RL high-pass")),
    (5, ("seri RLC alçak geçiren (C üzerinden)", "series RLC low-pass (across C)")),
    (6, ("seri RLC yüksek geçiren (L üzerinden)", "series RLC high-pass (across L)")),
    (7, ("seri RLC bant geçiren (R üzerinden)", "series RLC band-pass (across R)")),
)


def filter_h(kind, R, L, C, f):
    """Gerilim aktarım işlevi H(j2πf); R [Ω], L [H], C [F]."""
    s = 2j * math.pi * f
    if kind == 1:
        return 1 / (1 + s * R * C)
    if kind == 2:
        return s * R * C / (1 + s * R * C)
    if kind == 3:
        return R / (R + s * L)
    if kind == 4:
        return s * L / (R + s * L)
    den = 1 + s * R * C + s * s * L * C
    return {5: 1, 6: s * s * L * C, 7: s * R * C}[kind] / den


def filter_poles(kind, R, L, C):
    """(f_c ya da f₀ [Hz], Q ya da None, τ [s])"""
    if kind in (1, 2):
        return 1 / (2 * math.pi * R * C), None, R * C
    if kind in (3, 4):
        return R / (2 * math.pi * L), None, L / R
    return 1 / (2 * math.pi * math.sqrt(L * C)), math.sqrt(L / C) / R, 2 * L / R


INF = ("∞", "∞")


def _filter(v):
    k = round(v["kind"])
    R, L, C, f = v["R"], v["L"] / 1e3, v["C"] / 1e9, v["f"]
    if R <= 0 or (k != 1 and k != 2 and L <= 0) or (k not in (3, 4) and C <= 0):
        raise CalcError("R, L ve C sıfırdan büyük olmalı", "R, L and C must be positive")
    fc, Q, tau = filter_poles(k, R, L, C)
    if Q is None:
        q = ("yok (1. derece)", "n/a (1st order)")
        lp = k in (1, 3)
        fL, fH, bw = (0.0, fc, fc) if lp else (fc, INF, INF)
        slope = ("−20 dB/dekad", "−20 dB/decade") if lp else ("+20 dB/dekad", "+20 dB/decade")
    else:
        q = Q
        if k == 7:
            a = math.sqrt(1 + 1 / (4 * Q * Q))
            fL, fH = fc * (a - 1 / (2 * Q)), fc * (a + 1 / (2 * Q))
            bw = fc / Q
            slope = ("±20 dB/dekad", "±20 dB/decade")
        else:
            b = 2 - 1 / (Q * Q)
            x = (b + math.sqrt(b * b + 4)) / 2
            f3 = fc * math.sqrt(x) if k == 5 else fc / math.sqrt(x)
            fL, fH, bw = (0.0, f3, f3) if k == 5 else (f3, INF, INF)
            slope = ("−40 dB/dekad", "−40 dB/decade") if k == 5 else ("+40 dB/dekad", "+40 dB/decade")
    h = filter_h(k, R, L, C, f)
    return {"fc": fc, "Q": q, "fL": fL, "fH": fH, "BW": bw, "tau": tau * 1e3, "slope": slope, "H": abs(h),
            "G": 20 * math.log10(max(abs(h), 1e-30)), "phi": math.degrees(cmath.phase(h))}


FILTER = Calc(
    id="rc_filter", module="electronics",
    name=("Pasif filtre (RC, RL, RLC)", "Passive filter (RC, RL, RLC)"),
    desc=("Birinci derece RC / RL alçak ve yüksek geçiren, ikinci derece seri RLC alçak, yüksek ve bant geçiren filtre: "
          "kesim ya da rezonans frekansı, kalite faktörü, −3 dB sınırları ve bant genişliği, zaman sabiti, verilen "
          "frekansta kazanç ve faz; Bode diyagramı. Kaynak direnci sıfır, yük sonsuz kabul edilir.",
          "First-order RC / RL low- and high-pass, second-order series RLC low-, high- and band-pass filters: cut-off "
          "or resonant frequency, quality factor, −3 dB edges and bandwidth, time constant, gain and phase at a given "
          "frequency; Bode plot. Zero source and infinite load impedance assumed."),
    inputs=[
        In("kind", "", ("filtre", "filter"), "", 1, choices=FILTERS),
        In("R", "R", ("direnç", "resistance"), "Ω", 1000, 0.001, 1e9, 3, 100),
        In("L", "L", ("endüktans", "inductance"), "mH", 10, 1e-6, 1e6, 4, 1, show=lambda v: round(v["kind"]) >= 3),
        In("C", "C", ("kapasite", "capacitance"), "nF", 100, 1e-4, 1e9, 3, 10,
           show=lambda v: round(v["kind"]) not in (3, 4)),
        In("f", "f", ("inceleme frekansı", "frequency of interest"), "Hz", 1000, 1e-3, 1e10, 3, 100),
    ],
    outputs=[
        Out("fc", "f_c", ("kesim / rezonans frekansı", "cut-off / resonant frequency"), "Hz", "1/(2π·R·C) · R/(2π·L) · 1/(2π·√(L·C))"),
        Out("Q", "Q", ("kalite faktörü", "quality factor"), "", "√(L/C) / R"),
        Out("fL", "f_L", ("alt −3 dB frekansı", "lower −3 dB frequency"), "Hz"),
        Out("fH", "f_H", ("üst −3 dB frekansı", "upper −3 dB frequency"), "Hz"),
        Out("BW", "B", ("geçirme bandı genişliği", "pass bandwidth"), "Hz", "f₀ / Q (bant geçiren)"),
        Out("tau", "τ", ("zaman sabiti", "time constant"), "ms", "R·C · L/R · 2L/R"),
        Out("slope", "", ("söndürme eğimi", "roll-off"), ""),
        Out("H", "|H|", ("genlik oranı (f'de)", "magnitude ratio (at f)"), "", "|V_o / V_i|"),
        Out("G", "G", ("kazanç (f'de)", "gain (at f)"), "dB", "20·log₁₀|H|"),
        Out("phi", "φ", ("faz (f'de)", "phase (at f)"), "°", "arg H"),
    ],
    fn=_filter,
    refs=("Nilsson, Riedel: Electric Circuits, 10. bas., bölüm 14 (frekans seçici devreler)",
          "Horowitz, Hill: The Art of Electronics, 3. bas., 1.7 ve 6.2 (RC, RLC filtreler)"),
)


def _filter_chk(v, r):
    n = Notes()
    q = r["Q"]
    k = round(v["kind"])
    if isinstance(q, float):
        if k in (5, 6) and q > 1 / math.sqrt(2):
            pk = q / math.sqrt(1 - 1 / (4 * q * q))
            n.add(WARN, "Q = {} > 0,707: geçirme bandında tepe (≈ +{} dB) ve basamak yanıtında aşma var",
                  "Q = {} > 0.707: pass-band peaking (≈ +{} dB) and step overshoot", q, 20 * math.log10(pk))
        elif k in (5, 6):
            n.add(OK, "Q = {} ≤ 0,707: tepesiz (Butterworth ya da daha sönümlü)", "Q = {} ≤ 0.707: no peaking (Butterworth or more damped)", q)
        if q > 10:
            n.add(WARN, "Q = {} > 10: rezonans frekansı bileşen toleransına ve bobin direncine çok duyarlı",
                  "Q = {} > 10: very sensitive to component tolerance and coil resistance", q)
    n.add(OK, "f = {} Hz'de kazanç {} dB, faz {}°", "Gain at {} Hz: {} dB, phase {}°", v["f"], r["G"], r["phi"])
    return n


# ================================================================ işlemsel kuvvetlendirici
OPAMP_CFG = ((1, ("eviren", "inverting")), (2, ("evirmeyen", "non-inverting")), (3, ("fark kuvvetlendirici", "difference amplifier")))


def _opamp(v):
    cfg = round(v["cfg"])
    G, R1, n = v["G"], v["R1"] * 1e3, v["ser"]
    GBW, SR, f, Vi = v["GBW"] * 1e6, v["SR"] * 1e6, v["f"] * 1e3, v["Vi"]
    if G <= 0 or R1 <= 0:
        raise CalcError("Kazanç ve R₁ sıfırdan büyük olmalı", "Gain and R₁ must be positive")
    if cfg == 2:
        if G < 1:
            raise CalcError("Evirmeyen kuvvetlendiricide kazanç en az 1 (G = 1: gerilim izleyici)",
                            "Non-inverting gain is at least 1 (G = 1: voltage follower)")
        Rfx = (G - 1) * R1
        Rf = std(Rfx, n) if Rfx > R1 * 1e-3 else 0.0
        Ga = 1 + Rf / R1
        NG = Ga
    else:
        Rf = std(G * R1, n)
        Ga = Rf / R1 * (-1 if cfg == 1 else 1)
        NG = 1 + Rf / R1
    if v["Vp"] <= v["Vn"]:
        raise CalcError("Pozitif besleme negatif beslemeden büyük olmalı", "Positive supply must exceed the negative supply")
    Vsw = (v["Vp"] - v["Vn"] - 2 * v["Vm"]) / 2
    if Vsw <= 0:
        raise CalcError("Ray payı besleme aralığından büyük: çıkış salınamaz", "Rail headroom exceeds the supply span: no output swing")
    BW = GBW / NG
    Vo = abs(Ga) * Vi
    fp = SR / (2 * math.pi * Vo) if Vo > 0 else float("inf")
    if cfg == 1:
        Rin = R1 / 1e3
    elif cfg == 2:
        Rin = ("op-amp girişi (MΩ–TΩ)", "op-amp input (MΩ–TΩ)")
    else:
        Rin = 2 * R1 / 1e3
    R3 = (std(par(R1, Rf), n) / 1e3 if Rf > 0 else 0.0) if cfg != 3 else ("gerekmez (dengeli)", "not needed (balanced)")
    t = v["tol"] / 100
    cmrr = 20 * math.log10((1 + abs(Ga)) / (4 * t)) if cfg == 3 else ("yalnız fark kuvvetlendiricide", "difference amplifier only")
    return {"Rf": Rf / 1e3, "Ga": Ga, "GdB": 20 * math.log10(abs(Ga)), "err": (abs(Ga) / G - 1) * 100, "NG": NG,
            "Rin": Rin, "R3": R3, "BW": BW / 1e3, "Gf": abs(Ga) / math.sqrt(1 + (f / BW) ** 2), "Vo": Vo, "Vsw": Vsw,
            "fp": fp / 1e3, "cmrr": cmrr}


OPAMP = Calc(
    id="opamp", module="electronics",
    name=("İşlemsel kuvvetlendirici (op-amp)", "Operational amplifier (op-amp)"),
    desc=("Eviren, evirmeyen ve fark kuvvetlendirici: istenen kazanç için E24 / E96 geri besleme direnci, gerçek kazanç, "
          "giriş direnci, kutuplama dengeleme direnci, kazanç–bant genişliği çarpımından kapalı çevrim bant genişliği, "
          "inceleme frekansında kazanç, slew rate'ten tam güç bant genişliği, beslemeye göre çıkış salınımı denetimi ve "
          "fark kuvvetlendiricide direnç toleransından en kötü CMRR.",
          "Inverting, non-inverting and difference amplifier: E24 / E96 feedback resistor for the wanted gain, actual "
          "gain, input resistance, bias-compensation resistor, closed-loop bandwidth from GBW, gain at the frequency of "
          "interest, full-power bandwidth from slew rate, output swing check against the supplies and worst-case CMRR "
          "from resistor tolerance for the difference amplifier."),
    inputs=[
        In("cfg", "", ("devre", "circuit"), "", 1, choices=OPAMP_CFG),
        In("G", "|G|", ("istenen kazanç (mutlak)", "wanted gain (magnitude)"), "V/V", 10, 0.01, 1e6, 3, 1),
        In("R1", "R_1", ("giriş direnci R₁", "input resistor R₁"), "kΩ", 10, 0.01, 1e5, 2, 1),
        In("ser", "", ("direnç serisi", "resistor series"), "", 24, choices=SER_FINE),
        In("tol", "t", ("direnç toleransı", "resistor tolerance"), "%", 1, choices=TOL_CHOICES,
           show=lambda v: round(v["cfg"]) == 3),
        In("GBW", "GBW", ("kazanç–bant genişliği çarpımı", "gain–bandwidth product"), "MHz", 1, 1e-4, 1e5, 3, 0.1),
        In("SR", "SR", ("slew rate", "slew rate"), "V/µs", 0.5, 1e-4, 1e5, 3, 0.1),
        In("Vp", "V_+", ("pozitif besleme", "positive supply"), "V", 12, -100, 1000, 2, 1),
        In("Vn", "V_−", ("negatif besleme (tek beslemede 0)", "negative supply (0 for single supply)"), "V", -12, -1000, 100, 2, 1),
        In("Vm", "ΔV_ray", ("çıkışın raya en yakın yaklaşımı", "output headroom to each rail"), "V", 1.5, 0, 50, 2, 0.1),
        In("Vi", "v_i", ("giriş sinyali genliği (tepe)", "input signal amplitude (peak)"), "V", 0.5, 1e-6, 1000, 4, 0.1),
        In("f", "f", ("sinyal frekansı", "signal frequency"), "kHz", 5, 1e-6, 1e6, 3, 1),
    ],
    outputs=[
        Out("Rf", "R_f", ("geri besleme direnci (standart)", "feedback resistor (standard)"), "kΩ",
            "|G|·R_1 (eviren, fark) · (G − 1)·R_1 (evirmeyen)"),
        Out("Ga", "G", ("gerçek kazanç", "actual gain"), "V/V", "−R_f/R_1 · 1 + R_f/R_1 · R_f/R_1"),
        Out("GdB", "G_dB", ("kazanç", "gain"), "dB", "20·log₁₀|G|"),
        Out("err", "e_G", ("kazanç hatası", "gain error"), "%"),
        Out("NG", "β⁻¹", ("gürültü kazancı", "noise gain"), "V/V", "1 + R_f/R_1"),
        Out("Rin", "R_g", ("giriş direnci", "input resistance"), "kΩ", "R_1 (eviren) · 2·R_1 (fark)"),
        Out("R3", "R_3", ("kutuplama dengeleme direnci (+ giriş)", "bias-compensation resistor (+ input)"), "kΩ", "R_1∥R_f"),
        Out("BW", "f_−3dB", ("kapalı çevrim bant genişliği", "closed-loop bandwidth"), "kHz", "GBW / (1 + R_f/R_1)"),
        Out("Gf", "|G(f)|", ("sinyal frekansında kazanç", "gain at signal frequency"), "V/V", "|G| / √(1 + (f/f_−3dB)²)"),
        Out("Vo", "v_o", ("çıkış genliği (tepe)", "output amplitude (peak)"), "V", "|G|·v_i"),
        Out("Vsw", "v_o,maks", ("kullanılabilir çıkış salınımı (tepe)", "usable output swing (peak)"), "V", "(V_+ − V_− − 2·ΔV_ray) / 2"),
        Out("fp", "f_p", ("tam güç bant genişliği", "full-power bandwidth"), "kHz", "SR / (2π·v_o)"),
        Out("cmrr", "CMRR", ("en kötü ortak kip bastırma (dirençten)", "worst-case CMRR (from resistors)"), "dB", "(1 + G) / (4t)"),
    ],
    fn=_opamp,
    refs=("Franco: Design with Operational Amplifiers and Analog ICs, 4. bas., bölüm 1, 6",
          "Texas Instruments SLOA058: Op Amps for Everyone, bölüm 3, 8",
          "Analog Devices MT-033: Voltage Feedback Op Amp Gain and Bandwidth"),
)


def _opamp_chk(v, r):
    n = Notes()
    n.le(("Çıkış genliği", "Output amplitude"), r["Vo"], r["Vsw"], "V", warn=0.9,
         hint=(": çıkış raya dayanır (kırpılma)", ": output hits the rail (clipping)"))
    f = v["f"]
    if f > r["fp"]:
        n.add(BAD, "Sinyal frekansı {} kHz > tam güç bant genişliği {} kHz: slew rate bozulması (üçgenleşme)",
              "Signal {} kHz > full-power bandwidth {} kHz: slew-rate distortion", f, r["fp"])
    else:
        n.add(OK, "Slew rate yeterli: f = {} kHz ≤ f_p = {} kHz", "Slew rate adequate: f = {} kHz ≤ f_p = {} kHz", f, r["fp"])
    if f > r["BW"]:
        n.add(BAD, "Sinyal frekansı kapalı çevrim bant genişliğinin ({} kHz) üstünde", "Signal above the closed-loop bandwidth ({} kHz)", r["BW"])
    elif f > 0.1 * r["BW"]:
        n.add(WARN, "f > bant genişliğinin 1/10'u: kazanç %{} düşük (daha büyük GBW'li op-amp seçin)",
              "f > 1/10 of the bandwidth: gain is {} % low (choose a higher-GBW op-amp)", (1 - r["Gf"] / abs(r["Ga"])) * 100)
    if abs(r["err"]) > 1:
        n.add(WARN, "Kazanç hatası %{}: E96 serisi ya da başka R₁ deneyin", "Gain error {} %: try E96 or another R₁", r["err"])
    for name, R in (("R₁", v["R1"]), ("R_f", r["Rf"])):
        if R == 0:
            continue
        if R < 1:
            n.add(WARN, "{} = {} kΩ < 1 kΩ: çıkışı ve kaynağı fazla yükler", "{} = {} kΩ < 1 kΩ: loads the output and the source", name, R)
        elif R > 1000:
            n.add(WARN, "{} = {} kΩ > 1 MΩ: kutuplama akımı hatası, ısıl gürültü ve kaçak artar",
                  "{} = {} kΩ > 1 MΩ: bias-current error, thermal noise and leakage grow", name, R)
    if round(v["cfg"]) == 3 and isinstance(r["cmrr"], float) and r["cmrr"] < 60:
        n.add(WARN, "Dirençlerden gelen CMRR {} dB < 60 dB: daha sıkı toleranslı (eşleşmiş) dirençler kullanın",
              "Resistor-limited CMRR {} dB < 60 dB: use tighter (matched) resistors", r["cmrr"])
    return n


# ================================================================ 555 zamanlayıcı
LN2, LN3 = math.log(2), math.log(3)
T555_MODES = ((1, ("kararsız: R₁, R₂, C'den", "astable: from R₁, R₂, C")),
              (2, ("kararsız: hedef f ve görev oranından", "astable: from target f and duty")),
              (3, ("tek kararlı (monostable)", "monostable")))
I_THRESH = 0.25e-6     # NE555 eşik akımı (en çok), R₁ + R₂ üst sınırını belirler


def _timer(v):
    m = round(v["mode"])
    C = v["C"] * 1e-9
    dio = round(v["dio"]) == 1
    if C <= 0:
        raise CalcError("C sıfırdan büyük olmalı", "C must be positive")
    if m == 2:
        f, D = v["ft"], v["Dt"] / 100
        if not 0 < D < 1 or f <= 0:
            raise CalcError("Görev oranı %0–100 arasında, frekans pozitif olmalı", "Duty must be within 0–100 %, frequency positive")
        th, tl = D / f, (1 - D) / f
        R2 = std(tl / (LN2 * C), v["ser"])
        R1x = th / (LN2 * C) - (0 if dio else R2)
        if R1x < 100:
            raise CalcError("Diyotsuz kararsız devrede görev oranı %50'nin üstünde olmalı (ya da R₂'ye paralel diyot ekleyin)",
                            "Without a diode the astable duty must exceed 50 % (or add a diode across R₂)")
        R1 = std(R1x, v["ser"])
    else:
        R1, R2 = v["R1"] * 1e3, v["R2"] * 1e3
    if R1 <= 0 or (m != 3 and R2 <= 0):
        raise CalcError("Dirençler sıfırdan büyük olmalı", "Resistors must be positive")
    Vcc = v["Vcc"]
    if m == 3:
        T = LN3 * R1 * C
        return {"R1": R1 / 1e3, "R2": NA, "th": T * 1e3, "tl": ("tetiklenene kadar", "until triggered"), "T": T * 1e3,
                "f": ("tek darbe", "single pulse"), "D": ("tek darbe", "single pulse"), "Idis": Vcc / R1 * 1e3,
                "_R": R1, "_m": m}
    th = LN2 * (R1 if dio else R1 + R2) * C
    tl = LN2 * R2 * C
    T = th + tl
    return {"R1": R1 / 1e3, "R2": R2 / 1e3, "th": th * 1e3, "tl": tl * 1e3, "T": T * 1e3, "f": 1 / T, "D": th / T * 100,
            "Idis": (Vcc / R1 + 2 / 3 * Vcc / R2) * 1e3, "_R": R1 + R2, "_m": m}


TIMER = Calc(
    id="timer555", module="electronics",
    name=("555 zamanlayıcı", "555 timer"),
    desc=("NE555 / TLC555 kararsız (osilatör) ve tek kararlı (darbe) devre: R₁, R₂, C'den yüksek ve düşük süreler, "
          "frekans, görev oranı; ya da hedef frekans ve görev oranından E24 / E96 dirençler. R₂'ye paralel diyotla %50 "
          "altı görev oranı. Kondansatör 1/3 ile 2/3 V_CC arasında dolup boşalır.",
          "NE555 / TLC555 astable (oscillator) and monostable (pulse) circuit: high and low times, frequency and duty "
          "from R₁, R₂, C; or E24 / E96 resistors from a target frequency and duty. A diode across R₂ allows duty below "
          "50 %. The capacitor swings between 1/3 and 2/3 V_CC."),
    inputs=[
        In("mode", "", ("çalışma", "mode"), "", 1, choices=T555_MODES),
        In("R1", "R_1", ("direnç R₁", "resistor R₁"), "kΩ", 10, 0.01, 1e5, 2, 1, show=lambda v: round(v["mode"]) != 2),
        In("R2", "R_2", ("direnç R₂", "resistor R₂"), "kΩ", 47, 0.01, 1e5, 2, 1, show=lambda v: round(v["mode"]) == 1),
        In("ft", "f", ("hedef frekans", "target frequency"), "Hz", 1000, 1e-4, 1e7, 3, 100, show=lambda v: round(v["mode"]) == 2),
        In("Dt", "D", ("hedef görev oranı", "target duty cycle"), "%", 60, 1, 99, 1, 5, show=lambda v: round(v["mode"]) == 2),
        In("ser", "", ("direnç serisi", "resistor series"), "", 24, choices=SER_FINE, show=lambda v: round(v["mode"]) == 2),
        In("dio", "", ("R₂'ye paralel diyot", "diode across R₂"), "", 0, choices=((0, ("yok", "no")), (1, ("var", "yes"))),
           show=lambda v: round(v["mode"]) != 3),
        In("C", "C", ("zamanlama kondansatörü", "timing capacitor"), "nF", 100, 0.01, 1e8, 3, 10),
        In("Vcc", "V_CC", ("besleme gerilimi", "supply voltage"), "V", 9, 2, 18, 2, 1),
    ],
    outputs=[
        Out("R1", "R_1", ("R₁ (kullanılan)", "R₁ (used)"), "kΩ"),
        Out("R2", "R_2", ("R₂ (kullanılan)", "R₂ (used)"), "kΩ"),
        Out("th", "t_H", ("yüksek süre (darbe)", "high time (pulse)"), "ms", "ln2·(R_1 + R_2)·C · ln3·R_1·C"),
        Out("tl", "t_L", ("düşük süre", "low time"), "ms", "ln2·R_2·C"),
        Out("T", "T", ("periyot / darbe süresi", "period / pulse width"), "ms", "t_H + t_L"),
        Out("f", "f", ("frekans", "frequency"), "Hz", "1,443 / ((R_1 + 2R_2)·C)"),
        Out("D", "D", ("görev oranı", "duty cycle"), "%", "t_H / T"),
        Out("Idis", "I_dis", ("boşaltma ucu tepe akımı", "discharge pin peak current"), "mA", "V_CC/R_1 + (2/3)V_CC/R_2"),
    ],
    fn=_timer,
    refs=("Texas Instruments NE555 veri sayfası (SLFS022), uygulama bilgisi 8.3",
          "Texas Instruments TLC555 veri sayfası (SLFS043)",
          "Horowitz, Hill: The Art of Electronics, 3. bas., 7.2.3"),
)


def _timer_chk(v, r):
    n = Notes()
    R1 = r["R1"]
    if R1 < 1:
        n.add(WARN, "R₁ = {} kΩ < 1 kΩ: boşaltma transistörü fazla akım çeker", "R₁ = {} kΩ < 1 kΩ: discharge transistor current too high", R1)
    Rmax = v["Vcc"] / (3 * I_THRESH)
    n.le(("R₁ + R₂", "R₁ + R₂"), r["_R"] / 1e6, Rmax / 1e6, "MΩ", warn=0.5,
         hint=(": eşik akımı (0,25 µA) zamanlamayı bozar", ": threshold current (0.25 µA) upsets timing"))
    if v["C"] < 1:
        n.add(WARN, "C = {} nF < 1 nF: kaçak ve parazitik kapasite zamanlamayı bozar", "C = {} nF < 1 nF: stray capacitance upsets timing", v["C"])
    if isinstance(r["f"], float):
        if r["f"] > 100e3:
            n.add(WARN, "f = {} Hz > 100 kHz: bipolar NE555 için yüksek, CMOS TLC555 kullanın",
                  "f = {} Hz > 100 kHz: high for the bipolar NE555, use the CMOS TLC555", r["f"])
        if round(v["mode"]) == 2:
            e = (r["f"] / v["ft"] - 1) * 100
            lvl = OK if abs(e) <= 5 else WARN
            n.add(lvl, "Standart dirençlerle frekans hatası %{}", "Frequency error with standard resistors {} %", e)
    n.add(OK, "Zamanlama doğruluğu ≈ %1 (555) + kondansatör toleransı (seramik X7R %10, film %5)",
          "Timing accuracy ≈ 1 % (555) + capacitor tolerance (ceramic X7R 10 %, film 5 %)")
    return n


# ================================================================ doğrusal regülatör ve soğutucu
def _linreg(v):
    Vin, Vo, IL, Iq = v["Vin"], v["Vo"], v["IL"] / 1e3, v["Iq"] / 1e3
    if Vin <= Vo:
        raise CalcError("Giriş gerilimi çıkıştan büyük olmalı", "Input voltage must exceed the output")
    P = (Vin - Vo) * IL + Vin * Iq
    Ta, Tjm = v["Ta"], v["Tjmax"]
    Rjc, Rcs, Rsa, Rja = v["Rjc"], v["Rcs"], v["Rsa"], v["Rja"]
    req = (Tjm - Ta) / P - Rjc - Rcs if P > 0 else float("inf")
    Tj = Ta + P * (Rjc + Rcs + Rsa)
    return {"P": P, "eta": Vo * IL / (Vin * (IL + Iq)) * 100, "head": Vin - Vo - v["Vdo"], "Vinmin": Vo + v["Vdo"],
            "Tj0": Ta + P * Rja, "Pmax0": (Tjm - Ta) / Rja,
            "Rsareq": req if req > 0 else ("olanaksız: kayıp çok yüksek", "impossible: loss too high"),
            "Tj": Tj, "Tc": Ta + P * (Rcs + Rsa), "Ts": Ta + P * Rsa}


LINREG = Calc(
    id="linear_reg", module="electronics",
    name=("Doğrusal regülatör ve soğutucu", "Linear regulator and heat sink"),
    desc=("78xx / LDO doğrusal regülatör: kayıp güç, verim, düşüm (dropout) payı, soğutucusuz eklem sıcaklığı, "
          "gereken soğutucu ısıl direnci R_θsa ve verilen soğutucuyla eklem, kılıf, soğutucu sıcaklıkları "
          "(ısıl direnç zinciri Tj → kılıf → soğutucu → ortam).",
          "78xx / LDO linear regulator: dissipation, efficiency, dropout headroom, junction temperature without a heat "
          "sink, required heat-sink resistance R_θsa and the junction, case and sink temperatures with the given sink "
          "(thermal chain junction → case → sink → ambient)."),
    inputs=[
        In("Vin", "V_in", ("giriş gerilimi (en yüksek)", "input voltage (maximum)"), "V", 12, 0.1, 1000, 2, 0.5),
        In("Vo", "V_out", ("çıkış gerilimi", "output voltage"), "V", 5, 0.1, 1000, 2, 0.1),
        In("IL", "I_L", ("yük akımı", "load current"), "mA", 500, 0, 1e5, 1, 50),
        In("Iq", "I_q", ("boşta (toprak) akımı", "quiescent (ground) current"), "mA", 5, 0, 1000, 3, 0.5),
        In("Vdo", "V_do", ("düşüm gerilimi (78xx ≈ 2 V, LDO 0,1–0,5 V)", "dropout voltage (78xx ≈ 2 V, LDO 0.1–0.5 V)"), "V", 2,
           0, 20, 2, 0.1),
        In("Ta", "T_a", ("ortam sıcaklığı", "ambient temperature"), "°C", 40, -60, 200, 1, 5),
        In("Tjmax", "T_j,maks", ("en yüksek eklem sıcaklığı", "maximum junction temperature"), "°C", 125, 50, 250, 0, 5),
        In("Rjc", "R_θjc", ("eklem–kılıf ısıl direnci", "junction–case thermal resistance"), "K/W", 5, 0, 200, 2, 0.5),
        In("Rcs", "R_θcs", ("kılıf–soğutucu (macun / ped)", "case–sink (grease / pad)"), "K/W", 0.5, 0, 50, 2, 0.1),
        In("Rsa", "R_θsa", ("soğutucu–ortam (seçilen soğutucu)", "sink–ambient (chosen heat sink)"), "K/W", 10, 0, 500, 2, 1),
        In("Rja", "R_θja", ("eklem–ortam, soğutucusuz (TO-220 ≈ 65)", "junction–ambient, no sink (TO-220 ≈ 65)"), "K/W", 65,
           0.1, 1000, 1, 5),
    ],
    outputs=[
        Out("P", "P_D", ("regülatör kaybı", "regulator dissipation"), "W", "(V_in − V_out)·I_L + V_in·I_q"),
        Out("eta", "η", ("verim", "efficiency"), "%", "V_out·I_L / (V_in·(I_L + I_q))"),
        Out("head", "ΔV", ("düşüm payı", "dropout headroom"), "V", "V_in − V_out − V_do"),
        Out("Vinmin", "V_in,min", ("en düşük giriş gerilimi", "minimum input voltage"), "V", "V_out + V_do"),
        Out("Tj0", "T_j0", ("soğutucusuz eklem sıcaklığı", "junction temperature without sink"), "°C", "T_a + P_D·R_θja"),
        Out("Pmax0", "P_maks0", ("soğutucusuz izin verilen kayıp", "allowed dissipation without sink"), "W", "(T_j,maks − T_a) / R_θja"),
        Out("Rsareq", "R_θsa,ger", ("gereken soğutucu ısıl direnci", "required heat-sink resistance"), "K/W",
            "(T_j,maks − T_a)/P_D − R_θjc − R_θcs"),
        Out("Tj", "T_j", ("soğutucuyla eklem sıcaklığı", "junction temperature with sink"), "°C", "T_a + P_D·(R_θjc + R_θcs + R_θsa)"),
        Out("Tc", "T_c", ("kılıf sıcaklığı", "case temperature"), "°C", "T_a + P_D·(R_θcs + R_θsa)"),
        Out("Ts", "T_s", ("soğutucu sıcaklığı", "heat-sink temperature"), "°C", "T_a + P_D·R_θsa"),
    ],
    fn=_linreg,
    refs=("onsemi MC7800 veri sayfası (ısıl direnç, düşüm gerilimi)",
          "Texas Instruments SNVA509: Semiconductor and IC Package Thermal Metrics",
          "Texas Instruments SLVA118: Understanding the terms and definitions of LDO voltage regulators"),
)


def _linreg_chk(v, r):
    n = Notes()
    h = r["head"]
    if h < 0:
        n.add(BAD, "Düşüm payı {} V < 0: regülatör regüle edemez (V_in ≥ {} V olmalı)",
              "Dropout headroom {} V < 0: no regulation (V_in ≥ {} V needed)", h, r["Vinmin"])
    elif h < 0.3:
        n.add(WARN, "Düşüm payı {} V: dalgalanma ve yük geçişinde regülasyon kaybolabilir", "Dropout headroom {} V: regulation may drop out on ripple", h)
    else:
        n.add(OK, "Düşüm payı {} V ≥ 0,3 V", "Dropout headroom {} V ≥ 0.3 V", h)
    Tjm = v["Tjmax"]
    if r["Tj0"] <= Tjm:
        n.add(OK, "Soğutucu gerekmez: T_j0 = {} °C ≤ {} °C", "No heat sink needed: T_j0 = {} °C ≤ {} °C", r["Tj0"], Tjm)
        if r["Tj0"] > 0.85 * Tjm:
            n.add(WARN, "Soğutucusuz T_j0 = {} °C sınıra yakın; ömür için küçük bir soğutucu önerilir",
                  "T_j0 = {} °C without sink is near the limit; a small sink is advised", r["Tj0"])
    else:
        n.le(("Soğutucuyla T_j", "T_j with sink"), r["Tj"], Tjm, "°C", warn=0.85,
             hint=(": daha büyük soğutucu (küçük R_θsa) seçin", ": choose a larger sink (lower R_θsa)"))
    if isinstance(r["Rsareq"], tuple):
        n.add(BAD, "Kayıp {} W: kılıf ısıl direnci tek başına sınırı aşıyor, anahtarlamalı regülatör kullanın",
              "Dissipation {} W: the package alone exceeds the limit, use a switching regulator", r["P"])
    if r["eta"] < 50:
        n.add(WARN, "Verim %{}: anahtarlamalı (buck) dönüştürücü düşünün", "Efficiency {} %: consider a switching (buck) converter", r["eta"])
    return n


# ================================================================ DC-DC dönüştürücü
DCDC_TOPO = ((1, ("buck (düşürücü)", "buck (step-down)")), (2, ("boost (yükseltici)", "boost (step-up)")),
             (3, ("buck-boost (eviren)", "buck-boost (inverting)")))


class Conv:
    """Seçilen topolojide görev oranı, bobinin iletim gerilimi ve ortalama bobin akımı (verimle düzeltilmiş D)."""

    def __init__(self, topo, Vo, Io, eta):
        self.t, self.Vo, self.Io, self.eta = topo, Vo, Io, eta

    def D(self, Vin):
        if self.t == 1:
            return self.Vo / (Vin * self.eta)
        if self.t == 2:
            return 1 - Vin * self.eta / self.Vo
        return self.Vo / (Vin * self.eta + self.Vo)

    def von(self, Vin):
        return Vin - self.Vo if self.t == 1 else Vin

    def IL(self, Vin):
        return self.Io if self.t == 1 else self.Io / (1 - self.D(Vin))

    def ripple(self, Vin, L, f):
        return self.von(Vin) * self.D(Vin) / (L * f)


def _dcdc(v):
    t = round(v["topo"])
    Vmin, Vmax, Vo, Io = v["Vmin"], v["Vmax"], v["Vo"], v["Io"]
    f, rr, eta = v["fsw"] * 1e3, v["r"] / 100, v["eta"] / 100
    if Vmax < Vmin:
        raise CalcError("En yüksek giriş en düşük girişten küçük olamaz", "Maximum input cannot be below the minimum")
    if Vo <= 0 or Io <= 0 or f <= 0:
        raise CalcError("Çıkış gerilimi, akımı ve frekans pozitif olmalı", "Output voltage, current and frequency must be positive")
    cv = Conv(t, Vo, Io, eta)
    if t == 1 and cv.D(Vmin) >= 0.98:
        raise CalcError("Buck için en düşük giriş, çıkış / verimden büyük olmalı", "Buck needs minimum input above output / efficiency")
    if t == 2 and cv.D(Vmax) <= 0.02:
        raise CalcError("Boost için çıkış, en yüksek giriş × verimden büyük olmalı", "Boost needs output above maximum input × efficiency")
    pts = [Vmin, Vmax]
    if t == 2 and Vmin < Vo / (2 * eta) < Vmax:
        pts.append(Vo / (2 * eta))                    # boost dalgalanmasının en büyük olduğu giriş
    dIt = rr * cv.IL(Vmin)
    Lreq = max(cv.von(x) * cv.D(x) / (f * dIt) for x in pts)
    L = std(Lreq * 1e6, 12, "up") / 1e6
    dI = max(cv.ripple(x, L, f) for x in pts)
    Ipk = max(cv.IL(x) + cv.ripple(x, L, f) / 2 for x in pts)
    if t == 1:
        Icrit = dI / 2
    else:
        Icrit = max((1 - cv.D(x)) * cv.ripple(x, L, f) / 2 for x in pts)
    dVo, esr = v["dVo"] / 1e3, v["esr"] / 1e3
    Dmax = max(cv.D(x) for x in pts)
    if t == 1:
        dVe = dI * esr
        C = dI / (8 * f * (dVo - dVe)) if dVo > dVe else None
    else:
        dVe = Ipk * esr
        C = Io * Dmax / (f * (dVo - dVe)) if dVo > dVe else None
    Pout = Vo * Io
    Dmin = min(cv.D(x) for x in pts)
    return {"Dmin": Dmin * 100, "Dmax": Dmax * 100, "ton": Dmin / f * 1e9, "Lreq": Lreq * 1e6, "L": L * 1e6, "dI": dI,
            "Ipk": Ipk, "ILav": max(cv.IL(x) for x in pts), "Icrit": Icrit,
            "mode": ("CCM (sürekli akım)", "CCM (continuous)") if Io > Icrit else ("DCM (kesintili akım)", "DCM (discontinuous)"),
            "C": C * 1e6 if C else ("ESR çok yüksek", "ESR too high"), "dVesr": dVe * 1e3,
            "Vsw": {1: Vmax, 2: Vo, 3: Vmax + Vo}[t], "Iin": Pout / eta / Vmin, "Ploss": Pout / eta - Pout,
            "_cv": cv, "_f": f}


DCDC = Calc(
    id="dcdc", module="electronics",
    name=("DC-DC dönüştürücü (buck, boost)", "DC-DC converter (buck, boost)"),
    desc=("Buck, boost ve eviren buck-boost dönüştürücü güç katı: giriş aralığında görev oranı, dalgalanma oranından "
          "gereken endüktans ve üstteki E12 değeri, bobin dalgalanması ve tepe akımı (doyma akımı seçimi), CCM / DCM "
          "sınır yük akımı, çıkış dalgalanması için kondansatör (ESR dahil), anahtar gerilimi, giriş akımı ve kayıp.",
          "Buck, boost and inverting buck-boost power stage: duty cycle over the input range, inductance from the ripple "
          "ratio and the next higher E12 value, inductor ripple and peak current (saturation rating), CCM / DCM boundary "
          "load, output capacitor for the ripple target (ESR included), switch voltage, input current and loss."),
    inputs=[
        In("topo", "", ("topoloji", "topology"), "", 1, choices=DCDC_TOPO),
        In("Vmin", "V_in,min", ("en düşük giriş gerilimi", "minimum input voltage"), "V", 10, 0.1, 2000, 2, 1),
        In("Vmax", "V_in,maks", ("en yüksek giriş gerilimi", "maximum input voltage"), "V", 14, 0.1, 2000, 2, 1),
        In("Vo", "V_out", ("çıkış gerilimi (mutlak)", "output voltage (magnitude)"), "V", 5, 0.1, 2000, 2, 0.1),
        In("Io", "I_out", ("çıkış akımı", "output current"), "A", 2, 0.001, 1000, 3, 0.1),
        In("fsw", "f_sw", ("anahtarlama frekansı", "switching frequency"), "kHz", 500, 1, 1e5, 1, 50),
        In("r", "r", ("bobin dalgalanma oranı ΔI_L / I_L (%20–40)", "inductor ripple ratio ΔI_L / I_L (20–40 %)"), "%", 30, 1, 200,
           0, 5),
        In("dVo", "ΔV_out", ("izin verilen çıkış dalgalanması (tepe-tepe)", "allowed output ripple (peak-peak)"), "mV", 50, 0.1,
           1e5, 1, 5),
        In("esr", "ESR", ("çıkış kondansatörü ESR", "output capacitor ESR"), "mΩ", 10, 0, 1e5, 1, 5),
        In("eta", "η", ("tahmini verim", "estimated efficiency"), "%", 90, 10, 100, 1, 1),
    ],
    outputs=[
        Out("Dmin", "D_min", ("en küçük görev oranı", "minimum duty cycle"), "%", "buck V_o/(V_in·η) · boost 1 − V_in·η/V_o"),
        Out("Dmax", "D_maks", ("en büyük görev oranı", "maximum duty cycle"), "%", "buck-boost V_o/(V_in·η + V_o)"),
        Out("ton", "t_on,min", ("en kısa iletim süresi", "minimum on-time"), "ns", "D_min / f_sw"),
        Out("Lreq", "L_ger", ("gereken endüktans", "required inductance"), "µH", "V_L·D / (f_sw·r·I_L)"),
        Out("L", "L", ("seçilen endüktans (E12)", "selected inductance (E12)"), "µH"),
        Out("dI", "ΔI_L", ("bobin akımı dalgalanması (en büyük)", "inductor ripple (maximum)"), "A", "V_L·D / (L·f_sw)"),
        Out("Ipk", "I_L,tepe", ("bobin / anahtar tepe akımı", "inductor / switch peak current"), "A", "I_L + ΔI_L/2"),
        Out("ILav", "I_L", ("ortalama bobin akımı (en büyük)", "average inductor current (maximum)"), "A", "buck I_o · boost I_o/(1 − D)"),
        Out("Icrit", "I_o,krit", ("CCM / DCM sınır yük akımı", "CCM / DCM boundary load"), "A", "(1 − D)·ΔI_L/2"),
        Out("mode", "", ("iletim kipi (verilen yükte)", "conduction mode (at given load)"), ""),
        Out("C", "C_out", ("gereken çıkış kondansatörü", "required output capacitance"), "µF",
            "buck ΔI_L/(8·f_sw·ΔV_C) · boost I_o·D/(f_sw·ΔV_C)"),
        Out("dVesr", "ΔV_ESR", ("ESR'den gelen dalgalanma", "ripple from ESR"), "mV", "ΔI_L·ESR · I_L,tepe·ESR"),
        Out("Vsw", "V_SW", ("anahtar / diyot gerilim zorlaması", "switch / diode voltage stress"), "V"),
        Out("Iin", "I_in", ("ortalama giriş akımı (V_in,min)", "average input current (V_in,min)"), "A", "V_o·I_o / (η·V_in,min)"),
        Out("Ploss", "P_k", ("toplam kayıp", "total loss"), "W", "P_out·(1/η − 1)"),
    ],
    fn=_dcdc,
    refs=("Texas Instruments SLVA477B: Basic Calculation of a Buck Converter's Power Stage",
          "Texas Instruments SLVA372C: Basic Calculation of a Boost Converter's Power Stage",
          "Texas Instruments SLVA721: Basic Calculation of an Inverting Buck-Boost Power Stage",
          "Erickson, Maksimović: Fundamentals of Power Electronics, 3. bas., bölüm 2, 5"),
)


def _dcdc_chk(v, r):
    n = Notes()
    t = round(v["topo"])
    lim = 90 if t == 1 else 85
    n.le(("En büyük görev oranı", "Maximum duty"), r["Dmax"], lim, "%", warn=0.95,
         hint=(": denetleyicinin en büyük görev oranını aşabilir", ": may exceed the controller's maximum duty"))
    if r["ton"] < 100:
        n.add(WARN, "En kısa iletim süresi {} ns < 100 ns: denetleyicinin t_on,min değerini denetleyin (frekansı düşürün)",
              "Minimum on-time {} ns < 100 ns: check the controller's t_on,min (lower the frequency)", r["ton"])
    if r["mode"][0].startswith("DCM"):
        n.add(WARN, "Verilen yükte kesintili iletim (DCM): I_out = {} A < {} A; denetim döngüsü ve hesap CCM varsayar",
              "Discontinuous conduction at this load: I_out = {} A < {} A; loop and formulas assume CCM", v["Io"], r["Icrit"])
    else:
        n.add(OK, "Sürekli iletim (CCM): yük {} A'in altına inerse DCM'ye geçer", "Continuous conduction (CCM): enters DCM below {} A", r["Icrit"])
    if isinstance(r["C"], tuple):
        n.add(BAD, "ESR dalgalanması {} mV ≥ izin verilen {} mV: düşük ESR'li (seramik) ya da paralel kondansatör",
              "ESR ripple {} mV ≥ allowed {} mV: use low-ESR (ceramic) or parallel capacitors", r["dVesr"], v["dVo"])
    n.add(OK, "Bobin doyma akımı ≥ {} A seçin (tepe akımın %20 üstü)", "Choose inductor saturation current ≥ {} A (20 % above peak)",
          1.2 * r["Ipk"])
    return n


# ================================================================ PCB iz genişliği (IPC-2221)
K_EXT, K_INT = 0.048, 0.024          # IPC-2221 I = k·ΔT^0,44·A^0,725 (A mil², I A, ΔT °C)
OZ_MIL = 1.378                       # 1 oz/ft² bakır kalınlığı [mil] (≈ 35 µm)
RHO_CU, ALPHA_CU = 1.724e-8, 0.00393
MIL = 25.4e-6
OZ_CHOICES = ((0.5, "½ oz (18 µm)"), (1, "1 oz (35 µm)"), (2, "2 oz (70 µm)"), (3, "3 oz (105 µm)"))
LAYERS = ((1, ("dış katman", "external layer")), (2, ("iç katman", "internal layer")))


def ipc_area(I, dT, k):
    """IPC-2221 gereken kesit [mil²]."""
    return (I / (k * dT ** 0.44)) ** (1 / 0.725)


def ipc_current(A, dT, k):
    return k * dT ** 0.44 * A ** 0.725


def _pcb(v):
    I, dT, oz = v["I"], v["dT"], v["oz"]
    if I <= 0 or dT <= 0 or oz <= 0:
        raise CalcError("Akım, sıcaklık artışı ve bakır kalınlığı pozitif olmalı", "Current, temperature rise and copper thickness must be positive")
    k = K_EXT if round(v["layer"]) == 1 else K_INT
    A = ipc_area(I, dT, k)
    tmil = oz * OZ_MIL
    wmil = A / tmil
    w, t = wmil * MIL, tmil * MIL
    rho = RHO_CU * (1 + ALPHA_CU * (v["Ta"] + dT - 20))
    R = rho * v["L"] / 1e3 / (w * t)
    d, tp = v["dvia"] / 1e3, v["tp"] / 1e6
    if d <= 2 * tp:
        raise CalcError("Via delik çapı kaplama kalınlığının iki katından büyük olmalı", "Via drill must exceed twice the plating thickness")
    Av = math.pi * tp * (d - tp) / MIL ** 2
    Iv = ipc_current(Av, dT, K_EXT)
    return {"A": A, "w": w * 1e3, "wmil": wmil, "R": R * 1e3, "dV": I * R * 1e3, "P": I * I * R * 1e3,
            "Iv": Iv, "nv": float(math.ceil(I / Iv - 1e-9)), "_k": k, "_t": t * 1e3}


PCB = Calc(
    id="pcb_trace", module="electronics",
    name=("PCB iz genişliği (IPC-2221)", "PCB trace width (IPC-2221)"),
    desc=("Akım ve izin verilen sıcaklık artışından IPC-2221 ile gereken iz kesiti ve genişliği (dış / iç katman, "
          "½–3 oz bakır), çalışma sıcaklığında iz direnci, gerilim düşümü ve kayıp; via başına akım ve gereken via sayısı. "
          "IPC-2152 iç katmanlar için daha az tutucu sonuç verir.",
          "Required trace cross-section and width from current and allowed temperature rise per IPC-2221 (external / "
          "internal layer, ½–3 oz copper), trace resistance at operating temperature, voltage drop and loss; current per "
          "via and number of vias. IPC-2152 is less conservative for inner layers."),
    inputs=[
        In("I", "I", ("akım", "current"), "A", 2, 0.001, 100, 3, 0.5),
        In("dT", "ΔT", ("izin verilen sıcaklık artışı", "allowed temperature rise"), "°C", 10, 1, 150, 1, 5),
        In("oz", "t", ("bakır kalınlığı", "copper weight"), "", 1, choices=OZ_CHOICES),
        In("layer", "", ("katman", "layer"), "", 1, choices=LAYERS),
        In("L", "ℓ", ("iz uzunluğu", "trace length"), "mm", 50, 0.1, 1e5, 1, 10),
        In("Ta", "T_a", ("ortam (kart) sıcaklığı", "ambient (board) temperature"), "°C", 25, -60, 200, 1, 5),
        In("dvia", "d_via", ("via delik çapı", "via drill diameter"), "mm", 0.3, 0.05, 10, 2, 0.05),
        In("tp", "t_kap", ("via kaplama kalınlığı", "via plating thickness"), "µm", 25, 5, 200, 1, 5),
    ],
    outputs=[
        Out("A", "A", ("gereken kesit", "required cross-section"), "mil²", "(I / (k·ΔT^0,44))^(1/0,725)"),
        Out("w", "w", ("iz genişliği", "trace width"), "mm", "A / t"),
        Out("wmil", "w", ("iz genişliği", "trace width"), "mil"),
        Out("R", "R", ("iz direnci (T_a + ΔT'de)", "trace resistance (at T_a + ΔT)"), "mΩ", "ρ(T)·ℓ / (w·t)"),
        Out("dV", "ΔV", ("gerilim düşümü", "voltage drop"), "mV", "I·R"),
        Out("P", "P", ("izdeki kayıp", "trace loss"), "mW", "I²·R"),
        Out("Iv", "I_via", ("via başına akım (aynı ΔT)", "current per via (same ΔT)"), "A", "A_via = π·t_kap·(d_via − t_kap)"),
        Out("nv", "n_via", ("gereken via sayısı", "vias needed"), "", "⌈I / I_via⌉"),
    ],
    fn=_pcb,
    refs=("IPC-2221B: Generic Standard on Printed Board Design, 6.2 (iletken akım taşıma kapasitesi)",
          "IPC-2152: Standard for Determining Current Carrying Capacity in Printed Board Design",
          "IEC 60028 — bakırın özdirenci 1,724·10⁻⁸ Ω·m, α = 0,00393 1/K (20 °C)"),
)


def _pcb_chk(v, r):
    n = Notes()
    ext = round(v["layer"]) == 1
    Imax = 35 if ext else 17.5
    if v["I"] > Imax or r["wmil"] > 400 or not 10 <= v["dT"] <= 100:
        n.add(WARN, "IPC-2221 eğrileri dışında (I ≤ {} A, w ≤ 400 mil, ΔT 10–100 °C): IPC-2152 ya da ısıl benzetim kullanın",
              "Outside the IPC-2221 charts (I ≤ {} A, w ≤ 400 mil, ΔT 10–100 °C): use IPC-2152 or thermal simulation", Imax)
    else:
        n.add(OK, "IPC-2221 geçerlilik aralığında", "Within the IPC-2221 validity range")
    w = r["w"]
    if w < 0.1:
        n.add(WARN, "Genişlik {} mm < 0,1 mm (4 mil): standart üretim sınırının altında; en az 0,15 mm çizin",
              "Width {} mm < 0.1 mm (4 mil): below the standard process limit; draw at least 0.15 mm", w)
    if not ext:
        n.add(OK, "İç katman: IPC-2152'ye göre IPC-2221 iç katman sonucu çok tutucu (dış katmanla yakın akım taşır)",
              "Internal layer: per IPC-2152 the IPC-2221 internal result is very conservative")
    return n


# ================================================================ pil ömrü
def _battery(v):
    C, T = v["C"], v["T"]
    ta, ttx = v["ta"], v["ttx"]
    ts = T - ta - ttx
    if ts < 0:
        raise CalcError("Periyot, etkin ve gönderim sürelerinin toplamından kısa olamaz", "Period cannot be shorter than active + transmit time")
    if C <= 0 or T <= 0:
        raise CalcError("Kapasite ve periyot pozitif olmalı", "Capacity and period must be positive")
    Qa, Qt, Qs = v["Ia"] * ta, v["Itx"] * ttx, v["Is"] / 1e3 * ts      # mA·s
    Q = Qa + Qt + Qs
    Iavg = Q / T
    if Iavg <= 0:
        raise CalcError("Ortalama akım sıfır", "Average current is zero")
    Isd = C * v["sd"] / 100 / (30 * 24)                              # mA eşdeğeri (aylık yüzde)
    k = v["k"]
    peu = min(1.0, (C / (Iavg * v["Hr"])) ** (k - 1)) if k > 1 else 1.0
    Cuse = C * peu * v["der"] / 100
    life = Cuse / (Iavg + Isd)
    return {"Iavg": Iavg, "duty": (ta + ttx) / T * 100, "Pavg": v["Vb"] * Iavg, "Ecyc": v["Vb"] * Q,
            "ssleep": Qs / Q * 100, "Isd": Isd * 1e3, "Cuse": Cuse, "life_h": life, "life_d": life / 24,
            "life_y": life / (24 * 365.25), "_Q": (Qa, Qt, Qs), "_peu": peu}


BATTERY = Calc(
    id="battery_life", module="electronics",
    name=("Pil ömrü (gömülü sistem)", "Battery life (embedded system)"),
    desc=("Uyku / uyanma çevrimiyle çalışan cihaz: etkin, gönderim (radyo) ve uyku akımlarının ağırlıklı ortalaması, "
          "görev oranı, çevrim enerjisi, kendiliğinden boşalma (eşdeğer akım), kullanılabilir kapasite (sıcaklık, kesme "
          "gerilimi payı; isteğe bağlı Peukert) ve saat / gün / yıl olarak ömür.",
          "Duty-cycled device: weighted average of active, transmit (radio) and sleep currents, duty cycle, energy per "
          "cycle, self-discharge (equivalent current), usable capacity (temperature, cut-off derating; optional Peukert) "
          "and life in hours / days / years."),
    inputs=[
        In("C", "C", ("pil kapasitesi (anma)", "battery capacity (rated)"), "mAh", 2000, 0.1, 1e7, 1, 100),
        In("Vb", "V_b", ("pil gerilimi (ortalama)", "battery voltage (average)"), "V", 3.6, 0.1, 1000, 2, 0.1),
        In("der", "k_kul", ("kullanılabilir kapasite (sıcaklık, kesme)", "usable capacity (temperature, cut-off)"), "%", 80, 1, 100,
           0, 5),
        In("sd", "s_d", ("kendiliğinden boşalma", "self-discharge"), "%/ay", 2, 0, 50, 2, 0.5),
        In("k", "k_P", ("Peukert üssü (1 = yok; kurşun asit 1,1–1,3)", "Peukert exponent (1 = none; lead-acid 1.1–1.3)"), "", 1,
           1, 2, 2, 0.05),
        In("Hr", "H", ("anma boşalma süresi", "rated discharge time"), "h", 20, 0.1, 1000, 1, 1, show=lambda v: v["k"] > 1),
        In("T", "T", ("çevrim periyodu", "cycle period"), "s", 60, 0.001, 1e7, 3, 10),
        In("Ia", "I_a", ("etkin (çalışma) akımı", "active current"), "mA", 20, 0, 1e5, 3, 1),
        In("ta", "t_a", ("etkin süre (çevrim başına)", "active time (per cycle)"), "s", 0.5, 0, 1e7, 3, 0.1),
        In("Itx", "I_tx", ("gönderim (radyo) akımı", "transmit (radio) current"), "mA", 120, 0, 1e5, 3, 10),
        In("ttx", "t_tx", ("gönderim süresi (çevrim başına)", "transmit time (per cycle)"), "s", 0.1, 0, 1e7, 3, 0.05),
        In("Is", "I_s", ("uyku akımı", "sleep current"), "µA", 10, 0, 1e6, 2, 1),
    ],
    outputs=[
        Out("Iavg", "I_ort", ("ortalama akım", "average current"), "mA", "(I_a·t_a + I_tx·t_tx + I_s·t_s) / T"),
        Out("duty", "D", ("uyanık kalma oranı", "awake duty cycle"), "%", "(t_a + t_tx) / T"),
        Out("Pavg", "P_ort", ("ortalama güç", "average power"), "mW", "V_b·I_ort"),
        Out("Ecyc", "E_ç", ("çevrim başına enerji", "energy per cycle"), "mJ", "V_b·Σ I·t"),
        Out("ssleep", "", ("uykunun tüketimdeki payı", "sleep share of consumption"), "%", "I_s·t_s / Σ I·t"),
        Out("Isd", "I_sd", ("kendiliğinden boşalma eşdeğer akımı", "self-discharge equivalent current"), "µA", "C·s_d / 720 h"),
        Out("Cuse", "C_kul", ("kullanılabilir kapasite", "usable capacity"), "mAh", "C·k_kul·(C/(I·H))^(k_P−1)"),
        Out("life_h", "t", ("ömür", "life"), "h", "C_kul / (I_ort + I_sd)"),
        Out("life_d", "t", ("ömür", "life"), "gün"),
        Out("life_y", "t", ("ömür", "life"), "yıl"),
    ],
    fn=_battery,
    refs=("Linden, Reddy: Handbook of Batteries, 4. bas., bölüm 3 (kapasite, sıcaklık, kendiliğinden boşalma)",
          "Texas Instruments SWRA349: Coin Cells and Peak Current Draw",
          "Nordic Semiconductor: Online Power Profiler (ortalama akım yöntemi)"),
)


def _battery_chk(v, r):
    n = Notes()
    tot = r["Iavg"] + r["Isd"] / 1e3
    sh = r["Isd"] / 1e3 / tot * 100
    if sh > 30:
        n.add(WARN, "Kendiliğinden boşalma tüketimin %{}'i: düşük boşalmalı kimya (Li-SOCl₂, LiMnO₂) seçin",
              "Self-discharge is {} % of consumption: choose a low self-discharge chemistry (Li-SOCl₂, LiMnO₂)", sh)
    if r["ssleep"] > 50:
        n.add(WARN, "Uyku akımı tüketimin %{}'ini oluşturuyor: kaçak akımları (regülatör I_q, bölücüler) azaltın",
              "Sleep current is {} % of consumption: reduce leakage (regulator I_q, dividers)", r["ssleep"])
    if r["life_y"] > 10:
        n.add(WARN, "Hesaplanan ömür {} yıl > 10 yıl: pil raf ömrü ve kimya sınırı belirleyici olur",
              "Calculated life {} years > 10 years: shelf life and chemistry become limiting", r["life_y"])
    crate = v["Itx"] / v["C"] if v["C"] > 0 else 0
    if crate > 0.5 and v["C"] < 1000:
        n.add(WARN, "Gönderim akımı {} mA küçük pil için yüksek ({}C): gerilim çöker, tampon kondansatör ekleyin",
              "Transmit current {} mA is high for a small cell ({}C): voltage sags, add a buffer capacitor", v["Itx"], crate)
    if r["_peu"] < 1:
        n.add(OK, "Peukert etkisi kapasiteyi %{} azaltıyor", "Peukert effect reduces capacity by {} %", (1 - r["_peu"]) * 100)
    n.add(OK, "Ortalama akım {} mA, ömür {} gün", "Average current {} mA, life {} days", r["Iavg"], r["life_d"])
    return n


# ================================================================ MOSFET kayıpları
def _mosfet(v):
    V, I, Rds = v["Vds"], v["Id"], v["Rds"] / 1e3 * v["kT"]
    f, D = v["f"] * 1e3, v["D"] / 100
    if not 0 <= D <= 1:
        raise CalcError("Görev oranı %0–100 arasında olmalı", "Duty must be within 0–100 %")
    Pc = I * I * Rds * D
    Psw = 0.5 * V * I * (v["tr"] + v["tf"]) * 1e-9 * f
    Pq = 0.5 * v["Coss"] * 1e-12 * V * V * f
    P = Pc + Psw + Pq
    return {"Irms": I * math.sqrt(D), "Pc": Pc, "Psw": Psw, "Pq": Pq, "P": P, "Tj": v["Ta"] + P * v["Rja"],
            "Pg": v["Qg"] * 1e-9 * v["Vgs"] * f, "Ig": v["Qg"] * 1e-9 * f * 1e3,
            "Igpk": v["Qg"] * 1e-9 / ((v["tr"] + v["tf"]) / 2 * 1e-9) if v["tr"] + v["tf"] > 0 else 0.0}


MOSFET = Calc(
    id="mosfet_loss", module="electronics",
    name=("MOSFET kayıpları ve ısınma", "MOSFET losses and heating"),
    desc=("Sert anahtarlamalı MOSFET (endüktif yük, doğrusal geçiş yaklaşımı): iletim kaybı (sıcakta R_DS(on)), "
          "anahtarlama (açma / kapama örtüşme) kaybı, C_oss kaybı, eklem sıcaklığı, kapı sürücü gücü, ortalama ve "
          "tepe kapı akımı.",
          "Hard-switched MOSFET (inductive load, linear transition approximation): conduction loss (hot R_DS(on)), "
          "switching (turn-on / turn-off overlap) loss, C_oss loss, junction temperature, gate-driver power, average and "
          "peak gate current."),
    inputs=[
        In("Vds", "V_DS", ("kesimdeki drain–source gerilimi", "off-state drain–source voltage"), "V", 24, 0.1, 5000, 1, 1),
        In("Id", "I_D", ("iletimdeki drain akımı", "on-state drain current"), "A", 5, 0.001, 1000, 2, 0.5),
        In("D", "D", ("görev oranı", "duty cycle"), "%", 50, 0, 100, 1, 5),
        In("Rds", "R_DS(on)", ("iletim direnci (25 °C)", "on-resistance (25 °C)"), "mΩ", 10, 0.01, 1e5, 2, 1),
        In("kT", "k_T", ("R_DS(on) sıcaklık çarpanı (100 °C'de ≈ 1,5)", "R_DS(on) temperature factor (≈ 1.5 at 100 °C)"), "", 1.5,
           0.5, 3, 2, 0.1),
        In("f", "f_sw", ("anahtarlama frekansı", "switching frequency"), "kHz", 100, 0.001, 1e5, 1, 10),
        In("tr", "t_r", ("yükselme süresi", "rise time"), "ns", 20, 0, 1e6, 1, 5),
        In("tf", "t_f", ("düşme süresi", "fall time"), "ns", 20, 0, 1e6, 1, 5),
        In("Coss", "C_oss", ("çıkış kapasitesi", "output capacitance"), "pF", 500, 0, 1e6, 0, 50),
        In("Qg", "Q_g", ("toplam kapı yükü", "total gate charge"), "nC", 30, 0, 1e5, 1, 5),
        In("Vgs", "V_GS", ("kapı sürme gerilimi", "gate drive voltage"), "V", 10, 1, 30, 1, 1),
        In("Rja", "R_θja", ("eklem–ortam ısıl direnci (soğutucu, PCB dahil)", "junction–ambient (incl. sink, PCB)"), "K/W", 40,
           0.01, 1000, 2, 5),
        In("Ta", "T_a", ("ortam sıcaklığı", "ambient temperature"), "°C", 40, -60, 200, 1, 5),
        In("Tjmax", "T_j,maks", ("en yüksek eklem sıcaklığı", "maximum junction temperature"), "°C", 150, 50, 250, 0, 5),
    ],
    outputs=[
        Out("Irms", "I_rms", ("drain etkin akımı", "drain RMS current"), "A", "I_D·√D"),
        Out("Pc", "P_ilt", ("iletim kaybı", "conduction loss"), "W", "I_D²·R_DS(on)·k_T·D"),
        Out("Psw", "P_sw", ("anahtarlama kaybı", "switching loss"), "W", "½·V_DS·I_D·(t_r + t_f)·f_sw"),
        Out("Pq", "P_oss", ("C_oss kaybı", "C_oss loss"), "W", "½·C_oss·V_DS²·f_sw"),
        Out("P", "P_top", ("toplam kayıp", "total loss"), "W"),
        Out("Tj", "T_j", ("eklem sıcaklığı", "junction temperature"), "°C", "T_a + P_top·R_θja"),
        Out("Pg", "P_g", ("kapı sürücü gücü", "gate drive power"), "W", "Q_g·V_GS·f_sw"),
        Out("Ig", "I_g", ("ortalama kapı akımı", "average gate current"), "mA", "Q_g·f_sw"),
        Out("Igpk", "I_g,tepe", ("gereken tepe kapı akımı (yaklaşık)", "required peak gate current (approx.)"), "A",
            "Q_g / t_geçiş"),
    ],
    fn=_mosfet,
    refs=("Infineon AN-2012-01 / Vishay AN608A: Power MOSFET basics, switching losses",
          "Texas Instruments SLUA618: Fundamentals of MOSFET and IGBT Gate Driver Circuits",
          "Erickson, Maksimović: Fundamentals of Power Electronics, 3. bas., 4.3"),
)


def _mosfet_chk(v, r):
    n = Notes()
    n.le(("Eklem sıcaklığı", "Junction temperature"), r["Tj"], v["Tjmax"], "°C", warn=0.8,
         hint=(": soğutucuyu büyütün ya da daha düşük R_DS(on) seçin", ": enlarge the heat sink or choose a lower R_DS(on)"))
    P = r["P"] or 1
    if r["Psw"] / P > 0.6:
        n.add(WARN, "Anahtarlama kaybı toplamın %{}'i: daha güçlü kapı sürücüsü ya da daha düşük f_sw",
              "Switching loss is {} % of the total: stronger gate driver or lower f_sw", r["Psw"] / P * 100)
    if v["Vgs"] < 4.5:
        n.add(WARN, "V_GS = {} V: mantık seviyeli MOSFET gerekir, R_DS(on) veri sayfasında bu V_GS'de okunmalı",
              "V_GS = {} V: logic-level MOSFET needed, read R_DS(on) at this V_GS", v["Vgs"])
    return n


CALCS = [LED, DIVIDER, FILTER, OPAMP, TIMER, LINREG, DCDC, PCB, BATTERY, MOSFET]

CHECKS = {"led_resistor": _led_chk, "divider": _divider_chk, "rc_filter": _filter_chk, "opamp": _opamp_chk,
          "timer555": _timer_chk, "linear_reg": _linreg_chk, "dcdc": _dcdc_chk, "pcb_trace": _pcb_chk,
          "battery_life": _battery_chk, "mosfet_loss": _mosfet_chk}

_EL = ("Elektriksel", "Electrical")
_TH = ("Isıl", "Thermal")
_RES = ("Dirençler", "Resistors")
_SIG = ("Sinyal ve frekans", "Signal and frequency")
_SUP = ("Besleme", "Supply")
_AMP = ("Op-amp", "Op-amp")
_SW = ("Anahtarlama", "Switching")
_OUT = ("Çıkış kondansatörü", "Output capacitor")
_IND = ("Bobin", "Inductor")
_BAT = ("Pil", "Battery")
_PROF = ("Akım profili", "Current profile")
_LIFE = ("Ömür", "Life")
_TRC = ("İz", "Trace")
_VIA = ("Via", "Via")
_GATE = ("Kapı sürme", "Gate drive")
_LOSS = ("Kayıplar", "Losses")
_TIME = ("Zamanlama", "Timing")

GROUPS = {
    "opamp": {"in": [(("Devre", "Circuit"), None), (_AMP, "GBW"), (_SUP, "Vp"), (_SIG, "Vi")],
              "out": [(_RES, "Rf"), (_SIG, "BW")]},
    "timer555": {"in": [(("Devre", "Circuit"), None), (("Kondansatör ve besleme", "Capacitor and supply"), "C")], "out": [(_RES, "R1"), (_TIME, "th")]},
    "linear_reg": {"in": [(_EL, None), (_TH, "Ta")], "out": [(_EL, "P"), (_TH, "Tj0")]},
    "dcdc": {"in": [(_EL, None), (_SW, "fsw"), (_OUT, "dVo"), (("Verim", "Efficiency"), "eta")],
             "out": [(_SW, "Dmin"), (_IND, "Lreq"), (_OUT, "C"), (("Güç", "Power"), "Vsw")]},
    "pcb_trace": {"in": [(_TRC, None), (_VIA, "dvia")], "out": [(_TRC, "A"), (_VIA, "Iv")]},
    "battery_life": {"in": [(_BAT, None), (_PROF, "T")], "out": [(_PROF, "Iavg"), (_LIFE, "Isd")]},
    "mosfet_loss": {"in": [(_EL, None), (_SW, "f"), (_GATE, "Qg"), (_TH, "Rja")],
                    "out": [(_LOSS, "Irms"), (_TH, "Tj"), (_GATE, "Pg")]},
}

CASES = [
    # LED: elle hesap
    Case("led_resistor", ("Kırmızı LED, 5 V, 20 mA", "Red LED, 5 V, 20 mA"),
         {"Vs": 5, "Vf": 2, "If": 20, "n": 1, "ser": 24}, {"Rc": 150, "R": 150, "I": 20, "P": 60}, 0.001,
         "Elle hesap: (5 − 2) / 0,02 = 150 Ω (E24'te var), P = 0,02²·150 = 60 mW"),
    Case("led_resistor", ("3 beyaz LED seri, 12 V", "3 white LEDs in series, 12 V"),
         {"Vs": 12, "Vf": 3.1, "If": 20, "n": 3, "ser": 24}, {"Rc": 135, "R": 150, "I": 18, "P": 48.6, "eta": 77.5}, 0.001,
         "Elle hesap: (12 − 9,3) / 0,02 = 135 Ω → E24 üstteki 150 Ω, I = 2,7 / 150 = 18 mA, P = 48,6 mW"),
    Case("led_resistor", ("3,3 V, 10 mA, E12", "3.3 V, 10 mA, E12"),
         {"Vs": 3.3, "Vf": 2, "If": 10, "n": 1, "ser": 12}, {"Rc": 130, "R": 150, "I": 8.6667}, 0.001,
         "Elle hesap: 1,3 / 0,01 = 130 Ω (E12'de yok) → 150 Ω, I = 1,3 / 150 = 8,667 mA"),
    # bölücü
    Case("divider", ("5 V → 3,3 V, E24, ~10 kΩ", "5 V → 3.3 V, E24, ~10 kΩ"),
         {"Vin": 5, "Vo": 3.3, "Rt": 10, "RL": 0, "ser": 24, "tol": 5}, {"R1": 4.7, "R2": 9.1, "Vout": 3.29710}, 0.0005,
         "Elle arama: E24 oranları R₂/R₁ = 1,9412 hedefine en yakın 9,1/4,7 = 1,9362 → 5·9,1/13,8 = 3,2971 V"),
    Case("divider", ("10 V → 5 V, %1, ~20 kΩ", "10 V → 5 V, 1 %, ~20 kΩ"),
         {"Vin": 10, "Vo": 5, "Rt": 20, "RL": 0, "ser": 24, "tol": 1},
         {"R1": 10, "R2": 10, "Vout": 5, "Vmin": 4.95, "Vmax": 5.05, "Rth": 5, "I": 0.5, "P": 5}, 0.001,
         "Elle hesap: 10 k / 10 k, V_maks = 10·10,1/(9,9 + 10,1) = 5,05 V, R_th = 5 kΩ, I = 0,5 mA, P = 5 mW"),
    # filtre
    Case("rc_filter", ("RC alçak geçiren 1 kΩ, 100 nF, 1 kHz", "RC low-pass 1 kΩ, 100 nF, 1 kHz"),
         {"kind": 1, "R": 1000, "C": 100, "f": 1000}, {"fc": 1591.55, "tau": 0.1, "G": -1.4446, "phi": -32.142}, 0.001,
         "Elle hesap: f_c = 1/(2π·10⁻⁴) = 1591,5 Hz; |H| = 1/√(1 + 0,6283²) → −1,445 dB, φ = −atan 0,6283"),
    Case("rc_filter", ("Seri RLC bant geçiren 100 Ω, 10 mH, 100 nF", "Series RLC band-pass 100 Ω, 10 mH, 100 nF"),
         {"kind": 7, "R": 100, "L": 10, "C": 100, "f": 5032.92}, {"fc": 5032.92, "Q": 3.1623, "BW": 1591.55, "G": 0}, 0.001,
         "Nilsson–Riedel 14.4 bağıntıları: ω₀ = 1/√(LC) = 31623 rad/s, Q = √(L/C)/R = 3,162, β = R/L = 10⁴ rad/s"),
    # op-amp
    Case("opamp", ("Eviren ×10, 741 benzeri (1 MHz, 0,5 V/µs)", "Inverting ×10, 741-like (1 MHz, 0.5 V/µs)"),
         {"cfg": 1, "G": 10, "R1": 10, "GBW": 1, "SR": 0.5, "Vi": 0.5, "f": 10},
         {"Rf": 100, "Ga": -10, "NG": 11, "BW": 90.909, "fp": 15.915, "Gf": 9.9400, "R3": 9.1}, 0.001,
         "Elle hesap: f_−3dB = 1 MHz / 11 = 90,9 kHz; f_p = 0,5 V/µs / (2π·5 V) = 15,9 kHz; R₁∥R_f = 9,09 k → 9,1 k"),
    Case("opamp", ("Evirmeyen ×2,5", "Non-inverting ×2.5"),
         {"cfg": 2, "G": 2.5, "R1": 10, "GBW": 10}, {"Rf": 15, "Ga": 2.5, "BW": 4000}, 0.001,
         "Elle hesap: R_f = 1,5·10 k = 15 k (E24), f_−3dB = 10 MHz / 2,5 = 4 MHz"),
    Case("opamp", ("Fark kuvvetlendirici ×10, %1 dirençler", "Difference amplifier ×10, 1 % resistors"),
         {"cfg": 3, "G": 10, "R1": 10, "tol": 1}, {"Rf": 100, "Rin": 20, "cmrr": 48.786}, 0.001,
         "Analog Devices MT-068 / Franco 2.3: CMRR_min = (1 + G)/(4t) = 11/0,04 = 275 → 48,8 dB"),
    # 555
    Case("timer555", ("Kararsız 10 k / 47 k / 100 nF", "Astable 10 k / 47 k / 100 nF"),
         {"mode": 1, "R1": 10, "R2": 47, "C": 100, "dio": 0},
         {"th": 3.95094, "tl": 3.25779, "f": 138.72, "D": 54.808}, 0.001,
         "NE555 veri sayfası bağıntıları: t_H = 0,693·57 k·100 n, t_L = 0,693·47 k·100 n, f = 1,44/((R₁ + 2R₂)C)"),
    Case("timer555", ("Tek kararlı 100 k, 10 µF", "Monostable 100 k, 10 µF"),
         {"mode": 3, "R1": 100, "C": 10000}, {"T": 1098.6}, 0.002,
         "NE555 veri sayfası: t_w = 1,1·R·C = 1,1 s (ln 3 = 1,0986)"),
    Case("timer555", ("Hedef 1 kHz, %60, 10 nF, E24", "Target 1 kHz, 60 %, 10 nF, E24"),
         {"mode": 2, "ft": 1000, "Dt": 60, "C": 10, "dio": 0, "ser": 24}, {"R1": 30, "R2": 56, "f": 1015.98, "D": 60.56}, 0.001,
         "Elle hesap: R₂ = 0,4 ms/(0,693·10 nF) = 57,7 k → 56 k; R₁ = 86,6 k − 56 k = 30,6 k → 30 k; f = 1/(0,693·142 k·10 n)"),
    # regülatör
    Case("linear_reg", ("7805, 12 V → 5 V, 0,5 A", "7805, 12 V → 5 V, 0.5 A"),
         {"Vin": 12, "Vo": 5, "IL": 500, "Iq": 5, "Ta": 40, "Tjmax": 125, "Rjc": 5, "Rcs": 0.5, "Rsa": 10, "Rja": 65},
         {"P": 3.56, "eta": 41.254, "Tj0": 271.4, "Rsareq": 18.376, "Tj": 95.18}, 0.001,
         "Elle hesap: P = 7·0,5 + 12·0,005 = 3,56 W; R_θsa = 85/3,56 − 5,5 = 18,38 K/W"),
    # DC-DC
    Case("dcdc", ("Buck 12 V → 5 V, 2 A, 500 kHz", "Buck 12 V → 5 V, 2 A, 500 kHz"),
         {"topo": 1, "Vmin": 12, "Vmax": 12, "Vo": 5, "Io": 2, "fsw": 500, "r": 30, "dVo": 20, "esr": 10, "eta": 90},
         {"Dmax": 46.296, "Lreq": 10.8025, "L": 12, "dI": 0.540123, "Ipk": 2.270062, "C": 9.2494}, 0.001,
         "TI SLVA477B bağıntıları elle: D = 5/(12·0,9), L = 7·D/(500 k·0,6), ΔI = 7·D/(12 µ·500 k), C = ΔI/(8f·(20 − 5,4) mV)"),
    Case("dcdc", ("Boost 5 V → 12 V, 0,5 A", "Boost 5 V → 12 V, 0.5 A"),
         {"topo": 2, "Vmin": 5, "Vmax": 5, "Vo": 12, "Io": 0.5, "fsw": 500, "r": 30, "dVo": 50, "esr": 10, "eta": 90},
         {"Dmax": 62.5, "Lreq": 15.625, "L": 18, "dI": 0.347222, "Ipk": 1.506944, "C": 17.893}, 0.001,
         "TI SLVA372C bağıntıları elle: D = 1 − 5·0,9/12, I_L = 0,5/0,375, L = 5·D/(500 k·0,4), C = I_o·D/(f·(50 − 15,07) mV)"),
    # PCB
    Case("pcb_trace", ("1 A, ΔT 10 °C, 1 oz dış", "1 A, ΔT 10 °C, 1 oz external"),
         {"I": 1, "dT": 10, "oz": 1, "layer": 1}, {"A": 16.294, "wmil": 11.824, "w": 0.30034}, 0.002,
         "IPC-2221B 6.2 bağıntısı elle: A = (1/(0,048·10^0,44))^(1/0,725) = 16,29 mil², w = A/1,378 = 11,8 mil"),
    Case("pcb_trace", ("1 A, ΔT 10 °C, 1 oz iç", "1 A, ΔT 10 °C, 1 oz internal"),
         {"I": 1, "dT": 10, "oz": 1, "layer": 2, "dvia": 0.3, "tp": 25}, {"A": 42.380, "wmil": 30.755, "Iv": 1.6854}, 0.002,
         "IPC-2221B elle: k = 0,024 → 42,38 mil²; via 0,3 mm / 25 µm kesiti 33,48 mil² (dış k) → 1,685 A"),
    # pil
    Case("battery_life", ("Sensör düğümü, kayıpsız pil", "Sensor node, ideal battery"),
         {"C": 2000, "der": 100, "sd": 0, "k": 1, "T": 60, "Ia": 20, "ta": 0.5, "Itx": 120, "ttx": 0.1, "Is": 10},
         {"Iavg": 0.376567, "life_h": 5311.1, "life_d": 221.30}, 0.001,
         "Elle hesap: (20·0,5 + 120·0,1 + 0,01·59,4) / 60 = 0,37657 mA; 2000 / 0,37657 = 5311 h"),
    Case("battery_life", ("Sensör düğümü, %80 kullanılabilir, %2/ay", "Sensor node, 80 % usable, 2 %/month"),
         {"C": 2000, "der": 80, "sd": 2, "k": 1, "T": 60, "Ia": 20, "ta": 0.5, "Itx": 120, "ttx": 0.1, "Is": 10},
         {"Isd": 55.556, "life_h": 3702.66}, 0.001,
         "Elle hesap: I_sd = 2000·0,02/720 = 0,05556 mA; 1600 / (0,37657 + 0,05556) = 3702,7 h"),
    # MOSFET
    Case("mosfet_loss", ("24 V, 5 A, 100 kHz", "24 V, 5 A, 100 kHz"),
         {"Vds": 24, "Id": 5, "D": 50, "Rds": 10, "kT": 1.5, "f": 100, "tr": 20, "tf": 20, "Coss": 500, "Qg": 30, "Vgs": 10,
          "Rja": 40, "Ta": 40},
         {"Pc": 0.1875, "Psw": 0.24, "Pq": 0.0144, "P": 0.4419, "Tj": 57.676, "Pg": 0.03, "Ig": 3}, 0.001,
         "Elle hesap (Vishay AN608A bağıntıları): 25·0,015·0,5; ½·24·5·40 ns·100 kHz; ½·500 pF·24²·100 kHz"),
]
