"""Every word the app shows. Keep all copy here so Hindi can be added later.

Rules for this file (checked by tests):
* No buy, sell, long or short calls, and no predictions.
* Describe gaps as above or below normal, never as a trade signal.
"""

from __future__ import annotations

DISCLAIMER = "Education only. Not investment advice."

APP_TITLE = "JodiCheck"
APP_SUBTITLE = "Is this pair of NSE stocks still a pair?"

NAV = {
    "check": "Check a pair",
    "screener": "Screener",
    "backtest": "Backtest report",
    "luck": "Is it luck?",
    "broken": "Pairs that broke",
    "verify": "Verify the record",
    "how": "How it works",
}

DATA_NOTE = (
    "Prices are daily adjusted closes. Only prices up to 30 days before today are shown. "
    "The stock list is today's list, so the results carry survivorship bias: stocks that "
    "were removed from the market are missing, which makes past pairs look steadier than they were."
)

CHECK_INTRO = "Pick two stocks from the same sector. The page tests whether their prices have stayed linked."
CHECK_SECTOR = "Sector"
CHECK_X = "First stock"
CHECK_Y = "Second stock"
CHECK_NO_DATA = "Not enough shared history for this pair."
CHECK_HEALTH = "Health label"
CHECK_POINTS_HEADING = "How the label is scored"
CHECK_GAP_TITLE = "Gap between the two stocks, in standard deviations from its average"
CHECK_GAP_X = "Date"
CHECK_GAP_Y = "Gap (standard deviations)"
CHECK_GAP_NOTE = (
    "The gap is above normal when it sits above +2 and below normal when it sits below -2. "
    "This describes past prices. It says nothing about what happens next."
)
CHECK_METRICS = {
    "coint_p": "Engle-Granger p-value",
    "half_life_days": "Half-life (trading days)",
    "hedge_now": "Hedge ratio, now",
    "hedge_2y_ago": "Hedge ratio, two years ago",
    "gap_z_latest": "Latest gap (standard deviations)",
}

SCREENER_INTRO = "Every pair inside one sector, scored on the latest 252 allowed days."
SCREENER_COLS = {
    "pair": "Pair",
    "label": "Health label",
    "points": "Points (of 4)",
    "coint_p": "Engle-Granger p-value",
    "half_life_days": "Half-life (trading days)",
}

BACKTEST_INTRO = (
    "Six methods, the same stocks, periods and costs. Walk-forward: 504 training days, "
    "then 126 test days, rolled forward by 126. Results are on development data unless marked holdout."
)
BACKTEST_TABLE_COLS = {
    "method": "Method",
    "return_ann": "Return, annual (%)",
    "vol_ann": "Volatility, annual (%)",
    "sharpe": "Sharpe ratio",
    "sortino": "Sortino ratio",
    "max_drawdown": "Max drawdown (%)",
    "n_trades": "Trades",
    "avg_holding_days": "Average holding (trading days)",
    "turnover_ann": "Turnover, annual (x capital)",
    "beta_nifty": "Beta to Nifty 50",
}
BACKTEST_SWEEP_TITLE = "Total return against cost level, development period"
BACKTEST_SWEEP_X = "Cost level (1 = default costs)"
BACKTEST_SWEEP_Y = "Total return (%)"
BACKTEST_BREAKEVEN = (
    "Break-even cost: the cost level at which the total return reaches zero. "
    "Below 1 means the default costs already erase the edge."
)
BACKTEST_CAPACITY = (
    "Capacity is not estimated here. Lot sizes are not set in this build, and share prices "
    "stand in for futures, so any capacity figure would be a guess."
)
FUTURES_NOTE = (
    "Share prices stand in for futures. Basis and rollover are ignored. "
    "Lot sizes are left blank: fill them from NSE before using any cost figure."
)

LUCK_INTRO = "Tests of whether the development results could be luck. The holdout is shown once, at the end."
LUCK_CI = "Sharpe ratio, 95% confidence range (block bootstrap)"
LUCK_DSR = "Deflated Sharpe probability (corrected for trials tried)"
LUCK_TIMING = "Random-timing p-value (lower means timing matters)"
LUCK_SPA = "Hansen SPA p-value: does any method beat the distance baseline?"
LUCK_PBO = "Probability of backtest overfitting (CSCV)"
LUCK_HOLDOUT = "Holdout: last 252 days, run once"
LUCK_HOLDOUT_VOID = (
    "The holdout result is void. The first run used code with a pair-selection bug and two lookahead bugs, "
    "so no holdout number is reported as a finding. See results/holdout_void_note.json. "
    "A clean holdout needs new data after the code is frozen."
)
LUCK_HOLDOUT_NOTE = (
    "Beta and holding days were not recorded in the locked holdout run. They are blank in the table below."
)

