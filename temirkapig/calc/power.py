"""Elektrik tesisatı ve güç sistemleri (module="power", bölüm "elec"): kablo kesiti ve gerilim düşümü
(IEC 60364-5-52), reaktif güç kompanzasyonu, AG kısa devre akımı (IEC 60909-0), üç fazlı güç ve fazörler,
topraklama direnci (Dwight, BS 7430), iç aydınlatma (lümen yöntemi, EN 12464-1), UPS akü seçimi (Peukert)."""
import cmath
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

SQ3 = math.sqrt(3)

# ================================================================ ortak tablolar
SECTIONS = (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240)
# kesici / sigorta anma akımları (IEC 60898, IEC 60947-2, IEC 60269 ortak sıra), A
BREAKERS = (6, 10, 13, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000,
            1250, 1600, 2000, 2500)

METHODS = (
    (0, ("A1 · tek damarlı iletken, ısı yalıtımlı duvarda boruda", "A1 · single-core, conduit in insulated wall")),
    (1, ("B1 · tek damarlı iletken, duvar üstünde boruda / kanalda", "B1 · single-core, conduit / trunking on wall")),
    (2, ("C · çok damarlı kablo, duvara kelepçeli", "C · multi-core cable clipped to wall")),
    (3, ("D1 · çok damarlı kablo, toprakta boru içinde", "D1 · multi-core cable in duct in ground")),
    (4, ("E · çok damarlı kablo, havada delikli tavada", "E · multi-core cable on perforated tray in air")),
)
METHOD_SHORT = ("A1", "B1", "C", "D1", "E")

# IEC 60364-5-52 Tablo B.52.2 – B.52.5 ve B.52.10 / B.52.12, bakır, A. Sıra: A1, B1, C, D1, E (SECTIONS boyunca).
# Anahtar: (yalıtım 0 PVC / 1 XLPE, yüklü iletken sayısı 2 / 3)
IZ_CU = {
    (0, 2): ((14.5, 19.5, 26, 34, 46, 61, 80, 99, 119, 151, 182, 210, 240, 273, 321),
             (17.5, 24, 32, 41, 57, 76, 101, 125, 151, 192, 232, 269, 300, 341, 400),
             (19.5, 27, 36, 46, 63, 85, 112, 138, 168, 213, 258, 299, 344, 392, 461),
             (22, 29, 37, 46, 60, 78, 99, 119, 140, 173, 204, 231, 261, 292, 336),
             (22, 30, 40, 51, 70, 94, 119, 148, 180, 232, 282, 328, 379, 434, 514)),
    (0, 3): ((13.5, 18, 24, 31, 42, 56, 73, 89, 108, 136, 164, 188, 216, 245, 286),
             (15.5, 21, 28, 36, 50, 68, 89, 110, 134, 171, 207, 239, 262, 296, 346),
             (17.5, 24, 32, 41, 57, 76, 96, 119, 144, 184, 223, 259, 299, 341, 403),
             (18, 24, 30, 38, 50, 64, 82, 98, 116, 143, 169, 192, 217, 243, 280),
             (18.5, 25, 34, 43, 60, 80, 101, 126, 153, 196, 238, 276, 319, 364, 430)),
    (1, 2): ((19, 26, 35, 45, 61, 81, 106, 131, 158, 200, 241, 278, 318, 362, 424),
             (23, 31, 42, 54, 75, 100, 133, 164, 198, 253, 306, 354, 393, 449, 528),
             (24, 33, 45, 58, 80, 107, 138, 171, 209, 269, 328, 382, 441, 506, 599),
             (25, 33, 43, 53, 71, 91, 116, 139, 164, 203, 239, 271, 306, 343, 395),
             (26, 36, 49, 63, 86, 115, 149, 185, 225, 289, 352, 410, 473, 542, 641)),
    (1, 3): ((17, 23, 31, 40, 54, 73, 95, 117, 141, 179, 216, 249, 285, 324, 380),
             (20, 28, 37, 48, 66, 88, 117, 144, 175, 222, 269, 312, 342, 384, 450),
             (22, 30, 40, 52, 71, 96, 119, 147, 179, 229, 278, 322, 371, 424, 500),
             (21, 28, 36, 44, 58, 75, 96, 115, 135, 167, 197, 223, 251, 281, 324),
             (23, 32, 42, 54, 75, 100, 127, 158, 192, 246, 298, 346, 399, 456, 538)),
}
AL_RATIO = 0.76          # alüminyum / bakır akım oranı (aynı tablolarda 16–240 mm² için 0,76–0,78)

# gruplama katsayıları (IEC 60364-5-52 Tablo B.52.17 – B.52.19): (devre sayısı, k)
_GRP = {
    "bunch": ((1, 1.0), (2, 0.80), (3, 0.70), (4, 0.65), (5, 0.60), (6, 0.57), (7, 0.54), (8, 0.52), (9, 0.50),
              (12, 0.45), (16, 0.41), (20, 0.38)),
    "wall": ((1, 1.0), (2, 0.85), (3, 0.79), (4, 0.75), (5, 0.73), (6, 0.72), (7, 0.72), (8, 0.71), (9, 0.70)),
    "duct": ((1, 1.0), (2, 0.85), (3, 0.75), (4, 0.70), (5, 0.65), (6, 0.60)),
    "tray": ((1, 1.0), (2, 0.88), (3, 0.82), (4, 0.77), (5, 0.75), (6, 0.73), (7, 0.73), (8, 0.72), (9, 0.72)),
}
_GRP_OF = ("bunch", "bunch", "wall", "duct", "tray")

# özdirenç, Ω·mm²/m. İşletmede (gerilim düşümü, IEC 60364-5-52 G.52.1: 1,25·ρ20); IEC 60909-0 kısa devre (20 °C)
RHO_RUN = (0.0225, 0.036)
RHO_SC = (1 / 54, 1 / 34)
X_CABLE = 0.08e-3        # Ω/m, çok damarlı kablo reaktansı (IEC 60364-5-52 G.52.1)

CU_AL = ((0, ("bakır (Cu)", "copper (Cu)")), (1, ("alüminyum (Al)", "aluminium (Al)")))
INSUL = ((0, ("PVC (70 °C)", "PVC (70 °C)")), (1, ("XLPE (90 °C)", "XLPE (90 °C)")))


def std_up(x, seq):
    """seq içinde x'e eşit ya da büyük ilk standart değer (yoksa None)."""
    return next((s for s in seq if s >= x - 1e-9), None)


def group_factor(method, n):
    pts = _GRP[_GRP_OF[int(method)]]
    n = max(1.0, n)
    if n >= pts[-1][0]:
        return pts[-1][1]
    for (n0, k0), (n1, k1) in zip(pts, pts[1:]):
        if n0 <= n <= n1:
            return k0 + (k1 - k0) * (n - n0) / (n1 - n0)
    return 1.0


def temp_factor(xlpe, ground, T):
    """IEC 60364-5-52 Tablo B.52.14 / B.52.15: k = √((θ_max − T) / (θ_max − T_ref))."""
    tmax = 90 if xlpe else 70
    tref = 20 if ground else 30
    if T >= tmax - 1:
        raise CalcError(f"Ortam sıcaklığı yalıtım sınırına ({tmax} °C) çok yakın",
                        f"Ambient temperature too close to the insulation limit ({tmax} °C)")
    return math.sqrt((tmax - T) / (tmax - tref))


def iz_table(xlpe, loaded, method, S, al=False):
    base = IZ_CU[(1 if xlpe else 0, loaded)][int(method)][SECTIONS.index(S)]
    return base * (AL_RATIO if al else 1.0)


def cable_name(three, S, al, xlpe, npar=1):
    cores = 5 if three else 3
    code = ("NA2XY" if xlpe else "NAYY") if al else ("N2XY" if xlpe else "NYY")
    s = f"{cores} × {S:g} mm²".replace(".", ",")
    s_en = f"{cores} × {S:g} mm²"
    pre_tr = f"{npar} paralel ({s})" if npar > 1 else s
    pre_en = f"{npar} parallel ({s_en})" if npar > 1 else s_en
    return (f"{pre_tr} {'Al' if al else 'Cu'}, {code}", f"{pre_en} {'Al' if al else 'Cu'}, {code}")


# ================================================================ kablo kesiti ve gerilim düşümü
def _cable(v):
    three = round(v["sys"]) == 3
    U = v["U3"] if three else v["U1"]
    cos = v["cos"]
    if U <= 0:
        raise CalcError("Gerilim sıfırdan büyük olmalı", "Voltage must be positive")
    if not 0 < cos <= 1:
        raise CalcError("cos φ 0 ile 1 arasında olmalı", "cos φ must be between 0 and 1")
    sin = math.sqrt(max(0.0, 1 - cos * cos))
    U0 = U / SQ3 if three else U
    if round(v["mode"]) == 0:
        if v["P"] <= 0:
            raise CalcError("Güç sıfırdan büyük olmalı", "Power must be positive")
        P = v["P"] * 1000
        Ib = P / (SQ3 * U * cos) if three else P / (U * cos)
    else:
        Ib = v["Ib"]
        if Ib <= 0:
            raise CalcError("Akım sıfırdan büyük olmalı", "Current must be positive")
        P = (SQ3 * U if three else U) * Ib * cos
    L = v["L"]
    if L <= 0:
        raise CalcError("Kablo boyu sıfırdan büyük olmalı", "Cable length must be positive")
    al, xlpe, m = round(v["mat"]) == 1, round(v["ins"]) == 1, int(round(v["meth"]))
    ground = m == 3
    kT = temp_factor(xlpe, ground, v["Tg"] if ground else v["Ta"])
    npar = max(1, int(round(v["np"])))
    ncirc = max(1, int(round(v["ng"]))) - 1 + npar          # paralel kablolar ayrı devre sayılır
    kG = group_factor(m, ncirc)
    In_ = std_up(Ib, BREAKERS)
    if In_ is None:
        raise CalcError(f"Akım {Ib:.0f} A: standart koruma aralığının dışında; paralel besleme ya da bara kullanın",
                        f"Current {Ib:.0f} A exceeds the standard protective device range; use parallel feeders or busbar")
    loaded = 3 if three else 2
    b = 1 if three else 2
    rho = RHO_RUN[1 if al else 0]

    def drop(S):
        R, X = rho * L / (S * npar), X_CABLE * L / npar
        u = b * (R * cos + X * sin) * Ib                       # IEC 60364-5-52 G.52.1 (faz–nötr ya da çevrim)
        return u, 100 * u / U0, R

    def iz(S):
        return iz_table(xlpe, loaded, m, S, al) * kT * kG * npar

    cand = [S for S in SECTIONS if S >= (16 if al else 1.5)]
    S_th = next((S for S in cand if iz(S) >= In_), None)
    S_du = next((S for S in cand if drop(S)[1] <= v["dumax"]), None)
    if v["sec"] > 0:
        S = min(SECTIONS, key=lambda s: abs(s - v["sec"]))
        if al and S < 16:
            raise CalcError("Alüminyum iletkende en küçük kesit 16 mm² (IEC 60364-5-52 Tablo 52.2)",
                            "Minimum aluminium conductor size is 16 mm² (IEC 60364-5-52 Table 52.2)")
        gov = ("elle seçilen kesit", "manually selected size")
    elif S_th is not None and S_du is not None:
        S = max(S_th, S_du)
        gov = (("akım taşıma (I_z ≥ I_n)", "current capacity (I_z ≥ I_n)") if S_th >= S_du else
               ("gerilim düşümü", "voltage drop"))
    else:
        S = SECTIONS[-1]
        gov = ("240 mm² yetmiyor: paralel kablo sayısını artırın", "240 mm² insufficient: add parallel cables")
    u, dup, R = drop(S)
    nload = 3 if three else 2
    Ploss = nload * Ib * Ib * R if three else 2 * Ib * Ib * R
    none = ("> 240 mm²", "> 240 mm²")
    return {"Ib": Ib, "In": In_, "kT": kT, "kG": kG,
            "Sth": S_th if S_th is not None else none, "Sdu": S_du if S_du is not None else none,
            "S": S, "gov": gov, "desig": cable_name(three, S, al, xlpe, npar), "Iz": iz(S),
            "du": dup / 100 * U, "dup": dup, "Ploss": Ploss, "Plossp": 100 * Ploss / P}


