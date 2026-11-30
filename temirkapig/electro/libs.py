"""Kütüphaneler ve PlatformIO kurulumu.

Kütüphaneler tek bir ortak klasöre (%LOCALAPPDATA%\\temirkapig\\lib) iner: `pio pkg install -g --storage-dir`.
Derleme projeleri bu klasörü `lib_extra_dirs` ile görür; PlatformIO'nun bağımlılık bulucusu (LDF) yalnızca skeçte
#include edilenleri derler, uyumsuz mimaridekileri (lib_compat_mode) atlar. Her kütüphane klasöründeki .piopm
dosyası kayıt adını (sahip/ad) ve sürümü tutar.

Arama PlatformIO kayıt API'siyle (kimliksiz, popülerliğe göre). PlatformIO hiç yoksa resmi kurucu
(get-platformio.py) bilgisayardaki Python ile çalıştırılır; Python da yoksa winget ile kurulur."""
import glob
import json
import os
import re
import shutil
import urllib.parse

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, QUrl, pyqtSignal
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest

from ..config import DATA_DIR
from . import flasher

LIB_DIR = os.path.join(DATA_DIR, "lib")
REGISTRY = "https://api.registry.platformio.org/v3"
INSTALLER = "https://raw.githubusercontent.com/platformio/platformio-core-installer/master/get-platformio.py"

