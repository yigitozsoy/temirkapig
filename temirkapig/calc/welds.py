"""Kaynaklı bağlantılar (module="welds"): köşe kaynağı (EN 1993-1-8 yön yöntemi ve basitleştirilmiş yöntem),
alın kaynağı (statik + EN 1993-1-9 / IIW FAT sınıfıyla yorulma ömrü), eksantrik yüklü kaynak grubu (elastik
yöntem, polar atalet momenti).

Dikiş kök kesiti (a) bağlantı düzlemine yatırılır: A_w = Σa·l, W_w ve I_p bu kesitten. Dikişe dik normal gerilme
n_w, 45°'lik kök düzleminde σ⊥ = τ⊥ = n_w/√2 olarak ayrılır (eşit kenarlı köşe dikişi, 90° birleşim)."""
import math

from .base import Calc, CalcError, Case, In, Out
from .checks import BAD, OK, WARN, Notes

# EN 1993-1-1 Tablo 3.1 (t ≤ 40 mm) ve EN 1993-1-8 Tablo 4.1: ad, f_y, f_u (MPa), β_w
STEELS = [("S235", 235, 360, 0.80), ("S275", 275, 430, 0.85), ("S355", 355, 510, 0.90),
          ("S420", 420, 520, 1.00), ("S460", 460, 540, 1.00)]
STEEL_CH = tuple((i + 1, f"{n} · f_u = {fu} MPa, β_w = {bw:.2f}".replace(".", ","))
                 for i, (n, fy, fu, bw) in enumerate(STEELS))


def steel(x):
    return STEELS[min(len(STEELS) - 1, max(0, int(round(x)) - 1))]


def _req(cond, tr, en):
    if not cond:
        raise CalcError(tr, en)


# ================================================================ köşe kaynağı
ARR = ((1, ("çift köşe dikişi (T birleşimi)", "double fillet (T-joint)")),
       (2, ("tek köşe dikişi", "single fillet")),
       (3, ("çevresel (boru ucu)", "all-round (tube end)")))


def fillet_props(arr, a, L, D):
    """(A_w, W_w, W_t, l_toplam): kök kesiti bağlantı düzlemine yatırılmış. Boru: D…D+2a halkası (Roloff/Matek)."""
    if arr == 3:
        Da = D + 2 * a
        A = math.pi / 4 * (Da ** 2 - D ** 2)
        I = math.pi / 64 * (Da ** 4 - D ** 4)
        W = 2 * I / Da
        return A, W, 2 * W, math.pi * D
    n = 2 if arr == 1 else 1
    return n * a * L, n * a * L ** 2 / 6, 0.0, n * L


def _fillet(v):
    name, fy, fu, bw = steel(v["mat"])
    arr = int(round(v["arr"]))
    a, L, D, t1, t2, g = v["a"], v["L"], v["D"], v["t1"], v["t2"], v["gM2"]
    _req(a > 0 and g > 0, "Dikiş kalınlığı ve γ_M2 sıfırdan büyük olmalı", "Throat and γ_M2 must be positive")
    _req(arr == 3 or L > 0, "Dikiş boyu sıfırdan büyük olmalı", "Weld length must be positive")
    _req(arr != 3 or D > 0, "Boru çapı sıfırdan büyük olmalı", "Tube diameter must be positive")
    A, W, Wt, ltot = fillet_props(arr, a, L, D)
    N, V, Mb = v["N"] * 1e3, v["V"] * 1e3, v["M"] * 1e6
    T = v["T"] * 1e6 if arr == 3 else 0.0
    nN, nM = N / A, Mb / W
    nw = abs(nN) + abs(nM)                                  # en zorlanan uçta aynı işaretli toplanır
    sp = tp = nw / math.sqrt(2)
    tl = abs(V) / A + (abs(T) / Wt if Wt else 0.0)
    seq = math.sqrt(sp ** 2 + 3 * (tp ** 2 + tl ** 2))
    fe = fu / (bw * g)
    sl = 0.9 * fu / g
    fvw = fu / (math.sqrt(3) * bw * g)
    Fw = a * math.hypot(nw, tl)
    tmax, tmin = max(t1, t2), min(t1, t2)
    return {"Aw": A, "Ww": W, "nw": nw, "sp": sp, "tp": tp, "tl": tl, "seq": seq, "fe": fe, "sl": sl,
            "util": 100 * max(seq / fe, sp / sl),
            "Fw": Fw, "FwRd": fvw * a, "FtRd": fvw * a * math.sqrt(1.5), "usimp": 100 * Fw / (fvw * a),
            "amin": max(3.0, math.sqrt(tmax) - 0.5), "amax": 0.7 * tmin, "lmin": max(30.0, 6 * a), "ltot": ltot}