CABLE = Calc(
    id="cable", module="power",
    name=("Kablo kesiti ve gerilim düşümü", "Cable sizing and voltage drop"),
    desc=("Alçak gerilim kablosunun kesiti: işletme akımı I_b, standart koruma anma akımı I_n ve düzeltilmiş akım taşıma "
          "kapasitesi I_z (IEC 60364-5-52 Ek B tabloları; sıcaklık ve gruplama katsayıları) ile I_b ≤ I_n ≤ I_z; aynı "
          "anda gerilim düşümü sınırı. İkisini de sağlayan en küçük standart kesit seçilir ya da elle verilen kesit "
          "denetlenir. Alüminyum akımları bakırın 0,76 katı alınır. Gerilim düşümü sınırları: İç Tesisler Yönetmeliği "
          "(sayaçtan sonra aydınlatma %1,5, motor / ısıtma %3), IEC 60364-5-52 G (genel şebekeden: aydınlatma %3, diğer %5).",
          "Low-voltage cable size: design current I_b, standard protective device rating I_n and corrected current-"
          "carrying capacity I_z (IEC 60364-5-52 Annex B tables with temperature and grouping factors) so that "
          "I_b ≤ I_n ≤ I_z, together with the voltage-drop limit. The smallest standard size meeting both is selected, "
          "or a manually given size is checked. Aluminium ampacity is taken as 0.76 × copper. Voltage-drop limits: "
          "Turkish wiring regulation (after the meter: lighting 1.5 %, motors / heating 3 %), IEC 60364-5-52 G "
          "(public supply: lighting 3 %, other 5 %)."),
    inputs=[
        In("sys", "", ("sistem", "system"), "", 3, choices=((1, ("1 faz (L + N)", "single-phase (L + N)")),
                                                          (3, ("3 faz (L1 L2 L3 + N)", "three-phase (L1 L2 L3 + N)")))),
        In("U1", "U", ("anma gerilimi (faz–nötr)", "rated voltage (phase–neutral)"), "V", 230, 1, 1000, 0, 10,
           show=lambda v: round(v["sys"]) == 1),
        In("U3", "U", ("anma gerilimi (fazlar arası)", "rated voltage (line–line)"), "V", 400, 1, 1000, 0, 10,
           show=lambda v: round(v["sys"]) == 3),
        In("mode", "", ("yük verisi", "load given as"), "", 0,
           choices=((0, ("güç ve cos φ", "power and cos φ")), (1, ("akım ve cos φ", "current and cos φ")))),
        In("P", "P", ("yük gücü (aktif)", "load power (active)"), "kW", 30, 0.001, 1e5, 2, 1,
           show=lambda v: round(v["mode"]) == 0),
        In("Ib", "I_b", ("işletme akımı", "design current"), "A", 50, 0.01, 1e4, 1, 1,
           show=lambda v: round(v["mode"]) == 1),
        In("cos", "cos φ", ("güç faktörü", "power factor"), "", 0.85, 0.05, 1, 2, 0.01),
        In("mat", "", ("iletken", "conductor"), "", 0, choices=CU_AL),
        In("ins", "", ("yalıtım", "insulation"), "", 0, choices=INSUL),
        In("sec", "S", ("kesit", "cross-section"), "mm²", 0,
           choices=((0, ("otomatik (en küçük uygun)", "automatic (smallest adequate)")),) +
           tuple((s, f"{s:g} mm²".replace(".", ",")) for s in SECTIONS)),
        In("np", "n_p", ("paralel kablo sayısı", "cables in parallel"), "", 1, 1, 8, 0, 1),
        In("meth", "", ("döşeme yöntemi", "installation method"), "", 2, choices=METHODS),
        In("Ta", "T_a", ("ortam sıcaklığı", "ambient temperature"), "°C", 30, -10, 80, 0, 5,
           show=lambda v: round(v["meth"]) != 3),
        In("Tg", "T_g", ("toprak sıcaklığı", "ground temperature"), "°C", 20, -10, 60, 0, 5,
           show=lambda v: round(v["meth"]) == 3),
        In("ng", "n_g", ("aynı güzergâhta devre sayısı (bu dahil)", "circuits grouped together (incl. this)"), "",
           1, 1, 20, 0, 1),
        In("L", "L", ("kablo boyu", "cable length"), "m", 50, 0.1, 1e5, 1, 5),
        In("dumax", "ΔU_max", ("izin verilen gerilim düşümü", "permitted voltage drop"), "%", 3, 0.1, 20, 2, 0.5),
    ],
    outputs=[
        Out("Ib", "I_b", ("işletme akımı", "design current"), "A", "P / (√3·U·cos φ)  ·  1 fazda P / (U·cos φ)"),
        Out("In", "I_n", ("koruma anma akımı (standart)", "protective device rating (standard)"), "A", "I_n ≥ I_b"),
        Out("kT", "k_T", ("sıcaklık düzeltme katsayısı", "temperature correction factor"), "",
            "√((θ_max − T) / (θ_max − T_ref))"),
        Out("kG", "k_G", ("gruplama katsayısı", "grouping factor"), "", "IEC 60364-5-52 B.52.17–19"),
        Out("Sth", "S_I", ("akım taşımaya göre en küçük kesit", "smallest size by current capacity"), "mm²",
            "I_tablo·k_T·k_G ≥ I_n"),
        Out("Sdu", "S_ΔU", ("gerilim düşümüne göre en küçük kesit", "smallest size by voltage drop"), "mm²",
            "ΔU ≤ ΔU_max"),
        Out("S", "S", ("seçilen kesit", "selected size"), "mm²", "max(S_I, S_ΔU)"),
        Out("gov", "", ("belirleyen ölçüt", "governing criterion"), ""),
        Out("desig", "", ("kablo", "cable"), ""),
        Out("Iz", "I_z", ("akım taşıma kapasitesi (düzeltilmiş)", "current-carrying capacity (corrected)"), "A",
            "I_tablo·k_T·k_G·n_p"),
        Out("du", "ΔU", ("gerilim düşümü", "voltage drop"), "V", "b·(ρ·L/S·cos φ + λ·L·sin φ)·I_b"),
        Out("dup", "ΔU", ("gerilim düşümü (bağıl)", "voltage drop (relative)"), "%", "100·u / U_0"),
        Out("Ploss", "P_k", ("kablo kaybı", "cable loss"), "W", "n·I_b²·R"),
        Out("Plossp", "P_k/P", ("kayıp oranı", "loss ratio"), "%", ""),
    ],
    fn=_cable,
    refs=("IEC 60364-5-52:2009 Ek B (akım taşıma, düzeltme katsayıları), Ek G (gerilim düşümü)",
          "Elektrik İç Tesisleri Yönetmeliği (gerilim düşümü sınırları)",
          "Schneider Electric, Electrical Installation Guide, bölüm G"),
)


def _ch_cable(v, r):
    n = Notes()
    Iz, In_, Ib = r["Iz"], r["In"], r["Ib"]
    if Iz < In_:
        n.add(BAD, "I_z = {} A < I_n = {} A: kablo korunmuyor, kesiti büyütün",
              "I_z = {} A < I_n = {} A: cable not protected, increase the size", Iz, In_)
    else:
        n.add(OK, "I_b = {} A ≤ I_n = {} A ≤ I_z = {} A (IEC 60364-4-43 433.1)",
              "I_b = {} A ≤ I_n = {} A ≤ I_z = {} A (IEC 60364-4-43 433.1)", Ib, In_, Iz)
    n.le(("Gerilim düşümü", "Voltage drop"), r["dup"], v["dumax"], "%", warn=0.95)
    if r["dup"] > 1.5 and v["dumax"] > 1.5:
        n.add(WARN, "ΔU = {} % > %1,5: aydınlatma / priz linyesiyse İç Tesisler Yönetmeliği sınırını aşar",
              "ΔU = {} % > 1.5 %: exceeds the Turkish limit if this is a lighting / socket circuit", r["dup"])
    if r["Plossp"] > 5:
        n.add(WARN, "Kablo kaybı gücün %{}'i: işletme maliyeti yüksek, kesiti büyütmeyi değerlendirin",
              "Cable loss is {} % of the power: consider a larger size", r["Plossp"])
    if isinstance(r["gov"], tuple) and r["gov"][0].startswith("240"):
        n.add(BAD, "Tek kabloyla sağlanamıyor: paralel kablo sayısını artırın",
              "Not achievable with one cable: add parallel cables")
    return n


# ================================================================ reaktif güç kompanzasyonu
CAP_STEPS = (2.5, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 40, 50, 60, 75, 100)        # kVAr, standart kondansatör
SCHEMES = ((1, 1, 2, 2, 2, 2), (1, 2, 2, 2, 2, 2), (1, 2, 4, 4, 4, 4))           # 6 kademeli röle düzenleri


def bank_steps(Qc):
    """Kurulacak toplam en küçük olacak biçimde (düzen, temel kademe q0, toplam)."""
    best = None
    for sch in SCHEMES:
        q0 = std_up(Qc / sum(sch), CAP_STEPS)
        if q0 is None:
            q0 = math.ceil(Qc / sum(sch) / 25) * 25
        tot = q0 * sum(sch)
        if best is None or tot < best[2] - 1e-9:
            best = (sch, q0, tot)
    return best


def _steps_text(sch, q0, tr):
    parts = []
    for m in sorted(set(sch)):
        k = sch.count(m)
        q = f"{q0 * m:g}"
        parts.append(f"{k} × {q.replace('.', ',') if tr else q}")
    return " + ".join(parts) + " kVAr"


