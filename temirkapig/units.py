"""Birimler: girdiye birimli yazma ("5 kN", "3 bar", "2 hp") ve sonuçları seçilen birimde gösterme.

Hesaplar hep kendi tanımlı biriminde (In.unit / Out.unit) çalışır; dönüşüm yalnızca arayüzde ve raporda yapılır.
UNITS: birim -> (boyut, katsayı, kayma), SI değeri = x·katsayı + kayma. Gösterim tercihi birim başınadır
(prefs "units": {"kPa": "bar"}): böylece gerilmeler MPa kalırken akışkan basınçları bar gösterilebilir.

Sıcaklık yalnızca girdide çevrilir (°C alanına "300 K" ya da "80 °F" yazılabilir); sonuçlarda "K" çoğu zaman sıcaklık
farkıdır, kayma yanlış çevirir, bu yüzden sıcaklık sonuçlarına başka birim önerilmez."""
import math
import re

_P = math.pi
UNITS = {}
# boyut -> menüde önerilen sıra (yalnız bunlar gösterim seçeneği olur)
CHOICES = {}


def _add(dim, table, menu):
    for u, k in table.items():
        f, off = (k if isinstance(k, tuple) else (k, 0.0))
        UNITS[u] = (dim, float(f), float(off))
    CHOICES[dim] = menu


_add("length", {"m": 1, "mm": 1e-3, "cm": 1e-2, "µm": 1e-6, "um": 1e-6, "km": 1e3, "in": 0.0254, "ft": 0.3048,
                "mil": 25.4e-6}, ["mm", "cm", "m", "km", "µm", "in", "ft"])
_add("area", {"m²": 1, "mm²": 1e-6, "cm²": 1e-4, "in²": 6.4516e-4, "ft²": 0.09290304, "mil²": 6.4516e-10},
     ["mm²", "cm²", "m²", "in²", "ft²"])
_add("volume", {"m³": 1, "mm³": 1e-9, "cm³": 1e-6, "L": 1e-3, "l": 1e-3, "mL": 1e-6, "in³": 1.6387064e-5,
                "gal": 3.785411784e-3}, ["mm³", "cm³", "L", "m³", "in³", "gal"])
_add("mass", {"kg": 1, "g": 1e-3, "mg": 1e-6, "t": 1e3, "lb": 0.45359237}, ["g", "kg", "t", "lb"])
_add("force", {"N": 1, "kN": 1e3, "MN": 1e6, "daN": 10, "kgf": 9.80665, "lbf": 4.4482216152605},
     ["N", "daN", "kN", "MN", "kgf", "lbf"])
_add("pressure", {"Pa": 1, "kPa": 1e3, "MPa": 1e6, "GPa": 1e9, "bar": 1e5, "mbar": 100, "N/mm²": 1e6, "N/m²": 1,
                  "kN/m²": 1e3, "psi": 6894.757293168, "ksi": 6894757.293168, "atm": 101325, "mmHg": 133.322387415,
                  "mSS": 9806.65, "kgf/cm²": 98066.5},
     ["Pa", "kPa", "MPa", "GPa", "bar", "mbar", "atm", "psi", "ksi", "mSS", "kgf/cm²"])
_add("energy", {"J": 1, "kJ": 1e3, "MJ": 1e6, "mJ": 1e-3, "Wh": 3600, "kWh": 3.6e6, "MWh": 3.6e9, "kcal": 4186.8,
                "BTU": 1055.05585262}, ["J", "kJ", "MJ", "Wh", "kWh", "MWh", "kcal", "BTU"])
_add("power", {"W": 1, "mW": 1e-3, "kW": 1e3, "MW": 1e6, "PS": 735.49875, "hp": 745.69987158, "BTU/h": 0.29307107,
               "kcal/h": 1.163}, ["mW", "W", "kW", "MW", "PS", "hp", "kcal/h", "BTU/h"])
_add("torque", {"N·m": 1, "Nm": 1, "kN·m": 1e3, "kNm": 1e3, "N·mm": 1e-3, "Nmm": 1e-3, "kgf·m": 9.80665,
                "lbf·ft": 1.3558179483, "lbf·in": 0.112984829}, ["N·mm", "N·m", "kN·m", "kgf·m", "lbf·ft", "lbf·in"])
_add("temperature", {"°C": (1, 273.15), "K": 1, "°F": (5 / 9, 459.67 * 5 / 9)}, [])
_add("speed", {"m/s": 1, "km/h": 1 / 3.6, "m/dk": 1 / 60, "m/min": 1 / 60, "mm/s": 1e-3, "mm/dk": 1e-3 / 60,
               "ft/min": 0.00508, "mph": 0.44704}, ["mm/s", "m/s", "m/dk", "km/h", "ft/min", "mph"])
