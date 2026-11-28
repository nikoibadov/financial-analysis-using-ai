"""Any-company earnings-call engine: offline checks (no network)."""
import json
import pathlib

import pandas as pd
import pytest

from earnings.engine import analyse as A
from earnings.engine import fetch, roles

FIX = pathlib.Path(__file__).parent / "fixtures"


def test_index_urls_and_benchmarks():
    assert fetch.index_url("MSFT") == "https://stockanalysis.com/stocks/msft/transcripts/"
    assert fetch.index_url("SAP.DE") == "https://stockanalysis.com/quote/etr/SAP/transcripts/"
    assert fetch.benchmark("SAP.DE") == "^GDAXI" and fetch.benchmark("MSFT") == "^GSPC"
    with pytest.raises(ValueError):
        fetch.index_url("XYZ.QQ")


def test_slug_filter_keeps_one_investor_call_per_quarter(tmp_path):
    (tmp_path / "SAP.DE").mkdir()
    (tmp_path / "SAP.DE" / "index.html").write_text((FIX / "sap_index.html").read_text())
    calls = fetch.list_calls("SAP.DE", cache=tmp_path)
    by_q = {c["quarter"]: c["slug"] for c in calls}
    assert len(by_q) == len(calls)                              # one call per quarter
    assert by_q["2021Q4"] == "13881-q4-2021-investor-call"      # investor call, not the press conference
    assert by_q["2025Q4"] == "539938-q4-2025"                   # '-media' version dropped
    assert by_q["2026Q3"] == "655346-q3-2026" and calls[0]["quarter"] == "2026Q3"


def test_generic_roles_from_titles():
    turns = json.loads((FIX / "msft_speakers.json").read_text())
    turns, company = roles.tag(turns)
    assert company == "Microsoft"
    role = {t["speaker"]: t["role"] for t in turns}
    assert role["Satya Nadella"] == "CEO" and role["Amy Hood"] == "CFO"
    assert role["Jonathan Neilson"] == "ir_host" and role["Operator"] == "operator"
    assert role["Brad Zelnick"] == "analyst" and role["Karl Keirstead"] == "analyst"
    assert not roles.is_press_call(turns)


def test_generic_roles_match_sap_roster():
    """On SAP the title rules must give the same CEO/CFO/analyst split as the hand-checked roster."""
    raw = A.PROJECT / "data" / "raw" / "stockanalysis"
    if not raw.exists():
        pytest.skip("raw SAP transcripts are kept out of the repository")
    from earnings.parse import turns_from_dom
    from earnings.transcripts_txt import call_turns
    cfg = A._sap_cfg()
    for q in ("2021Q1", "2024Q2", "2026Q3"):
        _, _, ref, _ = call_turns(raw / f"{q}.html", cfg)
        gen, _ = roles.tag(turns_from_dom(raw / f"{q}.html", para_sep="\n"))
        ref_roles = {t["speaker_raw"]: t["role"] for t in ref}
        for t in gen:
            if t["speaker_raw"] in ref_roles:
                assert t["role"] == ref_roles[t["speaker_raw"]], (q, t["speaker_raw"], t["title_raw"])


def test_topic_assignment_and_shares():
    assert A._topic("Cloud backlog grew 28% and cloud revenue accelerated.") in ("G01", "G02")
    assert A._topic("Joule agents and generative AI are now in every deal.") == "G03"
    assert A._topic("Thank you, and welcome everyone.") == "G00"
    calls = [dict(quarter="2026Q1", qa_start=1, turns=[
        dict(role="CEO", speaker="A", text="Revenue grew strongly.\nOur AI agents are popular. Margins expanded."),
        dict(role="analyst", speaker="B", text="Can you talk about free cash flow and the buyback?")])]
    t = A.topic_tables(calls)
    assert t.groupby(["quarter", "side"]).share.sum().round(6).eq(100).all()


@pytest.mark.parametrize("n", [12, 16, 24])
def test_snapshots_load_and_match_part_a(n):
    p = A.PROJECT / "data" / "earnings_cache" / f"SAP.DE_{n}.json"
    r = A.Result.from_json(p.read_text())
    assert len(r.calls) == n and r.company == "SAP"
    assert r.topics.groupby(["quarter", "side"]).share.sum().round(6).eq(100).all()
    s = pd.read_csv(A.PROJECT / "output" / "rule_sentiment_summary.csv", index_col=0)
    c = r.calls.set_index("quarter").reindex(s.index).dropna(subset=["net_mgmt"])
    assert len(c) >= min(n, 12)
    for a, b in (("mgmt", "net_mgmt"), ("cfo", "net_cfo"), ("qa", "net_qa")):
        assert (s.loc[c.index, a] - c[b]).abs().max() < 1e-3      # same as the PART A workbook


def test_name_variants_and_stable_changes():
    assert roles.person_key("Steve Day") == roles.person_key("Steven Day") == "steven day"
    calls = [dict(turns=[dict(speaker="Steve Day")]), dict(turns=[dict(speaker="Steven Day")]), dict(turns=[dict(speaker="Steven Day")])]
    roles.unify_names(calls)
    assert {t["speaker"] for c in calls for t in c["turns"]} == {"Steven Day"}
    # Adobe-like: a divisional CFO stands in once (index 5), the group CFO returns, then a real handover at index 9
    names = ["Dan Durn"] * 5 + ["Steve Day"] + ["Dan Durn"] * 3 + ["Steve Day"] * 3
    assert A._changes(names) == [9]
    assert A._changes(["Luka Mucic"] * 8 + ["Dominik Asam"] * 15) == [8]
    assert A._changes(["A, B", "B, A", "A, B"]) == []                  # co-CEOs listed in a different order
    assert A._changes(["B, E", "E", "E", "E", "B", "B"]) == [4]         # co-CEOs -> sole CEO -> new sole CEO (Workday)


def test_one_cfo_per_call():
    turns = [dict(speaker_raw="Operator", title_raw="Operator", text="Welcome."),
             dict(speaker_raw="Pat Lee", title_raw="Chair and CEO, Acme", text="word " * 300),
             dict(speaker_raw="Dan Durn", title_raw="EVP and CFO, Acme", text="word " * 400),
             dict(speaker_raw="Steve Day", title_raw="SVP, DX CFO, Acme", text="word " * 50),
             dict(speaker_raw="Kim Ray", title_raw="Analyst, UBS", text="Question?")]
    turns, _ = roles.tag(turns)
    role = {t["speaker"]: t["role"] for t in turns}
    assert role["Dan Durn"] == "CFO" and role["Steve Day"] == "other_mgmt" and role["Pat Lee"] == "CEO"


def test_untitled_questioners_are_analysts():
    turns = [dict(speaker_raw="Operator", title_raw="Operator", text="First question."),
             dict(speaker_raw="Pat Lee", title_raw="CEO, Acme", text="word " * 200),
             dict(speaker_raw="Kim Ray", title_raw="Analyst, UBS", text="How is demand?"),
             dict(speaker_raw="Pat Lee", title_raw="CEO, Acme", text="Strong."),
             dict(speaker_raw="Speaker 12", title_raw="Speaker 12", text="Is it really about seat softness?")]
    turns, _ = roles.tag(turns)
    assert {t["speaker"]: t["role"] for t in turns}["Speaker 12"] == "analyst"
