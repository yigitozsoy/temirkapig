"""Dişliler: düz, helisel, konik çift, planet takımı, diferansiyel, konik–helisel redüktör, şanzıman.

Mukavemet Akkurt (Makine Elemanları) yöntemiyle:
  diş dibi   σ = Fₜ·q·K₀·Kᵥ·Kₘ / (b·m)          q: form faktörü (Lewis, eşdeğer diş sayısından)
             σ_em = σ_D·K_y·K_b·K_R / K_ç         K_y 0,68 · K_b 1 · K_R 0,868 (%99) · K_ç 1,4
  yüzey      p_max = K_E·K_α·K_i·√(Fₜ·K₀·Kᵥ·Kₘ / (b·d₁))
             p_em = K_R·2,8·HB / S
Kᵥ dişli kalitesinden (DIN 3961) ve çevre hızından. Doğrulama: yigitozsoy.net Tip 3 konik–helisel redüktör
(8,5 kW, 990 d/dk, z 20/80 + 20/65) sayıları tests/smoke_test.py içinde."""
import math

from .base import Calc, CalcError, In, Out

# ad, σ_K (çekme), σ_D (eğilme sürekli), HB (diş yüzeyi), E (MPa)
MATERIALS = [
    (("C45 — normalize", "C45 — normalised"), 650, 300, 190, 210000),
    (("42CrMo4 — ıslah çeliği", "42CrMo4 — quenched & tempered"), 1000, 450, 300, 210000),
    (("16MnCr5 — sementasyon", "16MnCr5 — case hardened"), 900, 450, 620, 210000),
    (("20MnCr5 — sementasyon", "20MnCr5 — case hardened"), 1000, 500, 650, 210000),
    (("18CrNiMo7-6 — sementasyon", "18CrNiMo7-6 — case hardened"), 1200, 550, 650, 210000),
    (("34CrNiMo6 — nitrürlenmiş", "34CrNiMo6 — nitrided"), 1100, 500, 550, 210000),
    (("GG-25 — pik döküm", "EN-GJL-250 — grey cast iron"), 250, 90, 200, 110000),
    (("GGG-60 — küresel grafitli döküm", "EN-GJS-600 — ductile iron"), 600, 250, 230, 170000),
]
MAT = tuple((i, m[0]) for i, m in enumerate(MATERIALS))
KY, KB, KR, KC, KM = 0.68, 1.0, 0.868, 1.4, 1.0
OK = ("uygun ✓", "adequate ✓")


def _bad(what):
    return (f"yetersiz ✗ ({what[0]})", f"inadequate ✗ ({what[1]})")


def kv(q, v):
    """Dinamik faktör: DIN 3961 kalitesi (5 hassas … 12 kaba) ve çevre hızı v (m/s)."""
    qv = 17 - q
    B = 0.25 * max(0.0, 12 - qv) ** (2 / 3)
    A = 50 + 56 * (1 - B)
    return ((A + math.sqrt(200 * max(v, 0.0))) / A) ** B


def form_q(zv):
    """Lewis form faktörü q = 1 / Y (α = 20°, tam diş)."""
    return 1 / max(0.484 - 2.87 / max(zv, 6.0), 0.12)


def strength(v, Ft, b, m_b, d1, zv1, zv2, iv, alpha_t, vel):
    """Ortak mukavemet: diş dibi (pinyon, çark) ve yüzey (Hertz)."""
    q = round(v["Q"])
    K0 = v["K0"]
    Kv = kv(q, vel)
    m1, m2 = MATERIALS[int(v["mat1"])], MATERIALS[int(v["mat2"])]
    K = K0 * Kv * KM
    sF1 = Ft * form_q(zv1) * K / (b * m_b)
    sF2 = Ft * form_q(zv2) * K / (b * m_b)
    se1 = m1[2] * KY * KB * KR / KC
    se2 = m2[2] * KY * KB * KR / KC
    E = 2 * m1[4] * m2[4] / (m1[4] + m2[4])
    KE = math.sqrt(0.35 * E)
    Ka = math.sqrt(2 / math.sin(2 * alpha_t))
    Ki = math.sqrt((iv + 1) / iv)
    pmax = KE * Ka * Ki * math.sqrt(Ft * K / (b * d1))
    pem = KR * 2.8 * min(m1[3], m2[3]) / v["S"]
    if sF1 > se1 or sF2 > se2:
        st = _bad(("diş dibi", "tooth root"))
    elif pmax > pem:
        st = _bad(("yüzey basıncı", "surface pressure"))
    else:
        st = OK
    return {"Kv": Kv, "q1": form_q(zv1), "sF1": sF1, "sF2": sF2, "se1": se1, "se2": se2,
            "pmax": pmax, "pem": pem, "state": st}


def _load_ins(P=5.0, n1=1450.0, K0=1.25, mat1=1, mat2=1):
    return [
        In("P", "P", ("iletilen güç", "power"), "kW", P, 0.01, 100000, 2, 0.5),
        In("n1", "n₁", ("pinyon devri", "pinion speed"), "d/dk", n1, 1, 100000, 1, 10),
        In("K0", "K₀", ("işletme faktörü", "application factor"), "", K0, 1, 3, 2, 0.05),
        In("Q", "Q", ("kalite (DIN 3961)", "quality (DIN 3961)"), "", 7, 5, 12, 0, 1),
        In("mat1", "", ("pinyon malzemesi", "pinion material"), "", mat1, choices=MAT),
        In("mat2", "", ("çark malzemesi", "gear material"), "", mat2, choices=MAT),
        In("S", "S", ("yüzey emniyeti", "surface safety factor"), "", 1.5, 1, 4, 2, 0.1),
    ]