BROKEN_INTRO = (
    "Does a Healthy label predict a lasting link better than a Broken label? "
    "Each pair was checked every 63 days on development data, and again 126 days later."
)
BROKEN_RATE_TITLE = "Share of pairs still cointegrated 126 days later, by label"
BROKEN_RATE_X = "Health label"
BROKEN_RATE_Y = "Share still cointegrated (%)"
BROKEN_WARN = "Warnings: how often a non-Healthy label was followed by a break, and how early."

VERIFY_INTRO = (
    "Each weekday a record is sealed: a hash of the day's data and signals is published, "
    "and an encrypted copy is kept. After 31 days the plain record is published. "
    "Anyone can recompute the hashes with verify.py."
)
VERIFY_OK = "All records check out."
VERIFY_FAIL = "At least one record fails. The chain has been changed or a copy is missing."
VERIFY_EMPTY = "No records yet."

HOW_SECTIONS = [
    ("What this app asks", "Whether two stocks from the same sector have moved together steadily enough that the gap between them looks pulled back to a normal level."),
    ("Cointegration", "Two prices can each wander, yet a fixed mix of them stays near a steady level. Engle-Granger tests that. A p-value below 0.05 means the test found such a link."),
    ("Half-life", "How many trading days the gap takes to close half the way back to its average. We keep pairs with a half-life of 2 to 40 days."),
    ("Hedge ratio", "How many shares of the second stock match one share of the first, so the mix stays level."),
    ("Z-score", "The gap minus its recent average, divided by its recent standard deviation. Above +2 or below -2 is unusual for that pair."),
    ("Health label", "Four checks, one point each. 4 is Healthy, 2 to 3 is Weakening, 0 to 1 is Broken."),
    ("Walk-forward", "Train on 504 days, test on the next 126, roll forward 126. No test day is used to choose anything."),
    ("Costs", "Brokerage, exchange charges, stamp duty, GST, STT, slippage and market impact are all in config.yaml, and you can edit them."),
    ("Break-even cost", "The cost level at which the net return reaches zero."),
    ("Bootstrap", "Resamples the daily returns in blocks, to see how uncertain a Sharpe ratio is."),
    ("Deflated Sharpe", "Adjusts the Sharpe ratio for how many settings were tried."),
    ("Random timing", "Shifts each position to random days and checks whether the real timing is better."),
    ("SPA test", "Hansen's test: does the best method beat the simple baseline, after allowing for the search?"),
    ("PBO", "Probability of backtest overfitting: how often the best in-sample method ranks in the bottom half out of sample."),
    ("Holdout", "The last 252 days. Run once. The result is locked in results/holdout_locked.json."),
    ("Survivorship bias", "Using today's stock list means delisted or merged stocks are missing, so past results look better than they were."),
]

GLOSSARY = {
    "Cointegration": "Two prices move together over time, even if each one wanders.",
    "Engle-Granger test": "A test for cointegration between two series.",
    "Half-life": "Trading days for a gap to close half way back to its average.",
    "Hedge ratio": "Shares of the second stock per share of the first.",
    "Z-score": "How many standard deviations a value sits from its recent average.",
    "Sharpe ratio": "Average return per unit of volatility, annualised.",
    "Sortino ratio": "Like Sharpe, but counts only downside volatility.",
    "Max drawdown": "Largest fall from a peak to a later low.",
    "Beta": "How much a series moved with the Nifty 50 on the same days.",
    "Value at Risk": "A loss that is exceeded only on the worst 5% of days.",
    "Expected Shortfall": "The average loss on the worst 5% of days.",
    "Break-even cost": "The cost level at which the net return reaches zero.",
    "Walk-forward": "Testing on days that come after the days used to fit.",
    "Lookahead bias": "Using information that was not available on the day.",
    "Survivorship bias": "Leaving out stocks that disappeared, which flatters results.",
}

FOOTER = DISCLAIMER
