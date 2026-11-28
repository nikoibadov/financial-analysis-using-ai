# Prompt 01 — Open coding (topic discovery)
Version 1. Run once on a time-stratified sample; output feeds the frozen taxonomy.

You are coding passages from SAP SE earnings-call transcripts (CEO, CFO and other management speaking to analysts).
For EACH passage in the input JSONL, assign 1-2 short free-text **codes** naming what the passage is about
(2-6 words, specific to SAP's business: e.g. "current cloud backlog growth", "S/4HANA migration RISE", "AI Joule monetization",
"restructuring cost", "FX headwind on cloud revenue"). Do NOT use a pre-existing list. Prefer concrete business subjects over generic ones
("financial performance"). Also give one `subject_phrase` (<=12 words) summarising what management says.
Rules: use only the passage text; no outside knowledge of SAP's later results; passages are shuffled and anonymised.
Output: one JSON object per line: {"id": ..., "codes": ["...", "..."], "subject_phrase": "..."} written to the output path given.
