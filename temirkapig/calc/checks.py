"""Tasarım denetimleri: hesap sonucunu mühendislik sınırlarıyla karşılaştırır.

Her denetim (düzey, (Türkçe, English)) döndürür; düzey OK / WARN / BAD. Arayüz sonuçların başında özet kartı gösterir,
rapor da aynı listeyi yazar. Sınırlar ders kitabı (Akkurt, Shigley, Roloff/Matek, DIN) değerleridir; kesin değil, yön
göstericidir. Yeni denetim: CHECKS sözlüğüne hesap kimliğiyle bir işlev ekle."""
import math

from .base import fmt

OK, WARN, BAD = 0, 1, 2
LEVEL_NAME = {OK: ("uygun", "adequate"), WARN: ("dikkat", "caution"), BAD: ("yetersiz", "inadequate")}


def _f(s, nums, tr):
    return s.format(*(fmt(x, tr) if isinstance(x, (int, float)) else x for x in nums))


class Notes(list):
    def add(self, level, tr, en, *nums):
        """Metinlerde {} yer tutucuları sayılarla (dile göre ondalık) doldurulur."""
        self.append((level, (_f(tr, nums, True), _f(en, nums, False))))

    def ge(self, name, x, lim, warn=None, hint=("", "")):
        """x ≥ lim olmalı (emniyet katsayısı gibi); warn verilirse x < warn dikkat."""
        if x is None or isinstance(x, (str, tuple)) or x != x:
            return
        if x < lim:
            self.add(BAD, f"{name[0]} {{}} < {{}}{hint[0]}", f"{name[1]} {{}} < {{}}{hint[1]}", x, lim)
        elif warn is not None and x < warn:
            self.add(WARN, f"{name[0]} {{}}: sınıra yakın (önerilen ≥ {{}}){hint[0]}",
                     f"{name[1]} {{}}: close to the limit (recommended ≥ {{}}){hint[1]}", x, warn)
        else:
            self.add(OK, f"{name[0]} {{}} ≥ {{}}", f"{name[1]} {{}} ≥ {{}}", x, lim)

    def le(self, name, x, lim, unit="", warn=0.9, hint=("", "")):
        """x ≤ lim olmalı (gerilme ≤ emniyetli gerilme gibi); x > warn·lim dikkat."""
        if x is None or isinstance(x, (str, tuple)) or x != x:
            return
        u = f" {unit}" if unit else ""
        if x > lim:
            self.add(BAD, f"{name[0]} {{}} > {{}}{u}{hint[0]}", f"{name[1]} {{}} > {{}}{u}{hint[1]}", x, lim)
        elif warn and x > warn * lim:
            self.add(WARN, f"{name[0]} {{}} ≈ {{}}{u}: sınıra yakın", f"{name[1]} {{}} ≈ {{}}{u}: close to the limit", x, lim)
        else:
            self.add(OK, f"{name[0]} {{}} ≤ {{}}{u}", f"{name[1]} {{}} ≤ {{}}{u}", x, lim)


def worst(notes):
    return max((lv for lv, _ in notes), default=None)


def _bad_text(x):
    s = x[0] if isinstance(x, (tuple, list)) else str(x)
    return "✗" in s


# ------------------------------------------------------------------ termodinamik
def _rankine(v, r):
    n = Notes()
    x = r["x4"]
    if x < 0.85:
        n.add(BAD, "Türbin çıkışında nem çok yüksek (x₄ = {} < 0,85): kanat erozyonu. Kızdırmayı artırın ya da ara ısıtma ekleyin",
              "Turbine exit too wet (x₄ = {} < 0.85): blade erosion. Raise superheat or add reheat", x)
    elif x < 0.9:
        n.add(WARN, "Türbin çıkışı nemli (x₄ = {}, önerilen ≥ 0,90)", "Turbine exit wet (x₄ = {}, recommended ≥ 0.90)", x)
    elif x <= 1:
        n.add(OK, "Türbin çıkışı kuruluk x₄ = {} ≥ 0,90", "Turbine exit quality x₄ = {} ≥ 0.90", x)
    if v["T3"] > 600:
        n.add(WARN, "Türbin girişi {} °C: süper kritik altı tesislerde malzeme sınırı ~600 °C",
              "Turbine inlet {} °C: material limit is about 600 °C", v["T3"])
    return n


