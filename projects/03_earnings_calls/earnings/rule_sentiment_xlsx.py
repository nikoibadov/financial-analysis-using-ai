"""PART A workbook: one sheet per call (word-level rows, summary block with COUNTIF/SUM formulas),
a Summary sheet comparing all calls, plus Method, Step0_excluded and Ignored_courtesy sheets.

    python -m earnings.rule_sentiment_xlsx      -> output/SAP_RuleBased_Sentiment.xlsx (+ output/rule_sentiment_rows.csv)
"""
import pathlib, yaml, pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from earnings.transcripts_txt import call_turns
from earnings.rule_sentiment import score_call, lexicon, LEX_YAML

COLS = ["#", "Word", "Section (Prepared remarks / Q&A)", "Speaker", "Sentence (full context)",
        "Group (Positive / Negative / Neutral)", "Base score (+1 / -1 / 0)", "Context rule applied", "Final group",
        "Final score", "Comment / Review flag", "Sentence meaning (3h)"]
KEYS = ["Word", "Section", "Speaker", "Sentence", "Group", "Base score", "Context rule applied", "Final group",
        "Final score", "Comment / Review flag", "Sentence meaning (3h)"]
WIDTH = [7, 16, 15, 30, 95, 12, 9, 26, 11, 9, 70, 12]
HDR = 5                     # header row; data starts at HDR + 1
F = "Arial"
GREEN, RED = PatternFill("solid", fgColor="C6EFCE"), PatternFill("solid", fgColor="FFC7CE")
HEAD = PatternFill("solid", fgColor="D9E1F2")


def _font(ws, bold_rows=()):
    for row in ws.iter_rows():
        for c in row:
            c.font = Font(name=F, size=10, bold=c.row in bold_rows)


def _call_sheet(wb, name, title, rows):
    ws = wb.create_sheet(name)
    n = HDR + len(rows)                                   # last data row
    rng = lambda col: f"${col}${HDR + 1}:${col}${n}"
    ws["A1"] = title
    labels = ["Positive", "Negative", "Neutral", "Total sentiment score", "Net sentiment ratio",
              "Overall classification", "Words changed by context", "Rows flagged REVIEW"]
    forms = [f'=COUNTIF({rng("I")},"Positive")', f'=COUNTIF({rng("I")},"Negative")', f'=COUNTIF({rng("I")},"Neutral")',
             f'=SUM({rng("J")})', "=IF(A3+B3=0,0,(A3-B3)/(A3+B3))",
             '=IF(E3>0.05,"Positive",IF(E3<-0.05,"Negative","Neutral"))',
             f'=SUMPRODUCT(--({rng("G")}<>{rng("J")}))', f'=COUNTIF({rng("K")},"*REVIEW*")']
    for j, (l, f) in enumerate(zip(labels, forms), 1):
        ws.cell(2, j, l); ws.cell(3, j, f)
    ws["E3"].number_format = "0.000"
    ws.cell(4, 1, "Counts after context adjustment. Net ratio = (Positive - Negative) / (Positive + Negative); "
                  "Positive if > 0.05, Negative if < -0.05. Filter column K for 'REVIEW' to see rows a human should check.")
    for j, c in enumerate(COLS, 1): ws.cell(HDR, j, c)
    for i, r in enumerate(rows, 1):
        ws.append([i] + [r[k] for k in KEYS])
    _font(ws, bold_rows=(1, 2, HDR))
    for j in range(1, 9): ws.cell(2, j).fill = HEAD
    for j in range(1, len(COLS) + 1):
        ws.cell(HDR, j).fill = HEAD; ws.cell(HDR, j).alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(j)].width = WIDTH[j - 1]
    ws.row_dimensions[HDR].height = 42
    ws.freeze_panes = f"A{HDR + 1}"
    ws.auto_filter.ref = f"A{HDR}:L{n}"
    area = f"A{HDR + 1}:L{n}"
    ws.conditional_formatting.add(area, FormulaRule(formula=[f'$I{HDR + 1}="Positive"'], fill=GREEN))
    ws.conditional_formatting.add(area, FormulaRule(formula=[f'$I{HDR + 1}="Negative"'], fill=RED))
    return n


