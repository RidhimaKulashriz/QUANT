"""JodiCheck: is this pair of NSE stocks still a pair?

A public, education-only research app. It checks whether two stocks
historically moved together, whether that link is weakening, and whether a
simple pairs-trading rule would have survived costs and luck.

This package contains no investment advice and no predictions.
"""

from __future__ import annotations

from ._metadata import (
    ACCENT_HEX,
    DATA_CUTOFF_DAYS,
    PROJECT_NAME,
    PROJECT_VERSION,
    RULE_VERSION,
)

__all__ = [
    "PROJECT_NAME",
    "PROJECT_VERSION",
    "RULE_VERSION",
    "DATA_CUTOFF_DAYS",
    "ACCENT_HEX",
]
