"""Uzun formların bölümleri: hesap -> {"in": [(ad, ilk anahtar), ...], "out": [...]}.

Bir bölüm ilk anahtarından başlar, sıradaki bölüme kadar sürer (girdi / çıktı sırası tanımdaki gibi). Arayüz bölüm
başlığını katlanır yapar; rapor aynı başlıkları kullanır. Listede olmayan hesap tek parça gösterilir."""

GEO = ("Geometri", "Geometry")
LOAD = ("Yük ve devir", "Load and speed")
MAT = ("Malzeme ve kalite", "Material and quality")
KIN = ("Hız ve kuvvetler", "Speeds and forces")
STR = ("Mukavemet", "Strength")
SPEC = ("Seçim", "Selection")
PROP = ("Özellikler", "Properties")
FLUID = ("Akışkan", "Fluid")
RES = ("Sonuç", "Result")
STATES = ("Hal noktaları", "State points")
ENERGY = ("İş, ısı ve verim", "Work, heat and efficiency")
PLANT = ("Tesis", "Plant")
INLET = ("Giriş", "Inlet")
OUTLET = ("Çıkış", "Outlet")
HEAD = ("Basma yüksekliği ve güç", "Head and power")
FORCES = ("Kuvvetler", "Forces")
STRESS = ("Gerilmeler ve güvenlik", "Stresses and safety")
TIGHT = ("Sıkma", "Tightening")
LIFE = ("Ömür", "Life")
OPER = ("İşletme", "Operation")
GEARS = ("Diş sayıları", "Tooth counts")
RATIOS = ("Oranlar", "Ratios")
MOTION = ("Kinematik", "Kinematics")
NOTES = ("Notlar", "Notes")


def _gear(geo_out, strength_out="Kv", kin_out="n2"):
    return {"in": [(GEO, None), (LOAD, "P"), (MAT, "Q")],
            "out": [(GEO, geo_out), (KIN, kin_out), (STR, strength_out)]}


