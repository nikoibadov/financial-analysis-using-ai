"""Creative + finance-comparison figures (static PNGs for the deck). Palette: validated reference palette (dataviz skill), light mode."""
import numpy as np, pandas as pd, yaml, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.colors import LinearSegmentedColormap
OUT = "output/figures"
INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1", "#fcfcfb"
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
BLUE = LinearSegmentedColormap.from_list("seq", ["#f4f8fd", "#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#104281", "#0d366b"])
DIV_NEG, DIV_POS, DIV_MID = "#e34948", "#2a78d6", "#f0efec"
FAMILIES = [("Cloud backlog & growth", ["T01"]), ("Core ERP migration & LoB", ["T02", "T11", "T13"]), ("AI & data platform", ["T03", "T04"]),
            ("Profitability & cash", ["T05", "T07"]), ("Restructuring & portfolio", ["T06", "T10"]), ("Guidance & go-to-market", ["T08", "T12"]), ("Macro & regulation", ["T09", "T14"])]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "figure.dpi": 140, "axes.titleweight": "bold", "axes.titlesize": 10, "axes.titlelocation": "left"})
def _names(): return {t["id"]: t["name"] for t in yaml.safe_load(open("topic_taxonomy.yaml"))["topics"]}
def _events(): e = pd.read_csv("output/events.csv"); e["date"] = pd.to_datetime(e.date); return e.sort_values("date").reset_index(drop=True)
def _px(n): d = pd.read_csv(f"data/market/{n}.csv", index_col=0, parse_dates=True).Close.dropna(); return d
def _fam(sh):
    return pd.DataFrame({n: sum(sh[i] for i in ids if i in sh) for n, ids in FAMILIES}, index=sh.index)

def fig_ekg():
    """Shared-timeline 'monitor': price (indexed) | call-window abnormal return | tone vs analyst scepticism | topic families."""
    p = pd.read_csv("output/call_panel.csv"); p["d"] = pd.to_datetime(p.call_date)
    sh = pd.read_csv("output/topic_shares_per_call.csv"); sh["d"] = pd.to_datetime(sh.call_date); fam = _fam(sh.set_index("d"))
    start = pd.Timestamp("2021-04-21"); ev = _events()
    fig, ax = plt.subplots(4, 1, figsize=(13, 12.5), sharex=True, gridspec_kw=dict(height_ratios=[1.3, 0.8, 1.0, 1.3], hspace=0.28))
    for (n, lab, c, lw) in [("SAP.DE", "SAP (Xetra, EUR)", CAT[0], 2.2), ("GDAXI", "DAX", MUTED, 1.4), ("IGV", "US software ETF (IGV, USD)", CAT[1], 1.4)]:
        s = _px(n); s = s[s.index >= start]; ax[0].plot(s.index, 100 * s / s.iloc[0], color=c, lw=lw, label=lab)
    sap = _px("SAP.DE")
    for d in p.d:
        v = sap[sap.index < d].iloc[-1] / sap[sap.index >= start].iloc[0] * 100; ax[0].plot(d, v, "o", ms=6, mfc=SURF, mec=CAT[0], mew=1.6, zorder=5)
    ax[0].set_ylabel("Index (21 Apr 2021 = 100)"); ax[0].legend(frameon=False, loc="upper left", fontsize=8.5); ax[0].set_title("1  Share price, indexed: SAP vs DAX vs US software (rings = earnings-call days; numbers = events)", pad=22)
    last = _px("SAP.DE"); ax[0].annotate(f"SAP {100*last.iloc[-1]/last[last.index>=start].iloc[0]:.0f}", (last.index[-1], 100*last.iloc[-1]/last[last.index>=start].iloc[0]), xytext=(4, 0), textcoords="offset points", fontsize=8, color=INK)
    car = p.car_m1p1_vs_dax * 100
    ax[1].bar(p.d, car, width=40, color=[DIV_POS if v >= 0 else DIV_NEG for v in car]); ax[1].axhline(0, color=MUTED, lw=0.8)
    for _, r in p.iterrows():
        if abs(r.car_m1p1_vs_dax) > 0.07: ax[1].annotate(f"{r.quarter} {100*r.car_m1p1_vs_dax:+.0f}%", (r.d, 100 * r.car_m1p1_vs_dax), xytext=(0, 4 if r.car_m1p1_vs_dax > 0 else -11), textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    ax[1].set_ylabel("SAP minus DAX, %"); ax[1].set_title("2  Market reaction around each call (day before to day after, vs DAX)")
    ax[2].plot(p.d, p.mgmt_sentiment, color=CAT[0], lw=2, marker="o", ms=4, label="Management sentiment (CEO+CFO)")
    ax[2].plot(p.d, p.analyst_scepticism, color=CAT[1], lw=2, marker="s", ms=4, label="Analyst scepticism (questions)")
    ax[2].plot(p.d, p.tone_surprise, color=CAT[6], lw=1.4, ls="-", marker=".", label="Tone surprise (sentiment not explained by KPIs)")
    ax[2].axhline(0, color=MUTED, lw=0.8); ax[2].set_ylim(-0.3, 1.0); ax[2].set_ylabel("Score (-1..+1)"); ax[2].legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
    ax[2].set_title("3  How management talks vs how analysts ask")
    ys = np.vstack([fam[c].values for c in fam.columns]); ax[3].stackplot(fam.index, ys, colors=CAT[:7], labels=fam.columns, edgecolor=SURF, linewidth=0.8)
    ax[3].set_ylim(0, 100); ax[3].set_ylabel("Share of mgmt words, %"); ax[3].legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax[3].set_title("4  What management talks about (topic families)")
    for a in ax:
        for i, e in ev.iterrows():
            a.axvline(e.date, color=("#d03b3b" if e.type == "exec" else MUTED), lw=0.9 if e.type == "exec" else 0.6, alpha=0.9 if e.type == "exec" else 0.5, zorder=0)
    for i, e in ev.iterrows(): ax[0].annotate(str(i + 1), (e.date, 1.0), xycoords=("data", "axes fraction"), xytext=(0, 2 + 7 * (i % 2)), textcoords="offset points", ha="center", fontsize=7, color="#d03b3b" if e.type == "exec" else INK2, fontweight="bold")
    ax[3].xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); ax[3].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.suptitle("SAP earnings-call monitor, 2021-2026: price, reaction, tone and topics on one timeline", x=0.01, y=0.99, ha="left", fontsize=13, fontweight="bold", color=INK)
    key = "   ".join(f"{i+1} {e.date:%b-%y} {e.label}" for i, e in ev.iterrows())
    import textwrap; fig.text(0.01, 0.005, "\n".join(textwrap.wrap("Events: " + key, 220)), fontsize=6.8, color=INK2)
    fig.subplots_adjust(top=0.915, bottom=0.10, left=0.07, right=0.97); fig.savefig(f"{OUT}/fig6_call_monitor.png"); plt.close(fig)

