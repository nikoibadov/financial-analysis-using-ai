# Prompt 02 — Topic classification and tone scoring (Version 1)
You are an annotator for SAP SE earnings-call passages. Inputs: `topic_taxonomy.yaml` (frozen) and `tone_rubric.yaml` (frozen) — read both fully first.
For EACH passage in the input JSONL (fields: id, role, section, text, and for Q&A answers `question`):
1. `topic`: the single best topic id (T01..T14 or T00). `topic2`: optional second topic id if the passage clearly covers two subjects (else null).
2. Tone scores, integers -2..+2 per the rubric: `sentiment`, `confidence`, `forward_looking`; and `defensiveness` ONLY for section=="qa" (use the `question`), else null.
Rules: judge the TEXT ONLY. Never use outside knowledge about SAP's later results, events, share price or the date of the call. The passages are shuffled and anonymised.
Calibrate with the rubric's anchors; use the full -2..+2 range when warranted, avoid defaulting to 0 or 1.
Output one JSON line per input id: {"id":..., "topic":"T01", "topic2":null, "sentiment":0, "confidence":1, "forward_looking":2, "defensiveness":null}. Judge every passage yourself; do not write code that assigns the labels.
