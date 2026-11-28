"""Speaker roles for any company, read from the speaker titles in the transcript ("Chairman and CEO, Microsoft").

SAP keeps its hand-checked roster (speakers.yaml with dates, merged-turn repair) through transcripts_txt.call_turns;
every other company uses these generic title rules. Roles: CEO, CFO, ir_host, other_mgmt, analyst, operator."""
from __future__ import annotations

import collections
import re

CEO = re.compile(r"\bCEO\b|Chief Executive", re.I)
CFO = re.compile(r"\bCFO\b|Chief Financial|Finance Director|Group Finance|Chief Accounting", re.I)
IR = re.compile(r"Investor Relations|\bIR\b|Communications|Capital Markets Relations", re.I)
SELL_SIDE = re.compile(r"Analyst|Research|Equit(y|ies)|Securities|Capital Markets|Partners|Brokerage|Bank|Sachs|Morgan|"
                       r"Barclays|Bernstein|Jefferies|UBS|Citi|Evercore|Wells Fargo|Mizuho|Redburn|Exane|Stifel", re.I)
CO_SUFFIX = re.compile(r"\b(inc|corp|corporation|co|company|plc|se|ag|sa|nv|ltd|limited|group|holdings?)\.?$", re.I)


def firm_of(title: str) -> str:
    return title.split(",")[-1].strip() if "," in title else ""


def _norm(name: str) -> str:
    return CO_SUFFIX.sub("", name.lower().replace("&", "and")).strip(" .,")


def company_firm(turns: list[dict]) -> str:
    """The company's own name as written in its executives' titles (most frequent firm of CEO/CFO-titled speakers)."""
    c = collections.Counter(firm_of(t["title_raw"]) for t in turns
                            if (CEO.search(t["title_raw"]) or CFO.search(t["title_raw"])) and firm_of(t["title_raw"]))
    if not c:   # fall back to the first non-operator speakers (prepared remarks are always management)
        c = collections.Counter(firm_of(t["title_raw"]) for t in turns[:6] if t["speaker_raw"] != "Operator" and firm_of(t["title_raw"]))
    return c.most_common(1)[0][0] if c else ""


def tag(turns: list[dict]) -> tuple[list[dict], str]:
    """Add speaker, role and firm to each turn; returns (turns, company firm name)."""
    own = _norm(company_firm(turns))
    for t in turns:
        title, name = t["title_raw"], t["speaker_raw"]
        firm = firm_of(title)
        t["speaker"] = name
        if name == "Operator":
            t["role"], t["firm"] = "operator", ""
            continue
        mine = bool(own) and (_norm(firm) == own or (firm and (own in _norm(firm) or _norm(firm) in own)))
        if not firm and not SELL_SIDE.search(title):
            mine = True                                   # title missing: treat as host side
        if mine:
            t["role"] = "CFO" if CFO.search(title) else "CEO" if CEO.search(title) else "ir_host" if IR.search(title) else "other_mgmt"
            t["firm"] = firm or "Company"
        else:
            t["role"], t["firm"] = "analyst", firm
    return turns, company_firm(turns)


def qa_start(turns: list[dict]) -> int:
    first = next((i for i, t in enumerate(turns) if t["role"] == "analyst"), len(turns))
    return first - 1 if first > 0 and turns[first - 1]["role"] == "operator" else first


def is_press_call(turns: list[dict]) -> bool:
    """A media/press conference rather than an investor call: most questioners are not sell-side analysts."""
    q = [t for t in turns if t["role"] == "analyst"]
    return bool(q) and sum(bool(SELL_SIDE.search(t["title_raw"])) for t in q) / len(q) < 0.5
