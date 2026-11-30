"""Diyagramlar: Moody (Colebrook), demir–sementit faz diyagramı (kaldıraç kuralı, denge mikroyapısı), TTT / CCT (JMAK +
Scheil, Koistinen–Marburger), psikrometrik diyagram (ASHRAE, Hyland–Wexler). Demir–karbon ve TTT modelleri
yigitozsoy.net (js/sim/iron-carbon.js, js/sim/steel-model.js) ile aynıdır; TTT eğrileri temsili atlas biçimidir."""
import math

from .base import Calc, CalcError, In, Out


def _req(ok, tr, en):
    if not ok:
        raise CalcError(tr, en)


def interp(tab, x, i=0, j=1):
    """Doğrusal ara değer (tab sıralı i sütununa göre)."""
    t = sorted(tab, key=lambda r: r[i])
    if x <= t[0][i]:
        return t[0][j]
    for a, b in zip(t[:-1], t[1:]):
        if x <= b[i]:
            f = (x - a[i]) / ((b[i] - a[i]) or 1)
            return a[j] + f * (b[j] - a[j])
    return t[-1][j]


# ================================================================ Moody
def colebrook(Re, eD):
    """Darcy sürtünme faktörü: laminer 64/Re, türbülansta Colebrook (Swamee–Jain başlangıçlı yineleme)."""
    if Re < 2300:
        return 64 / Re
    f = 0.25 / math.log10(eD / 3.7 + 5.74 / Re ** 0.9) ** 2
    for _ in range(60):
        x = -2 * math.log10(eD / 3.7 + 2.51 / (Re * math.sqrt(f)))
        fn = 1 / (x * x)
        if abs(fn - f) < 1e-14:
            break
        f = fn
    return f


def f_rough(eD):
    return 1 / (2 * math.log10(3.7 / eD)) ** 2 if eD > 0 else float("nan")


MOODY_ED = (0.05, 0.03, 0.02, 0.01, 0.005, 0.002, 0.001, 5e-4, 2e-4, 1e-4, 5e-5, 1e-5, 0.0)


def _moody(v):
    Re, eD = v["Re"], v["eD"]
    _req(Re > 0 and eD >= 0, "Re pozitif, ε/D negatif olmamalı", "Re positive, ε/D non-negative")
    f = colebrook(Re, eD)
    sj = 0.25 / math.log10(eD / 3.7 + 5.74 / Re ** 0.9) ** 2 if Re >= 2300 else float("nan")
    hl = 1 / (-1.8 * math.log10((eD / 3.7) ** 1.11 + 6.9 / Re)) ** 2 if Re >= 2300 else float("nan")
    fr = f_rough(eD)
    Rer = 200 / (eD * math.sqrt(fr)) if eD > 0 else float("nan")
    if Re < 2300:
        reg = ("laminer", "laminar")
    elif Re < 4000:
        reg = ("geçiş bölgesi (belirsiz)", "transition (uncertain)")
    elif eD == 0 or Re < Rer:
        reg = ("türbülanslı, geçiş pürüzlülüğü", "turbulent, transitional roughness")
    else:
        reg = ("tam pürüzlü (f, Re'den bağımsız)", "fully rough (f independent of Re)")
    return {"f": f, "fSJ": sj, "fH": hl, "flam": 64 / Re, "fr": fr, "Rer": Rer, "reg": reg,
            "err": (sj - f) / f * 100 if Re >= 2300 else float("nan")}


