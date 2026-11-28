"""Latest-call signals: a one-page read of the newest call against the one before, computed with the engine's rules.

Same ten signals as the analyst brief, but every one is a documented rule, so the page is reproducible and free:
  sentiment 0-10     management net ratio of this call against the company's own earlier calls (5 = its usual call)
  tone split         words in management sentences that score positive / zero / negative under the PART A rules
  hedge words        exact whole-word counts of 10 terms, safe-harbor sentences excluded, vs the prior call
  guidance           regex on management sentences: withdrawn > lowered > raised > reaffirmed > not provided
  capex tone         direction words in investment sentences (inferred when "capex" itself is never said)
  Q&A defensiveness  each analyst question rated direct / partial / deflected / non-answer from the answer's
                     deflection phrases, length and overlap with the question; 0-10 = weighted share
  cautious quotes    the three management sentences with the most negative rule score (verbatim)
  specificity        forward-looking management sentences with numbers / without / refusals
  narrative shift    biggest topic-share move and tone move vs the prior call
  key numbers        metric sentences with an amount and a growth rate, extracted by pattern (verify)
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from earnings.rule_sentiment import lexicon, sentences

HEDGE = ["challenging", "headwinds", "softness", "uncertainty", "cautious", "normalization", "elongated", "mixed",
         "choppy", "transitory"]
HEDGE_RX = {w: re.compile(rf"\b{w}\b", re.I) for w in HEDGE}
MGMT = ("CEO", "CFO", "ir_host", "other_mgmt")
LABEL = {"CEO": "CEO", "CFO": "CFO", "ir_host": "Investor Relations", "other_mgmt": "Management", "analyst": "Analyst"}

G_SUBJ = r"(guidance|outlook|guide|forecast|targets?|ambition|expectations? for (the )?(full|fiscal)[- ]year)"
GUIDE = [
    ("withdrawn", re.compile(rf"\b(withdraw\w*|suspend\w*|pull\w*)\b[^.]{{0,60}}\b{G_SUBJ}|\b{G_SUBJ}\b[^.]{{0,40}}\b(withdrawn|suspended)\b", re.I)),
    ("lowered", re.compile(rf"\b(lower\w*|reduc\w*|cut\w*|trim\w*|narrow\w* (it |the range )?(down|to the low)\w*)\b[^.]{{0,60}}\b{G_SUBJ}|\b{G_SUBJ}\b[^.]{{0,40}}\b(lowered|reduced|cut)\b", re.I)),
    ("raised", re.compile(rf"\b(rais\w*|increas\w*|lift\w*|upgrad\w*)\b[^.]{{0,60}}\b{G_SUBJ}|\b{G_SUBJ}\b[^.]{{0,60}}\b(raised|increased)\b", re.I)),
    ("reaffirmed", re.compile(rf"\b(upper end|top end|high end)\b[^.]{{0,80}}\b(guid\w*|range|outlook)|\b(reaffirm\w*|reiterat\w*|confirm\w*|maintain\w*|unchanged|on track|stick\w* to|keep\w*)\b[^.]{{0,60}}\b{G_SUBJ}|\b{G_SUBJ}\b[^.]{{0,40}}\b(unchanged|reaffirmed|reiterated|confirmed|maintained)\b", re.I)),
]
CAPEX = re.compile(r"\b(capex|capital expenditure\w*|capital spending|data cent(er|re)s?|capacity|infrastructure investment\w*|"
                   r"invest(ing|ment|ments)? in (ai|infrastructure|capacity|data)|investment\w*)\b", re.I)
CAPEX_DIR = [("paused", re.compile(r"\b(pause\w*|halt\w*|freez\w*)\b", re.I)),
             ("accelerating", re.compile(r"\b(accelerat\w*|step(ping|ped)? up|ramp\w* up|increas\w*|higher|more|doubl\w*|expand\w*|in full swing)\b", re.I)),
             ("decelerating", re.compile(r"\b(decelerat\w*|slow\w*|reduc\w*|lower|moderat\w*|less|disciplin\w*|optimi[sz]\w*)\b", re.I))]
FWD = re.compile(r"\b(expect\w*|guidance|outlook|forecast\w*|anticipat\w*|we will|we'll|going forward|next (year|quarter)|"
                 r"full[- ]year|for (fiscal )?20\d\d|ambition|target\w*|plan to)\b", re.I)
NEGATED = re.compile(r"\b(not|no|don't|do not|doesn't|does not|without|never|nor)\b", re.I)
STEER = re.compile(r"\b(upper|top|high) end\b", re.I)
REFUSE = re.compile(r"\b(not (going to|gonna) (guide|give|provide|comment|speculate)|don't (guide|give guidance|provide guidance|comment)|"
                    r"won't (guide|comment|speculate)|can't (comment|give|provide)|no (formal )?guidance|too early to (say|comment|tell|guide)|"
                    r"we'?ll (update|give more|provide more)\w*|not in a position to|don't break (that |it )?out|"
                    r"wouldn't (want to )?(speculate|comment)|stay tuned)\b", re.I)
STOP = set("the a an and or of to in on for with is are was were be been it this that these those we you our your i me my "
           "can could would should will just maybe kind sort bit little question questions thank thanks please about how "
           "what when where why which who there their they them so if as at by from into up down over more less any some "
           "also very really guess think like get got one two first second follow-up quick quickly maybe on just".split())
METRICS = [("Total revenue", r"\btotal (revenue|sales)\b|^(in q\d,? )?(our |group |quarterly |overall )?(revenue|sales)\b(?! from)|\brecord (revenue|sales)\b"),
           ("Cloud revenue", r"cloud revenue|subscription revenue|azure"),
           ("Backlog / bookings", r"backlog|\brpo\b|remaining performance obligation|bookings"),
           ("Operating profit / margin", r"operating (profit|income|margin)|\bebit\b"),
           ("Gross margin", r"gross margin"),
           ("Free cash flow", r"free cash flow"),
           ("EPS", r"\beps\b|earnings per share")]
AMOUNT = re.compile(r"(?:[€$£]|EUR |USD )\s?\d[\d,.]*\s?(?:billion|million|bn|b|m)?\b|\d[\d,.]*\s?(?:billion|million)\b", re.I)
PCT = re.compile(r"(\d+(?:\.\d+)?)\s?(percentage points?|basis points|bps|%|percent)", re.I)
UP = re.compile(r"\b(grew|grow\w*|up|increas\w*|rose|expand\w*|improv\w*|higher|accelerat\w*)\b", re.I)
DOWN = re.compile(r"\b(declin\w*|down|decreas\w*|fell|contract\w*|lower|shrank|compress\w*)\b", re.I)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _sentences(call, keep):
    """(turn index, section, role, speaker, start sec, sentence) for the turns `keep` accepts; disclaimers dropped."""
    L = lexicon()
    out = []
    for i, t in enumerate(call["turns"]):
        if not keep(t):
            continue
        sec = "Q&A" if i >= call["qa_start"] else "Prepared remarks"
        for par in t["text"].split("\n"):
            for s in sentences(par):
                if L["disclaimer"].search(s.lower()):
                    continue
                out.append(dict(turn=i, section=sec, role=t["role"], speaker=t["speaker"], start=t.get("start"), text=_clean(s)))
    return out


def _clock(sec):
    if sec is None or sec != sec:
        return ""
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


# ------------------------------------------------------------------ individual signals
def hedge_counts(call) -> dict:
    sents = _sentences(call, lambda t: t["role"] != "operator")
    by_term = {w: sum(len(rx.findall(s["text"])) for s in sents) for w, rx in HEDGE_RX.items()}
    mgmt = sum(len(rx.findall(s["text"])) for s in sents if s["role"] in MGMT for rx in HEDGE_RX.values())
    return dict(terms=by_term, total=sum(by_term.values()), management=mgmt)


def tone_split(call, rows: pd.DataFrame) -> dict:
    """Word-weighted share of management sentences whose rule score is positive, zero or negative."""
    score = rows[(rows.quarter == call["quarter"]) & rows.role.isin(MGMT)].groupby("Sentence")["Final score"].sum()
    w = {"positive": 0, "neutral": 0, "cautious": 0}
    drivers = {"positive": {}, "cautious": {}}
    from earnings.engine.analyse import TOPIC_NAME, _topic
    for s in _sentences(call, lambda t: t["role"] in MGMT):
        v = score.get(s["text"], score.get(s["text"].strip(), 0))
        n = len(s["text"].split())
        k = "positive" if v > 0 else "cautious" if v < 0 else "neutral"
        w[k] += n
        if k in drivers:
            tid = _topic(s["text"])
            if tid != "G00":
                drivers[k][TOPIC_NAME[tid]] = drivers[k].get(TOPIC_NAME[tid], 0) + n
    tot = sum(w.values()) or 1
    pct = {k: round(100 * v / tot) for k, v in w.items()}
    pct["neutral"] = 100 - pct["positive"] - pct["cautious"]
    top = {k: [t for t, _ in sorted(d.items(), key=lambda x: -x[1])[:3]] for k, d in drivers.items()}
    return dict(pct=pct, drivers=top)


def guidance(call) -> dict:
    hits = {}
    steer = None
    for s in _sentences(call, lambda t: t["role"] in ("CEO", "CFO", "ir_host", "other_mgmt")):
        if re.search(r"\b(analyst|consensus|street)\b", s["text"], re.I) or "?" in s["text"] or \
                re.search(r"\b(should we|whether|if we|would we|could we)\b", s["text"], re.I):
            continue                                   # a question or a hypothetical is not a guidance decision
        for label, rx in GUIDE:
            m = rx.search(s["text"])
            if m and not (label in ("raised", "lowered", "withdrawn") and NEGATED.search(s["text"][:m.end()])):
                hits.setdefault(label, s)
                if label == "reaffirmed" and STEER.search(s["text"]) and steer is None:
                    steer = s
                break
    for label in ("withdrawn", "lowered", "raised", "reaffirmed"):
        if label in hits:
            s = steer if label == "reaffirmed" and steer else hits[label]
            return dict(direction=label, steer="upper end of the range" if label == "reaffirmed" and steer else "",
                        evidence=s["text"], speaker=f"{s['speaker']}, {LABEL[s['role']]}")
    return dict(direction="not provided", steer="", evidence="", speaker="")


def capex_tone(call) -> dict:
    sents = [s for s in _sentences(call, lambda t: t["role"] in MGMT) if CAPEX.search(s["text"])]
    explicit = any(re.search(r"\bcapex\b|capital expenditure", s["text"], re.I) for s in sents)
    votes = {"accelerating": 0, "decelerating": 0, "paused": 0}
    for s in sents:
        for label, rx in CAPEX_DIR:
            if rx.search(s["text"]):
                votes[label] += 1
                break
    if not sents:
        return dict(direction="not discussed", inferred=True, sentences=0, evidence="")
    best = max(votes, key=votes.get)
    direction = best if votes[best] >= max(2, 0.4 * len(sents)) else "maintained"
    ev = next((s["text"] for s in sents if dict(CAPEX_DIR)[direction].search(s["text"])), sents[0]["text"]) \
        if direction in dict(CAPEX_DIR) else sents[0]["text"]
    return dict(direction=direction, inferred=not explicit, sentences=len(sents), evidence=ev)


def specificity(call) -> dict:
    fwd = [s for s in _sentences(call, lambda t: t["role"] in ("CEO", "CFO", "other_mgmt")) if FWD.search(s["text"])]
    quant = [s for s in fwd if PCT.search(s["text"]) or AMOUNT.search(s["text"])]
    refuse = [s for s in _sentences(call, lambda t: t["role"] in MGMT) if REFUSE.search(s["text"])]
    if quant:
        label = "quantitative"
    elif refuse and len(refuse) >= len(fwd) / 2:
        label = "refused to guide"
    elif fwd:
        label = "qualitative only"
    else:
        label = "none"
    return dict(label=label, forward=len(fwd), with_numbers=len(quant), refusals=len(refuse),
                example=quant[0]["text"] if quant else (fwd[0]["text"] if fwd else ""))


def _words(text):
    return {w for w in re.findall(r"[a-z][a-z-]{2,}", text.lower()) if w not in STOP}


def qa_scorecard(call) -> dict:
    """Pair each analyst turn with the management answers until the next analyst/operator turn and rate the answer."""
    from earnings.engine.analyse import TOPIC_NAME, _topic
    turns, qa = call["turns"], call["qa_start"]
    rows = []
    i = qa
    while i < len(turns):
        t = turns[i]
        if t["role"] != "analyst" or len(t["text"].split()) < 8:
            i += 1
            continue
        j, ans = i + 1, []
        while j < len(turns) and turns[j]["role"] == "operator" and \
                not re.search(r"\b(question|line|next)\b", turns[j]["text"], re.I):   # an interruption, not the next question
            j += 1
        while j < len(turns) and turns[j]["role"] in MGMT:
            ans.append(turns[j])
            j += 1
        a_text = " ".join(x["text"] for x in ans)
        q_words, a_words = _words(t["text"]), _words(a_text)
        overlap = len(q_words & a_words) / max(1, len(q_words))
        n = len(a_text.split())
        refuse = len(REFUSE.findall(a_text))
        if n < 25 or (refuse and n < 80):
            rating = "non-answer"
        elif refuse:
            rating = "deflected"
        elif overlap < 0.2 or n < 80:
            rating = "partial"
        else:
            rating = "direct"
        tid = _topic(t["text"])
        rows.append(dict(analyst=t["speaker"], firm=t.get("firm", ""), topic=TOPIC_NAME[tid] if tid != "G00" else "Other",
                         question=_clean(t["text"])[:160], answered_by=", ".join(dict.fromkeys(x["speaker"] for x in ans)) or "-",
                         answer_words=n, overlap=round(overlap, 2), rating=rating))
        i = j
    weight = {"direct": 0, "partial": 0.4, "deflected": 0.75, "non-answer": 1}
    score = round(10 * np.mean([weight[r["rating"]] for r in rows]), 1) if rows else None
    counts = {k: sum(r["rating"] == k for r in rows) for k in weight}
    return dict(score=score, counts=counts, rows=rows)


def cautious_quotes(call, rows: pd.DataFrame, k: int = 3) -> list[dict]:
    m = rows[(rows.quarter == call["quarter"]) & rows.role.isin(MGMT)]
    neg = m.groupby("Sentence").agg(score=("Final score", "sum"), words=("Word", lambda w: list(w)),
                                    finals=("Final score", lambda f: list(f)))
    neg = neg[neg.score < 0]
    neg["hedge"] = [sum(len(rx.findall(t)) for rx in HEDGE_RX.values()) for t in neg.index]
    neg = neg.sort_values(["hedge", "score"], ascending=[False, True])
    sents = _sentences(call, lambda t: t["role"] in MGMT)
    by_text = {}
    for idx, s in enumerate(sents):
        by_text.setdefault(s["text"], (idx, s))
    out = []
    for text, r in neg.iterrows():
        hit = by_text.get(_clean(text))
        if not hit or not 8 <= len(text.split()) <= 60 or text.rstrip().endswith("?"):
            continue
        idx, s = hit
        prev = sents[idx - 1]["text"] if idx > 0 and sents[idx - 1]["turn"] == s["turn"] else ""
        marks = sorted({w for w, f in zip(r.words, r.finals) if f < 0} | {w for w in HEDGE if HEDGE_RX[w].search(text)},
                       key=len, reverse=True)
        out.append(dict(quote=_clean(text), marks=marks, score=int(r.score), speaker=f"{s['speaker']}, {LABEL[s['role']]}",
                        when=f"[{_clock(s['start'])}] {s['section']}".strip(), context=prev))
        if len(out) == k:
            break
    return out


def key_numbers(call) -> list[dict]:
    out, seen = [], set()
    for s in _sentences(call, lambda t: t["role"] in ("CEO", "CFO", "ir_host")):
        txt = s["text"]
        if re.search(r"\b(expect\w*|guidance|outlook|forecast\w*|we'd|would|anticipat\w*)\b", txt, re.I):
            continue                                   # reported numbers only, not the outlook
        for name, rx in METRICS:
            if name in seen or not re.search(rx, txt, re.I):
                continue
            pct = PCT.search(txt)
            amt = AMOUNT.search(txt)
            if not pct and not amt:
                continue
            if name in ("Gross margin", "Operating profit / margin") and not pct:
                continue
            m = re.search(rx, txt, re.I)
            window = txt[m.start(): m.start() + 160]
            pct = PCT.search(window) or pct
            amt = AMOUNT.search(window) or amt
            direction = "down" if DOWN.search(window) and not UP.search(window[:40]) else ("up" if UP.search(window) else "")
            fmt = lambda m: m.group(1) + ("%" if m.group(2).lower().startswith(("%", "percent")) and "point" not in m.group(2).lower()
                                          else "pp" if "point" in m.group(2).lower() else " bps")
            sign = "+" if direction == "up" else "−" if direction == "down" else ""
            if name in ("Gross margin", "Operating profit / margin") and "margin" in window.lower()[:40]:
                pcts = list(PCT.finditer(window))
                lvl = re.search(r"(?:was|were|of|at|reached|came in at|to)\s+(\d+(?:\.\d+)?)\s?%", window)
                if not lvl:
                    continue
                value = lvl.group(1) + "%"
                chg = next((p for p in pcts[1:] if "point" in p.group(2).lower() or "bps" in p.group(2).lower() or "basis" in p.group(2).lower()), None)
                change = (sign + fmt(chg)) if chg else ""
            else:
                value = _clean(amt.group(0)).rstrip(",.") if amt else ""
                if value and re.search(r"\bnegative\b[^.]{0,40}" + re.escape(amt.group(0).strip()[:6]), txt, re.I):
                    value = "−" + value
                change = (sign + fmt(pct)) if pct else ""
            out.append(dict(metric=name, value=value, change=change, direction=direction if change else "", source=txt))
            seen.add(name)
    return out


# ------------------------------------------------------------------ the page's data
def signals(calls: list[dict], rows: pd.DataFrame, per: pd.DataFrame, topics: pd.DataFrame, company: str) -> dict:
    cur = calls[-1]
    prev = calls[-2] if len(calls) > 1 else None
    hist = per.net_mgmt.iloc[:-1].dropna()
    net = float(per.net_mgmt.iloc[-1])
    if len(hist) >= 3 and hist.std() > 0:
        z = (net - hist.mean()) / hist.std()
        sentiment = round(float(np.clip(5 + 2 * z, 0, 10)), 1)
    else:                                                    # too few earlier calls: anchor at a typical call (0.62)
        sentiment = round(float(np.clip(5 + 5 * (net - 0.62) / 0.38, 0, 10)), 1)
    h_cur = hedge_counts(cur)
    h_prev = hedge_counts(prev) if prev else None
    tone = tone_split(cur, rows)
    g_cur, g_prev = guidance(cur), (guidance(prev) if prev else None)
    qa = qa_scorecard(cur)
    spec = specificity(cur)
    cap = capex_tone(cur)
    # narrative shift: biggest topic move and tone move vs prior call
    shift, compare = "", {}
    if prev:
        t = topics[topics.side == "Management"].pivot_table(index="topic", columns="quarter", values="share")
        t = t.drop(index="Other / procedural", errors="ignore")
        d = (t[cur["quarter"]] - t[prev["quarter"]]).sort_values()
        up_t, dn_t = d.index[-1], d.index[0]
        p_net = float(per.net_mgmt.iloc[-2])
        shift = (f"Management spent {d.iloc[-1]:.0f} points more of its words on {up_t} "
                 f"({t.loc[up_t, prev['quarter']]:.0f}% → {t.loc[up_t, cur['quarter']]:.0f}%) and "
                 f"{-d.iloc[0]:.0f} points less on {dn_t}, while its tone "
                 f"{'rose' if net > p_net + 0.03 else 'fell' if net < p_net - 0.03 else 'held'} "
                 f"({p_net:.2f} → {net:.2f}).")
        def side(call, h, g, q_net):
            top3 = t[call["quarter"]].sort_values(ascending=False).head(3)
            return dict(quarter=call["quarter"], date=str(call["date"]), net=round(q_net, 2), hedges=h["total"],
                        guidance=g["direction"], topics=[f"{k} {v:.0f}%" for k, v in top3.items()])
        compare = dict(prev=side(prev, h_prev, g_prev, p_net), cur=side(cur, h_cur, g_cur, net))
    numbers = key_numbers(cur)
    ql = re.sub(r"(\d{4})Q(\d)", r"Q\2 \1", cur["quarter"])
    summary = (f"{company}'s {ql} call scored {sentiment:.1f}/10 on our tone scale "
               f"({'above' if sentiment > 5.5 else 'below' if sentiment < 4.5 else 'in line with'} its own recent calls), "
               f"with {tone['pct']['positive']}% of management's words in positive sentences and {tone['pct']['cautious']}% in cautious ones. "
               f"Guidance language: {g_cur['direction']}; hedge words {h_cur['total']}"
               + (f" vs {h_prev['total']} last call" if h_prev else "") + f"; Q&A defensiveness {qa['score'] if qa['score'] is not None else '–'}/10.")
    return dict(company=company, quarter=cur["quarter"], date=str(cur["date"]), url=cur.get("url", ""),
                prev_quarter=prev["quarter"] if prev else None, summary=summary,
                sentiment=dict(score=sentiment, net=round(net, 3), history_mean=round(float(hist.mean()), 3) if len(hist) else None,
                               history_calls=int(len(hist))),
                tone=tone, hedges=dict(cur=h_cur, prev=h_prev), guidance=dict(cur=g_cur, prev=g_prev), capex=cap,
                qa=qa, quotes=cautious_quotes(cur, rows), specificity=spec, shift=shift, compare=compare, numbers=numbers)