def _otto(v, r):
    n = Notes()
    otto = round(v["mode"]) == 1
    if otto:
        if v["r"] > 12:
            n.add(WARN, "Benzinli motorda r = {} > 12: vuruntu riski", "Spark ignition with r = {} > 12: knock risk", v["r"])
        else:
            n.add(OK, "Sıkıştırma oranı r = {} (benzinli 8–12)", "Compression ratio r = {} (SI 8–12)", v["r"])
    elif v["r"] < 14:
        n.add(BAD, "Dizelde r = {} < 14: sıkıştırma sonu sıcaklığı kendi kendine tutuşmaya yetmeyebilir",
              "Diesel with r = {} < 14: compression may not reach auto-ignition", v["r"])
    else:
        n.add(OK, "Sıkıştırma oranı r = {} (dizel 14–23)", "Compression ratio r = {} (diesel 14–23)", v["r"])
    n.le(("En yüksek basınç", "Peak pressure"), r["p3"], 200, "bar", warn=0.8)
    if r["T3"] > 2500:
        n.add(WARN, "En yüksek sıcaklık {} °C: hava standardı varsayımı gerçekçi değil",
              "Peak temperature {} °C: air-standard assumption unrealistic", r["T3"])
    return n


def _brayton(v, r):
    n = Notes()
    if r["wnet"] <= 0:
        n.add(BAD, "Net iş negatif: kompresör türbinden fazla iş çekiyor", "Negative net work: compressor absorbs more than the turbine")
    n.le(("Geri iş oranı", "Back work ratio"), r["bwr"], 0.7, warn=0.86)
    if v["eps"] > 0 and r["T4"] <= r["T2"]:
        n.add(BAD, "Rejeneratör işe yaramaz: türbin çıkışı ({} °C) kompresör çıkışından ({} °C) soğuk",
              "Regenerator useless: turbine exit ({} °C) colder than compressor exit ({} °C)", r["T4"], r["T2"])
    if v["T3"] > 1400:
        n.add(WARN, "Türbin girişi {} °C: kanat soğutması gerekir", "Turbine inlet {} °C: blade cooling required", v["T3"])
    return n


# ------------------------------------------------------------------ akışkanlar, pompalar
def _pipe(v, r):
    n = Notes()
    if v["rho"] > 500:                                   # sıvı
        if v["v"] > 3:
            n.add(WARN, "Hız {} m/s > 3 m/s: gürültü, erozyon ve su darbesi riski", "Velocity {} m/s > 3 m/s: noise, erosion, water hammer", v["v"])
        elif v["v"] < 0.3:
            n.add(WARN, "Hız {} m/s < 0,3 m/s: çökelme, boru gereğinden büyük", "Velocity {} m/s < 0.3 m/s: settling, pipe oversized", v["v"])
        else:
            n.add(OK, "Hız {} m/s (sıvıda önerilen 0,5–3 m/s)", "Velocity {} m/s (liquids 0.5–3 m/s)", v["v"])
    if 2300 <= r["re"] < 4000:
        n.add(WARN, "Geçiş bölgesi (Re = {}): sürtünme katsayısı belirsiz", "Transitional flow (Re = {}): friction factor uncertain", r["re"])
    return n


def _pump_euler(v, r):
    n = Notes()
    if r["H"] <= 0:
        n.add(BAD, "Basma yüksekliği sıfır ya da negatif", "Head zero or negative")
    if v["beta2"] > 35:
        n.add(WARN, "β₂ = {}° > 35°: H–Q eğrisi kararsızlaşabilir (tipik 20–30°)", "β₂ = {}° > 35°: unstable H–Q curve (typical 20–30°)", v["beta2"])
    else:
        n.add(OK, "Kanat çıkış açısı β₂ = {}° (tipik 15–35°)", "Blade exit angle β₂ = {}° (typical 15–35°)", v["beta2"])
    if v["z"] < 5:
        n.add(WARN, "Kanat sayısı {} az: kayma büyük, verim düşer", "Only {} blades: large slip, low efficiency", v["z"])
    return n


