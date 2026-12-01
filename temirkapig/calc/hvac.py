"""Isıtma, soğutma ve klima tesisatı; güneşli su ısıtıcı kolektörü (module="hvac").

Bina ısı kaybı (EN 12831 basitleştirilmiş yöntem, TS 825 düzeltme katsayıları, TS 2164 dış proje sıcaklıkları),
soğutma yükü (ASHRAE CLTD / SHGF yöntemi, duyulur + gizli), panel radyatör (EN 442), yerden ısıtma (EN 1264),
sirkülasyon pompası ve genleşme tankı (EN 12828), ısı pompası (Carnot × verim oranı, EN 14825 bin yöntemiyle SCOP),
güneşli su ısıtıcı (EN ISO 9806 verim eğrisi, EN 15316-4-3 / f-chart aylık güneş katkısı).

Tablolardaki katalog ve iklim değerleri temsilidir (kaynağı yanında); kesin proje için üretici kataloğu ve yerel
meteoroloji verisi esastır."""
import math

from . import heat as HT
from .base import Calc, CalcError, Case, In, Out, fmt
from .checks import BAD, OK, WARN, Notes

K0 = 273.15
G = 9.80665


def _req(ok, tr, en):
    if not ok:
        raise CalcError(tr, en)


def _pick(table, x):
    """Tablodan x'e eşit ya da büyük ilk standart değer (yoksa son değer)."""
    return next((s for s in table if s >= x - 1e-9), table[-1])


def _lerp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            f = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + f * (ys[i + 1] - ys[i])
    return ys[-1]


# ================================================================ bina ısı kaybı
# il: (ad, TS 2164 dış proje sıcaklığı °C, TS 825 ısı bölgesi)
CITIES = [
    ("Adana", 0, 1), ("Ankara", -12, 3), ("Antalya", 3, 1), ("Bursa", -6, 2), ("Diyarbakır", -9, 2),
    ("Edirne", -9, 2), ("Erzurum", -21, 4), ("Eskişehir", -12, 3), ("Gaziantep", -9, 2), ("İstanbul", -3, 2),
    ("İzmir", 0, 1), ("Kars", -24, 4), ("Kayseri", -15, 3), ("Konya", -12, 3), ("Malatya", -12, 3),
    ("Mersin", 3, 1), ("Samsun", -3, 2), ("Sivas", -18, 4), ("Trabzon", -3, 2), ("Van", -15, 4),
]


def _num(x, tr=True):
    s = f"{x:g}".replace("-", "−")
    return s.replace(".", ",") if tr else s


CITY_CHOICES = ((0, ("elle (dış sıcaklık ve bölge)", "manual (outdoor temperature and zone)")),) + tuple(
    (i + 1, (f"{n} · {_num(t)} °C · {z}. bölge", f"{n} · {_num(t, False)} °C · zone {z}"))
    for i, (n, t, z) in enumerate(CITIES))
ROOF_TYPES = ((1, ("düz çatı / dış havaya (b = 1,0)", "flat roof / to outside (b = 1.0)")),
              (2, ("ısıtılmayan çatı arası altında tavan (b = 0,8)", "ceiling under unheated attic (b = 0.8)")))
FLOOR_TYPES = ((1, ("dış hava üstünde (pilotiler, b = 1,0)", "above outside air (b = 1.0)")),
               (2, ("toprak ya da ısıtılmayan bodrum üstünde (b = 0,5)", "on ground / above unheated basement (b = 0.5)")))
B_ROOF = {1: 1.0, 2: 0.8}
B_FLOOR = {1: 1.0, 2: 0.5}
TB_CHOICES = ((0.0, ("yok (ayrıntılı hesapla eklendi)", "none (added in detail)")),
              (0.05, ("0,05 · iyi çözülmüş detaylar (EN ISO 14683)", "0.05 · well designed details (EN ISO 14683)")),
              (0.10, ("0,10 · EN 12831 varsayılanı", "0.10 · EN 12831 default")),
              (0.15, ("0,15 · yalıtımsız kiriş / döşeme alınları", "0.15 · uninsulated beams / slab edges")))
SHIELD = ((0.0, ("dışa açık açıklık yok (e = 0)", "no exposed openings (e = 0)")),
          (0.01, ("tek cephe, korunaklı (e = 0,01)", "one facade, sheltered (e = 0.01)")),
          (0.02, ("tek cephe, orta / çok cephe korunaklı (e = 0,02)", "one facade moderate / several sheltered (e = 0.02)")),
          (0.03, ("çok cephe, orta korunaklı (e = 0,03)", "several facades, moderate (e = 0.03)")),
          (0.05, ("çok cephe, korunaksız (e = 0,05)", "several facades, exposed (e = 0.05)")))
DHW = ((0, ("yalnız ısıtma", "space heating only")), (1, ("ısıtma + anlık sıcak su (kombi)", "heating + instant hot water (combi)")))
BOILERS = (12, 15, 18, 20, 24, 28, 30, 35, 40, 50, 60, 70, 80, 90, 100, 120, 150, 200, 250, 300, 350, 400, 500, 600,
           800, 1000, 1250, 1500, 2000)
U_WINDOW = 1.8                    # TS 825:2013 pencere için tavsiye edilen en büyük U, W/m²K (tüm bölgeler)


def zone_of(v):
    c = round(v["city"])
    return CITIES[c - 1][2] if c > 0 else round(v["zone"])


def t_out(v):
    c = round(v["city"])
    return CITIES[c - 1][1] if c > 0 else v["To"]


def _heat_load(v):
    Ti, To = v["Ti"], t_out(v)
    dT = Ti - To
    _req(dT > 0, "İç sıcaklık dış proje sıcaklığından büyük olmalı", "Indoor must be warmer than the outdoor design temperature")
    Af, h = v["Af"], v["h"]
    _req(Af > 0 and h > 0, "Taban alanı ve kat yüksekliği sıfırdan büyük olmalı", "Floor area and height must be positive")
    for k in ("Aw", "Ag", "Ar", "Afl", "Uw", "Ug", "Ur", "Ufl"):
        _req(v[k] >= 0, "Alan ve U değerleri negatif olamaz", "Areas and U values cannot be negative")
    V = Af * h
    br, bf = B_ROOF[round(v["roof"])], B_FLOOR[round(v["floor"])]
    Hw, Hg = v["Uw"] * v["Aw"], v["Ug"] * v["Ag"]
    Hr, Hf = br * v["Ur"] * v["Ar"], bf * v["Ufl"] * v["Afl"]
    Aenv = v["Aw"] + v["Ag"] + v["Ar"] + v["Afl"]
    _req(Aenv > 0, "En az bir dış yüzey alanı girin", "Enter at least one envelope area")
    Htb = v["dUtb"] * Aenv
    HTt = Hw + Hg + Hr + Hf + Htb
    Vinf = 2 * V * v["n50"] * v["e"]                    # EN 12831 D.4: ε = 1 (bina yüksekliği < 10 m)
    Vmin = v["nmin"] * V
    Vi = max(Vinf, Vmin)
    PT, PV = HTt * dT, 0.34 * Vi * dT
    PHL = PT + PV
    Qk = PHL * (1 + v["z"] / 100) / 1000
    Qstd = _pick(BOILERS, Qk)
    if round(v["dhw"]) == 1:
        Qstd = max(Qstd, 24)
    if Qstd <= 35:
        kind = ("duvar tipi yoğuşmalı kombi / kazan", "wall-hung condensing combi / boiler")
    elif Qstd <= 120:
        kind = ("duvar tipi kaskad ya da yer tipi yoğuşmalı kazan", "wall-hung cascade or floor-standing condensing boiler")
    else:
        kind = ("yer tipi kazan (kaskad / çok kazanlı)", "floor-standing boiler (cascade / multiple boilers)")
    return {"To_": To, "V": V, "DT": dT, "Pw": Hw * dT, "Pg": Hg * dT, "Pr": Hr * dT, "Pf": Hf * dT, "Ptb": Htb * dT,
            "HT": HTt, "PT": PT, "Vinf": Vinf, "Vmin": Vmin, "PV": PV, "PHL": PHL / 1000, "qA": PHL / Af, "qV": PHL / V,
            "Qk": Qk, "Qstd": Qstd, "kind": kind, "zone": zone_of(v), "Aenv": Aenv}


HEAT_LOAD = Calc(
    id="heat_load", module="hvac",
    name=("Bina ısı kaybı ve kazan gücü", "Building heat load and boiler size"),
    desc=("Oda ya da bina için ısıtma yükü, EN 12831 basitleştirilmiş yöntemle: iletim (duvar, pencere, çatı / tavan, "
          "döşeme; TS 825 sıcaklık düzeltme katsayıları b), ısıl köprü payı ΔU_KB, havalandırma ve sızıntı "
          "(V̇ = max(2·V·n₅₀·e, n_min·V)). Dış proje sıcaklığı TS 2164'ten il seçilerek. Sonuç kW, W/m², W/m³ ve "
          "ek payla seçilecek standart kombi / kazan gücü. Tek duvarın U değeri için 'Çok katmanlı duvar' hesabı.",
          "Design heat load of a room or building by the EN 12831 simplified method: transmission (wall, window, roof, "
          "floor; TS 825 temperature factors b), thermal bridge allowance ΔU_tb, ventilation and infiltration "
          "(V̇ = max(2·V·n₅₀·e, n_min·V)). Outdoor design temperature from TS 2164 by city. Result in kW, W/m², W/m³ and "
          "the standard boiler size with an allowance."),
    inputs=[
        In("city", "", ("il (TS 2164 dış sıcaklık)", "city (TS 2164 outdoor temperature)"), "", 2, choices=CITY_CHOICES),
        In("To", "T_e", ("dış proje sıcaklığı", "outdoor design temperature"), "°C", -12, -40, 30, 1, 1,
           show=lambda v: round(v["city"]) == 0),
        In("zone", "", ("TS 825 ısı bölgesi", "TS 825 climate zone"), "", 3, choices=HT.ZONES,
           show=lambda v: round(v["city"]) == 0),
        In("Ti", "T_i", ("iç tasarım sıcaklığı", "indoor design temperature"), "°C", 20, 5, 35, 1, 1),
        In("Af", "A_f", ("ısıtılan taban alanı", "heated floor area"), "m²", 100, 1, 1e5, 1, 5),
        In("h", "h", ("kat (iç) yüksekliği", "room height"), "m", 2.7, 2, 20, 2, 0.1),
        In("Aw", "A_D", ("dış duvar alanı (net)", "external wall area (net)"), "m²", 110, 0, 1e5, 1, 5),
        In("Uw", "U_D", ("dış duvar U değeri", "external wall U value"), "W/m²K", 0.60, 0, 5, 3, 0.05),
        In("Ag", "A_P", ("pencere ve kapı alanı", "window and door area"), "m²", 18, 0, 1e5, 1, 1),
        In("Ug", "U_P", ("pencere U değeri", "window U value"), "W/m²K", 1.8, 0, 7, 2, 0.1),
        In("Ar", "A_T", ("çatı / tavan alanı", "roof / ceiling area"), "m²", 100, 0, 1e5, 1, 5),
        In("Ur", "U_T", ("çatı / tavan U değeri", "roof / ceiling U value"), "W/m²K", 0.40, 0, 5, 3, 0.05),
        In("roof", "", ("çatı / tavan türü", "roof / ceiling type"), "", 2, choices=ROOF_TYPES),
        In("Afl", "A_t", ("döşeme (taban) alanı", "floor area (envelope)"), "m²", 100, 0, 1e5, 1, 5),
        In("Ufl", "U_t", ("döşeme U değeri", "floor U value"), "W/m²K", 0.60, 0, 5, 3, 0.05),
        In("floor", "", ("döşeme türü", "floor type"), "", 2, choices=FLOOR_TYPES),
        In("dUtb", "ΔU_KB", ("ısıl köprü payı", "thermal bridge allowance"), "W/m²K", 0.10, choices=TB_CHOICES),
        In("nmin", "n_min", ("en az hava değişimi (hijyenik)", "minimum air change (hygienic)"), "1/h", 0.5, 0, 10, 2, 0.1),
        In("n50", "n_50", ("hava sızdırmazlığı (50 Pa'da)", "air tightness (at 50 Pa)"), "1/h", 4, 0, 30, 1, 0.5),
        In("e", "e", ("rüzgâr korunma katsayısı", "shielding coefficient"), "", 0.03, choices=SHIELD),
        In("z", "z", ("ek pay (tesisat kaybı, kesintili işletme)", "allowance (pipe losses, intermittent heating)"), "%",
           10, 0, 100, 0, 5),
        In("dhw", "", ("kullanım sıcak suyu", "domestic hot water"), "", 1, choices=DHW),
    ],
    outputs=[
        Out("V", "V", ("ısıtılan hacim", "heated volume"), "m³", "A_f·h"),
        Out("DT", "ΔT", ("tasarım sıcaklık farkı", "design temperature difference"), "K", "T_i − T_e"),
        Out("Pw", "Φ_D", ("dış duvar kaybı", "external wall loss"), "W", "U_D·A_D·ΔT"),
        Out("Pg", "Φ_P", ("pencere kaybı", "window loss"), "W", "U_P·A_P·ΔT"),
        Out("Pr", "Φ_T", ("çatı / tavan kaybı", "roof / ceiling loss"), "W", "b_T·U_T·A_T·ΔT"),
        Out("Pf", "Φ_t", ("döşeme kaybı", "floor loss"), "W", "b_t·U_t·A_t·ΔT"),
        Out("Ptb", "Φ_KB", ("ısıl köprü kaybı", "thermal bridge loss"), "W", "ΔU_KB·ΣA·ΔT"),
        Out("HT", "H_İ", ("iletim ısı kaybı katsayısı", "transmission loss coefficient"), "W/K", "Σ b·U·A + ΔU_KB·ΣA"),
        Out("PT", "Φ_İ", ("iletim kaybı", "transmission loss"), "W", "H_İ·ΔT"),
        Out("Vinf", "V̇_s", ("sızıntı debisi", "infiltration rate"), "m³/h", "2·V·n_50·e"),
        Out("Vmin", "V̇_min", ("en az hijyenik debi", "minimum hygienic rate"), "m³/h", "n_min·V"),
        Out("PV", "Φ_H", ("havalandırma kaybı", "ventilation loss"), "W", "0,34·max(V̇_s, V̇_min)·ΔT"),
        Out("PHL", "Φ_HL", ("tasarım ısı yükü", "design heat load"), "kW", "Φ_İ + Φ_H"),
        Out("qA", "q_A", ("alana göre ısı yükü", "heat load per floor area"), "W/m²", "Φ_HL / A_f"),
        Out("qV", "q_V", ("hacme göre ısı yükü", "heat load per volume"), "W/m³", "Φ_HL / V"),
        Out("Qk", "Q_K", ("gereken kazan gücü", "required boiler output"), "kW", "Φ_HL·(1 + z)"),
        Out("Qstd", "Q_seç", ("seçilecek standart güç", "standard size to select"), "kW"),
        Out("kind", "", ("önerilen ısıtıcı", "suggested heat generator"), ""),
    ],
    fn=_heat_load,
    refs=("TS EN 12831-1 Binalarda ısıtma sistemleri: tasarım ısı yükü hesabı (basitleştirilmiş yöntem, Ek D)",
          "TS 825 Binalarda ısı yalıtım kuralları (2013): sıcaklık düzeltme katsayıları, tavsiye U değerleri",
          "TS 2164 Kalorifer tesisatı projelendirme kuralları: dış proje sıcaklıkları",
          "TS EN ISO 14683 Isıl köprüler: doğrusal ısı geçirgenliği (basitleştirilmiş yöntem)"),
)


