"""Gerçek karta yükleme: devre aracının kod editöründeki skeç PlatformIO Core ile derlenip USB'deki karta atılır.

PlatformIO, VS Code eklentisiyle birlikte %USERPROFILE%\\.platformio\\penv\\Scripts\\pio.exe olarak gelir; ayrıca
kurulum gerekmez. Her kart türü için %LOCALAPPDATA%\\temirkapig\\pio\\<kart> altında kalıcı bir proje tutulur
(ikinci derleme hızlı olur). Skeç src\\main.ino olarak yazılır: PlatformIO .ino'yu kendisi C++'a çevirir
(Arduino.h ve fonksiyon bildirimleri)."""
import os
import re
import shutil

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, pyqtSignal

from ..config import DATA_DIR

# devre aracındaki kart kimliği -> (platform, board)
BOARDS = {
    "arduino-uno": ("atmelavr", "uno"),
    "arduino-uno-r4": ("renesas-ra", "uno_r4_minima"),
    "arduino-leonardo": ("atmelavr", "leonardo"),
    "arduino-mega": ("atmelavr", "megaatmega2560"),
    "arduino-nano": ("atmelavr", "nanoatmega328new"),
    "arduino-nano-every": ("atmelmegaavr", "nano_every"),
    "arduino-micro": ("atmelavr", "micro"),
    "esp32-devkit-v1": ("espressif32", "esp32doit-devkit-v1"),
    "esp32-devkitc": ("espressif32", "esp32dev"),
    "esp32-s3": ("espressif32", "esp32-s3-devkitc-1"),
    "esp32-c3-mini": ("espressif32", "esp32-c3-devkitm-1"),
    "esp32-cam": ("espressif32", "esp32cam"),
    "nodemcu": ("espressif8266", "nodemcuv2"),
    "wemos-d1-mini": ("espressif8266", "d1_mini"),
    "esp-01": ("espressif8266", "esp01_1m"),
    "stm32-bluepill": ("ststm32", "bluepill_f103c8"),
    "stm32-blackpill": ("ststm32", "blackpill_f411ce"),
    "stm32-nucleo-f401": ("ststm32", "nucleo_f401re"),
    "digispark": ("atmelavr", "digispark-tiny"),
}

# #include -> PlatformIO kütüphanesi (çekirdekte olmayanlar)
LIBS = {
    "HX711.h": ["bogde/HX711"],
    "LiquidCrystal_I2C.h": ["marcoschwartz/LiquidCrystal_I2C"],
    "Adafruit_SSD1306.h": ["adafruit/Adafruit SSD1306", "adafruit/Adafruit GFX Library"],
    "Adafruit_GFX.h": ["adafruit/Adafruit GFX Library"],
    "DHT.h": ["adafruit/DHT sensor library", "adafruit/Adafruit Unified Sensor"],
    "AccelStepper.h": ["waspinator/AccelStepper"],
    "Stepper.h": ["arduino-libraries/Stepper"],
    "OneWire.h": ["paulstoffregen/OneWire"],
    "DallasTemperature.h": ["milesburton/DallasTemperature"],
    "Adafruit_NeoPixel.h": ["adafruit/Adafruit NeoPixel"],
    "ESP32Servo.h": ["madhephaestus/ESP32Servo"],
    "MFRC522.h": ["miguelbalboa/MFRC522"],
    "IRremote.h": ["z3t0/IRremote"],
    "Keypad.h": ["chris--a/Keypad"],
    "RTClib.h": ["adafruit/RTClib"],
    "ArduinoJson.h": ["bblanchon/ArduinoJson"],
    "PubSubClient.h": ["knolleary/PubSubClient"],
    "U8g2lib.h": ["olikraus/U8g2"],
    "FastLED.h": ["fastled/FastLED"],
    "Adafruit_BME280.h": ["adafruit/Adafruit BME280 Library", "adafruit/Adafruit Unified Sensor"],
    "Adafruit_BMP280.h": ["adafruit/Adafruit BMP280 Library", "adafruit/Adafruit Unified Sensor"],
    "Adafruit_MPU6050.h": ["adafruit/Adafruit MPU6050", "adafruit/Adafruit Unified Sensor"],
    "Adafruit_INA219.h": ["adafruit/Adafruit INA219"],
    "Adafruit_PWMServoDriver.h": ["adafruit/Adafruit PWM Servo Driver Library"],
    "NewPing.h": ["teckel12/NewPing"],
    "TM1637Display.h": ["smougenot/TM1637"],
    "TinyGPSPlus.h": ["mikalhart/TinyGPSPlus"],
    "BH1750.h": ["claws/BH1750"],
    "Bounce2.h": ["thomasfredericks/Bounce2"],
    "OneButton.h": ["mathertel/OneButton"],
    "NTPClient.h": ["arduino-libraries/NTPClient"],
}