def _pump_point(v, r):
    n = Notes()
    q = r["Qr"]
    if q < 0.6 or q > 1.25:
        n.add(BAD, "Pompa en iyi verim noktasından çok uzakta (Q/Qₙ = {}): titreşim, ısınma, kavitasyon",
              "Pump far from best efficiency point (Q/Qₙ = {}): vibration, heating, cavitation", q)
    elif q < 0.8 or q > 1.1:
        n.add(WARN, "Q/Qₙ = {}: önerilen çalışma aralığı 0,8–1,1", "Q/Qₙ = {}: preferred range 0.8–1.1", q)
    else:
        n.add(OK, "Q/Qₙ = {}: en iyi verim noktasına yakın", "Q/Qₙ = {}: near best efficiency point", q)
    return n


def _pump_nq(v, r):
    n = Notes()
    m = r["margin"]
    if m < 0.5:
        n.add(BAD, "NPSH payı {} m < 0,5 m: kavitasyon. Emme yüksekliğini azaltın ya da emme hattını büyütün",
              "NPSH margin {} m < 0.5 m: cavitation. Lower the suction lift or enlarge the suction line", m)
    elif m < 1:
        n.add(WARN, "NPSH payı {} m: sınırda (önerilen ≥ 1 m)", "NPSH margin {} m: marginal (recommended ≥ 1 m)", m)
    else:
        n.add(OK, "NPSH payı {} m ≥ 1 m", "NPSH margin {} m ≥ 1 m", m)
    return n


def _pelton(v, r):
    n = Notes()
    if not 0.43 <= v["ku"] <= 0.48:
        n.add(WARN, "Hız oranı {}: en iyi verim 0,43–0,48 arasında", "Speed ratio {}: best efficiency at 0.43–0.48", v["ku"])
    n.ge(("Çap oranı D/d", "Diameter ratio D/d"), r["Ddj"], 8, warn=10)
    if r["nqt"] > 8:
        n.add(WARN, "Jet başına özgül hız {} > 8: Pelton yerine Francis düşünün", "Specific speed per jet {} > 8: consider a Francis turbine", r["nqt"])
    return n


# ------------------------------------------------------------------ dişliler
ZMIN = 17           # 20°'de teorik alt kesilme sınırı 2/sin²α ≈ 17; pratikte 14


def _undercut(n, z, alpha=20.0, label=("Pinyon", "Pinion")):
    zt = 2 / math.sin(math.radians(alpha)) ** 2
    zp = round(5 / 6 * zt)             # pratik sınır (20°'de 14): biraz alt kesilmeye izin verilir
    if z < zp:
        n.add(BAD, f"{label[0]}: z = {{}} < {{}}: alt kesilme. Profil kaydırma (x > 0) ya da daha çok diş gerekir",
              f"{label[1]}: z = {{}} < {{}}: undercut. Use profile shift (x > 0) or more teeth", z, zp)
    elif z < zt:
        n.add(WARN, f"{label[0]}: z = {{}}: hafif alt kesilme (teorik sınır {{}})", f"{label[1]}: z = {{}}: slight undercut (theoretical limit {{}})",
              z, round(zt, 1))
    else:
        n.add(OK, f"{label[0]}: z = {{}} ≥ {{}}, alt kesilme yok", f"{label[1]}: z = {{}} ≥ {{}}, no undercut", z, round(zt, 1))


def _gear_strength(n, r):
    for k, e, nm in (("sF1", "se1", ("Pinyon diş dibi σ", "Pinion root σ")), ("sF2", "se2", ("Çark diş dibi σ", "Gear root σ"))):
        n.le(nm, r[k], r[e], "MPa", warn=0.95, hint=(": modülü ya da genişliği büyütün", ": increase module or face width"))
    n.le(("Yüzey basıncı p", "Surface pressure p"), r["pmax"], r["pem"], "MPa", warn=0.95,
         hint=(": genişliği, çapı ya da sertliği artırın", ": increase width, diameter or hardness"))


def _contact(n, eps, lim=1.2):
    if eps < 1.1:
        n.add(BAD, "Kavrama oranı ε = {} < 1,1: kavrama kesintili", "Contact ratio ε = {} < 1.1: interrupted mesh", eps)
    elif eps < lim:
        n.add(WARN, "Kavrama oranı ε = {} (önerilen ≥ {})", "Contact ratio ε = {} (recommended ≥ {})", eps, lim)
    else:
        n.add(OK, "Kavrama oranı ε = {} ≥ {}", "Contact ratio ε = {} ≥ {}", eps, lim)


