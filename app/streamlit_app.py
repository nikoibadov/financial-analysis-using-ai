"""Financial Analysis using AI - one Streamlit app for the three AIFA Group 5 assignments.

The router only picks the mode; each assignment's page lives in app/views/ and its engine in projects/<nn_name>/."""
import importlib
import os
import sys
from pathlib import Path

import streamlit as st

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "common"))
from fa_common import paths  # noqa: E402

paths.setup()
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:  # Streamlit Cloud: keys live in app Secrets, never in the repo
    for k in ("ANTHROPIC_API_KEY", "SEC_USER_AGENT", "FINNHUB_API_KEY", "FMP_API_KEY"):
        if k in st.secrets:
            os.environ[k] = st.secrets[k]
except Exception:
    pass

# Streamlit only reloads files next to this script. After a code update (git pull on Streamlit Cloud) the old engine
# modules would stay in memory while templates are read fresh from disk, so drop a package when its code changed.
PACKAGES = {"eqr": paths.EQUITY_REPORT / "eqr", "valuation": paths.VALUATION / "valuation",
            "earnings": paths.EARNINGS / "earnings", "fa_common": paths.COMMON / "fa_common", "views": Path(__file__).parent / "views"}


@st.cache_resource
def _code_stamps() -> dict:
    return {}          # one dict per server process, shared by every session


_stamps = _code_stamps()
for _pkg, _dir in PACKAGES.items():
    _stamp = max((p.stat().st_mtime for p in _dir.rglob("*.py")), default=0)
    if _pkg in sys.modules and _stamps.get(_pkg) not in (None, _stamp):
        for _m in [m for m in sys.modules if m == _pkg or m.startswith(_pkg + ".")]:
            del sys.modules[_m]
    _stamps[_pkg] = _stamp
importlib.invalidate_caches()

st.set_page_config(page_title="Financial Analysis using AI · AIFA Group 5", page_icon=":material/monitoring:", layout="wide")

MODES = {"Equity Report": "views.equity_report", "Company Valuation": "views.company_valuation",
         "Earnings Calls": "views.earnings_calls"}
_, _mid, _ = st.columns([1, 3, 1])
with _mid:
    mode = st.segmented_control("Mode", list(MODES), default="Equity Report", key="mode",
                                label_visibility="collapsed", width="stretch")
view = importlib.import_module(MODES[mode or "Equity Report"])
view.render()