FILLET = Calc(
    id="fillet_weld", module="welds",
    name=("Köşe kaynağı", "Fillet weld"),
    desc=("EN 1993-1-8 §4.5.3: dikiş kök kesitinde σ⊥, τ⊥, τ∥ ve eşdeğer gerilme (yön yöntemi), birim boya düşen "
          "kuvvetle basitleştirilmiş yöntem; eksenel kuvvet, kesme, eğilme ve (boruda) burulma birlikte. a_min / a_max "
          "ve en küçük etkin boy kuralları. Etkin boy: krater payı düşülmüş (ya da tam kesitli uçlu) dikiş boyu.",
          "EN 1993-1-8 §4.5.3: σ⊥, τ⊥, τ∥ and equivalent stress on the throat (directional method), and the simplified "
          "method with force per unit length; axial force, shear, bending and (tube) torsion combined. a_min / a_max and "
          "minimum effective length rules. Effective length: weld length without end craters."),
    inputs=[
        In("mat", "", ("çelik", "steel grade"), "", 1, 1, 5, 0, 1, STEEL_CH),
        In("arr", "", ("dikiş düzeni", "weld arrangement"), "", 1, 1, 3, 0, 1, ARR),
        In("a", "a", ("dikiş kalınlığı (kök)", "throat thickness"), "mm", 5, 1, 50, 1, 0.5),
        In("L", "l", ("etkin dikiş boyu (bir dikiş)", "effective length (one weld)"), "mm", 200, 1, 1e5, 0, 10,
           show=lambda v: round(v["arr"]) != 3),
        In("D", "D", ("boru dış çapı", "tube outer diameter"), "mm", 114.3, 5, 3000, 1, 1,
           show=lambda v: round(v["arr"]) == 3),
        In("t1", "t₁", ("bağlanan parça kalınlığı", "attached part thickness"), "mm", 12, 1, 200, 1, 1),
        In("t2", "t₂", ("taban parçası kalınlığı", "base part thickness"), "mm", 20, 1, 200, 1, 1),
        In("N", "N", ("eksenel kuvvet (dikişe dik)", "axial force (normal to joint)"), "kN", 100, -1e5, 1e5, 2, 5),
        In("V", "V", ("kesme kuvveti (dikiş boyunca)", "shear force (along weld)"), "kN", 60, -1e5, 1e5, 2, 5),
        In("M", "M", ("eğilme momenti", "bending moment"), "kN·m", 6, -1e5, 1e5, 2, 0.5),
        In("T", "T", ("burulma momenti", "torque"), "kN·m", 2, -1e5, 1e5, 2, 0.5, show=lambda v: round(v["arr"]) == 3),
        In("gM2", "γ_M2", ("kısmi güvenlik katsayısı", "partial safety factor"), "", 1.25, 1, 3, 2, 0.05),
    ],
    outputs=[
        Out("Aw", "A_w", ("dikiş kesit alanı", "weld throat area"), "mm²", "Σa·l (boru: π/4·((D + 2a)² − D²))"),
        Out("Ww", "W_w", ("dikiş kesit modülü", "weld section modulus"), "mm³", "Σa·l² / 6 (boru: 2·I_w / (D + 2a))"),
        Out("nw", "n_w", ("dikişe dik gerilme", "stress normal to joint"), "MPa", "|N| / A_w + |M| / W_w"),
        Out("sp", "σ⊥", ("kökte dik normal gerilme", "normal stress ⊥ throat"), "MPa", "n_w / √2"),
        Out("tp", "τ⊥", ("kökte dik kayma gerilmesi", "shear stress ⊥ weld axis"), "MPa", "n_w / √2"),
        Out("tl", "τ∥", ("dikiş boyunca kayma gerilmesi", "shear stress ∥ weld axis"), "MPa", "|V| / A_w + |T| / W_t"),
        Out("seq", "σ_eş", ("eşdeğer gerilme", "equivalent stress"), "MPa", "√(σ⊥² + 3·(τ⊥² + τ∥²))"),
        Out("fe", "f_u/β_wγ_M2", ("eşdeğer gerilme sınırı", "equivalent stress limit"), "MPa", "f_u / (β_w·γ_M2)"),
        Out("sl", "0,9f_u/γ_M2", ("dik gerilme sınırı", "normal stress limit"), "MPa", "0,9·f_u / γ_M2"),
        Out("util", "η", ("kullanım oranı (yön yöntemi)", "utilisation (directional)"), "%",
            "max(σ_eş / sınır₁, σ⊥ / sınır₂)"),
        Out("Fw", "F_w,Ed", ("birim boya düşen kuvvet", "force per unit length"), "N/mm", "a·√(n_w² + τ∥²)"),
        Out("FwRd", "F_w,Rd", ("birim boy dayanımı (boyuna)", "resistance per length (longitudinal)"), "N/mm",
            "a·f_u / (√3·β_w·γ_M2)"),
        Out("FtRd", "F_w,Rd⊥", ("birim boy dayanımı (enine)", "resistance per length (transverse)"), "N/mm",
            "1,225·F_w,Rd"),
        Out("usimp", "η_bas", ("kullanım oranı (basitleştirilmiş)", "utilisation (simplified)"), "%", "F_w,Ed / F_w,Rd"),
        Out("amin", "a_min", ("en küçük dikiş kalınlığı", "minimum throat"), "mm", "max(3; √t_maks − 0,5)"),
        Out("amax", "a_maks", ("en büyük dikiş kalınlığı", "maximum throat"), "mm", "0,7·t_min"),
        Out("lmin", "l_min", ("en küçük etkin boy", "minimum effective length"), "mm", "max(30; 6·a)"),
        Out("ltot", "Σl", ("toplam dikiş boyu", "total weld length"), "mm", "n·l (boru: π·D)"),
    ],
    fn=_fillet,
    refs=("EN 1993-1-8:2005, §4.5 köşe kaynakları, Tablo 4.1 (β_w)", "EN 1993-1-1:2005, Tablo 3.1 (f_y, f_u)",
          "Roloff/Matek Maschinenelemente, Bölüm 6 (kaynaklı bağlantılar)",
          "SCI P363 (Blue Book): köşe kaynağı dayanım tabloları"),
)


