"""Find and download earnings-call transcripts for any listed company from StockAnalysis (Quartr transcripts).

StockAnalysis has no API: the transcript index page of a company lists every event, and each earnings call is
labelled "Earnings Call: Qn YYYY". Pages are cached on disk, requests are throttled (1 s), and a press/media
version of a call is skipped in favour of the investor call.
"""
from __future__ import annotations

import pathlib
import re
import time

import requests
from bs4 import BeautifulSoup

SA = "https://stockanalysis.com"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/130.0 Safari/537.36"}
# Yahoo Finance suffix -> StockAnalysis exchange code (no suffix = US listing)
EXCH = {"DE": "etr", "F": "fra", "PA": "epa", "AS": "ams", "L": "lon", "MI": "bit", "MC": "bme", "SW": "swx",
        "ST": "sto", "CO": "cph", "HE": "hel", "OL": "osl", "BR": "ebr", "LS": "elis", "TO": "tsx", "T": "tyo",
        "HK": "hkg", "AX": "asx", "KS": "krx", "TW": "tpe", "VI": "vie", "IR": "ise"}
# Yahoo Finance suffix -> benchmark index for the call-day reaction
INDEX = {"DE": "^GDAXI", "F": "^GDAXI", "PA": "^FCHI", "AS": "^AEX", "L": "^FTSE", "MI": "FTSEMIB.MI", "MC": "^IBEX",
         "SW": "^SSMI", "ST": "^OMX", "T": "^N225", "HK": "^HSI", "AX": "^AXJO", "TO": "^GSPTSE", "KS": "^KS11"}
SKIP = re.compile(r"media|press|preliminary|pre-close|dept", re.I)
CACHE = pathlib.Path(__file__).resolve().parents[2] / "data" / "mirada_cache"


def split(ticker: str) -> tuple[str, str]:
    t = ticker.strip().upper()
    return (t.rsplit(".", 1)[0], t.rsplit(".", 1)[1]) if "." in t else (t, "")


def index_url(ticker: str) -> str:
    sym, suf = split(ticker)
    if not suf:
        return f"{SA}/stocks/{sym.lower()}/transcripts/"
    if suf not in EXCH:
        raise ValueError(f"Exchange suffix .{suf} is not mapped to StockAnalysis yet (known: {', '.join(sorted(EXCH))})")
    return f"{SA}/quote/{EXCH[suf]}/{sym}/transcripts/"


def benchmark(ticker: str) -> str:
    return INDEX.get(split(ticker)[1], "^GSPC")


def _get(url: str, dest: pathlib.Path, max_age_days: float | None = None) -> str:
    if dest.exists() and (max_age_days is None or time.time() - dest.stat().st_mtime < max_age_days * 86400):
        return dest.read_text(encoding="utf-8")
    r = requests.get(url, headers=UA, timeout=30)
    if r.status_code == 403:
        raise PermissionError("StockAnalysis refused the request (403); it blocks some servers. Use a saved snapshot.")
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)                         # the pages are UTF-8; r.text may guess Latin-1
    time.sleep(1)
    return r.content.decode("utf-8", errors="replace")


def list_calls(ticker: str, cache: pathlib.Path = CACHE) -> list[dict]:
    """All earnings calls on the index page, newest first: [{quarter: '2026Q3', label, slug, url}]."""
    html = _get(index_url(ticker), cache / ticker.upper() / "index.html", max_age_days=1)
    soup = BeautifulSoup(html, "lxml")
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        txt = a.get_text(" ", strip=True)
        m = re.match(r"Earnings Call:\s*Q([1-4])\s+(\d{4})", txt)
        if not m or "/transcripts/" not in a["href"] or a["href"] in seen:
            continue
        seen.add(a["href"])
        slug = a["href"].rstrip("/").rsplit("/", 1)[-1]
        out.append(dict(quarter=f"{m.group(2)}Q{m.group(1)}", label=txt, slug=slug, url=SA + a["href"]))
    best = {}
    for c in out:                                         # one call per quarter: drop media/press versions
        if SKIP.search(c["slug"]) and any(not SKIP.search(o["slug"]) for o in out if o["quarter"] == c["quarter"]):
            continue
        cur = best.get(c["quarter"])
        if cur is None or ("investor-call" in c["slug"] and "investor-call" not in cur["slug"]):
            best[c["quarter"]] = c
    return sorted(best.values(), key=lambda c: c["quarter"], reverse=True)


def get_call(ticker: str, call: dict, cache: pathlib.Path = CACHE) -> pathlib.Path:
    """Download one transcript page (cached forever: a published transcript does not change)."""
    dest = cache / ticker.upper() / f"{call['quarter']}_{call['slug']}.html"
    _get(call["url"], dest)
    return dest
