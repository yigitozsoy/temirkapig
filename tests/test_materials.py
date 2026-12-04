"""Malzemeler ve 0.8'de eklenen denetimler: demir dışı / plastik kütüphanesinin tutarlılığı, çelik kütüphanesi, yay blok
boyu (EN 13906-1 uç biçimleri) ve sdof / düz duvar / ISO 286 / Moody / psikrometri / malzeme denetimlerinin düzeyleri."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import check, run_cases, standalone, sweep  # noqa: E402,F401


def run(check):
    from temirkapig import calc
    from temirkapig.calc import checks
    from temirkapig.calc.alloy_data import ALLOYS, CATS
    from temirkapig.calc.materials import GRADE, _idx
    B = calc.BY_ID

    names = [m["product"] for m in ALLOYS]
    assert len(names) == len(set(names)), "yinelenen malzeme"
    for m in ALLOYS:
        assert m["cat"] in CATS and m["weld"] in GRADE and m["corr"] in GRADE, m["product"]
        assert 0 < m["rp"] <= m["rm"] and m["A"] > 0 and m["E"] > 0 and 0.2 < m["nu"] < 0.5, m["product"]
        assert 0.8 < m["density"] < 10 and m["k"] > 0 and m["cte"] > 0 and m["tmax"] > 0 and m["src"], m["product"]
        if m["cat"] == "pl":
            assert m["E"] < 15 and m["density"] < 2.5, m["product"]
        else:
            assert m["E"] > 60, m["product"]
    print(f"ok   {len(ALLOYS)} demir dışı / plastik malzeme tutarlı")

    c = B["alloy_lib"]
    r = c.run({"mat": _idx("EN AW-7075"), "S": 2})
    check("7075 σ_em = R_p/S", r["sall"], 235)
    check("7075 özgül dayanım", r["spec"], 540 / 2.81)
    check("PTFE G = E/2(1+ν)", c.run({"mat": _idx("PTFE")})["G"], 0.5 / (2 * 1.46))

    lv = lambda cid, v: checks.worst(checks.run(B[cid], dict(B[cid].defaults(), **v),            # noqa: E731
                                                B[cid].run(dict(B[cid].defaults(), **v))))
    assert lv("alloy_lib", {"mat": _idx("PA6"), "S": 1.5}) == checks.WARN       # plastik, S < 3
    assert lv("alloy_lib", {"mat": _idx("PA6"), "S": 3}) == checks.OK
    assert lv("alloy_lib", {"mat": _idx("EN AW-2024")}) == checks.WARN          # ergitme kaynağı yok
    assert lv("alloy_lib", {"mat": _idx("EN AW-6082")}) == checks.OK
    assert lv("sdof", {"c": 4}) == checks.WARN and lv("sdof", {}) == checks.OK
    assert lv("plane_wall", {"t1": 90}) == checks.WARN and lv("plane_wall", {}) == checks.OK
    assert lv("moody", {"Re": 3000}) == checks.WARN and lv("moody", {}) == checks.OK
    assert lv("psychro", {"rh": 80}) == checks.WARN and lv("psychro", {}) == checks.OK
    assert lv("iso286", {"sl": 7}) == checks.WARN                               # H7/k6 ara geçme
    assert lv("iso286", {"TS": 80}) == checks.BAD                                # sıcakta mil büyür, boşluk kapanır
    assert lv("iso286", {}) == checks.OK
    print("ok   yeni uygunluk denetimleri")

    # yay blok boyu: taşlı n_t·d, taşlanmamış (n_t + 1,5)·d, açık (n_t + 1)·d (n_t = n + 2 kapalı uçta)
    s = B["spring"]
    v = s.defaults()
    d, n = v["d"], v["n"]
    check("blok boyu, taşlı", s.run(dict(v, ends=1))["Lc"], (n + 2) * d)
    check("blok boyu, kapalı taşlanmamış", s.run(dict(v, ends=2))["Lc"], (n + 2 + 1.5) * d)
    check("blok boyu, açık", s.run(dict(v, ends=3))["Lc"], (n + 1) * d)

    n_ = sweep(("alloy_lib", "steel_lib"))
    print(f"ok   {n_} seçenek: hesap, denetim ve 2B çizim")
    run_cases([k for k in calc.CASES if k.calc in ("alloy_lib", "steel_lib", "spring")])


if __name__ == "__main__":
    standalone(run)