# ================================================================ alın kaynağı
PEN = ((1, ("tam nüfuziyet (V / X ağız)", "full penetration (V / X groove)")),
       (2, ("kısmi nüfuziyet, tek taraflı", "partial penetration, single-sided")),
       (3, ("kısmi nüfuziyet, çift taraflı", "partial penetration, double-sided")))
QUAL = ((1, ("B · %100 muayene (v = 1,0)", "B · 100 % tested (v = 1.0)")),
        (2, ("C · normal, örnekleme muayene (v = 0,8)", "C · normal, sampled (v = 0.8)")),
        (3, ("D · muayenesiz (v = 0,5)", "D · untested (v = 0.5)")))
QUAL_V = {1: 1.0, 2: 0.8, 3: 0.5}
# EN 1993-1-9 Tablo 8.3 / IIW: enine alın kaynağı ayrıntı sınıfları (temsili seçki)
FAT = ((112, ("FAT 112 · taşlanmış, %100 muayene", "FAT 112 · ground flush, 100 % NDT")),
       (90, ("FAT 90 · atölye, düz pozisyon, muayeneli", "FAT 90 · shop, flat position, NDT")),
       (80, ("FAT 80 · taşlanmamış, genel", "FAT 80 · not ground, general")),
       (71, ("FAT 71 · tek taraftan, kök muayeneli", "FAT 71 · one side, root verified")),
       (36, ("FAT 36 · tek taraftan, altlıksız", "FAT 36 · one side, no backing")))


def fat_life(dsc, ds_d):
    """Sabit genlikte ömür (Δσ_C ayrıntı sınıfı, Δσ_d tasarım gerilme aralığı): m = 3, Δσ_D = 0,737·Δσ_C altı sonsuz."""
    dsD = 0.737 * dsc
    if ds_d <= dsD:
        return math.inf
    return 2e6 * (dsc / ds_d) ** 3


def fat_range(dsc, N):
    """N çevrimde dayanılabilen gerilme aralığı (sabit genlik)."""
    return dsc * (2e6 / N) ** (1 / 3) if N <= 5e6 else 0.737 * dsc