MOODY = Calc(
    id="moody", module="charts",
    name=("Moody diyagramı", "Moody chart"),
    desc=("Darcy sürtünme faktörü: laminerde 64/Re, türbülansta Colebrook–White (yinelemeli); Swamee–Jain ve Haaland "
          "açık formülleriyle karşılaştırma, tam pürüzlü bölge sınırı. Noktayı diyagram üzerinde gösterir.",
          "Darcy friction factor: 64/Re in laminar flow, Colebrook–White (iterative) in turbulence; comparison with the "
          "Swamee–Jain and Haaland explicit formulas, fully rough boundary. Shows the point on the chart."),
    inputs=[
        In("Re", "Re", ("Reynolds sayısı", "Reynolds number"), "", 1e5, 1, 1e9, 0, 1e4),
        In("eD", "ε/D", ("göreli pürüzlülük", "relative roughness"), "", 2e-4, 0, 0.1, 6, 1e-4),
    ],
    outputs=[
        Out("f", "f", ("sürtünme faktörü (Colebrook)", "friction factor (Colebrook)"), "",
            "1/√f = −2·log(ε/3,7D + 2,51/(Re·√f))"),
        Out("fSJ", "f_SJ", ("Swamee–Jain", "Swamee–Jain"), "", "0,25 / log²(ε/3,7D + 5,74/Re⁰·⁹)"),
        Out("err", "Δ", ("Swamee–Jain farkı", "Swamee–Jain deviation"), "%", "(f_SJ − f) / f"),
        Out("fH", "f_H", ("Haaland", "Haaland"), "", "1/√f = −1,8·log((ε/3,7D)^1,11 + 6,9/Re)"),
        Out("flam", "f_lam", ("laminer değer (karşılaştırma)", "laminar value (reference)"), "", "64 / Re"),
        Out("fr", "f_∞", ("tam pürüzlü sınır değeri", "fully rough limit"), "", "1/√f = 2·log(3,7D/ε)"),
        Out("Rer", "Re_tp", ("tam pürüzlü bölge başlangıcı", "onset of fully rough flow"), "", "Re·(ε/D)·√f_∞ = 200"),
        Out("reg", "", ("akış bölgesi", "flow regime")),
    ],
    fn=_moody,
)


# ================================================================ demir – sementit
CFE3C = 6.67
A3T = [(0, 912), (.1, 882), (.2, 855), (.3, 830), (.4, 806), (.5, 783), (.6, 763), (.7, 742), (.76, 727)]
ACM = [(.76, 727), (.9, 770), (1.0, 800), (1.2, 856), (1.4, 910), (1.6, 966), (1.8, 1030), (2.0, 1103), (2.11, 1148)]
ALS = [(.0005, 300), (.002, 400), (.006, 500), (.012, 600), (.022, 727)]


def cA3(T):
    return interp(A3T, T, 1, 0)


def cAcm(T):
    return interp(ACM, T, 1, 0)


def cAl(T):
    return .022 * (912 - T) / 185 if T >= 727 else max(0.0, interp(ALS, T, 1, 0))


def liqT(c):
    return 1538 - 43 * c / .53 if c <= .53 else 1495 - (c - .53) * 347 / 3.77 if c <= 4.3 else 1148 + (c - 4.3) * 79 / 2.37


def cLiq(T):
    return .53 * (1538 - T) / 43 if T >= 1495 else .53 + (1495 - T) * 3.77 / 347


def cLiqH(T):
    return 4.3 + (T - 1148) * 2.37 / 79


def cSolD(T):
    return .09 * (1538 - T) / 43


def cSolG(T):
    return .17 + (1495 - T) * 1.94 / 347


def cDN(T):
    return .09 * (T - 1394) / 101


def cJN(T):
    return .17 * (T - 1394) / 101


PH_NAME = {"L": ("sıvı", "liquid"), "d": ("δ-ferrit", "δ-ferrite"), "g": ("östenit (γ)", "austenite (γ)"),
           "a": ("ferrit (α)", "ferrite (α)"), "c": ("sementit (Fe₃C)", "cementite (Fe₃C)")}
REGION = {"L": ("Sıvı", "Liquid"), "Ld": ("Sıvı + δ-ferrit", "Liquid + δ-ferrite"), "d": ("δ-ferrit", "δ-ferrite"),
          "dg": ("δ-ferrit + östenit", "δ-ferrite + austenite"), "Lg": ("Sıvı + östenit", "Liquid + austenite"),
          "Lc": ("Sıvı + sementit", "Liquid + cementite"), "g": ("Östenit", "Austenite"),
          "gc": ("Östenit + sementit", "Austenite + cementite"), "ag": ("Ferrit + östenit", "Ferrite + austenite"),
          "a": ("Ferrit", "Ferrite"), "ac": ("Ferrit + sementit", "Ferrite + cementite")}