# ================================================================ soğutma yükü
ORIENTS = ((1, ("kuzey", "north")), (2, ("kuzeydoğu", "north-east")), (3, ("doğu", "east")),
           (4, ("güneydoğu", "south-east")), (5, ("güney", "south")), (6, ("güneybatı", "south-west")),
           (7, ("batı", "west")), (8, ("kuzeybatı", "north-west")))
# ASHRAE (1997) CLTD yöntemi, 40° K enlem, Temmuz, orta ağırlıkta duvar, günün en büyük değeri, K (temsili)
WALL_CLTD = {1: 7, 2: 12, 3: 17, 4: 16, 5: 13, 6: 18, 7: 20, 8: 14}
ROOF_CLTD = {1: 28, 2: 15}
# en büyük güneş ısı kazanç faktörü SHGF, 40° K, Temmuz, W/m² (ASHRAE; 1 Btu/h·ft² = 3,155 W/m²)
SHGF = {1: 136, 2: 520, 3: 681, 4: 517, 5: 344, 6: 517, 7: 681, 8: 520}
MASS = ((1, ("hafif yapı (CLF = 0,85)", "light construction (CLF = 0.85)")),
        (2, ("orta yapı (CLF = 0,75)", "medium construction (CLF = 0.75)")),
        (3, ("ağır yapı (CLF = 0,65)", "heavy construction (CLF = 0.65)")))
CLF = {1: 0.85, 2: 0.75, 3: 0.65}
ROOF_C = ((0, ("yok (ara kat)", "none (intermediate floor)")), (1, ("düz çatı, güneşe açık", "flat roof, sunlit")),
          (2, ("çatı arası altında tavan", "ceiling under attic")))
# ASHRAE Fundamentals, insanlardan ısı kazancı (uyarlanmış): duyulur W, gizli W
ACTS = {1: (70, 45), 2: (75, 55), 3: (75, 70), 4: (80, 140), 5: (210, 315)}
ACT_CHOICES = ((1, ("oturan, çok hafif iş (70 / 45 W)", "seated, very light work (70 / 45 W)")),
               (2, ("ofis işi (75 / 55 W)", "office work (75 / 55 W)")),
               (3, ("ayakta, hafif iş / yürüme (75 / 70 W)", "standing, light work / walking (75 / 70 W)")),
               (4, ("hafif tezgâh işi (80 / 140 W)", "light bench work (80 / 140 W)")),
               (5, ("spor salonu (210 / 315 W)", "gymnasium (210 / 315 W)")))
AC_SIZES = (9000, 12000, 18000, 24000, 36000, 48000, 60000)
BTU = 3.412142                    # 1 W = 3,412 BTU/h
P_ATM = 101325.0
H_FG = 2501e3                     # J/kg, 0 °C'de buharlaşma ısısı (ASHRAE nemli hava entalpisi)
RHO_AIR = 1.2


def hum_ratio(T, rh):
    pv = rh * HT.psat(T)
    return 0.622 * pv / (P_ATM - pv)


def _cooling(v):
    Af = v["Af"]
    _req(Af > 0 and v["h"] > 0, "Taban alanı ve yükseklik sıfırdan büyük olmalı", "Floor area and height must be positive")
    To, Ti = v["To"], v["Ti"]
    _req(To > Ti, "Dış tasarım sıcaklığı iç sıcaklıktan büyük olmalı", "Outdoor design must be warmer than indoor")
    _req(0 < v["RHo"] < 100 and 0 < v["RHi"] < 100, "Bağıl nem %0 ile %100 arasında olmalı",
         "Relative humidity must be between 0 and 100 %")
    for k in ("Aw", "Uw", "Ag", "Ug", "SC", "np", "light", "equip", "vfa"):
        _req(v[k] >= 0, "Alan, U değeri ve iç kazançlar negatif olamaz", "Areas, U values and gains cannot be negative")
    o = round(v["orient"])
    corr = (25.5 - Ti) + (To - v["DR"] / 2 - 29.4)          # ASHRAE CLTD düzeltmesi
    cw = WALL_CLTD[o] + corr
    Qw = v["Uw"] * v["Aw"] * cw
    rt = round(v["roof"])
    cr = ROOF_CLTD[rt] + corr if rt else 0.0
    Qr = v["Ur"] * v["Ar"] * cr if rt else 0.0
    Qgc = v["Ug"] * v["Ag"] * (To - Ti)
    Qsun = v["Ag"] * SHGF[o] * v["SC"] * CLF[round(v["mass"])]
    s, l_ = ACTS[round(v["act"])]
    n = v["np"]
    Qps, Qpl = n * s, n * l_
    Ql = v["light"] * Af
    Qe = v["equip"]
    Vf = n * v["vfa"] / 3600                                   # m³/s
    Wo, Wi = hum_ratio(To, v["RHo"] / 100), hum_ratio(Ti, v["RHi"] / 100)
    Qfs = RHO_AIR * 1006 * Vf * (To - Ti)
    Qfl = max(0.0, RHO_AIR * H_FG * Vf * (Wo - Wi))
    Qs = Qw + Qr + Qgc + Qsun + Qps + Ql + Qe + Qfs
    Qlat = Qpl + Qfl
    sf = 1 + v["sf"] / 100
    Q = (Qs + Qlat) * sf
    btu = Q * BTU
    if btu <= AC_SIZES[-1]:
        nu, std = 1, _pick(AC_SIZES, btu)
    else:
        nu = math.ceil(btu / AC_SIZES[-1])
        std = _pick(AC_SIZES, btu / nu)
    if std <= 24000 and nu == 1:
        unit = ("duvar tipi split klima", "wall-mounted split unit")
    elif nu == 1:
        unit = ("salon (yer) tipi ya da kaset split", "floor-standing or cassette split")
    else:
        unit = (f"{nu} adet salon tipi / kaset; VRF ya da merkezi sistem değerlendirin",
                f"{nu} floor / cassette units; consider VRF or a central system")
    return {"cw": cw, "Qw": Qw, "Qr": Qr, "Qgc": Qgc, "Qsun": Qsun, "Qps": Qps, "Qpl": Qpl, "Ql": Ql, "Qe": Qe,
            "Qfs": Qfs, "Qfl": Qfl, "Qs": Qs * sf / 1000, "Qlat": Qlat * sf / 1000, "Q": Q / 1000, "btu": btu,
            "SHR": Qs / (Qs + Qlat), "qA": Q / Af, "std": std, "nu": nu, "unit": unit, "Wo": Wo, "Wi": Wi, "cr": cr}


COOLING = Calc(
    id="cooling_load", module="hvac",
    name=("Soğutma yükü ve klima seçimi", "Cooling load and air conditioner size"),
    desc=("Bir odanın tepe soğutma yükü (ASHRAE CLTD / SHGF yöntemi, güvenli tarafta: bileşenlerin tepeleri toplanır): "
          "opak duvar ve çatıda iletim eşdeğer sıcaklık farkıyla (CLTD, iç / dış sıcaklık düzeltmeli), camda iletim, "
          "güneş kazancı (yön, gölge katsayısı, yapı ağırlığına göre depolama), insan (duyulur + gizli), aydınlatma, "
          "cihaz ve taze hava (duyulur + nem). Toplam kW ve BTU/h, duyulur ısı oranı, standart klima kapasitesi.",
          "Peak cooling load of a room (ASHRAE CLTD / SHGF method, conservative: component peaks summed): opaque wall and "
          "roof by the equivalent temperature difference (CLTD, corrected for indoor / outdoor temperatures), glass "
          "conduction, solar gain (orientation, shading coefficient, storage by construction mass), people (sensible + "
          "latent), lighting, equipment and fresh air (sensible + moisture). Total in kW and BTU/h, sensible heat ratio, "
          "standard unit size."),
    inputs=[
        In("Af", "A_f", ("oda taban alanı", "room floor area"), "m²", 25, 1, 1e4, 1, 1),
        In("h", "h", ("oda yüksekliği", "room height"), "m", 2.7, 2, 10, 2, 0.1),
        In("orient", "", ("dış cephe yönü", "facade orientation"), "", 5, choices=ORIENTS),
        In("Aw", "A_D", ("dış duvar alanı (net)", "external wall area (net)"), "m²", 10, 0, 1e4, 1, 1),
        In("Uw", "U_D", ("dış duvar U değeri", "external wall U value"), "W/m²K", 0.6, 0, 5, 3, 0.05),
        In("Ag", "A_P", ("pencere alanı", "window area"), "m²", 3.5, 0, 1e4, 2, 0.5),
        In("Ug", "U_P", ("pencere U değeri", "window U value"), "W/m²K", 1.8, 0, 7, 2, 0.1),
        In("SC", "SC", ("gölge katsayısı", "shading coefficient"), "", 0.6, 0, 1, 2, 0.05),
        In("mass", "", ("yapı ağırlığı", "construction mass"), "", 2, choices=MASS),
        In("roof", "", ("çatı", "roof"), "", 0, choices=ROOF_C),
        In("Ar", "A_T", ("çatı alanı", "roof area"), "m²", 25, 0, 1e4, 1, 1, show=lambda v: round(v["roof"]) > 0),
        In("Ur", "U_T", ("çatı U değeri", "roof U value"), "W/m²K", 0.4, 0, 5, 3, 0.05, show=lambda v: round(v["roof"]) > 0),
        In("np", "n", ("kişi sayısı", "number of people"), "", 2, 0, 1e4, 0, 1),
        In("act", "", ("etkinlik", "activity"), "", 2, choices=ACT_CHOICES),
        In("light", "q_ayd", ("aydınlatma gücü", "lighting power density"), "W/m²", 8, 0, 100, 1, 1),
        In("equip", "P_cih", ("cihazlar (bilgisayar, TV…)", "equipment (computers, TV…)"), "W", 200, 0, 1e6, 0, 50),
        In("vfa", "V̇_t", ("kişi başı taze hava", "fresh air per person"), "m³/h", 30, 0, 500, 0, 5),
        In("To", "T_e", ("dış tasarım sıcaklığı (kuru)", "outdoor design dry bulb"), "°C", 35, 20, 55, 1, 1),
        In("RHo", "φ_e", ("dış bağıl nem", "outdoor relative humidity"), "%", 40, 1, 99, 0, 5),
        In("DR", "ΔT_gün", ("günlük sıcaklık salınımı", "daily temperature range"), "K", 11, 0, 25, 1, 1),
        In("Ti", "T_i", ("iç tasarım sıcaklığı", "indoor design temperature"), "°C", 24, 16, 30, 1, 1),
        In("RHi", "φ_i", ("iç bağıl nem", "indoor relative humidity"), "%", 50, 20, 80, 0, 5),
        In("sf", "z", ("emniyet payı", "safety allowance"), "%", 10, 0, 50, 0, 5),
    ],
    outputs=[
        Out("cw", "CLTD_D", ("duvar eşdeğer sıcaklık farkı (düzeltilmiş)", "wall CLTD (corrected)"), "K",
            "CLTD + (25,5 − T_i) + (T_e − ΔT_gün/2 − 29,4)"),
        Out("Qw", "Q_D", ("dış duvar", "external wall"), "W", "U_D·A_D·CLTD_D"),
        Out("Qr", "Q_T", ("çatı", "roof"), "W", "U_T·A_T·CLTD_T"),
        Out("Qgc", "Q_P", ("camda iletim", "glass conduction"), "W", "U_P·A_P·(T_e − T_i)"),
        Out("Qsun", "Q_güneş", ("güneş kazancı", "solar gain"), "W", "A_P·SHGF·SC·CLF"),
        Out("Qps", "Q_k,d", ("insanlar, duyulur", "people, sensible"), "W", "n·q_d"),
        Out("Qpl", "Q_k,g", ("insanlar, gizli", "people, latent"), "W", "n·q_g"),
        Out("Ql", "Q_ayd", ("aydınlatma", "lighting"), "W", "q_ayd·A_f"),
        Out("Qe", "Q_cih", ("cihazlar", "equipment"), "W"),
        Out("Qfs", "Q_t,d", ("taze hava, duyulur", "fresh air, sensible"), "W", "ρ·c_p·V̇·(T_e − T_i)"),
        Out("Qfl", "Q_t,g", ("taze hava, gizli", "fresh air, latent"), "W", "ρ·h_fg·V̇·(x_e − x_i)"),
        Out("Qs", "Q_d", ("toplam duyulur yük", "total sensible load"), "kW", "Σ Q_duyulur·(1 + z)"),
        Out("Qlat", "Q_g", ("toplam gizli yük", "total latent load"), "kW", "Σ Q_gizli·(1 + z)"),
        Out("Q", "Q_top", ("toplam soğutma yükü", "total cooling load"), "kW", "Q_d + Q_g"),
        Out("btu", "Q_top", ("toplam soğutma yükü", "total cooling load"), "BTU/h", "Q_top·3,412"),
        Out("SHR", "SHR", ("duyulur ısı oranı", "sensible heat ratio"), "", "Q_d / Q_top"),
        Out("qA", "q_A", ("alana göre yük", "load per floor area"), "W/m²", "Q_top / A_f"),
        Out("std", "Q_seç", ("seçilecek klima kapasitesi (birim başı)", "unit capacity to select (each)"), "BTU/h"),
        Out("nu", "n_kl", ("klima adedi", "number of units"), ""),
        Out("unit", "", ("önerilen sistem", "suggested system"), ""),
    ],
    fn=_cooling,
    refs=("ASHRAE Handbook, Fundamentals (1997) Bölüm 28: CLTD / SCL / CLF yöntemi; insanlardan ısı kazancı tablosu",
          "ASHRAE, güneş ısı kazanç faktörleri SHGF (40° K enlem, Temmuz)",
          "TS EN 16798-1 İç ortam koşulları: taze hava (kategori II: 7 L/s·kişi)",
          "Recknagel, Sprenger, Schramek: Isıtma ve Klima Tekniği, soğutma yükü (VDI 2078 yaklaşımı)"),
)


# ================================================================ panel radyatör
RAD_HEIGHTS = (300, 400, 500, 600, 900)
# EN 442, 75/65/20 °C (ΔT = 50 K) anma gücü, 1 m panel için W (temsili katalog değerleri) ve n üssü
PANELS = {
    1: ("Tip 11", (470, 600, 725, 850, 1180), 1.30),
    2: ("Tip 21", (690, 870, 1030, 1180, 1600), 1.32),
    3: ("Tip 22", (870, 1100, 1320, 1515, 2070), 1.33),
    4: ("Tip 33", (1240, 1580, 1890, 2180, 2960), 1.34),
}
SECTIONS = {5: (("alüminyum dilim (600 mm)", "aluminium section (600 mm)"), 120, 1.33, 80),
            6: (("döküm dilim (600 mm)", "cast iron section (600 mm)"), 85, 1.30, 60)}
RAD_KINDS = ((0, ("elle (q₅₀ ve n)", "manual (q₅₀ and n)")),) + tuple(
    (k, (f"panel {PANELS[k][0]}", f"panel {PANELS[k][0].replace('Tip', 'type')}")) for k in PANELS) + tuple(
    (k, SECTIONS[k][0]) for k in SECTIONS)
MOUNTS = ((1.0, ("serbest, duvar önünde", "free, in front of wall")),
          (0.96, ("pencere eşiği altında", "under a window sill")),
          (0.90, ("duvar nişi içinde", "inside a wall niche")),
          (0.85, ("önü ızgaralı örtülü", "covered with a front grille")))
PANEL_LENGTHS = (400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600, 2800, 3000)


def rad_data(v):
    """(q50 W/m ya da W/dilim, n, dilim aralığı mm ya da 0)."""
    k = round(v["kind"])
    if k == 0:
        return v["q50m"], v["n"], 0
    if k in PANELS:
        return PANELS[k][1][RAD_HEIGHTS.index(_pick(RAD_HEIGHTS, v["H"]))], PANELS[k][2], 0
    return SECTIONS[k][1], SECTIONS[k][2], SECTIONS[k][3]


