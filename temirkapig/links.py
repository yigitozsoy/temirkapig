"""Hesaplar arası bağlantılar: bir hesabın girdisi başka bir hesabın sonucundan gelir (canlı bağ).

Biçim: {hedef_hesap: {girdi: [kaynak_hesap, çıktı]}}. Bağlantılar prefs "links"te (girdiler gibi) ve proje dosyasında
tutulur. Hedef açıldığında kaynak, kaydedilmiş girdileriyle (onun da bağlantıları çözülerek) yeniden hesaplanır, çıktı
hedef girdinin birimine çevrilir ve girdinin aralığına çekilir. Döngü ve derinlik (MAX_DEPTH) denetlenir."""
from . import calc, units
from .calc.base import CalcError

MAX_DEPTH = 12


def _out(c, key):
    return next((o for o in c.outputs if o.key == key), None)


def _inp(c, key):
    return next((i for i in c.inputs if i.key == key and i.kind == "num" and not i.choices), None)


def can_link(src_cid, src_key, dst_cid, dst_key):
    """Kaynak çıktı hedef girdiye bağlanabilir mi (sayı girdi, uyumlu birim, farklı hesap)."""
    if src_cid == dst_cid:
        return False
    s, d = calc.BY_ID.get(src_cid), calc.BY_ID.get(dst_cid)
    if s is None or d is None:
        return False
    o, i = _out(s, src_key), _inp(d, dst_key)
    return o is not None and i is not None and units.compatible(o.unit, i.unit)


def clean(links):
    """Bilinmeyen hesap / anahtar ve uyumsuz birimli bağları atar."""
    out = {}
    if not isinstance(links, dict):
        return out
    for cid, m in links.items():
        if not isinstance(m, dict):
            continue
        for key, src in m.items():
            if isinstance(src, (list, tuple)) and len(src) == 2 and can_link(src[0], src[1], cid, key):
                out.setdefault(cid, {})[key] = [str(src[0]), str(src[1])]
    return out


def upstream(cid, links, seen=None):
    """cid'nin (dolaylı) bağlı olduğu bütün kaynak hesaplar."""
    seen = set() if seen is None else seen
    for src, _k in (links.get(cid) or {}).values():
        if src not in seen:
            seen.add(src)
            upstream(src, links, seen)
    return seen


def would_cycle(src_cid, dst_cid, links):
    """src → dst bağı döngü kurar mı (src zaten dst'ye bağlıysa)."""
    return src_cid == dst_cid or dst_cid in upstream(src_cid, links)


def solve(cid, inputs_all, links, _stack=()):
    """(girdiler, sonuç, durumlar): bağlı girdiler kaynaktan çözülmüş. durum[girdi] = (kaynak, çıktı, hata ya da None).
    Hesap hata verirse sonuç {} olur (hata ayrıca yükseltilmez)."""
    c = calc.BY_ID[cid]
    v = c.defaults()
    v.update(c.coerce((inputs_all or {}).get(cid) or {}))
    state = {}
    for key, (scid, skey) in ((links or {}).get(cid) or {}).items():
        i, s = _inp(c, key), calc.BY_ID.get(scid)
        if i is None or s is None:
            continue
        o = _out(s, skey)
        if scid in _stack or len(_stack) >= MAX_DEPTH or o is None:
            state[key] = (scid, skey, "cycle")
            continue
        _v, r, _st = solve(scid, inputs_all, links, _stack + (cid,))
        x = r.get(skey) if r else None
        if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x:
            state[key] = (scid, skey, "fail")
            continue
        try:
            y = units.convert(float(x), o.unit, i.unit)
        except (ValueError, KeyError):
            state[key] = (scid, skey, "unit")
            continue
        clamped = min(max(y, i.lo), i.hi)
        v[key] = clamped
        state[key] = (scid, skey, "clamped" if clamped != y else None)
    try:
        r = c.run(v)
    except (CalcError, ValueError, ZeroDivisionError, OverflowError, KeyError, TypeError):
        r = {}
    return v, r or {}, state


def describe(scid, skey, tr=True):
    """'Düz dişli çifti › M_d1' gibi kaynak adı."""
    s = calc.BY_ID.get(scid)
    if s is None:
        return scid
    o = _out(s, skey)
    nm = s.name[0] if tr else s.name[-1]
    if o is None:
        return f"{nm} › {skey}"
    on = o.name[0] if tr else o.name[-1]
    return f"{nm} › {on}" + (f" ({o.sym})" if o.sym else "")


def targets(src_cid, src_key):
    """Bu çıktının aktarılabileceği girdiler: [(hesap, girdi), ...], önce sembolü / adı benzeyenler."""
    s = calc.BY_ID[src_cid]
    o = _out(s, src_key)
    if o is None:
        return []
    out = []
    for c in calc.CALCS:
        if c.id == src_cid:
            continue
        for i in c.inputs:
            if _inp(c, i.key) is not None and units.compatible(o.unit, i.unit):
                score = (0 if o.sym and i.sym == o.sym else 1, 0 if i.name[0] == o.name[0] else 1,
                         0 if c.module == s.module else 1)
                out.append((score, c.id, i.key))
    out.sort()
    return [(cid, k) for _s, cid, k in out]


def sources(dst_cid, dst_key):
    """Bu girdiye bağlanabilecek çıktılar: [(hesap, çıktı), ...]."""
    d = calc.BY_ID[dst_cid]
    i = _inp(d, dst_key)
    if i is None:
        return []
    out = []
    for c in calc.CALCS:
        if c.id == dst_cid:
            continue
        for o in c.outputs:
            if units.compatible(o.unit, i.unit):
                score = (0 if i.sym and o.sym == i.sym else 1, 0 if o.name[0] == i.name[0] else 1,
                         0 if c.module == d.module else 1)
                out.append((score, c.id, o.key))
    out.sort()
    return [(cid, k) for _s, cid, k in out]
