"""Güvenli matematik ifadesi: kullanıcının yazdığı f(x), y' = f(t, y), g(x, y)… metnini eval kullanmadan, numpy ile
dizi üzerinde hesaplanabilen bir işleve çevirir.

İzin verilenler: sayılar, + − * / ** ^ (üs), %, parantez, değişkenler (names), sabitler (pi, e) ve FUNCS'taki işlevler.
Ondalık ayırıcı nokta: virgül işlev bağımsız değişkenlerini ayırır (atan2(y, x)). Hatalı ifade CalcError (TR, EN).

    f = compile_expr("x^2*sin(x)", ("x",))
    f(x=np.linspace(0, 1, 5))  →  dizi
"""
import ast
import math

import numpy as np

from .base import CalcError

FUNCS = {
    "sin": np.sin, "cos": np.cos, "tan": np.tan, "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan,
    "atan2": np.arctan2, "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh, "exp": np.exp, "log": np.log,
    "ln": np.log, "log10": np.log10, "log2": np.log2, "sqrt": np.sqrt, "abs": np.abs, "sign": np.sign,
    "floor": np.floor, "ceil": np.ceil, "min": np.minimum, "max": np.maximum, "hypot": np.hypot, "pow": np.power,
    "deg": np.degrees, "rad": np.radians,
}
CONSTS = {"pi": math.pi, "e": math.e}
_BIN = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power,
        ast.Mod: np.mod}
_UN = {ast.USub: np.negative, ast.UAdd: lambda a: a}
_REPL = {"^": "**", "×": "*", "·": "*", "−": "-", "÷": "/", "π": "pi", "²": "**2", "³": "**3"}


def _norm(s):
    s = str(s or "").strip()
    for a, b in _REPL.items():
        s = s.replace(a, b)
    return s


class Expr:
    """Derlenmiş ifade: çağrılınca değişkenleri anahtar sözcükle alır, sayı ya da numpy dizisi döndürür."""

    def __init__(self, src, fn, used):
        self.src, self._fn, self.used = src, fn, used

    def __call__(self, **kw):
        with np.errstate(all="ignore"):
            return self._fn(kw)

    def scalar(self, **kw):
        y = float(np.asarray(self(**kw), dtype=float))
        if not math.isfinite(y):
            raise CalcError(f"İfade bu noktada tanımsız: {self.src}", f"Expression undefined at this point: {self.src}")
        return y


def compile_expr(src, names=("x",)):
    """Metni Expr'e çevirir. names: izin verilen değişken adları."""
    s = _norm(src)
    if not s:
        raise CalcError("İfade boş", "Expression is empty")
    if len(s) > 500:
        raise CalcError("İfade çok uzun (en çok 500 karakter)", "Expression too long (500 characters max)")
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        raise CalcError(f"İfade okunamadı: {src}  (ondalık ayırıcı nokta; üs için ^ ya da **)",
                        f"Cannot parse expression: {src}  (decimal point; ^ or ** for powers)") from None
    used = set()
    names = tuple(names)

    def build(n):
        if isinstance(n, ast.Expression):
            return build(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            v = float(n.value)
            return lambda kw: v
        if isinstance(n, ast.Name):
            if n.id in names:
                used.add(n.id)
                k = n.id
                return lambda kw: kw[k]
            if n.id in CONSTS:
                v = CONSTS[n.id]
                return lambda kw: v
            raise CalcError(f"Bilinmeyen ad: {n.id}  (değişkenler: {', '.join(names)})",
                            f"Unknown name: {n.id}  (variables: {', '.join(names)})")
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            f, a, b = _BIN[type(n.op)], build(n.left), build(n.right)
            return lambda kw: f(a(kw), b(kw))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            f, a = _UN[type(n.op)], build(n.operand)
            return lambda kw: f(a(kw))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            if n.func.id not in FUNCS:
                raise CalcError(f"Bilinmeyen işlev: {n.func.id}", f"Unknown function: {n.func.id}")
            f, args = FUNCS[n.func.id], [build(a) for a in n.args]
            if not 1 <= len(args) <= 2:
                raise CalcError(f"{n.func.id}: bağımsız değişken sayısı yanlış", f"{n.func.id}: wrong number of arguments")
            if len(args) == 1:
                a = args[0]
                return lambda kw: f(a(kw))
            a, b = args
            return lambda kw: f(a(kw), b(kw))
        raise CalcError(f"İfadede izin verilmeyen öğe: {src}", f"Element not allowed in expression: {src}")

    return Expr(str(src), build(tree), used)