def _pf(v):
    P, c1, c2, U, f = v["P"], v["c1"], v["c2"], v["U"], v["f"]
    if P <= 0 or U <= 0 or f <= 0:
        raise CalcError("Güç, gerilim ve frekans sıfırdan büyük olmalı", "Power, voltage and frequency must be positive")
    if not (0 < c1 < 1 and 0 < c2 <= 1):
        raise CalcError("cos φ 0 ile 1 arasında olmalı", "cos φ must be between 0 and 1")
    if c2 <= c1:
        raise CalcError("Hedef cos φ₂ mevcut cos φ₁'den büyük olmalı", "Target cos φ₂ must exceed present cos φ₁")
    t1, t2 = math.tan(math.acos(c1)), math.tan(math.acos(c2))
    Qc = P * (t1 - t2)
    S1, S2 = P / c1, P / c2
    I1, I2 = S1 * 1000 / (SQ3 * U), S2 * 1000 / (SQ3 * U)
    w = 2 * math.pi * f
    delta = round(v["conn"]) == 0
    C = Qc * 1000 / ((3 if delta else 1) * w * U * U) * 1e6
    sch, q0, tot = bank_steps(Qc)
    return {"Q1": P * t1, "Q2": P * t2, "Qc": Qc, "S1": S1, "S2": S2, "I1": I1, "I2": I2,
            "dI": 100 * (1 - I2 / I1), "dPl": 100 * (1 - (c1 / c2) ** 2), "C": C,
            "Ic": Qc * 1000 / (SQ3 * U), "Qinst": tot, "q0": q0,
            "steps": (_steps_text(sch, q0, True), _steps_text(sch, q0, False)), "tan2": t2}


PF = Calc(
    id="pf_correction", module="power",
    name=("Reaktif güç kompanzasyonu", "Power factor correction"),
    desc=("Üç fazlı yükün güç faktörünü cos φ₁'den cos φ₂'ye çıkarmak için gereken kondansatör gücü Q_c = P·(tan φ₁ − "
          "tan φ₂), faz başına kapasite (üçgen ya da yıldız bağlı), akımdaki ve kayıplardaki azalma ve 6 kademeli "
          "otomatik kompanzasyon rölesi için standart kademe önerisi. Harmonikli tesiste (sürücü, UPS) filtreli "
          "(p = %7 reaktörlü) kademe kullanın.",
          "Capacitor power to raise a three-phase load from cos φ₁ to cos φ₂, Q_c = P·(tan φ₁ − tan φ₂), capacitance "
          "per phase (delta or star), reduction of current and losses, and a standard step proposal for a 6-step "
          "automatic power factor relay. Use detuned (p = 7 %) steps where harmonics are present (drives, UPS)."),
    inputs=[
        In("P", "P", ("aktif güç", "active power"), "kW", 100, 0.01, 1e6, 2, 5),
        In("c1", "cos φ₁", ("mevcut güç faktörü", "present power factor"), "", 0.75, 0.05, 0.999, 3, 0.01),
        In("c2", "cos φ₂", ("hedef güç faktörü", "target power factor"), "", 0.99, 0.05, 1, 3, 0.01),
        In("U", "U", ("hat gerilimi", "line voltage"), "V", 400, 1, 1e5, 0, 10),
        In("f", "f", ("frekans", "frequency"), "Hz", 50, 1, 1000, 0, 10),
        In("conn", "", ("kondansatör bağlantısı", "capacitor connection"), "", 0,
           choices=((0, ("üçgen (Δ)", "delta (Δ)")), (1, ("yıldız (Y)", "star (Y)")))),
    ],
    outputs=[
        Out("Q1", "Q₁", ("mevcut reaktif güç", "present reactive power"), "kVAr", "P·tan φ₁"),
        Out("Q2", "Q₂", ("hedef reaktif güç", "target reactive power"), "kVAr", "P·tan φ₂"),
        Out("Qc", "Q_c", ("gerekli kondansatör gücü", "required capacitor power"), "kVAr", "P·(tan φ₁ − tan φ₂)"),
        Out("S1", "S₁", ("görünür güç (önce)", "apparent power (before)"), "kVA", "P / cos φ₁"),
        Out("S2", "S₂", ("görünür güç (sonra)", "apparent power (after)"), "kVA", "P / cos φ₂"),
        Out("I1", "I₁", ("hat akımı (önce)", "line current (before)"), "A", "S₁ / (√3·U)"),
        Out("I2", "I₂", ("hat akımı (sonra)", "line current (after)"), "A", "S₂ / (√3·U)"),
        Out("dI", "ΔI", ("akımdaki azalma", "current reduction"), "%", "1 − cos φ₁ / cos φ₂"),
        Out("dPl", "ΔP_k", ("hat kayıplarındaki azalma", "line loss reduction"), "%", "1 − (cos φ₁ / cos φ₂)²"),
        Out("C", "C", ("faz başına kapasite", "capacitance per phase"), "µF", "Δ: Q_c / (3·ω·U²)  ·  Y: Q_c / (ω·U²)"),
        Out("Ic", "I_c", ("kondansatör akımı", "capacitor current"), "A", "Q_c / (√3·U)"),
        Out("q0", "q₀", ("en küçük kademe", "smallest step"), "kVAr", ""),
        Out("steps", "", ("kademe düzeni (6 kademe)", "step arrangement (6 steps)"), ""),
        Out("Qinst", "Q_kur", ("kurulu kondansatör gücü", "installed capacitor power"), "kVAr", "≥ Q_c"),
    ],
    fn=_pf,
    refs=("IEC 60831-1 (AG kompanzasyon kondansatörleri)",
          "Schneider Electric, Electrical Installation Guide, bölüm L (kW başına kVAr tablosu)",
          "Elektrik Piyasası Tüketici Hizmetleri Yönetmeliği (reaktif enerji sınırları: endüktif %20, kapasitif %15)"),
)


def _ch_pf(v, r):
    n = Notes()
    if r["tan2"] > 0.2 + 1e-9:
        n.add(WARN, "Hedef cos φ₂ = {}: endüktif reaktif enerji aktifin %{}'i > %20 (reaktif bedel riski; ≥ 0,981 hedefleyin)",
              "Target cos φ₂ = {}: inductive reactive energy {} % of active > 20 % (penalty risk; aim ≥ 0.981)",
              v["c2"], 100 * r["tan2"])
    else:
        n.add(OK, "Endüktif reaktif / aktif = %{} ≤ %20", "Inductive reactive / active = {} % ≤ 20 %", 100 * r["tan2"])
    if r["q0"] > 0.15 * r["Qc"]:
        n.add(WARN, "En küçük kademe {} kVAr, Q_c'nin %15'inden büyük: düşük yükte aşırı kompanzasyon (kapasitif) riski",
              "Smallest step {} kVAr exceeds 15 % of Q_c: over-compensation (capacitive) risk at light load", r["q0"])
    if v["c2"] > 0.995:
        n.add(WARN, "cos φ₂ ≈ 1 hedefi: yük azaldığında kapasitife geçme riski (kapasitif sınır %15)",
              "cos φ₂ ≈ 1: risk of leading power factor at light load (capacitive limit 15 %)")
    return n


# ================================================================ AG kısa devre akımı (IEC 60909)
ICU = (6, 10, 15, 16, 20, 25, 36, 42, 50, 65, 70, 85, 100, 150)


def icm_factor(icu):
    """IEC 60947-2 Tablo 2: kapama kapasitesi I_cm ≥ n·I_cu."""
    return 1.5 if icu <= 6 else 1.7 if icu <= 10 else 2.0 if icu <= 20 else 2.1 if icu <= 50 else 2.2


def kappa(R, X):
    return 1.02 + 0.98 * math.exp(-3 * R / X) if X > 0 else 1.0


def _sc(v):
    U, Sk, Sn, uk, Pk = v["U"], v["Sk"] * 1e6, v["Sn"] * 1e3, v["uk"] / 100, v["Pk"]
    if min(U, Sk, Sn, uk) <= 0 or Pk < 0:
        raise CalcError("Gerilim, güçler ve u_k sıfırdan büyük olmalı", "Voltage, powers and u_k must be positive")
    cmax = v["c"]
    cmin = 0.90 if cmax > 1.07 else 0.95
    U0 = U / SQ3
    # şebeke (AG tarafına indirgenmiş): R_Q = 0,1·X_Q, X_Q = 0,995·Z_Q (IEC 60909-0 6.2)
    ZQ = cmax * U * U / Sk
    zq = complex(0.0995 * ZQ, 0.995 * ZQ)
    # transformatör + K_T düzeltmesi (IEC 60909-0 6.3.3)
    ZT = uk * U * U / Sn
    RT = Pk * U * U / Sn ** 2
    if RT >= ZT:
        raise CalcError("P_k çok büyük: R_T ≥ Z_T (u_k ile tutarsız)", "P_k too large: R_T ≥ Z_T (inconsistent with u_k)")
    XT = math.sqrt(ZT * ZT - RT * RT)
    KT = 0.95 * cmax / (1 + 0.6 * XT / (U * U / Sn))
    zt = complex(RT, XT) * KT
    # kablo: faz ve PE iletkeni, 20 °C (en büyük akım) ve 80 °C (en küçük akım)
    al = round(v["mat"]) == 1
    L, S = v["L"], v["S"]
    Spe = S if v["Spe"] <= 0 else v["Spe"]
    if L < 0 or S <= 0:
        raise CalcError("Kablo boyu ve kesiti geçersiz", "Invalid cable length or size")
    rho = RHO_SC[1 if al else 0]
    RL, RPE, XL = rho * L / S, rho * L / Spe, X_CABLE * L
    zl = complex(RL, XL)
    zb = zq + zt
    ze = zb + zl
    Ik3b = cmax * U / (SQ3 * abs(zb))
    Ik3e = cmax * U / (SQ3 * abs(ze))
    ipb = kappa(zb.real, zb.imag) * math.sqrt(2) * Ik3b
    ipe = kappa(ze.real, ze.imag) * math.sqrt(2) * Ik3e
    # faz–PE çevrimi (Dyn trafo: sıfır bileşen trafoda kapanır, şebeke 2/3 katkı)
    zs_max = 2 / 3 * zq + zt + complex(RL + RPE, 2 * XL)
    hot = 1 + 0.004 * (80 - 20)
    zs_min = 2 / 3 * zq + zt + complex((RL + RPE) * hot, 2 * XL)
    Ik1e = cmax * U0 / abs(zs_max)
    Ik1min = cmin * U0 / abs(zs_min)
    Ia = v["kI"] * v["Inb"]
    k = (143 if round(v["ins"]) == 1 else 115) if not al else (94 if round(v["ins"]) == 1 else 76)
    Smin = Ik3b * math.sqrt(v["tk"]) / k
    return {"In2": Sn / (SQ3 * U), "ZQ": abs(zq) * 1e3, "KT": KT, "ZT": abs(zt) * 1e3, "ZL": abs(zl) * 1e3,
            "Ik3b": Ik3b / 1e3, "ipb": ipb / 1e3, "Ik3e": Ik3e / 1e3, "ipe": ipe / 1e3, "Ik1e": Ik1e / 1e3,
            "Zs": abs(zs_min) * 1e3, "Ik1min": Ik1min / 1e3, "Ia": Ia, "Smin": Smin, "kth": k}


