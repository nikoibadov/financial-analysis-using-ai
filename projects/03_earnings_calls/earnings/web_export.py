"""Export the small CSVs behind the "SAP Call Signals" dashboard (output/web/). prices.csv and events.csv
do not depend on the AI labels and are left as they are."""
import pathlib, pandas as pd, yaml
from earnings.figures2 import FAMILIES

W = pathlib.Path("output/web")


def build():
    names = {t["id"]: t["name"] for t in yaml.safe_load(open("topic_taxonomy.yaml"))["topics"]}
    fam = {i: n for n, ids in FAMILIES for i in ids}
    sh = pd.read_csv("output/topic_shares_per_call.csv")
    topics = sh.melt(id_vars=["quarter", "call_date"], var_name="topic_id", value_name="share")
    topics = topics.assign(share=topics.share.round(2), topic=topics.topic_id.map(names), family=topics.topic_id.map(fam))
    topics.sort_values(["quarter", "topic_id"]).to_csv(W / "topics.csv", index=False)

    p = pd.read_csv("output/call_panel.csv"); turns = pd.read_csv("output/corpus_turns.csv")
    cfo = turns[turns.role == "CFO"].groupby("quarter").speaker.first()
    top = sh.set_index("quarter").drop(columns="call_date").idxmax(axis=1).map(names)
    calls = pd.DataFrame(dict(quarter=p.quarter, call_date=p.call_date,
        mgmt_sentiment=p.mgmt_sentiment.round(3), analyst_scepticism=p.analyst_scepticism.round(3), tone_surprise=p.tone_surprise.round(3),
        ceo_sentiment=p.ceo_sentiment.round(3), cfo_sentiment=p.cfo_sentiment.round(3), evasiveness=p.evasiveness.round(3),
        ccb_growth=p.ccb_growth, cloud_revenue_growth=p.cloud_revenue_growth, guidance_action=p.guidance_action,
        car_pct=(p.car_m1p1_vs_dax * 100).round(2), drift_pct=(p.drift_p1p20_vs_dax * 100).round(2),
        cfo=p.quarter.map(cfo), top_topic=p.quarter.map(top)))
    calls.to_csv(W / "calls.csv", index=False)

    tone = pd.read_csv("output/tone_per_call.csv")
    tone = tone[tone.role.isin(["CEO", "CFO"])][["quarter", "call_date", "role", "section", "dimension", "score"]]
    tone.assign(score=tone.score.round(3)).to_csv(W / "tone.csv", index=False)

    ta = pd.read_csv("output/attention_gap_overall.csv").rename(columns={"topic": "topic_id"})
    ta[["mgmt_share", "analyst_share", "gap_analyst_minus_mgmt"]] = ta[["mgmt_share", "analyst_share", "gap_analyst_minus_mgmt"]].round(2)
    ta.assign(topic_name=ta.topic_id.map(names)).to_csv(W / "talk_ask.csv", index=False)

    f = pd.read_csv("output/question_to_answer_flow.csv").rename(columns={"topic": "a_topic"})
    f = f.assign(words=f.words.round().astype(int), q_name=f.q_topic.map(names), a_name=f.a_topic.map(names))
    f[["q_topic", "a_topic", "words", "q_name", "a_name"]].to_csv(W / "qa_flow.csv", index=False)


if __name__ == "__main__":
    build()
