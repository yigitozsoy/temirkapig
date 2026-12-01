"""Denklem makinesi: kullanıcının yazdığı denklem takımını (EES gibi) eşzamanlı çözer.

    D = 0.05; V = 2; rho = rho_l(T); T = 60
    Re = rho*V*D/mu_l(T)
    f = f_moody(Re, 0.045e-3/D)
    dP = f*L/D*rho*V^2/2/1000; L = 100

Kurallar: her satır (ya da ';' ile ayrılmış her parça) bir denklem "sol = sağ"; sıra önemsizdir. Açıklama '//' ile ya da
{ ... } arasında. Değişken adı harf / rakam / _; T[1] gibi dizin de olur. Sabitler ad# (g#, R#), işlevler eqlib.FUNCS.

Yöntem: denklem–değişken eşleştirmesi (artırma yolu) → bağımlılık çizgesi → güçlü bağlı bileşenler (Tarjan) =
sırayla çözülecek bloklar. Tek değişkenli blok: açık atama ya da Newton + aralık arama; çok değişkenli blok: sayısal
Jacobian'lı sönümlü Newton. Eşleşmeyen denklem / değişken "fazla / eksik belirlenmiş" diye satır numarasıyla bildirilir."""
import ast
import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import eqlib
from .base import CalcError

_REPL = (("^", "**"), ("×", "*"), ("·", "*"), ("−", "-"), ("÷", "/"), ("π", "pi"), ("²", "**2"), ("³", "**3"))
_CONST = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)#")
_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}
MAX_VARS = 400


class EvalError(ArithmeticError):
    pass


def _strip_comments(text):
    text = re.sub(r"\{[^}]*\}", lambda m: "\n" * m.group(0).count("\n"), text)
    return [ln.split("//", 1)[0] for ln in text.split("\n")]


@dataclass
class Eq:
    line: int                    # 1'den başlayan satır no
    src: str
    lhs: object                  # env -> float
    rhs: object
    vars: set
    assign: str = None           # "x = ifade" biçiminde, x yalnız solda: açık atama adayı
    unit: str = ""               # sağ taraf birimli tek işlev çağrısıysa (h = h_PT(P, T) → kJ/kg) atanan değişkenin birimi
    same: tuple = ()             # sağ taraf yalnız değişkenlerin toplamı / farkıysa onlar (birim aktarımı için)

    def resid(self, env):
        a, b = self.lhs(env), self.rhs(env)
        return a - b, max(1.0, abs(a), abs(b))


