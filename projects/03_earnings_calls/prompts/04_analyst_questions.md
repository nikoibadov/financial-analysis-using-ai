# Prompt 04 — Analyst question topics and scepticism (Version 1, blind)
Read `topic_taxonomy.yaml`. For each analyst question (JSONL: id, text):
- `topic`: best topic id T01..T14 (T00 only if purely procedural), `topic2`: optional second topic or null.
- `scepticism`: integer -2..+2. -2 = openly congratulatory/positive framing ("great quarter, congratulations, can you talk about the strength"), 0 = neutral information request, +2 = challenging/sceptical (pushes on a miss, doubts guidance, asks "why should we believe", points to deceleration or risk).
- `pressure_point`: <=8 words naming what the analyst is pressing on.
Text only, no outside knowledge. One JSON line per id: {"id":..,"topic":..,"topic2":..,"scepticism":..,"pressure_point":".."}. Judge each yourself.