def phase_at(c, T):
    """(bölge kimliği, fazlar, bağ çizgisi uçları (%C) ya da None) — yigitozsoy.net iron-carbon.js ile aynı."""
    if T >= liqT(c):
        return "L", ["L"], None
    if T >= 1495:
        return ("d", ["d"], None) if c <= cSolD(T) else ("Ld", ["L", "d"], (cSolD(T), cLiq(T)))
    if T >= 1394:
        if c <= cDN(T):
            return "d", ["d"], None
        if c <= cJN(T):
            return "dg", ["d", "g"], (cDN(T), cJN(T))
        if c <= cSolG(T):
            return "g", ["g"], None
        return "Lg", ["g", "L"], (cSolG(T), cLiq(T))
    if T > 1148:
        if c <= cSolG(T):
            return "g", ["g"], None
        if c < 4.3:
            return "Lg", ["g", "L"], (cSolG(T), cLiq(T))
        return "Lc", ["L", "c"], (cLiqH(T), CFE3C)
    if T > 912:
        return ("g", ["g"], None) if c <= cAcm(T) else ("gc", ["g", "c"], (cAcm(T), CFE3C))
    if T > 727:
        if c <= cAl(T):
            return "a", ["a"], None
        if c <= cA3(T):
            return "ag", ["a", "g"], (cAl(T), cA3(T))
        if c <= cAcm(T):
            return "g", ["g"], None
        return "gc", ["g", "c"], (cAcm(T), CFE3C)
    if c <= cAl(T):
        return "a", ["a"], None
    return "ac", ["a", "c"], (cAl(T), CFE3C)


def room_structure(c):
    """Yavaş soğumada oda sıcaklığı mikroyapısı: [(ad (TR, EN), oran)]."""
    if c < .022:
        return [(("ferrit", "ferrite"), 1.0)]
    if abs(c - .76) < .02:
        return [(("perlit", "pearlite"), 1.0)]
    if c < .76:
        fa = (.76 - c) / (.76 - .022)
        return [(("öncü ferrit", "proeutectoid ferrite"), fa), (("perlit", "pearlite"), 1 - fa)]
    if c <= 2.11:
        fc = (c - .76) / (CFE3C - .76)
        return [(("perlit", "pearlite"), 1 - fc), (("öncü sementit", "proeutectoid cementite"), fc)]
    if c < 4.3:
        fp = (4.3 - c) / (4.3 - 2.11)
        return [(("perlit (+ ikincil Fe₃C)", "pearlite (+ secondary Fe₃C)"), fp),
                (("dönüşmüş ledeburit", "transformed ledeburite"), 1 - fp)]
    fc = (c - 4.3) / (CFE3C - 4.3)
    return [(("birincil sementit", "primary cementite"), fc), (("dönüşmüş ledeburit", "transformed ledeburite"), 1 - fc)]


def _ironc(v):
    c, T = v["c"], v["T"]
    _req(0 <= c <= CFE3C and 200 <= T <= 1700, "%C 0–6,67, sıcaklık 200–1700 °C", "%C 0–6.67, temperature 200–1700 °C")
    rid, ph, tie = phase_at(c, T)
    if tie:
        f2 = (c - tie[0]) / ((tie[1] - tie[0]) or 1)
        c1, c2, w1, w2 = tie[0], tie[1], (1 - f2) * 100, f2 * 100
    else:
        c1 = c2 = c
        w1, w2 = 100.0, 0.0
    if c < .022:
        cls = ("teknik saf demir", "technically pure iron")
    elif c < .74:
        cls = ("ötektoid altı çelik", "hypoeutectoid steel")
    elif c <= .78:
        cls = ("ötektoid çelik", "eutectoid steel")
    elif c <= 2.11:
        cls = ("ötektoid üstü çelik", "hypereutectoid steel")
    elif c < 4.28:
        cls = ("ötektik altı beyaz dökme demir", "hypoeutectic white cast iron")
    elif c <= 4.32:
        cls = ("ötektik beyaz dökme demir", "eutectic white cast iron")
    else:
        cls = ("ötektik üstü beyaz dökme demir", "hypereutectic white cast iron")
    rs = room_structure(c)
    room = (" + ".join(f"{n[0]} %{p * 100:.0f}".replace(".", ",") for n, p in rs),
            " + ".join(f"{n[1]} {p * 100:.0f} %" for n, p in rs))
    crit = cA3_T(c) if c <= .76 else (interp(ACM, c) if c <= 2.11 else 1148.0)
    return {"region": REGION[rid], "ph1": PH_NAME[ph[0]], "ph2": PH_NAME[ph[1]] if len(ph) > 1 else ("—", "—"),
            "c1": c1, "c2": c2, "w1": w1, "w2": w2, "cls": cls, "room": room, "A1": 727.0, "Acrit": crit,
            "rid": rid, "tie": tie, "rs": rs}


