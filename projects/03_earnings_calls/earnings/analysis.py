import numpy as np, pandas as pd, yaml
from scipy import stats
from scipy.spatial.distance import jensenshannon
CFO_CHANGE = pd.Timestamp("2023-03-07")
DIM_LABEL = {"sentiment": "Sentiment", "confidence": "Confidence", "forward_looking": "Forward-looking", "defensiveness": "Evasiveness (Q&A)"}

def welch_perm(a, b, n=20000, seed=0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = stats.ttest_ind(a, b, equal_var=False)
    rng = np.random.default_rng(seed); obs = abs(a.mean() - b.mean()); allv = np.concatenate([a, b]); c = 0
    for _ in range(n):
        rng.shuffle(allv); c += abs(allv[:len(a)].mean() - allv[len(a):].mean()) >= obs
    return t.pvalue, (c + 1) / (n + 1)

def exec_change_tests(tone, shares_by_role):
    tone = tone.copy(); tone["date"] = pd.to_datetime(tone.call_date)
    rows = []
    for role in ("CFO", "CEO"):
        for sec in ("prepared", "qa"):
            for dim in ("sentiment", "confidence", "forward_looking", "defensiveness"):
                if dim == "defensiveness" and sec == "prepared": continue
                g = tone[(tone.role == role) & (tone.section == sec) & (tone.dimension == dim)].sort_values("date")
                pre, post = g[g.date < CFO_CHANGE].score, g[g.date >= CFO_CHANGE].score
                if len(pre) < 3 or len(post) < 3: continue
                p_t, p_perm = welch_perm(pre, post)
                post_first2 = g[g.date >= CFO_CHANGE].score.head(2).mean(); post_rest = g[g.date >= CFO_CHANGE].score.iloc[2:].mean()
                rows.append(dict(role=role, section=sec, dimension=dim, n_pre=len(pre), n_post=len(post), mean_pre=pre.mean(), mean_post=post.mean(),
                    diff=post.mean() - pre.mean(), p_welch=p_t, p_perm=p_perm, last_pre=g[g.date < CFO_CHANGE].score.iloc[-1],
                    first2_post_mean=post_first2, later_post_mean=post_rest))
    res = pd.DataFrame(rows)
    # difference-in-differences CFO vs CEO (CEO = unchanged-person control for company-wide shifts)
    did = []
    for (sec, dim), g in res.groupby(["section", "dimension"]):
        if set(g.role) == {"CFO", "CEO"}:
            did.append(dict(section=sec, dimension=dim, cfo_diff=g[g.role == "CFO"]["diff"].iloc[0], ceo_diff=g[g.role == "CEO"]["diff"].iloc[0]))
    did = pd.DataFrame(did); did["did_cfo_minus_ceo"] = did.cfo_diff - did.ceo_diff
    # variance decomposition for CFO: share of variance explained by person (eta^2) per dimension x section
    vd = []
    for (sec, dim), g in tone[tone.role == "CFO"].groupby(["section", "dimension"]):
        g = g.assign(person=np.where(g.date < CFO_CHANGE, "Mucic", "Asam")); gm = g.score.mean()
        ssb = sum(len(h) * (h.score.mean() - gm) ** 2 for _, h in g.groupby("person")); sst = ((g.score - gm) ** 2).sum()
        sd_within = np.sqrt(np.mean([h.score.var(ddof=1) for _, h in g.groupby("person")]))
        vd.append(dict(section=sec, dimension=dim, eta2_person=ssb / sst if sst else np.nan, sd_within_person=sd_within,
                       gap_between_means=abs(g[g.person == "Asam"].score.mean() - g[g.person == "Mucic"].score.mean())))
    return res, did, pd.DataFrame(vd)

def topic_mix_tests(x):
    """x: long table quarter, call_date, topic, w, role. JS distance between pre/post mean mixes per role vs permutation of the change date."""
    out = []
    for role in ("CFO", "CEO"):
        g = x[x.role == role]; piv = g.pivot_table(index=["quarter", "call_date"], columns="topic", values="w", aggfunc="sum", fill_value=0)
        piv = piv.div(piv.sum(axis=1), axis=0).reset_index(); piv["date"] = pd.to_datetime(piv.call_date)
        topics = [c for c in piv.columns if c.startswith("T")]
        def js(cut):
            a, b = piv[piv.date < cut][topics].mean(), piv[piv.date >= cut][topics].mean()
            return jensenshannon(a, b)
        obs = js(CFO_CHANGE)
        # placebo: every other possible cut leaving >=4 calls each side
        cuts = piv.date.iloc[4:-4].tolist(); plc = [js(c) for c in cuts]
        out.append(dict(role=role, js_pre_post=obs, placebo_median=np.median(plc), placebo_max=np.max(plc), rank_among_cuts=1 + sum(p > obs for p in plc), n_cuts=len(plc)))
    return pd.DataFrame(out)

def role_interaction(x, tone):
    """Who drives topic selection: correlation of CEO and CFO topic shares across calls, and lead-lag of the other role's tone."""
    pv = x.pivot_table(index="quarter", columns=["role", "topic"], values="w", aggfunc="sum", fill_value=0)
    ceo, cfo = pv["CEO"], pv["CFO"]; ceo = ceo.div(ceo.sum(axis=1), axis=0); cfo = cfo.div(cfo.sum(axis=1), axis=0)
    topics = [c for c in ceo.columns if c in cfo.columns]
    rows = [dict(topic=t, corr_ceo_cfo_share=np.corrcoef(ceo[t], cfo[t])[0, 1]) for t in topics]
    return pd.DataFrame(rows)
