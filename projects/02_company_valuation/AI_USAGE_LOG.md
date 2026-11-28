# AI usage log: SAP valuation (AIFA Assignment 2, Team 5)

**Tool:** Claude Code (Claude Opus 5.5) in the Claude desktop app.
**Session:** 9 Nov 2026. The human set the scope (two editions, no deck, Streamlit integration) and supplied the CIQ and Bloomberg exports.

## What the AI did

| Step | AI role | Deterministic? | Notes |
|---|---|---|---|
| Read assignment PDF | Read and summarise | – | Valuation date 13 Nov 2026; deliverables: model + skill + log |
| Inventory of `Data Assigment 2/` | Read 47 files (xlsx, PNG screenshots, PDFs) | – | Flagged unit mismatches and conflicts (see below) |
| Bloomberg screenshots → `bloomberg.yaml` | Visual transcription | **No: AI judgment** | Human spot-check required. Key screens re-read: WACC, Bund curve |
| SAP Q3-26 / Q4-25 statements → `sap_ir.yaml` | Web retrieval + transcription | **No** | Cross-checked against CIQ and SEC XBRL |
| Loaders, engine, Excel writer, charts, tests | Code generation | Yes, once written | `run_valuation.py` reproduces every number |
| Assumptions (growth, margins, WACC inputs, peers) | Proposal with rationale | **No: judgment** | Each input carries a source and a rationale in the workbook |
| Streamlit "Company Valuation" mode | Code generation | Yes | Same engine, vendored into `equity_report/src/eqr/valuation/` |

## Issues experienced and how they were handled

1. **Fetching SAP's investor-relations PDF failed.** sap.com returned 403 Forbidden to the automated fetch. Workaround: the same statement was retrieved from SEC EDGAR, where SAP files it as Form 6-K Exhibit 99.1.
2. **A web page summary gave a wrong figure.** The summary model returned FY2025 IFRS operating profit as €9,830m. SEC XBRL (`ProfitLossFromOperatingActivities`) and Capital IQ both show **€9,617m**.
   - The difference to non-IFRS €10,419m is 802 = acquisition-related 411 + Teradata/legal 387 + restructuring 3, which confirms 9,617.
   - Lesson: AI-summarised web pages must be reconciled against a primary or second source. The skill now requires this.
3. **The Bloomberg WACC is not usable (12.6%).** It is built on a 10.32% "country premium", which is Bloomberg's expected market return of 13.59% minus Rf. The AI rejected it and documented why. The Capital IQ template WACC of 7.49% uses ERP 4.23%. The base ERP of 5.0% is a judgment call (lower end of the IDW/FAUB range) and is shown with sensitivities.
4. **The peer file mixes units.** Market cap and TEV are in €m, while revenue, EBITDA and EBIT are in €000. The AI normalised everything to €m in the loader.
5. **Label-matching bugs while parsing CIQ.**
   - The row label "Cloud" first matched "Cloud Subscriptions and Support" (an empty line).
   - "R&D Exp." is written "R & D Exp." in the file.
   - Both were found by printing the loaded values and checking them against the statements, then fixed with exact matching.
6. **Inconsistent treatment of share-based compensation (important for the valuation).**
   - SAP's non-IFRS operating profit has included SBC since 2025.
   - CIQ's forward EBIT for US peers is street (non-GAAP) EBIT, which excludes SBC. For Salesforce, the implied NTM margin is ~34% against a GAAP margin of 21%.
   - The AI added a like-for-like EV/EBIT ex-SBC variant to the Data edition.
   - In the Web edition, peer EBIT is built from GAAP margins, so no adjustment is needed. The two editions' EV/EBIT results (€187 vs €243 median) show how large the effect is.
7. **The valuation date is in the future.** The session ran on 9 Nov 2026 and the valuation date is 13 Nov 2026. The value is anchored on the 30 Sep 2026 balance sheet and rolled forward 44 days at the cost of equity. The reference price can be overridden with `--price` once the 13 Nov close is known.
8. **Excel recalculation could not be done in Excel.** No Excel or LibreOffice was available on the machine. Instead, the Python `formulas` engine recalculates the workbook.
   - The check was proven to be live, not reading cached values: setting the ERP to 6% in the xlsx moved the price to €222.00, the same as Python.