SC = Calc(
    id="short_circuit", module="power",
    name=("AG kısa devre akımı", "LV short-circuit current"),
    desc=("Orta gerilim şebekesi (S_k\"), dağıtım transformatörü (u_k, P_k) ve kablodan oluşan AG tesiste IEC 60909-0 "
          "empedans yöntemi: ana dağıtım barasında ve kablo sonunda üç faz kısa devre akımı I_k3, darbe akımı i_p (κ), "
          "kablo sonunda faz–PE çevrim empedansı ve en küçük bir faz–toprak akımı I_k1min (c_min, iletken 80 °C). "
          "Kablonun başındaki kesici için kesme / kapama kapasitesi, ani açma (I_a ≤ I_k1min, TN sistemde otomatik "
          "ayırma) ve kablo kısa devre ısıl dayanımı denetlenir.",
          "IEC 60909-0 impedance method for an LV installation fed from an MV network (S_k\"), a distribution "
          "transformer (u_k, P_k) and a cable: three-phase short-circuit current I_k3 and peak current i_p (κ) at the "
          "main busbar and at the cable end, phase–PE loop impedance and minimum line-to-earth current I_k1min "
          "(c_min, conductor at 80 °C). The feeder breaker is checked for breaking / making capacity, instantaneous trip "
          "(I_a ≤ I_k1min, automatic disconnection in TN) and cable thermal withstand."),
    inputs=[
        In("Sk", "S_k\"", ("OG şebeke kısa devre gücü", "MV network short-circuit power"), "MVA", 500, 1, 1e5, 0, 50),
        In("Sn", "S_n", ("trafo anma gücü", "transformer rating"), "kVA", 630, 10, 1e5, 0, 10),
        In("uk", "u_k", ("trafo kısa devre gerilimi", "transformer impedance voltage"), "%", 6, 1, 20, 2, 0.5),
        In("Pk", "P_k", ("trafo yük (bakır) kaybı", "transformer load loss"), "W", 6500, 0, 1e6, 0, 100),
        In("U", "U", ("AG anma gerilimi (fazlar arası)", "LV rated voltage (line–line)"), "V", 400, 100, 1000, 0, 10),
        In("c", "c_max", ("gerilim toleransı", "voltage tolerance"), "", 1.10,
           choices=((1.10, ("±%10 (c_max 1,10 · c_min 0,90)", "±10 % (c_max 1.10 · c_min 0.90)")),
                    (1.05, ("+%6 (c_max 1,05 · c_min 0,95)", "+6 % (c_max 1.05 · c_min 0.95)")))),
        In("L", "L", ("kablo boyu", "cable length"), "m", 50, 0, 1e4, 1, 5),
        In("S", "S", ("faz iletkeni kesiti", "phase conductor size"), "mm²", 95,
           choices=tuple((s, f"{s:g} mm²".replace(".", ",")) for s in SECTIONS)),
        In("Spe", "S_PE", ("PE iletkeni kesiti", "PE conductor size"), "mm²", 0,
           choices=((0, ("faz kesitiyle aynı", "same as phase")),) +
           tuple((s, f"{s:g} mm²".replace(".", ",")) for s in SECTIONS)),
        In("mat", "", ("iletken", "conductor"), "", 0, choices=CU_AL),
        In("ins", "", ("yalıtım", "insulation"), "", 0, choices=INSUL),
        In("Inb", "I_n", ("kesici anma akımı", "breaker rated current"), "A", 160, 1, 6300, 0, 10),
        In("kI", "I_a/I_n", ("ani (manyetik) açma katı", "instantaneous trip multiple"), "", 10, 2, 30, 1, 1),
        In("Icu", "I_cu", ("kesicinin kesme kapasitesi", "breaker breaking capacity"), "kA", 25,
           choices=tuple((x, f"{x} kA") for x in ICU)),
        In("tk", "t_k", ("kısa devre süresi", "fault duration"), "s", 0.1, 0.005, 5, 3, 0.05),
    ],
    outputs=[
        Out("In2", "I_2n", ("trafo AG anma akımı", "transformer LV rated current"), "A", "S_n / (√3·U)"),
        Out("ZQ", "Z_Q", ("şebeke empedansı", "network impedance"), "mΩ", "c·U² / S_k\""),
        Out("KT", "K_T", ("trafo düzeltme katsayısı", "transformer correction factor"), "",
            "0,95·c_max / (1 + 0,6·x_T)"),
        Out("ZT", "Z_TK", ("trafo empedansı (düzeltilmiş)", "transformer impedance (corrected)"), "mΩ",
            "K_T·u_k·U² / S_n"),
        Out("ZL", "Z_L", ("kablo empedansı (faz)", "cable impedance (phase)"), "mΩ", "ρ·L/S + j·0,08·L"),
        Out("Ik3b", "I_k3", ("bara kısa devre akımı", "busbar short-circuit current"), "kA", "c·U / (√3·|Z_k|)"),
        Out("ipb", "i_p", ("barada darbe akımı", "peak current at busbar"), "kA", "κ·√2·I_k3"),
        Out("Ik3e", "I_k3e", ("kablo sonunda I_k3", "I_k3 at cable end"), "kA", ""),
        Out("ipe", "i_pe", ("kablo sonunda darbe akımı", "peak current at cable end"), "kA", ""),
        Out("Ik1e", "I_k1", ("kablo sonunda faz–PE (en büyük)", "line–PE at cable end (max)"), "kA",
            "c_max·U_0 / |Z_s|"),
        Out("Zs", "Z_s", ("çevrim empedansı (80 °C)", "loop impedance (80 °C)"), "mΩ",
            "⅔·Z_Q + Z_TK + (R_L + R_PE)·1,24 + j·2X_L"),
        Out("Ik1min", "I_k1min", ("en küçük faz–PE akımı", "minimum line–PE current"), "kA", "c_min·U_0 / |Z_s|"),
        Out("Ia", "I_a", ("ani açma akımı", "instantaneous trip current"), "A", "k·I_n"),
        Out("Smin", "S_min", ("ısıl dayanım için en küçük kesit", "minimum size for thermal withstand"), "mm²",
            "I_k3·√t_k / k"),
    ],
    fn=_sc,
    refs=("IEC 60909-0:2016 (kısa devre akımları, c katsayıları, K_T, κ)", "IEC 60364-4-41 (otomatik ayırma)",
          "IEC 60364-5-54 / 60364-4-43 434.5 (k katsayıları: Cu/PVC 115, Cu/XLPE 143, Al/PVC 76, Al/XLPE 94)",
          "IEC 60947-2 Tablo 2 (I_cm / I_cu)", "CENELEC TR 50480 (çevrim empedansı)"),
)


def _ch_sc(v, r):
    n = Notes()
    Icu = v["Icu"]
    if r["Ik3b"] > Icu:
        n.add(BAD, "I_k3 = {} kA > I_cu = {} kA: kesici kısa devreyi kesemez", "I_k3 = {} kA > I_cu = {} kA: breaker cannot "
              "interrupt the fault", r["Ik3b"], Icu)
    else:
        n.le(("Bara I_k3 / I_cu", "Busbar I_k3 / I_cu"), r["Ik3b"], Icu, "kA", warn=0.9)
    Icm = icm_factor(Icu) * Icu
    n.le(("Darbe akımı i_p / I_cm", "Peak current i_p / I_cm"), r["ipb"], Icm, "kA", warn=0.95)
    Ik1 = r["Ik1min"] * 1000
    if Ik1 < r["Ia"]:
        n.add(BAD, "I_k1min = {} A < I_a = {} A: kesici ani açmıyor, ayırma süresi aşılabilir (kesiti büyütün, kabloyu "
              "kısaltın ya da RCD kullanın)", "I_k1min = {} A < I_a = {} A: no instantaneous trip, disconnection time may "
              "be exceeded (larger cable, shorter run or RCD)", Ik1, r["Ia"])
    elif Ik1 < 1.2 * r["Ia"]:
        n.add(WARN, "I_k1min = {} A, I_a = {} A'e yakın (manyetik açma toleransı ±%20)",
              "I_k1min = {} A close to I_a = {} A (magnetic trip tolerance ±20 %)", Ik1, r["Ia"])
    else:
        n.add(OK, "I_k1min = {} A ≥ 1,2·I_a = {} A: ani açma, TN ayırma süresi sağlanır",
              "I_k1min = {} A ≥ 1.2·I_a = {} A: instantaneous trip, TN disconnection time met", Ik1, 1.2 * r["Ia"])
    if v["S"] < r["Smin"]:
        n.add(BAD, "Kablo kesiti {} mm² < {} mm²: kısa devre ısıl dayanımı yetersiz",
              "Cable {} mm² < {} mm²: insufficient short-circuit thermal withstand", v["S"], r["Smin"])
    else:
        n.add(OK, "Kablo ısıl dayanımı: S = {} mm² ≥ S_min = {} mm²", "Cable thermal withstand: S = {} mm² ≥ S_min = {} mm²",
              v["S"], r["Smin"])
    if v["Inb"] > r["In2"] * 1.0001 and v["L"] > 0:
        n.add(WARN, "Kesici anma akımı {} A trafo anma akımından ({} A) büyük", "Breaker rating {} A exceeds transformer "
              "rated current ({} A)", v["Inb"], r["In2"])
    return n


# ================================================================ üç fazlı güç
A = cmath.exp(2j * math.pi / 3)


def _three(v):
    U = v["U"]
    if U <= 0:
        raise CalcError("Gerilim sıfırdan büyük olmalı", "Voltage must be positive")
    star = round(v["conn"]) == 0
    U0 = U / SQ3
    Ps = (v["Pa"], v["Pb"], v["Pc"])
    cs = (v["ca"], v["cb"], v["cc"])
    if any(p < 0 for p in Ps) or sum(Ps) <= 0:
        raise CalcError("Faz güçleri negatif olamaz, toplam sıfırdan büyük olmalı",
                        "Phase powers must be non-negative with a positive total")
    if any(not 0 < c <= 1 for c in cs):
        raise CalcError("cos φ 0 ile 1 arasında olmalı", "cos φ must be between 0 and 1")
    Sc = [complex(p, p * math.tan(math.acos(c))) * 1000 for p, c in zip(Ps, cs)]
    if star:
        Uph = [cmath.rect(U0, 0), cmath.rect(U0, -2 * math.pi / 3), cmath.rect(U0, 2 * math.pi / 3)]
        Iph = [(s / u).conjugate() for s, u in zip(Sc, Uph)]
        Il = list(Iph)
        IN = sum(Il)
    else:                                                  # yükler L1–L2, L2–L3, L3–L1 arasında
        Uph = [cmath.rect(U, math.pi / 6), cmath.rect(U, -math.pi / 2), cmath.rect(U, 5 * math.pi / 6)]
        Iph = [(s / u).conjugate() for s, u in zip(Sc, Uph)]
        Il = [Iph[0] - Iph[2], Iph[1] - Iph[0], Iph[2] - Iph[1]]
        IN = 0j
    St = sum(Sc)
    Im = [abs(i) for i in Il]
    avg = sum(Im) / 3
    I1 = (Il[0] + A * Il[1] + A * A * Il[2]) / 3
    I2 = (Il[0] + A * A * Il[1] + A * Il[2]) / 3
    return {"U0": U0, "I1p": abs(Iph[0]), "I2p": abs(Iph[1]), "I3p": abs(Iph[2]),
            "Ia": Im[0], "Ib": Im[1], "Ic": Im[2], "IN": abs(IN), "phN": math.degrees(cmath.phase(IN)) if abs(IN) > 1e-9 else 0.0,
            "P": St.real / 1000, "Q": St.imag / 1000, "S": abs(St) / 1000, "cos": St.real / abs(St),
            "unb": 100 * max(abs(x - avg) for x in Im) / avg, "neg": 100 * abs(I2) / abs(I1) if abs(I1) > 0 else 0.0,
            "_I": Il, "_Iph": Iph, "_U": Uph, "_IN": IN}


