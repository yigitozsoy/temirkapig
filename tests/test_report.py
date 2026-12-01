"""Rapor (PDF / CSV) alan testi: ana pencere GÖSTERİLMEDEN, onu taklit eden basit nesneyle.

Tek hesap raporu (beam, spur_pair, rankine), sabitlenmiş karşılaştırma, İngilizce rapor, proje raporu (kapak +
içindekiler + bölümler), önizleme sayfaları, CSV ve rapor penceresinin kurulması denetlenir."""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, standalone  # noqa: E402


class FakeWin:
    """MainWindow'un raporun kullandığı kısmı: cur, values, result, error, notes, pins, file, note (3B görünüm yok)."""

    def __init__(self, cid, pin=None, note=""):
        from temirkapig import calc
        self.cur = calc.BY_ID[cid]
        self.values = self.cur.defaults()
        self.result, self.error, self.notes = self.cur.run(self.values), None, []
        self.pins = {cid: pin} if pin else {}
        self.file = os.path.join(tempfile.gettempdir(), "Örnek proje.tmrkpg")
        self.note = note
        self.viewer = self.views = self.canvas = None

    def _dialog_dir(self):
        return tempfile.gettempdir()


def _pages(path):
    with open(path, "rb") as f:
        data = f.read()
    return len(re.findall(rb"/Type\s*/Page(?!s)", data))


def run(check):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)     # noqa: F841
    from temirkapig import calc, report
    from temirkapig.config import prefs

    out = tempfile.mkdtemp(prefix="temirkapig-report-")
    saved_inputs, saved_meta = prefs.get("inputs"), prefs.get("report_meta")
    meta = {"company": "Örnek Mühendislik", "client": "ÇAĞ Makine", "doc_no": "TK-001", "rev": "A",
            "prepared": "Ş. Işık", "checked": "Ğ. Öz", "approved": "Ü. Çağ"}
    try:
        # tek hesap: seçeneksiz eski API ve başlık bilgileriyle
        for cid in ("beam", "spur_pair", "rankine"):
            w = FakeWin(cid, note="Kapsam: ön boyutlandırma")
            p = report.write_pdf(os.path.join(out, f"{cid}.pdf"), w)
            n = _pages(p)
            print(f"{'ok  ' if 1 <= n <= 8 else 'HATA'} {cid}.pdf: {os.path.getsize(p)} bayt, {n} sayfa")
            assert os.path.getsize(p) > 5000 and 1 <= n <= 8, f"{cid}.pdf sayfa sayısı {n}"
            p = report.write_pdf(os.path.join(out, f"{cid}_meta.pdf"), w, None, None, meta, "tr")
            assert _pages(p) >= 1

        # sabitlenmiş karşılaştırma + İngilizce, tüm seçenekler kapalı
        c = calc.BY_ID["rankine"]
        pin = c.defaults()
        pin[c.inputs[0].key] *= 1.2
        w = FakeWin("rankine", pin)
        rep = report.Report(w, None, None, meta, "en")
        html = rep.html()
        assert "Pinned" in html and "Calculation Report" in html and "Girdiler" not in html, "İngilizce / karşılaştırma"
        off = {k: False for k in report.OPTS}
        p = report.write_pdf(os.path.join(out, "rankine_min.pdf"), w, None, off, meta, "en")
        n_min, n_full = _pages(p), _pages(os.path.join(out, "rankine_meta.pdf"))
        print(f"{'ok  ' if n_min <= n_full else 'HATA'} seçenekler kapalı: {n_min} sayfa ≤ {n_full}")
        assert n_min <= n_full

        # Ctx çizimi (vektör) her 2B çizimli hesapta hatasız: varsayılan girdilerle yer tutucu nesne kurulur
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QImage, QPainter
        from temirkapig import diagrams
        img = QImage(400, 250, QImage.Format.Format_ARGB32)
        bad = []
        for cid in diagrams.DIAGRAMS:
            cc = calc.BY_ID.get(cid)
            if cc is None:
                continue
            try:
                v = cc.defaults()
                r = cc.run(v)
                pt = QPainter(img)
                report.draw_diagram(pt, QRectF(0, 0, 400, 250), cc, v, r, True, 96)
                pt.end()
            except Exception as e:      # noqa: BLE001
                bad.append(f"{cid}: {type(e).__name__}: {e}")
        print(f"{'ok  ' if not bad else 'HATA'} baskı çizimi: {len(diagrams.DIAGRAMS)} hesap, {len(bad)} hata")
        assert not bad, bad[:5]

        # proje raporu: girdisi olan hesaplar
        prefs.set("inputs", {k: calc.BY_ID[k].defaults() for k in ("beam", "rankine", "spur_pair", "bolt_flange")})
        w = FakeWin("beam", note="Konveyör tahrik grubu")
        cids = report.project_calcs(w)
        assert cids == [c.id for c in calc.CALCS if c.id in set(cids)] and len(cids) == 4, cids
        rep = report.Report(w, cids, None, meta, "tr", True)
        p = rep.write_pdf(os.path.join(out, "proje.pdf"))
        n = _pages(p)
        starts = rep.chapter_pages
        print(f"{'ok  ' if 6 <= n <= 40 else 'HATA'} proje.pdf: {n} sayfa, bölüm başları {starts}")
        assert 6 <= n <= 40
        assert starts[0] == 2 and all(a < b for a, b in zip(starts, starts[1:])) and starts[-1] <= n, starts
        toc = rep.html(starts)
        assert "İçindekiler" in toc and "Özet" in toc

        # önizleme sayfaları
        imgs = report.Report(FakeWin("beam"), None, None, meta, "tr").page_images(dpi=60)
        assert imgs and all(not i.isNull() and i.width() > 400 for i in imgs), "önizleme"
        print(f"ok   önizleme: {len(imgs)} sayfa")

        # CSV: BOM, ';' ayraç, ondalık virgül
        p = report.write_csv(os.path.join(out, "sonuc.csv"), FakeWin("beam"), None, "tr")
        raw = open(p, "rb").read()
        txt = raw.decode("utf-8-sig")
        ok = raw.startswith(b"\xef\xbb\xbf") and ";" in txt and "9,75" in txt and "Girdiler" in txt
        print(f"{'ok  ' if ok else 'HATA'} CSV: {len(txt.splitlines())} satır")
        assert ok, "CSV biçimi"
        p = report.write_csv(os.path.join(out, "sonuc_en.csv"), FakeWin("beam"), ["beam", "rankine"], "en")
        txt = open(p, encoding="utf-8-sig").read()
        assert "9.75" in txt and "Rankine" in txt

        # eski API
        assert "<html>" in report.build_html(FakeWin("beam"))

        # rapor penceresi kurulur (gösterilmez)
        from temirkapig.report_ui import ReportDialog
        dlg = ReportDialog(FakeWin("rankine"), project=True)
        cids, opts, m, lang, proj = dlg.values()
        assert proj and "rankine" in cids and set(opts) == set(report.OPTS) and lang in ("tr", "en")
        dlg.deleteLater()
        print("ok   rapor penceresi")
    finally:
        prefs.set("inputs", saved_inputs or {})
        prefs.set("report_meta", saved_meta)
    check("rapor testi tamam", 1.0, 1.0)


if __name__ == "__main__":
    standalone(run)
