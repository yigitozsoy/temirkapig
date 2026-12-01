"""Doğrulama ve test (kalite güvencesi): doğrulama örneklerini çalıştıran motor, elle izlenen test prosedürlerinin
kaydı ve bunları gösteren modelsiz pencere.

Motor (Qt'siz): run_case(case) / run_all() → Result (her beklenen çıktı için beklenen, bulunan, bağıl hata, geçti mi),
summary(results) ders / hesap bazında sayar. Test turu: TestRun, %LOCALAPPDATA%\\temirkapig\\test_runs\\<tarih-saat>.json.
PDF: write_cases_pdf (doğrulama raporu), write_run_pdf (test kaydı); report.py gibi QTextDocument + QPdfWriter, A4.

Pencere: open_dialog(win, page="cases" | "procedures") — tek örnek; yeniden çağrılınca var olan pencere öne gelir.
win.load_inputs(hesap, girdiler) "Hesapta aç" için kullanılır."""
import datetime
import glob
import html
import math
import os
from dataclasses import dataclass, field

from . import __version__
from .calc.base import fmt
from .config import read_json, write_json
from .i18n import is_tr, tr

T = {
    "title": ("Doğrulama ve test", "Verification and testing"),
    "tab_cases": ("Doğrulama örnekleri", "Verification cases"),
    "tab_procs": ("Test prosedürleri", "Test procedures"),
    "run_all": ("Tümünü çalıştır", "Run all"),
    "only_failed": ("Yalnız başarısızlar", "Failures only"),
    "pdf_cases": ("Doğrulama raporu (PDF)…", "Verification report (PDF)…"),
    "open_calc": ("Hesapta aç", "Open in calculation"),
    "summary": ("{p} / {n} örnek geçti", "{p} / {n} cases passed"),
    "summary2": ("{p} / {n} değer tolerans içinde · {t}", "{p} / {n} values within tolerance · {t}"),
    "not_run": ("Henüz çalıştırılmadı", "Not run yet"),
    "pick": ("Ayrıntı için soldan bir örnek seçin.", "Select a case on the left for details."),
    "inputs": ("Girdiler", "Inputs"), "outputs": ("Sonuçlar", "Results"),
    "others_default": ("Diğer girdiler varsayılan.", "Other inputs at default."),
    "output": ("Çıktı", "Output"), "expected": ("Beklenen", "Expected"), "found": ("Bulunan", "Found"),
    "error": ("Hata", "Error"), "status": ("Durum", "Status"), "source": ("Kaynak", "Source"),
    "tolerance": ("Tolerans", "Tolerance"), "calc": ("Hesap", "Calculation"), "case": ("Örnek", "Case"),
    "module": ("Ders", "Course"), "passed": ("geçti", "passed"), "failed": ("başarısız", "failed"),
    "no_calc": ("Hesap bulunamadı: {c}", "Calculation not found: {c}"),
    "no_key": ("çıktı yok", "no such output"),
    "rep_title": ("Doğrulama raporu", "Verification report"),
    "rep_intro": ("Her örnek bağımsız bir kaynaktan (ders kitabı çözümlü örneği, standart tablosu ya da elle hesap) bilinen "
                  "sonuçla karşılaştırılır. Bağıl hata toleransı aşmazsa örnek geçer.",
                  "Each case is compared with a result known from an independent source (solved textbook example, "
                  "standard table or hand calculation). A case passes when the relative error is within tolerance."),
    "date": ("Tarih", "Date"), "version": ("Sürüm", "Version"),
    "by_module": ("Ders bazında", "By course"),
    # prosedürler
    "tester": ("Test eden", "Tester"), "started": ("Başlangıç", "Started"),
    "new_run": ("Yeni test turu", "New test run"),
    "pdf_run": ("Test kaydı (PDF)…", "Test record (PDF)…"),
    "progress": ("{d} / {n} adım · geçti {p} · kaldı {f} · atlandı {s}",
                 "{d} / {n} steps · passed {p} · failed {f} · skipped {s}"),
    "purpose": ("Amaç", "Purpose"), "pre": ("Ön koşul", "Precondition"),
    "action": ("Yapılacak işlem", "Action"), "expect": ("Beklenen sonuç", "Expected result"),
    "note": ("Not", "Note"), "note_hint": ("Adım notu (gözlem, hata ayrıntısı…)", "Step note (observation, failure details…)"),
    "st_pass": ("Geçti", "Pass"), "st_fail": ("Kaldı", "Fail"), "st_skip": ("Atlandı", "Skipped"), "st_none": ("—", "—"),
    "clear": ("Temizle", "Clear"),
    "keys_hint": ("G geçti · K kaldı · A atlandı · Sil temizle · ↑↓ gezin",
                  "G pass · K fail · A skip · Del clear · ↑↓ move"),
    "ask_new": ("Yeni test turu başlatılsın mı? Şimdiki tur kayıtlı kalır.",
                "Start a new test run? The current run stays saved."),
    "run_title": ("Test kaydı", "Test record"),
    "run_file": ("Kayıt dosyası", "Record file"),
    "total": ("Toplam adım", "Total steps"), "done": ("Yapılan", "Done"), "open_steps": ("Yapılmadı", "Not done"),
    "sign": ("Onay", "Approval"), "name": ("Ad soyad", "Name"), "signature": ("İmza", "Signature"),
    "approver": ("Onaylayan", "Approved by"),
    "write_err": ("Dosya yazılamadı: {err}", "Could not write file: {err}"),
}


def _t(k, **kw):
    s = tr(T[k])
    return s.format(**kw) if kw else s


# ================================================================== motor
@dataclass
class Item:
    """Bir beklenen çıktının denetimi."""
    key: str
    want: float
    got: object
    err: float          # bağıl hata (beklenen 0 ise mutlak); sayı değilse nan
    ok: bool


@dataclass
class Result:
    case: object
    calc: object = None
    items: list = field(default_factory=list)
    error: tuple = None   # (TR, EN): hesap çalışmadıysa

    @property
    def ok(self):
        return self.error is None and bool(self.items) and all(i.ok for i in self.items)

    @property
    def module(self):
        return self.calc.module if self.calc is not None else ""