THREE = Calc(
    id="three_phase", module="power",
    name=("Üç fazlı güç ve fazörler", "Three-phase power and phasors"),
    desc=("Yıldız (nötrlü, dört iletkenli) ya da üçgen bağlı, fazlara ayrı ayrı yüklenmiş sistem: faz ve hat akımları, "
          "dengesiz yükte nötr akımı (fazör toplamı), toplam P / Q / S ve güç faktörü, akım dengesizliği (en büyük "
          "sapma / ortalama ve ters bileşen oranı I₂/I₁). Yükler endüktif (geri) güç faktörlü kabul edilir.",
          "Star (four-wire with neutral) or delta system with individually loaded phases: phase and line currents, "
          "neutral current of an unbalanced load (phasor sum), total P / Q / S and power factor, current unbalance "
          "(max deviation / mean and negative-sequence ratio I₂/I₁). Loads are taken as lagging."),
    inputs=[
        In("conn", "", ("bağlantı", "connection"), "", 0,
           choices=((0, ("yıldız, nötrlü (Y)", "star with neutral (Y)")), (1, ("üçgen (Δ)", "delta (Δ)")))),
        In("U", "U", ("hat gerilimi", "line voltage"), "V", 400, 1, 1e5, 0, 10),
        In("Pa", "P_1", ("1. yük gücü (L1 ya da L1–L2)", "load 1 power (L1 or L1–L2)"), "kW", 10, 0, 1e5, 2, 1),
        In("ca", "cos φ_1", ("1. yük güç faktörü", "load 1 power factor"), "", 0.9, 0.05, 1, 2, 0.01),
        In("Pb", "P_2", ("2. yük gücü (L2 ya da L2–L3)", "load 2 power (L2 or L2–L3)"), "kW", 9, 0, 1e5, 2, 1),
        In("cb", "cos φ_2", ("2. yük güç faktörü", "load 2 power factor"), "", 0.85, 0.05, 1, 2, 0.01),
        In("Pc", "P_3", ("3. yük gücü (L3 ya da L3–L1)", "load 3 power (L3 or L3–L1)"), "kW", 8, 0, 1e5, 2, 1),
        In("cc", "cos φ_3", ("3. yük güç faktörü", "load 3 power factor"), "", 0.8, 0.05, 1, 2, 0.01),
    ],
    outputs=[
        Out("U0", "U_0", ("faz–nötr gerilimi", "phase–neutral voltage"), "V", "U / √3"),
        Out("I1p", "I_1", ("1. yük akımı", "load 1 current"), "A", "Y: S_1 / U_0  ·  Δ: S_1 / U"),
        Out("I2p", "I_2", ("2. yük akımı", "load 2 current"), "A", ""),
        Out("I3p", "I_3", ("3. yük akımı", "load 3 current"), "A", ""),
        Out("Ia", "I_L1", ("L1 hat akımı", "L1 line current"), "A", "Δ: I_L1 = I_12 − I_31 (fazör)"),
        Out("Ib", "I_L2", ("L2 hat akımı", "L2 line current"), "A", ""),
        Out("Ic", "I_L3", ("L3 hat akımı", "L3 line current"), "A", ""),
        Out("IN", "I_N", ("nötr akımı", "neutral current"), "A", "|I_L1 + I_L2 + I_L3|"),
        Out("phN", "φ_N", ("nötr akımı açısı", "neutral current angle"), "°", "U_L1'e göre"),
        Out("P", "P", ("toplam aktif güç", "total active power"), "kW", "ΣP"),
        Out("Q", "Q", ("toplam reaktif güç", "total reactive power"), "kVAr", "ΣP·tan φ"),
        Out("S", "S", ("toplam görünür güç", "total apparent power"), "kVA", "√(P² + Q²)"),
        Out("cos", "cos φ", ("toplam güç faktörü", "overall power factor"), "", "P / S"),
        Out("unb", "δ_I", ("akım dengesizliği", "current unbalance"), "%", "max|I − I_ort| / I_ort"),
        Out("neg", "I₂/I₁", ("ters bileşen oranı", "negative-sequence ratio"), "%", "simetrili bileşenler"),
    ],
    fn=_three,
    refs=("IEC 60038 (standart gerilimler)", "Simetrili bileşenler (Fortescue)",
          "Elektrik İç Tesisleri Yönetmeliği (yüklerin fazlara dengeli dağıtımı)"),
)


def _ch_three(v, r):
    n = Notes()
    if r["unb"] > 20:
        n.add(BAD, "Akım dengesizliği %{} > %20: yükleri fazlara yeniden dağıtın", "Current unbalance {} % > 20 %: "
              "redistribute the loads", r["unb"])
    elif r["unb"] > 10:
        n.add(WARN, "Akım dengesizliği %{} > %10", "Current unbalance {} % > 10 %", r["unb"])
    else:
        n.add(OK, "Akım dengesizliği %{} ≤ %10", "Current unbalance {} % ≤ 10 %", r["unb"])
    if round(v["conn"]) == 0 and r["IN"] > max(r["Ia"], r["Ib"], r["Ic"]):
        n.add(WARN, "Nötr akımı ({} A) en büyük faz akımını aşıyor: nötr kesiti faz kesitinden küçük olmamalı",
              "Neutral current ({} A) exceeds the largest phase current: neutral must be full size", r["IN"])
    if r["cos"] < 0.9:
        n.add(WARN, "Toplam cos φ = {} < 0,9: kompanzasyon gerekebilir", "Overall cos φ = {} < 0.9: correction may be "
              "required", r["cos"])
    return n


# ================================================================ topraklama direnci
LAMBDA_LINE = (0, 0, 1.00, 1.66, 2.15, 2.54, 2.87, 3.15, 3.39, 3.61, 3.81)      # BS 7430 Tablo 4, bir sıra


def rod_R(rho, L, d):
    """Dwight: R = ρ / (2πL)·(ln(8L/d) − 1)."""
    return rho / (2 * math.pi * L) * (math.log(8 * L / d) - 1)


def strip_R(rho, L, b, h):
    """Gömülü yatay iletken (Dwight, boy 2l, derinlik h, s = 2h), şeritte eşdeğer yarıçap b/4."""
    a, l_, s = b / 4, L / 2, 2 * h
    return rho / (4 * math.pi * l_) * (math.log(4 * l_ / a) + math.log(4 * l_ / s) - 2 + s / (2 * l_)
                                         - s * s / (16 * l_ * l_) + s ** 4 / (512 * l_ ** 4))


def plate_R(rho, c, h):
    """Gömülü levha (Dwight, yuvarlak levha s ≫ a), kare levhada eşit alanlı yarıçap a = c/√π, s = 2h."""
    a, s = c / math.sqrt(math.pi), 2 * h
    return rho / (8 * a) + rho / (4 * math.pi * s) * (1 - 7 * a * a / (12 * s * s) + 33 * a ** 4 / (40 * s ** 4))


def group_R(R1, rho, n, s):
    """BS 7430: bir sırada n elektrot, aralık s: R_n = R_1·(1 + λ·α) / n, α = ρ / (2π·R_1·s)."""
    if n <= 1:
        return R1
    lam = LAMBDA_LINE[min(int(n), 10)]
    return R1 * (1 + lam * rho / (2 * math.pi * R1 * s)) / n


def _earth(v):
    rho, typ = v["rho"], int(round(v["typ"]))
    if rho <= 0:
        raise CalcError("Zemin özdirenci sıfırdan büyük olmalı", "Soil resistivity must be positive")
    if typ == 0:
        if v["L"] <= 0 or v["d"] <= 0:
            raise CalcError("Çubuk boyu ve çapı sıfırdan büyük olmalı", "Rod length and diameter must be positive")
        R1 = rod_R(rho, v["L"], v["d"] / 1000)
    elif typ == 1:
        if v["Ls"] <= 0 or v["b"] <= 0 or v["h"] <= 0:
            raise CalcError("Şerit boyu, genişliği ve derinliği sıfırdan büyük olmalı",
                            "Strip length, width and depth must be positive")
        R1 = strip_R(rho, v["Ls"], v["b"] / 1000, v["h"])
    else:
        if v["a"] <= 0 or v["h"] <= 0:
            raise CalcError("Levha kenarı ve derinliği sıfırdan büyük olmalı", "Plate side and depth must be positive")
        R1 = plate_R(rho, v["a"], v["h"])
    if R1 <= 0:
        raise CalcError("Elektrot boyutları formül aralığının dışında", "Electrode dimensions outside formula range")
    nn = max(1, int(round(v["n"])))
    s = v["s"]
    if nn > 1 and s <= 0:
        raise CalcError("Elektrot aralığı sıfırdan büyük olmalı", "Electrode spacing must be positive")
    Rn = group_R(R1, rho, nn, s)
    nreq = next((k for k in range(1, 11) if group_R(R1, rho, k, max(s, 0.1)) <= v["Rt"]), None)
    IdN = v["IdN"] / 1000
    return {"R1": R1, "Rn": Rn, "eta": R1 / (nn * Rn), "RAmax": v["UL"] / IdN, "UB": Rn * IdN,
            "nreq": nreq if nreq is not None else ("> 10: ağ ya da derin çubuk", "> 10: use a grid or deep rods")}


