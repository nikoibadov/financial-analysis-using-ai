"""python -m earnings.engine SAP.DE --n 12 [--out output/by_ticker] [--snapshot]

Fetches the latest n earnings calls, runs the analysis and writes <TICKER>_earnings_calls.xlsx and a CSV zip.
--snapshot also saves data/earnings_cache/<TICKER>_<n>.json (aggregates only, no transcript text) for the website."""
import argparse
import pathlib

from earnings.engine import analyse, export

SNAP = analyse.PROJECT / "data" / "earnings_cache"


def snapshot_path(ticker: str, n: int) -> pathlib.Path:
    return SNAP / f"{ticker.upper().replace('^', '')}_{n}.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--out", default=str(analyse.PROJECT / "output" / "by_ticker"))
    ap.add_argument("--snapshot", action="store_true")
    a = ap.parse_args()
    r = analyse.run(a.ticker, a.n, progress=print)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = a.ticker.upper().replace(".", "_")
    (out / f"{stem}_earnings_calls.xlsx").write_bytes(export.to_excel(r))
    (out / f"{stem}_earnings_calls_csv.zip").write_bytes(export.to_csv_zip(r))
    print("wrote", out / f"{stem}_earnings_calls.xlsx")
    if a.snapshot:
        SNAP.mkdir(parents=True, exist_ok=True)
        snapshot_path(a.ticker, a.n).write_text(r.to_json())
        print("wrote", snapshot_path(a.ticker, a.n))


if __name__ == "__main__":
    main()
