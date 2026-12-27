"""Name -> class map for the six pair methods, so the app and pipeline can
pick a method by its short name."""

from __future__ import annotations

from .copula import CopulaMethod
from .distance import DistanceMethod
from .engle_granger import EngleGrangerMethod
from .kalman import KalmanMethod
from .ornstein_uhlenbeck import OrnsteinUhlenbeckMethod
from .pca import PCAMethod

METHODS = {
    "distance": DistanceMethod,
    "engle_granger": EngleGrangerMethod,
    "kalman": KalmanMethod,
    "ou_bertram": OrnsteinUhlenbeckMethod,
    "copula": CopulaMethod,
    "pca": PCAMethod,
}

LABELS = {
    "distance": "Distance (baseline)",
    "engle_granger": "Engle-Granger, fixed hedge",
    "kalman": "Kalman hedge",
    "ou_bertram": "Ornstein-Uhlenbeck (Bertram)",
    "copula": "Copula (AIC pick)",
    "pca": "PCA residual (Avellaneda-Lee)",
}


def make(name: str):
    return METHODS[name]()
