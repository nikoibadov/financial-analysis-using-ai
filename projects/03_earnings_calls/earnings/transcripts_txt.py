"""Turn the raw StockAnalysis/Quartr transcript HTML into readable, speaker-labelled .txt files.

Output: transcripts/html/<Q>.html (copies of the raw files) and transcripts/txt/<Q>.txt,
plus transcripts/txt/00_INDEX.txt (who spoke in which call). Uses the same speaker and
role rules as the analysis (earnings/parse.py + speakers.yaml), and keeps paragraphs.
"""
import re, shutil, pathlib, textwrap, collections
import pandas as pd, yaml
from earnings.parse import _lines, split_merged_cfo, tag_role, turns_from_dom

# Same person written two ways in the source transcripts
NAME_FIX = {
    "Ben Castillo": "Ben Castillo-Bernaus",
    "Charlie Brennan": "Charles Brennan",
    "Fredrick Boulan": "Frederic Boulan",
    "Balajee Tirupati": "Balaji Tirupati",
    "Mark L Moerdler": "Mark Moerdler",
    "Mohammed Essaji Moawalla": "Mohammed Moawalla",
}
# Firm name variants -> one name (checked in order, first match wins)
FIRM_FIX = [
    (r"Morgan Stanley", "Morgan Stanley"), (r"Citizens", "Citizens JMP"), (r"Citi", "Citi"), (r"BNP|Exane", "BNP Paribas Exane"),
    (r"Jefferies", "Jefferies"), (r"Bank of America|BofA", "Bank of America"),
    (r"KeyBanc|KeyCorp", "KeyBanc Capital Markets"), (r"Barclays", "Barclays"),
    (r"Deutsche Bank", "Deutsche Bank"), (r"Evercore", "Evercore ISI"), (r"Bernstein", "Bernstein"),
    (r"UBS", "UBS"), (r"Wells Fargo", "Wells Fargo"), (r"Goldman", "Goldman Sachs"),
    (r"J\.?P\.? ?Morgan", "JPMorgan"), (r"Credit Suisse", "Credit Suisse"), (r"Stifel", "Stifel"),
    (r"JMP", "JMP Securities"),
]
ROLE_LABEL = {"CEO": "CEO", "CFO": "CFO", "ir_host": "Investor Relations",
              "other_mgmt": "SAP management", "operator": "Operator", "analyst": "Analyst"}


def _firm(title):
    org = title.split(",")[-1].strip()
    for pat, name in FIRM_FIX:
        if re.search(pat, org): return name
    return org


def _turns_from_dom(path):
    """Same turns as the analysis corpus (parse.turns_from_dom), but paragraphs kept on separate lines
    and stray spaces before punctuation removed for reading."""
    out = turns_from_dom(path, para_sep="\n")
    for t in out: t["text"] = re.sub(r"[ \t]+([.,?!])", r"\1", t["text"])
    return out


def _clock(sec):
    if sec is None: return "--:--"
    sec = int(sec); return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def _wrap(text, indent="    ", width=100):
    paras = [p.strip() for p in text.split("\n") if p.strip()]
    return "\n\n".join(textwrap.fill(p, width=width, initial_indent=indent, subsequent_indent=indent) for p in paras)


def call_turns(f, cfg):
    """One call -> (title, date, turns, qa_start). Turns carry speaker (unified spelling), role, firm,
    title_raw, text (paragraphs on separate lines) and start (seconds); qa_start = index of the first Q&A turn."""
    title, date, lines = _lines(f)
    turns = split_merged_cfo(_turns_from_dom(f), cfg)
    for t in turns:
        nm = cfg["aliases"].get(t["speaker_raw"], t["speaker_raw"])
        t["speaker"] = NAME_FIX.get(nm, nm)
        t["role"] = tag_role(t, cfg, date)
        t["firm"] = _firm(t["title_raw"]) if t["role"] == "analyst" else "SAP"
    first_an = next((i for i, t in enumerate(turns) if t["role"] == "analyst"), len(turns))
    qa_start = first_an - 1 if first_an > 0 and turns[first_an - 1]["role"] == "operator" else first_an
    return title, date, turns, qa_start


