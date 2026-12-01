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