def _compile(node, src, line):
    """AST → (env -> float) kapanışı ve kullandığı değişken adları."""
    used = set()

    def bad(tr, en):
        return CalcError(f"{line}. satır: {tr}  ({src.strip()})", f"Line {line}: {en}  ({src.strip()})")

    def build(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            v = float(n.value)
            return lambda env: v
        if isinstance(n, ast.Name):
            if n.id.startswith("C__"):
                name = n.id[3:]
                if name not in eqlib.CONSTS:
                    raise bad(f"bilinmeyen sabit {name}#", f"unknown constant {name}#")
                v = eqlib.CONSTS[name][0]
                return lambda env: v
            if n.id == "pi":
                return lambda env: math.pi
            if n.id in eqlib.FUNCS:
                raise bad(f"{n.id} bir işlev: {n.id}(…) diye yaz", f"{n.id} is a function: write {n.id}(…)")
            used.add(n.id)
            k = n.id
            return lambda env: env[k]
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            sl = n.slice
            if isinstance(sl, ast.Constant) and isinstance(sl.value, int):
                k = f"{n.value.id}[{sl.value}]"
                used.add(k)
                return lambda env: env[k]
            raise bad("dizin tam sayı olmalı: T[1]", "index must be an integer: T[1]")
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            f, a, b = _BIN[type(n.op)], build(n.left), build(n.right)
            return lambda env: f(a(env), b(env))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            a = build(n.operand)
            return (lambda env: -a(env)) if isinstance(n.op, ast.USub) else a
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            name = n.func.id
            F = eqlib.FUNCS.get(name)
            if F is None:
                raise bad(f"bilinmeyen işlev {name}", f"unknown function {name}")
            if F.args != ("*",) and len(n.args) != len(F.args):
                raise bad(f"{F.sig(name)}: {len(F.args)} bağımsız değişken ister",
                          f"{F.sig(name)} takes {len(F.args)} arguments")
            fn = F.fn
            if F.spec is not None:                       # ilk bağımsız değişken ad: tür / yakıt
                a0 = n.args[0]
                if isinstance(a0, ast.Name):
                    label = a0.id
                elif isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                    label = a0.value
                else:
                    raise bad(f"{F.sig(name)}: ilk bağımsız değişken ad olmalı (ör. CO2)",
                              f"{F.sig(name)}: the first argument must be a name (e.g. CO2)")
                try:
                    key = F.spec(label)
                except CalcError as e:
                    raise bad(e.pair[0], e.pair[1]) from None
                fn = (lambda f, k: (lambda *a: f(k, *a)))(F.fn, key)
                if len(n.args) == 1:
                    c = float(fn())
                    return lambda env: c
                n_args = n.args[1:]
            else:
                n_args = n.args
            args = [build(a) for a in n_args]
            if len(args) == 1:
                a0 = args[0]
                return lambda env: float(fn(a0(env)))
            return lambda env: float(fn(*[a(env) for a in args]))
        raise bad("izin verilmeyen öğe", "element not allowed")

    return build(node), used


def _terms(n):
    """a, a + b − c gibi yalnız değişkenlerden oluşan toplam → değişken adları; başka biçimde ()."""
    if isinstance(n, ast.Name) and not n.id.startswith("C__") and n.id != "pi":
        return (n.id,)
    if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and isinstance(n.slice, ast.Constant):
        return (f"{n.value.id}[{n.slice.value}]",)
    if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub)):
        a, b = _terms(n.left), _terms(n.right)
        return a + b if a and b else ()
    return ()


def propagate_units(eqs, units):
    """x = y ya da x = a + b − c satırlarında birimi aktarır (terimlerin birimi aynıysa). units yerinde güncellenir."""
    for _ in range(6):
        grew = False
        for e in eqs:
            if e.assign and e.assign not in units and e.same:
                us = {units.get(t) for t in e.same}
                if len(us) == 1 and None not in us:
                    units[e.assign] = us.pop()
                    grew = True
        if not grew:
            break
    return units


def parse(text):
    """Metin → [Eq]. Sözdizimi hatasında CalcError (satır numarasıyla)."""
    eqs = []
    for ln, raw in enumerate(_strip_comments(str(text or "")), 1):
        for part in raw.split(";"):
            s = part.strip()
            if not s:
                continue
            t = s
            for a, b in _REPL:
                t = t.replace(a, b)
            t = _CONST.sub(lambda m: "C__" + m.group(1), t)
            sides = re.split(r"(?<![<>=!])=(?!=)", t)
            if len(sides) != 2 or not sides[0].strip() or not sides[1].strip():
                raise CalcError(f"{ln}. satır: denklem tek '=' içermeli  ({s})",
                                f"Line {ln}: an equation needs exactly one '='  ({s})")
            try:
                L = ast.parse(sides[0].strip(), mode="eval").body
                R = ast.parse(sides[1].strip(), mode="eval").body
            except SyntaxError:
                raise CalcError(f"{ln}. satır okunamadı (ondalık ayırıcı nokta; üs ^)  ({s})",
                                f"Line {ln} cannot be parsed (decimal point; ^ for powers)  ({s})") from None
            lf, lu = _compile(L, s, ln)
            rf, ru = _compile(R, s, ln)
            assign, unit = None, ""
            if isinstance(L, (ast.Name, ast.Subscript)) and len(lu) == 1 and not (lu & ru):
                assign = next(iter(lu))
                if isinstance(R, ast.Call) and isinstance(R.func, ast.Name) and R.func.id in eqlib.FUNCS:
                    unit = eqlib.FUNCS[R.func.id].unit
            eqs.append(Eq(ln, s, lf, rf, lu | ru, assign, unit, _terms(R) if assign else ()))
    return eqs


