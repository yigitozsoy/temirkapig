"""Lineer cebir: doğrusal denklem takımı Ax = b (kısmi pivotlu Gauss eliminasyonu / LU; determinant, rank, koşul sayısı,
kalan) ve özdeğerler (Gershgorin daireleri, spektral yarıçap, simetrik matriste gerçek özdeğer ve dik özvektörler)."""
import math

import numpy as np

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN

T = lambda a, b: (a, b)  # noqa: E731


def _num(x, tr):
    s = f"{x:.6g}"
    return s.replace(".", ",") if tr else s


def _vec(name, x):
    tr = "  ".join(f"{name}{i + 1} = {_num(q, True)}" for i, q in enumerate(x))
    en = "  ".join(f"{name}{i + 1} = {_num(q, False)}" for i, q in enumerate(x))
    return (tr, en)


def lu_solve(A, b):
    """Kısmi pivotlu Gauss eliminasyonu. Döner: (x, det, pivot değişimi sayısı)."""
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float).reshape(-1)
    n = len(b)
    swaps = 0
    scale = max(np.abs(A).max(), 1e-300)
    for k in range(n - 1):
        p = k + int(np.argmax(np.abs(A[k:, k])))
        if abs(A[p, k]) <= 1e-13 * scale:
            raise CalcError("Matris tekil (ya da tekile çok yakın): tek çözüm yok",
                            "Matrix is singular (or nearly so): no unique solution")
        if p != k:
            A[[k, p]] = A[[p, k]]
            b[[k, p]] = b[[p, k]]
            swaps += 1
        m = A[k + 1:, k] / A[k, k]
        A[k + 1:, k:] -= np.outer(m, A[k, k:])
        b[k + 1:] -= m * b[k]
    if abs(A[-1, -1]) <= 1e-13 * scale:
        raise CalcError("Matris tekil (ya da tekile çok yakın): tek çözüm yok",
                        "Matrix is singular (or nearly so): no unique solution")
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - A[i, i + 1:] @ x[i + 1:]) / A[i, i]
    det = float(np.prod(np.diag(A))) * (-1) ** swaps
    return x, det, swaps


def _square(v, key="A"):
    A = np.array(v[key], dtype=float)
    if A.shape[0] != A.shape[1]:
        raise CalcError(f"A kare matris olmalı (şimdi {A.shape[0]}×{A.shape[1]})",
                        f"A must be square (now {A.shape[0]}×{A.shape[1]})")
    if A.shape[0] > 50:
        raise CalcError("En çok 50×50", "At most 50×50")
    return A


def _linsolve(v):
    A = _square(v)
    b = np.array(v["b"], dtype=float)
    n = A.shape[0]
    if b.shape[1] != 1:
        b = b[:, :1]
    if b.shape[0] != n:
        raise CalcError(f"b'nin satır sayısı A ile aynı olmalı ({n})", f"b must have {n} rows like A")
    rank = int(np.linalg.matrix_rank(A))
    x, det, _sw = lu_solve(A, b)
    res = float(np.linalg.norm(A @ x - b[:, 0]))
    cond = float(np.linalg.cond(A))
    return {
        "x": _vec("x", x), "x1": float(x[0]), "xn": float(np.linalg.norm(x)), "det": det, "rank": float(rank),
        "cond": cond, "res": res, "lost": max(0.0, math.log10(cond)) if cond > 0 else 0.0, "_x": x,
    }