def _width(n, b, m):
    psi = b / m
    if psi < 6 or psi > 30:
        n.add(WARN, "Genişlik oranı b/m = {}: önerilen 8–25 (az ise mukavemet, çok ise yük dağılımı)",
              "Width ratio b/m = {}: recommended 8–25", psi)


def _spur(v, r):
    n = Notes()
    _gear_strength(n, r)
    _undercut(n, v["z1"], v["alpha"])
    _contact(n, r["eps"])
    _width(n, v["b"], v["m"])
    if r["i"] > 7:
        n.add(WARN, "Tek kademede i = {} > 7: iki kademe düşünün", "Single stage ratio i = {} > 7: consider two stages", r["i"])
    return n


def _helical(v, r):
    n = Notes()
    _gear_strength(n, r)
    _undercut(n, r["zv1"], v["alpha"], ("Pinyon (eşdeğer)", "Pinion (virtual)"))
    _contact(n, r["eps"] + r["epsb"], 2.0)
    if r["epsb"] < 1:
        n.add(WARN, "Helis kavrama oranı ε_β = {} < 1: helisin sessizlik üstünlüğü azalır", "Overlap ratio ε_β = {} < 1: less quiet", r["epsb"])
    if v["beta"] > 30 and round(v["hand"]) != 2:
        n.add(WARN, "β = {}° > 30°: eksenel kuvvet büyük; ok dişli düşünün", "β = {}° > 30°: large axial force; consider herringbone", v["beta"])
    _width(n, v["b"], v["mn"])
    return n


def _bevel(v, r):
    n = Notes()
    _gear_strength(n, r)
    _undercut(n, r["zv1"], v["alpha"], ("Pinyon (eşdeğer)", "Pinion (virtual)"))
    n.le(("Genişlik oranı b/Rₑ", "Face width ratio b/Rₑ"), r["bre"], 1 / 3, warn=0.95)
    if r["i"] > 6:
        n.add(WARN, "Konik çiftte i = {} > 6", "Bevel ratio i = {} > 6", r["i"])
    return n


def _planet(v, r):
    n = Notes()
    for k, nm in (("asm", ("Montaj şartı", "Assembly condition")), ("nbr", ("Komşuluk şartı", "Neighbour condition"))):
        txt = r[k]
        if _bad_text(txt):
            n.add(BAD, f"{nm[0]}: {txt[0].replace('uygun değil ✗ ', '')}", f"{nm[1]}: {txt[1].replace('not possible ✗ ', '')}")
        else:
            n.add(OK, f"{nm[0]} sağlanıyor", f"{nm[1]} satisfied")
    _undercut(n, min(v["zs"], v["zp"]), 20, ("En küçük dişli", "Smallest gear"))
    return n


def _reducer(v, r):
    n = Notes()
    _undercut(n, v["z1"], v["alpha"], ("Konik pinyon", "Bevel pinion"))
    beta = math.radians(v["beta"])
    _undercut(n, v["z3"] / math.cos(beta) ** 3, v["alpha"], ("Helisel pinyon (eşdeğer)", "Helical pinion (virtual)"))
    if r["i1"] > 5:
        n.add(WARN, "1. (konik) kademe i₁ = {} > 5: konik çark çok büyür", "Bevel stage i₁ = {} > 5: crown wheel gets large", r["i1"])
    if r["i2"] > 6:
        n.add(WARN, "2. kademe i₂ = {} > 6", "Second stage i₂ = {} > 6", r["i2"])
    if r["i1"] > r["i2"] * 1.6:
        n.add(WARN, "Oran dağılımı: konik kademe genelde küçük tutulur (i₁ ≤ i₂)", "Ratio split: keep the bevel stage smaller (i₁ ≤ i₂)")
    return n


