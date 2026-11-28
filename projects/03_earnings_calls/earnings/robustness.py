"""Literature-based robustness checks: Loughran-McDonald dictionary tone, LDA topics vs LLM taxonomy, market reactions."""
import os, re, numpy as np, pandas as pd
from earnings.rule_sentiment import LM_CSV
from scipy import stats
from scipy.optimize import linear_sum_assignment
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.metrics import normalized_mutual_info_score, adjusted_rand_score
OUT = "output"

# ---------- Loughran-McDonald ----------
def _lm_sets():
    d = pd.read_csv(LM_CSV)
    w = d.Word.str.lower()
    return dict(pos=set(w[d.Positive > 0]), neg=set(w[d.Negative > 0]), unc=set(w[d.Uncertainty > 0]),
                weak=set(w[d.Modal == 3]), strong=set(w[d.Modal == 1]))
NEGATORS = {"no", "not", "none", "neither", "never", "nobody", "without"}

def lm_scores(text, S):
    toks = re.findall(r"[a-z]+", text.lower()); n = max(len(toks), 1); pos = neg = 0
    for i, t in enumerate(toks):
        if t in S["pos"]:
            # Loughran-McDonald convention: a positive word preceded (within 3 words) by a negator counts as negative
            if NEGATORS & set(toks[max(0, i - 3):i]): neg += 1
            else: pos += 1
        elif t in S["neg"]: neg += 1
    unc = sum(t in S["unc"] for t in toks); weak = sum(t in S["weak"] for t in toks); strong = sum(t in S["strong"] for t in toks)
    return dict(lm_pos_pct=100 * pos / n, lm_neg_pct=100 * neg / n, lm_net_tone=(pos - neg) / (pos + neg) if pos + neg else 0.0,
                lm_uncertainty_pct=100 * unc / n, lm_weak_modal_pct=100 * weak / n, lm_strong_modal_pct=100 * strong / n)

def lm_table(passages):
    S = _lm_sets(); x = passages.copy(); sc = pd.DataFrame([lm_scores(t, S) for t in x.text]); x = pd.concat([x.reset_index(drop=True), sc], axis=1)
    # passage-level convergent validity
    rows = []
    for llm, lmc, sign in [("sentiment", "lm_net_tone", 1), ("confidence", "lm_uncertainty_pct", -1), ("confidence", "lm_weak_modal_pct", -1), ("confidence", "lm_strong_modal_pct", 1)]:
        r, p = stats.spearmanr(x[llm], x[lmc]); rows.append(dict(level="passage", llm=llm, lm=lmc, expected_sign=sign, spearman=r, p=p, n=len(x)))
    # call x role level (word-weighted)
    g = x[x.role.isin(["CEO", "CFO"])].groupby(["quarter", "role"]).apply(lambda h: pd.Series({c: np.average(h[c], weights=h.words) for c in ["sentiment", "confidence", "lm_net_tone", "lm_uncertainty_pct", "lm_weak_modal_pct"]}), include_groups=False).reset_index()
    for llm, lmc, sign in [("sentiment", "lm_net_tone", 1), ("confidence", "lm_uncertainty_pct", -1), ("confidence", "lm_weak_modal_pct", -1)]:
        r, p = stats.spearmanr(g[llm], g[lmc]); rows.append(dict(level="call x role", llm=llm, lm=lmc, expected_sign=sign, spearman=r, p=p, n=len(g)))
    return x, g, pd.DataFrame(rows)

