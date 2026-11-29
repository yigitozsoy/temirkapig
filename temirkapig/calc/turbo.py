"""Pompa ve türbinler: santrifüj çark hız üçgenleri (Euler), çalışma noktası, özgül hız ve NPSH, Pelton türbini.

Hız üçgeni gösterimi: u çevresel hız, c mutlak hız, w bağıl hız; c_m meridyen (radyal) bileşen, c_u çevresel bileşen.
β bağıl hızın çevre yönüyle açısı, α mutlak hızın açısı. Girişte ön dönme yok (c_u1 = 0)."""
import math

from .base import Calc, CalcError, In, Out

G = 9.81


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


# ------------------------------------------------------------------ santrifüj çark
def _euler(v):
    Q = v["Q"] / 3600
    n, D1, D2, b1, b2 = v["n"], v["D1"] / 1000, v["D2"] / 1000, v["b1"] / 1000, v["b2"] / 1000
    z = max(2, round(v["z"]))
    _req(Q > 0 and n > 0 and b1 > 0 and b2 > 0, "Debi, devir ve kanal genişlikleri sıfırdan büyük olmalı",
         "Flow, speed and channel widths must be positive")
    _req(D2 > D1 > 0, "Çıkış çapı giriş çapından büyük olmalı (D₂ > D₁)", "Outlet diameter must exceed inlet (D₂ > D₁)")
    b2a = math.radians(v["beta2"])
    u1, u2 = math.pi * D1 * n / 60, math.pi * D2 * n / 60
    cm1, cm2 = Q / (math.pi * D1 * b1), Q / (math.pi * D2 * b2)
    cu2i = u2 - cm2 / math.tan(b2a)
    _req(cu2i > 0, "Bu debide çark basma yapmıyor (c_u2 ≤ 0): debiyi düşürün ya da β₂'yi büyütün",
         "The impeller delivers no head at this flow (c_u2 ≤ 0)")
    sig = 1 - math.sqrt(math.sin(b2a)) / z ** 0.7                     # Wiesner kayma katsayısı
    cu2 = sig * u2 - cm2 / math.tan(b2a)
    Hth = u2 * cu2 / G
    H = v["eta_h"] * Hth
    Ph = v["rho"] * G * Q * H
    return {
        "u1": u1, "c1": cm1, "w1": math.hypot(u1, cm1), "beta1": math.degrees(math.atan2(cm1, u1)),
        "u2": u2, "cm2": cm2, "cu2i": cu2i, "cu2": cu2, "c2": math.hypot(cu2, cm2), "w2": cm2 / math.sin(b2a),
        "alpha2": math.degrees(math.atan2(cm2, cu2)), "sig": sig,
        "Hinf": u2 * cu2i / G, "Hth": Hth, "H": H, "Ph": Ph / 1000, "P": Ph / v["eta"] / 1000,
    }