def _gearbox(v, r):
    n = Notes()
    pairs = [("za", "zb", ("sabit", "constant")), ("z1a", "z1b", ("1.", "1st")), ("z2a", "z2b", ("2.", "2nd")),
             ("z3a", "z3b", ("3.", "3rd")), ("z5a", "z5b", ("5.", "5th"))]
    sums = {p[2]: v[p[0]] + v[p[1]] for p in pairs}
    ref = sums[("sabit", "constant")]
    off = [k for k, s in sums.items() if abs(s - ref) > 0.5]
    if off:
        names_tr = ", ".join(k[0] for k in off)
        names_en = ", ".join(k[1] for k in off)
        n.add(BAD, f"Eksenler arası tutmuyor: {names_tr} çiftlerinde z_a + z_b ≠ {{}} (düz dişlide hepsi eşit olmalı)",
              f"Centre distance mismatch: z_a + z_b ≠ {{}} for {names_en} pairs (must be equal for spur gears)", ref)
    else:
        n.add(OK, "Tüm çiftlerde z_a + z_b = {}: eksenler arası ortak", "All pairs z_a + z_b = {}: common centre distance", ref)
    ratios = [r["i1"], r["i2"], r["i3"], r["i4"], r["i5"]]
    if any(ratios[k] <= ratios[k + 1] for k in range(4)):
        n.add(BAD, "Vites oranları sıralı değil (i₁ > i₂ > … olmalı)", "Gear ratios not descending (i₁ > i₂ > …)")
    else:
        steps = [ratios[k] / ratios[k + 1] for k in range(4)]
        if max(steps) > 2:
            n.add(WARN, "Vitesler arası basamak {} > 2: vites atlarken devir çok düşer", "Ratio step {} > 2: large rpm drop on shifting", max(steps))
        else:
            n.add(OK, "Vites basamakları {}–{}", "Ratio steps {}–{}", min(steps), max(steps))
    for a, b, nm in pairs:
        if min(v[a], v[b]) < 14:
            n.add(WARN, f"{nm[0]} çiftte z = {{}} < 14: alt kesilme, profil kaydırma gerekir",
                  f"{nm[1]} pair z = {{}} < 14: undercut, profile shift needed", min(v[a], v[b]))
    return n


# ------------------------------------------------------------------ cıvatalar
def _bolt_flange(v, r):
    n = Notes()
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["S"], 1.1, warn=1.3)
    n.ge(("Yorulma güvenliği", "Fatigue safety"), r["SD"], 1.2, warn=1.5)
    d = v["d"]
    if r["t"] > 6 * d:
        n.add(WARN, "Cıvata aralığı {} mm > 6d = {} mm: sızdırmazlık zayıf", "Bolt pitch {} mm > 6d = {} mm: poor sealing", r["t"], 6 * d)
    elif r["t"] < 3 * d:
        n.add(BAD, "Cıvata aralığı {} mm < 3d = {} mm: anahtar sığmaz", "Bolt pitch {} mm < 3d = {} mm: no wrench clearance", r["t"], 3 * d)
    return n


def _bolt_count(v, r):
    n = Notes()
    if r["n"] > r["nmax"]:
        n.add(BAD, "{} cıvata gerekiyor ama dairede en çok {} sığar: daha büyük cıvata ya da daire", "{} bolts needed but only {} fit", r["n"], r["nmax"])
    n.le(("Kullanma oranı", "Utilisation"), r["u"], 100, "%")
    return n


def _bolt_shear(v, r):
    n = Notes()
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["S"], 1.1, warn=1.25)
    return n


def _bolt_torque(v, r):
    n = Notes()
    n.le(("Akma sınırından kullanılan", "Yield utilisation"), r["nu"], 100, "%", warn=0.9)
    if r["phi"] >= r["rho"]:
        n.add(BAD, "Kendiliğinden çözülebilir (φ ≥ ρ')", "Not self-locking (φ ≥ ρ')")
    else:
        n.add(OK, "Kendiliğinden çözülmez (φ = {}° < ρ' = {}°)", "Self-locking (φ = {}° < ρ' = {}°)", r["phi"], r["rho"])
    return n


# ------------------------------------------------------------------ mil, rulman, kayış, zincir
def _shaft_fat(v, r):
    n = Notes()
    sg = r["SG"]
    if sg < 1:
        n.add(BAD, "Yorulma güvenliği {} < 1: mil kırılır. En az d = {} mm", "Fatigue safety {} < 1: shaft fails. Use d ≥ {} mm", sg, r["dmin"])
    elif sg < v["S"]:
        n.add(WARN, "Yorulma güvenliği {} < hedef {}: d = {} mm önerilir", "Fatigue safety {} < target {}: use d = {} mm", sg, v["S"], r["dmin"])
    else:
        n.add(OK, "Yorulma güvenliği {} ≥ hedef {}", "Fatigue safety {} ≥ target {}", sg, v["S"])
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["Sy_"], 1.5, warn=2)
    return n


