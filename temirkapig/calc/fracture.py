"""Kırılma mekaniği: gerilme şiddet faktörü, kritik çatlak, sızıntı-kırılma öncesi, çatlak ilerlemesi (module="fracture").

Doğrusal elastik kırılma mekaniği (LEFM). K_I = σ·√(π·a)·Y; Y(a/W) Tada–Paris–Irwin el kitabının kapalı formülleri,
SENB / CT için ASTM E399 f(a/W), yüzey çatlağı Newman–Raju (1981) bağıntıları. Plastik çökme (L_r) basit limit yükleri:
merkez çatlakta net kesit, kenar çatlakta ve CT'de dışmerkez çekme (Anderson, Ek A9 limit yükleri; 1,072 kısıt katsayısı
güvenli yanda alınmamıştır), yüzey çatlağında BS 7910 Ek P yerel çökme bağıntısı. Hasar değerlendirme diyagramı
BS 7910 Seçenek 1 (L_r,max = 1, R_m kullanılmadığı için güvenli yanda).

Malzeme tablosu oda sıcaklığı değerleridir (Callister, Materials Science and Engineering, Tablo 8.1; Dowling, Mechanical
Behavior of Materials, Tablo 8.1). Dökme demir değerleri aralık ortası, temsilidir (ASM Handbook Vol. 1). Gerçek
değerlendirmede malzemenin sertifikalı / deneyle bulunmuş K_IC değeri kullanılmalıdır."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

# malzeme: (ad, K_IC MPa√m, R_e MPa, kaynak)
MATS = {
    1: (("C40 / AISI 1040 karbon çeliği", "C40 / AISI 1040 carbon steel"), 54.0, 260.0, "Callister T8.1"),
    2: (("AISI 1144 otomat çeliği", "AISI 1144 free-cutting steel"), 66.0, 540.0, "Dowling T8.1"),
    3: (("25CrMo4 / AISI 4130 ıslah çeliği", "25CrMo4 / AISI 4130 Q&T steel"), 110.0, 1090.0, "Dowling T8.1"),
    4: (("34CrNiMo6 / AISI 4340, 425 °C menevişli", "34CrNiMo6 / AISI 4340, tempered 425 °C"), 87.4, 1420.0,
        "Callister T8.1"),
    5: (("34CrNiMo6 / AISI 4340, 260 °C menevişli", "34CrNiMo6 / AISI 4340, tempered 260 °C"), 50.0, 1640.0,
        "Callister T8.1"),
    6: (("ASTM A517-F yüksek dayanımlı levha çeliği", "ASTM A517-F high-strength plate steel"), 187.0, 760.0,
        "Dowling T8.1"),
    7: (("Al 2024-T3 alüminyum alaşımı", "Al 2024-T3 aluminium alloy"), 44.0, 345.0, "Callister T8.1"),
    8: (("Al 7075-T651 alüminyum alaşımı", "Al 7075-T651 aluminium alloy"), 24.0, 495.0, "Callister T8.1"),
    9: (("Ti-6Al-4V titanyum alaşımı", "Ti-6Al-4V titanium alloy"), 55.0, 910.0, "Callister T8.1"),
    10: (("EN-GJS-400-15 küresel grafitli dökme demir (temsili)", "EN-GJS-400-15 ductile iron (typical)"), 30.0, 250.0,
         "ASM Vol. 1"),
    11: (("EN-GJL-250 lamel grafitli dökme demir (temsili, R_p0,1)", "EN-GJL-250 grey iron (typical, R_p0.1)"), 15.0,
         165.0, "ASM Vol. 1"),
    12: (("özel (K_IC ve R_e elle)", "custom (K_IC and R_e by hand)"), None, None, ""),
}
MAT_CHOICES = tuple((k, m[0]) for k, m in MATS.items())
CUSTOM = 12

ANDERSON = "Anderson, T. L.: Fracture Mechanics, Fundamentals and Applications (bölüm 2, 9; Ek A9 limit yükleri)"
TADA = "Tada, H., Paris, P. C., Irwin, G. R.: The Stress Analysis of Cracks Handbook (merkez ve kenar çatlaklı levha)"
E399 = "ASTM E399: Linear-Elastic Plane-Strain Fracture Toughness K_IC of Metallic Materials (SENB, CT f(a/W))"
NEWMAN = "Newman, J. C., Raju, I. S.: An empirical stress-intensity factor equation for the surface crack (EFM 15, 1981)"
BS7910 = "BS 7910: Guide to methods for assessing the acceptability of flaws in metallic structures (Seçenek 1 FAD)"
DOWLING = "Dowling, N. E.: Mechanical Behavior of Materials (bölüm 8, 11; Tablo 8.1, 11.2)"
CALLISTER = "Callister, W. D.: Materials Science and Engineering (Tablo 8.1 K_IC ve R_e)"
BARSOM = "Barsom, J. M., Rolfe, S. T.: Fracture and Fatigue Control in Structures (çeliklerde Paris sabitleri, ΔK_eş)"
BROEK = "Broek, D.: Elementary Engineering Fracture Mechanics (hasar toleransı, artık dayanım)"
KIEFNER = "Kiefner, J. F. vd.: Failure stress levels of flaws in pressurized cylinders (ASTM STP 536, Folias M katsayısı)"


def mat_inputs(default=4, kic=60.0, re=500.0):
    custom = lambda v: round(v["mat"]) == CUSTOM  # noqa: E731
    return [
        In("mat", "", ("malzeme", "material"), "", default, choices=MAT_CHOICES),
        In("KICu", "K_IC", ("kırılma tokluğu", "fracture toughness"), "MPa√m", kic, 1, 500, 1, 5, show=custom),
        In("Reu", "R_e", ("akma dayanımı", "yield strength"), "MPa", re, 10, 3000, 0, 10, show=custom),
    ]


def material(v):
    m = MATS.get(round(v["mat"]), MATS[CUSTOM])
    kic, re = (v["KICu"], v["Reu"]) if m[1] is None else (m[1], m[2])
    if kic <= 0 or re <= 0:
        raise CalcError("K_IC ve R_e pozitif olmalı", "K_IC and R_e must be positive")
    return kic, re


# ================================================================ geometri katsayıları
def y_center(a, W):
    """Merkez çatlaklı levha (çatlak boyu 2a, genişlik W), Tada: K = σ√(πa)·Y."""
    x = 2 * a / W
    return (1 - 0.025 * x ** 2 + 0.06 * x ** 4) * math.sqrt(1 / math.cos(math.pi * x / 2))


def y_edge(a, W):
    """Tek kenar çatlaklı levha (SENT, uçlar dönmeye serbest), Tada: K = σ√(πa)·Y; a/W → 0'da 1,122."""
    x = a / W
    if x < 1e-6:
        return 1.1215
    h = math.pi * x / 2
    return math.sqrt(math.tan(h) / h) * (0.752 + 2.02 * x + 0.37 * (1 - math.sin(h)) ** 3) / math.cos(h)


def f_senb(x):
    """Üç nokta eğme numunesi, S/W = 4 (ASTM E399): K = P·S/(B·W^1,5)·f(a/W)."""
    return 3 * math.sqrt(x) * (1.99 - x * (1 - x) * (2.15 - 3.93 * x + 2.7 * x * x)) / (2 * (1 + 2 * x) * (1 - x) ** 1.5)