EULER = Calc(
    id="pump_euler", module="turbo",
    name=("Santrifüj pompa çarkı", "Centrifugal pump impeller"),
    desc=("Giriş ve çıkış hız üçgenleri, Euler basma yüksekliği H_th∞ = u₂·c_u2 / g. Sonlu kanat sayısı için Wiesner "
          "kayma katsayısı, hidrolik verimle gerçek basma yüksekliği ve mil gücü. Girişte ön dönme yok (c_u1 = 0).",
          "Inlet and outlet velocity triangles, Euler head H_th∞ = u₂·c_u2 / g. Wiesner slip for a finite blade "
          "count, real head with hydraulic efficiency and shaft power. No inlet pre-swirl (c_u1 = 0)."),
    inputs=[
        In("Q", "Q", ("debi", "flow rate"), "m³/h", 120, 0.1, 1e5, 1, 5),
        In("n", "n", ("devir", "speed"), "d/dk", 1450, 50, 30000, 0, 50),
        In("D1", "D₁", ("çark giriş çapı", "inlet diameter"), "mm", 110, 5, 3000, 1, 5),
        In("D2", "D₂", ("çark çıkış çapı", "outlet diameter"), "mm", 290, 10, 5000, 1, 5),
        In("b1", "b₁", ("giriş kanal genişliği", "inlet width"), "mm", 30, 1, 1000, 1, 1),
        In("b2", "b₂", ("çıkış kanal genişliği", "outlet width"), "mm", 16, 1, 1000, 1, 1),
        In("beta2", "β₂", ("kanat çıkış açısı", "blade outlet angle"), "°", 25, 10, 90, 1, 1),
        In("z", "z", ("kanat sayısı", "number of blades"), "", 7, 2, 20, 0, 1),
        In("eta_h", "η_h", ("hidrolik verim", "hydraulic efficiency"), "", 0.85, 0.3, 1, 3, 0.01),
        In("eta", "η", ("toplam verim", "overall efficiency"), "", 0.75, 0.2, 1, 3, 0.01),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 500, 2000, 0, 1),
    ],
    outputs=[
        Out("u1", "u₁", ("giriş çevresel hızı", "inlet blade speed"), "m/s", "π·D₁·n / 60"),
        Out("c1", "c₁", ("giriş mutlak hızı", "inlet absolute velocity"), "m/s", "Q / (π·D₁·b₁) = c_m1"),
        Out("w1", "w₁", ("giriş bağıl hızı", "inlet relative velocity"), "m/s", "√(u₁² + c₁²)"),
        Out("beta1", "β₁", ("gerekli giriş kanat açısı", "required inlet blade angle"), "°", "arctan(c_m1 / u₁)"),
        Out("u2", "u₂", ("çıkış çevresel hızı", "outlet blade speed"), "m/s", "π·D₂·n / 60"),
        Out("cm2", "c_m2", ("çıkış meridyen hızı", "outlet meridional velocity"), "m/s", "Q / (π·D₂·b₂)"),
        Out("w2", "w₂", ("çıkış bağıl hızı", "outlet relative velocity"), "m/s", "c_m2 / sin β₂"),
        Out("cu2i", "c_u2∞", ("çevresel bileşen (sonsuz kanat)", "whirl component (infinite blades)"), "m/s",
            "u₂ − c_m2 / tan β₂"),
        Out("sig", "σ", ("kayma katsayısı", "slip factor"), "", "1 − √(sin β₂) / z^0,7  (Wiesner)"),
        Out("cu2", "c_u2", ("çevresel bileşen (kaymalı)", "whirl component (with slip)"), "m/s", "σ·u₂ − c_m2 / tan β₂"),
        Out("c2", "c₂", ("çıkış mutlak hızı", "outlet absolute velocity"), "m/s", "√(c_u2² + c_m2²)"),
        Out("alpha2", "α₂", ("çıkış mutlak hız açısı", "outlet flow angle"), "°", "arctan(c_m2 / c_u2)"),
        Out("Hinf", "H_th∞", ("Euler basma yüksekliği", "Euler head"), "m", "u₂·c_u2∞ / g"),
        Out("Hth", "H_th", ("teorik basma yüksekliği", "theoretical head"), "m", "u₂·c_u2 / g"),
        Out("H", "H", ("basma yüksekliği", "head"), "m", "η_h·H_th"),
        Out("Ph", "P_h", ("hidrolik güç", "hydraulic power"), "kW", "ρ·g·Q·H"),
        Out("P", "P", ("mil gücü", "shaft power"), "kW", "P_h / η"),
    ],
    fn=_euler,
)


# ------------------------------------------------------------------ çalışma noktası
MODES = ((1.0, ("tek pompa", "single pump")), (2.0, ("iki paralel", "two in parallel")), (3.0, ("iki seri", "two in series")))


def pump_head(q, v, mode):
    """Pompa(lar) karakteristiği H(Q): H = H₀ − a·Q² (tek pompa nominal noktadan). Q m³/h."""
    a = (v["H0"] - v["Hn"]) / v["Qn"] ** 2
    if mode == 2:
        return v["H0"] - a * (q / 2) ** 2
    if mode == 3:
        return 2 * (v["H0"] - a * q ** 2)
    return v["H0"] - a * q ** 2


def sys_head(q, v):
    return v["Hst"] + v["hv"] / v["Qn"] ** 2 * q ** 2


def pump_eta(q, v, mode):
    """Verim eğrisi: en iyi verim noktası nominal debide, η = η_max·(2x − x²), x = Q / Q_n (pompa başına)."""
    qp = q / 2 if mode == 2 else q
    x = qp / v["Qn"]
    return max(0.0, v["eta_max"] * (2 * x - x * x))


