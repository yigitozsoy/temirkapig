"""Hesap raporu (PDF): başlık, uygunluk özeti, görünümün resmi, bölümlenmiş girdi / sonuç tabloları, formüller.

QTextDocument + QPdfWriter (A4, sayfalama Qt'de). Görünüm resmi ekrandaki 3B kare ya da 2B çizimdir; tema koyu ise
resim de koyu çıkar (bilinçli: ekranda ne görülüyorsa o)."""
import datetime
import html

from PyQt6.QtCore import QMarginsF, QUrl
from PyQt6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from . import __version__, project
from .calc import checks, groups
from .calc.base import fmt, formula_html
from .i18n import is_tr, tr

LEVEL_MARK = {checks.OK: "✓", checks.WARN: "!", checks.BAD: "✗"}
LEVEL_COLOR = {checks.OK: "#2f8f52", checks.WARN: "#b9770e", checks.BAD: "#cc3b37"}
T = {
    "inputs": ("Girdiler", "Inputs"), "results": ("Sonuçlar", "Results"), "formulas": ("Formüller", "Formulas"),
    "check": ("Uygunluk", "Assessment"), "pinned": ("sabit", "pinned"), "now": ("şimdi", "current"),
    "project": ("Proje", "Project"), "date": ("Tarih", "Date"), "refs": ("Kaynaklar", "References"),
    "note": ("Değerler ders kitabı yöntemleriyle hesaplanmıştır ve yön göstericidir; imalattan önce ilgili standartla "
             "doğrulayın.", "Values follow textbook methods and are indicative; verify against the relevant standard "
             "before manufacture."),
    "v_ok": ("Tasarım uygun", "Design adequate"), "v_warn": ("Dikkat: sınırda konular var", "Caution: marginal items"),
    "v_bad": ("Yetersiz", "Inadequate"),
}


def _t(k):
    return tr(T[k])


def _sym(s):
    if not s:
        return ""
    if "_" not in s:
        return html.escape(s)
    a, b = s.split("_", 1)
    return f"{html.escape(a)}<sub>{html.escape(b)}</sub>"


CSS = """
body { font-family: 'Segoe UI'; font-size: 9pt; color: #1a1a1a; }
h1 { font-size: 16pt; font-weight: 600; margin: 0; }
h2 { font-size: 11pt; font-weight: 600; margin-top: 14px; margin-bottom: 4px; }
.meta { color: #707070; font-size: 8.5pt; }
.desc { color: #404040; }
table.t { border-collapse: collapse; width: 100%; }
table.t td { padding: 3px 6px; border-bottom: 1px solid #e4e4e4; }
td.g { font-weight: 600; color: #606060; font-size: 8.5pt; padding-top: 8px; border-bottom: 1px solid #c8c8c8; }
td.s { font-family: 'Cambria Math'; color: #505050; width: 60px; }
td.v { text-align: right; font-weight: 600; }
td.r { text-align: right; color: #808080; }
td.u { color: #808080; width: 60px; }
.f { font-family: 'Cambria Math'; font-size: 10pt; }
.small { color: #808080; font-size: 8pt; }
"""