GROUPS = {
    "rankine": {"out": [(STATES, "h1"), (ENERGY, "wp"), (PLANT, "m")]},
    "brayton": {"in": [(OPER, None), (PROP, "k")], "out": [(STATES, "T2"), (ENERGY, "wc"), (PLANT, "m")]},
    "otto_diesel": {"out": [(STATES, "T2"), (ENERGY, "wnet")]},
    "pump_euler": {"in": [(OPER, None), (GEO, "D1"), (("Verim", "Efficiency"), "eta_h")],
                   "out": [(INLET, "u1"), (OUTLET, "u2"), (HEAD, "Hinf")]},
    "pelton": {"out": [(KIN, "c1"), (GEO, "D"), (("Güç ve verim", "Power and efficiency"), "P")]},
    "spur_pair": _gear("i"),
    "helical_pair": _gear("i"),
    "bevel_pair": _gear("i"),
    "planetary": {"in": [(GEARS, None), (OPER, "mode")],
                  "out": [(RATIOS, "i"), (KIN, "ns"), (GEO, "ds"), (("Montaj", "Assembly"), "asm")]},
    "reducer": {"in": [(LOAD, None), (("1. kademe: konik", "Stage 1: bevel"), "z1"), (("2. kademe: helisel", "Stage 2: helical"), "z3")],
                "out": [(RATIOS, "i"), (("Momentler", "Torques"), "Md1"), (GEO, "delta1"), (FORCES, "Ft1")]},
    "gearbox": {"in": [(OPER, None), (GEARS, "m"), (("Taşıt", "Vehicle"), "i0")],
                "out": [(("Seçili vites", "Selected gear"), "gear_txt"), (("Tüm vitesler", "All gears"), "i1")]},
    "bolt_flange": {"in": [(("Basınç ve flanş", "Pressure and flange"), None), (SPEC, "d")],
                    "out": [(FORCES, "F"), (STRESS, "sig"), (TIGHT, "MA")]},
    "bolt_count": {"out": [(FORCES, "F"), (("Sayı ve aralık", "Count and pitch"), "nc")]},
    "bolt_torque": {"out": [(GEO, "P"), (TIGHT, "MG"), (STRESS, "Rm")]},
    "shaft_fatigue": {"in": [(LOAD, None), (MAT, "Su")], "out": [(FORCES, "T"), (STRESS, "sa")]},
    "bearing_life": {"out": [(("Eşdeğer yük", "Equivalent load"), "r"), (LIFE, "L10")]},
    "belt": {"in": [(OPER, None), (GEO, "d1"), (("Kayış", "Belt"), "mu")],
             "out": [(GEO, "d2"), (FORCES, "Ft"), (SPEC, "z")]},
    "chain": {"out": [(GEO, "p"), (FORCES, "v")]},
    "spring": {"in": [(GEO, None), (LOAD, "F1")],
               "out": [(("Rijitlik ve boylar", "Rate and lengths"), "c"), (STRESS, "Rm"), (("Burkulma ve titreşim", "Buckling and vibration"), "sK")]},
    "shaft_key": {"out": [(SPEC, "des"), (STRESS, "p")]},
    "press_fit": {"in": [(LOAD, None), (GEO, "d"), (("Tolerans", "Tolerance"), "hole"), (MAT, "hub")],
                  "out": [(("Geçme", "Fit"), "code"), (("Basınç ve moment", "Pressure and torque"), "pmin"),
                          (STRESS, "sA"), (("Montaj", "Assembly"), "Fp")]},
    "journal_bearing": {"in": [(GEO, None), (OPER, "n"), (("Yüzey ve malzeme", "Surface and material"), "RzW")],
                        "out": [(("Basınç ve film", "Pressure and film"), "pm"), (("Sürtünme ve ısı", "Friction and heat"), "mu"),
                                (("Sınırlar", "Limits"), "U")]},
    "flywheel": {"out": [(("Enerji", "Energy"), "Tm"), (GEO, "I"), (STRESS, "v")]},
    "iso286": {"in": [(("Geçme", "Fit"), None), (("Sıcaklık", "Temperature"), "TH")],
               "out": [(("Geçme", "Fit"), "code"), (("Sapmalar", "Deviations"), "ES"), (("Sınır ölçüler", "Limit sizes"), "Dmax"),
                       (("Boşluk", "Clearance"), "Smax")]},
    "fourbar": {"in": [(GEO, None), (MOTION, "th2")],
                "out": [(("Konum", "Position"), "kind"), (MOTION, "w3"), (("Bağlama noktası", "Coupler point"), "xP")]},
    "crank_slider": {"out": [(MOTION, "lam"), (FORCES, "Fg")]},
    "steel_lib": {"out": [(SPEC, "cat"), (("Mekanik", "Mechanical"), "rp"), (("Fiziksel", "Physical"), "E"), (NOTES, "weld")]},
    "alloy_lib": {"out": [(SPEC, "cat"), (("Mekanik", "Mechanical"), "rp"), (("Fiziksel", "Physical"), "E"), (NOTES, "weld")]},
    "beam": {"in": [(("Kiriş ve yük", "Beam and load"), None), (("Kesit", "Section"), "shape"), (MAT, "E")],
             "out": [(("Kesit", "Section"), "sec"), (FORCES, "RA"), (STRESS, "sigma"),
                     (("Şekil değiştirme", "Deformation"), "delta")]},
    "column": {"in": [(GEO, None), (("Kesit", "Section"), "shape"), (MAT, "E")],
               "out": [(("Kesit", "Section"), "sec"), (("Burkulma", "Buckling"), "K"), (RES, "sigma")]},
    "pipe_system": {"in": [(FLUID, None), (("Boru ve güzergâh", "Pipe and route"), "d"),
                           (("Yerel kayıplar ve pompa", "Minor losses and pump"), "n_elb")],
                    "out": [(("Akış", "Flow"), "v"), (("Kayıplar", "Losses"), "hf"), (("Pompa", "Pump"), "H")]},
}


def sections(c, which):
    """[(ad ya da None, [tanım, ...]), ...]: girdiler (which="in") ya da çıktılar ("out") bölümlere ayrılmış."""
    items = c.inputs if which == "in" else c.outputs
    spec = GROUPS.get(c.id, {}).get(which)
    if not spec:
        return [(None, list(items))]
    starts = {}
    for name, key in spec:
        starts[key if key is not None else items[0].key] = name
    out, cur = [], None
    for x in items:
        if x.key in starts:
            cur = (starts[x.key], [])
            out.append(cur)
        elif cur is None:
            cur = (None, [])
            out.append(cur)
        cur[1].append(x)
    return out
