"""Mirada outputs as files: one Excel workbook (formatted like the PART A workbook) and a zip of CSVs."""
from __future__ import annotations

import io
import zipfile

import pandas as pd
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from earnings.mirada.analyse import TOPIC_NAME, Result

HEAD = PatternFill("solid", fgColor="DDE6F0")
GREEN = PatternFill("solid", fgColor="E2F0D9")
RED = PatternFill("solid", fgColor="F8D7DA")

METHOD = [
    ("What", "Mirada style earnings-call analysis: deterministic, no AI model is called, so every number is reproducible."),
    ("Transcripts", "StockAnalysis.com (transcripts by Quartr). Latest investor calls; media/press versions skipped."),
    ("Speaker roles", "SAP: hand-checked roster (speakers.yaml). Other companies: rules on the speaker titles "
                      "(CEO / CFO / Investor Relations / other management of the company; everyone else = analyst)."),
    ("Tone", "PART A rules: Loughran-McDonald dictionary (+ documented updates in lexicon/rules_lexicon.yaml) with context "
             "rules 3a-3i (negation, change words, comparisons, concession, reported view/question, courtesy, ...). "
             "Net ratio = (Positive - Negative) / (Positive + Negative) over scored words. Positive if > 0.05."),
    ("Topics", "Each sentence goes to the topic in lexicon/mirada_topics.yaml with the most keyword matches "
               "(none = Other / procedural). Shares are word-weighted and sum to 100% per call and side."),
    ("Themes", "NMF on TF-IDF of management paragraphs (6 themes, fixed seed): company-specific themes the dictionary may miss."),
    ("Analyst phrases", "2-3 word phrases in analyst questions, ranked by the number of calls they appear in."),
    ("AI-style wording", "Excess-vocabulary method (Kobak et al. 2024; Liang et al. 2024): ~50 words LLMs over-use, per "
                         "1,000 management words; prepared remarks (scripted) vs Q&A answers (live control). Indicator, not proof."),
    ("Executive change", "A new CEO/CFO name between calls; before/after mean tone with a permutation test (4,000 draws)."),
    ("Market", "Abnormal call-day return = stock minus local index, close before the call to close after; 20-day drift after."),
    ("Limits", "Dictionary tone is not an analyst's judgement; topics are keyword-based; roles from titles can mislabel; "
               "StockAnalysis has no API and may block requests. Academic project, not investment advice."),
]


def _fmt(ws, df: pd.DataFrame, widths: dict | None = None):
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(1, j)
        c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True, vertical="top")
        q = df.iloc[:, j - 1].astype(str).str.len().quantile(0.9) if len(df) else 0
        w = (widths or {}).get(col) or min(60, max(10, len(str(col)) + 2, int(q + 2) if q == q else 10))
        ws.column_dimensions[get_column_letter(j)].width = w
        if pd.api.types.is_float_dtype(df.iloc[:, j - 1]):
            fmt = "0.0" if "share" in str(col) or "per_" in str(col) or col in ("excess_share",) else "0.000"
            for r in range(2, len(df) + 2):
                ws.cell(r, j).number_format = fmt
    ws.freeze_panes = "A2"
    if len(df):
        ws.auto_filter.ref = f"A1:{get_column_letter(len(df.columns))}{len(df) + 1}"


def to_excel(r: Result) -> bytes:
    buf = io.BytesIO()
    topics = r.topics.pivot_table(index=["side", "quarter"], columns="topic", values="share").reset_index()
    sheets = {
        "Calls & tone": r.calls,
        "Tone by speaker": r.speakers,
        "Topics": topics,
        "Themes": r.themes.pivot_table(index="quarter", columns="theme", values="share").fillna(0).reset_index() if len(r.themes) else r.themes,
        "Theme words": r.theme_words,
        "Analyst phrases": r.phrases,
        "AI-style wording": r.ai_wording,
        "AI marker words": r.ai_words,
        "Executive change": r.exec_changes,
        "Market reaction": r.market,
        "Example sentences": r.examples,
    }
    if r.rows is not None:
        cols = ["quarter", "Word", "Section", "Speaker", "Sentence", "Group", "Base score", "Context rule applied",
                "Final group", "Final score", "Comment / Review flag", "Sentence meaning (3h)"]
        sheets["Scored words"] = r.rows[cols]
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        info = pd.DataFrame([("Company", r.company), ("Ticker", r.ticker)] + [(k, str(v)) for k, v in r.meta.items()] +
                            [("", "")] + METHOD, columns=["Item", "Detail"])
        info.to_excel(xw, sheet_name="Read me", index=False)
        _fmt(xw.sheets["Read me"], info, {"Item": 22, "Detail": 120})
        for row in xw.sheets["Read me"].iter_rows(min_row=2):
            row[1].alignment = Alignment(wrap_text=True, vertical="top")
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
            _fmt(xw.sheets[name], df, {"Sentence": 70, "Comment / Review flag": 60, "url": 30, "top_words": 90, "phrase": 28})
        if "Scored words" in sheets:
            ws, n = xw.sheets["Scored words"], len(sheets["Scored words"]) + 1
            ws.conditional_formatting.add(f"A2:L{n}", FormulaRule(formula=['$I2="Positive"'], fill=GREEN))
            ws.conditional_formatting.add(f"A2:L{n}", FormulaRule(formula=['$I2="Negative"'], fill=RED))
    return buf.getvalue()


def to_csv_zip(r: Result) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k in Result.TABLES:
            z.writestr(f"{k}.csv", getattr(r, k).to_csv(index=False))
        if r.rows is not None:
            z.writestr("scored_words.csv", r.rows.to_csv(index=False))
    return buf.getvalue()
