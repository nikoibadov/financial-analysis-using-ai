import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]          # projects/01_equity_report (data/, output/)
REPO = Path(__file__).resolve().parents[3]          # monorepo root (.env lives here)


def _load_env(path: Path = REPO / ".env") -> None:
    """KEY=value lines from .env (never committed) into os.environ, without overriding real environment variables."""
    import os
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()
CACHE_DIR = ROOT / "data" / "cache"
CACHE_TTL_HOURS = 24
MARKET_INDEX = "^GSPC"
DJIA = "^DJI"
