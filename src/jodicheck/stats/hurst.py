"""Hurst exponent via the rescaled-range (R/S) method.

H close to 0.5 means a random walk (no memory). H > 0.5 means trending,
H < 0.5 means mean-reverting. Pairs we trade should have H < 0.5 on the
spread.
"""

from __future__ import annotations