def cA3_T(c):
    """A₃ sıcaklığı (%C → °C), ötektoid altı."""
    return interp(A3T, c)


IRONC = Calc(
    id="iron_carbon", module="charts",
    name=("Demir–karbon faz diyagramı", "Iron–carbon phase diagram"),
    desc=("Fe–Fe₃C denge diyagramı: verilen karbon oranı ve sıcaklıkta bölge, fazlar, bağ çizgisi ve kaldıraç kuralıyla "
          "faz oranları; yavaş soğumada oda sıcaklığı mikroyapısı (öncü ferrit / perlit / sementit / ledeburit).",
          "Fe–Fe₃C equilibrium diagram: region, phases, tie line and phase fractions by the lever rule at a given carbon "
          "content and temperature; room-temperature microstructure after slow cooling."),
    inputs=[
        In("c", "C", ("karbon oranı", "carbon content"), "%", 0.45, 0, 6.67, 3, 0.05),
        In("T", "T", ("sıcaklık", "temperature"), "°C", 760, 200, 1700, 0, 10),
    ],
    outputs=[
        Out("region", "", ("bölge", "region")),
        Out("cls", "", ("sınıf", "class")),
        Out("ph1", "", ("1. faz", "phase 1")),
        Out("c1", "C₁", ("1. fazın karbon oranı", "carbon in phase 1"), "%", "bağ çizgisinin sol ucu"),
        Out("w1", "W₁", ("1. faz oranı", "fraction of phase 1"), "%", "(C₂ − C) / (C₂ − C₁)"),
        Out("ph2", "", ("2. faz", "phase 2")),
        Out("c2", "C₂", ("2. fazın karbon oranı", "carbon in phase 2"), "%", "bağ çizgisinin sağ ucu"),
        Out("w2", "W₂", ("2. faz oranı", "fraction of phase 2"), "%", "(C − C₁) / (C₂ − C₁)"),
        Out("Acrit", "A₃ / A_cm", ("üst kritik sıcaklık", "upper critical temperature"), "°C", "A₃ (C ≤ 0,76) · A_cm"),
        Out("A1", "A₁", ("ötektoid sıcaklık", "eutectoid temperature"), "°C", "727 °C"),
        Out("room", "", ("oda sıcaklığı mikroyapısı (yavaş soğuma)", "room-temperature microstructure (slow cooling)")),
    ],
    fn=_ironc,
)


# ================================================================ TTT / CCT
TTT_STEELS = [
    dict(id="c22", name="C22 (AISI 1020)", c=.20, A1=727, A3=840, Ms=440, Bs=600, n=2.2,
         F=dict(Tn=650, tn=.25, Tl=500, a=.55, b=1.0), P=dict(Tn=580, tn=.45, Tl=470, a=.6, b=1.0),
         B=dict(Tn=480, tn=.5, Tl=120, a=.8, b=5)),
    dict(id="c45", name="C45 (AISI 1045)", c=.45, A1=727, A3=775, Ms=330, Bs=560, n=2.3,
         F=dict(Tn=640, tn=.35, Tl=520, a=.6, b=1.0), P=dict(Tn=570, tn=.5, Tl=450, a=.6, b=1.0),
         B=dict(Tn=470, tn=.7, Tl=120, a=.8, b=5)),
    dict(id="c80", name="C80 (AISI 1080)", c=.80, A1=727, A3=727, Ms=220, Bs=540, n=2.5, F=None,
         P=dict(Tn=550, tn=.7, Tl=400, a=.55, b=1.1), B=dict(Tn=450, tn=1.6, Tl=40, a=.8, b=6)),
    dict(id="4140", name="42CrMo4 (AISI 4140)", c=.42, A1=735, A3=790, Ms=330, Bs=555, n=2.4,
         F=dict(Tn=690, tn=9, Tl=580, a=.6, b=1.0), P=dict(Tn=660, tn=22, Tl=590, a=.6, b=.8),
         B=dict(Tn=490, tn=4, Tl=150, a=.7, b=5.5)),
    dict(id="4340", name="34CrNiMo6 (AISI 4340)", c=.34, A1=720, A3=775, Ms=300, Bs=520, n=2.4,
         F=dict(Tn=680, tn=250, Tl=590, a=.5, b=.8), P=dict(Tn=650, tn=700, Tl=600, a=.5, b=.7),
         B=dict(Tn=450, tn=25, Tl=150, a=.7, b=5)),
]
TTT_CHOICES = tuple((k + 1, s["name"]) for k, s in enumerate(TTT_STEELS))
MEDIA = ((1, ("su", "water"), 1.2), (2, ("tuz banyosu", "salt bath"), 4.0), (3, ("yağ", "oil"), 12.0),
         (4, ("hava", "air"), 180.0), (5, ("fırın", "furnace"), 6000.0))