def _load_outs(axial=True, bevel=False):
    o = [
        Out("n2", "n₂", ("çark devri", "gear speed"), "d/dk", "n₁ / i"),
        Out("T1", "M_d1", ("pinyon momenti", "pinion torque"), "N·m", "9550·P / n₁"),
        Out("T2", "M_d2", ("çark momenti", "gear torque"), "N·m", "M_d1·i"),
        Out("vel", "v", ("çevre hızı", "pitch line velocity"), "m/s", "π·d₁·n₁ / 60000"),
        Out("Ft", "F_t", ("teğetsel kuvvet", "tangential force"), "N",
            "2000·M_d1 / d_m1" if bevel else "2000·M_d1 / d₁"),
        Out("Fr", "F_r", ("radyal kuvvet (pinyon)", "radial force (pinion)"), "N",
            "F_t·tan α·cos δ₁" if bevel else ("F_t·tan αₙ / cos β" if axial else "F_t·tan α")),
    ]
    if axial:
        o.append(Out("Fa", "F_a", ("eksenel kuvvet (pinyon)", "axial force (pinion)"), "N",
                     "F_t·tan α·sin δ₁" if bevel else "F_t·tan β"))
    o += [
        Out("Kv", "K_v", ("dinamik faktör", "dynamic factor"), "", "DIN 3961 kalitesi ve v"),
        Out("sF1", "σ_1", ("pinyon diş dibi gerilmesi", "pinion root stress"), "MPa", "F_t·q·K₀·K_v·K_m / (b·m)"),
        Out("sF2", "σ_2", ("çark diş dibi gerilmesi", "gear root stress"), "MPa", "F_t·q·K₀·K_v·K_m / (b·m)"),
        Out("se1", "σ_em1", ("pinyon emniyetli gerilme", "pinion allowable stress"), "MPa", "σ_D·K_y·K_b·K_R / K_ç"),
        Out("se2", "σ_em2", ("çark emniyetli gerilme", "gear allowable stress"), "MPa", "σ_D·K_y·K_b·K_R / K_ç"),
        Out("pmax", "p_max", ("Hertz yüzey basıncı", "Hertz contact pressure"), "MPa",
            "K_E·K_α·K_i·√(F_t·K₀·K_v·K_m / (b·d₁))"),
        Out("pem", "p_em", ("emniyetli yüzey basıncı", "allowable contact pressure"), "MPa", "K_R·2,8·HB / S"),
        Out("state", "", ("mukavemet", "strength"), "", "σ ≤ σ_em ve p_max ≤ p_em"),
    ]
    return o


def _power(v, d1, i):
    P, n1 = v["P"], v["n1"]
    if P <= 0 or n1 <= 0:
        raise CalcError("Güç ve devir sıfırdan büyük olmalı", "Power and speed must be positive")
    T1 = 9550 * P / n1
    return {"n2": n1 / i, "T1": T1, "T2": T1 * i, "vel": math.pi * d1 * n1 / 60000}


def _teeth(*zs):
    if any(z < 6 for z in zs):
        raise CalcError("Diş sayısı en az 6 olmalı", "Tooth count must be at least 6")


def _contact_ratio(da1, db1, da2, db2, a, at, pbt):
    g = (math.sqrt(max(da1 ** 2 - db1 ** 2, 0)) + math.sqrt(max(da2 ** 2 - db2 ** 2, 0))) / 2 - a * math.sin(at)
    return g / pbt


# ------------------------------------------------------------------ düz dişli
def _spur(v):
    m, z1, z2, a_deg, b = v["m"], round(v["z1"]), round(v["z2"]), v["alpha"], v["b"]
    if m <= 0 or b <= 0:
        raise CalcError("Modül ve diş genişliği sıfırdan büyük olmalı", "Module and face width must be positive")
    _teeth(z1, z2)
    d1, d2 = m * z1, m * z2
    al = math.radians(a_deg)
    i = z2 / z1
    a = (d1 + d2) / 2
    r = {"i": i, "d1": d1, "d2": d2, "da1": d1 + 2 * m, "da2": d2 + 2 * m, "df1": d1 - 2.5 * m, "df2": d2 - 2.5 * m,
         "db1": d1 * math.cos(al), "db2": d2 * math.cos(al), "a": a, "p": math.pi * m}
    r["eps"] = _contact_ratio(r["da1"], r["db1"], r["da2"], r["db2"], a, al, math.pi * m * math.cos(al))
    r.update(_power(v, d1, i))
    Ft = 2000 * r["T1"] / d1
    r.update({"Ft": Ft, "Fr": Ft * math.tan(al), "Fn": Ft / math.cos(al)})
    r.update(strength(v, Ft, b, m, d1, z1, z2, i, al, r["vel"]))
    return r


SPUR = Calc(
    id="spur_pair", module="gears",
    name=("Düz dişli çifti", "Spur gear pair"),
    desc=("Standart evolvent düz dişli çifti: ölçüler, kavrama oranı, kuvvetler ve Akkurt yöntemiyle diş dibi ve "
          "yüzey mukavemeti.",
          "Standard involute spur gear pair: dimensions, contact ratio, forces and root / surface strength."),
    inputs=[
        In("m", "m", ("modül", "module"), "mm", 3, 0.5, 50, 2, 0.25),
        In("z1", "z₁", ("pinyon diş sayısı", "pinion teeth"), "", 20, 6, 400, 0, 1),
        In("z2", "z₂", ("çark diş sayısı", "gear teeth"), "", 50, 6, 400, 0, 1),
        In("alpha", "α", ("kavrama açısı", "pressure angle"), "°", 20, 14.5, 30, 1, 0.5),
        In("b", "b", ("diş genişliği", "face width"), "mm", 40, 1, 1000, 1, 1),
    ] + _load_ins(),
    outputs=[
        Out("i", "i", ("çevrim oranı", "gear ratio"), "", "z₂ / z₁"),
        Out("d1", "d₁", ("pinyon bölüm dairesi", "pinion pitch diameter"), "mm", "m·z₁"),
        Out("d2", "d₂", ("çark bölüm dairesi", "gear pitch diameter"), "mm", "m·z₂"),
        Out("a", "a", ("eksenler arası", "centre distance"), "mm", "(d₁ + d₂) / 2"),
        Out("da1", "d_a1", ("pinyon baş dairesi", "pinion tip diameter"), "mm", "d₁ + 2m"),
        Out("da2", "d_a2", ("çark baş dairesi", "gear tip diameter"), "mm", "d₂ + 2m"),
        Out("df1", "d_f1", ("pinyon taban dairesi", "pinion root diameter"), "mm", "d₁ − 2,5m"),
        Out("df2", "d_f2", ("çark taban dairesi", "gear root diameter"), "mm", "d₂ − 2,5m"),
        Out("db1", "d_b1", ("pinyon temel dairesi", "pinion base diameter"), "mm", "d₁·cos α"),
        Out("db2", "d_b2", ("çark temel dairesi", "gear base diameter"), "mm", "d₂·cos α"),
        Out("p", "p", ("adım", "circular pitch"), "mm", "π·m"),
        Out("eps", "ε", ("kavrama oranı", "contact ratio"), "", "kavrama boyu / (π·m·cos α)"),
    ] + _load_outs(axial=False) + [Out("Fn", "F_n", ("normal kuvvet", "normal force"), "N", "F_t / cos α")],
    fn=_spur,
    parts=[("d1", ("Pinyon", "Pinion")), ("d2", ("Çark", "Gear")), ("T1", ("Giriş mili", "Input shaft")),
           ("T2", ("Çıkış mili", "Output shaft")), ("Ft", ("Teğetsel kuvvet", "Tangential force")),
           ("Fr", ("Radyal kuvvet", "Radial force")), ("a", ("Eksenler arası", "Centre distance"))],
)