def fig_heatmap():
    sh = pd.read_csv("output/topic_shares_per_call.csv").set_index("quarter").drop(columns="call_date"); nm = _names()
    order = sh.mean().sort_values(ascending=False).index; M = sh[order].T
    fig, ax = plt.subplots(figsize=(13, 6.2)); im = ax.imshow(M.values, aspect="auto", cmap=BLUE, vmin=0, vmax=40); ax.grid(False)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([f"{i}  {nm[i]}" for i in order], fontsize=8.5); ax.set_xticks(range(M.shape[1])); ax.set_xticklabels(M.columns, rotation=60, ha="right", fontsize=8)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            if v >= 20: ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white")
    cx = list(M.columns).index("2023Q1") - 0.5; ax.axvline(cx, color="#d03b3b", lw=1.5); ax.text(cx + 0.15, M.shape[0] - 0.6, "Asam becomes CFO", color="#d03b3b", fontsize=8, va="bottom")
    cb = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01); cb.set_label("% of management words", color=INK2); cb.outline.set_visible(False)
    ax.set_title("Topic heat per call (% of management words; cells >= 20% labelled)\nAI rises from zero to the largest topic while RISE/S4 migration fades", fontsize=11)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig7_topic_heatmap.png"); plt.close(fig)

def fig_talk_vs_ask():
    ov = pd.read_csv("output/attention_gap_overall.csv"); nm = _names(); ov = ov[ov.topic != "T00"].sort_values("gap_analyst_minus_mgmt")
    fig, ax = plt.subplots(figsize=(10, 6.5)); y = np.arange(len(ov))
    for yi, (_, r) in zip(y, ov.iterrows()):
        ax.plot([r.mgmt_share, r.analyst_share], [yi, yi], color=GRID, lw=3, zorder=1, solid_capstyle="round")
    ax.scatter(ov.mgmt_share, y, s=70, color=CAT[0], zorder=3, label="Management talks (share of answer + prepared words)")
    ax.scatter(ov.analyst_share, y, s=70, color=CAT[1], marker="s", zorder=3, label="Analysts ask (share of question words)")
    ax.set_yticks(y); ax.set_yticklabels([f"{nm[t]}" for t in ov.topic], fontsize=8.5); ax.set_xlabel("Average share per call, %")
    for yi, (_, r) in zip(y, ov.iterrows()):
        ax.text(max(r.mgmt_share, r.analyst_share) + 0.6, yi, f"{r.gap_analyst_minus_mgmt:+.1f} pp", va="center", fontsize=7.5, color=INK2)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.09), ncol=2, fontsize=8.5)
    fig.suptitle("Talk vs ask: analysts over-weight macro, backlog, legacy revenue and guidance;\nmanagement over-weights migration, go-to-market, AI and margins", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93]); fig.savefig(f"{OUT}/fig8_talk_vs_ask.png"); plt.close(fig)