EARTH = Calc(
    id="earthing", module="power",
    name=("Topraklama direnci", "Earthing resistance"),
    desc=("Tek elektrodun yayılma direnci (Dwight / IEEE 142): düşey çubuk, gömülü şerit, gömülü levha; bir sırada n "
          "elektrot için BS 7430 karşılıklı etki katsayısı λ ve kullanım katsayısı; hedef dirence ulaşmak için gereken "
          "elektrot sayısı; TT sistemde R_A·I_Δn ≤ U_L koşulu (IEC 60364-4-41 411.5.3). Zemin özdirenci örnekleri: "
          "bataklık 30, killi toprak 100, nemli kum 200, kuru kum / çakıl 1000, kaya 3000 Ω·m.",
          "Resistance to earth of a single electrode (Dwight / IEEE 142): vertical rod, buried strip, buried plate; "
          "BS 7430 mutual factor λ and utilisation for n electrodes in a line; electrodes needed to reach a target "
          "resistance; TT condition R_A·I_Δn ≤ U_L (IEC 60364-4-41 411.5.3). Typical soil resistivity: marsh 30, "
          "clay 100, wet sand 200, dry sand / gravel 1000, rock 3000 Ω·m."),
    inputs=[
        In("rho", "ρ_E", ("zemin özdirenci", "soil resistivity"), "Ω·m", 100, 1, 1e5, 0, 10),
        In("typ", "", ("elektrot tipi", "electrode type"), "", 0,
           choices=((0, ("düşey çubuk", "vertical rod")), (1, ("gömülü şerit", "buried strip")),
                    (2, ("gömülü levha (kare)", "buried plate (square)")))),
        In("L", "L", ("çubuk boyu", "rod length"), "m", 3, 0.3, 100, 2, 0.5, show=lambda v: round(v["typ"]) == 0),
        In("d", "d", ("çubuk çapı", "rod diameter"), "mm", 20, 5, 200, 1, 1, show=lambda v: round(v["typ"]) == 0),
        In("Ls", "L", ("şerit boyu", "strip length"), "m", 20, 1, 1e4, 1, 5, show=lambda v: round(v["typ"]) == 1),
        In("b", "b", ("şerit genişliği", "strip width"), "mm", 30, 5, 500, 0, 5, show=lambda v: round(v["typ"]) == 1),
        In("a", "a", ("levha kenarı", "plate side"), "m", 1, 0.1, 10, 2, 0.1, show=lambda v: round(v["typ"]) == 2),
        In("h", "h", ("gömme derinliği", "burial depth"), "m", 0.8, 0.1, 10, 2, 0.1, show=lambda v: round(v["typ"]) != 0),
        In("n", "n", ("elektrot sayısı (bir sırada)", "number of electrodes (in line)"), "", 4, 1, 10, 0, 1),
        In("s", "s", ("elektrot aralığı", "electrode spacing"), "m", 6, 0.5, 100, 1, 1, show=lambda v: v["n"] > 1),
        In("Rt", "R_hedef", ("hedef direnç", "target resistance"), "Ω", 10, 0.1, 1e4, 2, 1),
        In("IdN", "I_Δn", ("kaçak akım rölesi (RCD) anma akımı", "RCD rated residual current"), "mA", 300,
           choices=((30, "30 mA"), (100, "100 mA"), (300, "300 mA"), (500, "500 mA"), (1000, "1000 mA"))),
        In("UL", "U_L", ("izin verilen dokunma gerilimi", "conventional touch voltage limit"), "V", 50,
           choices=((50, ("50 V (normal)", "50 V (normal)")), (25, ("25 V (ıslak / tarım yerleri)", "25 V (wet / agricultural)")))),
    ],
    outputs=[
        Out("R1", "R_1", ("tek elektrot direnci", "single electrode resistance"), "Ω", "çubuk: ρ/(2πL)·(ln(8L/d) − 1)"),
        Out("Rn", "R_A", ("toplam yayılma direnci", "total resistance to earth"), "Ω", "R_1·(1 + λ·α) / n"),
        Out("eta", "η", ("kullanım katsayısı", "utilisation factor"), "", "R_1 / (n·R_A)"),
        Out("nreq", "n_gerek", ("hedef için elektrot sayısı", "electrodes for target"), "", "R_A ≤ R_hedef"),
        Out("RAmax", "R_A,max", ("TT için en büyük direnç", "maximum for TT"), "Ω", "U_L / I_Δn"),
        Out("UB", "U_B", ("dokunma gerilimi (I_Δn'de)", "touch voltage (at I_Δn)"), "V", "R_A·I_Δn"),
    ],
    fn=_earth,
    refs=("IEEE Std 142 (Green Book) Tablo 4-5, Dwight formülleri", "BS 7430:2011 (paralel elektrotlar, λ tablosu)",
          "IEC 60364-4-41 411.5.3 (TT sistem koşulu)", "Elektrik Tesislerinde Topraklamalar Yönetmeliği"),
)


def _ch_earth(v, r):
    n = Notes()
    n.le(("TT: R_A", "TT: R_A"), r["Rn"], r["RAmax"], "Ω", warn=0.8)
    if isinstance(r["nreq"], tuple):
        n.add(BAD, "Hedef {} Ω on elektrotla sağlanamıyor", "Target {} Ω not reachable with ten electrodes", v["Rt"])
    else:
        n.le(("R_A (hedef)", "R_A (target)"), r["Rn"], v["Rt"], "Ω", warn=0.95)
    if v["n"] > 1 and round(v["typ"]) == 0 and v["s"] < v["L"]:
        n.add(WARN, "Çubuk aralığı ({} m) çubuk boyundan ({} m) küçük: karşılıklı etki büyük, aralık ≥ 2L önerilir",
              "Rod spacing ({} m) below rod length ({} m): strong mutual effect, spacing ≥ 2L recommended", v["s"], v["L"])
    return n


# ================================================================ aydınlatma (lümen yöntemi)
LUX = ((50, ("50 lx · otopark, açık depo", "50 lx · car park, outdoor store")),
       (100, ("100 lx · koridor, merdiven", "100 lx · corridor, stairs")),
       (150, ("150 lx · depo, arşiv", "150 lx · store, archive")),
       (200, ("200 lx · tuvalet, kaba iş", "200 lx · toilet, rough work")),
       (300, ("300 lx · sınıf, kaba montaj", "300 lx · classroom, rough assembly")),
       (500, ("500 lx · ofis (yazı, ekran), laboratuvar", "500 lx · office (writing, VDU), laboratory")),
       (750, ("750 lx · teknik çizim, ince montaj", "750 lx · technical drawing, fine assembly")),
       (1000, ("1000 lx · hassas montaj, renk denetimi", "1000 lx · precision assembly, colour inspection")),
       (1500, ("1500 lx · çok hassas iş", "1500 lx · very fine work")))


def layout(N, a, b):
    """N'den az olmayan, aralıkları kareye yakın satır × sütun (sütunlar a boyunca)."""
    best = None
    for ny in range(1, N + 1):
        nx = math.ceil(N / ny)
        ratio = (a / nx) / (b / ny)
        bad = abs(math.log(ratio))
        key = (nx * ny + (0 if bad <= math.log(1.5) else 1000), bad)
        if best is None or key < best[0]:
            best = (key, nx, ny)
    return best[1], best[2]


def _light(v):
    a, b, H, hw, hs = v["a"], v["b"], v["H"], v["hw"], v["hs"]
    if min(a, b, H) <= 0:
        raise CalcError("Oda boyutları sıfırdan büyük olmalı", "Room dimensions must be positive")
    hm = H - hw - hs
    if hm <= 0.1:
        raise CalcError("Armatür çalışma düzleminin üstünde olmalı (h_m > 0)",
                        "Luminaire must be above the working plane (h_m > 0)")
    if v["phi"] <= 0 or v["UF"] <= 0 or v["MF"] <= 0:
        raise CalcError("Armatür akısı, yararlanma ve bakım faktörü sıfırdan büyük olmalı",
                        "Luminaire flux, utilisation and maintenance factors must be positive")
    A_ = a * b
    k = A_ / (hm * (a + b))
    Ncalc = v["E"] * A_ / (v["phi"] * v["UF"] * v["MF"])
    N0 = max(1, math.ceil(Ncalc - 1e-9))
    nx, ny = layout(N0, a, b)
    N = nx * ny
    Em = N * v["phi"] * v["UF"] * v["MF"] / A_
    P = N * v["Pw"]
    dx, dy = a / nx, b / ny
    return {"hm": hm, "k": k, "A": A_, "Ncalc": Ncalc, "N": N, "nx": nx, "ny": ny,
            "lay": (f"{ny} sıra × {nx} armatür", f"{ny} rows × {nx} luminaires"), "dx": dx, "dy": dy,
            "Em": Em, "Ptot": P, "pd": P / A_, "pd100": P / A_ / Em * 100, "shr": max(dx, dy) / hm,
            "eff": v["phi"] / v["Pw"] if v["Pw"] > 0 else 0.0}


LIGHT = Calc(
    id="lighting", module="power",
    name=("İç aydınlatma (lümen yöntemi)", "Interior lighting (lumen method)"),
    desc=("Dikdörtgen odada ortalama aydınlık düzeyi için armatür sayısı: N = E·A / (Φ·UF·MF). Oda indeksi "
          "k = a·b / (h_m·(a + b)); yararlanma faktörü UF üreticinin tablosundan (oda indeksi ve yansıtma oranlarına "
          "göre) girilir. Kareye yakın yerleşim (sıra × sütun), elde edilen aydınlık düzeyi, aralık / yükseklik oranı ve "
          "güç yoğunluğu. Hedefler EN 12464-1 örnek değerleridir; kamaşma (UGR) ve renksel geriverim armatüre bağlıdır.",
          "Number of luminaires for the average illuminance of a rectangular room: N = E·A / (Φ·UF·MF). Room index "
          "k = a·b / (h_m·(a + b)); the utilisation factor UF is read from the manufacturer's table (room index and "
          "reflectances). Near-square layout (rows × columns), achieved illuminance, spacing-to-height ratio and power "
          "density. Targets are EN 12464-1 examples; glare (UGR) and colour rendering depend on the luminaire."),
    inputs=[
        In("a", "a", ("oda boyu", "room length"), "m", 10, 0.5, 1000, 2, 0.5),
        In("b", "b", ("oda genişliği", "room width"), "m", 8, 0.5, 1000, 2, 0.5),
        In("H", "H", ("tavan yüksekliği", "ceiling height"), "m", 3, 1.5, 50, 2, 0.1),
        In("hw", "h_ç", ("çalışma düzlemi yüksekliği", "working plane height"), "m", 0.85, 0, 5, 2, 0.05),
        In("hs", "h_s", ("armatür sarkıtma boyu", "luminaire suspension length"), "m", 0, 0, 20, 2, 0.1),
        In("E", "E", ("hedef aydınlık düzeyi", "target illuminance"), "lx", 500, choices=LUX),
        In("phi", "Φ", ("armatür ışık akısı", "luminaire luminous flux"), "lm", 4000, 10, 1e6, 0, 100),
        In("Pw", "P_a", ("armatür gücü", "luminaire power"), "W", 36, 0.1, 1e4, 1, 1),
        In("UF", "UF", ("yararlanma faktörü", "utilisation factor"), "", 0.6, 0.05, 1.2, 2, 0.05),
        In("MF", "MF", ("bakım faktörü", "maintenance factor"), "", 0.8, 0.3, 1, 2, 0.05),
    ],
    outputs=[
        Out("hm", "h_m", ("armatür–çalışma düzlemi yüksekliği", "mounting height above working plane"), "m",
            "H − h_ç − h_s"),
        Out("k", "k", ("oda indeksi", "room index"), "", "a·b / (h_m·(a + b))"),
        Out("A", "A", ("oda alanı", "room area"), "m²", "a·b"),
        Out("Ncalc", "N_h", ("hesaplanan armatür sayısı", "calculated number of luminaires"), "", "E·A / (Φ·UF·MF)"),
        Out("N", "N", ("seçilen armatür sayısı", "selected number of luminaires"), "", "sıra × sütun"),
        Out("lay", "", ("yerleşim", "layout"), ""),
        Out("nx", "n_x", ("sırada armatür (a boyunca)", "luminaires per row (along a)"), ""),
        Out("ny", "n_y", ("sıra sayısı (b boyunca)", "rows (along b)"), ""),
        Out("dx", "x", ("armatür aralığı (a boyunca)", "spacing along a"), "m", "a / n_x"),
        Out("dy", "y", ("sıra aralığı (b boyunca)", "spacing along b"), "m", "b / n_y"),
        Out("Em", "E_m", ("elde edilen ortalama aydınlık", "achieved mean illuminance"), "lx", "N·Φ·UF·MF / A"),
        Out("shr", "SHR", ("aralık / yükseklik oranı", "spacing-to-height ratio"), "", "max(x, y) / h_m"),
        Out("Ptot", "P", ("toplam aydınlatma gücü", "total lighting power"), "W", "N·P_a"),
        Out("pd", "p", ("güç yoğunluğu", "power density"), "W/m²", "P / A"),
        Out("pd100", "p₁₀₀", ("100 lx başına güç yoğunluğu", "power density per 100 lx"), "W/m²", "100·p / E_m"),
        Out("eff", "η_a", ("armatür etkinliği", "luminaire efficacy"), "lm/W", "Φ / P_a"),
    ],
    fn=_light,
    refs=("EN 12464-1:2021 (iç mekân iş yerlerinin aydınlatması, örnek aydınlık düzeyleri)",
          "CIE 097 (bakım faktörü)", "Lümen (yararlanma faktörü) yöntemi, CIBSE / LG kılavuzları"),
)