def _shaft_crit(v, r):
    n = Notes()
    q = r["ratio"]
    if 0.7 <= q <= 1.3:
        n.add(BAD, "Rezonans bölgesi: n / n_kr = {} (0,7–1,3 arasından kaçının)", "Resonance zone: n / n_kr = {} (avoid 0.7–1.3)", q)
    else:
        n.add(OK, "n / n_kr = {}: rezonanstan uzak", "n / n_kr = {}: clear of resonance", q)
    return n


def _bearing(v, r):
    n = Notes()
    L, req = r["Lnah"], v["Lreq"]
    if L < req:
        n.add(BAD, "Ömür {} h < istenen {} h: C ≥ {} kN gerekir", "Life {} h < required {} h: need C ≥ {} kN", L, req, r["Creq"])
    else:
        n.add(OK, "Ömür {} h ≥ istenen {} h", "Life {} h ≥ required {} h", L, req)
    n.ge(("Statik güvenlik s₀", "Static safety s₀"), r["s0"], 1, warn=2)
    return n


def _belt(v, r):
    n = Notes()
    b = r["beta1"]
    if b < 120:
        n.add(BAD, "Sarılma açısı {}° < 120°: kayış kayar. Eksen aralığını büyütün", "Wrap angle {}° < 120°: belt slips. Increase centre distance", b)
    elif b < 150:
        n.add(WARN, "Sarılma açısı {}° (önerilen ≥ 150°)", "Wrap angle {}° (recommended ≥ 150°)", b)
    else:
        n.add(OK, "Sarılma açısı {}° ≥ 150°", "Wrap angle {}° ≥ 150°", b)
    V = round(v["type"]) == 2
    n.le(("Kayış hızı", "Belt speed"), r["v"], 30 if V else 50, "m/s", warn=0.85)
    n.le(("Eğilme sıklığı", "Bending frequency"), r["fb"], 60 if V else 30, "1/s", warn=0.85)
    return n


def _chain(v, r):
    n = Notes()
    n.ge(("Kopmaya karşı güvenlik", "Safety against breaking"), r["S"], 7, warn=9)
    n.le(("Zincir hızı", "Chain speed"), r["v"], 15, "m/s", warn=0.8)
    if v["z1"] < 17:
        n.add(WARN, "Küçük dişli z = {} < 17: poligon etkisi ({} %) ve aşınma artar", "Small sprocket z = {} < 17: polygon effect ({} %) and wear", v["z1"], r["dv"])
    return n


# ------------------------------------------------------------------ makine elemanları
def _spring(v, r):
    n = Notes()
    n.le(("Gerilme kullanımı", "Stress utilisation"), r["util"], 100, "%", warn=0.9)
    if r["L2"] < r["Ln"]:
        n.add(BAD, "Çalışma boyu {} mm < en küçük boy {} mm: sarımlar birbirine değer", "Working length {} mm < minimum {} mm: coils clash", r["L2"], r["Ln"])
    if _bad_text(r["buck"]) or "burkulur" in str(r["buck"][0]):
        n.add(BAD, "Yay burkulur: kılavuz (mil ya da kovan) gerekir", "Spring buckles: guide (rod or sleeve) needed")
    w = r["w"]
    if not 4 <= w <= 16:
        n.add(WARN, "Sarım oranı w = {}: üretilebilir aralık 4–16", "Spring index w = {}: manufacturable range 4–16", w)
    if v["f"] > 0:
        n.ge(("Yorulma emniyeti", "Fatigue safety"), r["SD"], 1.1, warn=1.3)
        n.ge(("Doğal / çalışma frekansı", "Natural / working frequency"), r["fr"], 10, warn=13)
    return n


def _key(v, r):
    n = Notes()
    s = r["S"]
    if s < 1:
        n.add(BAD, "Yüzey basıncı fazla (emniyet {}): boy en az {} mm olmalı", "Surface pressure too high (safety {}): length ≥ {} mm", s, r["lreq"])
    else:
        n.ge(("Basınç emniyeti", "Pressure safety"), s, 1, warn=1.1)
    return n