def rel_err(got, want):
    if not isinstance(got, (int, float)) or isinstance(got, bool) or got != got:
        return float("nan")
    return abs(got - want) / abs(want) if want else abs(got)


def run_case(case):
    """Doğrulama örneğini çalıştırır: Result (beklenen, bulunan, hata, geçti)."""
    from . import calc
    from .calc.base import CalcError
    c = calc.BY_ID.get(case.calc)
    if c is None:
        return Result(case, None, [], (T["no_calc"][0].format(c=case.calc), T["no_calc"][1].format(c=case.calc)))
    try:
        r = c.run(case.inputs)
    except CalcError as e:
        return Result(case, c, [], e.pair)
    except Exception as e:                                    # noqa: BLE001
        msg = f"{type(e).__name__}: {e}"
        return Result(case, c, [], (msg, msg))
    items = []
    for key, want in case.expect.items():
        got = r.get(key)
        num = isinstance(got, (int, float)) and not isinstance(got, bool)
        ok = num and math.isclose(got, want, rel_tol=case.tol, abs_tol=1e-9)
        items.append(Item(key, want, got, rel_err(got, want), bool(ok)))
    return Result(case, c, items, None)


def run_all(cases=None):
    from . import calc
    return [run_case(k) for k in (calc.CASES if cases is None else cases)]


def summary(results):
    """{'total', 'passed', 'failed', 'values', 'values_ok', 'modules': {ders: [geçen, toplam]}, 'calcs': {...}}"""
    s = {"total": len(results), "passed": 0, "values": 0, "values_ok": 0, "modules": {}, "calcs": {}}
    for r in results:
        s["passed"] += r.ok
        s["values"] += len(r.items) if r.items else len(r.case.expect)
        s["values_ok"] += sum(i.ok for i in r.items)
        for d, k in ((s["modules"], r.module), (s["calcs"], r.case.calc)):
            d.setdefault(k, [0, 0])
            d[k][0] += r.ok
            d[k][1] += 1
    s["failed"] = s["total"] - s["passed"]
    return s


def ordered(results):
    """Ders (calc.MODULES sırası) > hesap (CALCS sırası) > örnek: [(ders, ad, [(hesap, [Result])])]."""
    from . import calc
    out = []
    for mid, mname in calc.MODULES:
        calcs = []
        for c in calc.in_module(mid):
            rs = [r for r in results if r.case.calc == c.id]
            if rs:
                calcs.append((c, rs))
        if calcs:
            out.append((mid, mname, calcs))
    lost = [r for r in results if r.calc is None]
    if lost:
        out.append(("?", ("Bilinmeyen hesap", "Unknown calculation"), [(None, lost)]))
    return out


def _out_def(c, key):
    return next((o for o in c.outputs if o.key == key), None) if c is not None else None


def _in_def(c, key):
    return next((i for i in c.inputs if i.key == key), None) if c is not None else None


def pct(err, trb=None):
    trb = is_tr() if trb is None else trb
    if err != err:
        return "—"
    if err * 100 < 0.001:
        return ("< %0,001" if trb else "< 0.001 %") if err else ("%0" if trb else "0 %")
    s = f"{err * 100:.2g}" if err * 100 < 10 else f"{err * 100:.0f}"
    if "e" in s:
        s = f"{err * 100:.1e}"
    s = s.replace(".", ",") if trb else s
    return f"%{s}" if trb else f"{s} %"


def value_text(x, trb=None, digits=6):
    trb = is_tr() if trb is None else trb
    if isinstance(x, (tuple, list)):
        return fmt(x, trb)
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return "—" if x is None else str(x)
    return fmt(x, trb, digits)


def input_rows(case, c, trb=None):
    """[(sembol, ad, değer, birim)] örnekte verilen girdiler (görünenler)."""
    trb = is_tr() if trb is None else trb
    if c is None:
        return [(k, k, value_text(v, trb), "") for k, v in case.inputs.items()]
    v = c.defaults()
    v.update(c.coerce(case.inputs))
    rows = []
    for i in c.inputs:
        if i.key in case.inputs and i.visible(v):
            val = (i.choice_label(v[i.key], trb) if i.choices else
                   i.full_text(v[i.key], trb) if i.kind != "num" else value_text(v[i.key], trb))
            rows.append((i.sym, i.name[0] if trb else i.name[1], val, "" if i.choices else i.unit))
    return rows


# ================================================================== test turu
STATUSES = ("pass", "fail", "skip")


class TestRun:
    """Elle test turu: test eden, tarih, sürüm, adım durumları ve notları. JSON olarak saklanır."""
    FORMAT = "temirkapig-test-run"

    def __init__(self, path=None, tester="", started=None, version=__version__, steps=None):
        now = datetime.datetime.now()
        self.started = started or now.isoformat(timespec="seconds")
        self.path = path or os.path.join(runs_dir(), now.strftime("%Y%m%d-%H%M%S") + ".json")
        self.tester = tester
        self.version = version
        self.steps = steps or {}           # "TP-03/2" -> {"status": "pass"|"fail"|"skip"|"", "note": str}

    def status(self, key):
        return (self.steps.get(key) or {}).get("status", "")

    def note(self, key):
        return (self.steps.get(key) or {}).get("note", "")

    def set(self, key, status=None, note=None):
        d = dict(self.steps.get(key) or {})
        if status is not None:
            d["status"] = status if status in STATUSES else ""
        if note is not None:
            d["note"] = note
        if d.get("status") or d.get("note"):
            self.steps[key] = d
        else:
            self.steps.pop(key, None)

    def counts(self, procs):
        from .procedures import step_key
        c = {"total": 0, "pass": 0, "fail": 0, "skip": 0}
        for p in procs:
            for n in range(1, len(p.steps) + 1):
                c["total"] += 1
                st = self.status(step_key(p, n))
                if st:
                    c[st] += 1
        c["done"] = c["pass"] + c["fail"] + c["skip"]
        return c

    def to_json(self):
        return {"format": self.FORMAT, "version": 1, "app_version": self.version, "started": self.started,
                "tester": self.tester, "steps": self.steps}

    def save(self):
        write_json(self.path, self.to_json())
        return self.path

    @classmethod
    def load(cls, path):
        d = read_json(path)
        if not d or d.get("format") != cls.FORMAT:
            return None
        steps = {k: v for k, v in (d.get("steps") or {}).items() if isinstance(v, dict)}
        return cls(path, str(d.get("tester") or ""), d.get("started"), str(d.get("app_version") or ""), steps)

    @classmethod
    def latest(cls):
        for path in sorted(glob.glob(os.path.join(runs_dir(), "*.json")), reverse=True):
            run = cls.load(path)
            if run is not None:
                return run
        return None

    def started_text(self, trb=None):
        try:
            dt = datetime.datetime.fromisoformat(self.started)
        except (TypeError, ValueError):
            return str(self.started)
        return dt.strftime("%d.%m.%Y %H:%M" if (is_tr() if trb is None else trb) else "%Y-%m-%d %H:%M")