def f_ct(x):
    """Kompakt çekme numunesi (ASTM E399): K = P/(B·√W)·f(a/W), 0,2 ≤ a/W ≤ 1."""
    return (2 + x) / (1 - x) ** 1.5 * (0.886 + 4.64 * x - 13.32 * x ** 2 + 14.72 * x ** 3 - 5.6 * x ** 4)


def y_surface(a, c, t, W):
    """Yarı eliptik yüzey çatlağı, çekme (Newman–Raju 1981, a/c ≤ 1). (Y derin nokta, Y yüzey noktası); K = σ√(πa)·Y.
    W levha genişliği (Newman–Raju b = W/2), t kalınlık."""
    q = a / c
    Q = 1 + 1.464 * q ** 1.65
    M1 = 1.13 - 0.09 * q
    M2 = -0.54 + 0.89 / (0.2 + q)
    M3 = 0.5 - 1 / (0.65 + q) + 14 * (1 - q) ** 24
    at = a / t
    Mb = M1 + M2 * at ** 2 + M3 * at ** 4
    fw = math.sqrt(1 / math.cos(math.pi * c / W * math.sqrt(at)))
    deep = Mb * fw / math.sqrt(Q)
    surf = Mb * (1.1 + 0.35 * at ** 2) * math.sqrt(q) * fw / math.sqrt(Q)
    return deep, surf


def _eta(e, b):
    """Dikdörtgen bağın dışmerkez çekme limit yükü oranı: (N/N_p)² + M/M_p = 1, M = N·e → N/N_p."""
    k = 2 * e / b
    return math.sqrt(k * k + 1) - k


def fad(lr):
    """BS 7910 Seçenek 1 hasar değerlendirme eğrisi (L_r ≤ 1)."""
    return (1 + 0.5 * lr * lr) ** -0.5 * (0.3 + 0.7 * math.exp(-0.6 * lr ** 6))


def fad_factor(kr, lr, lr_max=1.0):
    """Yük katsayısı F: (F·L_r, F·K_r) FAD eğrisinin üstünde. (F, kontrol eden: 'frac' / 'col')."""
    if kr <= 0 and lr <= 0:
        return float("inf"), "col"
    top = lr_max / lr if lr > 0 else 1e6
    if kr <= 0 or fad(lr_max) >= top * kr:
        return top, "col"
    lo, hi = 0.0, top
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if fad(mid * lr) >= mid * kr:
            lo = mid
        else:
            hi = mid
    return lo, "frac"


GOV = {"frac": ("kırılma (K_r)", "fracture (K_r)"), "col": ("plastik çökme (L_r)", "plastic collapse (L_r)")}


# ================================================================ 1. gerilme şiddet faktörü
SIF_GEOMS = ((1, ("merkez çatlaklı levha (CCT)", "centre-cracked plate (CCT)")),
             (2, ("kenar çatlaklı levha (SENT)", "single-edge-cracked plate (SENT)")),
             (3, ("üç nokta eğme numunesi (SENB, S = 4W)", "three-point bend specimen (SENB, S = 4W)")),
             (4, ("kompakt çekme numunesi (CT)", "compact tension specimen (CT)")),
             (5, ("yarı eliptik yüzey çatlağı (levha)", "semi-elliptical surface crack (plate)")))


def _g(*gs):
    return lambda v: round(v["geom"]) in gs


def _sif(v):
    g = round(v["geom"])
    W, B, a, c = v["W"], v["B"], v["a"], v["c"]
    if W <= 0 or B <= 0 or a <= 0:
        raise CalcError("W, B ve a pozitif olmalı", "W, B and a must be positive")
    kic, re = material(v)
    Wm, Bm, am = W / 1000, B / 1000, a / 1000
    sig, P = v["sig"], v["Fin"] / 1000                    # MPa, MN
    kd = ks = None
    if g == 1:
        if 2 * a >= 0.9 * W:
            raise CalcError("Merkez çatlakta 2a < 0,9·W olmalı", "Centre crack requires 2a < 0.9·W")
        Y = y_center(a, W)
        K = sig * math.sqrt(math.pi * am) * Y
        F = sig * W * B / 1000
        lr = sig / (re * (1 - 2 * a / W))
    elif g == 2:
        if a >= 0.9 * W:
            raise CalcError("Kenar çatlakta a < 0,9·W olmalı", "Edge crack requires a < 0.9·W")
        Y = y_edge(a, W)
        K = sig * math.sqrt(math.pi * am) * Y
        F = sig * W * B / 1000
        b = W - a
        lr = sig * W / (re * b * _eta(a / 2, b))
    elif g == 3:
        x = a / W
        if x >= 0.9:
            raise CalcError("SENB'de a/W < 0,9 olmalı", "SENB requires a/W < 0.9")
        S = 4 * Wm
        Y = f_senb(x)
        K = P * S / (Bm * Wm ** 1.5) * Y
        F = P * 1000
        b = Wm - am
        lr = P / (re * Bm * b * b / S)
    elif g == 4:
        x = a / W
        if not 0.2 <= x < 0.9:
            raise CalcError("CT bağıntısı 0,2 ≤ a/W < 0,9 aralığında geçerli", "CT formula valid for 0.2 ≤ a/W < 0.9")
        Y = f_ct(x)
        K = P / (Bm * math.sqrt(Wm)) * Y
        F = P * 1000
        b = W - a
        lr = P * 1e6 / (re * B * b * _eta(a + b / 2, b))
    else:
        if c <= 0 or a > c:
            raise CalcError("Yüzey çatlağında 0 < a ≤ c olmalı (Newman–Raju)", "Surface crack requires 0 < a ≤ c")
        if a >= 0.8 * B:
            raise CalcError("Yüzey çatlağında a < 0,8·B olmalı", "Surface crack requires a < 0.8·B")
        if 2 * c >= 0.9 * W:
            raise CalcError("Yüzey çatlağında 2c < 0,9·W olmalı", "Surface crack requires 2c < 0.9·W")
        yd, ys = y_surface(a, c, B, W)
        kd = sig * math.sqrt(math.pi * am) * yd
        ks = sig * math.sqrt(math.pi * am) * ys
        Y, K = max(yd, ys), max(kd, ks)
        F = sig * W * B / 1000
        a2 = (a / B) / (1 + B / c)
        lr = sig / (re * (1 - a2))
    if K <= 0:
        raise CalcError("Yük pozitif olmalı", "Load must be positive")
    kr = K / kic
    fl, gov = fad_factor(kr, lr)
    bmin = 2.5 * (kic / re) ** 2 * 1000
    lig = W - a if g in (2, 3, 4) else (W - 2 * a) / 2 if g == 1 else B - a
    ok = min(B, a, lig) >= bmin
    valid = (("geçerli: B, a, W − a ≥ 2,5·(K_IC/R_e)²", "valid: B, a, W − a ≥ 2.5·(K_IC/R_e)²") if ok else
             ("geçersiz: düzlem gerilme etkisi, gerçek tokluk K_c > K_IC", "not valid: plane-stress effect, K_c > K_IC"))
    return {"KIC": kic, "Re": re, "F": F, "Y": Y, "KI": K, "SF": kic / K, "Fc": F * kic / K,
            "rp": (K / re) ** 2 / (3 * math.pi) * 1000, "rps": (K / re) ** 2 / math.pi * 1000, "Bmin": bmin,
            "valid": valid, "Kr": kr, "Lr": lr, "FL": fl, "gov": GOV[gov], "KId": kd, "KIs": ks, "geom": g}


