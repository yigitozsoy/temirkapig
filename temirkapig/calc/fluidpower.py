"""Hidrolik ve pnömatik (module="fluidpower"): hidrolik silindir (ISO 3320 çapları, kuvvet / hız / debi / güç,
Euler–Tetmajer mil burkulması), pnömatik silindir (ISO 15552 / ISO 6432, kuvvet, hava tüketimi, kompresör), hidrolik
boru / hortum seçimi (önerilen hızlar, EN 10305-4 borular, EN 853 2SN hortumlar, DIN 2413 et kalınlığı, basınç kaybı),
hidrolik akümülatör (gaz yasası, izotermal / adyabatik)."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

P_ATM = 1.013          # bar (mutlak) — normal hava (DIN 1343 / ISO 6358 ANR yaklaşık)


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


def _first(table, x):
    """Tablodan x'e eşit ya da büyük ilk değer (yoksa en büyük)."""
    return next((t for t in table if t >= x - 1e-9), table[-1])


# ================================================================ hidrolik silindir
BORES = [8, 10, 12, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320, 400, 500]          # ISO 3320
RODS = [4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110, 125,
        140, 160, 180, 200, 220, 250, 280, 320, 360]                                                     # ISO 3320
MOUNT = ((2, ("Euler 1 · bir uç ankastre, diğeri serbest (L_k = 2L)", "Euler 1 · fixed – free (L_k = 2L)")),
         (1, ("Euler 2 · iki uç mafsallı (L_k = L)", "Euler 2 · pinned – pinned (L_k = L)")),
         (0.7, ("Euler 3 · ankastre – mafsallı kılavuzlu (L_k = 0,7L)", "Euler 3 · fixed – pinned guided (L_k = 0.7L)")),
         (0.5, ("Euler 4 · iki uç ankastre kılavuzlu (L_k = 0,5L)", "Euler 4 · fixed – fixed guided (L_k = 0.5L)")))
E_STEEL = 210000.0     # MPa


def rod_buckling(d, Lk, Rp):
    """Bosch Rexroth / DIN: λ = 4·L_k/d; λ > λ_g Euler, değilse Tetmajer (335 − 0,62·λ). Kritik kuvvet N."""
    lam = 4 * Lk / d
    lamg = math.pi * math.sqrt(E_STEEL / (0.8 * Rp))
    if lam > lamg:
        Fk = math.pi ** 2 * E_STEEL * math.pi * d ** 4 / 64 / Lk ** 2
    else:
        Fk = math.pi * d ** 2 / 4 * max(0.0, 335 - 0.62 * lam)
    return lam, lamg, Fk


def _hyd_cyl(v):
    D, d, p = v["D"], v["d"], v["p"]
    F, vel, s, Lc = v["F"] * 1e3, v["v"], v["s"], v["Lc"]
    eta, etat = v["etahm"], v["etat"]
    _req(0 < d < D, "Mil çapı piston çapından küçük olmalı", "Rod diameter must be below bore")
    _req(p > 0 and 0 < eta <= 1 and 0 < etat <= 1, "Basınç ve verimler pozitif olmalı (verim ≤ 1)",
         "Pressure and efficiencies must be positive (efficiency ≤ 1)")
    _req(vel > 0 and s > 0 and Lc > 0, "Hız, strok ve kapalı boy pozitif olmalı", "Speed, stroke and closed length must be positive")
    pm = p / 10                                                   # MPa = N/mm²
    A1 = math.pi * D * D / 4
    A2 = math.pi * (D * D - d * d) / 4
    Dreq = math.sqrt(4 * F / (math.pi * pm * eta))
    F1, F2 = pm * A1 * eta, pm * A2 * eta
    Q = A1 * vel * 60 / 1e6                                       # mm²·mm/s → L/min
    Lk = v["K"] * (Lc + s)
    lam, lamg, Fk = rod_buckling(d, Lk, v["Rp"])
    return {"Dreq": Dreq, "Dstd": _first(BORES, Dreq), "A1": A1 / 100, "A2": A2 / 100, "phi": A1 / A2,
            "F1": F1 / 1e3, "F2": F2 / 1e3, "preq": F / (A1 * eta) * 10, "Q": Q, "Qret": Q * A1 / A2,
            "v2": vel * A1 / A2, "t1": s / vel, "t2": s / (vel * A1 / A2), "Ph": p * Q / 600, "Pm": p * Q / (600 * etat),
            "Lk": Lk, "lam": lam, "lamg": lamg, "Fk": Fk / 1e3, "Sk": Fk / F1}