MEDIA_CHOICES = tuple((k, n) for k, n, _ in MEDIA)
TTT_MODES = ((1, ("sürekli soğuma (CCT)", "continuous cooling (CCT)")), (2, ("izotermal (TTT)", "isothermal (TTT)")))


def K_fin(n):
    return (math.log(.01) / math.log(.99)) ** (1 / n)


def t_up(s, k):
    return s["A3"] if k == "F" else s["A1"] if k == "P" else s["Bs"]


def t_start(s, k, T):
    p = s[k]
    if not p:
        return math.inf
    Tu = t_up(s, k)
    if T >= Tu or T <= p["Tl"]:
        return math.inf
    e = p["a"] * (T - p["Tn"]) / (Tu - T) if T >= p["Tn"] else p["b"] * (p["Tn"] - T) / (T - p["Tl"])
    return p["tn"] * math.exp(e) if e < 60 else math.inf


def fer_eq(s, T):
    if s["c"] >= .76 or not s["F"] or T >= s["A3"]:
        return 0.0
    f0 = (.76 - s["c"]) / (.76 - .02)
    return f0 * (s["A3"] - T) / (s["A3"] - s["A1"]) if T > s["A1"] else f0


HV_M = [(.1, 390), (.2, 470), (.3, 545), (.4, 640), (.5, 720), (.6, 790), (.7, 820), (.8, 845), (1.0, 870)]


def hv_mart(c):
    return interp(HV_M, c)


def hv_per(T):
    return 180 + 1.25 * (727 - min(T, 727))


def hv_bai(s, T):
    hp, hm = hv_per(s["Bs"]), hv_mart(s["c"])
    return hp + (hm - hp) * .6 * min(1.0, max(0.0, (s["Bs"] - T) / (s["Bs"] - s["Ms"] + 120)))


class _St:
    def __init__(self):
        self.F = self.P = self.B = self.M = 0.0
        self.y = {"F": 0.0, "P": 0.0, "B": 0.0}
        self.hvP = self.hvB = 0.0
        self.Tmin = 1e9
        self.ev = {}


def _step(s, st, T, dt, t):
    n = s["n"]
    gam = 1 - st.F - st.P - st.B - st.M
    if gam > 1e-6 and dt > 0:
        for k in ("F", "P", "B"):
            ts = t_start(s, k, T)
            if not ts < 1e8:
                continue
            b = -math.log(.99) / ts ** n
            fe = fer_eq(s, T) if k == "F" else 0.0
            if k == "F":
                st.y["F"] = min(st.F / fe, .999999) if fe > 0 else 1.0
            y0 = st.y[k]
            tstar = (-math.log(1 - min(y0, .999999)) / b) ** (1 / n) if y0 > 0 else 0.0
            y1 = 1 - math.exp(-b * (tstar + dt) ** n)
            dy = (y1 - y0) / (1 - y0) if y0 < 1 else 0.0
            st.y[k] = y1
            gam = 1 - st.F - st.P - st.B - st.M
            cap = min(max(0.0, fe - st.F), gam) if k == "F" else gam
            dX = max(0.0, dy * cap)
            if dX <= 0:
                continue
            setattr(st, k, getattr(st, k) + dX)
            if k == "P":
                st.hvP += dX * hv_per(T)
            if k == "B":
                st.hvB += dX * hv_bai(s, T)
            if getattr(st, k) >= .01 and k not in st.ev:
                st.ev[k] = (t, T)
    if T < s["Ms"] and T < st.Tmin:
        frm = min(st.Tmin, s["Ms"])
        gam = 1 - st.F - st.P - st.B - st.M
        st.M += gam * (1 - math.exp(-.011 * (frm - T)))
        if "M" not in st.ev and gam > .01:
            st.ev["M"] = (t, s["Ms"])
    st.Tmin = min(st.Tmin, T)


