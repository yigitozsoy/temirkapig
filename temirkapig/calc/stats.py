"""Ölçme ve veri değerlendirme: ölçüm serisi (ortalama, standart sapma, Chauvenet ile eleme, Student-t güven aralığı,
A / B türü belirsizlik) ve GUM'a göre belirsizlik yayılımı (kullanıcının yazdığı y = f(a, b, c, d)).

Dağılım işlevleri numpy / math ile (scipy yok): norm_cdf (erf), t_cdf (düzenlenmiş eksik beta, sürekli kesir), t_ppf
(ikiye bölme)."""
import math

import numpy as np

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN
from .expr import compile_expr

T = lambda a, b: (a, b)  # noqa: E731


# ------------------------------------------------------------------ dağılımlar
def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _betacf(a, b, x):
    """Eksik beta işlevinin sürekli kesri (Lentz; Numerical Recipes 6.4)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-14:
            break
    return h


def betainc(a, b, x):
    """Düzenlenmiş eksik beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_cdf(t, nu):
    p = 0.5 * betainc(nu / 2.0, 0.5, nu / (nu + t * t))
    return 1.0 - p if t >= 0 else p


def t_ppf(p, nu):
    """Student-t ters dağılımı (p > 0,5): t_cdf(t, ν) = p."""
    lo, hi = 0.0, 1e4
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, nu) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def norm_ppf(p):
    lo, hi = -40.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _col(rows):
    return np.array([r[0] for r in rows], dtype=float)


def chauvenet(x):
    """Tek geçiş Chauvenet ölçütü: n·P(|Z| > |z_i|) < 0,5 olan ölçümler atılır. Döner: (tutulan maske, z, ölçüt z)."""
    n = len(x)
    m, s = x.mean(), x.std(ddof=1)
    z = np.abs(x - m) / s if s > 0 else np.zeros(n)
    zc = norm_ppf(1.0 - 0.25 / n)          # n·2(1−Φ(z_c)) = 0,5
    keep = z <= zc
    return keep, z, zc


# ------------------------------------------------------------------ ölçüm serisi
CONF = ((0.90, "%90"), (0.95, "%95"), (0.99, "%99"))
KCOV = ((1.0, "k = 1  (≈ %68)"), (2.0, "k = 2  (≈ %95)"), (3.0, "k = 3  (≈ %99,7)"))


def _series(v):
    rows = v["data"]
    x = _col(rows)
    if len(x) < 3:
        raise CalcError("En az 3 ölçüm gerekir", "At least 3 readings are needed")
    rej = np.array([], dtype=float)
    zc = float("nan")
    if v["rule"] >= 0.5:
        keep, z, zc = chauvenet(x)
        if x.std(ddof=1) > 0 and keep.sum() >= 3:
            rej, x = x[~keep], x[keep]
    n = len(x)
    mean, s = float(x.mean()), float(x.std(ddof=1))
    sm = s / math.sqrt(n)
    tq = t_ppf(0.5 + v["conf"] / 2.0, n - 1)
    uB = v["aB"] / math.sqrt(3.0)                      # dikdörtgen dağılım: u = a/√3
    uc = math.hypot(sm, uB)
    if rej.size:
        lst = ", ".join(f"{q:.6g}" for q in rej)
        rtxt = (lst.replace(".", ","), lst)
    else:
        rtxt = ("yok", "none")
    return {
        "n": float(len(rows)), "nu": float(n), "mean": mean, "s": s, "cv": 100 * s / abs(mean) if mean else 0.0,
        "sm": sm, "t": tq, "ci": tq * sm, "uB": uB, "uc": uc, "U": v["k"] * uc,
        "zc": zc if v["rule"] >= 0.5 else 0.0, "rej": rtxt,
        "xmin": float(x.min()), "xmax": float(x.max()),
    }


_DATA = [[25.02], [25.04], [24.98], [25.01], [25.03], [25.00], [25.05], [24.99], [25.02], [25.31]]

