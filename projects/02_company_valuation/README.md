# SAP SE company valuation (AIFA WiSe 26/27, Assignment 2, Team 5)

The valuation date is **13 Nov 2026**. The package combines an FCFF DCF, trading comparables and precedent transactions (weighted 50 / 25 / 25 on the football field), and adds sensitivities, scenarios, a dividend discount model, a Monte Carlo simulation and an intangibles analysis.

It comes in two editions:

| Edition | Data | Output |
|---|---|---|
| **Data** | S&P Capital IQ and Bloomberg exports in `../Data Assigment 2/`, plus SAP IR statements for the gaps | `output/SAP_Valuation_data.xlsx` |
| **Web** | Public sources only: SAP IR / SEC 6-K, SEC XBRL, yfinance, Bundesbank, Damodaran | `output/SAP_Valuation_web.xlsx` |

## Run

Pick another valuation date with `--date YYYY-MM-DD` (30 Sep 2026 to today). It sets the price, Bund yield, beta window, roll-forward and which precedent deals count.


```bash
(cd ../.. && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt)   # shared environment in the repo root
../../.venv/bin/python run_valuation.py --edition both
../../.venv/bin/python -m pytest -q tests
```

The licensed Capital IQ / Bloomberg inputs (`valuation/loaders/bloomberg.yaml`, `../Data Assigment 2/`) and the Data-edition
outputs are not in the public repository, so the Data edition only runs on a machine that has them. The Web edition
runs anywhere. In the website this project is the **Company Valuation** mode (`app/views/company_valuation.py`); any
ticker other than SAP gets the generic DCF (`valuation/generic.py`) with peers from `data/global_universe.parquet`
(rebuild: `scripts/build_global_universe.py`, add `--resume` after rate limits).

## Layout

- `valuation/loaders/`: data loaders and the transcribed inputs (`bloomberg.yaml`, `sap_ir.yaml`)
- `valuation/assumptions.py`: every input, with its source and rationale
- `valuation/model.py`: WACC, revenue build, FCFF, DCF, scenarios, sensitivities
- `valuation/comps.py`: trading comparables
- `valuation/precedents.py`: precedent transactions and the 50 / 25 / 25 weighting (deals in `valuation/loaders/precedents.yaml`)
- `valuation/extensions.py`: lecture cross-checks, dividend discount model, Monte Carlo
- `valuation/intangibles.py`: R&D capitalisation, market vs book
- `valuation/excel_writer.py`: formula-driven workbook
- `valuation/verify.py`: recalculates the workbook and checks it matches Python
- `.claude/skills/company-valuation/`: reproducible skill (`SKILL.md`, `workflow.yaml`)
- `AI_USAGE_LOG.md`: how AI was used, and the issues met

## Workbook sheets

Cover, Summary (football field), Assumptions (with the Bear / Base / Bull selector), WACC, Forecast, DCF, DDM, Checks, Scenarios,
Sensitivity, Monte Carlo, Comps, Precedents, Business model, Intangibles, Historicals, FCFF bridge, Lecture extensions, Sources & notes.