def fig_qa_alignment():
    f = pd.read_csv("output/question_to_answer_flow.csv"); nm = _names(); tops = [t for t in sorted(nm) if t != "T00"]
    M = f.pivot_table(index="q_topic", columns="topic", values="words", aggfunc="sum", fill_value=0).reindex(index=tops, columns=tops + ["T00"], fill_value=0)
    M = M.drop(columns="T00"); R = M.div(M.sum(1).replace(0, np.nan), axis=0) * 100
    fig, ax = plt.subplots(figsize=(10.5, 8)); im = ax.imshow(R.values, cmap=BLUE, vmin=0, vmax=100); ax.grid(False)
    ax.set_xticks(range(len(tops))); ax.set_xticklabels(tops, fontsize=8); ax.set_yticks(range(len(tops))); ax.set_yticklabels([f"{t} {nm[t][:30]}" for t in tops], fontsize=8)
    for i in range(len(tops)):
        for j in range(len(tops)):
            v = R.values[i, j]
            if v >= 12: ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white" if v > 45 else INK)
    ax.set_xlabel("Topic of management's answer"); ax.set_ylabel("Topic of the analyst's question")
    qa = pd.read_csv("output/question_answer_pairs.csv"); b = qa[qa.q_topic == "T01"]
    incl = 100 * (b.aligned * b.words).sum() / b.words.sum()
    ax.set_title(f"Do they answer what is asked? Row = question topic, cells = % of answer words by topic.\nDiagonal = on-topic (primary topic). Backlog questions get the least on-topic answers ({R.loc['T01', 'T01']:.0f}% primary; {incl:.0f}% incl. secondary topic)", fontsize=10)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01); cb.outline.set_visible(False); cb.set_label("% of answer words", color=INK2)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig9_question_answer_alignment.png"); plt.close(fig)

def fig_market_scatter():
    p = pd.read_csv("output/call_panel.csv"); ml = pd.read_csv("output/tone_vs_market.csv")
    pairs = [("tone_surprise", "Tone surprise (sentiment not explained by KPIs)"), ("cfo_sentiment", "CFO sentiment"), ("analyst_scepticism", "Analyst scepticism"), ("ccb_growth", "Backlog (CCB) growth stated in call, %")]
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.4), sharey=True)
    for ax, (x, lab) in zip(axes, pairs):
        post = p.call_date >= "2023-03-07"
        ax.scatter(p[x][~post], 100 * p.car_m1p1_vs_dax[~post], s=46, color=CAT[1], label="Mucic era", zorder=3)
        ax.scatter(p[x][post], 100 * p.car_m1p1_vs_dax[post], s=46, color=CAT[0], label="Asam era", zorder=3)
        b = np.polyfit(p[x], 100 * p.car_m1p1_vs_dax, 1); xs = np.linspace(p[x].min(), p[x].max(), 20); ax.plot(xs, np.polyval(b, xs), color=MUTED, lw=1.2)
        r = ml[(ml.outcome == "car_m1p1_vs_dax") & (ml.signal == x)].iloc[0]
        ax.set_title(f"{lab}\nSpearman {r.spearman:+.2f}, p={r.p:.2f}", fontsize=9); ax.axhline(0, color=MUTED, lw=0.7)
        for _, rr in p.iterrows():
            if abs(rr.car_m1p1_vs_dax) > 0.07: ax.annotate(rr.quarter, (rr[x], 100 * rr.car_m1p1_vs_dax), xytext=(3, 3), textcoords="offset points", fontsize=7, color=INK2)
    axes[0].set_ylabel("Call-window return vs DAX, %"); axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Does tone move the stock? Only CFO sentiment is nominally significant - and inversely (upbeat CFO, weaker reaction). 30 tests on 23 calls: expect 1-2 hits by chance", x=0.01, ha="left", fontsize=11.5, fontweight="bold")
    fig.tight_layout(); fig.savefig(f"{OUT}/fig10_tone_vs_market.png"); plt.close(fig)

