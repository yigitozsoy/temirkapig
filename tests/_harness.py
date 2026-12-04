"""Ortak test yardımcıları: check(), doğrulama örneklerini (CASES) çalıştırma, alan testlerini bulma.

Alan testi: tests/test_<alan>.py içinde run(check) işlevi. Tek başına: python tests/test_<alan>.py
(TEMIRKAPIG_DATA_DIR geçici klasöre, QT_QPA_PLATFORM=offscreen)."""
import glob
import importlib.util
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("TEMIRKAPIG_DATA_DIR", tempfile.mkdtemp(prefix="temirkapig-test-"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

fails = []


def check(name, got, want, rel=1e-3):
    ok = isinstance(got, (int, float)) and math.isclose(got, want, rel_tol=rel, abs_tol=1e-9)
    gs = f"{got:.6g}" if isinstance(got, (int, float)) else repr(got)
    print(f"{'ok  ' if ok else 'HATA'} {name}: {gs} (beklenen {want:.6g})")
    if not ok:
        fails.append(name)
    return ok


def run_cases(cases=None, quiet=False):
    """Doğrulama örnekleri: her beklenen çıktı tol içinde olmalı. Başarısız örnek adlarını döndürür."""
    from temirkapig import calc
    bad = []
    for k in (calc.CASES if cases is None else cases):
        c = calc.BY_ID.get(k.calc)
        name = f"örnek {k.calc}: {k.title[0]}"
        if c is None:
            bad.append(name + " (hesap yok)")
            continue
        try:
            r = c.run(k.inputs)
        except Exception as e:      # noqa: BLE001
            bad.append(f"{name} ({type(e).__name__}: {e})")
            continue
        for key, want in k.expect.items():
            got = r.get(key)
            ok = isinstance(got, (int, float)) and math.isclose(got, want, rel_tol=k.tol, abs_tol=1e-9)
            if not ok:
                bad.append(f"{name} · {key} = {got!r}, beklenen {want}")
    if not quiet:
        print(f"{'ok  ' if not bad else 'HATA'} doğrulama örnekleri: {len(calc.CASES) if cases is None else len(cases)}"
              f" örnek, {len(bad)} başarısız")
        for b in bad:
            print("     ", b)
    fails.extend(bad)
    return bad


def sweep(ids, nan_ok=()):
    """Her hesapta varsayılan + her seçmeli girdinin her seçeneği: hesap (sayı çıktılar sonlu; nan_ok'takiler nan
    olabilir), uygunluk denetimleri ve 2B çizim (her numaralı parça çizimde). Varsayılan girdi hata vermemeli; bir
    seçenek öteki varsayılanlarla anlamsızsa (CalcError) atlanır. Çalışan seçenek sayısını döndürür."""
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication
    from temirkapig import calc, diagrams, theme
    from temirkapig.calc import checks
    from temirkapig.calc.base import CalcError
    app = QApplication.instance() or QApplication(sys.argv)       # noqa: F841
    cols = theme.canvas_colors()
    n = 0
    for cid in ids:
        c = calc.BY_ID[cid]
        variants = [{}]
        for i in c.inputs:
            variants += [{i.key: val} for val, _lab in i.choices]
        for var in variants:
            v = dict(c.defaults(), **var)
            try:
                r = c.run(v)
            except CalcError:
                assert var, f"{cid}: varsayılan girdide hata"
                continue                        # seçenek varsayılan diğer girdilerle uyumsuz (ör. kutup sayısı)
            for o in c.outputs:
                x = r.get(o.key)
                ok = isinstance(x, (tuple, str)) or (isinstance(x, (int, float)) and
                                                     (math.isfinite(x) or (x != x and o.key in nan_ok)))
                assert ok, (cid, var, o.key, x)
            for lv, msg in checks.run(c, v, r):
                assert lv in (checks.OK, checks.WARN, checks.BAD) and len(msg) == 2, (cid, msg)
            if cid in diagrams.DIAGRAMS:
                fn, keys = diagrams.DIAGRAMS[cid]
                img = QImage(500, 310, QImage.Format.Format_ARGB32)
                p = QPainter(img)
                p.scale(0.5, 0.5)
                ctx = diagrams.Ctx(p, c, v, r, keys[0], {"dims": True, "axes": True}, cols, True)
                try:
                    fn(ctx)
                finally:
                    p.end()
                hidden = {i.key for i in c.inputs if i.show is not None and not i.show(v)}
                missing = [k for k in keys if k not in ctx.parts and k not in hidden]
                assert not missing, f"{cid} {var}: çizimde olmayan {missing}"
            n += 1
    return n


def area_tests():
    """tests/test_*.py modülleri (ad sırasıyla)."""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py"))):
        name = os.path.splitext(os.path.basename(path))[0]
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if hasattr(mod, "run"):
            out.append((name, mod))
    return out


def standalone(run):
    """Alan testini tek başına çalıştırır; çıkış kodu 0 / 1."""
    try:
        run(check)
    except AssertionError as e:
        fails.append(f"assert: {e}")
        import traceback
        traceback.print_exc()
    print("\n" + ("BAŞARISIZ: " + ", ".join(map(str, fails)) if fails else "hepsi tamam"))
    sys.exit(1 if fails else 0)