# en çok kullanılan 50 kütüphane (kayıt adı, kısa açıklama TR / EN, kategori)
TOP = [
    ("bblanchon/ArduinoJson", "JSON okuma / yazma", "JSON parsing and writing", "veri"),
    ("adafruit/Adafruit Unified Sensor", "Adafruit sensörlerinin ortak altyapısı", "Common base for Adafruit sensors", "sensor"),
    ("adafruit/Adafruit BusIO", "I2C / SPI yardımcıları (Adafruit)", "I2C / SPI helpers (Adafruit)", "veri"),
    ("adafruit/DHT sensor library", "DHT11 / DHT22 sıcaklık ve nem", "DHT11 / DHT22 temperature and humidity", "sensor"),
    ("adafruit/Adafruit GFX Library", "Ekranlar için çizim temeli", "Graphics core for displays", "ekran"),
    ("adafruit/Adafruit SSD1306", "SSD1306 OLED ekran", "SSD1306 OLED display", "ekran"),
    ("olikraus/U8g2", "Tek renkli ekranlar (OLED, LCD)", "Monochrome displays (OLED, LCD)", "ekran"),
    ("bodmer/TFT_eSPI", "Renkli TFT ekranlar (ESP32 / ESP8266)", "Color TFT displays (ESP32 / ESP8266)", "ekran"),
    ("adafruit/Adafruit ILI9341", "ILI9341 TFT ekran", "ILI9341 TFT display", "ekran"),
    ("adafruit/Adafruit ST7735 and ST7789 Library", "ST7735 / ST7789 TFT ekran", "ST7735 / ST7789 TFT display", "ekran"),
    ("marcoschwartz/LiquidCrystal_I2C", "I2C karakter LCD (16x2, 20x4)", "I2C character LCD (16x2, 20x4)", "ekran"),
    ("arduino-libraries/LiquidCrystal", "Paralel karakter LCD", "Parallel character LCD", "ekran"),
    ("smougenot/TM1637", "TM1637 4 haneli 7 segment", "TM1637 4-digit 7-segment", "ekran"),
    ("adafruit/Adafruit NeoPixel", "WS2812 adreslenebilir LED", "WS2812 addressable LEDs", "led"),
    ("fastled/FastLED", "Adreslenebilir LED şeritler", "Addressable LED strips", "led"),
    ("arduino-libraries/Servo", "Servo motor (AVR, SAMD, STM32)", "Servo motor (AVR, SAMD, STM32)", "motor"),
    ("madhephaestus/ESP32Servo", "Servo motor (ESP32)", "Servo motor (ESP32)", "motor"),
    ("adafruit/Adafruit PWM Servo Driver Library", "PCA9685 16 kanal PWM / servo", "PCA9685 16-channel PWM / servo", "motor"),
    ("waspinator/AccelStepper", "Step motor, ivmeli", "Stepper motor with acceleration", "motor"),
    ("arduino-libraries/Stepper", "Step motor, basit", "Stepper motor, simple", "motor"),
    ("paulstoffregen/OneWire", "1-Wire veri yolu", "1-Wire bus", "veri"),
    ("milesburton/DallasTemperature", "DS18B20 sıcaklık", "DS18B20 temperature", "sensor"),
    ("adafruit/Adafruit BME280 Library", "BME280 sıcaklık, nem, basınç", "BME280 temperature, humidity, pressure", "sensor"),
    ("adafruit/Adafruit BMP280 Library", "BMP280 basınç ve sıcaklık", "BMP280 pressure and temperature", "sensor"),
    ("adafruit/Adafruit AHTX0", "AHT10 / AHT20 sıcaklık ve nem", "AHT10 / AHT20 temperature and humidity", "sensor"),
    ("adafruit/Adafruit SHT31 Library", "SHT31 sıcaklık ve nem", "SHT31 temperature and humidity", "sensor"),
    ("adafruit/Adafruit MPU6050", "MPU6050 ivme ve jiroskop", "MPU6050 accelerometer and gyro", "sensor"),
    ("claws/BH1750", "BH1750 ışık şiddeti", "BH1750 light level", "sensor"),
    ("pololu/VL53L0X", "VL53L0X lazer mesafe", "VL53L0X laser distance", "sensor"),
    ("teckel12/NewPing", "HC-SR04 ultrasonik mesafe", "HC-SR04 ultrasonic distance", "sensor"),
    ("bogde/HX711", "HX711 yük hücresi / tartı", "HX711 load cell / scale", "sensor"),
    ("adafruit/Adafruit INA219", "INA219 akım ve güç ölçümü", "INA219 current and power", "sensor"),
    ("adafruit/Adafruit ADS1X15", "ADS1115 16 bit ADC", "ADS1115 16-bit ADC", "sensor"),
    ("sparkfun/SparkFun MAX3010x Pulse and Proximity Sensor Library", "MAX30102 nabız ve oksijen", "MAX30102 pulse and oxygen", "sensor"),
    ("mikalhart/TinyGPSPlus", "GPS (NMEA) çözümleme", "GPS (NMEA) parsing", "sensor"),
    ("adafruit/RTClib", "DS3231 / DS1307 gerçek zaman saati", "DS3231 / DS1307 real-time clock", "zaman"),
    ("arduino-libraries/NTPClient", "İnternetten saat (NTP)", "Time from the internet (NTP)", "zaman"),
    ("thomasfredericks/Bounce2", "Buton sıçrama önleme", "Button debouncing", "giris"),
    ("mathertel/OneButton", "Tek / çift / uzun basma", "Single / double / long press", "giris"),
    ("chris--a/Keypad", "Matris tuş takımı", "Matrix keypad", "giris"),
    ("miguelbalboa/MFRC522", "RC522 RFID okuyucu", "RC522 RFID reader", "iletisim"),
    ("z3t0/IRremote", "Kızılötesi kumanda", "Infrared remote", "iletisim"),
    ("crankyoldgit/IRremoteESP8266", "Kızılötesi kumanda / klima (ESP)", "Infrared remote / AC (ESP)", "iletisim"),
    ("nrf24/RF24", "nRF24L01 kablosuz", "nRF24L01 radio", "iletisim"),
    ("sandeepmistry/LoRa", "LoRa SX127x", "LoRa SX127x", "iletisim"),
    ("plerup/EspSoftwareSerial", "Yazılımsal seri port (ESP)", "Software serial (ESP)", "iletisim"),
    ("knolleary/PubSubClient", "MQTT istemcisi", "MQTT client", "ag"),
    ("tzapu/WiFiManager", "Wi-Fi ayar portalı", "Wi-Fi setup portal", "ag"),
    ("esp32async/ESPAsyncWebServer", "Eşzamansız web sunucusu (ESP)", "Async web server (ESP)", "ag"),
    ("arduino-libraries/SD", "SD kart", "SD card", "veri"),
]
TOP_SPECS = [t[0] for t in TOP]
TOP_SIZE_MB = 190


def _pio_env():
    env = QProcessEnvironment.systemEnvironment()
    env.insert("PLATFORMIO_DISABLE_PROGRESSBAR", "true")
    env.insert("PYTHONIOENCODING", "utf-8")
    env.insert("PYTHONUTF8", "1")
    return env


def _key(spec):
    """Karşılaştırma için: 'Sahip/Ad' -> 'sahip/ad' (sürüm / @ kısmı atılır)."""
    s = spec.strip().split("@")[0].strip().lower()
    return s


