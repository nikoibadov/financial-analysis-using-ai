"""Assignment 3 - Earnings Calls mode: "Mirada style" analysis of the latest earnings calls of any listed company.

Deterministic (rule-based tone, keyword topics, NMF themes, excess-vocabulary AI check), so a run costs no AI tokens.
Saved snapshots (aggregates only) load instantly and keep the page working if StockAnalysis blocks the server."""
from __future__ import annotations

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from fa_common import paths

SNAP = paths.EARNINGS / "data" / "earnings_cache"
TEAL, ORANGE, NAVY, GREY, CORAL = "#0F8B8D", "#F4A259", "#0E1B2C", "#8D99AE", "#E76F51"
SERIES = [TEAL, ORANGE, NAVY, GREY, CORAL, "#5B8E7D", "#B56576", "#6C757D"]


def _snapshots() -> dict[tuple[str, int], str]:
    out = {}
    for p in sorted(SNAP.glob("*_*.json")):
        t, n = p.stem.rsplit("_", 1)
        out[(t, int(n))] = str(p)
    return out


@st.cache_data(show_spinner=False)
def _load_snapshot(path: str, version: str):
    from earnings.mirada import Result
    return Result.from_json(open(path).read())


@st.cache_data(show_spinner=False, ttl=24 * 3600, max_entries=12)
def _live(ticker: str, n: int, version: str):
    from earnings.mirada import run
    msgs = []
    r = run(ticker, n, progress=msgs.append)
    return r, msgs


@st.cache_data(show_spinner=False)
def _files(_r, key: str):
    from earnings.mirada import export
    return export.to_excel(_r), export.to_csv_zip(_r)


def _line(df, x, y, color, title, y_title, domain=None, rules=None, height=320):
    base = alt.Chart(df).encode(
        x=alt.X(f"{x}:N", title=None, sort=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(domain=domain) if domain else alt.Undefined),
        color=alt.Color(f"{color}:N", title=None, scale=alt.Scale(range=SERIES), legend=alt.Legend(orient="top")),
        tooltip=[alt.Tooltip(f"{x}:N", title="Call"), alt.Tooltip(f"{color}:N", title="Series"),
                 alt.Tooltip(f"{y}:Q", title=y_title, format=".2f")])
    ch = base.mark_line(strokeWidth=2) + base.mark_point(size=40, filled=True)
    if rules is not None and len(rules):
        ch += alt.Chart(rules).mark_rule(color=CORAL, strokeDash=[4, 3]).encode(x=f"{x}:N", tooltip=["label:N"])
    return ch.properties(title=title, height=height)


def _fmt_pct(v):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.2f}"


def render():
    from earnings.mirada import VERSION
    st.title("Earnings calls")
    st.caption("Assignment 3 · what management talks about and how they say it · Mirada style: rule-based, "
               "reproducible, no AI tokens per run · AIFA Group 5 (academic project, not investment advice)")
    snaps = _snapshots()
    with st.sidebar:
        ticker = st.text_input("Ticker", "SAP.DE", key="ec_ticker",
                               help="Yahoo Finance symbol: MSFT, ORCL, WDAY, SAP.DE, DSY.PA, ...").strip().upper()
        n = st.segmented_control("Calls to analyse", [12, 16, 24], default=12, key="ec_n") or 12
        has_snap = (ticker, n) in snaps
        source = st.radio("Data", ["Saved snapshot", "Fetch latest calls"], index=0 if has_snap else 1, key=f"ec_src_{ticker}_{n}",
                          disabled=not has_snap,
                          help="Snapshots hold only aggregates and load instantly. Fetching downloads the transcripts "
                               "from StockAnalysis (about 1 s per call) and runs the full analysis.")
        go = st.button("Run analysis", type="primary", icon=":material/record_voice_over:", width="stretch")
        st.caption("Saved snapshots: " + ", ".join(f"{t} ({k})" for t, k in snaps))

    key = f"ec_ran::{ticker}::{n}::{source}"
    if go:
        st.session_state[key] = True
    if not st.session_state.get(key) and not (has_snap and source == "Saved snapshot" and ticker == "SAP.DE"):
        st.info("Pick a ticker and the number of calls in the sidebar, then click **Run analysis**.", icon=":material/arrow_back:")
        return

    r, note = None, None
    if source == "Saved snapshot" and has_snap:
        r = _load_snapshot(snaps[(ticker, n)], VERSION)
        note = f"Saved snapshot built {r.meta.get('built')} (aggregates only; fetch the latest calls for sentence-level data)."
    else:
        try:
            with st.status(f"Analysing the latest {n} earnings calls of {ticker}", expanded=True) as box:
                r, msgs = _live(ticker, n, VERSION)
                for m in msgs[-6:]:
                    st.write(m)
                box.update(label=f"{r.company}: {len(r.calls)} calls analysed", state="complete", expanded=False)
        except Exception as e:  # noqa: BLE001
            fallback = [k for k in snaps if k[0] == ticker]
            st.error(f"{type(e).__name__}: {e}", title=f"Could not fetch calls for {ticker}")
            if not fallback:
                return
            r = _load_snapshot(snaps[max(fallback, key=lambda k: k[1])], VERSION)
            note = "Showing the saved snapshot instead."
    if note:
        st.caption(note)
    _page(r)


