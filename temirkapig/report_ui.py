"""Rapor penceresi: solda başlık bloğu (proje, müşteri, belge no, revizyon, kişiler, logo, kapsam), sağda içerik
seçenekleri, rapor dili ve proje raporu için hesap listesi. "Önizle" sayfaları gösterir, "PDF olarak kaydet" yazar ve
açar, "CSV" sonuç tablosunu Excel'e uygun yazar. Başlık bilgileri prefs "report_meta" altında hatırlanır (tarih hariç).
Metinler (TR, EN) bu dosyada; i18n.py'ye bağlı değil."""
import os

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QGuiApplication, QPixmap
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame,
                             QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                             QPlainTextEdit, QProgressDialog, QPushButton, QRadioButton, QScrollArea, QVBoxLayout,
                             QWidget)

from . import calc, report, theme
from . import project as projfile
from .config import prefs
from .i18n import is_tr

S = {
    "title": ("Rapor", "Report"),
    "head": ("Başlık bloğu", "Title block"),
    "content": ("İçerik", "Content"),
    "r_title": ("Rapor başlığı", "Report title"),
    "company": ("Firma", "Company"),
    "project": ("Proje", "Project"),
    "client": ("Müşteri", "Client"),
    "doc_no": ("Belge no", "Document no."),
    "rev": ("Revizyon", "Revision"),
    "prepared": ("Hazırlayan", "Prepared by"),
    "checked": ("Kontrol eden", "Checked by"),
    "approved": ("Onaylayan", "Approved by"),
    "date": ("Tarih", "Date"),
    "date_ph": ("boşsa bugün", "today if empty"),
    "logo": ("Logo", "Logo"),
    "logo_pick": ("Seç…", "Choose…"),
    "logo_none": ("Logo yok", "No logo"),
    "logo_clear": ("Kaldır", "Remove"),
    "scope": ("Açıklama / kapsam", "Description / scope"),
    "scope_ph": ("Proje notu; rapora “Açıklama / kapsam” olarak girer",
                 "Project note; appears as “Description / scope”"),
    "which": ("Rapor", "Report"),
    "single": ("Bu hesap", "This calculation"),
    "proj": ("Proje raporu (birden çok hesap)", "Project report (several calculations)"),
    "calcs": ("Hesaplar", "Calculations"),
    "calcs_hint": ("Girdisi kaydedilmiş hesaplar", "Calculations with saved inputs"),
    "o_checks": ("Uygunluk değerlendirmesi", "Design assessment"),
    "o_drawing": ("Çizim", "Drawing"),
    "o_view3d": ("3B görüntü (çizimi olan hesaplarda da)", "3D view (also where a drawing exists)"),
    "o_formulas": ("Formüller", "Formulas"),
    "o_refs": ("Yöntem ve kaynaklar", "Method and references"),
    "o_sign": ("İmza bloğu", "Signature block"),
    "lang": ("Rapor dili", "Report language"),
    "preview": ("Önizle", "Preview"),
    "csv": ("CSV…", "CSV…"),
    "csv_tip": ("Girdi ve sonuçları Excel için CSV olarak kaydet", "Save inputs and results as CSV for Excel"),
    "save": ("PDF olarak kaydet", "Save as PDF"),
    "cancel": ("Kapat", "Close"),
    "pv_title": ("Önizleme", "Preview"),
    "pv_pages": ("{} sayfa", "{} pages"),
    "err": ("Dosya yazılamadı: {}", "Could not write file: {}"),
    "none": ("Rapora girecek hesap seçilmedi", "No calculation selected for the report"),
    "working": ("Rapor hazırlanıyor…", "Preparing the report…"),
    "stop": ("Vazgeç", "Cancel"),
    "img_filter": ("Resimler (*.png *.jpg *.jpeg *.bmp)", "Images (*.png *.jpg *.jpeg *.bmp)"),
}

FIELDS = (("title", "r_title"), ("company", "company"), ("project", "project"), ("client", "client"),
          ("doc_no", "doc_no"), ("rev", "rev"), ("prepared", "prepared"), ("checked", "checked"),
          ("approved", "approved"), ("date", "date"))
OPT_KEYS = ("checks", "drawing", "view3d", "formulas", "refs", "sign")


