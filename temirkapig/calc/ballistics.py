"""Dış balistik: atış hareketi (sürüklemesiz, analitik) ve sürüklemeli yörünge (RK4) (module="ballistics").

Genel fizik / mühendislik eğitimi düzeyinde nokta kütle modeli: yer çekimi + karesel aerodinamik sürükleme
F = ½·ρ·C_D·A·|v_r|·v_r (v_r rüzgâra göre bağıl hız). Dönme kaynaklı kaldırma (Magnus), dönme ve yanal sapma yoktur.
Hava yoğunluğu irtifa ile üstel azalır: ρ = ρ₀·e^(−z/H), H = R·T/g = 8434 m (15 °C izotermal atmosfer).
Pürüzsüz kürede C_D(Re) Morrison (2013) bağıntısı (Re < 10⁶, sürükleme krizi dahil). Hazır cisim C_D değerleri
ölçüm ortalamalarıdır (Çengel & Cimbala, Tablo 11-1 / 11-2 ve belirtilen kaynaklar), gerçek değer hız ve yüzeye göre değişir."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import OK, WARN, Notes

G0 = 9.80665
H_SCALE = 287.05 * 288.15 / G0          # m, izotermal ölçek yüksekliği
MU_AIR = 1.789e-5                       # Pa·s, ISA deniz seviyesi

HALLIDAY = "Halliday, D., Resnick, R., Walker, J.: Fundamentals of Physics (bölüm 4 atış hareketi, bölüm 6 sürükleme)"
CENGEL = "Çengel, Y. A., Cimbala, J. M.: Fluid Mechanics, Fundamentals and Applications (bölüm 11, sürükleme katsayıları)"
MORRISON = "Morrison, F. A.: An Introduction to Fluid Mechanics (2013), küre C_D(Re) bağıntısı"
ISA = "ISO 2533: Standard Atmosphere (ρ₀ = 1,225 kg/m³, T₀ = 288,15 K)"


# ================================================================ 1. sürüklemesiz atış
def _projectile(v):
    v0, th, h0, xt, yt, g = v["v0"], v["ang"], v["h0"], v["xt"], v["yt"], v["g"]
    if v0 <= 0 or g <= 0:
        raise CalcError("İlk hız ve yer çekimi pozitif olmalı", "Initial speed and gravity must be positive")
    if h0 < 0:
        raise CalcError("Atış yüksekliği negatif olamaz", "Launch height cannot be negative")
    if not -89 <= th <= 90:
        raise CalcError("Atış açısı −89° … 90° arasında olmalı", "Launch angle must be between −89° and 90°")
    if h0 == 0 and th <= 0:
        raise CalcError("Yerden yatay ya da aşağı atışta uçuş yok", "No flight for a horizontal / downward launch from "
                        "the ground")
    if xt <= 0:
        raise CalcError("Hedef uzaklığı pozitif olmalı", "Target distance must be positive")
    a = math.radians(th)
    vx, vy = v0 * math.cos(a), v0 * math.sin(a)
    T = (vy + math.sqrt(vy * vy + 2 * g * h0)) / g
    R = vx * T
    tH = max(vy, 0) / g
    H = h0 + max(vy, 0) ** 2 / (2 * g)
    vyi = vy - g * T
    vi = math.hypot(vx, vyi)
    thi = math.degrees(math.atan2(-vyi, vx))
    thopt = math.degrees(math.atan(v0 / math.sqrt(v0 * v0 + 2 * g * h0)))
    Rmax = v0 / g * math.sqrt(v0 * v0 + 2 * g * h0)
    dy = yt - h0
    disc = v0 ** 4 - g * (g * xt * xt + 2 * dy * v0 * v0)
    vmin = math.sqrt(g * (dy + math.hypot(xt, dy)))
    far = ("erişilemez (v₀ < v_min)", "out of reach (v₀ < v_min)")
    if disc >= 0:
        t1 = math.degrees(math.atan((v0 * v0 - math.sqrt(disc)) / (g * xt)))
        t2 = math.degrees(math.atan((v0 * v0 + math.sqrt(disc)) / (g * xt)))
        tt1 = xt / (v0 * math.cos(math.radians(t1)))
        tt2 = xt / (v0 * math.cos(math.radians(t2)))
    else:
        t1 = t2 = tt1 = tt2 = far
    # hedef doğrultusundaki yüksekliğe göre seçili açının hedefe göre sapması
    yx = h0 + xt * math.tan(a) - g * xt * xt / (2 * vx * vx) if vx > 1e-9 else float("nan")
    return {"vx": vx, "vy": vy, "T": T, "R": R, "tH": tH, "xH": vx * tH, "H": H, "vi": vi, "thi": thi,
            "thopt": thopt, "Rmax": Rmax, "vmin": vmin, "th1": t1, "th2": t2, "tt1": tt1, "tt2": tt2,
            "miss": (yx - yt) if yx == yx else ("dik atış", "vertical shot"), "reach": disc >= 0}


PROJECTILE = Calc(
    id="projectile", module="ballistics",
    name=("Atış hareketi (sürüklemesiz)", "Projectile motion (no drag)"),
    desc=("Hava direnci olmadan eğik atış: menzil, tepe yüksekliği ve zamanı, uçuş süresi, çarpma hızı ve açısı; "
          "atış yüksekliğiyle en büyük menzil açısı ve menzili; verilen hedefe isabet eden alçak / yüksek iki atış "
          "açısı ve hedefe ulaşmak için en küçük ilk hız. Genel fizik (Halliday–Resnick).",
          "Projectile without air resistance: range, apex height and time, time of flight, impact speed and angle; "
          "optimum launch angle and maximum range from a launch height; the low / high launch angles that hit a given "
          "target and the minimum launch speed to reach it. General physics (Halliday–Resnick)."),
    inputs=[
        In("v0", "v₀", ("ilk hız", "initial speed"), "m/s", 30, 0.01, 1e4, 2, 1),
        In("ang", "θ", ("atış açısı", "launch angle"), "°", 40, -89, 90, 1, 1),
        In("h0", "h₀", ("atış yüksekliği", "launch height"), "m", 1.5, 0, 1e5, 2, 0.5),
        In("xt", "x_h", ("hedef yatay uzaklığı", "target horizontal distance"), "m", 60, 0.01, 1e6, 2, 5),
        In("yt", "y_h", ("hedef yüksekliği", "target height"), "m", 3, -1e5, 1e5, 2, 0.5),
        In("g", "g", ("yer çekimi ivmesi", "gravitational acceleration"), "m/s²", G0, 0.1, 50, 5, 0.01),
    ],
    outputs=[
        Out("vx", "v_x0", ("yatay hız bileşeni", "horizontal velocity"), "m/s", "v₀·cos θ"),
        Out("vy", "v_y0", ("düşey hız bileşeni", "vertical velocity"), "m/s", "v₀·sin θ"),
        Out("T", "t_u", ("uçuş süresi", "time of flight"), "s", "(v_y0 + √(v_y0² + 2·g·h₀)) / g"),
        Out("R", "R", ("menzil", "range"), "m", "v_x0·t_u"),
        Out("tH", "t_H", ("tepeye varış süresi", "time to apex"), "s", "v_y0 / g"),
        Out("xH", "x_H", ("tepe noktasının yatay konumu", "horizontal position of apex"), "m", "v_x0·t_H"),
        Out("H", "H", ("tepe yüksekliği (yerden)", "apex height (above ground)"), "m", "h₀ + v_y0² / (2·g)"),
        Out("vi", "v_ç", ("çarpma hızı", "impact speed"), "m/s", "√(v₀² + 2·g·h₀)"),
        Out("thi", "θ_ç", ("çarpma açısı (yataydan aşağı)", "impact angle (below horizontal)"), "°",
            "atan(|v_y0 − g·t_u| / v_x0)"),
        Out("thopt", "θ_opt", ("en büyük menzil açısı", "optimum launch angle"), "°", "atan(v₀ / √(v₀² + 2·g·h₀))"),
        Out("Rmax", "R_max", ("en büyük menzil", "maximum range"), "m", "v₀/g·√(v₀² + 2·g·h₀)"),
        Out("vmin", "v_min", ("hedef için en küçük ilk hız", "minimum speed to reach target"), "m/s",
            "√(g·(Δy + √(x_h² + Δy²)))"),
        Out("th1", "θ₁", ("hedefe alçak atış açısı", "low launch angle to target"), "°",
            "tan θ = (v₀² ∓ √(v₀⁴ − g·(g·x_h² + 2·Δy·v₀²))) / (g·x_h)"),
        Out("th2", "θ₂", ("hedefe yüksek atış açısı", "high launch angle to target"), "°"),
        Out("tt1", "t₁", ("alçak atışta hedefe varış", "time to target, low angle"), "s", "x_h / (v₀·cos θ₁)"),
        Out("tt2", "t₂", ("yüksek atışta hedefe varış", "time to target, high angle"), "s", "x_h / (v₀·cos θ₂)"),
        Out("miss", "Δy_h", ("seçili açıyla hedefte yükseklik farkı", "height error at target, chosen angle"), "m",
            "h₀ + x_h·tan θ − g·x_h² / (2·v_x0²) − y_h"),
    ],
    fn=_projectile,
    refs=(HALLIDAY,),
)


# ================================================================ 2. sürüklemeli yörünge
# cisim: (ad, kütle kg, çap m, C_D, kaynak)
BODIES = {
    1: (("futbol topu (5 numara)", "football (size 5)"), 0.43, 0.22, 0.25, "Asai vd. 2007, Re ≈ 3·10⁵"),
    2: (("gülle (erkek, 7,26 kg)", "shot (men's, 7.26 kg)"), 7.26, 0.120, 0.47, "Çengel: küre, Re < 2·10⁵"),
    3: (("golf topu", "golf ball"), 0.04593, 0.04267, 0.25, "Çengel Şekil 11-36"),
    4: (("tenis topu", "tennis ball"), 0.057, 0.067, 0.55, "Mehta & Pallis 2001"),
    5: (("beyzbol topu", "baseball"), 0.145, 0.073, 0.35, "Adair, The Physics of Baseball"),
    6: (("basketbol topu", "basketball"), 0.62, 0.239, 0.50, "Çengel: küre, Re < 2·10⁵"),
    7: (("okçuluk oku (gövde kesitine göre C_D)", "archery arrow (C_D on shaft section)"), 0.020, 0.0055, 2.0,
        "Miyazaki vd. 2013: 1,5 … 2,6"),
    8: (("su damlası Ø 5 mm (dağılmış su jeti)", "water drop 5 mm (broken-up water jet)"),
        1000 * math.pi / 6 * 0.005 ** 3, 0.005, 0.45, "Çengel: küre"),
    9: (("paraşütlü yük (yuvarlak kubbe Ø 8,5 m)", "parachute load (round canopy 8.5 m)"), 100.0, 8.5, 0.80,
        "Knacke, Parachute Recovery Systems: C_D0 0,75 … 0,80"),
    10: (("özel (m, d, C_D elle)", "custom (m, d, C_D by hand)"), None, None, None, ""),
}
BODY_CHOICES = tuple((k, b[0]) for k, b in BODIES.items())
CUSTOM = 10
CD_MODES = ((1, ("sabit C_D", "constant C_D")), (2, ("pürüzsüz küre C_D(Re)", "smooth sphere C_D(Re)")))
DENS = ((1, ("irtifa ile üstel", "exponential with altitude")), (2, ("sabit", "constant")))


def cd_sphere(re):
    """Pürüzsüz küre sürükleme katsayısı (Morrison 2013), Re ≤ 10⁶."""
    re = max(re, 1e-6)
    return (24 / re + 2.6 * (re / 5) / (1 + (re / 5) ** 1.52)
            + 0.411 * (re / 2.63e5) ** -7.94 / (1 + (re / 2.63e5) ** -8.0)
            + 0.25 * (re / 1e6) / (1 + re / 1e6))


def body(v):
    b = BODIES.get(round(v["body"]), BODIES[CUSTOM])
    if b[1] is None:
        m, d, cd = v["m"], v["d"] / 1000, v["Cd"]
    else:
        m, d, cd = b[1], b[2], b[3]
    if m <= 0 or d <= 0 or cd < 0:
        raise CalcError("Kütle ve çap pozitif, C_D negatif olmamalı", "Mass and diameter positive, C_D non-negative")
    return m, d, cd


class Model:
    """Nokta kütle: ivme(x, y, vx, vy). ρ(y) = ρ_L·e^(−y/H) ya da sabit."""

    def __init__(self, m, d, cd, rho_l, wind, g, expo, re_mode):
        self.m, self.d, self.cd, self.rho_l, self.w, self.g = m, d, cd, rho_l, wind, g
        self.A = math.pi * d * d / 4
        self.expo, self.re_mode = expo, re_mode

    def rho(self, y):
        return self.rho_l * math.exp(-y / H_SCALE) if self.expo else self.rho_l

    def cd_at(self, vr, rho):
        return cd_sphere(rho * vr * self.d / MU_AIR) if self.re_mode else self.cd

    def acc(self, y, vx, vy):
        ux, uy = vx - self.w, vy
        vr = math.hypot(ux, uy)
        rho = self.rho(y)
        k = 0.5 * rho * self.cd_at(vr, rho) * self.A / self.m * vr
        return -k * ux, -self.g - k * uy

    def terminal(self):
        rho = self.rho(0.0)
        f = lambda u: 0.5 * rho * self.cd_at(u, rho) * self.A * u * u - self.m * self.g  # noqa: E731
        lo, hi = 0.0, 1.0
        while f(hi) < 0 and hi < 1e7:
            hi *= 2
        if f(hi) < 0:
            return float("inf")
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
        return 0.5 * (lo + hi)

    def fly(self, v0, th, h0, steps=1500, keep=False, stiff=0.02):
        """RK4, y = 0'a kadar. (menzil, tepe, süre, çarpma vx, vy, tepe x, yol noktaları [(t, x, y, vx, vy)])."""
        a = math.radians(th)
        vx, vy = v0 * math.cos(a), v0 * math.sin(a)
        g = self.g
        tv = (vy + math.sqrt(max(vy * vy + 2 * g * h0, 0.0))) / g                    # sürüklemesiz süre
        vt = self.terminal()
        dt = tv / steps
        if vt < float("inf"):
            dt = min(dt, stiff * vt / g)
        dt = max(dt, 1e-6)
        x, y, t = 0.0, h0, 0.0
        H, xH = h0, 0.0
        path = [(t, x, y, vx, vy)] if keep else None
        acc = self.acc

        def f(y_, vx_, vy_):
            ax_, ay_ = acc(y_, vx_, vy_)
            return vx_, vy_, ax_, ay_

        for _ in range(2_000_000):
            a1 = f(y, vx, vy)
            h = 0.5 * dt
            a2 = f(y + h * a1[1], vx + h * a1[2], vy + h * a1[3])
            a3 = f(y + h * a2[1], vx + h * a2[2], vy + h * a2[3])
            a4 = f(y + dt * a3[1], vx + dt * a3[2], vy + dt * a3[3])
            s6 = dt / 6
            nx = x + s6 * (a1[0] + 2 * a2[0] + 2 * a3[0] + a4[0])
            ny = y + s6 * (a1[1] + 2 * a2[1] + 2 * a3[1] + a4[1])
            nvx = vx + s6 * (a1[2] + 2 * a2[2] + 2 * a3[2] + a4[2])
            nvy = vy + s6 * (a1[3] + 2 * a2[3] + 2 * a3[3] + a4[3])
            if ny > H:
                H, xH = ny, nx
            if ny < 0:
                fr = y / (y - ny)                                  # doğrusal ara değer: y = 0
                x, t = x + fr * (nx - x), t + fr * dt
                vx, vy = vx + fr * (nvx - vx), vy + fr * (nvy - vy)
                if keep:
                    path.append((t, x, 0.0, vx, vy))
                return x, H, t, vx, vy, xH, path
            x, y, vx, vy, t = nx, ny, nvx, nvy, t + dt
            if keep:
                path.append((t, x, y, vx, vy))
        raise CalcError("Yörünge çözülemedi (çok uzun uçuş)", "Trajectory not solved (flight too long)")


