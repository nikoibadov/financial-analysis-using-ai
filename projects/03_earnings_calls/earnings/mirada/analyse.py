"""Mirada style: the latest Assignment 3 analysis for any company, fully deterministic (no AI tokens per run).

    run("SAP.DE", n=12) -> Result     # fetch the latest n earnings calls and analyse them

Pieces (all rule-based, documented in METHOD.md "Mirada style"):
  tone        PART A context-aware Loughran-McDonald sentiment (rules 3a-3i), per call and per CEO/CFO x prepared/Q&A
  topics      keyword-dictionary topics (lexicon/mirada_topics.yaml) for management and for analyst questions
  themes      NMF themes fitted on this company's own management paragraphs (what the dictionary may miss)
  phrases     most-asked analyst phrases (2-3 word n-grams across calls)
  ai_wording  LLM-style marker words per 1,000 words (excess-vocabulary method), prepared vs Q&A
  exec        CEO/CFO changes between calls and a before/after permutation test of their tone
  market      call-day reaction vs the local index (yfinance)
"""
from __future__ import annotations

import dataclasses
import io
import datetime as dt
import json
import pathlib
import re

import numpy as np
import pandas as pd
import yaml

from earnings.ai_text_markers import CHATGPT, MRX, WRX
from earnings.mirada import fetch, roles
from earnings.rule_sentiment import lexicon, score_sentence, sentences

VERSION = "mirada-1.0"
PROJECT = pathlib.Path(__file__).resolve().parents[2]
TOPICS = yaml.safe_load(open(PROJECT / "lexicon" / "mirada_topics.yaml"))["topics"]
TOPIC_RX = [(t["id"], t["name"], re.compile("|".join(t["rx"]))) for t in TOPICS]
TOPIC_NAME = {i: n for i, n, _ in TOPIC_RX} | {"G00": "Other / procedural"}
MGMT = ("CEO", "CFO", "ir_host", "other_mgmt")
ROLE_LABEL = {"CEO": "CEO", "CFO": "CFO", "ir_host": "Investor Relations", "other_mgmt": "Management",
              "analyst": "Analyst", "operator": "Operator"}
SAP_TICKERS = {"SAP.DE", "SAP", "SAP.F"}


# ------------------------------------------------------------------ result container
@dataclasses.dataclass
class Result:
    ticker: str
    company: str
    meta: dict
    calls: pd.DataFrame          # one row per call: quarter, date, url, CEO, CFO, words, tone ratios
    speakers: pd.DataFrame       # quarter x role x section -> pos, neg, net
    topics: pd.DataFrame         # quarter x side (management/analysts) x topic -> share %
    themes: pd.DataFrame         # quarter x theme -> share %
    theme_words: pd.DataFrame    # theme -> top words
    phrases: pd.DataFrame        # analyst phrase -> calls, mentions, per-call counts
    ai_wording: pd.DataFrame     # quarter x section -> markers per 1k, paragraph share, excess share
    ai_words: pd.DataFrame       # marker word -> early vs late rate
    exec_changes: pd.DataFrame   # detected changes + before/after tests
    market: pd.DataFrame         # quarter -> stock, index, abnormal reaction, 20-day drift
    examples: pd.DataFrame       # most positive / negative management sentences
    rows: pd.DataFrame | None = None   # every scored word (kept out of snapshots: full transcript text)

    TABLES = ("calls", "speakers", "topics", "themes", "theme_words", "phrases", "ai_wording", "ai_words",
              "exec_changes", "market", "examples")

    def to_json(self) -> str:
        return json.dumps(dict(ticker=self.ticker, company=self.company, meta=self.meta,
                               **{k: json.loads(getattr(self, k).to_json(orient="split", date_format="iso"))
                                  for k in self.TABLES}))

    @classmethod
    def from_json(cls, s: str) -> "Result":
        d = json.loads(s)
        tabs = {k: pd.read_json(io.StringIO(json.dumps(d[k])), orient="split") for k in cls.TABLES}
        for k in ("calls", "market"):
            if "date" in tabs[k]:
                tabs[k]["date"] = pd.to_datetime(tabs[k]["date"]).dt.date
        return cls(ticker=d["ticker"], company=d["company"], meta=d["meta"], **tabs)