def _result(s, st):
    RA = max(0.0, 1 - st.F - st.P - st.B - st.M)
    hv = st.F * (130 + 120 * s["c"] * .3) + st.hvP + st.hvB + st.M * hv_mart(s["c"]) + RA * 230
    return {"F": st.F, "P": st.P, "B": st.B, "M": st.M, "RA": RA, "hv": hv}


def sim_cont(s, tau, hist=False):
    """Newton soğuması T = 25 + (T₀ − 25)·e^(−t/τ)."""
    T0, Ta = max(s["A3"] + 50, 850), 25.0
    tEnd = tau * math.log((T0 - Ta) / 4)
    st, H = _St(), [(0.0, T0)]
    t = 0.0
    while t < tEnd:
        dt = max(t * .015, tau * .002)
        dt = min(dt, 1.5 * tau / max(Ta + (T0 - Ta) * math.exp(-t / tau) - Ta, 1))
        Tm = Ta + (T0 - Ta) * math.exp(-(t + dt / 2) / tau)
        t += dt
        _step(s, st, Tm, dt, t)
        if hist:
            H.append((t, Ta + (T0 - Ta) * math.exp(-t / tau)))
    _step(s, st, Ta, 0, t)
    return _result(s, st), st.ev, H


def sim_iso(s, Th, th):
    T0, t0 = max(s["A3"] + 50, 850), .1
    st = _St()
    _step(s, st, Th, 0, t0)
    t = t0
    while t < th:
        dt = min(max((t - t0) * .02, .002), th - t)
        t += dt
        _step(s, st, Th, dt, t)
    _step(s, st, 25, 0, t)
    return _result(s, st), st.ev


HV_HRC = [(240, 20.3), (260, 24.0), (280, 27.1), (300, 29.8), (320, 32.2), (340, 34.4), (360, 36.6), (380, 38.8),
          (400, 40.8), (420, 42.7), (450, 45.3), (480, 47.7), (500, 49.1), (550, 52.3), (600, 55.2), (650, 57.8),
          (700, 60.1), (750, 62.2), (800, 64.0), (850, 65.7), (900, 67.0)]


def _ttt(v):
    s = TTT_STEELS[min(max(round(v["steel"]), 1), len(TTT_STEELS)) - 1]
    mode = round(v["mode"])
    tau = next(t for k, _, t in MEDIA if k == min(max(round(v["medium"]), 1), 5))
    if mode == 1:
        res, ev, _ = sim_cont(s, tau)
        rate = (700 - 25) / tau
    else:
        _req(25 < v["Th"] < s["A1"], f"İzotermal sıcaklık 25 … {s['A1']} °C arasında olmalı",
             f"Isothermal temperature must be between 25 and {s['A1']} °C")
        res, ev = sim_iso(s, v["Th"], v["th"])
        rate = float("nan")
    # kritik soğuma hızı: difüzyonlu dönüşüm (F + P + B) %1'i geçmeyen en yavaş Newton soğuması (ikiye bölme, log τ)
    hard = lambda tau_: (lambda q: q["F"] + q["P"] + q["B"] <= .01)(sim_cont(s, tau_)[0])
    lo, hi = -2.0, 5.0
    if not hard(10 ** lo):
        vcr = float("nan")
    else:
        for _ in range(22):
            m = (lo + hi) / 2
            if hard(10 ** m):
                lo = m
            else:
                hi = m
        vcr = (700 - 25) / 10 ** lo
    hv = res["hv"]
    return {"F": res["F"] * 100, "P": res["P"] * 100, "B": res["B"] * 100, "M": res["M"] * 100, "RA": res["RA"] * 100,
            "HV": hv, "HRC": interp(HV_HRC, hv) if hv >= 240 else float("nan"), "rate": rate, "vcr": vcr,
            "Ms": s["Ms"], "A1": s["A1"], "A3": s["A3"], "tau": tau, "ev": ev, "s": s}