def lmtd_rad(Tf, Tr, Ti):
    a, b = Tf - Ti, Tr - Ti
    return a if abs(a - b) < 1e-9 else (a - b) / math.log(a / b)


def _radiator(v):
    Q, Tf, Tr, Ti = v["Q"], v["Tf"], v["Tr"], v["Ti"]
    _req(Q > 0, "Isı yükü sıfırdan büyük olmalı", "Heat load must be positive")
    _req(Tf > Tr > Ti, "Gidiş > dönüş > oda sıcaklığı olmalı", "Supply > return > room temperature required")
    q50, n, pitch = rad_data(v)
    _req(q50 > 0 and 1 <= n <= 2, "Anma gücü pozitif, n 1 ile 2 arasında olmalı", "Rated output positive, n between 1 and 2")
    dT = lmtd_rad(Tf, Tr, Ti)
    f = (dT / 50) ** n * v["mount"]
    q = q50 * f
    if pitch:                                            # dilimli: dilim sayısı
        nreq = Q / q
        N = math.ceil(nreq - 1e-9)
        Lreq, Lstd = nreq * pitch, N * pitch
        Qact = N * q
    else:
        Lreq = Q / q * 1000
        N = max(1, math.ceil(Lreq / PANEL_LENGTHS[-1] - 1e-9))
        Lstd = _pick(PANEL_LENGTHS, Lreq / N)
        Qact = N * Lstd / 1000 * q
    m = Q / (4190 * (Tf - Tr)) * 3600
    return {"q50": q50, "nn": n, "dT": dT, "f": f, "q": q, "Lreq": Lreq, "Lstd": Lstd, "N": N, "Qact": Qact,
            "exc": (Qact / Q - 1) * 100, "m": m, "ratio": (Tr - Ti) / (Tf - Ti), "pitch": pitch}


RADIATOR = Calc(
    id="panel_radiator", module="hvac",
    name=("Panel radyatör seçimi", "Panel radiator sizing"),
    desc=("EN 442 anma gücü (75/65/20 °C, ΔT = 50 K) gerçek işletme koşuluna logaritmik sıcaklık farkı ve n üssüyle "
          "çevrilir: q = q₅₀·(ΔT_ln/50)ⁿ·f_m (montaj düzeltmesi). Panel tipine ve yüksekliğine göre gereken uzunluk ve "
          "seçilecek standart boy; dilimli radyatörde dilim sayısı. Su debisi gidiş-dönüş farkından.",
          "EN 442 rated output (75/65/20 °C, ΔT = 50 K) converted to the operating condition with the logarithmic "
          "temperature difference and exponent n: q = q₅₀·(ΔT_ln/50)ⁿ·f_m (installation factor). Required length and "
          "standard length by panel type and height; section count for sectional radiators. Water flow from the spread."),
    inputs=[
        In("Q", "Φ", ("oda ısı yükü", "room heat load"), "W", 1500, 1, 1e6, 0, 50),
        In("kind", "", ("radyatör tipi", "radiator type"), "", 3, choices=RAD_KINDS),
        In("H", "H", ("panel yüksekliği", "panel height"), "mm", 600, choices=tuple((h, f"{h} mm") for h in RAD_HEIGHTS),
           show=lambda v: round(v["kind"]) in PANELS),
        In("q50m", "q_50", ("anma gücü (1 m, ΔT = 50 K)", "rated output (1 m, ΔT = 50 K)"), "W/m", 1500, 1, 1e5, 0, 10,
           show=lambda v: round(v["kind"]) == 0),
        In("n", "n", ("radyatör üssü", "radiator exponent"), "", 1.33, 1, 2, 2, 0.01, show=lambda v: round(v["kind"]) == 0),
        In("Tf", "T_g", ("gidiş suyu sıcaklığı", "supply water temperature"), "°C", 70, 25, 110, 1, 5),
        In("Tr", "T_d", ("dönüş suyu sıcaklığı", "return water temperature"), "°C", 55, 20, 100, 1, 5),
        In("Ti", "T_i", ("oda sıcaklığı", "room temperature"), "°C", 20, 5, 30, 1, 1),
        In("mount", "f_m", ("montaj durumu", "installation"), "", 1.0, choices=MOUNTS),
    ],
    outputs=[
        Out("q50", "q_50", ("anma gücü (1 m panel ya da 1 dilim)", "rated output (1 m panel or 1 section)"), "W"),
        Out("dT", "ΔT_ln", ("logaritmik sıcaklık farkı", "logarithmic temperature difference"), "K",
            "(T_g − T_d) / ln((T_g − T_i)/(T_d − T_i))"),
        Out("f", "f", ("güç düzeltme katsayısı", "output correction factor"), "", "(ΔT_ln/50)ⁿ·f_m"),
        Out("q", "q", ("gerçek güç (1 m ya da 1 dilim)", "actual output (1 m or 1 section)"), "W", "q_50·f"),
        Out("Lreq", "L_gerek", ("gereken uzunluk", "required length"), "mm", "Φ / q"),
        Out("Lstd", "L_seç", ("seçilen boy (radyatör başı)", "selected length (each)"), "mm"),
        Out("N", "N", ("adet (panel) ya da dilim sayısı", "number of panels or sections"), ""),
        Out("Qact", "Φ_seç", ("seçilen radyatör gücü", "output of selection"), "W", "N·L_seç·q"),
        Out("exc", "", ("güç fazlası", "surplus"), "%", "Φ_seç / Φ − 1"),
        Out("m", "ṁ", ("su debisi", "water flow"), "kg/h", "Φ / (c_p·(T_g − T_d))"),
    ],
    fn=_radiator,
    refs=("TS EN 442-2 Radyatörler ve konvektörler: deney yöntemleri ve değerlendirme (ΔT = 50 K, n üssü)",
          "Recknagel, Sprenger, Schramek: Isıtma ve Klima Tekniği, ısıtıcı gücünün işletme koşuluna çevrilmesi",
          "Panel değerleri temsili katalog verisi (Tip 11–33, 75/65/20 °C); ürün kataloğu esastır"),
)


# ================================================================ yerden ısıtma
FH_ROOMS = ((1, ("yaşam alanı (θ_F,max = 29 °C)", "occupied area (θ_F,max = 29 °C)")),
            (2, ("banyo (θ_F,max = 33 °C)", "bathroom (θ_F,max = 33 °C)")),
            (3, ("kenar bölge (θ_F,max = 35 °C)", "peripheral zone (θ_F,max = 35 °C)")))
TF_MAX = {1: 29.0, 2: 33.0, 3: 35.0}
COVERS = ((0.0, ("çıplak şap (R = 0)", "bare screed (R = 0)")), (0.01, ("seramik / doğal taş (R = 0,01)", "ceramic / stone (R = 0.01)")),
          (0.05, ("ince parke / PVC (R = 0,05)", "thin parquet / PVC (R = 0.05)")),
          (0.10, ("lamine parke / ince halı (R = 0,10)", "laminate / thin carpet (R = 0.10)")),
          (0.15, ("kalın halı (R = 0,15, EN 1264 üst sınırı)", "thick carpet (R = 0.15, EN 1264 upper limit)")))
SPACINGS = (100, 150, 200, 250, 300)
FH_PIPES = ((16, "16 × 2 mm"), (17, "17 × 2 mm"), (20, "20 × 2 mm"))
L_CIRC = {16: 100, 17: 110, 20: 120}               # devre başına en büyük boru boyu, m (üretici önerisi)
BELOW = ((1, ("ısıtılan mekân (R_u ≥ 0,75)", "heated room (R_u ≥ 0.75)")),
         (2, ("ısıtılmayan mekân / toprak (R_u ≥ 1,25)", "unheated room / ground (R_u ≥ 1.25)")),
         (3, ("dış hava (R_u ≥ 2,0)", "outside air (R_u ≥ 2.0)")))
RU_MIN = {1: 0.75, 2: 1.25, 3: 2.0}
# EN 1264-2 Ek A: a_T(R), a_u(T, R), a_D(T, R); T = boru aralığı m, R = R_λ,B m²K/W
_R = (0.0, 0.05, 0.10, 0.15)
_AT = (1.23, 1.188, 1.156, 1.134)
_T = (0.05, 0.075, 0.10, 0.15, 0.20, 0.225, 0.25, 0.30, 0.375)
_AU = ((1.069, 1.066, 1.063, 1.057, 1.051, 1.048, 1.045, 1.039, 1.030),
       (1.056, 1.053, 1.050, 1.046, 1.041, 1.038, 1.036, 1.031, 1.024),
       (1.043, 1.041, 1.039, 1.035, 1.032, 1.030, 1.028, 1.024, 1.018),
       (1.037, 1.035, 1.033, 1.030, 1.027, 1.025, 1.024, 1.021, 1.015))
_AD = ((1.013, 1.021, 1.029, 1.040, 1.046, 1.049, 1.053, 1.056, 1.061),
       (1.013, 1.019, 1.025, 1.034, 1.040, 1.043, 1.046, 1.049, 1.053),
       (1.012, 1.017, 1.022, 1.029, 1.035, 1.037, 1.039, 1.042, 1.045),
       (1.011, 1.016, 1.020, 1.026, 1.031, 1.033, 1.035, 1.037, 1.040))


def _tab2(tab, T, R):
    rows = [_lerp(_T, row, T) for row in tab]
    return _lerp(_R, rows, R)


def floor_q(dtf):
    """EN 1264 temel karakteristik: q = 8,92·(θ_F,m − θ_i)^1,1 (W/m²)."""
    return 8.92 * max(dtf, 0.0) ** 1.1


def fh_KH(T, R, su, lamE, D):
    """EN 1264-2 A tipi (borular şap içinde): eşdeğer ısı geçiş katsayısı K_H, W/m²K."""
    aB = (1 / 10.8 + 0.045 / 1.0) / (1 / 10.8 + 0.045 / lamE + R)
    aT = _lerp(_R, _AT, R)
    aU, aD = _tab2(_AU, T, R), _tab2(_AD, T, R)
    mT, mU, mD = 1 - T / 0.075, 100 * (0.045 - su), 250 * (D - 0.020)
    return 6.7 * aB * aT ** mT * aU ** mU * aD ** mD


def _floor(v):
    Q, A, Ti = v["Q"], v["A"], v["Ti"]
    _req(Q > 0 and A > 0, "Isı yükü ve alan sıfırdan büyük olmalı", "Heat load and area must be positive")
    T, D, su, lamE, R = v["T"] / 1000, round(v["D"]) / 1000, v["su"] / 1000, v["lamE"], v["R"]
    _req(0.015 <= su <= 0.1 and lamE > 0, "Şap kalınlığı 15–100 mm, λ pozitif olmalı", "Screed 15–100 mm, λ positive")
    _req(v["sig"] > 0, "Gidiş-dönüş farkı sıfırdan büyük olmalı", "Spread must be positive")
    _req(v["dins"] >= 0 and v["lamins"] > 0, "Yalıtım kalınlığı ve λ geçersiz", "Invalid insulation thickness or λ")
    q = Q / A
    tfm = TF_MAX[round(v["room"])]
    _req(tfm > Ti, "Oda sıcaklığı yüzey sınırından küçük olmalı", "Room temperature must be below the surface limit")
    qG = floor_q(tfm - Ti)
    tF = Ti + (q / 8.92) ** (1 / 1.1)
    KH = fh_KH(T, R, su, lamE, D)
    dH = q / KH
    sig = v["sig"]
    tR = Ti + sig / (math.exp(sig / dH) - 1)
    tV = tR + sig
    Ro = 1 / 10.8 + R + su / lamE
    Ru = v["dins"] / 1000 / v["lamins"] + 0.17
    qu = max(0.0, (Ro * q + Ti - v["tu"]) / Ru)
    Qt = (q + qu) * A
    m = Qt / (4190 * sig) * 3600
    Lmax = L_CIRC[round(v["D"])]
    lc = v["lc"]
    Lr = A / T
    _req(Lmax - 2 * lc > 10, "Kollektör uzaklığı devre boyuna göre çok büyük", "Manifold distance too long for a circuit")
    nc = max(1, math.ceil(Lr / (Lmax - 2 * lc) - 1e-9))
    Lc = Lr / nc + 2 * lc
    di = D - 0.004
    vel = m / nc / 3600 / 995 / (math.pi * di ** 2 / 4)
    return {"q": q, "qG": qG, "tF": tF, "tFm": tfm, "KH": KH, "dH": dH, "tR": tR, "tV": tV, "Ru": Ru, "qu": qu,
            "Qt": Qt, "m": m, "nc": nc, "Lc": Lc, "L": Lr + 2 * lc * nc, "vel": vel, "Lmax": Lmax, "Ro": Ro}


