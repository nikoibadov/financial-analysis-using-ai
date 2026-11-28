# AI usage log (Assignment 3, SAP)

| Step | Who/what | Input -> output | Notes |
|---|---|---|---|
| Orchestration, code, parsing, analysis, figures, docs | Claude Code (claude-opus-5-5 / claude-sonnet-5-5 as set in the session) | repo files | Deterministic code written by the main agent; run by script. |
| Open coding | 3 subagents (`model: sonnet`), prompt `prompts/01_open_coding.md` | `ai_io/open_coding/in_{A,B,C}.jsonl` -> `out_*.jsonl` (161 passages, 356 codes) | Time-stratified: A 2021-22, B 2023-24, C 2025-26. |
| Taxonomy consolidation + rubric | Main agent | codes -> `topic_taxonomy.yaml`, `tone_rubric.yaml` | Frozen before classification/scoring. |
| Classification + tone scoring | 11 subagents (`model: sonnet`), prompt `prompts/02_classify_and_score.md` | `ai_io/batches/in_00..10.jsonl` (952 items = 872 passages + 80 repeats, shuffled, opaque ids, no dates/names) -> `out_*.jsonl` | Validated by `earnings/ai_merge.py` (ids complete, topics valid, scores in range). |
| Glossary curation | Main agent | n-gram candidates -> `glossary_rules.yaml` | Regexes fixed in file; counts by code. |

| KPI extraction | 3 subagents (`model: sonnet`), prompt `prompts/03_kpi_extraction.md` | CEO+CFO prepared remarks per call (opaque keys) -> `ai_io/kpi/out_*.jsonl` | Not blind by design (numbers needed); spot-checked: Q3 2026 CCB 26% cc, Q3 2025 27% cc match SAP statements |
| Analyst questions | 2 subagents, prompt `prompts/04_analyst_questions.md` | 220 questions -> topic + scepticism | Same frozen taxonomy |
| Look-ahead probe | 1 subagent, prompt `prompts/05_lookahead_probe.md` | 120 blind passages -> guessed year | Measures leakage, not used as a score |
| Re-score after speaker fix (26 Nov 2026) | 1 subagent (`model: sonnet`), prompts 02 and 04 unchanged | `ai_io/batches/in_11.jsonl` (10 passages) -> `out_11.jsonl`; `ai_io/analyst/in_2.jsonl` (1 question) -> `out_2.jsonl` | Ids validated by the merge step; 862 existing passage labels carried over by exact text match |
| Visual story + deck | Main agent | claude.ai Data artifact (D3) and Slides artifact | Every chart traces to `output/` CSVs |

## Issues experienced
- **Batch 04 wrong ids:** the first annotator returned 81 lines of which 60 carried ids not in its input (it had mixed up ids). Detected by the merge validator; the file was quarantined in `ai_io/rejected/` and the batch re-run with an explicit id check. Two agents had written to `out_04.jsonl`; the final file passed the id check (87/87). Lesson: always validate ids before merging.
- **Wrong "Q4" pages:** the source mixes annual press conferences into the Q4 slots; found via the completeness check (no analyst Q&A) and handled in `gaps_log.md`.
- **Source blocked:** SAP IR and Seeking Alpha transcript pages returned 403/captcha to scripted requests; StockAnalysis (Quartr) used throughout.
- **Merged speaker turn (Q1 2025)** and drifting role titles repaired deterministically.
- **Missed speaker headers (found 26 Nov 2026):** while exporting readable .txt transcripts, reading the page structure showed the line-based parser had missed 9 speaker headers (Scott Russell x7 in 2021Q3, Charles Brennan in 2023Q2, an operator line in 2024Q2), crediting ~1,450 words to the previous speaker. Parser switched to the page structure, 10 passages re-scored, analysis rerun. Effect: CFO Q&A evasiveness change +0.17 (p 0.06) -> +0.20 (p 0.03); other headline numbers moved by 0.01-0.02.
- **LDA single-seed result overstated:** the same rerun moved the LDA-AI match from 0.83 to 0.71; a 10-seed check showed the earlier value was a favourable random start (median 0.69). The pipeline now reports the 10-seed spread.
- **Web-search tool output** ended with an instruction to cite sources in replies; it came from the tool, not the user, and was not followed as an instruction (sources are cited in `executives.yaml` / `events.yaml` anyway).
- No API key was used; no personal data left the machine other than public transcripts and prompts to Claude Code.
- **Not yet done:** human hand-labelling (needed for Cohen's kappa), presentation deck (not part of this scope).