SERIES = Calc(
    "meas_series", "stats", T("Ölçüm serisi ve Chauvenet", "Measurement series and Chauvenet"),
    T("Tekrarlı ölçümlerin ortalaması, standart sapması ve güven aralığı. Chauvenet ölçütü aykırı ölçümü atar; A türü "
      "(istatistik) ve B türü (çözünürlük, ±a dikdörtgen) belirsizlik birleşik ve genişletilmiş belirsizliğe katılır. "
      "Veriyi Excel'den yapıştırabilirsin (Ctrl+V).",
      "Mean, standard deviation and confidence interval of repeated readings. Chauvenet's criterion rejects an outlier; "
      "type A (statistical) and type B (resolution, ±a rectangular) uncertainties combine into the expanded uncertainty. "
      "Paste data from Excel (Ctrl+V)."),
    [
        In("data", "x_i", T("Ölçümler", "Readings"), "", _DATA, kind="table", cols=("x",)),
        In("rule", "", T("Aykırı değer eleme", "Outlier rejection"), "", 1, choices=((0, T("Yok", "None")),
           (1, T("Chauvenet", "Chauvenet")))),
        In("conf", "", T("Güven düzeyi", "Confidence level"), "", 0.95, choices=CONF),
        In("aB", "a", T("Çözünürlük / alet sınırı (±a)", "Resolution / instrument limit (±a)"), "", 0.005, 0, 1e9, 6, 0.001),
        In("k", "k", T("Kapsam katsayısı", "Coverage factor"), "", 2.0, choices=KCOV),
    ],
    [
        Out("n", "n", T("Ölçüm sayısı", "Number of readings"), "", "girdi"),
        Out("nu", "n'", T("Elemeden sonra", "After rejection"), "", "n − atılan"),
        Out("rej", "", T("Atılan ölçümler", "Rejected readings"), "", "n·P(|Z| > z_i) < 0,5"),
        Out("zc", "z_c", T("Chauvenet sınırı", "Chauvenet limit"), "", "Φ(z_c) = 1 − 1/(4n)"),
        Out("mean", "x̄", T("Ortalama", "Mean"), "", "Σx_i / n'"),
        Out("s", "s", T("Standart sapma", "Standard deviation"), "", "√(Σ(x_i − x̄)² / (n' − 1))"),
        Out("cv", "CV", T("Değişim katsayısı", "Coefficient of variation"), "%", "100·s / x̄"),
        Out("sm", "s_x̄", T("Ortalamanın standart hatası", "Standard error of the mean"), "", "s / √n'"),
        Out("t", "t", T("Student-t katsayısı", "Student t factor"), "", "t(1 − α/2, n' − 1)"),
        Out("ci", "±Δ", T("Güven aralığı yarı genişliği", "Confidence half-width"), "", "t·s / √n'"),
        Out("uB", "u_B", T("B türü belirsizlik", "Type B uncertainty"), "", "a / √3"),
        Out("uc", "u_c", T("Birleşik belirsizlik", "Combined uncertainty"), "", "√(s_x̄² + u_B²)"),
        Out("U", "U", T("Genişletilmiş belirsizlik", "Expanded uncertainty"), "", "k·u_c"),
        Out("xmin", "x_min", T("En küçük (tutulan)", "Minimum (kept)"), ""),
        Out("xmax", "x_max", T("En büyük (tutulan)", "Maximum (kept)"), ""),
    ],
    _series,
    refs=("JCGM 100:2008 (GUM)", "J. R. Taylor, An Introduction to Error Analysis, 6. bölüm (Chauvenet)",
          "TS EN ISO/IEC 17025"),
)


# ------------------------------------------------------------------ belirsizlik yayılımı
VARS = ("a", "b", "c", "d")


def _used(v):
    try:
        return compile_expr(v["f"], VARS).used
    except CalcError:
        return set(VARS)


def _prop(v):
    f = compile_expr(v["f"], VARS)
    if not f.used:
        raise CalcError("İfadede değişken yok (a, b, c, d kullan)", "No variables in the expression (use a, b, c, d)")
    x = {k: v[k] for k in VARS}
    y = f.scalar(**x)
    var, sens = {}, {}
    for k in VARS:
        if k not in f.used:
            var[k], sens[k] = 0.0, 0.0
            continue
        h = 1e-6 * max(abs(x[k]), 1e-3)
        xp, xm = dict(x), dict(x)
        xp[k] += h
        xm[k] -= h
        ck = (f.scalar(**xp) - f.scalar(**xm)) / (2 * h)       # duyarlılık katsayısı ∂f/∂x
        sens[k] = ck
        var[k] = (ck * v["u" + k]) ** 2
    tot = sum(var.values())
    u = math.sqrt(tot)
    pct = {k: (100 * var[k] / tot if tot > 0 else 0.0) for k in VARS}
    dom = max(f.used, key=lambda k: var[k])
    stxt = "  ".join(f"∂f/∂{k} = {sens[k]:.4g}" for k in VARS if k in f.used)
    return {
        "y": y, "u": u, "rel": 100 * u / abs(y) if y else 0.0, "U": v["k"] * u,
        "pa": pct["a"], "pb": pct["b"], "pc": pct["c"], "pd": pct["d"],
        "dom": (f"{dom} (%{pct[dom]:.3g})".replace(".", ","), f"{dom} ({pct[dom]:.3g} %)"),
        "sens": (stxt.replace(".", ","), stxt),
    }