FLOOR = Calc(
    id="floor_heating", module="hvac",
    name=("Yerden ısıtma", "Underfloor heating"),
    desc=("EN 1264'e göre şap içi borulu (A tipi) yerden ısıtma: gereken ısı akısı ve yüzey sıcaklığı (temel karakteristik "
          "q = 8,92·Δθ^1,1; yaşam alanında 29 °C sınırı), boru aralığı, döşeme kaplaması ve şaba göre eşdeğer ısı geçiş "
          "katsayısı K_H, gereken ısıtma suyu gidiş / dönüş sıcaklığı, aşağı doğru kayıp, devre debisi, devre sayısı ve "
          "boyu, borudaki hız.",
          "Wet (type A) underfloor heating per EN 1264: heat flux and surface temperature (basic characteristic "
          "q = 8.92·Δθ^1.1; 29 °C limit in occupied areas), equivalent heat transmission K_H from spacing, floor covering "
          "and screed, required supply / return temperatures, downward loss, circuit flow, number and length of circuits, "
          "velocity in the pipe."),
    inputs=[
        In("Q", "Φ", ("oda ısı yükü", "room heat load"), "W", 1200, 1, 1e6, 0, 50),
        In("A", "A_F", ("döşenen alan", "heated floor area"), "m²", 20, 0.5, 1e4, 1, 1),
        In("room", "", ("alan türü", "zone type"), "", 1, choices=FH_ROOMS),
        In("Ti", "θ_i", ("oda sıcaklığı", "room temperature"), "°C", 20, 10, 30, 1, 1),
        In("R", "R_λ,B", ("döşeme kaplaması ısıl direnci", "floor covering resistance"), "m²K/W", 0.01, choices=COVERS),
        In("T", "T", ("boru aralığı", "pipe spacing"), "mm", 150, choices=tuple((s, f"{s} mm") for s in SPACINGS)),
        In("D", "D", ("boru (PE-X / PE-RT)", "pipe (PE-X / PE-RT)"), "mm", 16, choices=FH_PIPES),
        In("su", "s_u", ("boru üstü şap kalınlığı", "screed above pipe"), "mm", 45, 15, 100, 0, 5),
        In("lamE", "λ_E", ("şap ısıl iletkenliği", "screed conductivity"), "W/m·K", 1.2, 0.1, 3, 2, 0.1),
        In("sig", "σ", ("gidiş-dönüş farkı", "supply-return spread"), "K", 5, 1, 20, 1, 1),
        In("below", "", ("altındaki mekân", "space below"), "", 2, choices=BELOW),
        In("tu", "θ_u", ("altındaki mekân sıcaklığı", "temperature below"), "°C", 10, -30, 30, 1, 1),
        In("dins", "d_y", ("alt yalıtım kalınlığı", "insulation thickness below"), "mm", 40, 0, 300, 0, 5),
        In("lamins", "λ_y", ("yalıtım ısıl iletkenliği", "insulation conductivity"), "W/m·K", 0.035, 0.01, 1, 3, 0.005),
        In("lc", "l_b", ("kollektöre uzaklık (tek yön)", "distance to manifold (one way)"), "m", 4, 0, 40, 1, 1),
    ],
    outputs=[
        Out("q", "q", ("gereken ısı akısı", "required heat flux"), "W/m²", "Φ / A_F"),
        Out("qG", "q_G", ("yüzey sınırındaki akı", "flux at the surface limit"), "W/m²", "8,92·(θ_F,max − θ_i)^1,1"),
        Out("tF", "θ_F,m", ("ortalama yüzey sıcaklığı", "mean surface temperature"), "°C", "θ_i + (q / 8,92)^(1/1,1)"),
        Out("KH", "K_H", ("eşdeğer ısı geçiş katsayısı", "equivalent heat transmission"), "W/m²K",
            "6,7·a_B·a_T^m_T·a_u^m_u·a_D^m_D"),
        Out("dH", "Δθ_H", ("gereken ısıtma suyu sıcaklık farkı", "required heating medium excess temperature"), "K",
            "q / K_H"),
        Out("tR", "θ_R", ("dönüş suyu sıcaklığı", "return temperature"), "°C", "θ_i + σ / (e^(σ/Δθ_H) − 1)"),
        Out("tV", "θ_V", ("gidiş suyu sıcaklığı", "supply temperature"), "°C", "θ_R + σ"),
        Out("Ru", "R_u", ("aşağı ısıl direnç", "downward resistance"), "m²K/W", "d_y/λ_y + 0,17"),
        Out("qu", "q_u", ("aşağı doğru ısı kaybı", "downward heat loss"), "W/m²", "(R_o·q + θ_i − θ_u) / R_u"),
        Out("Qt", "Φ_top", ("devrelerin toplam gücü", "total circuit output"), "W", "(q + q_u)·A_F"),
        Out("m", "ṁ", ("toplam su debisi", "total water flow"), "kg/h", "Φ_top / (c·σ)"),
        Out("nc", "n_d", ("devre sayısı", "number of circuits"), ""),
        Out("Lc", "L_d", ("devre başına boru boyu", "pipe length per circuit"), "m", "A_F/(T·n_d) + 2·l_b"),
        Out("L", "L", ("toplam boru boyu", "total pipe length"), "m"),
        Out("vel", "w", ("borudaki su hızı", "water velocity in pipe"), "m/s"),
    ],
    fn=_floor,
    refs=("TS EN 1264-2 Döşemeden ısıtma: ısıl çıkışın hesaplanması (A tipi, Ek A çizelgeleri, temel karakteristik)",
          "TS EN 1264-3 Boyutlandırma (yüzey sıcaklığı sınırları 29 / 33 / 35 °C, ısıtma suyu sıcaklığı)",
          "TS EN 1264-4 Montaj (alt yalıtım ısıl direnci R_u en küçük değerleri)"),
)


# ================================================================ sirkülasyon pompası ve genleşme tankı
PIPE_MATS = ((0.045, ("siyah çelik boru (ε = 0,045 mm)", "black steel (ε = 0.045 mm)")),
             (0.15, ("galvaniz çelik (ε = 0,15 mm)", "galvanised steel (ε = 0.15 mm)")),
             (0.0015, ("bakır (ε = 0,0015 mm)", "copper (ε = 0.0015 mm)")),
             (0.007, ("PPR / PE-X / çok katmanlı (ε = 0,007 mm)", "PPR / PE-X / multilayer (ε = 0.007 mm)")))
# DN → iç çap mm (TS EN 10255 orta seri)
DN_ID = ((15, 16.1), (20, 21.7), (25, 27.3), (32, 36.0), (40, 41.9), (50, 53.1), (65, 68.9), (80, 80.9), (100, 105.3),
         (125, 129.7), (150, 155.1))
DN_CHOICES = ((0, ("kendiliğinden (hız ve R sınırı)", "automatic (velocity and R limits)")),) + tuple(
    (dn, f"DN {dn} · d_i = {str(d).replace('.', ',')} mm") for dn, d in DN_ID)
EMITTERS = ((0, ("elle (su hacmi)", "manual (water volume)")), (1, ("panel radyatör (≈ 10 L/kW)", "panel radiators (≈ 10 L/kW)")),
            (2, ("döküm / dilimli radyatör (≈ 14 L/kW)", "cast iron / sectional (≈ 14 L/kW)")),
            (3, ("yerden ısıtma (≈ 20 L/kW)", "underfloor heating (≈ 20 L/kW)")))
L_PER_KW = {1: 10, 2: 14, 3: 20}
# ıslak rotorlu sirkülasyon pompaları (temsili seri, ad = DN-H₀ dm): H₀ m, Q_max m³/h, en iyi verim
PUMPS = (("25-40", 4, 3.0, 0.30), ("25-60", 6, 3.8, 0.32), ("32-60", 6, 7.0, 0.38), ("32-80", 8, 9.0, 0.40),
         ("32-120", 12, 10.0, 0.42), ("40-80", 8, 14.0, 0.45), ("40-120", 12, 16.0, 0.47), ("50-120", 12, 28.0, 0.52),
         ("65-120", 12, 42.0, 0.56), ("80-120", 12, 60.0, 0.58), ("100-120", 12, 90.0, 0.60))
TANKS = (8, 12, 18, 25, 35, 50, 80, 100, 140, 200, 300, 400, 500, 600, 800, 1000, 1500, 2000, 3000, 5000)


def friction(Re, eD):
    """Darcy sürtünme katsayısı: laminerde 64/Re, türbülansta Swamee–Jain (Colebrook'a ±%1)."""
    if Re < 2300:
        return 64 / Re
    return 0.25 / math.log10(eD / 3.7 + 5.74 / Re ** 0.9) ** 2


def pump_head(p, Q):
    return p[1] * (1 - (Q / p[2]) ** 2)


def _pipe_r(Vs, d, eps, rho, mu):
    A = math.pi * d * d / 4
    w = Vs / A
    Re = rho * w * d / mu
    f = friction(Re, eps / d)
    return w, Re, f, f / d * rho * w * w / 2


def _pump(v):
    Q, dT, TV = v["Q"] * 1000, v["dT"], v["TV"]
    _req(Q > 0 and dT > 0, "Isı yükü ve sıcaklık farkı sıfırdan büyük olmalı", "Heat load and spread must be positive")
    _req(dT < TV - 5, "Sıcaklık farkı gidiş sıcaklığına göre çok büyük", "Spread too large for the supply temperature")
    _req(TV <= 110, "Gidiş sıcaklığı 110 °C'yi aşamaz (EN 12828 sıcak su tesisatı)",
         "Supply temperature cannot exceed 110 °C (EN 12828 hot water systems)")
    Tm = TV - dT / 2
    pr = HT.props(2, Tm)
    rho, cp, mu = pr["rho"], pr["cp"], pr["mu"]
    m = Q / (cp * dT)
    Vs = m / rho
    eps = v["mat"] / 1000
    dn = round(v["dn"])
    if dn == 0:
        _req(v["vmax"] > 0 and v["Rmax"] > 0, "Hız ve R sınırı sıfırdan büyük olmalı", "Velocity and R limits must be positive")
        sel = DN_ID[-1]
        for dn_, di in DN_ID:
            w, _Re, _f, R = _pipe_r(Vs, di / 1000, eps, rho, mu)
            if w <= v["vmax"] and R <= v["Rmax"]:
                sel = (dn_, di)
                break
        dn, di = sel
    else:
        di = dict(DN_ID)[dn]
    d = di / 1000
    w, Re, f, R = _pipe_r(Vs, d, eps, rho, mu)
    dpf = R * v["L"] / 1000
    dpl = v["K"] * rho * w * w / 2 / 1000
    dpc = v["dpb"] + v["dpv"]
    dp = dpf + dpl + dpc
    H = dp * 1000 / (rho * G)
    Vh = Vs * 3600
    pump = next((p for p in PUMPS if Vh <= 0.85 * p[2] and pump_head(p, Vh) >= H), None)
    wet = pump is not None
    if not wet:                  # seride yok: tasarım noktasından geçen kuru rotorlu (in-line) pompa eğrisi
        pump = ("in-line", H / 0.75, 2 * Vh, 0.60)
    k = H / Vh ** 2
    Qop = math.sqrt(pump[1] / (k + pump[1] / pump[2] ** 2))
    Hop = k * Qop ** 2
    x = Qop / pump[2]
    eta = max(0.05, pump[3] * 4 * x * (1 - x))
    P1 = rho * G * Qop / 3600 * Hop / eta
    # genleşme tankı (EN 12828)
    em = round(v["emit"])
    VA = v["VA"] if em == 0 else L_PER_KW[em] * v["Q"]
    _req(VA > 0, "Tesisat su hacmi sıfırdan büyük olmalı", "System water volume must be positive")
    e = HT.props(2, 10)["rho"] / HT.props(2, TV)["rho"] - 1
    Ve = e * VA
    Vwr = max(0.005 * VA, 3.0)
    p0 = 1000 * G * v["Hst"] / 1e5 + 0.2
    pe = v["psv"] - 0.5 if v["psv"] <= 5 else 0.9 * v["psv"]
    _req(pe > p0 + 0.2, "Emniyet ventili basıncı ön basınca göre çok düşük (statik yükseklik büyük)",
         "Safety valve setting too low for the pre-pressure (static height too large)")
    Vn = (Ve + Vwr) * (pe + 1) / (pe - p0)
    return {"m": m * 3600, "Vh": Vh, "DN": dn, "di": di, "w": w, "Re": Re, "f": f, "R": R, "dpf": dpf, "dpl": dpl,
            "dpc": dpc, "dp": dp, "H": H, "pump": (f"sirkülasyon pompası {pump[0]}", f"circulator {pump[0]}") if wet else
            (f"kuru rotorlu (in-line) pompa, {fmt(Vh)} m³/h · {fmt(H)} m", f"dry-rotor (in-line) pump, {fmt(Vh, False)} m³/h · "
             f"{fmt(H, False)} m"), "wet": wet,
            "Hp": pump_head(pump, Vh), "Qop": Qop, "Hop": Hop, "eta": eta * 100, "P1": P1, "VA": VA, "e": e * 100,
            "Ve": Ve, "Vwr": Vwr, "p0": p0, "pe": pe, "Vn": Vn, "Vstd": _pick(TANKS, Vn), "pdata": pump, "rho": rho}


PUMP = Calc(
    id="circ_pump", module="hvac",
    name=("Isıtma tesisatı pompası ve genleşme tankı", "Heating circulator and expansion vessel"),
    desc=("Isı yükü ve gidiş-dönüş farkından su debisi; en uzun devrede boru çapı seçimi (hız ve birim sürtünme kaybı R "
          "sınırı), sürtünme ve yerel kayıplar, kazan ve vana / cihaz dirençleriyle pompa basma yüksekliği. Islak rotorlu "
          "sirkülasyon pompası serisinden seçim, çalışma noktası (pompa ve tesisat eğrisi kesişimi), elektrik gücü. "
          "EN 12828'e göre kapalı membranlı genleşme tankı: genleşme hacmi, su contası, ön ve son basınç, anma hacmi.",
          "Water flow from heat load and spread; pipe size on the longest circuit (velocity and unit friction loss R "
          "limits), friction and minor losses, boiler and valve resistances give the pump head. Selection from a "
          "wet-rotor circulator series, operating point (pump and system curve intersection), electrical power. Closed "
          "membrane expansion vessel per EN 12828: expansion volume, water reserve, pre and final pressure, nominal volume."),
    inputs=[
        In("Q", "Φ", ("ısı yükü", "heat load"), "kW", 25, 0.5, 5000, 1, 1),
        In("dT", "ΔT", ("gidiş-dönüş farkı", "supply-return spread"), "K", 20, 2, 60, 0, 5),
        In("TV", "T_g", ("gidiş suyu sıcaklığı", "supply temperature"), "°C", 70, 30, 110, 0, 5),
        In("L", "L", ("en uzun devre boyu (gidiş + dönüş)", "longest circuit length (supply + return)"), "m", 60, 1, 5000, 0, 5),
        In("mat", "ε", ("boru malzemesi", "pipe material"), "mm", 0.045, choices=PIPE_MATS),
        In("dn", "", ("boru çapı", "pipe size"), "", 0, choices=DN_CHOICES),
        In("vmax", "w_max", ("hız sınırı", "velocity limit"), "m/s", 1.0, 0.1, 3, 2, 0.1, show=lambda v: round(v["dn"]) == 0),
        In("Rmax", "R_max", ("birim sürtünme kaybı sınırı", "unit friction loss limit"), "Pa/m", 150, 10, 1000, 0, 10,
           show=lambda v: round(v["dn"]) == 0),
        In("K", "ΣK", ("yerel kayıp katsayıları toplamı", "sum of minor loss coefficients"), "", 20, 0, 500, 1, 1),
        In("dpb", "Δp_K", ("kazan / ısı değiştirici direnci", "boiler / heat exchanger resistance"), "kPa", 8, 0, 200, 1, 1),
        In("dpv", "Δp_V", ("vana ve cihaz dirençleri (termostatik vana…)", "valve and device resistances (TRV…)"), "kPa",
           10, 0, 200, 1, 1),
        In("emit", "", ("ısıtıcılar (su hacmi tahmini)", "emitters (water volume estimate)"), "", 1, choices=EMITTERS),
        In("VA", "V_A", ("tesisat su hacmi", "system water volume"), "L", 250, 1, 1e6, 0, 10,
           show=lambda v: round(v["emit"]) == 0),
        In("Hst", "H_st", ("statik yükseklik (tank üstündeki su sütunu)", "static height above vessel"), "m", 10, 0, 100, 1, 1),
        In("psv", "p_SV", ("emniyet ventili açma basıncı", "safety valve setting"), "bar", 3, 1.5, 16, 1, 0.5),
    ],
    outputs=[
        Out("m", "ṁ", ("su debisi", "water mass flow"), "kg/h", "Φ / (c_p·ΔT)"),
        Out("Vh", "V̇", ("hacimsel debi", "volume flow"), "m³/h", "ṁ / ρ"),
        Out("DN", "DN", ("seçilen boru çapı", "selected pipe size"), ""),
        Out("di", "d_i", ("iç çap", "inner diameter"), "mm"),
        Out("w", "w", ("su hızı", "water velocity"), "m/s", "4V̇ / (π·d_i²)"),
        Out("Re", "Re", ("Reynolds sayısı", "Reynolds number"), "", "ρ·w·d_i / μ"),
        Out("f", "f", ("sürtünme katsayısı (Darcy)", "friction factor (Darcy)"), "", "Swamee–Jain"),
        Out("R", "R", ("birim sürtünme kaybı", "unit friction loss"), "Pa/m", "f/d_i·ρw²/2"),
        Out("dpf", "Δp_s", ("sürtünme kaybı", "friction loss"), "kPa", "R·L"),
        Out("dpl", "Δp_y", ("yerel kayıplar", "minor losses"), "kPa", "ΣK·ρw²/2"),
        Out("dpc", "Δp_c", ("kazan ve vana dirençleri", "boiler and valve resistances"), "kPa", "Δp_K + Δp_V"),
        Out("dp", "Δp", ("toplam basınç kaybı", "total pressure loss"), "kPa", "Δp_s + Δp_y + Δp_c"),
        Out("H", "H", ("gereken basma yüksekliği", "required pump head"), "m", "Δp / (ρ·g)"),
        Out("pump", "", ("seçilen pompa", "selected pump"), ""),
        Out("Hp", "H_p", ("pompanın tasarım debisindeki basması", "pump head at design flow"), "m", "H_0·(1 − (V̇/V̇_max)²)"),
        Out("Qop", "V̇_ç", ("çalışma noktası debisi", "operating point flow"), "m³/h", "pompa = tesisat eğrisi"),
        Out("Hop", "H_ç", ("çalışma noktası basması", "operating point head"), "m"),
        Out("eta", "η_p", ("pompa toplam verimi", "pump overall efficiency"), "%"),
        Out("P1", "P_1", ("elektrik gücü", "electrical input"), "W", "ρ·g·V̇_ç·H_ç / η_p"),
        Out("VA", "V_A", ("tesisat su hacmi", "system water volume"), "L"),
        Out("e", "e", ("genleşme katsayısı (10 °C'den)", "expansion coefficient (from 10 °C)"), "%", "ρ_10 / ρ_g − 1"),
        Out("Ve", "V_e", ("genleşme hacmi", "expansion volume"), "L", "e·V_A"),
        Out("Vwr", "V_WR", ("su contası", "water reserve"), "L", "max(0,005·V_A, 3 L)"),
        Out("p0", "p_0", ("ön basınç", "pre-pressure"), "bar", "ρ·g·H_st + 0,2"),
        Out("pe", "p_e", ("son basınç", "final pressure"), "bar", "p_SV − 0,5"),
        Out("Vn", "V_n", ("gereken tank hacmi", "required vessel volume"), "L", "(V_e + V_WR)·(p_e + 1)/(p_e − p_0)"),
        Out("Vstd", "V_seç", ("seçilecek tank", "vessel to select"), "L"),
    ],
    fn=_pump,
    refs=("TS EN 12828 Binalarda ısıtma sistemleri: su ısıtmalı sistemlerin tasarımı (genleşme kabı, Ek D)",
          "Recknagel, Sprenger, Schramek: Isıtma ve Klima Tekniği, boru ağı hesabı ve pompa seçimi",
          "TS EN 10255 Çelik borular (orta seri iç çaplar); Swamee–Jain sürtünme bağıntısı",
          "Pompa serisi temsili (ıslak rotorlu sirkülasyon pompaları, H = H₀·(1 − (V̇/V̇_max)²))"),
)