def _ch_light(v, r):
    n = Notes()
    n.ge(("E_m (lx)", "E_m (lx)"), r["Em"], v["E"])
    if r["Em"] > 1.3 * v["E"]:
        n.add(WARN, "E_m = {} lx, hedefin %30 üstünde: daha düşük akılı armatür seçilebilir",
              "E_m = {} lx is 30 % above target: a lower-flux luminaire may suffice", r["Em"])
    n.le(("Aralık / yükseklik", "Spacing / height"), r["shr"], 1.5, warn=0.9)
    if r["pd100"] > 3:
        n.add(WARN, "Güç yoğunluğu {} W/m² / 100 lx > 3: armatür etkinliği düşük (LED ile ≲ 2 hedeflenir)",
              "Power density {} W/m² per 100 lx > 3: low efficacy (≲ 2 is typical with LED)", r["pd100"])
    else:
        n.add(OK, "Güç yoğunluğu {} W/m² / 100 lx ≤ 3", "Power density {} W/m² per 100 lx ≤ 3", r["pd100"])
    return n


# ================================================================ UPS ve akü
UPS_KVA = (1, 1.5, 2, 3, 6, 10, 15, 20, 30, 40, 60, 80, 100, 120, 160, 200, 250, 300, 400, 500, 600, 800)
BLOCK_AH = (7, 9, 12, 18, 26, 33, 40, 45, 55, 65, 75, 80, 100, 120, 150, 200)


def peukert_C(I, t_h, Hr, k):
    """Peukert: anma (Hr saatlik) kapasite gereksinimi C = Hr·I·(t / Hr)^(1/k)."""
    return Hr * I * (t_h / Hr) ** (1 / k)


def _ups(v):
    P, pf, t, eta = v["P"], v["pf"], v["t"] / 60, v["eta"]
    Udc, Ub, DoD = v["Udc"], v["Ub"], v["DoD"]
    if min(P, pf, t, eta, Udc, Ub, DoD) <= 0 or pf > 1 or eta > 1 or DoD > 1:
        raise CalcError("Güç, süre, verim, gerilim ve deşarj derinliği pozitif (oranlar ≤ 1) olmalı",
                        "Power, time, efficiency, voltage and depth of discharge must be positive (ratios ≤ 1)")
    ns = Udc / Ub
    if abs(ns - round(ns)) > 1e-6:
        raise CalcError("DC bara gerilimi akü blok geriliminin tam katı olmalı",
                        "DC bus voltage must be a whole multiple of the block voltage")
    ns = int(round(ns))
    S = P / pf
    Sstd = std_up(S / 0.8, UPS_KVA) or math.ceil(S / 0.8 / 100) * 100
    Pb = P * 1000 / eta
    I = Pb / Udc
    k = v["kP"]
    if k < 1:
        raise CalcError("Peukert üssü ≥ 1 olmalı", "Peukert exponent must be ≥ 1")
    Hr = v["Hr"]
    lam = 0.01 if t <= 1 else 0.006
    kT = 1 / (1 + lam * (v["T"] - 25)) if v["T"] < 25 else 1.0
    C = peukert_C(I, t, Hr, k) / DoD * kT * v["kA"]
    Cb = v["Cb"]
    npar = max(1, math.ceil(C / Cb - 1e-9))
    Cav = npar * Cb * DoD / (kT * v["kA"])                  # bugün değil, ömür sonunda kullanılabilir
    t_act = Hr * (Cav / (Hr * I)) ** k * 60
    return {"S": S, "Sstd": Sstd, "Pb": Pb / 1000, "Idc": I, "ns": ns, "kT": kT, "C": C, "np": npar,
            "ntot": ns * npar, "E": ns * npar * Ub * Cb / 1000, "tact": t_act}


UPS = Calc(
    id="ups_battery", module="power",
    name=("UPS ve akü seçimi", "UPS and battery sizing"),
    desc=("Kesintisiz güç kaynağının gücü ve akü grubu: UPS gücü %20 büyüme payıyla standart değerden, akü kapasitesi "
          "invertör verimi, DC bara gerilimi, Peukert üssü (kısa deşarjda kullanılabilir kapasitenin düşmesi), deşarj "
          "derinliği, sıcaklık (IEC 60896-21, 25 °C altı) ve yaşlanma payı (IEEE 485, ömür sonu %80 → 1,25) ile. "
          "Seri blok sayısı, paralel dizi sayısı ve seçilen akülerle ömür sonundaki köprüleme süresi. Kesin seçim "
          "için üreticinin sabit güç (W/hücre) tablosu kullanılmalıdır.",
          "UPS rating and battery bank: UPS rating from the standard series with 20 % growth margin; battery capacity "
          "from inverter efficiency, DC bus voltage, Peukert exponent (capacity loss at short discharges), depth of "
          "discharge, temperature (IEC 60896-21, below 25 °C) and ageing factor (IEEE 485, 80 % end of life → 1.25). "
          "Blocks in series, parallel strings and end-of-life autonomy. Final selection should use the manufacturer's "
          "constant-power (W/cell) tables."),
    inputs=[
        In("P", "P", ("yük aktif gücü", "load active power"), "kW", 5, 0.01, 1e5, 2, 0.5),
        In("pf", "cos φ", ("yük güç faktörü", "load power factor"), "", 0.9, 0.3, 1, 2, 0.05),
        In("t", "t", ("köprüleme süresi", "autonomy time"), "dk", 30, 1, 6000, 0, 5),
        In("eta", "η_inv", ("invertör verimi", "inverter efficiency"), "", 0.92, 0.5, 1, 2, 0.01),
        In("Udc", "U_DC", ("DC bara (akü) gerilimi", "DC bus (battery) voltage"), "V", 192, 12, 1000, 0, 12),
        In("Ub", "U_blok", ("akü blok gerilimi", "battery block voltage"), "V", 12,
           choices=((2, "2 V"), (6, "6 V"), (12, "12 V"))),
        In("Cb", "C_blok", ("akü blok kapasitesi", "battery block capacity"), "Ah", 45,
           choices=tuple((x, f"{x} Ah") for x in BLOCK_AH)),
        In("Hr", "", ("kapasite anma süresi", "capacity rating time"), "", 20, choices=((10, "C10"), (20, "C20"))),
        In("kP", "k", ("Peukert üssü", "Peukert exponent"), "", 1.2, 1, 1.6, 2, 0.05),
        In("DoD", "DoD", ("kullanılabilir deşarj derinliği", "usable depth of discharge"), "", 0.8, 0.1, 1, 2, 0.05),
        In("T", "T", ("akü odası en düşük sıcaklığı", "lowest battery room temperature"), "°C", 20, -20, 50, 0, 5),
        In("kA", "k_y", ("yaşlanma payı", "ageing factor"), "", 1.25, 1, 2, 2, 0.05),
    ],
    outputs=[
        Out("S", "S", ("yük görünür gücü", "load apparent power"), "kVA", "P / cos φ"),
        Out("Sstd", "S_UPS", ("önerilen UPS gücü (standart)", "recommended UPS rating (standard)"), "kVA", "≥ S / 0,8"),
        Out("Pb", "P_DC", ("akü çıkış gücü", "battery output power"), "kW", "P / η_inv"),
        Out("Idc", "I_DC", ("akü deşarj akımı", "battery discharge current"), "A", "P_DC / U_DC"),
        Out("ns", "n_s", ("seri blok sayısı", "blocks in series"), "", "U_DC / U_blok"),
        Out("kT", "k_T", ("sıcaklık katsayısı", "temperature factor"), "", "1 / (1 + λ·(T − 25))"),
        Out("C", "C_gerek", ("gerekli anma kapasitesi", "required rated capacity"), "Ah",
            "H_r·I·(t / H_r)^(1/k) / DoD·k_T·k_y"),
        Out("np", "n_p", ("paralel dizi sayısı", "parallel strings"), "", "⌈C_gerek / C_blok⌉"),
        Out("ntot", "n", ("toplam blok sayısı", "total number of blocks"), "", "n_s·n_p"),
        Out("E", "E", ("akü grubu enerjisi (anma)", "battery bank energy (rated)"), "kWh", "n·U_blok·C_blok"),
        Out("tact", "t_ger", ("ömür sonunda köprüleme süresi", "end-of-life autonomy"), "dk", "Peukert, tersinden"),
    ],
    fn=_ups,
    refs=("IEEE Std 485 (akü boyutlandırma, yaşlanma payı 1,25)", "IEC 60896-21 (VRLA aküler, sıcaklık katsayısı)",
          "IEC 62040-3 (UPS başarım)", "Peukert, W. (1897)"),
)


def _ch_ups(v, r):
    n = Notes()
    n.ge(("Köprüleme süresi (dk)", "Autonomy (min)"), r["tact"], v["t"], warn=v["t"] * 1.05)
    if r["Idc"] > 250:
        n.add(WARN, "DC akım {} A > 250 A: DC bara gerilimini yükseltin (kablo ve sigorta büyük)",
              "DC current {} A > 250 A: raise the DC bus voltage (cables and fuses get large)", r["Idc"])
    if r["np"] > 4:
        n.add(WARN, "{} paralel dizi: dizi akımları dengesizleşir, daha büyük blok seçin (≤ 4 önerilir)",
              "{} parallel strings: current sharing degrades, choose larger blocks (≤ 4 recommended)", r["np"])
    if v["DoD"] > 0.9 and v["Ub"] != 2:
        n.add(WARN, "DoD {} > 0,9: kurşun asit akülerde ömür kısalır", "DoD {} > 0.9 shortens lead-acid life", v["DoD"])
    return n