def _vacuum(v0, th, h0, g):
    a = math.radians(th)
    vx, vy = v0 * math.cos(a), v0 * math.sin(a)
    T = (vy + math.sqrt(vy * vy + 2 * g * h0)) / g
    return vx * T, h0 + max(vy, 0) ** 2 / (2 * g), T


def _golden(fn, lo, hi, it=24):
    k = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - k * (b - a), a + k * (b - a)
    fc, fd = fn(c), fn(d)
    for _ in range(it):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - k * (b - a)
            fc = fn(c)
        else:
            a, c, fc = c, d, fd
            d = a + k * (b - a)
            fd = fn(d)
    return 0.5 * (a + b)


def _drag(v):
    m, d, cd = body(v)
    v0, th, h0, w, g = v["v0"], v["ang"], v["h0"], v["wind"], v["g"]
    if v0 < 0 or g <= 0 or h0 < 0:
        raise CalcError("İlk hız ve yükseklik negatif olamaz, g pozitif olmalı", "Speed and height non-negative, g positive")
    if not -89 <= th <= 90:
        raise CalcError("Atış açısı −89° … 90° arasında olmalı", "Launch angle must be between −89° and 90°")
    if h0 == 0 and (v0 == 0 or th <= 0):
        raise CalcError("Cisim yerde ve yukarı hızı yok: uçuş yok", "Body on the ground without upward speed: no flight")
    if v["rho0"] <= 0:
        raise CalcError("Hava yoğunluğu pozitif olmalı", "Air density must be positive")
    expo = round(v["dens"]) == 1
    rho_l = v["rho0"] * math.exp(-v["z0"] / H_SCALE)
    re_mode = round(v["cdm"]) == 2
    mdl = Model(m, d, cd, rho_l, w, g, expo, re_mode)
    R, H, T, vxi, vyi, xH, path = mdl.fly(v0, th, h0, 1500, keep=True)
    Rv, Hv, Tv = _vacuum(v0, th, h0, g)
    vi = math.hypot(vxi, vyi)
    vr0 = math.hypot(v0 * math.cos(math.radians(th)) - w, v0 * math.sin(math.radians(th)))
    re0 = rho_l * vr0 * d / MU_AIR
    cd0 = mdl.cd_at(vr0, rho_l)
    vt = mdl.terminal()
    E0, Ei = 0.5 * m * v0 * v0, 0.5 * m * vi * vi
    if v0 > 0:
        topt = _golden(lambda a: mdl.fly(v0, a, h0, 300, stiff=0.1)[0], 1.0, 89.0)
        Ropt = mdl.fly(v0, topt, h0, 1500)[0]
    else:
        topt, Ropt = th, R
    # karşılaştırma eğrisi: sürüklemesiz yörünge
    a = math.radians(th)
    vac = [(v0 * math.cos(a) * t, h0 + v0 * math.sin(a) * t - 0.5 * g * t * t) for t in
           (Tv * k / 120 for k in range(121))]
    vt_out = vt if vt < float("inf") else ("sonsuz (C_D = 0)", "infinite (C_D = 0)")
    return {"mU": m, "dU": d * 1000, "CdU": cd0, "Re0": re0, "rhoL": rho_l, "vt": vt_out,
            "FdW": 0.5 * rho_l * cd0 * mdl.A * vr0 * vr0 / (m * g), "R": R, "H": H, "xH": xH, "T": T, "vi": vi,
            "thi": math.degrees(math.atan2(-vyi, vxi)), "E0": E0, "Ei": Ei,
            "dE": (1 - Ei / (E0 + m * g * h0)) * 100, "Rv": Rv, "Hv": Hv, "Tv": Tv,
            "viv": math.sqrt(v0 * v0 + 2 * g * h0), "rR": R / Rv * 100 if Rv > 0 else 100.0,
            "thopt": topt, "Ropt": Ropt, "path": path, "vac": vac}


