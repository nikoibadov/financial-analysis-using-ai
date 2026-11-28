import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from valuation import assumptions, comps, model, pipeline  # noqa: E402
from valuation.loaders import capiq  # noqa: E402


@pytest.fixture(scope="module")
def ds():
    return capiq.load()


@pytest.fixture(scope="module")
def a(ds):
    return assumptions.build(ds)


def test_wacc_formula(a):
    w = model.wacc(a)
    ke = a["rf"] + a["beta"] * a["erp"]
    assert w["ke"] == pytest.approx(ke)
    assert w["we"] + w["wd"] == pytest.approx(1)
    assert w["wacc"] == pytest.approx(w["we"] * ke + w["wd"] * a["kd"] * (1 - a["tax_wacc"]))


def test_2026_anchor_is_9m_plus_q4(a):
    f = model.forecast(a)
    q4_prior = a["base_cloud"] - a["ytdp_cloud"]
    assert f.loc[2026, "cloud"] == pytest.approx(a["ytd_cloud"] + q4_prior * (1 + a["q4g_cloud"]))
    assert f.loc[2026, "revenue"] == pytest.approx(f.loc[2026, ["cloud", "licenses", "support", "services"]].sum())


def test_fade_reaches_terminal_growth(a):
    f = model.forecast(a)
    assert f.loc[2035, "growth"] == pytest.approx(a["g"])
    assert f.loc[2035, "margin_nonifrs"] == pytest.approx(a["m_terminal"])


def test_gordon_and_bridge(a):
    r = model.dcf(a)
    assert r["tv"] == pytest.approx(r["fcff_t1"] / (r["wacc"] - a["g"]))
    eq = r["ev"] + a["cash"] + a["st_inv"] + a["lt_inv"] + a["debt_benefit"] + a["tlcf_asset"] - a["debt"] - a["pension"] - a["nci"]
    assert r["equity"] == pytest.approx(eq)
    assert r["price"] == pytest.approx(eq / a["shares"] * (1 + r["ke"]) ** (a["roll_days"] / 365))


def test_value_falls_with_wacc_rises_with_g(a):
    base = model.dcf(a)["price"]
    assert model.dcf(a, model.wacc(a)["wacc"] + 0.01)["price"] < base
    b = a.copy(); b.set("g", a["g"] + 0.005)
    assert model.dcf(b)["price"] > base


def test_revenue_close_to_consensus(ds, a):
    f = model.forecast(a)
    for y in (2026, 2027, 2028):
        assert abs(f.loc[y, "revenue"] / ds["consensus"][y]["revenue"] - 1) < 0.03


def test_comps_medians(ds, a):
    c = comps.implied(ds, a, ds["peers"])
    core = ds["peers"][ds["peers"]["core"]]
    assert c["stats"]["pe_ntm"]["median"] == pytest.approx(np.median(core["pe_ntm"].dropna()))
    assert c["stats"]["pe_ntm"]["p_med"] == pytest.approx(c["stats"]["pe_ntm"]["median"] * c["sap"]["eps_ntm"])
    assert "SAP" not in set(core["ticker"])


def test_excel_matches_python(ds, a, tmp_path):
    from valuation import charts, excel_writer, verify
    res = pipeline.run(ds, a)
    for fn, name in ((charts.football, "football"), (charts.revenue_mix, "revenue_mix"), (charts.tornado, "tornado")):
        fn(res, tmp_path / f"{name}_data.png")
    charts.monte_carlo(res, tmp_path / "monte_carlo_data.png")
    x = excel_writer.write(res, tmp_path / "t.xlsx", tmp_path)
    ok, msg = verify.check_workbook(x, res)
    assert ok, msg
    # the live scenario selector must reproduce the engine's bear and bull values
    assert verify.scenario_price(x, 1, tmp_path) == pytest.approx(res["scenarios"]["Bear"]["price"], abs=0.01)
    assert verify.scenario_price(x, 3, tmp_path) == pytest.approx(res["scenarios"]["Bull"]["price"], abs=0.01)


