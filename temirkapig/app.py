"""Giriş: tek örnek (ikinci açılış var olan pencereyi öne getirir), tamga ortak ayar eşitlemesi."""
import ctypes
import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

SERVER_NAME = "temirkapig-" + (os.environ.get("USERNAME") or "user")


def _already_running():
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show\n")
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
    if _already_running():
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

    def on_conn():
        s = server.nextPendingConnection()
        if s is None:
            return

        def read():
            if b"show" in bytes(s.readAll()):
                if win.isMinimized():
                    win.showNormal()
                win.show()
                win.raise_()
                win.activateWindow()
        s.readyRead.connect(read)
    server.newConnection.connect(on_conn)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
