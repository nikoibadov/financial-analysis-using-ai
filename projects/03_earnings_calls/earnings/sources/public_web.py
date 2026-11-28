"""Fetch SAP quarterly earnings-call transcripts from StockAnalysis (single consistent public source)."""
import csv, hashlib, re, time, datetime, pathlib, requests
BASE = "https://stockanalysis.com/quote/etr/SAP/transcripts/"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh)"}
# (fiscal quarter, url slug) from the source's transcript index; Q1 2021 .. Q3 2026.
# Q4 2020 is excluded: the only Q4-2020 item on the source is the annual PRESS conference (journalist Q&A), see gaps_log.md.
# Q4 2021 uses the investor call page, not the press conference page (11712-q4-2021).
CALLS = [("2021Q1","1178-q1-2021"),("2021Q2","2173-q2-2021"),("2021Q3","1958-q3-2021"),
 ("2021Q4","13881-q4-2021-investor-call"),("2022Q1","19337-q1-2022"),("2022Q2","19338-q2-2022"),("2022Q3","19339-q3-2022"),
 ("2022Q4","36098-q4-2022"),("2023Q1","46784-q1-2023"),("2023Q2","50406-q2-2023"),("2023Q3","64525-q3-2023"),
 ("2023Q4","85896-q4-2023"),("2024Q1","161371-q1-2024"),("2024Q2","174790-q2-2024"),("2024Q3","199611-q3-2024"),
 ("2024Q4","239824-q4-2024"),("2025Q1","295807-q1-2025"),("2025Q2","309521-q2-2025"),("2025Q3","339072-q3-2025"),
 ("2025Q4","539938-q4-2025"),("2026Q1","403250-q1-2026"),("2026Q2","546397-q2-2026"),("2026Q3","655346-q3-2026")]

def fetch(raw_dir="data/raw/stockanalysis", manifest="sources.csv"):
    raw = pathlib.Path(raw_dir); raw.mkdir(parents=True, exist_ok=True)
    rows = []
    for q, slug in CALLS:
        url = f"{BASE}{slug}/"; f = raw / f"{q}.html"
        if not f.exists():
            r = requests.get(url, headers=UA, timeout=30); r.raise_for_status()
            f.write_bytes(r.content); time.sleep(1)
        b = f.read_bytes()
        rows.append(dict(quarter=q, url=url, file=str(f), sha256=hashlib.sha256(b).hexdigest()[:16],
                         bytes=len(b), retrieved=datetime.date.today().isoformat()))
    with open(manifest, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return rows