9. **CIQ consensus beyond FY2028 rests on only 1-3 analysts.** It is used only as a cross-check; the model's own revenue build stays within ±1% of consensus for 2026-2030.
10. **Data conflicts noted but immaterial for the value.**
    - Average buyback price: Bloomberg €212.43 vs SAP statement €164.79.
    - 52-week high: CIQ €229.95 vs yfinance €220.40.

## What remains a human responsibility (see also item 18)
- Signing off the judgment inputs:
  - ERP 5.0%
  - terminal margin 35%
  - g 2.75%
  - cloud growth path
  - peer screen
- Spot-checking the Bloomberg transcription against the screenshots.
- Updating the 13 Nov 2026 closing price before submission (`run_valuation.py --price …`).

## Streamlit integration (equity_report, branch `feature/company-valuation`)
11. **Yahoo rate limits during the global-universe build.** Eight parallel workers triggered HTTP 429 after ~750 of 1,240 tickers, which also broke live app requests.
    - The builder now backs off for 30 seconds or more on rate-limit errors and has a `--resume` mode.
    - The second pass completed the universe: **1,234 companies from 30 countries**.
    - The app degrades gracefully: peer suggestions are optional and fail softly.
12. **Wrong multiples for ADRs and cross-listings.** Yahoo's `enterpriseToRevenue` mixes the quote currency (USD) with the reporting currency (e.g. INR). For Infosys this gave EV/Sales of 0.05x. EV is now rebuilt in the reporting currency.
13. **Duplicate listings in peer suggestions** (e.g. INFY / INFY.NS) are collapsed to one company.
14. **Streamlit kept the old view module in memory** after edits. The app now reloads `valuation_view` when the file changes, mirroring the existing `eqr` hot-reload.

## Lecture-aligned extensions and application deck (10 Nov 2026)
15. **Cross-checks from the MEAC lecture were added** (`valuation/extensions.py`, workbook sheet "Lecture extensions", app tab "Cross-checks"): sum of the parts, bottom-up beta, three terminal-value methods, WACC-weight iteration, P/E without levered peers, multiples pros and cons.
    - Base-case changes: WACC tax shield at the 30% German marginal rate (was 29%); cheap-debt benefit (€268m) and tax loss carryforwards (€276m) added to the equity bridge. Base value moved from €261.87 to €262.42 (Data edition).
16. **The sum of the parts did not support the expected story.** The expectation was that peers' blended multiples undervalue SAP. At peer medians the parts are worth €166 a share, below the price: cloud peers trade at 4.5x sales, about the same as mature software. The result is reported as found; the reading is that the market pays for SAP's faster cloud growth (22% vs 14%), which the DCF captures.
17. **Bottom-up beta is higher than the regression beta** (1.10 vs 0.98, value €237). SAP's beta against the STOXX Europe 600 equals its DAX beta, so the index-weight circularity is not distorting the base case. The base keeps 0.98; the bottom-up value is shown as the cautious case. Human sign-off needed on this choice.
18. **Inputs that are AI estimates and need a human check:** bond maturity days (month and year known, day set to mid-month); market yield used for bonds under five years (long-bond yield minus 0.46pp); tax losses valued at 30% without discounting; peer betas from Yahoo Finance for both editions (the Capital IQ peer export has none).
19. **Deck for the application part** (`AIFA_Group5_Assignment 2_App.pptx`) was built on the group template with python-pptx; app screenshots were taken from the local app with a headless browser; slides were rendered through PowerPoint and checked visually.

## Code review and new data sources (10 Nov 2026)
20. **Bug found in review: market caps of dual-class companies were understated in the Web edition.** Yahoo's `sharesOutstanding` counts only the listed share class; for Workday the market cap came out at €33bn instead of about €41bn, which wrongly showed it as indebted. Market cap now comes from Yahoo's `marketCap` field (Web edition and generic model). The DCF is not affected; peer leverage flags and size filters are.
21. **Downloads now fall back to the last good copy.** If a source is down or rate-limited, the most recent earlier download is used and marked as such; a peer download where more than a quarter of the names failed is no longer saved as today's data.
22. **New free data sources, used as cross-checks in both editions** (`valuation/loaders/public_refs.py`, sheet "Lecture extensions" section 8, app tab "Cross-checks"):
    - ECB euro-area AAA yield curve, 10y: 3.29%, the same as the Bund yield used.
    - ECB Survey of Professional Forecasters, long-term: inflation 2.0% + real growth 1.3% = 3.3% nominal, above our terminal growth of 2.75%.
    - Damodaran industry averages for US software (309 firms): unlevered beta 1.25 (re-levered 1.29) and EV/EBITDA 18.0x.
    - ECB foreign-exchange reference rates, used before Yahoo Finance for currency conversion.
