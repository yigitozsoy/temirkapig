"""Sayısal analiz: belirli integral (yamuk, Simpson 1/3, Gauss–Legendre) ve kök bulma (ikiye bölme, regula falsi,
Newton–Raphson, kiriş). İşlev metin olarak yazılır (calc.expr: güvenli, numpy ile)."""
import math

import numpy as np

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN
from .expr import compile_expr

T = lambda a, b: (a, b)  # noqa: E731


def _fx(src):
    return compile_expr(src, ("x",))


def _arr(f, x):
    y = np.asarray(f(x=x), dtype=float)
    return np.broadcast_to(y, np.shape(x)).astype(float)


# ------------------------------------------------------------------ integral
def trap(f, a, b, n):
    x = np.linspace(a, b, n + 1)
    y = _arr(f, x)
    h = (b - a) / n
    return h * (0.5 * y[0] + y[1:-1].sum() + 0.5 * y[-1])


def simpson(f, a, b, n):
    if n % 2:
        raise CalcError("Simpson 1/3 için aralık sayısı çift olmalı", "Simpson 1/3 needs an even number of intervals")
    x = np.linspace(a, b, n + 1)
    y = _arr(f, x)
    h = (b - a) / n
    return h / 3 * (y[0] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum() + y[-1])


def gauss(f, a, b, npt, panels=1):
    t, w = np.polynomial.legendre.leggauss(int(npt))
    edges = np.linspace(a, b, panels + 1)
    tot = 0.0
    for lo, hi in zip(edges, edges[1:]):
        x = 0.5 * (hi - lo) * t + 0.5 * (hi + lo)
        tot += 0.5 * (hi - lo) * float(np.dot(w, _arr(f, x)))
    return tot


METHODS = ((1, T("Yamuk (bileşik)", "Trapezoidal (composite)")), (2, T("Simpson 1/3 (bileşik)", "Simpson 1/3 (composite)")),
           (3, T("Gauss–Legendre", "Gauss–Legendre")))


def _integral(v):
    f = _fx(v["f"])
    a, b, n, ng = v["a"], v["b"], int(round(v["n"])), int(round(v["ng"]))
    if not b > a:
        raise CalcError("Üst sınır alt sınırdan büyük olmalı", "Upper limit must exceed lower limit")
    It, Ig = trap(f, a, b, n), gauss(f, a, b, ng)
    Is = simpson(f, a, b, n + (n % 2))
    ref = gauss(f, a, b, 20, 400)
    ref2 = gauss(f, a, b, 20, 200)
    vals = (It, Is, Ig, ref)
    if not all(math.isfinite(q) for q in vals):
        raise CalcError("İşlev aralıkta tanımsız ya da sonsuz", "Function undefined or infinite on the interval")
    if v["method"] == 2 and n % 2:
        raise CalcError("Simpson 1/3 için aralık sayısı çift olmalı", "Simpson 1/3 needs an even number of intervals")
    I = {1: It, 2: Is, 3: Ig}[int(v["method"])]
    err = I - ref
    h = (b - a) / n
    return {
        "I": I, "Iref": ref, "err": err, "rel": 100 * abs(err) / abs(ref) if ref else abs(err),
        "It": It, "Is": Is, "Ig": Ig, "h": h, "refacc": abs(ref - ref2),
        "mean": ref / (b - a),
    }


INTEGRAL = Calc(
    "integral", "numeric", T("Sayısal integral", "Numerical integration"),
    T("∫ f(x) dx belirli integrali: bileşik yamuk ve Simpson 1/3 kuralı (n aralık), Gauss–Legendre (n nokta). Başvuru "
      "değeri 400 panelli 20 noktalı Gauss ile; seçilen yöntemin hatası ona göre. İşlev metni: x^2*sin(x), exp(-x^2), "
      "sqrt(1+x^3)…; ondalık ayırıcı nokta.",
      "Definite integral ∫ f(x) dx: composite trapezoidal and Simpson 1/3 rules (n intervals), Gauss–Legendre (n "
      "points). Reference by 20-point Gauss on 400 panels; the selected method's error is relative to it. Function text: "
      "x^2*sin(x), exp(-x^2), sqrt(1+x^3)…; decimal point."),
    [
        In("f", "f(x)", T("İşlev", "Function"), "", "0.2+25*x-200*x^2+675*x^3-900*x^4+400*x^5", kind="text"),
        In("a", "a", T("Alt sınır", "Lower limit"), "", 0.0, -1e9, 1e9, 6, 0.1),
        In("b", "b", T("Üst sınır", "Upper limit"), "", 0.8, -1e9, 1e9, 6, 0.1),
        In("method", "", T("Yöntem", "Method"), "", 2, choices=METHODS),
        In("n", "n", T("Aralık sayısı (yamuk, Simpson)", "Intervals (trapezoid, Simpson)"), "", 4, 1, 10000, 0, 1),
        In("ng", "n_G", T("Gauss nokta sayısı", "Gauss points"), "", 3, 1, 20, 0, 1),
    ],
    [
        Out("I", "I", T("İntegral (seçilen yöntem)", "Integral (selected method)"), "", "Σ w_i f(x_i)"),
        Out("Iref", "I_ref", T("Başvuru değeri", "Reference value"), "", "Gauss 20 nokta × 400 panel"),
        Out("err", "E", T("Hata", "Error"), "", "I − I_ref"),
        Out("rel", "|E|/I", T("Bağıl hata", "Relative error"), "%", "100·|E| / |I_ref|"),
        Out("It", "I_T", T("Yamuk", "Trapezoidal"), "", "h·(f_0/2 + Σf_i + f_n/2)"),
        Out("Is", "I_S", T("Simpson 1/3", "Simpson 1/3"), "", "h/3·(f_0 + 4Σf_tek + 2Σf_çift + f_n)"),
        Out("Ig", "I_G", T("Gauss–Legendre", "Gauss–Legendre"), "", "(b−a)/2 · Σ w_i f(x_i)"),
        Out("h", "h", T("Adım", "Step"), "", "(b − a)/n"),
        Out("mean", "f̄", T("Ortalama değer", "Mean value"), "", "I_ref / (b − a)"),
        Out("refacc", "δ_ref", T("Başvuru değerinin doğruluğu", "Reference accuracy"), "", "|I_400 − I_200|"),
    ],
    _integral,
    refs=("S. C. Chapra, R. P. Canale, Numerical Methods for Engineers, 21–22. bölümler",
          "R. L. Burden, J. D. Faires, Numerical Analysis, 4. bölüm"),
)


