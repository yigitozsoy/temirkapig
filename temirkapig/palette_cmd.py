"""Komut paleti (Ctrl+K): hesaplar, numaralı parçalar ve eylemler arasında Türkçe harf duyarsız (ı/i, ş/s, ğ/g, ç/c,
ö/o, ü/u) bulanık arama. Ok tuşları + Enter çalıştırır, Esc kapatır; son kullanılanlar üstte.

Arama saf işlevlerdedir (fold, search): test edilebilir. Pencere kendi girdilerini entries(win) ile verir."""
import re
import unicodedata
from dataclasses import dataclass, field

from PyQt6.QtCore import QEvent, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QFont, QFontMetrics, QPainter
from PyQt6.QtWidgets import (QFrame, QLineEdit, QListWidget, QListWidgetItem, QStyle,
                             QStyledItemDelegate, QVBoxLayout)

from . import theme
from .config import prefs

ICON = "Segoe Fluent Icons"
_DOTLESS = str.maketrans({"ı": "i", "İ": "i", "I": "i"})
RECENT_MAX = 8


def fold(s):
    """Arama için: Türkçe harfleri ve aksanları sadeleştirir, küçük harfe çevirir ('Çıkış' → 'cikis')."""
    s = unicodedata.normalize("NFKD", str(s).translate(_DOTLESS))
    return "".join(ch for ch in s if not unicodedata.combining(ch)).casefold()


_WORD = re.compile(r"[^\W_]+")


@dataclass
class Entry:
    id: str                    # "calc:beam", "part:beam:F", "act:report"
    kind: str                  # calc | part | action
    title: str
    sub: str = ""
    hint: str = ""             # sağda: kısayol ya da kod
    run: object = None
    words: str = ""            # ek arama metni (ad, modül, semboller...)
    glyph: str = ""
    tf: str = field(default="", repr=False)
    hay: str = field(default="", repr=False)

    def __post_init__(self):
        self.tf = fold(self.title)
        self.hay = fold(" ".join((self.title, self.sub, self.hint, self.words)))
        self._tw = _WORD.findall(self.tf)
        self._hw = _WORD.findall(self.hay)


def _subseq(q, s):
    it = iter(s)
    return all(ch in it for ch in q)


KIND_BONUS = {"calc": 4, "action": 3, "part": -12}


def score(e, tokens):
    """Her sözcük bulunmalı; başlıkta baştan > sözcük başı > içinde > diğer metinde > harf sırası."""
    total = 0
    for tk in tokens:
        if e.tf.startswith(tk):
            s = 100
        elif any(w.startswith(tk) for w in e._tw):
            s = 80
        elif tk in e.tf:
            s = 60
        elif any(w.startswith(tk) for w in e._hw):
            s = 45
        elif tk in e.hay:
            s = 32
        elif len(tk) >= 3 and _subseq(tk, e.tf):
            s = 12
        else:
            return None
        total += s
    return total + KIND_BONUS.get(e.kind, 0) - len(e.title) * 0.05


def search(entries, query, recent=(), limit=60, empty=None):
    """Sorguya göre sıralı girdiler. Boş sorguda: son kullanılanlar, sonra `empty` (verilmezse eylemler)."""
    q = fold(query).strip()
    rank = {rid: i for i, rid in enumerate(recent)}
    if not q:
        byid = {e.id: e for e in entries}
        out = [byid[r] for r in recent if r in byid]
        rest = [e for e in entries if (empty(e) if empty else e.kind == "action") and e.id not in rank]
        return (out + rest)[:limit]
    tokens = q.split()
    scored = []
    for i, e in enumerate(entries):
        s = score(e, tokens)
        if s is None:
            continue
        if e.id in rank:
            s += 25 - rank[e.id] * 2
        scored.append((-s, i, e))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [e for _s, _i, e in scored[:limit]]


def remember(eid):
    rec = [r for r in (prefs.get("palette_recent") or []) if r != eid]
    prefs.set("palette_recent", [eid] + rec[:RECENT_MAX - 1])


def recent():
    return list(prefs.get("palette_recent") or [])