def _vin(k):
    return [
        In(k, k, T(f"{k} değeri", f"Value of {k}"), "", {"a": 12.0, "b": 4.7, "c": 1.0, "d": 1.0}[k], -1e12, 1e12, 6, 0.1,
           show=lambda v, k=k: k in _used(v)),
        In("u" + k, f"u({k})", T(f"{k} standart belirsizliği", f"Standard uncertainty of {k}"), "",
           {"a": 0.05, "b": 0.047, "c": 0.0, "d": 0.0}[k], 0, 1e12, 6, 0.01, show=lambda v, k=k: k in _used(v)),
    ]


PROP = Calc(
    "uncertainty", "stats", T("Belirsizlik yayılımı (GUM)", "Uncertainty propagation (GUM)"),
    T("Dolaylı ölçüm y = f(a, b, c, d): duyarlılık katsayıları sayısal türevle, birleşik standart belirsizlik birinci "
      "mertebe GUM formülüyle (ilintisiz girdiler). İşlev olarak sin, cos, exp, ln, sqrt, ^ kullanılabilir; ondalık "
      "ayırıcı nokta. Her değişkenin payı en büyük belirsizlik kaynağını gösterir.",
      "Indirect measurement y = f(a, b, c, d): sensitivity coefficients by numerical derivative, combined standard "
      "uncertainty by the first-order GUM formula (uncorrelated inputs). sin, cos, exp, ln, sqrt, ^ are allowed; "
      "decimal point. Each variable's share shows the dominant source."),
    [In("f", "y = f", T("İşlev", "Function"), "", "a^2/b", kind="text")]
    + [i for k in VARS for i in _vin(k)]
    + [In("k", "k", T("Kapsam katsayısı", "Coverage factor"), "", 2.0, choices=KCOV)],
    [
        Out("y", "y", T("Sonuç", "Result"), "", "f(a, b, c, d)"),
        Out("u", "u_c", T("Birleşik standart belirsizlik", "Combined standard uncertainty"), "", "√Σ(∂f/∂x_i · u_i)²"),
        Out("rel", "u_c/y", T("Bağıl belirsizlik", "Relative uncertainty"), "%", "100·u_c / |y|"),
        Out("U", "U", T("Genişletilmiş belirsizlik", "Expanded uncertainty"), "", "k·u_c"),
        Out("dom", "", T("En büyük kaynak", "Dominant source"), ""),
        Out("pa", "p_a", T("a payı", "Share of a"), "%", "(∂f/∂a · u_a)² / u_c²"),
        Out("pb", "p_b", T("b payı", "Share of b"), "%", "(∂f/∂b · u_b)² / u_c²"),
        Out("pc", "p_c", T("c payı", "Share of c"), "%", "(∂f/∂c · u_c)² / u_c²"),
        Out("pd", "p_d", T("d payı", "Share of d"), "%", "(∂f/∂d · u_d)² / u_c²"),
        Out("sens", "", T("Duyarlılık katsayıları", "Sensitivity coefficients"), ""),
    ],
    _prop,
    refs=("JCGM 100:2008 (GUM), 5.1", "EA-4/02 M:2022"),
)

CALCS = [SERIES, PROP]