# ------------------------------------------------------------------ loading calls
def _sap_cfg():
    return yaml.safe_load(open(PROJECT / "speakers.yaml"))


def load_call(ticker: str, path: pathlib.Path):
    """(title, date, turns, qa_start, company) for one transcript page."""
    from earnings.parse import _lines, turns_from_dom
    if ticker.upper() in SAP_TICKERS:                       # hand-checked roster and merged-turn repair
        from earnings.transcripts_txt import call_turns
        title, date, turns, qa = call_turns(path, _sap_cfg())
        return title, date, turns, qa, "SAP"
    title, date, _ = _lines(path)
    turns = turns_from_dom(path, para_sep="\n")
    for t in turns:
        t["text"] = re.sub(r"[ \t]+([.,?!])", r"\1", t["text"])
    turns, company = roles.tag(turns)
    return title, date, turns, roles.qa_start(turns), company


def collect(ticker: str, n: int = 12, progress=lambda m: None, cache=fetch.CACHE):
    """Latest n investor calls (press conferences skipped): list of dicts with turns."""
    listed = fetch.list_calls(ticker, cache)
    if not listed:
        raise LookupError(f"No earnings-call transcripts listed for {ticker} on StockAnalysis")
    out = []
    for c in listed:
        if len(out) >= n:
            break
        progress(f"Downloading {c['label']}")
        path = fetch.get_call(ticker, c, cache)
        try:
            title, date, turns, qa, company = load_call(ticker, path)
        except Exception as e:  # noqa: BLE001  (layout change or empty page: skip, report in meta)
            progress(f"Skipped {c['label']}: {type(e).__name__}")
            continue
        if roles.is_press_call(turns) or not any(t["role"] == "analyst" for t in turns) or not any(t["role"] in MGMT for t in turns):
            progress(f"Skipped {c['label']}: press/media call (no sell-side analyst Q&A)")
            continue
        out.append(dict(c, title=title, date=date, turns=turns, qa_start=qa, company=company))
    return sorted(out, key=lambda c: c["date"])


# ------------------------------------------------------------------ scoring
def score(calls: list[dict]) -> pd.DataFrame:
    """Every scored word of every call (PART A rules), with quarter, role and speaker name."""
    L = lexicon()
    rows = []
    for c in calls:
        for i, t in enumerate(c["turns"]):
            if t["role"] == "operator":
                continue
            sec = "Q&A" if i >= c["qa_start"] else "Prepared remarks"
            lab = f"{t['speaker']} ({'Analyst, ' + t['firm'] if t['role'] == 'analyst' else ROLE_LABEL[t['role']]})"
            for par in t["text"].split("\n"):
                ss = sentences(par)
                for j, snt in enumerate(ss):
                    if t["role"] == "ir_host" and L["disclaimer"].search(snt.lower()):
                        continue
                    r, _ = score_sentence(snt, role=t["role"], speaker=lab, section=sec,
                                          next_text=ss[j + 1] if j + 1 < len(ss) else "")
                    for x in r:
                        x.update(quarter=c["quarter"], role=t["role"], name=t["speaker"])
                    rows += r
    return pd.DataFrame(rows)


def _net(g: pd.DataFrame) -> dict:
    p, m = (g["Final group"] == "Positive").sum(), (g["Final group"] == "Negative").sum()
    return dict(pos=int(p), neg=int(m), net=(p - m) / (p + m) if p + m else np.nan)