# ------------------------------------------------------------------ kök bulma
ROOTM = ((1, T("İkiye bölme", "Bisection")), (2, T("Regula falsi", "False position")),
         (3, T("Newton–Raphson", "Newton–Raphson")), (4, T("Kiriş (sekant)", "Secant")))


def solve_root(f, a, b, method, tol, maxit):
    """Döner: (kök, iterasyon listesi [(x, f(x))], yakınsadı mı)."""
    F = lambda x: f.scalar(x=x)  # noqa: E731
    its = []
    if method in (1, 2):
        fa, fb = F(a), F(b)
        if fa * fb > 0:
            raise CalcError("Aralığın uçlarında f(x) aynı işaretli: kökü kapsayan bir [a, b] seç",
                            "f(x) has the same sign at both ends: choose [a, b] that brackets the root")
        x_old = None
        for _ in range(maxit):
            x = 0.5 * (a + b) if method == 1 else b - fb * (a - b) / (fa - fb)
            fx = F(x)
            its.append((x, fx))
            if fx == 0 or (x_old is not None and abs(x - x_old) <= tol * max(1.0, abs(x))):
                return x, its, True
            if fa * fx < 0:
                b, fb = x, fx
            else:
                a, fa = x, fx
            x_old = x
        return its[-1][0], its, False
    if method == 3:
        x = a
        for _ in range(maxit):
            fx = F(x)
            h = 1e-6 * max(1.0, abs(x))
            d = (F(x + h) - F(x - h)) / (2 * h)
            if d == 0 or not math.isfinite(d):
                raise CalcError("Türev sıfır: Newton ilerleyemiyor, başka başlangıç seç",
                                "Zero derivative: Newton cannot proceed, choose another start")
            xn = x - fx / d
            its.append((xn, F(xn)))
            if abs(xn - x) <= tol * max(1.0, abs(xn)):
                return xn, its, True
            x = xn
        return x, its, False
    x0, x1 = a, b
    f0, f1 = F(x0), F(x1)
    for _ in range(maxit):
        if f1 == f0:
            break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        f2 = F(x2)
        its.append((x2, f2))
        if abs(x2 - x1) <= tol * max(1.0, abs(x2)):
            return x2, its, True
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, its, False


def _root(v):
    f = _fx(v["f"])
    m = int(v["method"])
    tol = 10 ** (-v["dig"])
    x, its, ok = solve_root(f, v["a"], v["b"], m, tol, int(v["maxit"]))
    if not its:
        raise CalcError("Yineleme başlamadı (f(a) = f(b))", "Iteration did not start (f(a) = f(b))")
    fx = f.scalar(x=x)
    est = abs(its[-1][0] - its[-2][0]) if len(its) > 1 else abs(its[-1][0] - v["a"])
    return {
        "x": x, "fx": fx, "it": float(len(its)), "est": est,
        "conv": T("yakınsadı", "converged") if ok else T("yakınsamadı (yineleme sınırı)", "not converged (limit)"),
        "_its": its,
    }