# ---------- LDA ----------
EXTRA_STOP = set("sap christian dominik luka anthony alexandra scott yeah think know just really mean look said say going want obviously course quarter year years question thank thanks good great lot bit little way right like also actually let make really kind sort things thing well maybe need able".split())
def lda_vs_llm(t, k=14, seed=0):
    t = t[t.topic != "T00"].reset_index(drop=True)
    vec = CountVectorizer(stop_words=list(ENGLISH_STOP_WORDS | EXTRA_STOP), min_df=5, max_df=0.5, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z/]{2,}\b", ngram_range=(1, 2))
    X = vec.fit_transform(t.text); lda = LatentDirichletAllocation(n_components=k, random_state=seed, learning_method="batch", max_iter=60)
    th = lda.fit_transform(X); t["lda"] = th.argmax(1); vocab = np.array(vec.get_feature_names_out())
    top = {i: ", ".join(vocab[np.argsort(-lda.components_[i])[:10]]) for i in range(k)}
    ct = pd.crosstab(t.lda, t.topic); r, c = linear_sum_assignment(-ct.values)
    match = {ct.index[i]: ct.columns[j] for i, j in zip(r, c)}
    rows = []
    for i in range(k):
        rows.append(dict(lda_topic=i, top_words=top[i], n_passages=int((t.lda == i).sum()), matched_llm_topic=match.get(i),
                         dominant_llm_topic=ct.loc[i].idxmax() if i in ct.index else None, purity=(ct.loc[i].max() / ct.loc[i].sum()) if i in ct.index else np.nan))
    summ = dict(nmi=normalized_mutual_info_score(t.topic, t.lda), ari=adjusted_rand_score(t.topic, t.lda),
                matched_share=sum(ct.loc[i, match[i]] for i in match) / len(t))
    # time-series agreement of matched topics: word shares per call
    lda_sh = t.groupby(["quarter", "lda"]).words.sum().unstack(fill_value=0); lda_sh = lda_sh.div(lda_sh.sum(1), axis=0)
    llm_sh = t.groupby(["quarter", "topic"]).words.sum().unstack(fill_value=0); llm_sh = llm_sh.div(llm_sh.sum(1), axis=0)
    ts = [dict(lda_topic=i, llm_topic=match[i], corr_over_time=np.corrcoef(lda_sh[i], llm_sh[match[i]])[0, 1]) for i in match if i in lda_sh and match[i] in llm_sh]
    return pd.DataFrame(rows), summ, pd.DataFrame(ts), ct

def lda_seed_sensitivity(t, seeds=range(10), topics=("T01", "T02", "T03", "T05", "T07", "T09")):
    """LDA is unstable across random starts; report the spread, not one lucky seed."""
    rows = []
    for s in seeds:
        _, summ, ts, _ = lda_vs_llm(t, seed=s); d = ts.set_index("llm_topic").corr_over_time
        rows.append(dict(seed=s, nmi=summ["nmi"], **{k: d.get(k, np.nan) for k in topics}))
    return pd.DataFrame(rows)

# ---------- market ----------
def _px(name):
    d = pd.read_csv(f"data/market/{name}.csv", index_col=0, parse_dates=True).dropna(subset=["Close"]); return d.Close

def call_reactions(calls):
    sap, dax, adr, igv = _px("SAP.DE"), _px("GDAXI"), _px("SAP"), _px("IGV"); rows = []
    for _, c in calls.iterrows():
        d = pd.Timestamp(c.call_date)
        def win(s, a, b):
            pre = s[s.index < d]; post = s[s.index > d]
            if len(pre) == 0 or len(post) < b: return np.nan
            return post.iloc[b - 1] / pre.iloc[-a] - 1 if a else np.nan
        r = dict(quarter=c.quarter, call_date=c.call_date)
        r["sap_ret_m1p1"] = win(sap, 1, 1); r["dax_ret_m1p1"] = win(dax, 1, 1); r["car_m1p1_vs_dax"] = r["sap_ret_m1p1"] - r["dax_ret_m1p1"]
        r["adr_ret_m1p1"] = win(adr, 1, 1); r["igv_ret_m1p1"] = win(igv, 1, 1); r["car_m1p1_adr_vs_igv"] = r["adr_ret_m1p1"] - r["igv_ret_m1p1"]
        # post-call drift: day+1 -> day+20 relative to DAX
        post = sap[sap.index > d]; postd = dax[dax.index > d]
        r["drift_p1p20_vs_dax"] = (post.iloc[19] / post.iloc[0] - 1) - (postd.iloc[19] / postd.iloc[0] - 1) if len(post) > 20 else np.nan
        r["sap_close_before"] = sap[sap.index < d].iloc[-1]
        rows.append(r)
    return pd.DataFrame(rows)