HYD_CYL = Calc(
    id="hyd_cylinder", module="fluidpower",
    name=("Hidrolik silindir", "Hydraulic cylinder"),
    desc=("Çift etkili silindir: gereken kuvvetten piston çapı ve ISO 3320 standart çap önerisi, seçilen çaplarla itme / "
          "çekme kuvveti (hidromekanik verimle), alan oranı, istenen hız için pompa debisi, geri dönüş debisi, dönüş hızı "
          "ve strok süreleri, emniyet valfi basıncında hidrolik güç ve motor gücü. Mil burkulması Bosch Rexroth yöntemiyle "
          "(λ = 4·L_k/d; Euler ya da Tetmajer), burkulma boyu tam açık bağlantı boyundan; önerilen emniyet ≥ 3,5.",
          "Double-acting cylinder: bore from the required force and the ISO 3320 standard bore, push / pull force of the "
          "chosen sizes (with hydro-mechanical efficiency), area ratio, pump flow for the required speed, return flow, "
          "retract speed and stroke times, hydraulic and motor power at relief pressure. Rod buckling per Bosch Rexroth "
          "(λ = 4·L_k/d; Euler or Tetmajer) on the fully extended mounting length; recommended safety ≥ 3.5."),
    inputs=[
        In("F", "F", ("gereken itme kuvveti", "required push force"), "kN", 50, 0.01, 1e5, 2, 5),
        In("v", "v", ("istenen çıkış hızı", "required extend speed"), "mm/s", 100, 0.1, 5000, 1, 10),
        In("p", "p", ("sistem basıncı (emniyet valfi)", "system pressure (relief)"), "bar", 160, 1, 700, 0, 10),
        In("D", "D", ("piston çapı (ISO 3320)", "bore (ISO 3320)"), "mm", 80, 8, 500, 0, 1,
           tuple((b, f"Ø{b}") for b in BORES)),
        In("d", "d", ("mil çapı (ISO 3320)", "rod diameter (ISO 3320)"), "mm", 56, 4, 360, 0, 1,
           tuple((r, f"Ø{r}") for r in RODS)),
        In("s", "s", ("strok", "stroke"), "mm", 500, 1, 2e4, 0, 10),
        In("Lc", "L_kapalı", ("kapalı bağlantı boyu", "retracted mounting length"), "mm", 750, 10, 3e4, 0, 10),
        In("K", "", ("bağlantı (burkulma durumu)", "mounting (buckling case)"), "", 1, 0.5, 2, 1, 0.1, MOUNT),
        In("Rp", "R_p0,2", ("mil akma dayanımı", "rod yield strength"), "MPa", 520, 150, 1500, 0, 10),
        In("etahm", "η_hm", ("silindir hidromekanik verimi", "cylinder hydro-mechanical efficiency"), "", 0.95, 0.5, 1, 2, 0.01),
        In("etat", "η_t", ("pompa toplam verimi", "pump overall efficiency"), "", 0.85, 0.3, 1, 2, 0.01),
    ],
    outputs=[
        Out("Dreq", "D_ger", ("gereken piston çapı", "required bore"), "mm", "√(4·F / (π·p·η_hm))"),
        Out("Dstd", "D_std", ("önerilen standart çap", "suggested standard bore"), "mm", "ISO 3320 ≥ D_ger"),
        Out("A1", "A₁", ("piston alanı", "piston area"), "cm²", "π·D² / 4"),
        Out("A2", "A₂", ("halka alanı", "annulus area"), "cm²", "π·(D² − d²) / 4"),
        Out("phi", "φ", ("alan oranı", "area ratio"), "", "A₁ / A₂"),
        Out("F1", "F₁", ("itme kuvveti", "push force"), "kN", "p·A₁·η_hm"),
        Out("F2", "F₂", ("çekme kuvveti", "pull force"), "kN", "p·A₂·η_hm"),
        Out("preq", "p_ger", ("F için gereken basınç", "pressure needed for F"), "bar", "F / (A₁·η_hm)"),
        Out("Q", "Q", ("gereken pompa debisi", "required pump flow"), "L/min", "A₁·v"),
        Out("Qret", "Q_dön", ("geri çekmede dönüş debisi", "return flow when retracting"), "L/min", "Q·φ"),
        Out("v2", "v₂", ("geri çekme hızı", "retract speed"), "mm/s", "Q / A₂"),
        Out("t1", "t₁", ("çıkış süresi", "extend time"), "s", "s / v"),
        Out("t2", "t₂", ("geri çekme süresi", "retract time"), "s", "s / v₂"),
        Out("Ph", "P_h", ("hidrolik güç", "hydraulic power"), "kW", "p·Q / 600"),
        Out("Pm", "P_m", ("motor gücü", "motor power"), "kW", "p·Q / (600·η_t)"),
        Out("Lk", "L_k", ("burkulma boyu", "buckling length"), "mm", "K·(L_kapalı + s)"),
        Out("lam", "λ", ("narinlik", "slenderness"), "", "4·L_k / d"),
        Out("lamg", "λ_g", ("sınır narinlik", "limit slenderness"), "", "π·√(E / (0,8·R_p0,2))"),
        Out("Fk", "F_k", ("kritik burkulma kuvveti", "critical buckling force"), "kN",
            "λ > λ_g: π²·E·I / L_k², değilse π·d²/4·(335 − 0,62·λ)"),
        Out("Sk", "S_k", ("burkulma emniyeti", "buckling safety"), "", "F_k / F₁"),
    ],
    fn=_hyd_cyl,
    refs=("ISO 3320 silindir ve mil çapları", "ISO 6020-2 / ISO 6022 (160 / 250 bar silindir serileri)",
          "Bosch Rexroth, Hidrolik silindir kataloğu: burkulma hesabı (Euler / Tetmajer, ν = 3,5)",
          "Will, Gebhardt: Hydraulik — Grundlagen, Komponenten, Systeme"),
)


# ================================================================ pnömatik silindir
PNEU = [(8, 4), (10, 4), (12, 6), (16, 6), (20, 8), (25, 10),                                   # ISO 6432
        (32, 12), (40, 16), (50, 20), (63, 20), (80, 25), (100, 25), (125, 32), (160, 40), (200, 40),
        (250, 50), (320, 63)]                                                                      # ISO 15552


def pneu_rod(D):
    return min(PNEU, key=lambda x: abs(x[0] - D))[1]


def _pneu(v):
    D, p, F, s, n = v["D"], v["p"], v["F"], v["s"], v["n"]
    vel, m, eta = v["v"], v["m"], v["eta"]
    _req(p > 0 and s > 0 and vel > 0 and 0 < eta <= 1, "Basınç, strok, hız ve verim pozitif olmalı (verim ≤ 1)",
         "Pressure, stroke, speed and efficiency must be positive (efficiency ≤ 1)")
    d = pneu_rod(D)
    A1, A2 = math.pi * D * D / 4, math.pi * (D * D - d * d) / 4
    pm = p / 10
    F1, F2 = pm * A1, pm * A2
    ratio = (p + P_ATM) / P_ATM                                    # sıkıştırma oranı (serbest havaya)
    Vh = 2 * math.pi * v["dh"] ** 2 / 4 * v["Lh"] * 1000           # iki hortum, mm³
    Vc = (A1 * s + A2 * s + Vh) * ratio / 1e6                      # Nl / çift strok
    Q = Vc * n
    lr_rec = 0.7 if vel <= 0.5 else 0.5
    Dsug = next((b for b, _ in PNEU if F / (pm * math.pi * b * b / 4) <= lr_rec), PNEU[-1][0])
    Qc = Q * (1 + v["leak"] / 100)
    return {"d": d, "A1": A1 / 100, "A2": A2 / 100, "F1th": F1, "F2th": F2, "F1": F1 * eta, "F2": F2 * eta,
            "LR": 100 * F / F1, "LRrec": 100 * lr_rec, "Dsug": Dsug, "Vc": Vc, "Q": Q, "Qc": Qc,
            "Pc": Qc / 1000 * 6.5, "Qv": A1 * vel * 1000 * 60 * ratio / 1e6, "E": 0.5 * m * vel * vel,
            "tc": s / 1000 / vel, "tcyc": 60 / n if n > 0 else 0.0}


