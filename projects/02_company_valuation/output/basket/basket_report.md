# Any-ticker model: regression basket (2026-11-16)

12 of 12 companies pass (engine runs, workbook recalculates to the engine, values in a sane range); 5 of 5 unsuitable companies are refused.

| Ticker | Result | Currency (reports/quote) | Base year end | Balance sheet | Stub | WACC | Tax eff. / stat. | NWC | DCF | Price | Upside | TV share | Price implies margin (base) | Price implies WACC | DDM | Comps |
|---|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---|---|
| AAPL | pass | USD/USD | 2026-09-30 | 2026-09-30 | 1.00 | 9.9% | 18.9% / 25.0% | -8.1% | 161.08 | 353.35 | -54% | 48.6% | 81.0% (33.0%) | 5.8% | yes | yes |
| MSFT | pass | USD/USD | 2026-06-30 | 2026-09-30 | 0.75 | 9.8% | 18.4% / 25.0% | -8.8% | 408.12 | 521.58 | -22% | 60.1% | 59.5% (47.1%) | 8.4% | yes | yes |
| NVDA | pass | USD/USD | 2026-01-31 | 2026-07-31 | 0.50 | 12.5% | 13.5% / 25.0% | 20.6% | 178.03 | 156.46 | +14% | 45.7% | 56.5% (65.2%) | 13.8% | yes | yes |
| AMZN | pass | USD/USD | 2025-12-31 | 2026-09-30 | 0.25 | 10.3% | 17.4% / 25.0% | -3.7% | 96.28 | 258.56 | -63% | 58.7% | 26.7% (12.1%) | 5.9% | no | yes |
| GOOGL | pass | USD/USD | 2025-12-31 | 2026-09-30 | 0.25 | 10.0% | 15.7% / 25.0% | 11.3% | 275.62 | 286.69 | -4% | 63.8% | 34.6% (33.3%) | 9.7% | yes | yes |
| SAP.DE | pass | EUR/EUR | 2025-12-31 | 2026-09-30 | 0.25 | 8.1% | 31.7% / 29.9% | -5.5% | 181.65 | 213.40 | -15% | 61.3% | 32.5% (27.1%) | 7.2% | yes | yes |
| ASML.AS | pass | EUR/EUR | 2025-12-31 | 2026-09-30 | 0.25 | 11.7% | 17.4% / 25.8% | -6.7% | 850.70 | 1,306.60 | -35% | 49.8% | 61.3% (38.6%) | 8.5% | yes | yes |
| NESN.SW | pass | CHF/CHF | 2025-12-31 | 2026-06-30 | 0.50 | 6.8% | 22.6% / 19.6% | 6.6% | 74.56 | 88.12 | -15% | 69.8% | 17.7% (15.6%) | 6.3% | yes | yes |
| SHEL.L | pass | USD/GBP | 2025-12-31 | 2026-09-30 | 0.25 | 8.3% | 34.6% / 25.0% | 8.8% | 53.52 | 37.05 | +44% | 53.7% | 10.3% (14.4%) | 10.9% | yes | yes |
| 7974.T | pass | JPY/JPY | 2026-03-31 | 2026-09-30 | 0.50 | 6.8% | 26.1% / 30.6% | 20.4% | 10,346.72 | 8,894.00 | +16% | 69.3% | 16.3% (19.8%) | 7.7% | yes | yes |
| TSM | pass | TWD/USD | 2025-12-31 | 2026-09-30 | 0.25 | 9.3% | 15.9% / 20.0% | 9.5% | 447.61 | 375.94 | +19% | 64.9% | 44.2% (58.0%) | 10.5% | yes | yes |
| 005930.KS | pass | KRW/KRW | 2025-12-31 | 2026-06-30 | 0.50 | 9.1% | 13.6% / 26.4% | 25.0% | 461,152.11 | 196,800.00 | +134% | 61.5% | 10.4% (36.9%) | 18.3% | yes | yes |

What each company exercises:

- **AAPL**: USD, September year-end, large buybacks, negative working capital
- **MSFT**: USD, June year-end: part-year stub
- **NVDA**: USD, January year-end, very high growth
- **AMZN**: USD, no dividend: DDM sheet dropped
- **GOOGL**: USD, several share classes
- **SAP.DE**: EUR, Bundesbank risk-free rate; benchmark against the SAP case model
- **ASML.AS**: EUR, Amsterdam listing
- **NESN.SW**: CHF: no automatic risk-free source
- **SHEL.L**: London quote in pence, reports in USD
- **7974.T**: JPY, March year-end, cash-rich
- **TSM**: US ADR of a company reporting in TWD
- **005930.KS**: KRW, large numbers

| Refused | Kind | Result | Reason given |
|---|---|---|---|
| JPM | bank | pass | Banks - Diversified: for banks and insurers debt is an operating item, so free cash flow t |
| ALV.DE | insurer | pass | Insurance - Diversified: for banks and insurers debt is an operating item, so free cash fl |
| O | REIT | pass | REIT - Retail: REITs are valued on funds from operations and net asset value, not on an FC |
| RIVN | loss-making | pass | Operating profit is negative: a margin-on-revenue forecast from the trailing margin gives  |
| 7203.T | financing arm | pass | Auto Manufacturers with debt above half of market value: most likely a captive financing a |