def _point(v):
    mode = round(v["mode"])
    _req(v["H0"] > v["Hn"] > 0 and v["Qn"] > 0, "Kapalı vana basıncı nominal basmadan büyük olmalı (H₀ > H_n > 0)",
         "Shut-off head must exceed nominal head (H₀ > H_n > 0)")
    _req(v["Hst"] >= 0 and v["hv"] > 0, "Statik yükseklik ≥ 0, kayıp > 0 olmalı", "Static head ≥ 0, losses > 0")
    a = (v["H0"] - v["Hn"]) / v["Qn"] ** 2
    k = v["hv"] / v["Qn"] ** 2
    if mode == 2:
        A, H0 = a / 4, v["H0"]
    elif mode == 3:
        A, H0 = 2 * a, 2 * v["H0"]
    else:
        A, H0 = a, v["H0"]
    _req(H0 > v["Hst"], "Pompa statik yüksekliği yenemiyor (H₀ ≤ H_st)", "The pump cannot overcome the static head")
    q = math.sqrt((H0 - v["Hst"]) / (A + k))
    H = v["Hst"] + k * q * q
    eta = pump_eta(q, v, mode)
    P = v["rho"] * G * q / 3600 * H / max(eta, 1e-6) / 1000
    return {"Qop": q, "Hop": H, "eta_op": eta, "P": P, "Qr": q / v["Qn"] / (2 if mode == 2 else 1),
            "Hsys0": v["Hst"], "a": a, "k": k}


POINT = Calc(
    id="pump_point", module="turbo",
    name=("Pompa çalışma noktası", "Pump operating point"),
    desc=("Pompa eğrisi H = H₀ − a·Q² ile sistem eğrisi H = H_st + k·Q² kesişir. Eğri nominal noktadan kurulur; iki "
          "pompa paralelde debiyi, seride basmayı paylaşır. Verim eğrisi en iyi verim noktası nominal debide olacak biçimde.",
          "The pump curve H = H₀ − a·Q² meets the system curve H = H_st + k·Q². Built from the nominal point; two pumps in "
          "parallel share the flow, in series the head. Efficiency peaks at the nominal flow."),
    inputs=[
        In("H0", "H₀", ("kapalı vana basma yüksekliği", "shut-off head"), "m", 42, 1, 3000, 1, 1),
        In("Qn", "Q_n", ("nominal debi", "nominal flow"), "m³/h", 100, 0.1, 1e5, 1, 5),
        In("Hn", "H_n", ("nominal basma yüksekliği", "nominal head"), "m", 32, 0.5, 3000, 1, 1),
        In("eta_max", "η_max", ("en iyi verim", "best efficiency"), "", 0.78, 0.2, 1, 3, 0.01),
        In("Hst", "H_st", ("statik yükseklik", "static head"), "m", 18, 0, 3000, 1, 1),
        In("hv", "h_v", ("Q_n'deki sistem kaybı", "system loss at Q_n"), "m", 10, 0.01, 3000, 2, 0.5),
        In("mode", "", ("bağlantı", "arrangement"), "", 1, choices=MODES),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 500, 2000, 0, 1),
    ],
    outputs=[
        Out("Qop", "Q", ("çalışma debisi", "operating flow"), "m³/h", "H_pompa(Q) = H_st + k·Q²"),
        Out("Hop", "H", ("çalışma basma yüksekliği", "operating head"), "m", "H_st + k·Q²"),
        Out("eta_op", "η", ("çalışma verimi", "efficiency at duty"), "", "η_max·(2x − x²),  x = Q / Q_n"),
        Out("P", "P", ("mil gücü (toplam)", "shaft power (total)"), "kW", "ρ·g·Q·H / η"),
        Out("Qr", "Q / Q_n", ("pompa başına bağıl debi", "relative flow per pump"), "", "Q_pompa / Q_n"),
        Out("a", "a", ("pompa eğrisi katsayısı", "pump curve coefficient"), "m/(m³/h)²", "(H₀ − H_n) / Q_n²"),
        Out("k", "k", ("sistem eğrisi katsayısı", "system curve coefficient"), "m/(m³/h)²", "h_v / Q_n²"),
    ],
    fn=_point,
)


# ------------------------------------------------------------------ özgül hız ve NPSH
def impeller_type(nq):
    if nq < 35:
        return ("radyal çark", "radial impeller")
    if nq < 80:
        return ("karışık akışlı çark", "mixed-flow impeller")
    return ("eksenel çark (pervane)", "axial impeller (propeller)")


