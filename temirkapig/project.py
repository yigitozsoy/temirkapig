"""Proje dosyası (.tmrkpg): açık hesap, hesapların girdileri, sabitlenen karşılaştırma girdileri ve not.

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
    keys = {i.key for i in c.inputs}
    out = {}
    for k, x in values.items():
        if k in keys:
            try:
                out[k] = float(x)
            except (TypeError, ValueError):
                pass
    return out


def dump(current, inputs, pins=None, note=""):
    return {
        "format": FORMAT, "version": VERSION, "app": __version__,
        "calc": current,
        "inputs": {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (inputs or {}).items()) if v},
        "pins": {cid: v for cid, v in ((cid, _clean(cid, v)) for cid, v in (pins or {}).items()) if v},
        "note": note or "",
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
    return {"calc": cur, "inputs": inputs, "pins": pins, "note": str(d.get("note") or "")}


def title(path):
    return os.path.splitext(os.path.basename(path))[0] if path else None
