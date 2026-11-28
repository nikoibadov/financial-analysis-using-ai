"""Glossary: deterministic normalisation + n-gram candidates from analyst questions (AI curation happens on top, see glossary_terms.yaml)."""
import re, collections, numpy as np, pandas as pd
STOP = set("a an the and or of to in on for with at by from is are was were be been it its this that these those we you your our i my me us they their there here as not no so but if then than can could would should will just also very more most some any about into over under up down out what which who how when why do does did have has had get got going go yes okay ok right well thanks thank question questions maybe kind sort lot like think know see say said one two first second quick follow".split())
NORM = [  # regex -> canonical (normalisation rules, documented in glossary_rules.yaml)
 (r"\bcurrent cloud backlog\b|\bccb\b", "current cloud backlog"),
 (r"\btotal cloud backlog\b", "total cloud backlog"),
 (r"\bcloud backlog\b", "cloud backlog"),
 (r"\bfree cash flow\b|\bfcf\b", "free cash flow"),
 (r"\bshare[- ]based compensation\b|\bsbc\b|\bstock[- ]based compensation\b", "share-based compensation"),
 (r"\bs/?4 ?hana\b", "S/4HANA"),
 (r"\bbusiness data cloud\b|\bbdc\b", "Business Data Cloud"),
 (r"\bbusiness technology platform\b|\bbtp\b", "BTP"),
 (r"\bgross margin\b", "gross margin"),
 (r"\bconstant currenc(?:y|ies)\b|\bcurrency headwind\b|\bforex\b|\bfx\b", "FX / constant currency"),
 (r"\btotal revenue growth\b", "total revenue growth"),
 (r"\bcloud revenue\b", "cloud revenue"),
 (r"\boperating (?:profit|margin)\b", "operating profit"),
 (r"\bgenerative ai\b|\bgen ?ai\b|\bbusiness ai\b|\bai\b", "AI"),
 (r"\bjoule\b", "Joule"), (r"\brise\b", "RISE"), (r"\bgrow with sap\b", "GROW with SAP"),
 (r"\btariffs?\b", "tariffs"), (r"\bmacro(?:economic)?\b", "macro"), (r"\bpipeline\b", "pipeline"),
 (r"\bguidance\b|\boutlook\b", "guidance / outlook"), (r"\brestructuring\b|\btransformation program(?:me)?\b", "restructuring"),
 (r"\bmaintenance\b|\bsupport revenue\b", "maintenance / support"), (r"\bservices revenue\b|\bservices\b", "services"),
 (r"\bsovereign(?:ty)?\b", "sovereign cloud"), (r"\bhyperscalers?\b", "hyperscalers"), (r"\bmid-?market\b", "mid-market"),
 (r"\bagents?\b|\bagentic\b", "AI agents"), (r"\bmid-?term\b|\b2027\b|\b2025 ambition\b", "mid-term ambition"),
 (r"\bbuy ?back\b|\brepurchase\b", "share buyback"), (r"\bacquisitions?\b|\bm&a\b", "M&A"),
 (r"\bheadcount\b|\bhiring\b", "headcount"), (r"\bpricing\b|\bprice increase\b", "pricing"),
 (r"\bdeal(?:s)? (?:cycles?|slippage|timing)\b|\blarge deals?\b", "large deals / deal cycles"),
 (r"\bsemantic\b|\bontology\b|\bknowledge graph\b", "semantic layer / ontology"),
 (r"\bnet new\b|\bnew customers?\b", "net new customers"), (r"\bconversion\b|\bmigration\b", "migration / conversion"),
 (r"\bcontract(?:s)? ramp\b|\bramp\b", "ramp"), (r"\bcloud gross margin\b", "cloud gross margin"),
 (r"\bq4\b", "Q4 phasing"), (r"\bseasonality\b|\bphasing\b|\bback-?end(?:ed)? loaded\b|\bback-?loaded\b", "phasing / seasonality"),
]
def normalise(text):
    t = text.lower().replace("’", "'")
    return t

def candidates(questions, min_calls=5, top=150):
    cnt, calls = collections.Counter(), collections.defaultdict(set)
    for q, text in questions:
        toks = re.findall(r"[a-z0-9/&'-]+", normalise(text))
        for n in (1, 2, 3):
            for i in range(len(toks) - n + 1):
                g = toks[i:i + n]
                if g[0] in STOP or g[-1] in STOP or any(len(x) < 2 for x in g): continue
                if n == 1 and len(g[0]) < 4: continue
                k = " ".join(g); cnt[k] += 1; calls[k].add(q)
    df = pd.DataFrame([(k, v, len(calls[k])) for k, v in cnt.items()], columns=["ngram", "count", "n_calls"])
    return df[df.n_calls >= min_calls].sort_values(["n_calls", "count"], ascending=False).head(top)


def glossary_tables(turns, rules_path="glossary_rules.yaml"):
    import yaml
    rules = yaml.safe_load(open(rules_path))["terms"]
    a = turns[(turns.role == "analyst") & (turns.section == "qa") & (turns.words >= 25)].copy()
    a["text_n"] = a.text.map(normalise)
    wc = a.groupby(["quarter", "call_date"]).words.sum().rename("analyst_words").reset_index()
    rows = []
    for r in rules:
        rx = re.compile(r["rx"])
        for (q, d), g in a.groupby(["quarter", "call_date"]):
            rows.append(dict(quarter=q, call_date=d, term=r["term"], topic=r["topic"], mentions=int(sum(len(rx.findall(t)) for t in g.text_n)),
                             questions_with_term=int(sum(bool(rx.search(t)) for t in g.text_n)), n_questions=len(g)))
    f = pd.DataFrame(rows).merge(wc, on=["quarter", "call_date"])
    f["per_1k_words"] = f.mentions / f.analyst_words * 1000
    f["share_of_questions"] = f.questions_with_term / f.n_questions
    calls = sorted(f.call_date.unique()); half = calls[len(calls) // 2]
    summ = []
    for (term, topic), g in f.groupby(["term", "topic"], sort=False):
        early, late = g[g.call_date < half], g[g.call_date >= half]
        summ.append(dict(term=term, topic=topic, total_mentions=int(g.mentions.sum()), calls_with_mention=int((g.mentions > 0).sum()), n_calls=len(g),
                         avg_share_of_questions=g.share_of_questions.mean(), per_1k_first_half=early.per_1k_words.mean(), per_1k_second_half=late.per_1k_words.mean(),
                         peak_quarter=g.loc[g.per_1k_words.idxmax(), "quarter"]))
    s_ = pd.DataFrame(summ); s_["trend"] = np.where(s_.per_1k_second_half > 1.5 * s_.per_1k_first_half, "rising", np.where(s_.per_1k_second_half < s_.per_1k_first_half / 1.5, "fading", "stable"))
    s_["prep_priority"] = s_.avg_share_of_questions.rank(ascending=False).astype(int)
    return f, s_.sort_values("avg_share_of_questions", ascending=False)