SIF = Calc(
    id="sif", module="fracture",
    name=("Gerilme şiddet faktörü K_I", "Stress intensity factor K_I"),
    desc=("Çatlaklı parçada I. tip gerilme şiddet faktörü: merkez ve kenar çatlaklı levha (Tada), SENB ve CT numunesi "
          "(ASTM E399), yarı eliptik yüzey çatlağı (Newman–Raju). Kırılma güvenliği K_IC / K_I, kırılma yükü, düzlem "
          "şekil değiştirme geçerliliği, Irwin plastik bölge boyu ve BS 7910 Seçenek 1 hasar değerlendirme diyagramı "
          "(K_r, L_r, yük güvenlik katsayısı).",
          "Mode I stress intensity factor of a cracked part: centre- and edge-cracked plate (Tada), SENB and CT specimen "
          "(ASTM E399), semi-elliptical surface crack (Newman–Raju). Fracture safety K_IC / K_I, fracture load, "
          "plane-strain validity, Irwin plastic zone size and BS 7910 Option 1 failure assessment diagram "
          "(K_r, L_r, load factor)."),
    inputs=[
        In("geom", "", ("geometri", "geometry"), "", 1, choices=SIF_GEOMS),
        In("W", "W", ("genişlik (numunede W)", "width (specimen W)"), "mm", 100, 1, 1e5, 1, 5),
        In("B", "B", ("kalınlık", "thickness"), "mm", 50, 0.5, 1e4, 1, 1),
        In("a", "a", ("çatlak boyu (merkezde yarı boy, yüzeyde derinlik)", "crack size (half length for centre, depth "
                      "for surface)"), "mm", 25, 0.01, 1e4, 2, 1),
        In("c", "c", ("yüzey çatlağı yarı boyu", "surface crack half length"), "mm", 25, 0.01, 1e4, 2, 1,
           show=_g(5)),
        In("sig", "σ", ("uzak alan çekme gerilmesi", "remote tensile stress"), "MPa", 100, 0.1, 5000, 1, 10,
           show=_g(1, 2, 5)),
        In("Fin", "P", ("numune yükü", "specimen load"), "kN", 50, 0.01, 1e5, 2, 5, show=_g(3, 4)),
        *mat_inputs(4, 60, 500),
    ],
    outputs=[
        Out("KIC", "K_IC", ("kırılma tokluğu", "fracture toughness"), "MPa√m"),
        Out("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa"),
        Out("F", "F", ("toplam yük", "total load"), "kN", "levhada σ·W·B"),
        Out("Y", "Y", ("geometri katsayısı", "geometry factor"), "",
            "K_I / (σ·√(π·a));  SENB, CT: f(a/W) (ASTM E399)"),
        Out("KI", "K_I", ("gerilme şiddet faktörü", "stress intensity factor"), "MPa√m",
            "σ·√(π·a)·Y;  SENB: P·S/(B·W^1,5)·f;  CT: P/(B·√W)·f"),
        Out("SF", "S_K", ("kırılma güvenliği", "fracture safety factor"), "", "K_IC / K_I"),
        Out("Fc", "F_c", ("kırılma yükü (LEFM)", "fracture load (LEFM)"), "kN", "F·K_IC / K_I"),
        Out("rp", "2r_y", ("plastik bölge boyu, düzlem şekil değiştirme", "plastic zone size, plane strain"), "mm",
            "(K_I / R_e)² / (3π)"),
        Out("rps", "2r_y", ("plastik bölge boyu, düzlem gerilme", "plastic zone size, plane stress"), "mm",
            "(K_I / R_e)² / π"),
        Out("Bmin", "B_min", ("düzlem şekil değiştirme için en küçük ölçü", "minimum size for plane strain"), "mm",
            "2,5·(K_IC / R_e)²"),
        Out("valid", "", ("K_IC geçerliliği", "K_IC validity"), ""),
        Out("Kr", "K_r", ("kırılma oranı", "fracture ratio"), "", "K_I / K_IC"),
        Out("Lr", "L_r", ("plastik çökme oranı", "plastic collapse ratio"), "", "σ_ref / R_e  (limit yükü)"),
        Out("FL", "F_L", ("FAD yük güvenlik katsayısı", "FAD load factor"), "",
            "F_L·K_r = f(F_L·L_r);  f = (1 + L_r²/2)^−0,5·(0,3 + 0,7·e^(−0,6·L_r⁶))"),
        Out("gov", "", ("kontrol eden durum", "governing mode"), ""),
    ],
    fn=_sif,
    refs=(TADA, E399, NEWMAN, BS7910, ANDERSON, CALLISTER, DOWLING),
)


# ================================================================ 2. kritik çatlak boyu
CRIT_GEOMS = ((1, ("merkez çatlaklı levha", "centre-cracked plate")),
              (2, ("kenar çatlaklı levha", "edge-cracked plate")),
              (3, ("geniş levhada kenar çatlağı (Y = 1,122)", "edge crack in a wide plate (Y = 1.122)")),
              (4, ("yarı dairesel yüzey çatlağı (levha)", "semi-circular surface crack (plate)")))


def crack_k(g, a, W, B):
    """Birim gerilmede (1 MPa) K = √(πa)·Y (MPa√m); a, W, B mm. Geometri sınırı dışında None."""
    if a <= 0:
        return 0.0
    am = a / 1000
    if g == 1:
        return None if 2 * a >= 0.95 * W else math.sqrt(math.pi * am) * y_center(a, W)
    if g == 2:
        return None if a >= 0.95 * W else math.sqrt(math.pi * am) * y_edge(a, W)
    if g == 3:
        return math.sqrt(math.pi * am) * 1.1215
    if a >= 0.8 * B or 2 * a >= 0.9 * W:
        return None
    return math.sqrt(math.pi * am) * max(y_surface(a, a, B, W))


def a_limit(g, W, B):
    """Hesap aralığının üst ucu (mm)."""
    return {1: 0.475 * W, 2: 0.95 * W, 3: 1e4, 4: min(0.8 * B, 0.45 * W)}[g] * 0.999


def collapse_stress(g, a, W, B, re):
    """Basit limit yükü gerilmesi (MPa): merkezde net kesit, kenarda dışmerkez çekme, yüzeyde BS 7910 yerel çökme."""
    if g == 1:
        return re * (1 - 2 * a / W)
    if g == 2:
        b = W - a
        return re * b / W * _eta(a / 2, b)
    if g == 3:
        return re
    return re * (1 - (a / B) / (1 + B / a))


