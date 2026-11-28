import pandas as pd
def inventory(d):
    rows = []
    for q, g in d.groupby("quarter"):
        qa = g[g.section == "qa"]; pr = g[g.section == "prepared"]
        rows.append(dict(quarter=q, call_date=g.call_date.iloc[0], turns=len(g), words=g.words.sum(),
            prepared_words=pr.words.sum(), qa_words=qa.words.sum(),
            ceo_prepared_words=pr[pr.role == "CEO"].words.sum(), cfo_prepared_words=pr[pr.role == "CFO"].words.sum(),
            ceo_qa_words=qa[qa.role == "CEO"].words.sum(), cfo_qa_words=qa[qa.role == "CFO"].words.sum(),
            analyst_questions=int((qa.role == "analyst").sum()), n_analysts=qa[qa.role == "analyst"].speaker.nunique(),
            unknown_speakers=int(((g.speaker == g.speaker_raw) & (g.role == "analyst") & (g.section == "prepared")).sum())))
    inv = pd.DataFrame(rows)
    med = inv.words.median()
    inv["words_vs_median"] = (inv.words / med).round(2)
    flags = []
    for _, r in inv.iterrows():
        f = []
        if r.words_vs_median < 0.8: f.append("short transcript (<80% of median words)")
        if r.ceo_prepared_words == 0: f.append("no CEO prepared remarks")
        if r.cfo_prepared_words == 0: f.append("no CFO prepared remarks")
        if r.ceo_qa_words == 0: f.append("no CEO Q&A")
        if r.cfo_qa_words == 0: f.append("no CFO Q&A")
        if r.analyst_questions < 6: f.append("few analyst questions (<6)")
        if r.unknown_speakers: f.append("analyst-tagged speaker in prepared remarks")
        flags.append("; ".join(f))
    inv["flags"] = flags
    return inv
