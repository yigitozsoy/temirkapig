"""Hesap tanımı: girdiler, çıktılar ve hesap işlevi. Arayüz formu bu tanımdan kendiliğinden kurulur.

Metinler (Türkçe, English) ikilisi. Hesap işlevi girdileri tanımdaki birimlerle alır, çıktıları tanımdaki
birimlerle döndürür (birim dönüşümü işlevin içinde, açıkça)."""
import html
import math
import re
from dataclasses import dataclass, field


class CalcError(ValueError):
    """Girdiler fiziksel olarak anlamsız (ör. TH <= TL); mesaj (Türkçe, English)."""

    def __init__(self, tr, en=None):
        super().__init__(tr)
        self.pair = (tr, en or tr)


@dataclass
class In:
    key: str
    sym: str
    name: tuple
    unit: str
    default: float
    lo: float = 0.0
    hi: float = 1e9
    dec: int = 3
    step: float = 1.0
    choices: tuple = ()          # ((değer, etiket), ...) verilirse açılır liste; etiket metin ya da (TR, EN)
    show: object = None          # show(v) -> bool: girdi yalnız bu koşulda görünür (ör. kesit tipine göre ölçüler)

    def visible(self, v):
        try:
            return self.show is None or bool(self.show(v))
        except (KeyError, TypeError, ValueError):
            return True

    def choice_label(self, x, tr=True):
        if not self.choices:
            return None
        val, lab = min(self.choices, key=lambda c: abs(c[0] - x))
        return fmt(lab, tr)


@dataclass
class Out:
    key: str
    sym: str
    name: tuple
    unit: str = ""
    formula: str = ""


@dataclass
class Calc:
    id: str
    module: str
    name: tuple
    desc: tuple
    inputs: list
    outputs: list
    fn: object = None
    refs: tuple = field(default_factory=tuple)
    parts: list = field(default_factory=list)   # [(anahtar, (TR, EN)), ...]: numaralı parça adları (3B, ağaç)

    def part_name(self, key):
        return next((n for k, n in self.parts if k == key), None)

    def show(self, key, x, tr=True):
        """Değer + birim; seçmeli girdide etiket (M16, 8.8)."""
        if isinstance(x, (tuple, str)):              # metin sonuç ("yalnız fark kuvvetlendiricide"): birim eklenmez
            return fmt(x, tr)
        for i in self.inputs:
            if i.key == key and i.choices:
                return i.choice_label(x, tr)
        unit = next((d.unit for d in self.inputs + self.outputs if d.key == key), "")
        return f"{fmt(x, tr)} {unit}".strip()

    def defaults(self):
        return {i.key: i.default for i in self.inputs}

    def run(self, values):
        v = self.defaults()
        v.update({k: float(x) for k, x in values.items() if k in v})
        return self.fn(v)


@dataclass
class Case:
    """Doğrulama örneği: kaynaktan (ders kitabı örneği, standart tablosu, elle hesap) bilinen sonuç.

    inputs yalnız varsayılandan farklı girdiler; expect çıktı anahtarı -> beklenen sayı. tol bağıl tolerans
    (kitap 3-4 basamak yuvarladığı için varsayılan %1). Doğrulama penceresi ve duman testi CASES'i çalıştırır."""
    calc: str
    title: tuple
    inputs: dict
    expect: dict
    tol: float = 0.01
    source: str = ""


_SUB = re.compile(r"([A-Za-zα-ωΑ-Ω])_([A-Za-z0-9α-ωçğıöşü]+(?:,[0-9]+)?)")


def formula_html(s):
    """Formül metni → HTML: 'M_d1·i' → M<sub>d1</sub>·i (arayüz ve rapor)."""
    return _SUB.sub(lambda m: f"{m.group(1)}<sub>{m.group(2)}</sub>", html.escape(s, quote=False))


def fmt(x, tr=True, digits=4):
    """Sayıyı anlamlı basamakla yazar; Türkçede ondalık virgül. Metin çıktıları olduğu gibi döner."""
    if isinstance(x, (tuple, list)):
        return x[0] if tr else x[-1]
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "—"
    if x == 0:
        return "0"
    ax = abs(x)
    if 1e-3 <= ax < 1e6:
        s = f"{x:.{digits}g}"
        if "e" in s:
            s = f"{x:.0f}"
    else:
        m, e = f"{x:.{digits - 1}e}".split("e")
        sup = str(int(e)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
        s = f"{m}·10{sup}"
    return s.replace(".", ",") if tr else s
