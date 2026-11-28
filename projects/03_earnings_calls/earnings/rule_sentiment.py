"""PART A - rule-based, context-aware sentiment (Loughran-McDonald base + named context rules 3a-3i).

Every word in the output gets a BASE score from the lexicon (+1 / -1 / 0) and a FINAL score after the context
rules; every change names its rule. Words outside the lexicon are ignored. Pure Python, no AI, deterministic.

    score_sentence(text, role="CEO")   -> list of row dicts for one sentence (used by the tests)
    score_call(turns, qa_start)        -> (rows, ignored_courtesy, excluded_step0) for one call
"""
import os, re, pathlib, functools
import pandas as pd, yaml

LEX_YAML = pathlib.Path(__file__).resolve().parent.parent / "lexicon" / "rules_lexicon.yaml"
ROLE_LABEL = {"CEO": "CEO", "CFO": "CFO", "ir_host": "Investor Relations", "other_mgmt": "SAP management",
              "operator": "Operator", "analyst": "Analyst"}

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9&/]*(?:'[a-z]+)?%?|[.,;:!?()–—-]")
HARD_BOUNDARY = {".", "!", "?", ";", ":", "(", ")", "–", "—"}
SUBJECTS = {"we", "i", "you", "they", "he", "she", "it", "there", "this", "that's", "it's", "we're", "we've",
            "i'm", "i'd", "we'll", "we'd", "they're", "our", "these", "those"}
NEG_WORDS = {"no", "not", "never", "none", "nothing", "without", "neither", "nor"}
CLAUSE_STARTERS = {"because", "which", "whereas", "while", "whilst", "but", "however", "although", "though",
                   "nevertheless", "nonetheless", "despite", "notwithstanding"}
PRE_SKIP = {"the", "our", "its", "their", "a", "an", "in", "of", "on", "some", "any", "further", "significantly",
            "slightly", "much", "materially", "sharply", "considerably", "even", "this", "that", "these", "those",
            "-", "overall", "total", "year-over-year", "continued", "continuously", "very", "far", "substantially"}
POST_SKIP = {"has", "have", "had", "is", "are", "was", "were", "be", "been", "being", "will", "would", "should",
             "could", "also", "further", "already", "now", "significantly", "slightly", "sharply", "materially",
             "considerably", "continued", "continue", "continues", "to", "again", "even", "then", "clearly",
             "somewhat", "all", "of", "by", "nicely", "strongly", "quite", "really", "actually", "meaningfully",
             "substantially", "massively", "dramatically", "rapidly", "steadily", "-", "by"}


PRE_STOP = {"is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "will", "would", "can", "could",
            "should", "may", "might", "do", "does", "did", "than", "as", "to", "that", "which", "who"}
POST_PREP = {"from", "in", "at", "for", "across", "within", "on", "of"}


# Loughran-McDonald list as shipped with pysentiment2 0.1.1 (only the sentiment columns are kept)
LM_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lexicon", "LM.csv")


@functools.lru_cache(None)
def lexicon():
    cfg = yaml.safe_load(open(LEX_YAML))
    lm = pd.read_csv(LM_CSV)
    pos = {w.lower() for w in lm[lm.Positive > 0].Word.astype(str)}
    neg = {w.lower() for w in lm[lm.Negative > 0].Word.astype(str)}
    drop = set(cfg["lm_remove"])
    pos, neg = (pos - drop) | set(cfg["add_positive"]), (neg - drop) | set(cfg["add_negative"])
    neutral = {}
    for d, words in cfg["neutral"].items():
        for w in words: neutral[w] = d
    phrases = sorted([w for w in neutral if " " in w], key=lambda w: -len(w))
    single = {w: d for w, d in neutral.items() if " " not in w}
    alt = lambda xs: "|".join(xs)
    return dict(cfg=cfg, pos=pos, neg=neg, neutral=single,
                phrase_re=[(p, re.compile(r"(?<![a-z0-9])" + re.escape(p).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"), neutral[p]) for p in phrases],
                courtesy=re.compile(r"(?<![a-z])(?:" + alt(cfg["courtesy"]) + r")(?![a-z])"),
                idioms=re.compile(r"(?<![a-z])(?:" + alt(cfg["idioms"]) + r")(?![a-z])"),
                accounting=re.compile(r"(?<![a-z])(?:" + alt(cfg["accounting_items"]) + r")(?![a-z])"),
                resolved=re.compile(r"(?<![a-z])(?:" + alt(map(re.escape, cfg["resolved_phrases"])) + r")(?![a-z])"),
                disclaimer=re.compile("|".join(map(re.escape, cfg["disclaimer"] + ["risks and uncertainties",
                                                                                 "filings with the sec"]))),
                neg_targets=set(cfg["negative_targets"]), pos_targets=set(cfg["positive_targets"]),
                up_pre=set(cfg["up_words"]["pre"]), up_post=set(cfg["up_words"]["post"]),
                down_pre=set(cfg["down_words"]["pre"]), down_post=set(cfg["down_words"]["post"]),
                negators=set(cfg["negators"]))


def _comparison_res(L):
    ex = L["cfg"]["expectation_words"]
    det = r"(?:(?:our|the|what|market|analyst|many|some|most|we|i|people|investors|had|have|would have|might have|originally|initially|previously|own|initial|original|been|consensus)\s+){0,4}"
    good = re.compile(r"(?<![a-z])(better|less\s+\w+|smaller|milder|above|ahead\s+of|exceeded|exceeding|exceeds|exceed|beat|beating|surpassed|higher\s+than|stronger\s+than|over-delivered\s+on|outperformed)\s+(?:than\s+)?" + det + "(" + ex + r")(?![a-z])")
    bad = re.compile(r"(?<![a-z])(below|short\s+of|missed|behind|lower\s+than|worse\s+than|weaker\s+than|softer\s+than|slower\s+than)\s+" + det + "(" + ex + r")(?![a-z])")
    return good, bad


def tokenize(text):
    s = text.lower().replace("’", "'").replace("‘", "'")
    return s, [dict(i=i, t=m.group(), a=m.start(), b=m.end()) for i, m in enumerate(TOKEN_RE.finditer(s))]


def _span_tokens(toks, a, b):
    return [t["i"] for t in toks if t["a"] >= a and t["b"] <= b]


def _clauses(toks):
    """clause id per token. Boundaries: sentence punctuation, ; : dashes, contrast/subordinating words,
    'and/or/so/then' + subject pronoun, and a comma followed by a subject pronoun. List commas do not end a clause."""
    cid, out = 0, []
    for k, t in enumerate(toks):
        nxt = toks[k + 1]["t"] if k + 1 < len(toks) else ""
        prv = toks[k - 1]["t"] if k else ""
        if t["t"] in HARD_BOUNDARY: cid += 1; out.append(cid); continue
        if t["t"] in CLAUSE_STARTERS and not (t["t"] == "but" and nxt in ("also", "not")): cid += 1
        elif t["t"] in ("and", "or", "so", "then") and nxt in SUBJECTS: cid += 1
        elif prv == "," and t["t"] in SUBJECTS: cid += 1
        elif prv == "," and t["t"] in ("and", "or", "so") and nxt not in NEG_WORDS: cid += 1
        out.append(cid)
    return out


def _negators(toks, L, consumed):
    """indices of tokens that open a negation scope"""
    out = []
    for k, t in enumerate(toks):
        w, nxt = t["t"], toks[k + 1]["t"] if k + 1 < len(toks) else ""
        if k in consumed: continue
        if f"{w} {nxt}" in ("not only", "not just", "not least", "no matter", "nothing but", "no wonder"): continue
        if w == "no" and (nxt in (",", ".", "!", "?", "") or k == 0 and nxt == ","): continue   # 'No, ...' answer
        if w in L["negators"] or w.endswith("n't") or f"{w} {nxt}" in ("no longer", "lack of", "absence of", "free of"):
            out.append(k)
    return out


def _item(L, w):
    if w in L["pos"]: return "Positive", 1
    if w in L["neg"]: return "Negative", -1
    if w in L["neutral"]: return "Neutral", 0
    return None


def _target_polarity(L, it):
    w = it["word"]
    if it.get("dir") == "up_good": return 1
    if it.get("dir") == "up_bad" or it.get("acct"): return -1
    if w in L["neg_targets"]: return -1
    if w in L["pos_targets"]: return 1
    return None


def score_sentence(text, role="CEO", speaker="", section="Prepared remarks", next_text="", is_question=None):
    L = lexicon()
    s, toks = tokenize(text)
    if not toks: return [], []
    clause = _clauses(toks)
    is_question = role == "analyst" if is_question is None else is_question
    mgmt = role in ("CEO", "CFO", "other_mgmt", "ir_host")

    # 3f courtesy phrases -> ignored (logged separately, never in the scored output)
    ignored, courtesy_log = set(), []
    for m in L["courtesy"].finditer(s):
        ids = _span_tokens(toks, m.start(), m.end()); ignored |= set(ids)
        hit = [toks[i]["t"] for i in ids if _item(L, toks[i]["t"]) and _item(L, toks[i]["t"])[1] != 0]
        if hit: courtesy_log.append(dict(phrase=text[m.start():m.end()], words=", ".join(hit)))

    # Step 1 - base classification (multi-word neutral terms first, longest match)
    items, used = [], set(ignored)
    for p, rx, d in L["phrase_re"]:
        for m in rx.finditer(s):
            ids = _span_tokens(toks, m.start(), m.end())
            if not ids or used & set(ids): continue
            used |= set(ids)
            items.append(dict(k=ids[0], last=ids[-1], word=text[m.start():m.end()], group="Neutral", base=0, dir=d))
    for t in toks:
        if t["i"] in used or not t["t"][0].isalpha(): continue
        g = _item(L, t["t"])
        if g: items.append(dict(k=t["i"], last=t["i"], word=t["t"], group=g[0], base=g[1],
                                dir=L["neutral"].get(t["t"]) if g[0] == "Neutral" else None))
    items.sort(key=lambda x: x["k"])
    for it in items:
        it.update(final=it["base"], rules=[], notes=[], word_disp=text[toks[it["k"]]["a"]:toks[it["last"]]["b"]])
    at = {i: it for it in items for i in range(it["k"], it["last"] + 1)}
    fixed = set()   # items whose score is settled by a fixed expression

    # 3a idioms ('no doubt', 'never been stronger'): doubt-type word -> 0, its negator consumed
    consumed = set()
    for m in L["idioms"].finditer(s):
        for i in _span_tokens(toks, m.start(), m.end()):
            if toks[i]["t"] in L["negators"] or toks[i]["t"].endswith("n't"): consumed.add(i)
            it = at.get(i)
            if it is None: continue
            it["rules"].append("Fixed expression"); fixed.add(id(it))
            if it["base"] < 0: it["final"] = 0; it["notes"].append(f"idiom '{m.group()}': negation strengthens the statement")
            else: it["notes"].append(f"idiom '{m.group()}': stays positive")

    # 3f accounting line items merely named -> 0 (3b may still apply below)
    for m in L["accounting"].finditer(s):
        for i in _span_tokens(toks, m.start(), m.end()):
            it = at.get(i)
            if it is None or it["base"] == 0: continue
            it.update(final=0, acct=True); it["rules"].append("Fixed expression")
            it["notes"].append(f"'{m.group()}' names a line item / fixed term, no polarity"); fixed.add(id(it))

    # 3b change words acting on a noun ('losses narrowed', 'lower margin', 'higher costs')
    claimed = set()
    for it in items:
        p = _target_polarity(L, it)
        if p is None or (id(it) in fixed and not it.get("acct")): continue
        d, dk = None, None
        k = it["k"] - 1; steps = 0                      # look back
        while k >= 0 and steps < 4 and clause[k] == clause[it["k"]]:
            w = toks[k]["t"]
            if k in claimed: break
            if w in L["up_pre"]: d, dk = 1, k; break
            if w in L["down_pre"]: d, dk = -1, k; break
            if w in PRE_STOP: break
            if w in PRE_SKIP or w[0].isdigit() or (w[0].isalpha() and (k not in at or (at[k]["base"] == 0 and _target_polarity(L, at[k]) is None))):
                k -= 1; steps += 1; continue
            break
        if d is None:                                    # look forward
            k = it["last"] + 1; steps = 0
            while k < len(toks) and steps < 7 and clause[k] == clause[it["k"]]:
                w = toks[k]["t"]
                if w in L["up_post"] and k not in claimed: d, dk = 1, k; break
                if w in L["down_post"] and k not in claimed: d, dk = -1, k; break
                if w in POST_SKIP or w.endswith("ly") or w[0].isdigit() or w in POST_PREP: k += 1; steps += 1; continue
                if w[0].isalpha() and (k not in at or (at[k]["base"] == 0 and _target_polarity(L, at[k]) is None)):
                    k += 1; steps += 1; continue          # 'headwinds from energy prices have eased'
                break
        if d is None: continue
        claimed.add(dk)
        rule = "Diminisher" if d < 0 else "Intensifier"
        it["final"] = p * d; it["rules"].append(rule)
        it["notes"].append(f"'{toks[dk]['t']}' {'reduces' if d < 0 else 'increases'} '{it['word']}' (a {'good' if p > 0 else 'bad'} thing) -> {'+1' if p * d > 0 else '-1'}")
        dw = at.get(dk)
        if dw is not None and dw is not it:
            dw["final"] = 0; dw["rules"].append(rule); fixed.add(id(dw))
            dw["notes"].append(f"change word; its polarity is carried by '{it['word']}'")

    # 3c comparisons with expectations
    good, bad = _comparison_res(L)
    for rx, sign in ((good, 1), (bad, -1)):
        for m in rx.finditer(s):
            comp_ids = _span_tokens(toks, m.start(1), m.end(1)); tgt_ids = _span_tokens(toks, m.start(2), m.end(2))
            if claimed & set(comp_ids): continue        # 'lower than anticipated revenue' is already scored by rule 3b
            comp_items = [at[i] for i in comp_ids if i in at and at[i]["base"] != 0]
            for i in range(comp_ids[0], tgt_ids[-1] + 1):    # negative/positive words inside the comparison
                it = at.get(i)
                if it is None or id(it) in fixed: continue
                if it["base"] != 0 and it not in comp_items and it["final"] != sign:
                    it["final"] = sign; it["rules"].append("Comparison"); fixed.add(id(it))
                    it["notes"].append(f"'{m.group()}' -> {'better' if sign > 0 else 'worse'} than expected")
            for it in comp_items:
                if "Comparison" not in it["rules"]: it["rules"].append("Comparison"); fixed.add(id(it))
            if not comp_items:
                ti = tgt_ids[-1]; it = at.get(ti)
                if it is None:
                    it = dict(k=ti, last=ti, word=toks[ti]["t"], word_disp=text[toks[ti]["a"]:toks[ti]["b"]], group="Neutral",
                              base=0, final=0, rules=[], notes=[], dir=None); items.append(it); at[ti] = it
                if it["final"] != sign:
                    it["final"] = sign; it["rules"].append("Comparison"); fixed.add(id(it))
                    it["notes"].append(f"'{m.group()}' -> {'better' if sign > 0 else 'worse'} than expected")
    items.sort(key=lambda x: x["k"])

    # 3a negation scope: from the negator to the end of its clause
    negs = _negators(toks, L, consumed)
    for it in items:
        if id(it) in fixed or it["final"] == 0: continue
        ns = [n for n in negs if clause[n] == clause[it["k"]]]
        before = [n for n in ns if n < it["k"]]
        if before:
            n = before[-1]; old = it["final"]; it["final"] = -old; it["rules"].append("Negation scope")
            it["notes"].append(f"negated by '{toks[n]['t']}' -> {'reassurance' if old < 0 else 'negated positive'}")
        elif ns:
            it["notes"].append(f"REVIEW (3i-a): negator '{toks[ns[0]]['t']}' comes after this word in the clause; base kept")

    # 3e reported views (management naming someone else's worry)
    if mgmt:
        cfg = L["cfg"]
        rx3 = re.compile(r"(?<![a-z])(?:investors?|analysts?|people|the market|observers|others|critics|s[ck]eptics|the press|the media|some people|many people)\s+(?:\w+\s+){0,3}?" + cfg["reported_verbs"] + r"(?![a-z])")
        rxy = re.compile(r"(?<![a-z])(?:you|some of you|many of you|a lot of you|you guys)\s+(?:\w+\s+){0,2}?(?:asked|ask|asking|mentioned|raised|said|pointed out|wondered|wonder|were concerned|are concerned|worry|worried|fear|feared|questioned|referred)(?![a-z])")
        rxt = re.compile(r"(?<![a-z])there\s+(?:has|have|had)?\s*(?:been|is|are|was|were)\s+(?:some\s+|a lot of\s+|many\s+|lots of\s+|a few\s+)?(?:concerns?|worries|speculation|fears?|questions?|debate|noise|doubts?)(?![a-z])")
        for rx in (rx3, rxy, rxt):
            for m in rx.finditer(s):
                ids = _span_tokens(toks, m.start(), m.end())
                if not ids: continue
                c = clause[ids[0]]
                for it in items:
                    if clause[it["k"]] == c and it["k"] >= ids[0] and it["final"] != 0:
                        it["pre_rv"] = it["final"]; it["final"] = 0; it["rules"].append("Reported view")
                        it["notes"].append(f"someone else's view ('{m.group()}'), not management's own position")

    # 3d contrast / concession (within the sentence)
    def net(lst): return sum(x.get("pre_rv", x["final"]) for x in lst)
    for k, t in enumerate(toks):
        w, nxt, prv = t["t"], toks[k + 1]["t"] if k + 1 < len(toks) else "", toks[k - 1]["t"] if k else ""
        mid = (w in ("but", "however", "nevertheless", "nonetheless") and k > 0 and nxt not in ("also", "not")
               and prv not in ("all", "nothing", "last")) or (w == "yet" and prv == ",")
        lead = w in ("despite", "although", "notwithstanding") or (w == "though" and prv == "even") or \
               (w == "even" and nxt == "if") or (w in ("while", "whilst") and k == 0) or (w == "spite" and prv == "in")
        if not (mid or lead): continue
        if mid:
            start = max([j for j in range(k) if toks[j]["t"] in (".", "!", "?", ";")] + [-1]) + 1
            conc = [it for it in items if start <= it["k"] < k]
            end = next((j for j in range(k + 1, len(toks)) if toks[j]["t"] in ("but", "however", ";")), len(toks))
            main = [it for it in items if k < it["k"] < end]
        else:
            if w == "though" and k + 1 >= len(toks) - 1: continue
            comma = next((j for j in range(k + 1, len(toks)) if toks[j]["t"] in (",", ";")), None)
            if k <= 1 or (k > 0 and prv == ","):
                endc = comma if comma is not None else len(toks)
            else:
                endc = len(toks)
            conc = [it for it in items if k <= it["k"] < endc]
            main = [it for it in items if it not in conc and (it["k"] >= endc or it["k"] < k)]
        cn, mn = net(conc), sum(x["final"] for x in main)
        if cn and mn and (cn > 0) != (mn > 0):
            for it in conc:
                if it["final"] != 0 or "pre_rv" in it:
                    it["final"] = 0; it["rules"].append("Concession")
                    it["notes"].append(f"conceded part ('{w}'); the main clause carries the sentiment")
            for it in main:
                if it["final"] != 0: it["rules"].append("Contrast"); it["notes"].append(f"main clause after/around '{w}'")
        elif cn and not mn:
            for it in conc:
                if it["final"] != 0: it["notes"].append(f"REVIEW (3i-b): '{w}' present but the other clause has no scored word")

    # 3g paragraph context: a problem framed as past and resolved
    res_here = L["resolved"].search(s); res_next = L["resolved"].search(next_text.lower())
    refers = re.match(r"\s*(it|this|that|these|those|all of (this|that)|that's|it's|this is)\b", next_text.lower())
    if res_here or (res_next and refers):
        for it in items:
            if it["final"] < 0 and (not res_here or it["k"] <= _span_tokens(toks, res_here.start(), res_here.end())[-1]):
                it["final"] = 0; it["rules"].append("Paragraph context")
                it["notes"].append("problem described as past and resolved ('" + (res_here or res_next).group() + "')")

    # 3e hypotheticals and questions (score kept, marked)
    hypo = re.search(r"(?<![a-z])(?<!even )(?<!as )(?:if(?!\s+(?:you|i may|anything|any|not)\b)|unless|assuming|in case|in the event|were to|should there be)(?![a-z])", s)
    for it in items:
        if hypo: it["rules"].append("Hypothetical"); it["notes"].append(f"conditional ('{hypo.group()}'); polarity kept")
        if is_question: it["rules"].append("Question"); it["notes"].append("analyst question - filter out for management tone")
        elif text.rstrip().endswith("?") and it["final"] != 0 and mgmt:
            it["notes"].append("REVIEW (3i-d): question asked by management (rhetorical?)")

    # 3i-c: change word next to a scored word that is not a listed target
    for it in items:
        if it["final"] != 0 and it["final"] == it["base"] and _target_polarity(L, it) is None and it["k"] > 0 \
                and toks[it["k"] - 1]["t"] in (L["up_pre"] | L["down_pre"]) and (it["k"] - 1) not in claimed:
            it["notes"].append(f"REVIEW (3i-c): change word '{toks[it['k'] - 1]['t']}' before it; not a listed target, base kept")

    # 3h sentence consistency
    tot = sum(it["final"] for it in items)
    meaning = "positive" if tot > 0 else "negative" if tot < 0 else "neutral"
    if any(it["final"] > 0 for it in items) and any(it["final"] < 0 for it in items):
        for it in items:
            if it["final"] != 0 and (tot == 0 or (it["final"] > 0) != (tot > 0)):
                it["notes"].append(f"REVIEW (3h): opposite to the sentence's overall meaning ({meaning})")

    rows = []
    for it in items:
        rules = list(dict.fromkeys(it["rules"]))
        f = it["final"]
        rows.append({"Word": it["word_disp"], "Section": section, "Speaker": speaker, "Sentence": text.strip(),
                     "Group": it["group"], "Base score": it["base"],
                     "Context rule applied": " + ".join(rules) if rules else "None",
                     "Final group": "Positive" if f > 0 else "Negative" if f < 0 else "Neutral", "Final score": f,
                     "Comment / Review flag": "; ".join(dict.fromkeys(it["notes"])), "Sentence meaning (3h)": meaning})
    return rows, courtesy_log


_ABBR = re.compile(r"\b(Mr|Ms|Mrs|Dr|St|vs|approx|Inc|Corp|Ltd|No|Co|etc|e\.g|i\.e|U\.S|Q[1-4])\.")


def sentences(par):
    p = _ABBR.sub(lambda m: m.group(1).replace(".", "\x00") + "\x00", par)
    out = re.split(r"(?<=[.!?])[\"']?\s+(?=[\"'(]?[A-Z0-9])", p)
    return [x.replace("\x00", ".").strip() for x in out if x.strip()]


def score_call(turns, qa_start):
    L = lexicon()
    rows, courtesy, excluded = [], [], []
    for i, t in enumerate(turns):
        sec = "Q&A" if i >= qa_start else "Prepared remarks"
        lab = f"{t['speaker']} ({'Analyst, ' + t['firm'] if t['role'] == 'analyst' else ROLE_LABEL[t['role']]})"
        if t["role"] == "operator":
            excluded.append(dict(Section=sec, Speaker=lab, Text=" ".join(t["text"].split()), Reason="operator (procedural)"))
            continue
        for par in t["text"].split("\n"):
            ss = sentences(par)
            for j, snt in enumerate(ss):
                if t["role"] == "ir_host" and L["disclaimer"].search(snt.lower()):
                    excluded.append(dict(Section=sec, Speaker=lab, Text=snt, Reason="Safe Harbor / non-IFRS disclaimer"))
                    continue
                r, c = score_sentence(snt, role=t["role"], speaker=lab, section=sec,
                                      next_text=ss[j + 1] if j + 1 < len(ss) else "")
                rows += r
                courtesy += [dict(Section=sec, Speaker=lab, Sentence=snt, **x) for x in c]
    return rows, courtesy, excluded
