"""Did SAP's scripted remarks become more 'AI-written'? An excess-vocabulary check.

Method (after Kobak et al. 2024, 'Delving into ChatGPT usage in academic writing through excess vocabulary', and
Liang et al. 2024 on LLM-modified text): LLM-assisted writing over-uses a set of style words ('delve', 'underscore',
'pivotal', 'seamless', 'leverage' ...). We count those words in management's PREPARED remarks (scripted, could be
drafted with AI help) and in management's Q&A ANSWERS (spoken live, a natural control), per call, and compare each
call with the pre-ChatGPT baseline (calls before 30 Nov 2022).

The output is an indicator, not proof: no detector can tell reliably whether a text was AI-written, the transcripts
are speech (and machine-transcribed), and some marker words are also ordinary software-marketing language.
'Excess paragraph share' is a lower-bound style estimate of the share of paragraphs whose wording moved toward LLM style.

    python -m earnings.ai_text_markers  -> output/ai_markers_per_call.csv, output/ai_markers_words.csv,
                                           output/figures_rules/r9_ai_markers.png
"""
import re, pathlib, numpy as np, pandas as pd, yaml
from scipy import stats
from earnings.transcripts_txt import call_turns
from earnings.figures2 import plt, INK, MUTED, SURF, CAT, DIV_NEG

CHATGPT = pd.Timestamp("2022-11-30")
# style words reported as over-used by LLMs (stems; content words such as 'AI', 'cloud', 'agent' deliberately excluded)
# ("tapestry" dropped: in these calls it is the customer Tapestry Inc.)
MARKERS = ["delv", "underscor", "showcas", "pivotal", "intricat", "meticulous", "commendabl", "realm",
           "testament", "foster", "streamlin", "seamless", "harness", "unlock", "empower", "elevat", "holistic",
           "comprehensive", "crucial", "robust", "leverag", "navigat", "enhanc", "boast", "groundbreak", "transformative",
           "unparallel", "invaluable", "noteworth", "paramount", "notably", "furthermore", "moreover", "additionally",
           "landscape", "embark", "endeavo", "vibrant", "nuanc", "bolster", "spearhead", "unwavering", "resonat",
           "game-chang", "cutting-edge", "ever-evolving", "synerg", "strategically", "align"]
MRX = re.compile(r"\b(" + "|".join(re.escape(m) for m in MARKERS) + r")[a-z-]*", re.I)
WRX = re.compile(r"[A-Za-z][A-Za-z'-]*")


def paragraphs(raw_dir="data/raw/stockanalysis"):
    cfg = yaml.safe_load(open("speakers.yaml")); out = []
    for f in sorted(pathlib.Path(raw_dir).glob("*.html")):
        title, date, turns, qa = call_turns(f, cfg)
        for i, t in enumerate(turns):
            if t["role"] not in ("CEO", "CFO", "other_mgmt"): continue
            for p in t["text"].split("\n"):
                n = len(WRX.findall(p))
                if n < 25: continue
                hits = [m.group(0).lower() for m in MRX.finditer(p)]
                out.append(dict(quarter=f.stem, date=pd.Timestamp(date), role=t["role"],
                                section="Prepared remarks" if i < qa else "Q&A", words=n, markers=len(hits),
                                has_marker=bool(hits), hits=" ".join(hits)))
    return pd.DataFrame(out)


def per_call(P):
    g = P.groupby(["quarter", "date", "section"]).agg(words=("words", "sum"), markers=("markers", "sum"),
                                                      paras=("words", "size"), marker_paras=("has_marker", "sum")).reset_index()
    g["per_1k"] = 1000 * g.markers / g.words; g["para_share"] = g.marker_paras / g.paras
    base = g[g.date < CHATGPT].groupby("section").apply(lambda h: h.marker_paras.sum() / h.paras.sum(), include_groups=False)
    g["baseline_share"] = g.section.map(base)
    g["excess_share"] = (g.para_share - g.baseline_share) / (1 - g.baseline_share)   # lower-bound style estimate
    return g


def word_table(P):
    P = P.assign(post=P.date >= CHATGPT); rows = []
    for sec, h in P.groupby("section"):
        w = h.groupby("post").words.sum()
        ex = h.assign(hit=h.hits.str.split()).explode("hit").dropna(subset=["hit"])
        ex["stem"] = ex.hit.map(lambda x: next(m for m in MARKERS if x.startswith(m)))
        c = ex.groupby(["stem", "post"]).size().unstack(fill_value=0).reindex(columns=[False, True], fill_value=0)
        for stem, r in c.iterrows():
            rows.append(dict(section=sec, marker=stem, pre_per_10k=1e4 * r[False] / w[False], post_per_10k=1e4 * r[True] / w[True]))
    t = pd.DataFrame(rows); t["ratio"] = (t.post_per_10k + 0.05) / (t.pre_per_10k + 0.05)
    return t


