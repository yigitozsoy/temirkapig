"""Kayış ve zincir mekanizmaları: düz / V kayış (Euler–Eytelwein, merkezkaç, mil yükü, kayış sayısı),
makaralı zincir (ISO 606 B serisi: bakla sayısı, eksen aralığı, poligon etkisi, güvenlik)."""
import math

from .base import Calc, CalcError, In, Out


def _req(ok, tr, en):
    if not ok:
        raise CalcError(tr, en)


# ---------------------------------------------------------------- kayış
BELTS = ((1, ("düz kayış", "flat belt")), (2, ("V kayış", "V-belt")))


def belt_geometry(d1, d2, a):
    """Küçük kasnakta sarılma açısı β₁ (rad), açıklık açısı γ, kayış boyu L (mm)."""
    g = math.asin((d2 - d1) / (2 * a))
    return math.pi - 2 * g, g, 2 * a * math.cos(g) + math.pi * (d1 + d2) / 2 + g * (d2 - d1)


def _belt(v):
    V = round(v["type"]) == 2
    P, n1, i, d1, a = v["P"], v["n1"], v["i"], v["d1"], v["a"]
    _req(P > 0 and n1 > 0 and i >= 1 and d1 > 0, "Güç, devir, çap pozitif; çevrim oranı ≥ 1",
         "Power, speed, diameter positive; ratio ≥ 1")
    d2 = i * d1
    _req(a > (d2 - d1) / 2 + 1e-9 and a > (d1 + d2) / 2 * 0.7,
         "Eksen aralığı çok küçük: a > 0,7·(d₁ + d₂)/2 olmalı", "Centre distance too small: a > 0.7·(d₁ + d₂)/2")
    b1, g, L = belt_geometry(d1, d2, a)
    vb = math.pi * d1 * n1 / 60000
    mu = v["mu"] / math.sin(math.radians(v["alpha"] / 2)) if V else v["mu"]
    Ft = v["cB"] * P * 1000 / vb
    m = math.exp(mu * b1)
    Fc = v["q"] * vb * vb
    F1s, F2s = Ft * m / (m - 1), Ft / (m - 1)
    Fw = math.sqrt(F1s ** 2 + F2s ** 2 - 2 * F1s * F2s * math.cos(b1))
    cb = 1.25 * (1 - 5 ** (-b1 / math.pi))                    # sarılma açısı katsayısı (β = 180° → 1)
    z = math.ceil(v["cB"] * P / (v["PN"] * cb) - 1e-9) if V else 1
    fb = 2 * vb / (L / 1000)
    fmax = 60.0 if V else 30.0
    state = (("uygun", "suitable") if fb <= fmax and vb <= (30 if V else 50) else
             ("eğilme sıklığı yüksek: a'yı büyütün", "bending frequency too high: increase a") if fb > fmax else
             ("kayış hızı yüksek", "belt speed too high"))
    return {"d2": d2, "v": vb, "beta1": math.degrees(b1), "L": L, "mu_": mu, "Ft": Ft / 1000, "F1": (F1s + Fc) / 1000,
            "F2": (F2s + Fc) / 1000, "Fc": Fc / 1000, "Fw": Fw / 1000, "cb": cb, "z": z, "fb": fb, "n2": n1 / i,
            "state": state, "gamma": math.degrees(g)}