def _butt(v):
    name, fy, fu, bw = steel(v["mat"])
    pen = int(round(v["pen"]))
    t, s, L = v["t"], v["s"], v["L"]
    _req(t > 0 and L > 0, "Levha kalınlığı ve dikiş boyu sıfırdan büyük olmalı", "Plate thickness and length must be positive")
    if pen == 1:
        a = t
    else:
        _req(0 < s and (s < t if pen == 2 else 2 * s < t),
             "Nüfuziyet derinliği levha kalınlığından küçük olmalı (çift tarafta 2s < t)",
             "Penetration depth must be below plate thickness (2s < t if double-sided)")
        a = s if pen == 2 else 2 * s
    q = QUAL_V[min(3, max(1, int(round(v["q"]))))]
    _req(v["S"] > 0 and v["gMf"] > 0 and v["Nreq"] >= 1, "Güvenlik katsayıları ve çevrim sayısı pozitif olmalı",
         "Safety factors and cycle count must be positive")
    A, W = a * L, a * L ** 2 / 6
    sig = abs(v["F"]) * 1e3 / A + abs(v["M"]) * 1e6 / W
    tau = abs(v["V"]) * 1e3 / A
    seq = math.hypot(sig, math.sqrt(3) * tau)
    sall = q * fy / v["S"]
    ks = min(1.0, (25 / t) ** 0.2)
    dsc = ks * v["fat"]
    ds = abs(v["dF"]) * 1e3 / A
    dsd = v["gMf"] * ds
    life = fat_life(dsc, dsd)
    dsR = fat_range(dsc, v["Nreq"])
    return {"a": a, "Aw": A, "Ww": W, "sig": sig, "tau": tau, "seq": seq, "sall": sall, "util": 100 * seq / sall,
            "ks": ks, "ds": ds, "dsc": dsc, "dsD": 0.737 * dsc, "dsR": dsR / v["gMf"], "ufat": 100 * dsd / dsR,
            "N": life if life < math.inf else ("sonsuz (Δσ < Δσ_D)", "infinite (Δσ < Δσ_D)"), "Nn": life}


BUTT = Calc(
    id="butt_weld", module="welds",
    name=("Alın kaynağı", "Butt weld"),
    desc=("Statik: kök kesitinde normal ve kayma gerilmesi, von Mises eşdeğeri; emniyetli gerilme dikiş kalite "
          "katsayısıyla (v·R_e / S). Yorulma: dikişe dik yük aralığından Δσ, EN 1993-1-9 / IIW ayrıntı sınıfı (FAT, "
          "temsili seçki), kalınlık etkisi k_s = (25/t)^0,2, sabit genlikte m = 3 ömrü ve Δσ_D sınırı.",
          "Static: normal and shear stress on the throat, von Mises equivalent; allowable stress with a weld quality "
          "factor (v·R_e / S). Fatigue: stress range from the load range normal to the weld, EN 1993-1-9 / IIW detail "
          "category (FAT, representative selection), size effect k_s = (25/t)^0.2, constant-amplitude m = 3 life and Δσ_D."),
    inputs=[
        In("mat", "", ("çelik", "steel grade"), "", 1, 1, 5, 0, 1, STEEL_CH),
        In("pen", "", ("dikiş türü", "weld type"), "", 1, 1, 3, 0, 1, PEN),
        In("t", "t", ("levha kalınlığı", "plate thickness"), "mm", 12, 1, 200, 1, 1),
        In("s", "s", ("nüfuziyet derinliği (bir taraf)", "penetration depth (one side)"), "mm", 5, 0.5, 100, 1, 0.5,
           show=lambda v: round(v["pen"]) != 1),
        In("L", "l", ("dikiş boyu (levha genişliği)", "weld length (plate width)"), "mm", 200, 1, 1e5, 0, 10),
        In("q", "", ("dikiş kalitesi (ISO 5817)", "weld quality (ISO 5817)"), "", 2, 1, 3, 0, 1, QUAL),
        In("S", "S", ("statik güvenlik katsayısı", "static safety factor"), "", 1.5, 1, 5, 2, 0.1),
        In("F", "F", ("çekme kuvveti (dikişe dik)", "tensile force (normal to weld)"), "kN", 150, -1e5, 1e5, 2, 5),
        In("V", "V", ("kesme kuvveti (dikiş boyunca)", "shear force (along weld)"), "kN", 40, -1e5, 1e5, 2, 5),
        In("M", "M", ("eğilme momenti (levha düzleminde)", "in-plane bending moment"), "kN·m", 2, -1e5, 1e5, 2, 0.5),
        In("fat", "FAT", ("ayrıntı sınıfı", "detail category"), "MPa", 90, 36, 112, 0, 1, FAT),
        In("dF", "ΔF", ("yük aralığı (dikişe dik)", "load range (normal to weld)"), "kN", 150, 0, 1e5, 2, 5),
        In("Nreq", "N_ist", ("istenen çevrim sayısı", "required cycles"), "", 2e6, 1, 1e10, 0, 1e5),
        In("gMf", "γ_Mf", ("yorulma güvenlik katsayısı", "fatigue partial factor"), "", 1.15, 1, 2, 2, 0.05),
    ],
    outputs=[
        Out("a", "a", ("hesap dikiş kalınlığı", "design throat"), "mm", "tam: t, kısmi: s (çift: 2s)"),
        Out("Aw", "A_w", ("dikiş kesit alanı", "weld area"), "mm²", "a·l"),
        Out("Ww", "W_w", ("dikiş kesit modülü", "weld section modulus"), "mm³", "a·l² / 6"),
        Out("sig", "σ", ("normal gerilme", "normal stress"), "MPa", "|F| / A_w + |M| / W_w"),
        Out("tau", "τ", ("kayma gerilmesi", "shear stress"), "MPa", "|V| / A_w"),
        Out("seq", "σ_eş", ("eşdeğer gerilme", "equivalent stress"), "MPa", "√(σ² + 3·τ²)"),
        Out("sall", "σ_em", ("emniyetli gerilme", "allowable stress"), "MPa", "v·R_e / S"),
        Out("util", "η", ("statik kullanım oranı", "static utilisation"), "%", "σ_eş / σ_em"),
        Out("ks", "k_s", ("kalınlık katsayısı", "size factor"), "", "(25 / t)^0,2 ≤ 1"),
        Out("ds", "Δσ", ("gerilme aralığı", "stress range"), "MPa", "ΔF / A_w"),
        Out("dsc", "Δσ_C", ("ayrıntı sınıfı (azaltılmış)", "detail category (reduced)"), "MPa", "k_s·FAT"),
        Out("dsD", "Δσ_D", ("sabit genlik yorulma sınırı", "constant amplitude fatigue limit"), "MPa", "0,737·Δσ_C"),
        Out("dsR", "Δσ_R", ("N_ist'te izin verilen aralık", "permitted range at N_req"), "MPa",
            "Δσ_C·(2·10⁶ / N_ist)^(1/3) / γ_Mf"),
        Out("ufat", "η_f", ("yorulma kullanım oranı", "fatigue utilisation"), "%", "γ_Mf·Δσ / Δσ_R"),
        Out("N", "N", ("yorulma ömrü", "fatigue life"), "çevrim", "2·10⁶·(Δσ_C / γ_Mf·Δσ)³"),
    ],
    fn=_butt,
    refs=("EN 1993-1-8:2005, §4.7 alın kaynakları", "EN 1993-1-9:2005, Tablo 8.3 (enine alın kaynakları), §7",
          "IIW Recommendations for Fatigue Design of Welded Joints (Hobbacher, 2016)",
          "ISO 5817 kaynak kalite seviyeleri", "Akkurt, Makine Elemanları Cilt 1 (kaynak kalite katsayısı, temsili)"),
)