def fig_kpi_vs_talk():
    p = pd.read_csv("output/call_panel.csv"); p["d"] = pd.to_datetime(p.call_date); sh = pd.read_csv("output/topic_shares_per_call.csv")
    fig, ax = plt.subplots(3, 1, figsize=(12, 8.2), sharex=True)
    ax[0].plot(p.d, p.ccb_growth, color=CAT[0], lw=2, marker="o", ms=4, label="Current cloud backlog growth"); ax[0].plot(p.d, p.cloud_revenue_growth, color=CAT[2], lw=2, marker="o", ms=4, label="Cloud revenue growth")
    ax[0].plot(p.d, p.cloud_erp_suite_growth, color=CAT[6], lw=2, marker="o", ms=4, label="Cloud ERP Suite growth"); ax[0].set_ylabel("YoY growth, % (as stated in call)"); ax[0].legend(frameon=False, fontsize=8, ncol=3)
    ax[0].set_title("Fundamentals management reported (extracted from the calls)")
    ax[1].plot(p.d, sh.T01, color=CAT[0], lw=2, marker="o", ms=4, label="Talk share: cloud backlog & growth (T01)"); ax[1].plot(p.d, sh.T03 + sh.T04, color=CAT[2], lw=2, marker="o", ms=4, label="Talk share: AI & data platform (T03+T04)")
    ax[1].set_ylabel("% of mgmt words"); ax[1].legend(frameon=False, fontsize=8); ax[1].set_title("What they chose to talk about")
    ax[2].plot(p.d, p.mgmt_sentiment, color=CAT[0], lw=2, marker="o", ms=4, label="Management sentiment"); ax[2].plot(p.d, p.tone_fitted, color=MUTED, lw=1.5, ls="--", label="Sentiment predicted by KPIs + guidance")
    ax[2].fill_between(p.d, p.tone_fitted, p.mgmt_sentiment, color=CAT[6], alpha=0.18, label="Tone surprise"); ax[2].set_ylabel("Score (-1..+1)"); ax[2].legend(frameon=False, fontsize=8, ncol=3)
    ok = p[["mgmt_sentiment", "tone_fitted"]].dropna(); r2 = np.corrcoef(ok.mgmt_sentiment, ok.tone_fitted)[0, 1] ** 2
    ax[2].set_title(f"How they said it: actual vs KPI-predicted sentiment (R² = {r2:.2f})")
    ax[2].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.suptitle("As backlog growth plateaued (~29% -> 25-26%), the narrative shifted to AI", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(); fig.savefig(f"{OUT}/fig11_kpis_vs_narrative.png"); plt.close(fig)

def fig_robustness():
    g = pd.read_csv("output/lm_vs_llm_call_role.csv"); lk = pd.read_csv("output/lookahead_probe.csv"); lda = pd.read_csv("output/lda_vs_llm_summary.csv").iloc[0]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    for role, c in (("CEO", CAT[0]), ("CFO", CAT[1])):
        h = g[g.role == role]; ax[0].scatter(h.lm_net_tone, h.sentiment / 2, s=40, color=c, label=role)
    from scipy.stats import spearmanr
    ax[0].set_xlabel("Loughran-McDonald net tone (dictionary)"); ax[0].set_ylabel("LLM sentiment (-1..+1)"); ax[0].legend(frameon=False)
    ax[0].set_title(f"Dictionary vs LLM sentiment, call x role\nSpearman {spearmanr(g.lm_net_tone, g.sentiment)[0]:.2f} (n={len(g)})", fontsize=9.5)
    C = pd.crosstab(lk.true, lk.year).reindex(index=range(2021, 2027), columns=range(2021, 2027), fill_value=0)
    ax[1].imshow(C.values, cmap=BLUE); ax[1].grid(False); ax[1].set_xticks(range(6)); ax[1].set_xticklabels(C.columns); ax[1].set_yticks(range(6)); ax[1].set_yticklabels(C.index)
    for i in range(6):
        for j in range(6):
            if C.values[i, j]: ax[1].text(j, i, C.values[i, j], ha="center", va="center", fontsize=8, color="white" if C.values[i, j] > 10 else INK)
    ax[1].set_xlabel("Year guessed by the model"); ax[1].set_ylabel("True year")
    ax[1].set_title(f"Look-ahead probe: 'blind' passages are datable\nexact year {100*(lk.err==0).mean():.0f}% (chance 17%), within 1 yr {100*(lk.err<=1).mean():.0f}%", fontsize=9.5)
    sd = pd.read_csv("output/lda_seed_sensitivity.csv"); nm = _names()
    tops = [c for c in sd.columns if c.startswith("T")]; med = sd[tops].median().sort_values(); tops = list(med.index)
    for y, tp in enumerate(tops):
        ax[2].scatter(sd[tp], np.full(len(sd), y) + np.linspace(-0.18, 0.18, len(sd)), s=12, color="#b7d3f6", zorder=2)
        ax[2].plot([med[tp]] * 2, [y - 0.32, y + 0.32], color=CAT[0], lw=2.5, zorder=3)
        ax[2].text(1.02, y, f"{med[tp]:.2f}", va="center", fontsize=7.5, color=INK2, transform=ax[2].get_yaxis_transform())
    ax[2].set_yticks(range(len(tops))); ax[2].set_yticklabels([f"{t} {nm[t][:24]}" for t in tops], fontsize=7)
    ax[2].axvline(0, color=MUTED, lw=.8); ax[2].set_xlim(-0.4, 1); ax[2].set_xlabel("Correlation of topic share over 23 calls\n(dots = 10 seeds, bar = median)")
    ax[2].set_title(f"LDA (14 topics) vs LLM, 10 random seeds\nmedian NMI {sd.nmi.median():.2f}; backlog replicates weakly", fontsize=9.5)
    fig.suptitle("Robustness checks from the literature", x=0.01, ha="left", fontsize=12, fontweight="bold"); fig.tight_layout(); fig.savefig(f"{OUT}/fig12_robustness.png"); plt.close(fig)

def fig_cfo_slope():
    r = pd.read_csv("output/exec_change_results.csv"); lab = {"sentiment": "Sentiment", "confidence": "Confidence", "forward_looking": "Forward-looking", "defensiveness": "Evasiveness"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    for ax, sec in zip(axes, ["prepared", "qa"]):
        labels = []
        for k, (dim, c) in enumerate(zip(lab, CAT[:4])):
            for role, ls, alpha in (("CFO", "-", 1), ("CEO", ":", 0.6)):
                h = r[(r.role == role) & (r.section == sec) & (r.dimension == dim)]
                if h.empty: continue
                h = h.iloc[0]; ax.plot([0, 1], [h.mean_pre, h.mean_post], ls=ls, color=c, lw=2.2 if role == "CFO" else 1.4, alpha=alpha, marker="o")
                if role == "CFO": labels.append([h.mean_post, f"{lab[dim]} {h['diff']:+.2f}" + (" *" if h.p_perm < 0.05 else "")])
        labels.sort(); 
        for i in range(1, len(labels)):
            labels[i][0] = max(labels[i][0], labels[i - 1][0] + 0.07)
        for y, txt in labels: ax.text(1.04, y, txt, va="center", fontsize=8, color=INK)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Before Mar-2023\n(Mucic, 8 calls)", "After\n(Asam, 15 calls)"]); ax.set_xlim(-0.2, 1.55); ax.axhline(0, color=MUTED, lw=0.7)
        ax.set_title({"prepared": "Prepared remarks", "qa": "Q&A"}[sec])
    axes[0].set_ylabel("Mean score (-1..+1)")
    fig.suptitle("CFO tone before vs after the switch (solid = CFO, dotted = CEO as control; * permutation p<0.05)", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout(); fig.savefig(f"{OUT}/fig13_cfo_switch_slope.png"); plt.close(fig)

def all_figs():
    for f in (fig_ekg, fig_heatmap, fig_talk_vs_ask, fig_qa_alignment, fig_market_scatter, fig_kpi_vs_talk, fig_robustness, fig_cfo_slope): f()
