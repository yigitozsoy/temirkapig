"""Kodu VS Code'da (PlatformIO eklentisiyle) açma ve iki yönlü eşitleme.

Proje Belgeler\\PlatformIO\\Projects\\temirkapig-<kart> altına yazılır (PlatformIO'nun kendi proje yeri; eklentinin
"Projects" listesinde de görünür). Bağlıyken editördeki değişiklik dosyaya, VS Code'da kaydedilen değişiklik editöre
gelir; içerik aynıysa hiçbir şey yazılmaz (döngü olmaz)."""
import glob
import os
import shutil

from PyQt6.QtCore import QFileSystemWatcher, QObject, QProcess, QTimer, pyqtSignal

from . import flasher

PROJECTS = os.path.join(os.path.expanduser("~"), "Documents", "PlatformIO", "Projects")
EXT_ID = "platformio.platformio-ide"


def find_code():
    """VS Code: (Code.exe, code.cmd)."""
    local = os.environ.get("LOCALAPPDATA", "")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    for base in (os.path.join(local, "Programs", "Microsoft VS Code"), os.path.join(pf, "Microsoft VS Code")):
        exe = os.path.join(base, "Code.exe")
        if os.path.isfile(exe):
            return exe, os.path.join(base, "bin", "code.cmd")
    cmd = shutil.which("code")
    if cmd:
        base = os.path.dirname(os.path.dirname(cmd))
        exe = os.path.join(base, "Code.exe")
        return (exe if os.path.isfile(exe) else ""), cmd
    return "", ""


def has_extension():
    return bool(glob.glob(os.path.join(os.path.expanduser("~"), ".vscode", "extensions", EXT_ID + "-*")))


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


class VsLink(QObject):
    """Açık VS Code projesiyle eşitleme."""
    code_changed = pyqtSignal(str)       # VS Code'da kaydedildi
    line = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.proj = None
        self.src = None
        self.watch = QFileSystemWatcher(self)
        self.watch.fileChanged.connect(self._changed)
        self.watch.directoryChanged.connect(self._changed)
        self._t = QTimer(self, singleShot=True, interval=250)
        self._t.timeout.connect(self._pull)

    def info(self):
        exe, cmd = find_code()
        return {"code": bool(exe or cmd), "ext": has_extension(), "proj": self.proj or ""}

    def open(self, code, part_type, mcu="", port=""):
        b = flasher.board_for(part_type, mcu)
        if not b:
            return False, "no_board"
        exe, cmd = find_code()
        if not (exe or cmd):
            return False, "no_code"
        proj = os.path.join(PROJECTS, "temirkapig-" + b[1])
        flasher.write_project(code, b[0], b[1], port, proj=proj)
        self._link(proj)
        if exe:
            ok = QProcess.startDetached(exe, [proj])[0]
        else:
            ok = QProcess.startDetached("cmd.exe", ["/c", cmd, proj])[0]
        return (True, proj) if ok else (False, "start_failed")

    def install_extension(self):
        _exe, cmd = find_code()
        if not cmd or not os.path.isfile(cmd):
            return False
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(
            lambda: [self.line.emit(s) for s in bytes(p.readAllStandardOutput()).decode("utf-8", "replace").splitlines() if s.strip()])
        p.finished.connect(lambda *_: (self.line.emit("PlatformIO eklentisi: " + ("kurulu" if has_extension() else "kurulamadı")), p.deleteLater()))
        self.line.emit(f"> code --install-extension {EXT_ID}")
        p.start("cmd.exe", ["/c", cmd, "--install-extension", EXT_ID])
        return True

    def _link(self, proj):
        if self.watch.files():
            self.watch.removePaths(self.watch.files())
        if self.watch.directories():
            self.watch.removePaths(self.watch.directories())
        self.proj = proj
        self.src = os.path.join(proj, "src", "main.ino")
        self.watch.addPath(self.src)
        self.watch.addPath(os.path.dirname(self.src))   # kaydetme dosyayı yeniden oluşturursa izleme kopmasın

    def push(self, code):
        """Editörde değişti: bağlıysa dosyaya yaz (farklıysa)."""
        if not self.src:
            return
        if _read(self.src) == code:
            return
        try:
            with open(self.src, "w", encoding="utf-8", newline="\n") as f:
                f.write(code)
        except OSError:
            pass

    def _changed(self, _path):
        if self.src and os.path.isfile(self.src) and self.src not in self.watch.files():
            self.watch.addPath(self.src)
        self._t.start()

    def _pull(self):
        txt = _read(self.src) if self.src else None
        if txt is not None:
            self.code_changed.emit(txt)
