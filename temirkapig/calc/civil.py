"""Betonarme (TS 500 / TS EN 1992-1-1 / TBDY 2018) ve yapı malzemeleri (module="civil").

Hesaplar: dikdörtgen kirişte eğilme (eşdeğer dikdörtgen gerilme bloğu, k₁; gerekirse çift donatı), kirişte kesme
(V_cr, V_c, etriye, TBDY sarılma bölgesi), kolon (eksenel yük + tek eksenli eğilme, gerinim uyumuyla N–M diyagramı,
narinlik), tek doğrultuda çalışan döşeme (1,4G + 1,6Q, moment katsayıları), beton karışım tasarımı (TS 802 / ACI 211.1
basitleştirilmiş; dayanım gelişimi TS EN 1992-1-1 3.1.2).

Birimler: kesit ölçüleri mm, kuvvet kN, moment kN·m; işlev içinde N ve N·mm. Malzeme katsayıları γ_mc = 1,5,
γ_ms = 1,15; ε_cu = 0,003, E_s = 200 000 MPa. Beton gerilme bloğu 0,85·f_cd, derinliği k₁·c (TS 500 7.1)."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

# ================================================================ malzeme tabloları (tek yer)
YC, YS = 1.5, 1.15              # malzeme katsayıları: beton γ_mc, çelik γ_ms (TS 500 6.2.5)
ECU = 0.003                     # betonun ezilme birim kısalması
ES = 200000.0                   # donatı çeliği elastisite modülü, MPa
RHO_RC = 25.0                   # betonarme birim hacim ağırlığı, kN/m³ (TS 498)

# TS 500 Çizelge 3.1 / TS EN 206: f_ck (silindir) → (küp, f_ctk, E_c)
CONCRETE = {16: (20, 1.4, 27000), 20: (25, 1.6, 28000), 25: (30, 1.8, 30000), 30: (37, 1.9, 32000),
            35: (45, 2.1, 33000), 40: (50, 2.2, 34000), 45: (55, 2.3, 36000), 50: (60, 2.5, 37000)}
CONC_CHOICES = tuple((fck, f"C{fck}/{cube}") for fck, (cube, _t, _e) in CONCRETE.items())

# TS 708: donatı çeliği f_yk (MPa) → (ad, kopma uzaması ε_uk)
REBAR = {420: ("B420C", 0.075), 500: ("B500C", 0.075)}
STEEL_CHOICES = tuple((fyk, name) for fyk, (name, _e) in REBAR.items())

# nervürlü donatı çapları (mm) ve kesit alanları (mm²)
BARS = (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
BAR_AREA = {d: math.pi * d * d / 4 for d in BARS}
BAR_CHOICES = tuple((d, f"Ø{d}") for d in BARS)
STIRRUP_CHOICES = ((8, "Ø8"), (10, "Ø10"), (12, "Ø12"))

# yapı çeliği (TS EN 10025-2, t ≤ 40 mm): f_y, f_u (MPa); E = 210 000 MPa
STRUCTURAL = {"S235": (235, 360), "S275": (275, 430), "S355": (355, 490)}
E_STEEL = 210000.0


def concrete(fck):
    """Beton sınıfı özellikleri (MPa): f_ck, f_cd, f_ctk, f_ctd, E_c, k₁ (TS 500 Çizelge 7.1)."""
    fck = min(CONCRETE, key=lambda k: abs(k - fck))
    cube, fctk, Ec = CONCRETE[fck]
    k1 = 0.85 if fck <= 25 else max(0.70, 0.85 - 0.006 * (fck - 25))
    return {"fck": fck, "cube": cube, "fcd": fck / YC, "fctk": fctk, "fctd": fctk / YC, "Ec": Ec, "k1": k1,
            "name": f"C{fck}/{cube}"}


def rebar(fyk):
    fyk = min(REBAR, key=lambda k: abs(k - fyk))
    return {"fyk": fyk, "fyd": fyk / YS, "eyd": fyk / YS / ES, "name": REBAR[fyk][0]}


def bar_of(d):
    return min(BARS, key=lambda k: abs(k - d))


def section_forces(c, b, h, layers, cm, fyd):
    """Gerinim uyumu: tarafsız eksen derinliği c (üstten, mm) için iç kuvvet N (N, basınç +) ve kesit ortasına
    göre moment M (N·mm, üst lif basınçta +). layers = [(y üstten, A_s), ...]. Basınç bloğundaki donatının yerini
    aldığı beton düşülür."""
    a = min(cm["k1"] * c, h)
    s_c = 0.85 * cm["fcd"]
    N = s_c * b * a
    Mo = N * (h / 2 - a / 2)
    for y, As in layers:
        s = max(-fyd, min(fyd, ES * ECU * (c - y) / c))
        if y < a and s > 0:
            s -= s_c
        N += s * As
        Mo += s * As * (h / 2 - y)
    return N, Mo


def solve_c(Nt, b, h, layers, cm, fyd):
    """N(c) = Nt veren c (ikiye bölme; N(c) artan)."""
    lo, hi = 1e-6 * h, 1e4 * h
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if section_forces(mid, b, h, layers, cm, fyd)[0] < Nt:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def _block_as(M, b, d, cm, fyd):
    """Tek donatılı dikdörtgen kesit: M (N·mm) için blok derinliği a ve A_s (mm²)."""
    K = 0.85 * cm["fcd"] * b
    disc = d * d - 2 * M / K
    if disc < 0:
        return None, None
    a = d - math.sqrt(disc)
    return a, K * a / fyd


def _floor10(x):
    return max(10.0, math.floor(x / 10 + 1e-9) * 10)


# ================================================================ ortak girdiler
def _mat_inputs(conc=25, steel=420):
    return [In("conc", "", ("beton sınıfı", "concrete class"), "", conc, choices=CONC_CHOICES),
            In("steel", "", ("donatı çeliği", "reinforcing steel"), "", steel, choices=STEEL_CHOICES)]


# ================================================================ 1. kirişte eğilme
def _rc_beam(v):
    cm, st = concrete(v["conc"]), rebar(v["steel"])
    fcd, fyd, k1 = cm["fcd"], st["fyd"], cm["k1"]
    b, h, cc = v["b"], v["h"], v["cc"]
    dst, dl = bar_of(v["dst"]), bar_of(v["dl"])
    Md = v["Md"] * 1e6
    d = h - cc - dst - dl / 2
    if b <= 0 or h <= 0 or d <= 0.3 * h:
        raise CalcError("Kesit ölçüleri / paspayı geçersiz: faydalı yükseklik çok küçük",
                        "Invalid section / cover: effective depth too small")
    if Md <= 0:
        raise CalcError("Tasarım momenti pozitif olmalı", "Design moment must be positive")
    rb = 0.85 * k1 * fcd / fyd * (ECU * ES) / (ECU * ES + fyd)        # dengeli donatı oranı
    rmax = min(0.85 * rb, 0.02)
    rmin = 0.8 * cm["fctd"] / fyd
    K = 0.85 * fcd * b
    As1 = rmax * b * d                                               # ρ_maks'ta tek donatılı sınır
    a1 = As1 * fyd / K
    M1 = As1 * fyd * (d - a1 / 2)
    dd = cc + dst + dl / 2                                           # basınç donatısı ağırlık merkezi
    if Md <= M1:
        a, As = _block_as(Md, b, d, cm, fyd)
        As2 = 0.0
        kind = ("tek donatılı", "singly reinforced")
    else:
        c1 = a1 / k1
        s2 = min(fyd, ES * ECU * (c1 - dd) / c1) - 0.85 * fcd
        if s2 <= 0 or d - dd <= 0:
            raise CalcError("Basınç donatısı etkisiz: kesit yüksekliği yetersiz, kesiti büyütün",
                            "Compression steel ineffective: section too shallow, enlarge it")
        dM = Md - M1
        As2 = dM / (s2 * (d - dd))
        As = As1 + dM / (fyd * (d - dd))
        a = a1
        kind = ("çift donatılı (basınç donatısı gerekli)", "doubly reinforced (compression steel required)")
    c = a / k1
    As_req = max(As, rmin * b * d)
    Ab = BAR_AREA[dl]
    n = max(2, math.ceil(As_req / Ab - 1e-9))
    smin = max(dl, 25.0)                                             # TS 500: net aralık ≥ Ø ve ≥ 25 mm
    avail = b - 2 * (cc + dst)
    n_lay = max(2, int((avail + smin) // (dl + smin)))
    if n > 2 * n_lay:
        raise CalcError("Donatı iki sıraya sığmıyor: daha büyük çap ya da daha geniş kesit seçin",
                        "Bars do not fit in two layers: choose a larger diameter or a wider section")
    n1 = min(n, n_lay)
    s_cl = (avail - n1 * dl) / (n1 - 1)
    layers = [(h - cc - dst - dl / 2, n1 * Ab)]
    if n > n1:
        layers.append((layers[0][0] - dl - smin, (n - n1) * Ab))
    As_p = n * Ab
    if As2 > 0:
        n2 = max(2, math.ceil(As2 / Ab - 1e-9))
        sel2 = f"{n2}Ø{dl}"
        layers.append((dd, n2 * Ab))
        As2_p = n2 * Ab
    else:
        sel2 = ("2Ø12 (montaj)", "2Ø12 (hanger bars)")
        As2_p = 0.0
    cr = solve_c(0.0, b, h, layers, cm, fyd)
    Mr = section_forces(cr, b, h, layers, cm, fyd)[1]
    # ağırlık merkezine göre: N = 0'da moment her noktaya göre aynı
    sel = f"{n}Ø{dl}" + ("" if n == n1 else f" ({n1} + {n - n1})")
    return {"d": d, "fcd": fcd, "fyd": fyd, "k1": k1, "a": a, "c": c, "eps_s": ECU * (d - c) / c * 1000,
            "As": As_req, "As2": As2, "rho_min": rmin, "rho_max": rmax, "rho": As_p / (b * d), "sel": sel,
            "As_p": As_p, "sel2": sel2, "s_cl": s_cl, "Mr": Mr / 1e6, "util": Md / Mr, "kind": kind,
            "eyd": st["eyd"] * 1000, "As2_p": As2_p, "nlay": 1 if n == n1 else 2, "n": n, "n1": n1, "rb": rb, "dd": dd}


RC_BEAM = Calc(
    id="rc_beam", module="civil",
    name=("Betonarme kiriş: eğilme", "RC beam: bending"),
    desc=("Dikdörtgen kesitli betonarme kirişte TS 500'e göre eğilme hesabı: eşdeğer dikdörtgen gerilme bloğu "
          "(0,85·f_cd, k₁·c), gerekli donatı, tarafsız eksen, en az / en çok donatı oranı, donatı seçimi (adet × çap, "
          "tek / iki sıra), kesitin taşıma gücü M_r (gerinim uyumuyla). ρ_maks aşılırsa çift donatılı hesap yapılır.",
          "Flexural design of a rectangular RC beam per TS 500: equivalent rectangular stress block (0.85·f_cd, k₁·c), "
          "required steel, neutral axis, minimum / maximum steel ratio, bar selection (count × diameter, one / two "
          "layers), moment capacity M_r (strain compatibility). Doubly reinforced design if ρ_max is exceeded."),
    inputs=_mat_inputs() + [
        In("b", "b_w", ("kiriş genişliği", "web width"), "mm", 300, 150, 2000, 0, 10),
        In("h", "h", ("kiriş yüksekliği", "beam depth"), "mm", 500, 200, 3000, 0, 10),
        In("cc", "c_c", ("net beton örtüsü", "clear cover"), "mm", 30, 10, 100, 0, 5),
        In("dst", "Ø_w", ("etriye çapı", "stirrup diameter"), "mm", 8, choices=STIRRUP_CHOICES),
        In("dl", "Ø", ("boyuna donatı çapı", "longitudinal bar diameter"), "mm", 16, choices=BAR_CHOICES),
        In("Md", "M_d", ("tasarım momenti", "design moment"), "kN·m", 120, 0.1, 1e5, 1, 5),
    ],
    outputs=[
        Out("d", "d", ("faydalı yükseklik", "effective depth"), "mm", "h − c_c − Ø_w − Ø/2"),
        Out("fcd", "f_cd", ("beton tasarım dayanımı", "concrete design strength"), "MPa", "f_ck / 1,5"),
        Out("fyd", "f_yd", ("donatı tasarım akma dayanımı", "steel design yield strength"), "MPa", "f_yk / 1,15"),
        Out("k1", "k₁", ("blok derinlik katsayısı", "stress block factor"), "", "TS 500 Çizelge 7.1"),
        Out("a", "a", ("basınç bloğu derinliği", "stress block depth"), "mm", "M_d = 0,85·f_cd·b_w·a·(d − a/2)"),
        Out("c", "c", ("tarafsız eksen derinliği", "neutral axis depth"), "mm", "a / k₁"),
        Out("eps_s", "ε_s", ("donatı birim uzaması", "steel strain"), "‰", "ε_cu·(d − c)/c"),
        Out("As", "A_s", ("gerekli çekme donatısı", "required tension steel"), "mm²",
            "max(0,85·f_cd·b_w·a / f_yd, ρ_min·b_w·d)"),
        Out("As2", "A_s'", ("gerekli basınç donatısı", "required compression steel"), "mm²",
            "ΔM / ((σ_s' − 0,85·f_cd)·(d − d'))"),
        Out("rho_min", "ρ_min", ("en az donatı oranı", "minimum steel ratio"), "", "0,8·f_ctd / f_yd"),
        Out("rho_max", "ρ_maks", ("en çok donatı oranı", "maximum steel ratio"), "", "min(0,85·ρ_b; 0,02)"),
        Out("rho", "ρ", ("seçilen donatı oranı", "provided steel ratio"), "", "A_s,mevcut / (b_w·d)"),
        Out("sel", "", ("seçilen çekme donatısı", "selected tension bars")),
        Out("As_p", "A_s,mevcut", ("mevcut çekme donatısı", "provided tension steel"), "mm²"),
        Out("sel2", "", ("basınç / montaj donatısı", "compression / hanger bars")),
        Out("s_cl", "s", ("donatılar arası net aralık", "clear bar spacing"), "mm",
            "(b_w − 2(c_c + Ø_w) − n·Ø)/(n − 1)"),
        Out("Mr", "M_r", ("eğilme taşıma gücü", "moment capacity"), "kN·m", "ΣF = 0, gerinim uyumu"),
        Out("util", "M_d/M_r", ("kullanım oranı", "utilisation"), "", "M_d / M_r"),
        Out("kind", "", ("kesit türü", "section type")),
    ],
    fn=_rc_beam,
    refs=("TS 500 (2000) 7.1, 7.3, 7.4", "TBDY 2018 7.4", "Ersoy & Özcebe, Betonarme, Bölüm 4-5"),
)


# ================================================================ 2. kirişte kesme
def _rc_shear(v):
    cm, st = concrete(v["conc"]), rebar(v["steel"])
    fcd, fctd, fywd = cm["fcd"], cm["fctd"], st["fyd"]
    b, h, cc = v["b"], v["h"], v["cc"]
    dst, dl = bar_of(v["dst"]), bar_of(v["dl"])
    legs = max(2, round(v["legs"]))
    Vd, Nd = v["Vd"] * 1e3, v["Nd"] * 1e3
    d = h - cc - dst - dl / 2
    if b <= 0 or d <= 0.3 * h:
        raise CalcError("Kesit ölçüleri / paspayı geçersiz", "Invalid section / cover")
    Ac = b * h
    kn = 0.07 if Nd >= 0 else 0.3                                    # eksenel basınç / çekme etkisi
    fac = 1 + kn * Nd / Ac
    if fac <= 0:
        raise CalcError("Eksenel çekme çok büyük: beton katkısı sıfır (V_c = 0 alınmalı)",
                        "Axial tension too large: concrete contribution vanishes")
    Vcr = 0.65 * fctd * b * d * fac
    Vc = 0.8 * Vcr
    Vmax = 0.22 * fcd * b * d
    Ve = 0.85 * math.sqrt(cm["fck"]) * b * d                        # TBDY 2018 7.4.5.3 üst sınır
    req_min = 0.3 * fctd * b / fywd                                  # A_sw/s en az (mm²/mm)
    req = (Vd - Vc) / (fywd * d) if Vd > Vcr else 0.0
    req_s = max(req, req_min)
    Asw = legs * BAR_AREA[dst]
    s_calc = Asw / req_s
    s_max = min(d / 2, 600.0)
    if Vd > 3 * Vcr:
        s_max = min(d / 4, 300.0)
    s_mid = max(50.0, _floor10(min(s_calc, s_max)))
    s_conf = max(50.0, _floor10(min(s_calc, h / 4, 8 * dl, 150.0)))  # TBDY sarılma bölgesi
    Vr = Vc + Asw * fywd * d / s_mid
    Vr_c = Vc + Asw * fywd * d / s_conf
    return {"d": d, "fctd": fctd, "Vcr": Vcr / 1e3, "Vc": Vc / 1e3, "Vmax": Vmax / 1e3, "Ve": Ve / 1e3,
            "Vw": max(Vd - Vc, 0.0) / 1e3, "Asw_req": req_s * 1000, "Asw_min": req_min * 1000,
            "s_calc": s_calc, "s_max": s_max, "st_mid": f"Ø{dst}/{s_mid:.0f}", "s_mid": s_mid,
            "st_conf": f"Ø{dst}/{s_conf:.0f}", "s_conf": s_conf, "l_conf": 2 * h, "Vr": Vr / 1e3,
            "Vr_c": Vr_c / 1e3, "util": Vd / min(Vr, Vmax), "legs": legs}


RC_SHEAR = Calc(
    id="rc_shear", module="civil",
    name=("Betonarme kiriş: kesme ve etriye", "RC beam: shear and stirrups"),
    desc=("TS 500 8.1'e göre kesme: eğik çatlama dayanımı V_cr, beton katkısı V_c, etriye hesabı (A_sw/s), en az "
          "etriye, kesme kuvveti üst sınırı V_maks; TBDY 2018 sarılma (sıklaştırma) bölgesi: boyu 2h, aralık "
          "≤ h/4, 8Ø_l, 150 mm; orta bölgede ≤ d/2. Seçilen etriyelerle kesme dayanımı V_r.",
          "Shear design per TS 500 8.1: diagonal cracking strength V_cr, concrete contribution V_c, stirrup design "
          "(A_sw/s), minimum stirrups, upper shear limit V_max; TBDY 2018 confinement zone: length 2h, spacing "
          "≤ h/4, 8Ø_l, 150 mm; ≤ d/2 elsewhere. Shear capacity V_r with the selected stirrups."),
    inputs=_mat_inputs() + [
        In("b", "b_w", ("kiriş genişliği", "web width"), "mm", 300, 150, 2000, 0, 10),
        In("h", "h", ("kiriş yüksekliği", "beam depth"), "mm", 500, 200, 3000, 0, 10),
        In("cc", "c_c", ("net beton örtüsü", "clear cover"), "mm", 30, 10, 100, 0, 5),
        In("dl", "Ø_l", ("boyuna donatı çapı (en küçük)", "longitudinal bar diameter (smallest)"), "mm", 16,
           choices=BAR_CHOICES),
        In("dst", "Ø_w", ("etriye çapı", "stirrup diameter"), "mm", 8, choices=STIRRUP_CHOICES),
        In("legs", "n_w", ("etriye kol sayısı", "stirrup legs"), "", 2, choices=((2, "2"), (3, "3"), (4, "4"))),
        In("Vd", "V_d", ("tasarım kesme kuvveti", "design shear force"), "kN", 150, 0.1, 1e5, 1, 5),
        In("Nd", "N_d", ("eksenel kuvvet (basınç +)", "axial force (compression +)"), "kN", 0, -1e5, 1e5, 1, 5),
    ],
    outputs=[
        Out("d", "d", ("faydalı yükseklik", "effective depth"), "mm", "h − c_c − Ø_w − Ø_l/2"),
        Out("fctd", "f_ctd", ("beton tasarım çekme dayanımı", "concrete design tensile strength"), "MPa",
            "f_ctk / 1,5"),
        Out("Vcr", "V_cr", ("eğik çatlama dayanımı", "diagonal cracking strength"), "kN",
            "0,65·f_ctd·b_w·d·(1 + 0,07·N_d/A_c)"),
        Out("Vc", "V_c", ("betonun kesme katkısı", "concrete contribution"), "kN", "0,8·V_cr"),
        Out("Vmax", "V_maks", ("kesme kuvveti üst sınırı", "upper shear limit"), "kN", "0,22·f_cd·b_w·d"),
        Out("Ve", "V_e,maks", ("TBDY üst sınırı", "TBDY upper limit"), "kN", "0,85·√f_ck·b_w·d"),
        Out("Vw", "V_w", ("etriyelerin taşıyacağı kesme", "shear to be carried by stirrups"), "kN", "V_d − V_c"),
        Out("Asw_req", "A_sw/s", ("gerekli etriye alanı", "required stirrup area"), "mm²/m",
            "max((V_d − V_c)/(f_ywd·d); 0,3·f_ctd·b_w/f_ywd)"),
        Out("Asw_min", "(A_sw/s)_min", ("en az etriye", "minimum stirrups"), "mm²/m", "0,3·f_ctd·b_w / f_ywd"),
        Out("s_calc", "s_hesap", ("hesap etriye aralığı", "calculated spacing"), "mm", "n_w·A_Ø / (A_sw/s)"),
        Out("s_max", "s_maks", ("en büyük aralık (orta bölge)", "maximum spacing (mid zone)"), "mm",
            "min(d/2; 600), V_d > 3V_cr ise min(d/4; 300)"),
        Out("st_mid", "", ("orta bölge etriyesi", "mid-zone stirrups")),
        Out("s_mid", "s_orta", ("orta bölge aralığı", "mid-zone spacing"), "mm"),
        Out("st_conf", "", ("sarılma bölgesi etriyesi", "confinement-zone stirrups")),
        Out("s_conf", "s_sar", ("sarılma bölgesi aralığı", "confinement-zone spacing"), "mm",
            "min(s_hesap; h/4; 8Ø_l; 150)"),
        Out("l_conf", "l_sar", ("sarılma bölgesi boyu", "confinement-zone length"), "mm", "2h"),
        Out("Vr", "V_r", ("kesme dayanımı (orta bölge)", "shear capacity (mid zone)"), "kN",
            "V_c + n_w·A_Ø·f_ywd·d / s"),
        Out("Vr_c", "V_r,sar", ("kesme dayanımı (sarılma bölgesi)", "shear capacity (confinement zone)"), "kN"),
        Out("util", "V_d/V_r", ("kullanım oranı", "utilisation"), "", "V_d / min(V_r; V_maks)"),
    ],
    fn=_rc_shear,
    refs=("TS 500 (2000) 8.1", "TBDY 2018 7.4.4, 7.4.5", "Ersoy & Özcebe, Betonarme, Bölüm 8"),
)


# ================================================================ 3. kolon (N–M)
BRACED = ((1, ("önlenmiş (çaprazlı)", "braced (non-sway)")), (2, ("önlenmemiş", "unbraced (sway)")))


def column_layers(v):
    h = v["h"]
    dl, dst = bar_of(v["dl"]), bar_of(v["dst"])
    nx, ny = max(2, round(v["nx"])), max(2, round(v["ny"]))
    dd = v["cc"] + dst + dl / 2
    Ab = BAR_AREA[dl]
    ys = [dd + (h - 2 * dd) * k / (ny - 1) for k in range(ny)]
    layers = [(y, (nx if k in (0, ny - 1) else 2) * Ab) for k, y in enumerate(ys)]
    return layers, dd, nx, ny, dl


def nm_curve(v, cm, fyd, n=90):
    """N–M diyagramı noktaları [(M kN·m, N kN), ...]: saf çekmeden saf basınca (c artan)."""
    b, h = v["b"], v["h"]
    layers, *_ = column_layers(v)
    Ast = sum(A for _y, A in layers)
    pts = [(0.0, -Ast * fyd / 1e3)]
    for k in range(n + 1):
        c = h * 10 ** (-2.2 + 3.4 * k / n)
        N, Mo = section_forces(c, b, h, layers, cm, fyd)
        pts.append((Mo / 1e6, N / 1e3))
    N0 = 0.85 * cm["fcd"] * (b * h - Ast) + fyd * Ast
    pts.append((0.0, N0 / 1e3))
    return pts


def _rc_column(v):
    cm, st = concrete(v["conc"]), rebar(v["steel"])
    fcd, fyd = cm["fcd"], st["fyd"]
    b, h = v["b"], v["h"]
    if b <= 0 or h <= 0:
        raise CalcError("Kesit ölçüleri pozitif olmalı", "Section dimensions must be positive")
    layers, dd, nx, ny, dl = column_layers(v)
    if h - 2 * dd <= 0 or b - 2 * dd <= 0:
        raise CalcError("Paspayı kesite sığmıyor", "Cover does not fit the section")
    gap = (b - 2 * dd) / (nx - 1) - dl
    if gap < max(dl, 25) * 0.999 or ((h - 2 * dd) / (ny - 1) - dl) < max(dl, 25) * 0.999:
        raise CalcError("Donatılar sığmıyor: net aralık Ø ve 25 mm'den küçük",
                        "Bars do not fit: clear spacing below Ø and 25 mm")
    Nd, Md = v["Nd"] * 1e3, abs(v["Md"]) * 1e6
    Ac = b * h
    Ast = sum(A for _y, A in layers)
    nbar = 2 * nx + 2 * (ny - 2)
    N0 = 0.85 * fcd * (Ac - Ast) + fyd * Ast
    T0 = -fyd * Ast
    if not T0 < Nd < N0:
        raise CalcError("Eksenel kuvvet kesitin eksenel taşıma gücünü aşıyor",
                        "Axial force exceeds the axial capacity of the section")
    # narinlik (TS 500 7.6)
    lk = v["lk"] * 1000
    lam = lk / (0.3 * h)
    braced = round(v["sway"]) == 1
    r12 = max(-1.0, min(1.0, v["r12"]))
    lam_lim = min(34 - 12 * r12, 40.0) if braced else 22.0
    Ic = b * h ** 3 / 12
    EI = 0.4 * cm["Ec"] * Ic / (1 + max(v["Rm"], 0.0))
    Nk = math.pi ** 2 * EI / lk ** 2
    mag = 1.0
    if lam > lam_lim and Nd > 0:
        Cm = max(0.6 + 0.4 * r12, 0.4) if braced else 1.0
        den = 1 - 1.3 * Nd / Nk
        if den <= 0:
            raise CalcError("Kolon burkulur: N_d ≥ N_k / 1,3 (kesiti büyütün ya da burkulma boyunu kısaltın)",
                            "Column buckles: N_d ≥ N_k / 1.3 (enlarge the section or shorten the length)")
        mag = max(1.0, Cm / den)
    Mmin = max(Nd, 0.0) * (15 + 0.03 * h)                          # en az dışmerkezlik
    Mdes = max(mag * Md, Mmin)
    c = solve_c(Nd, b, h, layers, cm, fyd)
    Mr = section_forces(c, b, h, layers, cm, fyd)[1]
    dsteel = h - dd
    cb = ECU * dsteel / (ECU + st["eyd"])
    Nb, Mb = section_forces(cb, b, h, layers, cm, fyd)
    util = Mdes / Mr if Mr > 0 else float("inf")
    inside = util <= 1
    status = (("tasarım noktası diyagramın içinde", "design point inside the diagram") if inside
              else ("tasarım noktası diyagramın DIŞINDA", "design point OUTSIDE the diagram"))
    return {"Ast": Ast, "sel": f"{nbar}Ø{dl}", "rho": Ast / Ac * 100, "N0": N0 / 1e3, "T0": T0 / 1e3,
            "Nb": Nb / 1e3, "Mb": Mb / 1e6, "nu": Nd / (cm["fck"] * Ac), "Nlim": 0.5 * cm["fck"] * Ac / 1e3,
            "lam": lam, "lam_lim": lam_lim, "Nk": Nk / 1e3, "mag": mag, "Mmin": Mmin / 1e6, "Mdes": Mdes / 1e6,
            "Mr": Mr / 1e6, "util": util, "status": status, "c": c, "fcd": fcd, "fyd": fyd, "nbar": nbar,
            "dd": dd}


RC_COLUMN = Calc(
    id="rc_column", module="civil",
    name=("Betonarme kolon: N–M etkileşimi", "RC column: N–M interaction"),
    desc=("Dikdörtgen kolonda eksenel yük + tek eksenli eğilme: gerinim uyumuyla karşılıklı etki (N–M) diyagramı "
          "(saf çekmeden saf basınca), dengeli nokta, N_d'deki moment taşıma gücü; donatı oranı %1–%4, eksenel yük "
          "sınırları (TS 500, TBDY), narinlik (λ = l_k / 0,3h) ve moment büyütme, en az dışmerkezlik 15 + 0,03h.",
          "Rectangular column under axial load + uniaxial bending: N–M interaction diagram by strain compatibility "
          "(pure tension to pure compression), balanced point, moment capacity at N_d; steel ratio 1–4 %, axial "
          "limits (TS 500, TBDY), slenderness (λ = l_k / 0.3h) with moment magnification, minimum eccentricity "
          "15 + 0.03h."),
    inputs=_mat_inputs(30, 420) + [
        In("b", "b", ("kesit genişliği (eğilme eksenine paralel)", "width (parallel to bending axis)"), "mm", 400,
           200, 3000, 0, 10),
        In("h", "h", ("kesit yüksekliği (eğilme doğrultusu)", "depth (bending direction)"), "mm", 500, 200, 3000, 0,
           10),
        In("cc", "c_c", ("net beton örtüsü", "clear cover"), "mm", 30, 10, 100, 0, 5),
        In("dst", "Ø_w", ("etriye çapı", "tie diameter"), "mm", 8, choices=STIRRUP_CHOICES),
        In("dl", "Ø", ("boyuna donatı çapı", "longitudinal bar diameter"), "mm", 18, choices=BAR_CHOICES),
        In("nx", "n_b", ("b yüzündeki donatı sayısı", "bars on the b face"), "", 3, 2, 12, 0, 1),
        In("ny", "n_h", ("h yüzündeki donatı sayısı", "bars on the h face"), "", 4, 2, 12, 0, 1),
        In("Nd", "N_d", ("tasarım eksenel kuvveti (basınç +)", "design axial force (compression +)"), "kN", 1800,
           -1e5, 1e6, 0, 50),
        In("Md", "M_d", ("tasarım momenti", "design moment"), "kN·m", 180, 0, 1e5, 1, 5),
        In("lk", "l_k", ("burkulma boyu", "effective length"), "m", 3.0, 0.1, 50, 2, 0.1),
        In("sway", "", ("yanal ötelenme", "sway"), "", 1, choices=BRACED),
        In("r12", "M₁/M₂", ("uç momentleri oranı (tek eğrilik +)", "end moment ratio (single curvature +)"), "",
           0.5, -1, 1, 2, 0.1, show=lambda v: round(v["sway"]) == 1),
        In("Rm", "R_m", ("kalıcı yük momenti oranı", "sustained moment ratio"), "", 0.6, 0, 1, 2, 0.1),
    ],
    outputs=[
        Out("sel", "", ("boyuna donatı", "longitudinal bars")),
        Out("Ast", "A_st", ("toplam donatı alanı", "total steel area"), "mm²"),
        Out("rho", "ρ_t", ("donatı oranı", "steel ratio"), "%", "A_st / A_c"),
        Out("N0", "N_0", ("saf basınç taşıma gücü", "pure compression capacity"), "kN",
            "0,85·f_cd·(A_c − A_st) + f_yd·A_st"),
        Out("T0", "N_t", ("saf çekme taşıma gücü", "pure tension capacity"), "kN", "−f_yd·A_st"),
        Out("Nb", "N_b", ("dengeli durum eksenel kuvveti", "balanced axial force"), "kN",
            "c_b = ε_cu·d / (ε_cu + ε_yd)"),
        Out("Mb", "M_b", ("dengeli durum momenti", "balanced moment"), "kN·m"),
        Out("nu", "N_d/(f_ck·A_c)", ("eksenel yük düzeyi", "axial load level"), ""),
        Out("Nlim", "N_maks", ("TS 500 eksenel yük sınırı", "TS 500 axial limit"), "kN", "0,5·f_ck·A_c"),
        Out("lam", "λ", ("narinlik", "slenderness"), "", "l_k / (0,3·h)"),
        Out("lam_lim", "λ_sınır", ("narinlik sınırı", "slenderness limit"), "",
            "önlenmiş: 34 − 12·M₁/M₂ ≤ 40; önlenmemiş: 22"),
        Out("Nk", "N_k", ("burkulma yükü", "buckling load"), "kN", "π²·0,4·E_c·I_c / ((1 + R_m)·l_k²)"),
        Out("mag", "β", ("moment büyütme katsayısı", "moment magnifier"), "", "C_m / (1 − 1,3·N_d/N_k) ≥ 1"),
        Out("Mmin", "M_min", ("en az dışmerkezlik momenti", "minimum eccentricity moment"), "kN·m",
            "N_d·(15 + 0,03·h)"),
        Out("Mdes", "M_tas", ("tasarım momenti (büyütülmüş)", "design moment (magnified)"), "kN·m",
            "max(β·M_d; M_min)"),
        Out("Mr", "M_r", ("N_d'de moment taşıma gücü", "moment capacity at N_d"), "kN·m", "N(c) = N_d"),
        Out("util", "M_tas/M_r", ("kullanım oranı", "utilisation"), "", "M_tas / M_r"),
        Out("status", "", ("sonuç", "result")),
    ],
    fn=_rc_column,
    refs=("TS 500 (2000) 7.1, 7.4, 7.6", "TBDY 2018 7.3", "Ersoy & Özcebe, Betonarme, Bölüm 6-7"),
)


# ================================================================ 4. tek doğrultuda döşeme
SUPPORT = ((1, ("tek açıklık, basit mesnetli", "single span, simply supported")),
           (2, ("kenar açıklık (bir ucu sürekli)", "end span (one end continuous)")),
           (3, ("iç açıklık (iki ucu sürekli)", "interior span (both ends continuous)")),
           (4, ("konsol", "cantilever")))
SLAB_COEF = {1: (1 / 8, 0.0), 2: (1 / 11, 1 / 10), 3: (1 / 16, 1 / 11), 4: (0.0, 1 / 2)}   # (açıklık, mesnet)
SLAB_HMIN = {1: 25, 2: 30, 3: 30, 4: 12}                        # h ≥ l_n / k (TS 500 11.2.1)
DIST_BAR = 8


def _slab_sel(As, dl, smax, tr_none):
    if As <= 0:
        return 0.0, tr_none, 0.0
    Ab = BAR_AREA[dl]
    s = min(_floor10(1000 * Ab / As), math.floor(smax / 10) * 10)
    s = max(s, 50.0)
    return s, f"Ø{dl}/{s:.0f}", 1000 * Ab / s


def _rc_slab(v):
    cm, st = concrete(v["conc"]), rebar(v["steel"])
    fcd, fyd = cm["fcd"], st["fyd"]
    ls, ll, h, cc = v["ls"], v["ll"], v["h"], v["cc"]
    dl = bar_of(v["dl"])
    sup = round(v["sup"])
    if ls <= 0 or ll <= 0:
        raise CalcError("Açıklıklar pozitif olmalı", "Spans must be positive")
    if ll < ls and sup != 4:
        raise CalcError("Uzun kenar kısa kenardan küçük olamaz", "The long side cannot be shorter than the short side")
    d = h - cc - dl / 2
    if d <= 0.4 * h:
        raise CalcError("Paspayı döşeme kalınlığına göre çok büyük", "Cover too large for the slab thickness")
    ratio = ll / ls
    one_way = sup == 4 or ratio > 2
    kind = (("tek doğrultuda çalışır", "one-way") if one_way
            else ("iki doğrultuda çalışır (l_u/l_k ≤ 2)", "two-way (l_l/l_s ≤ 2)"))
    hmin = max(80.0, ls * 1000 / SLAB_HMIN[sup])
    gk = RHO_RC * h / 1000 + v["g"]
    pd = 1.4 * gk + 1.6 * v["q"]
    cp, cn = SLAB_COEF[sup]
    Mpos, Mneg = cp * pd * ls ** 2, cn * pd * ls ** 2
    As_min = 0.002 * 1000 * d                                        # B420C / B500C: ρ ≥ 0,002
    smax = min(1.5 * h, 200.0)
    out = {}
    for tag, M in (("pos", Mpos), ("neg", Mneg)):
        if M > 0:
            a, As = _block_as(M * 1e6, 1000.0, d, cm, fyd)
            if a is None:
                raise CalcError("Döşeme kalınlığı yetersiz: basınç bölgesi taşımıyor",
                                "Slab too thin: compression zone fails")
            As = max(As, As_min)
        else:
            As = 0.0
        s, sel, Asp = _slab_sel(As, dl, smax, ("hesapça gerekmez", "not required"))
        Mr = 0.0
        if Asp > 0:
            ar = Asp * fyd / (0.85 * fcd * 1000)
            Mr = Asp * fyd * (d - ar / 2) / 1e6
        out[tag] = (As, s, sel, Asp, Mr)
    main_p = max(out["pos"][3], out["neg"][3])
    As_dist = main_p / 5
    sd, sel_dist, _ = _slab_sel(As_dist, DIST_BAR, 300.0, "")
    gov = "pos" if Mpos >= Mneg else "neg"
    Mg = max(Mpos, Mneg)
    util = max(Mpos / out["pos"][4] if out["pos"][4] else 0.0, Mneg / out["neg"][4] if out["neg"][4] else 0.0)
    return {"ratio": ratio, "kind": kind, "hmin": hmin, "d": d, "gk": gk, "pd": pd, "Mpos": Mpos, "Mneg": Mneg,
            "As_min": As_min, "s_max": smax, "As_pos": out["pos"][0], "sel_pos": out["pos"][2],
            "As_neg": out["neg"][0], "sel_neg": out["neg"][2], "As_dist": As_dist, "sel_dist": sel_dist,
            "Mr": out[gov][4], "util": util, "s_pos": out["pos"][1], "s_neg": out["neg"][1], "s_dist": sd,
            "Asp_pos": out["pos"][3], "Asp_neg": out["neg"][3], "Mg": Mg, "one_way": one_way}


RC_SLAB = Calc(
    id="rc_slab", module="civil",
    name=("Tek doğrultuda çalışan döşeme", "One-way slab"),
    desc=("Tek doğrultuda çalışan plak döşeme (TS 500 11.2): l_uzun / l_kısa > 2 denetimi, en az kalınlık "
          "(l_n/25, l_n/30, konsolda l_n/12; ≥ 80 mm), öz ağırlık + kaplama ile 1,4G + 1,6Q, moment katsayılarıyla "
          "açıklık ve mesnet momentleri, 1 m şerit için donatı, aralık sınırları (≤ 1,5h, ≤ 200 mm), dağıtma "
          "donatısı (≥ ana donatının 1/5'i, aralık ≤ 300 mm).",
          "One-way solid slab (TS 500 11.2): long / short > 2 check, minimum thickness (l_n/25, l_n/30, cantilever "
          "l_n/12; ≥ 80 mm), 1.4G + 1.6Q with self-weight and finishes, span and support moments from moment "
          "coefficients, reinforcement per 1 m strip, spacing limits (≤ 1.5h, ≤ 200 mm), distribution steel "
          "(≥ 1/5 of main steel, spacing ≤ 300 mm)."),
    inputs=_mat_inputs() + [
        In("sup", "", ("mesnet durumu", "support condition"), "", 2, choices=SUPPORT),
        In("ls", "l_k", ("kısa kenar (serbest açıklık)", "short span (clear)"), "m", 3.6, 0.5, 20, 2, 0.1),
        In("ll", "l_u", ("uzun kenar", "long side"), "m", 8.0, 0.5, 100, 2, 0.1),
        In("h", "h", ("döşeme kalınlığı", "slab thickness"), "mm", 130, 60, 500, 0, 10),
        In("cc", "c_c", ("net beton örtüsü", "clear cover"), "mm", 20, 10, 60, 0, 5),
        In("dl", "Ø", ("ana donatı çapı", "main bar diameter"), "mm", 10,
           choices=((8, "Ø8"), (10, "Ø10"), (12, "Ø12"), (14, "Ø14"), (16, "Ø16"))),
        In("g", "g_k", ("kaplama ve sıva yükü", "finishes load"), "kN/m²", 1.5, 0, 50, 2, 0.25),
        In("q", "q_k", ("hareketli yük", "live load"), "kN/m²", 2.0, 0, 50, 2, 0.5),
    ],
    outputs=[
        Out("ratio", "l_u/l_k", ("kenar oranı", "side ratio"), "", "> 2 ise tek doğrultu"),
        Out("kind", "", ("çalışma biçimi", "behaviour")),
        Out("hmin", "h_min", ("en az döşeme kalınlığı", "minimum thickness"), "mm", "max(l_n/25 | l_n/30 | l_n/12; 80)"),
        Out("d", "d", ("faydalı yükseklik", "effective depth"), "mm", "h − c_c − Ø/2"),
        Out("gk", "G", ("toplam sabit yük", "total dead load"), "kN/m²", "25·h + g_k"),
        Out("pd", "p_d", ("tasarım yükü", "design load"), "kN/m²", "1,4·G + 1,6·Q"),
        Out("Mpos", "M_açıklık", ("açıklık momenti", "span moment"), "kN·m/m", "p_d·l²/8 | /11 | /16"),
        Out("Mneg", "M_mesnet", ("mesnet momenti", "support moment"), "kN·m/m", "p_d·l²/10 | /11 | /2"),
        Out("As_min", "A_s,min", ("en az donatı", "minimum steel"), "mm²/m", "0,002·b·d"),
        Out("s_max", "s_maks", ("ana donatı en büyük aralığı", "maximum main bar spacing"), "mm", "min(1,5h; 200)"),
        Out("As_pos", "A_s,açıklık", ("açıklık donatısı (alt)", "span steel (bottom)"), "mm²/m"),
        Out("sel_pos", "", ("açıklık donatısı seçimi", "span bars")),
        Out("As_neg", "A_s,mesnet", ("mesnet donatısı (üst)", "support steel (top)"), "mm²/m"),
        Out("sel_neg", "", ("mesnet donatısı seçimi", "support bars")),
        Out("As_dist", "A_s,dağ", ("dağıtma donatısı", "distribution steel"), "mm²/m", "A_s,ana / 5"),
        Out("sel_dist", "", ("dağıtma donatısı seçimi", "distribution bars")),
        Out("Mr", "M_r", ("belirleyici kesitte taşıma gücü", "capacity at the governing section"), "kN·m/m"),
        Out("util", "M/M_r", ("kullanım oranı", "utilisation"), ""),
    ],
    fn=_rc_slab,
    refs=("TS 500 (2000) 11.1, 11.2", "TS 498 (yükler)", "Ersoy & Özcebe, Betonarme, Bölüm 12"),
)


# ================================================================ 5. beton karışım tasarımı
# ACI 211.1 Çizelge 6.3.4(a): 28 gün silindir ortalama dayanımı (MPa) → su / çimento oranı (havasız beton)
WC_TABLE = ((15, 0.79), (20, 0.69), (25, 0.61), (30, 0.54), (35, 0.47), (40, 0.42))
# ACI 211.1 Çizelge 6.3.3: karma suyu (kg/m³) — en büyük agrega tane boyutu (mm) × çökme satırı; sıkışmış hava %
W_DMAX = (9.5, 12.5, 19.0, 25.0, 37.5, 50.0)
W_ROWS = {1: (207, 199, 190, 179, 166, 154), 2: (228, 216, 205, 193, 181, 169), 4: (243, 228, 216, 202, 190, 178)}
AIR = (3.0, 2.5, 2.0, 1.5, 1.0, 0.5)
SLUMP = ((1, ("S1 (10–40 mm)", "S1 (10–40 mm)")), (2, ("S2 (50–90 mm)", "S2 (50–90 mm)")),
         (3, ("S3 (100–150 mm)", "S3 (100–150 mm)")), (4, ("S4 (160–210 mm)", "S4 (160–210 mm)")))
DMAX = ((8, "8 mm"), (11.2, "11,2 mm"), (16, "16 mm"), (22.4, "22,4 mm"), (31.5, "31,5 mm"))
# TS EN 206 Çizelge F.1: çevresel etki sınıfı → (ad, en büyük s/ç, en az çimento kg/m³, en düşük f_ck)
EXPOSURE = {1: ("XC1", 0.65, 260, 20), 2: ("XC2", 0.60, 280, 25), 3: ("XC3", 0.55, 280, 30), 4: ("XC4", 0.50, 300, 30),
            5: ("XD1", 0.55, 300, 30), 6: ("XS1", 0.50, 300, 30), 7: ("XF1", 0.55, 300, 30), 8: ("XA1", 0.55, 300, 30)}
EXPO_CHOICES = (
    (1, ("XC1 (kuru / sürekli ıslak)", "XC1 (dry / permanently wet)")),
    (2, ("XC2 (ıslak, nadiren kuru; temel)", "XC2 (wet, rarely dry; foundations)")),
    (3, ("XC3 (orta nem, dış korunaklı)", "XC3 (moderate humidity, sheltered)")),
    (4, ("XC4 (ıslanma – kuruma döngüsü)", "XC4 (cyclic wet and dry)")),
    (5, ("XD1 (klorür, orta nem)", "XD1 (chlorides, moderate humidity)")),
    (6, ("XS1 (deniz havası)", "XS1 (airborne sea salt)")),
    (7, ("XF1 (donma – çözülme, tuzsuz)", "XF1 (freeze–thaw, no de-icing salt)")),
    (8, ("XA1 (az zararlı kimyasal)", "XA1 (slightly aggressive chemicals)")))
# TS EN 1992-1-1 3.1.2: çimento sınıfına göre s katsayısı
CEMENT = ((1, ("R: CEM 42,5 R, 52,5 N / R (s = 0,20)", "R: CEM 42.5 R, 52.5 N / R (s = 0.20)")),
          (2, ("N: CEM 32,5 R, 42,5 N (s = 0,25)", "N: CEM 32.5 R, 42.5 N (s = 0.25)")),
          (3, ("S: CEM 32,5 N (s = 0,38)", "S: CEM 32.5 N (s = 0.38)")))
S_CEM = {1: 0.20, 2: 0.25, 3: 0.38}
SD_KNOWN = ((0, ("bilinmiyor (Δ = 8 MPa)", "unknown (Δ = 8 MPa)")), (1, ("biliniyor (Δ = 1,48·σ)", "known (Δ = 1.48·σ)")))


def wc_of_strength(f):
    """ACI 211.1 çizelgesinden doğrusal ara değer; 40 MPa üstünde Abrams (üstel) uzatma."""
    T = WC_TABLE
    if f >= T[-1][0]:
        (f1, w1), (f2, w2) = T[-2], T[-1]
        return w2 - (w1 - w2) * math.log(f / f2) / math.log(f2 / f1)
    if f <= T[0][0]:
        (f1, w1), (f2, w2) = T[0], T[1]
        return w1 + (w1 - w2) * (f1 - f) / (f2 - f1)
    for (f1, w1), (f2, w2) in zip(T, T[1:]):
        if f1 <= f <= f2:
            return w1 + (w2 - w1) * (f - f1) / (f2 - f1)
    return T[-1][1]


def _log_interp(xs, ys, x):
    lx = math.log(x)
    L = [math.log(t) for t in xs]
    if lx <= L[0]:
        k = 0
    elif lx >= L[-1]:
        k = len(xs) - 2
    else:
        k = next(i for i in range(len(xs) - 1) if L[i] <= lx <= L[i + 1])
    return ys[k] + (ys[k + 1] - ys[k]) * (lx - L[k]) / (L[k + 1] - L[k])


def mix_water(slump, dmax):
    """Karma suyu (kg/m³): S1 → 25–50 mm satırı, S2 → 75–100, S4 → 150–175, S3 ikisinin ortası."""
    s = round(slump)
    if s == 3:
        return (mix_water(2, dmax) + mix_water(4, dmax)) / 2
    return _log_interp(W_DMAX, W_ROWS[s], dmax)


def strength_gain(t, T, s):
    """TS EN 1992-1-1 3.1.2 (3.2) ve Ek B (B.10): sıcaklığa göre düzeltilmiş yaş t_T ve β_cc(t_T)."""
    tT = t * math.exp(13.65 - 4000 / (273 + T))
    return tT, math.exp(s * (1 - math.sqrt(28 / tT)))


def _concrete_mix(v):
    cm = concrete(v["conc"])
    fck = cm["fck"]
    known = round(v["sdk"]) == 1
    dfc = 1.48 * max(v["sd"], 3.0) if known else 8.0
    fcm = fck + dfc
    ex = EXPOSURE[min(max(round(v["expo"]), 1), 8)]
    wc_s = wc_of_strength(fcm)
    wc = min(wc_s, ex[1])
    if wc < 0.25:
        raise CalcError("Hedef dayanım için s/ç < 0,25: yöntemin dışında (yüksek dayanımlı beton)",
                        "w/c < 0.25 needed: outside the method (high-strength concrete)")
    W0 = mix_water(v["slump"], v["dmax"])
    W = W0 * (1 - v["wr"] / 100)
    air = _log_interp(W_DMAX, AIR, v["dmax"])
    C = max(W / wc, ex[2])
    rc, ra = v["rhoc"] * 1000, v["rhoa"] * 1000
    Vagg = 1 - W / 1000 - C / rc - air / 100
    if Vagg <= 0.4:
        raise CalcError("Agrega hacmi çok küçük: girdileri denetleyin", "Aggregate volume too small: check inputs")
    A = Vagg * ra
    Af = A * v["fine"] / 100
    s = S_CEM[round(v["cem"])]
    tT, bcc = strength_gain(v["t"], v["T"], s)
    kT = math.exp(13.65 - 4000 / (273 + v["T"]))
    t_fck = 28 / (1 - math.log(fck / fcm) / s) ** 2 / kT
    return {"dfc": dfc, "fcm": fcm, "wc_s": wc_s, "wc_max": ex[1], "wc": W / C, "cmin": ex[2], "W": W, "air": air,
            "C": C, "Vagg": Vagg * 1000, "A_fine": Af, "A_coarse": A - Af, "dens": W + C + A,
            "slump": SLUMP[round(v["slump"]) - 1][1], "tT": tT, "bcc": bcc, "fcm_t": bcc * fcm,
            "t_fck": t_fck, "fck_min": ex[3], "W0": W0, "s": s, "expo_name": ex[0]}


CONCRETE_MIX = Calc(
    id="concrete_mix", module="civil",
    name=("Beton karışım tasarımı", "Concrete mix design"),
    desc=("1 m³ beton için basitleştirilmiş karışım hesabı (TS 802 / ACI 211.1 mutlak hacim yöntemi): hedef "
          "dayanım f_cm = f_ck + Δ, dayanıma ve çevresel etki sınıfına (TS EN 206) göre su / çimento oranı, karma "
          "suyu (çökme sınıfı, en büyük tane), çimento, hava, ince ve iri agrega; dayanım gelişimi f_cm(t) = "
          "β_cc(t)·f_cm (TS EN 1992-1-1 3.1.2), kür sıcaklığına göre eşdeğer yaş.",
          "Simplified mix proportioning for 1 m³ (TS 802 / ACI 211.1 absolute volume method): target strength "
          "f_cm = f_ck + Δ, w/c from strength and exposure class (TS EN 206), mixing water (slump class, maximum "
          "aggregate size), cement, air, fine and coarse aggregate; strength development f_cm(t) = β_cc(t)·f_cm "
          "(TS EN 1992-1-1 3.1.2) with temperature-adjusted age."),
    inputs=[
        In("conc", "", ("beton sınıfı", "concrete class"), "", 25, choices=CONC_CHOICES),
        In("sdk", "", ("standart sapma", "standard deviation"), "", 0, choices=SD_KNOWN),
        In("sd", "σ", ("üretim standart sapması", "production standard deviation"), "MPa", 4.0, 1, 15, 1, 0.5,
           show=lambda v: round(v["sdk"]) == 1),
        In("expo", "", ("çevresel etki sınıfı", "exposure class"), "", 1, choices=EXPO_CHOICES),
        In("slump", "", ("kıvam (çökme) sınıfı", "consistence (slump) class"), "", 3, choices=SLUMP),
        In("dmax", "D_maks", ("en büyük agrega tane boyutu", "maximum aggregate size"), "mm", 22.4, choices=DMAX),
        In("wr", "", ("katkıyla su azaltımı", "water reduction by admixture"), "%", 0, 0, 35, 0, 1),
        In("fine", "", ("ince agrega oranı (0–4 mm)", "fine aggregate share (0–4 mm)"), "%", 42, 25, 60, 0, 1),
        In("rhoc", "ρ_ç", ("çimento özgül ağırlığı", "cement specific gravity"), "t/m³", 3.15, 2.5, 3.3, 2, 0.05),
        In("rhoa", "ρ_a", ("agrega özgül ağırlığı (DYK)", "aggregate specific gravity (SSD)"), "t/m³", 2.65, 2.0, 3.2,
           2, 0.05),
        In("cem", "", ("çimento sınıfı (dayanım gelişimi)", "cement class (strength gain)"), "", 2, choices=CEMENT),
        In("t", "t", ("beton yaşı", "concrete age"), "gün", 7, 1, 365, 0, 1),
        In("T", "T", ("ortalama kür sıcaklığı", "mean curing temperature"), "°C", 20, -5, 60, 0, 1),
    ],
    outputs=[
        Out("dfc", "Δ", ("dayanım payı", "strength margin"), "MPa", "8 ya da 1,48·σ"),
        Out("fcm", "f_cm", ("hedef ortalama dayanım", "target mean strength"), "MPa", "f_ck + Δ"),
        Out("wc_s", "(s/ç)_dayanım", ("dayanıma göre s/ç", "w/c for strength"), "", "ACI 211.1 Çizelge 6.3.4"),
        Out("wc_max", "(s/ç)_maks", ("çevresel etkiye göre en büyük s/ç", "max w/c for exposure"), "",
            "TS EN 206 Çizelge F.1"),
        Out("cmin", "Ç_min", ("en az çimento", "minimum cement"), "kg/m³", "TS EN 206 Çizelge F.1"),
        Out("W", "S", ("karma suyu", "mixing water"), "kg/m³", "ACI 211.1 Çizelge 6.3.3 · (1 − azaltım)"),
        Out("C", "Ç", ("çimento", "cement"), "kg/m³", "max(S / (s/ç); Ç_min)"),
        Out("wc", "s/ç", ("su / çimento oranı", "water / cement ratio"), "", "S / Ç"),
        Out("air", "", ("sıkışmış hava", "entrapped air"), "%"),
        Out("Vagg", "V_a", ("agrega mutlak hacmi", "aggregate absolute volume"), "L",
            "1000 − S/ρ_s − Ç/ρ_ç − hava"),
        Out("A_fine", "A_ince", ("ince agrega (DYK)", "fine aggregate (SSD)"), "kg/m³"),
        Out("A_coarse", "A_iri", ("iri agrega (DYK)", "coarse aggregate (SSD)"), "kg/m³"),
        Out("dens", "ρ_taze", ("taze beton birim hacim kütlesi", "fresh density"), "kg/m³", "S + Ç + A"),
        Out("slump", "", ("çökme aralığı", "slump range")),
        Out("bcc", "β_cc", ("dayanım gelişim katsayısı", "strength gain factor"), "",
            "exp(s·(1 − √(28/t_T))), t_T = t·exp(13,65 − 4000/(273 + T))"),
        Out("fcm_t", "f_cm(t)", ("t gündeki ortalama dayanım", "mean strength at age t"), "MPa", "β_cc·f_cm"),
        Out("t_fck", "t_fck", ("f_ck'ya ulaşma süresi", "time to reach f_ck"), "gün", "β_cc(t) = f_ck / f_cm"),
    ],
    fn=_concrete_mix,
    refs=("TS 802 (2016) Beton karışım tasarımı hesap esasları", "ACI 211.1-91 Çizelge 6.3.3, 6.3.4",
          "TS EN 206 Çizelge F.1", "TS EN 1992-1-1 3.1.2, Ek B"),
)


CALCS = [RC_BEAM, RC_SHEAR, RC_COLUMN, RC_SLAB, CONCRETE_MIX]


# ================================================================ uygunluk denetimleri
def _chk_beam(v, r):
    n = Notes()
    n.ge(("ρ / ρ_min", "ρ / ρ_min"), r["rho"] / r["rho_min"], 1.0)
    rho_net = r["rho"] - r["As2_p"] / (v["b"] * r["d"])
    n.le(("ρ − ρ'", "ρ − ρ'"), rho_net, 0.85 * r["rb"], warn=0)
    n.le(("ρ (TS 500, TBDY)", "ρ (TS 500, TBDY)"), r["rho"], 0.02, warn=0)
    n.le(("M_d / M_r", "M_d / M_r"), r["util"], 1.0, warn=0)
    if r["As2"] > 0:
        n.add(WARN, "Çift donatılı kesit: kesit yüksekliğini artırmak daha ekonomik ve sünek",
              "Doubly reinforced: a deeper section is more economical and ductile")
    if r["eps_s"] < r["eyd"]:
        n.add(BAD, "Donatı akmıyor (ε_s {}‰ < ε_yd {}‰): gevrek kırılma", "Steel does not yield (ε_s {}‰ < ε_yd {}‰)",
              r["eps_s"], r["eyd"])
    else:
        n.add(OK, "Donatı akıyor: ε_s {}‰ ≥ ε_yd {}‰ (sünek kırılma)", "Steel yields: ε_s {}‰ ≥ ε_yd {}‰ (ductile)",
              r["eps_s"], r["eyd"])
    smin = max(bar_of(v["dl"]), 25)
    if r["s_cl"] < smin:
        n.add(BAD, "Net donatı aralığı {} mm < {} mm", "Clear spacing {} mm < {} mm", r["s_cl"], smin)
    elif r["nlay"] > 1:
        n.add(WARN, "Donatı iki sıra: ikinci sıra d'yi azaltır (M_r'de hesaba katıldı)",
              "Bars in two layers: the second layer reduces d (included in M_r)")
    if v["cc"] < 25:
        n.add(WARN, "Net beton örtüsü {} mm < 25 mm (TS 500 kiriş)", "Clear cover {} mm < 25 mm (TS 500 beams)", v["cc"])
    if v["b"] < 250 or v["h"] < 300 or v["h"] > 3.5 * v["b"]:
        n.add(WARN, "TBDY 7.4.1: b_w ≥ 250 mm, h ≥ 300 mm, h ≤ 3,5·b_w olmalı",
              "TBDY 7.4.1: b_w ≥ 250 mm, h ≥ 300 mm, h ≤ 3.5·b_w")
    return n


def _chk_shear(v, r):
    n = Notes()
    Vd = v["Vd"]
    n.le(("V_d / V_maks (TS 500)", "V_d / V_max (TS 500)"), Vd / r["Vmax"], 1.0, warn=0,
         hint=(": kesit büyütülmeli", ": enlarge the section"))
    n.le(("V_d / V_e,maks (TBDY)", "V_d / V_e,max (TBDY)"), Vd / r["Ve"], 1.0, warn=0)
    n.le(("V_d / V_r", "V_d / V_r"), r["util"], 1.0, warn=0)
    if Vd <= r["Vcr"]:
        n.add(OK, "V_d ≤ V_cr: hesap etriyesi gerekmez, en az etriye konur",
              "V_d ≤ V_cr: only minimum stirrups are required")
    if r["s_calc"] < 50:
        n.add(BAD, "Gerekli etriye aralığı {} mm < 50 mm: çapı ya da kol sayısını artırın",
              "Required spacing {} mm < 50 mm: increase diameter or legs", r["s_calc"])
    if v["b"] > 400 and r["legs"] < 3:
        n.add(WARN, "Geniş kiriş (b_w > 400 mm): çiroz ya da dört kollu etriye önerilir",
              "Wide beam (b_w > 400 mm): cross-ties / four-leg stirrups recommended")
    n.add(OK, "Sarılma bölgesi: kolon yüzünden 50 mm'de ilk etriye, {} boyunca {}",
          "Confinement zone: first stirrup 50 mm from the face, {} over {}", r["st_conf"], f"{r['l_conf']:.0f} mm")
    return n


def _chk_column(v, r):
    n = Notes()
    rho = r["rho"]
    if rho < 1.0:
        n.add(BAD, "Donatı oranı %{} < %1 (TS 500, TBDY)", "Steel ratio {} % < 1 %", rho)
    elif rho > 4.0:
        n.add(BAD, "Donatı oranı %{} > %4 (TS 500, TBDY)", "Steel ratio {} % > 4 %", rho)
    else:
        n.add(OK, "Donatı oranı %1 ≤ %{} ≤ %4", "Steel ratio 1 % ≤ {} % ≤ 4 %", rho)
    n.le(("M_tas / M_r", "M_des / M_r"), r["util"], 1.0, warn=0)
    n.le(("N_d / (f_ck·A_c) (TS 500)", "N_d / (f_ck·A_c) (TS 500)"), r["nu"], 0.5, warn=0)
    if r["nu"] > 0.4:
        n.add(WARN, "N_d > 0,40·f_ck·A_c: TBDY 2018 7.3.1.2 sınırı aşıldı (deprem bölgesi)",
              "N_d > 0.40·f_ck·A_c: TBDY 2018 7.3.1.2 limit exceeded")
    if r["lam"] > 100:
        n.add(BAD, "Narinlik λ = {} > 100: TS 500'e göre izin verilmez", "Slenderness λ = {} > 100: not permitted",
              r["lam"])
    elif r["lam"] > r["lam_lim"]:
        n.add(WARN, "Narin kolon (λ = {} > {}): moment büyütme β = {}", "Slender column (λ = {} > {}): β = {}",
              r["lam"], r["lam_lim"], r["mag"])
    else:
        n.add(OK, "Narinlik etkisi ihmal edilebilir (λ = {} ≤ {})", "Slenderness negligible (λ = {} ≤ {})",
              r["lam"], r["lam_lim"])
    if min(v["b"], v["h"]) < 300 or v["b"] * v["h"] < 75000:
        n.add(WARN, "TBDY 7.3.1.1: kısa kenar ≥ 300 mm ve A_c ≥ 75 000 mm² olmalı",
              "TBDY 7.3.1.1: short side ≥ 300 mm and A_c ≥ 75 000 mm²")
    return n


def _chk_slab(v, r):
    n = Notes()
    if not r["one_way"]:
        n.add(WARN, "l_u / l_k = {} ≤ 2: döşeme iki doğrultuda çalışır (TS 500 11.4 ile hesaplanmalı)",
              "l_l / l_s = {} ≤ 2: two-way slab (design per TS 500 11.4)", r["ratio"])
    else:
        n.add(OK, "Tek doğrultuda çalışan döşeme (l_u / l_k = {})", "One-way slab (l_l / l_s = {})", r["ratio"])
    n.ge(("h [mm]", "h [mm]"), v["h"], r["hmin"], hint=(" (TS 500 en az kalınlık)", " (TS 500 minimum)"))
    n.le(("M / M_r", "M / M_r"), r["util"], 1.0, warn=0)
    for s, tr, en in ((r["s_pos"], "Açıklık", "Span"), (r["s_neg"], "Mesnet", "Support")):
        if s and s < 80:
            n.add(WARN, tr + " donatısı çok sık ({} mm): daha büyük çap seçin",
                  en + " bars too dense ({} mm): use a larger diameter", s)
    if r["s_dist"] > 300:
        n.add(BAD, "Dağıtma donatısı aralığı > 300 mm", "Distribution spacing > 300 mm")
    if v["cc"] < 15:
        n.add(WARN, "Net beton örtüsü {} mm < 15 mm (TS 500 döşeme)", "Clear cover {} mm < 15 mm (TS 500 slabs)", v["cc"])
    return n


def _chk_mix(v, r):
    n = Notes()
    fck = concrete(v["conc"])["fck"]
    if fck < r["fck_min"]:
        n.add(BAD, "{} için en düşük sınıf C{}: seçilen sınıf yetersiz (TS EN 206 F.1)",
              "{} requires at least C{}: class too low (TS EN 206 F.1)", r["expo_name"], r["fck_min"])
    else:
        n.add(OK, "Çevresel etki {}: sınıf ≥ C{}", "Exposure {}: class ≥ C{}", r["expo_name"], r["fck_min"])
    if r["wc_s"] > r["wc_max"]:
        n.add(OK, "s/ç dayanıklılık şartıyla belirlendi ({} ≤ {})", "w/c governed by durability ({} ≤ {})",
              r["wc"], r["wc_max"])
    if r["C"] > 450:
        n.add(WARN, "Çimento {} kg/m³ > 450: hidratasyon ısısı ve rötre yüksek; katkı / mineral katkı düşünün",
              "Cement {} kg/m³ > 450: high heat and shrinkage; consider admixtures", r["C"])
    if round(v["slump"]) >= 4 and v["wr"] < 10:
        n.add(WARN, "S4 kıvam için akışkanlaştırıcı katkı önerilir (su azaltımı ≥ %10)",
              "S4 consistence: superplasticiser recommended (water reduction ≥ 10 %)")
    if v["T"] < 5:
        n.add(WARN, "Kür sıcaklığı {} °C < 5 °C: soğuk hava betonu önlemleri (TS 1248)",
              "Curing temperature {} °C < 5 °C: cold-weather measures", v["T"])
    if r["fcm_t"] < 0.7 * fck and v["t"] <= 28:
        n.add(WARN, "f_cm(t) = {} MPa < 0,7·f_ck: kalıp alma / yükleme için erken", "f_cm(t) = {} MPa < 0.7·f_ck: "
              "too early to strip / load", r["fcm_t"])
    return n


CHECKS = {"rc_beam": _chk_beam, "rc_shear": _chk_shear, "rc_column": _chk_column, "rc_slab": _chk_slab,
          "concrete_mix": _chk_mix}

# ================================================================ form bölümleri
MAT = ("Malzeme", "Material")
GEO = ("Kesit", "Section")
REINF = ("Donatı", "Reinforcement")
LOAD = ("Yükler", "Loads")
GROUPS = {
    "rc_beam": {"in": [(MAT, "conc"), (GEO, "b"), (LOAD, "Md")],
                "out": [(("Malzeme ve kesit", "Material and section"), "d"),
                        (("Gerilme bloğu", "Stress block"), "a"), (REINF, "As"),
                        (("Taşıma gücü", "Capacity"), "Mr")]},
    "rc_shear": {"in": [(MAT, "conc"), (GEO, "b"), (REINF, "dl"), (LOAD, "Vd")],
                 "out": [(("Kesme dayanımları", "Shear strengths"), "d"), (("Etriye", "Stirrups"), "Asw_req"),
                         (("Taşıma gücü", "Capacity"), "Vr")]},
    "rc_column": {"in": [(MAT, "conc"), (GEO, "b"), (REINF, "dst"), (LOAD, "Nd"), (("Narinlik", "Slenderness"), "lk")],
                  "out": [(REINF, "sel"), (("N–M diyagramı", "N–M diagram"), "N0"),
                          (("Narinlik", "Slenderness"), "lam"), (("Taşıma gücü", "Capacity"), "Mdes")]},
    "rc_slab": {"in": [(MAT, "conc"), (("Geometri", "Geometry"), "sup"), (LOAD, "g")],
                "out": [(("Geometri", "Geometry"), "ratio"), (LOAD, "gk"), (REINF, "As_min"),
                        (("Taşıma gücü", "Capacity"), "Mr")]},
    "concrete_mix": {"in": [(("Dayanım ve dayanıklılık", "Strength and durability"), "conc"),
                            (("Kıvam ve agrega", "Workability and aggregate"), "slump"),
                            (("Dayanım gelişimi", "Strength development"), "cem")],
                     "out": [(("Hedef dayanım", "Target strength"), "dfc"), (("1 m³ karışım", "1 m³ mix"), "W"),
                             (("Dayanım gelişimi", "Strength development"), "bcc")]},
}

# ================================================================ doğrulama örnekleri
# Beklenen değerler modül çağrılmadan, ayrı betikte kitap formülleriyle (TS 500, Ersoy & Özcebe yöntemi; ACI 211.1
# çizelgeleri; TS EN 1992-1-1 (3.2), (B.10)) elle hesaplandı.
_HAND = "Elle hesap: "
CASES = [
    Case("rc_beam", ("C25 / B420C, 300 × 500, M_d = 120 kN·m (tek donatılı)",
                     "C25 / B420C, 300 × 500, M_d = 120 kN·m (singly reinforced)"),
         {}, {"d": 454, "a": 67.1597, "c": 79.0114, "As": 781.531, "rho_max": 0.017421, "rho_min": 0.002629,
              "As_p": 804.248, "Mr": 123.2013},
         0.001, _HAND + "TS 500 7.1, M_d = 0,85·f_cd·b·a·(d − a/2); 4Ø16 ile M_r = A_s·f_yd·(d − a/2)"),
    Case("rc_beam", ("C30 / B500C, 250 × 450, M_d = 260 kN·m (çift donatılı)",
                     "C30 / B500C, 250 × 450, M_d = 260 kN·m (doubly reinforced)"),
         {"conc": 30, "steel": 500, "b": 250, "h": 450, "cc": 25, "dst": 10, "dl": 20, "Md": 260},
         {"d": 405, "a": 163.6779, "As": 1824.835, "As2": 234.034, "rho_max": 0.015802},
         0.001, _HAND + "Ersoy & Özcebe çift donatı yöntemi: A_s1 = 0,85ρ_b·b·d, ΔM = M_d − M_1"),
    Case("rc_beam", ("Küçük moment: en az donatı belirleyici", "Small moment: minimum steel governs"),
         {"conc": 20, "b": 250, "h": 400, "cc": 25, "dl": 12, "Md": 25},
         {"d": 361, "As": 210.870, "rho_min": 0.002337},
         0.001, _HAND + "ρ_min = 0,8·f_ctd / f_yd (TS 500 7.3)"),
    Case("rc_shear", ("C25 / B420C, 300 × 500, V_d = 150 kN", "C25 / B420C, 300 × 500, V_d = 150 kN"),
         {}, {"Vcr": 106.236, "Vc": 84.9888, "Vmax": 499.4, "Asw_req": 392.086, "Asw_min": 295.714,
              "s_calc": 256.401, "s_max": 227, "s_mid": 220, "s_conf": 120, "Vr": 160.7566},
         0.001, _HAND + "TS 500 8.1.3–8.1.5, TBDY 2018 7.4.4"),
    Case("rc_shear", ("C30, 400 × 600, V_d = 420 kN, N_d = 500 kN", "C30, 400 × 600, V_d = 420 kN, N_d = 500 kN"),
         {"conc": 30, "b": 400, "h": 600, "dst": 10, "dl": 20, "Vd": 420, "Nd": 500},
         {"Vcr": 207.5486, "Vc": 166.0389, "Vmax": 968, "Asw_req": 1264.309, "s_calc": 124.242, "s_mid": 120,
          "Vr": 428.9765},
         0.001, _HAND + "V_cr = 0,65·f_ctd·b_w·d·(1 + 0,07·N_d/A_c)"),
    Case("rc_shear", ("Düşük kesme: en az etriye", "Low shear: minimum stirrups"), {"Vd": 60},
         {"Asw_req": 295.714, "s_calc": 339.960, "s_mid": 220},
         0.001, _HAND + "(A_sw/s)_min = 0,3·f_ctd·b_w / f_ywd"),
    Case("rc_column", ("C30 / B420C, 400 × 400, 6Ø20 iki yüzde, N_d = 1200 kN",
                       "C30 / B420C, 400 × 400, 6Ø20 on two faces, N_d = 1200 kN"),
         {"conc": 30, "b": 400, "h": 400, "dl": 20, "nx": 3, "ny": 2, "Nd": 1200, "Md": 150},
         {"Ast": 1884.956, "N0": 3376.3743, "T0": -688.4186, "Nb": 1204.067, "Mb": 236.7649, "Mr": 236.68},
         0.001, _HAND + "gerinim uyumu, iki sıra donatı (dengeli durum c_b = 600d/(600 + f_yd))"),
    Case("rc_column", ("C25 / B500C, 300 × 600, 8Ø22, N_d = 500 kN", "C25 / B500C, 300 × 600, 8Ø22, N_d = 500 kN"),
         {"conc": 25, "steel": 500, "b": 300, "h": 600, "cc": 25, "dst": 10, "dl": 22, "nx": 4, "ny": 2,
          "Nd": 500, "Md": 300},
         {"Ast": 3041.062, "N0": 3829.119, "T0": -1322.2007, "Nb": 1138.8913, "Mb": 520.0734, "Mr": 452.7736},
         0.001, _HAND + "gerinim uyumu, iki sıra donatı"),
    Case("rc_slab", ("Kenar açıklık 3,6 m, h = 130 mm, g = 1,5, q = 2 kN/m²",
                     "End span 3.6 m, h = 130 mm, g = 1.5, q = 2 kN/m²"),
         {}, {"hmin": 120, "d": 105, "gk": 4.75, "pd": 9.85, "Mpos": 11.6051, "Mneg": 12.7656, "As_pos": 314.792,
              "As_neg": 347.734, "As_min": 210},
         0.001, _HAND + "TS 500 11.2; M = p_d·l²/11 ve p_d·l²/10"),
    Case("rc_slab", ("Basit mesnetli 3,0 m, C30 / B500C", "Simply supported 3.0 m, C30 / B500C"),
         {"conc": 30, "steel": 500, "sup": 1, "ls": 3.0, "ll": 7.5, "h": 120, "cc": 15, "dl": 8, "g": 2.0, "q": 3.5},
         {"hmin": 120, "pd": 12.6, "Mpos": 14.175, "As_pos": 337.193},
         0.001, _HAND + "M = p_d·l²/8"),
    Case("rc_slab", ("Konsol 1,5 m, q = 5 kN/m²", "Cantilever 1.5 m, q = 5 kN/m²"),
         {"sup": 4, "ls": 1.5, "ll": 6.0, "h": 150, "dl": 12, "q": 5.0},
         {"hmin": 125, "pd": 15.35, "Mneg": 17.2688, "As_neg": 397.765},
         0.001, _HAND + "M = p_d·l²/2, h ≥ l/12"),
    Case("concrete_mix", ("C25/30, XC1, S3, D_maks 22,4 mm, 7 gün", "C25/30, XC1, S3, D_max 22.4 mm, 7 days"),
         {}, {"fcm": 33, "wc_s": 0.498, "W": 202.7019, "C": 407.032, "air": 1.7001, "Vagg": 651.081,
              "A_fine": 724.653, "A_coarse": 1000.711, "bcc": 0.778435, "fcm_t": 25.6884},
         0.001, _HAND + "ACI 211.1 Çizelge 6.3.3 / 6.3.4 ara değer, mutlak hacim; β_cc = exp(0,25(1 − √(28/t)))"),
    Case("concrete_mix", ("C30/37, σ = 5 MPa, XC4, S2, D_maks 31,5 mm, %10 katkı, 3 gün / 10 °C",
                          "C30/37, σ = 5 MPa, XC4, S2, D_max 31.5 mm, 10 % admixture, 3 days / 10 °C"),
         {"conc": 30, "sdk": 1, "sd": 5, "expo": 4, "slump": 2, "dmax": 31.5, "wr": 10, "cem": 1, "t": 3, "T": 10},
         {"fcm": 37.4, "wc_s": 0.446, "W": 167.5441, "C": 375.659, "Vagg": 701.049, "A_fine": 780.267,
          "bcc": 0.56079, "fcm_t": 20.9736, "t_fck": 10.2816},
         0.001, _HAND + "f_cm = f_ck + 1,48σ; TS EN 1992-1-1 (B.10) sıcaklık düzeltmeli yaş"),
    Case("concrete_mix", ("C40/50, XS1, S1, D_maks 16 mm (Abrams uzatması)", "C40/50, XS1, S1, D_max 16 mm (Abrams extension)"),
         {"conc": 40, "expo": 6, "slump": 1, "dmax": 16},
         {"fcm": 48, "wc_s": 0.35173, "W": 193.6938, "C": 550.688},
         0.001, _HAND + "40 MPa üstünde s/ç = 0,42 − 0,05·ln(f/40)/ln(40/35)"),
    Case("concrete_mix", ("Dayanım gelişimi: CEM 42,5 N, 7 gün (β_cc = e^(−0,25))", "Strength gain: CEM 42.5 N, 7 days"),
         {"T": 20.0}, {"bcc": 0.778435},
         0.001, "TS EN 1992-1-1 (3.2): s = 0,25, t = 7 gün → β_cc ≈ 0,779"),
]
