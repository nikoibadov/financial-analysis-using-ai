import numpy as np, pandas as pd, yaml, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from .analysis import CFO_CHANGE, DIM_LABEL
OUT = "output/figures"
PAL = ["#1f4e79", "#2e86c1", "#85c1e9", "#117a65", "#52be80", "#d4ac0d", "#f5b041", "#e67e22", "#c0392b", "#8e44ad", "#bb8fce", "#7f8c8d", "#34495e", "#a04000"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})

def _topics():
    return [t for t in yaml.safe_load(open("topic_taxonomy.yaml"))["topics"] if t["id"] != "T00"]

def _events():
    ev = pd.read_csv("output/events.csv"); ev["date"] = pd.to_datetime(ev["date"]); return ev.sort_values("date").reset_index(drop=True)

def _xpos(calls):
    d = pd.to_datetime(calls).map(pd.Timestamp.toordinal).values.astype(float)
    return d, (lambda dt: np.interp(pd.Timestamp(dt).toordinal(), d, np.arange(len(d))))

def _annotate(ax, ev, pos, y_frac=1.0, numbered=True, color="#333"):
    for i, e in ev.iterrows():
        x = pos(e.date); ax.axvline(x, color=("#c0392b" if e.type == "exec" else "#999"), lw=0.9 if e.type == "exec" else 0.6, ls="--" if e.type == "exec" else ":", zorder=0)
        if numbered: ax.annotate(str(i + 1), (x, y_frac), xycoords=("data", "axes fraction"), xytext=(0, 2 + 8 * (i % 2)), textcoords="offset points", ha="center", va="bottom", fontsize=7,
                                 color="#c0392b" if e.type == "exec" else color, fontweight="bold")

def _event_key(ev):
    return "  ".join(f"{i+1} {e.date:%b-%y} {e.label}" for i, e in ev.iterrows())

def fig_topics(shares):
    tp = _topics(); calls = shares.index.get_level_values("call_date"); q = shares.index.get_level_values("quarter")
    fig, ax = plt.subplots(figsize=(13, 6.8)); x = np.arange(len(shares)); bottom = np.zeros(len(shares))
    for k, t in enumerate(tp):
        v = shares[t["id"]].values if t["id"] in shares else np.zeros(len(shares))
        ax.bar(x, v, bottom=bottom, color=PAL[k], width=0.85, label=f'{t["id"]} {t["name"]}'); bottom += v
    ax.set_xticks(x); ax.set_xticklabels(q, rotation=60, ha="right"); ax.set_ylim(0, 100); ax.set_ylabel("Share of management words (%)"); ax.set_xlim(-.6, len(x) - .4)
    _, pos = _xpos(calls); ev = _events()
    for i, e in ev.iterrows():
        xx = pos(e.date); ax.axvline(xx, color="white" if e.type != "exec" else "black", lw=1.2, ls="--"); ax.annotate(str(i + 1), (xx, 1.0), xycoords=("data", "axes fraction"), xytext=(0, 3 + 8 * (i % 2)), textcoords="offset points", ha="center", fontsize=7.5, fontweight="bold", color="#c0392b" if e.type == "exec" else "#333")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=8, handlelength=1.2)
    ax.set_title("SAP earnings calls: topic mix per call (CEO, CFO and other management, shares sum to 100%)", loc="left", fontsize=11, fontweight="bold", pad=24)
    fig.text(0.01, 0.005, _wrap(_event_key(ev), 190), fontsize=6.5, va="bottom", color="#444"); fig.subplots_adjust(bottom=0.28, right=0.66)
    fig.savefig(f"{OUT}/fig1_topic_shares.png"); plt.close(fig)

def _wrap(s, n):
    import textwrap; return "\n".join(textwrap.wrap(s, n))

