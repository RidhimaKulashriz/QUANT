"""Stationarity tests (ADF and KPSS).

Used to confirm each log price is non-stationary while its daily change is
stationary -- a prerequisite before testing for cointegration.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass


@dataclass
class StationarityResult:
    adf_stat: float
    adf_p: float
    kpss_stat: float
    kpss_p: float


def adf_pvalue(series) -> tuple[float, float]:
    from statsmodels.tsa.stattools import adfuller

    if len(series) < 20:
        return (float("nan"), float("nan"))
    res = adfuller(series.dropna(), autolag="AIC")
    return float(res[0]), float(res[1])


def kpss_pvalue(series, regression: str = "c") -> tuple[float, float]:
    from statsmodels.tsa.stattools import kpss as _kpss

    if len(series) < 20:
        return (float("nan"), float("nan"))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # statsmodels warns when p is out of its table
            res = _kpss(series.dropna(), regression=regression, nlags="auto")
        return float(res[0]), float(res[1])
    except Exception:
        return (float("nan"), float("nan"))


def test_stationarity(log_price) -> StationarityResult:
    adf_s, adf_p = adf_pvalue(log_price)
    # KPSS on the daily change (which should be stationary -> high p).
    kpss_s, kpss_p = kpss_pvalue(log_price.diff().dropna())
    return StationarityResult(adf_s, adf_p, kpss_s, kpss_p)


def is_valid_logprice(log_price, adf_p_max: float = 0.05, kpss_p_min: float = 0.05) -> bool:
    """Log price non-stationary (ADF p > adf_p_max) and its change stationary
    (KPSS p > kpss_p_min)."""
    r = test_stationarity(log_price)
    return (r.adf_p > adf_p_max) and (r.kpss_p > kpss_p_min)
