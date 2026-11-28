"""Usage: python run_pipeline.py --stage {fetch,parse,merge,extend,validate,rules,all_det}\nAI labelling (open coding, topic classification, tone scoring) is done in-session: see ai_io/ and prompts/. `merge` consumes ai_io/batches/out_*.jsonl."""
import argparse
from earnings import stages
from earnings.sources.public_web import fetch
ap = argparse.ArgumentParser(); ap.add_argument("--stage", default="parse"); a = ap.parse_args()
if a.stage == "fetch": fetch()
if a.stage in ("parse", "all_det"):
    d, p = stages.stage_parse(); inv = stages.stage_completeness(d); stages.stage_executives()
    print(len(d), "turns;", len(p), "passages;", len(inv), "calls", int(p.words.sum()), "passage words")

if a.stage in ("merge", "all_det"):
    import pandas as pd
    from earnings import stages, validation, excel
    t, x, sh, tone, rep, main = stages.stage_ai_merge(); stages.stage_analysis_figures(t, x, sh, tone)
    validation.self_consistency(rep, main); validation.write_template(); excel.build(); print("merged; figures and workbook written")
if a.stage == "validate":
    from earnings import validation, excel
    print(validation.agreement().round(3)); excel.build()

if a.stage in ("extend", "all_det"):
    # literature robustness + finance comparison; needs ai_io/kpi, ai_io/analyst, ai_io/leak outputs (in-session AI) and data/market prices
    import json, glob, pandas as pd
    from earnings import robustness as rb, finance as fz, figures2
    t = pd.read_csv("output/passage_labels.csv")
    x, g, val = rb.lm_table(t); x.to_csv("output/passage_lm_scores.csv", index=False); g.to_csv("output/lm_vs_llm_call_role.csv", index=False); val.to_csv("output/lm_vs_llm_validity.csv", index=False)
    lda, summ, ts, ct = rb.lda_vs_llm(t); lda.to_csv("output/lda_topics.csv", index=False); ts.to_csv("output/lda_vs_llm_timeseries.csv", index=False); ct.to_csv("output/lda_vs_llm_crosstab.csv"); pd.DataFrame([summ]).to_csv("output/lda_vs_llm_summary.csv", index=False)
    rb.call_reactions(pd.read_csv("output/call_inventory.csv")).to_csv("output/market_reactions.csv", index=False)
    k = pd.read_csv("ai_io/kpi/key.csv"); kp = pd.DataFrame([json.loads(l) for f in sorted(glob.glob("ai_io/kpi/out_*.jsonl")) for l in open(f) if l.strip()]).merge(k, on="call_key").sort_values("quarter")
    kp.drop(columns=["call_key"]).to_csv("output/kpi_from_calls.csv", index=False)
    ak = pd.read_csv("ai_io/analyst/key.csv"); ar = pd.DataFrame([json.loads(l) for f in sorted(glob.glob("ai_io/analyst/out_*.jsonl")) for l in open(f) if l.strip()])
    ak.merge(ar, on="id").to_csv("output/analyst_question_labels.csv", index=False)
    pnl = fz.panel(); pnl, beta, r2 = fz.tone_surprise(pnl); pnl.to_csv("output/call_panel.csv", index=False); fz.market_links(pnl).to_csv("output/tone_vs_market.csv", index=False)
    m, an, pc, ov, ll = fz.attention_gap(); m.round(2).to_csv("output/mgmt_topic_shares_wordweighted.csv"); an.round(2).to_csv("output/analyst_topic_shares.csv"); pc.to_csv("output/attention_gap_per_call.csv", index=False); ov.to_csv("output/attention_gap_overall.csv", index=False); ll.to_csv("output/attention_leadlag.csv", index=False)
    qa = t[(t.section == "qa") & t.role.isin(["CEO", "CFO"]) & t.question_turn_id.notna()]
    aq = pd.read_csv("output/analyst_question_labels.csv")
    mm = qa.merge(aq[["turn_id", "topic", "scepticism"]].rename(columns={"turn_id": "question_turn_id", "topic": "q_topic"}), on="question_turn_id")
    mm["aligned"] = (mm.topic == mm.q_topic) | (mm.topic2 == mm.q_topic)
    mm.groupby(["q_topic", "topic"]).words.sum().reset_index().to_csv("output/question_to_answer_flow.csv", index=False)
    mm[["passage_id", "quarter", "call_date", "role", "q_topic", "topic", "topic2", "aligned", "scepticism", "defensiveness", "words"]].to_csv("output/question_answer_pairs.csv", index=False)
    lk = pd.read_csv("ai_io/leak/key.csv"); lo = pd.DataFrame([json.loads(l) for l in open("ai_io/leak/out.jsonl") if l.strip()])
    d = lk.merge(lo, on="id"); d["true"] = d.quarter.str[:4].astype(int); d["err"] = (d.year - d.true).abs(); d.to_csv("output/lookahead_probe.csv", index=False)
    pd.DataFrame([dict(n=len(d), exact_year=(d.err == 0).mean(), within1=(d.err <= 1).mean(), chance_exact=1 / 6, mae_years=d.err.mean())]).to_csv("output/lookahead_probe_summary.csv", index=False)
    rb.lda_seed_sensitivity(t).to_csv("output/lda_seed_sensitivity.csv", index=False)
    figures2.all_figs()
    from earnings import web_export, excel; web_export.build(); excel.build()  # workbook again so it includes the extended outputs
    print("extended analyses and figures 6-13 written; tone-surprise R2 =", round(r2, 2))

if a.stage in ("rules", "all_det"):   # PART A: rule-based, context-aware sentiment workbook (no AI)
    from earnings import rule_sentiment_xlsx
    rule_sentiment_xlsx.build()