TTT = Calc(
    id="ttt_cct", module="charts",
    name=("TTT ve CCT diyagramı", "TTT and CCT diagrams"),
    desc=("Su verme sonrası mikroyapı ve sertlik: sürekli soğumada (su, tuz banyosu, yağ, hava, fırın) ya da izotermal "
          "beklemede ferrit, perlit, beynit, martensit ve kalıntı östenit oranları; kritik soğuma hızı. Eğriler temsili "
          "atlas biçimindedir (JMAK + Scheil toplanabilirliği, Koistinen–Marburger).",
          "Microstructure and hardness after quenching: ferrite, pearlite, bainite, martensite and retained austenite for "
          "continuous cooling (water, salt bath, oil, air, furnace) or an isothermal hold; critical cooling rate. Curves "
          "are representative atlas shapes (JMAK + Scheil additivity, Koistinen–Marburger)."),
    inputs=[
        In("steel", "", ("çelik", "steel"), "", 2, 1, 5, 0, 1, TTT_CHOICES),
        In("mode", "", ("işlem", "treatment"), "", 1, 1, 2, 0, 1, TTT_MODES),
        In("medium", "", ("soğutma ortamı (CCT)", "quench medium (CCT)"), "", 3, 1, 5, 0, 1, MEDIA_CHOICES),
        In("Th", "T_i", ("izotermal sıcaklık (TTT)", "isothermal temperature (TTT)"), "°C", 400, 30, 900, 0, 10),
        In("th", "t_i", ("bekleme süresi (TTT)", "hold time (TTT)"), "s", 300, 0.2, 1e5, 1, 10),
    ],
    outputs=[
        Out("M", "M", ("martensit", "martensite"), "%", "Koistinen–Marburger: 1 − e^(−0,011·(Mₛ − T))"),
        Out("B", "B", ("beynit", "bainite"), "%", "JMAK + Scheil"),
        Out("P", "P", ("perlit", "pearlite"), "%", "JMAK + Scheil"),
        Out("F", "F", ("öncü ferrit", "proeutectoid ferrite"), "%", "denge oranıyla sınırlı"),
        Out("RA", "γ_k", ("kalıntı östenit", "retained austenite"), "%", "1 − ΣX"),
        Out("HV", "HV", ("sertlik", "hardness"), "HV", "Σ Xᵢ·HVᵢ"),
        Out("HRC", "HRC", ("sertlik (yaklaşık)", "hardness (approx.)"), "HRC", "ASTM E140 çevirme"),
        Out("rate", "v₇₀₀", ("700 °C'de soğuma hızı", "cooling rate at 700 °C"), "°C/s", "(700 − 25) / τ"),
        Out("vcr", "v_kr", ("kritik soğuma hızı (tam sertleşme)", "critical cooling rate (full hardening)"), "°C/s",
            "F + P + B ≤ %1, ikiye bölme"),
        Out("Ms", "Mₛ", ("martensit başlangıç sıcaklığı", "martensite start"), "°C", "atlas"),
        Out("A3", "A₃", ("üst kritik sıcaklık", "upper critical temperature"), "°C", "atlas"),
    ],
    fn=_ttt,
)


# ================================================================ psikrometri
def p_ws(t):
    """Doymuş su buharı basıncı, kPa (ASHRAE 2017, Hyland–Wexler; t °C, −100…200)."""
    T = t + 273.15
    if t < 0:
        ln = (-5.6745359e3 / T + 6.3925247 - 9.677843e-3 * T + 6.2215701e-7 * T ** 2 + 2.0747825e-9 * T ** 3
              - 9.484024e-13 * T ** 4 + 4.1635019 * math.log(T))
    else:
        ln = (-5.8002206e3 / T + 1.3914993 - 4.8640239e-2 * T + 4.1764768e-5 * T ** 2 - 1.4452093e-8 * T ** 3
              + 6.5459673 * math.log(T))
    return math.exp(ln) / 1000