# ------------------------------------------------------------------ görünüm
class _Delegate(QStyledItemDelegate):
    H = 38

    def sizeHint(self, _opt, _idx):
        return QSize(100, self.H)

    def paint(self, p, opt, idx):
        e = idx.data(Qt.ItemDataRole.UserRole)
        if e is None:
            return
        c = theme.pal()
        r = QRectF(opt.rect).adjusted(4, 1, -4, -1)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if opt.state & QStyle.StateFlag.State_Selected:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(theme.qcolor(c["selected"]))
            p.drawRoundedRect(r, 6, 6)
        elif opt.state & QStyle.StateFlag.State_MouseOver:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(theme.qcolor(c["hover"]))
            p.drawRoundedRect(r, 6, 6)
        x = r.left() + 12
        gf = QFont(ICON)
        gf.setPointSizeF(10)
        p.setFont(gf)
        p.setPen(theme.qcolor(c["text3"]))
        p.drawText(QRectF(x, r.top(), 20, r.height()), Qt.AlignmentFlag.AlignCenter, e.glyph)
        x += 30
        hf = QFont(opt.font)
        hf.setPointSizeF(8.5)
        hint_w = 0
        if e.hint:
            hint_w = QFontMetrics(hf).horizontalAdvance(e.hint) + 8
            p.setFont(hf)
            p.setPen(theme.qcolor(c["text3"]))
            p.drawText(QRectF(r.right() - 12 - hint_w, r.top(), hint_w, r.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, e.hint)
        avail = r.right() - 24 - hint_w - x
        tf = QFont(opt.font)
        tf.setPointSizeF(9.5)
        fm = QFontMetrics(tf)
        title = fm.elidedText(e.title, Qt.TextElideMode.ElideRight, int(avail))
        p.setFont(tf)
        p.setPen(theme.qcolor(c["text"]))
        p.drawText(QRectF(x, r.top(), avail, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, title)
        tw = fm.horizontalAdvance(title)
        if e.sub and avail - tw > 40:
            sf = QFont(opt.font)
            sf.setPointSizeF(8.5)
            sfm = QFontMetrics(sf)
            sub = sfm.elidedText(e.sub, Qt.TextElideMode.ElideRight, int(avail - tw - 14))
            p.setFont(sf)
            p.setPen(theme.qcolor(c["text3"]))
            p.drawText(QRectF(x + tw + 12, r.top(), avail - tw - 12, r.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, sub)
        p.restore()


class CommandPalette(QFrame):
    """Ortada açılan, çerçevesiz kutu. entries: Entry listesi (açılışta pencereden alınır)."""

    def __init__(self, win, entries, placeholder):
        super().__init__(None, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.win, self.entries = win, entries
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        box = QFrame()
        box.setObjectName("Palette")
        outer.addWidget(box)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        self.edit = QLineEdit()
        self.edit.setObjectName("PaletteEdit")
        self.edit.setPlaceholderText(placeholder)
        self.edit.textChanged.connect(self.refresh)
        self.edit.installEventFilter(self)
        lay.addWidget(self.edit)
        self.list = QListWidget()
        self.list.setObjectName("PaletteList")
        self.list.setItemDelegate(_Delegate(self.list))
        self.list.setMouseTracking(True)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.itemClicked.connect(lambda it: self.run(it.data(Qt.ItemDataRole.UserRole)))
        lay.addWidget(self.list)
        self.refresh("")

    def refresh(self, text):
        res = search(self.entries, text, recent(), empty=lambda e: e.kind == "action")
        self.list.clear()
        for e in res:
            it = QListWidgetItem()
            it.setData(Qt.ItemDataRole.UserRole, e)
            self.list.addItem(it)
        if res:
            self.list.setCurrentRow(0)
        rows = min(max(len(res), 1), 9)
        self.list.setFixedHeight(rows * _Delegate.H + 4)
        self.adjustSize()

    def eventFilter(self, obj, ev):
        if obj is self.edit and ev.type() == QEvent.Type.KeyPress:
            k, n = ev.key(), self.list.count()
            if k in (Qt.Key.Key_Down, Qt.Key.Key_Up, Qt.Key.Key_PageDown, Qt.Key.Key_PageUp) and n:
                step = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1, Qt.Key.Key_PageDown: 8, Qt.Key.Key_PageUp: -8}[k]
                row = self.list.currentRow() + step
                if k in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                    row %= n
                self.list.setCurrentRow(max(0, min(n - 1, row)))
                return True
            if k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                it = self.list.currentItem()
                if it is not None:
                    self.run(it.data(Qt.ItemDataRole.UserRole))
                return True
            if k == Qt.Key.Key_Escape:
                self.close()
                return True
        return super().eventFilter(obj, ev)

    def run(self, e):
        if e is None:
            return
        remember(e.id)
        self.close()
        if e.run is not None:
            QTimer.singleShot(0, e.run)

    def popup(self):
        w = self.win
        width = max(420, min(640, w.width() - 120))
        self.setFixedWidth(width)
        self.adjustSize()
        g = w.geometry()
        self.move(g.x() + (g.width() - width) // 2, g.y() + max(48, int(g.height() * 0.12)))
        self.show()
        self.raise_()
        self.activateWindow()
        self.edit.setFocus()


class PickList(CommandPalette):
    """Aynı görünümde seçim listesi (hesaplar arası aktarım / bağ): boş aramada bütün seçenekler, son kullanılanlara
    yazılmaz."""

    def refresh(self, text):
        res = search(self.entries, text, (), limit=200, empty=lambda e: True)
        self.list.clear()
        for e in res:
            it = QListWidgetItem()
            it.setData(Qt.ItemDataRole.UserRole, e)
            self.list.addItem(it)
        if res:
            self.list.setCurrentRow(0)
        rows = min(max(len(res), 1), 10)
        self.list.setFixedHeight(rows * _Delegate.H + 4)
        self.adjustSize()

    def run(self, e):
        if e is None:
            return
        self.close()
        if e.run is not None:
            QTimer.singleShot(0, e.run)