def _press(v, r):
    n = Notes()
    n.ge(("Kayma emniyeti", "Slip safety"), r["S"], 1, warn=1.2, hint=(": daha sıkı geçme ya da daha uzun göbek", ": tighter fit or longer hub"))
    n.ge(("Göbek akma emniyeti", "Hub yield safety"), r["SA"], 1, warn=1.2, hint=(": daha gevşek geçme ya da kalın göbek", ": looser fit or thicker hub"))
    n.ge(("Mil akma emniyeti", "Shaft yield safety"), r["SI"], 1, warn=1.2)
    return n


def _journal(v, r):
    n = Notes()
    h, lim = r["hmin"], r["hlim"]
    if h < lim:
        n.add(BAD, "Yağ filmi {} µm < sınır {} µm: metal metale temas", "Oil film {} µm < limit {} µm: metal contact", h, lim)
    else:
        n.add(OK, "Yağ filmi {} µm ≥ sınır {} µm", "Oil film {} µm ≥ limit {} µm", h, lim)
    n.ge(("Devir / geçiş devri", "Speed / transition speed"), r["Sn"], 2, warn=3)
    n.le(("Yağ çıkış sıcaklığı", "Oil outlet temperature"), r["Tout"], 100, "°C", warn=0.9)
    n.ge(("Basınç emniyeti", "Pressure safety"), r["Sp"], 1, warn=1.2)
    return n


def _fly(v, r):
    n = Notes()
    n.ge(("Çevresel hız emniyeti", "Rim speed safety"), r["Sv"], 1, warn=1.2)
    return n


# ------------------------------------------------------------------ mekanizmalar
def _fourbar(v, r):
    n = Notes()
    m = r["mumin"]
    if m != m:
        return n
    if m < 30:
        n.add(BAD, "En küçük iletim açısı {}° < 30°: mekanizma kilitlenmeye yakın", "Minimum transmission angle {}° < 30°: near lock-up", m)
    elif m < 40:
        n.add(WARN, "En küçük iletim açısı {}° (önerilen ≥ 40°)", "Minimum transmission angle {}° (recommended ≥ 40°)", m)
    else:
        n.add(OK, "En küçük iletim açısı {}° ≥ 40°", "Minimum transmission angle {}° ≥ 40°", m)
    return n


def _crank(v, r):
    n = Notes()
    lam = r["lam"]
    if lam > 0.35:
        n.add(WARN, "Biyel oranı λ = {} > 0,35: yan kuvvet ve ikinci derece titreşim büyür", "Rod ratio λ = {} > 0.35: high side force", lam)
    else:
        n.add(OK, "Biyel oranı λ = {} (tipik 0,25–0,35)", "Rod ratio λ = {} (typical 0.25–0.35)", lam)
    n.le(("Ortalama piston hızı", "Mean piston speed"), r["vm"], 20, "m/s", warn=0.8)
    return n


# ------------------------------------------------------------------ mukavemet, akışkanlar (yeni hesaplar strength.py / fluids.py)
def _yield(n, sigma, Re, lim=1.5, name=("Akmaya karşı güvenlik", "Safety against yield")):
    if sigma <= 0 or Re <= 0:
        return
    n.ge(name, Re / sigma, 1, warn=lim)


def _defl(n, delta, L_mm, ratio=300):
    if delta <= 0:
        return
    q = L_mm / delta
    if q < ratio:
        n.add(WARN, "Sehim L/{} (kullanılabilirlik sınırı L/{})", "Deflection L/{} (serviceability limit L/{})", round(q), ratio)
    else:
        n.add(OK, "Sehim L/{} ≤ L/{}", "Deflection L/{} ≤ L/{}", round(q), ratio)


def _beam(v, r):
    n = Notes()
    _yield(n, r["sigma"], v.get("Re", 0))
    if r.get("tau", 0) > 0:
        n.le(("Kayma gerilmesi τ", "Shear stress τ"), r["tau"], 0.577 * v["Re"] / 1.5, "MPa", warn=0.9)
    cant = round(v.get("support", 1)) == 2                 # konsolda sınır L/150 (L/300 iki mesnetli boy için)
    _defl(n, r["delta"], v["L"] * 1000, 150 if cant else 300)
    return n


