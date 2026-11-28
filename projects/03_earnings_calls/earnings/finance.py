"""Call-level panel linking tone/topics to fundamentals (from calls) and market reactions; tone surprise; analyst-vs-management attention."""
import numpy as np, pandas as pd
from scipy import stats
from scipy.spatial.distance import jensenshannon
OUT = "output"
GUIDE = {"raised": 1.0, "initiated": 0.0, "reiterated": 0.0, "narrowed": 0.0, "mixed": -0.5, "lowered": -1.0}

def wavg(g, c): g = g.dropna(subset=[c]); return np.average(g[c], weights=g.words) / 2 if len(g) else np.nan

def panel():
    t = pd.read_csv(f"{OUT}/passage_labels.csv"); lm = pd.read_csv(f"{OUT}/passage_lm_scores.csv")
    kp = pd.read_csv(f"{OUT}/kpi_from_calls.csv"); mk = pd.read_csv(f"{OUT}/market_reactions.csv"); aq = pd.read_csv(f"{OUT}/analyst_question_labels.csv")
    rows = []
    for q, g in t.groupby("quarter"):
        m = g[g.role.isin(["CEO", "CFO"])]; l = lm[(lm.quarter == q) & lm.role.isin(["CEO", "CFO"])]
        rows.append(dict(quarter=q, mgmt_sentiment=wavg(m, "sentiment"), mgmt_sent_prepared=wavg(m[m.section == "prepared"], "sentiment"),
            mgmt_sent_qa=wavg(m[m.section == "qa"], "sentiment"), mgmt_confidence=wavg(m, "confidence"), mgmt_forward=wavg(m, "forward_looking"),
            ceo_sentiment=wavg(m[m.role == "CEO"], "sentiment"), cfo_sentiment=wavg(m[m.role == "CFO"], "sentiment"),
            evasiveness=wavg(m[m.section == "qa"], "defensiveness"), prepared_minus_qa=wavg(m[m.section == "prepared"], "sentiment") - wavg(m[m.section == "qa"], "sentiment"),
            lm_net_tone=np.average(l.lm_net_tone, weights=l.words), lm_uncertainty=np.average(l.lm_uncertainty_pct, weights=l.words)))
    p = pd.DataFrame(rows)
    an = aq.groupby("quarter").apply(lambda h: pd.Series(dict(analyst_scepticism=np.average(h.scepticism, weights=h.words) / 2, n_questions=len(h))), include_groups=False).reset_index()
    p = p.merge(kp, on="quarter", how="left").merge(mk, on="quarter", how="left").merge(an, on="quarter", how="left")
    p["guidance_score"] = p.guidance_action.map(GUIDE)
    return p

def tone_surprise(p):
    """Price et al./Davis-style abnormal tone: residual of management sentiment on contemporaneous fundamentals stated in the call."""
    X = p[["ccb_growth", "cloud_revenue_growth", "op_profit_growth", "guidance_score"]].astype(float)
    X = X.fillna(X.mean()); X = np.column_stack([np.ones(len(X)), X.values]); y = p.mgmt_sentiment.values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None); fit = X @ beta; p = p.copy()
    p["tone_fitted"] = fit; p["tone_surprise"] = y - fit; r2 = 1 - ((y - fit) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return p, dict(zip(["const", "ccb_growth", "cloud_revenue_growth", "op_profit_growth", "guidance_score"], beta)), r2

def market_links(p):
    rows = []
    for y in ["car_m1p1_vs_dax", "car_m1p1_adr_vs_igv", "drift_p1p20_vs_dax"]:
        for x in ["mgmt_sentiment", "mgmt_sent_qa", "tone_surprise", "cfo_sentiment", "evasiveness", "analyst_scepticism", "lm_net_tone", "prepared_minus_qa", "ccb_growth", "guidance_score"]:
            d = p[[x, y]].dropna(); r, pv = stats.spearmanr(d[x], d[y]); rows.append(dict(outcome=y, signal=x, spearman=r, p=pv, n=len(d)))
    return pd.DataFrame(rows)

def attention_gap():
    t = pd.read_csv(f"{OUT}/passage_labels.csv"); aq = pd.read_csv(f"{OUT}/analyst_question_labels.csv")
    t = t[t.topic != "T00"]; aq = aq[aq.topic != "T00"]
    m = t.groupby(["quarter", "topic"]).words.sum().unstack(fill_value=0); m = m.div(m.sum(1), axis=0)
    a = aq.groupby(["quarter", "topic"]).words.sum().unstack(fill_value=0); a = a.div(a.sum(1), axis=0)
    cols = sorted(set(m.columns) | set(a.columns)); m = m.reindex(columns=cols, fill_value=0); a = a.reindex(index=m.index, columns=cols, fill_value=0)
    per_call = pd.DataFrame(dict(quarter=m.index, js_mgmt_vs_analyst=[jensenshannon(m.loc[q], a.loc[q]) if a.loc[q].sum() else np.nan for q in m.index]))
    overall = pd.DataFrame(dict(mgmt_share=m.mean() * 100, analyst_share=a.mean() * 100)); overall["gap_analyst_minus_mgmt"] = overall.analyst_share - overall.mgmt_share
    # lead-lag: analyst attention in call t vs change in management share t -> t+1
    ll = []
    for c in cols:
        x = a[c].values[:-1]; y = np.diff(m[c].values)
        if np.std(x) > 0: r, pv = stats.spearmanr(x, y); ll.append(dict(topic=c, analyst_t_vs_mgmt_change_next=r, p=pv))
    return m * 100, a * 100, per_call, overall.reset_index(names="topic"), pd.DataFrame(ll)
