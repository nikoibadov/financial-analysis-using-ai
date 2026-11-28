# SAP earnings calls: topics and tone (Assignment 3, Team 5): method and findings

Sample: 23 analyst earnings calls, Q1 2021 (22 Apr 2021) to Q3 2026 (21 Oct 2026), single source (StockAnalysis.com, transcripts by Quartr). 1,332 speaker turns, 872 management passages (<=250 words, 169k words).

## 1. Corpus and gaps (see `output/gaps_log.md`)
- Speaker turns tagged with speaker, role (CEO / CFO / other_mgmt / ir_host / analyst / operator), section (prepared remarks vs Q&A, Q&A starts at the operator hand-over before the first analyst) and call date. Roles come from `speakers.yaml` (name + date), not from the source's drifting labels.
- Q4 2020 excluded (only the annual press conference exists on the source); Q4 2021 uses the investor-call page; Q1 2025 merged CFO remarks were split deterministically; 2023Q2 is short (77% of median) but complete.
- Speaker turns are read from the page structure (one block per turn with name, title and paragraphs). An earlier line-based parser missed 9 headers (Scott Russell's 7 answers in 2021Q3 because his title was over 140 characters, Charles Brennan's 2023Q2 question because his title ended in "Inc.", one operator interjection in 2024Q2), so their words were credited to the previous speaker (mostly Klein and Mucic). Fixed on 26 Nov 2026: 10 affected passages were retired and 10 clean ones scored with the same frozen prompt (`ai_io/batches/in_11`/`out_11`), plus Brennan's question (`ai_io/analyst/in_2`); all other labels carried over by exact text match (`scripts/fix_merged_turns_2026_11_26.py`).

## 2. Topics (frozen once; `topic_taxonomy.yaml`)
1. LLM open coding on a time-stratified sample (7 passages per call, 161 total, three annotator agents by period) gave 356 distinct free-text codes (`ai_io/open_coding/`).
2. Codes were consolidated into **14 substantive topics + 1 procedural bucket**. Why 14: fewer than ~10 merged distinct value drivers (AI vs data platform vs migration vs margins); more than ~15 produced sub-2% topics and fuzzy borders. Every topic averages >=2.2% of words per call and reaches >=2% in at least 9 of 23 calls (smallest: M&A T10, legacy revenue T13); AI (T03) and Business Data Cloud (T04) are emergent topics, absent early and large late.
3. Every management passage was then classified (primary topic, optional second topic at 30% weight). Shares per call = word-weighted over substantive topics, sum to 100% (`output/topic_shares_per_call.csv`).

## 3. Tone (rubric frozen before scoring; `tone_rubric.yaml`)
Four dimensions on an integer scale -2..+2 (reported as score/2 in [-1,1]) with anchor examples: Sentiment, Confidence/certainty, Forward-looking orientation, Defensiveness/evasiveness (Q&A answers only, higher = more evasive; the analyst question is shown). The annotator is told to score text only, never to use outside knowledge, and sees anonymised, shuffled passages (no date, no speaker name). Aggregation to call x role x section is a word-weighted mean.