LINSOLVE = Calc(
    "linsolve", "linalg", T("Doğrusal denklem takımı", "Linear system"),
    T("Ax = b: kısmi pivotlu Gauss eliminasyonu (LU). Determinant pivotların çarpımı, koşul sayısı κ₂ = σ_max/σ_min; "
      "log₁₀ κ, yuvarlamada kaybedilebilecek basamak sayısıdır. Matrisi Excel'den yapıştırabilirsin; satır / sütun "
      "düğmeleriyle boyut değişir.",
      "Ax = b by Gaussian elimination with partial pivoting (LU). The determinant is the product of pivots, condition "
      "number κ₂ = σ_max/σ_min; log₁₀ κ is the number of digits that may be lost. Paste the matrix from Excel; resize "
      "with the row / column buttons."),
    [
        In("A", "A", T("Katsayı matrisi", "Coefficient matrix"), "",
           [[3, -0.1, -0.2], [0.1, 7, -0.3], [0.3, -0.2, 10]], kind="matrix"),
        In("b", "b", T("Sağ taraf", "Right-hand side"), "", [[7.85], [-19.3], [71.4]], kind="table", cols=("b",)),
    ],
    [
        Out("x", "x", T("Çözüm", "Solution"), "", "A⁻¹·b (LU geri yerine koyma)"),
        Out("x1", "x_1", T("İlk bilinmeyen", "First unknown"), ""),
        Out("xn", "‖x‖", T("Çözüm normu", "Solution norm"), "", "√Σx_i²"),
        Out("det", "det A", T("Determinant", "Determinant"), "", "(−1)ˢ · Π u_ii"),
        Out("rank", "r", T("Rank", "Rank"), ""),
        Out("cond", "κ₂", T("Koşul sayısı", "Condition number"), "", "σ_max / σ_min"),
        Out("lost", "log κ", T("Kaybedilebilecek basamak", "Digits that may be lost"), "", "log₁₀ κ₂"),
        Out("res", "‖r‖", T("Kalan normu", "Residual norm"), "", "‖A·x − b‖"),
    ],
    _linsolve,
    refs=("S. C. Chapra, R. P. Canale, Numerical Methods for Engineers, 9–10. bölümler",
          "G. Strang, Introduction to Linear Algebra"),
)


def _eigen(v):
    A = _square(v)
    n = A.shape[0]
    sym = bool(np.allclose(A, A.T, rtol=1e-10, atol=1e-12 * max(1.0, np.abs(A).max())))
    if sym:
        lam, vec = np.linalg.eigh(A)
        lam = lam[::-1]
        vec = vec[:, ::-1]
        txt = _vec("λ", lam)
    else:
        lam, vec = np.linalg.eig(A)
        order = np.argsort(-np.abs(lam))
        lam, vec = lam[order], vec[:, order]

        def c(z, tr):
            if abs(z.imag) < 1e-12 * max(1.0, abs(z)):
                return _num(z.real, tr)
            sg = "+" if z.imag >= 0 else "−"
            return f"{_num(z.real, tr)} {sg} {_num(abs(z.imag), tr)}i"
        txt = tuple("  ".join(f"λ{i + 1} = {c(z, tr)}" for i, z in enumerate(lam)) for tr in (True, False))
    rho = float(np.max(np.abs(lam)))
    tr_ = float(np.trace(A))
    det = float(np.linalg.det(A))
    real = bool(np.all(np.abs(np.imag(lam)) < 1e-12 * max(1.0, rho)))
    if sym:
        cls = (T("pozitif tanımlı", "positive definite") if lam.min() > 0 else
               T("pozitif yarı tanımlı", "positive semi-definite") if lam.min() >= -1e-12 * rho else
               T("negatif tanımlı", "negative definite") if lam.max() < 0 else T("belirsiz", "indefinite"))
    else:
        cls = T("simetrik değil", "not symmetric")
    v1 = np.real(vec[:, 0])
    v1 = v1 / (v1[np.argmax(np.abs(v1))] or 1.0)
    return {
        "lam": txt, "rho": rho, "tr": tr_, "det": det, "cls": cls,
        "sym": T("evet", "yes") if sym else T("hayır", "no"),
        "real": T("hepsi gerçek", "all real") if real else T("karmaşık var", "complex present"),
        "v1": _vec("v", v1), "n": float(n), "_lam": lam,
    }