def _column(v, r):
    n = Notes()
    n.ge(("Burkulma emniyeti", "Buckling safety"), r["Sk"], 1, warn=v.get("Sreq", 3))
    _yield(n, r["sigma"], v["Re"])
    return n


def _torsion(v, r):
    n = Notes()
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["S"], 1, warn=1.5)
    if r["phi_m"] > 0.25:
        n.add(WARN, "Burulma açısı {}°/m > 0,25°/m: iletim millerinde rijitlik sınırı", "Twist {}°/m > 0.25°/m: stiffness limit for line shafts", r["phi_m"])
    return n


def _combined(v, r):
    n = Notes()
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["S"], 1, warn=1.5)
    return n


def _vessel(v, r):
    n = Notes()
    n.ge(("Akmaya karşı güvenlik", "Safety against yield"), r["S"], 1, warn=1.5)
    if r["ratio"] < 10:
        n.add(WARN, "D/t = {} < 10: kalın cidar, ince cidar formülü yerine Lamé sonucuna bakın", "D/t = {} < 10: thick wall, use the Lamé result", r["ratio"])
    return n


def _losses(v, r):
    n = Notes()
    if v["rho"] > 500:
        vel = r["v"]
        if vel > 3:
            n.add(WARN, "Hız {} m/s > 3 m/s: kayıplar ve gürültü büyük, çapı büyütün", "Velocity {} m/s > 3 m/s: enlarge the pipe", vel)
        elif vel < 0.5:
            n.add(WARN, "Hız {} m/s < 0,5 m/s: boru gereğinden büyük", "Velocity {} m/s < 0.5 m/s: pipe oversized", vel)
        else:
            n.add(OK, "Hız {} m/s (önerilen 0,5–3 m/s)", "Velocity {} m/s (recommended 0.5–3 m/s)", vel)
    if 2300 <= r["re"] < 4000:
        n.add(WARN, "Geçiş bölgesi (Re = {}): sürtünme katsayısı belirsiz", "Transitional flow (Re = {}): friction factor uncertain", r["re"])
    if r["H"] <= 0:
        n.add(WARN, "Basma yüksekliği ≤ 0: akış pompasız sağlanır", "Head ≤ 0: flows without a pump")
    return n


def _orifice(v, r):
    n = Notes()
    b = r["beta"]
    if not 0.2 <= b <= 0.75:
        n.add(WARN, "Çap oranı β = {}: ISO 5167 geçerlilik aralığı 0,2–0,75", "Diameter ratio β = {}: ISO 5167 range 0.2–0.75", b)
    else:
        n.add(OK, "Çap oranı β = {} (ISO 5167: 0,2–0,75)", "Diameter ratio β = {} (ISO 5167: 0.2–0.75)", b)
    return n


def _beam_cant(v, r):
    return _beam(v, r)


CHECKS = {
    "rankine": _rankine, "otto_diesel": _otto, "brayton": _brayton,
    "pipe_loss": _pipe, "pump_euler": _pump_euler, "pump_point": _pump_point, "pump_nq": _pump_nq, "pelton": _pelton,
    "spur_pair": _spur, "helical_pair": _helical, "bevel_pair": _bevel, "planetary": _planet, "reducer": _reducer,
    "gearbox": _gearbox,
    "bolt_flange": _bolt_flange, "bolt_count": _bolt_count, "bolt_shear": _bolt_shear, "bolt_torque": _bolt_torque,
    "shaft_fatigue": _shaft_fat, "shaft_critical": _shaft_crit, "bearing_life": _bearing, "belt": _belt, "chain": _chain,
    "spring": _spring, "shaft_key": _key, "press_fit": _press, "journal_bearing": _journal, "flywheel": _fly,
    "fourbar": _fourbar, "crank_slider": _crank,
    "beam": _beam, "column": _column, "torsion": _torsion, "combined": _combined,
    "vessel": _vessel, "pipe_system": _losses, "orifice": _orifice,
}


def run(c, v, r):
    """Denetim listesi; denetimi olmayan ya da hesaplanamayan hesapta boş liste."""
    fn = CHECKS.get(c.id)
    if fn is None or not r:
        return []
    try:
        return list(fn(v, r))
    except (KeyError, ValueError, ZeroDivisionError, TypeError, OverflowError):
        return []
