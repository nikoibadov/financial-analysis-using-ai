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
    _untitled(turns)
    _one_per_call(turns, "CFO")
    return turns, company_firm(turns)


def _untitled(turns: list[dict]) -> None:
    """Speakers without a title ('Speaker 12', or a name with no company): an analyst if they only speak after the
    first sell-side question and ask questions; otherwise management."""
    first_q = next((i for i, t in enumerate(turns) if t["role"] == "analyst"), len(turns))
    untitled = {t["speaker"] for t in turns if not firm_of(t["title_raw"]) and t["speaker"] != "Operator"
                and t["title_raw"] in (t["speaker_raw"], "")}
    for name in untitled:
        idx = [i for i, t in enumerate(turns) if t["speaker"] == name]
        asks = any("?" in turns[i]["text"] for i in idx)
        if (min(idx) >= first_q or name.lower().startswith("speaker")) and asks:
            for i in idx:
                turns[i]["role"], turns[i]["firm"] = "analyst", ""


def _one_per_call(turns: list[dict], role: str, keep_all: re.Pattern | None = None) -> None:
    """Several speakers titled CFO (a divisional 'DX CFO' next to the group CFO): the one who speaks most is the
    company's CFO, the others become other management. Co-CEOs are both kept."""
    words = collections.Counter()
    for t in turns:
        if t["role"] == role:
            words[t["speaker"]] += len(t.get("text", "").split())
    if len(words) < 2:
        return
    main = words.most_common(1)[0][0]
    for t in turns:
        if t["role"] == role and t["speaker"] != main and not (keep_all and keep_all.search(t["title_raw"])):
            t["role"] = "other_mgmt"


NICK = {"steve": "steven", "stephen": "steven", "dan": "daniel", "mike": "michael", "bob": "robert", "rob": "robert",
        "bill": "william", "will": "william", "jim": "james", "jamie": "james", "tom": "thomas", "chris": "christopher",
        "matt": "matthew", "andy": "andrew", "drew": "andrew", "alex": "alexander", "joe": "joseph", "dave": "david",
        "rick": "richard", "rich": "richard", "dick": "richard", "tony": "anthony", "ben": "benjamin", "sam": "samuel",
        "nick": "nicholas", "ed": "edward", "greg": "gregory", "jeff": "jeffrey", "ken": "kenneth", "pat": "patrick",
        "kate": "katherine", "kathy": "katherine", "liz": "elizabeth", "beth": "elizabeth", "jen": "jennifer",
        "charlie": "charles", "chuck": "charles", "fred": "frederick", "frank": "francis", "larry": "lawrence",
        "ron": "ronald", "don": "donald", "doug": "douglas", "phil": "philip", "tim": "timothy", "jon": "jonathan"}


def person_key(name: str) -> str:
    """'Steve Day' and 'Steven Day' -> 'steven day' (first-name variants folded, middle initials dropped)."""
    parts = [p for p in re.findall(r"[a-zà-ÿ'-]+", name.lower()) if len(p) > 1]
    if len(parts) < 2:
        return name.lower()
    return f"{NICK.get(parts[0], parts[0])} {parts[-1]}"


def unify_names(calls: list[dict]) -> None:
    """One spelling per person across all calls (the most frequent one)."""
    seen = collections.defaultdict(collections.Counter)
    for c in calls:
        for t in c["turns"]:
            seen[person_key(t["speaker"])][t["speaker"]] += 1
    best = {k: v.most_common(1)[0][0] for k, v in seen.items()}
    for c in calls:
        for t in c["turns"]:
            t["speaker"] = best[person_key(t["speaker"])]


def qa_start(turns: list[dict]) -> int:
    first = next((i for i, t in enumerate(turns) if t["role"] == "analyst"), len(turns))
    return first - 1 if first > 0 and turns[first - 1]["role"] == "operator" else first


def is_press_call(turns: list[dict]) -> bool:
    """A media/press conference rather than an investor call: most questioners are not sell-side analysts."""
    q = [t for t in turns if t["role"] == "analyst"]
    return bool(q) and sum(bool(SELL_SIDE.search(t["title_raw"])) for t in q) / len(q) < 0.5
