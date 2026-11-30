"""Mekanizmalar: dört çubuk (Grashof, konum / hız / ivme, iletim açısı, bağlama eğrisi, hızlı dönüş oranı),
krank-biyel (piston yolu, hızı, ivmesi; gaz ve atalet kuvvetleri, biyel kuvveti, yan kuvvet, krank momenti)."""
import math

from .base import Calc, CalcError, In, Out


# ---------------------------------------------------------------- dört çubuk
def fourbar_pos(a, b, c, d, t2):
    """Açık kol konumu: (A, B, θ₃, θ₄) ya da kurulamıyorsa None. O₂ = (0, 0), O₄ = (d, 0); B, A → O₄ yönünün solunda."""
    A = (a * math.cos(t2), a * math.sin(t2))
    dx, dy = d - A[0], -A[1]
    e = math.hypot(dx, dy)
    if e < 1e-12 or e > b + c or e < abs(b - c):
        return None
    x = (b * b - c * c + e * e) / (2 * e)
    h = math.sqrt(max(b * b - x * x, 0.0))
    ux, uy = dx / e, dy / e
    B = (A[0] + x * ux - h * uy, A[1] + x * uy + h * ux)
    return A, B, math.atan2(B[1] - A[1], B[0] - A[0]), math.atan2(B[1], B[0] - d)


def _solve2(m11, m12, m21, m22, r1, r2):
    det = m11 * m22 - m12 * m21
    if abs(det) < 1e-12:
        return float("nan"), float("nan")
    return (r1 * m22 - m12 * r2) / det, (m11 * r2 - r1 * m21) / det


def fourbar_vel(a, b, c, t2, t3, t4, w2, al2=0.0):
    """ω₃, ω₄, α₃, α₄: a·e₂ + b·e₃ − c·e₄ = d döngüsünün birinci ve ikinci türevi."""
    s2, c2, s3, c3, s4, c4 = math.sin(t2), math.cos(t2), math.sin(t3), math.cos(t3), math.sin(t4), math.cos(t4)
    m = (-b * s3, c * s4, b * c3, -c * c4)
    w3, w4 = _solve2(*m, a * s2 * w2, -a * c2 * w2)
    rx = a * al2 * s2 + a * w2 * w2 * c2 + b * w3 * w3 * c3 - c * w4 * w4 * c4
    ry = -a * al2 * c2 + a * w2 * w2 * s2 + b * w3 * w3 * s3 - c * w4 * w4 * s4
    al3, al4 = _solve2(*m, rx, ry)
    return w3, w4, al3, al4


def grashof(a, b, c, d):
    """(sınıf (TR, EN), Grashof mu). a krank, b biyel, c sarkaç, d sabit uzuv."""
    L = sorted([a, b, c, d])
    g = L[0] + L[3] - (L[1] + L[2])
    if abs(g) < 1e-9 * L[3]:
        return ("değişim noktası (s + l = p + q)", "change point (s + l = p + q)"), True
    if g > 0:
        return ("üç sarkaçlı (Grashof değil)", "triple rocker (non-Grashof)"), False
    s = L[0]
    if s == d:
        return ("çift kol (çift krank)", "drag link (double crank)"), True
    if s == a:
        return ("kol-sarkaç (krank-sarkaç)", "crank-rocker"), True
    if s == c:
        return ("sarkaç-kol (çıkış tam döner)", "rocker-crank (output rotates)"), True
    return ("çift sarkaç (Grashof)", "double rocker (Grashof)"), True


def fourbar_scan(a, b, c, d, n=1440):
    """Kurulabilen krank açıları için [(θ₂, A, B, θ₃, θ₄)] (tam tur taraması)."""
    out = []
    for k in range(n):
        t2 = 2 * math.pi * k / n
        p = fourbar_pos(a, b, c, d, t2)
        if p:
            out.append((t2,) + p)
    return out


def coupler_point(A, t3, p, dl):
    return A[0] + p * math.cos(t3 + dl), A[1] + p * math.sin(t3 + dl)


