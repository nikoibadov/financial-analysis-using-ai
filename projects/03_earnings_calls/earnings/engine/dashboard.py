"""One-page 'latest call signals' dashboard (self-contained HTML) from Result.latest (see latest.py).

Layout: header + two-sentence summary · six-card score strip · narrative shift with previous-vs-this call ·
tone bar · key numbers · three cautious quotes · hedge-word table and Q&A scorecard · method note.
Light and dark mode, cards stack on a phone, semantic colours only (green good, amber caution, red bad).
"""
from __future__ import annotations

import html
import re

CSS = """
:root{--bg:#f6f7f9;--surface:#fff;--fg:#17202b;--muted:#5b6676;--line:#dde2e9;--accent:#0b5cad;--accent-soft:#e3eefa;
--pos:#1f7a4d;--pos-soft:#e2f2e9;--neu:#8a94a3;--neu-soft:#eceff3;--warn:#a8620a;--warn-soft:#fbefdc;--bad:#b3322b;--bad-soft:#f9e3e1;
--f-display:"Space Grotesk","Helvetica Neue",Arial,sans-serif;--f-body:"IBM Plex Sans","Helvetica Neue",Arial,sans-serif;
--f-mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f141a;--surface:#161d26;--fg:#e6ebf1;--muted:#9aa6b5;
--line:#2a3542;--accent:#6aa9ec;--accent-soft:#1b2c40;--pos:#5cc28d;--pos-soft:#16302a;--neu:#7d8796;--neu-soft:#232c37;
--warn:#e6a649;--warn-soft:#342816;--bad:#ec7a72;--bad-soft:#3a1f1e;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0f141a;--surface:#161d26;--fg:#e6ebf1;--muted:#9aa6b5;--line:#2a3542;--accent:#6aa9ec;
--accent-soft:#1b2c40;--pos:#5cc28d;--pos-soft:#16302a;--neu:#7d8796;--neu-soft:#232c37;--warn:#e6a649;--warn-soft:#342816;
--bad:#ec7a72;--bad-soft:#3a1f1e;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--f-body);font-size:15px;line-height:1.55}
.wrap{max-width:980px;margin:0 auto;padding:32px 16px 56px;display:grid;gap:36px}
h1,h2{font-family:var(--f-display);margin:0;text-wrap:balance}h1{font-size:clamp(26px,5vw,38px);line-height:1.1}h2{font-size:19px}
.eyebrow{font-family:var(--f-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.lede{color:var(--muted);max-width:68ch;margin:10px 0 0}.num{font-variant-numeric:tabular-nums}
section{display:grid;gap:14px}.sec-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.sec-head p{margin:0;color:var(--muted);font-size:13px}
.strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.sig{background:var(--surface);padding:18px;display:grid;gap:8px;align-content:start;min-width:0}
.sig .k{font-family:var(--f-mono);font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.sig .v{font-family:var(--f-display);font-size:30px;font-weight:600;line-height:1}.sig .v small{font-size:15px;color:var(--muted);font-weight:500}
.sig .note{font-size:13px;color:var(--muted)}
.meter{height:8px;background:var(--neu-soft);border-radius:4px;position:relative;overflow:hidden}.meter i{position:absolute;inset:0 auto 0 0;border-radius:4px}
.pill{display:inline-flex;align-items:center;gap:6px;font-family:var(--f-display);font-size:18px;font-weight:600;padding:6px 12px;border-radius:999px;width:fit-content}
.pill::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor}
.p-pos{background:var(--pos-soft);color:var(--pos)}.p-neu{background:var(--neu-soft);color:var(--fg)}.p-warn{background:var(--warn-soft);color:var(--warn)}.p-bad{background:var(--bad-soft);color:var(--bad)}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:20px}
.tone{display:flex;height:34px;border-radius:6px;overflow:hidden}.tone span{display:flex;align-items:center;justify-content:center;font-family:var(--f-mono);font-size:13px;font-weight:500;color:var(--surface)}
.legend{display:flex;flex-wrap:wrap;gap:18px;margin-top:12px;font-size:13px;color:var(--muted)}.legend b{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px;align-items:start}.two section{align-content:start}.tbl-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-family:var(--f-mono);font-weight:500;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
td.r,th.r{text-align:right}tr.zero td{color:var(--muted)}tr.total td{font-weight:600;border-bottom:none}
.d-bad{color:var(--bad);font-family:var(--f-mono);font-size:13px}.d-pos{color:var(--pos);font-family:var(--f-mono);font-size:13px}.d-eq{color:var(--muted);font-family:var(--f-mono);font-size:13px}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:12px 14px;display:grid;gap:2px;min-width:0}
.kpi .l{font-size:12.5px;color:var(--muted)}.kpi .n{font-family:var(--f-display);font-size:20px;font-weight:600}.kpi .g{font-family:var(--f-mono);font-size:12.5px;color:var(--muted)}
.g.up{color:var(--pos)}.g.down{color:var(--bad)}
.shift{background:var(--accent-soft);border-radius:10px;padding:20px 22px;display:grid;gap:14px}.shift p{margin:0;font-size:16.5px;max-width:72ch}
.compare{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}.compare div{background:var(--surface);border-radius:8px;padding:12px 14px;font-size:14px;min-width:0}
.compare .eyebrow{display:block;margin-bottom:4px}.compare ul{margin:4px 0 0;padding-left:18px}
.quotes{display:grid;gap:14px}.quote{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px 20px;display:grid;gap:10px}
.quote blockquote{margin:0;font-size:17px;line-height:1.45;font-weight:500}.quote mark{background:var(--warn-soft);color:inherit;padding:0 2px;border-radius:3px}
.quote .ctx{margin:0;font-size:14px;color:var(--muted);max-width:75ch}.meta{display:flex;flex-wrap:wrap;gap:8px 16px;font-family:var(--f-mono);font-size:12.5px;color:var(--muted)}
.rank{font-family:var(--f-mono);font-size:12px;color:var(--warn)}
.qa-summary{display:flex;flex-wrap:wrap;gap:8px}.chip{font-family:var(--f-mono);font-size:12px;padding:3px 9px;border-radius:999px;white-space:nowrap}
.c-direct{background:var(--pos-soft);color:var(--pos)}.c-partial{background:var(--warn-soft);color:var(--warn)}.c-deflected,.c-non-answer{background:var(--bad-soft);color:var(--bad)}
.method{font-size:13.5px;color:var(--muted);display:grid;gap:6px}.method p{margin:0;max-width:82ch}
@media (max-width:760px){.strip{grid-template-columns:repeat(2,minmax(0,1fr))}.two,.compare{grid-template-columns:minmax(0,1fr)}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:420px){.strip{grid-template-columns:minmax(0,1fr)}}
@page{size:A4;margin:12mm 11mm 14mm;@bottom-right{content:counter(page) " / " counter(pages);font:9px "IBM Plex Mono",monospace;color:#5b6676}}
@media print{body{background:#fff;font-size:10.5px}.wrap{max-width:none;padding:0;gap:16px}h1{font-size:24px}h2{font-size:14px}
.lede{font-size:11px}.sig{padding:10px}.sig .v{font-size:20px}.sig .note,.legend,.quote .ctx,.method{font-size:9.5px}
.pill{font-size:12px;padding:3px 9px}.panel{padding:12px}.tone{height:22px}.kpi .n{font-size:14px}.quote{padding:10px 12px}
.quote blockquote{font-size:11.5px}.shift{padding:12px 14px}.shift p{font-size:11.5px}table{font-size:9.5px}th,td{padding:4px 6px}
.sig,.kpi,.quote,.panel,.shift,section{break-inside:avoid}.two{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.strip{grid-template-columns:repeat(3,minmax(0,1fr))}.kpis{grid-template-columns:repeat(4,minmax(0,1fr))}
.eyebrow,.sig .k,th,.meta,.rank,.chip,.kpi .g,.kpi .l,.sec-head p{font-size:8.5px}.compare div,.compare li{font-size:10px}
.legend{gap:4px 14px}.legend span{display:inline-block}}
"""

