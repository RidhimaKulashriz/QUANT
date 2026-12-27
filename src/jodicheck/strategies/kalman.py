"""Causal Kalman-filter hedge ratio.

The hedge ratio is not fixed; it is tracked online with a linear Kalman filter
whose process and measurement noise (Q and R) are estimated by EM on the
TRAINING data only. The filter is strictly causal: at day t it uses only data
up to t, so there is no lookahead.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import PairStrategy, StrategyResult


class _KalmanHedge:
    """2-state linear KF: theta = [hedge, intercept], y_t = hedge*x_t + intercept + v."""

    def __init__(self, q: float = 1e-4, r: float = 1e-2) -> None:
        self.Q = np.eye(2) * q
        self.R = np.array([[r]])
        self.x = np.array([[1.0], [0.0]])   # [hedge, intercept]
        self.P = np.eye(2) * 1.0

    def _observe(self, y, x):
        H = np.array([[x, 1.0]])
        return y, H

    def step(self, y, x):
        # Predict
        x_pred = self.x
        P_pred = self.P + self.Q
        # Update
        H = np.array([[x, 1.0]])
        yhat = H @ x_pred
        S = H @ P_pred @ H.T + self.R
        K = P_pred @ H.T @ np.linalg.inv(S)
        self.x = x_pred + K @ (np.array([[y]]) - yhat)
        self.P = (np.eye(2) - K @ H) @ P_pred
        return float(self.x[0, 0]), float(self.x[1, 0])

    def em_train(self, xs, ys, n_iter: int = 10):
        """Estimate Q and R by EM (filter + RTS smoother) on training data."""
        T = len(xs)
        # initial guesses from OLS residuals
        beta, *_ = np.linalg.lstsq(
            np.vstack([xs, np.ones_like(xs)]).T, ys, rcond=None
        )
        resid = ys - (beta[0] * xs + beta[1])
        self.R = np.array([[float(np.var(resid)) + 1e-8]])
        self.Q = np.eye(2) * 1e-5
        self.x = np.array([[beta[0]], [beta[1]]])
        self.P = np.eye(2) * 1.0
        for _ in range(n_iter):
            # ---- E-step: filter then smoother ----
            xf, Pf, xp, Pp, innov, S = self._filter(xs, ys)
            xs_sm, Ps_sm, Pcross = self._smooth(xf, Pf, xp, Pp)
            # ---- M-step ----
            # R
            r_num = 0.0
            for t in range(T):
                H = np.array([[xs[t], 1.0]])
                # float() keeps r_num a scalar; a 1x1 array here made R 4-D.
                resid_t = float(ys[t] - (H @ xs_sm[t])[0, 0])
                r_num += resid_t ** 2 + float((H @ Ps_sm[t] @ H.T)[0, 0])
            self.R = np.array([[float(r_num) / T + 1e-8]])
            # Q
            q_num = np.zeros((2, 2))
            for t in range(1, T):
                d = xs_sm[t] - xs_sm[t - 1]
                q_num += d @ d.T + Ps_sm[t] + Ps_sm[t - 1] - Pcross[t] - Pcross[t].T
            q = q_num / (T - 1)
            # EM can return a non-PSD estimate on short samples. A covariance
            # must be symmetric with non-negative eigenvalues, so project it.
            q = (q + q.T) / 2.0
            vals, vecs = np.linalg.eigh(q)
            self.Q = vecs @ np.diag(np.clip(vals, 1e-10, None)) @ vecs.T
        # Keep the filtered state at the end of training, so the test window continues it.
        # Before this fix the filter kept the OLS starting values.
        xf, Pf, _, _, _, _ = self._filter(xs, ys)
        self.x = xf[-1].copy()
        self.P = Pf[-1].copy()
        return self

    def _filter(self, xs, ys):
        T = len(xs)
        xf = np.zeros((T, 2, 1))
        Pf = np.zeros((T, 2, 2))
        xp = np.zeros((T, 2, 1))
        Pp = np.zeros((T, 2, 2))
        innov = np.zeros(T)
        S = np.zeros(T)
        x = self.x.copy()
        P = self.P.copy()
        for t in range(T):
            # predict
            xp[t] = x
            Pp[t] = P + self.Q
            H = np.array([[xs[t], 1.0]])
            yhat = H @ xp[t]
            St = H @ Pp[t] @ H.T + self.R
            K = Pp[t] @ H.T @ np.linalg.inv(St)
            x = xp[t] + K @ (np.array([[ys[t]]]) - yhat)
            P = (np.eye(2) - K @ H) @ Pp[t]
            xf[t] = x
            Pf[t] = P
            innov[t] = ys[t] - float(yhat)
            S[t] = float(St)
        return xf, Pf, xp, Pp, innov, S

    def _smooth(self, xf, Pf, xp, Pp):
        T = len(xf)
        xs = np.zeros_like(xf)
        Ps = np.zeros_like(Pf)
        Pcross = np.zeros_like(Pf)  # E[(x_t - mx_t)(x_{t-1} - mx_{t-1})^T]
        xs[-1] = xf[-1]
        Ps[-1] = Pf[-1]
        for t in range(T - 2, -1, -1):
            Pp_inv = np.linalg.inv(Pp[t + 1])
            C = Pf[t] @ Pp_inv
            xs[t] = xf[t] + C @ (xs[t + 1] - xp[t + 1])
            Ps[t] = Pf[t] + C @ (Ps[t + 1] - Pp[t + 1]) @ C.T
            # Lag-one smoothed covariance: Cov(x_{t+1}, x_t | all data) = Ps[t+1] @ C_t^T.
            Pcross[t + 1] = Ps[t + 1] @ C.T
        return xs, Ps, Pcross


class KalmanMethod(PairStrategy):
    name = "kalman"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> KalmanMethod:
        xs = train_x.astype(float).values
        ys = train_y.astype(float).values
        self._kf = _KalmanHedge()
        self._kf.em_train(xs, ys, n_iter=10)
        self._last_x = self._kf.x.copy()
        self._last_P = self._kf.P.copy()
        return self

    def generate(
        self,
        train_x: pd.Series,
        train_y: pd.Series,
        test_x: pd.Series,
        test_y: pd.Series,
        z_window: int = 30,
        cost_fraction: float = 0.0,
        **kwargs: object,
    ) -> StrategyResult:
        # Continue the filter from the training end state (causal).
        self._kf.x = self._last_x.copy()
        self._kf.P = self._last_P.copy()
        xs = test_x.astype(float).values
        ys = test_y.astype(float).values
        hedges = np.empty(len(xs))
        intercepts = np.empty(len(xs))
        spreads = np.empty(len(xs))
        for t in range(len(xs)):
            h, b = self._kf.step(ys[t], xs[t])
            hedges[t] = h
            intercepts[t] = b
            spreads[t] = ys[t] - (h * xs[t] + b)
        idx = test_x.index
        return StrategyResult(
            name=self.name,
            spread=pd.Series(spreads, index=idx),
            hedge=pd.Series(hedges, index=idx),
            meta={"z_window": z_window},
            fit_info={"final_hedge": float(hedges[-1])},
        )