## 4. Validation
- **Interim (done):** 80 of 952 items were scored twice by different annotator agents under new ids (`output/ai_self_consistency.csv`): topic agreement 82% (kappa 0.80); quadratic-weighted kappa 0.87 sentiment, 0.83 confidence, 0.87 forward-looking, 0.79 defensiveness.
- **Human vs AI (pending):** `output/hand_label_template.xlsx` has 40 stratified passages (10 each CEO/CFO x prepared/Q&A), AI scores hidden (key in `ai_io/validation_key.csv`). Fill it in, save as `output/hand_label_filled.xlsx`, run `python run_pipeline.py --stage validate` -> `output/validation_report.csv` (Cohen's kappa, weighted kappa, Spearman). Until then there is no human-AI agreement number and the interim figure above is only an AI-vs-AI reliability check.

## 5. Glossary (`output/glossary.csv`, `glossary_term_freq.csv`, `glossary_rules.yaml`)
Analyst-question view: deterministic n-gram candidates over 221 analyst questions (26k words) -> AI curation of 35 terms that help anticipate questions -> regex normalisation rules (acronyms and variants folded, e.g. CCB = current cloud backlog) -> mentions per 1,000 analyst words per call and share of questions containing the term, with a rising / stable / fading flag.

## 6. Findings (single run, in-sample; descriptive, not causal)
- **Topic shift:** S/4HANA/RISE migration fell from 19% of words (2021-22) to 4% (2025-26) and Business Network/LoB from 8% to <1%; Business AI/Joule rose from ~0% to 22%, Business Data Cloud/BTP 2.5% -> 7.7%, restructuring 2% -> 5%. Cloud backlog/revenue stayed ~16% throughout. Macro/geopolitics spikes in 2022Q1-Q2 (Russia/Ukraine) and 2025Q1 (tariffs).
- **Tone, CEO:** persistently positive in prepared remarks (about +0.8 sentiment), lower in Q&A (about +0.5); no break at the CFO change in sentiment or confidence. CEO prepared remarks become more forward-looking from 2023 (-0.24 -> +0.08).
- **Tone, CFO:** Q&A sentiment (-0.19) and confidence (-0.23) fall after Mucic -> Asam (permutation p<0.01), and Q&A answers become less direct (evasiveness +0.20, permutation p 0.03; before the speaker fix +0.17, p 0.06). The drop appears at the first post-switch calls and does not decay. Differences-in-differences vs the CEO are 0.15-0.29 in absolute size across dimensions.
- **Person vs company:** for CFO Q&A sentiment and confidence the person explains ~41-44% of variance (eta^2) with small within-person spread (sd ~0.10-0.12), so tone behaves like a person property there; for prepared remarks and forward-looking orientation it does not (eta^2 8-15% / 0.5%). The CEO's forward-looking shift shows company-level change independent of the CFO.
- **Topic mix at the switch:** JS distance between pre- and post-switch CFO topic mix is 0.20, rank 6 of 15 possible cut dates (placebo median 0.19): no evidence of a topic break specific to the CFO change; the CEO's mix shifted more (0.41, rank 3 of 15), i.e. strategy (AI) drives topics, not the CFO.
- **Interaction:** CEO and CFO topic shares co-move strongly (corr 0.55-0.68 on macro, M&A, AI, restructuring, cash) so topics are set at company level by what is on the agenda; the CEO does not visibly adjust tone after the CFO change.

## 7. Limits (what the evidence does not support)
- **One executive change** (CFO, Mar 2023) in 23 calls: pre n=8, post n=15; any "person effect" is confounded with the Jan-2024 restructuring, the AI strategy pivot, the SBC reporting change (Dec 2023), tariff/macro shocks and the Qualtrics exit. Not causal.
- **AI annotator:** one model family scored everything in-session; scores are relative, not calibrated to a human standard; human validation is still open. Different annotator agents handled different batches (random assignment mitigates time confounds; the repeat check shows high but not perfect consistency).
- **Transcript quality:** third-party transcripts; speaker misattribution (Q1 2025, and 9 missed headers found on 26 Nov 2026) was repaired; titles drift; Q2 2023 is shorter.
- **Small samples:** 8-45 passages per role-section-call cell; call-level tone is noisy. Glossary counts per call are small integers.
- Saueressig's departure announcement (17 Nov 2026) falls after the last call and is not analysed.

## 8. What is AI and what is deterministic
AI (in-session Claude Code subagents, see `AI_USAGE_LOG.md`): open coding, topic classification, tone scoring, glossary curation. Deterministic: fetching, parsing, role/section tagging, chunking, completeness checks, validation of AI outputs, aggregation, statistics, figures, workbook, tests.

## 9. Extensions from the literature (stage `extend`)
| Check | Literature | Result | File |
|---|---|---|---|
| Dictionary tone baseline | Loughran & McDonald (2011); Price et al. (2012) | Call x role: LLM sentiment vs LM net tone Spearman 0.70; LLM confidence vs LM uncertainty -0.71 (passage level 0.38 / -0.15) | `lm_vs_llm_validity.csv` |
| Topic-model robustness | Huang, Lehavy, Zang & Zheng (2018) | LDA k=14 vs LLM taxonomy, 10 random seeds (`lda_seed_sensitivity.csv`): median NMI 0.28; matched topics' time series correlate (median) 0.69 AI, 0.67 migration, 0.67 cash, 0.40 margins, 0.34 backlog, 0.27 macro. Single runs vary a lot (AI from -0.07 to 0.85), so one seed proves little; an earlier single-seed figure of 0.83 for AI was a favourable draw | `lda_*.csv` |
| Analyst vs management attention | Huang et al. (2018) | Analysts over-weight macro (+4.0 pp), backlog (+4.0), legacy revenue (+3.7), guidance (+3.1); management over-weights migration, go-to-market, AI, margins. Lead-lag correlations are negative (mean reversion of shocks), not evidence that analysts set the agenda | `attention_*.csv` |
| Question -> answer alignment | Evasion literature (Larcker & Zakolyukina 2012; EvasionBench 2026) | 75% of CEO/CFO answer words stay on the question topic (57% main topic only); backlog questions lowest (61%). CFO on-topic 68% (Mucic) -> 82% (Asam) while scored less direct. Question scepticism does not predict evasiveness (rho 0.01) | `question_*.csv` |
| Tone surprise | Residual/abnormal tone idea (tone net of fundamentals) | Sentiment on CCB growth, cloud growth, op-profit growth, guidance action (all stated in the calls, AI-extracted): R2 0.33; residual = tone surprise | `call_panel.csv`, `kpi_from_calls.csv` |
| Market reaction | Price et al. (2012); Lopez-Lira & Tang (2023) | [-1,+1] window vs DAX and ADR vs IGV. No measure is a reliable predictor: CFO sentiment rho -0.44 (p 0.04, wrong sign), guidance score -0.50 (call day) but +0.50 (20-day drift); 30 tests on 23 calls | `market_reactions.csv`, `tone_vs_market.csv` |
| Look-ahead bias | Glasserman & Lin (2023); anonymisation-cost papers (2025) | The scoring model dates "blind" passages: exact year 62% (chance 17%), within one year 92%; cues are product names (RISE, Joule, Reltio) and events. Look-ahead bias cannot be excluded; stronger anonymisation would also remove signal | `lookahead_probe*.csv` |
| Human kappa by difficulty | EvasionBench; LLM-annotation studies | Still open (hand labels deferred) | `hand_label_template.xlsx` |

Figures 6-13 (`earnings/figures2.py`) use the validated reference palette (dataviz skill): 7 topic families instead of 14 colours, no dual axes (price is indexed; different units get separate panels).

## PART A - Rule-based, context-aware sentiment (added 27 Nov 2026)
A separate, fully deterministic tone measure built from a fresh brief (no AI labels are used).
- **Code / lexicon:** `earnings/rule_sentiment.py`, `lexicon/rules_lexicon.yaml`; workbook builder `earnings/rule_sentiment_xlsx.py`
  (`python run_pipeline.py --stage rules`). Tests: `tests/test_rule_sentiment.py` reproduces every anchor example of the brief.
- **Step 0:** operator turns and the IR host's Safe Harbor / non-IFRS disclaimer sentences removed (listed in sheet `Step0_excluded`).
- **Base score:** Loughran-McDonald positive/negative lists (pysentiment2 0.1.1 copy) = +1 / -1; ~150 business terms = 0 (neutral);
  everything else ignored. Earnings-call updates are explicit in the YAML (e.g. *question*, *critical*, *against*, *recall* removed;
  *headwind*, *record*, *momentum* added).
- **Context rules 3a-3i:** negation scope to clause end, idioms, change words (Diminisher / Intensifier) that move polarity onto the noun,
  comparisons with expectations, contrast/concession, reported views, analyst questions and hypotheticals marked, courtesy phrases ignored,
  named line items = 0, problems framed as resolved = 0, sentence-consistency and second-pass audit flags (`REVIEW` in the comment column).
- **Output:** `output/SAP_RuleBased_Sentiment.xlsx` - one sheet per call (word rows, COUNTIF/SUM summary block, green/red rows, frozen
  header, filters), a Summary sheet (counts, total, net ratio, classification, plus management-only / CEO / CFO / prepared / Q&A net
  ratios and a chart), Method, Step0_excluded, Ignored_courtesy. Flat copies: `output/rule_sentiment_rows.csv`, `output/rule_sentiment_summary.csv`.
- **Limits:** clause detection is rule-based (no parser), so long spoken sentences can be mis-scoped; such rows are flagged REVIEW, not guessed.

## Any-company engine (deterministic version for any company)
Built after the submission so the analysis can run on the website for any ticker without AI calls (cost and
reproducibility). Code: `earnings/engine/`; tests: `tests/test_engine.py`.

- **Sample:** the latest *n* investor calls listed on StockAnalysis ("Earnings Call: Qn YYYY"). Media/press versions
  of a quarter are dropped by slug, and a call with no sell-side analyst questions is treated as a press conference
  and skipped (e.g. SAP Q4 2020). Quarters are as labelled by the company (fiscal for Microsoft, Oracle, Workday).
- **Roles:** SAP keeps the hand-checked roster (`speakers.yaml`). Others are tagged from speaker titles: the company's
  own name is read from its CEO/CFO titles; CEO/CFO/IR by title; everyone else is an analyst (one company CFO per call, see below). On three SAP calls these
  rules give the same roles as the roster (test).
- **Tone:** identical to PART A (same lexicon and rules 3a–3i; LM list vendored in `lexicon/LM.csv`).
- **Topics:** 13 company-agnostic topics in `lexicon/topics_any_company.yaml`, generalised from the frozen SAP taxonomy and
  glossary. A sentence goes to the topic with the most keyword matches (ties: listed order); none → Other / procedural.
  Word-weighted shares per call and side sum to 100%. This is cruder than the AI classification: about a quarter
  to a third of management words land in Other.
- **Themes:** NMF (6 components, fixed seed) on TF-IDF of CEO/CFO/management paragraphs ≥ 25 words, with disclaimers,
  speaker names and filler words removed; each paragraph is assigned to its strongest theme.
- **Analyst phrases:** 2–3 word n-grams from analyst questions in at least two calls, ranked by the number of calls.
- **Executive change:** first, one company CEO/CFO per call: when several speakers carry a CFO title (a divisional
  CFO next to the group CFO) the one who speaks most is the CFO, the others count as management (CEOs are not merged: co-CEOs are common).
  Name variants are folded (Steve/Steven Day). A change is reported only when the new person takes over, stays for at
  least two calls (or to the end of the sample) and the previous one does not return, so a one-call stand-in is not a
  change. Mean tone before vs after for both executives (the other one is the control), permutation test, 4,000 draws.
- **Market:** close on the trading day before the call to the day after, minus the local index (DAX for .DE,
  S&P 500 for US listings, ...), plus 20-day drift; Spearman correlation with management tone.

- **Latest-call page** (`earnings/engine/latest.py`, `dashboard.py`; first section of the Earnings Calls page and of the
  skill's output): the newest call against the one before, every field a fixed rule. Sentiment 0–10 = 5 + 2 × the
  z-score of management's net ratio against the company's earlier calls in the sample (5 = a usual call, so the
  boilerplate optimism every call shares is not rewarded). Tone split = words in management sentences whose rule
  score is positive / zero / negative. Hedge words = whole-word counts of 10 terms, safe-harbor sentences excluded.
  Guidance and capex = phrase rules on management sentences (questions and hypotheticals ignored; "upper end of the
  range" = reaffirmed with a steer). Q&A rating per question: non-answer < 25 words, deflected = refusal phrase,
  partial = short or < 20% overlap with the question's content words, else direct; score = 10 × weighted share.
  Cautious quotes = management sentences with hedge words first, then the most negative rule score (questions
  excluded). Key numbers are pattern-extracted from reported (not forward-looking) sentences and must be checked.