def _t(key, *a):
    s = S[key][0 if is_tr() else 1]
    return s.format(*a) if a else s


def _tr(pair):
    return pair[0] if is_tr() else pair[-1]


def _sheet_css():
    """Uygulama stil sayfasını tamamlar: bu pencerede kullanılan, ana pencerede olmayan denetimler."""
    c = theme.pal()
    h = theme.hl()
    panel = c["card"] if theme.is_dark() else c["bg2"]
    return f"""
QDialog#ReportDialog, QDialog#ReportPreview {{ background: {panel}; }}
#RepHead {{ font-size: 12pt; font-weight: 600; }}
#RepSection {{ color: {c['text2']}; font-size: 8.5pt; font-weight: 600; letter-spacing: 0.3px; padding-top: 6px; }}
#RepLabel {{ color: {c['text2']}; }}
#RepHint {{ color: {c['text3']}; font-size: 8.5pt; }}
QLineEdit#RepEdit, QPlainTextEdit#RepEdit {{ background: {c['input_bg']}; border: 1px solid {c['input_border']};
    border-radius: 6px; padding: 0 8px; min-height: 28px; selection-background-color: {theme.accent()}; }}
QPlainTextEdit#RepEdit {{ padding: 4px 6px; }}
QLineEdit#RepEdit:focus, QPlainTextEdit#RepEdit:focus {{ border-color: {h}; }}
QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; min-height: 24px; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {c['text3']};
    background: {c['input_bg']}; }}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {h}; border-color: {h}; }}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{ border-color: {c['divider']}; }}
QCheckBox:disabled, QRadioButton:disabled {{ color: {c['text3']}; }}
QListWidget#RepList {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 6px;
    outline: 0; padding: 2px; }}
QListWidget#RepList::item {{ min-height: 24px; padding: 0 4px; border-radius: 4px; }}
QListWidget#RepList::item:hover {{ background: {c['hover']}; }}
QListWidget#RepList::item:selected {{ background: {c['selected']}; color: {c['text']}; }}
QListWidget#RepList::indicator {{ width: 13px; height: 13px; border: 1px solid {c['text3']}; border-radius: 3px;
    background: {c['input_bg']}; }}
QListWidget#RepList::indicator:checked {{ background: {h}; border-color: {h}; }}
QListWidget#RepList:disabled {{ color: {c['text3']}; }}
QComboBox#RepCombo {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 6px;
    padding: 0 8px; min-height: 28px; }}
QComboBox#RepCombo:hover, QComboBox#RepCombo:focus {{ border-color: {h}; }}
QComboBox#RepCombo::drop-down {{ border: none; width: 18px; }}
QComboBox#RepCombo QAbstractItemView {{ background: {panel}; border: 1px solid {c['divider']};
    selection-background-color: {c['selected']}; selection-color: {c['text']}; outline: 0; }}
#RepPage {{ background: #ffffff; border: 1px solid {c['divider']}; }}
#RepPages {{ background: {c['bg']}; }}
"""


def _label(text, name="RepLabel"):
    lb = QLabel(text)
    lb.setObjectName(name)
    return lb


