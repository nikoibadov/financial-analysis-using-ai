import pandas as pd, pathlib
OUT = pathlib.Path("output")
SHEETS = [("call_inventory", "call_inventory.csv"), ("executives", "executives.csv"), ("events", "events.csv"), ("topic_shares_per_call", "topic_shares_per_call.csv"),
  ("tone_per_call", "tone_per_call.csv"), ("passage_labels", "passage_labels.csv"), ("exec_change_tests", "exec_change_results.csv"), ("exec_change_DiD", "exec_change_diff_in_diff.csv"),
  ("variance_decomp", "exec_change_variance_decomposition.csv"), ("topic_mix_JS", "exec_change_topic_mix.csv"), ("glossary", "glossary.csv"), ("glossary_term_freq", "glossary_term_freq.csv"),
  ("ai_self_consistency", "ai_self_consistency.csv"), ("call_panel", "call_panel.csv"), ("kpi_from_calls", "kpi_from_calls.csv"), ("market_reactions", "market_reactions.csv"), ("tone_vs_market", "tone_vs_market.csv"), ("analyst_questions", "analyst_question_labels.csv"), ("attention_gap", "attention_gap_overall.csv"), ("qa_alignment_flow", "question_to_answer_flow.csv"), ("lm_vs_llm", "lm_vs_llm_validity.csv"), ("lda_vs_llm", "lda_vs_llm_summary.csv"), ("lda_topics", "lda_topics.csv"), ("lda_seed_sensitivity", "lda_seed_sensitivity.csv"), ("lookahead_probe", "lookahead_probe_summary.csv"), ("corpus_turns", "corpus_turns.csv")]
def build():
    import yaml
    with pd.ExcelWriter(OUT / "SAP_EarningsCalls_Analysis.xlsx") as xw:
        pd.DataFrame(yaml.safe_load(open("topic_taxonomy.yaml"))["topics"]).to_excel(xw, sheet_name="topic_taxonomy", index=False)
        for sh, f in SHEETS:
            if (OUT / f).exists(): pd.read_csv(OUT / f).to_excel(xw, sheet_name=sh[:31], index=False)
