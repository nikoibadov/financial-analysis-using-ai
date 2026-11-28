"""python -m earnings.mirada SAP.DE --n 12 [--out output/mirada] [--snapshot]

Fetches the latest n earnings calls, runs the Mirada analysis and writes <TICKER>_mirada.xlsx and a CSV zip.
--snapshot also saves data/earnings_cache/<TICKER>_<n>.json (aggregates only, no transcript text) for the website."""
import argparse
import pathlib

from earnings.mirada import analyse, export

SNAP = analyse.PROJECT / "data" / "earnings_cache"


def snapshot_path(ticker: str, n: int) -> pathlib.Path:
    return SNAP / f"{ticker.upper().replace('^', '')}_{n}.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--out", default=str(analyse.PROJECT / "output" / "mirada"))
    ap.add_argument("--snapshot", action="store_true")
    a = ap.parse_args()
    r = analyse.run(a.ticker, a.n, progress=print)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = a.ticker.upper().replace(".", "_")
    (out / f"{stem}_mirada.xlsx").write_bytes(export.to_excel(r))
    (out / f"{stem}_mirada_csv.zip").write_bytes(export.to_csv_zip(r))
    print("wrote", out / f"{stem}_mirada.xlsx")
    if a.snapshot:
        SNAP.mkdir(parents=True, exist_ok=True)
        snapshot_path(a.ticker, a.n).write_text(r.to_json())
        print("wrote", snapshot_path(a.ticker, a.n))


if __name__ == "__main__":
    main()