# ================================================================ ısı pompası
HP_MODES = ((1, ("hava kaynaklı (havadan suya)", "air source (air to water)")),
            (2, ("toprak kaynaklı (sondaj, salamura)", "ground source (borehole, brine)")))
CLIMATES = ((1, ("EN 14825 ortalama iklim (T_t = −10 °C)", "EN 14825 average climate (T_d = −10 °C)")),
            (2, ("EN 14825 sıcak iklim (T_t = +2 °C)", "EN 14825 warmer climate (T_d = +2 °C)")))
# EN 14825 bin saatleri: (T_j °C, saat)
BINS = {
    1: ((-10, 1), (-9, 25), (-8, 23), (-7, 24), (-6, 27), (-5, 68), (-4, 91), (-3, 89), (-2, 165), (-1, 173), (0, 240),
        (1, 280), (2, 320), (3, 357), (4, 356), (5, 303), (6, 330), (7, 326), (8, 348), (9, 335), (10, 315), (11, 215),
        (12, 169), (13, 151), (14, 105), (15, 74)),
    2: ((2, 3), (3, 22), (4, 63), (5, 63), (6, 175), (7, 162), (8, 259), (9, 360), (10, 428), (11, 430), (12, 503),
        (13, 444), (14, 384), (15, 294)),
}
T_DES = {1: -10.0, 2: 2.0}
CAP_SLOPE = 0.03                  # hava kaynaklıda kapasitenin dış sıcaklıkla değişimi, 1/K (A7'ye göre, temsili)


def hp_point(v, Tj, plr):
    """Bin noktası: (COP, kapasite kW, gidiş sıcaklığı °C)."""
    air = round(v["mode"]) == 1
    Tsink = 20 + (v["Tsd"] - 20) * max(plr, 0.0) ** (1 / 1.3)     # dış hava kompanzasyonu (ısıtıcı üssü 1,3)
    Tsrc = Tj if air else v["Ts"]
    Th, Tc = Tsink + v["dTc"] + K0, Tsrc - v["dTe"] + K0
    cop = max(1.0, v["eta"] * Th / (Th - Tc)) if Th > Tc else 99.0
    cap = v["Qr"] * max(0.2, 1 + CAP_SLOPE * (Tj - 7)) if air else v["Qr"]
    return cop, cap, Tsink


def _hp(v):
    Qd, Qr = v["Qd"], v["Qr"]
    _req(Qd > 0 and Qr > 0, "Isı yükü ve ısı pompası gücü sıfırdan büyük olmalı", "Heat load and heat pump output must be positive")
    _req(0 < v["eta"] <= 0.8, "Verim oranı 0 ile 0,8 arasında olmalı", "Efficiency ratio must be between 0 and 0.8")
    _req(v["Tsd"] > 25, "Tasarım gidiş sıcaklığı 25 °C'den büyük olmalı", "Design flow temperature must exceed 25 °C")
    air = round(v["mode"]) == 1
    cl = round(v["clim"])
    Td = T_DES[cl]
    th_d = v["Tsd"] + v["dTc"] + K0
    tc_d = (Td if air else v["Ts"]) - v["dTe"] + K0
    _req(th_d > tc_d, "Kaynak sıcaklığı yoğuşma sıcaklığından küçük olmalı", "Source must be colder than condensing")
    copc = th_d / (th_d - tc_d)
    copd, capd, _ = hp_point(v, Td, 1.0)
    # anma noktası A7/W35 (hava) ya da B0/W35 (toprak)
    th_r = 35 + v["dTc"] + K0
    tc_r = (7.0 if air else 0.0) - v["dTe"] + K0
    copr = v["eta"] * th_r / (th_r - tc_r)
    # iki değerlilik noktası
    a = Qd / (16 - Td)
    if air:
        Tb = (a * 16 - Qr * (1 - 7 * CAP_SLOPE)) / (a + Qr * CAP_SLOPE)
    else:
        Tb = 16 - Qr / a
    E = Wel = Eb = 0.0
    for Tj, h in BINS[cl]:
        plr = (16 - Tj) / (16 - Td)
        load = Qd * plr
        cop, cap, _ = hp_point(v, Tj, plr)
        php = min(load, cap)
        E += load * h
        Eb += (load - php) * h
        Wel += (php / cop + (load - php)) * h
    scop = E / Wel
    Chp = Wel * v["pel"]
    Cgas = E / v["etab"] / v["Hs"] * v["pgas"]
    save = Cgas - Chp
    # soğutma: aynı kompresör gücü, EER = η·T_c/(T_h − T_c)
    th_c = v["Tco"] + (10.0 if air else 5.0) + K0
    tc_c = v["Tch"] - 5.0 + K0
    _req(th_c > tc_c, "Soğutmada ısı atılan ortam soğuk sudan sıcak olmalı", "Heat rejection must be warmer than chilled water")
    eer = v["eta"] * tc_c / (th_c - tc_c)
    Qc = Qr / copr * eer
    return {"copc": copc, "copd": copd, "copr": copr, "capd": capd,
            "Tb": Tb if Tb > Td else ("tek değerli: T_t'de bile yükü karşılar", "monovalent: covers the load even at T_d"),
            "scop": scop, "E": E, "Wel": Wel, "back": Eb / E * 100, "Chp": Chp, "Cgas": Cgas, "save": save,
            "pb": v["inv"] / save if save > 0 else ("geri ödemez (işletme pahalı)", "no payback (higher running cost)"),
            "eer": eer, "Qc": Qc, "Td": Td, "Tbn": Tb}


HEAT_PUMP = Calc(
    id="heat_pump", module="hvac",
    name=("Isı pompası: COP, SCOP ve maliyet", "Heat pump: COP, SCOP and cost"),
    desc=("Isı pompasının ısıtma tesir katsayısı COP = η_C·T_y/(T_y − T_b) (Carnot × verim oranı; yoğuşma ve buharlaşma "
          "sıcaklıkları ısı değiştirici yaklaşma farklarıyla). Hava kaynaklıda kapasite dış sıcaklıkla düşer; iki değerlilik "
          "noktasının altında eksik yükü elektrikli ısıtıcı karşılar. EN 14825 bin yöntemiyle (dış hava kompanzasyonlu "
          "gidiş sıcaklığıyla) mevsimsel SCOP, yıllık ısı ve elektrik, yoğuşmalı doğalgaz kazanıyla yıllık maliyet "
          "karşılaştırması ve geri ödeme; aynı kompresörle soğutma kapasitesi ve EER.",
          "Heating coefficient of performance COP = η_C·T_h/(T_h − T_c) (Carnot × efficiency ratio; condensing and "
          "evaporating temperatures from heat exchanger approaches). Air-source capacity falls with outdoor temperature; "
          "below the bivalent point an electric heater covers the deficit. Seasonal SCOP by the EN 14825 bin method "
          "(weather-compensated flow temperature), annual heat and electricity, annual cost against a condensing gas "
          "boiler and payback; cooling capacity and EER with the same compressor."),
    inputs=[
        In("mode", "", ("ısı kaynağı", "heat source"), "", 1, choices=HP_MODES),
        In("Qd", "Φ_HL", ("binanın tasarım ısı yükü", "building design heat load"), "kW", 10, 0.5, 2000, 1, 1),
        In("clim", "", ("iklim (bin saatleri)", "climate (bin hours)"), "", 1, choices=CLIMATES),
        In("Ts", "T_k", ("salamura (toprak) sıcaklığı", "brine (ground) temperature"), "°C", 0, -10, 20, 1, 1,
           show=lambda v: round(v["mode"]) == 2),
        In("Qr", "Q_IP", ("ısı pompası anma gücü (A7/W35 ya da B0/W35)", "heat pump rated output (A7/W35 or B0/W35)"),
           "kW", 12, 0.5, 2000, 1, 1),
        In("Tsd", "T_g,t", ("tasarım gidiş sıcaklığı", "design flow temperature"), "°C", 35, 26, 75, 0, 5),
        In("dTc", "ΔT_y", ("yoğuşturucu yaklaşma farkı", "condenser approach"), "K", 5, 0, 20, 1, 1),
        In("dTe", "ΔT_b", ("buharlaştırıcı yaklaşma farkı", "evaporator approach"), "K", 8, 0, 20, 1, 1),
        In("eta", "η_C", ("verim oranı (Carnot'a göre)", "efficiency ratio (to Carnot)"), "", 0.55, 0.1, 0.8, 2, 0.05),
        In("Tco", "T_dış,s", ("soğutmada dış hava / toprak sıcaklığı", "outdoor / ground temperature in cooling"), "°C",
           35, 5, 50, 0, 1),
        In("Tch", "T_ss", ("soğutma suyu gidiş sıcaklığı", "chilled water supply"), "°C", 18, 5, 25, 0, 1),
        In("pel", "c_el", ("elektrik fiyatı", "electricity price"), "TL/kWh", 3.0, 0, 1000, 2, 0.1),
        In("pgas", "c_gaz", ("doğalgaz fiyatı", "natural gas price"), "TL/m³", 12, 0, 1000, 2, 0.5),
        In("Hs", "H_s", ("doğalgaz üst ısıl değeri", "gas gross calorific value"), "kWh/m³", 10.64, 5, 15, 2, 0.1),
        In("etab", "η_K", ("kazan mevsimsel verimi (H_s)", "boiler seasonal efficiency (H_s)"), "", 0.92, 0.5, 1.1, 2, 0.01),
        In("inv", "I", ("ek yatırım (ısı pompası − kazan)", "extra investment (heat pump − boiler)"), "TL", 200000, 0, 1e9,
           0, 10000),
    ],
    outputs=[
        Out("copc", "COP_C", ("Carnot COP (tasarım noktası)", "Carnot COP (design point)"), "", "T_y / (T_y − T_b)"),
        Out("copd", "COP_t", ("tasarım noktasında COP", "COP at design point"), "", "η_C·COP_C"),
        Out("copr", "COP_A", ("anma noktasında COP (W35)", "rated COP (W35)"), ""),
        Out("capd", "Q_t", ("tasarım noktasında ısıtma kapasitesi", "heating capacity at design point"), "kW"),
        Out("Tb", "T_iv", ("iki değerlilik noktası", "bivalent point"), "°C", "Φ(T) = Q_IP(T)"),
        Out("scop", "SCOP", ("mevsimsel performans katsayısı", "seasonal coefficient of performance"), "",
            "Σ Φ_j·h_j / Σ W_j·h_j"),
        Out("E", "Q_yıl", ("yıllık ısı ihtiyacı", "annual heat demand"), "kWh", "Σ Φ_HL·(16 − T_j)/(16 − T_t)·h_j"),
        Out("Wel", "W_yıl", ("yıllık elektrik tüketimi", "annual electricity"), "kWh", "Q_yıl / SCOP"),
        Out("back", "", ("elektrikli ısıtıcı payı", "backup heater share"), "%"),
        Out("Chp", "C_IP", ("ısı pompası yıllık işletme gideri", "heat pump annual running cost"), "TL", "W_yıl·c_el"),
        Out("Cgas", "C_K", ("doğalgaz kazanı yıllık gideri", "gas boiler annual cost"), "TL", "Q_yıl / (η_K·H_s)·c_gaz"),
        Out("save", "ΔC", ("yıllık tasarruf", "annual saving"), "TL", "C_K − C_IP"),
        Out("pb", "t_g", ("basit geri ödeme süresi", "simple payback"), "yıl", "I / ΔC"),
        Out("eer", "EER", ("soğutma etkinlik oranı", "cooling energy efficiency ratio"), "", "η_C·T_b / (T_y − T_b)"),
        Out("Qc", "Q_s", ("soğutma kapasitesi", "cooling capacity"), "kW", "(Q_IP / COP_A)·EER"),
    ],
    fn=_hp,
    refs=("TS EN 14825 Isı pompaları: kısmi yükte deney ve mevsimsel performans (bin saatleri, ortalama / sıcak iklim)",
          "TS EN 14511 Isı pompaları: anma koşulları (A7/W35, B0/W35)",
          "Çengel & Boles, Termodinamik: ters Carnot çevrimi, COP",
          "VDI 4650-1 Isı pompalarının mevsimsel performans faktörü (basit yöntem)"),
)


# ================================================================ güneşli su ısıtıcı
# il: (ad, enlem °, aylık ortalama günlük yatay küresel ışınım kWh/m²·gün, aylık ortalama sıcaklık °C) — temsili
# (PVGIS / MGM uzun yıllar ortalamalarına yakın)
SOLAR_CITIES = [
    ("Ankara", 39.9, (1.9, 2.8, 4.0, 5.0, 6.2, 7.0, 7.2, 6.4, 5.2, 3.6, 2.3, 1.7),
     (0.0, 1.5, 6.0, 11.0, 16.0, 20.0, 23.5, 23.5, 19.0, 13.0, 7.0, 2.0)),
    ("Antalya", 36.9, (2.6, 3.4, 4.6, 5.7, 7.0, 7.8, 7.8, 7.1, 6.0, 4.4, 3.0, 2.3),
     (10.0, 11.0, 13.0, 16.5, 21.0, 25.5, 28.5, 28.5, 25.0, 20.0, 15.0, 11.5)),
    ("Diyarbakır", 37.9, (2.3, 3.1, 4.3, 5.4, 6.8, 7.8, 7.7, 7.0, 5.9, 4.1, 2.8, 2.1),
     (2.0, 4.0, 9.0, 14.0, 19.5, 26.5, 31.0, 30.5, 25.0, 17.0, 9.5, 4.0)),
    ("Erzurum", 39.9, (2.2, 3.1, 4.3, 5.1, 6.0, 6.9, 7.0, 6.4, 5.3, 3.7, 2.4, 1.8),
     (-10.0, -8.5, -3.0, 5.5, 10.5, 15.0, 19.5, 19.5, 14.5, 7.5, 0.5, -6.5)),
    ("İstanbul", 41.0, (1.5, 2.2, 3.3, 4.5, 5.8, 6.6, 6.7, 5.9, 4.6, 3.0, 1.9, 1.3),
     (6.0, 6.0, 8.0, 12.0, 17.0, 21.5, 24.0, 24.0, 20.5, 16.0, 11.5, 8.0)),
    ("İzmir", 38.4, (2.2, 3.0, 4.3, 5.4, 6.7, 7.6, 7.7, 7.0, 5.7, 4.0, 2.6, 1.9),
     (9.0, 9.5, 12.0, 16.0, 21.0, 25.5, 28.0, 27.5, 23.5, 18.5, 14.0, 10.5)),
]
SCITY_CHOICES = tuple((i + 1, c[0]) for i, c in enumerate(SOLAR_CITIES))
# kolektör: (ad, η₀, a₁ W/m²K, a₂ W/m²K², IAM)
COLLECTORS = {1: (("düz, seçici yüzeyli", "flat plate, selective"), 0.78, 3.5, 0.015, 0.94),
              2: (("düz, siyah boyalı", "flat plate, black paint"), 0.70, 6.0, 0.025, 0.94),
              3: (("vakum tüplü", "evacuated tube"), 0.68, 1.4, 0.006, 0.97)}