# ================================================================ eksantrik yüklü kaynak grubu
GROUP = ((1, ("iki yatay dikiş ═", "two horizontal welds ═")), (2, ("iki düşey dikiş ‖", "two vertical welds ‖")),
         (3, ("C (üç kenar) ⊐", "C-shape (three sides) ⊐")), (4, ("dikdörtgen çevre □", "rectangle all round □")))


def group_props(kind, b, h):
    """Birim kalınlıklı çizgi dikiş grubu, dikişler x = 0…b, y = −h/2…h/2 dikdörtgeninin kenarlarında:
    (Σl, x̄ sol kenardan, I_x, I_y (ağırlık merkezine göre, mm³), [köşe noktaları ağırlık merkezine göre])."""
    if kind == 1:                             # iki yatay dikiş (üst ve alt kenar)
        l, xb = 2 * b, b / 2
        Ix, Iy = 2 * b * (h / 2) ** 2, 2 * b ** 3 / 12
    elif kind == 2:                           # iki düşey dikiş (sol ve sağ kenar)
        l, xb = 2 * h, b / 2
        Ix, Iy = 2 * h ** 3 / 12, 2 * h * (b / 2) ** 2
    elif kind == 3:                           # C: düşey dikiş solda, iki yatay kol sağa (yüke doğru açık)
        l = 2 * b + h
        xb = b * b / l
        Ix = h ** 3 / 12 + 2 * b * (h / 2) ** 2
        Iy = h * xb ** 2 + 2 * (b ** 3 / 12 + b * (b / 2 - xb) ** 2)
    else:                                     # dikdörtgen çevre
        l, xb = 2 * (b + h), b / 2
        Ix = 2 * h ** 3 / 12 + 2 * b * (h / 2) ** 2
        Iy = 2 * b ** 3 / 12 + 2 * h * (b / 2) ** 2
    pts = [(-xb, h / 2), (b - xb, h / 2), (b - xb, -h / 2), (-xb, -h / 2)]
    return l, xb, Ix, Iy, pts


