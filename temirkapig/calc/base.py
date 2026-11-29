"""Hesap tanımı: girdiler, çıktılar ve hesap işlevi. Arayüz formu bu tanımdan kendiliğinden kurulur.

Metinler (Türkçe, English) ikilisi. Hesap işlevi girdileri tanımdaki birimlerle alır, çıktıları tanımdaki
birimlerle döndürür (birim dönüşümü işlevin içinde, açıkça)."""
import math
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