# ------------------------------------------------------------------ helisel dişli
HANDS = (("pinyon sol · çark sağ", "pinion left · gear right"), ("pinyon sağ · çark sol", "pinion right · gear left"),
         ("ok dişli (çift helis)", "herringbone (double helical)"))


def _helical(v):
    mn, z1, z2, an_deg, be_deg, b = v["mn"], round(v["z1"]), round(v["z2"]), v["alpha"], v["beta"], v["b"]
    if mn <= 0 or b <= 0:
        raise CalcError("Modül ve diş genişliği sıfırdan büyük olmalı", "Module and face width must be positive")
    if not 0 < be_deg < 45:
        raise CalcError("Helis açısı 0° ile 45° arasında olmalı", "Helix angle must be between 0° and 45°")
    _teeth(z1, z2)
    an, be = math.radians(an_deg), math.radians(be_deg)
    mt = mn / math.cos(be)
    at = math.atan(math.tan(an) / math.cos(be))
    d1, d2 = mt * z1, mt * z2
    i = z2 / z1
    a = (d1 + d2) / 2
    da1, da2 = d1 + 2 * mn, d2 + 2 * mn
    db1, db2 = d1 * math.cos(at), d2 * math.cos(at)
    zv1, zv2 = z1 / math.cos(be) ** 3, z2 / math.cos(be) ** 3
    herring = round(v["hand"]) == 2
    r = {"i": i, "mt": mt, "at": math.degrees(at), "d1": d1, "d2": d2, "a": a, "da1": da1, "da2": da2,
         "df1": d1 - 2.5 * mn, "df2": d2 - 2.5 * mn, "zv1": zv1, "zv2": zv2,
         "eps": _contact_ratio(da1, db1, da2, db2, a, at, math.pi * mt * math.cos(at)),
         "epsb": b * math.sin(be) / (math.pi * mn),
         "beta": be_deg, "hand": HANDS[min(2, max(0, round(v["hand"])))]}
    r.update(_power(v, d1, i))
    Ft = 2000 * r["T1"] / d1
    r.update({"Ft": Ft, "Fr": Ft * math.tan(an) / math.cos(be), "Fa": 0.0 if herring else Ft * math.tan(be)})
    r.update(strength(v, Ft, b, mn, d1, zv1, zv2, i, at, r["vel"]))
    return r


HELICAL = Calc(
    id="helical_pair", module="gears",
    name=("Helisel dişli çifti", "Helical gear pair"),
    desc=("Paralel eksenli helisel dişliler: alın modülü, eşdeğer diş sayısı, eksenel kuvvet ve helis yönü. "
          "Dış dişli çiftinde helis yönleri terstir; ok dişlide eksenel kuvvetler birbirini götürür.",
          "Parallel-axis helical gears: transverse module, virtual tooth count, axial force and hand of helix."),
    inputs=[
        In("mn", "mₙ", ("normal modül", "normal module"), "mm", 5, 0.5, 50, 2, 0.25),
        In("z1", "z₁", ("pinyon diş sayısı", "pinion teeth"), "", 20, 6, 400, 0, 1),
        In("z2", "z₂", ("çark diş sayısı", "gear teeth"), "", 65, 6, 400, 0, 1),
        In("beta", "β", ("helis açısı", "helix angle"), "°", 15, 1, 44, 1, 1),
        In("hand", "", ("helis yönü", "hand of helix"), "", 0, choices=tuple(enumerate(HANDS))),
        In("alpha", "αₙ", ("normal kavrama açısı", "normal pressure angle"), "°", 20, 14.5, 30, 1, 0.5),
        In("b", "b", ("diş genişliği", "face width"), "mm", 80, 1, 1000, 1, 1),
    ] + _load_ins(P=8.33, n1=247.5, K0=1.75, mat1=3, mat2=3),
    outputs=[
        Out("i", "i", ("çevrim oranı", "gear ratio"), "", "z₂ / z₁"),
        Out("hand", "", ("helis yönü", "hand of helix"), "", "dış çiftte zıt yön"),
        Out("beta", "β", ("helis açısı", "helix angle"), "°", "girdi"),
        Out("mt", "mₜ", ("alın modülü", "transverse module"), "mm", "mₙ / cos β"),
        Out("at", "αₜ", ("alın kavrama açısı", "transverse pressure angle"), "°", "atan(tan αₙ / cos β)"),
        Out("d1", "d₁", ("pinyon bölüm dairesi", "pinion pitch diameter"), "mm", "mₜ·z₁"),
        Out("d2", "d₂", ("çark bölüm dairesi", "gear pitch diameter"), "mm", "mₜ·z₂"),
        Out("a", "a", ("eksenler arası", "centre distance"), "mm", "(d₁ + d₂) / 2"),
        Out("da1", "d_a1", ("pinyon baş dairesi", "pinion tip diameter"), "mm", "d₁ + 2mₙ"),
        Out("da2", "d_a2", ("çark baş dairesi", "gear tip diameter"), "mm", "d₂ + 2mₙ"),
        Out("df1", "d_f1", ("pinyon taban dairesi", "pinion root diameter"), "mm", "d₁ − 2,5mₙ"),
        Out("df2", "d_f2", ("çark taban dairesi", "gear root diameter"), "mm", "d₂ − 2,5mₙ"),
        Out("zv1", "z_e1", ("pinyon eşdeğer diş sayısı", "pinion virtual teeth"), "", "z₁ / cos³β"),
        Out("zv2", "z_e2", ("çark eşdeğer diş sayısı", "gear virtual teeth"), "", "z₂ / cos³β"),
        Out("eps", "ε_α", ("alın kavrama oranı", "transverse contact ratio"), "", "kavrama boyu / (π·mₜ·cos αₜ)"),
        Out("epsb", "ε_β", ("helis kavrama oranı", "overlap ratio"), "", "b·sin β / (π·mₙ)"),
    ] + _load_outs(axial=True),
    fn=_helical,
    parts=[("d1", ("Helisel pinyon", "Helical pinion")), ("d2", ("Helisel çark", "Helical gear")),
           ("T1", ("Giriş mili", "Input shaft")), ("T2", ("Çıkış mili", "Output shaft")),
           ("Ft", ("Teğetsel kuvvet", "Tangential force")), ("Fr", ("Radyal kuvvet", "Radial force")),
           ("Fa", ("Eksenel kuvvet", "Axial force")), ("a", ("Eksenler arası", "Centre distance"))],
)


