# -*- mode: python ; coding: utf-8 -*-
# PyInstaller tanımı. packaging\build.ps1 üzerinden çalıştırın.
# Çıktı: build\dist\temirkapig\temirkapig.exe
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

datas = [(os.path.join(ROOT, "temirkapig", "assets"), os.path.join("temirkapig", "assets")),
         # Elektrik Elektronik sekmesi: devre aracının sayfası, betikleri, stilleri, three.js
         (os.path.join(ROOT, "temirkapig", "web"), os.path.join("temirkapig", "web"))]
d = os.path.join(ROOT, "temirkapig", "calc")
hiddenimports = [f"temirkapig.calc.{f[:-3]}" for f in os.listdir(d) if f.endswith(".py") and f != "__init__.py"]
hiddenimports += [f"temirkapig.electro.{m}" for m in ("page", "flasher", "libs", "mcp", "tools", "vscode")]
hiddenimports += ["PyQt6.QtWebEngineWidgets",
                  "PyQt6.QtWebEngineCore", "PyQt6.QtWebChannel", "PyQt6.QtSerialPort"]
EXCLUDES = [
    "tkinter", "unittest", "pydoc", "test", "lib2to3", "matplotlib", "scipy", "pandas", "IPython", "PIL",
    "pyflakes", "PyQt6.QtQml",
    "PyQt6.QtQuick", "PyQt6.QtQuickWidgets", "PyQt6.Qt3DCore", "PyQt6.QtBluetooth", "PyQt6.QtSql",
    "PyQt6.QtTest", "PyQt6.QtDesigner", "PyQt6.QtHelp", "PyQt6.QtPdf", "PyQt6.QtPdfWidgets",
    "PyQt6.QtPositioning", "PyQt6.QtSensors", "PyQt6.QtMultimedia", "PyQt6.QtSvg",
    "PyQt6.QtCharts", "PyQt6.QtOpenGLWidgets",
]

a = Analysis(
    [os.path.join(ROOT, "main.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="temirkapig",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    version=os.path.join(SPECPATH, "version_info.txt"),
    icon=[os.path.join(ROOT, "temirkapig", "assets", "logo.ico")],
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="temirkapig")