def _nq(v):
    Q, H, n = v["Q"] / 3600, v["H"], v["n"]
    _req(Q > 0 and H > 0 and n > 0, "Debi, basma ve devir sıfırdan büyük olmalı", "Flow, head and speed must be positive")
    nq = n * math.sqrt(Q) / H ** 0.75
    rg = v["rho"] * G
    hp = (v["p0"] * 1e5 - v["pv"] * 1e3) / rg                     # m
    npsha = hp - v["zs"] - v["hs"]
    margin = npsha - v["NPSHr"]
    zmax = hp - v["hs"] - v["NPSHr"] - 0.5
    ok = (("yeterli (≥ 0,5 m pay)", "sufficient (≥ 0.5 m)") if margin >= 0.5 else
          ("sınırda", "marginal") if margin >= 0 else ("kavitasyon var", "cavitation"))
    return {"nq": nq, "ns": 3.65 * nq, "type": impeller_type(nq), "hp": hp, "NPSHa": npsha, "margin": margin,
            "zmax": zmax, "state": ok}


NQ = Calc(
    id="pump_nq", module="turbo",
    name=("Özgül hız ve kavitasyon", "Specific speed and cavitation"),
    desc=("Özgül hız n_q = n·√Q / H^¾ (Q m³/s, H m, n d/dk) çark tipini belirler. Emme tarafında mevcut NPSH, "
          "katalogdaki gerekli NPSH'tan en az 0,5 m büyük olmalı. z_s: pompa ekseninin emme su yüzeyinden yüksekliği "
          "(pompa altta ise eksi).",
          "Specific speed n_q = n·√Q / H^¾ (Q m³/s, H m, n rpm) selects the impeller type. Available NPSH must exceed "
          "the catalogue NPSH by at least 0.5 m. z_s: pump axis above the suction level (negative if flooded)."),
    inputs=[
        In("Q", "Q", ("debi", "flow rate"), "m³/h", 120, 0.1, 1e6, 1, 5),
        In("H", "H", ("basma yüksekliği", "head"), "m", 32, 0.5, 3000, 1, 1),
        In("n", "n", ("devir", "speed"), "d/dk", 1450, 50, 30000, 0, 50),
        In("p0", "p₀", ("emme yüzeyindeki basınç", "pressure on suction surface"), "bar", 1.013, 0.01, 100, 3, 0.01),
        In("pv", "p_v", ("buhar basıncı", "vapour pressure"), "kPa", 2.34, 0, 5000, 2, 0.1),
        In("zs", "z_s", ("emme yüksekliği", "suction lift"), "m", 4, -50, 15, 2, 0.25),
        In("hs", "h_s", ("emme hattı kaybı", "suction line loss"), "m", 1.2, 0, 50, 2, 0.1),
        In("NPSHr", "NPSH_g", ("gerekli NPSH (katalog)", "required NPSH (catalogue)"), "m", 3.5, 0.1, 50, 2, 0.1),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 500, 2000, 0, 1),
    ],
    outputs=[
        Out("nq", "n_q", ("özgül hız", "specific speed"), "", "n·√Q / H^¾"),
        Out("ns", "n_s", ("güç özgül hızı", "power specific speed"), "", "3,65·n_q"),
        Out("type", "", ("çark tipi", "impeller type"), "", "n_q < 35 radyal · < 80 karışık · eksenel"),
        Out("hp", "", ("basınç farkı yüksekliği", "pressure head margin"), "m", "(p₀ − p_v) / (ρ·g)"),
        Out("NPSHa", "NPSH_m", ("mevcut NPSH", "available NPSH"), "m", "(p₀ − p_v) / (ρ·g) − z_s − h_s"),
        Out("margin", "Δ", ("NPSH payı", "NPSH margin"), "m", "NPSH_m − NPSH_g"),
        Out("zmax", "z_s,max", ("en büyük emme yüksekliği", "maximum suction lift"), "m",
            "(p₀ − p_v) / (ρ·g) − h_s − NPSH_g − 0,5"),
        Out("state", "", ("kavitasyon", "cavitation")),
    ],
    fn=_nq,
)


# ------------------------------------------------------------------ Pelton
def _pelton(v):
    H, Q, n = v["H"], v["Q"], v["n"]
    zj = max(1, round(v["zj"]))
    _req(H > 0 and Q > 0 and n > 0, "Düşü, debi ve devir sıfırdan büyük olmalı", "Head, flow and speed must be positive")
    c0 = math.sqrt(2 * G * H)
    c1 = v["cv"] * c0
    u = v["ku"] * c0
    _req(u < c1, "Kepçe hızı jet hızından küçük olmalı (k_u < c_v)", "Bucket speed must be below jet speed")
    D = 60 * u / (math.pi * n)
    dj = math.sqrt(4 * Q / (zj * math.pi * c1))
    w1 = c1 - u
    w2 = v["kw"] * w1
    th = math.radians(180 - v["beta2"])                             # çıkışta w₂'nin geri dönüş açısı
    c2u = u - w2 * math.cos(th)
    c2r = w2 * math.sin(th)
    P = v["rho"] * Q * u * (w1 + w2 * math.cos(th))
    Phyd = v["rho"] * G * Q * H
    return {
        "c1": c1, "u": u, "w1": w1, "w2": w2, "c2": math.hypot(c2u, c2r), "c2u": c2u,
        "D": D * 1000, "dj": dj * 1000, "Ddj": D / dj, "zb": round(15 + 0.5 * D / dj),
        "P": P / 1000, "eta": P / Phyd, "nqt": n * math.sqrt(Q / zj) / H ** 0.75,
    }