def _fourbar(v):
    a, b, c, d = v["a"], v["b"], v["c"], v["d"]
    if min(a, b, c, d) <= 0:
        raise CalcError("Uzuvlar pozitif olmalı", "Link lengths must be positive")
    L = sorted([a, b, c, d])
    if L[3] >= L[0] + L[1] + L[2]:
        raise CalcError("En uzun uzuv diğer üçünün toplamından kısa olmalı",
                        "The longest link must be shorter than the other three combined")
    kind, gras = grashof(a, b, c, d)
    t2 = math.radians(v["th2"])
    P = fourbar_pos(a, b, c, d, t2)
    if P is None:
        raise CalcError("Mekanizma bu krank açısında kurulamıyor: θ₂'yi değiştirin",
                        "The linkage cannot be assembled at this crank angle: change θ₂")
    A, B, t3, t4 = P
    w2 = 2 * math.pi * v["n"] / 60
    w3, w4, al3, al4 = fourbar_vel(a, b, c, t2, t3, t4, w2)
    mu = lambda x3, x4: math.degrees(math.acos(min(1.0, abs(math.cos(x3 - x4)))))      # dar açıya indirgenmiş
    scan = fourbar_scan(a, b, c, d)
    full = len(scan) == 1440
    mus = [mu(s[3], s[4]) for s in scan]
    th4s = [math.degrees(s[4]) for s in scan]
    swing = max(th4s) - min(th4s)
    Q = float("nan")
    if full and kind[1] == "crank-rocker":
        k1, k2 = th4s.index(min(th4s)), th4s.index(max(th4s))
        fwd = ((k2 - k1) % 1440) * 0.25
        Q = max(fwd, 360 - fwd) / min(fwd, 360 - fwd)
    dl = math.radians(v["dl"])
    Pc = coupler_point(A, t3, v["p"], dl)
    h = 1e-6
    P2 = fourbar_pos(a, b, c, d, t2 + h)
    vp = float("nan")
    if P2:
        Pc2 = coupler_point(P2[0], P2[2], v["p"], dl)
        vp = math.hypot(Pc2[0] - Pc[0], Pc2[1] - Pc[1]) / h * w2 / 1000
    return {"kind": kind, "t3": math.degrees(t3), "t4": math.degrees(t4), "mu": mu(t3, t4), "mumin": min(mus),
            "mumax": max(mus), "w3": w3, "w4": w4, "al3": al3, "al4": al4, "swing": swing, "Q": Q,
            "vB": abs(c * w4) / 1000, "xP": Pc[0], "yP": Pc[1], "vP": vp, "w2": w2, "full": full, "grashof": gras}