BELT = Calc(
    id="belt", module="drives",
    name=("Kayış kasnak mekanizması", "Belt drive"),
    desc=("Düz ya da V kayış: kasnak çapları, sarılma açısı, kayış boyu, Euler–Eytelwein ile gergin ve gevşek kol "
          "kuvvetleri, merkezkaç etkisi, mil yükü, gerekli V kayışı sayısı, eğilme sıklığı.",
          "Flat or V-belt: pulley diameters, wrap angle, belt length, tight and slack side forces by Euler–Eytelwein, "
          "centrifugal effect, shaft load, number of V-belts, bending frequency."),
    inputs=[
        In("type", "", ("kayış türü", "belt type"), "", 2, 1, 2, 0, 1, BELTS),
        In("P", "P", ("iletilen güç", "power"), "kW", 7.5, 0.01, 1e4, 2, 0.5),
        In("n1", "n₁", ("küçük kasnak devri", "small pulley speed"), "d/dk", 1450, 1, 1e5, 0, 10),
        In("i", "i", ("çevrim oranı", "speed ratio"), "", 2.5, 1, 10, 2, 0.1),
        In("d1", "d₁", ("küçük kasnak çapı", "small pulley diameter"), "mm", 125, 10, 5000, 1, 5),
        In("a", "a", ("eksen aralığı", "centre distance"), "mm", 500, 10, 2e4, 1, 10),
        In("mu", "μ", ("sürtünme katsayısı", "friction coefficient"), "", 0.25, 0.05, 1, 3, 0.01),
        In("alpha", "α", ("V kanal açısı", "V-groove angle"), "°", 38, 20, 60, 1, 1),
        In("q", "q", ("kayışın metre ağırlığı", "belt mass per metre"), "kg/m", 0.12, 0, 10, 3, 0.01),
        In("cB", "c_B", ("işletme faktörü", "service factor"), "", 1.2, 1, 3, 2, 0.1),
        In("PN", "P_N", ("bir V kayışın aktarabildiği güç", "power rating per V-belt"), "kW", 3.0, 0.01, 200, 2, 0.1),
    ],
    outputs=[
        Out("d2", "d₂", ("büyük kasnak çapı", "large pulley diameter"), "mm", "i·d₁"),
        Out("n2", "n₂", ("büyük kasnak devri", "large pulley speed"), "d/dk", "n₁ / i"),
        Out("v", "v", ("kayış hızı", "belt speed"), "m/s", "π·d₁·n₁ / 60"),
        Out("beta1", "β₁", ("küçük kasnakta sarılma açısı", "wrap angle on small pulley"), "°", "180° − 2·asin((d₂ − d₁)/2a)"),
        Out("L", "L", ("kayış boyu", "belt length"), "mm", "2a·cos γ + π(d₁ + d₂)/2 + γ(d₂ − d₁)"),
        Out("mu_", "μ'", ("etkin sürtünme katsayısı", "effective friction coefficient"), "", "V: μ / sin(α/2)"),
        Out("Ft", "F_t", ("çevre kuvveti", "effective pull"), "kN", "c_B·P / v"),
        Out("F1", "F₁", ("gergin kol kuvveti", "tight side force"), "kN", "F_t·m/(m − 1) + F_c,  m = e^(μ'β)"),
        Out("F2", "F₂", ("gevşek kol kuvveti", "slack side force"), "kN", "F_t/(m − 1) + F_c"),
        Out("Fc", "F_c", ("merkezkaç kuvveti", "centrifugal force"), "kN", "q·v²"),
        Out("Fw", "F_m", ("mil yükü", "shaft load"), "kN", "√(F₁² + F₂² − 2F₁F₂·cos β)"),
        Out("z", "z", ("gerekli V kayış sayısı", "number of V-belts"), "", "c_B·P / (P_N·c_β)"),
        Out("fb", "f_e", ("eğilme sıklığı", "bending frequency"), "1/s", "2v / L"),
        Out("state", "", ("değerlendirme", "assessment")),
    ],
    fn=_belt,
)


# ---------------------------------------------------------------- zincir
# ISO 606 B (DIN 8187) tek sıralı: adım p mm, kopma yükü F_B kN, metre ağırlığı q kg/m, mafsal yüzeyi f mm²
CHAINS = {8: (12.7, 17.8, 0.70, 50), 10: (15.875, 22.2, 0.95, 67), 12: (19.05, 28.9, 1.25, 89),
          16: (25.4, 60.0, 2.70, 210), 20: (31.75, 95.0, 3.60, 296), 24: (38.1, 160.0, 6.70, 554),
          28: (44.45, 200.0, 8.30, 739), 32: (50.8, 250.0, 10.5, 811)}
CHAIN_CHOICES = tuple((k, f"{k:02d}B ({str(p).replace('.', ',')} mm)") for k, (p, *_) in CHAINS.items())


def chain_links(z1, z2, a0p):
    """Bakla sayısı (çift sayıya yuvarlanmış) ve buna göre gerçek eksen aralığı (adım cinsinden)."""
    c = ((z2 - z1) / (2 * math.pi)) ** 2
    X = 2 * a0p + (z1 + z2) / 2 + c / a0p
    X = 2 * math.ceil(X / 2 - 1e-9)
    k = X - (z1 + z2) / 2
    return X, (k + math.sqrt(k * k - 8 * c)) / 4


