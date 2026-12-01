"""Görünüm: ailenin paletleri (palette.py, tamga ile aynı), stil sayfası, çizim renkleri, logo boyama, canlı tema."""
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication

from .config import prefs
from .palette import ACCENTS, PALETTES, VARIANTS, _LEGACY

ICON = '"Segoe Fluent Icons", "Segoe MDL2 Assets"'
TECH = "Bahnschrift"


def accent():
    v = str(prefs.get("accent", "gray") or "gray")
    if re.fullmatch(r"#[0-9a-fA-F]{6}", v):
        return v.lower()
    return ACCENTS.get(v, ACCENTS["gray"])


def current_variant():
    v = prefs.get("theme", "amoled")
    v = _LEGACY.get(v, v)
    return v if v in VARIANTS else "amoled"


def is_dark():
    return VARIANTS[current_variant()][2] == "dark"


def pal():
    v = current_variant()
    d = dict(PALETTES[VARIANTS[v][2]])
    d.update(VARIANTS[v][3])
    return d


def color(role):
    return accent() if role == "accent" else pal().get(role, role)


def qcolor(c):
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+))?\s*\)", c)
    if m:
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        return QColor(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(round(a * 255)))
    return QColor(c)


def hl():
    """Vurgu: seçili parça, birincil düğme. Gri vurguda (varsayılan) metin rengi; renkli vurguda o renk."""
    if str(prefs.get("accent", "gray") or "gray") == "gray":
        return color("text")
    return accent()


def hl_fg():
    c = QColor(hl())
    return "#0f0f0f" if (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) > 150 else "#ffffff"


def canvas_colors():
    c = pal()
    h = QColor(hl())
    fill = QColor(h)
    fill.setAlpha(46 if is_dark() else 34)
    return {
        "bg": qcolor(c["bg"]), "bg2": qcolor(c["card"] if is_dark() else c["bg2"]), "fill": qcolor(c["surface"]),
        "line": qcolor(c["text2"]), "faint": qcolor(c["text3"]), "dim": qcolor(c["text2"]), "ink": qcolor(c["text"]),
        "hl": h, "hl_fill": fill, "hl_fg": QColor(hl_fg()),
    }


def status():
    """Denetim renkleri (uygun / dikkat / yetersiz): yalnız simgede ve kart kenarında; metin normal renkte."""
    if is_dark():
        return {"ok": "#5cbf7f", "warn": "#e2a640", "bad": "#ef6b67"}
    return {"ok": "#2f8f52", "warn": "#b9770e", "bad": "#cc3b37"}