COLL_CHOICES = ((0, ("elle (η₀, a₁, a₂)", "manual (η₀, a₁, a₂)")),) + tuple((k, COLLECTORS[k][0]) for k in COLLECTORS)
SIZE_MODES = ((1, ("hedef güneş katkı oranından alan", "area from target solar fraction")),
              (2, ("kolektör sayısı belli", "number of collectors given")))
STORES = (100, 120, 150, 200, 300, 400, 500, 750, 1000, 1500, 2000, 3000, 4000, 5000)
DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
NDAY = (17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344)        # Duffie–Beckman önerilen ortalama günler
CW = 1.163                       # suyun özgül ısısı, Wh/(L·K)
GSC = 1367.0
ETA_LOOP = 0.9                   # EN 15316-4-3: devre (ısı değiştirici) verimi
RHO_G = 0.2                      # zemin yansıtma oranı


def coll(v):
    k = round(v["coll"])
    if k == 0:
        return v["eta0"], v["a1"], v["a2"], 0.94
    c = COLLECTORS[k]
    return c[1], c[2], c[3], c[4]


def coll_eta(eta0, a1, a2, x, G_=800.0):
    """EN ISO 9806 verim eğrisi: η = η₀ − a₁·ΔT/G − a₂·ΔT²/G."""
    return eta0 - a1 * x / G_ - a2 * x * x / G_


def _rb(ph, dec, ws, b, g):
    """Doğrudan ışınım oranı R_b: cos θ = A + B·cos ω + C·sin ω'nın güneşin hem ufkun hem yüzeyin önünde olduğu
    saat açıları aralığında tam integrali / yatay yüzeyinki (her yön ve eğim için)."""
    A = math.sin(dec) * (math.sin(ph) * math.cos(b) - math.cos(ph) * math.sin(b) * math.cos(g))
    Bc = math.cos(dec) * (math.cos(ph) * math.cos(b) + math.sin(ph) * math.sin(b) * math.cos(g))
    C = math.cos(dec) * math.sin(b) * math.sin(g)
    R = math.hypot(Bc, C)
    if R < 1e-12 or A >= R:
        spans = [(-ws, ws)] if A > 0 or R >= 1e-12 else []
    elif A <= -R:
        spans = []
    else:
        c0, half = math.atan2(C, Bc), math.acos(-A / R)
        spans = []
        for k in (-1, 0, 1):
            lo, hi = max(c0 - half + 2 * math.pi * k, -ws), min(c0 + half + 2 * math.pi * k, ws)
            if hi > lo:
                spans.append((lo, hi))
    num = sum(A * (w2 - w1) + Bc * (math.sin(w2) - math.sin(w1)) - C * (math.cos(w2) - math.cos(w1)) for w1, w2 in spans)
    den = 2 * (math.cos(ph) * math.cos(dec) * math.sin(ws) + ws * math.sin(ph) * math.sin(dec))
    return max(num, 0.0) / den if den > 0 else 0.0


def _sun_month(lat, H, n, tilt, azim):
    """Eğik yüzeye aylık ortalama günlük ışınım (Liu–Jordan izotrop, Erbs dağınık oranı), kWh/m²·gün."""
    ph, b, g = math.radians(lat), math.radians(tilt), math.radians(azim)
    dec = math.radians(23.45 * math.sin(math.radians(360 * (284 + n) / 365)))
    ws = math.acos(max(-1.0, min(1.0, -math.tan(ph) * math.tan(dec))))
    H0 = (24 * 3600 * GSC / math.pi * (1 + 0.033 * math.cos(math.radians(360 * n / 365)))
          * (math.cos(ph) * math.cos(dec) * math.sin(ws) + ws * math.sin(ph) * math.sin(dec))) / 3.6e6
    KT = min(max(H / H0, 0.05), 0.85)
    if math.degrees(ws) <= 81.4:
        fd = 1.391 - 3.560 * KT + 4.189 * KT ** 2 - 2.137 * KT ** 3
    else:
        fd = 1.311 - 3.022 * KT + 3.427 * KT ** 2 - 1.821 * KT ** 3
    Rb = _rb(ph, dec, ws, b, g)
    Hd = fd * H
    return (H - Hd) * Rb + Hd * (1 + math.cos(b)) / 2 + H * RHO_G * (1 - math.cos(b)) / 2


def fchart(X, Y):
    """f-chart (Klein, Beckman, Duffie) / EN 15316-4-3 aylık güneş katkı oranı."""
    X, Y = min(max(X, 0.0), 18.0), min(max(Y, 0.0), 3.0)
    f = 1.029 * Y - 0.065 * X - 0.245 * Y * Y + 0.0018 * X * X + 0.0215 * Y ** 3
    return min(max(f, 0.0), 1.0)


def solar_months(v, A, Vs):
    """Aylık [(yük kWh, güneş kWh, H_T kWh/m²·gün, T_a, f)]."""
    c = SOLAR_CITIES[round(v["city"]) - 1]
    eta0, a1, a2, iam = coll(v)
    Ul = a1 + 40 * a2 + (5 + 0.5 * A) / A
    fst = (75 * A / Vs) ** 0.25
    Tw, Tcw = v["Tw"], v["Tcw"]
    out = []
    for m in range(12):
        Ht = _sun_month(c[1], c[2][m], NDAY[m], v["tilt"], v["azim"])
        Ta = c[3][m]
        L = v["np"] * v["vp"] * CW * (Tw - Tcw) * DAYS[m] / 1000
        Tref = 11.6 + 1.18 * Tw + 3.86 * Tcw - 1.32 * Ta
        X = A * Ul * ETA_LOOP * (Tref - Ta) * fst * 24 * DAYS[m] / 1000 / L
        Y = A * iam * eta0 * ETA_LOOP * Ht * DAYS[m] / L
        f = fchart(X, Y)
        out.append((L, f * L, Ht, Ta, f))
    return out


def _annual_f(v, A, Vs):
    ms = solar_months(v, A, Vs)
    return sum(x[1] for x in ms) / sum(x[0] for x in ms), ms


def annual_Ht(v, tilt):
    c = SOLAR_CITIES[round(v["city"]) - 1]
    return sum(_sun_month(c[1], c[2][m], NDAY[m], tilt, v["azim"]) * DAYS[m] for m in range(12))


def _solar(v):
    _req(v["np"] > 0 and v["vp"] > 0, "Kişi sayısı ve tüketim sıfırdan büyük olmalı", "People and consumption must be positive")
    _req(v["Tw"] > v["Tcw"] + 5, "Sıcak su sıcaklığı şebeke suyundan en az 5 K büyük olmalı",
         "Hot water must be at least 5 K above mains water")
    _req(0 <= v["tilt"] <= 90 and -180 <= v["azim"] <= 180, "Eğim 0–90°, yön −180…180° olmalı",
         "Tilt 0–90°, azimuth −180…180° required")
    eta0, a1, a2, _iam = coll(v)
    _req(0 < eta0 <= 1 and a1 >= 0 and a2 >= 0, "Kolektör katsayıları geçersiz", "Invalid collector coefficients")
    _req(v["Ap"] > 0 and v["store"] > 0, "Kolektör alanı ve depo oranı sıfırdan büyük olmalı",
         "Collector area and storage ratio must be positive")
    Vd = v["np"] * v["vp"]
    Qday = Vd * CW * (v["Tw"] - v["Tcw"]) / 1000
    Vs = _pick(STORES, v["store"] * Vd)
    if round(v["size"]) == 1:
        ft = v["ft"] / 100
        _req(0.05 <= ft <= 0.95, "Hedef güneş oranı %5 ile %95 arasında olmalı", "Target fraction must be 5–95 %")
        lo, hi = 0.2, 500.0
        _req(_annual_f(v, hi, Vs)[0] >= ft, "Hedef güneş oranına ulaşılamıyor: hedefi düşürün",
             "Target solar fraction unreachable: lower the target")
        for _ in range(50):
            mid = (lo + hi) / 2
            if _annual_f(v, mid, Vs)[0] < ft:
                lo = mid
            else:
                hi = mid
        Areq = hi
        npan = max(1, math.ceil(Areq / v["Ap"] - 1e-6))
    else:
        npan = max(1, round(v["npan"]))
        Areq = npan * v["Ap"]
    A = npan * v["Ap"]
    f, ms = _annual_f(v, A, Vs)
    Qyr = sum(x[0] for x in ms)
    Qsol = sum(x[1] for x in ms)
    c = SOLAR_CITIES[round(v["city"]) - 1]
    Hh = sum(c[2][m] * DAYS[m] for m in range(12))
    Ht = sum(x[2] * DAYS[m] for m, x in enumerate(ms))
    bopt = max(range(0, 91, 2), key=lambda t: annual_Ht(v, t))
    Tam = sum(c[3]) / 12
    xd = (v["Tw"] + v["Tcw"]) / 2 - Tam
    return {"Vd": Vd, "Qday": Qday, "Qyr": Qyr, "Hh": Hh, "Ht": Ht, "gain": (Ht / Hh - 1) * 100, "bopt": bopt,
            "etad": coll_eta(eta0, a1, a2, xd) * 100, "Areq": Areq, "npan": npan, "A": A, "Vs": Vs, "f": f * 100,
            "Qsol": Qsol, "yld": Qsol / A, "fmin": min(x[4] for x in ms) * 100, "fmax": max(x[4] for x in ms) * 100,
            "Qaux": Qyr - Qsol, "months": ms, "xd": xd, "coef": (eta0, a1, a2)}


SOLAR = Calc(
    id="solar_thermal", module="hvac",
    name=("Güneşli su ısıtıcı", "Solar water heater"),
    desc=("Kullanım sıcak suyu için güneş kolektörü: EN ISO 9806 verim eğrisi η = η₀ − a₁·ΔT/G − a₂·ΔT²/G, günlük sıcak su "
          "ihtiyacı, eğik yüzeye ışınım (Liu–Jordan, Erbs; eğim ve yön etkisi, yıllık en iyi eğim), EN 15316-4-3 / f-chart "
          "aylık yöntemle güneş katkı oranı, hedef orana göre gereken kolektör alanı ve sayısı, depo hacmi, yardımcı "
          "ısıtıcı enerjisi.",
          "Solar collectors for domestic hot water: EN ISO 9806 efficiency curve η = η₀ − a₁·ΔT/G − a₂·ΔT²/G, daily hot "
          "water demand, irradiation on the tilted plane (Liu–Jordan, Erbs; tilt and azimuth effect, best annual tilt), "
          "solar fraction by the EN 15316-4-3 / f-chart monthly method, collector area and count for a target fraction, "
          "store volume, auxiliary energy."),
    inputs=[
        In("city", "", ("il (ışınım ve sıcaklık verisi)", "city (irradiation and temperature data)"), "", 1,
           choices=SCITY_CHOICES),
        In("np", "n", ("kişi sayısı", "number of people"), "", 4, 1, 1e4, 0, 1),
        In("vp", "V_k", ("kişi başı günlük sıcak su", "daily hot water per person"), "L", 50, 5, 500, 0, 5),
        In("Tw", "T_sc", ("sıcak su (kullanım) sıcaklığı", "hot water (delivery) temperature"), "°C", 45, 30, 80, 0, 5),
        In("Tcw", "T_ş", ("şebeke suyu sıcaklığı", "mains water temperature"), "°C", 12, 2, 25, 0, 1),
        In("coll", "", ("kolektör tipi", "collector type"), "", 1, choices=COLL_CHOICES),
        In("eta0", "η_0", ("optik verim", "optical efficiency"), "", 0.78, 0.1, 1, 3, 0.01, show=lambda v: round(v["coll"]) == 0),
        In("a1", "a_1", ("birinci ısı kaybı katsayısı", "first-order loss coefficient"), "W/m²K", 3.5, 0, 20, 2, 0.1,
           show=lambda v: round(v["coll"]) == 0),
        In("a2", "a_2", ("ikinci ısı kaybı katsayısı", "second-order loss coefficient"), "W/m²K²", 0.015, 0, 0.2, 4, 0.001,
           show=lambda v: round(v["coll"]) == 0),
        In("Ap", "A_k", ("bir kolektörün açıklık alanı", "aperture area of one collector"), "m²", 2.0, 0.2, 20, 2, 0.1),
        In("size", "", ("boyutlandırma", "sizing"), "", 1, choices=SIZE_MODES),
        In("ft", "f_hedef", ("hedef yıllık güneş katkı oranı", "target annual solar fraction"), "%", 60, 5, 95, 0, 5,
           show=lambda v: round(v["size"]) == 1),
        In("npan", "n_k", ("kolektör sayısı", "number of collectors"), "", 2, 1, 1000, 0, 1,
           show=lambda v: round(v["size"]) == 2),
        In("tilt", "β", ("kolektör eğimi", "collector tilt"), "°", 40, 0, 90, 0, 5),
        In("azim", "γ", ("yön (güneyden sapma, batı +)", "azimuth (from south, west +)"), "°", 0, -180, 180, 0, 15),
        In("store", "", ("depo hacmi / günlük ihtiyaç", "store volume / daily demand"), "", 1.5, 0.5, 5, 2, 0.1),
    ],
    outputs=[
        Out("Vd", "V_g", ("günlük sıcak su ihtiyacı", "daily hot water demand"), "L/gün", "n·V_k"),
        Out("Qday", "Q_g", ("günlük ısı ihtiyacı", "daily heat demand"), "kWh/gün", "V_g·c·(T_sc − T_ş)"),
        Out("Qyr", "Q_yıl", ("yıllık ısı ihtiyacı", "annual heat demand"), "kWh/yıl"),
        Out("Hh", "H_yatay", ("yıllık yatay ışınım", "annual horizontal irradiation"), "kWh/m²"),
        Out("Ht", "H_T", ("yıllık eğik yüzey ışınımı", "annual irradiation on collector plane"), "kWh/m²",
            "H_b·R_b + H_d·(1 + cos β)/2 + H·ρ_g·(1 − cos β)/2"),
        Out("gain", "", ("eğim ve yönün kazancı", "gain from tilt and azimuth"), "%", "H_T / H_yatay − 1"),
        Out("bopt", "β_opt", ("yıllık en iyi eğim", "best annual tilt"), "°"),
        Out("etad", "η", ("tasarım noktasında verim (G = 800 W/m²)", "efficiency at design point (G = 800 W/m²)"), "%",
            "η_0 − a_1·ΔT/G − a_2·ΔT²/G"),
        Out("Areq", "A_gerek", ("gereken kolektör alanı", "required collector area"), "m²"),
        Out("npan", "n_k", ("kolektör sayısı", "number of collectors"), ""),
        Out("A", "A", ("kurulan kolektör alanı", "installed collector area"), "m²", "n_k·A_k"),
        Out("Vs", "V_d", ("seçilen depo hacmi", "selected store volume"), "L"),
        Out("f", "f", ("yıllık güneş katkı oranı", "annual solar fraction"), "%", "Σ f_ay·Q_ay / Q_yıl"),
        Out("Qsol", "Q_güneş", ("yıllık güneş enerjisi katkısı", "annual solar yield"), "kWh/yıl"),
        Out("yld", "q_k", ("özgül kolektör verimi", "specific collector yield"), "kWh/m²", "Q_güneş / A"),
        Out("fmin", "f_min", ("en düşük aylık katkı (kış)", "lowest monthly fraction"), "%"),
        Out("fmax", "f_max", ("en yüksek aylık katkı (yaz)", "highest monthly fraction"), "%"),
        Out("Qaux", "Q_yrd", ("yardımcı ısıtıcı enerjisi", "auxiliary heating energy"), "kWh/yıl", "Q_yıl − Q_güneş"),
    ],
    fn=_solar,
    refs=("TS EN ISO 9806 Güneş enerjisi: ısıl kolektörler, deney yöntemleri (verim eğrisi η₀, a₁, a₂)",
          "TS EN 15316-4-3 Binalarda ısıtma sistemleri: güneş enerjili ısıl sistemler (aylık f-chart yöntemi)",
          "Duffie & Beckman, Solar Engineering of Thermal Processes: Bölüm 2 (eğik yüzey, Erbs), Bölüm 20 (f-chart)",
          "İklim verisi temsili (PVGIS / MGM uzun yıllar ortalamalarına yakın)"),
)