def tone_tables(rows: pd.DataFrame, calls: list[dict]):
    per, spk = [], []
    for c in calls:
        r = rows[rows.quarter == c["quarter"]]
        mg = r[r.role.isin(MGMT)]
        words = {s: sum(len(t["text"].split()) for i, t in enumerate(c["turns"])
                        if t["role"] in MGMT and (i >= c["qa_start"]) == (s == "Q&A")) for s in ("Prepared remarks", "Q&A")}
        who = lambda role: ", ".join(dict.fromkeys(t["speaker"] for t in c["turns"] if t["role"] == role)) or "-"
        row = dict(quarter=c["quarter"], date=c["date"], url=c["url"], ceo=who("CEO"), cfo=who("CFO"),
                   analysts=len({t["speaker"] for t in c["turns"] if t["role"] == "analyst"}),
                   mgmt_words_prepared=words["Prepared remarks"], mgmt_words_qa=words["Q&A"],
                   net_all=_net(r)["net"], net_mgmt=_net(mg)["net"],
                   net_ceo=_net(r[r.role == "CEO"])["net"], net_cfo=_net(r[r.role == "CFO"])["net"],
                   net_prepared=_net(mg[mg.Section == "Prepared remarks"])["net"], net_qa=_net(mg[mg.Section == "Q&A"])["net"],
                   net_analysts=_net(r[r.role == "analyst"])["net"],
                   words_changed=int((r["Base score"] != r["Final score"]).sum()),
                   review=int(r["Comment / Review flag"].str.contains("REVIEW", na=False).sum()))
        per.append(row)
        for (role, sec), g in r.groupby(["role", "Section"]):
            spk.append(dict(quarter=c["quarter"], role=ROLE_LABEL[role], section=sec, **_net(g)))
    return pd.DataFrame(per), pd.DataFrame(spk)


# ------------------------------------------------------------------ topics, themes, phrases
def _topic(sentence: str) -> str:
    s = sentence.lower()
    hits = [(len(rx.findall(s)), -k, tid) for k, (tid, _, rx) in enumerate(TOPIC_RX)]
    best = max(hits)
    return best[2] if best[0] > 0 else "G00"


def topic_tables(calls: list[dict]) -> pd.DataFrame:
    out = []
    for c in calls:
        for side, keep in (("Management", lambda t: t["role"] in MGMT), ("Analysts", lambda t: t["role"] == "analyst")):
            w = {}
            for i, t in enumerate(c["turns"]):
                if not keep(t):
                    continue
                for par in t["text"].split("\n"):
                    for snt in sentences(par):
                        tid = _topic(snt)
                        w[tid] = w.get(tid, 0) + len(snt.split())
            tot = sum(w.values()) or 1
            out += [dict(quarter=c["quarter"], side=side, topic_id=k, topic=TOPIC_NAME[k], share=100 * v / tot)
                    for k, v in w.items()]
    t = pd.DataFrame(out)
    full = pd.MultiIndex.from_product([[c["quarter"] for c in calls], ["Management", "Analysts"], list(TOPIC_NAME)],
                                      names=["quarter", "side", "topic_id"])
    t = t.set_index(["quarter", "side", "topic_id"]).reindex(full).reset_index()
    t["topic"] = t.topic_id.map(TOPIC_NAME)
    t["share"] = t.share.fillna(0.0)
    return t


def _names(calls: list[dict]) -> set[str]:
    """Speaker first/last names and the company's own name: never a topic word."""
    out = set()
    for c in calls:
        out |= set(re.findall(r"[a-z]+", (c.get("company") or "").lower()))
        for t in c["turns"]:
            out |= set(re.findall(r"[a-z]+", t["speaker"].lower()))
    return out - {"and", "of", "the"}