class ReportDialog(QDialog):
    def __init__(self, win, project=False):
        super().__init__(win if isinstance(win, QWidget) else None)
        self.win = win
        self.saved_path = None
        self.setObjectName("ReportDialog")
        self.setWindowTitle(f"{_t('title')} — temir kapıg")
        self.setStyleSheet(_sheet_css())
        meta = report.default_meta()
        saved = prefs.get("report_meta") or {}
        opts = dict(report.OPTS)
        opts.update({k: bool(v) for k, v in (saved.get("opts") or {}).items() if k in report.OPTS})
        lang = saved.get("lang") if saved.get("lang") in ("tr", "en") else ("tr" if is_tr() else "en")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)
        root.addWidget(_label(_t("title"), "RepHead"))
        cols = QHBoxLayout()
        cols.setSpacing(24)
        root.addLayout(cols, 1)

        # -- sol: başlık bloğu
        left = QVBoxLayout()
        left.setSpacing(6)
        left.addWidget(_label(_t("head"), "RepSection"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        self.edits = {}
        for row, (key, lab) in enumerate(FIELDS):
            e = QLineEdit(meta.get(key, ""))
            e.setObjectName("RepEdit")
            e.setMinimumWidth(240)
            self.edits[key] = e
            grid.addWidget(_label(_t(lab)), row, 0)
            grid.addWidget(e, row, 1)
        self.edits["date"].setText("")
        self.edits["date"].setPlaceholderText(f"{_t('date_ph')} ({report._today(lang)})")
        if not self.edits["project"].text() and getattr(win, "file", None):
            self.edits["project"].setText(projfile.title(win.file) or "")
        self.edits["title"].setPlaceholderText(_tr(report.T["report"]))
        row = len(FIELDS)
        grid.addWidget(_label(_t("logo")), row, 0)
        lrow = QHBoxLayout()
        lrow.setSpacing(6)
        self.logo_path = meta.get("logo", "") if os.path.isfile(meta.get("logo", "") or "") else ""
        self.logo_lab = _label("", "RepHint")
        self.logo_lab.setMinimumWidth(120)
        pick = QPushButton(_t("logo_pick"))
        pick.setObjectName("Flat")
        pick.setCursor(Qt.CursorShape.PointingHandCursor)
        pick.clicked.connect(self._pick_logo)
        clear = QPushButton(_t("logo_clear"))
        clear.setObjectName("Flat")
        clear.setCursor(Qt.CursorShape.PointingHandCursor)
        clear.clicked.connect(lambda: self._set_logo(""))
        lrow.addWidget(self.logo_lab, 1)
        lrow.addWidget(pick)
        lrow.addWidget(clear)
        grid.addLayout(lrow, row, 1)
        left.addLayout(grid)
        left.addWidget(_label(_t("scope"), "RepSection"))
        self.scope = QPlainTextEdit(str(getattr(win, "note", "") or ""))
        self.scope.setObjectName("RepEdit")
        self.scope.setPlaceholderText(_t("scope_ph"))
        self.scope.setMinimumHeight(110)
        left.addWidget(self.scope)
        left.addStretch(1)
        cols.addLayout(left, 1)
        self._set_logo(self.logo_path)

        # -- sağ: içerik
        right = QVBoxLayout()
        right.setSpacing(4)
        right.addWidget(_label(_t("which"), "RepSection"))
        self.rb_single = QRadioButton(_t("single"))
        self.rb_proj = QRadioButton(_t("proj"))
        grp = QButtonGroup(self)
        grp.addButton(self.rb_single)
        grp.addButton(self.rb_proj)
        right.addWidget(self.rb_single)
        right.addWidget(self.rb_proj)
        self.list = QListWidget()
        self.list.setObjectName("RepList")
        self.list.setMinimumHeight(130)
        cur = getattr(win, "cur", None)
        for cid in report.project_calcs(win):
            c = calc.BY_ID[cid]
            it = QListWidgetItem(f"{report._code(c)}   {_tr(c.name)}")
            it.setData(Qt.ItemDataRole.UserRole, cid)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked)
            if cur is not None and cid == cur.id:
                f = it.font()
                f.setBold(True)
                it.setFont(f)
            self.list.addItem(it)
        right.addWidget(self.list, 1)
        self.list_hint = _label(_t("calcs_hint"), "RepHint")
        right.addWidget(self.list_hint)
        (self.rb_proj if project and self.list.count() > 0 else self.rb_single).setChecked(True)
        self.rb_proj.setEnabled(self.list.count() > 0)
        self.rb_single.setEnabled(cur is not None)
        if cur is None:
            self.rb_proj.setChecked(True)
        self.rb_single.toggled.connect(self._sync)

        right.addWidget(_label(_t("content"), "RepSection"))
        self.checks = {}
        for k in OPT_KEYS:
            cb = QCheckBox(_t("o_" + k))
            cb.setChecked(bool(opts.get(k)))
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            self.checks[k] = cb
            right.addWidget(cb)
        self.checks["drawing"].toggled.connect(self._sync)
        lr = QHBoxLayout()
        lr.addWidget(_label(_t("lang")))
        self.lang = QComboBox()
        self.lang.setObjectName("RepCombo")
        self.lang.addItem("Türkçe", "tr")
        self.lang.addItem("English", "en")
        self.lang.setCurrentIndex(0 if lang == "tr" else 1)
        lr.addWidget(self.lang, 1)
        right.addSpacing(6)
        right.addLayout(lr)
        cols.addLayout(right, 1)

        # -- düğmeler
        line = QFrame()
        line.setObjectName("Divider")
        root.addWidget(line)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        pv = QPushButton(_t("preview"))
        pv.clicked.connect(self.preview)
        cs = QPushButton(_t("csv"))
        cs.setToolTip(_t("csv_tip"))
        cs.clicked.connect(self.save_csv)
        close = QPushButton(_t("cancel"))
        close.clicked.connect(self.reject)
        save = QPushButton(_t("save"))
        save.setObjectName("Primary")
        save.setDefault(True)
        save.clicked.connect(self.save_pdf)
        for b in (pv, cs, close, save):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        bar.addWidget(pv)
        bar.addWidget(cs)
        bar.addStretch(1)
        bar.addWidget(close)
        bar.addWidget(save)
        root.addLayout(bar)
        self._sync()
        self.resize(840, 660)

    # -- durum
    def _sync(self):
        proj = self.rb_proj.isChecked()
        self.list.setEnabled(proj)
        self.list_hint.setEnabled(proj)
        self.checks["view3d"].setEnabled(self.checks["drawing"].isChecked())

    def _set_logo(self, path):
        self.logo_path = path or ""
        if self.logo_path:
            pm = QPixmap(self.logo_path)
            name = os.path.basename(self.logo_path)
            self.logo_lab.setText(name if pm.isNull() else f"{name}  ({pm.width()}×{pm.height()})")
            self.logo_lab.setToolTip(self.logo_path)
        else:
            self.logo_lab.setText(_t("logo_none"))
            self.logo_lab.setToolTip("")

    def _pick_logo(self):
        start = os.path.dirname(self.logo_path) if self.logo_path else os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, _t("logo"), start, _t("img_filter"))
        if path:
            self._set_logo(path)

    def values(self):
        """(hesaplar, seçenekler, başlık bilgileri, dil, proje mi)"""
        meta = {k: e.text().strip() for k, e in self.edits.items()}
        meta["logo"] = self.logo_path
        meta["scope"] = self.scope.toPlainText().strip()
        opts = {k: cb.isChecked() for k, cb in self.checks.items()}
        lang = self.lang.currentData()
        proj = self.rb_proj.isChecked()
        if proj:
            cids = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())
                    if self.list.item(i).checkState() == Qt.CheckState.Checked]
        else:
            cur = getattr(self.win, "cur", None)
            cids = [cur.id] if cur is not None else []
        return cids, opts, meta, lang, proj

    def _remember(self):
        cids, opts, meta, lang, proj = self.values()
        keep = {k: v for k, v in meta.items() if k not in ("date", "scope")}
        keep["opts"] = opts
        keep["lang"] = lang
        prefs.set("report_meta", keep)
        note = meta["scope"]
        win = self.win
        if note != str(getattr(win, "note", "") or "") and hasattr(win, "note"):
            win.note = note                       # proje notu: kayıtta dosyaya girer
            if hasattr(win, "_mark_dirty"):
                win._mark_dirty()

    def _progress(self):
        """Uzun raporda (proje) ilerleme penceresi: report.Report'un adım çağrısı metni yazar, olay döngüsünü döndürür
        (arayüz donmaz) ve Vazgeç'e basılınca report.Cancelled yükseltir. 0,4 sn'den kısa işlerde görünmez."""
        dlg = QProgressDialog(_t("working"), _t("stop"), 0, 0, self)
        dlg.setWindowTitle("temir kapıg")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.setMinimumDuration(400)
        dlg.setAutoReset(False)
        dlg.setAutoClose(False)

        def step(text=None):
            if text:
                dlg.setLabelText(_tr(text) if isinstance(text, tuple) else str(text))
            dlg.setValue(0)
            QApplication.processEvents()
            if dlg.wasCanceled():
                raise report.Cancelled()
        dlg.step = step
        return dlg

    def _report(self, prog=None):
        cids, opts, meta, lang, proj = self.values()
        if not cids:
            QMessageBox.information(self, "temir kapıg", _t("none"))
            return None
        return report.Report(self.win, cids, opts, meta, lang, proj, progress=prog.step if prog else None)

    def _base_name(self, ext):
        cids, opts, meta, lang, proj = self.values()
        base = meta.get("doc_no") or projfile.title(getattr(self.win, "file", None))
        if not base:
            cur = getattr(self.win, "cur", None)
            base = _tr(cur.name) if cur is not None and not proj else "temirkapig"
        base = "".join(ch for ch in base if ch not in '\\/:*?"<>|').strip() or "rapor"
        d = self.win._dialog_dir() if hasattr(self.win, "_dialog_dir") else os.path.expanduser("~")
        return os.path.join(d, base + ext)

    # -- eylemler
    def preview(self):
        prog = self._progress()
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            rep = self._report(prog)
            if rep is None:
                return
            self._remember()
            dpr = self.devicePixelRatioF()
            imgs = rep.page_images(dpi=round(96 * dpr))
        except report.Cancelled:
            return
        finally:
            QGuiApplication.restoreOverrideCursor()
            prog.close()
            prog.deleteLater()
        PreviewDialog(self, imgs, dpr).exec()

    def save_pdf(self):
        if not self.values()[0]:
            QMessageBox.information(self, "temir kapıg", _t("none"))
            return
        path, _ = QFileDialog.getSaveFileName(self, _t("save"), self._base_name(".pdf"), "PDF (*.pdf)")
        if not path:
            return
        self._remember()
        prog = self._progress()
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            rep = self._report(prog)
            if rep is None:
                return
            rep.write_pdf(path)
        except report.Cancelled:
            try:
                if os.path.isfile(path):
                    os.remove(path)            # yarım kalan dosya
            except OSError:
                pass
            return
        except OSError as e:
            QMessageBox.warning(self, "temir kapıg", _t("err", e.strerror or str(e)))
            return
        finally:
            QGuiApplication.restoreOverrideCursor()
            prog.close()
            prog.deleteLater()
        self.saved_path = path
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        self.accept()

    def save_csv(self):
        cids, opts, meta, lang, proj = self.values()
        if not cids:
            QMessageBox.information(self, "temir kapıg", _t("none"))
            return
        path, _ = QFileDialog.getSaveFileName(self, "CSV", self._base_name(".csv"), "CSV (*.csv)")
        if not path:
            return
        self._remember()
        try:
            report.write_csv(path, self.win, cids, lang)
        except OSError as e:
            QMessageBox.warning(self, "temir kapıg", _t("err", e.strerror or str(e)))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))