PELTON = Calc(
    id="pelton", module="turbo",
    name=("Pelton türbini", "Pelton turbine"),
    desc=("Jet hızı c₁ = c_v·√(2gH), kepçe hızı u = k_u·√(2gH). Bağıl hız kepçede β₂ kadar döner ve k_w kadar "
          "azalır: P = ρ·Q·u·(w₁ + w₂·cos(180° − β₂)). En iyi verim u ≈ c₁ / 2 dolayında.",
          "Jet speed c₁ = c_v·√(2gH), bucket speed u = k_u·√(2gH). The relative velocity turns by β₂ in the bucket "
          "and drops by k_w: P = ρ·Q·u·(w₁ + w₂·cos(180° − β₂)). Best efficiency near u ≈ c₁ / 2."),
    inputs=[
        In("H", "H", ("net düşü", "net head"), "m", 400, 10, 2000, 1, 10),
        In("Q", "Q", ("debi", "flow rate"), "m³/s", 0.8, 0.001, 100, 3, 0.05),
        In("n", "n", ("devir", "speed"), "d/dk", 750, 50, 3000, 0, 25),
        In("zj", "z_j", ("jet (nozul) sayısı", "number of jets"), "", 2, 1, 6, 0, 1),
        In("cv", "c_v", ("nozul hız katsayısı", "nozzle velocity coefficient"), "", 0.98, 0.8, 1, 3, 0.005),
        In("ku", "k_u", ("hız oranı u / √(2gH)", "speed ratio u / √(2gH)"), "", 0.46, 0.2, 0.9, 3, 0.01),
        In("beta2", "β₂", ("kepçe sapma açısı", "bucket deflection angle"), "°", 165, 90, 180, 1, 1),
        In("kw", "k_w", ("bağıl hız oranı w₂ / w₁", "relative velocity ratio w₂ / w₁"), "", 0.9, 0.5, 1, 3, 0.01),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 998, 500, 2000, 0, 1),
    ],
    outputs=[
        Out("c1", "c₁", ("jet hızı", "jet velocity"), "m/s", "c_v·√(2gH)"),
        Out("u", "u", ("kepçe çevresel hızı", "bucket speed"), "m/s", "k_u·√(2gH)"),
        Out("w1", "w₁", ("giriş bağıl hızı", "inlet relative velocity"), "m/s", "c₁ − u"),
        Out("w2", "w₂", ("çıkış bağıl hızı", "outlet relative velocity"), "m/s", "k_w·w₁"),
        Out("c2", "c₂", ("çıkış mutlak hızı (kayıp)", "outlet absolute velocity (loss)"), "m/s", "|u⃗ + w⃗₂|"),
        Out("D", "D", ("çark çapı (kepçe dairesi)", "pitch circle diameter"), "mm", "60·u / (π·n)"),
        Out("dj", "d_j", ("jet çapı", "jet diameter"), "mm", "√(4Q / (z_j·π·c₁))"),
        Out("Ddj", "D / d_j", ("çap oranı", "diameter ratio"), "", "D / d_j  (≈ 10…20)"),
        Out("zb", "z_k", ("önerilen kepçe sayısı", "suggested bucket count"), "", "15 + 0,5·D / d_j"),
        Out("P", "P", ("çark gücü", "runner power"), "kW", "ρ·Q·u·(w₁ + w₂·cos(180° − β₂))"),
        Out("eta", "η_h", ("hidrolik verim", "hydraulic efficiency"), "", "P / (ρ·g·Q·H)"),
        Out("nqt", "n_q", ("jet başına özgül hız", "specific speed per jet"), "", "n·√(Q / z_j) / H^¾"),
    ],
    fn=_pelton,
)

CALCS = [EULER, POINT, NQ, PELTON]
