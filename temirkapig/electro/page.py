"""Elektrik Elektronik sekmesi: yigitozsoy.net'teki devre tasarım ve simülasyon aracı (web/circuit) QtWebEngine içinde.

Renkler, yazı tipi ve köşeler uygulamanın temasından (theme.py) CSS değişkeni olarak verilir; tema değişince canlı
yenilenir. tk-bridge.js kod editörüne "Gerçek kart" çubuğunu, sağ panele "Kart" sekmesini ekler (PlatformIO,
kütüphaneler, VS Code, MCP); QWebChannel üstünden Bridge'e bağlanır. MCP araçları (tools.py) aynı Bridge'i kullanır."""
import json
import os
import shutil

from PyQt6.QtCore import QObject, QProcess, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QGuiApplication
from PyQt6.QtWidgets import QFileDialog, QVBoxLayout, QWidget

from .. import theme
from ..config import DATA_DIR, prefs
from ..i18n import is_tr
from . import flasher, libs, mcp, tools, vscode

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
    """JS tarafı (tk-bridge.js) için: portlar, derle / yükle, seri monitör, kütüphaneler, VS Code, MCP."""
    log = pyqtSignal(str)
    done = pyqtSignal(bool, str)
    serial = pyqtSignal(str)
    state = pyqtSignal(str)
    libProgress = pyqtSignal(str)
    libChanged = pyqtSignal()
    searchResult = pyqtSignal(str, str)
    setupDone = pyqtSignal(bool, str)
    vsCode = pyqtSignal(str)
    mcpActivity = pyqtSignal(str)

    def __init__(self, page, parent=None):
        super().__init__(parent)
        self.page = page
        self.fl = flasher.Flasher(self)
        self.fl.line.connect(self.log)
        self.fl.finished.connect(self._finished)
        self.libs = libs.LibManager(self)
        self.libs.line.connect(self.log)
        self.libs.progress.connect(self.libProgress)
        self.libs.changed.connect(self.libChanged)
        self.libs.searched.connect(self.searchResult)
        self.libs.setup_done.connect(self.setupDone)
        self.vs = vscode.VsLink(self)
        self.vs.code_changed.connect(self.vsCode)
        self.vs.line.connect(self.log)
        self.port = None
        self._mon = None          # (port, baud): yüklemeden sonra yeniden açılır

    @pyqtSlot(result=str)
    def lang(self):
        return "tr" if is_tr() else "en"

    @pyqtSlot(result=str)
    def info(self):
        return json.dumps({"pio": bool(flasher.find_pio()), "boards": sorted(flasher.BOARDS)})

    @pyqtSlot(result=str)
    def env(self):
        """Kart sekmesinin durum satırları."""
        inst = libs.installed()
        m = self.page.mcp
        return json.dumps({
            "pio": bool(flasher.find_pio()), "pioVersion": libs.pio_version(), "setup": self.libs.setup_proc is not None,
            "vs": self.vs.info(), "libDir": libs.LIB_DIR, "libCount": len(inst),
            "libMB": max(0.1, round(libs.folder_size() / 1048576, 1)) if inst else 0,
            "mcp": {"on": bool(prefs.get("mcp_on", False)), "running": m.running(), "url": mcp.url(),
                    "claude": bool(shutil.which("claude")), "calls": m.calls}})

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

    def start(self, code, part_type, mcu, port, upload):
        """-> (ok, mesaj); JS ve MCP ortak."""
        if self.fl.busy():
            return False, "busy"
        if upload and self.port is not None:
            self._mon = (self.port.portName(), self.port.baudRate())
            self._close_port()
        ok, msg = self.fl.run(code, part_type, mcu, port, upload)
        if ok:
            self.state.emit("busy:" + ("upload" if upload else "build"))
        elif self._mon:
            self.state.emit("reopen:" + self._mon[0])
            self._mon = None
        return ok, msg

    @pyqtSlot(str, str, str, str, bool, result=str)
    def run(self, code, part_type, mcu, port, upload):
        ok, msg = self.start(code, part_type, mcu, port, upload)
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

    # ---- kütüphaneler ----
    @pyqtSlot(result=str)
    def libList(self):
        have = libs.installed_keys()
        top = {libs._key(s) for s in libs.TOP_SPECS}
        return json.dumps({
            "installed": [dict(x, top=libs._key(x["spec"]) in top) for x in libs.installed()],
            "top": [{"spec": s, "tr": tr, "en": en, "cat": c, "installed": libs._key(s) in have}
                    for s, tr, en, c in libs.TOP],
            "topMB": libs.TOP_SIZE_MB, "busy": self.libs.busy()})

    @pyqtSlot(str, result=str)
    def libInstall(self, specs_json):
        ok, msg = self.libs.enqueue("install", json.loads(specs_json))
        return json.dumps({"ok": ok, "msg": msg})

    @pyqtSlot(str, result=str)
    def libUninstall(self, spec):
        ok, msg = self.libs.enqueue("uninstall", [spec])
        return json.dumps({"ok": ok, "msg": msg})

    @pyqtSlot()
    def libCancel(self):
        self.libs.cancel()

    @pyqtSlot(str, str)
    def libSearch(self, query, rid):
        self.libs.search(query, rid)

    @pyqtSlot()
    def libFolder(self):
        os.makedirs(libs.LIB_DIR, exist_ok=True)
        os.startfile(libs.LIB_DIR)

    @pyqtSlot(result=str)
    def setupPio(self):
        ok, msg = self.libs.setup_pio()
        return json.dumps({"ok": ok, "msg": msg})

    # ---- VS Code ----
    @pyqtSlot(str, str, str, str, result=str)
    def vsOpen(self, code, part_type, mcu, port):
        ok, msg = self.vs.open(code, part_type, mcu, port)
        return json.dumps({"ok": ok, "msg": msg})

    @pyqtSlot(result=bool)
    def vsInstallExt(self):
        return self.vs.install_extension()

    @pyqtSlot(str)
    def codeEdited(self, code):
        self.vs.push(code)

    # ---- MCP ----
    @pyqtSlot(bool, result=str)
    def mcpSet(self, on):
        prefs.set("mcp_on", bool(on))
        if on:
            ok, err = self.page.mcp.start()
            return json.dumps({"ok": ok, "msg": err})
        self.page.mcp.stop()
        return json.dumps({"ok": True})

    @pyqtSlot(str)
    def copy(self, which):
        txt = {"claude": mcp.claude_cmd, "desktop": mcp.desktop_json}.get(which, mcp.url)()
        QGuiApplication.clipboard().setText(txt)

    @pyqtSlot(result=str)
    def mcpAddClaude(self):
        """Claude Code'a kullanıcı kapsamında ekler (eski kayıt varsa önce kaldırır: anahtar / port değişmiş olabilir)."""
        exe = shutil.which("claude")
        if not exe:
            return json.dumps({"ok": False, "msg": "no_claude"})
        args = ["mcp", "add", "--transport", "http", "--scope", "user", "temirkapig", mcp.url(),
                "--header", "Authorization: Bearer " + mcp.token()]
        rm = QProcess(self)
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(
            lambda: [self.log.emit(s) for s in bytes(p.readAllStandardOutput()).decode("utf-8", "replace").splitlines() if s.strip()])
        p.finished.connect(lambda code, _s: (self.log.emit("Claude Code: " + ("eklendi" if code == 0 else f"hata {code}")), p.deleteLater()))
        rm.finished.connect(lambda *_: (rm.deleteLater(), p.start(exe, args)))
        self.log.emit("> claude mcp add --transport http --scope user temirkapig " + mcp.url())
        rm.start(exe, ["mcp", "remove", "--scope", "user", "temirkapig"])
        return json.dumps({"ok": True})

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
        self.libs.cancel()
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
        self._ready = []
        # MCP sunucusu pencereyle birlikte açılır (açıksa); web görünümünü ilk araç çağrısında kurar
        self.mcp = mcp.McpServer(tools.McpTools(self), self)
        self.mcp.activity.connect(lambda n: self.bridge is not None and self.bridge.mcpActivity.emit(n))
        if prefs.get("mcp_on", False):
            self.mcp.start()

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
        self.bridge = Bridge(self, self)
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
        if ok:
            pend, self._ready = self._ready, []
            for fn in pend:
                fn()

    def when_ready(self, fn):
        """Sayfa yüklüyse hemen, değilse yüklenince (MCP araçları)."""
        self.ensure()
        if self.loaded:
            fn()
        else:
            self._ready.append(fn)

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
        self.mcp.stop()
        if self.bridge is not None:
            self.bridge.shutdown()