def build(raw_dir="data/raw/stockanalysis", out_dir="transcripts", speakers_yaml="speakers.yaml",
          sources_csv="sources.csv"):
    cfg = yaml.safe_load(open(speakers_yaml))
    src = pd.read_csv(sources_csv).set_index("quarter") if pathlib.Path(sources_csv).exists() else None
    html_dir, txt_dir = pathlib.Path(out_dir, "html"), pathlib.Path(out_dir, "txt")
    html_dir.mkdir(parents=True, exist_ok=True); txt_dir.mkdir(parents=True, exist_ok=True)
    index_rows = []

    for f in sorted(pathlib.Path(raw_dir).glob("*.html")):
        q = f.stem
        shutil.copy2(f, html_dir / f.name)
        title, date, turns, qa_start = call_turns(f, cfg)

        # participants, in order of first appearance
        mgmt, analysts = collections.OrderedDict(), collections.OrderedDict()
        for t in turns:
            if t["role"] == "operator": continue
            words = len(t["text"].split())
            book = analysts if t["role"] == "analyst" else mgmt
            key = t["speaker"]
            if key not in book:
                book[key] = dict(label=t["firm"] if t["role"] == "analyst" else ROLE_LABEL[t["role"]],
                                 title=t["title_raw"], turns=0, words=0)
            book[key]["turns"] += 1; book[key]["words"] += words

        L = []
        L.append("=" * 100)
        L.append(f"SAP SE  |  {title.replace('Earnings Call:', 'Earnings Call').strip()}  |  {date:%d %B %Y}")
        L.append("=" * 100)
        if src is not None and q in src.index:
            L.append(f"Source: {src.loc[q, 'url']}  (StockAnalysis.com, transcript by Quartr; retrieved {src.loc[q, 'retrieved']})")
        L.append("Speaker roles: CEO/CFO assigned from SAP's executive roster by call date; prepared remarks end")
        L.append("where the operator opens the Q&A. Name spellings unified across calls (see 00_INDEX.txt).")
        L.append("")
        L.append("PARTICIPANTS")
        L.append("-" * 100)
        L.append("SAP")
        for n, v in mgmt.items():
            L.append(f"  {n:<28} {v['label']:<20} {v['turns']:>3} turns {v['words']:>6} words   ({v['title']})")
        L.append(f"Analysts ({len(analysts)})")
        for n, v in analysts.items():
            L.append(f"  {n:<28} {v['label']:<26} {v['turns']:>3} turns {v['words']:>6} words")
        L.append("")

        qn = 0; last_q = None
        for i, t in enumerate(turns):
            if i == 0:
                L += ["", "#" * 100, "PART 1 - PREPARED REMARKS", "#" * 100, ""]
            if i == qa_start:
                L += ["", "#" * 100, "PART 2 - QUESTIONS AND ANSWERS", "#" * 100, ""]
            who = f"{t['speaker']} ({t['firm']})" if t["role"] == "analyst" else \
                  ("Operator" if t["role"] == "operator" else f"{t['speaker']} ({ROLE_LABEL[t['role']]})")
            tag = ""
            if t["role"] == "analyst":
                if t["speaker"] != last_q:
                    qn += 1; last_q = t["speaker"]
                    L += ["", f"---------- Question {qn}: {t['speaker']}, {t['firm']} " + "-" * max(0, 60 - len(t['speaker']) - len(t['firm']))]
                tag = "  [QUESTION]"
            elif i >= qa_start and t["role"] in ("CEO", "CFO", "other_mgmt", "ir_host") and qn:
                tag = f"  [ANSWER to Q{qn}]" if t["role"] != "ir_host" else ""
            if t.get("split_flag"):
                tag += "  [note: the source merged this into the CEO's turn; split at the hand-over]"
            L.append(f"[{i:03d}] [{_clock(t.get('start'))}] {who.upper() if t['role'] in ('CEO', 'CFO') else who}{tag}")
            L.append(_wrap(t["text"]))
            L.append("")
            index_rows.append(dict(quarter=q, call_date=date.isoformat(), turn=i, speaker=t["speaker"],
                                   role=ROLE_LABEL[t["role"]], firm=t["firm"],
                                   section="Q&A" if i >= qa_start else "Prepared",
                                   words=len(t["text"].split())))
        L.append("=" * 100); L.append("END OF TRANSCRIPT")
        (txt_dir / f"{q}.txt").write_text("\n".join(L) + "\n")

    idx = pd.DataFrame(index_rows)
    idx.to_csv(txt_dir / "00_turns_by_speaker.csv", index=False)
    _write_index(idx, txt_dir / "00_INDEX.txt")
    return idx


def _write_index(idx, path):
    L = ["SAP EARNINGS CALLS - WHO SPOKE WHEN", "=" * 100, ""]
    L.append(f"{len(idx.quarter.unique())} calls, {idx.quarter.min()} to {idx.quarter.max()}. One .txt per call; turn numbers")
    L.append("[000] match the order in the original HTML; [mm:ss] is when the turn starts in the call audio. 00_turns_by_speaker.csv has one row per turn.")
    L.append("")
    L.append("PER CALL (date, CEO / CFO, words spoken by each, number of analysts, analyst questions)")
    L.append("-" * 100)
    for q, g in idx.groupby("quarter"):
        ceo = g[g.role == "CEO"]; cfo = g[g.role == "CFO"]
        L.append(f"{q}  {g.call_date.iloc[0]}  CEO {ceo.speaker.iloc[0] if len(ceo) else '-':<16} {ceo.words.sum():>6} w   "
                 f"CFO {cfo.speaker.iloc[0] if len(cfo) else '-':<14} {cfo.words.sum():>6} w   "
                 f"analysts {g[g.role == 'Analyst'].speaker.nunique():>2}  questions {((g.role == 'Analyst') & (g.speaker != g.speaker.shift())).sum():>2}   "
                 f"other SAP: {', '.join(sorted(set(g[g.role == 'SAP management'].speaker))) or '-'}")
    L += ["", "SAP PEOPLE", "-" * 100]
    for (n, r), g in idx[idx.firm == "SAP"].groupby(["speaker", "role"]):
        if r == "Operator": continue
        L.append(f"  {n:<26} {r:<20} calls {g.quarter.min()}-{g.quarter.max()} ({g.quarter.nunique()})  turns {len(g):>4}  words {g.words.sum():>7}")
    L += ["", "ANALYSTS (calls attended, firm(s))", "-" * 100]
    a = idx[idx.role == "Analyst"].groupby("speaker").agg(calls=("quarter", "nunique"), first=("quarter", "min"),
                                                       last=("quarter", "max"), firms=("firm", lambda s: " -> ".join(dict.fromkeys(s))))
    for n, r in a.sort_values("calls", ascending=False).iterrows():
        L.append(f"  {n:<26} {r.calls:>2} calls  {r['first']}-{r['last']}   {r.firms}")
    L += ["", "NAME SPELLINGS UNIFIED", "-" * 100] + [f"  {k}  ->  {v}" for k, v in NAME_FIX.items()]
    pathlib.Path(path).write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    i = build(); print(len(i), "turns written")