def installed():
    """Ortak klasördeki kütüphaneler: [{spec, owner, name, version, dir, size}]."""
    out = []
    if not os.path.isdir(LIB_DIR):
        return out
    for d in sorted(os.listdir(LIB_DIR)):
        path = os.path.join(LIB_DIR, d)
        meta = os.path.join(path, ".piopm")
        if not os.path.isfile(meta):
            continue
        try:
            with open(meta, encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        sp = m.get("spec") or {}
        owner, name = sp.get("owner") or "", sp.get("name") or m.get("name") or d
        uri = sp.get("uri") or ""
        out.append({"spec": f"{owner}/{name}" if owner else (uri or name), "owner": owner, "name": name,
                    "version": m.get("version") or "", "dir": d})
    return out


def installed_keys():
    ks = set()
    for x in installed():
        ks.add(_key(x["spec"]))
        ks.add(x["name"].lower())
    return ks


def folder_size(path=LIB_DIR):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def _works(cmd):
    """Microsoft Store kısayolu Python yokken hata verir; gerçek yorumlayıcı 3 yazar."""
    import subprocess
    try:
        r = subprocess.run(cmd + ["-c", "import sys;print(sys.version_info[0])"], capture_output=True, text=True,
                           timeout=15, creationflags=0x08000000)
        return r.returncode == 0 and r.stdout.strip() == "3"
    except (OSError, subprocess.SubprocessError):
        return False


def find_python():
    """PlatformIO kurucusu için çalışan bir Python 3."""
    cands = []
    for name in ("py", "python", "python3"):
        p = shutil.which(name)
        if p:
            cands.append([p, "-3"] if name == "py" else [p])
    local = os.environ.get("LOCALAPPDATA", "")
    for pat in (os.path.join(local, "Programs", "Python", "Python3*", "python.exe"),
                os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Python3*", "python.exe")):
        cands += [[h] for h in sorted(glob.glob(pat), reverse=True)]
    for c in cands:
        if _works(c):
            return c
    return None


class LibManager(QObject):
    """Kurma / kaldırma sırası (tek pio süreci), kayıtta arama, PlatformIO kurulumu."""
    line = pyqtSignal(str)              # günlük satırı
    progress = pyqtSignal(str)          # JSON: {done, total, current, failed}
    changed = pyqtSignal()              # kurulu liste değişti
    searched = pyqtSignal(str, str)     # istek kimliği, JSON sonuç
    setup_done = pyqtSignal(bool, str)  # PlatformIO kurulumu bitti

    def __init__(self, parent=None):
        super().__init__(parent)
        self.queue = []       # [("install"|"uninstall", spec)]
        self.total = 0
        self.done_n = 0
        self.failed = []
        self.proc = None
        self.current = None
        self.net = QNetworkAccessManager(self)
        self._waiters = []    # sıra bitince çağrılacaklar
        self.setup_proc = None

    # ---- sıra ----
    def busy(self):
        return self.proc is not None or bool(self.queue)

    def enqueue(self, action, specs, on_done=None):
        if not flasher.find_pio():
            return False, "no_pio"
        have = installed_keys()
        added = 0
        for s in specs:
            s = s.strip()
            if not s:
                continue
            if action == "install" and _key(s) in have:
                continue
            if any(q[1] == s for q in self.queue) or (self.current and self.current[1] == s):
                continue
            self.queue.append((action, s))
            added += 1
        if not self.proc and not self.queue:
            # kuyruğa bir şey girmedi (hepsi zaten kurulu)
            if on_done:
                on_done(True, [])
            return True, "nothing"
        if on_done:
            self._waiters.append(on_done)
        if self.proc is None:
            self.total, self.done_n, self.failed = len(self.queue), 0, []
            self._next()
        else:
            self.total += added
        self._emit_progress()
        return True, str(added)

    def cancel(self):
        self.queue.clear()
        if self.proc is not None:
            self.proc.kill()

    def _emit_progress(self):
        self.progress.emit(json.dumps({
            "done": self.done_n, "total": self.total, "failed": self.failed,
            "current": self.current[1] if self.current else "",
            "action": self.current[0] if self.current else "", "busy": self.busy()}))

    def _next(self):
        if not self.queue:
            self.proc = None
            self.current = None
            self._emit_progress()
            self.changed.emit()
            ws, self._waiters = self._waiters, []
            for w in ws:
                w(not self.failed, list(self.failed))
            return
        self.current = self.queue.pop(0)
        action, spec = self.current
        os.makedirs(LIB_DIR, exist_ok=True)
        args = ["pkg", action, "-g", "--storage-dir", LIB_DIR, "-l", spec]
        self.line.emit(f"> pio pkg {action} {spec}")
        p = QProcess(self)
        p.setProcessEnvironment(_pio_env())
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._read(p))
        p.finished.connect(lambda code, _st: self._finished(p, code))
        p.errorOccurred.connect(lambda e: self._finished(p, -1) if e == QProcess.ProcessError.FailedToStart else None)
        self.proc = p
        self._emit_progress()
        p.start(flasher.find_pio(), args)

    def _read(self, p):
        for ln in re.split(r"\r?\n|\r", bytes(p.readAllStandardOutput()).decode("utf-8", "replace")):
            ln = ln.strip()
            if ln and not ln.startswith(("Downloading", "Unpacking")):
                self.line.emit(ln)

    def _finished(self, p, code):
        if self.proc is not p:
            return
        if code != 0 and self.current:
            self.failed.append(self.current[1])
        self.done_n += 1
        p.deleteLater()
        self.proc = None
        self.changed.emit()
        self._next()

    # ---- arama ----
    def search(self, query, rid=""):
        q = query.strip()
        url = f"{REGISTRY}/search?query={urllib.parse.quote('type:library ' + q)}&limit=25&sort=popularity"
        rep = self.net.get(QNetworkRequest(QUrl(url)))

        def done():
            items = []
            try:
                d = json.loads(bytes(rep.readAll()).decode("utf-8"))
                have = installed_keys()
                for it in d.get("items", []):
                    owner = (it.get("owner") or {}).get("username", "")
                    spec = f"{owner}/{it.get('name', '')}"
                    items.append({"spec": spec, "name": it.get("name", ""), "owner": owner,
                                  "desc": (it.get("description") or "")[:200],
                                  "version": (it.get("version") or {}).get("name", ""),
                                  "rank": it.get("popularity_rank"),
                                  "installed": _key(spec) in have})
                ql = q.lower()
                items.sort(key=lambda x: (ql not in x["name"].lower(), ql not in x["desc"].lower()))   # adında geçenler önce
                res = {"ok": True, "items": items, "total": d.get("total", len(items))}
            except (ValueError, AttributeError):
                res = {"ok": False, "msg": rep.errorString()}
            rep.deleteLater()
            self.searched.emit(rid, json.dumps(res))
        rep.finished.connect(done)

    # ---- PlatformIO kurulumu ----
    def setup_pio(self):
        """Python varsa resmi kurucu; yoksa önce winget ile Python."""
        if self.setup_proc is not None:
            return False, "busy"
        py = find_python()
        if py:
            code = ("import urllib.request,runpy,tempfile,os;"
                    "p=os.path.join(tempfile.gettempdir(),'get-platformio.py');"
                    f"urllib.request.urlretrieve({INSTALLER!r},p);runpy.run_path(p,run_name='__main__')")
            self.line.emit("> PlatformIO Core kuruluyor (get-platformio.py)…")
            self._run_setup(py[0], py[1:] + ["-c", code], "pio")
            return True, "pio"
        winget = shutil.which("winget")
        if not winget:
            return False, "no_python"
        self.line.emit("> Python kuruluyor (winget)…")
        self._run_setup(winget, ["install", "-e", "--id", "Python.Python.3.12", "--scope", "user", "--silent",
                                 "--accept-package-agreements", "--accept-source-agreements",
                                 "--disable-interactivity"], "python")
        return True, "python"

    def _run_setup(self, exe, args, stage):
        p = QProcess(self)
        p.setProcessEnvironment(_pio_env())
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._read(p))

        def fin(code, _st=None):
            if self.setup_proc is not p:
                return
            self.setup_proc = None
            p.deleteLater()
            if stage == "python":
                if find_python():
                    self.setup_pio()      # Python geldi: sıra PlatformIO'da
                else:
                    self.setup_done.emit(False, "no_python")
                return
            ok = bool(flasher.find_pio())
            self.setup_done.emit(ok, "" if ok else f"exit {code}")
        p.finished.connect(fin)
        p.errorOccurred.connect(lambda e: fin(-1) if e == QProcess.ProcessError.FailedToStart else None)
        self.setup_proc = p
        p.start(exe, args)


def pio_version():
    """`pio --version` çıktısını beklemeden: penv içindeki paket sürümü."""
    pio = flasher.find_pio()
    if not pio:
        return ""
    base = os.path.dirname(os.path.dirname(pio))
    for d in glob.glob(os.path.join(base, "Lib", "site-packages", "platformio-*.dist-info")):
        m = re.search(r"platformio-([\d.]+)\.dist-info", d)
        if m:
            return m.group(1)
    return "?"