def theme_tables(calls: list[dict], k: int = 6):
    """NMF on TF-IDF of management paragraphs: themes specific to this company, share per call (word-weighted)."""
    from sklearn.decomposition import NMF
    from sklearn.feature_extraction.text import TfidfVectorizer
    L = lexicon()
    boiler = re.compile(r"forward-looking|non-ifrs measures|non-gaap|safe harbor|risks and uncertainties", re.I)
    paras = [(c["quarter"], p) for c in calls for t in c["turns"] if t["role"] in ("CEO", "CFO", "other_mgmt")
             for p in t["text"].split("\n") if len(p.split()) >= 25 and not boiler.search(p) and not L["disclaimer"].search(p.lower())]
    if len(paras) < 3 * k:
        return pd.DataFrame(columns=["quarter", "theme", "share"]), pd.DataFrame(columns=["theme", "top_words"])
    stop = list(__import__("sklearn.feature_extraction.text", fromlist=["x"]).ENGLISH_STOP_WORDS |
                {"think", "know", "really", "just", "year", "quarter", "going", "like", "said", "want", "say", "lot",
                 "thank", "thanks", "question", "good", "right", "look", "let", "way", "point", "time", "today", "able",
                 "mean", "actually", "course", "kind", "yeah", "bit", "little", "obviously", "seen", "half", "got", "make",
                 "things", "thing", "lot", "come", "coming", "clearly", "basically", "maybe", "sure", "okay",
                 "sort", "talked", "feel", "super", "helpful", "roughly", "terms"} | _names(calls))
    vec = TfidfVectorizer(stop_words=stop, ngram_range=(1, 2), min_df=3, max_df=0.6, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z-]{2,}\b")
    X = vec.fit_transform([p for _, p in paras])
    nmf = NMF(n_components=k, init="nndsvda", random_state=0, max_iter=400)
    W = nmf.fit_transform(X)
    vocab = np.array(vec.get_feature_names_out())
    names = []
    for comp in nmf.components_:
        top = vocab[np.argsort(comp)[::-1][:8]]
        names.append(" · ".join(top[:3]))
    words = pd.DataFrame(dict(theme=names, top_words=[", ".join(vocab[np.argsort(c)[::-1][:12]]) for c in nmf.components_]))
    lab = W.argmax(axis=1)
    df = pd.DataFrame(dict(quarter=[q for q, _ in paras], theme=[names[i] for i in lab],
                           words=[len(p.split()) for _, p in paras]))
    sh = df.groupby(["quarter", "theme"]).words.sum() / df.groupby("quarter").words.sum() * 100
    return sh.rename("share").reset_index(), words


def phrase_table(calls: list[dict], top: int = 25) -> pd.DataFrame:
    """Most-asked analyst phrases: 2-3 word n-grams in analyst questions, ranked by the number of calls they appear in."""
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
    docs = [" ".join(t["text"] for t in c["turns"] if t["role"] == "analyst") for c in calls]
    if sum(bool(d.strip()) for d in docs) < 2:
        return pd.DataFrame(columns=["phrase", "calls", "mentions"])
    stop = list(ENGLISH_STOP_WORDS | {"thank", "thanks", "question", "questions", "just", "maybe", "think", "guess",
                                      "follow", "quickly", "congrats", "congratulations", "great", "good", "morning",
                                      "afternoon", "evening", "hi", "hello", "yes", "okay", "sort", "kind", "bit", "little",
                                      "obviously", "really", "taking", "wanted", "want", "ask", "like", "going", "talk",
                                      "yeah", "got", "seen", "talked", "mentioned", "mean", "say", "said", "know", "lot",
                                      "thing", "things", "help", "understand", "color", "colour", "terms", "excellent",
                                      "nice", "solid", "terrific", "fantastic", "prepared", "remarks", "guys", "team",
                                      "appreciate", "comment", "comments", "clarify", "clarification", "curious", "super",
                                      "helpful", "sort", "feel"} | _names(calls))
    cv = CountVectorizer(ngram_range=(2, 3), stop_words=stop, min_df=2, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z&-]{2,}\b")
    X = cv.fit_transform(docs)
    voc = cv.get_feature_names_out()
    df = pd.DataFrame(X.toarray().T, index=voc, columns=[c["quarter"] for c in calls])
    df = df.assign(calls=(df > 0).sum(axis=1), mentions=df.sum(axis=1)).sort_values(["calls", "mentions"], ascending=False)
    kept = []
    for ph, r in df.iterrows():                       # drop a phrase that only repeats a longer/shorter kept one
        if any((ph in k or k in ph) for k in kept):
            continue
        kept.append(ph)
        if len(kept) == top:
            break
    out = df.loc[kept].rename_axis("phrase").reset_index()
    return out[["phrase", "calls", "mentions"] + [c["quarter"] for c in calls]]