FOURBAR = Calc(
    id="fourbar", module="mech",
    name=("Dört çubuk mekanizması", "Four-bar linkage"),
    desc=("Grashof sınıflandırması; krank açısına göre konumlar, açısal hız ve ivmeler; iletim açısı ve sınırları; sarkaç "
          "salınım açısı, hızlı dönüş oranı; bağlama noktası ve eğrisi. Krank sabit devirde döner.",
          "Grashof classification; positions, angular velocities and accelerations versus crank angle; transmission angle "
          "and its limits; rocker swing, time ratio; coupler point and curve. The crank turns at constant speed."),
    inputs=[
        In("a", "a", ("krank (giriş uzvu, O₂A)", "crank (input link, O₂A)"), "mm", 35, 0.1, 1e5, 1, 5),
        In("b", "b", ("biyel (bağlama uzvu, AB)", "coupler (AB)"), "mm", 110, 0.1, 1e5, 1, 5),
        In("c", "c", ("sarkaç (çıkış uzvu, O₄B)", "rocker (output link, O₄B)"), "mm", 100, 0.1, 1e5, 1, 5),
        In("d", "d", ("sabit uzuv (O₂O₄)", "ground link (O₂O₄)"), "mm", 110, 0.1, 1e5, 1, 5),
        In("th2", "θ₂", ("krank açısı", "crank angle"), "°", 60, 0, 360, 1, 5),
        In("n", "n", ("krank devri", "crank speed"), "d/dk", 60, 0, 1e5, 1, 10),
        In("p", "p", ("bağlama noktası uzaklığı (A'dan)", "coupler point distance (from A)"), "mm", 90, 0, 1e5, 1, 5),
        In("dl", "δ", ("bağlama noktası açısı (AB'ye göre)", "coupler point angle (to AB)"), "°", 30, -180, 180, 1, 5),
    ],
    outputs=[
        Out("kind", "", ("Grashof sınıfı", "Grashof class"), "", "s + l ≤ p + q"),
        Out("t3", "θ₃", ("biyel açısı", "coupler angle"), "°", "döngü kapanması (açık kol)"),
        Out("t4", "θ₄", ("sarkaç açısı", "rocker angle"), "°", "döngü kapanması (açık kol)"),
        Out("mu", "μ", ("iletim açısı", "transmission angle"), "°", "AB ile O₄B arası (dar açı)"),
        Out("mumin", "μ_min", ("en küçük iletim açısı", "minimum transmission angle"), "°", "≥ 40° önerilir"),
        Out("mumax", "μ_max", ("en büyük iletim açısı", "maximum transmission angle"), "°", "tam tur taraması"),
        Out("w3", "ω₃", ("biyel açısal hızı", "coupler angular velocity"), "rad/s", "a·ω₂·sin(θ₄ − θ₂) / (b·sin(θ₃ − θ₄))"),
        Out("w4", "ω₄", ("sarkaç açısal hızı", "rocker angular velocity"), "rad/s", "a·ω₂·sin(θ₃ − θ₂) / (c·sin(θ₃ − θ₄))"),
        Out("al3", "α₃", ("biyel açısal ivmesi", "coupler angular acceleration"), "rad/s²", "döngünün ikinci türevi"),
        Out("al4", "α₄", ("sarkaç açısal ivmesi", "rocker angular acceleration"), "rad/s²", "döngünün ikinci türevi"),
        Out("vB", "v_B", ("B noktası hızı", "velocity of B"), "m/s", "c·|ω₄|"),
        Out("swing", "ψ", ("sarkaç salınım açısı", "rocker swing angle"), "°", "θ₄,max − θ₄,min"),
        Out("Q", "Q", ("hızlı dönüş (zaman) oranı", "time ratio (quick return)"), "", "gidiş / dönüş krank açısı"),
        Out("xP", "x_P", ("bağlama noktası x", "coupler point x"), "mm", "A + p·e(θ₃ + δ)"),
        Out("yP", "y_P", ("bağlama noktası y", "coupler point y"), "mm", "A + p·e(θ₃ + δ)"),
        Out("vP", "v_P", ("bağlama noktası hızı", "coupler point speed"), "m/s", "|dP/dθ₂|·ω₂"),
    ],
    fn=_fourbar,
)


def piston_s(th, r, l):
    """Üst ölü noktadan piston yolu (mm), θ krank açısı (rad, ÜÖN'den)."""
    return r + l - (r * math.cos(th) + math.sqrt(l * l - (r * math.sin(th)) ** 2))


def kinematics(th, r, l, w):
    """(s mm, v m/s, a m/s²): s ÜÖN'den AÖN'ye doğru artı; türevler sayısal (merkezî fark)."""
    h = 1e-4
    s0, sp, sm = piston_s(th, r, l), piston_s(th + h, r, l), piston_s(th - h, r, l)
    ds = (sp - sm) / (2 * h)
    dds = (sp - 2 * s0 + sm) / (h * h)
    return s0, ds * w / 1000, dds * w * w / 1000


def _crank(v):
    r, l = v["r"], v["l"]
    if r <= 0 or l <= r:
        raise CalcError("Biyel boyu krank yarıçapından büyük olmalı (λ = r/l < 1)",
                        "Connecting rod must be longer than the crank radius (λ = r/l < 1)")
    lam = r / l
    w = 2 * math.pi * v["n"] / 60
    th = math.radians(v["th"])
    s, vp, ap = kinematics(th, r, l, w)
    beta = math.asin(lam * math.sin(th))
    Fg = v["pg"] * 0.1 * math.pi * v["D"] ** 2 / 4                # N (piston üstünden, AÖN yönüne)
    Fi = -v["m"] * ap                                             # N
    F = Fg + Fi
    Fr = F / math.cos(beta)
    N = F * math.tan(beta)
    T = F * r / 1000 * math.sin(th + beta) / math.cos(beta)       # N·m
    vmax = max(abs(kinematics(math.radians(k / 4), r, l, w)[1]) for k in range(0, 721))
    return {"lam": lam, "s": s, "vp": vp, "ap": ap, "beta": math.degrees(beta), "H": 2 * r, "vm": 2 * 2 * r * v["n"] / 60000,
            "vmax": vmax, "aT": r / 1000 * w * w * (1 + lam), "aB": r / 1000 * w * w * (1 - lam), "Fg": Fg / 1000,
            "Fi": Fi / 1000, "F": F / 1000, "Fr": Fr / 1000, "N": N / 1000, "T": T, "w": w}


