"""Where everything lives in the monorepo, and one call that puts every project package on sys.path."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COMMON = REPO / "common"
COMMON_DATA = COMMON / "data"
EQUITY_REPORT = REPO / "projects" / "01_equity_report"
VALUATION = REPO / "projects" / "02_company_valuation"
EARNINGS = REPO / "projects" / "03_earnings_calls"
PROJECTS = (EQUITY_REPORT, VALUATION, EARNINGS)


def setup() -> None:
    """Make `eqr`, `valuation`, `earnings` and `fa_common` importable (idempotent)."""
    for p in (COMMON, *PROJECTS):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
