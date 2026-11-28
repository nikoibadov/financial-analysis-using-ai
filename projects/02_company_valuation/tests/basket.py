"""Regression basket for the any-ticker model (needs internet; not part of the offline pytest run).

    .venv/bin/python tests/basket.py [--out output/basket] [TICKER ...]

For every ticker: run the engine, write the SAP-template workbook, recalculate it and compare with the engine
(WACC, EV, equity, DCF, DDM, checks sheet, Bear/Bull selector, reverse-DCF margin). Companies the FCFF model does
not fit must be refused. Writes basket_report.md and exits non-zero if anything fails."""
from __future__ import annotations

import argparse
import math
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from valuation import generic as G  # noqa: E402
from valuation import generic_book as GB  # noqa: E402

# (ticker, what it exercises)
BASKET = [
    ("AAPL", "USD, September year-end, large buybacks, negative working capital"),
    ("MSFT", "USD, June year-end: part-year stub"),
    ("NVDA", "USD, January year-end, very high growth"),
    ("AMZN", "USD, no dividend: DDM sheet dropped"),
    ("GOOGL", "USD, several share classes"),
    ("SAP.DE", "EUR, Bundesbank risk-free rate; benchmark against the SAP case model"),
    ("ASML.AS", "EUR, Amsterdam listing"),
    ("NESN.SW", "CHF: no automatic risk-free source"),
    ("SHEL.L", "London quote in pence, reports in USD"),
    ("7974.T", "JPY, March year-end, cash-rich"),
    ("TSM", "US ADR of a company reporting in TWD"),
    ("005930.KS", "KRW, large numbers"),
]
REFUSE = [("JPM", "bank"), ("ALV.DE", "insurer"), ("O", "REIT"), ("RIVN", "loss-making"), ("7203.T", "financing arm")]
PEERS = ["MSFT", "GOOGL", "ORCL", "SAP.DE", "ASML.AS", "7974.T", "SHEL.L"]


def one(ticker: str, out: Path) -> dict:
    t0 = time.time()
    res = G.run(ticker, peer_tickers=[x for x in PEERS if x != ticker])
    p, d = res["inputs"], res["dcf"]
    x = GB.write(res, out / f"{GB._tag(p)}_Valuation.xlsx", out)
    ok, msg = GB.verify(x, res)
    rv = res["reverse"]
    finite = all(math.isfinite(float(v)) for v in (d["price"], d["wacc"], d["ev"], d["tv_share"]))
    sane = d["price"] > 0 and 0.03 < d["wacc"] < 0.20 and 0 < p["stub"] <= 1 and p["shares"] > 0 and 0 <= p["roll_days"] < 200
    import openpyxl
    sheets = [w.title for w in openpyxl.load_workbook(x, read_only=True).worksheets]
    return {"ticker": ticker, "ok": bool(ok and finite and sane), "verify": ok, "sane": bool(finite and sane), "msg": msg,
            "ccy": f"{p['fin_ccy']}/{p['q_ccy']}", "fy0": p.get("fy0_date"), "bs": p.get("bs_date"), "stub": p["stub"],
            "wacc": d["wacc"], "tax": p["tax"], "tax_t": p["tax_terminal"], "nwc": p["nwc_pct"], "margin": p["margin0"],
            "dcf": d["price"], "price": p["price"], "upside": d["upside"], "tv": d["tv_share"],
            "imp_margin": rv["margin_target"]["implied"], "imp_wacc": rv["wacc"]["implied"],
            "ddm": "DDM" in sheets, "comps": "Comps" in sheets, "n_sheets": len(sheets), "secs": time.time() - t0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tickers", nargs="*")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "output" / "basket"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, fails = [], []
    todo = [(t, "") for t in a.tickers] if a.tickers else BASKET
    for t, why in todo:
        try:
            r = one(t, out)
            r["why"] = why
        except Exception as e:  # noqa: BLE001
            r = {"ticker": t, "ok": False, "why": why, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()}
        rows.append(r)
        if not r["ok"]:
            fails.append(t)
        print(f"{'OK  ' if r['ok'] else 'FAIL'} {t:10s} " + (r.get("error") or f"DCF {r['dcf']:,.2f} vs {r['price']:,.2f} ({r['upside'] * 100:+.0f}%), "
              f"WACC {r['wacc'] * 100:.2f}%, stub {r['stub']:.2f}, {r['n_sheets']} sheets, {r['secs']:.0f}s"), flush=True)
        if not r["ok"] and r.get("msg"):
            print(r["msg"])
    refused = []
    if not a.tickers:
        for t, kind in REFUSE:
            try:
                G.run(t, extras=False)  # must raise
                refused.append((t, kind, False, "ran, but should have been refused"))
                fails.append(t)
            except G.ModelNotApplicable as e:
                refused.append((t, kind, True, str(e).split(": ", 1)[-1][:90]))
            except Exception as e:  # noqa: BLE001
                refused.append((t, kind, False, f"{type(e).__name__}: {e}"))
                fails.append(t)
            print(f"{'OK  ' if refused[-1][2] else 'FAIL'} {t:10s} refuse ({kind}): {refused[-1][3]}", flush=True)
    pc = lambda v: "n/a" if v is None else f"{v * 100:.1f}%"  # noqa: E731
    md = [f"# Any-ticker model: regression basket ({G.TODAY})", "",
          f"{sum(r['ok'] for r in rows)} of {len(rows)} companies pass (engine runs, workbook recalculates to the engine, values in a sane range); "
          f"{sum(x[2] for x in refused)} of {len(refused)} unsuitable companies are refused.", "",
          "| Ticker | Result | Currency (reports/quote) | Base year end | Balance sheet | Stub | WACC | Tax eff. / stat. | NWC | DCF | Price | Upside | TV share | Price implies margin (base) | Price implies WACC | DDM | Comps |",
          "|---|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---|---|"]
    for r in rows:
        if "error" in r:
            md.append(f"| {r['ticker']} | **FAIL** {r['error'][:80]} | | | | | | | | | | | | | | | |")
            continue
        md.append(f"| {r['ticker']} | {'pass' if r['ok'] else '**FAIL**'} | {r['ccy']} | {r['fy0']} | {r['bs']} | {r['stub']:.2f} | {pc(r['wacc'])} | "
                  f"{pc(r['tax'])} / {pc(r['tax_t'])} | {pc(r['nwc'])} | {r['dcf']:,.2f} | {r['price']:,.2f} | {r['upside'] * 100:+.0f}% | {pc(r['tv'])} | "
                  f"{pc(r['imp_margin'])} ({pc(r['margin'])}) | {pc(r['imp_wacc'])} | {'yes' if r['ddm'] else 'no'} | {'yes' if r['comps'] else 'no'} |")
    md += ["", "What each company exercises:", ""] + [f"- **{t}**: {w}" for t, w in BASKET if not a.tickers]
    if refused:
        md += ["", "| Refused | Kind | Result | Reason given |", "|---|---|---|---|"] + [f"| {t} | {k} | {'pass' if ok else '**FAIL**'} | {m} |" for t, k, ok, m in refused]
    (out / "basket_report.md").write_text("\n".join(md) + "\n")
    print(f"\nreport: {out / 'basket_report.md'}; failures: {fails or 'none'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