def runs_dir():
    """Test turu klasörü (TEMIRKAPIG_DATA_DIR testlerde geçici klasöre yönlendirir)."""
    from . import config
    return os.path.join(config.DATA_DIR, "test_runs")


# ================================================================== PDF
CSS = """
body { font-family: 'Segoe UI'; font-size: 8.5pt; color: #1a1a1a; }
h1 { font-size: 16pt; font-weight: 600; margin: 0; }
h2 { font-size: 11pt; font-weight: 600; margin-top: 14px; margin-bottom: 4px; }
h3 { font-size: 9.5pt; font-weight: 600; margin-top: 10px; margin-bottom: 2px; }
.meta { color: #707070; }
.small { color: #808080; font-size: 7.5pt; }
table.t { border-collapse: collapse; width: 100%; }
table.t td, table.t th { padding: 2px 5px; border-bottom: 1px solid #e0e0e0; vertical-align: top; }
table.t th { text-align: left; color: #606060; font-weight: 600; border-bottom: 1px solid #b0b0b0; }
td.g { font-weight: 600; color: #404040; padding-top: 6px; border-bottom: 1px solid #c8c8c8; }
td.n { text-align: right; white-space: nowrap; }
td.sig { height: 34px; border-bottom: 1px solid #808080; }
"""
OKC, BADC, SKIPC = "#2f8f52", "#cc3b37", "#808080"


def _e(s):
    return html.escape(str(s))


def _sym(s):
    if not s:
        return ""
    if "_" not in s:
        return _e(s)
    a, b = s.split("_", 1)
    return f"{_e(a)}<sub>{_e(b)}</sub>"


def _print(doc_html, path, title):
    from PyQt6.QtCore import QMarginsF
    from PyQt6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument
    doc = QTextDocument()
    doc.setHtml(doc_html)
    w = QPdfWriter(path)
    w.setTitle(title)
    w.setCreator(f"temir kapıg {__version__}")
    w.setResolution(300)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                QMarginsF(14, 14, 14, 14), QPageLayout.Unit.Millimeter))
    doc.print(w)
    return path


def cases_html(results):
    trb = is_tr()
    s = summary(results)
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M" if trb else "%Y-%m-%d %H:%M")
    col = OKC if s["failed"] == 0 else BADC
    o = [f"<html><head><style>{CSS}</style></head><body>",
         f"<table width='100%'><tr><td><h1>{_t('rep_title')}</h1></td><td align='right' class='meta'>"
         f"temir kapıg {__version__}</td></tr></table>",
         f"<p class='meta'>{_t('date')}: {now} · {_t('version')}: {__version__}</p>",
         f"<p>{_t('rep_intro')}</p>",
         f"<h2 style='color:{col}'>{_t('summary', p=s['passed'], n=s['total'])}</h2>",
         f"<p class='meta'>{_t('summary2', p=s['values_ok'], n=s['values'], t=now)}</p>",
         f"<h2>{_t('by_module')}</h2><table class='t'><tr><th>{_t('module')}</th><th>{_t('passed')}</th></tr>"]
    groups = ordered(results)
    for mid, mname, _calcs in groups:
        p, n = s["modules"].get(mid, [0, 0]) if mid != "?" else (0, 0)
        c = OKC if p == n else BADC
        o.append(f"<tr><td>{_e(tr(mname))}</td><td class='n' style='color:{c}'>{p} / {n}</td></tr>")
    o.append("</table>")
    for mid, mname, calcs in groups:
        o.append(f"<h2>{_e(tr(mname))}</h2>")
        for c, rs in calcs:
            o.append(f"<h3>{_e(tr(c.name)) if c else '?'}</h3><table class='t'>"
                     f"<tr><th>{_t('case')}</th><th>{_t('output')}</th><th>{_t('expected')}</th><th>{_t('found')}</th>"
                     f"<th>{_t('error')}</th><th>{_t('tolerance')}</th><th></th></tr>")
            for r in rs:
                k = r.case
                head = f"<b>{_e(tr(k.title))}</b><br><span class='small'>{_e(k.source)}</span>"
                if r.error:
                    o.append(f"<tr><td>{head}</td><td colspan='5' style='color:{BADC}'>{_e(tr(r.error))}</td>"
                             f"<td style='color:{BADC}'>✗</td></tr>")
                    continue
                for j, it in enumerate(r.items):
                    od = _out_def(c, it.key)
                    name = (_sym(od.sym) or _e(tr(od.name))) if od else _e(it.key)
                    unit = f" {_e(od.unit)}" if od and od.unit else ""
                    first = head if j == 0 else ""
                    mark = f"<span style='color:{OKC if it.ok else BADC}'>{'✓' if it.ok else '✗'}</span>"
                    o.append(f"<tr><td>{first}</td><td>{name}</td><td class='n'>{_e(value_text(it.want))}{unit}</td>"
                             f"<td class='n'>{_e(value_text(it.got))}{unit}</td><td class='n'>{_e(pct(it.err))}</td>"
                             f"<td class='n'>{_e(pct(k.tol))}</td><td>{mark}</td></tr>")
            o.append("</table>")
    o.append("</body></html>")
    return "".join(o)


def write_cases_pdf(path, results=None):
    results = run_all() if results is None else results
    return _print(cases_html(results), path, f"{_t('rep_title')} — temir kapıg")


