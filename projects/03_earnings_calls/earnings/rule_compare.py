"""PART A vs the first (AI-rubric) approach: call-level panel, comparison stats and the figures for the PART A deck.

    python -m earnings.rule_compare   -> output/rule_vs_ai_panel.csv, output/rule_vs_ai_stats.csv, output/figures_rules/*.png
"""
import pathlib, numpy as np, pandas as pd
from scipy import stats
from earnings.analysis import welch_perm, CFO_CHANGE
from earnings.figures2 import plt, INK, INK2, MUTED, GRID, SURF, CAT, DIV_NEG, DIV_POS, _px, _events

FIG = pathlib.Path("output/figures_rules")


def _net(x, col="Final score"):
    p, n = (x[col] > 0).sum(), (x[col] < 0).sum()
    return (p - n) / (p + n) if p + n else np.nan


def panel():
    d = pd.read_csv("output/rule_sentiment_rows.csv")
    mg = ~d.Speaker.str.contains(r"\(Analyst"); ceo = d.Speaker.str.contains(r"\(CEO\)"); cfo = d.Speaker.str.contains(r"\(CFO\)")
    qa = d.Section == "Q&A"
    rows = {}
    for q, g in d.groupby("quarter"):
        i = g.index
        rows[q] = dict(rule_mgmt=_net(g[mg[i]]), lm_only_mgmt=_net(g[mg[i]], "Base score"),
                       rule_prep=_net(g[mg[i] & ~qa[i]]), rule_qa=_net(g[mg[i] & qa[i]]),
                       rule_ceo=_net(g[ceo[i]]), rule_cfo=_net(g[cfo[i]]),
                       rule_ceo_prep=_net(g[ceo[i] & ~qa[i]]), rule_ceo_qa=_net(g[ceo[i] & qa[i]]),
                       rule_cfo_prep=_net(g[cfo[i] & ~qa[i]]), rule_cfo_qa=_net(g[cfo[i] & qa[i]]),
                       rule_analyst=_net(g[~mg[i]]), words_scored=len(g),
                       words_changed=(g["Base score"] != g["Final score"]).sum(),
                       review=g["Comment / Review flag"].fillna("").str.contains("REVIEW").sum())
    p = pd.read_csv("output/call_panel.csv").set_index("quarter").join(pd.DataFrame(rows).T)
    p["d"] = pd.to_datetime(p.call_date)
    X = p[["ccb_growth", "cloud_revenue_growth", "op_profit_growth", "guidance_score"]].astype(float)
    X = np.column_stack([np.ones(len(X)), X.fillna(X.mean()).values]); y = p.rule_mgmt.values.astype(float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None); p["rule_fitted"] = X @ b
    return p, d


def comparison(p):
    S = []
    for a, b, what in [("rule_mgmt", "mgmt_sentiment", "Management tone per call"),
                       ("rule_prep", "mgmt_sent_prepared", "Management, prepared remarks"),
                       ("rule_qa", "mgmt_sent_qa", "Management, Q&A"),
                       ("rule_ceo", "ceo_sentiment", "CEO"), ("rule_cfo", "cfo_sentiment", "CFO"),
                       ("rule_analyst", "analyst_scepticism", "Analyst questions (vs AI scepticism)"),
                       ("lm_only_mgmt", "mgmt_sentiment", "Dictionary only, no context rules"),
                       ("rule_mgmt", "lm_net_tone", "Rule-based vs plain LM net tone")]:
        S.append(dict(kind="correlation", item=what, x=a, y=b, pearson=stats.pearsonr(p[a], p[b])[0],
                      spearman=stats.spearmanr(p[a], p[b])[0]))
    pre = p.d < CFO_CHANGE
    for c in ["rule_cfo_qa", "rule_cfo_prep", "rule_ceo_qa", "rule_ceo_prep"]:
        a, b = p.loc[pre, c].astype(float), p.loc[~pre, c].astype(float)
        S.append(dict(kind="cfo_switch", item=c, pre=a.mean(), post=b.mean(), diff=b.mean() - a.mean(), p_perm=welch_perm(b, a)[1]))
    for y in ["car_m1p1_vs_dax", "drift_p1p20_vs_dax"]:
        for x in ["rule_mgmt", "rule_qa", "rule_ceo", "rule_cfo", "mgmt_sentiment", "cfo_sentiment"]:
            r, pv = stats.spearmanr(p[x].astype(float), p[y].astype(float))
            S.append(dict(kind="market", item=f"{x} vs {y}", x=x, y=y, spearman=r, p=pv))
    yv = p.rule_mgmt.astype(float); S.append(dict(kind="tone_surprise_r2", item="rule_mgmt on KPIs + guidance",
                                                   r2=1 - ((yv - p.rule_fitted) ** 2).sum() / ((yv - yv.mean()) ** 2).sum()))
    return pd.DataFrame(S)