# ------------------------------------------------------------------ konik dişli
def _bevel_geo(m, z1, z2, b, Sig):
    S = math.radians(Sig)
    d1 = math.atan(math.sin(S) / (z2 / z1 + math.cos(S)))
    d2 = S - d1
    D1, D2 = m * z1, m * z2
    Re = D1 / (2 * math.sin(d1))
    if b > Re / 2:
        raise CalcError("Diş genişliği dış koni mesafesinin yarısını geçmemeli (b ≤ Rₑ/3 önerilir)",
                        "Face width must not exceed half the cone distance (b ≤ Re/3 recommended)")
    k = 1 - 0.5 * b / Re
    return d1, d2, D1, D2, Re, D1 * k, D2 * k


def _bevel(v):
    m, z1, z2, b, Sig, al_deg = v["m"], round(v["z1"]), round(v["z2"]), v["b"], v["sigma"], v["alpha"]
    if m <= 0 or b <= 0:
        raise CalcError("Modül ve diş genişliği sıfırdan büyük olmalı", "Module and face width must be positive")
    _teeth(z1, z2)
    de1, de2, D1, D2, Re, dm1, dm2 = _bevel_geo(m, z1, z2, b, Sig)
    al = math.radians(al_deg)
    i = z2 / z1
    zv1, zv2 = z1 / math.cos(de1), z2 / math.cos(de2)
    r = {"i": i, "delta1": math.degrees(de1), "delta2": math.degrees(de2), "d1": D1, "d2": D2, "Re": Re,
         "dm1": dm1, "dm2": dm2, "da1": D1 + 2 * m * math.cos(de1), "da2": D2 + 2 * m * math.cos(de2),
         "zv1": zv1, "zv2": zv2, "bre": b / Re}
    r.update(_power(v, D1, i))
    Ft = 2000 * r["T1"] / dm1
    r.update({"Ft": Ft, "Fr": Ft * math.tan(al) * math.cos(de1), "Fa": Ft * math.tan(al) * math.sin(de1)})
    r.update(strength(v, Ft, b, m * dm1 / D1, dm1 / math.cos(de1), zv1, zv2, zv2 / zv1, al, r["vel"]))
    return r


BEVEL = Calc(
    id="bevel_pair", module="gears",
    name=("Düz konik dişli çifti", "Straight bevel gear pair"),
    desc=("Kesişen eksenli düz konik dişliler: bölüm konisi açıları, koni mesafesi, ortalama çaplar ve kuvvetler. "
          "Σ = 90° iken pinyonun eksenel kuvveti çarkın radyal kuvvetine eşittir.",
          "Straight bevel gears on intersecting axes: pitch cone angles, cone distance, mean diameters and forces."),
    inputs=[
        In("m", "m", ("dış modül", "outer module"), "mm", 4, 0.5, 50, 2, 0.25),
        In("z1", "z₁", ("pinyon diş sayısı", "pinion teeth"), "", 20, 6, 300, 0, 1),
        In("z2", "z₂", ("çark diş sayısı", "gear teeth"), "", 80, 6, 300, 0, 1),
        In("sigma", "Σ", ("eksenler arası açı", "shaft angle"), "°", 90, 30, 150, 1, 5),
        In("alpha", "α", ("kavrama açısı", "pressure angle"), "°", 20, 14.5, 30, 1, 0.5),
        In("b", "b", ("diş genişliği", "face width"), "mm", 40, 1, 500, 1, 1),
    ] + _load_ins(P=8.5, n1=990, K0=1.75, mat1=3, mat2=3),
    outputs=[
        Out("i", "i", ("çevrim oranı", "gear ratio"), "", "z₂ / z₁"),
        Out("delta1", "δ₁", ("pinyon bölüm konisi açısı", "pinion pitch cone angle"), "°",
            "atan(sin Σ / (i + cos Σ))"),
        Out("delta2", "δ₂", ("çark bölüm konisi açısı", "gear pitch cone angle"), "°", "Σ − δ₁"),
        Out("d1", "d₁", ("pinyon dış bölüm çapı", "pinion outer pitch diameter"), "mm", "m·z₁"),
        Out("d2", "d₂", ("çark dış bölüm çapı", "gear outer pitch diameter"), "mm", "m·z₂"),
        Out("Re", "Rₑ", ("dış koni mesafesi", "outer cone distance"), "mm", "d₁ / (2·sin δ₁)"),
        Out("dm1", "d_m1", ("pinyon ortalama çapı", "pinion mean diameter"), "mm", "d₁·(1 − 0,5·b / Rₑ)"),
        Out("dm2", "d_m2", ("çark ortalama çapı", "gear mean diameter"), "mm", "d₂·(1 − 0,5·b / Rₑ)"),
        Out("da1", "d_a1", ("pinyon baş çapı", "pinion tip diameter"), "mm", "d₁ + 2m·cos δ₁"),
        Out("da2", "d_a2", ("çark baş çapı", "gear tip diameter"), "mm", "d₂ + 2m·cos δ₂"),
        Out("zv1", "z_e1", ("pinyon eşdeğer diş sayısı", "pinion virtual teeth"), "", "z₁ / cos δ₁"),
        Out("zv2", "z_e2", ("çark eşdeğer diş sayısı", "gear virtual teeth"), "", "z₂ / cos δ₂"),
        Out("bre", "b/Rₑ", ("genişlik oranı", "face width ratio"), "", "≤ 1/3 önerilir"),
    ] + _load_outs(axial=True, bevel=True),
    fn=_bevel,
    parts=[("dm1", ("Konik pinyon", "Bevel pinion")), ("dm2", ("Konik çark", "Bevel gear")),
           ("T1", ("Pinyon mili", "Pinion shaft")), ("T2", ("Çark mili", "Gear shaft")),
           ("Re", ("Bölüm konisi", "Pitch cone")), ("Ft", ("Teğetsel kuvvet", "Tangential force")),
           ("Fr", ("Radyal kuvvet", "Radial force")), ("Fa", ("Eksenel kuvvet", "Axial force"))],
)