def _cust(v):
    return round(v["body"]) == CUSTOM


DRAG = Calc(
    id="drag_traj", module="ballistics",
    name=("Sürüklemeli yörünge", "Trajectory with drag"),
    desc=("Hava direnciyle atış (nokta kütle, karesel sürükleme, RK4): menzil, tepe, uçuş süresi, çarpma hızı ve açısı, "
          "kinetik enerji ve kaybı, limit (terminal) hız, sürüklemeli en iyi atış açısı ve sürüklemesizle karşılaştırma. "
          "Hava yoğunluğu irtifa ile üstel, rüzgâr atış doğrultusunda; C_D sabit ya da pürüzsüz kürede C_D(Re). "
          "Örnekler: gülle atma, golf / futbol / tenis topu, ok, su jeti damlası, paraşütle bırakılan yük.",
          "Projectile with air resistance (point mass, quadratic drag, RK4): range, apex, time of flight, impact speed "
          "and angle, kinetic energy and its loss, terminal velocity, optimum launch angle with drag and comparison "
          "with the no-drag case. Air density exponential with altitude, wind along the shot; constant C_D or smooth "
          "sphere C_D(Re). Examples: shot put, golf / football / tennis ball, arrow, water-jet drop, airdropped load."),
    inputs=[
        In("body", "", ("cisim", "body"), "", 1, choices=BODY_CHOICES),
        In("m", "m", ("kütle", "mass"), "kg", 1.0, 1e-7, 1e5, 4, 0.1, show=_cust),
        In("d", "d", ("çap (kesit alanı için)", "diameter (for frontal area)"), "mm", 100, 0.01, 1e5, 2, 5, show=_cust),
        In("Cd", "C_D", ("sürükleme katsayısı", "drag coefficient"), "", 0.47, 0, 5, 3, 0.01, show=_cust),
        In("cdm", "", ("C_D modeli", "C_D model"), "", 1, choices=CD_MODES),
        In("v0", "v₀", ("ilk hız", "initial speed"), "m/s", 25, 0, 2000, 2, 1),
        In("ang", "θ", ("atış açısı", "launch angle"), "°", 35, -89, 90, 1, 1),
        In("h0", "h₀", ("atış yüksekliği", "launch height"), "m", 0, 0, 1e4, 2, 0.5),
        In("wind", "w", ("rüzgâr (+ arkadan, − karşıdan)", "wind (+ tail, − head)"), "m/s", 0, -60, 60, 1, 1),
        In("rho0", "ρ₀", ("deniz seviyesinde hava yoğunluğu", "sea-level air density"), "kg/m³", 1.225, 0.01, 5, 3,
           0.01),
        In("z0", "z₀", ("atış yerinin rakımı", "site elevation"), "m", 0, -500, 9000, 0, 100),
        In("dens", "", ("yoğunluk", "density"), "", 1, choices=DENS),
        In("g", "g", ("yer çekimi ivmesi", "gravitational acceleration"), "m/s²", G0, 0.1, 50, 5, 0.01),
    ],
    outputs=[
        Out("mU", "m", ("kütle", "mass"), "kg"),
        Out("dU", "d", ("çap", "diameter"), "mm"),
        Out("CdU", "C_D", ("sürükleme katsayısı (atışta)", "drag coefficient (at launch)"), ""),
        Out("Re0", "Re", ("Reynolds sayısı (atışta)", "Reynolds number (at launch)"), "", "ρ·v·d / μ"),
        Out("rhoL", "ρ", ("atış yerinde hava yoğunluğu", "air density at site"), "kg/m³", "ρ₀·e^(−z₀/H), H = 8434 m"),
        Out("vt", "v_t", ("limit (terminal) hız", "terminal velocity"), "m/s", "√(2·m·g / (ρ·C_D·A))"),
        Out("FdW", "F_D/G", ("atışta sürükleme / ağırlık", "drag / weight at launch"), "", "½·ρ·C_D·A·v₀² / (m·g)"),
        Out("R", "R", ("menzil", "range"), "m", "m·dv/dt = m·g − ½·ρ·C_D·A·|v_r|·v_r  (RK4)"),
        Out("H", "H", ("tepe yüksekliği", "apex height"), "m"),
        Out("xH", "x_H", ("tepe noktasının yatay konumu", "horizontal position of apex"), "m"),
        Out("T", "t_u", ("uçuş süresi", "time of flight"), "s"),
        Out("vi", "v_ç", ("çarpma hızı", "impact speed"), "m/s"),
        Out("thi", "θ_ç", ("çarpma açısı (yataydan aşağı)", "impact angle (below horizontal)"), "°"),
        Out("E0", "E₀", ("atış kinetik enerjisi", "launch kinetic energy"), "J", "½·m·v₀²"),
        Out("Ei", "E_ç", ("çarpma kinetik enerjisi", "impact kinetic energy"), "J", "½·m·v_ç²"),
        Out("dE", "ΔE", ("sürüklemeyle mekanik enerji kaybı", "mechanical energy lost to drag"), "%",
            "1 − E_ç / (E₀ + m·g·h₀)"),
        Out("Rv", "R₀", ("sürüklemesiz menzil", "range without drag"), "m"),
        Out("Hv", "H₀", ("sürüklemesiz tepe", "apex without drag"), "m"),
        Out("Tv", "t₀", ("sürüklemesiz uçuş süresi", "time of flight without drag"), "s"),
        Out("viv", "v_ç0", ("sürüklemesiz çarpma hızı", "impact speed without drag"), "m/s", "√(v₀² + 2·g·h₀)"),
        Out("rR", "R/R₀", ("menzil oranı", "range ratio"), "%"),
        Out("thopt", "θ_opt", ("sürüklemeli en iyi atış açısı", "optimum launch angle with drag"), "°"),
        Out("Ropt", "R_max", ("sürüklemeli en büyük menzil", "maximum range with drag"), "m"),
    ],
    fn=_drag,
    refs=(HALLIDAY, CENGEL, MORRISON, ISA),
)