E = html.escape
GUIDE_PILL = {"raised": "p-pos", "reaffirmed": "p-neu", "lowered": "p-bad", "withdrawn": "p-bad", "not provided": "p-neu"}
CAPEX_PILL = {"accelerating": "p-neu", "maintained": "p-neu", "decelerating": "p-warn", "paused": "p-warn", "not discussed": "p-neu"}
SPEC_PILL = {"quantitative": "p-pos", "qualitative only": "p-warn", "refused to guide": "p-bad", "none": "p-neu"}


def _q(label: str) -> str:
    m = re.match(r"(\d{4})Q(\d)", label or "")
    return f"Q{m.group(2)} {m.group(1)}" if m else (label or "")


def _meter(v, color):
    return f'<div class="meter" aria-hidden="true"><i style="width:{max(0, min(100, v * 10)):.0f}%;background:var({color})"></i></div>'


def _mark(text, words):
    out = E(text)
    for w in sorted(set(words), key=len, reverse=True):
        out = re.sub(rf"(?<![\w>])({re.escape(E(w))})(?![\w<])", r"<mark>\1</mark>", out, flags=re.I)
    return out


def render(L: dict, ticker: str = "", theme: str | None = None) -> str:
    s, t, h, g, qa = L["sentiment"], L["tone"], L["hedges"], L["guidance"], L["qa"]
    q, pq = _q(L["quarter"]), _q(L.get("prev_quarter"))
    sent_col = "--pos" if s["score"] >= 6 else "--warn" if s["score"] < 4 else "--accent"
    base = (f"vs its average of {s['history_mean']:.2f} over the previous {s['history_calls']} calls"
            if s.get("history_calls", 0) >= 3 else "anchored at a typical call (0.62); fewer than 3 earlier calls")
    hc, hp = h["cur"], h.get("prev")
    qa_col = "--pos" if (qa["score"] or 0) < 3 else "--warn" if (qa["score"] or 0) < 6 else "--bad"
    gc = g["cur"]
    parts = []
    parts.append(f"""<header><div class="eyebrow">{E(L['company'])}{' · ' + E(ticker) if ticker else ''} · {E(q)} earnings call · {E(L['date'])} · call signals</div>
<h1 style="margin-top:10px">{E(L['company'])} {E(q)} call signals</h1><p class="lede">{E(L['summary'])}</p></header>""")
    # score strip
    cards = [
        f"""<div class="sig"><span class="k">Overall sentiment</span><span class="v num">{s['score']:.1f} <small>/ 10</small></span>{_meter(s['score'], sent_col)}
<span class="note">Management net ratio {s['net']:.2f} {E(base)}. 5 = a usual call for this company.</span></div>""",
        f"""<div class="sig"><span class="k">Guidance direction</span><span class="pill {GUIDE_PILL.get(gc['direction'], 'p-neu')}">{E(gc['direction'].capitalize())}</span>
<span class="note">{E(('Steer: ' + gc['steer'] + '. ') if gc.get('steer') else '')}{E(('Prior call: ' + g['prev']['direction'] + '.') if g.get('prev') else '')}</span></div>""",
        f"""<div class="sig"><span class="k">Q&amp;A defensiveness</span><span class="v num">{qa['score'] if qa['score'] is not None else '–'} <small>/ 10</small></span>{_meter(qa['score'] or 0, qa_col)}
<span class="note">{qa['counts'].get('direct', 0)} of {sum(qa['counts'].values())} answers direct, {qa['counts'].get('deflected', 0) + qa['counts'].get('non-answer', 0)} deflected or no answer.</span></div>""",
        f"""<div class="sig"><span class="k">Hedge word count</span><span class="v num">{hc['total']} <small>{('vs ' + str(hp['total']) + ' in ' + E(pq)) if hp else ''}</small></span>
<span class="note">Exact matches across the 10 tracked terms; {hc['management']} from management.</span></div>""",
        f"""<div class="sig"><span class="k">Capex / investment tone</span><span class="pill {CAPEX_PILL.get(L['capex']['direction'], 'p-neu')}">{E(L['capex']['direction'].capitalize())}</span>
<span class="note">{'Inferred from investment commentary (capex not named). ' if L['capex']['inferred'] and L['capex']['direction'] != 'not discussed' else ''}{L['capex']['sentences']} investment sentences.</span></div>""",
        f"""<div class="sig"><span class="k">Forward-looking specificity</span><span class="pill {SPEC_PILL.get(L['specificity']['label'], 'p-neu')}">{E(L['specificity']['label'].capitalize())}</span>
<span class="note">{L['specificity']['with_numbers']} of {L['specificity']['forward']} forward-looking sentences carry a number{', ' + str(L['specificity']['refusals']) + ' refusals' if L['specificity']['refusals'] else ''}.</span></div>""",
    ]
    parts.append('<section aria-label="Signal summary"><div class="strip">' + "".join(cards) + "</div></section>")
    # narrative shift
    if L.get("shift"):
        c = L["compare"]
        def side(x):
            return (f'<div><span class="eyebrow">{E(_q(x["quarter"]))} · {E(x["date"])}</span>Tone {x["net"]:.2f} · guidance {E(x["guidance"])} · '
                    f'{x["hedges"]} hedge words<ul>' + "".join(f"<li>{E(tp)}</li>" for tp in x["topics"]) + "</ul></div>")
        parts.append(f"""<section aria-labelledby="shift-h"><div class="sec-head"><h2 id="shift-h">Biggest narrative shift vs {E(pq)}</h2><p>Top topics by share of management words</p></div>
<div class="shift"><p>{E(L['shift'])}</p><div class="compare">{side(c['prev'])}{side(c['cur'])}</div></div></section>""")
    # tone bar
    p = t["pct"]
    dr = t["drivers"]

    def seg(k, col):          # no label on a sliver too thin to hold it; no element at all for 0%
        return (f'<span class="num" style="width:{p[k]}%;background:var({col})">{str(p[k]) + "%" if p[k] >= 6 else ""}</span>'
                if p[k] > 0 else "")
    parts.append(f"""<section aria-labelledby="tone-h"><div class="sec-head"><h2 id="tone-h">Tone breakdown</h2><p>Share of management words, by the sentence's rule score</p></div>
<div class="panel"><div class="tone" role="img" aria-label="Positive {p['positive']} percent, neutral {p['neutral']} percent, cautious {p['cautious']} percent">
{seg('positive', '--pos')}{seg('neutral', '--neu')}{seg('cautious', '--warn')}</div>
<div class="legend"><span><b style="background:var(--pos)"></b>Positive: {E(', '.join(dr.get('positive', [])) or '–')}</span>
<span><b style="background:var(--neu)"></b>Neutral: sentences with no scored word (readouts, product walkthroughs)</span>
<span><b style="background:var(--warn)"></b>Cautious: {E(', '.join(dr.get('cautious', [])) or '–')}</span></div></div></section>""")
    # numbers
    if L.get("numbers"):
        k = "".join(
            f'<div class="kpi" title="{E(n["source"])}"><span class="l">{E(n["metric"])}</span><span class="n num">{E(n["value"] or "–")}</span>'
            f'<span class="g {"up" if n["direction"] == "up" else "down" if n["direction"] == "down" else ""} num">{E(n["change"] or "level only")}</span></div>'
            for n in L["numbers"])
        parts.append(f"""<section aria-labelledby="kpi-h"><div class="sec-head"><h2 id="kpi-h">Numbers reported on the call</h2><p>Extracted by pattern from management's sentences; check against the release</p></div><div class="kpis">{k}</div></section>""")
    # quotes
    if L.get("quotes"):
        qs = "".join(
            f"""<article class="quote"><span class="rank">{i + 1}{' · Most cautious' if i == 0 else ''}</span><blockquote>"{_mark(x['quote'], x['marks'])}"</blockquote>
{('<p class="ctx">Before it: "' + E(x['context']) + '"</p>') if x.get('context') else ''}<div class="meta"><span>{E(x['speaker'])}</span><span>{E(x['when'])}</span><span>rule score {x['score']}</span></div></article>"""
            for i, x in enumerate(L["quotes"]))
        parts.append(f"""<section aria-labelledby="quotes-h"><div class="sec-head"><h2 id="quotes-h">Top three cautious phrases</h2><p>Verbatim; sentences with hedge words first, then the most negative rule score</p></div><div class="quotes">{qs}</div></section>""")
    # hedge table + Q&A scorecard
    rows, zero = [], []
    for w, v in sorted(hc["terms"].items(), key=lambda kv: -kv[1]):
        pv = hp["terms"][w] if hp else None
        if not v and not pv:
            zero.append(w)
            continue
        d = v - (pv or 0)
        cls = "d-bad" if d > 0 else "d-pos" if d < 0 else "d-eq"
        rows.append(f'<tr><td>{E(w)}</td><td class="r">{pv if pv is not None else "–"}</td><td class="r">{v}</td><td class="r"><span class="{cls}">{d:+d}</span></td></tr>')
    if zero:
        rows.append(f'<tr class="zero"><td>{E(", ".join(zero))}</td><td class="r">0</td><td class="r">0</td><td class="r">–</td></tr>')
    dt = hc["total"] - (hp["total"] if hp else 0)
    rows.append(f'<tr class="total"><td>Total</td><td class="r">{hp["total"] if hp else "–"}</td><td class="r">{hc["total"]}</td>'
                f'<td class="r"><span class="{"d-bad" if dt > 0 else "d-pos" if dt < 0 else "d-eq"}">{dt:+d}</span></td></tr>')
    chips = "".join(f'<span class="chip c-{k}">{v} {k}</span>' for k, v in qa["counts"].items() if v)
    qrows = "".join(f'<tr><td>{E(r["analyst"].split()[-1])}, {E(r["firm"])}</td><td>{E(r["topic"])}</td><td><span class="chip c-{r["rating"]}">{E(r["rating"])}</span></td></tr>'
                    for r in qa["rows"])
    parts.append(f"""<div class="two"><section aria-labelledby="hedge-h"><div class="sec-head"><h2 id="hedge-h">Hedge words</h2><p>Exact whole-word match</p></div>
<div class="panel tbl-wrap"><table><thead><tr><th>Term</th><th class="r">{E(pq) or 'Prior'}</th><th class="r">{E(q)}</th><th class="r">Δ</th></tr></thead><tbody class="num">{''.join(rows)}</tbody></table></div></section>
<section aria-labelledby="qa-h"><div class="sec-head"><h2 id="qa-h">Q&amp;A answer quality</h2><p>{len(qa['rows'])} analyst questions</p></div><div class="qa-summary">{chips}</div>
<div class="panel tbl-wrap"><table><thead><tr><th>Analyst</th><th>Topic</th><th>Answer</th></tr></thead><tbody>{qrows}</tbody></table></div></section></div>""")
    parts.append(f"""<section class="method" aria-label="Method notes"><div class="eyebrow">Method</div>
<p>Source: the {E(q)} transcript{(' and the ' + E(pq) + ' call') if pq else ''} from StockAnalysis.com (transcripts by Quartr). Every signal is a fixed rule, not an analyst's or a language model's judgement, so the page is reproducible.</p>
<p>Sentiment: management's net ratio under the Loughran-McDonald dictionary with context rules (negation, change words, comparisons, concession, courtesy), set against the company's own earlier calls, so boilerplate optimism common to every call scores 5, not 10. Tone shares: words in management sentences whose rule score is positive, zero or negative.</p>
<p>Hedge words: case-insensitive whole-word counts of challenging, headwinds, softness, uncertainty, cautious, normalization, elongated, mixed, choppy, transitory; safe-harbor sentences and the operator excluded. Guidance and capex: phrase rules on management sentences (questions and hypotheticals ignored). Q&amp;A: an answer is a non-answer if under 25 words, deflected if it uses a refusal phrase ("we don't guide", "too early to say"), partial if short or it shares under 20% of the question's content words; score = 10 × weighted share. Numbers are pattern-extracted: check them against the release.</p></section>""")
    root = f'<html lang=en data-theme="{theme}">' if theme in ("light", "dark") else "<html lang=en>"
    return ("<!doctype html>" + root + "<head><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">"
            f"<title>{E(L['company'])} {E(q)} call signals</title>"
            "<link rel=preconnect href=https://fonts.googleapis.com><link rel=stylesheet href=\"https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap\">"
            f"<style>{CSS}</style></head><body><div class=wrap>" + "".join(parts) + "</div></body></html>")


def _chrome() -> str | None:
    import shutil
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if __import__("os").path.exists(c):
            return c
    for c in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(c):
            return shutil.which(c)
    return None


def to_pdf(L: dict, ticker: str, path) -> str:
    """Write the dashboard as an A4 PDF (always the light theme). WeasyPrint first; headless Chrome/Edge if WeasyPrint
    or its system libraries are missing. Returns the engine used; raises RuntimeError if neither is available."""
    import pathlib
    import subprocess
    import tempfile
    page = render(L, ticker, theme="light")
    path = pathlib.Path(path)
    try:
        from weasyprint import HTML
        HTML(string=page).write_pdf(str(path))
        return "weasyprint"
    except Exception as e:  # noqa: BLE001  (not installed, or pango/cairo missing)
        why = f"{type(e).__name__}: {e}"
    chrome = _chrome()
    if not chrome:
        raise RuntimeError(f"No PDF engine: WeasyPrint failed ({why}) and no Chrome/Edge was found")
    with tempfile.TemporaryDirectory() as d:
        src = pathlib.Path(d) / "page.html"
        src.write_text(page, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={path}",
                        src.as_uri()], check=True, capture_output=True, timeout=120)
    return "chrome"
