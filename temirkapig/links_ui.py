"""Ana pencerenin hesaplar arası aktarım ve canlı bağ eylemleri (MainWindow bunu karışım olarak alır).

Sonuç satırı sağ tık > "Değeri başka hesaba aktar…" / "Başka hesabın girdisine bağla…" hedef girdiyi, girdi etiketi sağ
tık > "Başka hesaptan bağla / değer al" kaynak çıktıyı bir seçme listesinde (palette_cmd.PickList) sorar. Bağlar
self.links ({hedef: {girdi: [kaynak, çıktı]}}) içinde, prefs "links" ve proje dosyasında tutulur; çözümü links.solve."""
import copy

from PyQt6.QtWidgets import QMenu, QMessageBox

from . import calc, links, units
from .config import prefs
from .i18n import is_tr, t, tr
from .ui_common import code


class LinksMixin:
    """MainWindow'dan beklenen: cur, result, links, inspector, show_calc, select, _mark_dirty, recompute, canvas."""

    def _units_changed(self):
        """Sonuç birimi değişti: panel, çizim etiketleri ve ağaç yeni birimle yazılsın."""
        self.recompute()
        self.canvas.update()

    def _set_links(self, cid, m):
        if m:
            self.links[cid] = m
        else:
            self.links.pop(cid, None)
        prefs.set("links", copy.deepcopy(self.links))
        self._mark_dirty()

    def _picker(self, entries, placeholder):
        from .palette_cmd import PickList
        old = getattr(self, "_palette", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        self._palette = PickList(self, entries, placeholder)
        self._palette.popup()

    def _inp_entry(self, cid, key, run):
        from .palette_cmd import Entry
        c = calc.BY_ID[cid]
        i = next(x for x in c.inputs if x.key == key)
        mod = dict(calc.MODULES).get(c.module, ("", ""))
        sub = " · ".join(x for x in (i.sym, i.unit, tr(mod)) if x)
        return Entry(f"lnk:{cid}:{key}", "calc", f"{tr(c.name)}  ›  {tr(i.name)}", sub, code(c), run,
                     f"{c.id} {i.key} {tr(i.name)} {i.sym}", "\uE71B")

    def _out_entry(self, cid, key, run):
        from .palette_cmd import Entry
        c = calc.BY_ID[cid]
        o = next(x for x in c.outputs if x.key == key)
        mod = dict(calc.MODULES).get(c.module, ("", ""))
        sub = " · ".join(x for x in (o.sym, o.unit, tr(mod)) if x)
        return Entry(f"lnk:{cid}:{key}", "calc", f"{tr(c.name)}  ›  {tr(o.name)}", sub, code(c), run,
                     f"{c.id} {o.key} {tr(o.name)} {o.sym}", "\uE71B")

    def pick_target(self, skey, mode):
        """Sonuç satırı > "Başka hesaba aktar / bağla": hedef girdiyi seç."""
        src = self.cur.id
        ents = [self._inp_entry(cid, k, lambda cid=cid, k=k: self.transfer(src, skey, cid, k, mode == "link"))
                for cid, k in links.targets(src, skey)]
        self._picker(ents, t("lnk_pick_in"))

    def transfer(self, scid, skey, dcid, dkey, link=False):
        """scid.skey sonucunu dcid.dkey girdisine aktarır (link: canlı bağ); hedef hesabı açar."""
        if link:
            if links.would_cycle(scid, dcid, self.links):
                QMessageBox.warning(self, "temir kapıg", t("lnk_cycle"))
                return False
            m = dict(self.links.get(dcid) or {})
            m[dkey] = [scid, skey]
            self._set_links(dcid, m)
        else:
            _v, r, _st = links.solve(scid, prefs.get("inputs") or {}, self.links)
            if scid == getattr(self.cur, "id", None):
                r = self.result
            x = r.get(skey) if r else None
            if not isinstance(x, (int, float)) or isinstance(x, bool):
                return False
            s, d = calc.BY_ID[scid], calc.BY_ID[dcid]
            o = next(q for q in s.outputs if q.key == skey)
            i = next(q for q in d.inputs if q.key == dkey)
            y = min(max(units.convert(float(x), o.unit, i.unit), i.lo), i.hi)
            inp = dict(prefs.get("inputs") or {})
            vals = dict(inp.get(dcid) or {})
            vals[dkey] = y
            inp[dcid] = vals
            prefs.set("inputs", inp)
            m = dict(self.links.get(dcid) or {})
            if m.pop(dkey, None) is not None:
                self._set_links(dcid, m)
            self._mark_dirty()
        if self.cur is not None and self.cur.id == dcid:
            self.show_calc(dcid, push=False)
        else:
            self.show_calc(dcid)
        self.select(dkey)
        self.inspector.toast(t("lnk_linked" if link else "lnk_done", src=links.describe(scid, skey, is_tr())))
        return True

    def input_menu(self, key, pos):
        """Girdi etiketi sağ tık: başka hesaptan bağla / değer al, kaynağa git, bağı kaldır."""
        cid = self.cur.id
        m = QMenu(self)
        m.setObjectName("Menu")
        src = (self.links.get(cid) or {}).get(key)
        if src:
            m.addAction(t("lnk_goto"), lambda: (self.show_calc(src[0]), self.select(src[1])))
            m.addAction(t("lnk_unlink"), lambda: self.unlink(key))
        else:
            m.addAction(t("lnk_link_in"), lambda: self._pick_source(key, True))
            m.addAction(t("lnk_take"), lambda: self._pick_source(key, False))
            i = next((x for x in self.cur.inputs if x.key == key), None)
            if i is not None:
                m.addSeparator()
                m.addAction(t("default_value", x=self.cur.show(key, i.default, is_tr())),
                            lambda: self.inspector.spins[key].setValue(i.default))
        m.exec(pos)

    def _pick_source(self, dkey, link):
        dcid = self.cur.id
        ents = [self._out_entry(cid, k, lambda cid=cid, k=k: self.transfer(cid, k, dcid, dkey, link))
                for cid, k in links.sources(dcid, dkey)]
        self._picker(ents, t("lnk_pick_out"))

    def unlink(self, key):
        cid = self.cur.id
        m = dict(self.links.get(cid) or {})
        if m.pop(key, None) is not None:
            self._set_links(cid, m)
            self.show_calc(cid, push=False)
            self.select(key)