EIGEN = Calc(
    "eigen", "linalg", T("Özdeğerler", "Eigenvalues"),
    T("A matrisinin özdeğerleri ve baskın özvektörü. Simetrik matriste özdeğerler gerçek (tanımlılık sınıfı da "
      "verilir); simetrik olmayanda karmaşık olabilir. Çizim: karmaşık düzlemde özdeğerler ve Gershgorin daireleri "
      "(her özdeğer bir dairenin içindedir).",
      "Eigenvalues and dominant eigenvector of A. For a symmetric matrix the eigenvalues are real (definiteness is "
      "reported); otherwise they may be complex. Drawing: eigenvalues in the complex plane with Gershgorin discs "
      "(every eigenvalue lies inside one)."),
    [In("A", "A", T("Matris", "Matrix"), "", [[2, 0, 0], [0, 3, 4], [0, 4, 9]], kind="matrix")],
    [
        Out("lam", "λ", T("Özdeğerler", "Eigenvalues"), "", "det(A − λI) = 0"),
        Out("rho", "ρ(A)", T("Spektral yarıçap", "Spectral radius"), "", "max |λ_i|"),
        Out("tr", "tr A", T("İz", "Trace"), "", "Σa_ii = Σλ_i"),
        Out("det", "det A", T("Determinant", "Determinant"), "", "Πλ_i"),
        Out("sym", "", T("Simetrik", "Symmetric"), ""),
        Out("real", "", T("Özdeğerler", "Eigenvalues"), ""),
        Out("cls", "", T("Tanımlılık", "Definiteness"), ""),
        Out("v1", "v₁", T("Baskın özvektör", "Dominant eigenvector"), "", "A·v₁ = λ₁·v₁ (en büyük bileşen 1)"),
    ],
    _eigen,
    refs=("G. Strang, Introduction to Linear Algebra, 6. bölüm", "S. A. Gershgorin (1931)"),
)

CALCS = [LINSOLVE, EIGEN]

CASES = [
    Case("linsolve", T("3×3 Gauss eliminasyonu", "3×3 Gaussian elimination"), {},
         {"x1": 3.0, "xn": 8.015610, "det": 210.353, "rank": 3},
         tol=1e-4, source="Chapra & Canale, Numerical Methods for Engineers, örnek 9.5 (x = 3; −2,5; 7); det ve ‖x‖ elle "
                          "(kofaktör açılımı: 3·69,94 + 0,1·1,09 − 0,2·(−2,12))"),
    Case("linsolve", T("2×2", "2×2"), {"A": [[2, 1], [1, 3]], "b": [[3], [5]]},
         {"x1": 0.8, "xn": 1.612452, "det": 5.0, "cond": 2.618034},
         tol=1e-5, source="Elle hesap: Cramer x = (4/5, 7/5); κ₂ = λ_max/λ_min = (5+√5)/(5−√5) (simetrik)"),
    Case("eigen", T("Simetrik 3×3", "Symmetric 3×3"), {}, {"rho": 11.0, "tr": 14.0, "det": 22.0},
         tol=1e-6, source="Elle hesap: blok [2] ve [[3, 4], [4, 9]] → λ = 2; 1; 11 (λ² − 12λ + 11 = 0)"),
    Case("eigen", T("Simetrik olmayan 2×2", "Non-symmetric 2×2"), {"A": [[4, 1], [2, 3]]},
         {"rho": 5.0, "tr": 7.0, "det": 10.0},
         tol=1e-6, source="Elle hesap: λ² − 7λ + 10 = 0 → λ = 5; 2"),
]


def _chk_lin(v, r):
    out = []
    lost = r.get("lost", 0)
    if lost > 10:
        out.append((BAD, T(f"Kötü koşullu (κ ≈ 10^{lost:.0f}): sonuç güvenilmez", f"Ill-conditioned (κ ≈ 10^{lost:.0f})")))
    elif lost > 4:
        out.append((WARN, T(f"Koşul sayısı büyük: ≈{lost:.0f} basamak kaybolabilir",
                            f"Large condition number: ≈{lost:.0f} digits may be lost")))
    else:
        out.append((OK, T("İyi koşullu", "Well-conditioned")))
    return out


CHECKS = {"linsolve": _chk_lin}