23. **The industry beta is far above the base beta** (1.29 vs 0.98; it would give a clearly lower value). It is an average over many small, volatile US firms and is shown for transparency, not used. This adds to item 17: the beta choice needs human sign-off.
24. Smaller clean-ups: unused code removed, bond-pricing helper simplified and covered by a test (0.375% 2029 bond priced at about 92% of face value), 11 engine tests in total.
25. **The live app showed an error on the new Cross-checks tab (`KeyError: 'ext'`) that the first check missed.** After the first push the AI confirmed only that the tab label appeared and did not open it. Streamlit had kept a valuation result cached from before the update, without the new fields. Fix: cached results are cleared whenever the engine code or the date changes, and long-running servers move to the current date for downloads. Lesson: after a deployment, open the changed screen on the live site, not just the page.

## Excel modelling features inspired by Oria's skill list (10-11 Nov 2026)
26. **Scope decision.** The user asked to "implement the skills" from a third-party page listing 25 Excel-model skills. Their instructions are only in a downloadable zip, which the AI did not download. With the user's agreement, the AI built the parts that fit the SAP assignment itself: dividend discount model, Monte Carlo, a live scenario selector, a Cover sheet and a Checks sheet. The other 20 (LBO, accretion/dilution, PE waterfall and so on) do not apply to a single-company valuation and were left out.
27. **What was added to the workbook** (now 18 sheets): live Bear/Base/Bull selector on the Assumptions sheet that drives Forecast, WACC and DCF; DDM sheet with live formulas; Monte Carlo sheet (3,000 runs, fixed seed, live percentile formulas); Checks sheet with 14 integrity tests; Cover sheet with usage notes, colour legend and a list of which sheets are live and which hold engine values.
28. **Verified in three ways.** The `formulas` library recalculates the workbook and compares it with Python (base, bear and bull); real Microsoft Excel opened the file and gave base €262.42, bear €185.57, bull €327.21, all checks TRUE; and the new sections were opened in the running app.
29. **Mistake caught only by opening the app.** A new app section reused a variable name and overwrote the terminal-value data, so the Cross-checks tab raised `KeyError: 'zero'`. Unit tests did not cover the page. Fixed by renaming the variable; the app is now also tested headlessly in both SAP editions.
30. **Findings.** Dividends alone value SAP at about €170 because SAP pays out about 40% of profit and returns the rest through buybacks; if all free cash flow is paid out the value is about €252. Monte Carlo median €263, 5th–95th percentile €213–€333, with 94–96% of runs above the share price; the independence of shocks makes the range somewhat too narrow.

## Update to the valuation date (14 Nov 2026)
31. **The 13 Nov close was available, but an earlier "fix" would have used the wrong price.** Yahoo's daily history listed 13 Nov without a close even though the market had closed (quote €213.45 at 17:30). The rule added on 9 Nov ("use the last valid close") silently returned the 12 Nov close of €212.55. New rule (`common.latest_close`): if the market is closed and the quote is newer than the last valid close, the quote is that day's closing price; closes after the valuation date are ignored, so a later re-run still prices SAP on 13 Nov. Lesson: a defensive fallback needs its own test against real data.
32. **Both editions now use the 13 Nov close (€213.45).** The Data edition used to show the Capital IQ price of 4 Nov (€214.30); it now takes the 13 Nov close from Yahoo and keeps the Capital IQ price as a reference. Its other inputs (Bund 3.29%, Bloomberg beta, targets, peer multiples) stay at the 5 Nov data cut because the licensed exports were not refreshed.
33. **Result of the update.** Data edition €262.47 (was €262.42). Web edition €257.77 (was €262.31): the 10-year Bund yield rose from 3.30% to 3.41% and the cost of debt from 4.00% to 4.11%, so its WACC is 8.06% instead of 7.97%. The editions therefore differ by €4.69 (1.8%), mostly because their market dates differ, not because of the data source. Earlier statements that public data "reproduces the DCF almost exactly" held only while both used the same date.
34. **Human checks before submission.** Confirm the Data edition may keep 5 Nov rates alongside a 13 Nov price (or refresh the Bloomberg screens), and that the peer multiples of the Web edition (fetched 14 Nov, last close 13 Nov) are acceptable as of the valuation date.