def run_html(run, procs):
    from .procedures import step_key
    trb = is_tr()
    c = run.counts(procs)
    mark = {"pass": (f"✓ {_t('st_pass')}", OKC), "fail": (f"✗ {_t('st_fail')}", BADC),
            "skip": (f"– {_t('st_skip')}", SKIPC), "": ("", SKIPC)}
    o = [f"<html><head><style>{CSS}</style></head><body>",
         f"<table width='100%'><tr><td><h1>{_t('run_title')}</h1></td><td align='right' class='meta'>"
         f"temir kapıg {_e(run.version or __version__)}</td></tr></table>",
         "<table class='t'>",
         f"<tr><td width='30%'>{_t('tester')}</td><td><b>{_e(run.tester) or '&nbsp;'}</b></td></tr>",
         f"<tr><td>{_t('started')}</td><td>{_e(run.started_text())}</td></tr>",
         f"<tr><td>{_t('version')}</td><td>{_e(run.version or __version__)}</td></tr>",
         f"<tr><td>{_t('run_file')}</td><td class='small'>{_e(run.path)}</td></tr></table>",
         f"<h2>{_t('progress', d=c['done'], n=c['total'], p=c['pass'], f=c['fail'], s=c['skip'])}</h2>",
         f"<table class='t'><tr><th>{'Kimlik' if trb else 'ID'}</th><th></th><th>{_t('passed')}</th>"
         f"<th>{_t('st_fail')}</th><th>{_t('st_skip')}</th><th>{_t('open_steps')}</th></tr>"]
    for p in procs:
        cc = run.counts([p])
        o.append(f"<tr><td>{_e(p.id)}</td><td>{_e(tr(p.title))}</td><td class='n'>{cc['pass']}</td>"
                 f"<td class='n'><span style='color:{BADC if cc['fail'] else '#1a1a1a'}'>{cc['fail']}</span></td>"
                 f"<td class='n'>{cc['skip']}</td><td class='n'>{cc['total'] - cc['done']}</td></tr>")
    o.append("</table>")
    for p in procs:
        o.append(f"<h2>{_e(p.id)} · {_e(tr(p.title))}</h2>"
                 f"<p class='small'><b>{_t('purpose')}:</b> {_e(tr(p.purpose))}<br><b>{_t('pre')}:</b> {_e(tr(p.pre))}</p>"
                 f"<table class='t' width='100%'><tr><th width='4%'>#</th><th width='32%'>{_t('action')}</th>"
                 f"<th width='32%'>{_t('expect')}</th><th width='11%'>{_t('status')}</th><th width='21%'>{_t('note')}</th></tr>")
        for n, s in enumerate(p.steps, 1):
            key = step_key(p, n)
            txt, col = mark[run.status(key)]
            o.append(f"<tr><td>{n}</td><td>{_e(tr(s.action))}</td><td>{_e(tr(s.expect))}</td>"
                     f"<td style='color:{col}'>{_e(txt) or '&nbsp;'}</td><td>{_e(run.note(key)) or '&nbsp;'}</td></tr>")
        o.append("</table>")
    o.append(f"<h2>{_t('sign')}</h2><table class='t'><tr><th width='22%'></th><th>{_t('name')}</th>"
             f"<th>{_t('signature')}</th><th>{_t('date')}</th></tr>"
             f"<tr><td>{_t('tester')}</td><td class='sig'>{_e(run.tester)}</td><td class='sig'></td><td class='sig'></td></tr>"
             f"<tr><td>{_t('approver')}</td><td class='sig'></td><td class='sig'></td><td class='sig'></td></tr></table>")
    o.append("</body></html>")
    return "".join(o)


def write_run_pdf(path, run, procs=None):
    from .procedures import all_procedures
    procs = all_procedures() if procs is None else procs
    return _print(run_html(run, procs), path, f"{_t('run_title')} — temir kapıg")


# ================================================================== pencere
_DLG = None


def open_dialog(win, page="cases"):
    """Doğrulama penceresini açar (modelsiz, tek örnek); açıksa öne getirir. page: "cases" | "procedures"."""
    global _DLG
    try:
        alive = _DLG is not None and _DLG.isVisible() is not None
    except RuntimeError:                       # C++ nesnesi silinmiş
        alive = False
    if not alive:
        _DLG = dialog_class()(win)
    _DLG.set_page(page)
    _DLG.show()
    _DLG.raise_()
    _DLG.activateWindow()
    return _DLG


def _qt():
    from PyQt6 import QtCore, QtGui, QtWidgets
    return QtCore, QtGui, QtWidgets


