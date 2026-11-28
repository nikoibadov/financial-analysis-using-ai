const pptxgen = require("./node_modules/pptxgenjs");
const { applyTheme } = require("/Users/nihadibadov/Library/Application Support/Claude/local-agent-mode-sessions/skills-plugin/81ec1043-8a53-4673-9936-6e075b0aed7e/1a894e09-c05a-4853-864f-b17f551a0a3e/skills/pptx/scripts/apply_theme.js");

const ROOT = "/Users/nihadibadov/Downloads/SAP_EarningsCalls/output/";
const OUT = ROOT + "SAP_EarningsCalls_RuleBased_Deck.pptx";
const THEME = {
  name: "SAP Calls Ink", headFontFace: "Arial", bodyFontFace: "Arial",
  colors: { dk1: "0F1E36", lt1: "FFFFFF", dk2: "3E4A5C", lt2: "EEF2F7", accent1: "2A78D6", accent2: "C8501E",
            accent3: "1BAF7A", accent4: "EDA100", accent5: "6250D6", accent6: "E34948", hlink: "2A78D6", folHlink: "6250D6" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "SAP Earnings Calls: Insight Deck (PART A rule-based tone)";
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.6;

pres.defineSlideMaster({
  title: "Cover", background: { color: "0F1E36" },
  objects: [
    { placeholder: { options: { name: "eyebrow", type: "body", x: M, y: 0.9, w: W - 2 * M, h: 0.4, fontSize: 14, bold: true, color: "7FB2F0", charSpacing: 2 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.5, w: 10.5, h: 2.6, fontSize: 40, bold: true, color: "FBFBF8", valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.3, w: 10, h: 1.4, fontSize: 16, color: "C9D6E8", valign: "top" }, text: "" } },
    { placeholder: { options: { name: "src", type: "body", x: M, y: H - 0.9, w: W - 2 * M, h: 0.4, fontSize: 11, color: "8FA3BF" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content", background: { color: "FBFBF8" },
  slideNumber: { x: W - 1.0, y: H - 0.55, w: 0.5, h: 0.3, fontSize: 10, color: "6B7686", align: "right" },
  objects: [
    { placeholder: { options: { name: "eyebrow", type: "body", x: M, y: 0.4, w: W - 2 * M, h: 0.35, fontSize: 12, bold: true, color: "2A78D6", charSpacing: 1.5 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.75, w: W - 2 * M, h: 0.95, fontSize: 24, bold: true, color: "0F1E36", valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "src", type: "body", x: M, y: H - 0.6, w: W - 2.0, h: 0.35, fontSize: 10, color: "6B7686" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Dark", background: { color: "0F1E36" },
  slideNumber: { x: W - 1.0, y: H - 0.55, w: 0.5, h: 0.3, fontSize: 10, color: "8FA3BF", align: "right" },
  objects: [
    { placeholder: { options: { name: "eyebrow", type: "body", x: M, y: 0.4, w: W - 2 * M, h: 0.35, fontSize: 12, bold: true, color: "7FB2F0", charSpacing: 1.5 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.75, w: W - 2 * M, h: 0.95, fontSize: 24, bold: true, color: "FBFBF8", valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "src", type: "body", x: M, y: H - 0.6, w: W - 2.0, h: 0.35, fontSize: 10, color: "8FA3BF" }, text: "" } },
  ],
});

const IMG = {
  r1: ["figures_rules/r1_rule_vs_ai.png", 1820, 672], r2: ["figures_rules/r2_agreement_bars.png", 1190, 588],
  r4: ["figures_rules/r4_cfo_switch.png", 1540, 644], r5: ["figures_rules/r5_monitor.png", 1515, 1109],
  r6: ["figures_rules/r6_market.png", 1680, 616], r7: ["figures_rules/r7_narrative.png", 1820, 588],
  r8: ["figures_rules/r8_context_rules.png", 1820, 616], f7: ["figures/fig7_topic_heatmap.png", 1820, 868], r9: ["figures_rules/r9_ai_markers.png", 1651, 1132],
  f8: ["figures/fig8_talk_vs_ask.png", 1400, 910], f9: ["figures/fig9_question_answer_alignment.png", 1470, 1120],
};
function fig(slide, key, x, y, w, h, alt) {          // fit inside the box, keep aspect, centre
  const [p, iw, ih] = IMG[key]; const s = Math.min(w / iw, h / ih); const fw = iw * s, fh = ih * s;
  slide.addImage({ path: ROOT + p, x: x + (w - fw) / 2, y: y + (h - fh) / 2, w: fw, h: fh, altText: alt, objectName: "figure " + key });
}
function head(slide, eyebrow, title, src) {
  slide.addText(eyebrow.toUpperCase(), { placeholder: "eyebrow" });
  slide.addText(title, { placeholder: "title" });
  if (src) slide.addText(src, { placeholder: "src" });
}
function points(slide, items, x, y, w, h, size = 14) {
  const runs = [];
  items.forEach((it, i) => it.forEach((r, j) => runs.push({ text: r.text, options: {
    bold: !!r.b, color: r.b ? "0F1E36" : "3E4A5C",
    breakLine: j === it.length - 1 && i < items.length - 1, paraSpaceAfter: j === it.length - 1 ? 12 : 0 } })));
  slide.addText(runs, { x, y, w, h, fontSize: size, valign: "top", isTextBox: true, margin: 0, lineSpacingMultiple: 1.1, objectName: "points" });
}
function cards(slide, list, x, y, w, h, dark = false) {
  const gap = 0.3, cw = (w - gap * (list.length - 1)) / list.length;
  list.forEach(([big, lbl, warm], i) => {
    const cx = x + i * (cw + gap);
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y, w: cw, h, rectRadius: 0.08, fill: { color: dark ? "1B2C48" : "EEF2F7" },
      line: { color: dark ? "1B2C48" : "EEF2F7" }, objectName: "stat card " + (i + 1) });
    slide.addText(big, { x: cx + 0.2, y: y + 0.12, w: cw - 0.4, h: h * 0.5, fontSize: 28, bold: true, isTextBox: true, margin: 0, valign: "bottom",
      color: warm ? "C8501E" : (dark ? "FBFBF8" : "0F1E36"), objectName: "stat value " + (i + 1) });
    slide.addText(lbl, { x: cx + 0.2, y: y + 0.12 + h * 0.5, w: cw - 0.4, h: h * 0.5 - 0.2, fontSize: 11.5, isTextBox: true, margin: 0, valign: "top",
      color: dark ? "C9D6E8" : "3E4A5C", objectName: "stat label " + (i + 1) });
  });
}
const B = (t) => ({ text: t, b: true });
const T = (t) => ({ text: t });

// ---------- sections ----------
pres.addSection({ title: "What was measured and how" });
let s = pres.addSlide({ masterName: "Cover", sectionTitle: "What was measured and how" });
s.addText("AIFA Assignment 3 · Team 5 · SAP SE", { placeholder: "eyebrow" });
s.addText("What SAP’s earnings calls say, how they say it, and what the market heard", { placeholder: "title" });
s.addText("PART A edition: CEO and CFO tone re-scored from zero with a transparent rule-based method (Loughran–McDonald dictionary + named context rules), and compared with our first, AI-rubric approach. 23 analyst calls, Q1 2021 to Q3 2026.", { placeholder: "body" });
s.addText("Insight deck · November 2026 · figures from SAP_EarningsCalls/output", { placeholder: "src" });
s.addNotes("Open with the three questions: what does management talk about, how does it talk, and does any of it line up with the stock and the fundamentals. New in this edition: tone is measured by rules anyone can audit, and we show how much that changes the answers.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "What was measured and how" });
head(s, "Data and method · PART A", "Every word gets a dictionary score, then named context rules correct it",
  "Source: StockAnalysis.com (Quartr transcripts). Code: earnings/rule_sentiment.py · lexicon/rules_lexicon.yaml · workbook output/SAP_RuleBased_Sentiment.xlsx");
cards(s, [["23", "analyst calls, Q1 2021 – Q3 2026"], ["16,946", "scored words (positive, negative or neutral)"],
          ["1,270", "words re-scored by a context rule (7.5%)"], ["727", "rows flagged REVIEW for a human (4.3%)", true]], M, 1.85, W - 2 * M, 1.35);
const steps = [
  ["0  Clean", "Drop operator turns and the Safe Harbor / non-IFRS disclaimers (353 items, all logged)"],
  ["1  Base score", "Loughran–McDonald: positive +1, negative −1; ~150 business terms 0; all other words ignored"],
  ["2  Context rules", "Negation scope, diminishers, comparisons, concession, reported views, fixed expressions, paragraph context"],
  ["3  Audit", "Sentence-consistency check and second pass; doubtful rows flagged REVIEW, never guessed"],
];
const sw = (W - 2 * M - 3 * 0.35) / 4;
steps.forEach(([h, t], i) => {
  const x = M + i * (sw + 0.35);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.6, w: sw, h: 2.6, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: "D5DCE6", width: 1 }, objectName: "step " + i });
  s.addText(h, { x: x + 0.2, y: 3.75, w: sw - 0.4, h: 0.45, fontSize: 16, bold: true, color: "2A78D6", isTextBox: true, margin: 0 });
  s.addText(t, { x: x + 0.2, y: 4.25, w: sw - 0.4, h: 1.8, fontSize: 13, color: "3E4A5C", isTextBox: true, margin: 0, valign: "top" });
  if (i < 3) s.addShape(pres.shapes.CHEVRON, { x: x + sw + 0.08, y: 4.75, w: 0.2, h: 0.3, fill: { color: "86B6EF" }, line: { color: "86B6EF" }, objectName: "arrow " + i });
});
s.addText("Net ratio per call = (positive − negative) / (positive + negative), after context. Example: “no customer, no partner needs to worry” → worry −1 becomes +1 (negation scope).",
  { x: M, y: 6.35, w: W - 2 * M, h: 0.45, fontSize: 12, italic: true, color: "3E4A5C", isTextBox: true, margin: 0 });
s.addNotes("No AI model scores any word in this edition. Every change from base to final score names its rule in the workbook, so a reader can filter for any rule and check it. The 20 anchor examples from the brief are reproduced exactly by the unit tests.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "What was measured and how" });
head(s, "How much does it differ from the first approach?", "Same story across calls (r 0.66), but the two methods often disagree on a single call",
  "Figure: figures_rules/r1_rule_vs_ai.png · z-scores put both measures on one scale; full table in output/rule_vs_ai_stats.csv");
cards(s, [["0.66", "management tone per call, rule vs AI (Pearson)"], ["0.67", "CFO tone"], ["0.45", "CEO tone"], ["0.43", "Q&A answers only", true]], M, 1.8, W - 2 * M, 1.15);
fig(s, "r1", M, 3.15, W - 2 * M, 3.6, "Line chart of AI and rule-based management tone per call, plus scatter of the two scores");
s.addNotes("Both methods put Q1 2026 at the bottom. The rule method also puts Q1 2025 second-lowest; the AI rubric had it in the lower middle. The biggest disagreement is Q4 2025: the words stay upbeat, so the dictionary scores it as one of the most positive calls, while the AI rubric, which weighs hedging and evasiveness, read it as only slightly above average. Agreement is weakest in Q&A, where spoken answers are long and conditional, exactly where a dictionary struggles. The plain dictionary before context rules tracks the AI slightly more closely (0.75) than after them (0.66): the rules mainly lift reassurance and 'costs down' phrasing that the rubric weighs less.");

pres.addSection({ title: "What management talks about, against the stock and the fundamentals" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "What management talks about, against the stock and the fundamentals" });
head(s, "The monitor", "On the worst call day, analysts’ questions turned sceptical while management’s words stayed upbeat",
  "Figure: figures_rules/r5_monitor.png · red dashed line = CFO change (March 2023) · tone = rule-based net ratio");
points(s, [
  [B("Q4 2025: "), T("analyst questions fell to a net ratio of 0.07, the third-lowest in the sample, on the worst call day (−11.9% vs DAX). Management stayed at 0.67.")],
  [B("Lowest management tone: "), T("Q1 2026 (0.42) and Q1 2025 (0.45), both calls where the CFO’s Q&A answers turned net negative.")],
  [B("Q2 2022 "), T("is the only call where analysts were net negative (−0.07): the war and inflation quarter.")],
], M, 1.85, 4.3, 4.9, 14);
fig(s, "r5", 5.2, 1.75, W - 5.2 - M, 5.1, "Three-panel monitor: share price, call-day reaction and rule-based tone of management and analysts");
s.addNotes("Read top to bottom: the stock, the reaction around each call, then how management talks against how analysts ask. Analysts are always less positive than management, which is expected: questions name problems.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "What management talks about, against the stock and the fundamentals" });
head(s, "What management talks about", "AI went from zero to the biggest topic; the RISE migration story faded",
  "Figure: fig7_topic_heatmap.png · shares of management words per call, sum to 100% · topic layer unchanged in this edition");
points(s, [
  [T("S/4HANA and RISE migration fell from "), B("19%"), T(" of words (2021–22) to "), B("4%"), T(" (2025–26).")],
  [T("Business AI rose from "), B("0% to 22%"), T(", and to 39% in the latest call.")],
  [B("Note: "), T("PART A re-scores tone only. Topics are still the frozen 14-topic AI classification, checked against LDA.")],
], M, 1.85, 3.7, 4.9, 14);
fig(s, "f7", 4.55, 1.75, W - 4.55 - M, 5.1, "Heatmap of topic shares per call");
s.addNotes("The red line is the first call with Dominik Asam as CFO. Macro spikes in 2022 (Russia/Ukraine) and in Q1 2025 (tariffs); restructuring spikes in Q2 2024.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "What management talks about, against the stock and the fundamentals" });
head(s, "Fundamentals vs narrative", "KPIs and guidance explain only 30% of the swings in rule-based tone",
  "Figure: figures_rules/r7_narrative.png · regressors: backlog, cloud revenue and operating profit growth stated in the call, guidance action");
cards(s, [["30%", "of rule-based tone explained by KPIs + guidance"], ["33%", "same test with the first, AI-rubric tone"], ["70%", "is how management chose to say it (tone surprise)", true]], M, 1.85, W - 2 * M, 1.15);
fig(s, "r7", M, 3.15, W - 2 * M, 3.6, "Rule-based management tone against tone predicted by KPIs and guidance");
s.addNotes("Both methods land on the same answer: most of the tone is not explained by the numbers reported in the same call. With 23 calls and four regressors, treat this as descriptive.");

pres.addSection({ title: "How analysts ask and how management answers" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "How analysts ask and how management answers" });
head(s, "Talk vs ask", "Analysts ask about the numbers; management talks strategy",
  "Figure: fig8_talk_vs_ask.png · 221 analyst questions classified into the same 14 topics (unchanged in this edition)");
points(s, [
  [T("Analysts over-weight "), B("macro (+4.0 pp), backlog (+4.0), legacy revenue (+3.7)"), T(" and guidance (+3.1).")],
  [T("Management over-weights "), B("migration (−3.6 pp), go-to-market (−3.4), AI (−2.7)"), T(" and margins (−2.5).")],
  [T("Rule-based tone of the questions: net "), B("0.39"), T(" vs 0.66 for management’s words.")],
], M, 1.85, 4.3, 4.9, 14);
fig(s, "f8", 5.2, 1.75, W - 5.2 - M, 5.1, "Bar chart of analyst minus management topic share");
s.addNotes("This follows Huang, Lehavy, Zang and Zheng (2018): analysts raise their own topics, not only the call's. The rule-based tone of analyst questions moves inversely with the AI scepticism score (r −0.65), a useful cross-check.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "How analysts ask and how management answers" });
head(s, "Do they answer what is asked?", "Backlog questions get the fewest on-topic answers",
  "Figure: fig9_question_answer_alignment.png · each answer passage linked to the analyst question before it (unchanged in this edition)");
points(s, [
  [B("75%"), T(" of CEO and CFO answer words stay on the question’s topic (incl. secondary topic).")],
  [T("Backlog questions: "), B("61%"), T(". AI questions stay on topic 91% of the time.")],
  [T("Asam’s answers stay on topic more than Mucic’s (82% vs 68%), yet his Q&A words are far less positive (next slide).")],
], M, 1.85, 4.3, 4.9, 14);
fig(s, "f9", 5.2, 1.75, W - 5.2 - M, 5.1, "Heatmap of question topic against answer topic");
s.addNotes("Diagonal cells count the primary answer topic only (48% for backlog); the 61% figure also counts a secondary topic.");

pres.addSection({ title: "Tone, the CFO switch and the market" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Tone, the CFO switch and the market" });
head(s, "Person or company? The CFO switch, March 2023", "The CFO finding survives the change of method: CFO Q&A tone fell, the CEO’s didn’t",
  "Figure: figures_rules/r4_cfo_switch.png · permutation tests; 8 calls before, 15 after; CEO is the no-switch control");
cards(s, [["−0.36", "CFO Q&A net ratio after the switch (p 0.001)", true], ["+0.03", "CFO prepared remarks (p 0.77)"],
          ["+0.10", "CEO Q&A, the control (p 0.27)"], ["−0.19", "first approach: AI-rubric CFO Q&A sentiment (p<0.01)"]], M, 1.8, W - 2 * M, 1.15);
fig(s, "r4", M, 3.1, W - 2 * M, 3.7, "Slope chart of CFO and CEO rule-based tone before and after March 2023");
s.addNotes("Two independent methods now show the same break, and only in the CFO's live answers, not in the scripted remarks. Still one executive change, coinciding with the AI pivot, the 2024 restructuring and the SBC reporting change: descriptive, not causal.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "Tone, the CFO switch and the market" });
head(s, "Does tone move the stock?", "Neither tone measure predicts the call-day reaction",
  "Figure: figures_rules/r6_market.png · return from the day before to the day after each call, minus the DAX; Spearman rank correlation");
cards(s, [["−0.23", "rule-based management tone vs reaction (p 0.28)"], ["−0.22", "rule-based CFO tone (p 0.32)"],
          ["−0.44", "first approach, AI CFO tone (p 0.04): does not replicate", true]], M, 1.8, W - 2 * M, 1.15);
fig(s, "r6", M, 3.1, W - 2 * M, 3.7, "Scatter plots of rule-based tone against call-day abnormal return");
s.addNotes("The one nominal hit from the first approach disappears with the dictionary measure, which supports reading it as chance. 20-day drift: all rule-based correlations below 0.25 in size.");

pres.addSection({ title: "Robustness, the storyline and the limits" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Robustness, the storyline and the limits" });
head(s, "Robustness", "Context rules mostly fix change-of-direction phrases, not single words",
  "Figure: figures_rules/r8_context_rules.png · all 23 calls · 'Intensifier'/'Diminisher' = rule 3b (e.g. 'losses narrowed', 'margin expanded')");
cards(s, [["834", "change-word re-scores ('costs down')"], ["211", "negations: 'we don’t see any deterioration'"],
          ["0.78", "rule-based vs the plain LM tone we used as a check before"], ["Zero", "look-ahead risk: a dictionary cannot know outcomes", true]], M, 1.8, W - 2 * M, 1.15);
fig(s, "r8", M, 3.1, W - 2 * M, 3.7, "Bar chart of rule changes and line chart of dictionary-only vs final tone");
s.addNotes("The context rules lift the score most in calls full of reassurance and falling-cost language (Q2 2022, Q1 2025, Q4 2025). The first approach could date 62% of blind passages, a look-ahead risk; a fixed dictionary has none, which is the main advantage of PART A.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "Robustness, the storyline and the limits" });
head(s, "Did the speeches become more AI-written?", "Scripted remarks drifted toward ChatGPT-style wording; live answers didn’t",
  "Figure: figures_rules/r9_ai_markers.png · excess-vocabulary method (Kobak et al. 2024; Liang et al. 2024) · ~50 marker words · baseline = calls before 30 Nov 2022");
fig(s, "r9", M, 1.8, 7.4, 4.95, "Line charts of LLM-style marker words per 1,000 words in prepared remarks and Q&A, and the biggest rising words");
cards(s, [["2.5 → 3.2", "marker words per 1,000, prepared remarks (p 0.09)", true]], M + 7.7, 1.8, W - 2 * M - 7.7, 1.05);
cards(s, [["1.4 → 1.5", "live Q&A answers, the control: flat"]], M + 7.7, 3.0, W - 2 * M - 7.7, 1.05);
points(s, [
  [{ text: "≈10% ", b: true }, { text: "of prepared-remark paragraphs above the pre-ChatGPT baseline; ≈1% in Q&A." }],
  [{ text: "Peak in 2024 ", b: true }, { text: "(3.8 per 1,000), not a steady rise; Q2–Q3 2026 high again." }],
  [{ text: "Risers: ", b: true }, { text: "leverage, embark, game-changing, pivotal, unlock, harness, empower." }],
  [{ text: "Indicator, not proof: ", b: true }, { text: "weak evidence, and some words are also SAP’s own AI-marketing language." }],
], M + 7.7, 4.3, W - 2 * M - 7.7, 2.5, 12);
s.addNotes("No detector can give a reliable 'percent AI-written' for transcribed speech. We count words that LLM-assisted text over-uses and compare scripted remarks with live Q&A answers: if transcription or SAP's general style had changed, both would move. Only the scripted part moved, which fits AI-assisted drafting but cannot prove it. 'Tapestry' was dropped from the list because Tapestry Inc. is a customer.");

s = pres.addSlide({ masterName: "Dark", sectionTitle: "Robustness, the storyline and the limits" });
head(s, "The storyline", "Topics, tone and the stock in three acts", "Rule-based net ratios: management = CEO, CFO and IR; built from figures r3, r5 and fig7");
const acts = [
  ["2021–22", "RISE, war and a cloud ramp", "Management net ratio 0.72 in 2021, 0.62 in 2022 as macro hits. Q2 2022 is the only call where analysts are net negative. Under Mucic, CFO answers stay clearly positive (≈0.58)."],
  ["2023–24", "New CFO, restructuring, AI arrives", "Asam takes over in March 2023. CFO Q&A net ratio drops to ≈0.2; the CEO’s stays above 0.7. Overall management tone holds at 0.70 while the stock doubles."],
  ["2025–26", "AI dominant, growth easing, analysts doubt", "Management tone slides to 0.63 then 0.56. Lows in Q1 2025 (0.45) and Q1 2026 (0.42), when CFO answers turn net negative. Q4 2025: analysts 0.07, management 0.67."],
];
const aw = (W - 2 * M - 2 * 0.35) / 3;
acts.forEach(([yr, h, t], i) => {
  const x = M + i * (aw + 0.35);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.9, w: aw, h: 3.9, rectRadius: 0.08, fill: { color: "1B2C48" }, line: { color: "1B2C48" }, objectName: "act " + (i + 1) });
  s.addText(yr, { x: x + 0.3, y: 2.1, w: aw - 0.6, h: 0.6, fontSize: 28, bold: true, color: "7FB2F0", isTextBox: true, margin: 0 });
  s.addText(h, { x: x + 0.3, y: 2.75, w: aw - 0.6, h: 0.8, fontSize: 17, bold: true, color: "FBFBF8", isTextBox: true, margin: 0, valign: "top" });
  s.addText(t, { x: x + 0.3, y: 3.6, w: aw - 0.6, h: 2.8, fontSize: 14, color: "C9D6E8", isTextBox: true, margin: 0, valign: "top", lineSpacingMultiple: 1.1 });
});
s.addNotes("One-sentence version: as cloud backlog growth matured, management moved the narrative to AI and kept its words upbeat; the CFO's live answers grew less positive after 2023, and when the numbers disappointed in Q4 2025 the upbeat language did not protect the stock.");

s = pres.addSlide({ masterName: "Content", sectionTitle: "Robustness, the storyline and the limits" });
head(s, "What the evidence supports, and what it doesn’t", "Two methods agree on the big picture; causation is still out of reach",
  "Detail: METHOD.md (PART A), output/SAP_RuleBased_Sentiment.xlsx, output/rule_vs_ai_stats.csv");
const hdr = { bold: true, color: "FFFFFF", fill: { color: "0F1E36" } };
const rows = [
  [{ text: "Claim", options: hdr }, { text: "Verdict", options: hdr }, { text: "Why", options: hdr }],
  ["The topic mix shifted to AI", "Supported", "Large and persistent; LDA reproduces it (median corr 0.69 over 10 seeds)"],
  ["CFO Q&A tone changed with the CFO", "Suggestive, now on two methods", "Rule −0.36 (p 0.001) and AI −0.19 (p<0.01); still one switch and many confounders"],
  ["Rule-based and AI tone agree", "Partly", "0.66 across calls, only 0.43 in Q&A; single calls can rank very differently (Q4 2025)"],
  ["Tone predicts the stock reaction", "Not supported", "Neither method; the AI CFO hit (−0.44) disappears with the dictionary"],
  ["Scores are auditable and free of hindsight", "Supported for PART A", "Every change names its rule; 4.3% of rows still need a human read (REVIEW)"],
];
s.addTable(rows, { x: M, y: 1.85, w: W - 2 * M, colW: [3.6, 2.5, W - 2 * M - 6.1], fontSize: 13, color: "0F1E36", border: { type: "solid", color: "D5DCE6", pt: 1 },
  fill: { color: "FFFFFF" }, valign: "middle", rowH: 0.62, margin: 0.08, objectName: "verdict table" });
s.addText("Next: read the 727 REVIEW rows and the 40-passage hand-label sheet, then add peers (Oracle, Workday) to tell SAP from the sector.",
  { x: M, y: 6.0, w: W - 2 * M, h: 0.5, fontSize: 14, color: "3E4A5C", isTextBox: true, margin: 0 });
s.addNotes("Keep the verdict words in the table; colour alone never carries the verdict.");

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log("wrote", OUT); });