## Review of the team's Google Drive folder (14 Nov 2026)
35. **Correction to item 2.** The AI called the 9,830 figure for FY2025 IFRS operating profit a web-summary error and replaced it with 9,617. The SEC copy of SAP's own Q4-2025 statement (29 Jan 2026) prints 9,830 (reconciliation: 9,830 + 589 = 10,419 non-IFRS), and the team's Draft DCF and comparables workbook use it. The 9,617 comes from the SEC XBRL tag and Capital IQ, probably the audited annual figure. Both are official; which one is final should be checked in the FY2025 Integrated Report. The valuation does not use the figure (only the FY2025 FCFF reconciliation and ROIC), so no value changed.
36. **What the AI could not read:** four macro-enabled workbooks (Capital IQ DCF, football field and two WACC analyses, .xlsm), PDFs, screenshots and lecture files in the Drive. The review covers the other files only.
37. **Value impact of the team's WACC on our engine (test run, not a recommendation):** at the team's final WACC of 7.23% our DCF gives €306 per share; with the 13 Nov Bund yield (about 7.36%) €297; at the Capital IQ template WACC of 7.49% €289; at our 7.97% €262. The WACC choice is the largest open decision.

## Precedent transactions (14 Nov 2026)
38. **Why this method was added.** The 5 Nov team meeting made precedent transactions a required third method (DCF 50%, comparable companies 25%, precedent transactions 25%). The AI had earlier advised only explaining the method. After reading the team's Drive, the method was built.
39. **The Capital IQ transaction export could not be used.** The screen (Application Software, Jan 2022 to 5 Nov 2026) returns 177 rows, mostly SPAC shells; the implied EV/revenue, EV/EBITDA and EV/EBIT columns are blank for every row and revenue exists for 3 rows. The AI therefore collected deals from public sources by web search (11 deals, USD 8bn to 69bn, each with source links in `precedents.yaml`).
40. **Judgment calls that need a human check.**
    - Which deals count and which are excluded (Smartsheet: sources conflict; Wiz and CyberArk: hyper-growth security).
    - The core-set rule: target revenue growth known and at most 20%. It puts 7 of 11 deals in the core set and moves the median from 8.6x to 7.0x.
    - Value basis: for Splunk, Qualtrics and Anaplan only the headline deal value was available, not enterprise value, so their multiples may be slightly high.
    - Coupa's revenue base differs by source (9.8x vs about 10.2x); one source was chosen and the other noted.
    - Growth and premium figures come from the same sources; Qualtrics and Coupa have no growth figure and stay out of the core set.
