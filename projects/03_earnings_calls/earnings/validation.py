"""Hand-label template (AI scores hidden) and agreement metrics (Cohen's kappa) once a human has filled the sheet."""
import numpy as np, pandas as pd, yaml, pathlib
from sklearn.metrics import cohen_kappa_score
OUT = pathlib.Path("output")
DIMS = ["sentiment", "confidence", "forward_looking", "defensiveness"]

def make_template(n=40, seed=11):
    t = pd.read_csv(OUT / "passage_labels.csv"); turns = pd.read_csv(OUT / "corpus_turns.csv").set_index("turn_id")
    t = t[t.topic != "T00"]; rng = np.random.default_rng(seed); parts = []
    # stratify: 10 CEO prepared, 10 CFO prepared, 10 CEO Q&A, 10 CFO Q&A, spread over time
    for (role, sec), g in t.groupby(["role", "section"]):
        if role == "other_mgmt": continue
        g = g.sort_values("call_date"); idx = np.linspace(0, len(g) - 1, 10).astype(int) + rng.integers(0, 2, 10); idx = np.clip(idx, 0, len(g) - 1)
        parts.append(g.iloc[np.unique(idx)])
    s = pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True); s["label_id"] = [f"H{i+1:02d}" for i in range(len(s))]
    q = [(' '.join(turns.loc[r.question_turn_id, "text"].split()[:220]) if r.section == "qa" and isinstance(r.question_turn_id, str) else "") for r in s.itertuples()]
    tpl = pd.DataFrame({"label_id": s.label_id, "role": s.role, "section": s.section, "analyst_question (Q&A only)": q, "passage_text": s.text,
        "human_topic (T00-T14)": "", "human_sentiment (-2..2)": "", "human_confidence (-2..2)": "", "human_forward_looking (-2..2)": "", "human_defensiveness (-2..2, Q&A only)": ""})
    key = s[["label_id", "passage_id", "topic", "topic2", *DIMS]]
    return tpl, key

def write_template():
    tpl, key = make_template(); key.to_csv("ai_io/validation_key.csv", index=False)
    tax = pd.DataFrame(yaml.safe_load(open("topic_taxonomy.yaml"))["topics"])[["id", "name", "definition"]]
    rub = yaml.safe_load(open("tone_rubric.yaml"))["dimensions"]
    rr = pd.DataFrame([dict(dimension=k, question=v["question"], **{f"anchor {a}": txt for a, txt in v["anchors"].items()}) for k, v in rub.items()])
    with pd.ExcelWriter(OUT / "hand_label_template.xlsx") as xw:
        pd.DataFrame({"Instructions": ["Label each passage WITHOUT looking at any AI output (AI scores are NOT in this file).",
            "Use only the text; do not use outside knowledge of SAP's later results.", "Scores are integers -2..+2 per the rubric sheet; defensiveness only for Q&A rows (+2 = most evasive).",
            "Topic = one id from the taxonomy sheet (T00 only if purely procedural).", "Save as output/hand_label_filled.xlsx (same sheet name 'labels') and run: python run_pipeline.py --stage validate"]}).to_excel(xw, sheet_name="README", index=False)
        tpl.to_excel(xw, sheet_name="labels", index=False); tax.to_excel(xw, sheet_name="taxonomy", index=False); rr.to_excel(xw, sheet_name="rubric", index=False)
    return tpl

def agreement(filled_path="output/hand_label_filled.xlsx"):
    h = pd.read_excel(filled_path, sheet_name="labels"); key = pd.read_csv("ai_io/validation_key.csv")
    h = h.rename(columns={"human_topic (T00-T14)": "h_topic", "human_sentiment (-2..2)": "h_sentiment", "human_confidence (-2..2)": "h_confidence",
                          "human_forward_looking (-2..2)": "h_forward_looking", "human_defensiveness (-2..2, Q&A only)": "h_defensiveness"})
    m = h.merge(key, on="label_id"); rows = []
    mt = m.dropna(subset=["h_topic"]); rows.append(dict(item="topic", n=len(mt), exact_agree=(mt.h_topic == mt.topic).mean(), kappa=cohen_kappa_score(mt.h_topic, mt.topic), weighted_kappa=np.nan, spearman=np.nan))
    for d in DIMS:
        x = m.dropna(subset=[f"h_{d}", d]); 
        if len(x) < 5: continue
        a, b = x[f"h_{d}"].astype(int), x[d].astype(int)
        rows.append(dict(item=d, n=len(x), exact_agree=(a == b).mean(), kappa=cohen_kappa_score(a, b), weighted_kappa=cohen_kappa_score(a, b, weights="quadratic"), spearman=a.corr(b, method="spearman")))
    res = pd.DataFrame(rows); res.to_csv(OUT / "validation_report.csv", index=False); return res

def self_consistency(rep, main):
    """Interim reliability: 80 passages scored twice (different annotator agents, different batch positions)."""
    m = rep.merge(main, left_on="dup_of", right_on="id", suffixes=("_2", "_1")); rows = []
    rows.append(dict(item="topic", n=len(m), exact_agree=(m.topic_1 == m.topic_2).mean(), kappa=cohen_kappa_score(m.topic_1, m.topic_2), weighted_kappa=np.nan))
    for d in DIMS[:3] + ["defensiveness"]:
        x = m.dropna(subset=[f"{d}_1", f"{d}_2"]); 
        if len(x) < 5: continue
        a, b = x[f"{d}_1"].astype(int), x[f"{d}_2"].astype(int)
        rows.append(dict(item=d, n=len(x), exact_agree=(a == b).mean(), kappa=cohen_kappa_score(a, b), weighted_kappa=cohen_kappa_score(a, b, weights="quadratic")))
    r = pd.DataFrame(rows); r.to_csv(OUT / "ai_self_consistency.csv", index=False); return r
