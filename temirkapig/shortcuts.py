"""Kısayollar: tek tablo. Pencere QShortcut'larını, kısayol listesi penceresi (F1) ve komut paleti (Ctrl+K) buradan
okur. Kapsam: "app" her bölümde, "calc" yalnız hesap bölümlerinde (Devre sayfasında web düzenleyicinin tuşlarını
çalmasın). palette=False olanlar komut paletinde eylem olarak çıkmaz."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget)

from .i18n import tr

GROUPS = [
    ("general", ("Genel", "General")),
    ("file", ("Dosya", "File")),
    ("nav", ("Gezinme", "Navigation")),
    ("calc", ("Hesap", "Calculation")),
    ("view", ("Görünüm", "View")),
    ("mouse", ("Fare", "Mouse")),
]

# (kimlik, tuşlar, grup, kapsam, (Türkçe, English), komut paletinde)
SHORTCUTS = [
    ("palette", ("Ctrl+K",), "general", "app", ("Komut paleti", "Command palette"), False),
    ("help", ("F1", "Ctrl+/"), "general", "app", ("Kısayollar", "Keyboard shortcuts"), True),
    ("fullscreen", ("F11",), "general", "app", ("Tam ekran", "Full screen"), True),
    ("sec_mech", ("Ctrl+1",), "nav", "app", ("Makine bölümü", "Mechanical section"), True),
    ("sec_elec", ("Ctrl+2",), "nav", "app", ("Elektrik Elektronik bölümü", "Electrical & Electronics section"), True),
    ("sec_math", ("Ctrl+3",), "nav", "app", ("Matematik ve Bilgisayar bölümü", "Math & Computing section"), True),
    ("sec_solver", ("Ctrl+4",), "nav", "app", ("Denklem çözücü", "Equation solver"), True),
    ("sec_circuit", ("Ctrl+5",), "nav", "app", ("Devre simülatörü", "Circuit simulator"), True),
    ("back", ("Alt+Left",), "nav", "calc", ("Önceki hesap", "Previous calculation"), True),
    ("forward", ("Alt+Right",), "nav", "calc", ("Sonraki hesap", "Next calculation"), True),
    ("search", ("Ctrl+F",), "nav", "calc", ("Ağaçta ara", "Search the tree"), True),
    ("sidebar", ("Ctrl+B",), "nav", "calc", ("Kenar çubuğunu aç / kapat", "Toggle sidebar"), True),
    ("new", ("Ctrl+N",), "file", "app", ("Yeni proje", "New project"), True),
    ("open", ("Ctrl+O",), "file", "app", ("Proje aç…", "Open project…"), True),
    ("save", ("Ctrl+S",), "file", "app", ("Kaydet", "Save"), True),
    ("save_as", ("Ctrl+Shift+S",), "file", "app", ("Farklı kaydet…", "Save as…"), True),
    ("report", ("Ctrl+P",), "file", "calc", ("Hesap raporu (PDF)…", "Calculation report (PDF)…"), True),
    ("project_report", ("Ctrl+Shift+P",), "file", "calc", ("Proje raporu (PDF)…", "Project report (PDF)…"), True),
    ("verify", ("F9",), "file", "app", ("Doğrulama örnekleri…", "Verification cases…"), True),
    ("focus_input", ("Ctrl+E",), "calc", "calc", ("İlk girdiye git", "Go to first input"), True),
    ("copy_results", ("Ctrl+Shift+C",), "calc", "calc", ("Sonuçları kopyala", "Copy results"), True),
    ("pin", ("Ctrl+L",), "calc", "calc", ("Sonuçları sabitle / bırak", "Pin / unpin results"), True),
    ("undo", ("Ctrl+Z",), "calc", "calc", ("Geri al", "Undo"), True),
    ("redo", ("Ctrl+Y", "Ctrl+Shift+Z"), "calc", "calc", ("Yinele", "Redo"), True),
    ("deselect", ("Esc",), "calc", "none", ("Seçimi kaldır", "Clear selection"), False),
    ("toggle_mode", ("Ctrl+D",), "view", "calc", ("3B / çizim arası geç", "Switch 3D / drawing"), True),
    ("fit", ("Ctrl+0",), "view", "calc", ("Sığdır", "Fit to view"), True),
    ("zoom_in", ("Ctrl+=", "Ctrl++"), "view", "calc", ("Yakınlaştır", "Zoom in"), True),
    ("zoom_out", ("Ctrl+-",), "view", "calc", ("Uzaklaştır", "Zoom out"), True),
]

# yalnız listede gösterilir (fare ve odaklı alan tuşları)
EXTRA = [
    ("calc", ("Enter",), ("Onayla, sıradaki girdiye geç (Shift: önceki)", "Confirm, next input (Shift: previous)")),
    ("calc", ("↑", "↓"), ("Girdiyi bir adım değiştir (Shift ince, Ctrl kaba)", "Step input (Shift fine, Ctrl coarse)")),
    ("view", ("+", "−", "0"), ("Çizim odaktayken yakınlaştır / uzaklaştır / sığdır", "Zoom / fit while drawing has focus")),
    ("mouse", ("Tekerlek", "Wheel"), ("Odaktaki girdide değer (Shift ince, Ctrl kaba); başka yerde kaydırma",
                                       "Changes the focused input (Shift fine, Ctrl coarse); scrolls elsewhere")),
    ("mouse", ("Etiketi sürükle", "Drag label"), ("Girdi değerini kaydır", "Scrub the input value")),
    ("mouse", ("Çift tık", "Double-click"), ("Sonuç satırında: değeri kopyala; görünümde: sığdır",
                                            "On a result: copy value; on the view: fit")),
    ("mouse", ("Sağ tık", "Right-click"), ("Sonuç, ağaç ve görünüm menüleri", "Result, tree and view menus")),
    ("mouse", ("Orta tuş sürükle", "Middle-drag"), ("Görünümü kaydır", "Pan the view")),
    ("mouse", ("Sürükle", "Drag"), ("3B: döndür · çizim: kaydır", "3D: orbit · drawing: pan")),
]


def by_id():
    return {s[0]: s for s in SHORTCUTS}


def keys_of(sid):
    s = by_id().get(sid)
    return s[1] if s else ()


def native(k):
    """Ekranda gösterim (Ctrl+Shift+P); QKeySequence ile aynı biçim."""
    if k == "Esc":
        return "Esc"
    s = QKeySequence(k).toString(QKeySequence.SequenceFormat.NativeText) or k
    return s.replace("Left", "←").replace("Right", "→")


def label(sid):
    s = by_id().get(sid)
    return tr(s[4]) if s else sid


def conflicts():
    """Aynı tuşa iki eylem bağlı mı: [(tuş, kimlik1, kimlik2)]."""
    seen, out = {}, []
    for sid, keys, *_ in SHORTCUTS:
        for k in keys:
            n = QKeySequence(k).toString(QKeySequence.SequenceFormat.PortableText) if k != "Esc" else "Esc"
            if n in seen:
                out.append((n, seen[n], sid))
            seen[n] = sid
    return out


class ShortcutsDialog(QDialog):
    """F1: gruplu, sade kısayol listesi. available(kimlik) False olanlar gösterilmez."""

    def __init__(self, parent=None, available=None):
        super().__init__(parent)
        self.setObjectName("ShortcutsDlg")
        self.setWindowTitle(tr(("Kısayollar", "Keyboard shortcuts")))
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.resize(620, 640)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setObjectName("Scroll")
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("Pane")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 18, 24, 22)
        lay.setSpacing(4)
        rows = {g: [] for g, _ in GROUPS}
        for sid, keys, grp, _scope, name, _pal in SHORTCUTS:
            if available is None or available(sid):
                rows[grp].append(([native(k) for k in keys], tr(name)))
        for grp, keys, name in EXTRA:
            ks = [tr(keys)] if grp == "mouse" else list(keys)
            rows[grp].append((ks, tr(name)))
        for grp, gname in GROUPS:
            if not rows[grp]:
                continue
            head = QLabel(tr(gname))
            head.setObjectName("KbdGroup")
            lay.addSpacing(8)
            lay.addWidget(head)
            g = QGridLayout()
            g.setHorizontalSpacing(16)
            g.setVerticalSpacing(2)
            g.setColumnStretch(0, 1)
            for r, (ks, name) in enumerate(rows[grp]):
                nm = QLabel(name)
                nm.setObjectName("KbdName")
                nm.setWordWrap(True)
                g.addWidget(nm, r, 0)
                kb = QHBoxLayout()
                kb.setSpacing(4)
                kb.addStretch(1)
                for i, k in enumerate(ks):
                    if i:
                        sep = QLabel("/")
                        sep.setObjectName("KbdSep")
                        kb.addWidget(sep)
                    lb = QLabel(k)
                    lb.setObjectName("Kbd")
                    kb.addWidget(lb)
                g.addLayout(kb, r, 1)
            lay.addLayout(g)
        lay.addStretch(1)
        sc.setWidget(page)
        outer.addWidget(sc)