# ------------------------------------------------------------------ AI-style wording
def ai_tables(calls: list[dict]):
    rows = []
    for c in calls:
        for i, t in enumerate(c["turns"]):
            if t["role"] not in MGMT:
                continue
            for p in t["text"].split("\n"):
                n = len(WRX.findall(p))
                if n < 25:
                    continue
                hits = [m.group(0).lower() for m in MRX.finditer(p)]
                rows.append(dict(quarter=c["quarter"], date=pd.Timestamp(c["date"]),
                                 section="Q&A" if i >= c["qa_start"] else "Prepared remarks", words=n,
                                 markers=len(hits), has=bool(hits), hits=" ".join(hits)))
    P = pd.DataFrame(rows)
    if P.empty:
        return pd.DataFrame(), pd.DataFrame(), "no paragraphs"
    g = P.groupby(["quarter", "date", "section"]).agg(words=("words", "sum"), markers=("markers", "sum"),
                                                      paras=("words", "size"), marker_paras=("has", "sum")).reset_index()
    g["per_1k"] = 1000 * g.markers / g.words
    g["para_share"] = g.marker_paras / g.paras
    pre = g.date < CHATGPT
    if pre.groupby(g.section).sum().min() >= 3:
        base_mask, label = pre, "calls before ChatGPT (30 Nov 2022)"
    else:                                               # short window: the earliest quarter of the sample is the baseline
        cut = sorted(g.date.unique())[max(2, len(g.date.unique()) // 4) - 1]
        base_mask, label = g.date <= cut, f"earliest calls (to {pd.Timestamp(cut).date()}); no pre-ChatGPT calls in the sample"
    base = g[base_mask].groupby("section").apply(lambda h: h.marker_paras.sum() / h.paras.sum(), include_groups=False)
    g["baseline_share"] = g.section.map(base)
    g["excess_share"] = 100 * (g.para_share - g.baseline_share) / (1 - g.baseline_share)
    g["baseline"] = base_mask.values
    # per-word rates, baseline vs rest (prepared remarks)
    h = P[P.section == "Prepared remarks"].merge(g[["quarter", "section", "baseline"]], on=["quarter", "section"])
    words = []
    for flag, k in ((True, "baseline_per_10k"), (False, "later_per_10k")):
        part = h[h.baseline == flag]
        tot = part.words.sum() or 1
        cnt = part.hits.str.split().explode().dropna().map(lambda x: re.sub(r"[^a-z-]", "", x)).value_counts()
        words.append((1e4 * cnt / tot).rename(k))
    wt = pd.concat(words, axis=1).fillna(0.0)
    wt["change"] = wt.later_per_10k - wt.baseline_per_10k
    wt = wt.sort_values("change", ascending=False).head(12).rename_axis("word").reset_index()
    return g.drop(columns=["date"]), wt, label


# ------------------------------------------------------------------ executive changes
def _perm_p(a, b, n=4000, seed=0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    if len(a) < 2 or len(b) < 2:
        return np.nan
    rng = np.random.default_rng(seed)
    obs, pool = abs(b.mean() - a.mean()), np.concatenate([a, b])
    hits = sum(abs((x := rng.permutation(pool))[len(a):].mean() - x[:len(a)].mean()) >= obs - 1e-12 for _ in range(n))
    return (hits + 1) / (n + 1)


def exec_table(per: pd.DataFrame, spk: pd.DataFrame) -> pd.DataFrame:
    out = []
    for role, col in (("CEO", "ceo"), ("CFO", "cfo")):
        names = per[col].tolist()
        for k in range(1, len(names)):
            if names[k] != names[k - 1] and "-" not in (names[k], names[k - 1]) and not set(names[k].split(", ")) & set(names[k - 1].split(", ")):
                before, after = per.quarter[:k].tolist(), per.quarter[k:].tolist()
                for who in ("CEO", "CFO"):
                    for sec in ("Prepared remarks", "Q&A"):
                        s = spk[(spk.role == who) & (spk.section == sec)].set_index("quarter").net
                        a, b = s.reindex(before), s.reindex(after)
                        out.append(dict(change=f"{role}: {names[k - 1]} -> {names[k]}", first_call=per.quarter[k],
                                        measure=f"{who} tone, {sec}", calls_before=int(a.notna().sum()),
                                        calls_after=int(b.notna().sum()), before=a.mean(), after=b.mean(),
                                        diff=b.mean() - a.mean(), p_value=_perm_p(a, b),
                                        control=who != role))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ market reaction
def market_table(ticker: str, per: pd.DataFrame) -> pd.DataFrame:
    try:
        import yfinance as yf
        idx = fetch.benchmark(ticker)
        start = pd.Timestamp(per.date.min()) - pd.Timedelta(days=10)
        end = pd.Timestamp(per.date.max()) + pd.Timedelta(days=40)
        px = yf.download([ticker, idx], start=start, end=end, progress=False, auto_adjust=True)["Close"]
        px = px.dropna(how="all")
    except Exception:  # noqa: BLE001  (no internet / Yahoo hiccup: market tab says so)
        return pd.DataFrame()
    out = []
    for _, r in per.iterrows():
        d = pd.Timestamp(r.date)
        before, after = px.index[px.index < d], px.index[px.index > d]
        if not len(before) or not len(after):
            continue
        t0, t1 = before[-1], after[0]
        t20 = after[min(19, len(after) - 1)]
        ret = lambda s, a, b: float(px[s][b] / px[s][a] - 1)
        out.append(dict(quarter=r.quarter, date=r.date, stock=ret(ticker, t0, t1), index=ret(idx, t0, t1),
                        abnormal=ret(ticker, t0, t1) - ret(idx, t0, t1),
                        drift_20d=ret(ticker, t1, t20) - ret(idx, t1, t20), benchmark=idx))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ examples
def example_table(rows: pd.DataFrame, k: int = 8) -> pd.DataFrame:
    m = rows[rows.role.isin(MGMT)]
    s = m.groupby(["quarter", "Section", "Speaker", "Sentence"])["Final score"].sum().reset_index()
    s = s[s.Sentence.str.split().str.len().between(8, 45)]
    top = pd.concat([s.nlargest(k, "Final score").assign(kind="Most positive"),
                     s.nsmallest(k, "Final score").assign(kind="Most negative")])
    return top.rename(columns={"Final score": "score"}).reset_index(drop=True)


# ------------------------------------------------------------------ main
def analyse(ticker: str, calls: list[dict], progress=lambda m: None) -> Result:
    progress("Scoring tone (PART A rules)")
    rows = score(calls)
    per, spk = tone_tables(rows, calls)
    progress("Topics, themes and analyst phrases")
    topics = topic_tables(calls)
    themes, theme_words = theme_tables(calls)
    phrases = phrase_table(calls)
    progress("AI-style wording")
    ai, ai_words, base_label = ai_tables(calls)
    ex = exec_table(per, spk)
    progress("Market reaction (Yahoo Finance)")
    mk = market_table(ticker, per)
    company = calls[-1]["company"] or ticker
    meta = dict(version=VERSION, source="StockAnalysis.com (transcripts by Quartr)", benchmark=fetch.benchmark(ticker),
                n_calls=len(calls), first=calls[0]["quarter"], last=calls[-1]["quarter"],
                built=dt.date.today().isoformat(), ai_baseline=base_label,
                roles="speakers.yaml roster (hand-checked)" if ticker.upper() in SAP_TICKERS else "generic title rules")
    return Result(ticker=ticker.upper(), company=company, meta=meta, calls=per, speakers=spk, topics=topics,
                  themes=themes, theme_words=theme_words, phrases=phrases, ai_wording=ai, ai_words=ai_words,
                  exec_changes=ex, market=mk, examples=example_table(rows), rows=rows)


def run(ticker: str, n: int = 12, progress=lambda m: None) -> Result:
    calls = collect(ticker, n, progress)
    if not calls:
        raise LookupError(f"No usable investor calls found for {ticker}")
    return analyse(ticker, calls, progress)