PNEU_CYL = Calc(
    id="pneu_cylinder", module="fluidpower",
    name=("Pnömatik silindir", "Pneumatic cylinder"),
    desc=("ISO 15552 / ISO 6432 çift etkili silindir: teorik ve sürtünmeli itme / çekme kuvveti, yük oranı ve standart "
          "çap önerisi (yavaşta ≤ %70, v > 0,5 m/s'de ≤ %50), çift strok başına ve dakikada serbest hava tüketimi "
          "(hortum ölü hacmi dahil, Nl), kaçak payıyla kompresör debisi ve yaklaşık gücü, strok sırasında valften geçen "
          "debi, hareketli kütlenin kinetik enerjisi (yastıklama denetimi için).",
          "ISO 15552 / ISO 6432 double-acting cylinder: theoretical and effective push / pull force, load ratio and "
          "suggested bore (≤ 70 % slow, ≤ 50 % above 0.5 m/s), free air consumption per double stroke and per minute "
          "(with tubing dead volume, Nl), compressor flow with leakage allowance and approximate power, valve flow during "
          "the stroke, kinetic energy of the moving mass (for cushioning)."),
    inputs=[
        In("D", "D", ("piston çapı", "bore"), "mm", 50, 8, 320, 0, 1, tuple((b, f"Ø{b} / mil Ø{r}") for b, r in PNEU)),
        In("p", "p", ("çalışma basıncı (gösterge)", "working pressure (gauge)"), "bar", 6, 0.5, 16, 1, 0.5),
        In("F", "F", ("yük kuvveti", "load force"), "N", 600, 0, 1e6, 0, 10),
        In("eta", "η", ("sürtünme verimi", "friction efficiency"), "", 0.9, 0.5, 1, 2, 0.01),
        In("s", "s", ("strok", "stroke"), "mm", 200, 1, 5000, 0, 10),
        In("n", "n", ("çevrim sayısı", "cycle rate"), "1/min", 10, 0, 600, 1, 1),
        In("v", "v", ("piston hızı", "piston speed"), "m/s", 0.5, 0.005, 5, 2, 0.05),
        In("m", "m", ("hareketli kütle", "moving mass"), "kg", 5, 0, 1e4, 1, 1),
        In("Lh", "L_h", ("hortum boyu (bir hat)", "tubing length (one line)"), "m", 1.5, 0, 50, 1, 0.5),
        In("dh", "d_h", ("hortum iç çapı", "tubing inner diameter"), "mm", 6, 1, 50, 1, 0.5),
        In("leak", "", ("kaçak ve yedek payı", "leakage and reserve allowance"), "%", 25, 0, 200, 0, 5),
    ],
    outputs=[
        Out("d", "d", ("mil çapı", "rod diameter"), "mm", "ISO 15552 / ISO 6432"),
        Out("A1", "A₁", ("piston alanı", "piston area"), "cm²", "π·D² / 4"),
        Out("A2", "A₂", ("halka alanı", "annulus area"), "cm²", "π·(D² − d²) / 4"),
        Out("F1th", "F₁,th", ("teorik itme kuvveti", "theoretical push force"), "N", "p·A₁"),
        Out("F2th", "F₂,th", ("teorik çekme kuvveti", "theoretical pull force"), "N", "p·A₂"),
        Out("F1", "F₁", ("etkin itme kuvveti", "effective push force"), "N", "η·p·A₁"),
        Out("F2", "F₂", ("etkin çekme kuvveti", "effective pull force"), "N", "η·p·A₂"),
        Out("LR", "", ("yük oranı", "load ratio"), "%", "F / F₁,th"),
        Out("LRrec", "", ("önerilen en büyük yük oranı", "recommended max. load ratio"), "%", "v ≤ 0,5 m/s: 70, değilse 50"),
        Out("Dsug", "D_ön", ("önerilen çap", "suggested bore"), "mm", "F / F_th ≤ önerilen oran"),
        Out("Vc", "V_ç", ("çift strok başına hava", "air per double stroke"), "Nl",
            "(A₁·s + A₂·s + 2·V_hortum)·(p + p_atm) / p_atm"),
        Out("Q", "Q", ("hava tüketimi", "air consumption"), "Nl/min", "V_ç·n"),
        Out("Qc", "Q_k", ("kompresör debisi", "compressor flow"), "Nl/min", "Q·(1 + kaçak payı)"),
        Out("Pc", "P_k", ("yaklaşık kompresör gücü", "approx. compressor power"), "kW", "≈ 6,5 kW/(m³/min), 7 bar"),
        Out("Qv", "Q_v", ("strokta valf debisi", "valve flow during stroke"), "Nl/min", "A₁·v·(p + p_atm) / p_atm"),
        Out("E", "E", ("kinetik enerji", "kinetic energy"), "J", "m·v² / 2"),
        Out("tc", "t_s", ("strok süresi", "stroke time"), "s", "s / v"),
        Out("tcyc", "t_ç", ("çevrim süresi", "cycle time"), "s", "60 / n"),
    ],
    fn=_pneu,
    refs=("ISO 15552 / ISO 6432 pnömatik silindir ölçüleri", "Festo, Pnömatik silindir boyutlandırma (yük oranı, hava tüketimi)",
          "ISO 8778 / DIN 1343 normal hava (ANR)", "Parker Pneumatic, Hava tüketimi hesap notu"),
)


# ================================================================ hidrolik boru / hortum
LINE = ((1, ("emme hattı (0,5–1,5 m/s)", "suction line (0.5–1.5 m/s)")),
        (2, ("dönüş hattı (2–4 m/s)", "return line (2–4 m/s)")),
        (3, ("basınç hattı (3–6 m/s)", "pressure line (3–6 m/s)")))
V_RANGE = {1: (0.5, 1.5), 2: (2.0, 4.0), 3: (3.0, 6.0)}


def v_recommended(kind, p):
    """Önerilen tasarım hızı (m/s). Basınç hattında basınçla artar (Rexroth / Parker tabloları)."""
    if kind == 1:
        return 1.0
    if kind == 2:
        return 3.0
    return 4.0 if p <= 50 else 4.5 if p <= 100 else 5.0 if p <= 200 else 5.5 if p <= 300 else 6.0


