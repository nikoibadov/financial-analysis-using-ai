import pathlib, yaml, pandas as pd
from .parse import build_corpus, build_passages
from .completeness import inventory
OUT = pathlib.Path("output")

def stage_parse():
    OUT.mkdir(exist_ok=True)
    d = build_corpus(); d["split_flag"] = d["split_flag"].fillna("")
    cols = ["turn_id","quarter","call_date","speaker","speaker_raw","title_raw","role","section","words","split_flag","text"]
    d[cols].to_csv(OUT / "corpus_turns.csv", index=False)
    p = build_passages(d); p.to_csv(OUT / "corpus_passages.csv", index=False)
    return d, p

def stage_completeness(d):
    inv = inventory(d); inv.to_csv(OUT / "call_inventory.csv", index=False)
    lines = ["# Gaps and data-quality log\n",
      "Source: StockAnalysis.com transcript pages (transcripts provided by Quartr). One source throughout so speaker names/titles follow one convention.\n",
      f"Sample: {inv.quarter.iloc[0]} to {inv.quarter.iloc[-1]} = {len(inv)} calls (continuous quarterly series).\n",
      "## Handled gaps\n",
      "- **Q4 2020 excluded**: the only Q4-2020 item on the source is SAP's *annual press conference* (journalist Q&A, no analyst Q&A). No investor call transcript exists on this source; the series therefore starts at Q1 2021. Raw page kept in data/raw/excluded/.",
      "- **Q4 2021**: the source lists both a press conference (11712-q4-2021) and the investor call (13881-q4-2021-investor-call). The investor call is used.",
      "- **2025Q1 merged turn**: Quartr attributes the CFO's prepared remarks to the CEO's turn (no speaker header). Split deterministically at the hand-off phrase 'over to you, Dominik' (flag `split_from_merged_ceo_turn` in corpus_turns.csv).",
      "- **Speaker headers**: turns are read from the page structure (bold name, italic title, paragraphs). A line-based parser used until 26 Nov 2026 missed 9 headers (Scott Russell x7 in 2021Q3 - title over 140 characters; Charles Brennan in 2023Q2 - title ending in 'Inc.'; one operator interjection in 2024Q2) and credited their words to the previous speaker; fixed and re-scored (see METHOD.md section 1).",
      "- **Title drift**: the source's role labels change after the fact (e.g. 'Former CFO' on 2021Q4 for Luka Mucic, 'SAP' vs 'SAP SE'). Roles are therefore assigned from executives.yaml (name + date) instead of the source label.",
      "- **Section split**: Q&A begins at the operator announcement preceding the first analyst turn.",
      "- **2023Q2** is short (~77% of the median word count); closing remarks present, 17 analyst questions, so treated as complete but flagged.",
      "- **Prepared-remark counts** are shorter for the CFO than the CEO in most calls by design; Q&A turns from IR host/operator excluded from tone/topic scoring.",
      "\n## Automatic flags per call\n"]
    for _, r in inv.iterrows(): lines.append(f"- {r.quarter} ({r.call_date}): {r.flags or 'none'}")
    (OUT / "gaps_log.md").write_text("\n".join(lines) + "\n")
    return inv

def stage_executives():
    e = yaml.safe_load(open("executives.yaml")); ev = yaml.safe_load(open("events.yaml"))
    pd.DataFrame(e["executives"]).to_csv(OUT / "executives.csv", index=False)
    pd.DataFrame(ev["events"]).to_csv(OUT / "events.csv", index=False)


def stage_ai_merge():
    from . import ai_merge as m
    lab, prob = m.load_labels()
    assert not prob, prob
    main, rep = m.split_main_and_repeats(lab); t = m.passage_table(main); t.to_csv(OUT / "passage_labels.csv", index=False)
    x = m.topic_shares(t); sh = m.shares_table(x); sh.round(3).to_csv(OUT / "topic_shares_per_call.csv")
    tone = m.tone_table(t); tone.to_csv(OUT / "tone_per_call.csv", index=False)
    shr = {r: m.shares_table(x[x.role == r]) for r in ("CEO", "CFO")}
    return t, x, sh, tone, rep, main

def stage_analysis_figures(t, x, sh, tone):
    from . import analysis as a, figures as fg, glossary as gl
    res, did, vd = a.exec_change_tests(tone, None); res.to_csv(OUT / "exec_change_results.csv", index=False)
    did.to_csv(OUT / "exec_change_diff_in_diff.csv", index=False); vd.to_csv(OUT / "exec_change_variance_decomposition.csv", index=False)
    tm = a.topic_mix_tests(x); tm.to_csv(OUT / "exec_change_topic_mix.csv", index=False)
    ri = a.role_interaction(x, tone); ri.to_csv(OUT / "role_topic_correlation.csv", index=False)
    turns = pd.read_csv(OUT / "corpus_turns.csv"); f, s_ = gl.glossary_tables(turns)
    f.to_csv(OUT / "glossary_term_freq.csv", index=False); s_.to_csv(OUT / "glossary.csv", index=False)
    fg.fig_topics(sh); fg.fig_tone(tone); fg.fig_exec_change(res)
    top = s_.sort_values("avg_share_of_questions", ascending=False).term.head(20).tolist(); fg.fig_glossary(f, top); fg.fig_storyline(sh, tone)
    return res, did, vd, tm, ri, s_