def _page(r):
    c = r.calls.copy()
    c["call"] = c.quarter
    roles = r.meta.get("roles", "")
    st.subheader(f"{r.company} · {r.meta['first']} – {r.meta['last']} · {len(c)} calls")
    st.caption(f"Source: {r.meta['source']} · speaker roles: {roles} · quarters as labelled by the company "
               f"(fiscal quarters for e.g. Microsoft, Oracle, Workday) · engine {r.meta['version']}")

    last, prev = c.iloc[-1], c.iloc[:-1]
    with st.container(horizontal=True):
        st.metric("Management tone, latest call", f"{last.net_mgmt:.2f}", _fmt_pct(last.net_mgmt - prev.net_mgmt.mean()),
                  border=True, help="Net ratio (+1 all positive, -1 all negative); delta vs the average of earlier calls")
        st.metric("CEO", f"{last.net_ceo:.2f}" if last.net_ceo == last.net_ceo else "–", _fmt_pct(last.net_ceo - prev.net_ceo.mean()), border=True)
        st.metric("CFO", f"{last.net_cfo:.2f}" if last.net_cfo == last.net_cfo else "–", _fmt_pct(last.net_cfo - prev.net_cfo.mean()), border=True)
        st.metric("Live Q&A answers", f"{last.net_qa:.2f}", _fmt_pct(last.net_qa - prev.net_qa.mean()), border=True)
        st.metric("Analyst questions", f"{last.net_analysts:.2f}", _fmt_pct(last.net_analysts - prev.net_analysts.mean()), border=True)

    tabs = st.tabs(["Overview", "Tone: CEO vs CFO", "Topics", "Analyst questions", "Themes", "AI-style wording",
                    "Market", "Data & downloads"])
    rules = pd.DataFrame([dict(call=e.first_call, label=e.change) for e in
                          r.exec_changes.drop_duplicates("change").itertuples()]) if len(r.exec_changes) else None

    with tabs[0]:
        long = c.melt(id_vars="call", value_vars=["net_mgmt", "net_prepared", "net_qa", "net_analysts"], var_name="s", value_name="v")
        long["s"] = long.s.map({"net_mgmt": "Management (all)", "net_prepared": "Prepared remarks (scripted)",
                                "net_qa": "Q&A answers (live)", "net_analysts": "Analyst questions"})
        st.altair_chart(_line(long, "call", "v", "s", "Tone per call", "Net sentiment ratio", rules=rules), use_container_width=True)
        best, worst = c.loc[c.net_mgmt.idxmax()], c.loc[c.net_mgmt.idxmin()]
        gap = (c.net_prepared - c.net_qa).mean()
        st.markdown(
            f"- **Most upbeat call:** {best.quarter} ({best.net_mgmt:.2f}); **least upbeat:** {worst.quarter} ({worst.net_mgmt:.2f}).\n"
            f"- Scripted remarks are on average **{gap:+.2f}** more positive than the live answers.\n"
            f"- Analysts' questions average **{c.net_analysts.mean():.2f}** against **{c.net_mgmt.mean():.2f}** for management.\n"
            + (f"- Executive change: **{rules.label.iloc[0]}** from {rules.call.iloc[0]} (see the Tone tab)." if rules is not None else ""))

    with tabs[1]:
        sp = r.speakers[r.speakers.role.isin(["CEO", "CFO"])].copy()
        sp["s"] = sp.role + " · " + sp.section
        order = c.quarter.tolist()
        sp["call"] = pd.Categorical(sp.quarter, order, ordered=True)
        sp = sp.sort_values("call").assign(call=lambda d: d.call.astype(str))
        st.altair_chart(_line(sp, "call", "net", "s", "CEO and CFO tone, scripted vs live", "Net sentiment ratio", rules=rules),
                        use_container_width=True)
        if len(r.exec_changes):
            st.markdown("**Before / after an executive change** (permutation test; the other executive is the control)")
            e = r.exec_changes.copy()
            st.dataframe(e[["change", "measure", "calls_before", "calls_after", "before", "after", "diff", "p_value", "control"]],
                         hide_index=True, column_config={k: st.column_config.NumberColumn(format="%.3f") for k in
                                                         ("before", "after", "diff", "p_value")})
            st.caption("One change and few calls: descriptive evidence, not causal. p < 0.05 means the difference is unlikely to be chance.")
        else:
            st.info("No CEO or CFO change within these calls.")

    with tabs[2]:
        side = st.segmented_control("Whose words", ["Management", "Analysts"], default="Management", key="ec_side") or "Management"
        t = r.topics[r.topics.side == side].copy()
        avg = t.groupby("topic").share.mean().sort_values(ascending=False)
        keep = [x for x in avg.index if x != "Other / procedural"][:7]
        t["topic"] = t.topic.where(t.topic.isin(keep), "Other (incl. procedural)")
        t = t.groupby(["quarter", "topic"], as_index=False).share.sum()
        dom = keep + ["Other (incl. procedural)"]
        area = alt.Chart(t).mark_area(stroke="white", strokeWidth=1).encode(
            x=alt.X("quarter:N", title=None, sort=c.quarter.tolist(), axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("share:Q", stack="normalize", title="Share of words", axis=alt.Axis(format="%")),
            color=alt.Color("topic:N", sort=dom, scale=alt.Scale(domain=dom, range=SERIES[:7] + ["#D9DEE5"]),
                            legend=alt.Legend(orient="right", title=None, labelLimit=320)),
            order=alt.Order("topic_order:Q"),
            tooltip=["quarter:N", "topic:N", alt.Tooltip("share:Q", format=".1f", title="Share %")]
        ).transform_calculate(topic_order=f"indexof({dom!r}, datum.topic)").properties(height=380, title=f"{side}: topic mix per call (sums to 100%)")
        st.altair_chart(area, use_container_width=True)
        recent = c.quarter.tolist()[-4:]
        g = r.topics[r.topics.quarter.isin(recent)].pivot_table(index="topic", columns="side", values="share", aggfunc="mean")
        g["gap"] = g.Analysts - g.Management
        g = g.drop(index="Other / procedural", errors="ignore").sort_values("gap").reset_index()
        bars = alt.Chart(g).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("gap:Q", title="Analyst share minus management share (pp, last 4 calls)"),
            y=alt.Y("topic:N", sort=g.topic.tolist(), title=None, axis=alt.Axis(labelLimit=320)),
            color=alt.condition("datum.gap > 0", alt.value(ORANGE), alt.value(TEAL)),
            tooltip=["topic:N", alt.Tooltip("Analysts:Q", format=".1f"), alt.Tooltip("Management:Q", format=".1f"),
                     alt.Tooltip("gap:Q", format="+.1f")]).properties(height=330, title="Attention gap: what analysts ask about more (orange) or less (teal)")
        st.altair_chart(bars, use_container_width=True)
        st.caption("Each sentence goes to the topic with the most keyword matches (lexicon/mirada_topics.yaml); no match = Other.")

    with tabs[3]:
        ph = r.phrases.copy()
        qs = [q for q in c.quarter if q in ph.columns]
        ph["per call"] = ph[qs].values.tolist()
        st.dataframe(ph[["phrase", "calls", "mentions", "per call"]], hide_index=True, height=520,
                     column_config={"per call": st.column_config.BarChartColumn(f"Mentions per call ({qs[0]} → {qs[-1]})", y_min=0),
                                    "calls": st.column_config.NumberColumn("Calls asked in"), "phrase": "Analyst phrase"})
        st.caption("Two- and three-word phrases from analyst questions, ranked by how many calls they come up in: "
                   "a quick read of what the sell side keeps pressing on.")

    with tabs[4]:
        if len(r.themes):
            th = r.themes.copy()
            st.altair_chart(alt.Chart(th).mark_bar().encode(
                x=alt.X("quarter:N", sort=c.quarter.tolist(), title=None, axis=alt.Axis(labelAngle=-45)),
                y=alt.Y("share:Q", stack="normalize", title="Share of management paragraphs", axis=alt.Axis(format="%")),
                color=alt.Color("theme:N", scale=alt.Scale(range=SERIES), legend=alt.Legend(orient="bottom", columns=2, title=None, labelLimit=360)),
                tooltip=["quarter:N", "theme:N", alt.Tooltip("share:Q", format=".1f")]).properties(height=380,
                title="Company-specific themes (NMF on this company's own words)"), use_container_width=True)
            st.dataframe(r.theme_words, hide_index=True, column_config={"theme": "Theme (top 3 words)", "top_words": "Top words"})
        else:
            st.info("Too little management text for themes.")

    with tabs[5]:
        a = r.ai_wording.copy()
        if len(a):
            st.altair_chart(_line(a, "quarter", "per_1k", "section", "LLM-style marker words per 1,000 management words",
                                  "Markers per 1,000 words"), use_container_width=True)
            pr = a[a.section == "Prepared remarks"]
            qa = a[a.section == "Q&A"]
            later = ~pr.baseline.astype(bool)
            st.markdown(f"Baseline: **{r.meta.get('ai_baseline')}**. Prepared remarks: "
                        f"**{pr[~later].per_1k.mean():.2f} → {pr[later].per_1k.mean():.2f}** per 1,000 words; "
                        f"live Q&A: **{qa[qa.baseline.astype(bool)].per_1k.mean():.2f} → {qa[~qa.baseline.astype(bool)].per_1k.mean():.2f}**. "
                        "If only the scripted part rises, that fits AI-assisted drafting; if both rise, it is more likely "
                        "a change of topic or transcription.")
            st.dataframe(r.ai_words, hide_index=True, column_config={
                "baseline_per_10k": st.column_config.NumberColumn("Baseline, per 10k words", format="%.2f"),
                "later_per_10k": st.column_config.NumberColumn("Later calls, per 10k", format="%.2f"),
                "change": st.column_config.NumberColumn("Change", format="%+.2f")})
            st.warning("An indicator, not a detector: no tool can prove a text was AI-written, these are transcribed "
                       "speeches, and some marker words (leverage, unlock) are also ordinary marketing language.",
                       icon=":material/info:")

    with tabs[6]:
        m = r.market.copy()
        if len(m):
            m = m.merge(c[["quarter", "net_mgmt", "net_cfo"]], on="quarter")
            from scipy.stats import spearmanr
            rho, p = spearmanr(m.net_mgmt, m.abnormal)
            pts = alt.Chart(m).mark_circle(size=90, color=TEAL, stroke="white", strokeWidth=1).encode(
                x=alt.X("net_mgmt:Q", title="Management tone (net ratio)", scale=alt.Scale(zero=False)),
                y=alt.Y("abnormal:Q", title=f"Call-day return minus {m.benchmark.iloc[0]}", axis=alt.Axis(format="%")),
                tooltip=["quarter:N", alt.Tooltip("net_mgmt:Q", format=".2f"), alt.Tooltip("abnormal:Q", format=".1%"),
                         alt.Tooltip("drift_20d:Q", format=".1%", title="20-day drift")])
            labels = pts.mark_text(dx=8, dy=-6, fontSize=10, color=NAVY).encode(text="quarter:N")
            st.altair_chart((pts + labels).properties(height=380, title=f"Does tone move the stock? Spearman {rho:.2f} (p {p:.2f})"),
                            use_container_width=True)
            st.caption("Reaction = close the trading day before the call to close the day after, minus the local index "
                       "(Yahoo Finance). With 12-24 calls only large effects can show up.")
        else:
            st.info("Prices could not be downloaded from Yahoo Finance just now.")

    with tabs[7]:
        xlsx, zp = _files(r, f"{r.ticker}_{len(c)}_{r.meta.get('built')}_{r.rows is not None}")
        with st.container(horizontal=True):
            st.download_button("Excel workbook", xlsx, file_name=f"{r.ticker}_earnings_calls_mirada.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/table:")
            st.download_button("All tables (CSV zip)", zp, file_name=f"{r.ticker}_earnings_calls_mirada.zip",
                               mime="application/zip", icon=":material/folder_zip:")
        if r.rows is None:
            st.caption("Snapshots carry no transcript text, so the workbook has no sentence-level sheet: "
                       "choose **Fetch latest calls** for the full scored-word table.")
        st.markdown("**Calls**")
        st.dataframe(c[["quarter", "date", "ceo", "cfo", "analysts", "net_mgmt", "net_ceo", "net_cfo", "net_prepared",
                        "net_qa", "net_analysts", "words_changed", "review", "url"]], hide_index=True,
                     column_config={"url": st.column_config.LinkColumn("Transcript", display_text="open"),
                                    **{k: st.column_config.NumberColumn(format="%.2f") for k in
                                       ("net_mgmt", "net_ceo", "net_cfo", "net_prepared", "net_qa", "net_analysts")}})
        st.markdown("**Most positive and most negative management sentences**")
        st.dataframe(r.examples[["kind", "quarter", "Speaker", "Sentence", "score"]], hide_index=True)
        with st.expander("Method", icon=":material/menu_book:"):
            from earnings.mirada.export import METHOD
            st.markdown("\n".join(f"- **{k}:** {v}" for k, v in METHOD))