_add("rotation", {"rad/s": 1, "d/dk": 2 * _P / 60, "1/dk": 2 * _P / 60, "1/min": 2 * _P / 60, "rpm": 2 * _P / 60,
                  "dev/s": 2 * _P}, ["d/dk", "dev/s", "rad/s"])
_add("frequency", {"Hz": 1, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9}, ["Hz", "kHz", "MHz", "GHz"])
_add("vflow", {"m³/s": 1, "m³/h": 1 / 3600, "m³/dk": 1 / 60, "L/s": 1e-3, "L/min": 1e-3 / 60, "L/dk": 1e-3 / 60,
               "gpm": 6.30901964e-5}, ["L/s", "L/dk", "m³/h", "m³/s", "gpm"])
_add("mflow", {"kg/s": 1, "kg/h": 1 / 3600, "t/h": 1 / 3.6, "kg/dk": 1 / 60}, ["kg/s", "kg/dk", "kg/h", "t/h"])
_add("time", {"s": 1, "ms": 1e-3, "µs": 1e-6, "ns": 1e-9, "dk": 60, "min": 60, "h": 3600, "sa": 3600, "gün": 86400},
     ["ns", "µs", "ms", "s", "dk", "h", "gün"])
_add("angle", {"rad": 1, "°": _P / 180}, ["°", "rad"])
_add("voltage", {"V": 1, "mV": 1e-3, "µV": 1e-6, "kV": 1e3}, ["µV", "mV", "V", "kV"])
_add("current", {"A": 1, "mA": 1e-3, "µA": 1e-6, "kA": 1e3}, ["µA", "mA", "A", "kA"])
_add("resistance", {"Ω": 1, "mΩ": 1e-3, "kΩ": 1e3, "MΩ": 1e6, "ohm": 1}, ["mΩ", "Ω", "kΩ", "MΩ"])
_add("capacitance", {"F": 1, "mF": 1e-3, "µF": 1e-6, "uF": 1e-6, "nF": 1e-9, "pF": 1e-12}, ["pF", "nF", "µF", "mF", "F"])
_add("inductance", {"H": 1, "mH": 1e-3, "µH": 1e-6, "uH": 1e-6, "nH": 1e-9}, ["nH", "µH", "mH", "H"])
_add("charge", {"C": 1, "nC": 1e-9, "µC": 1e-6, "mAh": 3.6, "Ah": 3600}, ["nC", "µC", "C", "mAh", "Ah"])
_add("apparent", {"VA": 1, "kVA": 1e3, "MVA": 1e6}, ["VA", "kVA", "MVA"])
_add("reactive", {"VAr": 1, "kVAr": 1e3, "MVAr": 1e6}, ["VAr", "kVAr", "MVAr"])
_add("density", {"kg/m³": 1, "g/cm³": 1e3, "t/m³": 1e3, "kg/L": 1e3, "lb/ft³": 16.01846337},
     ["kg/m³", "g/cm³", "t/m³", "lb/ft³"])
_add("dynvisc", {"Pa·s": 1, "mPa·s": 1e-3, "cP": 1e-3}, ["mPa·s", "Pa·s", "cP"])
_add("kinvisc", {"m²/s": 1, "mm²/s": 1e-6, "cSt": 1e-6}, ["mm²/s", "cSt", "m²/s"])
_add("specenergy", {"J/kg": 1, "kJ/kg": 1e3, "MJ/kg": 1e6, "kcal/kg": 4186.8, "BTU/lb": 2326},
     ["J/kg", "kJ/kg", "MJ/kg", "kcal/kg", "BTU/lb"])
_add("htc", {"W/m²K": 1, "W/(m²·K)": 1, "W/m²·K": 1, "kcal/(h·m²·K)": 1.163, "BTU/(h·ft²·°F)": 5.678263341},
     ["W/m²K", "kcal/(h·m²·K)", "BTU/(h·ft²·°F)"])
_add("conductivity", {"W/m·K": 1, "W/(m·K)": 1, "kcal/(h·m·K)": 1.163, "BTU/(h·ft·°F)": 1.730734908},
     ["W/m·K", "kcal/(h·m·K)", "BTU/(h·ft·°F)"])
_add("heatflux", {"W/m²": 1, "kW/m²": 1e3, "MW/m²": 1e6}, ["W/m²", "kW/m²", "MW/m²"])
_add("stiffness", {"N/m": 1, "N/mm": 1e3, "kN/m": 1e3, "kN/mm": 1e6, "lbf/in": 175.1268352},
     ["N/m", "N/mm", "kN/mm", "lbf/in"])
