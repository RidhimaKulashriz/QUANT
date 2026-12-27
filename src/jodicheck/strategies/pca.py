"""PCA residual statistical arbitrage (Avellaneda and Lee, 2008/2010).

Within a sector, most movement is common (a few principal components). We strip
those out and trade the *idiosyncratic* residual of one stock against another.
The signal is the z-scored residual spread, hedged by an OLS fit on residuals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import PairStrategy, StrategyResult


def _fit_pca(returns: pd.DataFrame, n_components: int) -> tuple[np.ndarray, np.ndarray]:
    """Mean and top-k loadings, estimated on the given (training) returns only."""
    r = returns.dropna().values
    mu = r.mean(axis=0, keepdims=True)
    _, _, vt = np.linalg.svd(r - mu, full_matrices=False)
    k = max(1, min(n_components, vt.shape[0], r.shape[1] - 1))
    return mu, vt[:k].T                       # loadings: columns are components


def _residuals(returns: pd.DataFrame, mu: np.ndarray, loadings: np.ndarray) -> pd.DataFrame:
    """Strip the fitted factors from any returns, using the FIXED training loadings.

    Projecting test returns onto training loadings keeps future days out of the
    factors. Re-running PCA on the test window would leak the future.
    """
    c = returns.values - mu
    resid = c - (c @ loadings) @ loadings.T
    return pd.DataFrame(resid, index=returns.index, columns=returns.columns)


class PCAMethod(PairStrategy):
    name = "pca"

    def __init__(self, n_components: int = 3) -> None:
        self.n_components = n_components

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> PCAMethod:
        # PCA needs the whole basket; provided via kwargs at generate time.
        self._ready = False
        return self

    def generate(
        self,
        train_x: pd.Series,
        train_y: pd.Series,
        test_x: pd.Series,
        test_y: pd.Series,
        z_window: int = 30,
        cost_fraction: float = 0.0,
        panel_train: pd.DataFrame | None = None,
        panel_test: pd.DataFrame | None = None,
        **kwargs: object,
    ) -> StrategyResult:
        if panel_train is None or panel_test is None:
            # No basket available: fall back to the pair residuals only.
            panel_train = pd.DataFrame({"x": train_x, "y": train_y})
            panel_test = pd.DataFrame({"x": test_x, "y": test_y})
        rt = panel_train.pct_change().dropna()
        mu, load = _fit_pca(rt, self.n_components)
        res_tr = _residuals(rt, mu, load)
        # Hedge from training residuals, as an OLS of y on x.
        rx, ry = res_tr[train_x.name], res_tr[train_y.name]
        beta, *_ = np.linalg.lstsq(
            np.vstack([rx.values, np.ones_like(rx.values)]).T, ry.values, rcond=None,
        )
        beta_returns = float(beta[0])       # a return beta: dimensionless
        # Price-unit hedge for the position: h * x_last == beta * y_last (equal dollars
        # scaled by beta), using only the last training close.
        hedge = beta_returns * float(train_y.iloc[-1] / train_x.iloc[-1])
        # Test-window residuals use the training fit. The spread is the CUMULATED
        # residual (a price-like path), started from the end of training, because
        # z-scores of single-day residuals would not mean-revert.
        rs = panel_test.pct_change().dropna()
        res_te = _residuals(rs, mu, load)
        daily = res_te[test_y.name] - hedge * res_te[test_x.name]
        train_cum = float((res_tr[train_y.name] - hedge * res_tr[train_x.name]).sum())
        spread = (train_cum + daily.cumsum()).reindex(test_x.index)
        spread = spread.ffill()
        return StrategyResult(
            name=self.name,
            spread=spread,
            hedge=hedge,
            meta={"z_window": z_window},
            fit_info={"hedge": hedge, "beta_returns": beta_returns, "components": self.n_components},
        )
