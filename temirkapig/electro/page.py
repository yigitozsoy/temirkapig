"""Elektrik Elektronik sekmesi: yigitozsoy.net'teki devre tasarım ve simülasyon aracı (web/circuit) QtWebEngine içinde.

Renkler, yazı tipi ve köşeler uygulamanın temasından (theme.py) CSS değişkeni olarak verilir; tema değişince canlı
yenilenir. Kod editörüne "Gerçek kart" bölümü eklenir (web/circuit/js/tk-bridge.js): QWebChannel üstünden
flasher.py ile PlatformIO derleme / yükleme, QSerialPort ile seri monitör."""
import json
import os

from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QFileDialog, QVBoxLayout, QWidget

from .. import theme
from ..config import DATA_DIR
from ..i18n import is_tr
from . import flasher

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "circuit")


def _rgba(c):
    q = theme.qcolor(c)
    return f"rgba({q.red()},{q.green()},{q.blue()},{q.alphaF():.3f})"


def theme_css():
    c = theme.pal()
    dark = theme.is_dark()
    panel = c["card"] if dark else c["bg2"]
    h, hf = theme.hl(), theme.hl_fg()
    acc = QColor(h)
    return f"""
:root, [data-theme="dark"], [data-theme="light"] {{
  --bg: {c['bg']}; --bg-2: {panel}; --bg-3: {c['surface']}; --bg-4: {c['surface_hover']}; --bg-card: {panel};
  --line: {_rgba(c['divider'])}; --line-2: {c['input_border']};
  --text: {c['text']}; --text-2: {c['text2']}; --text-3: {c['text3']};
  --accent: {h}; --accent-ink: {hf}; --accent-2: {c['text2']};
  --hover: {_rgba(c['hover'])}; --selected: {_rgba(c['selected'])}; --input-bg: {c['input_bg']};
  --acc-soft: rgba({acc.red()},{acc.green()},{acc.blue()},.18);
  --f-display: "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif;
  --f-body: "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;
  --f-mono: "Cascadia Mono", Consolas, ui-monospace, monospace;
  --shadow: 0 8px 24px rgba(0,0,0,{'.45' if dark else '.12'});
  color-scheme: {'dark' if dark else 'light'};
}}
"""


class Bridge(QObject):
    """JS tarafı (tk-bridge.js) için: portlar, derle / yükle, seri monitör."""
    log = pyqtSignal(str)
    done = pyqtSignal(bool, str)
    serial = pyqtSignal(str)
    state = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.fl = flasher.Flasher(self)
        self.fl.line.connect(self.log)
        self.fl.finished.connect(self._finished)
        self.port = None
        self._mon = None          # (port, baud): yüklemeden sonra yeniden açılır

    @pyqtSlot(result=str)
    def lang(self):
        return "tr" if is_tr() else "en"

    @pyqtSlot(result=str)
    def info(self):
        return json.dumps({"pio": bool(flasher.find_pio()), "boards": sorted(flasher.BOARDS)})

    @pyqtSlot(result=str)
    def ports(self):
        from PyQt6.QtSerialPort import QSerialPortInfo
        out = []
        for p in QSerialPortInfo.availablePorts():
            desc = p.description() or p.manufacturer() or ""
            out.append({"port": p.portName(), "desc": desc,
                        "usb": p.hasVendorIdentifier()})
        out.sort(key=lambda x: (not x["usb"], x["port"]))
        return json.dumps(out)

    @pyqtSlot(str, str, str, str, bool, result=str)
    def run(self, code, part_type, mcu, port, upload):
        if upload and self.port is not None:
            self._mon = (self.port.portName(), self.port.baudRate())
            self._close_port()
        ok, msg = self.fl.run(code, part_type, mcu, port, upload)
        if ok:
            self.state.emit("busy")
        return json.dumps({"ok": ok, "msg": msg})

    @pyqtSlot()
    def stop(self):
        self.fl.stop()

    @pyqtSlot(str, str, result=str)
    def monitor(self, port, code):
        """Seri monitörü aç (baud skeçteki Serial.begin'den)."""
        from PyQt6.QtSerialPort import QSerialPort
        self._close_port()
        sp = QSerialPort(self)
        sp.setPortName(port)
        sp.setBaudRate(flasher.baud_of(code))
        if not sp.open(QSerialPort.OpenModeFlag.ReadWrite):
            err = sp.errorString()
            sp.deleteLater()
            return json.dumps({"ok": False, "msg": err})
        sp.readyRead.connect(lambda: self.serial.emit(bytes(sp.readAll()).decode("utf-8", "replace")))
        self.port = sp
        return json.dumps({"ok": True, "baud": sp.baudRate()})

    @pyqtSlot()
    def monitorStop(self):
        self._mon = None
        self._close_port()

    @pyqtSlot(str)
    def send(self, text):
        if self.port is not None:
            self.port.write((text + "\n").encode("utf-8"))

    def _close_port(self):
        if self.port is not None:
            self.port.close()
            self.port.deleteLater()
            self.port = None

    def _finished(self, ok, kind):
        self.done.emit(ok, kind)
        self.state.emit("idle")
        if self._mon:
            port, _baud = self._mon
            self._mon = None
            self.state.emit("reopen:" + port)

    def shutdown(self):
        self.fl.stop()
        self._close_port()


class ElectroPage(QWidget):
    """Web görünümü ilk gösterilişte kurulur (açılışı yavaşlatmasın)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Center")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.view = None
        self.bridge = None
        self.loaded = False

    def ensure(self):
        if self.view is not None:
            return
        from PyQt6.QtWebChannel import QWebChannel
        from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        store = os.path.join(DATA_DIR, "web")
        self.profile = QWebEngineProfile("temirkapig", self)
        self.profile.setPersistentStoragePath(store)
        self.profile.setCachePath(os.path.join(store, "cache"))
        self.profile.downloadRequested.connect(self._download)
        page = QWebEnginePage(self.profile, self)
        s = page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
        page.setBackgroundColor(QColor(theme.pal()["bg"]))
        self.bridge = Bridge(self)
        self.channel = QWebChannel(page)
        self.channel.registerObject("tk", self.bridge)
        page.setWebChannel(self.channel)
        self.view = QWebEngineView(self)
        self.view.setPage(page)
        self.view.loadFinished.connect(self._loaded)
        self.lay.addWidget(self.view)
        self.view.setUrl(QUrl.fromLocalFile(os.path.join(WEB, "calculators", "index.html")))

    def showEvent(self, e):
        super().showEvent(e)
        self.ensure()

    def _loaded(self, ok):
        self.loaded = ok
        self.restyle()

    def restyle(self):
        if self.view is None or not self.loaded:
            return
        self.view.page().setBackgroundColor(QColor(theme.pal()["bg"]))
        js = ("(function(c,d){var s=document.getElementById('tk-theme');if(s)s.textContent=c;"
              "document.documentElement.dataset.theme=d;"
              "if(window.onThemeChange)try{onThemeChange()}catch(e){}})(%s,%s)"
              % (json.dumps(theme_css()), json.dumps("dark" if theme.is_dark() else "light")))
        self.view.page().runJavaScript(js)

    def _download(self, req):
        name = req.suggestedFileName() or "devre.json"
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet" if is_tr() else "Save",
                                              os.path.join(os.path.expanduser("~"), "Documents", name))
        if not path:
            req.cancel()
            return
        req.setDownloadDirectory(os.path.dirname(path))
        req.setDownloadFileName(os.path.basename(path))
        req.accept()

    def shutdown(self):
        if self.bridge is not None:
            self.bridge.shutdown()