def test_extensions(ds, a):
    res = pipeline.run(ds, a)
    x, d = res["ext"], res["dcf"]
    # sum of the parts adds up and covers all revenue
    s = x["sotp"]
    assert sum(p["ev_med"] for p in s["parts"]) == pytest.approx(s["ev"]["median"])
    f = d["forecast"]
    assert sum(p["rev_ntm"] for p in s["parts"]) == pytest.approx(0.25 * f.loc[2026, "revenue"] + 0.75 * f.loc[2027, "revenue"])
    # terminal values: zero growth < Gordon; Gordon row equals the base case
    t = x["tv"]
    assert t["zero"]["price"] < t["gordon"]["price"] == pytest.approx(d["price"])
    assert t["zero"]["tv"] == pytest.approx(f.loc[2035, "fcff"] / d["wacc"])
    # WACC iteration converges: equity used equals DCF equity
    w = x["wacc_iter"]["steps"].iloc[-1]
    assert w["e_used"] == pytest.approx(w["e_dcf"], rel=1e-6)
    # bottom-up beta: relevering formula
    b = x["beta"]
    assert b["beta_relevered"] == pytest.approx(b["beta_u_median"] * (1 + (1 - a["tax_wacc"]) * a["d_mv"] / a["e_mv"]))
    assert a["tax_wacc"] == pytest.approx(0.2993)
    assert 100 < a["debt_benefit"] < 500 and a["tlcf_asset"] == pytest.approx(921 * 0.3, abs=1)


def test_cache_falls_back_to_last_good_download(tmp_path):
    from valuation.loaders import public_refs
    (tmp_path / "thing_2026-01-01.json").write_text('{"v": 1}')
    def boom():
        raise RuntimeError("source down")
    d = public_refs.cached("thing_2026-01-02", boom, tmp_path)
    assert d["v"] == 1 and d["stale_from"] == "2026-01-01"
    assert public_refs.cached("thing_2026-01-03", lambda: {"v": 2}, tmp_path)["v"] == 2
    with pytest.raises(RuntimeError):
        public_refs.cached("other_2026-01-02", boom, tmp_path)


def test_bond_benefit_matches_known_price(a):
    # SAP 0.375% May 2029 trades around 92-93% of face value
    ir = {"bonds": {"list": [{"coupon": 0.375, "maturity": "2029-05-15", "principal": 100}]}}
    assert 6.5 < assumptions._bond_benefit(ir, a["kd"]) < 9.0


def test_ddm_and_monte_carlo(ds, a):
    res = pipeline.run(ds, a)
    dd, mc, d = res["ext"]["ddm"], res["ext"]["mc"], res["dcf"]
    assert dd["tv"] == pytest.approx(dd["dps_t1"] / (dd["ke"] - a["g"]))
    assert dd["price"] < dd["total_payout_price"] < d["price"] * 1.05
    assert dd["table"]["payout"].iloc[-1] == pytest.approx(1 - a["g"] / dd["roe_terminal"])
    assert mc["pct"][5] < mc["pct"][50] < mc["pct"][95]
    assert abs(mc["pct"][50] / d["price"] - 1) < 0.03          # median close to the base case
    assert mc["corr"]["d_wacc"] < 0 < mc["corr"]["d_g"]