CALCS = [PROJECTILE, DRAG]


# ================================================================ denetimler
def _chk_projectile(v, r):
    n = Notes()
    if r["reach"]:
        n.add(OK, "Hedefe iki açıyla ulaşılır: θ₁ = {}°, θ₂ = {}°", "Target reachable with two angles: θ₁ = {}°, "
              "θ₂ = {}°", r["th1"], r["th2"])
    else:
        n.add(WARN, "Hedef erişilemez: v₀ = {} m/s < v_min = {} m/s", "Target out of reach: v₀ = {} m/s < v_min = {} m/s",
              v["v0"], r["vmin"])
    if v["v0"] > 30:
        n.add(WARN, "v₀ > 30 m/s: hava direnci menzili belirgin kısaltır, sürüklemeli yörünge hesabını kullanın",
              "v₀ > 30 m/s: air resistance shortens the range noticeably, use the trajectory-with-drag calculation")
    return n


def _chk_drag(v, r):
    n = Notes()
    loss = 100 - r["rR"]
    if loss > 20:
        n.add(WARN, "Sürükleme menzili %{} kısaltıyor: sürüklemesiz hesap bu cisim için geçersiz",
              "Drag shortens the range by {} %: the no-drag result is not valid for this body", loss)
    else:
        n.add(OK, "Sürüklemenin menzile etkisi %{}", "Effect of drag on range {} %", loss)
    b = round(v["body"])
    if b in (1, 3, 4, 5):
        n.add(WARN, "Top dönmesinin Magnus kaldırması modellenmedi (golfte menzil belirgin uzar)",
              "Magnus lift of a spinning ball is not modelled (significantly longer carry in golf)")
    if round(v["cdm"]) == 2 and r["Re0"] > 1e6:
        n.add(WARN, "Re = {} > 10⁶: küre C_D bağıntısının aralığı dışında", "Re = {} > 10⁶: outside the sphere C_D "
              "correlation range", r["Re0"])
    if 2e5 < r["Re0"] < 5e5 and round(v["cdm"]) == 1:
        n.add(WARN, "Re = {}: sürükleme krizi bölgesi, C_D hızla çok değişir", "Re = {}: drag crisis region, C_D varies "
              "strongly with speed", r["Re0"])
    if r["T"] > 0 and abs(v["wind"]) > 0.3 * max(v["v0"], 1e-9):
        n.add(WARN, "Rüzgâr ilk hızın %30'undan büyük: sonuç rüzgâr profiline çok duyarlı",
              "Wind exceeds 30 % of the launch speed: result very sensitive to the wind profile")
    if b == 9:
        n.add(OK, "Paraşüt açılma süreci ve salınım modellenmedi; çarpma hızı ≈ v_t = {} m/s",
              "Canopy opening and oscillation not modelled; impact speed ≈ v_t = {} m/s", r["vt"])
    return n