def W_of(pw, p):
    return 0.621945 * pw / (p - pw)


def h_of(t, W):
    return 1.006 * t + W * (2501 + 1.86 * t)


def t_dew(pw):
    lo, hi = -100.0, 200.0
    for _ in range(70):
        m = (lo + hi) / 2
        if p_ws(m) < pw:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def t_wet(t, W, p):
    lo, hi = -100.0, t
    for _ in range(70):
        m = (lo + hi) / 2
        Ws = W_of(p_ws(m), p)
        Wc = ((2501 - 2.326 * m) * Ws - 1.006 * (t - m)) / (2501 + 1.86 * t - 4.186 * m)
        if Wc > W:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2


def _psy(v):
    t, phi, p = v["t"], v["rh"] / 100, v["p"]
    _req(-40 <= t <= 90 and 0 <= phi <= 1 and p > 10, "−40…90 °C, bağıl nem 0–100 %", "−40…90 °C, relative humidity 0–100 %")
    pws = p_ws(t)
    _req(pws < p, "Bu basınçta su kaynar: sıcaklığı düşürün", "Water boils at this pressure: lower the temperature")
    pw = phi * pws
    W = W_of(pw, p)
    Ws = W_of(pws, p)
    h = h_of(t, W)
    vv = 0.287042 * (t + 273.15) * (1 + 1.607858 * W) / p
    return {"pws": pws, "pw": pw, "W": W * 1000, "Ws": Ws * 1000, "mu": W / Ws * 100 if Ws else 0.0, "h": h, "v": vv,
            "rho": (1 + W) / vv, "tdp": t_dew(pw) if pw > 0 else float("nan"), "twb": t_wet(t, W, p)}


PSY = Calc(
    id="psychro", module="charts",
    name=("Psikrometrik diyagram", "Psychrometric chart"),
    desc=("Nemli hava özellikleri (ASHRAE, doymuş buhar basıncı Hyland–Wexler): özgül nem, entalpi, özgül hacim, çiğ "
          "noktası ve yaş termometre sıcaklığı. Noktayı bağıl nem ve entalpi çizgileriyle diyagramda gösterir.",
          "Moist air properties (ASHRAE, saturation pressure by Hyland–Wexler): humidity ratio, enthalpy, specific volume, "
          "dew point and wet-bulb temperature. Shows the point on the chart with RH and enthalpy lines."),
    inputs=[
        In("t", "t", ("kuru termometre sıcaklığı", "dry-bulb temperature"), "°C", 25, -40, 90, 1, 1),
        In("rh", "φ", ("bağıl nem", "relative humidity"), "%", 50, 0, 100, 1, 5),
        In("p", "p", ("atmosfer basıncı", "atmospheric pressure"), "kPa", 101.325, 10, 200, 3, 1),
    ],
    outputs=[
        Out("W", "x", ("özgül nem", "humidity ratio"), "g/kg", "0,621945·p_w / (p − p_w)"),
        Out("h", "h", ("entalpi", "enthalpy"), "kJ/kg", "1,006·t + x·(2501 + 1,86·t)"),
        Out("tdp", "t_ç", ("çiğ noktası", "dew point"), "°C", "p_ws(t_ç) = p_w"),
        Out("twb", "t_y", ("yaş termometre sıcaklığı", "wet-bulb temperature"), "°C", "ASHRAE adyabatik doyma"),
        Out("v", "v", ("özgül hacim", "specific volume"), "m³/kg", "0,287042·T·(1 + 1,607858·x) / p"),
        Out("rho", "ρ", ("yoğunluk", "density"), "kg/m³", "(1 + x) / v"),
        Out("pw", "p_w", ("su buharı kısmi basıncı", "vapour partial pressure"), "kPa", "φ·p_ws"),
        Out("pws", "p_ws", ("doymuş buhar basıncı", "saturation pressure"), "kPa", "Hyland–Wexler"),
        Out("Ws", "x_s", ("doymuş özgül nem", "saturation humidity ratio"), "g/kg", "0,621945·p_ws / (p − p_ws)"),
        Out("mu", "μ", ("doyma derecesi", "degree of saturation"), "%", "x / x_s"),
    ],
    fn=_psy,
)

CALCS = [MOODY, IRONC, TTT, PSY]