@dataclass
class Result:
    values: dict
    order: list                  # değişkenler ilk görünüş sırasıyla
    blocks: list                 # [(denklem indeksleri, değişkenler)] çözüm sırası
    resid: list                  # her denklem için ölçekli kalan
    eqs: list
    fixed: dict = field(default_factory=dict)

    @property
    def units(self):
        """İşlev çağrısından çıkan birimler: {değişken: birim}."""
        return {e.assign: e.unit for e in self.eqs if e.assign and e.unit}

    @property
    def max_resid(self):
        return max((abs(r) for r in self.resid), default=0.0)


# ------------------------------------------------------------------ yapı
def _match(eqs, unknown):
    """Denklem → değişken eşleştirmesi (Kuhn artırma yolu). Döner: {denklem: değişken}."""
    var_of = {}                   # değişken -> denklem
    adj = [sorted(e.vars & unknown) for e in eqs]

    def aug(i, seen):
        for v in adj[i]:
            if v in seen:
                continue
            seen.add(v)
            if v not in var_of or aug(var_of[v], seen):
                var_of[v] = i
                return True
        return False
    for i in range(len(eqs)):
        if eqs[i].assign in unknown and eqs[i].assign not in var_of:     # açık atamayı öncele
            var_of[eqs[i].assign] = i
    for i in range(len(eqs)):
        if i not in var_of.values():
            aug(i, set())
    return {i: v for v, i in var_of.items()}


def _blocks(eqs, match, unknown):
    """Tarjan: güçlü bağlı bileşenler, bağımlılıklar önce."""
    owner = {v: i for i, v in match.items()}
    nodes = sorted(match)
    deps = {i: [owner[v] for v in eqs[i].vars & unknown if owner[v] != i] for i in nodes}
    index, low, stack, on, out = {}, {}, [], set(), []
    counter = [0]

    def strong(v):
        work = [(v, iter(deps[v]))]
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        while work:
            node, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(deps[w])))
                    break
                if w in on:
                    low[node] = min(low[node], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == node:
                            break
                    out.append(sorted(comp))
    for n in nodes:
        if n not in index:
            strong(n)
    return out


def _lines(eqs, idx):
    return ", ".join(str(eqs[i].line) for i in sorted(idx, key=lambda i: eqs[i].line))


# ------------------------------------------------------------------ sayısal çözüm
def _safe(eq, env):
    try:
        r, s = eq.resid(env)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError, KeyError, CalcError):
        return float("nan"), 1.0
    if isinstance(r, complex):
        return float("nan"), 1.0
    return r, s


def _clamp(x, lo, hi):
    return min(max(x, lo), hi)


def _tear(eqs, comp, match):
    """Blok içinde yırtma: açık atamalar sırayla hesaplanır, yalnız kalan değişkenler (yırtık) yinelenir.
    Döner: (yırtık değişkenler, [(atama denklemi, değişken)], kalan denklemleri)."""
    bvars = {match[i] for i in comp}
    assign = [i for i in comp if eqs[i].assign == match[i]]
    resid = [i for i in comp if eqs[i].assign != match[i]]
    tears = [match[i] for i in resid]
    known = set(tears)
    seq, todo = [], list(assign)
    while todo:
        ready = [i for i in todo if (eqs[i].vars & bvars) - {match[i]} <= known]
        if not ready:                               # döngü: bir atamayı yırtık yap
            i = todo.pop(0)
            tears.append(match[i])
            resid.append(i)
            known.add(match[i])
            continue
        for i in ready:
            todo.remove(i)
            seq.append((i, match[i]))
            known.add(match[i])
    return tears, seq, resid