# EN 10305-4 hassas çelik borular: dış çap -> et kalınlıkları (yaygın hidrolik ölçüler, seçki)
TUBES = {6: (1.0, 1.5), 8: (1.0, 1.5, 2.0), 10: (1.0, 1.5, 2.0), 12: (1.0, 1.5, 2.0), 15: (1.5, 2.0),
         16: (1.5, 2.0, 2.5, 3.0), 18: (1.5, 2.0), 20: (2.0, 2.5, 3.0), 22: (1.5, 2.0, 2.5, 3.0),
         25: (2.0, 2.5, 3.0, 4.0), 28: (2.0, 2.5, 3.0), 30: (2.5, 3.0, 4.0, 5.0), 35: (2.0, 2.5, 3.0, 4.0),
         38: (3.0, 4.0, 5.0, 6.0), 42: (2.0, 3.0, 4.0), 50: (4.0, 5.0, 6.0), 65: (5.0, 6.0, 8.0), 80: (6.0, 8.0, 10.0)}
# EN 853 2SN hortum: (DN, SAE boyu, iç çap mm, en büyük çalışma basıncı bar)
HOSES = [(6, "-4", 6.4, 400), (8, "-5", 7.9, 350), (10, "-6", 9.5, 330), (12, "-8", 12.7, 275), (16, "-10", 15.9, 250),
         (19, "-12", 19.0, 215), (25, "-16", 25.4, 165), (31, "-20", 31.8, 125), (38, "-24", 38.1, 90), (51, "-32", 50.8, 80)]
TUBE_MAT = ((235, ("E235+N (R_e = 235 MPa)", "E235+N (R_e = 235 MPa)")), (355, ("E355+N (R_e = 355 MPa)", "E355+N (R_e = 355 MPa)")))
S_DIN2413 = 1.5        # statik, DIN 2413 bölge I
TOL = 0.9              # EN 10305-4 et kalınlığı toleransı −%10


def tube_pmax(OD, s, Re):
    """DIN 2413 (statik, basitleştirilmiş): p = 20·σ_em·s' / (d_a − s'), s' = 0,9·s (bar)."""
    se = TOL * s
    return 20 * Re / S_DIN2413 * se / (OD - se)


def tube_sreq(OD, p, Re):
    """Gereken et kalınlığı (tolerans dahil): s_v = p·d_a / (20·σ_em + p) / 0,9."""
    return p * OD / (20 * Re / S_DIN2413 + p) / TOL


def _line(v):
    kind = int(round(v["kind"]))
    Q, p, L, nu, rho = v["Q"], v["p"], v["L"], v["nu"], v["rho"]
    _req(Q > 0 and nu > 0 and rho > 0 and L >= 0, "Debi, viskozite ve yoğunluk pozitif olmalı",
         "Flow, viscosity and density must be positive")
    hose = round(v["hose"]) == 2
    auto = round(v["sel"]) == 1
    Re_t = v["mat"]
    vr = v_recommended(kind, p)
    q = Q / 60000                                                    # m³/s
    dreq = math.sqrt(4 * q / (math.pi * vr)) * 1000                  # mm
    if hose:
        if auto:
            h = next((h for h in HOSES if h[2] >= dreq - 1e-9 and h[3] >= p), None)
            _req(h is not None, "Tabloda uygun hortum yok (EN 853 2SN ≤ DN 51): paralel hat ya da boru kullanın",
                 "No suitable hose in the table (EN 853 2SN ≤ DN 51): use parallel lines or tube")
        else:
            h = min(HOSES, key=lambda x: abs(x[0] - v["dn"]))
        di, pperm = h[2], float(h[3])
        name = (f"DN {h[0]} ({h[1]}) 2SN hortum", f"DN {h[0]} ({h[1]}) 2SN hose")
        sreq = ("hortum: anma basıncı geçerli", "hose: rated pressure applies")
        s = 0.0
    else:
        if auto:
            pick = None
            for OD in sorted(TUBES):
                wall = next((w for w in TUBES[OD] if tube_pmax(OD, w, Re_t) >= p), None)
                if wall is not None and OD - 2 * wall >= dreq - 1e-9:
                    pick = (OD, wall)
                    break
            _req(pick is not None, "Tabloda uygun boru yok (EN 10305-4 ≤ 80 mm): paralel hat kullanın",
                 "No suitable tube in the table (EN 10305-4 ≤ 80 mm): use parallel lines")
            OD, s = pick
        else:
            OD, s = v["OD"], v["s"]
            _req(0 < 2 * s < OD, "Et kalınlığı dış çapın yarısından küçük olmalı", "Wall must be below half the outer diameter")
        di = OD - 2 * s
        pperm = tube_pmax(OD, s, Re_t)
        name = (f"{OD:g} × {s:g} boru (EN 10305-4)".replace(".", ","), f"{OD:g} × {s:g} tube (EN 10305-4)")
        sreq = tube_sreq(OD, p, Re_t)
    A = math.pi * (di / 1000) ** 2 / 4
    vel = q / A
    Re = vel * di / 1000 / (nu * 1e-6)
    lam = 75 / Re if Re < 2300 else 0.3164 / Re ** 0.25
    dyn = rho * vel * vel / 2
    dpf = lam * L / (di / 1000) * dyn
    dpk = v["K"] * dyn
    dp = (dpf + dpk) / 1e5
    return {"vr": vr, "dreq": dreq, "name": name, "di": di, "v": vel, "Re": Re, "lam": lam,
            "dpf": dpf / 1e5, "dpk": dpk / 1e5, "dp": dp, "Pl": dp * 1e5 * q, "sreq": sreq, "pperm": pperm,
            "Sp": pperm / p if p > 0 else 99.0, "s": s, "OD": di + 2 * s}