class PreviewDialog(QDialog):
    """Sayfalar alt alta, beyaz kâğıt gibi."""

    def __init__(self, parent, images, dpr=1.0):
        super().__init__(parent)
        self.setObjectName("ReportPreview")
        self.setWindowTitle(f"{_t('pv_title')} — temir kapıg")
        self.setStyleSheet(_sheet_css())
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setObjectName("RepPages")
        inner = QWidget()
        inner.setObjectName("RepPages")
        col = QVBoxLayout(inner)
        col.setContentsMargins(24, 24, 24, 24)
        col.setSpacing(18)
        for img in images:
            pm = QPixmap.fromImage(img)
            pm.setDevicePixelRatio(dpr)
            lb = QLabel()
            lb.setObjectName("RepPage")
            lb.setPixmap(pm)
            col.addWidget(lb, 0, Qt.AlignmentFlag.AlignHCenter)
        sc.setWidget(inner)
        lay.addWidget(sc, 1)
        bar = QHBoxLayout()
        bar.setContentsMargins(16, 10, 16, 12)
        bar.addWidget(_label(_t("pv_pages", len(images)), "RepHint"))
        bar.addStretch(1)
        ok = QPushButton(_t("cancel"))
        ok.clicked.connect(self.accept)
        bar.addWidget(ok)
        lay.addLayout(bar)
        w = (images[0].width() / dpr if images else 800) + 70
        scr = QApplication.primaryScreen()
        hmax = scr.availableGeometry().height() * 0.88 if scr else 900
        self.resize(int(w), int(min(hmax, 1000)))