CRANK = Calc(
    id="crank_slider", module="mech",
    name=("Krank-biyel mekanizması", "Slider-crank mechanism"),
    desc=("Pistonlu motor / kompresör mekanizması: krank açısına göre piston yolu, hızı ve ivmesi (tam ifade), gaz ve "
          "atalet kuvvetleri, biyel kuvveti, silindir yan kuvveti, krank milindeki moment.",
          "Piston engine / compressor mechanism: piston displacement, velocity and acceleration versus crank angle (exact), "
          "gas and inertia forces, connecting rod force, cylinder side force, crankshaft torque."),
    inputs=[
        In("r", "r", ("krank yarıçapı", "crank radius"), "mm", 45, 1, 2000, 1, 1),
        In("l", "l", ("biyel boyu", "connecting rod length"), "mm", 150, 2, 8000, 1, 5),
        In("n", "n", ("devir", "speed"), "d/dk", 3000, 1, 3e4, 0, 100),
        In("th", "θ", ("krank açısı (ÜÖN'den)", "crank angle (from TDC)"), "°", 30, 0, 360, 1, 5),
        In("D", "D", ("piston çapı", "piston diameter"), "mm", 80, 1, 2000, 1, 1),
        In("pg", "p_g", ("silindir basıncı (o açıda)", "cylinder pressure (at that angle)"), "bar", 40, 0, 500, 1, 1),
        In("m", "m_o", ("öteleme yapan kütle", "reciprocating mass"), "kg", 0.6, 0, 1e4, 3, 0.05),
    ],
    outputs=[
        Out("lam", "λ", ("biyel oranı", "crank-to-rod ratio"), "", "r / l"),
        Out("H", "H", ("strok", "stroke"), "mm", "2r"),
        Out("s", "s", ("piston yolu (ÜÖN'den)", "piston displacement (from TDC)"), "mm", "r + l − r·cos θ − √(l² − r²sin²θ)"),
        Out("vp", "v", ("piston hızı", "piston velocity"), "m/s", "ds/dθ·ω"),
        Out("ap", "a", ("piston ivmesi", "piston acceleration"), "m/s²", "d²s/dθ²·ω²"),
        Out("beta", "β", ("biyel açısı", "rod angle"), "°", "asin(λ·sin θ)"),
        Out("vm", "v_m", ("ortalama piston hızı", "mean piston speed"), "m/s", "2·H·n / 60"),
        Out("vmax", "v_max", ("en büyük piston hızı", "maximum piston velocity"), "m/s", "max |v(θ)|"),
        Out("aT", "a_ÜÖN", ("ÜÖN'de ivme", "acceleration at TDC"), "m/s²", "r·ω²·(1 + λ)"),
        Out("Fg", "F_g", ("gaz kuvveti", "gas force"), "kN", "p_g·πD²/4"),
        Out("Fi", "F_a", ("atalet kuvveti", "inertia force"), "kN", "−m_o·a"),
        Out("F", "F", ("piston kuvveti", "piston force"), "kN", "F_g + F_a"),
        Out("Fr", "F_b", ("biyel kuvveti", "rod force"), "kN", "F / cos β"),
        Out("N", "N", ("silindir yan kuvveti", "cylinder side force"), "kN", "F·tan β"),
        Out("T", "M_d", ("krank momenti", "crank torque"), "N·m", "F·r·sin(θ + β) / cos β"),
    ],
    fn=_crank,
)

CALCS = [FOURBAR, CRANK]
