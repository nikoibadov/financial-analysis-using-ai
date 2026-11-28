"""Deterministic parsing of raw StockAnalysis/Quartr transcript HTML into speaker turns."""
import re, datetime, pathlib, pandas as pd, yaml
from bs4 import BeautifulSoup

END_MARK = {"Data Source:", "Speakers", "Report a data error"}
TERM = re.compile(r"[.?!:;,\"')\]]$")

def _lines(path):
    s = BeautifulSoup(pathlib.Path(path).read_text(encoding="utf-8"), "lxml")
    for t in s(["script", "style", "nav", "header", "footer"]): t.decompose()
    x = s.get_text("\n", strip=True).split("\n")
    title = next(l for l in x if l.startswith("Earnings Call:"))
    date = datetime.datetime.strptime(x[x.index(title) + 1], "%b %d, %Y").date()
    i = x.index("Download Transcript"); x = x[i + 1:]
    end = next(n for n, l in enumerate(x) if l == "Data Source:")
    return title, date, x[:end]

def _is_name(l):
    return (not TERM.search(l)) and 1 <= len(l.split()) <= 5 and re.match(r"^[A-ZÄÖÜ][\w.'’\- ]+$", l) is not None

def _is_role(l):
    return (not re.search(r"[.?!]$", l)) and ("," in l) and len(l) < 140

def split_turns(lines):
    heads = []
    for n in range(len(lines) - 1):
        l, r = lines[n], lines[n + 1]
        if l == "Operator" and (n == 0 or not _is_role(r)):
            heads.append((n, l, "Operator", n + 1))
        elif _is_name(l) and _is_role(r) and l != "Operator":
            heads.append((n, l, r, n + 2))
    turns = []
    for k, (n, name, role, start) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        text = " ".join(lines[start:end]).strip()
        if text: turns.append(dict(speaker_raw=name, title_raw=role, text=text))
    return turns

def turns_from_dom(path, para_sep=" "):
    """Speaker turns read from the page structure (one bordered block per turn: bold name, italic title,
    <p> paragraphs). Replaces the line-based heuristic, which missed headers with very long titles
    (Scott Russell, 2021Q3), titles ending in a period ("... Group Inc.") and short operator interjections.
    Text inside a paragraph is joined exactly as before, so unaffected turns are byte-identical."""
    s = BeautifulSoup(pathlib.Path(path).read_text(encoding="utf-8"), "lxml")
    box = s.find("div", class_="space-y-6")
    out = []
    for blk in [k for k in box.children if getattr(k, "name", None) == "div"]:
        name = blk.find("div", class_="font-bold"); ttl = blk.find("div", class_="italic")
        paras = [" ".join(p.get_text("\n", strip=True).split("\n")) for p in blk.find_all("p")]
        paras = [x for x in paras if x.strip()]
        sent = blk.find("span", attrs={"data-start-sec": True})
        if not name or not paras: continue
        nm = name.get_text(strip=True)
        out.append(dict(speaker_raw=nm, title_raw=ttl.get_text(strip=True) if ttl else nm,
                        text=para_sep.join(paras), start=float(sent["data-start-sec"]) if sent else None))
    return out

def build_corpus(raw_dir="data/raw/stockanalysis", speakers_yaml="speakers.yaml"):
    cfg = yaml.safe_load(open(speakers_yaml))
    rows = []
    for f in sorted(pathlib.Path(raw_dir).glob("*.html")):
        q = f.stem; title, date, lines = _lines(f)
        turns = turns_from_dom(f)
        for t in turns: t.pop("start", None)
        turns = split_merged_cfo(turns, cfg)
        # role tagging
        for t in turns:
            t["speaker"] = cfg["aliases"].get(t["speaker_raw"], t["speaker_raw"])
            t["role"] = tag_role(t, cfg, date)
        # section: Q&A starts at first analyst turn
        first_an = next((i for i, t in enumerate(turns) if t["role"] == "analyst"), len(turns))
        qa_start = first_an
        if qa_start > 0 and turns[qa_start - 1]["role"] == "operator": qa_start -= 1
        for i, t in enumerate(turns):
            t.update(quarter=q, call_date=date.isoformat(), turn_id=f"{q}-{i:03d}",
                     section="qa" if i >= qa_start else "prepared", words=len(t["text"].split()))
        rows += turns
    return pd.DataFrame(rows)

