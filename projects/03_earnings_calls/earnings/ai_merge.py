"""Deterministic validation + merge of in-session AI outputs (ai_io/batches/out_*.jsonl) and aggregation to per-call tables."""
import json, glob, yaml, numpy as np, pandas as pd
OUT = "output"
DIMS = ["sentiment", "confidence", "forward_looking", "defensiveness"]

def load_labels():
    key = pd.read_csv("ai_io/batch_key.csv"); tax = yaml.safe_load(open("topic_taxonomy.yaml"))
    valid = {t["id"] for t in tax["topics"]}
    rows = []
    for f in sorted(glob.glob("ai_io/batches/out_*.jsonl")):
        for l in open(f):
            l = l.strip()
            if l: rows.append(json.loads(l))
    lab = pd.DataFrame(rows)
    problems = []
    exp = set(key.id); got = set(lab.id)
    if exp - got: problems.append(f"missing ids: {len(exp - got)}")
    if lab.id.duplicated().any(): problems.append("duplicate ids")
    if (~lab.topic.isin(valid)).any(): problems.append("invalid topic ids")
    for dname in DIMS[:3]:
        if (~lab[dname].between(-2, 2)).any(): problems.append(f"{dname} out of range")
    lab = lab.merge(key, on="id", how="right")
    return lab, problems

def split_main_and_repeats(lab):
    main = lab[lab.dup_of.isna() | (lab.dup_of == "")].copy()
    rep = lab[lab.dup_of.notna() & (lab.dup_of != "")].copy()
    return main, rep

def passage_table(main):
    p = pd.read_csv(f"{OUT}/corpus_passages.csv")
    t = main.drop(columns=["id", "dup_of"]).merge(p, on="passage_id", how="right")
    # defensiveness only for Q&A
    t.loc[t.section != "qa", "defensiveness"] = np.nan
    return t

def topic_shares(t):
    """Word-weighted topic shares per call over substantive topics (T00 dropped); primary weight 1, or 0.7/0.3 with topic2."""
    rows = []
    for _, r in t.iterrows():
        w2 = 0.3 if isinstance(r.topic2, str) and r.topic2 not in ("", r.topic) else 0.0
        rows.append((r.quarter, r.call_date, r.topic, r.words * (1 - w2), r.role, r.section))
        if w2: rows.append((r.quarter, r.call_date, r.topic2, r.words * w2, r.role, r.section))
    x = pd.DataFrame(rows, columns=["quarter", "call_date", "topic", "w", "role", "section"])
    x = x[x.topic != "T00"]
    return x

def shares_table(x, by=("quarter", "call_date")):
    piv = x.pivot_table(index=list(by), columns="topic", values="w", aggfunc="sum", fill_value=0)
    return piv.div(piv.sum(axis=1), axis=0) * 100

def tone_table(t):
    rows = []
    for (q, d, role, sec), g in t.groupby(["quarter", "call_date", "role", "section"]):
        for dn in DIMS:
            gg = g.dropna(subset=[dn])
            if len(gg): rows.append(dict(quarter=q, call_date=d, role=role, section=sec, dimension=dn,
                score=float(np.average(gg[dn], weights=gg.words)) / 2, n_passages=len(gg), words=int(gg.words.sum())))
    return pd.DataFrame(rows)