def solve_a(fn, target, lo, hi):
    """fn(a) artan; fn(a) = target köküne ikiye bölme. Kök aralıkta değilse hi."""
    if fn(hi) < target:
        return hi
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if fn(mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _geo_check(g, W, B):
    if W <= 0 or (g == 4 and B <= 0):
        raise CalcError("W ve B pozitif olmalı", "W and B must be positive")


def _crit(v):
    g = round(v["geom"])
    W, B, a, sig, sk = v["W"], v["B"], v["a"], v["sig"], v["SK"]
    _geo_check(g, W, B)
    if sig <= 0 or a <= 0:
        raise CalcError("Gerilme ve çatlak boyu pozitif olmalı", "Stress and crack size must be positive")
    if sk < 1:
        raise CalcError("İstenen güvenlik katsayısı ≥ 1 olmalı", "Required safety factor must be ≥ 1")
    kic, re = material(v)
    amax = a_limit(g, W, B)
    if a >= amax:
        raise CalcError("Çatlak boyu geometri sınırını aşıyor", "Crack size exceeds the geometry limit")
    k1 = crack_k(g, a, W, B)
    K = sig * k1
    scf = kic / k1
    scol = collapse_stress(g, a, W, B, re)
    kfun = lambda x: sig * (crack_k(g, x, W, B) or 1e9)  # noqa: E731
    ac_f = solve_a(kfun, kic, 1e-6, amax)
    ac_c = solve_a(lambda x: -collapse_stress(g, x, W, B, re), -sig, 1e-6, amax) if sig < re else 1e-6
    if g == 3:
        ac_c = amax if sig < re else 1e-6
    ac = min(ac_f, ac_c)
    aal = solve_a(kfun, kic / sk, 1e-6, amax)
    mode = ("kırılma (K_IC)", "fracture (K_IC)") if scf <= scol else ("plastik çökme (net kesit)", "plastic collapse (net section)")
    return {"KIC": kic, "Re": re, "Y": k1 / math.sqrt(math.pi * a / 1000), "KI": K, "SF": kic / K, "scf": scf,
            "scol": scol, "sc": min(scf, scol), "mode": mode, "ac": ac, "acf": ac_f, "aal": min(aal, ac),
            "ratio": ac / a, "amax": amax, "geom": g}


CRIT = Calc(
    id="crit_crack", module="fracture",
    name=("Kritik çatlak boyu ve artık dayanım", "Critical crack size and residual strength"),
    desc=("Hasar toleransı: verilen gerilmede kritik çatlak boyu a_c (K_I = K_IC ya da net kesit akması), verilen "
          "çatlakta kırılma gerilmesi (artık dayanım), istenen güvenlik katsayısıyla izin verilen çatlak boyu. "
          "Merkez / kenar çatlaklı levha, geniş levhada kenar çatlağı, yarı dairesel yüzey çatlağı.",
          "Damage tolerance: critical crack size a_c at a given stress (K_I = K_IC or net-section yield), fracture "
          "stress for a given crack (residual strength) and allowable crack size for a required safety factor. "
          "Centre- / edge-cracked plate, edge crack in a wide plate, semi-circular surface crack."),
    inputs=[
        In("geom", "", ("geometri", "geometry"), "", 1, choices=CRIT_GEOMS),
        In("W", "W", ("levha genişliği", "plate width"), "mm", 200, 1, 1e5, 1, 10, show=lambda v: round(v["geom"]) != 3),
        In("B", "B", ("levha kalınlığı", "plate thickness"), "mm", 25, 0.5, 1e4, 1, 1, show=lambda v: round(v["geom"]) == 4),
        In("sig", "σ", ("çalışma gerilmesi", "working stress"), "MPa", 250, 0.1, 5000, 1, 10),
        In("a", "a", ("mevcut çatlak boyu (merkezde yarı boy)", "present crack size (half length for centre)"), "mm",
           5, 0.01, 1e4, 2, 0.5),
        In("SK", "S_K", ("istenen güvenlik katsayısı (K üzerinde)", "required safety factor (on K)"), "", 2, 1, 10, 2,
           0.1),
        *mat_inputs(4, 60, 500),
    ],
    outputs=[
        Out("KIC", "K_IC", ("kırılma tokluğu", "fracture toughness"), "MPa√m"),
        Out("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa"),
        Out("Y", "Y", ("geometri katsayısı", "geometry factor"), "", "K_I / (σ·√(π·a))"),
        Out("KI", "K_I", ("gerilme şiddet faktörü", "stress intensity factor"), "MPa√m", "σ·√(π·a)·Y"),
        Out("SF", "S_K", ("kırılma güvenliği", "fracture safety factor"), "", "K_IC / K_I"),
        Out("scf", "σ_c", ("kırılma gerilmesi (LEFM)", "fracture stress (LEFM)"), "MPa", "K_IC / (√(π·a)·Y)"),
        Out("scol", "σ_col", ("plastik çökme gerilmesi", "plastic collapse stress"), "MPa", "R_e·(net kesit oranı)"),
        Out("sc", "σ_R", ("artık dayanım", "residual strength"), "MPa", "min(σ_c, σ_col)"),
        Out("mode", "", ("kontrol eden durum", "governing mode"), ""),
        Out("ac", "a_c", ("kritik çatlak boyu", "critical crack size"), "mm",
            "σ·√(π·a_c)·Y(a_c) = K_IC  ya da  σ = σ_col(a_c)"),
        Out("acf", "a_c,K", ("kritik çatlak boyu (yalnız K_IC)", "critical crack size (K_IC only)"), "mm"),
        Out("aal", "a_em", ("izin verilen çatlak boyu", "allowable crack size"), "mm", "σ·√(π·a)·Y = K_IC / S_K"),
        Out("ratio", "a_c/a", ("kritik / mevcut çatlak oranı", "critical / present crack ratio"), ""),
    ],
    fn=_crit,
    refs=(BROEK, TADA, NEWMAN, ANDERSON, BS7910, CALLISTER, DOWLING),
)


# ================================================================ 3. sızıntı-kırılma öncesi
def folias(a, R, t):
    """Eksenel boydan boya çatlakta şişme katsayısı M (Folias, Kiefner NG-18): z = (2a)²/(D·t)."""
    z = (2 * a) ** 2 / (2 * R * t)
    return math.sqrt(1 + 0.6275 * z - 0.003375 * z * z) if z <= 50 else 0.032 * z + 3.3


def _lbb(v):
    D, t, p, kf = v["D"], v["t"], v["p"], v["kf"]
    if D <= 0 or t <= 0 or p <= 0:
        raise CalcError("Çap, et kalınlığı ve basınç pozitif olmalı", "Diameter, wall thickness and pressure must be positive")
    if t >= D / 4:
        raise CalcError("İnce cidar bağıntısı için t < D/4 olmalı", "Thin-wall formula requires t < D/4")
    if kf < 1:
        raise CalcError("Akış gerilmesi katsayısı ≥ 1 olmalı", "Flow stress factor must be ≥ 1")
    kic, re = material(v)
    R = (D + t) / 2                                       # orta yarıçap, mm
    sh = p / 10 * R / t                                   # bar → MPa
    sf = kf * re
    if sh >= sf:
        raise CalcError("Çevresel gerilme akış gerilmesini aşıyor: kap çatlaksız da akar",
                        "Hoop stress exceeds the flow stress: vessel yields even without a crack")
    kt = sh * folias(t, R, t) * math.sqrt(math.pi * t / 1000)
    amax = 50 * math.sqrt(R * t)
    acf = solve_a(lambda x: sh * folias(x, R, t) * math.sqrt(math.pi * x / 1000), kic, 1e-6, amax)
    acc = solve_a(lambda x: sh * folias(x, R, t), sf, 1e-6, amax)
    ac = min(acf, acc)
    n = ac / t
    Mt = folias(t, R, t)
    shc = min(kic / (Mt * math.sqrt(math.pi * t / 1000)), sf / Mt)
    ok = n >= 1
    verdict = (("sağlanıyor: boydan boya çatlak (2c = 2t) kararlı, kap önce sızdırır",
                "satisfied: through crack (2c = 2t) is stable, vessel leaks first") if ok else
               ("sağlanmıyor: çatlak cidarı delmeden kap kırılır", "not satisfied: vessel breaks before the crack leaks"))
    return {"KIC": kic, "Re": re, "sh": sh, "sflow": sf, "Mt": Mt, "Kt": kt, "acf": acf, "acc": acc, "ac": ac,
            "Lc": 2 * ac, "n": n, "verdict": verdict, "pc": shc * t / R * 10,
            "mode": (("kırılma (K_IC)", "fracture (K_IC)") if acf <= acc else ("plastik çökme (akış)", "plastic collapse (flow)"))}


LBB = Calc(
    id="lbb", module="fracture",
    name=("Sızıntı-kırılma öncesi (basınçlı kap)", "Leak-before-break (pressure vessel)"),
    desc=("Silindirik kapta cidarı delen eksenel çatlak (2c = 2t varsayımı) için sızıntı-kırılma öncesi denetimi: "
          "çevresel gerilme, Folias şişme katsayısı M, boydan boya çatlakta K_I, kırılma (K_IC) ve plastik çökme "
          "(akış gerilmesi / M) ile kritik çatlak yarı boyu a_c, a_c / t oranı ve çatlaklı kabın patlama basıncı.",
          "Leak-before-break check for an axial through-wall crack in a cylinder (assumed 2c = 2t): hoop stress, Folias "
          "bulging factor M, K_I of the through crack, critical half length a_c from fracture (K_IC) and plastic "
          "collapse (flow stress / M), ratio a_c / t and burst pressure of the cracked vessel."),
    inputs=[
        In("D", "D_i", ("iç çap", "inside diameter"), "mm", 1500, 10, 1e5, 0, 50),
        In("t", "t", ("et kalınlığı", "wall thickness"), "mm", 20, 0.5, 1000, 1, 1),
        In("p", "p", ("iç basınç", "internal pressure"), "bar", 60, 0.1, 5000, 1, 5),
        In("kf", "σ_f/R_e", ("akış gerilmesi katsayısı", "flow stress factor"), "", 1.15, 1, 1.6, 2, 0.05),
        *mat_inputs(6, 60, 500),
    ],
    outputs=[
        Out("KIC", "K_IC", ("kırılma tokluğu", "fracture toughness"), "MPa√m"),
        Out("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa"),
        Out("sh", "σ_θ", ("çevresel gerilme", "hoop stress"), "MPa", "p·R_m / t"),
        Out("sflow", "σ_f", ("akış gerilmesi", "flow stress"), "MPa", "k_f·R_e"),
        Out("Mt", "M", ("şişme katsayısı (a = t)", "bulging factor (a = t)"), "",
            "√(1 + 0,6275·z − 0,003375·z²),  z = (2a)²/(D_m·t)"),
        Out("Kt", "K_I", ("boydan boya çatlakta K (a = t)", "K of through crack (a = t)"), "MPa√m", "σ_θ·M·√(π·t)"),
        Out("acf", "a_c,K", ("kritik yarı boy (kırılma)", "critical half length (fracture)"), "mm",
            "σ_θ·M(a)·√(π·a) = K_IC"),
        Out("acc", "a_c,f", ("kritik yarı boy (plastik çökme)", "critical half length (collapse)"), "mm",
            "σ_θ·M(a) = σ_f"),
        Out("ac", "a_c", ("kritik yarı boy", "critical half length"), "mm", "min(a_c,K, a_c,f)"),
        Out("Lc", "2a_c", ("kritik çatlak boyu", "critical crack length"), "mm"),
        Out("mode", "", ("kontrol eden durum", "governing mode"), ""),
        Out("n", "a_c/t", ("sızıntı-kırılma öncesi oranı", "leak-before-break ratio"), "", "a_c / t ≥ 1"),
        Out("verdict", "", ("sızıntı-kırılma öncesi", "leak-before-break"), ""),
        Out("pc", "p_c", ("boydan boya çatlaklı patlama basıncı (2c = 2t)", "burst pressure with through crack "
                                                                              "(2c = 2t)"), "bar"),
    ],
    fn=_lbb,
    refs=(ANDERSON + ", sızıntı-kırılma öncesi", KIEFNER, BROEK, BS7910, DOWLING, CALLISTER),
)


# ================================================================ 4. yorulma çatlak ilerlemesi
# Paris sabitleri: (ad, C m/çevrim (ΔK MPa√m), m, ΔK_eş işlevi (R) MPa√m, Walker düzeltmesi uygulanır mı)
def _th_steel(R):
    return 6.04 if R < 0.1 else 7.03 * (1 - 0.85 * R)       # Barsom: 5,5 ksi√in; 6,4·(1 − 0,85R) ksi√in


LAWS = {
    1: (("çelik, ferritik-perlitik (Barsom)", "steel, ferritic-pearlitic (Barsom)"), 6.89e-12, 3.0, _th_steel, True),
    2: (("çelik, martenzitik (Barsom)", "steel, martensitic (Barsom)"), 1.36e-10, 2.25, _th_steel, True),
    3: (("paslanmaz çelik, östenitik (Barsom)", "stainless steel, austenitic (Barsom)"), 5.6e-12, 3.25, _th_steel, True),
    4: (("çelik, havada, BS 7910 basitleştirilmiş (ortalama + 2s)", "steel in air, BS 7910 simplified (mean + 2SD)"),
        1.65e-11, 3.0, lambda R: 2.0, False),
    5: (("alüminyum alaşımı (E oranıyla ölçeklenmiş, temsili)", "aluminium alloy (scaled by E ratio, typical)"),
        1.86e-10, 3.0, lambda R: _th_steel(R) / 3, True),
    6: (("özel (C, m, ΔK_eş elle)", "custom (C, m, ΔK_th by hand)"), None, None, None, True),
}
LAW_CHOICES = tuple((k, x[0]) for k, x in LAWS.items())


def paris_law(v):
    law = LAWS.get(round(v["law"]), LAWS[6])
    R = v["R"]
    if law[1] is None:
        C, m, th = v["Cu"] * 1e-12, v["mu"], v["dKthu"]
    else:
        C, m, th = law[1], law[2], law[3](R)
    return C, m, th, law[4]


def _dk_eff(kmax, R, w, walker):
    if R < 0:
        return kmax
    dk = kmax * (1 - R)
    return dk / (1 - R) ** (1 - w) if walker else dk


def _paris(v):
    g = round(v["geom"])
    W, B, smax, R, a0, w, nd = v["W"], v["B"], v["smax"], v["R"], v["a0"], v["wk"], v["nd"]
    _geo_check(g, W, B)
    if smax <= 0 or a0 <= 0:
        raise CalcError("En büyük gerilme ve başlangıç çatlağı pozitif olmalı", "Maximum stress and initial crack must be positive")
    if not -1 <= R < 0.95:
        raise CalcError("Gerilme oranı −1 ≤ R < 0,95 olmalı", "Stress ratio must be −1 ≤ R < 0.95")
    if nd <= 0:
        raise CalcError("Günlük çevrim sayısı pozitif olmalı", "Cycles per day must be positive")
    kic, re = material(v)
    C, m, th, walker = paris_law(v)
    if C <= 0 or m <= 0 or th < 0:
        raise CalcError("C, m pozitif, ΔK_eş negatif olmamalı", "C, m must be positive, ΔK_th non-negative")
    amax = a_limit(g, W, B)
    if a0 >= amax:
        raise CalcError("Başlangıç çatlağı geometri sınırını aşıyor", "Initial crack exceeds the geometry limit")
    kfun = lambda x: smax * (crack_k(g, x, W, B) or 1e9)  # noqa: E731
    acf = solve_a(kfun, kic, 1e-6, amax)
    acc = solve_a(lambda x: -collapse_stress(g, x, W, B, re), -smax, 1e-6, amax) if smax < re else 1e-6
    if g == 3:
        acc = amax if smax < re else 1e-6
    ac = min(acf, acc)
    if a0 >= ac:
        raise CalcError("Başlangıç çatlağı kritik boydan büyük: parça ilk yüklemede kırılır",
                        "Initial crack exceeds the critical size: part fails on first loading")
    kmax0 = kfun(a0)
    dk0 = kmax0 if R < 0 else kmax0 * (1 - R)
    rate = lambda x: C * _dk_eff(kfun(x), R, w, walker) ** m  # noqa: E731   m/çevrim, x mm
    # N = ∫ da / (da/dN): a = e^u, da = a·du; toplam Simpson, eğri için birikimli yamuk (Simpson'a ölçeklenir)
    n = 400
    u0, u1 = math.log(a0), math.log(ac)
    h = (u1 - u0) / n
    us = [u0 + i * h for i in range(n + 1)]
    fs = [math.exp(u) / 1000 / rate(math.exp(u)) for u in us]
    N = h / 3 * (fs[0] + fs[-1] + 4 * sum(fs[1:-1:2]) + 2 * sum(fs[2:-1:2]))
    cum = [0.0]
    for i in range(n):
        cum.append(cum[-1] + h / 2 * (fs[i] + fs[i + 1]))
    curve = [(cum[i] * N / cum[-1], math.exp(us[i])) for i in range(n + 1)]
    grows = dk0 >= th
    inf = ("sonsuz (ΔK < ΔK_eş)", "infinite (ΔK < ΔK_th)")
    return {"KIC": kic, "Re": re, "C": C * 1e12, "m": m, "dKth": th, "Kmax0": kmax0, "dK0": dk0,
            "dadN0": rate(a0) * 1000, "ac": ac, "acf": acf, "Nf": N if grows else inf,
            "Ni": N / 2 if grows else inf, "days": N / 2 / nd if grows else inf, "curve": curve, "N": N,
            "grows": grows, "amax": amax, "geom": g}


PARIS = Calc(
    id="paris", module="fracture",
    name=("Yorulma çatlak ilerlemesi (Paris)", "Fatigue crack growth (Paris)"),
    desc=("Paris yasası da/dN = C·ΔK^m ile başlangıç çatlağı a₀'dan kritik boya a_c'ye çevrim sayısı (sayısal integral, "
          "Y(a) çatlakla değişir). Gerilme oranı R Walker düzeltmesiyle, eşik ΔK_eş denetimi, a–N eğrisi ve hasar "
          "toleransı muayene aralığı (kalan ömrün yarısı). Paris sabitleri Barsom (çelik grupları) ve BS 7910.",
          "Paris law da/dN = C·ΔK^m: cycles from the initial crack a₀ to the critical size a_c (numerical integral, "
          "Y(a) varies with the crack). Stress ratio R via the Walker correction, threshold ΔK_th check, a–N curve and "
          "damage-tolerance inspection interval (half the remaining life). Paris constants from Barsom (steel groups) "
          "and BS 7910."),
    inputs=[
        In("geom", "", ("geometri", "geometry"), "", 2, choices=CRIT_GEOMS),
        In("W", "W", ("levha genişliği", "plate width"), "mm", 100, 1, 1e5, 1, 10, show=lambda v: round(v["geom"]) != 3),
        In("B", "B", ("levha kalınlığı", "plate thickness"), "mm", 25, 0.5, 1e4, 1, 1, show=lambda v: round(v["geom"]) == 4),
        In("smax", "σ_max", ("en büyük gerilme", "maximum stress"), "MPa", 150, 0.1, 5000, 1, 10),
        In("R", "R", ("gerilme oranı σ_min/σ_max", "stress ratio σ_min/σ_max"), "", 0.1, -1, 0.94, 2, 0.05),
        In("a0", "a₀", ("başlangıç (tespit edilebilir) çatlak", "initial (detectable) crack"), "mm", 2, 0.01, 1e4, 2,
           0.5),
        In("nd", "n_g", ("günlük yük çevrimi", "load cycles per day"), "1/gün", 1000, 0.01, 1e9, 0, 500),
        In("law", "", ("çatlak ilerleme verisi", "crack growth data"), "", 1, choices=LAW_CHOICES),
        In("Cu", "C", ("Paris katsayısı C", "Paris coefficient C"), "10⁻¹² m/çevrim", 6.89, 1e-6, 1e8, 3, 0.5,
           show=lambda v: round(v["law"]) == 6),
        In("mu", "m", ("Paris üssü m", "Paris exponent m"), "", 3, 1, 8, 2, 0.1, show=lambda v: round(v["law"]) == 6),
        In("dKthu", "ΔK_eş", ("eşik gerilme şiddeti aralığı", "threshold stress intensity range"), "MPa√m", 5, 0, 50,
           2, 0.5, show=lambda v: round(v["law"]) == 6),
        In("wk", "w", ("Walker üssü", "Walker exponent"), "", 0.5, 0, 1, 2, 0.05, show=lambda v: round(v["law"]) != 4),
        *mat_inputs(3, 60, 500),
    ],
    outputs=[
        Out("KIC", "K_IC", ("kırılma tokluğu", "fracture toughness"), "MPa√m"),
        Out("Re", "R_e", ("akma dayanımı", "yield strength"), "MPa"),
        Out("C", "C", ("Paris katsayısı", "Paris coefficient"), "10⁻¹² m/çevrim"),
        Out("m", "m", ("Paris üssü", "Paris exponent"), ""),
        Out("dKth", "ΔK_eş", ("eşik değer", "threshold"), "MPa√m", "Barsom: 7,03·(1 − 0,85·R)"),
        Out("Kmax0", "K_max", ("başlangıçta en büyük K", "initial maximum K"), "MPa√m", "σ_max·√(π·a₀)·Y(a₀)"),
        Out("dK0", "ΔK₀", ("başlangıçta K aralığı", "initial K range"), "MPa√m", "(1 − R)·K_max;  R < 0: K_max"),
        Out("dadN0", "da/dN", ("başlangıçta ilerleme hızı", "initial growth rate"), "mm/çevrim",
            "C·(ΔK / (1 − R)^(1 − w))^m"),
        Out("ac", "a_c", ("kritik çatlak boyu", "critical crack size"), "mm", "K_max(a_c) = K_IC  ya da  net kesit akması"),
        Out("Nf", "N_f", ("a₀ → a_c çevrim sayısı", "cycles a₀ → a_c"), "çevrim", "∫ da / (C·ΔK^m)"),
        Out("Ni", "N_m", ("önerilen muayene aralığı", "recommended inspection interval"), "çevrim", "N_f / 2"),
        Out("days", "t_m", ("muayene aralığı", "inspection interval"), "gün", "N_m / n_g"),
    ],
    fn=_paris,
    refs=(DOWLING, BARSOM, BS7910, ANDERSON, BROEK, TADA, NEWMAN),
)

CALCS = [SIF, CRIT, LBB, PARIS]


# ================================================================ uygunluk denetimleri
def _sk_note(n, sf, need=2.0):
    n.ge(("Kırılma güvenliği K_IC / K_I", "Fracture safety K_IC / K_I"), sf, 1.0, need)


def _chk_sif(v, r):
    n = Notes()
    _sk_note(n, r["SF"])
    if r["FL"] < 1:
        n.add(BAD, "BS 7910 FAD: değerlendirme noktası eğrinin dışında (F_L = {}), kontrol eden {}",
              "BS 7910 FAD: assessment point outside the curve (F_L = {}), governed by {}", r["FL"], r["gov"])
    elif r["FL"] < 1.5:
        n.add(WARN, "BS 7910 FAD yük güvenliği F_L = {} < 1,5", "BS 7910 FAD load factor F_L = {} < 1.5", r["FL"])
    else:
        n.add(OK, "BS 7910 FAD yük güvenliği F_L = {} ≥ 1,5", "BS 7910 FAD load factor F_L = {} ≥ 1.5", r["FL"])
    if r["valid"][0].startswith("geçersiz"):
        n.add(WARN, "Kalınlık / çatlak B_min = {} mm'den küçük: K_IC güvenli yanda, gerçek tokluk daha yüksek olabilir",
              "Thickness / crack below B_min = {} mm: K_IC is conservative, actual toughness may be higher", r["Bmin"])
    if r["Lr"] > 0.8:
        n.add(WARN, "L_r = {} > 0,8: yaygın akma, LEFM tek başına yetersiz (EPFM / J-integrali önerilir)",
              "L_r = {} > 0.8: extensive yielding, LEFM alone is insufficient (EPFM / J-integral recommended)", r["Lr"])
    if r["geom"] == 5:
        q = v["a"] / v["c"]
        if q < 0.2:
            n.add(WARN, "a/c = {} < 0,2: Newman–Raju uydurmasının aralığı dışında", "a/c = {} < 0.2: outside the "
                  "Newman–Raju fit range", q)
        if 2 * v["c"] / v["W"] > 0.5:
            n.add(WARN, "2c/W > 0,5: sonlu genişlik düzeltmesi yaklaşık", "2c/W > 0.5: finite-width correction is approximate")
    if round(v["mat"]) in (10, 11):
        n.add(WARN, "Dökme demir K_IC değeri temsili: sertifika / deney değeri kullanın",
              "Cast iron K_IC is a typical value: use certified / test data")
    return n


def _chk_crit(v, r):
    n = Notes()
    _sk_note(n, r["SF"], v["SK"])
    if v["a"] > r["aal"]:
        n.add(BAD, "Mevcut çatlak a = {} mm > izin verilen a_em = {} mm: parça onarılmalı / değiştirilmeli",
              "Present crack a = {} mm > allowable a_em = {} mm: repair / replace the part", v["a"], r["aal"])
    else:
        n.add(OK, "Mevcut çatlak a = {} mm ≤ izin verilen a_em = {} mm", "Present crack a = {} mm ≤ allowable "
              "a_em = {} mm", v["a"], r["aal"])
    if v["sig"] > 0.8 * r["Re"]:
        n.add(WARN, "σ = {} MPa > 0,8·R_e: küçük ölçekli akma varsayımı zayıf", "σ = {} MPa > 0.8·R_e: small-scale "
              "yielding assumption is weak", v["sig"])
    if r["ac"] >= r["amax"] * 0.99:
        n.add(OK, "Geometri sınırına kadar K_I < K_IC: çatlak kesiti geçse de LEFM kırılması yok",
              "K_I < K_IC up to the geometry limit: no LEFM fracture before the crack crosses the section")
    return n


def _chk_lbb(v, r):
    n = Notes()
    if r["n"] < 1:
        n.add(BAD, "a_c / t = {} < 1: sızıntı-kırılma öncesi sağlanmıyor", "a_c / t = {} < 1: leak-before-break not "
              "satisfied", r["n"])
    elif r["n"] < 2:
        n.add(WARN, "a_c / t = {}: sınırda (önerilen ≥ 2, sızıntı algılama payı)", "a_c / t = {}: marginal "
              "(recommended ≥ 2, leak detection margin)", r["n"])
    else:
        n.add(OK, "a_c / t = {} ≥ 2: kap önce sızdırır", "a_c / t = {} ≥ 2: vessel leaks first", r["n"])
    n.le(("Çevresel gerilme σ_θ", "Hoop stress σ_θ"), r["sh"], r["Re"] / 1.5, "MPa")
    if v["p"] > 0 and r["pc"] < 1.5 * v["p"]:
        n.add(WARN, "Boydan boya çatlaklı patlama basıncı p_c = {} bar < 1,5·p", "Burst pressure with through crack "
              "p_c = {} bar < 1.5·p", r["pc"])
    return n


def _chk_paris(v, r):
    n = Notes()
    if not r["grows"]:
        n.add(OK, "ΔK₀ = {} < ΔK_eş = {} MPa√m: çatlak sabit genlikte ilerlemez", "ΔK₀ = {} < ΔK_th = {} MPa√m: no "
              "growth under constant amplitude", r["dK0"], r["dKth"])
    else:
        n.add(WARN, "ΔK₀ = {} ≥ ΔK_eş = {} MPa√m: çatlak ilerler, periyodik muayene gerekir",
              "ΔK₀ = {} ≥ ΔK_th = {} MPa√m: crack grows, periodic inspection required", r["dK0"], r["dKth"])
        if r["N"] < 1e5:
            n.add(BAD, "Kalan ömür N_f = {} çevrim < 10⁵: tasarım hasar toleranslı değil", "Remaining life N_f = {} "
                  "cycles < 10⁵: design is not damage tolerant", r["N"])
        if r["days"] < 30:
            n.add(WARN, "Muayene aralığı {} gün: çok kısa, gerilme ya da başlangıç çatlağı küçültülmeli",
                  "Inspection interval {} days: too short, reduce stress or initial crack", r["days"])
    if r["Kmax0"] > 0.7 * r["KIC"]:
        n.add(WARN, "K_max₀ = {} > 0,7·K_IC: ömrün çoğu kararsız ilerlemeye yakın", "K_max₀ = {} > 0.7·K_IC: near "
              "unstable growth", r["Kmax0"])
    if round(v["law"]) == 5:
        n.add(WARN, "Alüminyum Paris sabitleri temsili: alaşıma özgü veri (NASGRO, MMPDS) kullanın",
              "Aluminium Paris constants are typical: use alloy-specific data (NASGRO, MMPDS)")
    return n


CHECKS = {"sif": _chk_sif, "crit_crack": _chk_crit, "lbb": _chk_lbb, "paris": _chk_paris}

_GEO = ("Geometri", "Geometry")
_LOAD = ("Yük", "Load")
_MAT = ("Malzeme", "Material")
GROUPS = {
    "sif": {"in": [(_GEO, None), (_LOAD, "sig"), (_MAT, "mat")],
            "out": [(_MAT, None), (("Gerilme şiddeti", "Stress intensity"), "F"), (("Plastik bölge", "Plastic zone"), "rp"),
                    (("BS 7910 FAD", "BS 7910 FAD"), "Kr")]},
    "crit_crack": {"in": [(_GEO, None), (_LOAD, "sig"), (_MAT, "mat")],
                   "out": [(_MAT, None), (("Mevcut çatlak", "Present crack"), "Y"), (("Kritik çatlak", "Critical crack"),
                                                                                    "ac")]},
    "lbb": {"in": [(("Kap", "Vessel"), None), (_MAT, "kf")],
            "out": [(_MAT, None), (("Gerilme", "Stress"), "sh"), (("Kritik çatlak", "Critical crack"), "acf"),
                    (("Değerlendirme", "Assessment"), "n")]},
    "paris": {"in": [(_GEO, None), (_LOAD, "smax"), (("Çatlak ilerleme verisi", "Crack growth data"), "law"),
                     (_MAT, "mat")],
              "out": [(_MAT, None), (("Paris yasası", "Paris law"), "C"), (("Başlangıç", "Initial"), "Kmax0"),
                      (("Ömür", "Life"), "ac")]},
}

# ================================================================ doğrulama örnekleri
CASES = [
    Case("sif", ("Tada: merkez çatlak, 2a/W = 0,5, σ = 100 MPa", "Tada: centre crack, 2a/W = 0.5, σ = 100 MPa"),
         {"geom": 1, "W": 100, "B": 50, "a": 25, "sig": 100},
         {"Y": 1.18623, "KI": 33.244},
         source="Tada–Paris–Irwin, merkez çatlak: Y = (1 − 0,025·0,5² + 0,06·0,5⁴)·√sec(π/4) = 1,1862; "
                "K = 100·√(π·0,025)·1,1862 = 33,24 MPa√m (elle)"),
    Case("sif", ("Tada tablosu: kenar çatlağı a/W = 0,5 → F = 2,83", "Tada table: edge crack a/W = 0.5 → F = 2.83"),
         {"geom": 2, "W": 100, "B": 50, "a": 50, "sig": 100},
         {"Y": 2.826, "KI": 112.0}, tol=0.005,
         source="Tada–Paris–Irwin, tek kenar çatlaklı levha tablosu: a/W = 0,5 → F = 2,83; "
                "K = 100·√(π·0,05)·2,826 = 112,0 MPa√m"),
    Case("sif", ("ASTM E399 tablosu: SENB a/W = 0,5 → f = 2,66", "ASTM E399 table: SENB a/W = 0.5 → f = 2.66"),
         {"geom": 3, "W": 50, "B": 25, "a": 25, "Fin": 10},
         {"Y": 2.66, "KI": 19.033}, tol=0.002,
         source="ASTM E399, Tablo A3.1: f(0,500) = 2,66; K = 10 kN·200 mm / (25·50^1,5)·2,66 = 19,03 MPa√m"),
    Case("sif", ("ASTM E399 tablosu: CT a/W = 0,5 → f = 9,66", "ASTM E399 table: CT a/W = 0.5 → f = 9.66"),
         {"geom": 4, "W": 50, "B": 25, "a": 25, "Fin": 20},
         {"Y": 9.66, "KI": 34.561}, tol=0.002,
         source="ASTM E399, Tablo A4.1: f(0,500) = 9,66; K = 20 kN / (25·√50)·9,66 = 34,56 MPa√m"),
    Case("sif", ("Newman–Raju: yarı dairesel, a/t = 0,5, σ = 100 MPa", "Newman–Raju: semi-circular, a/t = 0.5, "
                                                                      "σ = 100 MPa"),
         {"geom": 5, "W": 100, "B": 50, "a": 25, "c": 25, "sig": 100},
         {"KI": 24.927, "Y": 0.88945},
         source="Newman & Raju (1981) elle: Q = 2,464, M = 1,0838, f_w = 1,0849; derin nokta K = 20,99, yüzey noktası "
                "(g = 1,1875) K = 24,93 MPa√m → yüzey belirleyici"),
    Case("crit_crack", ("Geniş levha kenar çatlağı: a_c = (K_IC / 1,1215σ)² / π", "Wide-plate edge crack: "
                                                                                  "a_c = (K_IC / 1.1215σ)² / π"),
         {"geom": 3, "sig": 250, "a": 5, "mat": 4},
         {"ac": 30.931, "scf": 621.80},
         source="Elle (Dowling bölüm 8): K_IC = 87,4 MPa√m, σ = 250 MPa → a_c = (87,4/280,4)²/π = 30,93 mm; "
                "σ_c = 87,4 / (1,1215·√(π·0,005)) = 621,8 MPa"),
    Case("crit_crack", ("Merkez çatlak W = 200: Tada Y(a) ile ikiye bölme", "Centre crack W = 200: bisection with "
                                                                           "Tada Y(a)"),
         {"geom": 1, "W": 200, "sig": 250, "a": 5, "SK": 2, "mat": 4},
         {"ac": 33.714, "aal": 9.6195, "KI": 31.379},
         source="Ayrı betikle elle: Tada merkez çatlak bağıntısı, σ·√(πa)·Y = 87,4 → a_c = 33,71 mm; "
                "= 43,7 → a_em = 9,620 mm"),
    Case("lbb", ("A517-F kap: D 1500, t 20, p 60 bar", "A517-F vessel: D 1500, t 20, p 60 bar"),
         {"D": 1500, "t": 20, "p": 60, "kf": 1.15, "mat": 6},
         {"sh": 228.0, "Mt": 1.01637, "Kt": 58.087, "acf": 108.77, "n": 5.4384},
         source="Elle: σ_θ = 6·760/20 = 228 MPa; z = 4t/D_m = 0,05263, M = 1,0164; K = 228·1,0164·√(π·0,02) = 58,09; "
                "Folias M(a) ile ikiye bölme → a_c = 108,8 mm"),
    Case("lbb", ("7075-T651 ince kap: sızıntı-kırılma öncesi sağlanmaz", "7075-T651 thin vessel: LBB not satisfied"),
         {"D": 500, "t": 5, "p": 40, "kf": 1.15, "mat": 8},
         {"sh": 202.0, "acf": 4.4082, "n": 0.88164, "pc": 37.457},
         source="Elle: σ_θ = 4·252,5/5 = 202 MPa, K_IC = 24 → a_c = 4,41 mm < t = 5 mm; p_c = 37,46 bar"),
    Case("paris", ("Kapalı çözüm: Y sabit, m = 3, R = 0", "Closed form: constant Y, m = 3, R = 0"),
         {"geom": 3, "law": 1, "R": 0, "smax": 150, "a0": 2, "mat": 3},
         {"ac": 136.10, "Nf": 215168, "dK0": 13.335},
         source="Dowling bölüm 11 kapalı çözüm: N = 2/((m−2)·C·(YΔσ√π)^m)·(a₀^(1−m/2) − a_c^(1−m/2)), "
                "C = 6,89·10⁻¹², Y = 1,1215, a_c = (110/(1,1215·150))²/π = 136,1 mm → N = 215 168"),
    Case("paris", ("Kapalı çözüm + Walker: martenzitik, R = 0,5", "Closed form + Walker: martensitic, R = 0.5"),
         {"geom": 3, "law": 2, "R": 0.5, "smax": 300, "a0": 1, "mat": 4, "wk": 0.5},
         {"ac": 21.480, "Nf": 55130, "dKth": 4.0423},
         source="Elle: ΔK̄ = ΔK/(1 − R)^0,5, C = 1,36·10⁻¹⁰, m = 2,25 (Barsom), kapalı çözüm N = 55 130; "
                "ΔK_eş = 7,03·(1 − 0,85·0,5) = 4,042 MPa√m"),
]