# ------------------------------------------------------------------ planet dişli
PL_MODES = (("halka sabit: güneş → taşıyıcı", "ring fixed: sun → carrier"),
            ("taşıyıcı sabit: güneş → halka", "carrier fixed: sun → ring"),
            ("güneş sabit: halka → taşıyıcı", "sun fixed: ring → carrier"))


def planet_speeds(zs, zr, mode, n_in):
    """(güneş, taşıyıcı, halka) devirleri; Willis: (n_s − n_c) / (n_r − n_c) = −z_r / z_s."""
    if mode == 0:
        return n_in, n_in * zs / (zs + zr), 0.0
    if mode == 1:
        return n_in, 0.0, -n_in * zs / zr
    return 0.0, n_in * zr / (zs + zr), n_in


def _planet(v):
    zs, zp, N, m, mode = round(v["zs"]), round(v["zp"]), round(v["N"]), v["m"], min(2, max(0, round(v["mode"])))
    _teeth(zs, zp)
    if N < 1:
        raise CalcError("En az bir planet olmalı", "At least one planet is needed")
    if m <= 0:
        raise CalcError("Modül sıfırdan büyük olmalı", "Module must be positive")
    zr = zs + 2 * zp
    ns, nc, nr = planet_speeds(zs, zr, mode, v["n_in"])
    n_out = (nc, nr, nc)[mode]
    i = v["n_in"] / n_out
    np_rel = -(ns - nc) * zs / zp
    a = m * (zs + zp) / 2
    da_p = m * (zp + 2)
    asm = (zs + zr) / N
    T_s = v["T_in"] * (1.0 if mode < 2 else zs / zr)
    T_out = v["T_in"] * i * v["eta"]
    return {"zr": zr, "i": i, "n_out": n_out, "T_out": T_out, "ns": ns, "nc": nc, "nr": nr, "np": np_rel,
            "ds": m * zs, "dp": m * zp, "dr": m * zr, "a": a,
            "Ft": 2000 * abs(T_s) / (m * zs * N),
            "asm": OK if abs(asm - round(asm)) < 1e-9 else
            (f"uygun değil ✗ ((z_s + z_r)/N = {asm:.2f}, tam sayı olmalı)",
             f"not possible ✗ ((z_s + z_r)/N = {asm:.2f} must be an integer)"),
            "nbr": OK if 2 * a * math.sin(math.pi / N) > da_p + 0.5 * m or N == 1 else
            ("uygun değil ✗ (planetler birbirine değiyor)", "not possible ✗ (planets touch)")}


PLANET = Calc(
    id="planetary", module="gears",
    name=("Planet dişli takımı", "Planetary gear set"),
    desc=("Güneş, planetler, taşıyıcı ve iç dişli halka. Hangi eleman sabit tutulursa çevrim oranı ona göre değişir "
          "(Willis denklemi). Montaj için (z_s + z_r) / N tam sayı olmalı.",
          "Sun, planets, carrier and internal ring gear. The ratio depends on which member is held (Willis equation)."),
    inputs=[
        In("zs", "z_s", ("güneş diş sayısı", "sun teeth"), "", 24, 6, 300, 0, 1),
        In("zp", "z_p", ("planet diş sayısı", "planet teeth"), "", 18, 6, 300, 0, 1),
        In("N", "N", ("planet sayısı", "number of planets"), "", 3, 1, 8, 0, 1),
        In("m", "m", ("modül", "module"), "mm", 2, 0.5, 20, 2, 0.25),
        In("b", "b", ("diş genişliği", "face width"), "mm", 20, 1, 500, 1, 1),
        In("mode", "", ("çalışma biçimi", "arrangement"), "", 0, choices=tuple(enumerate(PL_MODES))),
        In("n_in", "n_g", ("giriş devri", "input speed"), "d/dk", 1500, 1, 100000, 1, 10),
        In("T_in", "M_g", ("giriş momenti", "input torque"), "N·m", 50, 0.01, 1e6, 2, 1),
        In("eta", "η", ("verim", "efficiency"), "", 0.97, 0.5, 1, 3, 0.01),
    ],
    outputs=[
        Out("i", "i", ("çevrim oranı", "ratio"), "", "halka sabit: 1 + z_r/z_s"),
        Out("n_out", "n_ç", ("çıkış devri", "output speed"), "d/dk", "n_g / i"),
        Out("T_out", "M_ç", ("çıkış momenti", "output torque"), "N·m", "M_g·i·η"),
        Out("zr", "z_r", ("halka diş sayısı", "ring teeth"), "", "z_s + 2·z_p"),
        Out("ns", "n_s", ("güneş devri", "sun speed"), "d/dk", "Willis"),
        Out("nc", "n_c", ("taşıyıcı devri", "carrier speed"), "d/dk", "Willis"),
        Out("nr", "n_r", ("halka devri", "ring speed"), "d/dk", "Willis"),
        Out("np", "n_p", ("planetin taşıyıcıya göre devri", "planet speed rel. to carrier"), "d/dk",
            "−(n_s − n_c)·z_s / z_p"),
        Out("ds", "d_s", ("güneş bölüm dairesi", "sun pitch diameter"), "mm", "m·z_s"),
        Out("dp", "d_p", ("planet bölüm dairesi", "planet pitch diameter"), "mm", "m·z_p"),
        Out("dr", "d_r", ("halka bölüm dairesi", "ring pitch diameter"), "mm", "m·z_r"),
        Out("a", "a", ("güneş–planet eksen aralığı", "sun–planet centre distance"), "mm", "m·(z_s + z_p) / 2"),
        Out("Ft", "F_t", ("planet başına teğetsel kuvvet", "tangential force per planet"), "N",
            "2000·M_s / (d_s·N)"),
        Out("asm", "", ("montaj şartı", "assembly condition"), "", "(z_s + z_r) / N tam sayı"),
        Out("nbr", "", ("komşuluk şartı", "neighbour condition"), "", "2a·sin(π/N) > d_a,p"),
    ],
    fn=_planet,
    parts=[("ds", ("Güneş dişli", "Sun gear")), ("dp", ("Planet dişliler", "Planet gears")),
           ("dr", ("Halka dişli", "Ring gear")), ("nc", ("Taşıyıcı", "Carrier")),
           ("n_out", ("Çıkış mili", "Output shaft"))],
)