def _group(v):
    name, fy, fu, bw = steel(v["mat"])
    kind = int(round(v["kind"]))
    a, b, h, e, P, g = v["a"], v["b"], v["h"], v["e"], v["P"] * 1e3, v["gM2"]
    _req(a > 0 and b > 0 and h > 0 and g > 0, "Ölçüler ve γ_M2 sıfırdan büyük olmalı", "Dimensions and γ_M2 must be positive")
    l, xb, Ix, Iy, pts = group_props(kind, b, h)
    A = a * l
    Ip = a * (Ix + Iy)
    T = P * (e + b - xb)                              # yük kolu ağırlık merkezinden (e: grubun sağ kenarından)
    best = None
    for x, y in pts:
        tx = T * y / Ip                               # T saat yönünde (yük aşağı, sağda): τ_x = +T·y/I_p, τ_y = +T·x/I_p
        ty = -P / A + (-T * x / Ip)
        tr = math.hypot(tx, ty)
        if best is None or tr > best[0]:
            best = (tr, x, y, tx, ty)
    tr, x, y, tx, ty = best
    fvw = fu / (math.sqrt(3) * bw * g)
    return {"l": l, "xb": xb, "Aw": A, "Ip": Ip, "T": T / 1e6, "tv": P / A, "tt": T * math.hypot(x, y) / Ip,
            "tr": tr, "Fw": tr * a, "FwRd": fvw * a, "util": 100 * tr / fvw, "rx": x, "ry": y}


GROUPC = Calc(
    id="weld_group", module="welds",
    name=("Eksantrik yüklü kaynak grubu", "Eccentrically loaded weld group"),
    desc=("Kolona köşe dikişleriyle bağlı konsol levha, dikiş grubunun dışında düşey yük. Elastik yöntem: dikişler "
          "birim kalınlıklı çizgi kabul edilir, ağırlık merkezi ve polar atalet momenti I_p = a·(I_x + I_y). Doğrudan "
          "kesme P/A_w ile burulma T·r/I_p vektörel toplanır; en zorlanan köşe EN 1993-1-8 basitleştirilmiş yöntemle "
          "(f_vw,d = f_u / (√3·β_w·γ_M2)) denetlenir.",
          "Bracket plate fillet-welded to a column, vertical load outside the weld group. Elastic method: welds as unit "
          "lines, centroid and polar moment I_p = a·(I_x + I_y). Direct shear P/A_w and torsional shear T·r/I_p added as "
          "vectors; the most stressed corner checked with the EN 1993-1-8 simplified method."),
    inputs=[
        In("mat", "", ("çelik", "steel grade"), "", 1, 1, 5, 0, 1, STEEL_CH),
        In("kind", "", ("dikiş grubu", "weld group"), "", 3, 1, 4, 0, 1, GROUP),
        In("a", "a", ("dikiş kalınlığı", "throat thickness"), "mm", 6, 1, 50, 1, 0.5),
        In("b", "b", ("yatay dikiş boyu", "horizontal weld length"), "mm", 150, 5, 5000, 0, 5),
        In("h", "h", ("düşey dikiş boyu", "vertical weld length"), "mm", 250, 5, 5000, 0, 5),
        In("e", "e", ("yükün dikiş ucundan uzaklığı", "load offset from weld end"), "mm", 200, 0, 1e5, 0, 10),
        In("P", "P", ("düşey yük", "vertical load"), "kN", 80, 0, 1e5, 2, 5),
        In("gM2", "γ_M2", ("kısmi güvenlik katsayısı", "partial safety factor"), "", 1.25, 1, 3, 2, 0.05),
    ],
    outputs=[
        Out("l", "Σl", ("toplam dikiş boyu", "total weld length"), "mm", ""),
        Out("xb", "x̄", ("ağırlık merkezi (sol kenardan)", "centroid (from left edge)"), "mm", "Σl·x / Σl"),
        Out("Aw", "A_w", ("dikiş kesit alanı", "weld throat area"), "mm²", "a·Σl"),
        Out("Ip", "I_p", ("polar atalet momenti", "polar moment of inertia"), "mm⁴", "a·(I_x + I_y)"),
        Out("T", "T", ("burulma momenti", "torque about centroid"), "kN·m", "P·(e + b − x̄)"),
        Out("tv", "τ_P", ("doğrudan kesme", "direct shear"), "MPa", "P / A_w"),
        Out("tt", "τ_T", ("burulmadan kesme (köşe)", "torsional shear (corner)"), "MPa", "T·r_maks / I_p"),
        Out("tr", "τ_R", ("bileşke gerilme", "resultant stress"), "MPa", "|τ_P + τ_T| (vektörel)"),
        Out("Fw", "F_w,Ed", ("birim boya düşen kuvvet", "force per unit length"), "N/mm", "a·τ_R"),
        Out("FwRd", "F_w,Rd", ("birim boy dayanımı", "resistance per unit length"), "N/mm", "a·f_u / (√3·β_w·γ_M2)"),
        Out("util", "η", ("kullanım oranı", "utilisation"), "%", "F_w,Ed / F_w,Rd"),
    ],
    fn=_group,
    refs=("EN 1993-1-8:2005, §4.5.3.3 basitleştirilmiş yöntem", "Shigley's Mechanical Engineering Design, §9-4 (burulmalı kaynak grubu)",
          "Blodgett, Design of Welded Structures, §7.4"),
)

