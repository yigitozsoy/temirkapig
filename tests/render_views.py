"""Hesapların 2B çizimini (ve istenirse 3B görünümünü) PNG olarak yazar: gözle denetim için.

Kullanım: python tests/render_views.py <çıktı klasörü> <hesap kimliği ...> [girdi=değer ...] [--3d] [--light] [--sel anahtar]
Kimlik yerine modül adı da verilebilir (ör. power): o modüldeki bütün hesaplar. Gerçek yazı tipleri için
QT_QPA_PLATFORM=windows kullanılır (offscreen'de metin kutu çıkar)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("TEMIRKAPIG_DATA_DIR", tempfile.mkdtemp(prefix="temirkapig-render-"))
os.environ["QT_QPA_PLATFORM"] = "windows"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main(argv):
    from PyQt6.QtGui import QImage, QPainter, QTransform
    from PyQt6.QtWidgets import QApplication

    from temirkapig import calc, diagrams, overlay, theme
    from temirkapig.config import prefs

    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    sel = None
    if "--sel" in argv:
        sel = argv[argv.index("--sel") + 1]
        args.remove(sel)
    sets = {a.split("=", 1)[0]: float(a.split("=", 1)[1]) for a in args if "=" in a}
    args = [a for a in args if "=" not in a]
    out, ids = args[0], args[1:]
    tag = "".join(f"_{k}{v:g}" for k, v in sets.items())
    os.makedirs(out, exist_ok=True)
    if "--light" in flags:
        prefs.set("theme", "light")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(theme.stylesheet())
    todo = []
    for x in ids:
        todo += [c.id for c in calc.in_module(x)] if any(m == x for m, _ in calc.MODULES) else [x]
    for cid in todo:
        c = calc.BY_ID[cid]
        v = c.defaults()
        v.update({k: x for k, x in sets.items() if k in v})
        try:
            r = c.run(v)
        except Exception as e:      # noqa: BLE001
            print(f"HATA {cid}: {type(e).__name__}: {e}")
            continue
        if cid in diagrams.DIAGRAMS:
            fn, keys = diagrams.DIAGRAMS[cid]
            W, H = 1600, 992
            img = QImage(W, H, QImage.Format.Format_ARGB32)
            cols = theme.canvas_colors()
            img.fill(cols["bg"])
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            s = min(W / diagrams.W, H / diagrams.H) * 0.94
            xf = QTransform(s, 0, 0, s, W / 2 - diagrams.W / 2 * s, H / 2 - diagrams.H / 2 * s)
            p.setTransform(xf)
            ctx = diagrams.Ctx(p, c, v, r, sel, {"numbers": True, "dims": True, "axes": True}, cols, True)
            fn(ctx)
            p.resetTransform()
            for n, key in enumerate(keys, 1):
                if key in ctx.parts:
                    a, b = (xf.map(q) for q in ctx.parts[key])
                    overlay.bubble(p, n, a, b, key == sel, False, cols)
            p.end()
            missing = [k for k in keys if k not in ctx.parts]
            path = os.path.join(out, f"{cid}{tag}_2d.png")
            img.save(path)
            print(f"{path}" + (f"  (çizimde olmayan: {missing})" if missing else ""))
        if "--3d" in flags:
            from temirkapig import scene3d
            if not scene3d.has(cid):
                continue
            from temirkapig.viewer3d import Viewer3D
            vw = Viewer3D()
            vw.resize(1280, 800)
            vw.show()
            for _ in range(5):
                app.processEvents()
            vw.set_scene(scene3d.build(c, v, r, True), calc_changed=True)
            for _ in range(10):
                app.processEvents()
            img = vw.gl.image(1)
            if img is not None and not img.isNull():
                path = os.path.join(out, f"{cid}_3d.png")
                img.save(path)
                print(path)
            vw.close()


if __name__ == "__main__":
    main(sys.argv[1:])