# ================================================================ katalog
CALCS = [CABLE, PF, SC, THREE, EARTH, LIGHT, UPS]

CHECKS = {"cable": _ch_cable, "pf_correction": _ch_pf, "short_circuit": _ch_sc, "three_phase": _ch_three,
          "earthing": _ch_earth, "lighting": _ch_light, "ups_battery": _ch_ups}

GROUPS = {
    "cable": {"in": [(("Sistem ve yük", "System and load"), None), (("Kablo", "Cable"), "mat"),
                     (("Döşeme", "Installation"), "meth"), (("Güzergâh ve sınır", "Route and limit"), "L")],
              "out": [(("Yük ve koruma", "Load and protection"), "Ib"), (("Kesit seçimi", "Size selection"), "kT"),
                      (("Gerilim düşümü ve kayıp", "Voltage drop and loss"), "du")]},
    "pf_correction": {"out": [(("Güçler", "Powers"), "Q1"), (("Akım ve kayıp", "Current and loss"), "I1"),
                              (("Kondansatör", "Capacitor"), "C")]},
    "short_circuit": {"in": [(("Şebeke ve trafo", "Network and transformer"), None), (("Kablo", "Cable"), "L"),
                             (("Koruma", "Protection"), "Inb")],
                      "out": [(("Empedanslar", "Impedances"), "In2"), (("Üç faz kısa devre", "Three-phase fault"), "Ik3b"),
                              (("Faz–toprak ve koruma", "Line–earth and protection"), "Ik1e")]},
    "three_phase": {"out": [(("Akımlar", "Currents"), "U0"), (("Güçler", "Powers"), "P"),
                            (("Denge", "Balance"), "unb")]},
    "earthing": {"in": [(("Zemin ve elektrot", "Soil and electrode"), None), (("Elektrot grubu", "Electrode group"), "n"),
                        (("Koruma (TT)", "Protection (TT)"), "IdN")]},
    "lighting": {"in": [(("Oda", "Room"), None), (("Armatür", "Luminaire"), "phi")],
                 "out": [(("Oda", "Room"), "hm"), (("Armatürler", "Luminaires"), "Ncalc"),
                         (("Sonuç", "Result"), "Em")]},
    "ups_battery": {"in": [(("Yük", "Load"), None), (("Akü", "Battery"), "Udc"), (("Paylar", "Margins"), "DoD")],
                    "out": [(("UPS", "UPS"), "S"), (("Akü grubu", "Battery bank"), "ns")]},
}

# ================================================================ doğrulama örnekleri
CASES = [
    Case("cable", ("Varsayılan: 30 kW, 400 V, 50 m, C yöntemi, PVC", "Default: 30 kW, 400 V, 50 m, method C, PVC"),
         {}, {"Ib": 50.94, "In": 63, "S": 16, "Iz": 76, "dup": 1.365, "du": 5.46},
         source="Elle hesap: I_b = 30000/(√3·400·0,85); IEC 60364-5-52 B.52.4 C sütunu 16 mm² → 76 A; "
                "ΔU = 50,94·(0,0225·50/16·0,85 + 0,08e-3·50·0,527) / 230,9"),
    Case("cable", ("Schneider örneği: 35 mm² Cu, 50 m, 100 A, cos φ 0,8", "Schneider example: 35 mm² Cu, 50 m, 100 A, pf 0.8"),
         {"mode": 1, "Ib": 100, "cos": 0.8, "sec": 35}, {"du": 5.0, "dup": 1.25}, tol=0.03,
         source="Schneider Electric Installation Guide, bölüm G §5.2 örnek: tablo 1 V/A/km → 5 V (%1,25); tablo "
                "değeri yuvarlatılmış olduğundan %3 tolerans"),
    Case("cable", ("Tablo değerleri: B1, 25 mm², 40 °C, 3 devre", "Table values: B1, 25 mm², 40 °C, 3 circuits"),
         {"meth": 1, "sec": 25, "Ta": 40, "ng": 3}, {"kT": 0.87, "kG": 0.70, "Iz": 89 * 0.87 * 0.70}, tol=0.006,
         source="IEC 60364-5-52 Tablo B.52.4 (B1, 25 mm²: 89 A), B.52.14 (PVC 40 °C: 0,87), B.52.17 (3 devre: 0,70)"),
    Case("pf_correction", ("kW başına kVAr tablosu: 0,75 → 0,98", "kvar per kW table: 0.75 → 0.98"),
         {"c2": 0.98}, {"Qc": 67.9}, tol=0.002,
         source="Schneider Electric Installation Guide, bölüm L, Şekil L15: 0,75 → 0,98 için 0,679 kVAr/kW"),
    Case("pf_correction", ("kW başına kVAr tablosu: 200 kW, 0,80 → 0,95", "kvar per kW table: 200 kW, 0.80 → 0.95"),
         {"P": 200, "c1": 0.8, "c2": 0.95}, {"Qc": 84.2}, tol=0.003,
         source="Schneider Electric Installation Guide, bölüm L, Şekil L15: 0,80 → 0,95 için 0,421 kVAr/kW"),
    Case("pf_correction", ("50 kVAr üçgen bağlı, 400 V 50 Hz", "50 kvar delta, 400 V 50 Hz"),
         {"P": 100, "c1": 0.8, "c2": 0.970143}, {"Qc": 50.0, "C": 331.6, "Ic": 72.17}, tol=0.002,
         source="Elle hesap: tan φ₂ = 0,25 → Q_c = 100·(0,75 − 0,25) = 50 kVAr; C = 50000 / (3·2π·50·400²) = 331,6 µF; "
                "I_c = 50000 / (√3·400) = 72,17 A"),
    Case("short_circuit", ("Varsayılan: 500 MVA, 630 kVA %6, 95 mm² 50 m", "Default: 500 MVA, 630 kVA 6 %, 95 mm² 50 m"),
         {}, {"Ik3b": 16.15, "ipb": 36.6, "Ik1min": 5.84, "In2": 909.3}, tol=0.01,
         source="Elle hesap (IEC 60909-0 adımları): Z_Q = 1,1·400²/500e6, K_T = 0,95·1,1/(1 + 0,6·0,0591) = 1,009, "
                "Z_k = 2,679 + j15,50 mΩ → I_k3 = 440/(√3·15,73 mΩ); κ = 1,02 + 0,98·e^(−3·0,173)"),
    Case("short_circuit", ("Sonsuz şebeke, 1000 kVA %6, c = 1,05", "Infinite network, 1000 kVA 6 %, c = 1.05"),
         {"Sk": 1e5, "Sn": 1000, "uk": 6, "Pk": 10500, "c": 1.05}, {"Ik3b": 26.2, "KT": 0.9634}, tol=0.005,
         source="Elle hesap (IEC 60909-0): Z_T = 0,06·400²/1e6 = 9,6 mΩ, R_T = 1,68 mΩ, x_T = 0,0591, "
                "K_T = 0,95·1,05/(1 + 0,6·0,0591) = 0,9634; I_k3 = 1,05·400/(√3·0,9634·9,6 mΩ) = 26,2 kA"),
    Case("three_phase", ("Dengeli yıldız: 3 × 10 kW, cos φ 0,8", "Balanced star: 3 × 10 kW, pf 0.8"),
         {"Pa": 10, "Pb": 10, "Pc": 10, "ca": 0.8, "cb": 0.8, "cc": 0.8}, {"Ia": 54.13, "IN": 0.0, "S": 37.5, "Q": 22.5},
         source="Elle hesap: I = 10000 / (230,94·0,8) = 54,13 A; S = 30/0,8 = 37,5 kVA; Q = 30·0,75 = 22,5 kVAr"),
    Case("three_phase", ("Dengesiz omik yıldız: 10 / 5 / 0 kW", "Unbalanced resistive star: 10 / 5 / 0 kW"),
         {"Pa": 10, "Pb": 5, "Pc": 0, "ca": 1, "cb": 1, "cc": 1}, {"Ia": 43.30, "Ib": 21.65, "IN": 37.50},
         source="Elle hesap: I_N = √(43,30² + 21,65² − 43,30·21,65) = 37,50 A (120° arayla iki fazör)"),
    Case("three_phase", ("Dengeli üçgen: 3 × 10 kW omik, 400 V", "Balanced delta: 3 × 10 kW resistive, 400 V"),
         {"conn": 1, "Pa": 10, "Pb": 10, "Pc": 10, "ca": 1, "cb": 1, "cc": 1}, {"I1p": 25.0, "Ia": 43.30},
         source="Elle hesap: I_faz = 10000/400 = 25 A, I_hat = √3·25 = 43,30 A"),
    Case("earthing", ("Çubuk 3 m × 20 mm, ρ = 100 Ω·m", "Rod 3 m × 20 mm, ρ = 100 Ω·m"),
         {"n": 1}, {"R1": 32.31, "Rn": 32.31},
         source="Elle hesap, Dwight: 100/(2π·3)·(ln(8·3/0,02) − 1) = 5,305·6,090 = 32,31 Ω"),
    Case("earthing", ("IEEE 142: 5/8 in × 10 ft çubuk, 100 Ω·m", "IEEE 142: 5/8 in × 10 ft rod, 100 Ω·m"),
         {"n": 1, "L": 3.048, "d": 15.875}, {"R1": 33.1}, tol=0.01,
         source="IEEE Std 142 Tablo 4-5 Dwight formülü, elle: 100/(2π·3,048)·(ln(4·3,048/0,0079375) − 1) = 33,1 Ω"),
    Case("earthing", ("4 çubuk bir sırada, s = 6 m", "4 rods in line, s = 6 m"), {},
         {"Rn": 9.503, "RAmax": 166.7}, tol=0.005,
         source="BS 7430 Tablo 4 (n = 4: λ = 2,15), elle: α = 100/(2π·32,31·6) = 0,0821; "
                "R = 32,31·(1 + 2,15·0,0821)/4 = 9,50 Ω; 50 V / 0,3 A = 166,7 Ω"),
    Case("lighting", ("Ofis 10 × 8 m, 500 lx, 4000 lm", "Office 10 × 8 m, 500 lx, 4000 lm"),
         {}, {"k": 2.067, "Ncalc": 20.83, "N": 24, "Em": 576},
         source="Elle hesap: k = 80/(2,15·18); N = 500·80/(4000·0,6·0,8) = 20,83; 6 × 4 yerleşim; "
                "E = 24·1920/80 = 576 lx"),
    Case("ups_battery", ("5 kW, 30 dk, 192 V, 45 Ah", "5 kW, 30 min, 192 V, 45 Ah"),
         {}, {"Idc": 28.31, "ns": 16, "C": 43.0, "np": 1, "Sstd": 10}, tol=0.01,
         source="Elle hesap: I = 5000/0,92/192 = 28,31 A; Peukert 20·28,31·(0,5/20)^(1/1,2) = 26,17 Ah; "
                "÷0,8 × 1/(1 − 0,05) × 1,25 = 43,0 Ah; S = 5,56 kVA / 0,8 = 6,94 → 10 kVA"),
]