def _net(sheet, n, extra=""):
    I, D, C = (f"'{sheet}'!${c}${HDR + 1}:${c}${n}" for c in "IDC")
    p = f'COUNTIFS({I},"Positive"{extra})'; m = f'COUNTIFS({I},"Negative"{extra})'
    return f"=IF({p}+{m}=0,0,({p}-{m})/({p}+{m}))"


def build(out="output/SAP_RuleBased_Sentiment.xlsx", raw_dir="data/raw/stockanalysis"):
    cfg = yaml.safe_load(open("speakers.yaml"))
    wb = Workbook(); summ = wb.active; summ.title = "Summary"
    allrows, excl, court, calls = [], [], [], []
    for f in sorted(pathlib.Path(raw_dir).glob("*.html")):
        q = f.stem
        title, date, turns, qa = call_turns(f, cfg)
        rows, c, e = score_call(turns, qa)
        name = f"SAP {q}"
        ceo = next((t["speaker"] for t in turns if t["role"] == "CEO"), "")
        cfo = next((t["speaker"] for t in turns if t["role"] == "CFO"), "")
        n = _call_sheet(wb, name, f"SAP {q} earnings call ({date:%d %b %Y}) - rule-based, context-aware sentiment "
                                  f"(Loughran-McDonald base + rules 3a-3i)", rows)
        calls.append(dict(q=q, date=date, sheet=name, n=n, ceo=ceo, cfo=cfo))
        allrows += [dict(quarter=q, **r) for r in rows]
        excl += [dict(Call=q, **x) for x in e]; court += [dict(Call=q, **x) for x in c]

    # Summary sheet
    S = ["Call", "Call date", "CEO", "CFO", "Positive", "Negative", "Neutral", "Total sentiment score",
         "Net sentiment ratio", "Overall classification", "Net ratio - management only (analyst questions excluded)",
         "Net ratio - CEO", "Net ratio - CFO", "Net ratio - management, prepared remarks",
         "Net ratio - management, Q&A", "Words changed by context", "Rows flagged REVIEW", "Worksheet"]
    summ["A1"] = "SAP earnings calls - rule-based, context-aware sentiment: all transcripts side by side"
    summ["A2"] = ("Every figure is a formula over the call worksheets (COUNTIF / COUNTIFS / SUM). Classification: "
                  "Positive if net ratio > 0.05, Negative if < -0.05, else Neutral.")
    for j, c in enumerate(S, 1): summ.cell(4, j, c)
    for i, c in enumerate(calls, 5):
        sh, n = c["sheet"], c["n"]
        R = lambda col: f"'{sh}'!${col}${HDR + 1}:${col}${n}"
        D, C = R("D"), R("C")
        vals = [c["q"], c["date"], c["ceo"], c["cfo"],
                f'=COUNTIF({R("I")},"Positive")', f'=COUNTIF({R("I")},"Negative")', f'=COUNTIF({R("I")},"Neutral")',
                f'=SUM({R("J")})', f"=IF(E{i}+F{i}=0,0,(E{i}-F{i})/(E{i}+F{i}))",
                f'=IF(I{i}>0.05,"Positive",IF(I{i}<-0.05,"Negative","Neutral"))',
                _net(sh, n, f',{D},"<>*(Analyst*"'), _net(sh, n, f',{D},"*(CEO)*"'), _net(sh, n, f',{D},"*(CFO)*"'),
                _net(sh, n, f',{D},"<>*(Analyst*",{C},"Prepared remarks"'), _net(sh, n, f',{D},"<>*(Analyst*",{C},"Q&A"'),
                f"='{sh}'!G3", f"='{sh}'!H3", sh]
        for j, v in enumerate(vals, 1): summ.cell(i, j, v)
        summ.cell(i, 2).number_format = "yyyy-mm-dd"
        for j in range(9, 16):
            if j != 10: summ.cell(i, j).number_format = "0.000"
    last = 4 + len(calls)
    _font(summ, bold_rows=(1, 4))
    for j in range(1, len(S) + 1):
        summ.cell(4, j).fill = HEAD; summ.cell(4, j).alignment = Alignment(wrap_text=True, vertical="top")
        summ.column_dimensions[get_column_letter(j)].width = 13 if j > 4 else (16 if j > 2 else 11)
    summ.row_dimensions[4].height = 70
    summ.freeze_panes = "B5"; summ.auto_filter.ref = f"A4:R{last}"
    summ.conditional_formatting.add(f"J5:J{last}", FormulaRule(formula=['$J5="Positive"'], fill=GREEN))
    summ.conditional_formatting.add(f"J5:J{last}", FormulaRule(formula=['$J5="Negative"'], fill=RED))
    ch = LineChart(); ch.title = "Net sentiment ratio per call"; ch.height, ch.width = 9, 26
    ch.y_axis.title = "Net ratio"; ch.x_axis.title = "Call"
    for col in (9, 12, 13):
        ch.add_data(Reference(summ, min_col=col, min_row=4, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(summ, min_col=1, min_row=5, max_row=last))
    ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False
    ch.x_axis.title.overlay = False; ch.y_axis.title.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False; ch.legend.position = "b"
    summ.add_chart(ch, f"A{last + 3}")

    _method_sheet(wb, len(allrows))
    for nm, data, cols in (("Step0_excluded", excl, ["Call", "Section", "Speaker", "Reason", "Text"]),
                           ("Ignored_courtesy", court, ["Call", "Section", "Speaker", "phrase", "words", "Sentence"])):
        ws = wb.create_sheet(nm); ws.append(cols)
        for r in data: ws.append([r[c] for c in cols])
        _font(ws, bold_rows=(1,)); ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(data) + 1}"
        for j, w in enumerate([9, 15, 30, 30, 40, 90][:len(cols)], 1): ws.column_dimensions[get_column_letter(j)].width = w
        for c in ws[1]: c.fill = HEAD
    pathlib.Path(out).parent.mkdir(exist_ok=True)
    wb.move_sheet("Method", offset=-len(calls))
    wb.save(out)
    pd.DataFrame(allrows).to_csv("output/rule_sentiment_rows.csv", index=False)
    return pd.DataFrame(allrows), calls