HYD_LINE = Calc(
    id="hyd_line", module="fluidpower",
    name=("Hidrolik boru ve hortum", "Hydraulic tube and hose"),
    desc=("Hat türüne göre önerilen akış hızından gereken iç çap; EN 10305-4 hassas çelik borular (DIN 2413 statik, "
          "S = 1,5, et toleransı −%10) ya da EN 853 2SN hortumlar arasından basınca uyan en küçük ölçü. Seçilen hatta "
          "hız, Reynolds sayısı, sürtünme (laminer 75/Re, türbülanslı Blasius), yerel kayıplar, toplam basınç kaybı ve "
          "ısıya dönüşen güç.",
          "Required bore from the recommended velocity of the line type; the smallest EN 10305-4 precision steel tube "
          "(DIN 2413 static, S = 1.5, wall tolerance −10 %) or EN 853 2SN hose that holds the pressure. Velocity, "
          "Reynolds number, friction (laminar 75/Re, turbulent Blasius), fitting losses, total pressure drop and heat "
          "power of the chosen line."),
    inputs=[
        In("kind", "", ("hat türü", "line type"), "", 3, 1, 3, 0, 1, LINE),
        In("Q", "Q", ("debi", "flow"), "L/min", 60, 0.1, 1e4, 1, 5),
        In("p", "p", ("en yüksek basınç", "maximum pressure"), "bar", 200, 0, 700, 0, 10),
        In("hose", "", ("hat", "line"), "", 1, 1, 2, 0, 1,
           ((1, ("çelik boru (EN 10305-4)", "steel tube (EN 10305-4)")), (2, ("hortum (EN 853 2SN)", "hose (EN 853 2SN)")))),
        In("sel", "", ("ölçü seçimi", "size selection"), "", 1, 1, 2, 0, 1,
           ((1, ("otomatik (en küçük uygun)", "automatic (smallest suitable)")), (2, ("elle", "manual")))),
        In("OD", "d_a", ("boru dış çapı", "tube outer diameter"), "mm", 20, 4, 200, 1, 1,
           show=lambda v: round(v["hose"]) == 1 and round(v["sel"]) == 2),
        In("s", "s", ("et kalınlığı", "wall thickness"), "mm", 2, 0.5, 30, 1, 0.5,
           show=lambda v: round(v["hose"]) == 1 and round(v["sel"]) == 2),
        In("dn", "DN", ("hortum anma çapı", "hose nominal size"), "", 16, 6, 51, 0, 1,
           tuple((h[0], f"DN {h[0]} ({h[1]}) · {h[3]} bar") for h in HOSES),
           show=lambda v: round(v["hose"]) == 2 and round(v["sel"]) == 2),
        In("mat", "", ("boru malzemesi", "tube material"), "MPa", 235, 235, 355, 0, 1, TUBE_MAT,
           show=lambda v: round(v["hose"]) == 1),
        In("L", "L", ("hat boyu", "line length"), "m", 5, 0, 1000, 1, 1),
        In("K", "ΣK", ("yerel kayıp katsayıları toplamı", "sum of fitting loss coefficients"), "", 3, 0, 200, 1, 0.5),
        In("nu", "ν", ("kinematik viskozite", "kinematic viscosity"), "mm²/s", 46, 1, 2000, 1, 1),
        In("rho", "ρ", ("yoğunluk", "density"), "kg/m³", 870, 600, 1300, 0, 10),
    ],
    outputs=[
        Out("vr", "v_ön", ("önerilen akış hızı", "recommended velocity"), "m/s", "hat türü ve basınca göre"),
        Out("dreq", "d_ger", ("gereken iç çap", "required bore"), "mm", "√(4·Q / (π·v_ön))"),
        Out("name", "", ("seçilen hat", "selected line"), "", "en küçük uygun ölçü"),
        Out("di", "d_i", ("iç çap", "inner diameter"), "mm", "d_a − 2s"),
        Out("v", "v", ("akış hızı", "flow velocity"), "m/s", "4·Q / (π·d_i²)"),
        Out("Re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "v·d_i / ν"),
        Out("lam", "λ", ("sürtünme katsayısı", "friction factor"), "", "Re < 2300: 75/Re, değilse 0,3164/Re^0,25"),
        Out("dpf", "Δp_s", ("boru sürtünme kaybı", "friction loss"), "bar", "λ·L/d_i·ρv²/2"),
        Out("dpk", "Δp_K", ("yerel kayıplar", "fitting losses"), "bar", "ΣK·ρv²/2"),
        Out("dp", "Δp", ("toplam basınç kaybı", "total pressure drop"), "bar", "Δp_s + Δp_K"),
        Out("Pl", "P_k", ("ısıya dönüşen güç", "heat power"), "W", "Δp·Q"),
        Out("sreq", "s_ger", ("gereken et kalınlığı", "required wall thickness"), "mm",
            "p·d_a / (20·R_e/S + p) / 0,9 (DIN 2413)"),
        Out("pperm", "p_em", ("hattın izin verilen basıncı", "line pressure rating"), "bar",
            "20·(R_e/S)·s' / (d_a − s'), s' = 0,9·s; hortum: EN 853"),
        Out("Sp", "", ("basınç emniyeti", "pressure margin"), "", "p_em / p"),
    ],
    fn=_line,
    refs=("EN 10305-4 hidrolik ve pnömatik için soğuk çekilmiş dikişsiz çelik borular", "DIN 2413 çelik boru et kalınlığı",
          "EN 853 tel örgülü hidrolik hortumlar (2SN)", "ISO 4413 hidrolik sistemler — güvenlik",
          "Bosch Rexroth, Hidrolik eğitim kitabı Cilt 1 (önerilen hızlar, λ = 75/Re)"),
)


# ================================================================ hidrolik akümülatör
ACC_STD = [0.2, 0.5, 1, 2.5, 4, 6, 10, 13, 20, 24, 32, 50]                 # keseli akümülatör anma hacimleri (L)
PROC = ((1, ("izotermal (yavaş, > 3 dk)", "isothermal (slow, > 3 min)")),
        (2, ("adyabatik (hızlı, < 1 dk)", "adiabatic (fast, < 1 min)")),
        (3, ("politropik (n girilir)", "polytropic (enter n)")))


def _acc(v):
    dV, p0, p1, p2 = v["dV"], v["p0"] + 1, v["p1"] + 1, v["p2"] + 1              # mutlak bar
    mode = int(round(v["mode"]))
    n = 1.0 if mode == 1 else 1.4 if mode == 2 else v["n"]
    _req(dV > 0, "Hacim farkı pozitif olmalı", "Volume change must be positive")
    _req(0 < p0 < p1 < p2, "0 < p₀ < p₁ < p₂ olmalı (ön dolum en küçük çalışma basıncından düşük)",
         "Need 0 < p₀ < p₁ < p₂ (precharge below minimum working pressure)")
    _req(1 <= n <= 1.67, "Politropik üs 1…1,67 arasında olmalı", "Polytropic exponent must be 1…1.67")
    k = 1 / n
    V0 = dV / ((p0 / p1) ** k - (p0 / p2) ** k)
    Vs = _first(ACC_STD, V0)
    V1, V2 = Vs * (p0 / p1) ** k, Vs * (p0 / p2) ** k
    if n == 1:
        W = p1 * V1 * math.log(V1 / V2)
    else:
        W = (p2 * V2 - p1 * V1) / (n - 1)
    T = v["T"] + 273.15
    return {"nn": n, "V0": V0, "Vs": Vs, "V1": V1, "V2": V2, "dVs": V1 - V2, "r20": p2 / p0, "r01": (v["p0"]) / v["p1"],
            "p0f": p0 * 293.15 / T - 1, "W": W * 100 / 1000}


ACC = Calc(
    id="accumulator", module="fluidpower",
    name=("Hidrolik akümülatör", "Hydraulic accumulator"),
    desc=("Keseli / pistonlu akümülatör: istenen yağ hacmi farkı ve p₀ (ön dolum), p₁ (en küçük), p₂ (en büyük çalışma "
          "basıncı) için gerekli gaz hacmi V₀ = ΔV / ((p₀/p₁)^(1/n) − (p₀/p₂)^(1/n)), mutlak basınçlarla. Standart anma "
          "hacmi, bu hacimdeki gaz hacimleri ve kullanılabilir yağ hacmi, depolanan enerji, 20 °C dolum basıncı.",
          "Bladder / piston accumulator: gas volume V₀ = ΔV / ((p₀/p₁)^(1/n) − (p₀/p₂)^(1/n)) for the required oil volume "
          "change, precharge p₀, minimum p₁ and maximum p₂ (absolute). Standard size, gas volumes and usable oil volume of "
          "that size, stored energy, precharge at 20 °C fill temperature."),
    inputs=[
        In("dV", "ΔV", ("istenen yağ hacmi", "required oil volume"), "L", 2, 0.01, 1000, 2, 0.5),
        In("p1", "p₁", ("en küçük çalışma basıncı", "minimum working pressure"), "bar", 100, 1, 690, 0, 5),
        In("p2", "p₂", ("en büyük çalışma basıncı", "maximum working pressure"), "bar", 200, 1, 690, 0, 5),
        In("p0", "p₀", ("ön dolum basıncı (çalışma sıcaklığında)", "precharge (at operating temperature)"), "bar", 90, 0.5, 690, 0, 5),
        In("mode", "", ("hal değişimi", "process"), "", 2, 1, 3, 0, 1, PROC),
        In("n", "n", ("politropik üs", "polytropic exponent"), "", 1.2, 1, 1.67, 2, 0.05, show=lambda v: round(v["mode"]) == 3),
        In("T", "T", ("çalışma sıcaklığı", "operating temperature"), "°C", 50, -40, 150, 0, 5),
    ],
    outputs=[
        Out("nn", "n", ("hesapta kullanılan üs", "exponent used"), "", "izotermal 1, adyabatik 1,4"),
        Out("V0", "V₀", ("gereken gaz hacmi", "required gas volume"), "L", "ΔV / ((p₀/p₁)^(1/n) − (p₀/p₂)^(1/n))"),
        Out("Vs", "V_std", ("seçilen anma hacmi", "selected nominal size"), "L", "standart ≥ V₀"),
        Out("V1", "V₁", ("p₁'de gaz hacmi", "gas volume at p₁"), "L", "V_std·(p₀/p₁)^(1/n)"),
        Out("V2", "V₂", ("p₂'de gaz hacmi", "gas volume at p₂"), "L", "V_std·(p₀/p₂)^(1/n)"),
        Out("dVs", "ΔV_std", ("kullanılabilir yağ hacmi", "usable oil volume"), "L", "V₁ − V₂"),
        Out("r20", "p₂/p₀", ("basınç oranı", "pressure ratio"), "", "mutlak, kesede ≤ 4"),
        Out("r01", "p₀/p₁", ("ön dolum oranı", "precharge ratio"), "", "≈ 0,9 önerilir"),
        Out("p0f", "p₀,20", ("20 °C'de dolum basıncı", "fill pressure at 20 °C"), "bar", "p₀·293 K / T"),
        Out("W", "W", ("depolanan enerji (p₁→p₂)", "stored energy (p₁→p₂)"), "kJ", "(p₂V₂ − p₁V₁) / (n − 1)"),
    ],
    fn=_acc,
    refs=("Hydac, Keseli akümülatör boyutlandırma (gaz yasası, p₀ ≈ 0,9·p₁, p₂/p₀ ≤ 4)", "ISO 4413 hidrolik sistemler",
          "EN 14359 gaz yüklü akümülatörler", "Will, Gebhardt: Hydraulik, Hidrolik akümülatörler"),
)

CALCS = [HYD_CYL, PNEU_CYL, HYD_LINE, ACC]


# ================================================================ doğrulama örnekleri
CASES = [
    Case("hyd_cylinder", ("Ø100 / Ø56, 160 bar kuvvetler", "Ø100 / Ø56 at 160 bar"),
         {"D": 100, "d": 56, "p": 160, "etahm": 1}, {"A1": 78.54, "A2": 53.91, "F1": 125.7, "F2": 86.3}, 0.005,
         "Bosch Rexroth CDT3 kataloğu alan / kuvvet tablosu: Ø100/56, 160 bar → 125,6 kN / 86,3 kN"),
    Case("hyd_cylinder", ("Varsayılan: boyutlandırma ve Euler burkulması", "Default: sizing and Euler buckling"),
         {}, {"Dreq": 64.717, "Dstd": 80, "F1": 76.404, "Q": 30.159, "Pm": 9.4617, "Fk": 640.36, "Sk": 8.3812}, 0.002,
         "Elle hesap: D = √(4·50000/(π·16·0,95)), Q = π·80²/4·100·60/10⁶, F_k = π²·210000·(π·56⁴/64)/1250²"),
    Case("hyd_cylinder", ("Kısa mil: Tetmajer bölgesi", "Short rod: Tetmajer range"),
         {"D": 125, "d": 63, "s": 500, "Lc": 500}, {"lam": 63.492, "Fk": 921.57}, 0.002,
         "Elle hesap (Rexroth): λ = 4·1000/63 < λ_g = 70,6 → F_k = π·63²/4·(335 − 0,62·λ)"),
    Case("pneu_cylinder", ("Ø50, 6 bar teorik kuvvetler", "Ø50 at 6 bar theoretical forces"),
         {}, {"F1th": 1178, "F2th": 990}, 0.002,
         "Festo DSBC-50 kataloğu: 6 bar'da teorik itme 1178 N, çekme 990 N"),
    Case("pneu_cylinder", ("Hava tüketimi, hortumsuz", "Air consumption without tubing"),
         {"s": 100, "Lh": 0}, {"Vc": 2.5012, "Q": 25.012}, 0.002,
         "Elle hesap: (A₁ + A₂)·s·(6 + 1,013)/1,013, n = 10 1/min"),
    Case("pneu_cylinder", ("Varsayılan: hortum ölü hacmi ve valf debisi", "Default: tubing dead volume and valve flow"),
         {}, {"Vc": 5.5896, "Qc": 69.869, "Qv": 407.80}, 0.002,
         "Elle hesap: V_hortum = 2·π·6²/4·1500 mm³, Q_v = A₁·v·(p + p_atm)/p_atm"),
    Case("hyd_line", ("Basınç hattı 60 L/min, 200 bar → 20 × 2", "Pressure line 60 L/min, 200 bar → 20 × 2"),
         {}, {"di": 16, "v": 4.9736, "Re": 1729.9, "dp": 1.7806, "Pl": 178.06, "pperm": 309.89}, 0.002,
         "Elle hesap: d_ger = √(4Q/(π·5 m/s)) = 15,96 mm → 20 × 2; λ = 75/Re; p_em = 20·(235/1,5)·1,8/18,2"),
    Case("hyd_line", ("İnce yağ, türbülanslı akış", "Thin oil, turbulent flow"),
         {"nu": 10}, {"Re": 7957.7, "lam": 0.033500, "dp": 1.4493}, 0.002,
         "Elle hesap: Blasius λ = 0,3164/Re^0,25"),
    Case("hyd_line", ("Hortum 40 L/min, 250 bar → DN 12", "Hose 40 L/min, 250 bar → DN 12"),
         {"hose": 2, "Q": 40, "p": 250}, {"dreq": 12.423, "di": 12.7, "v": 5.2627, "pperm": 275}, 0.002,
         "EN 853 2SN tablosu (DN 12: 12,7 mm, 275 bar); elle: d_ger = √(4Q/(π·5,5 m/s))"),
    Case("accumulator", ("Adyabatik, ΔV = 2 L, 90 / 100 / 200 bar", "Adiabatic, ΔV = 2 L, 90 / 100 / 200 bar"),
         {}, {"V0": 5.5485, "Vs": 6, "p0f": 81.552}, 0.002,
         "Elle hesap (mutlak basınç): V₀ = 2 / ((91/101)^(1/1,4) − (91/201)^(1/1,4))"),
    Case("accumulator", ("İzotermal, ΔV = 2 L", "Isothermal, ΔV = 2 L"),
         {"mode": 1}, {"V0": 4.4618}, 0.002,
         "Elle hesap (Boyle–Mariotte): V₀ = 2 / (91/101 − 91/201)"),
]


# ================================================================ denetimler
def _cyl_chk(v, r):
    n = Notes()
    if r["F1"] < v["F"]:
        n.add(BAD, "İtme kuvveti {} kN < gereken {} kN: önerilen çap Ø{}", "Push force {} kN < required {} kN: suggested bore Ø{}",
              r["F1"], v["F"], r["Dstd"])
    elif r["F1"] > 2.5 * v["F"]:
        n.add(WARN, "Silindir büyük: itme kuvveti {} kN, gereken {} kN (önerilen Ø{})",
              "Cylinder oversized: push force {} kN, required {} kN (suggested Ø{})", r["F1"], v["F"], r["Dstd"])
    else:
        n.add(OK, "İtme kuvveti {} kN ≥ gereken {} kN", "Push force {} kN ≥ required {} kN", r["F1"], v["F"])
    n.ge(("Burkulma emniyeti", "Buckling safety"), r["Sk"], 3.5, 4.0)
    vm = max(v["v"], r["v2"]) / 1000
    if vm > 1.0:
        n.add(BAD, "Piston hızı {} m/s > 1 m/s: özel conta ve yastıklama gerekir", "Piston speed {} m/s > 1 m/s: special seals and cushioning", vm)
    elif vm > 0.5:
        n.add(WARN, "Piston hızı {} m/s > 0,5 m/s: uç yastıklaması gerekli", "Piston speed {} m/s > 0.5 m/s: end cushioning required", vm)
    elif v["v"] < 10:
        n.add(WARN, "Çok düşük hız ({} mm/s): stick-slip, düşük sürtünmeli conta seçin", "Very low speed ({} mm/s): stick-slip, use low-friction seals", v["v"])
    else:
        n.add(OK, "Piston hızları ≤ 0,5 m/s", "Piston speeds ≤ 0.5 m/s")
    if v["p"] > 250:
        n.add(WARN, "p = {} bar > 250 bar: ISO 6022 üstü, ağır hizmet silindiri gerekir", "p = {} bar > 250 bar: beyond ISO 6022, heavy-duty cylinder", v["p"])
    if r["Qret"] > 2.5 * r["Q"] or r["Qret"] > 250:
        n.add(WARN, "Geri çekmede dönüş debisi {} L/min: dönüş hattı ve filtre buna göre seçilmeli",
              "Return flow when retracting {} L/min: size return line and filter for it", r["Qret"])
    return n


def _pneu_chk(v, r):
    n = Notes()
    lr, rec = r["LR"], r["LRrec"]
    if lr > 90:
        n.add(BAD, "Yük oranı %{} > %90: silindir yükü güvenle hareket ettiremez (önerilen Ø{})",
              "Load ratio {} % > 90 %: cylinder cannot move the load reliably (suggested Ø{})", lr, r["Dsug"])
    elif lr > rec:
        n.add(WARN, "Yük oranı %{} > %{}: hız ve konum kararsız olabilir (önerilen Ø{})",
              "Load ratio {} % > {} %: speed may be unstable (suggested Ø{})", lr, rec, r["Dsug"])
    else:
        n.add(OK, "Yük oranı %{} ≤ %{}", "Load ratio {} % ≤ {} %", lr, rec)
    if v["v"] > 1.0:
        n.add(WARN, "v = {} m/s > 1 m/s: ayarlı yastıklama yetmeyebilir, amortisör kullanın",
              "v = {} m/s > 1 m/s: adjustable cushioning may not suffice, use shock absorbers", v["v"])
    elif v["v"] < 0.02:
        n.add(WARN, "v = {} m/s < 0,02 m/s: stick-slip; yavaş hareket için hidrolik fren ya da düşük sürtünmeli silindir",
              "v = {} m/s < 0.02 m/s: stick-slip; use a hydraulic check unit or low-friction cylinder", v["v"])
    if v["n"] > 0 and 2 * r["tc"] > r["tcyc"]:
        n.add(BAD, "Çevrim süresi {} s, iki strok {} s sürüyor: istenen çevrim sayısı sağlanamaz",
              "Cycle time {} s but two strokes take {} s: cycle rate not achievable", r["tcyc"], 2 * r["tc"])
    if not 3 <= v["p"] <= 10:
        n.add(WARN, "p = {} bar: endüstriyel şebekeler genellikle 4–8 bar", "p = {} bar: industrial networks are typically 4–8 bar", v["p"])
    if r["E"] > 0:
        n.add(OK, "Kinetik enerji {} J: üretici kataloğundaki yastıklama enerjisiyle karşılaştırın",
              "Kinetic energy {} J: compare with the catalogue cushioning energy", r["E"])
    return n


def _line_chk(v, r):
    n = Notes()
    kind = int(round(v["kind"]))
    lo, hi = V_RANGE[kind]
    x = r["v"]
    if x > hi * 1.15:
        n.add(BAD, "Akış hızı {} m/s > {} m/s: gürültü, ısınma, basınç darbesi", "Velocity {} m/s > {} m/s: noise, heat, pressure surges", x, hi)
    elif x > hi:
        n.add(WARN, "Akış hızı {} m/s önerilen aralığın ({}–{} m/s) üstünde", "Velocity {} m/s above the recommended {}–{} m/s", x, lo, hi)
    elif x < lo * 0.5:
        n.add(WARN, "Akış hızı {} m/s düşük: hat gereğinden büyük", "Velocity {} m/s low: line oversized", x)
    else:
        n.add(OK, "Akış hızı {} m/s (önerilen {}–{} m/s)", "Velocity {} m/s (recommended {}–{} m/s)", x, lo, hi)
    if v["p"] > 0:
        n.ge(("Basınç emniyeti p_em/p", "Pressure margin p_rated/p"), r["Sp"], 1.0, 1.1)
    if kind == 1 and r["dp"] > 0.2:
        n.add(BAD, "Emme hattı kaybı {} bar > 0,2 bar: pompada kavitasyon", "Suction loss {} bar > 0.2 bar: pump cavitation", r["dp"])
    elif kind == 2 and r["dp"] > 3:
        n.add(WARN, "Dönüş hattı kaybı {} bar: geri basınç filtre ve valfleri etkiler", "Return line loss {} bar: back pressure affects filter and valves", r["dp"])
    elif kind == 3 and v["p"] > 0 and r["dp"] > 0.05 * v["p"]:
        n.add(WARN, "Basınç kaybı {} bar > p'nin %5'i: verim düşer, yağ ısınır", "Pressure drop {} bar > 5 % of p: efficiency loss, oil heats up", r["dp"])
    if 2300 <= r["Re"] < 4000:
        n.add(WARN, "Geçiş bölgesi (Re = {}): kayıp belirsiz", "Transitional flow (Re = {}): loss uncertain", r["Re"])
    return n


def _acc_chk(v, r):
    n = Notes()
    q = r["r01"]
    if q > 0.95:
        n.add(BAD, "p₀/p₁ = {}: kese p₁'de valfe yapışır (önerilen ≈ 0,9)", "p₀/p₁ = {}: bladder hits the valve at p₁ (recommended ≈ 0.9)", q)
    elif q < 0.6:
        n.add(WARN, "p₀/p₁ = {}: hacim kötü kullanılıyor (önerilen ≈ 0,9)", "p₀/p₁ = {}: poor volume utilisation (recommended ≈ 0.9)", q)
    else:
        n.add(OK, "Ön dolum oranı p₀/p₁ = {}", "Precharge ratio p₀/p₁ = {}", q)
    if r["r20"] > 4:
        n.add(BAD, "p₂/p₀ = {} > 4: kese aşırı sıkışır (keseli akümülatör sınırı)", "p₂/p₀ = {} > 4: bladder over-compressed (bladder limit)", r["r20"])
    else:
        n.add(OK, "p₂/p₀ = {} ≤ 4", "p₂/p₀ = {} ≤ 4", r["r20"])
    if v["p2"] > 330:
        n.add(WARN, "p₂ = {} bar > 330 bar: standart keseli akümülatör anma basıncı üstü", "p₂ = {} bar > 330 bar: above standard bladder rating", v["p2"])
    if r["V0"] > ACC_STD[-1]:
        n.add(WARN, "V₀ = {} L > 50 L: birden fazla akümülatör ya da tüp bataryası", "V₀ = {} L > 50 L: several accumulators or a bottle bank", r["V0"])
    return n


CHECKS = {"hyd_cylinder": _cyl_chk, "pneu_cylinder": _pneu_chk, "hyd_line": _line_chk, "accumulator": _acc_chk}

GROUPS = {
    "hyd_cylinder": {"in": [(("Gereksinim", "Requirement"), None), (("Silindir", "Cylinder"), "D"),
                            (("Burkulma", "Buckling"), "Lc"), (("Verimler", "Efficiencies"), "etahm")],
                     "out": [(("Boyutlandırma", "Sizing"), "Dreq"), (("Kuvvetler", "Forces"), "F1"),
                             (("Debi, hız ve güç", "Flow, speed and power"), "Q"), (("Burkulma", "Buckling"), "Lk")]},
    "pneu_cylinder": {"in": [(("Silindir ve yük", "Cylinder and load"), None), (("Çevrim", "Cycle"), "s"),
                             (("Hortumlar ve kompresör", "Tubing and compressor"), "Lh")],
                      "out": [(("Kuvvetler", "Forces"), "d"), (("Hava tüketimi", "Air consumption"), "Vc"),
                              (("Hareket", "Motion"), "E")]},
    "hyd_line": {"in": [(("Hat", "Line"), None), (("Akışkan ve kayıplar", "Fluid and losses"), "L")],
                 "out": [(("Seçim", "Selection"), "vr"), (("Akış ve kayıplar", "Flow and losses"), "v"),
                         (("Dayanım", "Strength"), "sreq")]},
}