ROOT = Calc(
    "root", "numeric", T("Kök bulma", "Root finding"),
    T("f(x) = 0 denkleminin kökü: kapalı yöntemler (ikiye bölme, regula falsi) [a, b] aralığında işaret değişimi ister; "
      "açık yöntemlerde Newton–Raphson a'dan başlar (türev sayısal), kiriş yöntemi a ve b'den. Durdurma: ardışık iki "
      "tahmin arasındaki bağıl fark < 10⁻ᵈ.",
      "Root of f(x) = 0: bracketing methods (bisection, false position) need a sign change on [a, b]; among open methods "
      "Newton–Raphson starts at a (numerical derivative), the secant method from a and b. Stop: relative change "
      "between two estimates < 10⁻ᵈ."),
    [
        In("f", "f(x)", T("İşlev", "Function"), "", "exp(-x) - x", kind="text"),
        In("method", "", T("Yöntem", "Method"), "", 3, choices=ROOTM),
        In("a", "a", T("Alt uç / başlangıç", "Lower end / start"), "", 0.0, -1e9, 1e9, 6, 0.1),
        In("b", "b", T("Üst uç / ikinci tahmin", "Upper end / second guess"), "", 1.0, -1e9, 1e9, 6, 0.1,
           show=lambda v: v["method"] != 3),
        In("dig", "d", T("Basamak (tolerans 10⁻ᵈ)", "Digits (tolerance 10⁻ᵈ)"), "", 8, 1, 14, 0, 1),
        In("maxit", "N", T("En çok yineleme", "Maximum iterations"), "", 50, 1, 1000, 0, 1),
    ],
    [
        Out("x", "x*", T("Kök", "Root"), "", "f(x*) = 0"),
        Out("fx", "f(x*)", T("Kalan", "Residual"), "", "f(x*)"),
        Out("it", "i", T("Yineleme sayısı", "Iterations"), ""),
        Out("est", "ε", T("Son adım büyüklüğü", "Last step size"), "", "|x_i − x_i−1|"),
        Out("conv", "", T("Durum", "Status"), ""),
    ],
    _root,
    refs=("S. C. Chapra, R. P. Canale, Numerical Methods for Engineers, 5–6. bölümler",),
)

CALCS = [INTEGRAL, ROOT]

_POLY = "0.2+25*x-200*x^2+675*x^3-900*x^4+400*x^5"
CASES = [
    Case("integral", T("Polinom, n = 4", "Polynomial, n = 4"), {"f": _POLY, "a": 0, "b": 0.8, "n": 4, "method": 2},
         {"Iref": 1.640533, "It": 1.4848, "Is": 1.623467},
         tol=0.001, source="Chapra & Canale, Numerical Methods for Engineers, örnek 21.2 (yamuk n = 4: 1,4848) ve "
                           "21.5 (Simpson n = 4: 1,623467); tam değer 1,640533"),
    Case("integral", T("∫ sin x, 0…π", "∫ sin x, 0…π"), {"f": "sin(x)", "a": 0, "b": 3.141592653589793, "n": 4,
                                                        "ng": 3, "method": 3},
         {"Iref": 2.0, "It": 1.896119, "Is": 2.004560, "Ig": 2.001389},
         tol=0.0005, source="Elle hesap: yamuk (π/8)·2·(√2/2 + 1 + √2/2); Simpson (π/12)·(4√2 + 2); "
                            "Gauss 3 nokta (π/2)(8/9 + 10/9·sin(π/2·(1 − √0,6)))"),
    Case("root", T("e⁻ˣ − x = 0, Newton", "e⁻ˣ − x = 0, Newton"), {"f": "exp(-x) - x", "a": 0, "method": 3},
         {"x": 0.56714329}, tol=1e-7, source="Chapra & Canale, örnek 6.3 (kök 0,56714329)"),
    Case("root", T("x³ − x − 2, ikiye bölme", "x³ − x − 2, bisection"), {"f": "x^3 - x - 2", "a": 1, "b": 2,
                                                                        "method": 1, "dig": 10, "maxit": 100},
         {"x": 1.5213797068}, tol=1e-8, source="Burden & Faires, Numerical Analysis, 2.1 alıştırması; Cardano ile "
                                               "elle: x = ∛(1 + √(26/27)) + ∛(1 − √(26/27)) = 1,5213797"),
    Case("root", T("cos x − x, kiriş", "cos x − x, secant"), {"f": "cos(x) - x", "a": 0.5, "b": 0.7854, "method": 4},
         {"x": 0.7390851332}, tol=1e-8, source="Burden & Faires, Numerical Analysis, örnek 2.3.3 (p = 0,7390851332)"),
]


def _chk_integral(v, r):
    out = []
    rel = r.get("rel", 0)
    if rel > 1:
        out.append((WARN, T(f"Bağıl hata %{rel:.3g}: aralık sayısını artır", f"Relative error {rel:.3g} %: increase n")))
    else:
        out.append((OK, T("Seçilen yöntemin hatası %1'in altında", "Selected method error below 1 %")))
    if r.get("refacc", 0) > 1e-6 * max(1.0, abs(r.get("Iref", 0))):
        out.append((BAD, T("Başvuru değeri yakınsamıyor: işlev tekil ya da çok salınımlı olabilir",
                           "Reference does not converge: function may be singular or highly oscillatory")))
    return out


def _chk_root(v, r):
    if isinstance(r.get("conv"), tuple) and r["conv"][1] != "converged":
        return [(BAD, T("Yineleme sınırında yakınsamadı", "Did not converge within the iteration limit"))]
    return [(OK, T("Yakınsadı", "Converged"))]


CHECKS = {"integral": _chk_integral, "root": _chk_root}