CALCS = [FILLET, BUTT, GROUPC]


# ================================================================ doğrulama örnekleri
CASES = [
    Case("fillet_weld", ("SCI P363: S275, 8 mm bacak, birim boy dayanımı", "SCI P363: S275, 8 mm leg, resistance per length"),
         {"mat": 2, "a": 5.6}, {"FwRd": 1310, "FtRd": 1600}, 0.01,
         "SCI P363 (Blue Book) köşe kaynağı tablosu, S275, s = 8 mm (a = 5,6 mm): boyuna 1,31 kN/mm, enine 1,60 kN/mm"),
    Case("fillet_weld", ("T birleşimi, çift dikiş, N + V + M", "T-joint, double fillet, N + V + M"),
         {}, {"Aw": 2000, "nw": 140, "seq": 204.70, "util": 56.86}, 0.002,
         "Elle hesap: A_w = 2·5·200, W_w = 2·5·200²/6, σ⊥ = 140/√2, σ_eş = √(4·98,99² + 3·30²), f_u/(β_w·γ_M2) = 360"),
    Case("fillet_weld", ("Boru ucu çevresel dikiş, S355", "Tube end all-round weld, S355"),
         {"mat": 3, "arr": 3, "a": 4, "D": 114.3, "N": 50, "V": 10, "M": 3, "T": 2},
         {"Aw": 1486.6, "Ww": 42577, "seq": 156.24}, 0.002,
         "Elle hesap (Roloff/Matek halka kesit): A = π/4·(122,3² − 114,3²), I = π/64·(122,3⁴ − 114,3⁴), W = 2I/122,3"),
    Case("butt_weld", ("Tam nüfuziyet, statik ve yorulma", "Full penetration, static and fatigue"),
         {}, {"seq": 92.139, "util": 73.515, "ds": 62.5, "N": 3.9267e6}, 0.002,
         "Elle hesap: σ = 150000/2400 + 2·10⁶/80000, τ = 40000/2400, σ_em = 0,8·235/1,5; N = 2·10⁶·(90/(1,15·62,5))³"),
    Case("butt_weld", ("Kalın levha, FAT 71, 10⁶ çevrim", "Thick plate, FAT 71, 10⁶ cycles"),
         {"t": 40, "L": 300, "fat": 71, "dF": 600, "Nreq": 1e6, "F": 600, "M": 0, "V": 0},
         {"ks": 0.91029, "dsc": 64.63, "dsR": 70.81}, 0.002,
         "EN 1993-1-9 §7.2.2 (k_s = (25/t)^0,2) ve m = 3 eğrisi, elle: Δσ_R = 64,63·2^(1/3)/1,15"),
    Case("weld_group", ("C dikiş grubu, eksantrik yük", "C weld group, eccentric load"),
         {}, {"xb": 40.909, "Ip": 43.915e6, "T": 24.727, "tr": 110.87}, 0.002,
         "Elle hesap (Shigley §9-4 yöntemi): x̄ = b²/(2b + h), I_x = h³/12 + 2b(h/2)², I_y = h·x̄² + 2(b³/12 + b(b/2 − x̄)²)"),
    Case("weld_group", ("Dikdörtgen çevre dikişi", "Rectangular all-round weld"),
         {"kind": 4, "a": 5, "b": 100, "h": 200, "e": 100, "P": 50}, {"Ip": 22.5e6, "tr": 47.140}, 0.002,
         "Elle hesap: I_p = a·(2h³/12 + 2b(h/2)² + 2b³/12 + 2h(b/2)²), T = P·(e + b/2), köşede vektörel toplam"),
]