CHECKS = {"projectile": _chk_projectile, "drag_traj": _chk_drag}

GROUPS = {
    "projectile": {"in": [(("Atış", "Launch"), None), (("Hedef", "Target"), "xt"), (("Ortam", "Environment"), "g")],
                   "out": [(("Yörünge", "Trajectory"), None), (("En büyük menzil", "Maximum range"), "thopt"),
                           (("Hedef", "Target"), "vmin")]},
    "drag_traj": {"in": [(("Cisim", "Body"), None), (("Atış", "Launch"), "v0"), (("Hava", "Air"), "wind")],
                  "out": [(("Cisim ve hava", "Body and air"), None), (("Yörünge", "Trajectory"), "R"),
                          (("Enerji", "Energy"), "E0"), (("Sürüklemesiz karşılaştırma", "No-drag comparison"), "Rv")]},
}

# ================================================================ doğrulama örnekleri
CASES = [
    Case("projectile", ("Halliday: kurtarma uçağı, 55 m/s, 500 m yükseklikten yatay bırakma",
                        "Halliday: rescue plane, 55 m/s, horizontal release from 500 m"),
         {"v0": 55, "ang": 0, "h0": 500, "g": 9.8},
         {"T": 10.1015, "R": 555.58},
         source="Halliday–Resnick–Walker, Fundamentals of Physics, örnek problem 4 (kurtarma uçağı): t = 10,1 s, "
                "x = 555,5 m"),
    Case("projectile", ("Halliday: korsan gemisi, v₀ = 82 m/s, 560 m: θ = 27° ve 63°",
                        "Halliday: pirate ship, v₀ = 82 m/s, 560 m: θ = 27° and 63°"),
         {"v0": 82, "ang": 45, "h0": 0, "xt": 560, "yt": 0, "g": 9.8},
         {"th1": 27.352, "th2": 62.648, "Rmax": 686.12, "thopt": 45.0},
         source="Halliday–Resnick–Walker, örnek problem 4 (korsan gemisi): θ₀ = 27° ve 63°, en büyük menzil 686 m"),
    Case("drag_traj", ("Halliday: yağmur damlası R = 1,5 mm, C = 0,60 → v_t = 7,4 m/s",
                       "Halliday: raindrop R = 1.5 mm, C = 0.60 → v_t = 7.4 m/s"),
         {"body": 10, "m": 1000 * 4 / 3 * math.pi * 0.0015 ** 3, "d": 3, "Cd": 0.6, "rho0": 1.2, "g": 9.8, "h0": 1200,
          "v0": 0, "ang": 0, "dens": 2},
         {"vt": 7.38, "vi": 7.3786, "viv": 153.36},
         source="Halliday–Resnick–Walker, örnek problem 6 (yağmur damlası, h = 1200 m): v_t = 7,4 m/s, "
                "sürüklemesiz 153 m/s"),
    Case("drag_traj", ("Sabit yoğunlukta düşey düşme: kapalı çözüm", "Vertical fall, constant density: closed form"),
         {"body": 10, "m": 0.145, "d": 73, "Cd": 0.35, "h0": 100, "v0": 0, "ang": 0, "dens": 2},
         {"vt": 39.810, "vi": 33.542, "T": 4.9929}, tol=0.002,
         source="Elle: v_t = √(2mg/(ρC_DA)) = 39,81 m/s; v = v_t·√(1 − e^(−2gh/v_t²)) = 33,54 m/s; "
                "t = v_t/g·arcosh(e^(gh/v_t²)) = 4,993 s"),
    Case("drag_traj", ("C_D = 0: sürüklemesiz menzil v₀²/g", "C_D = 0: no-drag range v₀²/g"),
         {"body": 10, "m": 1, "d": 100, "Cd": 0, "v0": 20, "ang": 45, "h0": 0},
         {"R": 40.789, "T": 2.8842, "H": 10.197}, tol=0.002,
         source="Halliday: R = v₀²·sin 2θ / g = 400/9,80665 = 40,79 m; t = 2·v₀·sin θ / g = 2,884 s"),
]
