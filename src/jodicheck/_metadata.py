"""Project metadata.

This file is the single source of truth for version numbers used across the
app, the sealed record and the README. Bump ``RULE_VERSION`` only when the
selection or trading *rules* change, because that invalidates old sealed
records (a new rule version starts a new chain).
"""

from __future__ import annotations

# Semantic version of the JodiCheck code.
PROJECT_NAME = "JodiCheck"
PROJECT_VERSION = "0.1.0"

# Bumped only when the pair-selection or trading rules change. The sealed
# record stores this so a future reader knows which rules produced a day's
# numbers. Changing it starts a new record chain.
RULE_VERSION = "1.0.0"

# Public-safety constant: the app must never show price data newer than this
# many days old. See ``jodicheck.safety``.
DATA_CUTOFF_DAYS = 30

# Accent colour used everywhere in the app (one colour, no gradients).
ACCENT_HEX = "#1f6feb"