# ================================================================ denetimler
def _fillet_chk(v, r):
    n = Notes()
    n.le(("Yön yöntemi kullanım oranı", "Directional method utilisation"), r["util"], 100, "%")
    a, arr = v["a"], round(v["arr"])
    if a < r["amin"]:
        n.add(BAD, "a = {} mm < a_min = {} mm (EN 1993-1-8 §4.5.2: a ≥ 3 mm; kalın parçada √t_maks − 0,5)",
              "a = {} mm < a_min = {} mm (EN 1993-1-8 §4.5.2: a ≥ 3 mm; √t_max − 0.5 for thick parts)", a, r["amin"])
    elif a > r["amax"]:
        n.add(WARN, "a = {} mm > 0,7·t_min = {} mm: dikiş ince parçadan güçlü, ısı girdisi gereksiz büyük",
              "a = {} mm > 0.7·t_min = {} mm: weld stronger than the thin part, excess heat input", a, r["amax"])
    else:
        n.add(OK, "a_min = {} ≤ a = {} ≤ a_maks = {} mm", "a_min = {} ≤ a = {} ≤ a_max = {} mm", r["amin"], a, r["amax"])
    if arr != 3:
        if v["L"] < r["lmin"]:
            n.add(BAD, "Etkin boy {} mm < max(30 mm; 6a) = {} mm: dikiş yük taşımaz sayılır (§4.5.1)",
                  "Effective length {} mm < max(30 mm; 6a) = {} mm: weld not load-bearing (§4.5.1)", v["L"], r["lmin"])
        if v["L"] > 150 * a:
            n.add(WARN, "Uzun dikiş (l > 150a): bindirmeli birleşimde β_Lw = 1,2 − 0,2·l/(150a) azaltması uygulanır",
                  "Long weld (l > 150a): β_Lw = 1.2 − 0.2·l/(150a) reduction applies to lap joints")
    if arr == 2 and (abs(v["N"]) > 0 or abs(v["M"]) > 0):
        n.add(WARN, "Tek taraflı köşe dikişi kökü çevresinde eğilmeye çalışmamalı (§4.12): çift dikiş tercih edin",
              "Single-sided fillet must not be bent about its root (§4.12): prefer a double fillet")
    return n


def _butt_chk(v, r):
    n = Notes()
    n.le(("Statik kullanım oranı", "Static utilisation"), r["util"], 100, "%")
    if v["dF"] > 0:
        n.le(("Yorulma kullanım oranı", "Fatigue utilisation"), r["ufat"], 100, "%")
    if round(v["pen"]) == 2:
        n.add(WARN, "Tek taraflı kısmi nüfuziyet: kök çentiği; EN 1993-1-8 §4.7.2'ye göre derin nüfuziyetli köşe "
                    "kaynağı gibi hesaplanır, yorulma yükünde kullanmayın",
              "Single-sided partial penetration: root notch; design as a deep-penetration fillet weld (§4.7.2), "
              "avoid under fatigue loading")
    elif round(v["pen"]) == 3 and v["dF"] > 0:
        n.add(WARN, "Kısmi nüfuziyette yorulma kökten başlar: FAT sınıfı kök için ayrıca seçilmeli (IIW: FAT 36–45)",
              "Partial penetration fatigue starts at the root: choose a root FAT class (IIW: FAT 36–45)")
    if v["t"] > 25:
        n.add(OK, "t = {} mm > 25 mm: kalınlık etkisi k_s = {} uygulandı", "t = {} mm > 25 mm: size factor k_s = {} applied",
              v["t"], r["ks"])
    return n


def _group_chk(v, r):
    n = Notes()
    n.le(("Kullanım oranı", "Utilisation"), r["util"], 100, "%")
    if v["a"] < 3:
        n.add(BAD, "a = {} mm < 3 mm (EN 1993-1-8 §4.5.2)", "a = {} mm < 3 mm (EN 1993-1-8 §4.5.2)", v["a"])
    if min(v["b"], v["h"]) < max(30, 6 * v["a"]):
        n.add(WARN, "Kısa dikiş: etkin boy max(30 mm; 6a) altında kalan kenar yük taşımaz sayılır",
              "Short weld: a side shorter than max(30 mm; 6a) is not load-bearing")
    return n


CHECKS = {"fillet_weld": _fillet_chk, "butt_weld": _butt_chk, "weld_group": _group_chk}

GEO = ("Geometri", "Geometry")
LOADS = ("Yükler", "Loads")
GROUPS = {
    "fillet_weld": {"in": [(("Malzeme ve dikiş", "Material and weld"), None), (LOADS, "N")],
                    "out": [(("Kesit", "Section"), "Aw"), (("Yön yöntemi", "Directional method"), "nw"),
                            (("Basitleştirilmiş yöntem", "Simplified method"), "Fw"),
                            (("Konstrüksiyon kuralları", "Detailing rules"), "amin")]},
    "butt_weld": {"in": [(("Malzeme ve dikiş", "Material and weld"), None), (("Statik yük", "Static load"), "F"),
                         (("Yorulma", "Fatigue"), "fat")],
                  "out": [(("Statik", "Static"), "a"), (("Yorulma", "Fatigue"), "ks")]},
}