def tests(g):
    out = {}
    for sec, h in g.groupby("section"):
        a, b = h[h.date < CHATGPT].per_1k, h[h.date >= CHATGPT].per_1k
        out[sec] = dict(pre=a.mean(), post=b.mean(), mw_p=stats.mannwhitneyu(b, a, alternative="greater").pvalue,
                        trend_rho=stats.spearmanr(h.date.map(pd.Timestamp.toordinal), h.per_1k)[0],
                        trend_p=stats.spearmanr(h.date.map(pd.Timestamp.toordinal), h.per_1k)[1])
    w = g.pivot(index="date", columns="section", values="per_1k")
    d = w["Prepared remarks"] - w["Q&A"]
    out["diff"] = dict(pre=d[d.index < CHATGPT].mean(), post=d[d.index >= CHATGPT].mean(),
                       mw_p=stats.mannwhitneyu(d[d.index >= CHATGPT], d[d.index < CHATGPT], alternative="greater").pvalue)
    return out


def figure(g, wt, T, path="output/figures_rules/r9_ai_markers.png"):
    fig = plt.figure(figsize=(13, 8.6)); gs = fig.add_gridspec(2, 2, height_ratios=[1, 1], width_ratios=[1.6, 1], hspace=0.38, wspace=0.22)
    a0 = fig.add_subplot(gs[0, :]); a1 = fig.add_subplot(gs[1, 0]); a2 = fig.add_subplot(gs[1, 1])
    for k, (sec, lab) in enumerate((("Prepared remarks", "Prepared remarks (scripted)"), ("Q&A", "Q&A answers (live, control)"))):
        h = g[g.section == sec]
        a0.plot(h.date, h.per_1k, color=CAT[k], lw=2, marker="o" if k == 0 else "s", ms=4, label=lab)
        a1.plot(h.date, 100 * h.excess_share, color=CAT[k], lw=2, marker="o" if k == 0 else "s", ms=4, label=lab)
    for a in (a0, a1):
        a.axvline(CHATGPT, color=DIV_NEG, lw=1, ls="--")
    a0.annotate("ChatGPT launch\n30 Nov 2022", (CHATGPT, a0.get_ylim()[1]), xytext=(5, -26), textcoords="offset points", fontsize=8, color=DIV_NEG)
    p = T["Prepared remarks"]; q = T["Q&A"]
    a0.set_title(f"LLM-style words per 1,000 management words.  Prepared: {p['pre']:.1f} before vs {p['post']:.1f} after ChatGPT;  Q&A: {q['pre']:.1f} vs {q['post']:.1f}")
    a0.set_ylabel("Marker words per 1,000"); a0.legend(frameon=False, fontsize=8.5, loc="upper left")
    a1.axhline(0, color=MUTED, lw=0.8); a1.set_ylabel("% of paragraphs, above baseline")
    a1.set_title("Excess share of paragraphs with LLM-style wording (lower-bound estimate)")
    top = wt[wt.section == "Prepared remarks"].assign(d=lambda x: x.post_per_10k - x.pre_per_10k).sort_values("d").tail(10)
    y = np.arange(len(top))
    a2.hlines(y, top.pre_per_10k, top.post_per_10k, color=MUTED, lw=1.5)
    a2.plot(top.pre_per_10k, y, "o", color=MUTED, ms=6, label="Before ChatGPT")
    a2.plot(top.post_per_10k, y, "o", color=CAT[0], ms=7, label="After")
    a2.set_yticks(y); a2.set_yticklabels([m + "…" for m in top.marker]); a2.set_xlabel("Per 10,000 prepared-remark words")
    a2.set_title("Biggest risers in prepared remarks"); a2.legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("Did SAP's scripted remarks drift toward LLM-style wording?  (excess-vocabulary method; indicator, not proof)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def build():
    P = paragraphs(); g = per_call(P); wt = word_table(P); T = tests(g)
    g.to_csv("output/ai_markers_per_call.csv", index=False); wt.sort_values(["section", "ratio"], ascending=[True, False]).to_csv("output/ai_markers_words.csv", index=False)
    pathlib.Path("output/figures_rules").mkdir(parents=True, exist_ok=True); figure(g, wt, T)
    return P, g, wt, T


if __name__ == "__main__":
    P, g, wt, T = build()
    print({k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in T.items()})
    print(g.pivot(index="quarter", columns="section", values=["per_1k", "excess_share"]).round(3).to_string())
    print(wt[wt.section == "Prepared remarks"].assign(d=lambda x: x.post_per_10k - x.pre_per_10k).sort_values("d").tail(12).round(2).to_string())