def tag_role(t, cfg, date):
    n = t["speaker"]
    if n == "Operator": return "operator"
    for r in cfg["executives"]:
        if r["name"] == n:
            s = datetime.date.fromisoformat(r["start"]); e = datetime.date.fromisoformat(r["end"]) if r.get("end") else datetime.date.max
            if s <= date <= e: return r["role"]
    ttl = t["title_raw"]
    if re.search(r"Investor Relations|Communications Officer", ttl): return "ir_host"
    if re.search(r"\bSAP\b", ttl): return "other_mgmt"
    return "analyst"


HANDOFF = re.compile(r"(over to you|hand (?:it )?over to you|pass (?:it )?over to you|to you),? (Dominik|Luka)[.!]?\s+", re.I)

def split_merged_cfo(turns, cfg):
    """Quartr sometimes merges the CFO's prepared remarks into the CEO turn (no new speaker header).
    If a call has no CFO turn before the first analyst, split the long CEO turn at the 'over to you, <CFO>' handoff."""
    cfo_names = [r["name"] for r in cfg["executives"] if r["role"] == "CFO"]
    first_op = next((i for i, t in enumerate(turns) if i > 0 and t["speaker_raw"] == "Operator"), len(turns))
    pre = turns[:first_op]
    if any(t["speaker_raw"] in cfo_names for t in pre): return turns
    for i, t in enumerate(pre):
        if t["speaker_raw"] == "Christian Klein":
            ms = list(HANDOFF.finditer(t["text"]))
            if ms and len(t["text"]) - ms[-1].end() > 1000:
                m = ms[-1]; cfo = "Dominik Asam" if m.group(2).lower().startswith("dom") else "Luka Mucic"
                a = dict(t, text=t["text"][:m.end()].strip(), split_flag="")
                b = dict(speaker_raw=cfo, title_raw="CFO, SAP", text=t["text"][m.end():].strip(), split_flag="split_from_merged_ceo_turn")
                return turns[:i] + [a, b] + turns[i + 1:]
    return turns


def chunk_text(text, max_words=250):
    sents = re.split(r"(?<=[.!?])\s+", text)
    out, cur, n = [], [], 0
    for s_ in sents:
        w = len(s_.split())
        if cur and n + w > max_words:
            out.append(" ".join(cur)); cur, n = [], 0
        cur.append(s_); n += w
    if cur: out.append(" ".join(cur))
    # merge a tiny tail into previous chunk
    if len(out) > 1 and len(out[-1].split()) < 40:
        tail = out.pop(); out[-1] += " " + tail
    return out

def build_passages(d, min_words=25):
    """Management passages (CEO/CFO/other_mgmt) <=250 words, each linked to the preceding analyst question."""
    rows = []
    for q, g in d.groupby("quarter", sort=True):
        last_q = None
        for _, t in g.iterrows():
            if t.role == "analyst": last_q = t.turn_id
            if t.role in ("CEO", "CFO", "other_mgmt") and t.words >= min_words:
                for k, c in enumerate(chunk_text(t.text)):
                    rows.append(dict(passage_id=f"{t.turn_id}-{k}", turn_id=t.turn_id, quarter=q, call_date=t.call_date,
                        speaker=t.speaker, role=t.role, section=t.section, words=len(c.split()),
                        question_turn_id=last_q if t.section == "qa" else "", text=c))
    return pd.DataFrame(rows)