CALCS = [HEAT_LOAD, COOLING, RADIATOR, FLOOR, PUMP, HEAT_PUMP, SOLAR]


# ================================================================ uygunluk denetimleri
def _chk_heat(v, r):
    n = Notes()
    lim = HT.U_LIM[r["zone"]]
    for key, k, name in (("Uw", 0, ("Dış duvar U", "External wall U")), ("Ur", 1, ("Çatı / tavan U", "Roof / ceiling U")),
                         ("Ufl", 2, ("Döşeme U", "Floor U"))):
        if v[key] > 0:
            n.le(name, v[key], lim[k], "W/m²K", warn=0.95, hint=(" (TS 825 bölge sınırı)", " (TS 825 zone limit)"))
    if v["Ag"] > 0:
        n.le(("Pencere U", "Window U"), v["Ug"], U_WINDOW, "W/m²K", warn=0.95,
             hint=(" (TS 825: çift cam, ısı yalıtımlı doğrama)", " (TS 825: double glazing, insulated frame)"))
    q = r["qA"]
    if q > 120:
        n.add(BAD, "Alana göre yük {} W/m² > 120: yalıtım yetersiz, yalıtımı artırın", "Load {} W/m² > 120: insulation "
              "insufficient", q)
    elif q > 80:
        n.add(WARN, "Alana göre yük {} W/m²: TS 825'e uygun yeni binada beklenen 40–80 W/m²", "Load {} W/m²: 40–80 W/m² "
              "expected in a new TS 825 building", q)
    else:
        n.add(OK, "Alana göre yük {} W/m² (yalıtımlı bina aralığı)", "Load {} W/m² (insulated building range)", q)
    if v["n50"] > 3:
        n.add(WARN, "n₅₀ = {} 1/h > 3: hava sızdırmazlığı zayıf (DIN 4108-7 doğal havalandırmada ≤ 3)",
              "n₅₀ = {} 1/h > 3: poor air tightness (DIN 4108-7: ≤ 3 with natural ventilation)", v["n50"])
    if v["nmin"] < 0.5:
        n.add(WARN, "Hijyenik hava değişimi {} 1/h < 0,5 (EN 12831 yaşam alanı)", "Hygienic air change {} 1/h < 0.5 "
              "(EN 12831 living rooms)", v["nmin"])
    if round(v["dhw"]) == 1 and r["Qstd"] == 24 and r["Qk"] < 18:
        n.add(OK, "Kombi gücü anlık sıcak suya göre (24 kW); ısıtmada modülasyon alt sınırı ≤ {} kW olmalı",
              "Combi sized for instant hot water (24 kW); heating modulation minimum should be ≤ {} kW", r["Qk"] * 0.5)
    elif r["Qstd"] > 1.5 * r["Qk"] and round(v["dhw"]) == 0:
        n.add(WARN, "Seçilen güç gerekenin {} katı: kazan sık dur-kalk yapar", "Selected size {}× the requirement: short "
              "cycling", r["Qstd"] / r["Qk"])
    return n


def _chk_cool(v, r):
    n = Notes()
    shr = r["SHR"]
    if shr < 0.65:
        n.add(WARN, "SHR = {} < 0,65: gizli yük büyük, standart split nemi alamaz; nem alma kapasitesi denetleyin",
              "SHR = {} < 0.65: high latent load, a standard split cannot dehumidify; check latent capacity", shr)
    else:
        n.add(OK, "SHR = {} (standart split klimalar 0,70–0,80)", "SHR = {} (standard splits 0.70–0.80)", shr)
    ratio = r["std"] * r["nu"] / r["btu"]
    if ratio > 1.4:
        n.add(WARN, "Seçilen kapasite yükün {} katı: kısa çevrim, nem alma zayıflar", "Selected capacity {}× the load: "
              "short cycling, poor dehumidification", ratio)
    if r["qA"] > 150:
        n.add(WARN, "Alana göre yük {} W/m² > 150: güneş kontrolü (dış gölgeleme, güneş kontrol camı) düşünün",
              "Load {} W/m² > 150: consider solar control (external shading, solar control glass)", r["qA"])
    if v["np"] > 0:
        ls = v["vfa"] / 3.6
        if ls < 7:
            n.add(WARN, "Kişi başı taze hava {} L/s < 7 L/s (TS EN 16798-1 kategori II)",
                  "Fresh air {} L/s per person < 7 L/s (EN 16798-1 category II)", ls)
        else:
            n.add(OK, "Kişi başı taze hava {} L/s ≥ 7 L/s", "Fresh air {} L/s per person ≥ 7 L/s", ls)
    if v["RHi"] > 60:
        n.add(WARN, "İç bağıl nem %{} > %60: konfor ve küf sınırı", "Indoor RH {} % > 60 %: comfort and mould limit", v["RHi"])
    return n


def _chk_rad(v, r):
    n = Notes()
    if r["exc"] > 30:
        n.add(WARN, "Seçilen radyatör %{} fazla: daha kısa boy ya da düşük tip seçilebilir", "Selection {} % oversized: "
              "a shorter or lower type is possible", r["exc"])
    else:
        n.add(OK, "Güç fazlası %{} (≤ %30)", "Surplus {} % (≤ 30 %)", r["exc"])
    if r["pitch"] and r["N"] > 25:
        n.add(WARN, "{} dilim: tek radyatörde 25 dilimden fazlası önerilmez, ikiye bölün", "{} sections: more than 25 in "
              "one radiator is not advised, split in two", r["N"])
    if not r["pitch"] and r["Lstd"] > 2000:
        n.add(WARN, "Radyatör boyu {} mm > 2000 mm: iki radyatöre bölmek ısı dağılımı için daha iyi",
              "Length {} mm > 2000 mm: splitting into two radiators distributes heat better", r["Lstd"])
    if v["Tr"] <= 55:
        n.add(OK, "Dönüş {} °C ≤ 55 °C: yoğuşmalı kazan yoğuşma bölgesinde çalışır", "Return {} °C ≤ 55 °C: condensing "
              "boiler condenses", v["Tr"])
    else:
        n.add(WARN, "Dönüş {} °C > 55 °C: yoğuşmalı kazan yoğuşmaz, verim düşer", "Return {} °C > 55 °C: condensing boiler "
              "does not condense", v["Tr"])
    if v["Tf"] > 90:
        n.add(WARN, "Gidiş {} °C > 90 °C: yüzey sıcaklığı yanık riski, çocuk / yaşlı ortamında örtü gerekir",
              "Supply {} °C > 90 °C: burn risk, guard needed", v["Tf"])
    if r["ratio"] < 0.3:
        n.add(WARN, "(T_d − T_i)/(T_g − T_i) = {} < 0,3: EN 442 dönüşümünün belirsizliği artar",
              "(T_r − T_i)/(T_s − T_i) = {} < 0.3: EN 442 conversion becomes uncertain", r["ratio"])
    return n


def _chk_floor(v, r):
    n = Notes()
    if r["q"] > r["qG"]:
        n.add(BAD, "Gereken akı {} W/m² > sınır {} W/m² (θ_F,max): ek ısıtıcı gerekli, eksik {} W",
              "Required flux {} W/m² > limit {} W/m² (θ_F,max): supplementary heater needed, deficit {} W",
              r["q"], r["qG"], (r["q"] - r["qG"]) * v["A"])
    elif r["tF"] > r["tFm"] - 0.5:
        n.add(WARN, "Yüzey {} °C sınıra ({} °C) çok yakın", "Surface {} °C very close to the limit ({} °C)", r["tF"], r["tFm"])
    else:
        n.add(OK, "Yüzey {} °C ≤ {} °C (EN 1264-3)", "Surface {} °C ≤ {} °C (EN 1264-3)", r["tF"], r["tFm"])
    if r["tV"] > 55:
        n.add(BAD, "Gidiş {} °C > 55 °C: şap ve boru için yüksek; aralığı daraltın ya da kaplama direncini düşürün",
              "Supply {} °C > 55 °C: too high for screed and pipe; reduce spacing or covering resistance", r["tV"])
    elif r["tV"] > 45:
        n.add(WARN, "Gidiş {} °C: ısı pompası / yoğuşmalı kazan için 35–45 °C hedeflenir", "Supply {} °C: 35–45 °C is "
              "preferred for heat pumps / condensing boilers", r["tV"])
    else:
        n.add(OK, "Gidiş suyu {} °C (düşük sıcaklıklı sistem)", "Supply {} °C (low temperature system)", r["tV"])
    n.ge(("Alt ısıl direnç R_u", "Downward resistance R_u"), r["Ru"], RU_MIN[round(v["below"])],
         hint=(" (EN 1264-4): yalıtımı kalınlaştırın", " (EN 1264-4): thicken the insulation"))
    if not 0.15 <= r["vel"] <= 0.8:
        n.add(WARN, "Borudaki hız {} m/s: 0,15–0,8 m/s dışında (hava / gürültü)", "Velocity {} m/s outside 0.15–0.8 m/s "
              "(air / noise)", r["vel"])
    if r["Lc"] > r["Lmax"]:
        n.add(BAD, "Devre boyu {} m > {} m", "Circuit length {} m > {} m", r["Lc"], r["Lmax"])
    return n


def _chk_pump(v, r):
    n = Notes()
    if not r["wet"]:
        n.add(WARN, "Islak rotorlu sirkülasyon pompası serisi yetmiyor (V̇ = {} m³/h, H = {} m): kuru rotorlu in-line pompa "
              "seçin ya da boru çapını büyütün", "Wet-rotor circulators insufficient (V̇ = {} m³/h, H = {} m): select a "
              "dry-rotor in-line pump or enlarge the pipe", r["Vh"], r["H"])
    if r["w"] > 1.0:
        n.add(WARN, "Su hızı {} m/s > 1,0 m/s: akış gürültüsü (konut ana hatları ≤ 1,0, branşmanlar ≤ 0,5)",
              "Velocity {} m/s > 1.0 m/s: flow noise", r["w"])
    elif r["w"] < 0.2:
        n.add(WARN, "Su hızı {} m/s < 0,2 m/s: hava ve tortu atılmaz, çap büyük", "Velocity {} m/s < 0.2 m/s: air and "
              "sludge not carried, pipe oversized", r["w"])
    else:
        n.add(OK, "Su hızı {} m/s (0,2–1,0 m/s)", "Velocity {} m/s (0.2–1.0 m/s)", r["w"])
    n.le(("Birim sürtünme kaybı R", "Unit friction loss R"), r["R"], 200, "Pa/m", warn=0.75)
    p = r["pdata"]
    x = r["Qop"] / p[2]
    if not 0.25 <= x <= 0.85:
        n.add(WARN, "Çalışma noktası pompa eğrisinin kenarında (V̇/V̇_max = {})", "Operating point at the edge of the pump "
              "curve (V̇/V̇_max = {})", x)
    over = r["Qop"] / r["Vh"] - 1
    if over > 0.25:
        n.add(WARN, "Pompa tasarım debisini %{} aşıyor: değişken devirli (Δp-c) işletme ya da balans vanası ayarı",
              "Pump exceeds the design flow by {} %: use variable speed (Δp-c) or set balancing valves", over * 100)
    else:
        n.add(OK, "Çalışma noktası tasarım debisine yakın (%{} fazla)", "Operating point near design flow ({} % over)",
              over * 100)
    if r["Vstd"] <= 8 and v["Q"] <= 35:
        n.add(OK, "Gereken tank {} L: kombinin iç genleşme tankı (genellikle 8 L) yeterli", "Required vessel {} L: the "
              "combi's built-in 8 L vessel suffices", r["Vn"])
    if r["p0"] < 0.7:
        n.add(WARN, "Ön basınç {} bar < 0,7 bar: pompa emişinde kavitasyon / hava emme riski", "Pre-pressure {} bar < 0.7 "
              "bar: cavitation / air ingress risk at pump suction", r["p0"])
    return n


def _chk_hp(v, r):
    n = Notes()
    s = r["scop"]
    if s < 2.5:
        n.add(BAD, "SCOP = {} < 2,5: yenilenebilir sayılmaz (AB 2009/28 Ek VII sınırı ≈ 2,5)", "SCOP = {} < 2.5: not counted "
              "as renewable (EU 2009/28 Annex VII ≈ 2.5)", s)
    elif s < 3.5:
        n.add(WARN, "SCOP = {}: gidiş sıcaklığını düşürün (yerden ısıtma 35 °C)", "SCOP = {}: lower the flow temperature "
              "(underfloor 35 °C)", s)
    else:
        n.add(OK, "SCOP = {} ≥ 3,5", "SCOP = {} ≥ 3.5", s)
    if r["back"] > 5:
        n.add(WARN, "Elektrikli ısıtıcı yılın ısısının %{}'ini veriyor: daha büyük ısı pompası seçin", "Backup heater gives "
              "{} % of annual heat: choose a larger heat pump", r["back"])
    else:
        n.add(OK, "Elektrikli ısıtıcı payı %{} ≤ %5", "Backup heater share {} % ≤ 5 %", r["back"])
    if v["Tsd"] > 55:
        n.add(WARN, "Gidiş {} °C > 55 °C: çoğu ısı pompasının çalışma sınırında", "Flow {} °C > 55 °C: at the operating limit "
              "of most heat pumps", v["Tsd"])
    if isinstance(r["pb"], float) and r["pb"] > 15:
        n.add(WARN, "Geri ödeme {} yıl > 15 yıl (cihaz ömrü ≈ 15–20 yıl)", "Payback {} years > 15 (unit life ≈ 15–20 years)",
              r["pb"])
    elif isinstance(r["pb"], tuple):
        n.add(WARN, "İşletme gideri kazandan yüksek: tarifeyi ve SCOP'u denetleyin", "Running cost above the boiler: check "
              "tariffs and SCOP")
    if r["Qc"] < 0.5 * v["Qd"]:
        n.add(OK, "Soğutma kapasitesi {} kW (soğutma yükünü ayrıca hesaplayın)", "Cooling capacity {} kW (check the cooling "
              "load separately)", r["Qc"])
    return n