def find_pio():
    for p in (os.path.join(os.path.expanduser("~"), ".platformio", "penv", "Scripts", "pio.exe"),
              os.path.join(os.path.expanduser("~"), ".platformio", "penv", "Scripts", "platformio.exe")):
        if os.path.isfile(p):
            return p
    return shutil.which("pio") or shutil.which("platformio") or ""


def board_for(part_type, mcu=""):
    if part_type == "stm32-blackpill" and str(mcu).upper() == "F401":
        return ("ststm32", "blackpill_f401cc")
    if part_type in BOARDS:
        return BOARDS[part_type]
    if "pico" in part_type:
        return ("raspberrypi", "rpipicow" if part_type.rstrip("-").endswith("w") else "pico")
    return None


def prepare_code(code, platform):
    """ESP32'de Servo.h yok: ESP32Servo kütüphanesine yönlendirilir."""
    if platform == "espressif32":
        code = re.sub(r"#include\s*<Servo\.h>", "#include <ESP32Servo.h>", code)
    return code


def lib_deps(code):
    out = []
    for inc in re.findall(r"#include\s*[<\"]([^>\"]+)[>\"]", code):
        for lib in LIBS.get(inc.strip(), []):
            if lib not in out:
                out.append(lib)
    return out


def baud_of(code):
    m = re.search(r"Serial\s*\.\s*begin\s*\(\s*(\d+)", code)
    return int(m.group(1)) if m else 9600


def write_project(code, platform, board, port="", proj=None):
    """platformio.ini + src/main.ino. Ortak kütüphane klasörü lib_extra_dirs ile görünür; orada olmayan bilinen
    kütüphaneler lib_deps'e yazılır (projeye ayrıca iner)."""
    from . import libs
    proj = proj or os.path.join(DATA_DIR, "pio", board)
    os.makedirs(os.path.join(proj, "src"), exist_ok=True)
    code = prepare_code(code, platform)
    for f in os.listdir(os.path.join(proj, "src")):
        if f.endswith((".ino", ".cpp")):
            os.remove(os.path.join(proj, "src", f))
    with open(os.path.join(proj, "src", "main.ino"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(code)
    lines = ["[env:temirkapig]", f"platform = {platform}", f"board = {board}", "framework = arduino",
             f"monitor_speed = {baud_of(code)}"]
    if port:
        lines.append(f"upload_port = {port}")
    lines.append("lib_extra_dirs = " + libs.LIB_DIR.replace("\\", "/"))
    have = libs.installed_keys()
    deps = [d for d in lib_deps(code) if libs._key(d) not in have]
    if deps:
        lines.append("lib_deps =")
        lines += [f"    {d}" for d in deps]
    with open(os.path.join(proj, "platformio.ini"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    return proj


class Flasher(QObject):
    """pio run [-t upload] süreci; satır satır günlük, bitince sonuç."""
    line = pyqtSignal(str)
    finished = pyqtSignal(bool, str)   # başarı, özet

    def __init__(self, parent=None):
        super().__init__(parent)
        self.proc = None
        self._buf = b""
        self._upload = False

    def busy(self):
        return self.proc is not None and self.proc.state() != QProcess.ProcessState.NotRunning

    def run(self, code, part_type, mcu="", port="", upload=True):
        if self.busy():
            return False, "busy"
        pio = find_pio()
        if not pio:
            return False, "no_pio"
        b = board_for(part_type, mcu)
        if not b:
            return False, "no_board"
        proj = write_project(code, b[0], b[1], port)
        self._upload = upload
        self._buf = b""
        self.proc = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PLATFORMIO_DISABLE_PROGRESSBAR", "true")
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("PYTHONUTF8", "1")
        self.proc.setProcessEnvironment(env)
        self.proc.setWorkingDirectory(proj)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self._read)
        self.proc.finished.connect(self._done)
        self.proc.errorOccurred.connect(lambda _e: self._done(-1, None))
        args = ["run", "-d", proj] + (["-t", "upload"] if upload else [])
        self.line.emit(f"> pio {' '.join(args[:1] + args[3:])}  ({b[0]} / {b[1]})")
        self.proc.start(pio, args)
        return True, f"{b[0]}/{b[1]}"

    def stop(self):
        if self.busy():
            self.proc.kill()

    def _read(self):
        self._buf += bytes(self.proc.readAllStandardOutput())
        *lines, self._buf = re.split(rb"\r?\n|\r", self._buf)
        for ln in lines:
            s = ln.decode("utf-8", "replace").rstrip()
            if s:
                self.line.emit(s)

    def _done(self, code, _status):
        if self.proc is None:
            return
        if self._buf:
            self.line.emit(self._buf.decode("utf-8", "replace").rstrip())
            self._buf = b""
        ok = code == 0
        self.proc.deleteLater()
        self.proc = None
        self.finished.emit(ok, "upload" if self._upload else "build")