def _cfo_line(ax):
    ax.axvline(CFO_CHANGE, color=DIV_NEG, lw=1, ls="--")


def _z(s): s = s.astype(float); return (s - s.mean()) / s.std()


def fig_compare(p):
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw=dict(width_ratios=[2.1, 1]))
    ax[0].plot(p.d, _z(p.mgmt_sentiment), color=CAT[0], lw=2, marker="o", ms=4, label="First approach: AI rubric sentiment")
    ax[0].plot(p.d, _z(p.rule_mgmt), color=CAT[1], lw=2, marker="s", ms=4, label="PART A: rule-based net ratio")
    ax[0].axhline(0, color=MUTED, lw=0.8); _cfo_line(ax[0])
    ax[0].set_ylabel("Standardised score (z, each measure on its own mean)")
    ax[0].legend(frameon=False, fontsize=8.5, loc="lower left"); ax[0].set_title("Management tone per call, both methods on one scale")
    for q in ("2025Q1", "2026Q1"):
        ax[0].annotate(q, (p.loc[q, "d"], _z(p.rule_mgmt)[q]), xytext=(0, -13), textcoords="offset points", ha="center", fontsize=8, color=INK)
    r = stats.pearsonr(p.rule_mgmt, p.mgmt_sentiment)[0]
    ax[1].scatter(p.mgmt_sentiment, p.rule_mgmt, s=34, color=CAT[0], edgecolor=SURF, linewidth=1.2, zorder=3)
    k = np.polyfit(p.mgmt_sentiment.astype(float), p.rule_mgmt.astype(float), 1); xs = np.linspace(p.mgmt_sentiment.min(), p.mgmt_sentiment.max(), 10)
    ax[1].plot(xs, np.polyval(k, xs), color=MUTED, lw=1.2, ls="--")
    for q in p.rule_mgmt.astype(float).nsmallest(2).index.tolist() + p.mgmt_sentiment.nlargest(1).index.tolist():
        ax[1].annotate(q, (p.loc[q, "mgmt_sentiment"], p.loc[q, "rule_mgmt"]), xytext=(4, 3), textcoords="offset points", fontsize=8, color=INK)
    ax[1].set_xlabel("AI rubric sentiment (-1..+1)"); ax[1].set_ylabel("Rule-based net ratio")
    ax[1].set_title(f"Same calls, both scores: r = {r:.2f}")
    fig.tight_layout(); fig.savefig(FIG / "r1_rule_vs_ai.png"); plt.close(fig)


def fig_corr_bars(S):
    c = S[S.kind == "correlation"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 4.2)); ax.set_axisbelow(True)
    cols = [CAT[1] if "Dictionary only" in i or "plain LM" in i else CAT[0] for i in c["item"]]
    ax.barh(c["item"], c.pearson, color=cols, height=0.6)
    for y, v in enumerate(c.pearson): ax.text(v + (0.02 if v >= 0 else -0.02), y, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=8.5, color=INK)
    ax.axvline(0, color=MUTED, lw=0.8); ax.set_xlim(-1, 1); ax.set_xlabel("Pearson correlation across the 23 calls")
    ax.set_title("How closely the rule-based scores track the first approach")
    fig.tight_layout(); fig.savefig(FIG / "r2_agreement_bars.png"); plt.close(fig)


