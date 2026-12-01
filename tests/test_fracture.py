"""Kırılma mekaniği ve dış balistik: elle doğrulanmış sonuçlar, sınır durumlar, hatalı girdiler, her seçenekte 2B çizim.

Beklenen değerler modül kodunu çağırmadan kitap formülleriyle burada yeniden hesaplanır."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone  # noqa: E402

IDS = {"sif", "crit_crack", "lbb", "paris", "projectile", "drag_traj"}
_APP = []


def _draw_all(calc_mod, cid, variants):
    """Her varyantta 2B çizim kurulur ve her numaralı parça ctx.part ile bildirilir."""
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication
    from temirkapig import diagrams, theme
    if QApplication.instance() is None:
        _APP.append(QApplication(sys.argv))           # başvuru tutulmalı: silinen uygulama çöker
    c = calc_mod.BY_ID[cid]
    fn, keys = diagrams.DIAGRAMS[cid]
    for extra in variants:
        v = dict(c.defaults(), **extra)
        r = c.run(v)
        img = QImage(1000, 620, QImage.Format.Format_ARGB32)
        p = QPainter(img)
        ctx = diagrams.Ctx(p, c, v, r, None, {"dims": True, "axes": True}, theme.canvas_colors(), True)
        try:
            fn(ctx)
        finally:
            p.end()
        missing = [k for k in keys if k not in ctx.parts]
        assert not missing, f"{cid} {extra}: çizimde parça yok {missing}"
        for k in keys:
            assert k in [i.key for i in c.inputs + c.outputs], f"{cid}: {k} girdi / çıktı değil"


def run(check):
    from temirkapig import calc
    from temirkapig.calc import CalcError
    from temirkapig.calc import checks
    from temirkapig.calc import fracture as FR
    B = calc.BY_ID

    # --- K_I: Tada / ASTM E399 / Newman–Raju (elle)
    r = B["sif"].run({"geom": 1, "W": 100, "a": 25, "sig": 100})
    Y = (1 - 0.025 * 0.25 + 0.06 * 0.0625) * math.sqrt(1 / math.cos(math.pi / 4))
    check("CCT Y(0,5) Tada", r["Y"], Y)
    check("CCT K_I", r["KI"], 100 * math.sqrt(math.pi * 0.025) * Y)
    check("CCT S_K = K_IC/K_I", r["SF"], 87.4 / r["KI"])
    check("Irwin 2r_y düzlem ş.d. = (K/R_e)²/3π", r["rp"], (r["KI"] / 1420) ** 2 / (3 * math.pi) * 1000)
    check("B_min = 2,5(K_IC/R_e)²", r["Bmin"], 2.5 * (87.4 / 1420) ** 2 * 1000)
    check("CCT L_r net kesit", r["Lr"], 100 / (1420 * 0.5))
    check("FAD f(0) = 1", FR.fad(0), 1.0)
    check("FAD f(1) BS 7910", FR.fad(1), (1.5 ** -0.5) * (0.3 + 0.7 * math.exp(-0.6)))
    kr, lr = r["Kr"], r["Lr"]
    check("FAD F_L eğri üstünde", FR.fad(r["FL"] * lr), r["FL"] * kr, 1e-6)
    check("SENT küçük çatlakta Y → 1,122", FR.y_edge(0.001, 1000), 1.1215, 2e-3)
    check("SENB f(0,5) ≈ 2,66 (ASTM)", FR.f_senb(0.5), 2.66, 2e-3)
    check("CT f(0,5) ≈ 9,66 (ASTM)", FR.f_ct(0.5), 9.66, 2e-3)
    # yarı dairesel, sığ çatlak, geniş levha: derin nokta Y ≈ 1,04 / √2,464
    yd, ys = FR.y_surface(1, 1, 100, 10000)
    check("Newman–Raju sığ yarı daire derin nokta", yd, 1.04 / math.sqrt(2.464), 2e-3)
    # SENB limit yükü: P_L = R_e·B·b²/S
    r = B["sif"].run({"geom": 3, "W": 50, "B": 25, "a": 25, "Fin": 10})
    check("SENB L_r = P / (R_e·B·b²/S)", r["Lr"], 10e3 / (1420 * 25 * 25 ** 2 / 200))
    # CT limit yükü: Anderson η = √((2a/b)² + 4a/b + 2) − (2a/b + 1)
    r = B["sif"].run({"geom": 4, "W": 50, "B": 25, "a": 25, "Fin": 20})
    eta = math.sqrt(4 + 4 + 2) - 3
    check("CT L_r (Anderson η)", r["Lr"], 20e3 / (1420 * 25 * 25 * eta))

    # --- kritik çatlak, Irwin geniş levha
    r = B["crit_crack"].run({"geom": 3, "sig": 200, "a": 3, "mat": 1})
    check("a_c = (K_IC/1,1215σ)²/π", r["ac"], (54 / (1.1215 * 200)) ** 2 / math.pi * 1000)
    check("a_em (S_K = 2) = a_c / 4", r["aal"], r["ac"] / 4, 1e-6)
    r = B["crit_crack"].run({"geom": 1, "W": 200, "sig": 230, "a": 60, "mat": 6})
    check("çökme kontrol: σ_col = R_e·(1 − 2a/W)", r["scol"], 760 * (1 - 120 / 200))
    assert r["mode"][0].startswith("plastik"), r["mode"]

    # --- LBB: büyük çapta M → 1, a_c = (K_IC/σ)²/π (Irwin)
    r = B["lbb"].run({"D": 1e5, "t": 50, "p": 1, "mat": 12, "KICu": 50, "Reu": 500, "kf": 1.15})
    sh = 0.1 * (1e5 + 50) / 2 / 50
    check("LBB σ_θ = p·R_m/t", r["sh"], sh)
    check("LBB a_c ≈ Irwin (M ≈ 1)", r["acf"], (50 / sh) ** 2 / math.pi * 1000, 5e-3)

    # --- Paris: kapalı çözüm (Y sabit) ve eşik
    r = B["paris"].run({"geom": 3, "law": 6, "Cu": 10, "mu": 3, "dKthu": 2, "R": 0, "smax": 100, "a0": 1, "mat": 3})
    C, m, Yc = 1e-11, 3, 1.1215
    ac = (110 / (Yc * 100)) ** 2 / math.pi
    N = 2 / ((m - 2) * C * (Yc * 100 * math.sqrt(math.pi)) ** m) * (0.001 ** -0.5 - ac ** -0.5)
    check("Paris N kapalı çözüm (m = 3)", r["Nf"], N, 1e-4)
    check("muayene aralığı = N_f / 2", r["Ni"], N / 2, 1e-4)
    r = B["paris"].run({"geom": 3, "law": 1, "R": 0.5, "smax": 40, "a0": 0.5})
    assert isinstance(r["Nf"], tuple) and not r["grows"], "ΔK < ΔK_eş: sonsuz ömür beklenir"
    check("Barsom ΔK_eş(R = 0,5)", r["dKth"], 7.03 * (1 - 0.85 * 0.5))
    r = B["paris"].run({"geom": 3, "law": 1, "R": -1, "smax": 150, "a0": 2})
    check("R < 0: ΔK = K_max", r["dK0"], r["Kmax0"])

    # --- atış: Halliday
    r = B["projectile"].run({"v0": 20, "ang": 30, "h0": 0, "g": 9.8})
    check("menzil v₀²·sin2θ/g", r["R"], 400 * math.sin(math.radians(60)) / 9.8)
    check("tepe v₀²·sin²θ/2g", r["H"], 400 * 0.25 / 19.6)
    check("θ_opt (h₀ = 0) = 45°", r["thopt"], 45)
    r = B["projectile"].run({"v0": 10, "xt": 100, "yt": 0, "h0": 0})
    assert not r["reach"] and isinstance(r["th1"], tuple), "erişilemez hedef metin dönmeli"
    check("v_min (y = 0) = √(g·x)", r["vmin"], math.sqrt(9.80665 * 100))

    # --- sürüklemeli: sürüklemesiz sınır ve sabit yoğunlukta düşme (kapalı çözüm)
    r = B["drag_traj"].run({"body": 10, "m": 1, "d": 100, "Cd": 0, "v0": 30, "ang": 30, "h0": 5})
    a = math.radians(30)
    T = (15 + math.sqrt(225 + 2 * 9.80665 * 5)) / 9.80665
    check("C_D = 0: menzil = analitik", r["R"], 30 * math.cos(a) * T, 2e-4)
    m_, d_, cd_ = 0.43, 0.22, 0.25
    vt = math.sqrt(2 * m_ * 9.80665 / (1.225 * cd_ * math.pi * d_ * d_ / 4))
    r = B["drag_traj"].run({"body": 1, "v0": 0, "h0": 30, "dens": 2})
    check("futbol v_t", r["vt"], vt)
    check("düşme hızı v_t·√(1 − e^(−2gh/v_t²))", r["vi"], vt * math.sqrt(1 - math.exp(-2 * 9.80665 * 30 / vt ** 2)), 1e-3)
    from temirkapig.calc.ballistics import cd_sphere
    check("küre C_D(Re = 10⁴) ≈ 0,4 (Morrison)", cd_sphere(1e4), 0.4, 0.06)
    r = B["drag_traj"].run({"wind": -5})
    r0 = B["drag_traj"].run({})
    assert r["R"] < r0["R"], "karşı rüzgâr menzili kısaltmalı"
    r = B["drag_traj"].run({"z0": 2000})
    assert r["R"] > r0["R"], "rakımda menzil uzamalı"

    # --- hatalı girdiler
    for cid, bad in (("sif", {"geom": 4, "a": 10, "W": 100}), ("sif", {"geom": 5, "a": 30, "c": 20}),
                     ("sif", {"geom": 1, "a": 48, "W": 100}), ("crit_crack", {"SK": 0.5}),
                     ("lbb", {"t": 500, "D": 1000}), ("lbb", {"p": 2000}),
                     ("paris", {"a0": 60, "geom": 2, "W": 100}), ("paris", {"R": 0.99}),
                     ("projectile", {"h0": 0, "ang": -10}), ("drag_traj", {"h0": 0, "v0": 0})):
        try:
            B[cid].run(bad)
        except CalcError:
            pass
        else:
            raise AssertionError(f"{cid} {bad}: CalcError beklenirdi")

    # --- her seçenekte hesap, denetim ve çizim; çıktılar dolu
    variants = {
        "sif": [{"geom": g} for g in range(1, 6)] + [{"mat": k} for k in range(1, 13)],
        "crit_crack": [{"geom": g} for g in range(1, 5)] + [{"mat": 12}],
        "lbb": [{}, {"mat": 8, "D": 500, "t": 5, "p": 40}],
        "paris": [{"geom": g} for g in range(1, 5)] + [{"law": k} for k in range(1, 7)] + [{"R": -1}],
        "projectile": [{}, {"xt": 500}, {"ang": 90}, {"ang": -20, "h0": 30}],
        "drag_traj": [{"body": b} for b in range(1, 11)] + [{"cdm": 2}, {"body": 9, "v0": 40, "ang": 0, "h0": 300},
                                                              {"wind": 8}, {"dens": 2}],
    }
    for cid, vs in variants.items():
        c = B[cid]
        for extra in vs:
            v = dict(c.defaults(), **extra)
            r = c.run(v)
            for o in c.outputs:
                x = r.get(o.key)
                assert x is not None and not (isinstance(x, float) and (x != x or abs(x) == float("inf"))), \
                    f"{cid} {extra}: {o.key} = {x!r}"
            for lv, msg in checks.run(c, v, r):
                assert lv in (checks.OK, checks.WARN, checks.BAD) and len(msg) == 2
        _draw_all(calc, cid, vs)
    print("ok   kırılma / balistik: her seçenekte hesap, denetim, 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in IDS])


if __name__ == "__main__":
    standalone(run)