# ------------------------------------------------------------------ diferansiyel
def _diff(v):
    zp, zr, zsat, zside = round(v["zp"]), round(v["zr"]), round(v["zsat"]), round(v["zside"])
    _teeth(zp, zsat, zside)
    if zr < zp:
        raise CalcError("Çember dişli pinyondan büyük olmalı", "Ring gear must be larger than the pinion")
    R, w = v["R"], v["w"]
    if R and R < w / 2:
        raise CalcError("Viraj yarıçapı iz genişliğinin yarısından küçük olamaz",
                        "Turn radius cannot be less than half the track")
    i0 = zr / zp
    nc = v["n_in"] / i0
    k = w / (2 * R) if R else 0.0
    nL, nR = nc * (1 - k), nc * (1 + k)
    Tc = v["T_in"] * i0 * v["eta"]
    return {"i0": i0, "nc": nc, "nL": nL, "nR": nR, "nsat": (nR - nL) / 2 * zside / zsat,
            "Tc": Tc, "TL": Tc / 2, "TR": Tc / 2, "vel": nc * 2 * math.pi / 60 * v["rw"] * 3.6}


DIFF = Calc(
    id="differential", module="gears",
    name=("Diferansiyel", "Differential"),
    desc=("Konik pinyon ve çember dişli devri düşürür; kutudaki satelitler (örümcek dişliler) virajda iç tekerleği "
          "yavaşlatıp dışı hızlandırır, momenti iki aksa eşit böler. Viraj yarıçapı 0 → düz yol.",
          "Bevel pinion and ring gear reduce speed; the spider gears let the outer wheel turn faster in a bend "
          "while splitting torque equally. Turn radius 0 → straight."),
    inputs=[
        In("zp", "z_p", ("pinyon diş sayısı", "pinion teeth"), "", 11, 6, 60, 0, 1),
        In("zr", "z_ç", ("çember dişli diş sayısı", "ring gear teeth"), "", 41, 6, 120, 0, 1),
        In("zsat", "z_sat", ("satelit diş sayısı", "spider gear teeth"), "", 10, 6, 40, 0, 1),
        In("zside", "z_y", ("yan dişli diş sayısı", "side gear teeth"), "", 16, 6, 40, 0, 1),
        In("n_in", "n_k", ("kardan mili devri", "propeller shaft speed"), "d/dk", 2500, 0, 20000, 0, 50),
        In("T_in", "M_k", ("kardan momenti", "propeller shaft torque"), "N·m", 400, 0, 1e5, 1, 10),
        In("R", "R", ("viraj yarıçapı (sola)", "turn radius (left)"), "m", 12, 0, 1000, 1, 1),
        In("w", "s", ("iz genişliği", "track width"), "m", 1.55, 0.5, 4, 2, 0.05),
        In("rw", "r_t", ("tekerlek yarıçapı", "wheel radius"), "m", 0.32, 0.1, 1.5, 3, 0.01),
        In("eta", "η", ("verim", "efficiency"), "", 0.95, 0.5, 1, 3, 0.01),
    ],
    outputs=[
        Out("i0", "i₀", ("son çevrim oranı", "final drive ratio"), "", "z_ç / z_p"),
        Out("nc", "n_kutu", ("diferansiyel kutusu devri", "differential case speed"), "d/dk", "n_k / i₀"),
        Out("nL", "n_sol", ("sol (iç) tekerlek devri", "left (inner) wheel speed"), "d/dk", "n_kutu·(1 − s / 2R)"),
        Out("nR", "n_sağ", ("sağ (dış) tekerlek devri", "right (outer) wheel speed"), "d/dk",
            "n_kutu·(1 + s / 2R)"),
        Out("nsat", "n_sat", ("satelit dönüşü (kutuya göre)", "spider spin (rel. to case)"), "d/dk",
            "(n_sağ − n_sol) / 2 · z_y / z_sat"),
        Out("Tc", "M_kutu", ("kutu momenti", "case torque"), "N·m", "M_k·i₀·η"),
        Out("TL", "M_sol", ("sol aks momenti", "left axle torque"), "N·m", "M_kutu / 2"),
        Out("TR", "M_sağ", ("sağ aks momenti", "right axle torque"), "N·m", "M_kutu / 2"),
        Out("vel", "V", ("araç hızı", "vehicle speed"), "km/h", "n_kutu·2π/60·r_t·3,6"),
    ],
    fn=_diff,
    parts=[("zp", ("Konik pinyon", "Drive pinion")), ("zr", ("Çember dişli", "Ring gear")),
           ("nc", ("Diferansiyel kutusu", "Differential case")), ("zsat", ("Satelitler", "Spider gears")),
           ("nL", ("Sol yan dişli ve aks", "Left side gear and axle")),
           ("nR", ("Sağ yan dişli ve aks", "Right side gear and axle"))],
)


# ------------------------------------------------------------------ konik–helisel redüktör
def _reducer(v):
    P, n1, eta = v["P"], v["n1"], v["eta"]
    z1, z2, z3, z4 = (round(v[k]) for k in ("z1", "z2", "z3", "z4"))
    _teeth(z1, z2, z3, z4)
    if P <= 0 or n1 <= 0:
        raise CalcError("Güç ve devir sıfırdan büyük olmalı", "Power and speed must be positive")
    m, b1, mn = v["m"], v["b1"], v["mn"]
    be, al = math.radians(v["beta"]), math.radians(v["alpha"])
    de1, de2, D1, D2, Re, dm1, dm2 = _bevel_geo(m, z1, z2, b1, 90)
    i1, i2 = z2 / z1, z4 / z3
    Md1 = 9550 * P / n1
    Md2 = eta * i1 * Md1
    Md3 = eta * i2 * Md2
    mt = mn / math.cos(be)
    d3, d4 = mt * z3, mt * z4
    Ft1 = 2000 * Md1 / dm1
    Ft3 = 2000 * Md2 / d3
    return {"i1": i1, "i2": i2, "i": i1 * i2, "n2": n1 / i1, "n3": n1 / i1 / i2, "Md1": Md1, "Md2": Md2, "Md3": Md3,
            "Pout": P * eta * eta, "delta1": math.degrees(de1), "d1": D1, "d2": D2, "dm1": dm1, "Re": Re,
            "d3": d3, "d4": d4, "a2": (d3 + d4) / 2,
            "Ft1": Ft1, "Fr1": Ft1 * math.tan(al) * math.cos(de1), "Fa1": Ft1 * math.tan(al) * math.sin(de1),
            "Ft3": Ft3, "Fr3": Ft3 * math.tan(al) / math.cos(be), "Fa3": Ft3 * math.tan(be)}