def _chain(v):
    code = min(CHAINS, key=lambda k: abs(k - v["code"]))
    p, Fb, q, f = CHAINS[code]
    z1 = round(v["z1"])
    _req(z1 >= 9, "Küçük dişli en az 9 dişli olmalı (önerilen ≥ 17)", "Small sprocket needs at least 9 teeth (17+ advised)")
    _req(v["P"] > 0 and v["n1"] > 0 and v["i"] >= 1, "Güç ve devir pozitif, çevrim oranı ≥ 1",
         "Power and speed positive, ratio ≥ 1")
    z2 = round(v["i"] * z1)
    _req(z2 <= 150, "Büyük dişli 150 dişi aşmasın", "Large sprocket at most 150 teeth")
    d1 = p / math.sin(math.pi / z1)
    d2 = p / math.sin(math.pi / z2)
    _req(v["ap"] * p > (d1 + d2) / 2 + 0.3 * p, "Eksen aralığı dişliler için çok küçük", "Centre distance too small for the sprockets")
    X, ap = chain_links(z1, z2, v["ap"])
    vc = z1 * p * v["n1"] / 60000
    Ft = v["fy"] * v["P"] * 1000 / vc
    Fc = q * vc * vc
    S = Fb * 1000 / (Ft + Fc)
    pr = (Ft + Fc) / f
    dv = 1 - math.cos(math.pi / z1)
    state = (("uygun", "suitable") if S >= 7 and vc <= 15 else
             ("güvenlik düşük: büyük zincir seçin", "low safety: choose a larger chain") if S < 7 else
             ("zincir hızı yüksek (> 15 m/s)", "chain speed high (> 15 m/s)"))
    return {"p": p, "z2": z2, "d1": d1, "d2": d2, "v": vc, "Ft": Ft / 1000, "Fc": Fc, "X": X, "a": ap * p, "S": S,
            "pr": pr, "dv": dv * 100, "i_": z2 / z1, "state": state, "Fb": Fb}


CHAIN = Calc(
    id="chain", module="drives",
    name=("Makaralı zincir mekanizması", "Roller chain drive"),
    desc=("ISO 606 B serisi makaralı zincir: dişli çapları, zincir hızı, bakla sayısı (çift) ve gerçek eksen aralığı, "
          "poligon etkisi, mafsal basıncı, kopmaya karşı güvenlik.",
          "ISO 606 B-series roller chain: sprocket diameters, chain speed, link count (even) and actual centre distance, "
          "polygon effect, joint pressure, safety against breaking."),
    inputs=[
        In("code", "", ("zincir", "chain"), "", 12, 8, 32, 0, 1, CHAIN_CHOICES),
        In("P", "P", ("iletilen güç", "power"), "kW", 5.5, 0.01, 5000, 2, 0.5),
        In("n1", "n₁", ("küçük dişli devri", "small sprocket speed"), "d/dk", 720, 1, 1e4, 0, 10),
        In("z1", "z₁", ("küçük dişli diş sayısı", "small sprocket teeth"), "", 19, 9, 60, 0, 1),
        In("i", "i", ("çevrim oranı", "speed ratio"), "", 3, 1, 8, 2, 0.1),
        In("ap", "a₀/p", ("eksen aralığı (adım sayısı)", "centre distance (pitches)"), "", 40, 10, 120, 1, 1),
        In("fy", "f_y", ("işletme faktörü", "service factor"), "", 1.3, 1, 3, 2, 0.1),
    ],
    outputs=[
        Out("p", "p", ("zincir adımı", "chain pitch"), "mm", "ISO 606"),
        Out("z2", "z₂", ("büyük dişli diş sayısı", "large sprocket teeth"), "", "i·z₁"),
        Out("d1", "d₁", ("küçük dişli bölüm dairesi", "small sprocket pitch diameter"), "mm", "p / sin(180°/z₁)"),
        Out("d2", "d₂", ("büyük dişli bölüm dairesi", "large sprocket pitch diameter"), "mm", "p / sin(180°/z₂)"),
        Out("v", "v", ("zincir hızı", "chain speed"), "m/s", "z₁·p·n₁ / 60"),
        Out("X", "X", ("bakla sayısı", "number of links"), "", "2a₀/p + (z₁+z₂)/2 + ((z₂−z₁)/2π)²·p/a₀ → çift"),
        Out("a", "a", ("gerçek eksen aralığı", "actual centre distance"), "mm", "p/4·[k + √(k² − 8c)]"),
        Out("Ft", "F_t", ("çevre kuvveti", "chain pull"), "kN", "f_y·P / v"),
        Out("Fc", "F_c", ("merkezkaç kuvveti", "centrifugal force"), "N", "q·v²"),
        Out("pr", "p_r", ("mafsal basıncı", "joint pressure"), "N/mm²", "(F_t + F_c) / f"),
        Out("S", "S", ("kopmaya karşı güvenlik", "safety against breaking"), "", "F_B / (F_t + F_c) ≥ 7"),
        Out("dv", "Δv", ("poligon etkisi (hız dalgalanması)", "polygon effect (speed variation)"), "%", "1 − cos(180°/z₁)"),
        Out("state", "", ("değerlendirme", "assessment")),
    ],
    fn=_chain,
)

CALCS = [BELT, CHAIN]