def fig_tone(tone):
    tone = tone.copy(); tone["date"] = pd.to_datetime(tone.call_date); calls = sorted(tone.call_date.unique()); _, pos = _xpos(calls); ev = _events()
    dims = ["sentiment", "confidence", "forward_looking", "defensiveness"]; col = {"prepared": "#1f4e79", "qa": "#e67e22"}
    fig, axes = plt.subplots(4, 2, figsize=(13, 11), sharex=True)
    for r, d in enumerate(dims):
        for c, role in enumerate(["CEO", "CFO"]):
            ax = axes[r, c]
            for sec in ("prepared", "qa"):
                g = tone[(tone.role == role) & (tone.section == sec) & (tone.dimension == d)].sort_values("date")
                if g.empty: continue
                ax.plot([pos(x) for x in g.call_date], g.score, marker="o", ms=3.5, lw=1.4, color=col[sec], label="Prepared remarks" if sec == "prepared" else "Q&A")
            ax.axhline(0, color="#bbb", lw=0.6); ax.axvline(pos(CFO_CHANGE), color="#c0392b", lw=1.4, ls="--")
            ax.set_ylim(-1, 1); ax.set_title(f"{role}: {DIM_LABEL[d]}", loc="left", fontsize=9.5, fontweight="bold")
            if r == 0: ax.annotate("CFO change\nMucic→Asam (7 Mar 2023)" if c == 1 else "CFO change\n(CEO unchanged)", (pos(CFO_CHANGE), 0.98), xycoords=("data", "axes fraction"), xytext=(4, -2), textcoords="offset points", fontsize=7, color="#c0392b", va="top")
            if r == 0 and c == 0: ax.legend(frameon=False, fontsize=8, loc="lower left")
    qmap = tone.drop_duplicates("call_date").set_index("call_date").quarter
    for ax in axes[3]: ax.set_xticks(range(len(calls))); ax.set_xticklabels([qmap[x] for x in calls], rotation=60, ha="right", fontsize=7)
    for ax in axes[:3].ravel(): ax.set_xticks(range(len(calls)))
    fig.suptitle("CEO vs CFO tone by call: scores in [-1, +1]; red dashed line = change of CFO", x=0.01, ha="left", fontsize=11.5, fontweight="bold")
    fig.text(0.01, 0.005, "Evasiveness: higher = more defensive/evasive (Q&A answers only). x-axis = call date order (equal spacing per call). Source: output/tone_per_call.csv", fontsize=7, color="#444")
    fig.tight_layout(rect=[0, 0.02, 1, 0.97]); fig.savefig(f"{OUT}/fig2_tone_ceo_cfo.png"); plt.close(fig)

def fig_exec_change(res):
    r = res[(res.section.isin(["prepared", "qa"]))].copy(); r["lab"] = r.role + " " + r.section.map({"prepared": "prep", "qa": "Q&A"}) + " · " + r.dimension.map(DIM_LABEL)
    fig, ax = plt.subplots(figsize=(9, 7)); r = r.sort_values(["role", "section", "dimension"], ascending=[True, True, True]); y = np.arange(len(r))
    ax.barh(y, r["diff"], color=["#c0392b" if ro == "CFO" else "#7f8c8d" for ro in r.role]); ax.set_yticks(y); ax.set_yticklabels(r.lab, fontsize=8); ax.axvline(0, color="k", lw=.8)
    for yi, (d, p) in enumerate(zip(r["diff"], r.p_perm)): ax.text(d + (0.012 if d >= 0 else -0.012), yi, ("p<.01" if p < 0.01 else f"p={p:.2f}"), va="center", ha="left" if d >= 0 else "right", fontsize=7)
    ax.set_xlabel("Mean score after 7 Mar 2023 minus before (scale -1..+1)"); ax.set_title("Tone change around the CFO switch (CFO red, CEO as no-switch control, grey)", loc="left", fontweight="bold", fontsize=10.5)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig3_exec_change_prepost.png"); plt.close(fig)

