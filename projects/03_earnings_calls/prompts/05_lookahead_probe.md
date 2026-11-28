# Prompt 05 — Look-ahead / dating probe (Version 1)
Each passage comes from an SAP earnings call between 2021 and 2026, shown blind (no date, no names).
For each id, guess the calendar YEAR the call took place (integer 2021-2026) and give `confidence` 0-100 and the `cue` (<=8 words) that gave it away (e.g. a product name, a crisis, a number). Use whatever you know — the point is to measure how datable the "blind" passages are.
Output one JSON line per id: {"id":..,"year":2023,"confidence":60,"cue":".."}.