def _scalar(F, guess, lo, hi, tol):
    """F(x) = 0: sönümlü Newton, olmazsa tahminden genişleyen aralık arama + ikiye bölme. Döner: x ya da None."""
    x = _clamp(guess, lo, hi)
    fx = F(x)
    for _ in range(80):
        if math.isfinite(fx) and abs(fx) < tol:
            return x
        h = 1e-7 * max(1.0, abs(x))
        d = (F(x + h) - F(x - h)) / (2 * h)
        if not (math.isfinite(fx) and math.isfinite(d)) or d == 0:
            break
        step, lam = -fx / d, 1.0
        while lam > 1e-4:
            xn = _clamp(x + lam * step, lo, hi)
            fn = F(xn)
            if math.isfinite(fn) and abs(fn) < abs(fx):
                break
            lam *= 0.5
        else:
            break
        x, fx = xn, fn
    a = _clamp(guess, lo, hi)
    fa = F(a)
    span = max(1.0, abs(a)) * 0.1
    for _ in range(80):
        for b in (a + span, a - span, a * (1 + span) if a else span, a / (1 + span) if a else -span):
            b = _clamp(b, lo, hi)
            fb = F(b)
            if math.isfinite(fa) and math.isfinite(fb) and fa * fb <= 0:
                for _ in range(300):
                    m = 0.5 * (a + b)
                    fm = F(m)
                    if not math.isfinite(fm):
                        break
                    if fa * fm <= 0:
                        b, fb = m, fm
                    else:
                        a, fa = m, fm
                    if abs(fm) < tol or abs(b - a) <= 1e-15 * max(1.0, abs(m)):
                        return m
                return None
        span *= 1.7
        if not math.isfinite(fa):
            a = _clamp(guess + span, lo, hi)
            fa = F(a)
    return None


def _solve_block(eqs, comp, match, env, guess, bounds, tol):
    tears, seq, resid = _tear(eqs, comp, match)
    inf = (-math.inf, math.inf)

    def run(z):
        for v, q in zip(tears, z):
            env[v] = float(q)
        for i, v in seq:
            try:
                x = float(eqs[i].rhs(env))
            except (ValueError, ZeroDivisionError, OverflowError, TypeError, CalcError):
                return None
            if not math.isfinite(x):
                return None
            env[v] = x
        out = []
        for i in resid:
            r, sc = _safe(eqs[i], env)
            out.append(r / sc)
        return out

    if not tears:                                   # yalnız açık atama (tek denklemli blok)
        if run([]) is None:
            raise EvalError("tanımsız")
        return
    if len(tears) == 1:
        v = tears[0]
        lo, hi = bounds.get(v, inf)

        def F(x):
            out = run([x])
            return out[0] if out is not None else float("nan")
        x = _scalar(F, guess.get(v, 1.0), lo, hi, tol)
        if x is None:
            raise EvalError("yakınsamadı")
        run([x])
        return
    n = len(tears)
    lo = np.array([bounds.get(v, inf)[0] for v in tears])
    hi = np.array([bounds.get(v, inf)[1] for v in tears])
    x = np.clip(np.array([guess.get(v, 1.0) for v in tears], float), lo, hi)

    def F(z):
        out = run(z)
        return np.array(out) if out is not None else np.full(n, np.nan)
    fx = F(x)
    for _ in range(200):
        if not np.all(np.isfinite(fx)):
            raise EvalError("tanımsız")
        if float(np.max(np.abs(fx))) < tol:
            run(x)
            return
        J = np.empty((n, n))
        for j in range(n):
            h = 1e-7 * max(1.0, abs(x[j]))
            xp, xm = x.copy(), x.copy()
            xp[j] += h
            xm[j] -= h
            J[:, j] = (F(xp) - F(xm)) / (2 * h)
        if not np.all(np.isfinite(J)):
            raise EvalError("Jacobian tanımsız")
        try:
            step = np.linalg.solve(J, -fx)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(J, -fx, rcond=None)[0]
        lam, f0 = 1.0, float(np.sum(fx ** 2))
        while lam > 1e-6:
            xn = np.clip(x + lam * step, lo, hi)
            fn = F(xn)
            if np.all(np.isfinite(fn)) and float(np.sum(fn ** 2)) < f0 * (1 - 1e-4 * lam):
                break
            lam *= 0.5
        else:
            break
        x, fx = xn, fn
    run(x)
    raise EvalError("yakınsamadı")


