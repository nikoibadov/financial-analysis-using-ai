# Financial Analysis using AI

AIFA Group 5 · Goethe University Frankfurt · academic project, not investment advice.
Three assignments, one Streamlit app: **https://financial-analysis-using-ai.streamlit.app**

| Mode in the app | Assignment | What it does | Project folder |
|---|---|---|---|
| **Equity Report** | 1 | Ticker in, LSEG-style 12-page PDF scorecard out (scores on an S&P 500 universe, every block cites its source) | [`projects/01_equity_report`](projects/01_equity_report) |
| **Company Valuation** | 2 | SAP segment model (FCFF DCF + comps + precedents, Web edition) and a generic DCF with a global peer universe for any ticker | [`projects/02_company_valuation`](projects/02_company_valuation) |
| **Earnings Calls** | 3 | What management talks about and how: tone (CEO/CFO, scripted vs live), topics, analyst questions, AI-style wording, executive changes, market reaction | [`projects/03_earnings_calls`](projects/03_earnings_calls) |

## Layout
```
app/                      Streamlit app: streamlit_app.py (mode switch) + views/ (one page per assignment)
common/fa_common/         shared code: paths, peer-similarity maths
common/data/              shared data (S&P 500 constituents)
projects/01_equity_report/      eqr/ package, scripts/, tests/, data/, output/
projects/02_company_valuation/  valuation/ package, run_valuation.py, tests/, data/, output/
projects/03_earnings_calls/     earnings/ package (incl. mirada/), lexicon/, prompts/, ai_io/, run_pipeline.py, tests/, output/
```
Each project has its own README, and its own method notes and AI usage log.

## Run it
```bash
python start.py                 # creates .venv, installs requirements and opens the app (macOS / Windows / Linux)
```
or by hand:
```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/streamlit run app/streamlit_app.py
.venv/bin/python -m pytest      # tests of all three projects
```
API keys (optional, see `.env.example`) go in `.env` locally or in the app's Secrets on Streamlit Cloud, never in git.

## AI and data
- AI was used to build and document the code and, in Assignment 3's original pipeline, to label passages in-session.
  Prompts and batch outputs are logged in each project's `AI_USAGE_LOG.md`.
- The website does not call an AI model by default:
  - The Earnings Calls page uses the deterministic **Mirada style** engine.
  - The equity report writes its highlights from a template unless `ANTHROPIC_API_KEY` is set.
- Not in this public repository:
  - licensed Capital IQ / Bloomberg inputs and the Data-edition outputs
  - raw earnings-call transcripts and full-text tables (Quartr content via StockAnalysis)
  - The app fetches transcripts live, or uses saved snapshots that hold only aggregates.