def fig_ceo_cfo(p):
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True)
    for a, sec, lab in ((ax[0], "prep", "Prepared remarks"), (ax[1], "qa", "Q&A answers")):
        a.plot(p.d, p[f"rule_ceo_{sec}"], color=CAT[0], lw=2, marker="o", ms=4, label="CEO (Klein)")
        a.plot(p.d, p[f"rule_cfo_{sec}"], color=CAT[1], lw=2, marker="s", ms=4, label="CFO (Mucic → Asam)")
        _cfo_line(a); a.axhline(0, color=MUTED, lw=0.8); a.set_title(f"Rule-based net ratio: {lab}")
    ax[0].set_ylabel("Net ratio (Pos−Neg)/(Pos+Neg)"); ax[0].legend(frameon=False, fontsize=8.5, loc="lower left")
    ax[1].annotate("CFO change\nMar 2023", (CFO_CHANGE, ax[1].get_ylim()[1]), xytext=(4, -24), textcoords="offset points", fontsize=8, color=DIV_NEG)
    fig.tight_layout(); fig.savefig(FIG / "r3_ceo_cfo_tone.png"); plt.close(fig)


def fig_cfo_slope(S):
    cs = S[S.kind == "cfo_switch"].set_index("item")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, sec, title in zip(axes, ("prep", "qa"), ("Prepared remarks", "Q&A answers")):
        for role, c, ls in (("cfo", CAT[1], "-"), ("ceo", CAT[0], ":")):
            h = cs.loc[f"rule_{role}_{sec}"]
            ax.plot([0, 1], [h.pre, h.post], color=c, ls=ls, lw=2.4 if role == "cfo" else 1.6, marker="o")
            ax.text(1.05, h.post, f"{role.upper()} {h['diff']:+.2f}" + (f" (p {h.p_perm:.3f})" if h.p_perm < 0.05 else f" (p {h.p_perm:.2f})"),
                    va="center", fontsize=9, color=INK)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Before Mar-2023\n(Mucic, 8 calls)", "After\n(Asam, 15 calls)"])
        ax.set_xlim(-0.2, 1.7); ax.set_title(title)
    axes[0].set_ylabel("Mean rule-based net ratio")
    fig.suptitle("CFO switch, PART A measure (solid = CFO, dotted = CEO as control; permutation p)", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout(); fig.savefig(FIG / "r4_cfo_switch.png"); plt.close(fig)


def fig_monitor(p):
    start = pd.Timestamp("2021-04-21")
    fig, ax = plt.subplots(3, 1, figsize=(13, 9.5), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 0.8, 1.1], hspace=0.3))
    for n, lab, c, lw in [("SAP.DE", "SAP (Xetra, EUR)", CAT[0], 2.2), ("GDAXI", "DAX", MUTED, 1.4), ("IGV", "US software ETF (IGV, USD)", CAT[1], 1.4)]:
        s = _px(n); s = s[s.index >= start]; ax[0].plot(s.index, 100 * s / s.iloc[0], color=c, lw=lw, label=lab)
    ax[0].set_ylabel("Index (21 Apr 2021 = 100)"); ax[0].legend(frameon=False, loc="upper left", fontsize=8.5)
    ax[0].set_title("1  Share price, indexed: SAP vs DAX vs US software")
    car = p.car_m1p1_vs_dax * 100
    ax[1].bar(p.d, car, width=40, color=[DIV_POS if v >= 0 else DIV_NEG for v in car]); ax[1].axhline(0, color=MUTED, lw=0.8)
    for q, r in p.iterrows():
        if abs(r.car_m1p1_vs_dax) > 0.07:
            ax[1].annotate(f"{q} {100 * r.car_m1p1_vs_dax:+.0f}%", (r.d, 100 * r.car_m1p1_vs_dax), xytext=(0, 4 if r.car_m1p1_vs_dax > 0 else -11),
                           textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    ax[1].set_ylabel("SAP minus DAX, %"); ax[1].set_title("2  Market reaction around each call (day before to day after, vs DAX)")
    ax[2].plot(p.d, p.rule_mgmt, color=CAT[0], lw=2, marker="o", ms=4, label="Management (CEO, CFO, IR)")
    ax[2].plot(p.d, p.rule_analyst, color=CAT[1], lw=2, marker="s", ms=4, label="Analyst questions")
    ax[2].axhline(0, color=MUTED, lw=0.8); ax[2].set_ylabel("Net ratio"); ax[2].legend(frameon=False, fontsize=8.5, loc="lower left")
    ax[2].set_title("3  Rule-based tone: how management talks vs how analysts ask")
    for a in ax: _cfo_line(a)
    fig.savefig(FIG / "r5_monitor.png", bbox_inches="tight"); plt.close(fig)


def fig_market(p):
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    for a, x, lab in ((ax[0], "rule_mgmt", "Management net ratio"), (ax[1], "rule_cfo", "CFO net ratio")):
        a.scatter(p[x], p.car_m1p1_vs_dax * 100, s=34, color=CAT[0], edgecolor=SURF, linewidth=1.2, zorder=3)
        r, pv = stats.spearmanr(p[x].astype(float), p.car_m1p1_vs_dax)
        a.axhline(0, color=MUTED, lw=0.8); a.set_xlabel(lab); a.set_title(f"{lab} vs call reaction: Spearman {r:+.2f} (p {pv:.2f})")
        for q in ("2025Q4", "2026Q1", "2025Q1"):
            a.annotate(q, (p.loc[q, x], p.loc[q, "car_m1p1_vs_dax"] * 100), xytext=(4, 3), textcoords="offset points", fontsize=8, color=INK)
    ax[0].set_ylabel("SAP minus DAX, day −1 to +1, %")
    fig.tight_layout(); fig.savefig(FIG / "r6_market.png"); plt.close(fig)


def fig_narrative(p, r2):
    fig, ax = plt.subplots(figsize=(13, 4.2))
    ax.plot(p.d, p.rule_mgmt, color=CAT[0], lw=2, marker="o", ms=4, label="Rule-based management tone")
    ax.plot(p.d, p.rule_fitted, color=MUTED, lw=1.5, ls="--", label="Tone predicted by KPIs + guidance")
    ax.fill_between(p.d, p.rule_fitted.astype(float), p.rule_mgmt.astype(float), color=CAT[6], alpha=0.18, label="Tone surprise")
    _cfo_line(ax); ax.set_ylabel("Net ratio"); ax.legend(frameon=False, fontsize=8.5, ncol=3, loc="lower left")
    ax.set_title(f"KPIs and guidance explain {r2:.0%} of the swings in rule-based tone")
    fig.tight_layout(); fig.savefig(FIG / "r7_narrative.png"); plt.close(fig)


def fig_rules(d, p):
    r = d["Context rule applied"].str.split(" + ", regex=False).explode()
    ch = d.loc[d["Base score"] != d["Final score"], "Context rule applied"].str.split(" + ", regex=False).explode().value_counts()
    ch = ch.drop(["Question", "Hypothetical", "Contrast"], errors="ignore").sort_values()
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw=dict(width_ratios=[1, 1.5]))
    ax[0].set_axisbelow(True); ax[0].barh(ch.index, ch.values, color=CAT[0], height=0.6)
    for y, v in enumerate(ch.values): ax[0].text(v + 8, y, f"{v:,}", va="center", fontsize=8.5, color=INK)
    ax[0].set_title("Words whose score a context rule changed"); ax[0].set_xlabel("Words, all 23 calls")
    ax[1].plot(p.d, p.lm_only_mgmt, color=MUTED, lw=1.6, ls="--", marker="o", ms=3, label="Dictionary only (base scores)")
    ax[1].plot(p.d, p.rule_mgmt, color=CAT[0], lw=2, marker="o", ms=4, label="After context rules (final)")
    _cfo_line(ax[1]); ax[1].set_ylabel("Management net ratio"); ax[1].legend(frameon=False, fontsize=8.5, loc="lower left")
    ax[1].set_title("What the context rules do to the call-level score")
    fig.tight_layout(); fig.savefig(FIG / "r8_context_rules.png"); plt.close(fig)


def build():
    FIG.mkdir(parents=True, exist_ok=True)
    p, d = panel(); S = comparison(p)
    p.drop(columns="d").to_csv("output/rule_vs_ai_panel.csv"); S.to_csv("output/rule_vs_ai_stats.csv", index=False)
    r2 = S[S.kind == "tone_surprise_r2"].r2.iloc[0]
    fig_compare(p); fig_corr_bars(S); fig_ceo_cfo(p); fig_cfo_slope(S); fig_monitor(p); fig_market(p); fig_narrative(p, r2); fig_rules(d, p)
    return p, S


if __name__ == "__main__":
    p, S = build(); print(S.round(3).to_string())