def fig_glossary(freq, terms_order):
    n = len(terms_order); cols = 4; rows = -(-n // cols); calls = sorted(freq.call_date.unique()); _, pos = _xpos(calls)
    fig, axes = plt.subplots(rows, cols, figsize=(13, 2.0 * rows + 1), sharex=True); axes = axes.ravel()
    for ax, term in zip(axes, terms_order):
        g = freq[freq.term == term].sort_values("call_date"); ax.fill_between([pos(x) for x in g.call_date], g.per_1k_words, color="#2e86c1", alpha=.35); ax.plot([pos(x) for x in g.call_date], g.per_1k_words, color="#1f4e79", lw=1.2)
        ax.axvline(pos(CFO_CHANGE), color="#c0392b", lw=.8, ls="--"); ax.set_title(term, fontsize=8.5, loc="left", fontweight="bold"); ax.tick_params(labelsize=6.5)
    for ax in axes[n:]: ax.axis("off")
    for ax in axes[-cols:]: ax.set_xticks(range(0, len(calls), 4)); ax.set_xticklabels([pd.Timestamp(calls[i]).strftime("%b-%y") for i in range(0, len(calls), 4)], fontsize=6.5)
    fig.suptitle("Analyst-question glossary: mentions per 1,000 analyst words per call (red dashed = CFO change)", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, .96]); fig.savefig(f"{OUT}/fig4_glossary_small_multiples.png"); plt.close(fig)

def fig_storyline(shares, tone):
    calls = list(shares.index.get_level_values("call_date")); q = list(shares.index.get_level_values("quarter")); _, pos = _xpos(calls); ev = _events(); xs = np.arange(len(calls))
    fig, axes = plt.subplots(3, 1, figsize=(13, 10), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1.2, 1]))
    ax = axes[0]
    groups = {"Cloud backlog & growth (T01)": ["T01"], "RISE / S/4 migration (T02)": ["T02"], "AI + data platform (T03+T04)": ["T03", "T04"], "Restructuring & cost (T05+T06)": ["T05", "T06"], "Macro & FX (T09)": ["T09"], "Guidance (T08)": ["T08"]}
    cc = ["#1f4e79", "#117a65", "#8e44ad", "#c0392b", "#e67e22", "#7f8c8d"]
    for (nm, ids), c in zip(groups.items(), cc): ax.plot(xs, sum(shares[i] for i in ids if i in shares), marker="o", ms=3, lw=1.6, color=c, label=nm)
    ax.set_ylabel("Topic share (%)"); ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.28)); _annotate(ax, ev, pos, 1.0)
    ax = axes[1]; t = tone.copy()
    for role, c in (("CEO", "#1f4e79"), ("CFO", "#e67e22")):
        for dim, ls in (("sentiment", "-"), ("confidence", "--")):
            g = t[(t.role == role) & (t.dimension == dim)].groupby("call_date").apply(lambda h: np.average(h.score, weights=h.words), include_groups=False).reindex(calls)
            ax.plot(xs, g.values, ls=ls, color=c, lw=1.5, label=f"{role} {dim}")
    ax.axhline(0, color="#bbb", lw=.6); ax.set_ylabel("Tone (-1..+1)\nprepared + Q&A"); ax.legend(frameon=False, fontsize=7.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.0)); ax.set_ylim(-0.05, 0.9); _annotate(ax, ev, pos, 1.0, numbered=False)
    ax = axes[2]; ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0, 1, "Events (numbers = markers above)", fontsize=9, fontweight="bold", va="top"); half = -(-len(ev) // 2)
    for i, e in ev.iterrows(): ax.text(0 if i < half else 0.5, 0.88 - (i % half) * 0.12, f"{i+1}. {e.date:%b %Y} [{e.type}] {e.label}", fontsize=7.6, va="top", transform=ax.transAxes)
    axes[1].set_xticks(xs); axes[1].set_xticklabels(q, rotation=60, ha="right", fontsize=7); axes[1].tick_params(labelbottom=True)
    fig.suptitle("Storyline: topic shifts, tone shifts and events (SAP, Q1 2021 – Q3 2026)", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, .97]); fig.savefig(f"{OUT}/fig5_summary_storyline.png"); plt.close(fig)