def tinted(path, height, dpr=1.0, col=None):
    """Logoyu (beyaz, saydam PNG) verilen renge boyar."""
    pm = QPixmap(path)
    if pm.isNull():
        return pm
    pm = pm.scaledToHeight(int(height * dpr), Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(pm.size())
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.drawPixmap(0, 0, pm)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(out.rect(), qcolor(col or color("text")))
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def stylesheet():
    c = pal()
    h, hf = hl(), hl_fg()
    panel = c["card"] if is_dark() else c["bg2"]
    st = status()
    return f"""
* {{ font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 9.5pt; color: {c['text']}; }}
QMainWindow, #Root {{ background: {c['bg']}; }}
QToolTip {{ background: rgba(97,97,97,0.92); color: #ffffff; border: none; padding: 5px 8px; border-radius: 4px; }}
QScrollArea, #Scroll > QWidget > QWidget {{ background: transparent; border: none; }}
#Pane {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px 2px 2px 1px; }}
QScrollBar::handle:vertical {{ background: {c['scroll']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover, QScrollBar::handle:vertical:pressed {{ background: {c['text3']}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; width: 0; background: none; }}
QScrollBar:horizontal {{ height: 0; }}
#Divider {{ background: {c['divider']}; border: none; max-height: 1px; min-height: 1px; }}
#VDivider {{ background: {c['divider']}; border: none; max-width: 1px; min-width: 1px; min-height: 20px; max-height: 20px; }}
QSplitter::handle {{ background: {c['divider']}; }}

#Toolbar, #Status, #Side, #Inspector {{ background: {panel}; }}
#Center, #Canvas, #CanvasBar {{ background: {c['bg']}; }}
#AppName {{ font-weight: 600; font-size: 10.5pt; }}
#IconBtn, #IconBtnBox {{ font-family: {ICON}; font-size: 11pt; background: transparent; border: none; border-radius: 6px;
                        min-width: 32px; max-width: 32px; min-height: 30px; max-height: 30px; padding: 0; color: {c['text2']}; }}
#IconBtn:hover {{ background: {c['hover']}; color: {c['text']}; }}
#IconBtn:pressed {{ background: {c['pressed']}; }}
#IconBtn:disabled {{ color: {c['text3']}; background: transparent; }}
#IconBtnBox {{ background: {c['surface']}; min-height: 36px; max-height: 36px; min-width: 38px; max-width: 38px; border-radius: 8px; }}
#IconBtnBox:hover {{ background: {c['surface_hover']}; color: {c['text']}; }}
#IconBtnBox:pressed {{ background: {c['pressed']}; }}
QPushButton#Tool {{ background: transparent; border: none; border-radius: 6px; min-height: 30px; padding: 0; }}
QPushButton#Tool:hover {{ background: {c['hover']}; }}
QPushButton#Tool:checked {{ background: {c['selected']}; }}
QPushButton#Tool:pressed {{ background: {c['pressed']}; }}
QPushButton#Tool:disabled {{ background: transparent; }}
#ToolText:disabled, #ToolGlyph:disabled {{ color: {c['text3']}; }}
QPushButton#Tool::menu-indicator {{ image: none; width: 0; }}
QMenu {{ background: {panel}; border: 1px solid {c['divider']}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 6px 28px 6px 12px; border-radius: 5px; background: transparent; color: {c['text']}; }}
QMenu::item:selected {{ background: {c['hover']}; }}
QMenu::item:disabled {{ color: {c['text3']}; }}
QMenu::separator {{ height: 1px; background: {c['divider']}; margin: 4px 6px; }}
QMenu::right-arrow {{ width: 8px; height: 8px; }}
QDialog {{ background: {panel}; }}
QLineEdit#PaletteEdit {{ selection-background-color: rgba(128,128,128,0.45); selection-color: {c['text']}; }}
#IconBtnBox:checked {{ background: {c['selected']}; color: {c['text']}; }}
#ToolGlyph {{ font-family: {ICON}; font-size: 10.5pt; color: {c['text2']}; background: transparent; }}
#ToolText {{ background: transparent; }}
#Search {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 8px; min-height: 30px;
          padding: 0 6px; selection-background-color: rgba(128,128,128,0.45); selection-color: {c['text']}; }}
#Search:focus {{ border-color: {c['text3']}; }}
#Palette {{ background: {panel}; border: 1px solid {c['input_border']}; border-radius: 12px; }}
QLineEdit#PaletteEdit {{ background: transparent; border: none; border-bottom: 1px solid {c['divider']}; border-radius: 0;
                        min-height: 38px; padding: 0 8px; font-size: 11pt; }}
QListWidget#PaletteList {{ background: transparent; border: none; outline: 0; }}
#Toast {{ background: rgba(97,97,97,0.94); color: #ffffff; border-radius: 6px; padding: 6px 12px; font-size: 9pt; }}
#KbdGroup {{ color: {c['text2']}; font-size: 8.5pt; font-weight: 600; padding-top: 6px; letter-spacing: 0.3px; }}
#KbdName {{ color: {c['text']}; padding: 3px 0; }}
#Kbd {{ background: {c['surface']}; border: 1px solid {c['input_border']}; border-radius: 4px; padding: 1px 7px;
        font-family: "{TECH}"; font-size: 9pt; color: {c['text']}; }}
#KbdSep {{ color: {c['text3']}; }}
#SearchGlyph {{ font-family: {ICON}; font-size: 9.5pt; color: {c['text3']}; background: transparent; }}
#BarGlyph {{ font-family: {ICON}; font-size: 10pt; color: {c['text2']}; }}

#SideHead {{ font-weight: 600; color: {c['text2']}; font-size: 9pt; }}
QTreeWidget#Tree {{ background: transparent; border: none; outline: 0; padding: 0 6px; show-decoration-selected: 1; }}
QTreeWidget#Tree::item {{ min-height: 27px; padding: 0 4px; border: none; color: {c['text']}; }}
QTreeWidget#Tree::item:hover {{ background: {c['hover']}; }}
QTreeWidget#Tree::item:selected {{ background: {h}; color: {hf}; }}
QTreeWidget#Tree::branch {{ background: transparent; border: none; image: none; border-image: none; }}
QTreeWidget#Tree::branch:selected {{ background: {h}; }}
QTreeWidget#Tree::branch:hover {{ background: {c['hover']}; }}

#InsTitle {{ font-size: 12pt; font-weight: 600; }}
#Code {{ color: {c['text3']}; font-family: "{TECH}"; font-size: 9.5pt; }}
#Section {{ font-size: 10pt; font-weight: 600; padding-top: 4px; }}
#Small {{ color: {c['text2']}; font-size: 9pt; }}
#Muted {{ color: {c['text2']}; }}
#Faint {{ color: {c['text3']}; font-size: 8.5pt; }}
#ColHead {{ color: {c['text3']}; font-size: 8.5pt; }}
#InName {{ color: {c['text2']}; }}
#InName:hover {{ color: {c['text']}; }}
#InName[sel="true"] {{ color: {c['text']}; font-weight: 600; }}
#Sym {{ font-family: "Cambria Math", "Segoe UI"; font-size: 10.5pt; color: {c['text2']}; background: transparent; }}
#RowName {{ color: {c['text2']}; background: transparent; }}
#Value {{ font-weight: 600; background: transparent; }}
#Unit {{ color: {c['text3']}; background: transparent; }}
#Row {{ background: transparent; border-radius: 6px; }}
#Row:hover {{ background: {c['hover']}; }}
#Row[sel="true"] {{ background: {c['selected']}; }}
#Row[sel="true"] #RowName, #Row[sel="true"] #Sym {{ color: {c['text']}; }}
#FormulaBig {{ font-family: "Cambria Math", "Segoe UI"; font-size: 12pt; }}
#Error {{ color: {c['text2']}; }}
#Verdict {{ background: {c['surface']}; border-radius: 8px; border-left: 3px solid {c['text3']}; }}
#Verdict[level="ok"] {{ border-left-color: {st['ok']}; }}
#Verdict[level="warn"] {{ border-left-color: {st['warn']}; }}
#Verdict[level="bad"] {{ border-left-color: {st['bad']}; }}
#VGlyph, #VGlyphSmall {{ font-family: {ICON}; font-size: 11pt; background: transparent; }}
#VGlyphSmall {{ font-size: 8.5pt; padding-top: 3px; }}
#VGlyph[level="ok"], #VGlyphSmall[level="ok"] {{ color: {st['ok']}; }}
#VGlyph[level="warn"], #VGlyphSmall[level="warn"] {{ color: {st['warn']}; }}
#VGlyph[level="bad"], #VGlyphSmall[level="bad"] {{ color: {st['bad']}; }}
#VTitle {{ font-weight: 600; background: transparent; }}
#VText {{ background: transparent; }}
#VTextOk {{ color: {c['text2']}; background: transparent; font-size: 9pt; }}
QPushButton#GroupHead {{ background: transparent; border: none; border-radius: 6px; min-height: 26px; padding: 0; text-align: left; }}
QPushButton#GroupHead:hover {{ background: {c['hover']}; }}
#GroupGlyph {{ font-family: {ICON}; font-size: 7.5pt; color: {c['text3']}; background: transparent; }}
#GroupText {{ color: {c['text2']}; font-size: 8.5pt; font-weight: 600; background: transparent; letter-spacing: 0.3px; }}
#RefVal {{ color: {c['text3']}; background: transparent; }}
#Value[changed="true"] {{ text-decoration: underline; }}
QTabBar#Tabs {{ background: transparent; }}
QTabBar#Tabs::tab {{ background: transparent; border: none; padding: 10px 12px 8px 12px; color: {c['text2']};
                    border-bottom: 2px solid transparent; }}
QTabBar#Tabs::tab:selected {{ color: {c['text']}; font-weight: 600; border-bottom: 2px solid {h}; }}
QTabBar#Tabs::tab:hover {{ color: {c['text']}; }}

QPushButton {{ background: {c['surface']}; border: none; border-radius: 8px; padding: 0 14px; min-height: 32px; font-weight: 600; }}
QPushButton:hover {{ background: {c['surface_hover']}; }}
QPushButton:pressed {{ background: {c['pressed']}; }}
QPushButton:disabled {{ color: {c['text3']}; }}
QPushButton#Primary {{ background: {h}; color: {hf}; min-height: 36px; }}
QPushButton#Primary:hover {{ background: {h}; border: 1px solid {c['text3']}; }}
QPushButton#Primary:pressed {{ background: {c['text2']}; border: none; }}
QPushButton#Flat {{ background: transparent; color: {c['text2']}; font-weight: 500; min-height: 26px; padding: 0 8px; }}
QPushButton#Flat:hover {{ background: {c['hover']}; color: {c['text']}; }}
QPushButton#Flat:pressed {{ background: {c['pressed']}; }}
QPushButton#GridBtn {{ background: transparent; color: {c['text2']}; font-weight: 500; min-height: 24px; padding: 0 6px;
    border-radius: 6px; }}
QPushButton#GridBtn:hover {{ background: {c['hover']}; color: {c['text']}; }}
QPushButton#GridBtn:pressed {{ background: {c['pressed']}; }}
QSlider#Zoom::groove:horizontal {{ height: 3px; background: {c['divider']}; border-radius: 1px; }}
QSlider#Zoom::sub-page:horizontal {{ background: {h}; border-radius: 1px; }}
QSlider#Zoom::handle:horizontal {{ background: {h}; width: 12px; height: 12px; margin: -5px 0; border-radius: 6px; }}
QComboBox#ViewCombo {{ background: {c['surface']}; border: none; border-radius: 6px; padding: 2px 10px; min-height: 24px; }}
QComboBox#ViewCombo:hover {{ background: {c['surface_hover']}; }}
QComboBox#ViewCombo::drop-down {{ border: none; width: 16px; }}
QComboBox#ViewCombo QAbstractItemView {{ background: {panel}; border: 1px solid {c['divider']}; selection-background-color: {c['selected']};
                                          selection-color: {c['text']}; outline: 0; }}
QComboBox#ChoiceBox {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 6px;
                      padding: 0 8px; min-height: 28px; }}
QComboBox#ChoiceBox:hover {{ border-color: {c['text3']}; }}
QComboBox#ChoiceBox:focus {{ border-color: {c['text2']}; }}
QComboBox#ChoiceBox::drop-down {{ border: none; width: 18px; }}
QComboBox#ChoiceBox QAbstractItemView {{ background: {panel}; border: 1px solid {c['divider']}; selection-background-color: {c['selected']};
                                         selection-color: {c['text']}; outline: 0; }}
QDoubleSpinBox {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 6px;
                  padding: 0 8px; min-height: 28px; selection-background-color: rgba(128,128,128,0.45); selection-color: {c['text']}; }}
QDoubleSpinBox:hover {{ border-color: {c['text3']}; }}
QDoubleSpinBox:focus {{ border-color: {c['text2']}; }}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: none; }}
QDoubleSpinBox::up-arrow, QDoubleSpinBox::down-arrow {{ width: 0; height: 0; image: none; }}
QLineEdit#TextBox, QPlainTextEdit#Code {{ background: {c['input_bg']}; color: {c['text']}; border: 1px solid {c['input_border']};
    border-radius: 6px; padding: 0 8px; min-height: 28px; selection-background-color: rgba(128,128,128,0.45);
    selection-color: {c['text']}; }}
QPlainTextEdit#Code {{ padding: 6px 4px; }}
QLineEdit#TextBox:hover, QPlainTextEdit#Code:hover {{ border-color: {c['text3']}; }}
QLineEdit#TextBox:focus, QPlainTextEdit#Code:focus {{ border-color: {c['text2']}; }}
QLabel#Small[err="true"] {{ color: {status()['bad']}; }}
"""


class ThemeManager:
    """tamga_sync temayı değiştirince apply() çağırır: stil sayfası ve pencere yeniden boyanır."""

    def __init__(self):
        self.window = None

    def apply(self):
        app = QApplication.instance()
        if app:
            app.setStyleSheet(stylesheet())
        if self.window is not None:
            self.window.restyle()


manager = ThemeManager()
