"""JodiCheck Streamlit app. Run with:  streamlit run src/jodicheck/app/main.py

Seven pages. All words come from text.py. All prices come through
data_access.load_visible_panel, which drops anything newer than 30 days.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..health import health_label
from ..safety import DISCLAIMER
from ..stats.cointegration import engle_granger
from . import text as T
from .data_access import load_visible_panel, sector_members
from .guards import assert_chart_safe

ACCENT = "#1f6feb"          # the one accent colour
GRID = "#d0d7de"
RESULTS = Path("results")
RECORD = Path(os.environ.get("JODICHECK_RECORD_DIR", "record_chain"))


def _layout(fig: go.Figure, x_title: str, y_title: str) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=360, margin=dict(l=50, r=10, t=30, b=50),
        font=dict(family="system-ui, sans-serif", size=13),
        xaxis=dict(title=x_title, gridcolor=GRID), yaxis=dict(title=y_title, gridcolor=GRID),
        showlegend=False,
    )
    return fig


def _load_json(name: str):
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else None


def _pct(x) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{100 * x:.2f}"


def _num(x, nd=3) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


# ---------------------------------------------------------------- pages
def page_check() -> None:
    st.header(T.NAV["check"])
    st.write(T.CHECK_INTRO)
    members = sector_members()
    sector = st.selectbox(T.CHECK_SECTOR, sorted(members))
    names = members[sector]
    c1, c2 = st.columns(2)
    x = c1.selectbox(T.CHECK_X, names, index=0)
    y = c2.selectbox(T.CHECK_Y, names, index=min(1, len(names) - 1))
    if x == y:
        st.info("Pick two different stocks.")
        return
    panel = load_visible_panel()
    assert_chart_safe(panel)
    pair = panel[[x, y]].dropna()
    if len(pair) < 504:
        st.warning(T.CHECK_NO_DATA)
        return
    lx, ly = np.log(pair[x]), np.log(pair[y])
    res = health_label(pair[x], pair[y])
    st.subheader(f"{T.CHECK_HEALTH}: {res.label} ({res.points} of 4)")
    st.write(T.CHECK_POINTS_HEADING)
    for k in ["coint", "halflife", "hedge", "gap"]:
        st.write(f"- {res.explanations[k]}")
    st.write("**Numbers**")
    rows = [{"Measure": label, "Value": _num(res.detail[key])} for key, label in T.CHECK_METRICS.items()]
    st.table(pd.DataFrame(rows).set_index("Measure"))
    eg = engle_granger(ly, lx)
    gap = eg.spread
    z = (gap - gap.rolling(252, min_periods=126).mean()) / gap.rolling(252, min_periods=126).std()
    fig = go.Figure(go.Scatter(x=z.index, y=z.values, mode="lines", line=dict(color=ACCENT, width=1.5)))
    for level in (2, -2):
        fig.add_hline(y=level, line=dict(color=GRID, dash="dot"))
    fig = _layout(fig, T.CHECK_GAP_X, T.CHECK_GAP_Y)
    fig.update_layout(title=T.CHECK_GAP_TITLE, title_font_size=14)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(T.CHECK_GAP_NOTE)
    with st.expander("Log prices (for reference)"):
        f2 = go.Figure()
        f2.add_trace(go.Scatter(x=lx.index, y=lx.values, name=x, line=dict(color=ACCENT)))
        f2.add_trace(go.Scatter(x=ly.index, y=ly.values, name=y, line=dict(color="#57606a")))
        f2 = _layout(f2, T.CHECK_GAP_X, "Log price")
        f2.update_layout(showlegend=True)
        st.plotly_chart(f2, use_container_width=True)


def page_screener() -> None:
    st.header(T.NAV["screener"])
    st.write(T.SCREENER_INTRO)
    members = sector_members()
    sector = st.selectbox(T.CHECK_SECTOR, sorted(members), key="scr_sector")
    panel = load_visible_panel()
    assert_chart_safe(panel)
    names = members[sector]
    rows = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            pr = panel[[names[i], names[j]]].dropna()
            if len(pr) < 504:
                continue
            res = health_label(pr[names[i]], pr[names[j]])
            rows.append({T.SCREENER_COLS["pair"]: f"{names[i]} / {names[j]}",
                         T.SCREENER_COLS["label"]: res.label,
                         T.SCREENER_COLS["points"]: res.points,
                         T.SCREENER_COLS["coint_p"]: round(res.detail["coint_p"], 4),
                         T.SCREENER_COLS["half_life_days"]: round(res.detail["half_life_days"], 1)})
    if not rows:
        st.info(T.CHECK_NO_DATA)
        return
    df = pd.DataFrame(rows).sort_values([T.SCREENER_COLS["points"], T.SCREENER_COLS["coint_p"]],
                                        ascending=[False, True])
    st.dataframe(df, hide_index=True, use_container_width=True)


def page_backtest() -> None:
    st.header(T.NAV["backtest"])
    st.write(T.BACKTEST_INTRO)
    study = _load_json("study.json")
    if study is None:
        st.info("No study results yet. Run: python -m jodicheck.study")
        return
    rows = []
    for name, s in study["dev_summary"].items():
        rows.append({T.BACKTEST_TABLE_COLS["method"]: name,
                     T.BACKTEST_TABLE_COLS["return_ann"]: round(100 * s["return_ann"], 2),
                     T.BACKTEST_TABLE_COLS["vol_ann"]: round(100 * s["vol_ann"], 2),
                     T.BACKTEST_TABLE_COLS["sharpe"]: round(s["sharpe"], 3),
                     T.BACKTEST_TABLE_COLS["sortino"]: round(s["sortino"], 3),
                     T.BACKTEST_TABLE_COLS["max_drawdown"]: round(100 * s["max_drawdown"], 2),
                     T.BACKTEST_TABLE_COLS["n_trades"]: s["n_trades"],
                     T.BACKTEST_TABLE_COLS["avg_holding_days"]: round(s["avg_holding_days"], 1) if np.isfinite(s["avg_holding_days"]) else None,
                     T.BACKTEST_TABLE_COLS["turnover_ann"]: round(s["turnover_ann"], 2) if np.isfinite(s["turnover_ann"]) else None,
                     T.BACKTEST_TABLE_COLS["beta_nifty"]: round(s["beta_nifty"], 3) if np.isfinite(s["beta_nifty"]) else None})
    st.subheader("Development period, after default costs")
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.subheader("Cost sensitivity")
    fig = go.Figure()
    mults = ["0.0", "1.0", "2.0", "3.0"]
    for name, sw in study["cost_sweep"].items():
        fig.add_trace(go.Scatter(x=[float(m) for m in mults], y=[100 * sw[m] for m in mults],
                                 mode="lines+markers", name=name,
                                 line=dict(color=ACCENT if name == "distance" else "#8c959f")))
    fig = _layout(fig, T.BACKTEST_SWEEP_X, T.BACKTEST_SWEEP_Y)
    fig.update_layout(title=T.BACKTEST_SWEEP_TITLE, title_font_size=14, showlegend=True, height=400)
    st.plotly_chart(fig, use_container_width=True)
    st.write(T.BACKTEST_BREAKEVEN)
    st.write(T.FUTURES_NOTE)
    st.caption(T.BACKTEST_CAPACITY)
    st.subheader("Grid of settings for Engle-Granger (display only, not used to choose)")
    grid = pd.DataFrame(
        [{"Entry z": k.split(",")[0].split("=")[1], "Stop z": k.split(",")[1].split("=")[1], "Sharpe": round(v, 3)}
         for k, v in study["eg_grid_sharpe"].items()])
    st.dataframe(grid, hide_index=True, use_container_width=True)


def page_luck() -> None:
    st.header(T.NAV["luck"])
    st.write(T.LUCK_INTRO)
    study = _load_json("study.json")
    if study is None:
        st.info("No study results yet.")
        return
    rows = []
    for name, lk in study["luck"].items():
        rows.append({"Method": name,
                     T.LUCK_CI: f"{lk['bootstrap']['ci_low_ann']:.2f} to {lk['bootstrap']['ci_high_ann']:.2f}",
                     T.LUCK_DSR: round(lk["deflated_sharpe"]["dsr_probability"], 3),
                     T.LUCK_TIMING: round(lk["random_timing"]["p_value"], 4)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    spa = study["spa_vs_distance"]
    st.write(f"**{T.LUCK_SPA}** p = {spa['p_value']:.3f}")
    st.write(f"**{T.LUCK_PBO}** = {study['pbo']['pbo']:.2f} over {study['pbo']['n_combinations']} splits")
    st.write(f"Trials logged: {study['n_trials_logged']}. Each one counts in the Deflated Sharpe.")
    st.subheader(T.LUCK_HOLDOUT)
    hold = study.get("holdout", {})
    if hold.get("status") == "void":
        st.warning(T.LUCK_HOLDOUT_VOID)
        return
    st.caption(T.LUCK_HOLDOUT_NOTE)
    if hold.get("methods"):
        st.write(f"Period: {hold['period'][0]} to {hold['period'][1]}")
        hrows = []
        for name, h in hold["methods"].items():
            s = h["summary"]
            hrows.append({"Method": name, "Net return (%)": round(100 * h["net_return"], 2),
                          "Sharpe": round(s["sharpe"], 3), "Max drawdown (%)": round(100 * s["max_drawdown"], 2),
                          "Trades": s["n_trades"]})
        st.dataframe(pd.DataFrame(hrows), hide_index=True, use_container_width=True)


def page_broken() -> None:
    st.header(T.NAV["broken"])
    st.write(T.BROKEN_INTRO)
    ht = _load_json("health_test.json")
    if ht is None or "stay_rate_by_label" not in ht:
        st.info("No health-label test yet. Run: python -m jodicheck.health_test")
        return
    rates = ht["stay_rate_by_label"]
    labels = [k for k in ["Healthy", "Weakening", "Broken"] if k in rates]
    fig = go.Figure(go.Bar(x=labels, y=[100 * rates[k]["rate"] for k in labels], marker_color=ACCENT))
    fig = _layout(fig, T.BROKEN_RATE_X, T.BROKEN_RATE_Y)
    fig.update_layout(title=T.BROKEN_RATE_TITLE, title_font_size=14)
    st.plotly_chart(fig, use_container_width=True)
    st.write(" | ".join(f"{k}: {100 * rates[k]['rate']:.1f}% of {rates[k]['n']} cases" for k in labels))
    if "healthy_minus_broken" in ht:
        d = ht["healthy_minus_broken"]
        st.write(f"Healthy minus Broken: {100 * d['difference']:.1f} points, "
                 f"two-sided p = {d['p_value_two_sided']:.3f}.")
    st.subheader(T.BROKEN_WARN)
    w = ht["warning"]
    st.table(pd.DataFrame([
        {"Measure": "Share of warnings that were followed by a break (precision)", "Value": _pct(w["precision_break_given_warning"])},
        {"Measure": "Share of breaks that were warned about (recall)", "Value": _pct(w["recall_warning_given_break"])},
        {"Measure": "Median first failing check among true warnings (days)", "Value": _num(w["median_first_fail_day_among_true_warnings"], 0)},
        {"Measure": "Warnings", "Value": str(w["warnings"])},
    ]).set_index("Measure"))
    st.caption(
        "The label is judged on whether the pair stayed cointegrated over the next 126 days. "
        "A pair can break and recover, so this is a rough test."
    )


def page_verify() -> None:
    st.header(T.NAV["verify"])
    st.write(T.VERIFY_INTRO)
    from ..record.sealed import chain_status, read_chain
    status = chain_status(RECORD, key=None)
    if status["head_problems"]:
        st.error("Head check failed: " + "; ".join(status["head_problems"]) +
                 ". The public chain does not match its head anchor, so records may have been removed.")
    chain = read_chain(RECORD)
    if not chain:
        if not status["head_problems"]:
            st.info(T.VERIFY_EMPTY)
        return
    res = status["records"]
    ok = status["ok"]
    st.write(T.VERIFY_OK if ok else T.VERIFY_FAIL)
    st.dataframe(pd.DataFrame([
        {"Date": line["date"], "Rule version": line["rule_version"],
         "Record hash (SHA-256)": line["record_sha256"][:16] + "...",
         "Check": "ok" if r["ok"] else "; ".join(r["problems"])}
        for line, r in zip(chain, res, strict=True)]), hide_index=True, use_container_width=True)
    st.caption("This page checks links and the encrypted copies without the key. verify.py can also decrypt.")


def page_how() -> None:
    st.header(T.NAV["how"])
    for head, body in T.HOW_SECTIONS:
        st.subheader(head)
        st.write(body)
    st.subheader("Glossary")
    st.table(pd.DataFrame([{"Term": k, "Meaning": v} for k, v in T.GLOSSARY.items()]).set_index("Term"))
    st.subheader("Data")
    st.write(T.DATA_NOTE)


PAGES = {
    T.NAV["check"]: page_check,
    T.NAV["screener"]: page_screener,
    T.NAV["backtest"]: page_backtest,
    T.NAV["luck"]: page_luck,
    T.NAV["broken"]: page_broken,
    T.NAV["verify"]: page_verify,
    T.NAV["how"]: page_how,
}


def main() -> None:
    st.set_page_config(page_title=T.APP_TITLE, layout="centered", initial_sidebar_state="collapsed")
    st.markdown(
        "<style>body { font-family: system-ui, sans-serif; }"
        "h1, h2, h3 { color: #24292f; font-weight: 600; }</style>",
        unsafe_allow_html=True,
    )
    st.title(T.APP_TITLE)
    st.write(T.APP_SUBTITLE)
    st.caption(DISCLAIMER)
    pages = [st.Page(fn, title=title, url_path=title.lower().replace(" ", "-").replace("?", ""))
             for title, fn in PAGES.items()]
    nav = st.navigation(pages)
    nav.run()
    st.divider()
    st.caption(DISCLAIMER)




if __name__ == "__main__":
    main()