_add("inertia", {"kg·m²": 1, "kg·cm²": 1e-4, "kg·mm²": 1e-6}, ["kg·mm²", "kg·cm²", "kg·m²"])
_add("areamoment", {"m⁴": 1, "mm⁴": 1e-12, "cm⁴": 1e-8, "in⁴": 4.162314256e-7}, ["mm⁴", "cm⁴", "m⁴", "in⁴"])
_add("sif", {"Pa√m": 1, "MPa√m": 1e6, "ksi√in": 1.098843e6}, ["MPa√m", "ksi√in"])
_add("accel", {"m/s²": 1, "mm/s²": 1e-3}, ["mm/s²", "m/s²"])

_ALIAS = {"Nm": "N·m", "kNm": "kN·m", "Nmm": "N·mm", "rpm": "d/dk", "um": "µm", "uF": "µF", "uH": "µH", "ohm": "Ω",
          "l": "L", "sa": "h", "min": "dk"}


def dim(unit):
    d = UNITS.get(unit)
    return d[0] if d else None


def compatible(a, b):
    """İki birim birbirine çevrilebilir mi (aynı birim her zaman uyumlu)."""
    if a == b:
        return True
    da, db = dim(a), dim(b)
    if da is None or db is None:
        return False
    return da == db


def convert(x, src, dst):
    """x'i src biriminden dst birimine çevirir; uyumsuzsa ValueError."""
    if src == dst:
        return x
    if not compatible(src, dst):
        raise ValueError(f"{src} → {dst}")
    _, f1, o1 = UNITS[src]
    _, f2, o2 = UNITS[dst]
    return (x * f1 + o1 - o2) / f2


def choices(unit):
    """Sonuç birimi için menüde önerilecek birimler (kendisi dahil); sıcaklık ve bilinmeyen birimde boş."""
    d = dim(unit)
    if d is None or d == "temperature":
        return []
    menu = CHOICES.get(d) or []
    out = [u for u in menu if u in UNITS]
    if unit not in out:
        out.insert(0, unit)
    return out if len(out) > 1 else []


# ------------------------------------------------------------------ girdi: "5 kN" gibi birimli yazım
_UNIT_RE = None


def _unit_re():
    global _UNIT_RE
    if _UNIT_RE is None:
        names = sorted(set(UNITS) | set(_ALIAS), key=len, reverse=True)
        _UNIT_RE = re.compile(r"^(.*?)\s*(" + "|".join(re.escape(u) for u in names) + r")\s*$")
    return _UNIT_RE


def split_unit(text):
    """'5 kN' → ('5', 'kN'); birim yoksa (text, None). 'pi' gibi adları birim saymaz."""
    s = str(text).strip()
    m = _unit_re().match(s)
    if not m or not m.group(1).strip():
        return s, None
    num, u = m.group(1).strip(), m.group(2)
    if num.endswith(("*", "/", "+", "-", "(")):
        return s, None
    return num, _ALIAS.get(u, u)


def to_field(x, typed_unit, field_unit):
    """Yazılan birimdeki değeri alanın birimine çevirir; çevrilemezse None."""
    if typed_unit is None or typed_unit == field_unit:
        return x
    try:
        return convert(x, typed_unit, field_unit)
    except (ValueError, KeyError):
        return None


# ------------------------------------------------------------------ sonuç gösterimi
def _prefs():
    try:
        from .config import prefs
        return prefs
    except Exception:       # noqa: BLE001
        return None


def preferred(unit):
    """Sonuçlarda bu birim yerine gösterilecek birim (tercih yoksa kendisi)."""
    p = _prefs()
    m = (p.get("units") or {}) if p else {}
    u = m.get(unit)
    return u if u and u != unit and compatible(unit, u) and dim(unit) != "temperature" else unit


def set_preferred(unit, shown):
    p = _prefs()
    if p is None:
        return
    m = dict(p.get("units") or {})
    if not shown or shown == unit:
        m.pop(unit, None)
    else:
        m[unit] = shown
    p.set("units", m)


def display(unit, x):
    """(değer, birim) → gösterilecek (değer, birim). Sayı olmayan değer olduğu gibi döner."""
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not unit:
        return x, unit
    u = preferred(unit)
    if u == unit or x != x:
        return x, unit
    try:
        return convert(x, unit, u), u
    except (ValueError, KeyError):
        return x, unit


def install():
    """Calc.show'un (çizim etiketleri, ağaç, rapor) sonuçları seçilen birimde yazması için kanca."""
    from .calc import base
    base.DISPLAY = display
