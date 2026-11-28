# Prompt 03 — KPI extraction from prepared remarks (Version 1, not blind: numbers are needed)
Input JSONL: one line per call {call_key, text} with the CEO + CFO prepared remarks (call_key is an opaque id; ignore any outside knowledge).
For each call extract what management STATES in the text (null if not stated). Growth rates are year-on-year in %, prefer constant-currency (cc) figures; if only nominal is given, use it and set the matching `_basis` to "nominal".
Fields: call_key,
  ccb_growth (current cloud backlog growth, %), ccb_basis,
  cloud_revenue_growth (%), cloud_basis,
  cloud_erp_suite_growth (%, null before it was disclosed),
  total_revenue_growth (%), total_basis,
  op_profit_growth (non-IFRS operating profit / EBIT growth, %),
  fcf_eur_bn (free cash flow for the quarter or YTD as stated, EUR bn; add fcf_period: "Q" or "YTD" or "FY"),
  guidance_action: one of "raised", "reiterated", "lowered", "narrowed", "initiated" (new-year outlook in Q4 calls), "mixed", or null,
  evidence: object with a short (<=20 words) verbatim quote for each non-null numeric field.
Output one JSON line per call. Judge from the text only; do not script.