def build_html(win, image_url=None):
    c, v, r = win.cur, win.values, win.result or {}
    trb = is_tr()
    from .window import code
    code = code(c)
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    parts = [f"<html><head><style>{CSS}</style></head><body>"]
    parts.append(f"<table width='100%'><tr><td><h1>{html.escape(tr(c.name))}</h1></td>"
                 f"<td align='right' class='meta'>{code}<br>temir kapıg {__version__}</td></tr></table>")
    meta = [f"{_t('date')}: {now}"]
    if win.file:
        meta.insert(0, f"{_t('project')}: {html.escape(project.title(win.file))}")
    parts.append(f"<p class='meta'>{' · '.join(meta)}</p>")
    parts.append(f"<p class='desc'>{html.escape(tr(c.desc))}</p>")
    if win.error:
        parts.append(f"<p style='color:#cc3b37'><b>{html.escape(win.error)}</b></p>")

    notes = getattr(win, "notes", []) or []
    if notes:
        lvl = checks.worst(notes)
        title = _t(("v_ok", "v_warn", "v_bad")[lvl])
        parts.append(f"<h2>{_t('check')}: <span style='color:{LEVEL_COLOR[lvl]}'>{title}</span></h2><table class='t' width='100%'>")
        for lv, msg in sorted(notes, key=lambda x: -x[0]):
            parts.append(f"<tr><td width='18' style='color:{LEVEL_COLOR[lv]}; font-weight:600'>{LEVEL_MARK[lv]}</td>"
                         f"<td>{html.escape(tr(msg))}</td></tr>")
        parts.append("</table>")

    if image_url:
        parts.append(f"<p align='center'><img src='{image_url}' width='520'></p>")

    parts.append(f"<h2>{_t('inputs')}</h2><table class='t' width='100%'>")
    for gname, items in groups.sections(c, "in"):
        if gname:
            parts.append(f"<tr><td class='g' colspan='4'>{html.escape(tr(gname))}</td></tr>")
        for i in items:
            if not i.visible(v):
                continue
            val = i.choice_label(v[i.key], trb) or fmt(v[i.key], trb, 6)
            parts.append(f"<tr><td class='s'>{_sym(i.sym)}</td><td>{html.escape(tr(i.name))}</td>"
                         f"<td class='v'>{html.escape(str(val))}</td><td class='u'>{'' if i.choices else html.escape(i.unit)}</td></tr>")
    parts.append("</table>")

    pin = win.pins.get(c.id) if hasattr(win, "pins") else None
    ref = None
    if pin:
        try:
            ref = c.run(pin)
        except Exception:
            ref = None
    parts.append(f"<h2>{_t('results')}</h2><table class='t' width='100%'>")
    cols = 5 if ref else 4
    if ref:
        parts.append(f"<tr><td></td><td></td><td class='r small'>{_t('pinned')}</td><td class='v small'>{_t('now')}</td><td></td></tr>")
    for gname, items in groups.sections(c, "out"):
        if gname:
            parts.append(f"<tr><td class='g' colspan='{cols}'>{html.escape(tr(gname))}</td></tr>")
        for o in items:
            val = fmt(r.get(o.key), trb) if r else "—"
            refcell = f"<td class='r'>{html.escape(str(fmt(ref.get(o.key), trb)))}</td>" if ref else ""
            parts.append(f"<tr><td class='s'>{_sym(o.sym)}</td><td>{html.escape(tr(o.name))}</td>{refcell}"
                         f"<td class='v'>{html.escape(str(val))}</td><td class='u'>{html.escape(o.unit)}</td></tr>")
    parts.append("</table>")

    fl = [o for o in c.outputs if o.formula and o.formula not in ("girdi", "input")]
    if fl:
        parts.append(f"<h2>{_t('formulas')}</h2><table class='t' width='100%'>")
        for o in fl:
            lhs = f"{_sym(o.sym)} = " if o.sym else ""
            val = fmt(r.get(o.key), trb) if r else "—"
            parts.append(f"<tr><td width='38%'>{html.escape(tr(o.name))}</td><td class='f'>{lhs}{formula_html(o.formula)}</td>"
                         f"<td class='v'>{html.escape(str(val))} <span class='small'>{html.escape(o.unit)}</span></td></tr>")
        parts.append("</table>")
    if c.refs:
        parts.append(f"<h2>{_t('refs')}</h2><p class='small'>{'<br>'.join(html.escape(tr(x)) for x in c.refs)}</p>")
    parts.append(f"<p class='small' style='margin-top:16px'>{_t('note')}</p></body></html>")
    return "".join(parts)


def view_image(win):
    """Ekrandaki görünümün resmi: 3B kare ya da 2B çizim; alınamazsa None."""
    try:
        if win.views.currentIndex() == 0:
            img = win.viewer.gl.image(2)
        else:
            img = win.canvas.grab().toImage()
        return None if img is None or img.isNull() else img
    except Exception:
        return None


def write_pdf(path, win):
    doc = QTextDocument()
    img = view_image(win)
    url = None
    if img is not None:
        url = "tk://view.png"
        doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl(url), img)
    doc.setHtml(build_html(win, url))
    w = QPdfWriter(path)
    w.setTitle(f"{tr(win.cur.name)} — temir kapıg")
    w.setCreator(f"temir kapıg {__version__}")
    w.setResolution(300)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                QMarginsF(16, 14, 16, 14), QPageLayout.Unit.Millimeter))
    doc.print(w)
    return path