def test_precedents(ds, a):
    from valuation import precedents
    res = pipeline.run(ds, a)
    p = res["prec"]
    df = p["deals"]
    assert (abs(df["ev_rev"] - df["ev_usd_bn"] / df["revenue_usd_bn"]) < 1e-9).all()
    assert p["stats"]["core"]["n"] == int(df["core"].sum()) and p["stats"]["core"]["n"] >= 5
    assert not df.loc[df["core"], "growth_pct"].isna().any() and (df.loc[df["core"], "growth_pct"] <= p["cfg"]["core_growth_max_pct"]).all()
    # implied price follows the same bridge as the DCF
    m = p["stats"]["core"]["median"]
    eq = m * ds["hist_ltm"]["revenue"] + a["cash"] + a["st_inv"] + a["lt_inv"] + a["debt_benefit"] + a["tlcf_asset"] - a["debt"] - a["pension"] - a["nci"]
    assert p["prices"]["core"]["median"] == pytest.approx(eq / a["shares"])
    assert sum(precedents.WEIGHTS.values()) == pytest.approx(1)
    assert p["weighted"] == pytest.approx(sum(precedents.WEIGHTS[k] * v for k, v in p["components"].items()))
    assert p["prices"]["core"]["q1"] < p["prices"]["core"]["median"] < p["prices"]["core"]["q3"]


def test_valuation_date_helpers():
    import datetime as dt
    from valuation import precedents
    from valuation.loaders import common
    assert common.roll_days("2026-11-13") == 44 and common.fmt_date("2026-11-05") == "5 Nov 2026"
    with pytest.raises(ValueError):
        common.check_sap_date("2026-09-29")
    with pytest.raises(ValueError):
        common.check_sap_date((dt.date.today() + dt.timedelta(days=1)).isoformat())
    cfg = precedents.load()
    assert len(precedents.deals_frame(cfg, "2026-10-01")) == len(cfg["deals"]) - 1      # PTC/Schneider is announced 5 Oct 2026
    assert len(precedents.deals_frame(cfg, "2026-11-13")) == len(cfg["deals"])


def test_generic_book_reproduces_engine(tmp_path):
    """Any-ticker workbook (SAP template): live formulas equal the engine, scenario selector works, checks pass."""
    import pandas as pd
    from valuation import generic as G, generic_book as GB
    p = {"name": "Test Co", "ticker": "TST", "fin_ccy": "EUR", "q_ccy": "EUR", "fx": 1.0, "price": 50.0, "shares": 100e6,
         "rev0": 1000e6, "growth": [0.10, 0.09, 0.08, 0.07, 0.06], "margin0": 0.20, "margin_target": 0.25, "tax": 0.22,
         "tax_terminal": 0.2993, "tax_wacc": 0.2993, "da_pct": 0.04, "capex_pct": 0.05, "nwc_pct": 0.05, "g": 0.025, "rf": 0.03,
         "beta": 1.1, "erp": 0.05, "kd": 0.045, "cash": 200e6, "lt_inv": 50e6, "debt": 300e6, "nci": 10e6, "mcap_fin": 5000e6,
         "fy0": 2025, "stub": 0.25, "roll_days": 40, "dps0": 1.2, "g_div": 0.06, "sources": {}}
    p = G.norm(p)
    peers = pd.DataFrame({"ticker": list("ABCDE"), "name": list("ABCDE"), "mcap_eur": [1e9] * 5, "ev_sales_ntm": [3, 4, 5, 6, 7.0],
                          "ev_ebit_ntm": [15, 18, 20, 22, 30.0], "pe_ntm": [20, 22, 25, 28, 30.0], "rule40": [20, 25, 30, 35, 40.0],
                          "g_ntm": [10.0] * 5, "ebit_margin": [20.0] * 5})
    s = {"info": {}, "rev_est": {}, "eps_est": {}}
    res = {"inputs": p, "dcf": G.dcf(p), "scenarios": G.scenarios(p), "comps": G.comps(p, s, peers), "peers": peers,
           "grid_wacc_g": G.grid_wacc_g(p), "tornado": G.tornado(p), "mc": G.monte_carlo(p, n=200), "ddm": G.ddm(p),
           "market": {"price": 50.0, "price_date": "2026-11-13", "hi52": 60.0, "lo52": 40.0}, "dcf_band": (45.0, 55.0),
           "meta": {"valuation_date": "2026-11-13"}}
    x = GB.write(res, tmp_path / "TST_Valuation.xlsx")
    ok, msg = GB.verify(x, res)
    assert ok, msg
