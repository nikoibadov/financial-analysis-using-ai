# Gaps and data-quality log

Source: StockAnalysis.com transcript pages (transcripts provided by Quartr). One source throughout so speaker names/titles follow one convention.

Sample: 2021Q1 to 2026Q3 = 23 calls (continuous quarterly series).

## Handled gaps

- **Q4 2020 excluded**: the only Q4-2020 item on the source is SAP's *annual press conference* (journalist Q&A, no analyst Q&A). No investor call transcript exists on this source; the series therefore starts at Q1 2021. Raw page kept in data/raw/excluded/.
- **Q4 2021**: the source lists both a press conference (11712-q4-2021) and the investor call (13881-q4-2021-investor-call). The investor call is used.
- **2025Q1 merged turn**: Quartr attributes the CFO's prepared remarks to the CEO's turn (no speaker header). Split deterministically at the hand-off phrase 'over to you, Dominik' (flag `split_from_merged_ceo_turn` in corpus_turns.csv).
- **Speaker headers**: turns are read from the page structure (bold name, italic title, paragraphs). A line-based parser used until 26 Nov 2026 missed 9 headers (Scott Russell x7 in 2021Q3 - title over 140 characters; Charles Brennan in 2023Q2 - title ending in 'Inc.'; one operator interjection in 2024Q2) and credited their words to the previous speaker; fixed and re-scored (see METHOD.md section 1).
- **Title drift**: the source's role labels change after the fact (e.g. 'Former CFO' on 2021Q4 for Luka Mucic, 'SAP' vs 'SAP SE'). Roles are therefore assigned from executives.yaml (name + date) instead of the source label.
- **Section split**: Q&A begins at the operator announcement preceding the first analyst turn.
- **2023Q2** is short (~77% of the median word count); closing remarks present, 17 analyst questions, so treated as complete but flagged.
- **Prepared-remark counts** are shorter for the CFO than the CEO in most calls by design; Q&A turns from IR host/operator excluded from tone/topic scoring.

## Automatic flags per call

- 2021Q1 (2021-04-22): <Flags(allows_duplicate_labels=True)>
- 2021Q2 (2021-07-21): <Flags(allows_duplicate_labels=True)>
- 2021Q3 (2021-10-21): <Flags(allows_duplicate_labels=True)>
- 2021Q4 (2022-01-27): <Flags(allows_duplicate_labels=True)>
- 2022Q1 (2022-04-22): <Flags(allows_duplicate_labels=True)>
- 2022Q2 (2022-07-21): <Flags(allows_duplicate_labels=True)>
- 2022Q3 (2022-10-25): <Flags(allows_duplicate_labels=True)>
- 2022Q4 (2023-01-26): <Flags(allows_duplicate_labels=True)>
- 2023Q1 (2023-04-21): <Flags(allows_duplicate_labels=True)>
- 2023Q2 (2023-07-20): <Flags(allows_duplicate_labels=True)>
- 2023Q3 (2023-10-18): <Flags(allows_duplicate_labels=True)>
- 2023Q4 (2024-01-24): <Flags(allows_duplicate_labels=True)>
- 2024Q1 (2024-04-22): <Flags(allows_duplicate_labels=True)>
- 2024Q2 (2024-07-22): <Flags(allows_duplicate_labels=True)>
- 2024Q3 (2024-10-21): <Flags(allows_duplicate_labels=True)>
- 2024Q4 (2025-01-28): <Flags(allows_duplicate_labels=True)>
- 2025Q1 (2025-04-22): <Flags(allows_duplicate_labels=True)>
- 2025Q2 (2025-07-22): <Flags(allows_duplicate_labels=True)>
- 2025Q3 (2025-10-22): <Flags(allows_duplicate_labels=True)>
- 2025Q4 (2026-01-29): <Flags(allows_duplicate_labels=True)>
- 2026Q1 (2026-04-23): <Flags(allows_duplicate_labels=True)>
- 2026Q2 (2026-07-23): <Flags(allows_duplicate_labels=True)>
- 2026Q3 (2026-10-21): <Flags(allows_duplicate_labels=True)>
