"""Proje dosyası (.tmrkpg): açık hesap, hesapların girdileri, sabitlenen karşılaştırma girdileri, not, denklem çözücü
ve hesaplar arası bağlar ("links": {hedef: {girdi: [kaynak, çıktı]}}).

Biçim UTF-8 JSON; sonuçlar yazılmaz (açılınca yeniden hesaplanır, hesap düzeltmeleri eski dosyalara da yansır).
Bilinmeyen hesap / girdi anahtarları sessizce atlanır, eksik girdiler varsayılana döner."""
import json
import os

from . import __version__, calc
from .config import write_json

EXT = ".tmrkpg"
FORMAT = "temirkapig"
VERSION = 1


class ProjectError(ValueError):
    def __init__(self, tr, en):
        super().__init__(tr)
        self.pair = (tr, en)


def _clean(cid, values):
    c = calc.BY_ID.get(cid)
    if c is None or not isinstance(values, dict):
        return None
    return c.coerce(values)                 # bilinen girdiler, türüne çevrilmiş (sayı / metin / tablo); bozuk olan atılır


def _solver(st):
    """Denklem çözücü durumu: metin, değişken bilgisi (tahmin / sınır / birim), parametrik ayarlar; bozuk alan atılır."""
    if not isinstance(st, dict):
        return None
    out = {"text": str(st.get("text") or "")[:200000]}
    vi = st.get("vinfo")
    if isinstance(vi, dict):
        clean = {}
        for k, d in list(vi.items())[:2000]:
            if isinstance(d, dict):
                e = {q: float(d[q]) for q in ("g", "lo", "hi") if isinstance(d.get(q), (int, float))}
                if isinstance(d.get("u"), str) and d["u"]:
                    e["u"] = d["u"][:40]
                if e:
                    clean[str(k)[:80]] = e
        out["vinfo"] = clean
    if isinstance(st.get("param"), dict):
        out["param"] = {k: str(v)[:200] for k, v in st["param"].items() if k in ("x", "a", "b", "n", "y")}
    return out


def dump(current, inputs, pins=None, note="", solver=None, links=None):
    from . import links as _links
    lk = _links.clean(links or {})
    return {
        "format": FORMAT, "version": VERSION, "app": __version__,
        "calc": current,
        "inputs": {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (inputs or {}).items()) if v},
        "pins": {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (pins or {}).items()) if v},
        "note": note or "",
        **({"solver": _solver(solver)} if solver and str(solver.get("text") or "").strip() else {}),
        **({"links": lk} if lk else {}),
    }


def save(path, data):
    if not path.lower().endswith(EXT):
        path += EXT
    write_json(path, data, indent=1)
    return path


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
    except OSError as e:
        raise ProjectError(f"Dosya açılamadı: {e.strerror or e}", f"Could not open file: {e.strerror or e}")
    except ValueError:
        raise ProjectError("Dosya bozuk ya da temir kapıg dosyası değil", "File is damaged or not a temir kapıg file")
    if not isinstance(d, dict) or d.get("format") != FORMAT:
        raise ProjectError("Bu bir temir kapıg proje dosyası değil", "Not a temir kapıg project file")
    if int(d.get("version", 1)) > VERSION:
        raise ProjectError("Dosya daha yeni bir temir kapıg sürümüyle kaydedilmiş; uygulamayı güncelleyin",
                           "File was saved by a newer temir kapıg; please update")
    inputs = {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (d.get("inputs") or {}).items()) if v is not None}
    pins = {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (d.get("pins") or {}).items()) if v is not None}
    cur = d.get("calc")
    if cur not in calc.BY_ID:
        cur = next(iter(inputs), None)
    from . import links as _links
    return {"calc": cur, "inputs": inputs, "pins": pins, "note": str(d.get("note") or ""), "solver": _solver(d.get("solver")),
            "links": _links.clean(d.get("links") or {})}


def title(path):
    return os.path.splitext(os.path.basename(path))[0] if path else None
