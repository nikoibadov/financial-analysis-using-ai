import numpy as np, pandas as pd, pytest
from earnings.parse import split_turns, chunk_text, split_merged_cfo, tag_role
from earnings import ai_merge as m
from earnings.glossary import glossary_tables
from sklearn.metrics import cohen_kappa_score

LINES = ["Operator", "Welcome to the call.", "Anthony Coletta", "Chief Investor Relations Officer, SAP", "Hello everyone.", "Christian Klein", "CEO, SAP",
         "Thanks Anthony.", "Cloud grew.", "Mohammed Moawalla", "Research Analyst, Goldman Sachs", "How is the backlog?"]

def test_split_turns_headers():
    t = split_turns(LINES)
    assert [x["speaker_raw"] for x in t] == ["Operator", "Anthony Coletta", "Christian Klein", "Mohammed Moawalla"]
    assert t[2]["text"] == "Thanks Anthony. Cloud grew."

def test_chunk_text_limits():
    txt = " ".join(["This is a sentence of about eight words."] * 80)
    ch = chunk_text(txt, 250); assert all(len(c.split()) <= 300 for c in ch) and " ".join(ch).split() == txt.split()

CFG = {"executives": [{"name": "Luka Mucic", "role": "CFO", "start": "2014-01-01", "end": "2023-03-06"}, {"name": "Dominik Asam", "role": "CFO", "start": "2023-03-07"}]}
def test_roles_by_date():
    import datetime as dt
    assert tag_role(dict(speaker="Luka Mucic", title_raw="Former CFO, SAP"), CFG | {"executives": CFG["executives"]}, dt.date(2023, 1, 26)) == "CFO"
    assert tag_role(dict(speaker="Dominik Asam", title_raw="CFO, SAP"), CFG, dt.date(2023, 4, 21)) == "CFO"
    assert tag_role(dict(speaker="X Y", title_raw="Analyst, UBS"), CFG, dt.date(2023, 4, 21)) == "analyst"

def test_merged_cfo_split():
    cfg = CFG; ceo = dict(speaker_raw="Christian Klein", title_raw="CEO, SAP", text="Intro. " + "word " * 5 + "With that, over to you, Dominik. " + "numbers " * 1200)
    turns = [dict(speaker_raw="Operator", title_raw="Operator", text="x"), ceo, dict(speaker_raw="Operator", title_raw="Operator", text="q")]
    out = split_merged_cfo(turns, cfg)
    assert len(out) == 4 and out[2]["speaker_raw"] == "Dominik Asam" and out[2]["split_flag"] == "split_from_merged_ceo_turn"

def test_topic_shares_sum_to_100():
    t = pd.DataFrame(dict(quarter=["Q1", "Q1", "Q2"], call_date=["2021-01-01"] * 2 + ["2021-04-01"], topic=["T01", "T02", "T01"], topic2=[None, "T01", None],
                          words=[100, 50, 80], role=["CEO", "CFO", "CEO"], section=["prepared"] * 3))
    sh = m.shares_table(m.topic_shares(t)); assert np.allclose(sh.sum(axis=1), 100)

def test_tone_aggregation_weights_and_defensiveness_only_qa():
    t = pd.DataFrame(dict(quarter=["Q1"] * 3, call_date=["d"] * 3, role=["CEO"] * 3, section=["prepared", "prepared", "qa"], words=[100, 300, 50],
                          sentiment=[2, 0, 1], confidence=[0, 0, 0], forward_looking=[0, 0, 0], defensiveness=[np.nan, np.nan, 2]))
    tt = m.tone_table(t); s = tt[(tt.section == "prepared") & (tt.dimension == "sentiment")].score.iloc[0]
    assert s == pytest.approx(0.25) and not ((tt.section == "prepared") & (tt.dimension == "defensiveness")).any()

def test_glossary_normalises_ccb():
    turns = pd.DataFrame(dict(role=["analyst"] * 2, section=["qa"] * 2, quarter=["Q1"] * 2, call_date=["d"] * 2, words=[30, 30],
        text=["How did CCB develop and what about the current cloud backlog in Q4 " + "x " * 20, "Tell me about generative AI and Joule " + "y " * 20]))
    f, s = glossary_tables(turns); assert f[(f.term == "current cloud backlog (CCB)")].mentions.iloc[0] == 2

def test_kappa_perfect_and_chance():
    a = [-2, -1, 0, 1, 2] * 6; assert cohen_kappa_score(a, a) == 1.0

def test_outputs_consistent():
    sh = pd.read_csv("output/topic_shares_per_call.csv"); assert np.allclose(sh.drop(columns=["quarter", "call_date"]).sum(axis=1), 100, atol=0.05)
    inv = pd.read_csv("output/call_inventory.csv"); assert len(inv) == 23 and inv.ceo_prepared_words.min() > 0
    lab = pd.read_csv("output/passage_labels.csv"); assert lab.topic.notna().all() and lab[["sentiment", "confidence", "forward_looking"]].abs().max().max() <= 2

from earnings.robustness import lm_scores, _lm_sets
from earnings import finance as fz

def test_lm_negation_flips_positive():
    S = _lm_sets()
    a = lm_scores("Growth was strong and we achieved good results.", S); b = lm_scores("Growth was not strong and results were not good.", S)
    assert a["lm_net_tone"] > 0 and b["lm_net_tone"] < 0

def test_tone_surprise_residual_is_centered():
    p = pd.read_csv("output/call_panel.csv"); p2, beta, r2 = fz.tone_surprise(p)
    assert abs(p2.tone_surprise.mean()) < 1e-9 and 0 <= r2 <= 1

def test_market_window_uses_days_around_call():
    m = pd.read_csv("output/market_reactions.csv"); assert len(m) == 23 and m.car_m1p1_vs_dax.notna().all()
    assert abs(m.car_m1p1_vs_dax - (m.sap_ret_m1p1 - m.dax_ret_m1p1)).max() < 1e-12

def test_extension_outputs_consistent():
    aq = pd.read_csv("output/analyst_question_labels.csv"); assert len(aq) == 221 and aq.scepticism.between(-2, 2).all()
    kp = pd.read_csv("output/kpi_from_calls.csv"); assert len(kp) == 23
    lk = pd.read_csv("output/lookahead_probe.csv"); assert len(lk) == 120

def test_dom_parser_finds_headers_the_line_parser_missed():
    """Regression (2026-11-26): long titles, titles ending in 'Inc.' and short operator interjections."""
    from earnings.parse import turns_from_dom
    sp = lambda q: [t["speaker_raw"] for t in turns_from_dom(f"data/raw/stockanalysis/{q}.html")]
    assert sp("2021Q3").count("Scott Russell") == 7
    assert "Charles Brennan" in sp("2023Q2")
    d = pd.read_csv("output/corpus_turns.csv")
    assert d[(d.quarter == "2021Q3") & (d.speaker == "Scott Russell")].role.eq("other_mgmt").all()
    assert not d[d.role.isin(["CEO", "CFO"])].text.str.contains("I can do, Christian").any()
