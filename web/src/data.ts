export const REPO_URL = "https://github.com/RidhimaKulashriz/QUANT";

export type Panel = {
  id: string;
  heading: string[]; // words; "&" is rendered small
  items: string[];
  color: string;
};

export const panels: Panel[] = [
  {
    id: "methods",
    heading: ["METHODS"],
    items: ["Distance", "OU Bands", "Engle-Granger", "Kalman Hedge", "PCA", "Copula"],
    color: "#e5484d",
  },
  {
    id: "data",
    heading: ["DATA", "&", "UNIVERSE"],
    items: ["Indian Listed Companies", "Adjusted Closes", "2015 – 2025", "17 Windows", "Permanent Exclusions"],
    color: "#f76b15",
  },
  {
    id: "costs",
    heading: ["COSTS", "&", "EXECUTION"],
    items: ["Brokerage", "STT", "Stamp Duty", "GST", "Slippage", "0× – 3× Cost Sweep"],
    color: "#f5c400",
  },
  {
    id: "stats",
    heading: ["STATISTICS", "&", "VALIDATION"],
    items: ["Deflated Sharpe", "Bootstrap Interval", "Random-Timing Null", "Void Holdout"],
    color: "#46a758",
  },
  {
    id: "health",
    heading: ["HEALTH", "&", "WARNINGS"],
    items: ["Healthy", "Weakening", "Broken", "Warning Flag", "Negative Result"],
    color: "#12a594",
  },
  {
    id: "synthetic",
    heading: ["SYNTHETIC", "&", "LAB"],
    items: ["Planted Pairs", "Detection Power", "Bond Fragility Score", "E-value Alarm"],
    color: "#0090ff",
  },
  {
    id: "engine",
    heading: ["ENGINE", "&", "PROOF"],
    items: ["Native Engine", "Hardware RTL", "Record Chain", "Test Suite", "verify.py"],
    color: "#6e56cf",
  },
  {
    id: "docs",
    heading: ["DOCS", "&", "DECISIONS"],
    items: ["README", "DECISIONS", "DEFENCE · 100 Q&A", "STATUS", "Round 3 Report"],
    color: "#d6409f",
  },
];

export const company: { k: string; v: string; href?: string }[] = [
  { k: "PROJECT", v: "JodiCheck" },
  { k: "QUESTION", v: "Do pairs of stocks that move together keep moving together?" },
  { k: "UNIVERSE", v: "Indian listed companies · prices from Yahoo Finance (adjusted closes)" },
  { k: "PERIOD", v: "Development 2015 – late 2025 · last 252 trading days held out (now void)" },
  { k: "STATUS", v: "Research only · nothing traded with real money" },
  { k: "SOURCE", v: "github.com/RidhimaKulashriz/QUANT", href: REPO_URL },
  { k: "LICENCE", v: "MIT" },
];

export const methods = [
  { name: "Distance", before: 0.85, now: 0.46, ret: 12.5, trades: 61 },
  { name: "OU Bands", before: 0.08, now: 0.08, ret: 1.7, trades: 81 },
  { name: "PCA", before: 0.1, now: -0.11, ret: -6.9, trades: 60 },
  { name: "Engle-Granger", before: -0.26, now: -0.26, ret: -9.9, trades: 62 },
  { name: "Copula", before: 0.29, now: -0.31, ret: -7.6, trades: 60 },
  { name: "Kalman Hedge", before: -0.57, now: -0.57, ret: -19.3, trades: 58 },
];

export const costSweep = [
  { label: "1× costs", value: 12.5 },
  { label: "2× costs", value: 8.9 },
  { label: "3× costs", value: 5.2 },
];

export const stats = [
  { big: "0.46", label: "Sharpe ratio", note: "Distance method, after the hedge-sizing fix. It was 0.85 before." },
  { big: "0.37", label: "Deflated Sharpe", note: "The bar is 0.95, so the result is not confirmed." },
  { big: "p = 0.03", label: "Beats random timing", note: "Only the distance method, only at the 5% level." },
  { big: "0%", label: "Real money traded", note: "Everything is historical. Next stage: paper trading." },
];

export const failed = [
  "The “Healthy” label did not predict survival: Healthy pairs stayed linked 9.8% of the time, Broken pairs 8.8% (p = 0.79).",
  "The Bond Fragility Score did not beat the plain base rate on simulated data.",
  "The warning flag is no better than guessing that most pairs break (90.9% broke, same as all pairs).",
  "The first copula ranked prices, not returns. Out-of-range prices pinned the signal flat, so it was rebuilt.",
  "The original holdout was run once and is now void. No out-of-sample claim is made.",
];

export const limits = [
  { t: "Survivorship bias", d: "The stock list is made of companies that are large today. Failed or removed companies are missing, which flatters every result." },
  { t: "One data source", d: "Prices come from Yahoo Finance. The 8 largest daily moves were checked against news; smaller moves and price levels are not yet checked." },
  { t: "Small sample", d: "The development period has only 17 windows, so results are noisy." },
  { t: "Estimated costs", d: "Brokerage, STT, stamp duty, GST and slippage use reasonable defaults, not a particular broker's rates." },
  { t: "Not a live test", d: "Nothing has traded real money. Paper trading on live prices under a protocol fixed in advance is next." },
  { t: "Excluded stocks", d: "VEDL is excluded permanently, and TMPV because of a 40% price break. Histories are not adjusted to hide the breaks." },
];

export const surprises = [
  { n: "01", t: "One sizing bug moved Sharpe from 0.85 to 0.46.", d: "Small-looking mistakes in position sizing mattered more than the choice of signal." },
  { n: "02", t: "The copula was never good.", d: "It looked positive before the hedge fix and turned negative after the signal used returns." },
  { n: "03", t: "Headline returns would have overstated it.", d: "Two methods were positive at default costs, but only the distance method beat random timing." },
];