def solve(text, guess=None, bounds=None, fixed=None, tol=1e-10):
    """Denklem takımını çözer. guess / bounds değişken başına tahmin ve (alt, üst) sınır; fixed: dışarıdan verilen
    (parametrik tablo) değişkenler. Döner: Result. Hata: CalcError (TR, EN)."""
    guess, bounds, fixed = dict(guess or {}), dict(bounds or {}), dict(fixed or {})
    eqs = parse(text)
    if not eqs:
        raise CalcError("Denklem yok", "No equations")
    order = []
    for e in eqs:
        for v in sorted(e.vars, key=lambda v: e.src.find(v.split("[")[0])):
            if v not in order:
                order.append(v)
    if len(order) > MAX_VARS:
        raise CalcError(f"En çok {MAX_VARS} değişken", f"At most {MAX_VARS} variables")
    if fixed:                                       # tablodan verilen değişkenin "x = sayı" satırı atlanır
        eqs = [e for e in eqs if not (e.assign in fixed and e.vars == {e.assign})]
    unknown = set(order) - set(fixed)
    for i, e in enumerate(eqs):
        if not (e.vars & unknown):
            raise CalcError(f"{e.line}. satırda bilinmeyen kalmadı (değişken hem tabloda hem denklemde mi?)",
                            f"Line {e.line} has no unknown left (variable set both in the table and an equation?)")
    match = _match(eqs, unknown)
    if len(match) < len(eqs) or len(match) < len(unknown):
        free = sorted(unknown - set(match.values()), key=order.index)
        extra = [i for i in range(len(eqs)) if i not in match]
        tr, en = [], []
        if free:
            tr.append(f"belirsiz değişken: {', '.join(free)} (denklem eksik)")
            en.append(f"undetermined: {', '.join(free)} (missing equations)")
        if extra:
            tr.append(f"fazla denklem: {_lines(eqs, extra)}. satır")
            en.append(f"redundant equation on line {_lines(eqs, extra)}")
        raise CalcError(f"{len(eqs)} denklem, {len(unknown)} bilinmeyen: " + "; ".join(tr),
                        f"{len(eqs)} equations, {len(unknown)} unknowns: " + "; ".join(en))
    blocks = _blocks(eqs, match, unknown)
    env = dict(fixed)
    done = []
    for comp in blocks:
        vars_ = [match[i] for i in comp]
        try:
            _solve_block(eqs, comp, match, env, guess, bounds, tol)
        except EvalError:
            names = ", ".join(vars_)
            raise CalcError(f"{_lines(eqs, comp)}. satır çözülemedi ({names}): tahmin değerini ya da sınırları değiştir",
                            f"Line {_lines(eqs, comp)} could not be solved ({names}): change the guess or bounds") from None
        done.append((comp, vars_))
    resid = []
    for e in eqs:
        r, s = _safe(e, env)
        resid.append(r / s if math.isfinite(r) else math.inf)
    res = Result({v: env[v] for v in order}, order, done, resid, eqs, fixed)
    bad = [i for i, r in enumerate(resid) if not abs(r) < 1e-6]
    if bad:
        raise CalcError(f"{_lines(eqs, bad)}. satır sağlanmadı (kalan büyük): tahmini değiştir",
                        f"Line {_lines(eqs, bad)} not satisfied (large residual): change the guess")
    return res


def parametric(text, var, values, guess=None, bounds=None, fixed=None):
    """Bir değişkeni tarar (EES parametrik tablosu): her değer için çözer, önceki çözümü tahmin olarak kullanır.
    Döner: (sıra listesi, [{değişken: değer} | CalcError])."""
    g = dict(guess or {})
    rows = []
    for x in values:
        try:
            r = solve(text, g, bounds, dict(fixed or {}, **{var: float(x)}))
            g.update(r.values)
            rows.append(r.values)
        except CalcError as e:
            rows.append(e)
    return rows
