"""Two-state Gaussian HMM regime filter.

The public-safety rule is strict: we use *filtered* probabilities (the belief
at time t given data up to t), never *smoothed* probabilities (which leak
future data). A pairs strategy must not peek ahead.

After fitting, the two states are sorted by variance so state index 1 is
always the higher-variance ("stress") regime. ``filtered_probabilities`` returns
P(stress) at each time.
"""

from __future__ import annotations

import numpy as np


class HMMRegimeFilter:
    def __init__(self, n_states: int = 2, n_iter: int = 30, seed: int = 0) -> None:
        self.n_states = n_states
        self.n_iter = n_iter
        self.seed = seed
        self.means_: np.ndarray | None = None
        self.vars_: np.ndarray | None = None
        self.transmat_: np.ndarray | None = None
        self.startprob_: np.ndarray | None = None

    def _emission_logpdf(self, x: np.ndarray) -> np.ndarray:
        """(T, K) log-Gaussian densities for each state."""
        x = x.reshape(-1, 1)
        means = self.means_.reshape(1, -1)
        vars_ = self.vars_.reshape(1, -1)
        logp = -0.5 * (np.log(2 * np.pi * vars_) + (x - means) ** 2 / vars_)
        return logp

    def _forward(self, logB: np.ndarray):
        """Scaling forward pass. Returns log-state probs (logsumexp = 0) and
        the per-step scaling terms whose sum is the log-likelihood."""
        T = logB.shape[0]
        K = self.n_states
        log_alpha = np.zeros((T, K))
        logA = np.log(self.transmat_)  # logA[i, j] = P(j | i)
        c = np.zeros(T)
        for t in range(T):
            if t == 0:
                log_a = np.log(self.startprob_) + logB[t]
            else:
                # alpha_t[j] = sum_i alpha_{t-1}[i] * A[i, j] * B_t[j]
                fwd = log_alpha[t - 1][:, None] + logA  # (K,K): [i, j]
                log_a = np.logaddexp.reduce(fwd, axis=0) + logB[t]
            m = log_a.max()
            s = np.log(np.exp(log_a - m).sum())
            log_alpha[t] = log_a - m - s
            c[t] = m + s
        return log_alpha, c

    def fit(self, series: np.ndarray) -> HMMRegimeFilter:
        x = np.asarray(series, dtype=float)
        x = x[~np.isnan(x)].reshape(-1, 1)
        T = len(x)
        K = self.n_states
        # Init by quantile split.
        q = np.quantile(x.ravel(), [0.33, 0.66])
        means = np.array([x.ravel()[x.ravel() < q[0]].mean(),
                          x.ravel()[x.ravel() > q[1]].mean()])
        means = np.nan_to_num(means, nan=float(x.mean()))
        vars_ = np.array([x.ravel()[: T // 2].var(), x.ravel()[T // 2:].var()]) + 1e-6
        transmat = np.array([[0.95, 0.05], [0.05, 0.95]])
        startprob = np.array([0.5, 0.5])
        # The E-step reads the current parameters from self, so store them first.
        self.means_, self.vars_ = means, vars_
        self.transmat_, self.startprob_ = transmat, startprob
        for _ in range(self.n_iter):
            # --- E-step: forward-backward ---
            logB = self._emission_logpdf(x.ravel())
            log_alpha, _ = self._forward(logB)
            # backward
            log_beta = np.zeros((T, K))
            for t in range(T - 2, -1, -1):
                log_b = logB[t + 1] + log_beta[t + 1]
                for i in range(K):
                    log_beta[t, i] = np.logaddexp.reduce(
                        np.log(transmat[i]) + log_b[i]
                    )
            # gamma (state posteriors at t)
            log_gamma = log_alpha + log_beta
            log_gamma -= log_gamma.max(axis=1, keepdims=True)
            gamma = np.exp(log_gamma)
            gamma /= gamma.sum(axis=1, keepdims=True)
            # xi (transition posteriors)
            xi = np.zeros((T - 1, K, K))
            for t in range(T - 1):
                for i in range(K):
                    for j in range(K):
                        xi[t, i, j] = (
                            log_alpha[t, i]
                            + np.log(transmat[i, j])
                            + logB[t + 1, j]
                            + log_beta[t + 1, j]
                        )
            xi = np.exp(xi - xi.max())
            xi /= xi.sum() + 1e-300
            # --- M-step ---
            startprob = gamma[0]
            for i in range(K):
                denom = gamma[:, i].sum()
                means[i] = (gamma[:, i] * x.ravel()).sum() / (denom + 1e-300)
                vars_[i] = (gamma[:, i] * (x.ravel() - means[i]) ** 2).sum() / (denom + 1e-300)
                for j in range(K):
                    transmat[i, j] = xi[:, i, j].sum() / (denom + 1e-300)
            vars_ = np.maximum(vars_, 1e-6)
            # Keep probabilities away from exact zero so the logs stay finite.
            transmat = np.maximum(transmat, 1e-12)
            transmat = transmat / transmat.sum(axis=1, keepdims=True)
            startprob = np.maximum(startprob, 1e-12)
            startprob = startprob / startprob.sum()
            self.means_, self.vars_ = means, vars_
            self.transmat_, self.startprob_ = transmat, startprob
        # Sort states by variance so index 1 = higher variance (stress).
        order = np.argsort(vars_)
        self.means_ = means[order]
        self.vars_ = vars_[order]
        self.transmat_ = transmat[np.ix_(order, order)]
        self.startprob_ = startprob[order]
        return self

    def filtered_probabilities(self, series: np.ndarray) -> np.ndarray:
        """Return P(stress regime) at each time using the FORWARD filter only."""
        x = np.asarray(series, dtype=float).ravel()
        logB = self._emission_logpdf(x)
        log_alpha, _ = self._forward(logB)
        # filtered state probs = normalised alpha
        alpha = np.exp(log_alpha - log_alpha.max(axis=1, keepdims=True))
        alpha /= alpha.sum(axis=1, keepdims=True)
        return alpha[:, 1]  # probability of the higher-variance state