def _make_dialog_class():
    QtCore, QtGui, QtWidgets = _qt()
    Qt = QtCore.Qt
    from . import theme
    from .procedures import all_procedures, step_key

    def label(text, name=None, wrap=False):
        lb = QtWidgets.QLabel(text)
        if name:
            lb.setObjectName(name)
        lb.setWordWrap(wrap)
        return lb

    class VerifyDialog(QtWidgets.QDialog):
        """İki sekme: doğrulama örnekleri (ağaç + ayrıntı) ve test prosedürleri (adım listesi + durum + not)."""

        def __init__(self, win=None):
            super().__init__(win if isinstance(win, QtWidgets.QWidget) else None)
            self.win = win
            self.setObjectName("VerifyDlg")
            self.setWindowTitle(f"{_t('title')} — temir kapıg")
            self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
            self.setModal(False)
            self.resize(1120, 720)
            self.results = []
            self.case_items = []               # [(ağaç öğesi, Result)]
            self.procs = all_procedures()
            self.run = TestRun.latest() or TestRun()
            self._css = ""
            self._busy = True                  # kurulum bitene dek stil olaylarını yok say
            lay = QtWidgets.QVBoxLayout(self)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)
            top = QtWidgets.QWidget()
            top.setObjectName("Toolbar")
            tl = QtWidgets.QHBoxLayout(top)
            tl.setContentsMargins(12, 0, 12, 0)
            self.tabs = QtWidgets.QTabBar()
            self.tabs.setObjectName("Tabs")
            self.tabs.setDrawBase(False)
            self.tabs.addTab(_t("tab_cases"))
            self.tabs.addTab(_t("tab_procs"))
            tl.addWidget(self.tabs)
            tl.addStretch(1)
            lay.addWidget(top)
            div = QtWidgets.QFrame()
            div.setObjectName("Divider")
            lay.addWidget(div)
            self.stack = QtWidgets.QStackedWidget()
            self.stack.addWidget(self._cases_page())
            self.stack.addWidget(self._procs_page())
            lay.addWidget(self.stack, 1)
            self.tabs.currentChanged.connect(self.stack.setCurrentIndex)
            self._restyle()
            self._fill_procs()
            QtCore.QTimer.singleShot(0, self.run_all)
            self._busy = False

        # ---------------------------------------------------------- ortak
        def set_page(self, page):
            self.tabs.setCurrentIndex(1 if page in ("procedures", "procs", 1) else 0)

        def _restyle(self):
            c = theme.pal()
            css = (f"#VerifyDlg {{ background: {c['bg']}; }}"
                   f"QTextBrowser#Detail {{ background: transparent; border: none; }}"
                   f"QTableWidget#Steps {{ background: transparent; border: none; gridline-color: {c['divider']};"
                   f" selection-background-color: {c['selected']}; selection-color: {c['text']}; outline: 0; }}"
                   f"QTableWidget#Steps::item {{ padding: 4px 6px; }}"
                   f"QHeaderView::section {{ background: transparent; color: {c['text3']}; border: none;"
                   f" border-bottom: 1px solid {c['divider']}; padding: 4px 6px; font-size: 8.5pt; }}"
                   f"QProgressBar#Progress {{ background: {c['surface']}; border: none; border-radius: 3px;"
                   f" max-height: 6px; min-height: 6px; }}"
                   f"QProgressBar#Progress::chunk {{ background: {theme.hl()}; border-radius: 3px; }}"
                   f"QLineEdit {{ background: {c['input_bg']}; border: 1px solid {c['input_border']}; border-radius: 6px;"
                   f" padding: 0 8px; min-height: 28px; }}"
                   f"QLineEdit:focus {{ border-color: {theme.hl()}; }}"
                   f"QSplitter::handle {{ background: {c['divider']}; }}")
            if css != self._css:
                self._css = css
                self.setStyleSheet(css)

        def changeEvent(self, e):
            super().changeEvent(e)
            if e.type() == QtCore.QEvent.Type.StyleChange and not getattr(self, "_busy", True):
                self._busy = True
                try:
                    self._restyle()
                    self._paint_tree()
                    self._show_case()
                    self._paint_steps()
                finally:
                    self._busy = False

        def _status_col(self, key):
            st = theme.status()
            return QtGui.QColor({"ok": st["ok"], "bad": st["bad"], "skip": theme.pal()["text3"]}[key])

        def _badge(self, tree, item, text, color):
            """Ağacın 2. sütununda renkli durum yazısı (stil sayfası öğe rengini ezdiği için etiket)."""
            lb = tree.itemWidget(item, 1)
            if lb is None:
                lb = QtWidgets.QLabel()
                lb.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                tree.setItemWidget(item, 1, lb)
            lb.setText(text)
            lb.setStyleSheet(f"color: {color.name()}; background: transparent; padding-right: 6px;")

        def _save_path(self, base):
            d = self.win._dialog_dir() if self.win is not None and hasattr(self.win, "_dialog_dir") else \
                os.path.join(os.path.expanduser("~"), "Documents")
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "PDF", os.path.join(d, base + ".pdf"), "PDF (*.pdf)")
            return path

        def _write(self, fn, path):
            try:
                fn(path)
            except OSError as e:
                QtWidgets.QMessageBox.warning(self, "temir kapıg", _t("write_err", err=e.strerror or str(e)))
                return None
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(path))
            return path

        # ---------------------------------------------------------- doğrulama örnekleri
        def _cases_page(self):
            page = QtWidgets.QWidget()
            page.setObjectName("Pane")
            v = QtWidgets.QVBoxLayout(page)
            v.setContentsMargins(16, 12, 16, 12)
            v.setSpacing(10)
            bar = QtWidgets.QHBoxLayout()
            self.btn_run = QtWidgets.QPushButton(_t("run_all"))
            self.btn_run.setObjectName("Primary")
            self.btn_run.clicked.connect(self.run_all)
            bar.addWidget(self.btn_run)
            self.chk_failed = QtWidgets.QCheckBox(_t("only_failed"))
            self.chk_failed.toggled.connect(self._filter)
            bar.addSpacing(8)
            bar.addWidget(self.chk_failed)
            bar.addStretch(1)
            self.btn_pdf_cases = QtWidgets.QPushButton(_t("pdf_cases"))
            self.btn_pdf_cases.clicked.connect(self.export_cases)
            bar.addWidget(self.btn_pdf_cases)
            v.addLayout(bar)
            sumrow = QtWidgets.QHBoxLayout()
            self.lb_sum = label(_t("not_run"), "InsTitle")
            self.lb_sum2 = label("", "Small")
            sumrow.addWidget(self.lb_sum)
            sumrow.addSpacing(12)
            sumrow.addWidget(self.lb_sum2, 1)
            v.addLayout(sumrow)
            split = QtWidgets.QSplitter(Qt.Orientation.Horizontal)
            split.setHandleWidth(1)
            self.tree = QtWidgets.QTreeWidget()
            self.tree.setObjectName("Tree")
            self.tree.setColumnCount(2)
            self.tree.setHeaderHidden(True)
            self.tree.header().setStretchLastSection(False)
            self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
            self.tree.header().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
            self.tree.currentItemChanged.connect(lambda *_: self._show_case())
            self.tree.itemDoubleClicked.connect(lambda it, _c: self.open_in_calc() if self._result_of(it) else None)
            split.addWidget(self.tree)
            right = QtWidgets.QWidget()
            rl = QtWidgets.QVBoxLayout(right)
            rl.setContentsMargins(14, 0, 0, 0)
            self.detail = QtWidgets.QTextBrowser()
            self.detail.setObjectName("Detail")
            self.detail.setOpenLinks(False)
            rl.addWidget(self.detail, 1)
            row = QtWidgets.QHBoxLayout()
            row.addStretch(1)
            self.btn_open = QtWidgets.QPushButton(_t("open_calc"))
            self.btn_open.clicked.connect(self.open_in_calc)
            self.btn_open.setEnabled(False)
            row.addWidget(self.btn_open)
            rl.addLayout(row)
            split.addWidget(right)
            split.setSizes([400, 700])
            v.addWidget(split, 1)
            return page

        def run_all(self):
            from . import calc
            QtWidgets.QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                self.results = run_all(calc.CASES)
            finally:
                QtWidgets.QApplication.restoreOverrideCursor()
            self._ran = datetime.datetime.now().strftime("%H:%M:%S")
            self._fill_tree()
            return self.results

        def _fill_tree(self):
            cur = self.tree.currentItem()
            keep = self._result_of(cur).case if self._result_of(cur) else None
            self.tree.clear()
            self.case_items = []
            self.group_items = []
            s = summary(self.results)
            sel = None
            for mid, mname, calcs in ordered(self.results):
                mi = QtWidgets.QTreeWidgetItem([tr(mname), ""])
                self.tree.addTopLevelItem(mi)
                self.group_items.append((mi, [r for _c, rs in calcs for r in rs]))
                for c, rs in calcs:
                    ci = QtWidgets.QTreeWidgetItem([tr(c.name) if c else "?", ""])
                    mi.addChild(ci)
                    self.group_items.append((ci, rs))
                    for r in rs:
                        ri = QtWidgets.QTreeWidgetItem([tr(r.case.title), ""])
                        ri.setToolTip(0, r.case.source)
                        ci.addChild(ri)
                        ri.setData(0, Qt.ItemDataRole.UserRole, len(self.case_items))
                        self.case_items.append((ri, r))
                        if keep is not None and r.case is keep:
                            sel = ri
                    ci.setExpanded(any(not r.ok for r in rs))
                mi.setExpanded(True)
            col = "ok" if s["failed"] == 0 else "bad"
            self.lb_sum.setText(_t("summary", p=s["passed"], n=s["total"]))
            self.lb_sum.setStyleSheet(f"color: {self._status_col(col).name()};")
            self.lb_sum2.setText(_t("summary2", p=s["values_ok"], n=s["values"], t=getattr(self, "_ran", "")))
            self._paint_tree()
            self._filter()
            if sel is not None:
                self.tree.setCurrentItem(sel)
            else:
                self._show_case()

        def _paint_tree(self):
            if not hasattr(self, "group_items"):
                return
            for it, r in self.case_items:
                self._badge(self.tree, it, "✓" if r.ok else "✗", self._status_col("ok" if r.ok else "bad"))
            for it, rs in self.group_items:
                p = sum(r.ok for r in rs)
                self._badge(self.tree, it, f"{p}/{len(rs)}", self._status_col("ok" if p == len(rs) else "bad"))

        def _filter(self):
            only = self.chk_failed.isChecked()
            for it, r in self.case_items:
                it.setHidden(only and r.ok)
            for it, rs in getattr(self, "group_items", []):
                it.setHidden(only and all(r.ok for r in rs))

        def _result_of(self, it):
            d = it.data(0, Qt.ItemDataRole.UserRole) if it is not None else None
            return self.case_items[d][1] if isinstance(d, int) and 0 <= d < len(self.case_items) else None

        def current_result(self):
            return self._result_of(self.tree.currentItem())

        def _show_case(self):
            if not hasattr(self, "detail"):
                return
            r = self.current_result()
            self.btn_open.setEnabled(r is not None and r.calc is not None and self.win is not None)
            if r is None:
                self.detail.setHtml(f"<p style='color:{theme.pal()['text2']}'>{_e(_t('pick'))}</p>")
                return
            self.detail.setHtml(self.case_html(r))

        def case_html(self, r):
            c, k = r.calc, r.case
            p = theme.pal()
            ok, bad = self._status_col("ok").name(), self._status_col("bad").name()
            dv = p["divider"]
            o = [f"<style>td {{ padding: 3px 8px; border-bottom: 1px solid {dv}; }} th {{ padding: 3px 8px; text-align:left;"
                 f" color: {p['text3']}; font-weight: normal; border-bottom: 1px solid {dv}; }} .m {{ color: {p['text2']}; }}"
                 f" .n {{ text-align: right; }}</style>",
                 f"<p style='font-size:13pt; font-weight:600; margin:0'>{_e(tr(k.title))}</p>",
                 f"<p class='m'>{_e(tr(c.name)) if c else _e(k.calc)} · <span style='font-family:Consolas'>{_e(k.calc)}</span></p>",
                 f"<p><span class='m'>{_t('source')}:</span> {_e(k.source)}<br>"
                 f"<span class='m'>{_t('tolerance')}:</span> ± {_e(pct(k.tol))}</p>",
                 f"<p style='font-weight:600; margin-bottom:2px'>{_t('inputs')}</p>"
                 f"<table cellspacing='0' width='100%'>"]
            for sym, name, val, unit in input_rows(k, c):
                o.append(f"<tr><td width='70'>{_sym(sym)}</td><td class='m'>{_e(name)}</td>"
                         f"<td class='n'><b>{_e(val)}</b></td><td class='m' width='70'>{_e(unit)}</td></tr>")
            o.append(f"</table><p class='m' style='font-size:8.5pt'>{_t('others_default')}</p>")
            o.append(f"<p style='font-weight:600; margin-bottom:2px'>{_t('outputs')}</p>")
            if r.error:
                o.append(f"<p style='color:{bad}'>✗ {_e(tr(r.error))}</p>")
                return "".join(o)
            o.append(f"<table cellspacing='0' width='100%'><tr><th>{_t('output')}</th><th class='n'>{_t('expected')}</th>"
                     f"<th class='n'>{_t('found')}</th><th class='n'>{_t('error')}</th><th></th></tr>")
            for it in r.items:
                od = _out_def(c, it.key)
                nm = (f"{_sym(od.sym)} <span class='m'>{_e(tr(od.name))}</span>" if od and od.sym else
                      _e(tr(od.name)) if od else _e(it.key) if it.got is not None else
                      f"{_e(it.key)} <span style='color:{bad}'>({_t('no_key')})</span>")
                unit = f" <span class='m'>{_e(od.unit)}</span>" if od and od.unit else ""
                col = ok if it.ok else bad
                o.append(f"<tr><td>{nm}</td><td class='n'>{_e(value_text(it.want))}{unit}</td>"
                         f"<td class='n'><b>{_e(value_text(it.got))}</b>{unit}</td><td class='n'>{_e(pct(it.err))}</td>"
                         f"<td style='color:{col}'>{'✓' if it.ok else '✗'}</td></tr>")
            o.append("</table>")
            return "".join(o)

        def open_in_calc(self):
            r = self.current_result()
            if r is None or r.calc is None or self.win is None:
                return
            self.win.load_inputs(r.case.calc, dict(r.case.inputs))
            self.win.raise_()
            self.win.activateWindow()

        def export_cases(self, path=None):
            path = path or self._save_path(_t("rep_title"))
            if not path:
                return None
            if not self.results:
                self.run_all()
            return self._write(lambda p: write_cases_pdf(p, self.results), path)

        # ---------------------------------------------------------- test prosedürleri
        def _procs_page(self):
            page = QtWidgets.QWidget()
            page.setObjectName("Pane")
            v = QtWidgets.QVBoxLayout(page)
            v.setContentsMargins(16, 12, 16, 12)
            v.setSpacing(10)
            bar = QtWidgets.QHBoxLayout()
            bar.addWidget(label(_t("tester"), "Muted"))
            self.ed_tester = QtWidgets.QLineEdit()
            self.ed_tester.setMaximumWidth(240)
            self.ed_tester.textEdited.connect(self._tester_changed)
            bar.addWidget(self.ed_tester)
            bar.addSpacing(12)
            self.lb_run = label("", "Small")
            bar.addWidget(self.lb_run, 1)
            self.btn_new = QtWidgets.QPushButton(_t("new_run"))
            self.btn_new.clicked.connect(lambda: self.new_run(confirm=True))
            bar.addWidget(self.btn_new)
            self.btn_pdf_run = QtWidgets.QPushButton(_t("pdf_run"))
            self.btn_pdf_run.clicked.connect(self.export_run)
            bar.addWidget(self.btn_pdf_run)
            v.addLayout(bar)
            prow = QtWidgets.QHBoxLayout()
            self.progress = QtWidgets.QProgressBar()
            self.progress.setObjectName("Progress")
            self.progress.setTextVisible(False)
            prow.addWidget(self.progress, 1)
            prow.addSpacing(10)
            self.lb_prog = label("", "Small")
            prow.addWidget(self.lb_prog)
            v.addLayout(prow)
            split = QtWidgets.QSplitter(Qt.Orientation.Horizontal)
            split.setHandleWidth(1)
            self.ptree = QtWidgets.QTreeWidget()
            self.ptree.setObjectName("Tree")
            self.ptree.setColumnCount(2)
            self.ptree.setHeaderHidden(True)
            self.ptree.setRootIsDecorated(False)
            self.ptree.header().setStretchLastSection(False)
            self.ptree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
            self.ptree.header().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
            self.ptree.currentItemChanged.connect(lambda *_: self._show_proc())
            split.addWidget(self.ptree)
            right = QtWidgets.QWidget()
            rl = QtWidgets.QVBoxLayout(right)
            rl.setContentsMargins(14, 0, 0, 0)
            rl.setSpacing(6)
            self.lb_ptitle = label("", "InsTitle", True)
            self.lb_pinfo = label("", "Small", True)
            self.lb_pinfo.setTextFormat(Qt.TextFormat.RichText)
            rl.addWidget(self.lb_ptitle)
            rl.addWidget(self.lb_pinfo)
            self.steps = QtWidgets.QTableWidget(0, 4)
            self.steps.setObjectName("Steps")
            self.steps.setHorizontalHeaderLabels(["#", _t("action"), _t("expect"), _t("status")])
            self.steps.verticalHeader().setVisible(False)
            self.steps.setWordWrap(True)
            self.steps.setShowGrid(False)
            self.steps.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.steps.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.steps.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
            self.steps.setVerticalScrollMode(QtWidgets.QAbstractItemView.ScrollMode.ScrollPerPixel)
            h = self.steps.horizontalHeader()
            h.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
            h.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Stretch)
            h.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Stretch)
            h.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.Fixed)
            h.resizeSection(3, 96)
            h.sectionResized.connect(lambda *_: QtCore.QTimer.singleShot(0, self.steps.resizeRowsToContents))
            self.steps.currentCellChanged.connect(lambda *_: self._show_step())
            self.steps.cellClicked.connect(self._cell_clicked)
            self.steps.installEventFilter(self)
            rl.addWidget(self.steps, 1)
            srow = QtWidgets.QHBoxLayout()
            self.st_btns = {}
            for st, key, glyph in (("pass", "st_pass", "✓"), ("fail", "st_fail", "✗"), ("skip", "st_skip", "–"), ("", "clear", "")):
                b = QtWidgets.QPushButton(f"{glyph} {_t(key)}".strip())
                b.clicked.connect(lambda _=False, s=st: self.mark(s))
                srow.addWidget(b)
                self.st_btns[st] = b
            srow.addSpacing(10)
            srow.addWidget(label(_t("keys_hint"), "Faint"), 1)
            rl.addLayout(srow)
            self.ed_note = QtWidgets.QLineEdit()
            self.ed_note.setPlaceholderText(_t("note_hint"))
            self.ed_note.textEdited.connect(self._note_changed)
            rl.addWidget(self.ed_note)
            split.addWidget(right)
            split.setSizes([330, 770])
            v.addWidget(split, 1)
            return page

        def _fill_procs(self):
            self.ptree.clear()
            self.proc_items = []
            for p in self.procs:
                it = QtWidgets.QTreeWidgetItem([f"{p.id}  {tr(p.title)}", ""])
                it.setToolTip(0, tr(p.purpose))
                self.ptree.addTopLevelItem(it)
                self.proc_items.append((it, p))
            self.ed_tester.setText(self.run.tester)
            self._update_progress()
            if self.proc_items:
                self.ptree.setCurrentItem(self.proc_items[0][0])

        def current_proc(self):
            cur = self.ptree.currentItem()
            return next((p for it, p in self.proc_items if it is cur), None)

        def _show_proc(self):
            p = self.current_proc()
            self.steps.setRowCount(0)
            if p is None:
                self.lb_ptitle.setText("")
                self.lb_pinfo.setText("")
                return
            self.lb_ptitle.setText(f"{p.id} · {tr(p.title)}")
            self.lb_pinfo.setText(f"<b>{_t('purpose')}:</b> {_e(tr(p.purpose))}<br><b>{_t('pre')}:</b> {_e(tr(p.pre))}")
            self.steps.setRowCount(len(p.steps))
            for n, s in enumerate(p.steps):
                for col, text in enumerate((str(n + 1), tr(s.action), tr(s.expect), "")):
                    item = QtWidgets.QTableWidgetItem(text)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                    self.steps.setItem(n, col, item)
            self._paint_steps()
            self.steps.resizeRowsToContents()
            first = next((n for n in range(len(p.steps)) if not self.run.status(step_key(p, n + 1))), 0)
            self.steps.setCurrentCell(first, 1)
            self._show_step()

        def _paint_steps(self):
            p = self.current_proc() if hasattr(self, "ptree") else None
            if p is None:
                return
            names = {"pass": ("✓ " + _t("st_pass"), "ok"), "fail": ("✗ " + _t("st_fail"), "bad"),
                     "skip": ("– " + _t("st_skip"), "skip")}
            for n in range(self.steps.rowCount()):
                it = self.steps.item(n, 3)
                if it is None:
                    continue
                st = self.run.status(step_key(p, n + 1))
                text, col = names.get(st, ("", "skip"))
                it.setText(text)
                it.setForeground(self._status_col(col))
                note = self.run.note(step_key(p, n + 1))
                it.setToolTip(note)
            self._update_progress()

        def _update_progress(self):
            c = self.run.counts(self.procs)
            self.progress.setMaximum(max(1, c["total"]))
            self.progress.setValue(c["done"])
            self.lb_prog.setText(_t("progress", d=c["done"], n=c["total"], p=c["pass"], f=c["fail"], s=c["skip"]))
            self.lb_run.setText(f"{_t('started')}: {self.run.started_text()} · {_t('version')} {self.run.version or __version__}")
            st = theme.status()
            for it, p in getattr(self, "proc_items", []):
                cc = self.run.counts([p])
                col = st["bad"] if cc["fail"] else st["ok"] if cc["done"] == cc["total"] else theme.pal()["text3"]
                self._badge(self.ptree, it, f"{cc['done']}/{cc['total']}", QtGui.QColor(col))

        def _current_key(self):
            p, row = self.current_proc(), self.steps.currentRow()
            if p is None or not 0 <= row < len(p.steps):
                return None
            return step_key(p, row + 1)

        def _show_step(self):
            key = self._current_key()
            self.ed_note.setEnabled(key is not None)
            for b in self.st_btns.values():
                b.setEnabled(key is not None)
            self.ed_note.setText(self.run.note(key) if key else "")

        def mark(self, status, advance=True):
            """Seçili adıma durum yazar (pass / fail / skip / ''), kaydeder, sıradaki adıma geçer."""
            key = self._current_key()
            if key is None:
                return
            self.run.set(key, status=status)
            self._save()
            self._paint_steps()
            row = self.steps.currentRow()
            if advance and status and row + 1 < self.steps.rowCount():
                self.steps.setCurrentCell(row + 1, 1)
            self._show_step()

        def _cell_clicked(self, row, col):
            if col != 3:
                return
            key = self._current_key()
            nxt = {"": "pass", "pass": "fail", "fail": "skip", "skip": ""}[self.run.status(key) if key else ""]
            self.mark(nxt, advance=False)

        def eventFilter(self, obj, e):
            if obj is self.steps and e.type() == QtCore.QEvent.Type.KeyPress and not e.modifiers() & (
                    Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier):
                k = e.key()
                st = {Qt.Key.Key_G: "pass", Qt.Key.Key_K: "fail", Qt.Key.Key_A: "skip",
                      Qt.Key.Key_Delete: "", Qt.Key.Key_Backspace: ""}.get(k)
                if st is not None:
                    self.mark(st)
                    return True
            return super().eventFilter(obj, e)

        def _note_changed(self, text):
            key = self._current_key()
            if key is None:
                return
            self.run.set(key, note=text)
            self._save()
            it = self.steps.item(self.steps.currentRow(), 3)
            if it is not None:
                it.setToolTip(text)

        def _tester_changed(self, text):
            self.run.tester = text
            self._save()

        def _save(self):
            try:
                self.run.save()
            except OSError:
                pass

        def new_run(self, confirm=True):
            if confirm and self.run.steps:
                b = QtWidgets.QMessageBox.question(self, "temir kapıg", _t("ask_new"))
                if b != QtWidgets.QMessageBox.StandardButton.Yes:
                    return None
            self.run = TestRun(tester=self.run.tester)
            if os.path.exists(self.run.path):          # aynı saniyede ikinci tur
                base = self.run.path[:-5]
                n = 2
                while os.path.exists(f"{base}-{n}.json"):
                    n += 1
                self.run.path = f"{base}-{n}.json"
            self._save()
            self._fill_procs()
            return self.run

        def export_run(self, path=None):
            path = path or self._save_path(f"{_t('run_title')} {datetime.date.today().isoformat()}")
            if not path:
                return None
            return self._write(lambda p: write_run_pdf(p, self.run, self.procs), path)

    return VerifyDialog


def dialog_class():
    """VerifyDialog sınıfı; Qt'ye ilk gerektiğinde kurulur (motor Qt'siz içe aktarılabilsin)."""
    cls = globals().get("_VerifyDialog")
    if cls is None:
        cls = globals()["_VerifyDialog"] = _make_dialog_class()
    return cls


def __getattr__(name):
    if name == "VerifyDialog":
        return dialog_class()
    raise AttributeError(name)