41. **Results.** Core-set median 7.0x EV/LTM revenue (SAP trades at 6.1x) gives €244 per share (25th to 75th percentile €185 to €324); all 11 deals give €298. Weighted 50/25/25: €240 (Data edition) and €237 (Web edition). The weights are inputs in the workbook and sliders in the app. Excel, Python and real Microsoft Excel agree.
42. **Limits stated in the model.** Precedent multiples include a control premium (the three deals with a quoted premium paid 30 to 42%), and no buyer exists for a company of SAP's size, so the value is a cross-check on the cost of control, not a price. The comparable-company value in the weighting is the average of the three median-implied values (EV/NTM sales, EV/NTM EBIT, P/E), the same definition the team used in its own comps workbook.
43. **Selectable valuation date.** The date is now an input (`--date`, `common.set_valuation_date`, a sidebar date picker in the app, a question in the skill). It drives the closing price, the 10-year Bund yield, the beta window, the roll-forward days from the 30 Sep 2026 balance sheet, the precedent deals (only those announced by the date) and every date label in the workbook, charts and summaries. Peer multiples, consensus and analyst targets are the latest available, so an earlier date flags them as containing later information. SAP dates run from 30 Sep 2026 to today; other tickers from five years back to today. Default (13 Nov 2026) reproduces the earlier numbers exactly (Data €262.47, Web €257.77). Checked: Excel recalculation passes for 13 Nov and 20 Oct; app and CLI agree (20 Oct Web €250.71).
44. **Any-ticker model on the SAP template (16 Nov 2026).** The generic workbook (5 value-only sheets) was replaced by `generic_book.py`, which writes the SAP layout for any listed company: Assumptions with sources and a live Bear/Base/Bull selector, WACC, Forecast, DCF, DDM, Checks, Scenarios, Sensitivity, Monte Carlo, Comps, Historicals, FCFF bridge, Sources & notes. The engine (`generic.py`) now follows the SAP conventions: last fiscal year as base, latest quarterly balance sheet as anchor with a stub year and roll-forward at Ke, effective tax fading to the statutory rate (also used for the tax shield), working capital from trade working capital, a fuller bridge (long-term investments, preferred stock, pension and other inputs), DDM, Monte Carlo and tornado. Sheets without data are dropped; segment build and precedents are SAP only. Checked: Excel recalculation equals the engine for WACC, EV, equity, DCF, DDM, comps and weighted value, and the selector reproduces Bear and Bull (AAPL and a synthetic test). AI judgment to check: the statutory-rate table, the trade-working-capital proxy (the cash-flow line was distorted by Apple's EU tax payment) and the default scenario shifts. The app's peers table now shows the local ticker and exchange next to the Yahoo symbol.
45. **SAP marginal tax rate 29.93%.** On the team's instruction the German statutory rate is now 29.93% (15% corporate tax + 5.5% solidarity surcharge = 15.825%, plus 14.105% trade tax) instead of the rounded 30%, for the WACC tax shield, the terminal year and the tax-loss asset. Data edition €262.47 -> €262.66, Web edition €257.77 -> €257.96; both workbooks verify.

46. **Reverse DCF, sector guard and regression basket for the any-ticker model (16 Nov 2026).** After a critical review, three additions. (a) `generic.reverse_dcf` solves for the target margin, growth, WACC or terminal growth at which the DCF equals the share price (one at a time), shown against the company's history in a new workbook sheet, the app and the skill summary; the workbook check types the implied margin into the Assumptions sheet and confirms the DCF then equals the price. (b) `generic.applicability` refuses banks, insurers, REITs, loss-makers, captive-finance companies and forecasts with negative long-run free cash flow, with the reason. (c) `tests/basket.py` runs 12 companies across currencies and fiscal calendars plus 5 that must be refused; all pass. The basket exposed four defects in the AI-written defaults, now fixed: Yahoo's operating margin is the latest quarter (now the last four quarters, normalised only at a cyclical extreme); terminal capex extrapolated today's build-out (now D&A + g x net PP&E / revenue); working capital ignored deferred revenue; consensus growth above 25% was extrapolated. Known and stated: the 5.0% house ERP on a US risk-free rate above 5% values most large US names below the market, and the generic model values SAP at €182 against €258 in the case model (flat IFRS margin, no segment build). The trade-tax source note now reads "403% average municipal multiplier" (the earlier "Walldorf multiplier" was an unverified AI wording). Human check needed: the 5-point margin band, the 25%/15% growth caps and the captive-finance rule are judgment calls.
47. **Equity risk premium by market (16 Nov 2026).** The any-ticker model no longer applies the 5.0% German house view to every company. US-dollar companies default to Damodaran's implied US premium (4.41% on 1 Nov 2026, fetched live); euro companies and SAP keep 5.0%; other currencies keep 5.0% with a note to edit. Effect: Apple $149 -> $161, Microsoft $373 -> $408, Alphabet $252 -> $276; the basket still passes. The SAP case model is unchanged (5.0%, tax 29.93%). The app's SAP text now prints the tax shield rate with two decimals (29.93%, it showed a rounded 30%). Judgment call to sign off: which premium belongs to which market.
