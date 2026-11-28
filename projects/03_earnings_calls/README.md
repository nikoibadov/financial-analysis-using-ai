# SAP earnings calls: topics and management tone (AIFA Assignment 3, Team 5)

Analysis package + glossary. Method and findings: `METHOD.md`. Gaps: `output/gaps_log.md`. AI usage and issues: `AI_USAGE_LOG.md`.

## Any-company engine (latest version, no AI tokens)
The newest version of the analysis is fully rule-based, so it runs for any listed company in seconds and costs nothing
per run. It is the **Earnings Calls** mode of the website (`app/views/earnings_calls.py`).

```bash
cd ../.. && PYTHONPATH=common:projects/03_earnings_calls .venv/bin/python -m earnings.engine SAP.DE --n 12   # or MSFT, ORCL, DSY.PA ...
```
- **Pulls** the latest *n* earnings calls (12 / 16 / 24) from StockAnalysis (Quartr transcripts): `earnings/engine/fetch.py`.
- **Tone:** PART A rule-based sentiment (rules 3a–3i) per CEO / CFO × prepared remarks / Q&A. For SAP it reproduces
  `output/rule_sentiment_summary.csv` exactly.
- **Topics:** keyword dictionary `lexicon/topics_any_company.yaml` (shares sum to 100%), for management and analysts, plus an
  attention gap. **Themes:** NMF on the company's own words. **Analyst phrases:** most-asked 2–3 word phrases.
- **Latest call** on one page (sentiment vs the company's own history, guidance, hedge words, Q&A quality, cautious quotes,
  key numbers): `earnings/engine/latest.py` + `dashboard.py`.
- **Executive changes** with before/after tests, **market reaction** vs the local index (yfinance).
- **Output:** `output/by_ticker/<TICKER>_earnings_calls.xlsx` + CSV zip; `--snapshot` saves `data/earnings_cache/<TICKER>_<n>.json`
  (aggregates only, no transcript text) for the website.

What the engine replaces from the original AI pipeline: AI tone rubric → PART A dictionary rules; AI topic classification
→ keyword dictionary + NMF themes; AI glossary curation → n-gram phrases; AI KPI extraction → dropped.

## Original pipeline (Assignment 3 submission)
Paths below are relative to this folder; the shared `.venv` lives in the repository root. Raw transcripts
(`data/raw/`, `transcripts/`) and full-text tables are kept out of the public repository.

```bash
(cd ../.. && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt)
../../.venv/bin/python run_pipeline.py --stage fetch      # download 23 transcripts (StockAnalysis/Quartr) -> data/raw/
../../.venv/bin/python run_pipeline.py --stage parse      # corpus, passages, inventory, gaps log, executives, events
../../.venv/bin/python run_pipeline.py --stage merge      # validate in-session AI labels, aggregate, tests, figures, glossary, workbook
../../.venv/bin/python run_pipeline.py --stage extend     # literature checks, KPIs, analyst questions, market data, figures 6-13
../../.venv/bin/python run_pipeline.py --stage validate   # after hand labels are filled: Cohen's kappa
../../.venv/bin/python -m pytest -q tests
```

The AI labelling (open coding, topic classification, tone scoring) was run in-session in Claude Code; its inputs/outputs are in `ai_io/` and prompts in `prompts/`. `merge` consumes `ai_io/batches/out_*.jsonl`.

| Deliverable | Files |
|---|---|
| Cleaned corpus + metadata | `output/corpus_turns.csv`, `corpus_passages.csv`, `call_inventory.csv`, `executives.csv`, `events.csv` |
| Topic definitions / method | `topic_taxonomy.yaml`, `tone_rubric.yaml`, `METHOD.md` |
| Topic shares and tone per call | `output/topic_shares_per_call.csv`, `tone_per_call.csv`, `passage_labels.csv` |
| Exec-change analysis | `output/exec_change_*.csv`, `role_topic_correlation.csv` |
| Glossary | `output/glossary.csv`, `glossary_term_freq.csv`, `glossary_rules.yaml` |
| Validation | `output/ai_self_consistency.csv` (done), `hand_label_template.xlsx` -> `validation_report.csv` (pending hand labels) |
| Figures (each traces to a CSV) | fig1 topic shares <- `topic_shares_per_call.csv`; fig2 tone <- `tone_per_call.csv`; fig3 exec change <- `exec_change_results.csv`; fig4 glossary <- `glossary_term_freq.csv`; fig5 storyline <- shares + tone + `events.csv` |
| Readable transcripts | `transcripts/html/` (raw pages) and `transcripts/txt/` (one file per call with speakers, roles, Q&A numbering and timestamps; `00_INDEX.txt` = who spoke when). Rebuild: `.venv/bin/python -m earnings.transcripts_txt` |
| Everything in one workbook | `output/SAP_EarningsCalls_Analysis.xlsx` |

## Extensions (stage `extend`, see METHOD.md section 9 and LITERATURE.md)
Loughran-McDonald baseline, LDA robustness, analyst-vs-management attention, question->answer alignment, tone surprise, market reactions (`data/market/`, Yahoo Finance) and a look-ahead dating probe. Extra AI inputs/outputs: `ai_io/kpi/`, `ai_io/analyst/`, `ai_io/leak/` with prompts 03-05.

| Figure | Built from |
|---|---|
| fig6 call monitor | `market_reactions.csv`, `call_panel.csv`, `topic_shares_per_call.csv`, `events.csv`, prices |
| fig7 topic heatmap | `topic_shares_per_call.csv` |
| fig8 talk vs ask | `attention_gap_overall.csv` |
| fig9 question-answer alignment | `question_to_answer_flow.csv` |
| fig10 tone vs market | `call_panel.csv`, `tone_vs_market.csv` |
| fig11 KPIs vs narrative | `call_panel.csv`, `topic_shares_per_call.csv` |
| fig12 robustness | `lm_vs_llm_call_role.csv`, `lookahead_probe.csv`, `lda_seed_sensitivity.csv` |
| fig13 CFO switch | `exec_change_results.csv` |

Interactive story: claude.ai artifact "SAP Call Signals" (datasets = `output/web/*.csv`, rebuilt by `earnings/web_export.py` in the extend stage; page = `output/web/index.html`). Insight deck: claude.ai artifact "SAP Earnings Calls: Insight Deck" (source in `deck_source/`).

## PART A - rule-based sentiment workbook
`python run_pipeline.py --stage rules` -> `output/SAP_RuleBased_Sentiment.xlsx` (one sheet per call + Summary). Method: METHOD.md, "PART A".