def _method_sheet(wb, nrows):
    L = lexicon(); cfg = yaml.safe_load(open(LEX_YAML))
    ws = wb.create_sheet("Method")
    lines = [
        ("PART A - rule-based, context-aware sentiment: how the numbers are made", True),
        ("Deterministic Python (earnings/rule_sentiment.py, lexicon/rules_lexicon.yaml); no AI model scores any word. "
         f"{nrows:,} scored words across all calls. Re-run: python -m earnings.rule_sentiment_xlsx", False),
        ("", False),
        ("Step 0 - Clean the text", True),
        ("Operator turns removed (procedural). Safe Harbor / forward-looking and non-IFRS disclaimer sentences of the IR host "
         "removed (listed in Step0_excluded). Prepared remarks and Q&A both kept; Section column records which.", False),
        ("Step 1-2 - Base score from the lexicon; unmatched words ignored", True),
        (f"Loughran-McDonald Master Dictionary positive ({len(L['pos'])}) and negative ({len(L['neg'])}) word lists "
         "(LM.csv as shipped with pysentiment2 0.1.1, incl. inflections; vendored in lexicon/LM.csv), plus the documented updates below. Neutral = "
         f"{len(L['neutral']) + len(L['phrase_re'])} business/finance terms with no polarity of their own (revenue, margin, guidance, ...). "
         "Stop words, names and filler words are ignored and never appear in the output.", False),
        ("Step 3 - Context rules (score the meaning, not the isolated word)", True),
        ("3a Negation scope: a negator (not, no, never, none, without, n't, no longer, lack of, ...) flips every scored word after it "
         "up to the end of its clause (clause ends at . ; : dashes, a contrast/subordinating word, 'and/so/or' + new subject, or a comma + "
         "new subject; list commas do not end it). Idioms ('no doubt', 'never been stronger', 'like no other') keep the positive and set "
         "the doubt word to 0 (Fixed expression).", False),
        ("3b Diminisher / Intensifier: a change word (reduce, lower, decline, eased, narrowed ... / higher, grew, increased ...) acting on "
         "a noun moves the polarity onto that noun: reduce a bad thing = +1, reduce a good thing = -1, increase keeps the noun's polarity. "
         "The change word itself is then set to 0 so the idea is counted once. Good-when-higher terms: revenue, margin, demand, growth, "
         "backlog ...; bad-when-higher: cost, expenses, tax rate, inflation ...", False),
        ("3c Comparison: 'better than feared', 'ahead of plan', 'exceeded guidance' = +1; 'below expectations', 'lower than anticipated' = -1.", False),
        ("3d Contrast / Concession: with but / however / despite / although / even though / while, the conceded clause is set to 0 "
         "(Concession) when it points the other way from the main clause; main-clause words keep their score (Contrast).", False),
        ("3e Reported view / Question / Hypothetical: someone else's view named by management ('some investors were concerned') = 0. "
         "Analyst questions keep their score and are marked Question (filter them out for management tone). If / unless / assuming "
         "sentences keep their score and are marked Hypothetical.", False),
        ("3f Fixed expressions and courtesy: courtesy phrases ('great question', 'good morning', 'thank you') are ignored (logged in "
         "Ignored_courtesy). Line items merely named ('restructuring charges', 'effective tax rate', 'profit and loss') = 0 unless the "
         "sentence says they rose or fell (then 3b).", False),
        ("3g Paragraph context: a problem framed as past and resolved ('it is behind us', 'has been resolved'), in the same or next "
         "sentence = 0.", False),
        ("3h Sentence consistency: column L gives the sentence's overall meaning (sign of its final scores). A word whose final score "
         "points against that meaning is flagged 'REVIEW (3h)'.", False),
        ("3i Second-pass audit: rows flagged REVIEW (3i-a) negator later in the clause, (3i-b) contrast word but the other clause has no "
         "scored word, (3i-c) change word next to a word that is not a listed target, (3i-d) a question asked by management. "
         "Flagged rows keep their score; a human should read them.", False),
        ("Summary per sheet", True),
        ("Counts after context (COUNTIF on Final group), total = SUM of final scores, net ratio = (Pos - Neg) / (Pos + Neg), "
         "classification Positive > 0.05 > Neutral > -0.05 > Negative. Summary sheet adds management-only, CEO, CFO and prepared vs Q&A "
         "net ratios with COUNTIFS on the Speaker and Section columns.", False),
        ("Known limits", True),
        ("Rules approximate grammar (no parser): long spoken sentences, sarcasm, and references across paragraphs can be scored wrongly - "
         "those cases are flagged REVIEW rather than guessed. The LM lists were built from 10-K filings; 'able', 'effective' and similar "
         "words count as positive by design of the dictionary. The lexicon needs ongoing updates - every update is listed below.", False),
        ("", False),
        ("Lexicon updates for earnings calls (removed from LM - word: reason)", True),
    ] + [(f"{w}: {r}", False) for w, r in cfg["lm_remove"].items()] + [
        ("Added positive: " + ", ".join(cfg["add_positive"]), False),
        ("Added negative: " + ", ".join(cfg["add_negative"]), False),
        ("Neutral, good when higher: " + ", ".join(cfg["neutral"]["up_good"]), False),
        ("Neutral, bad when higher: " + ", ".join(cfg["neutral"]["up_bad"]), False),
        ("Neutral, no direction: " + ", ".join(cfg["neutral"]["none"]), False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        c = ws.cell(i, 1, t); c.font = Font(name=F, size=11 if b else 10, bold=b)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 150


if __name__ == "__main__":
    d, calls = build(); print(len(d), "rows,", len(calls), "calls")