REDUCER = Calc(
    id="reducer", module="gears",
    name=("Konik–helisel redüktör", "Bevel–helical reducer"),
    desc=("İki kademeli Tip 3 redüktör: 1. kademe düz konik (hareketi 90° çevirir), 2. kademe helisel. Varsayılanlar "
          "8,5 kW, 990 d/dk, i = 13 konveyör tahriki tasarımından.",
          "Two-stage type 3 reducer: straight bevel first stage (90° turn), helical second stage."),
    inputs=[
        In("P", "N", ("motor gücü", "motor power"), "kW", 8.5, 0.01, 10000, 2, 0.5),
        In("n1", "n₁", ("giriş devri", "input speed"), "d/dk", 990, 1, 20000, 1, 10),
        In("eta", "η", ("kademe verimi", "stage efficiency"), "", 0.98, 0.5, 1, 3, 0.01),
        In("z1", "z₁", ("konik pinyon diş sayısı", "bevel pinion teeth"), "", 20, 6, 200, 0, 1),
        In("z2", "z₂", ("konik çark diş sayısı", "bevel gear teeth"), "", 80, 6, 300, 0, 1),
        In("m", "m", ("konik dış modül", "bevel outer module"), "mm", 4, 0.5, 30, 2, 0.25),
        In("b1", "b₁", ("konik diş genişliği", "bevel face width"), "mm", 40, 1, 300, 1, 1),
        In("z3", "z₃", ("helisel pinyon diş sayısı", "helical pinion teeth"), "", 20, 6, 200, 0, 1),
        In("z4", "z₄", ("helisel çark diş sayısı", "helical gear teeth"), "", 65, 6, 300, 0, 1),
        In("mn", "mₙ", ("helisel normal modül", "helical normal module"), "mm", 5, 0.5, 30, 2, 0.25),
        In("beta", "β", ("helis açısı", "helix angle"), "°", 15, 1, 40, 1, 1),
        In("b2", "b₂", ("helisel diş genişliği", "helical face width"), "mm", 80, 1, 500, 1, 1),
        In("alpha", "α", ("kavrama açısı", "pressure angle"), "°", 20, 14.5, 30, 1, 0.5),
    ],
    outputs=[
        Out("i", "i", ("toplam çevrim oranı", "total ratio"), "", "i₁·i₂"),
        Out("i1", "i₁", ("1. kademe oranı", "1st stage ratio"), "", "z₂ / z₁"),
        Out("i2", "i₂", ("2. kademe oranı", "2nd stage ratio"), "", "z₄ / z₃"),
        Out("n2", "n₂", ("ara mil devri", "intermediate shaft speed"), "d/dk", "n₁ / i₁"),
        Out("n3", "n₃", ("çıkış devri", "output speed"), "d/dk", "n₂ / i₂"),
        Out("Md1", "M_d1", ("giriş mili momenti", "input shaft torque"), "N·m", "9550·N / n₁"),
        Out("Md2", "M_d2", ("ara mil momenti", "intermediate shaft torque"), "N·m", "η·i₁·M_d1"),
        Out("Md3", "M_d3", ("çıkış mili momenti", "output shaft torque"), "N·m", "η·i₂·M_d2"),
        Out("Pout", "N_ç", ("çıkış gücü", "output power"), "kW", "N·η²"),
        Out("delta1", "δ₁", ("pinyon bölüm konisi açısı", "pinion pitch cone angle"), "°", "atan(z₁ / z₂)"),
        Out("d1", "d₁", ("konik pinyon dış çapı", "bevel pinion outer diameter"), "mm", "m·z₁"),
        Out("dm1", "d_m1", ("konik pinyon ortalama çapı", "bevel pinion mean diameter"), "mm", "d₁·(1 − 0,5·b₁/Rₑ)"),
        Out("d2", "d₂", ("konik çark dış çapı", "bevel gear outer diameter"), "mm", "m·z₂"),
        Out("Re", "Rₑ", ("dış koni mesafesi", "outer cone distance"), "mm", "d₁ / (2·sin δ₁)"),
        Out("d3", "d₃", ("helisel pinyon bölüm çapı", "helical pinion pitch diameter"), "mm", "mₙ·z₃ / cos β"),
        Out("d4", "d₄", ("helisel çark bölüm çapı", "helical gear pitch diameter"), "mm", "mₙ·z₄ / cos β"),
        Out("a2", "a", ("eksenler arası (2. kademe)", "centre distance (2nd stage)"), "mm", "(d₃ + d₄) / 2"),
        Out("Ft1", "F_t1", ("konik teğetsel kuvvet", "bevel tangential force"), "N", "2000·M_d1 / d_m1"),
        Out("Fr1", "F_r1", ("konik pinyon radyal kuvvet", "bevel pinion radial force"), "N", "F_t1·tan α·cos δ₁"),
        Out("Fa1", "F_a1", ("konik pinyon eksenel kuvvet", "bevel pinion axial force"), "N", "F_t1·tan α·sin δ₁"),
        Out("Ft3", "F_t3", ("helisel teğetsel kuvvet", "helical tangential force"), "N", "2000·M_d2 / d₃"),
        Out("Fr3", "F_r3", ("helisel radyal kuvvet", "helical radial force"), "N", "F_t3·tan α / cos β"),
        Out("Fa3", "F_a3", ("helisel eksenel kuvvet", "helical axial force"), "N", "F_t3·tan β"),
    ],
    fn=_reducer,
    parts=[("Md1", ("Giriş mili I", "Input shaft I")), ("dm1", ("Konik pinyon", "Bevel pinion")),
           ("d2", ("Konik çark", "Bevel gear")), ("Md2", ("Ara mil II", "Intermediate shaft II")),
           ("d3", ("Helisel pinyon", "Helical pinion")), ("d4", ("Helisel çark", "Helical gear")),
           ("Md3", ("Çıkış mili III", "Output shaft III"))],
)


# ------------------------------------------------------------------ şanzıman
GEARS = (("1. vites", "1st gear"), ("2. vites", "2nd gear"), ("3. vites", "3rd gear"),
         ("4. vites (direkt)", "4th gear (direct)"), ("5. vites", "5th gear"))
GB_PAIRS = ("1", "2", "3", "5")


def gearbox_ratios(v):
    k0 = v["zb"] / v["za"]
    out = {}
    for g in GB_PAIRS:
        out[g] = k0 * v[f"z{g}b"] / v[f"z{g}a"]
    out["4"] = 1.0
    return out


