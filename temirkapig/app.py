"""Giriş: tek örnek (ikinci açılış var olan pencereyi öne getirir), tamga ortak ayar eşitlemesi."""
import ctypes
import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

SERVER_NAME = "temirkapig-" + (os.environ.get("USERNAME") or "user")


def _file_arg(argv):
    """Komut satırındaki (çift tıkla açılan) .tmrkpg dosyası."""
    for a in argv[1:]:
        if a.lower().endswith(".tmrkpg") and os.path.isfile(a):
            return os.path.abspath(a)
    return None


def _already_running(path=None):
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show\n" + (b"open " + path.encode("utf-8") + b"\n" if path else b""))
        sock.flush()
        sock.waitForBytesWritten(300)
        sock.disconnectFromServer()
        return True
    return False


def main():
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("tamga.temirkapig")
    except Exception:
        pass
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    # QtWebEngine (Elektrik Elektronik sekmesi) QApplication'dan önce yüklenmeli; 3B görünümle GL bağlamı paylaşır
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    try:
        import PyQt6.QtWebEngineWidgets  # noqa: F401
    except ImportError:
        pass
    app = QApplication(sys.argv)
    app.setApplicationName("temir kapıg")
    path = _file_arg(sys.argv)
    if _already_running(path):
        return 0

    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    from . import tamga_sync, theme
    from .config import prefs
    from .window import MainWindow
    app.setStyleSheet(theme.stylesheet())
    win = MainWindow()
    theme.manager.window = win
    tamga_sync.install(prefs, theme.manager)
    win.show()
    if path:
        win.open_file(path)

    def on_conn():
        s = server.nextPendingConnection()
        if s is None:
            return

        def read():
            data = bytes(s.readAll()).decode("utf-8", "replace")
            if "show" in data:
                if win.isMinimized():
                    win.showNormal()
                win.show()
                win.raise_()
                win.activateWindow()
            for line in data.splitlines():
                if line.startswith("open ") and os.path.isfile(line[5:]):
                    win.open_file(line[5:])
        s.readyRead.connect(read)
    server.newConnection.connect(on_conn)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
