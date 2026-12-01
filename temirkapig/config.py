"""Yollar ve temir kapıg tercihleri (%LOCALAPPDATA%\\temirkapig\\preferences.json)."""
import json
import os
import sys
import threading

LOCAL = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
# TEMIRKAPIG_DATA_DIR: testler veriyi geçici klasöre yönlendirir
DATA_DIR = os.environ.get("TEMIRKAPIG_DATA_DIR") or os.path.join(LOCAL, "temirkapig")
PREFS_FILE = os.path.join(DATA_DIR, "preferences.json")

if getattr(sys, "frozen", False):
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset(*parts):
    return os.path.join(BASE_DIR, "assets", *parts)


DEFAULTS = {
    # tamga ortak anahtarları (tamga_sync.SHARED)
    "language": "tr",
    "theme": "amoled",
    "dark_variant": "amoled",
    "light_variant": "white",
    "accent": "gray",
    # temir kapıg
    "window_geometry": None,
    "last_calc": "spur_pair",
    "view": {"numbers": True, "dims": True, "axes": True},
    "sidebar": True,
    "mode": "3d",            # 3d | 2d
    "inputs": {},            # hesap -> son girilen değerler
    "section": "mech",       # mech | elec | circuit (0.7 öncesi "elec" devre sayfasıydı: window taşır)
    "sec_last": {},          # bölüm -> son açılan hesap
    "favorites": [],         # sık kullanılan hesaplar (ağacın üstünde)
    "tree_closed": [],       # ağaçta kapalı modüller
    "palette_recent": [],    # komut paletinde son kullanılanlar
}


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def write_json(path, data, indent=1):
    """Yarım dosya kalmasın: geçici dosyaya yazıp yerine koyar."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".temirkapig.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


class Prefs:
    def __init__(self, path=PREFS_FILE):
        self.path = path
        self.data = dict(DEFAULTS)
        self._lock = threading.Lock()
        self.data.update(read_json(path) or {})

    def get(self, key, default=None):
        if key in self.data:
            return self.data[key]
        return DEFAULTS.get(key, default)

    def set(self, key, value):
        if self.data.get(key) == value:
            return
        self.data[key] = value
        self.save()

    def update(self, values):
        self.data.update(values)
        self.save()

    def save(self):
        with self._lock:
            try:
                write_json(self.path, self.data)
            except OSError:
                pass


prefs = Prefs()