def _gearbox(v):
    zs = [round(v[k]) for k in ("za", "zb", "z1a", "z1b", "z2a", "z2b", "z3a", "z3b", "z5a", "z5b")]
    _teeth(*zs)
    sel = min(4, max(0, round(v["gear"])))
    rat = gearbox_ratios(v)
    i = rat[str(sel + 1)]
    n_out = v["n_in"] / i
    a = v["m"] * (v["za"] + v["zb"]) / 2
    return {"i": i, "n_out": n_out, "T_out": v["T_in"] * i * (v["eta"] if sel != 3 else 1.0),
            "nc": v["n_in"] * v["za"] / v["zb"], "a": a,
            "i1": rat["1"], "i2": rat["2"], "i3": rat["3"], "i4": 1.0, "i5": rat["5"],
            "gear_txt": GEARS[sel],
            "V": n_out / v["i0"] * 2 * math.pi / 60 * v["rw"] * 3.6}


GEARBOX = Calc(
    id="gearbox", module="gears",
    name=("Beş vitesli şanzıman", "Five-speed gearbox"),
    desc=("Ara milli manuel şanzıman: giriş mili sabit kavrama dişlisiyle ara mili döndürür; seçilen vitesin "
          "senkromeç kovanı ana mil üzerindeki boşta dönen dişliyi mile bağlar. 4. viteste giriş ana mile doğrudan "
          "bağlanır. Etkin güç yolu modelde vurgulanır.",
          "Layshaft manual gearbox: the selected synchro sleeve locks a free-running gear to the main shaft."),
    inputs=[
        In("gear", "", ("vites", "gear"), "", 0, choices=tuple(enumerate(GEARS))),
        In("n_in", "n_m", ("motor devri", "engine speed"), "d/dk", 3000, 0, 20000, 0, 100),
        In("T_in", "M_m", ("motor momenti", "engine torque"), "N·m", 180, 0, 1e5, 1, 5),
        In("eta", "η", ("dişli kademesi verimi", "gear train efficiency"), "", 0.96, 0.5, 1, 3, 0.01),
        In("m", "m", ("modül", "module"), "mm", 3, 1, 10, 2, 0.25),
        In("za", "z_a", ("giriş sabit kavrama dişlisi", "input constant-mesh gear"), "", 19, 6, 80, 0, 1),
        In("zb", "z_b", ("ara mil sabit kavrama dişlisi", "layshaft constant-mesh gear"), "", 31, 6, 80, 0, 1),
        In("z1a", "z₁ₐ", ("1. vites ara mil dişlisi", "1st layshaft gear"), "", 13, 6, 80, 0, 1),
        In("z1b", "z₁ᵦ", ("1. vites ana mil dişlisi", "1st main shaft gear"), "", 37, 6, 80, 0, 1),
        In("z2a", "z₂ₐ", ("2. vites ara mil dişlisi", "2nd layshaft gear"), "", 19, 6, 80, 0, 1),
        In("z2b", "z₂ᵦ", ("2. vites ana mil dişlisi", "2nd main shaft gear"), "", 31, 6, 80, 0, 1),
        In("z3a", "z₃ₐ", ("3. vites ara mil dişlisi", "3rd layshaft gear"), "", 24, 6, 80, 0, 1),
        In("z3b", "z₃ᵦ", ("3. vites ana mil dişlisi", "3rd main shaft gear"), "", 26, 6, 80, 0, 1),
        In("z5a", "z₅ₐ", ("5. vites ara mil dişlisi", "5th layshaft gear"), "", 33, 6, 80, 0, 1),
        In("z5b", "z₅ᵦ", ("5. vites ana mil dişlisi", "5th main shaft gear"), "", 17, 6, 80, 0, 1),
        In("i0", "i₀", ("diferansiyel oranı", "final drive ratio"), "", 3.9, 1, 10, 2, 0.1),
        In("rw", "r_t", ("tekerlek yarıçapı", "wheel radius"), "m", 0.31, 0.1, 1.5, 3, 0.01),
    ],
    outputs=[
        Out("gear_txt", "", ("seçili vites", "selected gear"), "", "girdi"),
        Out("i", "i", ("vites oranı", "gear ratio"), "", "(z_b / z_a)·(z_kᵦ / z_kₐ)"),
        Out("n_out", "n_ç", ("çıkış devri", "output speed"), "d/dk", "n_m / i"),
        Out("T_out", "M_ç", ("çıkış momenti", "output torque"), "N·m", "M_m·i·η"),
        Out("V", "V", ("araç hızı", "vehicle speed"), "km/h", "n_ç / i₀ · 2π/60 · r_t · 3,6"),
        Out("nc", "n_a", ("ara mil devri", "layshaft speed"), "d/dk", "n_m·z_a / z_b"),
        Out("a", "a", ("eksenler arası", "centre distance"), "mm", "m·(z_a + z_b) / 2"),
        Out("i1", "i₁", ("1. vites oranı", "1st gear ratio"), "", "(z_b/z_a)·(z₁ᵦ/z₁ₐ)"),
        Out("i2", "i₂", ("2. vites oranı", "2nd gear ratio"), "", "(z_b/z_a)·(z₂ᵦ/z₂ₐ)"),
        Out("i3", "i₃", ("3. vites oranı", "3rd gear ratio"), "", "(z_b/z_a)·(z₃ᵦ/z₃ₐ)"),
        Out("i4", "i₄", ("4. vites oranı", "4th gear ratio"), "", "1 (direkt)"),
        Out("i5", "i₅", ("5. vites oranı", "5th gear ratio"), "", "(z_b/z_a)·(z₅ᵦ/z₅ₐ)"),
    ],
    fn=_gearbox,
    parts=[("n_in", ("Giriş mili", "Input shaft")), ("nc", ("Ara mil", "Layshaft")),
           ("n_out", ("Ana (çıkış) mili", "Main (output) shaft")), ("i1", ("1. vites dişlileri", "1st gear pair")),
           ("i2", ("2. vites dişlileri", "2nd gear pair")), ("i3", ("3. vites dişlileri", "3rd gear pair")),
           ("i5", ("5. vites dişlileri", "5th gear pair")), ("gear_txt", ("Senkromeç kovanları", "Synchro sleeves"))],
)

CALCS = [SPUR, HELICAL, BEVEL, PLANET, DIFF, REDUCER, GEARBOX]