def _chk_solar(v, r):
    n = Notes()
    f = r["f"]
    if f < 30:
        n.add(WARN, "Güneş katkısı %{} < %30: alan küçük", "Solar fraction {} % < 30 %: area small", f)
    elif f > 80:
        n.add(WARN, "Güneş katkısı %{} > %80: yazın aşırı ısınma ve durgunluk (stagnasyon)", "Solar fraction {} % > 80 %: "
              "summer overheating and stagnation", f)
    else:
        n.add(OK, "Yıllık güneş katkısı %{} (konutta %50–70 ekonomik)", "Annual solar fraction {} % (50–70 % economic)", f)
    if r["fmax"] >= 99:
        n.add(WARN, "Yaz aylarında katkı %100: durgunluk riski, genleşme tankını ve antifrizi buna göre seçin",
              "100 % in summer: stagnation risk, size the expansion vessel and antifreeze accordingly")
    sp = r["Vs"] / r["A"]
    if not 40 <= sp <= 100:
        n.add(WARN, "Depo / kolektör oranı {} L/m²: önerilen 50–100 L/m²", "Store / collector ratio {} L/m²: 50–100 L/m² "
              "recommended", sp)
    else:
        n.add(OK, "Depo / kolektör oranı {} L/m²", "Store / collector ratio {} L/m²", sp)
    if abs(v["azim"]) > 45:
        n.add(WARN, "Yön güneyden {}° sapıyor: verim belirgin düşer", "Azimuth {}° off south: yield drops noticeably",
              abs(v["azim"]))
    if abs(v["tilt"] - r["bopt"]) > 20:
        n.add(WARN, "Eğim {}°, yıllık en iyi eğim {}°", "Tilt {}°, best annual tilt {}°", v["tilt"], r["bopt"])
    if r["yld"] < 300:
        n.add(WARN, "Özgül verim {} kWh/m² < 300: kolektör alanı ihtiyaca göre büyük", "Specific yield {} kWh/m² < 300: "
              "collector area large for the demand", r["yld"])
    return n


CHECKS = {"heat_load": _chk_heat, "cooling_load": _chk_cool, "panel_radiator": _chk_rad, "floor_heating": _chk_floor,
          "circ_pump": _chk_pump, "heat_pump": _chk_hp, "solar_thermal": _chk_solar}


# ================================================================ form bölümleri
GROUPS = {
    "heat_load": {"in": [(("İklim ve bina", "Climate and building"), None), (("Yapı elemanları", "Building elements"), "Aw"),
                         (("Havalandırma", "Ventilation"), "nmin"), (("Isıtıcı seçimi", "Heat generator"), "z")],
                  "out": [(("Bina", "Building"), "V"), (("İletim kayıpları", "Transmission losses"), "Pw"),
                          (("Havalandırma", "Ventilation"), "Vinf"), (("Isı yükü", "Heat load"), "PHL"),
                          (("Kazan / kombi", "Boiler / combi"), "Qk")]},
    "cooling_load": {"in": [(("Oda", "Room"), None), (("Dış yüzeyler", "Envelope"), "orient"),
                            (("İç kazançlar", "Internal gains"), "np"), (("Tasarım koşulları", "Design conditions"), "To")],
                     "out": [(("Dış kazançlar", "External gains"), "cw"), (("İç kazançlar", "Internal gains"), "Qps"),
                             (("Taze hava", "Fresh air"), "Qfs"), (("Toplam", "Total"), "Qs"),
                             (("Klima seçimi", "Unit selection"), "std")]},
    "panel_radiator": {"in": [(("Yük ve radyatör", "Load and radiator"), None), (("Sıcaklıklar", "Temperatures"), "Tf")],
                       "out": [(("Güç dönüşümü", "Output conversion"), "q50"), (("Seçim", "Selection"), "Lreq")]},
    "floor_heating": {"in": [(("Oda", "Room"), None), (("Döşeme yapısı", "Floor construction"), "R"),
                             (("Isıtma suyu", "Heating water"), "sig"), (("Alt yalıtım", "Insulation below"), "below"),
                             (("Devreler", "Circuits"), "lc")],
                      "out": [(("Isı akısı ve yüzey", "Heat flux and surface"), "q"),
                              (("Isıtma suyu", "Heating water"), "KH"), (("Aşağı kayıp", "Downward loss"), "Ru"),
                              (("Devreler", "Circuits"), "m")]},
    "circ_pump": {"in": [(("Yük", "Load"), None), (("Boru ağı", "Pipe network"), "L"),
                         (("Dirençler", "Resistances"), "K"), (("Genleşme tankı", "Expansion vessel"), "emit")],
                  "out": [(("Debi", "Flow"), "m"), (("Boru", "Pipe"), "DN"), (("Basınç kaybı", "Pressure loss"), "dpf"),
                          (("Pompa", "Pump"), "pump"), (("Genleşme tankı", "Expansion vessel"), "VA")]},
    "heat_pump": {"in": [(("Isı pompası", "Heat pump"), None), (("Çevrim", "Cycle"), "Tsd"),
                         (("Soğutma", "Cooling"), "Tco"), (("Ekonomi", "Economics"), "pel")],
                  "out": [(("COP ve kapasite", "COP and capacity"), "copc"), (("Mevsimsel", "Seasonal"), "scop"),
                          (("Maliyet", "Cost"), "Chp"), (("Soğutma", "Cooling"), "eer")]},
    "solar_thermal": {"in": [(("Yer ve ihtiyaç", "Site and demand"), None), (("Kolektör", "Collector"), "coll"),
                             (("Boyutlandırma ve yerleşim", "Sizing and layout"), "size")],
                      "out": [(("İhtiyaç", "Demand"), "Vd"), (("Işınım", "Irradiation"), "Hh"),
                              (("Kolektör ve depo", "Collector and store"), "etad"), (("Güneş katkısı", "Solar yield"), "f")]},
}


# ================================================================ doğrulama örnekleri
# Beklenen değerler kitap formülüyle elle (ifade olarak) ya da ayrı betikle (scratchpad/hvac/expect.py) hesaplandı;
# modülün işlevleri çağrılmadı.
_HL_H = 0.60 * 110 + 1.8 * 18 + 0.8 * 0.40 * 100 + 0.5 * 0.60 * 100 + 0.10 * (110 + 18 + 100 + 100)
_IST_H = 0.5 * 80 + 2.4 * 12 + 1.0 * 0.5 * 80 + 1.0 * 0.7 * 80 + 0.05 * (80 + 12 + 80 + 80)
_W_O = 0.622 * 0.40 * 611.2 * math.exp(17.62 * 35 / 278.12) / (101325 - 0.40 * 611.2 * math.exp(17.62 * 35 / 278.12))
_W_I = 0.622 * 0.50 * 611.2 * math.exp(17.62 * 24 / 267.12) / (101325 - 0.50 * 611.2 * math.exp(17.62 * 24 / 267.12))
_CL_S = (0.6 * 10 * (13 + 1.6) + 1.8 * 3.5 * 11 + 3.5 * 344 * 0.6 * 0.75 + 2 * 75 + 8 * 25 + 200
         + 1.2 * 1006 * (60 / 3600) * 11)
_CL_L = 2 * 55 + 1.2 * 2501e3 * (60 / 3600) * (_W_O - _W_I)
_LM = 15 / math.log(50 / 35)
# EN 1264-2, R = 0,01: a_B = (1/10,8 + 0,045)/(1/10,8 + 0,045/1,2 + 0,01); a_T, a_D (T = 0,15) R'ye göre doğrusal
_KH = 6.7 * ((1 / 10.8 + 0.045) / (1 / 10.8 + 0.045 / 1.2 + 0.01)) / (1.23 - 0.042 * 0.2) / (1.040 - 0.006 * 0.2)
CASES = [
    Case("heat_load", ("Ankara, 100 m² müstakil konut (varsayılan)", "Ankara, 100 m² house (default)"), {},
         {"PHL": (_HL_H * 32 + 0.34 * 135 * 32) / 1000, "qA": (_HL_H * 32 + 0.34 * 135 * 32) / 100, "Qstd": 24},
         tol=0.001, source="Elle hesap: EN 12831 basitleştirilmiş, Φ = (ΣbUA + ΔU_KB·ΣA)·ΔT + 0,34·V̇·ΔT; TS 825 b = 0,8 / 0,5"),
    Case("heat_load", ("İstanbul dairesi, pilotili, sızıntı belirleyici", "İstanbul flat on pilotis, infiltration governs"),
         {"city": 10, "Af": 80, "h": 2.8, "Aw": 80, "Uw": 0.5, "Ag": 12, "Ug": 2.4, "Ar": 80, "Ur": 0.5, "roof": 1,
          "Afl": 80, "Ufl": 0.7, "floor": 1, "dUtb": 0.05, "nmin": 0.3, "n50": 6, "e": 0.05, "z": 0, "dhw": 0},
         {"PHL": (_IST_H * 23 + 0.34 * (2 * 224 * 6 * 0.05) * 23) / 1000, "Vinf": 2 * 224 * 6 * 0.05, "Qstd": 12},
         tol=0.001, source="Elle hesap: İstanbul T_e = −3 °C (TS 2164), V̇_s = 2·V·n₅₀·e = 134,4 m³/h > n_min·V"),
    Case("cooling_load", ("Güney cepheli 25 m² oda (varsayılan)", "South-facing 25 m² room (default)"), {},
         {"Q": (_CL_S + _CL_L) * 1.1 / 1000, "SHR": _CL_S / (_CL_S + _CL_L), "std": 9000},
         tol=0.002, source="Elle hesap: ASHRAE CLTD (13 + 1,6 K), SHGF = 344 W/m², SC·CLF = 0,6·0,75, Magnus nem oranı"),
    Case("cooling_load", ("Batı cepheli ofis, düz çatı, 6 kişi", "West office, flat roof, 6 people"),
         {"orient": 7, "Aw": 15, "Ag": 6, "roof": 1, "Ar": 40, "Af": 40, "np": 6, "equip": 900, "light": 10, "sf": 0},
         {"Qw": 0.6 * 15 * (20 + 1.6), "Qr": 0.4 * 40 * (28 + 1.6), "Qsun": 6 * 681 * 0.6 * 0.75},
         tol=0.001, source="Elle hesap: ASHRAE CLTD batı duvar 20 K, düz çatı 28 K; SHGF batı 681 W/m²"),
    Case("panel_radiator", ("Tip 22 / 600, 70/55/20 °C (varsayılan)", "Type 22 / 600, 70/55/20 °C (default)"), {},
         {"dT": _LM, "q": 1515 * (_LM / 50) ** 1.33, "Lreq": 1500 / (1515 * (_LM / 50) ** 1.33) * 1000, "Lstd": 1400},
         tol=0.001, source="Elle hesap: EN 442, ΔT_ln = 15/ln(50/35) = 42,06 K, q = q₅₀·(ΔT/50)^1,33"),
    Case("panel_radiator", ("Katalog: 1515 W'lık panel 90/70/20 °C'de", "Catalogue: 1515 W panel at 90/70/20 °C"),
         {"kind": 0, "q50m": 1515, "n": 1.33, "Tf": 90, "Tr": 70, "Ti": 20, "Q": 1515},
         {"f": (20 / math.log(70 / 50) / 50) ** 1.33, "q": 1515 * (59.44 / 50) ** 1.33}, tol=0.002,
         source="EN 442 dönüşümü: ΔT_ln(90/70/20) = 59,44 K, f = (59,44/50)^1,33 = 1,259 (katalog dönüşüm tabloları)"),
    Case("floor_heating", ("EN 1264 temel karakteristik: 100 W/m² ↔ 9 K", "EN 1264 basic characteristic: 100 W/m² ↔ 9 K"),
         {"Q": 2000, "A": 20}, {"tF": 29.0, "qG": 100.0}, tol=0.003,
         source="TS EN 1264-2: q = 8,92·(θ_F,m − θ_i)^1,1; 29 °C / 20 °C sınır eğrisinde q_G = 100 W/m²"),
    Case("floor_heating", ("Seramik, T = 150 mm, 16 mm boru (varsayılan)", "Ceramic, T = 150 mm, 16 mm pipe (default)"), {},
         {"q": 60, "KH": _KH, "dH": 60 / _KH}, tol=0.003,
         source="Elle hesap: EN 1264-2 A tipi, B = 6,7; a_B = 0,9822, a_T^−1, a_u^0, a_D^−1 (Ek A çizelgeleri, R = 0,01)"),
    Case("circ_pump", ("25 kW, 70/50 °C, DN 25 çelik (varsayılan)", "25 kW, 70/50 °C, DN 25 steel (default)"), {},
         {"Vh": 25000 / (4185 * 20) / 983.3 * 3600, "DN": 25, "R": 134.12, "Vn": 23.02}, tol=0.01,
         source="Elle hesap (ayrı betik): ρ = 983,3, μ = 0,467 mPa·s (60 °C), Swamee–Jain; EN 12828 V_n = (V_e + V_WR)(p_e+1)/(p_e−p_0)"),
    Case("circ_pump", ("Genleşme katsayısı 70 °C: %2,27", "Expansion coefficient at 70 °C: 2.27 %"), {},
         {"e": 2.27, "Ve": 0.0227 * 250}, tol=0.005,
         source="Recknagel / genleşme kabı üretici tabloları: suyun 10 → 70 °C genleşmesi %2,27"),
    Case("heat_pump", ("Carnot COP: W35 / A−10, yaklaşma 5 / 8 K", "Carnot COP: W35 / A−10, approaches 5 / 8 K"), {},
         {"copc": 313.15 / 58, "copd": 0.55 * 313.15 / 58, "copr": 0.55 * 313.15 / 41}, tol=0.001,
         source="Çengel & Boles: COP_C = T_H/(T_H − T_L); T_H = 40 °C, T_L = −18 °C (tasarım), −1 °C (A7)"),
    Case("heat_pump", ("EN 14825 ortalama iklim, 10 kW bina, 12 kW ısı pompası", "EN 14825 average, 10 kW building, 12 kW unit"),
         {}, {"E": 20656.15, "scop": 4.1759, "Tb": -4.4669}, tol=0.003,
         source="Elle hesap (ayrı betik): EN 14825 bin saatleri, PLR = (16 − T_j)/26, T_g = 20 + 15·PLR^(1/1,3)"),
    Case("solar_thermal", ("Ankara, 4 kişi, 2 düz kolektör (4 m²)", "Ankara, 4 people, 2 flat collectors (4 m²)"),
         {"size": 2, "npan": 2}, {"Qday": 200 * 1.163 * 33 / 1000, "Vs": 300, "f": 80.61}, tol=0.01,
         source="Elle hesap (ayrı betik): Duffie–Beckman eğik yüzey + EN 15316-4-3 f-chart (1,029Y − 0,065X − …)"),
    Case("solar_thermal", ("Kolektör verim eğrisi, ΔT = 50 K, G = 800", "Collector curve, ΔT = 50 K, G = 800"),
         {"coll": 0, "eta0": 0.80, "a1": 3.5, "a2": 0.015, "Tw": 80, "Tcw": 20},
         {"etad": (0.80 - 3.5 * 38.125 / 800 - 0.015 * 38.125 ** 2 / 800) * 100}, tol=0.001,
         source="EN ISO 9806: η = η₀ − a₁·ΔT/G − a₂·ΔT²/G; ΔT = (80 + 20)/2 − 11,875 (Ankara yıllık ort.) = 38,1 K"),
]