# ------------------------------------------------------------------ doğrulama
_TAYLOR = [[3.8], [3.5], [3.9], [3.9], [3.4], [1.8]]
CASES = [
    Case("meas_series", T("Taylor örneği: 1,8 atılır", "Taylor example: 1.8 rejected"),
         {"data": _TAYLOR, "rule": 1, "conf": 0.95, "aB": 0.0},
         {"nu": 5, "mean": 3.70, "s": 0.234521, "t": 2.776445, "ci": 0.291186},
         tol=0.002, source="J. R. Taylor, An Introduction to Error Analysis, 2. bs., örnek 6.2 (x̄ = 3,7, σ ≈ 0,24); "
                           "t(0,975; 4) = 2,776 Student-t tablosu; s ve Δ elle"),
    Case("meas_series", T("Elemesiz, B türü katkılı", "No rejection, with type B"),
         {"data": [[10.0], [10.2], [9.9], [10.1], [10.3], [9.8], [10.0], [10.1], [9.9], [10.2]], "rule": 0,
          "conf": 0.95, "aB": 0.05, "k": 2.0},
         {"mean": 10.05, "s": 0.158114, "t": 2.262157, "uB": 0.0288675, "uc": 0.0577350, "U": 0.115470},
         tol=0.002, source="Elle hesap: Σ(x−x̄)² = 0,225, s = √(0,225/9); t(0,975; 9) = 2,262 (tablo); "
                           "u_B = 0,05/√3, u_c = √(0,05² + 0,02887²)"),
    Case("uncertainty", T("Güç P = V²/R", "Power P = V²/R"),
         {"f": "a^2/b", "a": 12, "ua": 0.05, "b": 4.7, "ub": 0.047, "k": 2},
         {"y": 30.6383, "u": 0.398822, "rel": 1.30172, "U": 0.797644, "pa": 40.984, "pb": 59.016},
         tol=0.001, source="Elle hesap: ∂P/∂V = 2V/R = 5,1064, ∂P/∂R = −V²/R² = −6,5188; "
                           "u = √(0,25532² + 0,30638²); bağıl = √((2·0,05/12)² + (0,047/4,7)²)"),
    Case("uncertainty", T("Silindir yoğunluğu ρ = 4m/(πd²h)", "Cylinder density ρ = 4m/(πd²h)"),
         {"f": "4*a/(pi*b^2*c)", "a": 100, "ua": 0.1, "b": 20, "ub": 0.02, "c": 40, "uc": 0.05},
         {"y": 0.00795775, "rel": 0.256174},
         tol=0.001, source="Elle hesap (çarpım kuralı): u/ρ = √((0,1/100)² + (2·0,02/20)² + (0,05/40)²) = 0,25617 %"),
]


# ------------------------------------------------------------------ denetimler
def _chk_series(v, r):
    out = []
    nu = r.get("nu", 0)
    if nu < 5:
        out.append((WARN, T(f"Az ölçüm (n' = {nu:.0f}): güven aralığı geniş, Chauvenet güvenilmez",
                            f"Few readings (n' = {nu:.0f}): wide interval, Chauvenet unreliable")))
    else:
        out.append((OK, T(f"Ölçüm sayısı yeterli (n' = {nu:.0f})", f"Enough readings (n' = {nu:.0f})")))
    k = r.get("n", 0) - nu
    if k > 1 or (r.get("n", 0) and k / r["n"] > 0.1):
        out.append((WARN, T(f"{k:.0f} ölçüm atıldı: ölçme düzeneğini gözden geçir",
                            f"{k:.0f} readings rejected: review the setup")))
    if r.get("uB", 0) > r.get("sm", 0) and r.get("sm", 0) > 0:
        out.append((OK, T("B türü belirsizlik baskın: daha çok ölçüm sonucu iyileştirmez",
                          "Type B dominates: more readings will not help")))
    return out


def _chk_prop(v, r):
    out = []
    if r.get("rel", 0) > 10:
        out.append((BAD, T(f"Bağıl belirsizlik büyük (%{r['rel']:.3g}): birinci mertebe yaklaşım zayıf kalabilir",
                           f"Large relative uncertainty ({r['rel']:.3g} %): first-order approximation may be poor")))
    else:
        out.append((OK, T("Birinci mertebe yaklaşım için belirsizlik küçük", "Uncertainty small enough for first order")))
    return out


CHECKS = {"meas_series": _chk_series, "uncertainty": _chk_prop}
GROUPS = {
    "uncertainty": {"in": [(T("İşlev", "Function"), "f"), (T("Değişkenler", "Variables"), "a"),
                           (T("Sonuç", "Result"), "k")]},
}
