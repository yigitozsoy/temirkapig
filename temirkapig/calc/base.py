"""Hesap tanımı: girdiler, çıktılar ve hesap işlevi. Arayüz formu bu tanımdan kendiliğinden kurulur.

Metinler (Türkçe, English) ikilisi. Hesap işlevi girdileri tanımdaki birimlerle alır, çıktıları tanımdaki
birimlerle döndürür (birim dönüşümü işlevin içinde, açıkça)."""
import copy
import html
import math
import re
from dataclasses import dataclass, field

KINDS = ("num", "text", "table", "matrix")
MAX_ROWS = 500                   # tablo / matris en çok satır (ve sütun) sayısı


def _cap(s, turkish):
    """İlk harfi büyüt. Simgeyle başlayan adlar (x yönünde, p₁'de, a₀, s₁→s₂), kısaltmalar (pH) ve "von Mises"
    olduğu gibi kalır; Türkçede i → İ."""
    if not s or not s[0].islower():
        return s
    w = s.split(" ", 1)[0]
    if len(w) == 1 or not w.isalpha() or any(ch.isupper() for ch in w) or w in ("von", "de", "van"):
        return s
    if turkish and s[0] in "iı":
        return ("İ" if s[0] == "i" else "I") + s[1:]
    return s[0].upper() + s[1:]


def cap_name(name):
    """(TR, EN) görünen ad: ikisinin de ilk harfi büyük."""
    if isinstance(name, tuple) and len(name) == 2 and all(isinstance(x, str) for x in name):
        return (_cap(name[0], True), _cap(name[1], False))
    return name


class CalcError(ValueError):
    """Girdiler fiziksel olarak anlamsız (ör. TH <= TL); mesaj (Türkçe, English)."""

    def __init__(self, tr, en=None):
        super().__init__(tr)
        self.pair = (tr, en or tr)


DISPLAY = None       # units.install(): (birim, değer) -> (değer, birim); sonuçların gösterim birimi


@dataclass
class In:
    """name ilk harfi büyük olarak tutulur (cap_name): eski dersler küçük harfle yazılmıştı, arayüz tek biçim görsün."""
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
    kind: str = "num"            # "num" sayı · "text" ifade / metin (str) · "table" veri tablosu · "matrix" matris
    cols: tuple = ()             # tablo sütun başlıkları (sembol), ör. ("x", "y"); boşsa sütun sayısı serbest

    def __post_init__(self):
        self.name = cap_name(self.name)

    def coerce(self, x):
        """Kayıttan / dosyadan / arayüzden gelen değeri girdinin türüne çevirir; olmuyorsa ValueError / TypeError.
        Tablo ve matris: satır listesi [[...], ...], dikdörtgen, sonlu sayılar."""
        if self.kind == "num":
            return float(x)
        if self.kind == "text":
            if not isinstance(x, str):
                raise TypeError("metin bekleniyor")
            return x[:4000]
        if not isinstance(x, (list, tuple)) or not x or len(x) > MAX_ROWS:
            raise ValueError("tablo bekleniyor")
        rows = [[float(c) for c in row] for row in x]
        n = len(rows[0])
        if not 0 < n <= MAX_ROWS or any(len(row) != n for row in rows) or any(
                not math.isfinite(c) for row in rows for c in row):
            raise ValueError("tablo dikdörtgen ve sonlu olmalı")
        if self.kind == "table" and self.cols and n != len(self.cols):
            raise ValueError("sütun sayısı tutmuyor")
        return rows

    def text(self, x, tr=True, digits=6):
        """Girdi değerinin kısa yazımı (rapor tablosu, kopyalama, doğrulama penceresi)."""
        if self.kind == "text":
            return str(x)
        if self.kind in ("table", "matrix"):
            try:
                n, m = len(x), len(x[0])
            except (TypeError, IndexError):
                return "—"
            if self.kind == "matrix":
                return f"{n}×{m} matris" if tr else f"{n}×{m} matrix"
            return f"{n} satır" if tr else f"{n} rows"
        if self.choices:
            return self.choice_label(x, tr)
        return f"{fmt(x, tr, digits)} {self.unit}".strip()

    def full_text(self, x, tr=True, digits=6):
        """Değerin tamamı: tablo / matris [1 2; 3 4] biçiminde (doğrulama adımı, rapor), diğerleri text() gibi."""
        if self.kind in ("table", "matrix") and isinstance(x, (list, tuple)):
            return "[" + "; ".join(" ".join(fmt(float(c), tr, digits) for c in row) for row in x) + "]"
        return self.text(x, tr, digits)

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

    def __post_init__(self):
        self.name = cap_name(self.name)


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

    def __post_init__(self):
        self.parts = [(k, cap_name(n)) for k, n in self.parts]

    def part_name(self, key):
        return next((n for k, n in self.parts if k == key), None)

    def show(self, key, x, tr=True):
        """Değer + birim; seçmeli girdide etiket (M16, 8.8)."""
        if isinstance(x, list):                      # tablo / matris girdisi
            i = self.inp(key)
            return i.text(x, tr) if i is not None else "—"
        if isinstance(x, (tuple, str)):              # metin sonuç ("yalnız fark kuvvetlendiricide"): birim eklenmez
            return fmt(x, tr)
        for i in self.inputs:
            if i.key == key and i.choices:
                return i.choice_label(x, tr)
        unit = next((d.unit for d in self.inputs + self.outputs if d.key == key), "")
        if DISPLAY is not None and any(o.key == key for o in self.outputs):
            x, unit = DISPLAY(unit, x)               # kullanıcının seçtiği sonuç birimi (units.display)
        return f"{fmt(x, tr)} {unit}".strip()

    def inp(self, key):
        return next((i for i in self.inputs if i.key == key), None)

    def defaults(self):
        return {i.key: (i.default if i.kind == "num" else copy.deepcopy(i.default)) for i in self.inputs}

    def coerce(self, values, keep_bad=False):
        """Bilinen girdileri türüne çevirir; çevrilemeyen atılır (keep_bad=False) ya da ValueError (True)."""
        out = {}
        for i in self.inputs:
            if i.key in (values or {}):
                try:
                    out[i.key] = i.coerce(values[i.key])
                except (TypeError, ValueError):
                    if keep_bad:
                        raise
        return out

    def run(self, values):
        v = self.defaults()
        v.update(self.coerce(values, keep_bad=True))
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
